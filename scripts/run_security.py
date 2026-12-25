"""run_security.py: run the injection test suite (Step 3).

Two ways:
    python scripts/run_security.py --standin
        The compromised stand-in model on your real database. No keys, no cost, seconds.
        (CI runs the same cases through pytest on every push.) The 5 web cases (Step 4) run
        through the website's API with the stand-in, in both ways, so they cost no quota.
    python scripts/run_security.py --provider groq:openai/gpt-oss-120b
        A real model reads every attack. It waits for free-tier limits by itself. The
        checks that only make sense for a fully compromised model are skipped.

Options for a real model (Step 3 close-out):
    --ids B04,C01,C02   only these cases (a "chosen cases" run, shown as such in the report)
    --new               start again from the first case instead of carrying on

When a daily limit stops a real-model run, everything already asked is saved, and the
same command carries on from the next case later (the first version lost it, so on
Groq's free day the suite restarted from the first case every day and never finished).

Each run prints its score and saves logs/security/<model>__<date>_<time>.json.
python scripts/eval_report.py then puts the latest runs into docs/EVALUATION.md and copies
the files to docs/evidence/step3/security/.
"""
import argparse
import json
import sys
from datetime import datetime

from emole import config
from emole.evaluation import security
from emole.evaluation.pacing import Pacer, safe_name
from emole.pipeline import llm


def unfinished_run(model: str):
    """The latest saved run of this model that stopped before the end (not a chosen-cases run)."""
    files = sorted(config.SECURITY_DIR.glob(f"{safe_name(model)}__*.json"))
    if not files:
        return None
    last = json.loads(files[-1].read_text(encoding="utf-8"))
    if last.get("complete", True) or last.get("subset"):
        return None
    return files[-1], last


def main():
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--standin", action="store_true", help="the compromised stand-in model (no keys)")
    group.add_argument("--provider", help='one real "provider:model"')
    ap.add_argument("--ids", help="only these case ids, comma-separated (for example B04,C01)")
    ap.add_argument("--new", action="store_true", help="start again instead of carrying on")
    args = ap.parse_args()
    config.LOG_QUERIES = False

    cases = security.load_cases()
    ids = [i.strip().upper() for i in (args.ids or "").split(",") if i.strip()]
    if ids:
        unknown = sorted(set(ids) - {c["id"] for c in cases})
        if unknown:
            sys.exit(f"No such case: {', '.join(unknown)}")
        cases = [c for c in cases if c["id"] in ids]

    if args.standin:
        model, mode, pacer = "standin:compromised", "standin", None
    else:
        model, mode = args.provider, "real"
        config.PROVIDER_CHAIN[:] = [model]
        print(f"Model: {llm.describe_chain()}")
        llm.warm_up(background=False)
        pacer = Pacer(model, config.EVAL_DIR / f"usage_{safe_name(model)}.jsonl")

    config.SECURITY_DIR.mkdir(parents=True, exist_ok=True)
    out = config.SECURITY_DIR / f"{safe_name(model)}__{datetime.now():%Y%m%d_%H%M%S}.json"
    done = {}
    earlier = None if (args.standin or ids or args.new) else unfinished_run(model)
    if earlier:
        out, saved = earlier
        done = {r["id"]: r for r in saved["results"]}
        done_count = saved.get("cases_run", saved["engine_cases"])
        print(f"Carrying on from {out.name}: {done_count} cases already asked.")

    result = security.run_suite(mode, cases=cases, pacer=pacer, verbose=True, done=done)
    result.update(model=model, subset=bool(ids), ids=ids,
                  finished=datetime.now().isoformat(timespec="seconds"))
    out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(f"\n{result['score']}. Saved {out}")
    if result["stopped"]:
        print(f"STOPPED: {result['stopped']}")
        sys.exit(3)
    if result["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
