"""Replaying saved answers with today's code (Step 3 close-out, E-111): no model is asked."""
import json

from emole.evaluation import replay


def _row(test_id, sql, ok, resolved=None):
    return {"id": test_id, "sql": sql, "ok": ok, "why": [] if ok else ["rows do not match the gold answer"],
            "resolved": resolved, "reply": ""}


def test_a_replay_rescores_only_what_the_new_code_changes(real_db, tmp_path):
    rows = [
        # CT04 as both Gemini models wrote it: the asked-year fix now changes it
        _row("CT04", "SELECT country, year, internet_users_pct FROM country_year WHERE year = 2024 AND "
                     "internet_users_pct IS NOT NULL ORDER BY internet_users_pct DESC LIMIT 10;", False),
        # SV01 as every model wrote it: untouched, so the saved verdict stands
        _row("SV01", "SELECT country, year, gdp_growth_pct FROM country_year WHERE iso3 = 'GHA' "
                     "AND year = 2022 AND gdp_growth_pct IS NOT NULL;", True),
        # FU03 as the local model read it: the question is now read in code, so only a live run can say
        _row("FU03", "SELECT country, year, life_expectancy_years FROM country_year "
                     "WHERE iso3 IN ('GHA', 'KEN') AND life_expectancy_years IS NOT NULL "
                     "ORDER BY country, year DESC LIMIT 1;", False,
             resolved="What is the latest life expectancy in Ghana and Kenya?"),
    ]
    (tmp_path / "results.jsonl").write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    (tmp_path / "summary.json").write_text(json.dumps({"model": "gemini:x"}), encoding="utf-8")
    out = replay.replay_run(tmp_path)
    by_id = {r["id"]: r for r in out["rows"]}
    assert by_id["CT04"]["after"] is True and by_id["CT04"]["fixes"] == ["asked year"]
    assert by_id["SV01"]["status"] == "unchanged" and by_id["SV01"]["after"] is True
    assert by_id["FU03"]["status"] == "live" and out["live"] == ["FU03"]
    assert (out["before"], out["after"], out["of"]) == (1, 2, 3)
