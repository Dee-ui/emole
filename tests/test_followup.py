"""Follow-ups: the rewrite sees only the last question, and a failure is never a guess."""
import pytest

from emole.pipeline import followup, llm

FIRST = ("Which African countries grew their economy fastest in 2023 while under 60% of people "
         "had electricity?")
SECOND = "What is the latest life expectancy in Ghana?"


def test_only_the_last_question_is_shown_to_the_model(monkeypatch):
    seen = {}

    def fake_chat(messages, **kwargs):
        seen["last"] = messages[-1]["content"]
        return "What is the latest life expectancy in Kenya?"
    monkeypatch.setattr(llm, "chat", fake_chat)
    assert followup.resolve("and Kenya?", [FIRST, SECOND]) == "What is the latest life expectancy in Kenya?"
    # on 27 and 29 Nov the small local model merged FIRST and SECOND into one question
    assert "electricity" not in seen["last"] and "Ghana" in seen["last"]


def test_a_failed_rewrite_without_a_measure_is_flagged(monkeypatch):
    def timeout(messages, **kwargs):
        raise llm.AllProvidersBusy([{"provider": "gemini:gemini-3.1-flash-lite",
                                     "error": "no answer within 30s or no connection"}])
    monkeypatch.setattr(llm, "chat", timeout)
    with pytest.raises(followup.RewriteFailed):
        followup.resolve("and Kenya?", [SECOND])
    assert followup.resolve("and Kenya's inflation?", [SECOND]) == "and Kenya's inflation?"
    assert followup.resolve("What was Ghana's GDP growth in 2020?", [SECOND]).startswith("What was")
