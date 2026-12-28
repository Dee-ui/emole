"""Voice on the server (web/voice.py and its routes, Step 4 group 3). The voice libraries are not
installed in CI, so these tests check the decisions and the routes; one test speaks for real
only where Kokoro and its model are present."""
import importlib.util

import pytest

from emole import config
from web import voice


def test_the_public_demo_always_uses_the_browsers_speech():
    assert voice.status("public")["tts"] == "browser" and voice.status("public")["stt"] == "browser"


def test_a_missing_library_or_model_says_what_to_run(monkeypatch, tmp_path):
    monkeypatch.setattr(voice, "_installed", lambda m: False)
    s = voice.status("local")
    assert s["tts"] == "browser" and "requirements-voice.txt" in s["why_tts"]
    monkeypatch.setattr(voice, "_installed", lambda m: True)
    monkeypatch.setattr(config, "KOKORO_MODEL", tmp_path / "none.onnx")
    monkeypatch.setattr(config, "STT_DIR", tmp_path / "none")
    s = voice.status("team")
    assert s["tts"] == "browser" and "download_models.py" in s["why_tts"]
    assert "download_models.py" in s["why_stt"]
    monkeypatch.setattr(config, "VOICE_ON", False)
    assert "EMOLE_VOICE" in voice.status("local")["why_tts"]


def test_her_name_is_always_said_from_the_approved_sounds():
    def to_sounds(text):
        return f"<{text}>"
    said = voice.name_phonemes("Hello! I'm Emolé, an expert.", to_sounds, "ˈiːmɔːlɛ")
    assert said == "<Hello! I'm> ˈiːmɔːlɛ <, an expert.>"
    assert voice.name_phonemes("emole's answer", to_sounds, "X") == "Xz <answer>"
    assert voice.name_phonemes("No name here.", to_sounds, "X") == "<No name here.>"


@pytest.mark.skipif(importlib.util.find_spec("kokoro_onnx") is None or not config.KOKORO_MODEL.exists(),
                    reason="Kokoro and its model are only on a computer set up for voice")
def test_kokoro_speaks_a_wav_clip():
    audio = voice.synthesize("Hello, I'm Emolé.")
    assert audio[:4] == b"RIFF" and len(audio) > 20_000
