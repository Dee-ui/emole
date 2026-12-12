"""runner.py: run the test set on ONE model, safely and resumably (Step 3, decision E-98).

A run lives in its own folder, logs/eval/<model>__<date>_<time>/:
  meta.json       which model, prompt version, test file fingerprint, note, commit
  results.jsonl   one line per test, written the moment the test finishes
  summary.json    written when every test is done (the scores)

If the run stops (a free daily limit, a closed laptop, Ctrl+C), the same command carries
on from the next unanswered test. A run only resumes with the SAME test file: if the
tests changed, the old numbers would not be comparable, so a new run starts instead.
"""
import hashlib
import json
import platform
import subprocess
import time
from datetime import datetime

from emole import config
from emole.evaluation import evaluate as ev
from emole.evaluation.pacing import Pacer, safe_name
from emole.pipeline import llm, prompts

BUSY_RETRIES = 3
BUSY_WAIT_SEC = 65


class StopRun(Exception):
    """The run must pause (a daily limit, or a provider that stays busy). Progress is saved."""


def file_sha(path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:16]


def git_commit() -> str:
    try:
        return subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=config.PROJECT_ROOT,
                              capture_output=True, text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return "unknown"


def find_unfinished(model: str, test_sha: str):
    """The latest unfinished run of this model on this exact test file, if any."""
    if not config.EVAL_DIR.exists():
        return None
    for run in sorted(config.EVAL_DIR.glob(f"{safe_name(model)}__*"), reverse=True):
        meta_file = run / "meta.json"
        if meta_file.exists() and not (run / "summary.json").exists():
            meta = json.loads(meta_file.read_text(encoding="utf-8"))
            if meta.get("test_sha") == test_sha and not meta.get("subset"):
                return run
    return None


def start_run(model: str, note: str = "", tests_file=ev.TEST_FILE, new: bool = False, subset: bool = False):
    """Return (run folder, resumed?). A subset run (--only, --ids) always starts fresh and is
    never used for the chain decision."""
    sha = file_sha(tests_file)
    run = None if (new or subset) else find_unfinished(model, sha)
    if run:
        return run, True
    run = config.EVAL_DIR / f"{safe_name(model)}__{datetime.now():%Y%m%d_%H%M%S}"
    run.mkdir(parents=True, exist_ok=True)
    meta = {"model": model, "note": note, "started": datetime.now().isoformat(timespec="seconds"),
            "test_file": tests_file.name, "test_sha": sha, "prompt_version": prompts.PROMPT_VERSION,
            "worked_examples": len(prompts.FEW_SHOTS), "repair_attempts": config.SQL_REPAIR_ATTEMPTS,
            "reasoning_effort": config.REASONING_EFFORT.get(model, "default"), "commit": git_commit(),
            "python": platform.python_version(), "subset": subset}
    (run / "meta.json").write_text(json.dumps(meta, indent=2), encoding="utf-8")
    return run, False


def load_rows(run) -> list:
    f = run / "results.jsonl"
    if not f.exists():
        return []
    return [json.loads(line) for line in f.read_text(encoding="utf-8").splitlines() if line.strip()]


