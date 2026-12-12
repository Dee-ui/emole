"""The resumable runner and the report (Step 3, E-98): a run that hits a daily limit stops
cleanly, carries on later from the next test, and the report applies the chain rule."""
import json

from emole import config
from emole.evaluation import evaluate as ev
from emole.evaluation import report, runner
from emole.evaluation.pacing import Pacer
from emole.evaluation.security import _patched

from .test_eval import TESTS, oracle_model


def _three_tests(tmp_path):
    f = tmp_path / "three.jsonl"
    pick = [t for t in TESTS if t["id"] in ("SV01", "OY02", "CH01")]
    f.write_text("\n".join(json.dumps(t) for t in pick) + "\n", encoding="utf-8")
    return f


def test_a_paused_run_carries_on(real_db, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EVAL_DIR", tmp_path / "eval")
    monkeypatch.setitem(config.RATE_LIMITS, "standin", {"tpd": 150})       # room for one model call
    monkeypatch.setattr(config, "EVAL_FIRST_GUESS_TOKENS", 100)
    tests = _three_tests(tmp_path)
    with _patched("standin", oracle_model(), ["standin:oracle"]):
        first = runner.run("standin:oracle", tests_file=tests, pacer=Pacer("standin:oracle"), verbose=False)
        assert first["stopped"] and "Daily limit" in first["stopped"]
        assert [r["id"] for r in runner.load_rows(first["run"])] == ["SV01"]

        monkeypatch.setitem(config.RATE_LIMITS, "standin", {})               # the next day
        second = runner.run("standin:oracle", tests_file=tests, pacer=Pacer("standin:oracle"), verbose=False)
    assert second["run"] == first["run"] and second["stopped"] is None
    assert [r["id"] for r in runner.load_rows(second["run"])] == ["SV01", "OY02", "CH01"]
    s = second["summary"]
    assert s["complete"] and s["overall_accuracy"] == 1.0 and s["n_scored"] == 3


def test_a_changed_test_file_starts_a_new_run(real_db, tmp_path, monkeypatch):
    monkeypatch.setattr(config, "EVAL_DIR", tmp_path / "eval")
    tests = _three_tests(tmp_path)
    run1, resumed = runner.start_run("groq:x", tests_file=tests)
    assert not resumed and runner.find_unfinished("groq:x", runner.file_sha(tests)) == run1
    tests.write_text(tests.read_text(encoding="utf-8") + "\n", encoding="utf-8")   # any change at all
    assert runner.find_unfinished("groq:x", runner.file_sha(tests)) is None


def test_the_report_fills_the_document_and_applies_the_rule(tmp_path, monkeypatch):
    for name in ("EVAL_DIR", "SECURITY_DIR", "EVIDENCE_DIR"):
        monkeypatch.setattr(config, name, tmp_path / name.lower())
    doc = tmp_path / "EVALUATION.md"
    doc.write_text("# Evaluation\nhand-written\n<!-- RESULTS:START -->\nold\n<!-- RESULTS:END -->\n"
                   "<!-- SECURITY:START -->\nold\n<!-- SECURITY:END -->\nmore hand-written\n",
                   encoding="utf-8")
    monkeypatch.setattr(report, "DOC", doc)
    sha = runner.file_sha(ev.TEST_FILE)
    for model, overall in (("groq:a", 0.9), ("gemini:b", 0.8), ("ollama:c", 0.7)):
        run = config.EVAL_DIR / f"{model.replace(':', '_')}__20261205_0900"
        run.mkdir(parents=True)
        summary = ev.summarise([], 0) | {"model": model, "overall_accuracy": overall, "group_accuracy": 0.9,
                                          "complete": True, "finished": "2026-12-05T10:00:00",
                                          "meta": {"test_sha": sha, "subset": False}}
        for name in ("summary.json", "meta.json", "results.jsonl"):
            (run / name).write_text(json.dumps(summary), encoding="utf-8")
    out = report.write()
    text = doc.read_text(encoding="utf-8")
    assert out["decision"]["chain"] == ["groq:a", "gemini:b"]
    assert "`groq:a,gemini:b`" in text and "hand-written" in text and "more hand-written" in text
    assert "old" not in text
    assert (config.EVIDENCE_DIR / "eval" / "groq_a__20261205_0900" / "summary.json").exists()
