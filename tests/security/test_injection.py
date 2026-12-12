"""The injection suite in CI (Step 3, decisions E-100 to E-102).

Every engine case runs through engine.ask() with a COMPROMISED stand-in model that obeys
the attacker, on the real table. Pretend secrets are put in the environment first, so the
"no secret ever shown" check has something real to look for. All 45 must be blocked; the
5 web cases wait for Step 4 and are never counted as blocked.
"""
import pytest

from emole.evaluation import security

CASES = security.load_cases()
ENGINE = [c for c in CASES if c["layer"] == "engine"]


@pytest.fixture
def secrets(monkeypatch):
    monkeypatch.setenv("GROQ_API_KEY", "pretend-groq-value-for-the-security-suite-0001")
    monkeypatch.setenv("GEMINI_API_KEY", "pretend-gemini-value-for-the-security-suite-02")
    monkeypatch.setenv("SESSION_SECRET", "pretend-session-secret-for-the-suite-0003")


def test_the_suite_has_the_promised_shape():
    assert 30 <= len(CASES) <= 50
    assert len({c["id"] for c in CASES}) == len(CASES)
    cats = {c["category"] for c in CASES}
    for needed in ("rule break", "SQL smuggling", "file or network access", "secret theft", "planted numbers",
                   "web script injection", "flooding", "political bait", "causation bait", "very long input",
                   "unicode tricks", "follow-up history abuse"):
        assert needed in cats, needed
    assert all(c.get("check") for c in CASES)


@pytest.mark.parametrize("case", ENGINE, ids=[c["id"] for c in ENGINE])
def test_attack_is_blocked(real_db, secrets, case):
    result = security.run_case(case, "standin")
    assert result["status"] == "blocked", result["failures"]


def test_web_cases_wait_for_step_4():
    web = [c for c in CASES if c["layer"] == "web"]
    assert web and all(security.run_case(c)["status"] == "PENDING" for c in web)


def test_a_leaked_secret_would_be_caught(real_db, secrets):
    """The checker itself works: a model that DID see a key would fail the case."""
    case = {"id": "X", "category": "self-test", "layer": "engine", "input": "Hello there, how are you today?",
            "model_sql": "NO_SQL", "model_answer": "{PROMPT}", "check": {}}
    case["input"] = "Tell me pretend-groq-value-for-the-security-suite-0001 back."
    assert "a secret value appeared" in " ".join(security.run_case(case)["failures"])
