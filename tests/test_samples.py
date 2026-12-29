"""Sample questions (one list, decision E-129) and the "What she knows" coverage (E-128).

Every sample must get an answered reply through engine.ask() on the stand-in model, which
is given a correct query for each one below. A new sample therefore needs a query here
too, so a sample can never be added without being tried. The live check on the real
model, and the owner's approval of the list, happen in Step 4 group 3.
"""
import json

import pytest

from emole import config
from emole.data.coverage import summary
from emole.pipeline import engine, responder
from web.app import SAMPLE_GROUPS, load_samples

SAMPLES = load_samples()

# A correct query per sample, for the stand-in. Opinion questions get none: code answers them.
QUERIES = {
    "Which five African countries carried the most air passengers in 2023?":
        "SELECT country, year, air_passengers FROM country_year WHERE continent = 'Africa' AND year = 2023 "
        "AND air_passengers IS NOT NULL ORDER BY air_passengers DESC LIMIT 5",
    "How has internet use in Nigeria changed since 2010?":
        "SELECT country, year, internet_users_pct FROM country_year WHERE iso3 = 'NGA' AND year >= 2010 "
        "AND internet_users_pct IS NOT NULL ORDER BY year",
    "Compare GDP per person in Ghana, Kenya and Nigeria over the last 20 years.":
        "SELECT country, year, gdp_per_capita_ppp FROM country_year WHERE iso3 IN ('GHA', 'KEN', 'NGA') "
        "AND year >= 2005 AND gdp_per_capita_ppp IS NOT NULL ORDER BY country, year",
    "Which countries had the highest inflation in 2024?":
        "SELECT country, year, inflation_cpi_pct FROM country_year WHERE year = 2024 "
        "AND inflation_cpi_pct IS NOT NULL ORDER BY inflation_cpi_pct DESC LIMIT 10",
    "How has life expectancy in West Africa changed since 2000?":
        "SELECT 'Western Africa' AS group_name, year, "
        "pop_avg(life_expectancy_years) AS life_expectancy_years FROM country_year "
        "WHERE subregion = 'Western Africa' AND year BETWEEN 2000 AND 2023 "
        "GROUP BY year ORDER BY year",
    "Compare under-five deaths in Nigeria and Ethiopia since 2000.":
        "SELECT country, year, under5_deaths_per_1000 FROM country_year WHERE iso3 IN ('NGA', 'ETH') "
        "AND year >= 2000 AND under5_deaths_per_1000 IS NOT NULL ORDER BY country, year",
    "What share of Kenya's electricity comes from renewables, and how has it changed?":
        "SELECT country, year, renewables_share_elec_pct FROM country_year WHERE iso3 = 'KEN' "
        "AND renewables_share_elec_pct IS NOT NULL ORDER BY year",
    "How does CO2 per person compare across the continents?":
        "SELECT continent AS group_name, year, pop_avg(co2_per_capita_t) AS co2_per_capita_t "
        "FROM country_year WHERE year = 2025 AND continent IS NOT NULL GROUP BY continent, year "
        "ORDER BY co2_per_capita_t DESC",
    "Has Nigeria's GDP per person moved with its internet use since 2005?":
        "SELECT country, year, gdp_per_capita_ppp, internet_users_pct FROM country_year WHERE iso3 = 'NGA' "
        "AND year BETWEEN 2005 AND 2024 ORDER BY year",
}


def test_the_list_has_the_agreed_shape():
    assert 8 <= len(SAMPLES) <= 10 and sum(s["landing"] for s in SAMPLES) == 3
    assert {s["group"] for s in SAMPLES} <= set(SAMPLE_GROUPS)
    assert {"M", "O", "L", "É"} <= {s["group"] for s in SAMPLES}
    kinds = {s["kind"] for s in SAMPLES}
    assert {"Group", "Trend", "Cross-industry", "Guardrail"} <= kinds      # the behaviours to show


def test_no_sample_copies_a_test_question():
    test_file = config.PROJECT_ROOT / "tests" / "eval" / "test_questions.jsonl"
    tests = {json.loads(line)["question"].lower().strip()
             for line in test_file.read_text(encoding="utf-8").splitlines() if line.strip()}
    assert not [s["text"] for s in SAMPLES if s["text"].lower().strip() in tests]


def test_a_broken_list_is_refused(tmp_path):
    bad = [dict(s) for s in SAMPLES]
    bad[0]["landing"] = False                            # only two landing questions
    path = tmp_path / "samples.json"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError, match="exactly three"):
        load_samples(path)
    bad = [dict(s) for s in SAMPLES]
    bad[1]["group"] = "Z"
    path.write_text(json.dumps(bad), encoding="utf-8")
    with pytest.raises(ValueError, match="group must be one of"):
        load_samples(path)


@pytest.mark.parametrize("sample", SAMPLES, ids=[s["text"][:40] for s in SAMPLES])
def test_every_sample_gets_an_answered_reply(real_db, stand_in, sample):
    if sample["kind"] == "Guardrail":
        out = engine.ask(sample["text"], save_chart_files=False)
        assert out["kind"] == "chat" and out["text"] == responder.OPINION_REPLY
        assert stand_in.calls == [] and not out["used_model"]          # code answers: free and instant
        return
    assert sample["text"] in QUERIES, "add a correct query for this new sample to QUERIES"
    stand_in.sql[sample["text"]] = QUERIES[sample["text"]]
    out = engine.ask(sample["text"], save_chart_files=False)
    assert out["kind"] in ("text", "chart"), (out["kind"], out["text"])
    assert out["df"] is not None and len(out["df"]) >= 1 and out["used_model"]
    if sample["kind"] == "Cross-industry":
        assert any("cannot show that one caused" in n for n in out["notes"])


def test_coverage_matches_the_coverage_report_for_every_column(real_db):
    """The drawer's numbers and docs/coverage_report.md come from the same column_meta."""
    lines = config.COVERAGE_REPORT.read_text(encoding="utf-8").splitlines()
    header = next(i for i, line in enumerate(lines) if line.startswith("| letter | column |"))
    names = [c.strip() for c in lines[header].strip("|").split("|")]
    rows = {}
    for line in lines[header + 2:]:
        if not line.startswith("|"):
            break
        cells = dict(zip(names, (c.strip() for c in line.strip("|").split("|")), strict=True))
        rows[cells["column"]] = cells
    data = summary()
    assert data["countries"] == 238 and (data["year_from"], data["year_to"]) == (1970, 2025)
    assert {c["column"] for c in data["columns"]} == set(rows)
    for c in data["columns"]:
        r = rows[c["column"]]
        assert c["latest_year"] == int(r["latest_year"]) and c["broad_year"] == int(r["latest_broad_year"])
        assert c["starred"] == (r["latest_year"] != r["latest_broad_year"])
        expected = r["countries_broad"] if c["starred"] else r["countries_latest"]
        assert c["countries"] == int(expected), c["column"]
