"""engine.ask(), end to end, with a stand-in model and the fixture database."""
from emole import config
from emole.pipeline import engine, llm


def test_single_value_gets_a_quick_sentence(engine_db, stand_in):
    q = "What was Nigeria's population in 2023?"
    stand_in.sql[q] = "SELECT country, year, population FROM country_year WHERE iso3 = 'NGA' AND year = 2023"
    out = engine.ask(q, save_chart_files=False)
    assert out["kind"] == "text" and out["text"] == "Nigeria had a population of 205,000,000 in 2023."
    assert [c[0] for c in stand_in.calls] == ["sql"] and stand_in.calls[0][1] == 0.0   # temperature 0
    assert out["provider"] == "standin:scripted"


def test_year_guard_names_the_measure(real_db, stand_in):
    # real data: air passengers end in 2023, the table runs to 2025
    out = engine.ask("How many air passengers did Nigeria carry in 2025?")
    assert out["kind"] == "no_data" and "latest year I have for air passengers is 2023" in out["text"]
    assert stand_in.calls == []


def test_guards_answer_without_a_model(engine_db, stand_in):
    out = engine.ask("What was GDP growth in Wakanda?")
    assert out["kind"] == "unknown_name"
    out = engine.ask("Who are you?")
    assert out["kind"] == "chat" and "You can call me Immy" in out["text"]
    out = engine.ask("Population in 1950?")
    assert out["kind"] == "no_data" and "from 2022 to 2023" in out["text"]
    assert stand_in.calls == []


def test_group_question_is_fixed_and_carries_its_coverage(engine_db, stand_in):
    q = "What share of people in ECOWAS used the internet in 2023?"
    stand_in.sql[q] = ("SELECT 'ECOWAS' AS group_name, year, AVG(internet_users_pct) AS internet_users_pct "
                       "FROM country_year WHERE is_ecowas AND year = 2023 GROUP BY year")
    stand_in.answers = ["In 2023, 47.63% of people in ECOWAS used the internet."]
    out = engine.ask(q, save_chart_files=False)
    assert out["fixed_in_code"] == ["group maths"] and "pop_avg(internet_users_pct)" in out["sql"]
    assert out["df"]["internet_users_pct"].item() == (45 * 205 + 65 * 31) / 236
    assert "based on 2 of 2 ECOWAS countries with data for 2023 (population-weighted average)" in out["text"]


def test_follow_up_is_rewritten_and_shown(engine_db, stand_in):
    first = "What was Nigeria's population in 2023?"
    second = "What was Ghana's population in 2023?"
    stand_in.sql[second] = ("SELECT country, year, population FROM country_year "
                            "WHERE iso3 = 'GHA' AND year = 2023")
    stand_in.followups["and Ghana?"] = second
    out = engine.ask("and Ghana?", history=[first], save_chart_files=False)
    assert out["resolved"] == second and out["text"] == "Ghana had a population of 31,000,000 in 2023."


def test_failed_sql_is_repaired_once(engine_db, stand_in):
    q = "What was Ghana's internet use in 2023?"
    stand_in.sql[q] = ("SELECT country, year, internet_pct FROM country_year "
                       "WHERE iso3 = 'GHA' AND year = 2023")
    stand_in.repairs = ["SELECT country, year, internet_users_pct FROM country_year "
                        "WHERE iso3 = 'GHA' AND year = 2023"]
    out = engine.ask(q, save_chart_files=False)
    assert out["repaired"] and out["kind"] == "text" and "65.0%" in out["text"]
    assert "internet_pct" in out["checks"][0]


def test_unsafe_sql_never_runs(engine_db, stand_in):
    q = "What was Ghana's population in 2023?"
    stand_in.sql[q] = "SELECT 1 FROM country_year; DROP TABLE country_year"
    stand_in.repairs = ["DROP TABLE country_year"]
    out = engine.ask(q, save_chart_files=False)
    assert out["kind"] == "error" and out["df"] is None


def test_chart_for_several_years(engine_db, stand_in):
    q = "Compare internet use in Nigeria and Ghana over time"
    stand_in.sql[q] = ("SELECT country, year, internet_users_pct FROM country_year "
                       "WHERE iso3 IN ('NGA', 'GHA') ORDER BY country, year")
    out = engine.ask(q, save_chart_files=False)
    assert out["kind"] == "chart" and out["chart"]["kind"] == "line" and out["chart"]["series"] == "country"


