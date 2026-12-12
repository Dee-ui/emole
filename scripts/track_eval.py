"""track_eval.py: record finished evaluation runs in MLflow (Step 3).

scripts/evaluate.py already does this when a run finishes. Use this script when MLflow was
installed later, or to record a run again:
    python scripts/track_eval.py                 # every finished run not yet recorded
    python scripts/track_eval.py --run logs/eval/groq_openai_gpt-oss-120b__20261205_0930 --force

Then look at them side by side:
    mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000
"""
import argparse
from pathlib import Path

from emole import config
from emole.evaluation import tracking


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--run", default="", help="one run folder (default: every finished run)")
    ap.add_argument("--force", action="store_true", help="record again even if already recorded")
    args = ap.parse_args()
    runs = [Path(args.run)] if args.run else sorted(p.parent for p in config.EVAL_DIR.glob("*/summary.json"))
    if not runs:
        print(f"No finished runs in {config.EVAL_DIR}. Run scripts/evaluate.py first.")
        return
    for run in runs:
        print(f"{run.name}: MLflow run {tracking.log_run(run, force=args.force)}")
    print(f"\nStore: {tracking.tracking_uri()}")
    print("See them:  mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000")


if __name__ == "__main__":
    main()
