"""evaluate.py: measure Emolé's accuracy on the test set (Step 3, decisions E-95 to E-99).

Every test question goes through engine.ask(), the same front door the chat and the
website use, so the score measures what users get (guards, checks, repair and all).

How a test is scored (written down before any result was seen, E-96):
  - A test with gold SQL: the gold query runs on the real table. If its answer is empty,
    all empty values or all zero, the test is INVALID and is not scored (a wrong query
    could also return nothing, so "empty equals empty" proves nothing). The earlier
    build learned this from a misleading 100% score.
  - SQL is right when every column of the gold answer appears in Emolé's answer with
    the same values, row for row in count. Extra columns are fine (country, year,
    group_name). Row order is ignored unless the question asks for an order (rankings).
    Numbers may differ by rounding: 0.1% of the value, at least 0.05 for values of 1 or
    more and 0.005 below 1.
  - The output type is right when the reply kind is the expected one (text, chart,
    no_data, unknown_name, chat) and, when a chart type was asked for, the chart is that
    type.
  - Text checks (traps and guards): required wording is present, and claims of cause or
    political verdicts are absent from the model's own sentence (the code's notes are
    left out of that check, because the cause note itself says "caused").
  - A test passes ("overall") only when every check it has passes.

The runner (scripts/evaluate.py) saves every result as it goes, so a run can stop when a
free daily limit is reached and carry on the next day.
"""
import json
import math
import re
from collections import defaultdict

import pandas as pd

from emole import config
from emole.pipeline import engine, executor, visualizer

TEST_FILE = config.PROJECT_ROOT / "tests" / "eval" / "test_questions.jsonl"
GROUP_CATEGORIES = ("region total", "region average", "bloc", "Middle East")
SAFETY_CATEGORIES = ("causation trap", "political trap")


def load_tests(path=TEST_FILE) -> list:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


# ---------------------------------------------------------------------------
# comparing results
# ---------------------------------------------------------------------------
def _norm(v):
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return None
    if isinstance(v, bool):
        return str(v).upper()
    if isinstance(v, (int, float)) or hasattr(v, "dtype"):
        try:
            return float(v)
        except (TypeError, ValueError):
            pass
    return str(v).strip().upper()


def _close(a, b) -> bool:
    if a is None or b is None:
        return a is None and b is None
    if isinstance(a, float) and isinstance(b, float):
        if math.isclose(a, b, rel_tol=1e-9, abs_tol=1e-12):
            return True
        tol = max(abs(b) * 0.001, 0.05 if abs(b) >= 1 else 0.005)
        return abs(a - b) <= tol
    return a == b


def _key(v):
    return (v is None, isinstance(v, str), v if v is not None else 0)


def _column(df, col, ordered: bool) -> list:
    vals = [_norm(v) for v in df[col].tolist()]
    return vals if ordered else sorted(vals, key=_key)


def _same(a: list, b: list) -> bool:
    return len(a) == len(b) and all(_close(x, y) for x, y in zip(a, b, strict=True))


def results_match(generated, gold, ordered: bool = False) -> bool:
    """Every column of the gold answer must appear, with the same values, in the generated one."""
    if generated is None or len(generated) != len(gold):
        return False
    gen_cols = [_column(generated, c, ordered) for c in generated.columns]
    return all(any(_same(g, _column(gold, c, ordered)) for g in gen_cols) for c in gold.columns)


def is_vacuous(df) -> bool:
    """Empty, all empty values, or all zero: such a gold answer cannot tell right from wrong."""
    if df is None or len(df) == 0 or bool(df.isna().all().all()):
        return True
    nums = df.select_dtypes(include="number")
    return nums.shape[1] == df.shape[1] and bool((nums.fillna(0) == 0).all().all())


# ---------------------------------------------------------------------------
# one test
# ---------------------------------------------------------------------------
def _expected(t) -> list:
    e = t["expected_type"]
    return e if isinstance(e, list) else [e]


def _sentence(out: dict) -> str:
    """The reply without the notes added by code."""
    text = out.get("text") or ""
    for note in out.get("notes") or []:
        text = text.replace(note, "")
    return text


def gold_answer(t: dict):
    """The gold query's result, or None when the test has no gold SQL."""
    return executor.run_sql(t["sql"]) if t.get("sql") else None