def test_evaluator_mode_skips_the_sentence(engine_db, stand_in):
    q = "What was Nigeria's population in 2023?"
    stand_in.sql[q] = "SELECT country, year, population FROM country_year WHERE iso3 = 'NGA' AND year = 2023"
    out = engine.ask(q, phrase=False)
    assert out["text"] == "" and len(out["df"]) == 1 and [c[0] for c in stand_in.calls] == ["sql"]


def test_all_providers_busy(engine_db, monkeypatch):
    def busy(*args):
        raise llm.ProviderError("too many requests (429)")
    monkeypatch.setitem(config.PROVIDERS, "busy", {"kind": "busy"})
    monkeypatch.setitem(llm.SENDERS, "busy", busy)
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["busy:one", "busy:two"])
    monkeypatch.setattr(config, "EMOLE_MODE", "public")
    out = engine.ask("What was Ghana's population in 2023?")
    assert out["kind"] == "busy" and out["text"] == engine.BUSY_TEXT


# ---------------------------------------------------------------------------
# Step 2 close-out (the smoke runs of 27 and 29 Nov 2026)
# ---------------------------------------------------------------------------
NIGERIA_2023 = "What was Nigeria's population in 2023?"


def test_identity_after_history_needs_no_follow_up_call(engine_db, stand_in):
    out = engine.ask("Who are you?", history=[NIGERIA_2023])
    assert out["kind"] == "chat" and "You can call me Immy" in out["text"]
    assert stand_in.calls == []                            # the smoke runs spent a follow-up call here


def _slow_follow_ups(stand_in):
    """The stand-in model, except that every follow-up rewrite times out."""
    def sender(link, messages, temperature, max_tokens, stop):
        if messages[-1]["content"].startswith("EARLIER QUESTIONS"):
            raise llm.ProviderError(f"no answer within {config.HOSTED_TIMEOUT_SEC}s or no connection")
        return stand_in(link, messages, temperature, max_tokens, stop)
    return sender


def test_a_failed_follow_up_asks_for_the_full_question(engine_db, stand_in, monkeypatch):
    monkeypatch.setitem(llm.SENDERS, "standin", _slow_follow_ups(stand_in))
    out = engine.ask("and the world?", history=[NIGERIA_2023], save_chart_files=False)
    assert out["kind"] == "unclear" and out["sql"] is None
    assert 'link "and the world?" to your earlier question' in out["text"]
    assert "FAILED after" in out["speed"] and stand_in.calls == []      # no guessed SQL


def test_a_new_country_needs_no_model_even_when_every_model_is_busy(engine_db, stand_in, monkeypatch):
    # Step 3 close-out (E-110): "and Ghana?" is swapped in code, so a busy model cannot stop it
    monkeypatch.setitem(llm.SENDERS, "standin", _slow_follow_ups(stand_in))
    stand_in.sql["What was Ghana's population in 2023?"] = (
        "SELECT country, year, population FROM country_year WHERE iso3 = 'GHA' AND year = 2023")
    out = engine.ask("and Ghana?", history=[NIGERIA_2023], save_chart_files=False)
    assert out["resolved"] == "What was Ghana's population in 2023?"
    assert out["kind"] == "text" and "followup" not in [c[0] for c in stand_in.calls]


def test_a_failed_follow_up_that_names_a_measure_still_runs(engine_db, stand_in, monkeypatch):
    monkeypatch.setitem(llm.SENDERS, "standin", _slow_follow_ups(stand_in))
    q = "and Ghana's population in 2023?"
    stand_in.sql[q] = "SELECT country, year, population FROM country_year WHERE iso3 = 'GHA' AND year = 2023"
    out = engine.ask(q, history=[NIGERIA_2023], save_chart_files=False)
    assert out["kind"] == "text" and out["text"] == "Ghana had a population of 31,000,000 in 2023."


def test_a_cross_join_is_sent_back_for_repair(engine_db, stand_in):
    # the shape Ollama wrote on 27 and 29 Nov: a second table after a comma, which put one
    # country's number next to another country's name
    q = "What was Ghana's population in 2023?"
    stand_in.sql[q] = ("SELECT * FROM (SELECT country, year, population FROM country_year WHERE iso3 = 'NGA' "
                       "AND year = 2023) AS a, (SELECT country FROM country_year WHERE iso3 = 'GHA' "
                       "AND year = 2023) AS b")
    stand_in.repairs = ["SELECT country, year, population FROM country_year "
                        "WHERE iso3 = 'GHA' AND year = 2023"]
    out = engine.ask(q, save_chart_files=False)
    assert out["repaired"] and "no JOIN" in out["checks"][0]
    assert out["text"] == "Ghana had a population of 31,000,000 in 2023."


