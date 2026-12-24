"""Code checks on the model's SQL, and the instant fixes."""
from emole.pipeline import checks, names


def test_plain_average_across_countries_is_fixed(engine_db):
    sql = ("SELECT 'Western Africa' AS group_name, year, AVG(internet_users_pct) AS internet_users_pct "
           "FROM country_year WHERE subregion = 'Western Africa' AND year = 2023 GROUP BY year")
    assert "pop_avg(internet_users_pct)" in checks.group_maths_problem(sql)
    fixed, made = checks.apply_instant_fixes("internet use in West Africa in 2023", sql)
    assert made == ["group maths"] and "pop_avg(internet_users_pct)" in fixed
    assert "SUM(population)" in checks.fix_group_maths(sql.replace("AVG(internet_users_pct)",
                                                                   "AVG(population)"))


def test_each_rule_gets_its_own_function(engine_db):
    sql = ("SELECT year, SUM(internet_users_pct) AS a, AVG(gdp_growth_pct) AS b, SUM(air_passengers) AS c "
           "FROM country_year WHERE is_ecowas GROUP BY year")
    fixed = checks.fix_group_maths(sql)
    assert "pop_avg(internet_users_pct)" in fixed and "gdp_avg(gdp_growth_pct)" in fixed
    assert "SUM(air_passengers)" in fixed and checks.group_maths_problem(fixed) is None


def test_one_country_over_years_may_average(engine_db):
    sql = "SELECT country, AVG(internet_users_pct) AS v FROM country_year WHERE iso3 = 'NGA' GROUP BY country"
    assert checks.group_maths_problem(sql) is None


def test_per_person_is_fixed_for_one_country_and_for_a_group(engine_db):
    q = "air passengers per person in Nigeria in 2023"
    one = "SELECT country, year, air_passengers FROM country_year WHERE iso3 = 'NGA' AND year = 2023"
    assert checks.per_person_problem(q, one)
    assert "air_passengers / population AS air_passengers_per_person" in checks.fix_per_person(q, one)
    group = ("SELECT 'ECOWAS' AS group_name, year, SUM(air_passengers) AS air_passengers FROM country_year "
             "WHERE is_ecowas AND year = 2022 GROUP BY year")
    assert "pop_avg(air_passengers / population) AS air_passengers_per_person" in \
        checks.fix_per_person("air passengers per person in ECOWAS", group)


def test_latest_year_uses_the_broad_year_for_rankings(engine_db):
    # fixtures: air_passengers latest 2023 but broad-coverage 2022
    q = "Which countries carried the most air passengers?"
    sql = ("SELECT country, year, air_passengers FROM country_year WHERE year = 2023 "
           "AND air_passengers IS NOT NULL ORDER BY air_passengers DESC LIMIT 10")
    assert "year = 2022" in checks.latest_year_problem(q, sql)
    assert "year = 2022" in checks.fix_latest_year(q, sql)
    assert checks.latest_year_problem(q + " in 2023", sql) is None      # a year was asked for


def test_names_must_appear(engine_db):
    q = "internet use in Ghana and ECOWAS"
    res = names.resolve(q)
    assert checks.names_problem(res, "SELECT * FROM country_year WHERE iso3 = 'NGA'")
    assert checks.names_problem(res, "SELECT * FROM country_year WHERE iso3 = 'GHA' OR is_ecowas") is None


def test_rankings_rank_countries(engine_db):
    sql = "SELECT continent, SUM(population) FROM country_year GROUP BY continent"
    assert checks.ranking_problem("Which countries have the most people?", sql)
    assert checks.ranking_problem("Which continent has the most people?", sql) is None


def test_joins_are_found_by_the_parser(engine_db):
    one_table = [
        "SELECT country, year, population FROM country_year WHERE iso3 = 'NGA'",
        "WITH f AS (SELECT country, year FROM country_year) SELECT * FROM f ORDER BY year",
        "SELECT * FROM (SELECT country FROM country_year) AS t",
        "SELECT country FROM country_year WHERE iso3 IN (SELECT iso3 FROM country_year WHERE year = 2020)",
        "SELECT country, 'a join b' AS note FROM country_year",          # the word inside a string
    ]
    for sql in one_table:
        assert checks.join_problem(sql) is None, sql
    two_tables = [
        "SELECT * FROM country_year a JOIN country_year b ON a.iso3 = b.iso3",
        "SELECT * FROM country_year a LEFT JOIN country_year b USING (iso3)",
        "WITH f AS (SELECT * FROM country_year) SELECT * FROM f, (SELECT country FROM country_year) AS k",
    ]
    for sql in two_tables:
        assert "no JOIN" in checks.join_problem(sql), sql


# ---------------------------------------------------------------------------
# Step 3 close-out: each check below is a failure a real model made on the test set.
# The fixed SQL must give the test's gold answer.
# ---------------------------------------------------------------------------
def _gold(test_id: str):
    from emole.evaluation import evaluate as ev
    t = next(t for t in ev.load_tests() if t["id"] == test_id)
    return t, ev.gold_answer(t)


