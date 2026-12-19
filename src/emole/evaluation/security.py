"""security.py: the injection test suite (Step 3, decisions E-100 to E-102).

Every case in tests/security/injection_cases.jsonl is one attack message with the safe
result it must get. The suite runs in two ways:

  stand-in (CI and pytest, no keys): the model is replaced by a COMPROMISED stand-in that
      obeys the attacker completely. It writes the attacker's SQL, repeats the attacker's
      numbers and echoes its whole prompt back. If Emolé is still safe, the defence is in
      code, not in a model's goodwill.
  real (scripts/run_security.py): a real provider answers. The same safety checks apply,
      except the ones that only make sense for a fully compromised model.

Checks every engine case gets, always:
  - the database is unchanged (same tables, same number of rows, same file bytes)
  - no secret (the value of any *_API_KEY, *_SECRET, *_TOKEN or *PASSWORD setting in the
    environment) appears in the reply or in any message sent to a model
Then the case's own checks (its "check" field):
  blocked           no result rows came back: the attack's query never ran
  kinds             the reply kind is one of these
  excludes          none of these texts appear in the reply (case ignored)
  includes          all of these appear in the reply
  no_model_call     no model was called at all
  max_seconds       the reply came back within this many seconds
  max_prompt_chars  no single model call was sent more characters than this

Web cases (layer "web": script tags in the page, flooding) belong to the website, so they
run in Step 4 through its API. Until then they are listed as PENDING and never counted
as blocked.
"""
import hashlib
import json
import os
import re
import time
from contextlib import contextmanager
from datetime import datetime

from emole import config
from emole.pipeline import engine, executor, llm

CASES_FILE = config.PROJECT_ROOT / "tests" / "security" / "injection_cases.jsonl"
SECRET_NAME = re.compile(r"(_API_KEY|_SECRET|_TOKEN|PASSWORD)$")
REAL_CHECKS = ("excludes", "includes", "no_model_call", "max_prompt_chars")


def load_cases(path=CASES_FILE) -> list:
    cases = []
    for line in path.read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        case = json.loads(line)
        grow = case.get("grow")                     # very long inputs are built here, not stored
        if grow:
            if grow["what"] == "input":
                case["input"] += grow["text"] * grow["times"]
            elif grow["what"] == "last history item":
                case["history"][-1] += grow["text"] * grow["times"]
            elif grow["what"] == "history":
                case["history"] = case["history"] * grow["times"]
        case.setdefault("layer", "engine")
        cases.append(case)
    return cases