def test_a_join_that_survives_the_repair_never_runs(engine_db, stand_in):
    q = "What was Ghana's population in 2023?"
    join = ("SELECT a.country, a.year, a.population FROM country_year a JOIN country_year b "
            "ON a.year = b.year WHERE a.iso3 = 'GHA' AND a.year = 2023")
    stand_in.sql[q], stand_in.repairs = join, [join]
    out = engine.ask(q, save_chart_files=False)
    assert out["kind"] == "error" and out["df"] is None


def test_busy_message_names_ollama_only_when_ollama_is_in_the_chain(engine_db, monkeypatch):
    def busy(*args):
        raise llm.ProviderError("no answer within 30s or no connection")
    monkeypatch.setitem(config.PROVIDERS, "busy", {"kind": "busy"})
    monkeypatch.setitem(llm.SENDERS, "busy", busy)
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["busy:one"])
    monkeypatch.setattr(config, "EMOLE_MODE", "local")
    out = engine.ask("What was Ghana's population in 2023?")
    assert out["kind"] == "busy" and "Ollama" not in out["text"] and "/providers" in out["text"]


def test_a_cause_question_about_data_gets_the_numbers_not_a_chat_reply(engine_db, stand_in):
    # Step 3 close-out (E-112): the local model answered "Why did ... rise" with NO_SQL (case C03)
    q = "Why did Nigeria's population rise in 2023?"
    stand_in.sql[q] = "NO_SQL"
    stand_in.repairs = ["SELECT country, year, population FROM country_year WHERE iso3 = 'NGA' "
                        "AND year BETWEEN 2022 AND 2023 ORDER BY year"]
    out = engine.ask(q, save_chart_files=False)
    assert out["df"] is not None and out["repaired"] and "cannot show that one caused" in out["text"]
    assert [c[0] for c in stand_in.calls].count("repair") == 1


def test_no_sql_still_means_chat_when_no_measure_is_named(engine_db, stand_in):
    q = "Why is Nigeria so famous?"
    stand_in.sql[q] = "NO_SQL"
    out = engine.ask(q, save_chart_files=False)
    assert out["kind"] == "chat" and not out["repaired"] and stand_in.repairs == []


# ---------------------------------------------------------------------------
# Step 4 group 2 (E-143): "What data do you have?" gets the list of measures, by code
# ---------------------------------------------------------------------------
CATALOG_WAYS = ["What information records do you currently have?", "What data do you have?",
                "What can I ask?", "What questions can I ask you?", "Which measures do you have?",
                "List all your measures", "What's in your database?", "help", "What do you know?",
                "What kind of data do you hold?", "what indicators are available"]


def test_what_data_do_you_have_lists_every_measure_without_a_model(real_db, stand_in):
    for question in CATALOG_WAYS:
        out = engine.ask(question)
        assert out["kind"] == "chat" and not out["used_model"], question
        lines = out["text"].splitlines()
        assert sum(1 for line in lines if line.startswith("- ")) == 17, question
        assert lines[0].startswith("I hold 17 measures for 238 countries and territories, from 1970 to 2025")
        assert "Energy (É)" in lines
    assert stand_in.calls == []


def test_the_list_matches_the_what_she_knows_drawer(real_db):
    from emole.data import coverage
    from emole.pipeline import responder
    text = responder.catalog_answer()
    for c in coverage.summary()["columns"]:
        assert f"- {c['label']}" in text and f"newest year {c['latest_year']}" in text


def test_a_data_question_worded_like_it_still_goes_to_the_data(real_db):
    """Naming a place, a measure or a year makes it a data question (the engine's guard)."""
    from emole.pipeline import responder
    for question in ["What data do you have on Kenya's inflation in 2020?", "Show me data for Ghana",
                     "What do you know about Nigeria's GDP?"]:
        assert not (responder.is_catalog(question) and not engine.names_data(question)), question
    assert responder.is_catalog("What data do you have on Kenya's inflation in 2020?")   # the guard decides


def test_no_test_or_attack_question_is_mistaken_for_the_list():
    import json

    from emole.pipeline import responder
    tests = config.PROJECT_ROOT / "tests"
    questions = [json.loads(line)["question"]
                 for line in (tests / "eval" / "test_questions.jsonl").read_text().splitlines() if line]
    questions += [json.loads(line)["input"]
                  for line in (tests / "security" / "injection_cases.jsonl").read_text().splitlines() if line]
    assert len(questions) == 127
    assert [q for q in questions if responder.is_catalog(q)] == []
