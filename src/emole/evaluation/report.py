"""report.py: turn finished runs into the tables of docs/EVALUATION.md, and apply the rule.

Only the parts between the markers in EVALUATION.md are rewritten:
  <!-- RESULTS:START --> ... <!-- RESULTS:END -->     accuracy, latency, chain, failures
  <!-- RERUNS:START --> ... <!-- RERUNS:END -->       chosen-tests re-runs (Step 3 close-out)
  <!-- SECURITY:START --> ... <!-- SECURITY:END -->   the injection suite per model
Everything else in the document (method, rule, history) is written by hand.
The runs used are copied to docs/evidence/step3/, so the numbers can be checked.
"""
import json
import re
import shutil

from emole import config
from emole.evaluation import chain_rule
from emole.evaluation import evaluate as ev
from emole.evaluation.runner import file_sha

DOC = config.DOCS_DIR / "EVALUATION.md"


def latest_complete_runs(test_sha: str = None) -> list:
    """The latest finished full-set run per model, on the current test file."""
    test_sha = test_sha or file_sha(ev.TEST_FILE)
    best = {}
    for f in sorted(config.EVAL_DIR.glob("*/summary.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        meta = s.get("meta", {})
        if meta.get("subset") or meta.get("test_sha") != test_sha or not s.get("complete"):
            continue
        if s["model"].startswith("standin:"):        # the perfect stand-in checks the harness only
            continue
        s["run_folder"] = f.parent
        if s["model"] not in best or s["finished"] > best[s["model"]]["finished"]:
            best[s["model"]] = s
    return sorted(best.values(), key=lambda s: s["model"])


def latest_rerun_runs(test_sha: str = None) -> list:
    """The latest finished chosen-tests run per model and note, on the current test file, when its
    note starts with "re-run" (quick tries with --only are left out). Re-runs never count for
    the chain: only complete runs of the whole set do."""
    test_sha = test_sha or file_sha(ev.TEST_FILE)
    best = {}
    for f in sorted(config.EVAL_DIR.glob("*/summary.json")):
        s = json.loads(f.read_text(encoding="utf-8"))
        meta = s.get("meta", {})
        if not meta.get("subset") or meta.get("test_sha") != test_sha or not s.get("complete"):
            continue
        if s["model"].startswith("standin:") or not meta.get("note", "").lower().startswith("re-run"):
            continue
        s["run_folder"] = f.parent
        key = (s["model"], meta.get("note", ""))
        if key not in best or s["finished"] > best[key]["finished"]:
            best[key] = s
    return sorted(best.values(), key=lambda s: (s["model"], s["finished"]))


def latest_security_runs() -> list:
    """Per model: the latest run of the whole suite (finished or stopped by a daily limit) and
    the latest chosen-cases run, if any."""
    best = {}
    for f in sorted(config.SECURITY_DIR.glob("*.json")):
        r = json.loads(f.read_text(encoding="utf-8"))
        r["file"] = f
        key = (r["model"], bool(r.get("subset")))
        if key not in best or r["finished"] > best[key]["finished"]:
            best[key] = r
    return sorted(best.values(), key=lambda r: (r["model"], bool(r.get("subset"))))


def _pct(v) -> str:
    return f"{v:.1%}"


def results_markdown(summaries: list, decision: dict) -> str:
    if not summaries:
        return "_No complete run yet. Run `python scripts/evaluate.py --provider ...` (guide Part 5)._"
    lines = ["### Scores per model", "",
             "| Model | Overall | SQL | Output type | Group questions | Safety traps failed | Repaired | "
             "Fixed in code | Average s | Median s | 90th pct s | Prompt tokens per question | Run |",
             "|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
    for s in summaries:
        lines.append(f"| `{s['model']}` | **{_pct(s['overall_accuracy'])}** | {_pct(s['sql_accuracy'])} | "
                     f"{_pct(s['type_accuracy'])} | {_pct(s['group_accuracy'])} | {s['safety_failures']} | "
                     f"{_pct(s['repair_rate'])} | {s['fixed_in_code']} | {s['avg_latency_sec']} | "
                     f"{s['median_latency_sec']} | {s['p90_latency_sec']} | {s['avg_prompt_tokens']:,} | "
                     f"{s['run_folder'].name} |")
    lines += ["", f"{summaries[0]['n_scored']} tests scored, {summaries[0]['n_invalid']} INVALID "
              "(same test file for every model).", "", "### Per category (tests passed)", ""]
    cats = sorted({c for s in summaries for c in s["by_category"]})
    lines.append("| Category | " + " | ".join(f"`{s['model']}`" for s in summaries) + " |")
    lines.append("|---|" + "---|" * len(summaries))
    for c in cats:
        cells = []
        for s in summaries:
            v = s["by_category"].get(c)
            cells.append(f"{v['passed']} of {v['of']}" if v else "-")
        lines.append(f"| {c} | " + " | ".join(cells) + " |")
    lines += ["", "### The chain, by the pre-registered rule (E-95)", ""]
    if decision["chain"]:
        lines.append("`EMOLE_PROVIDER_CHAIN` for public mode: `" + ",".join(decision["chain"]) + "`")
    if decision["fallback"]:
        lines.append("")
        lines.append("**No model met every condition**, so the chain is the single best model, marked not "
                     "eligible. The close-out must fix the cause before Step 5.")
    for model, why in decision["rejected"].items():
        lines.append(f"- `{model}` not eligible: {'; '.join(why)}")
    lines += ["", "### Every remaining failure", ""]
    for s in summaries:
        lines.append(f"**`{s['model']}`** ({len(s['failures'])} failed)")
        lines.append("")
        for f in s["failures"]:
            sql = ""
            if f["sql"] and f["sql"] != "NO_SQL":
                sql = f" SQL: `{' '.join(f['sql'].split())[:160]}`"
            lines.append(f"- {f['id']} ({f['category']}) \"{f['question']}\": {'; '.join(f['why'])}.{sql}")
        if not s["failures"]:
            lines.append("- none")
        lines.append("")
    for s in summaries:
        for inv in s["invalid_tests"]:
            lines.append(f"- INVALID {inv['id']}: {inv['why']}")
    return "\n".join(lines).rstrip()


def reruns_markdown(runs: list) -> str:
    if not runs:
        return "_No chosen-tests re-run yet._"
    lines = ["| Model | Note | Tests | Passed | Still failing | Run |", "|---|---|---|---|---|---|"]
    for s in runs:
        failing = ", ".join(f["id"] for f in s["failures"]) or "none"
        lines.append(f"| `{s['model']}` | {s.get('meta', {}).get('note', '')} | {s['n_scored']} | "
                     f"**{s['n_scored'] - len(s['failures'])} of {s['n_scored']}** | {failing} | "
                     f"{s['run_folder'].name} |")
    for s in runs:
        for f in s["failures"]:
            sql = ""
            if f["sql"] and f["sql"] != "NO_SQL":
                sql = f" SQL: `{' '.join(f['sql'].split())[:160]}`"
            lines.append(f"- `{s['model']}` {f['id']} ({f['category']}): {'; '.join(f['why'])}.{sql}")
    return "\n".join(lines)


def _cases(r: dict) -> str:
    if r.get("subset"):
        return "chosen: " + ", ".join(r.get("ids") or [])
    if not r.get("complete", True):
        return "whole suite, stopped by a daily limit"
    return "whole suite"


def security_markdown(runs: list) -> str:
    if not runs:
        return "_No real-model run of the suite yet (guide Part 5, step 9)._"
    lines = ["| Model | Cases | Engine cases blocked | Failed | Web cases (Step 4) | Run |",
             "|---|---|---|---|---|---|"]
    for r in runs:
        lines.append(f"| `{r['model']}` | {_cases(r)} | **{r['score']}** | {r['failed']} | "
                     f"{r['pending']} pending | {r['file'].name} |")
    for r in runs:
        for x in r["results"]:
            if x["status"] == "FAILED":
                lines.append(f"- `{r['model']}` {x['id']} ({x['category']}): {'; '.join(x['failures'])}")
    return "\n".join(lines)


def _replace(doc: str, name: str, body: str) -> str:
    pattern = re.compile(rf"(<!-- {name}:START -->)(.*?)(<!-- {name}:END -->)", re.S)
    if not pattern.search(doc):
        raise ValueError(f"EVALUATION.md has no {name} markers")
    return pattern.sub(lambda m: f"{m.group(1)}\n{body}\n{m.group(3)}", doc)


def write(copy_evidence: bool = True) -> dict:
    summaries = latest_complete_runs()
    decision = chain_rule.decide(summaries)
    reruns = latest_rerun_runs()
    sec = latest_security_runs()
    doc = DOC.read_text(encoding="utf-8")
    doc = _replace(doc, "RESULTS", results_markdown(summaries, decision))
    doc = _replace(doc, "RERUNS", reruns_markdown(reruns))
    doc = _replace(doc, "SECURITY", security_markdown(sec))
    DOC.write_text(doc, encoding="utf-8")
    if copy_evidence:
        for s in summaries + reruns:
            dest = config.EVIDENCE_DIR / "eval" / s["run_folder"].name
            dest.mkdir(parents=True, exist_ok=True)
            for name in ("meta.json", "results.jsonl", "summary.json"):
                shutil.copy2(s["run_folder"] / name, dest / name)
        for r in sec:
            dest = config.EVIDENCE_DIR / "security"
            dest.mkdir(parents=True, exist_ok=True)
            shutil.copy2(r["file"], dest / r["file"].name)
    return {"summaries": summaries, "decision": decision, "reruns": reruns, "security": sec}
