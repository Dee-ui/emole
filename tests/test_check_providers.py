"""scripts/check_providers.py: reads .env quietly, names results plainly, never shows a key."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_providers", ROOT / "scripts" / "check_providers.py")
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)


def test_read_env(tmp_path):
    f = tmp_path / ".env"
    f.write_text('# a comment\nGROQ_API_KEY="pretend-value"\nGEMINI_API_KEY=\n'
                 'EMOLE_MODE = local\nnot a line\n', encoding="utf-8")
    assert cp.read_env(f) == {"GROQ_API_KEY": "pretend-value", "GEMINI_API_KEY": "", "EMOLE_MODE": "local"}
    assert cp.read_env(tmp_path / "missing.env") == {}


def test_verdicts():
    assert cp.verdict(200) == "WORKS"
    assert cp.verdict(404).startswith("NOT AVAILABLE") and cp.verdict(400).startswith("NOT AVAILABLE")
    assert cp.verdict(401).startswith("KEY PROBLEM") and cp.verdict(429).startswith("BUSY")
    assert cp.verdict(None) == "NO CONNECTION" and cp.verdict(503) == "ERROR 503"


def test_no_keys_means_no_calls_and_plain_words(monkeypatch, capsys):
    monkeypatch.setattr(cp, "read_env", lambda: {})
    monkeypatch.setattr(cp, "call", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no network")))
    monkeypatch.setattr("sys.argv", ["check_providers.py"])
    cp.main()
    shown = capsys.readouterr().out
    assert "GROQ_API_KEY:   KEY MISSING" in shown and "No keys found" in shown
    assert "llama-3.3-70b-versatile" not in cp.DEFAULT_GROQ          # retired on 16 Aug 2026
