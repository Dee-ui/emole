"""replay_eval.py: score saved evaluation runs again with today's code, no model calls.

    python scripts/replay_eval.py                       every run in docs/evidence/step3/eval
    python scripts/replay_eval.py logs/eval/<run>       one run folder

For each run it prints the tests passed before and after, and every test whose verdict
changes. "live" means the question is now read differently, so only a real re-run can say.
This is an estimate for checking a code change; the real re-runs are the evidence
(src/emole/evaluation/replay.py, decision E-111).
"""
import sys
from pathlib import Path

from emole import config
from emole.evaluation import replay


def main():
    folders = [Path(a) for a in sys.argv[1:]] or sorted(
        p for p in (config.EVIDENCE_DIR / "eval").iterdir() if (p / "summary.json").exists())
    for folder in folders:
        r = replay.replay_run(folder)
        print(f"\n{r['model']}  ({r['run']})")
        print(f"  before {r['before']} of {r['of']}, after {r['after']} of {r['of']}"
              + (f", {len(r['live'])} to check live: {', '.join(r['live'])}" if r["live"] else ""))
        for row in r["rows"]:
            if row["status"] == "unchanged":
                continue
            verdict = {True: "now passes", False: "fails", None: "live"}[row["after"]]
            was = "passed" if row["before"] else "failed"
            fixes = f" [{', '.join(row['fixes'])}]" if row["fixes"] else ""
            print(f"  {row['id']}: {was} -> {verdict}{fixes}"
                  + (f": {'; '.join(row['why'])}" if row["why"] and row["after"] is not True else ""))


if __name__ == "__main__":
    main()
