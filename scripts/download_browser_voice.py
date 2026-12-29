"""download_browser_voice.py: fetch the code that lets a browser run her voice itself.

Run once from the project folder (and on the server's build, Step 5):
    python scripts/download_browser_voice.py

Why (decision E-165, the Step 4 close-out): on the public demo there is no Kokoro on the
server (it would not fit Render's free 512 MB, and it would cost the server for every
sentence). A visitor who presses "Load her voice" downloads Kokoro once into their own
browser and she speaks there, in her real voice, with her name said from its approved
sounds. Without this, she uses the browser's own voices, as before.

What it puts in web/static/vendor/ (git-ignored, about 24 MB, so never committed):
    transformers.min.js                 Transformers.js 3.8.1: loads and runs the model
    ort-wasm-simd-threaded.jsep.mjs     ONNX Runtime Web, the engine Transformers.js uses
    ort-wasm-simd-threaded.jsep.wasm      (the same version, shipped in the same package)
    phonemizer.js                       phonemizer 1.2.1: words to sounds, with eSpeak NG
    plotly-basic.min.js                 the chart library's small edition (Step 5): a quarter of
                                        the full size, same version, same charts
    LICENSE-transformers.txt, LICENSE-phonemizer.txt, LICENSE-plotly.txt

The model itself (92.4 MB) is NOT downloaded here: the visitor's browser fetches it from
Hugging Face, pinned to one exact version (config.BROWSER_TTS_REVISION), so this site's
bandwidth is not spent on it. The site serves only these files, so its security policy
can keep allowing scripts from itself only.

Where they come from: the npm registry, exact versions pinned. Each package is checked
against its SHA-256 fingerprint below, then each file inside it, so a changed or tampered
file is refused and nothing is written. Only the Python standard library is used.

Licences: Transformers.js and phonemizer are Apache 2.0, ONNX Runtime Web is MIT; phonemizer
contains eSpeak NG (GPL 3.0), served unchanged, with its source named on the credits page.
"""
import hashlib
import io
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from emole import config  # noqa: E402

OUT = config.VENDOR_DIR

# package tarball -> (its SHA-256, {file inside the package: (name to save, its SHA-256)})
PACKAGES = {
    "https://registry.npmjs.org/@huggingface/transformers/-/transformers-3.8.1.tgz": (
        "207714c36765b87accfd9b7b0672c3505805af97140990e0d9f8ac6e3cd5471e",
        {
            "package/dist/transformers.min.js": (
                "transformers.min.js",
                "aa5002b70e789798da263f5f99c62bd3e8fcd0c119258a493c40c180648365fa"),
            "package/dist/ort-wasm-simd-threaded.jsep.mjs": (
                "ort-wasm-simd-threaded.jsep.mjs",
                "08fb86ec433c78bfb032c5d84a68b8e8e5a8d81268fa39e24314179a5767a5b9"),
            "package/dist/ort-wasm-simd-threaded.jsep.wasm": (
                "ort-wasm-simd-threaded.jsep.wasm",
                "c46655e8a94afc45338d4cb2b840475f88e5012d524509916e505079c00bfa39"),
            "package/LICENSE": (
                "LICENSE-transformers.txt",
                "cfc7749b96f63bd31c3c42b5c471bf756814053e847c10f3eb003417bc523d30"),
        },
    ),
    "https://registry.npmjs.org/phonemizer/-/phonemizer-1.2.1.tgz": (
        "12f9f3582f8b5d557a0577180d83ff0458a4a5c15b2efb625ee71c3ebbee22e9",
        {
            "package/dist/phonemizer.js": (
                "phonemizer.js",
                "193481f474f7c1ea81df3195d18b45df8ef7254dbdccb3f193d60215c4897bec"),
            "package/LICENSE": (
                "LICENSE-phonemizer.txt",
                "c71d239df91726fc519c6eb72d318ec65820627232b2f796219e87dcf35d0ab4"),
        },
    ),
    # The chart library, "basic" edition: lines, bars and pies, all that Emolé draws (E-178).
    "https://registry.npmjs.org/plotly.js-basic-dist-min/-/plotly.js-basic-dist-min-3.7.0.tgz": (
        "671aa70a322bd6222a233be824d0f148c08f08c3cc64c85d1a409bd89d17a39d",
        {
            "package/plotly-basic.min.js": (
                "plotly-basic.min.js",
                "c23b03591a6bdad0bd0f47a0c5c52305a5519812b73ce254be65cd841553c9c2"),
            "package/LICENSE": (
                "LICENSE-plotly.txt",
                "8c45d9eaf50c2f72dd9c7ab9ef440788ba58a3538484b5c51c1f17d5128752e7"),
        },
    ),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def already_there() -> bool:
    for _, (_, files) in PACKAGES.items():
        for _, (name, digest) in files.items():
            path = OUT / name
            if not path.exists() or sha256(path.read_bytes()) != digest:
                return False
    return True


def main() -> int:
    if already_there():
        print(f"Already in place and checked: {OUT.relative_to(ROOT)}")
        return 0
    ready = {}
    for url, (package_digest, files) in PACKAGES.items():
        name = url.rsplit("/", 1)[-1]
        print(f"Downloading {name} ...")
        try:
            data = fetch(url)
        except OSError as e:
            print(f"  Could not download it: {e}. Check the internet connection and try again.")
            return 1
        if sha256(data) != package_digest:
            print(f"  {name} did not match its expected fingerprint. Nothing was written.")
            return 1
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            for inside, (save_as, digest) in files.items():
                member = tar.extractfile(inside)
                content = member.read() if member else b""
                if sha256(content) != digest:
                    print(f"  {inside} did not match its expected fingerprint. Nothing was written.")
                    return 1
                ready[save_as] = content
    OUT.mkdir(parents=True, exist_ok=True)
    for save_as, content in ready.items():
        (OUT / save_as).write_bytes(content)
        print(f"  wrote {save_as} ({len(content) / 1e6:.1f} MB)")
    print(f"Done. The \"Load her voice\" button now appears in public mode ({OUT.relative_to(ROOT)}, "
          "git-ignored).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
