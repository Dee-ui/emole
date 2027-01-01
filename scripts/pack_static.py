"""pack_static.py: make small copies of the website's files (Step 5, decision E-178).

    python scripts/pack_static.py

The Docker build runs this; you do not need it on your laptop. For every text file the site
serves it writes a Brotli copy (.br) and a gzip copy (.gz) into web/packed/ (git-ignored), and
WebP copies of the two Earth maps. web/assets.py sends the best copy each browser can read.

The colour map becomes a high-quality WebP picture. The masks map is DATA (where the clouds,
the sea and Africa's glow are), not a picture, so its WebP copy is lossless: identical, pixel
for pixel. Every packed file is unpacked again and compared before the script says it is done.

Needs brotli and Pillow (requirements-build.txt). Takes about a minute.
"""
import gzip
import io
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path[:0] = [str(ROOT / "src"), str(ROOT)]

import brotli  # noqa: E402
from PIL import Image, ImageChops  # noqa: E402

from emole import config  # noqa: E402
from web import assets  # noqa: E402

TEXT = {".html", ".css", ".js", ".mjs", ".json", ".wasm", ".txt"}
SMALLEST = 1024                                   # packing something smaller gains nothing


def pack_text(data: bytes, out: Path) -> int:
    out.parent.mkdir(parents=True, exist_ok=True)
    br, gz = brotli.compress(data, quality=11), gzip.compress(data, 9, mtime=0)
    if brotli.decompress(br) != data or gzip.decompress(gz) != data:
        raise SystemExit(f"{out.name}: the packed copy does not match. Stopped.")
    out.with_name(out.name + ".br").write_bytes(br)
    out.with_name(out.name + ".gz").write_bytes(gz)
    return len(br)


def pack_map(path: Path, out: Path, lossless: bool, width: int = 0) -> int:
    """A WebP copy of a map; with `width`, a smaller one for phones (Step 6, E-189)."""
    picture, packed = Image.open(path).convert("RGB"), io.BytesIO()
    if width:
        picture = picture.resize((width, picture.height * width // picture.width), Image.LANCZOS)
    picture.save(packed, "WEBP", quality=100 if lossless else 92, lossless=lossless, method=6)
    if lossless and ImageChops.difference(picture, Image.open(packed).convert("RGB")).getbbox():
        raise SystemExit(f"{path.name}: the lossless copy does not match. Stopped.")
    out.parent.mkdir(parents=True, exist_ok=True)
    out.with_name(out.name + (f".{width}" if width else "") + ".webp").write_bytes(packed.getvalue())
    return len(packed.getvalue())


def main() -> int:
    shutil.rmtree(config.PACKED_DIR, ignore_errors=True)
    before = after = 0
    jobs = [(p, p.relative_to(assets.STATIC).as_posix()) for p in sorted(assets.STATIC.rglob("*"))
            if p.suffix in TEXT and p.stat().st_size >= SMALLEST]
    jobs.append((assets.chart_library(), "plotly.min.js"))
    for path, name in jobs:
        data = path.read_bytes()
        size = pack_text(data, config.PACKED_DIR / name)
        before, after = before + len(data), after + size
    for name, lossless in (("earth_albedo.png", False), ("earth_masks.png", True)):
        path = assets.STATIC / "img" / "earth" / name
        size = pack_map(path, config.PACKED_DIR / "img" / "earth" / name, lossless)
        before, after = before + path.stat().st_size, after + size
        pack_map(path, config.PACKED_DIR / "img" / "earth" / name, lossless, width=1024)
    print(f"Packed {len(jobs) + 2} files into {config.PACKED_DIR.name}/: "
          f"{before / 1e6:.1f} MB is now {after / 1e6:.1f} MB.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
