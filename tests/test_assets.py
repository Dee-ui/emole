"""The website's own files (Step 4 group 2): the self-hosted fonts, the Earth pictures, the one
spin setting and the chart colours. These are committed files, so CI checks them on every push."""
import re

import pytest
from PIL import Image

from emole import config
from emole.pipeline import visualizer

STATIC = config.PROJECT_ROOT / "web" / "static"


def test_the_fonts_are_in_place_and_match_their_fingerprints():
    """Run scripts/download_fonts.py once and commit web/static/fonts/ (decision E-121)."""
    import hashlib
    import importlib.util
    script = config.PROJECT_ROOT / "scripts" / "download_fonts.py"
    spec = importlib.util.spec_from_file_location("download_fonts", script)
    fonts = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(fonts)
    for name, digest in fonts.expected_files().items():
        path = STATIC / "fonts" / name
        assert path.is_file(), f"missing {path.name}: run python scripts/download_fonts.py and commit it"
        assert hashlib.sha256(path.read_bytes()).hexdigest() == digest, name


def test_every_font_file_named_in_the_stylesheet_exists():
    css = (STATIC / "css" / "fonts.css").read_text(encoding="utf-8")
    names = re.findall(r"/static/fonts/([\w.-]+\.woff2)", css)
    assert len(names) == 7
    for name in names:
        assert (STATIC / "fonts" / name).is_file(), name


@pytest.mark.parametrize("name,size", [
    ("earth_albedo.png", (2048, 1024)), ("earth_masks.png", (2048, 1024)),
    ("earth_still.webp", (1200, 1200)), ("earth_still_512.webp", (512, 512)), ("earth_mark_96.png", (96, 96)),
])
def test_the_earth_pictures_are_in_place(name, size):
    """Made by scripts/make_earth_textures.py and committed. The maps must be 2048 x 1024:
    powers of two, so the orb can wrap them round the globe in every browser."""
    path = STATIC / "img" / "earth" / name
    assert path.is_file(), f"missing {name}: run python scripts/make_earth_textures.py and commit it"
    with Image.open(path) as im:
        assert im.size == size


def test_the_spin_is_one_setting_at_16_seconds():
    """Decision E-118: one full turn every 16 seconds, set in one place, used by every page."""
    orb = (STATIC / "js" / "orb.js").read_text(encoding="utf-8")
    assert re.findall(r"const TURN_SECONDS = (\d+);", orb) == ["16"]
    assert orb.count("TURN_SECONDS") >= 3
    for page in ("landing.js", "app.js"):
        assert "TURN_SECONDS" not in (STATIC / "js" / page).read_text(encoding="utf-8"), page


def _luminance(hexcode: str) -> float:
    def channel(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (channel(int(hexcode[i:i + 2], 16)) for i in (1, 3, 5))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def test_every_chart_colour_stands_out_on_white():
    """Lines and bars need at least 3:1 contrast with the background (WCAG 1.4.11; E-147)."""
    for colour in visualizer.COLORWAY:
        ratio = 1.05 / (_luminance(colour) + 0.05)
        assert ratio >= 3.0, f"{colour} has {ratio:.2f}:1 on white"
    assert visualizer.COLORWAY[:2] == ["#B07D12", "#2D6A4F"]


def test_no_page_loads_anything_from_another_website():
    for page in STATIC.glob("*.html"):
        text = page.read_text(encoding="utf-8")
        for src in re.findall(r'(?:src|href)="([^"]+)"', text):
            if src.startswith(("http://", "https://")):
                assert re.search(r'<a [^>]*href="' + re.escape(src), text), f"{page.name} loads {src}"