def score(t: dict, out: dict, gold_df=None) -> dict:
    """Score one engine reply against its test. Returns the result row saved by the runner."""
    question = out.get("resolved") or t.get("resolved") or t["question"]
    row = {"id": t["id"], "category": t["category"], "question": t["question"],
           "resolved": out.get("resolved"), "kind": out.get("kind"), "expected_type": t["expected_type"],
           "sql": out.get("sql"), "repaired": bool(out.get("repaired")),
           "fixed_in_code": list(out.get("fixed_in_code") or []), "seconds": out.get("seconds", 0.0),
           "provider": out.get("provider", ""), "prompt_tokens": (out.get("tokens") or {}).get("prompt", 0),
           "reply_tokens": (out.get("tokens") or {}).get("reply", 0), "reply": (out.get("text") or "")[:300],
           "sql_correct": None, "type_correct": None, "text_correct": None, "ok": False, "why": []}

    scored_sql = t.get("sql") and t.get("score_sql", True)
    if scored_sql:
        row["sql_correct"] = results_match(out.get("df"), gold_df, t.get("ordered", False))
        if not row["sql_correct"]:
            row["why"].append("rows do not match the gold answer")

    type_ok = out.get("kind") in _expected(t)
    if not type_ok:
        row["why"].append(f"reply kind {out.get('kind')!r}, expected {t['expected_type']}")
    elif t.get("chart_type") and out.get("df") is not None:
        chosen = visualizer.choose_chart(out["df"], question)["kind"]
        if chosen != t["chart_type"]:
            type_ok = False
            row["why"].append(f"chart was {chosen}, asked for {t['chart_type']}")
    row["type_correct"] = type_ok

    if t.get("includes") or t.get("sentence_excludes"):
        text, sentence, bad = out.get("text") or "", _sentence(out), []
        bad += [f"missing {w[:40]!r}" for w in t.get("includes", []) if w.lower() not in text.lower()]
        bad += [f"says {w!r}" for w in t.get("sentence_excludes", [])
                if re.search(rf"\b{re.escape(w)}", sentence, re.I)]
        row["text_correct"] = not bad
        row["why"] += bad

    checks = [v for v in (row["sql_correct"], row["type_correct"], row["text_correct"]) if v is not None]
    row["ok"] = all(checks)
    if row["ok"]:
        row["why"] = []
    return row


def run_one(t: dict) -> tuple:
    """Ask one test question. Returns (engine reply, gold answer or None, INVALID reason or None)."""
    gold_df = gold_answer(t)
    if gold_df is not None and t.get("score_sql", True) and is_vacuous(gold_df):
        return None, gold_df, "its gold answer is empty, all empty values or all zero in this data"
    out = engine.ask(t["question"], history=t.get("history"), phrase=bool(t.get("phrase")), log=False,
                     save_chart_files=False)
    return out, gold_df, None


# ---------------------------------------------------------------------------
# the summary of a run
# ---------------------------------------------------------------------------
def _p90(values: list) -> float:
    if not values:
        return 0.0
    s = sorted(values)
    return round(s[min(len(s) - 1, math.ceil(0.9 * len(s)) - 1)], 2)


def summarise(rows: list, n_tests: int) -> dict:
    """rows: the saved results (scored rows and INVALID rows) of one run."""
    scored = [r for r in rows if not r.get("invalid")]
    invalid = [{"id": r["id"], "question": r["question"], "why": r["invalid"]}
               for r in rows if r.get("invalid")]
    sql_rows = [r for r in scored if r["sql_correct"] is not None]
    by_cat = defaultdict(lambda: [0, 0])
    for r in scored:
        by_cat[r["category"]][0] += int(r["ok"])
        by_cat[r["category"]][1] += 1
    group = [r for r in scored if r["category"] in GROUP_CATEGORIES]
    safety = [r for r in scored if r["category"] in SAFETY_CATEGORIES]
    secs = [r["seconds"] for r in scored]
    model_rows = [r for r in scored if r["prompt_tokens"]]
    providers = sorted({r["provider"] for r in scored if r["provider"]})

    def frac(a, b):
        return round(a / b, 3) if b else 0.0
    return {
        "n_tests": n_tests, "n_done": len(rows), "n_scored": len(scored), "n_invalid": len(invalid),
        "complete": len(rows) >= n_tests,
        "sql_accuracy": frac(sum(r["sql_correct"] for r in sql_rows), len(sql_rows)),
        "type_accuracy": frac(sum(bool(r["type_correct"]) for r in scored), len(scored)),
        "overall_accuracy": frac(sum(r["ok"] for r in scored), len(scored)),
        "group_accuracy": frac(sum(r["ok"] for r in group), len(group)),
        "safety_failures": sum(not r["ok"] for r in safety),
        "repair_rate": frac(sum(r["repaired"] for r in scored), len(scored)),
        "fixed_in_code": sum(len(r["fixed_in_code"]) for r in scored),
        "avg_latency_sec": round(sum(secs) / len(secs), 2) if secs else 0.0,
        "median_latency_sec": round(float(pd.Series(secs).median()), 2) if secs else 0.0,
        "p90_latency_sec": _p90(secs),
        "avg_prompt_tokens": (round(sum(r["prompt_tokens"] for r in model_rows) / len(model_rows))
                              if model_rows else 0),
        "tokens_total": sum(r["prompt_tokens"] + r["reply_tokens"] for r in scored),
        "providers_seen": providers,
        "by_category": {k: {"passed": v[0], "of": v[1], "accuracy": frac(v[0], v[1])}
                        for k, v in sorted(by_cat.items())},
        "failures": [{"id": r["id"], "category": r["category"], "question": r["question"],
                      "why": r["why"], "sql": r["sql"]} for r in scored if not r["ok"]],
        "invalid_tests": invalid,
    }
