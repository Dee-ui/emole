"""Follow-ups: the rewrite sees only the last question, a failure is never a guess, and a
plain change of country is done in code."""
import pytest

from emole.pipeline import followup, llm

FIRST = ("Which African countries grew their economy fastest in 2023 while under 60% of people "
         "had electricity?")
SECOND = "What is the latest life expectancy in Ghana?"


def _no_model(messages, **kwargs):
    raise AssertionError("a plain change of country must not call a model")


def test_only_the_last_question_is_shown_to_the_model(real_db, monkeypatch):
    seen = {}

    def fake_chat(messages, **kwargs):
        seen["last"] = messages[-1]["content"]
        return "What is the latest life expectancy in the European Union?"
    monkeypatch.setattr(llm, "chat", fake_chat)
    out = followup.resolve("and the EU?", [FIRST, SECOND])
    assert out == "What is the latest life expectancy in the European Union?"
    # on 27 and 29 Nov the small local model merged FIRST and SECOND into one question
    assert "electricity" not in seen["last"] and "Ghana" in seen["last"]


def test_a_failed_rewrite_without_a_measure_is_flagged(real_db, monkeypatch):
    def timeout(messages, **kwargs):
        raise llm.AllProvidersBusy([{"provider": "gemini:gemini-3.1-flash-lite",
                                     "error": "no answer within 30s or no connection"}])
    monkeypatch.setattr(llm, "chat", timeout)
    with pytest.raises(followup.RewriteFailed):
        followup.resolve("and the EU?", [SECOND])
    assert followup.resolve("and Kenya's inflation?", [SECOND]) == "and Kenya's inflation?"
    assert followup.resolve("What was Ghana's GDP growth in 2020?", [SECOND]).startswith("What was")


def test_a_new_country_is_swapped_in_code(real_db, monkeypatch):
    monkeypatch.setattr(llm, "chat", _no_model)
    # FU03: on 4 Dec 2026 the local model read this as "Ghana and Kenya"
    assert followup.resolve("and Kenya?", [SECOND]) == "What is the latest life expectancy in Kenya?"
    assert (followup.resolve("what about Senegal?", ["What was Ghana's population in 2023?"])
            == "What was Senegal's population in 2023?")
    assert (followup.resolve("same for Egypt", ["Show Nigeria's GDP growth from 2015 to 2020."])
            == "Show Egypt's GDP growth from 2015 to 2020.")


def test_the_swap_stays_out_of_anything_more(real_db):
    one = "What was Ghana's population in 2023?"
    assert followup.swap_country("and in 2024?", one) is None                 # a year, not a place
    assert followup.swap_country("and Kenya's inflation?", one) is None       # a new measure too
    assert followup.swap_country("and the EU?", one) is None                  # a group, not a country
    assert followup.swap_country("and Kenya?", "Compare Ghana and Nigeria in 2023") is None
    assert followup.swap_country("and Kenya too?", one) is None
