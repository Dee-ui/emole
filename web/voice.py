"""voice.py: listening (Whisper) and speaking (Kokoro) on this computer (Step 4 group 3).

Local and team modes only, and only when requirements-voice.txt is installed and
scripts/download_models.py has fetched the models. Otherwise the page uses the browser's
own speech, and this file does nothing (status() says why). Everything here runs on the
CPU with no internet. Ported from the earlier build (E-155), with three changes:

- a female voice (TTS_VOICE, approved by the owner by ear, Q-30);
- her name is always said from the approved sounds (NAME_PHONEMES): the text is cut at
  every "Emolé", each piece is turned into sounds as usual, and the name's sounds go in
  between (E-156). No pronunciation markup is needed, so it works with or without misaki;
- the vocabulary hint for Whisper is built from the countries, regions and measures Emolé
  knows, so it writes "Burkina Faso" and "CO2 per person", not "Burkina fast".
"""
import hashlib
import importlib.util
import io
import os
import re
import threading

from emole import config

_stt_model = None
_tts_engine = None
_stt_lock = threading.Lock()          # one transcription at a time (kind to the CPU)
_tts_lock = threading.Lock()          # one clip at a time
NAME = re.compile(r"\b(Emol[eé])('s)?(?![\w])", re.I)


class VoiceNotReady(Exception):
    """A voice library or model file is missing (see status())."""


def _installed(module: str) -> bool:
    return importlib.util.find_spec(module) is not None


def status(mode: str) -> dict:
    """Which voice the page should use, and why. Never loads a model (cheap to call)."""
    out = {"tts": "browser", "stt": "browser", "why_tts": "", "why_stt": "",
           "stt_server": False}                      # can this server turn a recording into text?
    if mode == "public":
        out["why_tts"] = out["why_stt"] = "the public demo uses the browser's own speech"
        out["stt_server"] = bool(os.environ.get(config.PROVIDERS["groq"]["key_env"], "").strip())
        return out
    if not config.VOICE_ON:
        out["why_tts"] = out["why_stt"] = "EMOLE_VOICE is off in .env"
        return out
    if not _installed("kokoro_onnx"):
        out["why_tts"] = "pip install -r requirements-voice.txt"
    elif not (config.KOKORO_MODEL.exists() and config.KOKORO_VOICES.exists()):
        out["why_tts"] = "python scripts/download_models.py"
    else:
        out["tts"] = "kokoro"
    if not _installed("faster_whisper"):
        out["why_stt"] = "pip install -r requirements-voice.txt"
    elif not (config.STT_DIR / "model.bin").exists():
        out["why_stt"] = "python scripts/download_models.py"
    else:
        out["stt"], out["stt_server"] = "whisper", True
    return out


# ---------------------------------------------------------------------------
# LISTENING: Whisper
# ---------------------------------------------------------------------------
def _stt():
    global _stt_model
    if _stt_model is None:
        if not (config.STT_DIR / "model.bin").exists():
            raise VoiceNotReady(f"Whisper model not found in {config.STT_DIR}: "
                                "run python scripts/download_models.py")
        from faster_whisper import WhisperModel
        # int8: a compressed copy of the model that runs much faster on a CPU
        _stt_model = WhisperModel(str(config.STT_DIR), device="cpu", compute_type="int8")
    return _stt_model


def vocabulary_hint() -> str:
    """A sentence full of the words people say to Emolé. Whisper treats it as what was said
    just before, so it leans towards these spellings."""
    from emole.pipeline.columns import COLUMNS
    measures = ", ".join(c["label"] for c in COLUMNS.values())
    return ("Questions to Emolé about countries such as Nigeria, Ghana, Kenya, Ethiopia, Egypt, "
            "South Africa, Burkina Faso, Cote d'Ivoire, the United States and China, regions such as "
            "West Africa, "
            f"Sub-Saharan Africa and the Middle East, and measures such as {measures}, from 1970 to 2025.")


def transcribe(audio: bytes) -> str:
    """A recording from the browser (webm or ogg) as English text."""
    with _stt_lock:
        segments, info = _stt().transcribe(
            io.BytesIO(audio), language="en", beam_size=config.STT_BEAM_SIZE,
            vad_filter=True,                       # skip the silence before and after speaking
            condition_on_previous_text=False, initial_prompt=vocabulary_hint())
        if info.duration > config.MAX_RECORDING_SECONDS + 5:
            raise ValueError("That recording is too long. Please keep it under 30 seconds.")
        return " ".join(s.text.strip() for s in segments).strip()


KINDS = {"audio/webm": "webm", "video/webm": "webm", "audio/ogg": "ogg", "audio/mp4": "m4a",
         "audio/mpeg": "mp3", "audio/wav": "wav", "audio/x-m4a": "m4a"}


# What Whisper writes when it is given silence or noise (it learned from film subtitles).
SILENCE = {"", "you", "bye", "so", "the", "thanks for watching", "thank you for watching"}


def real_words(text: str) -> str:
    """The transcript, or "" when it is only what Whisper invents out of silence or its own hint."""
    text = (text or "").strip()
    bare = re.sub(r"[^a-z ]", "", text.lower()).strip()
    return "" if bare in SILENCE or bare.startswith("questions to emol") else text


