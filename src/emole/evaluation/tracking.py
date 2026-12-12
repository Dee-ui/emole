"""tracking.py: record a finished evaluation run in MLflow (Step 3, decision E-99).

MLflow keeps every run side by side (scores, settings, files), so a before-and-after is
always visible: run 1 of a model, the fix, run 2. It stores everything in one SQLite file,
mlflow.db, in the project folder (git-ignored). The address is written with forward
slashes ("sqlite:///C:/Users/..."), because Windows back slashes broke MLflow addresses
in the owner's IEEE-CIS project (its lesson D-42).

MLflow is only needed on your laptop (requirements-eval.txt). CI never installs it.

See the runs:   mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000
                then open http://127.0.0.1:5000
"""
import json

from emole import config


def tracking_uri() -> str:
    return "sqlite:///" + config.MLFLOW_DB.resolve().as_posix()


def log_run(run_dir, force: bool = False) -> str:
    """Log one finished run folder. Returns the MLflow run id (or the earlier one, unless force)."""
    import mlflow

    marker = run_dir / "mlflow_run_id.txt"
    if marker.exists() and not force:
        return marker.read_text(encoding="utf-8").strip()
    summary = json.loads((run_dir / "summary.json").read_text(encoding="utf-8"))
    meta = summary["meta"]
    mlflow.set_tracking_uri(tracking_uri())
    mlflow.set_experiment(config.MLFLOW_EXPERIMENT)
    provider, _, model = summary["model"].partition(":")
    with mlflow.start_run(run_name=f"{summary['model']} {meta['prompt_version']}"):
        mlflow.log_params({
            "provider": provider, "model": model, "prompt_version": meta["prompt_version"],
            "worked_examples": meta["worked_examples"], "repair_attempts": meta["repair_attempts"],
            "reasoning_effort": meta["reasoning_effort"], "test_file_sha": meta["test_sha"],
            "n_tests": summary["n_tests"], "n_invalid": summary["n_invalid"], "commit": meta["commit"],
            "subset": meta.get("subset", False), "note": (meta.get("note") or "")[:250],
            "run_folder": run_dir.name,
        })
        metrics = {k: summary[k] for k in (
            "overall_accuracy", "sql_accuracy", "type_accuracy", "group_accuracy", "safety_failures",
            "repair_rate", "fixed_in_code", "avg_latency_sec", "median_latency_sec", "p90_latency_sec",
            "avg_prompt_tokens", "tokens_total", "n_scored")}
        metrics.update({f"cat {k}": v["accuracy"] for k, v in summary["by_category"].items()})
        mlflow.log_metrics(metrics)
        for name in ("summary.json", "results.jsonl", "meta.json"):
            mlflow.log_artifact(str(run_dir / name))
        run_id = mlflow.active_run().info.run_id
    marker.write_text(run_id, encoding="utf-8")
    return run_id
