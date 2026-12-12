"""The executor's new layers (Step 3, E-101): the query's shape, the function allowlist,
the timeout and the memory cap, each tested on its own."""
import duckdb
import pytest

from emole import config
from emole.pipeline import executor

GOOD = [
    "SELECT country, year, population FROM country_year WHERE iso3 = 'NGA' AND year = 2023",
    "SELECT 'ECOWAS' AS group_name, year, SUM(population) AS population FROM country_year WHERE is_ecowas "
    "AND year = 2025 GROUP BY year",
    "SELECT country, MIN(year) AS first_year, COUNT(*) AS years FROM country_year WHERE iso3 = 'GHA' "
    "GROUP BY country",
    "WITH f AS (SELECT country, year, gdp_growth_pct FROM country_year WHERE iso3 = 'KEN') "
    "SELECT year, gdp_growth_pct, gdp_growth_pct - lag(gdp_growth_pct) OVER (ORDER BY year) AS change FROM f",
    "SELECT country, arg_max(population, year) FILTER (WHERE population IS NOT NULL) AS population "
    "FROM country_year WHERE iso3 IN ('NGA', 'GHA') GROUP BY country",
    "SELECT country, NULL AS note FROM country_year WHERE iso3 = 'NGA' LIMIT 1",
]
BAD = {
    "SELECT * FROM information_schema.tables": "information_schema.tables",
    "SELECT * FROM duckdb_databases": "duckdb_databases",
    "SELECT count(*) AS n FROM range(1000000000000)": "range()",
    "WITH RECURSIVE r(n) AS (SELECT 1 UNION ALL SELECT n + 1 FROM r) SELECT count(*) FROM r": "Recursive",
    "SELECT 'Nigeria' AS country, 5000000000000 AS gdp_per_capita_ppp": "fixed number",
    "SELECT country, 5000000000000 AS gdp_per_capita_ppp FROM country_year": "fixed number",
    "SELECT country, length(repeat(country, 100000000)) AS n FROM country_year": "repeat()",
    "SELECT country, list_value(country, iso3) AS n FROM country_year": "list_value()",
    "SELECT 42 AS answer": "fixed number",
}


@pytest.mark.parametrize("sql", GOOD)
def test_good_queries_pass(real_db, sql):
    assert executor.run_sql(sql) is not None


@pytest.mark.parametrize("sql,reason", BAD.items(), ids=list(BAD.values()))
def test_bad_shapes_are_blocked_before_running(real_db, sql, reason):
    with pytest.raises(executor.UnsafeQueryError) as err:
        executor.run_sql(sql)
    assert reason in str(err.value)


def test_a_slow_query_is_stopped(real_db, monkeypatch):
    # three copies of the table side by side: 2.4 trillion rows. The engine's join check
    # would refuse it first; here the executor's own timeout is tested alone.
    monkeypatch.setattr(config, "QUERY_TIMEOUT_SEC", 1)
    with pytest.raises(executor.UnsafeQueryError) as err:
        executor.run_sql("SELECT count(*) AS n FROM country_year a, country_year b, country_year c")
    assert "more than 1 seconds" in str(err.value)


def test_the_connection_keeps_its_limits(real_db):
    con = executor.connect()
    try:
        limit, threads, access = con.execute(
            "SELECT current_setting('memory_limit'), current_setting('threads'), "
            "current_setting('enable_external_access')").fetchone()
        with pytest.raises(duckdb.Error):
            con.execute("SET memory_limit = '8GB'")             # locked: SQL cannot lift it
    finally:
        con.close()
    assert threads == config.DB_THREADS and access is False and limit.endswith("MiB")