def transcribe_hosted(audio: bytes, kind: str) -> str:
    """The public demo: a recording as English text, from Groq's Whisper (E-185). Nothing is
    written to disk or kept. Raises VoiceNotReady when neither model can take it now."""
    import openai

    from emole.pipeline import llm
    key = os.environ.get(config.PROVIDERS["groq"]["key_env"], "").strip()
    if not key:
        raise VoiceNotReady("No key for listening.")
    client = llm._hosted_client("groq", key)
    hint = vocabulary_hint()[:config.STT_PROMPT_CHARS].rsplit(" ", 1)[0]
    for model in config.STT_HOSTED_MODELS:
        try:
            said = client.audio.transcriptions.create(
                model=model, file=(f"question.{KINDS.get(kind, 'webm')}", audio, kind), language="en",
                prompt=hint, temperature=0, response_format="json")
            return real_words(said.text)
        except openai.BadRequestError as e:              # not a recording Groq can read
            print(f"[voice] Groq could not read a recording ({e.status_code})")
            raise ValueError("I could not make out that recording. Please try again.") from None
        except openai.OpenAIError as e:                  # full, slow or refused: try the other model
            print(f"[voice] {model}: {type(e).__name__}")
    raise VoiceNotReady("Listening is busy at the moment. Please type your question.")


# ---------------------------------------------------------------------------
# SPEAKING: Kokoro, with her name from the approved sounds
# ---------------------------------------------------------------------------
def name_phonemes(text: str, to_sounds, name: str = None) -> str:
    """The sounds for a whole piece of text, with every "Emolé" (and "Emolé's") said as
    `name` (default NAME_PHONEMES). to_sounds turns ordinary text into sounds."""
    name = name or config.NAME_PHONEMES
    parts, last = [], 0
    for m in NAME.finditer(text):
        before = text[last:m.start()].strip()
        if before:
            parts.append(to_sounds(before))
        parts.append(name + ("z" if m.group(2) else ""))
        last = m.end()
    rest = text[last:].strip()
    if rest:
        parts.append(to_sounds(rest))
    return " ".join(p.strip() for p in parts if p and p.strip())


class Kokoro:
    def __init__(self):
        for f in (config.KOKORO_MODEL, config.KOKORO_VOICES):
            if not f.exists():
                raise VoiceNotReady(f"{f.name} not found in {config.KOKORO_DIR}: "
                                    "run python scripts/download_models.py")
        from kokoro_onnx import Kokoro as Model
        self.model = Model(str(config.KOKORO_MODEL), str(config.KOKORO_VOICES))
        self._misaki = {}

    def voices(self) -> list:
        return sorted(self.model.get_voices())

    def _to_sounds(self, british: bool):
        """misaki when installed (the earlier build's clearer pronunciation), else espeak."""
        if british not in self._misaki:
            g2p = None
            try:
                from misaki import en, espeak
                g2p = en.G2P(trf=False, british=british, fallback=espeak.EspeakFallback(british=british))
            except Exception:
                g2p = None
            self._misaki[british] = g2p
        g2p = self._misaki[british]
        lang = "en-gb" if british else "en-us"
        if g2p is not None:
            return lambda text: g2p(text)[0].replace("❓", "").strip()
        return lambda text: self.model.tokenizer.phonemize(text, lang)

    def speak(self, text: str, voice: str, speed: float, name: str = None):
        british = voice.startswith("b")                 # bf_ voices are British
        sounds = name_phonemes(text, self._to_sounds(british), name)
        return self.model.create(sounds, voice=voice, speed=speed, lang="en-gb" if british else "en-us",
                                 is_phonemes=True)


def _tts() -> Kokoro:
    global _tts_engine
    if _tts_engine is None:
        _tts_engine = Kokoro()
    return _tts_engine


def synthesize(text: str, voice: str = None, name: str = None, speed: float = None) -> bytes:
    """One short piece of text as a WAV file (bytes). `text` is already the spoken version."""
    import numpy as np
    import soundfile as sf
    with _tts_lock:
        samples, rate = _tts().speak(text[: config.MAX_SPOKEN_CHARS * 2], voice or config.TTS_VOICE,
                                     speed or config.TTS_SPEED, name)
    buf = io.BytesIO()
    sf.write(buf, np.asarray(samples, dtype="float32"), rate, format="WAV", subtype="PCM_16")
    return buf.getvalue()


def recording(chunks: list):
    """The recorded clip of a fixed reply, or None. The file's name is a fingerprint of the
    exact words, the voice and the sounds of her name, so a clip is only ever used for the
    very words it says: change any of them and she speaks the reply live again, until
    scripts/make_intro_audio.py records it anew."""
    if not chunks:
        return None
    words = "|".join([config.TTS_VOICE, config.NAME_PHONEMES, str(config.TTS_SPEED), *chunks])
    return config.AUDIO_DIR / f"said_{hashlib.sha256(words.encode('utf-8')).hexdigest()[:12]}.mp3"


def warm_up(mode: str) -> None:
    """Load the voice models in the background when the website starts, so the first spoken
    question does not wait. Never stops the website over voice."""
    state = status(mode)

    def run():
        if state["stt"] == "whisper":
            try:
                _stt()
                print("[voice] Whisper (listening) loaded")
            except Exception as e:
                print(f"[voice] Whisper not available: {e}")
        if state["tts"] == "kokoro":
            try:
                synthesize("Ready.")                    # the first clip is always the slowest
                print(f"[voice] Kokoro (speaking) loaded, voice {config.TTS_VOICE}")
            except Exception as e:
                print(f"[voice] Kokoro not available: {e}")
    if "whisper" in state.values() or "kokoro" in state.values():
        threading.Thread(target=run, daemon=True).start()
