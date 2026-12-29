"""download_fonts.py: fetch the website's three fonts once, check them, and put them in place.

Run once from the project folder (and again only if the files are deleted):
    python scripts/download_fonts.py

Then commit what it wrote in web/static/fonts/ (about 330 KB of .woff2 files and three
licence texts). The live site serves these files itself: visitors' browsers never call
Google or any other font website (decision E-121), and the site's security policy allows
fonts from this site only.

The fonts (all free, SIL Open Font Licence 1.1, Context 9.3):
    Fraunces        headlines and the big letters
    Inter           everything you read
    JetBrains Mono  the "Show the SQL" box

Where they come from: the Fontsource packages on the npm registry (the same files Google
Fonts serves, packed for self-hosting). Exact versions are pinned, and every download is
checked against the SHA-256 fingerprint below, so a changed or tampered file is refused
and nothing is written. Only the Python standard library is used, so nothing extra to
install.

Three character sets per font: basic Latin, extended Latin, and the "vietnamese" set,
which holds the dotted vowels and tone marks of ìmọ́lẹ̀ (the Yoruba word in her name's
story), so the landing page shows that word in Fraunces, not a fallback font.
"""
import hashlib
import io
import sys
import tarfile
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "web" / "static" / "fonts"

# package tarball -> (its SHA-256, {file inside the package: (name to save, its SHA-256)})
PACKAGES = {
    "https://registry.npmjs.org/@fontsource-variable/fraunces/-/fraunces-5.3.2.tgz": (
        "45e482371436403de974752ad6e837acfcca9165c8ca4bf66d5026f4ca0c8c47",
        {
            "package/files/fraunces-latin-opsz-normal.woff2": (
                "fraunces-latin.woff2",
                "460720442a1e802a99354e83b86bb39c1aef13bf3ccf421affa5cfcd34a302ae"),
            "package/files/fraunces-latin-ext-opsz-normal.woff2": (
                "fraunces-latin-ext.woff2",
                "bf67426d58598c0f203f3802c21f7077d218d372fc2e0c4ffcc3b2a66b96216e"),
            "package/files/fraunces-vietnamese-opsz-normal.woff2": (
                "fraunces-vietnamese.woff2",
                "7a8ffacf4a055d667837225d279ca5ea3b3b49d500c45b50a032983f8f233628"),
            "package/LICENSE": (
                "OFL-Fraunces.txt",
                "cd3384cafac6f2bddc3955273958a2e029f97027c8037ac539ef5744a77b579e"),
        },
    ),
    "https://registry.npmjs.org/@fontsource-variable/inter/-/inter-5.3.1.tgz": (
        "4dd25405e92ba54d85757ab625583db6ceedecb32ea3a7acf5638a170a08934e",
        {
            "package/files/inter-latin-wght-normal.woff2": (
                "inter-latin.woff2",
                "3100e775e8616cd2611beecfa23a4263d7037586789b43f035236a2e6fbd4c62"),
            "package/files/inter-latin-ext-wght-normal.woff2": (
                "inter-latin-ext.woff2",
                "34b9c504cab7a73e37b746343a449132e56cf7b5481af2cb81dc74dcff25c956"),
            "package/files/inter-vietnamese-wght-normal.woff2": (
                "inter-vietnamese.woff2",
                "5c66f9e07e90c6d4ac4922cc68d60de26c17b1858e677fb5e603fce3952b3ff2"),
            "package/LICENSE": (
                "OFL-Inter.txt",
                "3b0a5fca3d17942cde889069889dedbbbd075e9b599968c82a95f4d944e9b345"),
        },
    ),
    "https://registry.npmjs.org/@fontsource/jetbrains-mono/-/jetbrains-mono-5.3.1.tgz": (
        "c9b170431b710b6b45b9753fff28d00aeffd16f5985767862060ad8c93caffcd",
        {
            "package/files/jetbrains-mono-latin-400-normal.woff2": (
                "jetbrains-mono-latin.woff2",
                "14425ba9c695763c1547f48a206b7aa60350a33ae23de09f0407877f3fcd89eb"),
            "package/LICENSE": (
                "OFL-JetBrainsMono.txt",
                "403581b69dac5cff4079205e01c6b467e56af449ecbd7247693ddb1baafa005b"),
        },
    ),
}


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def expected_files() -> dict:
    """{name to save: its SHA-256} for every file this script writes (the tests read it)."""
    return {name: digest for _, (_, files) in PACKAGES.items() for name, digest in files.values()}


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    wanted = expected_files()
    if all((OUT / n).is_file() and sha256((OUT / n).read_bytes()) == d for n, d in wanted.items()):
        print(f"All {len(wanted)} font files are already in {OUT.relative_to(ROOT)} and check out.")
        return 0
    ready = {}
    for url, (tar_digest, files) in PACKAGES.items():
        print(f"Downloading {url.rsplit('/', 1)[-1]} ...")
        try:
            data = urllib.request.urlopen(url, timeout=60).read()
        except Exception as e:
            print(f"Download failed ({e}). Check your internet connection and run this again.")
            return 1
        if sha256(data) != tar_digest:
            print(f"REFUSED: {url} does not match its pinned fingerprint. Nothing was written.")
            return 1
        with tarfile.open(fileobj=io.BytesIO(data), mode="r:gz") as tar:
            for inside, (name, digest) in files.items():
                body = tar.extractfile(inside).read()
                if sha256(body) != digest:
                    print(f"REFUSED: {inside} does not match its pinned fingerprint. Nothing was written.")
                    return 1
                ready[name] = body
    for name, body in ready.items():                  # write only after every check passed
        (OUT / name).write_bytes(body)
        print(f"  wrote web/static/fonts/{name}  ({len(body) / 1024:.0f} KB)")
    print("Done. Commit web/static/fonts/ so the live site can serve them.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
