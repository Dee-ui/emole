"""evaluate.py: measure one model on the full test set (Step 3).

Run one model at a time, from the project folder, with the .venv active:
    python scripts/evaluate.py --provider ollama:qwen2.5:7b-instruct --note "local baseline"
    python scripts/evaluate.py --provider groq:openai/gpt-oss-120b --note "groq baseline"
    python scripts/evaluate.py --provider gemini:gemini-3.5-flash-lite --note "gemini 3.5 baseline"
    python scripts/evaluate.py --provider gemini:gemini-3.1-flash-lite --note "gemini 3.1 baseline"

The run waits by itself for each free tier's per-minute limits, saves every answer as it
goes, and stops politely when a daily limit is near. Run the SAME command again later and
it carries on where it stopped (Groq needs two days: 200,000 tokens a day is about 35
questions). When every test is done it prints the scores, saves them, and records the run
in MLflow (if MLflow is installed: pip install -r requirements-eval.txt).

Useful options:
    --only 5          ask only the first 5 tests (a quick try; never used for the chain)
    --ids SV01,FU03   ask only these tests (also never used for the chain)
    --new             start a fresh run even if an unfinished one exists
    --effort low      set the reasoning effort for this model, for this run only (E-81)
"""
import argparse
import sys

from emole import config
from emole.evaluation import runner


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", required=True, help='one "provider:model", e.g. groq:openai/gpt-oss-120b')
    ap.add_argument("--note", default="", help="a short note saved with the run")
    ap.add_argument("--only", type=int, default=0)
    ap.add_argument("--ids", default="")
    ap.add_argument("--new", action="store_true")
    ap.add_argument("--effort", default="", help="reasoning effort for this run (low, medium, high ...)")
    ap.add_argument("--no-mlflow", action="store_true")
    args = ap.parse_args()

    if args.effort:
        config.REASONING_EFFORT[args.provider] = args.effort
    ids = {i.strip() for i in args.ids.split(",") if i.strip()} or None
    result = runner.run(args.provider, note=args.note, new=args.new, only=args.only or None, ids=ids)
    if result["stopped"]:
        sys.exit(3)                              # paused, not failed: run again later
    if args.no_mlflow:
        return
    try:
        from emole.evaluation import tracking
        run_id = tracking.log_run(result["run"])
        print(f"\nRecorded in MLflow: run {run_id}")
        print("See every run:  mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000")
    except ImportError:
        print("\nMLflow is not installed, so the run was not recorded there. Install it with\n"
              "    pip install -r requirements-eval.txt\nthen run:  python scripts/track_eval.py")


if __name__ == "__main__":
    main()
