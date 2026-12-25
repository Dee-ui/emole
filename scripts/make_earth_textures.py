"""make_earth_textures.py: build the Earth that Emolé's orb is made of.

Run once (and again only if you change the look):
    pip install -r requirements-tools.txt      (numpy, Pillow, opencv-python-headless, pyshp)
    python scripts/make_earth_textures.py

What it makes, in web/static/img/earth/:
    earth_albedo.png       2048 x 1024  the ground and sea colours, flat map (equirectangular)
    earth_masks.png        2048 x 1024  three grey maps in one picture, one per colour channel:
                                        red = cloud cover (0 clear, 255 thick),
                                        green = Africa's gold coastline glow,
                                        blue = open sea (for the sun glint)
    earth_still.webp       1200 x 1200  the finished Earth, resting on Africa, with glow
    earth_still_512.webp    512 x 512   the same, smaller (orb fallback, hero before WebGL loads)
    earth_mark_96.png        96 x 96    the same, tiny (logo and the mark beside each answer)

The two flat maps are what the WebGL orb wraps round its sphere and turns. The still
pictures are for places with no WebGL and for visitors who switch motion off.

Step 4 group 2 (decision E-142): the bundle's version wrote clouds and the Africa glow as two
grey pictures and kept the sea mask to itself, but the orb needs the sea mask too (the sun
glint shines only on open sea). All three now travel in one picture, earth_masks.png: one
download instead of three, and the live orb matches the still exactly.

Where the land shapes come from: Natural Earth, 1:110m countries (public domain,
naturalearthdata.com). The script downloads the zip once into data/raw/naturalearth/.
If the download is blocked, download it yourself from the URL below, unzip it into that
folder, or pass any copy of the shapefile with --shp.
Everything else (colours, clouds, light) is made in code. No photo is used anywhere.

This is the exact look the owner approved on the design canvas on 12 December 2026
(Context Section 9.5). The noise seeds are fixed, so every run gives the same Earth.
"""
import argparse
import io
import sys
import urllib.request
import zipfile
from pathlib import Path

import cv2
import numpy as np
import shapefile  # the pyshp package
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
NE_URL = "https://naciscdn.org/naturalearth/110m/cultural/ne_110m_admin_0_countries.zip"
NE_DIR = ROOT / "data" / "raw" / "naturalearth"
OUT_DIR = ROOT / "web" / "static" / "img" / "earth"
W, H = 4096, 2048                     # worked at this size, saved at half size

# ---- the look (keep in step with Context Section 9.5 and the orb shader) ----
SUN = np.array([-0.62, 0.48, 0.62], np.float32)      # light from the top left, viewer at +z
TILT_DEG = 9.0                                       # camera tilted 9 degrees north
REST_LON_DEG = 14.0                                  # resting view: Africa faces the viewer


def find_shapefile(given: str = None) -> Path:
    if given:
        return Path(given)
    found = sorted(NE_DIR.glob("*.shp"))
    if found:
        return found[0]
    NE_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Downloading Natural Earth countries (about 200 KB) from {NE_URL}")
    try:
        data = urllib.request.urlopen(NE_URL, timeout=60).read()
    except Exception as e:
        raise SystemExit(f"Download failed ({e}). Download {NE_URL} in a browser, unzip it into "
                         f"{NE_DIR}, then run this script again.") from None
    zipfile.ZipFile(io.BytesIO(data)).extractall(NE_DIR)
    return sorted(NE_DIR.glob("*.shp"))[0]


def c(hexcode: str) -> np.ndarray:
    return np.array([int(hexcode[i:i + 2], 16) for i in (1, 3, 5)], np.float32) / 255


def mix(a, b, t):
    return a * (1 - t[..., None]) + b * t[..., None]


def fbm(octaves, base, seed, stretch=1.0, gain=0.52):
    """Layered smooth noise that wraps east to west, so the map has no seam."""
    r = np.random.default_rng(seed)
    out = np.zeros((H, W), np.float32)
    amp, tot = 1.0, 0.0
    for i in range(octaves):
        gw = int(base * 2 ** i * stretch) + 2
        gh = int(base * 2 ** i / 2) + 2
        g = r.random((gh, gw)).astype(np.float32)
        g = np.concatenate([g, g[:, :1]], axis=1)
        out += amp * cv2.resize(g, (W, H), interpolation=cv2.INTER_CUBIC)
        tot += amp
        amp *= gain
    return out / tot


