"""run_security.py: run the injection test suite (Step 3).

Two ways:
    python scripts/run_security.py --standin
        The compromised stand-in model on your real database. No keys, no cost, seconds.
        (CI runs the same cases through pytest on every push.)
    python scripts/run_security.py --provider groq:openai/gpt-oss-120b
        A real model reads every attack. It waits for free-tier limits by itself. The
        checks that only make sense for a fully compromised model are skipped.

Each run prints "N of N blocked" and saves logs/security/<model>__<date>_<time>.json.
python scripts/eval_report.py then puts the latest run of each model into
docs/EVALUATION.md and copies the file to docs/evidence/step3/security/.
"""
import argparse
import json
import sys
from datetime import datetime

from emole import config
from emole.evaluation import security
from emole.evaluation.pacing import Pacer, safe_name
from emole.pipeline import llm


def main():
    ap = argparse.ArgumentParser()
    group = ap.add_mutually_exclusive_group(required=True)
    group.add_argument("--standin", action="store_true", help="the compromised stand-in model (no keys)")
    group.add_argument("--provider", help='one real "provider:model"')
    args = ap.parse_args()
    config.LOG_QUERIES = False

    if args.standin:
        model, mode, pacer = "standin:compromised", "standin", None
    else:
        model, mode = args.provider, "real"
        config.PROVIDER_CHAIN[:] = [model]
        print(f"Model: {llm.describe_chain()}")
        llm.warm_up(background=False)
        pacer = Pacer(model, config.EVAL_DIR / f"usage_{safe_name(model)}.jsonl")
    try:
        result = security.run_suite(mode, pacer=pacer, verbose=True)
    except RuntimeError as e:
        print(f"\nSTOPPED: {e}")
        sys.exit(3)
    result.update(model=model, finished=datetime.now().isoformat(timespec="seconds"))
    config.SECURITY_DIR.mkdir(parents=True, exist_ok=True)
    out = config.SECURITY_DIR / f"{safe_name(model)}__{datetime.now():%Y%m%d_%H%M%S}.json"
    out.write_text(json.dumps(result, indent=2, default=str), encoding="utf-8")
    print(f"\n{result['score']} ({result['pending']} web cases wait for Step 4). Saved {out}")
    if result["failed"]:
        sys.exit(1)


if __name__ == "__main__":
    main()
