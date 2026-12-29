"""scripts/try_samples.py (Step 4 group 3): the review file the owner reads to approve the samples."""
import importlib.util

from emole import config
from tests.test_samples import QUERIES


def test_the_review_lists_every_sample_with_its_answer(real_db, stand_in, tmp_path, monkeypatch):
    stand_in.sql.update(QUERIES)
    path = config.PROJECT_ROOT / "scripts" / "try_samples.py"
    spec = importlib.util.spec_from_file_location("try_samples", path)
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    monkeypatch.setattr(script, "OUT", tmp_path / "samples_review.md")
    monkeypatch.setattr(script.time, "sleep", lambda s: None)
    assert script.main([]) == 0
    text = (tmp_path / "samples_review.md").read_text(encoding="utf-8")
    assert text.count("\n## ") == 10 and "10 of 10 answered" in text
    assert "Has Nigeria's GDP per person moved with its internet use since 2005?" in text
    assert "None of these measures can show that one caused the other" in text or "Note:" in text