def build_maps(shp_path: Path):
    """Returns albedo (H, W, 3), clouds (H, W), africa_glow (H, W), sea (H, W), all 0 to 1."""
    land_img, afr_img = Image.new("L", (W, H), 0), Image.new("L", (W, H), 0)
    dl, da = ImageDraw.Draw(land_img), ImageDraw.Draw(afr_img)
    for sr in shapefile.Reader(str(shp_path)).shapeRecords():
        rec = {k.lower(): v for k, v in sr.record.as_dict().items()}
        is_africa = str(rec.get("continent", "")).lower() == "africa"
        pts, parts = sr.shape.points, list(sr.shape.parts) + [len(sr.shape.points)]
        for a, b in zip(parts[:-1], parts[1:], strict=True):
            poly = [((lon + 180) / 360 * W, (90 - lat) / 180 * H) for lon, lat in pts[a:b]]
            if len(poly) > 2:
                dl.polygon(poly, fill=255)
                if is_africa:
                    da.polygon(poly, fill=255)
    land = cv2.GaussianBlur(np.asarray(land_img, np.float32) / 255, (0, 0), 1.6)
    afr_raw = np.asarray(afr_img, np.float32) / 255
    if afr_raw.max() == 0:
        raise SystemExit("No African countries found in the shapefile (no 'continent' field?).")
    afr = cv2.GaussianBlur(afr_raw, (0, 0), 1.6)
    ab = cv2.GaussianBlur(afr_raw, (0, 0), 3.0)
    afr_line = np.clip(ab * (1 - ab) * 4, 0, 1) ** 1.5                 # thin coastline
    afr_halo = cv2.GaussianBlur(afr_raw, (0, 0), 14) * (1 - afr)       # light just off the coast
    africa_glow = np.clip(afr_line * 0.42 + afr_halo * 0.32, 0, 1)
    afr_big = cv2.GaussianBlur(afr_raw, (0, 0), 30)

    lat = np.linspace(90, -90, H, dtype=np.float32)[:, None] * np.ones((1, W), np.float32)
    n1, n2, n3 = fbm(9, 7, 1), fbm(8, 12, 2), fbm(6, 40, 5)

    def full(hx):
        return np.broadcast_to(c(hx), (H, W, 3))

    near = cv2.GaussianBlur(land, (0, 0), 18)
    inland = cv2.GaussianBlur(land, (0, 0), 40)
    ocean = mix(full("#041D22"), full("#0A3A40"), np.clip(n2 * 1.3 - 0.25, 0, 1))
    ocean = mix(ocean, full("#1C6E68"), np.clip(near * 1.5, 0, 1) * 0.7)

    t = np.clip((n1 - 0.32) * 2.4 + (n3 - 0.5) * 0.8, 0, 1)
    ground = mix(full("#235C31"), full("#5C9B50"), t)
    ground = mix(ground, full("#A6C47F"), np.clip((n2 - 0.56) * 3, 0, 1) * 0.55)
    ground = ground * (0.88 + 0.24 * n3)[..., None]
    band = np.exp(-((np.abs(lat) - 22) / 8.0) ** 2) * np.where(lat > 0, 1.0, 0.55)
    dn = n1 * 0.6 + n2 * 0.4 + (n3 - 0.5) * 0.25
    desert = np.clip(band * np.clip((dn - 0.40) / 0.16, 0, 1)
                     * np.clip((inland - 0.35) / 0.35, 0, 1) * 1.5, 0, 1) * (0.85 + 0.3 * n3)
    ground = mix(ground, full("#C7A45A"), np.clip(desert, 0, 1))
    polar = np.clip((np.abs(lat) - 64) / 8 + (n2 - 0.5), 0, 1)
    ground = mix(ground, full("#DCEBDF"), polar)
    albedo = mix(ocean, ground, land)
    # Africa a touch richer (decision DR-03)
    albedo = mix(albedo, np.clip(albedo * np.array([1.06, 1.14, 1.02], np.float32) + 0.01, 0, 1), afr)
    sea_ice = np.clip((np.abs(lat) - 72) / 6, 0, 1) * (1 - land)
    albedo = mix(albedo, full("#CFE2D6"), sea_ice)

    cl = fbm(9, 6, 3, stretch=1.7, gain=0.62) * 0.75 + fbm(5, 70, 4, stretch=1.4, gain=0.6) * 0.25
    gx, gy = np.meshgrid(np.arange(W, dtype=np.float32), np.arange(H, dtype=np.float32))
    wx = (fbm(5, 4, 10) - 0.5) * W * 0.07
    wy = (fbm(5, 4, 11) - 0.5) * H * 0.07
    cl = cv2.remap(cl, gx + wx, gy + wy, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    belt = (0.62 + 0.38 * np.exp(-((np.abs(lat) - 50) / 13) ** 2)
            + 0.22 * np.exp(-(lat / 6) ** 2) - 0.25 * band)
    clouds = np.clip((cl * belt - 0.41) / 0.13, 0, 1) ** 1.5 * 0.95
    clouds *= 1 - 0.55 * np.clip(afr_big * 1.4, 0, 1)                  # fewer clouds over Africa
    sea = (1 - land) * (1 - sea_ice)
    return np.clip(albedo, 0, 1), clouds, africa_glow, sea


def render_still(S, albedo, clouds, glow, sea, lon_deg=REST_LON_DEG) -> Image.Image:
    """The finished Earth seen from space, with the same light and gloss as the orb shader."""
    R, cx = S * 0.40, S / 2
    lat0, lon0 = np.radians(TILT_DEG), np.radians(lon_deg)
    ys, xs = np.mgrid[0:S, 0:S].astype(np.float32)
    x, y = (xs + 0.5 - cx) / R, (cx - ys - 0.5) / R
    r2 = x * x + y * y
    inside = r2 <= 1
    z = np.sqrt(np.clip(1 - r2, 0, 1))
    plat = np.arcsin(np.clip(z * np.sin(lat0) + y * np.cos(lat0), -1, 1))
    plon = lon0 + np.arctan2(x, z * np.cos(lat0) - y * np.sin(lat0))
    mx = (((np.degrees(plon) + 180) % 360) / 360 * W).astype(np.float32)
    my = ((90 - np.degrees(plat)) / 180 * H).astype(np.float32)

    def rm(img):
        return cv2.remap(img.astype(np.float32), mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)
    A, C, E, Sea = rm(albedo), rm(clouds), rm(glow), rm(sea)

    L = SUN / np.linalg.norm(SUN)
    day = np.clip((x * L[0] + y * L[1] + z * L[2] + 0.12) / 0.6, 0, 1) ** 1.3
    col = A * (0.07 + 1.08 * day)[..., None] + c("#06170F") * (1 - day)[..., None] * 0.6
    col = mix(col, c("#F3F9F1") * (0.18 + 0.95 * day)[..., None], C)
    Hv = L + np.array([0, 0, 1], np.float32)
    Hv /= np.linalg.norm(Hv)
    nh = np.clip(x * Hv[0] + y * Hv[1] + z * Hv[2], 0, 1)
    col += c("#FFE9B0") * (nh ** 70 * Sea * (1 - C) * day * 0.9)[..., None]          # sun glint on the sea
    col += c("#FFF6DC") * ((nh ** 22 * 0.16 + nh ** 240 * 0.55) * day * inside)[..., None]   # gloss
    col += c("#F4D27C") * (E * (0.35 + 0.65 * day) * (1 - 0.6 * C))[..., None]     # Africa glow
    rim = (1 - z) ** 3.2
    col = mix(col, c("#BFF0CF") * (0.35 + 0.9 * day)[..., None], np.clip(rim, 0, 1))
    col = np.clip(col, 0, 1)

    rr = np.sqrt(r2)
    alpha = np.clip((1 - rr) * R * 1.2, 0, 1)
    sunside = np.clip((x * L[0] + y * L[1]) / np.maximum(rr, 1e-3) * 0.5 + 0.5, 0, 1)
    halo = np.exp(-np.clip(rr - 1, 0, None) * 22) * (0.25 + 0.75 * sunside) * (rr > 0.995)
    mint, gold = np.broadcast_to(c("#7FD6A0"), (S, S, 3)), np.broadcast_to(c("#F2D27A"), (S, S, 3))
    hcol = mix(mint, gold, sunside ** 2)
    rgb = col * alpha[..., None] + hcol * halo[..., None] * (1 - alpha)[..., None]
    a = np.clip(alpha + halo * 0.85 * (1 - alpha), 0, 1)
    rgb = np.where(a[..., None] > 0, rgb / np.maximum(a[..., None], 1e-4), 0)
    return Image.fromarray((np.dstack([np.clip(rgb, 0, 1), a]) * 255).astype(np.uint8), "RGBA")


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--shp", help="path to a Natural Earth countries .shp (optional)")
    args = ap.parse_args()
    shp = find_shapefile(args.shp)
    print(f"Land shapes: {shp}")
    albedo, clouds, glow, sea = build_maps(shp)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    half = (W // 2, H // 2)
    Image.fromarray((cv2.resize(albedo, half, interpolation=cv2.INTER_AREA) * 255).astype(np.uint8), "RGB") \
        .save(OUT_DIR / "earth_albedo.png")
    masks = np.dstack([cv2.resize(a, half, interpolation=cv2.INTER_AREA) for a in (clouds, glow, sea)])
    Image.fromarray((np.clip(masks, 0, 1) * 255).astype(np.uint8), "RGB").save(OUT_DIR / "earth_masks.png")
    for old in ("earth_clouds.png", "earth_africa_glow.png"):      # names used before E-142
        (OUT_DIR / old).unlink(missing_ok=True)
    still = render_still(1200, albedo, clouds, glow, sea)
    still.save(OUT_DIR / "earth_still.webp", quality=88, method=4)
    still.resize((512, 512), Image.LANCZOS).save(OUT_DIR / "earth_still_512.webp", quality=88, method=4)
    still.resize((96, 96), Image.LANCZOS).save(OUT_DIR / "earth_mark_96.png")
    for p in sorted(OUT_DIR.iterdir()):
        print(f"  wrote {p.relative_to(ROOT)}  ({p.stat().st_size / 1024:.0f} KB)")
    print("Done. Open earth_still.webp to check the look before building the orb.")


if __name__ == "__main__":
    sys.exit(main())
