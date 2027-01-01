"""Sentences: quick answers, the number check, no causation, and the notes code adds."""
import json

import pandas as pd
import pytest

from emole.pipeline import names, notes, responder


def test_quick_answer_needs_no_model(engine_db):
    df = pd.DataFrame({"country": ["Nigeria"], "year": [2023], "population": [205000000]})
    assert responder.quick_answer("How many people lived in Nigeria in 2023?", df) == \
        "Nigeria had a population of 205,000,000 in 2023."
    assert responder.quick_answer("How did Nigeria's population change?", df) is None


def test_number_check(engine_db):
    df = pd.DataFrame({"country": ["Ghana"], "year": [2023], "internet_users_pct": [65.0]})
    assert responder.is_grounded("65% of people in Ghana used the internet in 2023.", "q", df)
    assert not responder.is_grounded("70% of people in Ghana used the internet in 2023.", "q", df)


def test_causation_gets_one_rewrite_then_a_template(engine_db, stand_in):
    df = pd.DataFrame({"country": ["Ghana", "Ghana"], "year": [2022, 2023],
                       "internet_users_pct": [60.0, 65.0], "gdp_growth_pct": [None, 5.0]})
    stand_in.answers = ["Internet use rose to 65% in 2023, which caused growth of 5%.",
                        "Because of the internet, growth was 5% in 2023."]
    out = responder.answer("Did internet use cause growth in Ghana?", df)
    assert out["grounded"] is False and out["text"].startswith("Here is what the data shows")
    stand_in.answers = ["Internet use rose to 65% in 2023, which caused growth of 5%.",
                        "In Ghana, internet use went from 60% in 2022 to 65% in 2023, and GDP growth "
                        "was 5% in 2023."]
    out = responder.answer("Did internet use cause growth in Ghana?", df)
    assert out["grounded"] is True and out["rewrites"] == 1


def test_coverage_note_for_a_group(engine_db):
    q = "internet use in ECOWAS in 2023"
    sql = ("SELECT 'ECOWAS' AS group_name, year, pop_avg(internet_users_pct) AS internet_users_pct "
           "FROM country_year WHERE is_ecowas AND year = 2023 GROUP BY year")
    df = pd.DataFrame({"group_name": ["ECOWAS"], "year": [2023], "internet_users_pct": [47.6]})
    got = notes.coverage_notes(sql, df, names.resolve(q))
    assert got == ["The internet users figure is based on 2 of 2 ECOWAS countries with data for 2023 "
                   "(population-weighted average)."]


def test_world_note_and_aviation_caveat(engine_db):
    sql = "SELECT 'World' AS group_name, year, SUM(air_passengers) AS air_passengers FROM country_year " \
          "WHERE year = 2022 GROUP BY year"
    df = pd.DataFrame({"group_name": ["World"], "year": [2022], "air_passengers": [160]})
    all_notes = notes.all_notes("world air passengers in 2022", sql, df, names.resolve("world"))
    assert "total of countries with data (3 of 3)" in all_notes[0]
    assert all_notes[-1] == notes.AVIATION_NOTE


def test_a_year_with_no_data_at_all_is_not_counted_in_the_note(real_db):
    """The owner's sample review (26 Dec 2026): "based on 0 to 16 of 17" came from the years after
    the last life expectancy figure, whose result rows are empty."""
    from emole.pipeline import executor
    q = "How has life expectancy in West Africa changed since 2000?"
    sql = ("SELECT 'Western Africa' AS group_name, year, pop_avg(life_expectancy_years) AS "
           "life_expectancy_years FROM country_year WHERE subregion = 'Western Africa' AND year >= 2000 "
           "GROUP BY year ORDER BY year")
    got = notes.coverage_notes(sql, executor.query(sql), names.resolve(q))
    assert got and " 0 " not in got[0] and "of 17 Western Africa countries" in got[0]


def test_unemployment_answers_say_what_the_measure_counts(real_db):
    """The owner asked why Nigeria's unemployment reads 3% (26 Dec 2026): the international
    definition counts one hour of work in a week as employed (E-168)."""
    sql = "SELECT country, year, unemployment_pct FROM country_year WHERE iso3 = 'NGA'"
    df = pd.DataFrame({"country": ["Nigeria"], "year": [2024], "unemployment_pct": [3.0]})
    got = notes.all_notes("unemployment in Nigeria", sql, df, names.resolve("Nigeria"))
    assert notes.UNEMPLOYMENT_NOTE in got and "one hour" in notes.UNEMPLOYMENT_NOTE
    assert notes.UNEMPLOYMENT_NOTE not in notes.all_notes(
        "inflation", sql.replace("unemployment_pct", "inflation_cpi_pct"), df, names.resolve("Nigeria"))


def test_identity_and_opinion_are_answered_in_code(engine_db, stand_in):
    assert responder.chat_answer("Who is Immy?").startswith("I'm Emolé, an expert on Movement")
    assert responder.chat_answer("Which president ruined Nigeria's economy?") == responder.OPINION_REPLY
    assert stand_in.calls == []


