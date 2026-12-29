"""make_intro_audio.py: record her introduction once, with Kokoro and the approved sounds of her
name, as a small file the website plays (Step 4 group 3, E-158).

    python scripts/make_intro_audio.py

Run it AFTER choosing her voice and the sounds of her name on the voice test page
(http://127.0.0.1:8000/voice-test in local mode) and putting them in .env. It writes
web/static/audio/emole_intro.wav (about 4 seconds, about 200 KB). Listen to it, then commit
it: the public site plays this file whenever she introduces herself, so her name always
sounds right there too, at no cost to the server. The "Hear her say her name" and "Hear her
intro" buttons appear once the file exists.
"""
import sys

from emole import config


def main() -> int:
    from web import voice
    from web.speech_text import to_speech
    state = voice.status("local")
    if state["tts"] != "kokoro":
        print(f"Kokoro is not ready: {state['why_tts']}")
        return 1
    audio = voice.synthesize(to_speech(config.INTRO_TEXT))
    config.INTRO_CLIP.parent.mkdir(parents=True, exist_ok=True)
    config.INTRO_CLIP.write_bytes(audio)
    seconds = (len(audio) - 44) / (2 * 24000)              # 16-bit mono WAV at 24 kHz
    where = config.INTRO_CLIP.relative_to(config.PROJECT_ROOT)
    print(f"Wrote {where} ({seconds:.1f} s, {len(audio) / 1024:.0f} KB):")
    print(f'  "{config.INTRO_TEXT}"')
    print(f"  voice {config.TTS_VOICE}, her name said as {config.NAME_PHONEMES}")
    print("Play it. If it sounds right, commit it; if not, change .env and run this again.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
