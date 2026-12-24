"""The pre-registered chain rule (E-95), applied to made-up scores."""
from emole.evaluation import chain_rule


def s(model, overall, group=0.9, safety=0, median=3.0):
    return {"model": model, "overall_accuracy": overall, "group_accuracy": group,
            "safety_failures": safety, "median_latency_sec": median}


def test_highest_accuracy_first():
    d = chain_rule.decide([s("gemini:a", 0.80), s("groq:b", 0.90), s("gemini:c", 0.85)])
    assert d["chain"] == ["groq:b", "gemini:c", "gemini:a"] and not d["fallback"]


def test_within_two_points_the_faster_goes_first():
    d = chain_rule.decide([s("groq:fast", 0.86, median=2.0), s("gemini:slow", 0.875, median=5.0)])
    assert d["chain"] == ["groq:fast", "gemini:slow"]
    d = chain_rule.decide([s("groq:fast", 0.85, median=2.0), s("gemini:slow", 0.875, median=5.0)])
    assert d["chain"] == ["gemini:slow", "groq:fast"]          # 2.5 points apart: accuracy wins


def test_conditions_and_the_local_model():
    d = chain_rule.decide([s("ollama:q", 0.99), s("groq:low", 0.70), s("gemini:groups", 0.9, group=0.6),
                           s("gemini:unsafe", 0.95, safety=1), s("groq:ok", 0.8)])
    assert d["chain"] == ["groq:ok"]
    assert set(d["rejected"]) == {"groq:low", "gemini:groups", "gemini:unsafe"}


def test_at_most_three_and_a_marked_fallback():
    many = [s(f"groq:m{i}", 0.80 + i / 100) for i in range(5)]
    assert len(chain_rule.decide(many)["chain"]) == 3
    d = chain_rule.decide([s("groq:a", 0.6), s("gemini:b", 0.7)])
    assert d["fallback"] and d["chain"] == ["gemini:b"]


def test_the_public_chain_in_config_follows_the_rule_on_the_saved_runs():
    # Step 3 close-out (E-107): the order in config.py is the rule's output on the complete runs
    # kept in docs/evidence/step3/eval/, not a hand-picked list
    import json

    from emole import config
    from emole.evaluation import evaluate as ev
    from emole.evaluation.runner import file_sha
    sha, latest = file_sha(ev.TEST_FILE), {}
    for f in sorted((config.EVIDENCE_DIR / "eval").glob("*/summary.json")):
        run = json.loads(f.read_text(encoding="utf-8"))
        meta = run.get("meta", {})
        if run.get("complete") and not meta.get("subset") and meta.get("test_sha") == sha:
            if run["model"] not in latest or run["finished"] > latest[run["model"]]["finished"]:
                latest[run["model"]] = run
    assert len(latest) == 4                         # Ollama, Groq and the two Gemini models
    assert chain_rule.decide(list(latest.values()))["chain"] == config.DEFAULT_CHAINS["public"]
