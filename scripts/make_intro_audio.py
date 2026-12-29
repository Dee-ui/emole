"""make_intro_audio.py: record her introduction and her fixed replies once, with Kokoro, the
approved voice and the approved sounds of her name (Step 4, E-158; Step 5, E-183).

    python scripts/make_intro_audio.py

It writes small MP3 files into web/static/audio/:
    emole_intro.mp3      her introduction, played by the "Hear her intro" buttons
    said_<mark>.mp3      one per fixed reply: "hi", "what is your name", "thanks", and the reply to
                         a question that asks for an opinion

Why: these replies always use the same words, so there is no reason to make them again for
every visitor. One recorded clip plays at once, with no pause between sentences, in her own
voice, on every phone and computer, and costs the server nothing. The <mark> is worked out
from the exact words, her voice and the sounds of her name, so if any of them changes the
old clip is simply not used; run this again to record the new one.

Listen to the files, then commit them.
"""
import io
import sys

import numpy as np

from emole import config

QUESTIONS = ("Hello", "What is your name?", "Thank you",
             "Which was the best government for Nigeria's economy?")
GAP_SECONDS = 0.28                                        # the breath between two sentences


def record(chunks: list, path) -> float:
    """Say the sentences one after another into one MP3 file. Returns its length in seconds."""
    import soundfile as sf

    from web import voice
    parts, rate = [], 24000
    for text in chunks:
        samples, rate = voice._tts().speak(text, config.TTS_VOICE, config.TTS_SPEED, None)
        parts += [np.asarray(samples, dtype="float32"), np.zeros(int(rate * GAP_SECONDS), dtype="float32")]
    sound = np.concatenate(parts[:-1])
    out = io.BytesIO()
    sf.write(out, sound, rate, format="MP3", subtype="MPEG_LAYER_III")
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(out.getvalue())
    return len(sound) / rate


def main() -> int:
    from emole.pipeline import engine
    from web import voice
    from web.speech_text import speech_chunks, to_speech
    state = voice.status("local")
    if state["tts"] != "kokoro":
        print(f"Kokoro is not ready: {state['why_tts']}")
        return 1
    print(f"Voice {config.TTS_VOICE}, her name said as {config.NAME_PHONEMES}\n")
    jobs = [(config.INTRO_CLIP, [to_speech(config.INTRO_TEXT)])]
    for question in QUESTIONS:
        out = engine.ask(question, log=False, save_chart_files=False)
        if out.get("used_model"):
            print(f'"{question}" is no longer answered with fixed words, so it was not recorded.')
            continue
        chunks = speech_chunks(out.get("sentence") or out["text"], out["kind"], out.get("notes"))
        jobs.append((voice.recording(chunks), chunks))
    for old in [*config.AUDIO_DIR.glob("said_*.mp3"), config.INTRO_CLIP_WAV]:
        old.unlink(missing_ok=True)
    for path, chunks in jobs:
        seconds = record(chunks, path)
        size, words = path.stat().st_size / 1024, " ".join(chunks)[:60]
        print(f'{path.name}  {seconds:4.1f} s  {size:3.0f} KB  "{words}..."')
    where = config.AUDIO_DIR.relative_to(config.PROJECT_ROOT)
    print(f"\nWrote {len(jobs)} files into {where}. Play them; if they sound right, commit them.\n"
          "If not, change her voice in .env and run this again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
