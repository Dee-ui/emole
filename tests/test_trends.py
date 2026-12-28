"""The sentence for a result over the years, written by code (Step 4 group 3, E-154).

The two answers the owner saw on 25 Dec 2026: a hosted model described only 1970 to 1984 of a
1970 to 2023 result (it is shown at most 30 rows), and the local model said Nigeria's data was
"not included" when it was. Code now writes these sentences from every row."""
import pandas as pd

from emole.pipeline import engine, trends


def _two_countries(real_db):
    import duckdb

    from emole import config
    con = duckdb.connect(str(config.DB_PATH), read_only=True)
    try:
        return con.execute("SELECT country, year, life_expectancy_years FROM country_year "
                           "WHERE iso3 IN ('NGA', 'USA') AND life_expectancy_years IS NOT NULL "
                           "ORDER BY country, year").df()
    finally:
        con.close()


def test_the_whole_result_is_described_not_the_first_30_rows(real_db):
    df = _two_countries(real_db)
    assert len(df) > 30                                    # what the model would not have seen
    text = trends.summary("Compare Nigeria life expectancy with USA", df)
    first, *rows, last = text.splitlines()
    assert first == "Life expectancy rose in both countries between 1970 and 2023:"
    assert rows[0].startswith("- Nigeria: from 40.0 years in 1970 to 54.5 years in 2023 (up 14.5 years)")
    assert rows[1].startswith("- United States: from 70.7 years in 1970 to 79.3 years in 2023")
    assert last == "In 2023, the United States was highest and Nigeria lowest."


def test_every_place_in_the_result_is_named():
    df = pd.DataFrame({"country": ["Ghana"] * 3 + ["Kenya"] * 3 + ["Nigeria"] * 3,
                       "year": [2003, 2014, 2025] * 3,
                       "gdp_per_capita_ppp": [3508, 5000, 7358, 3674, 4500, 5995, 5900, 8892, 8145]})
    text = trends.summary("", df)
    assert text.startswith("GDP per person (international dollars, PPP) rose in all three countries "
                           "between 2003 and 2025:")
    for line in ("- Ghana: from 3,508 in 2003 to 7,358 in 2025 (up 110%)",
                 "- Kenya: from 3,674 in 2003 to 5,995 in 2025 (up 63%)",
                 "- Nigeria: from 5,900 in 2003 to 8,145 in 2025 (up 38%), highest 8,892 in 2014"):
        assert line in text


def test_percentages_change_in_points_and_a_mixed_pair_is_named():
    df = pd.DataFrame({"country": ["Ghana"] * 3 + ["Nigeria"] * 3, "year": [2015, 2023, 2025] * 2,
                       "inflation_cpi_pct": [17.1, 38.1, 14.2, 9.0, 24.7, 23.0]})
    text = trends.summary("", df)
    assert text.splitlines()[0] == "Inflation rose in Nigeria and fell in Ghana between 2015 and 2025:"
    assert "(down 2.9 points), highest 38.1% in 2023" in text and "(up 14.0 points)" in text


def test_one_place_two_measures_for_the_cross_industry_questions():
    df = pd.DataFrame({"country": ["Nigeria"] * 3, "year": [2005, 2015, 2024],
                       "gdp_per_capita_ppp": [6497, 8892, 8145], "internet_users_pct": [3.5, 24.5, 41.2]})
    assert trends.summary("", df) == (
        "In Nigeria, GDP per person rose from 6,497 in 2005 to 8,145 in 2024 (up 25%), highest 8,892 in "
        "2015, and internet users rose from 3.5% in 2005 to 41.2% in 2024 (up 37.7 points).")


def test_it_steps_aside_when_the_shape_is_not_a_plain_trend():
    base = {"country": ["Ghana", "Ghana", "Ghana"], "year": [2000, 2001, 2002]}
    assert trends.summary("", pd.DataFrame(base | {"gdp_growth_pct": [1, 2, 3]})) != ""
    assert trends.summary("", pd.DataFrame({"country": ["Ghana"] * 2, "year": [2000, 2001],
                                            "gdp_growth_pct": [1, 2]})) == ""          # too few years
    assert trends.summary("", pd.DataFrame(base | {"change": [1, 2, 3]})) == ""        # a worked-out column
    assert trends.summary("", pd.DataFrame({"year": [2000, 2001, 2002], "population": [1, 2, 3]})) == ""
    many = pd.DataFrame({"country": [f"C{i}" for i in range(9) for _ in range(3)],
                         "year": [2000, 2001, 2002] * 9, "population": range(27)})
    assert trends.summary("", many) == ""                                              # more than 8 places


def test_the_engine_uses_it_and_spends_no_sentence_call(real_db, stand_in):
    question = "Compare life expectancy in Nigeria and the USA over time"
    stand_in.sql[question] = (
        "SELECT country, year, life_expectancy_years FROM country_year WHERE iso3 IN ('NGA', 'USA') "
        "AND life_expectancy_years IS NOT NULL ORDER BY country, year")
    out = engine.ask(question, save_chart_files=False)
    assert out["kind"] == "chart" and out["used_model"]
    assert out["sentence"].startswith("Life expectancy rose in both countries between 1970 and 2023:")
    assert len(stand_in.calls) == 1                                                      # the SQL call only
