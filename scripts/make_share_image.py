"""make_share_image.py: the picture people see when they share Emolé's address (Step 6, E-191).

    pip install brotli                    once: it unpacks the website's fonts
    python scripts/make_share_image.py    writes web/static/img/share.jpg (1200 x 630)

LinkedIn, X, WhatsApp and others read the page's "og:image" line and show this file. It is
made from the site's own Earth and fonts. Run it again only if the design changes.
"""
import io
import sys
from pathlib import Path

from fontTools.ttLib import TTFont
from fontTools.varLib import instancer
from PIL import Image, ImageDraw, ImageFont

STATIC = Path(__file__).resolve().parent.parent / "web" / "static"
OUT = STATIC / "img" / "share.jpg"
SIZE = (1200, 630)
DEEP, FOREST, LIGHT, SAGE, GOLD = "#0F2A1E", "#1B4332", "#F1F6EF", "#A9C7B2", "#F3D67E"


def font(name: str, weight: int, size: int):
    """One of the website's fonts (.woff2) at one weight, as Pillow can read it."""
    source = TTFont(STATIC / "fonts" / f"{name}.woff2")
    axes = {a.axisTag: a.defaultValue for a in source["fvar"].axes}
    fixed = instancer.instantiateVariableFont(source, axes | {"wght": weight})
    fixed.flavor = None
    buffer = io.BytesIO()
    fixed.save(buffer)
    buffer.seek(0)
    return ImageFont.truetype(buffer, size)


def main() -> int:
    picture = Image.new("RGB", SIZE, DEEP)
    glow = Image.radial_gradient("L").resize((1100, 1100))                    # dark in the middle
    glow = glow.point(lambda v: int(max(0, 150 - v) * 1.1))
    picture.paste(Image.new("RGB", glow.size, FOREST), (420, -240), glow)
    earth = Image.open(STATIC / "img" / "earth" / "earth_still.webp").convert("RGBA")
    earth = earth.resize((680, 680), Image.LANCZOS)
    picture.paste(earth, (642, -25), earth)
    draw = ImageDraw.Draw(picture)
    draw.text((70, 120), "Emolé", font=font("fraunces-latin", 600, 112), fill=LIGHT)
    big = font("fraunces-latin", 600, 42)
    draw.text((72, 278), "Ask about any country.", font=big, fill=GOLD)
    draw.text((72, 334), "See how she got the answer.", font=big, fill=GOLD)
    small = font("inter-latin", 400, 25)
    draw.text((74, 430), "Economy, energy, health, internet and air travel.", font=small, fill=SAGE)
    draw.text((74, 468), "Free to try. No sign-up.", font=small, fill=SAGE)
    picture.save(OUT, "JPEG", quality=90, optimize=True, progressive=True)
    print(f"Wrote {OUT.relative_to(STATIC.parent.parent)}: {OUT.stat().st_size // 1000} KB")
    return 0


if __name__ == "__main__":
    sys.exit(main())
