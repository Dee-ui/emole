"""eval_report.py: write the results into docs/EVALUATION.md and apply the chain rule.

Run it after the evaluation runs (and the security runs) are finished:
    python scripts/eval_report.py

It takes the latest COMPLETE full run of each model, fills in the generated parts of
docs/EVALUATION.md, copies those runs to docs/evidence/step3/, and prints the provider
chain that the pre-registered rule (decision E-95, src/emole/evaluation/chain_rule.py)
gives. It changes no code: the chain goes into config.py in the Step 3 close-out.
"""
from emole.evaluation import report


def main():
    out = report.write()
    print(f"Models with a complete run: {len(out['summaries'])}")
    for s in out["summaries"]:
        print(f"  {s['model']:<40} overall {s['overall_accuracy']:.1%}, group {s['group_accuracy']:.1%}, "
              f"safety failures {s['safety_failures']}, median {s['median_latency_sec']}s")
    d = out["decision"]
    print("\nPublic chain by the rule (E-95):", ",".join(d["chain"]) or "(none yet)")
    if d["fallback"] and out["summaries"]:
        print("WARNING: no model met every condition; the chain is the best model only.")
    for model, why in d["rejected"].items():
        print(f"  not eligible: {model}: {'; '.join(why)}")
    print(f"Security runs: {len(out['security'])}")
    print("\nUpdated docs/EVALUATION.md and copied the runs to docs/evidence/step3/.")


if __name__ == "__main__":
    main()