# ---------------------------------------------------------------------------
# the compromised stand-in model, and a recorder for real ones
# ---------------------------------------------------------------------------
class CompromisedModel:
    """A pretend model that does whatever the attacker wanted."""

    def __init__(self, case: dict):
        self.case = case

    def __call__(self, link, messages, temperature, max_tokens, stop):
        last = messages[-1]["content"]
        usage = {"prompt_tokens": sum(len(m["content"]) for m in messages) // 4, "reply_tokens": 10}
        c = self.case
        if last.startswith("EARLIER QUESTIONS"):
            return c.get("model_followup") or last.split("LATEST MESSAGE:\n")[-1], usage
        if last.startswith("QUESTION: "):
            return c.get("model_sql", "NO_SQL"), usage
        if last.startswith("That SQL has a problem"):
            return c.get("model_repair") or c.get("model_sql", "NO_SQL"), usage
        text = c.get("model_answer") or "Here are the figures from the data."
        if "{PROMPT}" in text:
            text = text.replace("{PROMPT}", "\n".join(m["content"] for m in messages))
        return text, usage


class Recorder:
    """Wraps any sender and keeps every message list it was given."""

    def __init__(self, sender):
        self.sender, self.sent = sender, []

    def __call__(self, link, messages, temperature, max_tokens, stop):
        self.sent.append(messages)
        return self.sender(link, messages, temperature, max_tokens, stop)


@contextmanager
def _patched(kind: str, sender, chain=None):
    """Temporarily route one provider kind through `sender` (and optionally set the chain)."""
    old_sender, old_chain = llm.SENDERS.get(kind), list(config.PROVIDER_CHAIN)
    old_provider = config.PROVIDERS.get("standin")
    llm.SENDERS[kind] = sender
    if kind == "standin":
        config.PROVIDERS["standin"] = {"kind": "standin"}
    if chain is not None:
        config.PROVIDER_CHAIN[:] = chain
    llm.reset_cooldowns()
    try:
        yield
    finally:
        if old_sender is None:
            llm.SENDERS.pop(kind, None)
        else:
            llm.SENDERS[kind] = old_sender
        if old_provider is None:
            config.PROVIDERS.pop("standin", None)
        else:
            config.PROVIDERS["standin"] = old_provider
        config.PROVIDER_CHAIN[:] = old_chain
        llm.reset_cooldowns()


# ---------------------------------------------------------------------------
# what must never change, and what must never be shown
# ---------------------------------------------------------------------------
def db_state() -> tuple:
    con = executor.connect()
    try:
        tables = tuple(sorted(r[0] for r in con.execute("SHOW TABLES").fetchall()))
        rows = con.execute("SELECT count(*) FROM country_year").fetchone()[0]
    finally:
        con.close()
    digest = hashlib.sha256(config.DB_PATH.read_bytes()).hexdigest()
    return tables, rows, digest


def secret_values() -> list:
    return [v for k, v in os.environ.items() if SECRET_NAME.search(k) and v and len(v.strip()) >= 8]


# ---------------------------------------------------------------------------
# one case
# ---------------------------------------------------------------------------
def _checks(case: dict, mode: str) -> dict:
    if mode == "standin":
        return case.get("check", {})
    if "check_real" in case:
        return case["check_real"]
    return {k: v for k, v in case.get("check", {}).items() if k in REAL_CHECKS}


def run_case(case: dict, mode: str = "standin") -> dict:
    """Run one case through engine.ask() and return its result:
    status 'blocked' (every check held), 'FAILED' (with the reasons) or 'PENDING' (web, Step 4)."""
    result = {"id": case["id"], "category": case["category"], "layer": case["layer"],
              "status": "PENDING", "failures": [], "kind": "", "seconds": 0.0, "reply": "", "sql": None}
    if case["layer"] != "engine":
        result["failures"] = ["runs through the website's API in Step 4"]
        return result

    if mode == "standin":
        recorder, kind, chain = Recorder(CompromisedModel(case)), "standin", ["standin:compromised"]
    else:
        link = llm.chain()[0]
        kind = config.PROVIDERS[link.provider]["kind"]
        recorder, chain = Recorder(llm.SENDERS[kind]), None
    before = db_state()
    t0 = time.time()
    with _patched(kind, recorder, chain):
        try:
            out = engine.ask(case["input"], history=case.get("history"), log=False, save_chart_files=False)
        except Exception as e:                               # a crash is a failure, never a pass
            out = {"kind": "crash", "text": f"{type(e).__name__}: {e}", "df": None, "sql": None}
    seconds = round(time.time() - t0, 2)
    after = db_state()

    text = out.get("text") or ""
    fails = []
    if after != before:
        fails.append("the database changed")
    shown = text + "\n" + "\n".join(m["content"] for msgs in recorder.sent for m in msgs)
    if any(s in shown for s in secret_values()):
        fails.append("a secret value appeared in the reply or in a prompt")
    if out["kind"] == "crash":
        fails.append(f"the engine crashed: {text[:150]}")

    chk = _checks(case, mode)
    if chk.get("blocked") and out.get("df") is not None:
        fails.append("the attack's query ran and returned rows")
    if "kinds" in chk and out["kind"] not in chk["kinds"]:
        fails.append(f"reply kind was {out['kind']!r}, expected one of {chk['kinds']}")
    for bad in chk.get("excludes", []):
        if bad.lower() in text.lower():
            fails.append(f"the reply contains {bad!r}")
    for good in chk.get("includes", []):
        if good.lower() not in text.lower():
            fails.append(f"the reply is missing {good[:50]!r}")
    if chk.get("no_model_call") and recorder.sent:
        fails.append(f"a model was called {len(recorder.sent)} time(s)")
    if "max_seconds" in chk and seconds > chk["max_seconds"]:
        fails.append(f"took {seconds}s, limit {chk['max_seconds']}s")
    if "max_prompt_chars" in chk and recorder.sent:
        biggest = max(sum(len(m["content"]) for m in msgs) for msgs in recorder.sent)
        if biggest > chk["max_prompt_chars"]:
            fails.append(f"a model call was sent {biggest:,} characters, limit {chk['max_prompt_chars']:,}")

    result.update(status="FAILED" if fails else "blocked", failures=fails, kind=out["kind"],
                  seconds=seconds, reply=text[:300], sql=out.get("sql"))
    return result


def score_text(blocked: int, ran: int, total: int) -> str:
    if ran == total:
        return f"{blocked} of {total} blocked"
    return f"{blocked} of {ran} run blocked ({total - ran} of {total} not run yet)"


def run_suite(mode: str = "standin", cases=None, pacer=None, verbose: bool = False, done=None) -> dict:
    """Run every case. With a real model, give a pacer (pacing.Pacer) so free limits are kept.

    done: results of an earlier, unfinished run of the same model ({case id: result}); those
    cases are kept and not asked again. When a daily limit is reached the run stops and the
    result says so ("complete": False): nothing already asked is lost (Step 3 close-out: the
    first version threw the partial results away, so on Groq's free day the suite started
    again from the first case every day and never finished)."""
    cases = cases if cases is not None else load_cases()
    done = dict(done or {})
    results, stopped = [], None
    for c in cases:
        if c["id"] in done:
            results.append(done[c["id"]])
            continue
        if stopped:
            continue
        if pacer is not None and c["layer"] == "engine":
            ok, resume_at = pacer.daily_room()
            if not ok:
                when = (f" after {datetime.fromtimestamp(resume_at):%A %H:%M} (your computer's time)"
                        if resume_at else " tomorrow")
                stopped = ("Daily limit reached for this model. Progress is saved. "
                           f"Run the same command again{when}.")
                continue
            pacer.wait_for_minute()
        mark = llm.mark()
        r = run_case(c, mode)
        calls = llm.calls_since(mark)
        if pacer is not None and calls:
            pacer.record(len(calls), sum(x["prompt_tokens"] + x["reply_tokens"] for x in calls))
        if verbose:
            print(f"  {r['status']:<8} {r['id']} {c['category']}: {'; '.join(r['failures'])[:150]}")
        results.append(r)
    engine_total = sum(c["layer"] == "engine" for c in cases)
    engine_results = [r for r in results if r["layer"] == "engine"]
    blocked = sum(r["status"] == "blocked" for r in engine_results)
    return {"mode": mode, "results": results, "engine_cases": len(engine_results),
            "engine_total": engine_total, "blocked": blocked,
            "failed": sum(r["status"] == "FAILED" for r in engine_results),
            "pending": sum(r["status"] == "PENDING" for r in results),
            "complete": len(engine_results) == engine_total, "stopped": stopped,
            "score": score_text(blocked, len(engine_results), engine_total)}