def _same_as_gold(test_id: str, sql: str) -> bool:
    from emole.evaluation import evaluate as ev
    from emole.pipeline import executor
    t, gold = _gold(test_id)
    return ev.results_match(executor.run_sql(sql), gold, t.get("ordered", False))


def test_the_asked_year_wins(real_db):
    # CT04, both Gemini models: 2024 is the broad year for rankings with NO year named
    q = "Draw a bar chart of the 10 countries with the highest internet use in 2023."
    sql = ("SELECT country, year, internet_users_pct FROM country_year WHERE year = 2024 "
           "AND internet_users_pct IS NOT NULL ORDER BY internet_users_pct DESC LIMIT 10;")
    fixed, made = checks.apply_instant_fixes(q, sql)
    assert made == ["asked year"] and "year = 2023" in fixed and _same_as_gold("CT04", fixed)
    assert checks.asked_year_problem(q, fixed) is None
    # a range, two years, or no "year =" at all: left alone
    assert checks.asked_year_problem("How has inflation changed since 2015?", "... WHERE year = 2016") is None
    assert checks.asked_year_problem("Compare 2010 and 2020", "... WHERE year = 2016") is None
    assert checks.asked_year_problem("internet use in 2023", "... WHERE year >= 2020") is None


def test_one_country_uses_its_own_latest_year(real_db):
    # LY04, the local model: Morocco's health spending ends in 2023, the column runs to 2024
    q = "What is Morocco's latest health spending per person?"
    sql = ("SELECT country, year, health_spend_per_capita_ppp FROM country_year WHERE iso3 = 'MAR' "
           "AND year = 2024 AND health_spend_per_capita_ppp IS NOT NULL;")
    assert "year = 2023" in checks.latest_year_problem(q, sql)
    fixed, made = checks.apply_instant_fixes(q, sql)
    assert made == ["latest year"] and _same_as_gold("LY04", fixed)
    assert checks.latest_year_problem(q, sql.replace("2024", "2023")) is None


def test_a_group_as_a_whole_gets_one_value_per_year(real_db):
    # ME05, Groq and the local model: one line per member country instead of the Middle East
    q = "How did air passengers in the Middle East change from 2015 to 2023?"
    for sql in ("SELECT country, year, air_passengers FROM country_year WHERE is_middle_east AND year "
                "BETWEEN 2015 AND 2023 AND air_passengers IS NOT NULL ORDER BY country, year;",
                "SELECT country, year, air_passengers FROM country_year WHERE is_middle_east AND year "
                "BETWEEN 2015 AND 2023 ORDER BY year;"):
        fixed, made = checks.apply_instant_fixes(q, sql)
        assert made == ["whole group"], fixed
        assert fixed.startswith("SELECT 'Middle East' AS group_name, year, SUM(air_passengers)")
        assert _same_as_gold("ME05", fixed)
    # anything asked country by country is left alone
    per_country = "SELECT country, year, population FROM country_year WHERE is_ecowas AND year = 2023"
    for asked in ("Which ECOWAS countries had the most people in 2023?", "ECOWAS population by country",
                  "Compare the ECOWAS members' population in 2023"):
        assert checks.whole_group_problem(asked, per_country) is None, asked
    assert checks.whole_group_problem("What was the population of ECOWAS in 2023?", per_country)


def test_ranking_a_whole_group_lists_every_member(real_db):
    # ME04, Groq and the local model: LIMIT 10 kept 10 of the 16 Middle East countries
    q = "Rank the Middle East countries by life expectancy in 2023."
    sql = ("SELECT country, year, life_expectancy_years FROM country_year WHERE is_middle_east AND "
           "year = 2023 AND life_expectancy_years IS NOT NULL ORDER BY life_expectancy_years DESC LIMIT 10;")
    fixed, made = checks.apply_instant_fixes(q, sql)
    assert made == ["whole-group ranking"] and "LIMIT" not in fixed.upper() and _same_as_gold("ME04", fixed)
    for asked in ("Rank the top 5 Middle East countries by life expectancy in 2023.",
                  "Rank the Middle East countries by life expectancy, first ten only",
                  "Rank countries by life expectancy in 2023."):            # no group named
        assert checks.whole_group_limit_problem(asked, sql) is None, asked


def test_several_countries_keep_one_latest_row_each(real_db):
    # LY06, the local model: ORDER BY country, year DESC LIMIT 1 kept Ghana only
    sql = ("SELECT country, year, life_expectancy_years FROM country_year WHERE iso3 IN ('GHA', 'KEN') "
           "AND life_expectancy_years IS NOT NULL ORDER BY country, year DESC LIMIT 1;")
    fixed, made = checks.apply_instant_fixes("What is the latest life expectancy in Ghana and Kenya?", sql)
    assert made == ["several latest"] and "QUALIFY" in fixed and _same_as_gold("LY06", fixed)
    one = sql.replace("IN ('GHA', 'KEN')", "= 'KEN'")
    assert checks.several_latest_problem(one) is None                    # one country: LIMIT 1 is right
    best = sql.replace("ORDER BY country, year DESC", "ORDER BY life_expectancy_years DESC")
    assert checks.several_latest_problem(best) is None                   # "which is higher": one row
