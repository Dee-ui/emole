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
