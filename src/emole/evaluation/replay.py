"""replay.py: score saved answers again with today's code, without asking any model.

A run saves the SQL each model wrote (after code fixes and repairs). When the checks and
instant fixes change, every saved query can be put through the new code and scored again:
  - the query is unchanged     -> the saved verdict stands
  - the new code changes it    -> it is run on the database and scored against the gold answer
  - the question would now be read differently (a follow-up swapped in code), or the query
    changes on a test that also checks the sentence -> marked "live", because only the
    model can say what SQL or what sentence it would write

It costs nothing and takes seconds, so a code change can be checked against all four
models before a single model call is spent (Step 3 close-out, decision E-111). It is an
estimate, never a result: the model may write different SQL on another day. The real
re-runs (scripts/evaluate.py --ids) are the evidence.
"""
import json
from pathlib import Path

from emole.evaluation import evaluate as ev
from emole.pipeline import checks, executor, followup, names, visualizer


def _blank(df) -> bool:
    return df is None or len(df) == 0 or bool(df.isna().all().all())


def replay_row(t: dict, row: dict) -> dict:
    """One saved result row -> {'id', 'before', 'after', 'status', 'sql', 'fixes', 'why'}."""
    out = {"id": row["id"], "before": bool(row["ok"]), "after": bool(row["ok"]), "status": "unchanged",
           "sql": row.get("sql"), "fixes": [], "why": list(row.get("why") or [])}
    question = row.get("resolved") or t["question"]
    if t.get("history"):
        swapped = followup.swap_country(t["question"], t["history"][-1])
        if swapped and swapped != question:
            out.update(status="live", after=None,
                       why=[f"now read in code as {swapped!r}; the model must write SQL for it"])
            return out
    sql = row.get("sql")
    if not sql or sql == "NO_SQL" or row.get("invalid"):
        return out
    res = names.resolve(question)
    new_sql, made = checks.apply_instant_fixes(question, sql, res)
    if new_sql == sql:
        return out
    if t.get("includes") or t.get("sentence_excludes"):
        out.update(status="live", after=None, sql=new_sql, fixes=made,
                   why=["the query changes, so the model must write the sentence again"])
        return out
    df = executor.run_sql(new_sql)
    reply = {"resolved": row.get("resolved"), "sql": new_sql, "df": None if _blank(df) else df,
             "kind": "no_data" if _blank(df) else visualizer.decide_output(question, df),
             "text": row.get("reply") or "", "notes": []}
    scored = ev.score(t, reply, ev.gold_answer(t))
    out.update(after=scored["ok"], status="changed", sql=new_sql, fixes=made, why=scored["why"])
    return out


def replay_run(run_folder) -> dict:
    """Replay one saved run folder (meta.json, results.jsonl, summary.json)."""
    run_folder = Path(run_folder)
    summary = json.loads((run_folder / "summary.json").read_text(encoding="utf-8"))
    tests = {t["id"]: t for t in ev.load_tests()}
    lines = (run_folder / "results.jsonl").read_text(encoding="utf-8").splitlines()
    rows = [json.loads(line) for line in lines if line.strip()]
    replayed = [replay_row(tests[r["id"]], r) for r in rows if r["id"] in tests and not r.get("invalid")]
    return {"model": summary["model"], "run": run_folder.name, "rows": replayed,
            "before": sum(r["before"] for r in replayed),
            "after": sum(bool(r["after"]) for r in replayed),
            "live": [r["id"] for r in replayed if r["status"] == "live"],
            "of": len(replayed)}