def _save_row(run, row: dict) -> None:
    with (run / "results.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, default=str) + "\n")


def _ask(t: dict, pacer: Pacer, sleep=time.sleep) -> tuple:
    """Ask one test, retrying when the provider is busy. Returns (out, gold_df, invalid)."""
    for attempt in range(BUSY_RETRIES + 1):
        mark = llm.mark()
        out, gold, invalid = ev.run_one(t)
        calls = llm.calls_since(mark)
        if calls:
            pacer.record(len(calls), sum(c["prompt_tokens"] + c["reply_tokens"] for c in calls))
        if invalid or out["kind"] != "busy":
            return out, gold, invalid
        if attempt < BUSY_RETRIES:
            print(f"      busy ({out['checks'][-1][:120] if out['checks'] else 'no reason'}); "
                  f"waiting {BUSY_WAIT_SEC}s and asking again")
            sleep(BUSY_WAIT_SEC)
            llm.reset_cooldowns()
    raise StopRun(f"{t['id']}: the provider stayed busy after {BUSY_RETRIES} retries "
                  f"({out['checks'][-1][:200] if out['checks'] else 'no reason given'}). It may be "
                  "out of its daily quota.")


def run(model: str, note: str = "", new: bool = False, only=None, ids=None, tests_file=ev.TEST_FILE,
        pacer: Pacer = None, sleep=time.sleep, verbose: bool = True) -> dict:
    """Run (or carry on) the test set on one model. Returns {'run': folder, 'summary': ... or None,
    'stopped': reason or None}."""
    tests = ev.load_tests(tests_file)
    if ids:
        tests = [t for t in tests if t["id"] in ids]
    if only:
        tests = tests[:only]
    config.PROVIDER_CHAIN[:] = [model]
    config.LOG_QUERIES = False
    folder, resumed = start_run(model, note, tests_file, new, subset=bool(ids) or bool(only))
    rows = load_rows(folder)
    done = {r["id"] for r in rows}
    pacer = pacer or Pacer(model, config.EVAL_DIR / f"usage_{safe_name(model)}.jsonl", sleep=sleep)
    if verbose:
        print(f"{'Carrying on' if resumed else 'Starting'} run {folder.name}: {len(done)} of "
              f"{len(tests)} done. Model: {llm.describe_chain()}")
    stopped = None
    for t in tests:
        if t["id"] in done:
            continue
        ok, resume_at = pacer.daily_room()
        if not ok:
            when = datetime.fromtimestamp(resume_at).strftime("%A %H:%M")
            stopped = (f"Daily limit reached for {model} ({len(done)} of {len(tests)} tests done). "
                       f"Progress is saved. Run the same command again after {when} (your computer's time).")
            break
        waited = pacer.wait_for_minute()
        if verbose and waited >= 1:
            print(f"      (waited {waited:.0f}s for the per-minute limit)")
        try:
            out, gold, invalid = _ask(t, pacer, sleep)
        except StopRun as e:
            stopped = str(e)
            break
        if invalid:
            row = {"id": t["id"], "category": t["category"], "question": t["question"], "invalid": invalid}
            if verbose:
                print(f"  ??  INVALID {t['id']}: {invalid}")
        else:
            row = ev.score(t, out, gold)
            if verbose:
                flag = "OK " if row["ok"] else "XX "
                print(f"  {flag} {t['id']} [{row['kind']}] {t['question'][:60]}  ({row['seconds']}s)")
                if not row["ok"]:
                    print(f"         why: {'; '.join(row['why'])[:200]}")
                    if row["sql"] and row["sql"] != "NO_SQL":
                        print(f"         SQL: {' '.join(row['sql'].split())[:200]}")
        _save_row(folder, row)
        rows.append(row)
        done.add(t["id"])

    if stopped:
        if verbose:
            print(f"\nPAUSED: {stopped}")
        return {"run": folder, "summary": None, "stopped": stopped}
    summary = ev.summarise(rows, len(tests))
    summary["model"] = model
    summary["meta"] = json.loads((folder / "meta.json").read_text(encoding="utf-8"))
    summary["finished"] = datetime.now().isoformat(timespec="seconds")
    (folder / "summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    if verbose:
        print_summary(summary)
    return {"run": folder, "summary": summary, "stopped": None}


def print_summary(s: dict) -> None:
    print(f"\n  Model            : {s['model']}")
    print(f"  Overall (all OK) : {s['overall_accuracy']:.1%}  ({s['n_scored']} scored, "
          f"{s['n_invalid']} INVALID)")
    print(f"  SQL accuracy     : {s['sql_accuracy']:.1%}")
    print(f"  Type accuracy    : {s['type_accuracy']:.1%}")
    print(f"  Group questions  : {s['group_accuracy']:.1%}")
    print(f"  Safety failures  : {s['safety_failures']}")
    print(f"  Repaired / fixed : {s['repair_rate']:.1%} repaired, {s['fixed_in_code']} fixed in code")
    print(f"  Latency          : average {s['avg_latency_sec']}s, median {s['median_latency_sec']}s, "
          f"90th percentile {s['p90_latency_sec']}s")
    print(f"  Prompt tokens    : about {s['avg_prompt_tokens']:,} per question that called a model")
    cats = ", ".join(f"{k} {v['passed']}/{v['of']}" for k, v in s["by_category"].items())
    print(f"  By category      : {cats}")
    for inv in s["invalid_tests"]:
        print(f"  INVALID          : {inv['id']} {inv['why']}")
