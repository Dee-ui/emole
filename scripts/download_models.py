"""download_models.py: fetch the voice models once, so local and team modes can listen and speak
with no internet (Step 4 group 3, E-155). Ported from the earlier build.

Run once, with the voice libraries installed (pip install -r requirements-voice.txt):
    python scripts/download_models.py

It gets, into models/ (ignored by Git, about 830 MB in all):
    1. Listening: Whisper "small.en" (faster-whisper's copy, about 480 MB)  -> models/whisper/small.en/
    2. Speaking:  Kokoro v1.0, the model and its 54 voices (about 354 MB)  -> models/kokoro/
Files already present and complete are skipped, so running it again is safe. Each Kokoro file
is checked against its exact size and SHA-256 fingerprint; a broken download is deleted.

Other Whisper sizes, to compare speed and accuracy on your laptop (then set EMOLE_STT_MODEL):
    python scripts/download_models.py --stt base.en
"""
import argparse
import hashlib
import sys
import urllib.request
from pathlib import Path

from emole import config

KOKORO_BASE = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
KOKORO_FILES = {             # name -> (exact size in bytes, SHA-256), checked 25 Dec 2026
    "kokoro-v1.0.onnx": (325_532_387, "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5"),
    "voices-v1.0.bin": (28_214_398, "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d"),
}
WHISPER_REPOS = {            # model name -> where it is published (Hugging Face)
    "base.en": "Systran/faster-whisper-base.en",
    "small.en": "Systran/faster-whisper-small.en",
    "medium.en": "Systran/faster-whisper-medium.en",
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while block := f.read(1024 * 1024):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: Path, size: int, digest: str) -> None:
    if dest.exists() and dest.stat().st_size == size and sha256(dest) == digest:
        print(f"   already have {dest.name}")
        return
    dest.parent.mkdir(parents=True, exist_ok=True)
    part = dest.with_suffix(dest.suffix + ".part")
    print(f"   downloading {dest.name} ({size / 1e6:.0f} MB)...")
    with urllib.request.urlopen(url, timeout=60) as resp, open(part, "wb") as out:
        done = 0
        while chunk := resp.read(1024 * 1024):
            out.write(chunk)
            done += len(chunk)
            print(f"\r      {done / size:5.0%}", end="", flush=True)
    print()
    if part.stat().st_size != size or sha256(part) != digest:
        part.unlink()
        raise SystemExit(f"{dest.name} did not match its expected size and fingerprint. "
                         "Run the script again.")
    part.replace(dest)


def get_whisper(name: str) -> None:
    if name not in WHISPER_REPOS:
        raise SystemExit(f"Unknown Whisper model '{name}'. Choose one of: {', '.join(WHISPER_REPOS)}")
    try:
        from huggingface_hub import snapshot_download  # installed with faster-whisper
    except ImportError:
        raise SystemExit("Install the voice libraries first: pip install -r requirements-voice.txt") from None
    target = config.MODELS_DIR / "whisper" / name
    if (target / "model.bin").exists():
        print(f"   already have Whisper {name}")
        return
    print(f"   Whisper {name} from {WHISPER_REPOS[name]} (a few hundred MB)...")
    snapshot_download(WHISPER_REPOS[name], local_dir=str(target))
    if not (target / "model.bin").exists():
        raise SystemExit(f"Whisper {name} looks incomplete (no model.bin). Run the script again.")


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Download Emolé's voice models (local and team modes).")
    parser.add_argument("--stt", default=config.STT_MODEL, help="which Whisper size (default: %(default)s)")
    args = parser.parse_args(argv)
    print("\n[1/2] Listening: Whisper")
    whisper_ok = True
    try:
        get_whisper(args.stt)
    except SystemExit:
        raise
    except Exception as e:                       # a network or server problem: say so, and still get Kokoro
        whisper_ok = False
        print(f"   Whisper could not be downloaded: {type(e).__name__}: {str(e)[:200]}")
        print("   Check the internet connection and run this script again later (Kokoro still comes now).")
    print("\n[2/2] Speaking: Kokoro")
    for name, (size, digest) in KOKORO_FILES.items():
        download(KOKORO_BASE + name, config.KOKORO_DIR / name, size, digest)
    if not whisper_ok:
        print("\nKokoro is ready; Whisper is not. Until it is, she listens with the browser's recognition.")
        return 1
    print("\nAll done. Restart the website; the start message says when the voices have loaded.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