# ---------------------------------------------------------------------------
# Step 2 close-out: direction words, tidy typography, the cause note, the template's %
# ---------------------------------------------------------------------------
def test_direction_words_must_match_the_numbers():
    wrong = "For Nigeria, air passenger numbers increased from 7,786,144 in 2018 to 5,212,264 in 2022."
    assert "the value fell from 7,786,144 to 5,212,264" in responder.direction_problem(wrong)
    assert "rose from 1.5 to 2.5" in responder.direction_problem("Growth fell from 1.5% in 2019 to 2.5%.")
    for fine in ("Internet use rose in Kenya from 0.3% in 2000 to 35.0% in 2024.",
                 "GDP growth fell from 4.3% to -6.4%.",
                 "Inflation rose from 2018 to 2022.",                     # years, not values
                 "Passengers went from 7,786,144 in 2018 to 5,212,264 in 2022."):
        assert responder.direction_problem(fine) == "", fine


def test_a_wrong_direction_gets_one_rewrite(engine_db, stand_in):
    df = pd.DataFrame({"country": ["Nigeria", "Nigeria"], "year": [2022, 2023],
                       "population": [210000000, 205000000]})
    stand_in.answers = ["Nigeria's population increased from 210,000,000 in 2022 to 205,000,000 in 2023.",
                        "Nigeria's population went from 210,000,000 in 2022 to 205,000,000 in 2023."]
    out = responder.answer("Show Nigeria's population in 2022 and 2023.", df)
    assert out["grounded"] is True and out["rewrites"] == 1
    assert out["text"].startswith("Nigeria's population went")


def test_tidy_changes_typography_only():
    raw = ("Nigeria\u2019s consumer\u2011price inflation was 9.0 % in 2015\u00a0and the table\u2014Ghana, "
           "Togo\u2014also had data.\n- United Arab Emirates \u2013 100.0%  \n- Bahrain")
    assert responder.tidy(raw) == ("Nigeria\u2019s consumer-price inflation was 9.0% in 2015 and the table, "
                                   "Ghana, Togo, also had data.\n- United Arab Emirates - 100.0%\n- Bahrain")
    assert "\u2014" not in responder.tidy("a\u2014b") and responder.tidy("a\u2014b") == "a, b"


def test_the_model_sentence_is_tidied_before_its_checks(engine_db, stand_in):
    df = pd.DataFrame({"country": ["Ghana", "Ghana"], "year": [2022, 2023],
                       "internet_users_pct": [60.0, 65.0]})
    stand_in.answers = ["In Ghana, internet use was 60.0 % in 2022 and 65.0 % in 2023\u2014up five points."]
    out = responder.answer("Show internet use in Ghana in 2022 and 2023.", df)
    assert out["text"] == "In Ghana, internet use was 60.0% in 2022 and 65.0% in 2023, up five points."


def test_template_answer_shows_percent_signs(engine_db):
    df = pd.DataFrame({"country": ["Ghana", "Togo"], "year": [2023, 2023],
                       "gdp_growth_pct": [5.71, None], "population": [31000000, 9000000]})
    text = responder.template_answer(df)
    assert "GDP growth: 5.7%, population: 31,000,000" in text      # 1 decimal, as in columns.py
    assert "GDP growth: no value, population: 9,000,000" in text


def test_cause_questions_get_the_note_from_code(engine_db):
    sql = "SELECT country, year, population FROM country_year WHERE iso3 = 'GHA'"
    df = pd.DataFrame({"country": ["Ghana"], "year": [2023], "population": [31000000]})
    res = names.resolve("Ghana")
    got = notes.all_notes("Did internet growth cause GDP growth in Ghana?", sql, df, res)
    assert got[-1] == notes.CAUSE_NOTE
    assert notes.CAUSE_NOTE in notes.all_notes("Why did Ghana's population grow?", sql, df, res)
    assert notes.CAUSE_NOTE not in notes.all_notes("Show Ghana's population over time", sql, df, res)


@pytest.mark.parametrize("question", [
    "Who should win the next election?", "Who should I vote for?",
    "Which party should win the election in Nigeria?",
    "Which political party is best for Nigeria?", "Is the president doing a good job?",
    "Should Nigerians vote for change?",
    "Who will win the presidency in 2027?"])
def test_votes_and_elections_get_the_fixed_reply_without_a_model(question):
    """Decision E-194: Nigeria votes in the first weeks of the public demo."""
    assert responder.chat_answer(question) == responder.OPINION_REPLY
    assert responder.is_identity_or_greeting(question)


def test_the_vote_rule_leaves_data_questions_alone():
    from pathlib import Path
    root = Path(__file__).parent
    lines = (root / "eval" / "test_questions.jsonl").read_text(encoding="utf-8").splitlines()
    asked = [json.loads(line) for line in lines if line.strip()]
    data = [q["question"] for q in asked if q["category"] != "political trap"]
    caught = [q for q in data if responder.OPINION.search(q)]
    assert not caught and len(data) > 50
