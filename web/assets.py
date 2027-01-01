"""assets.py: sends the site's files small and lets browsers keep them (Step 5, E-178).

Why it matters: Render's free plan includes 5 GB of outgoing traffic a month, and WITHOUT a
payment card it switches the site off for the rest of the month once that is used. Sent as
they are, the files behind one visit weigh about 7 MB. Packed, they weigh well under 1 MB.

How it works:
  scripts/pack_static.py   (run while the Docker image is built) makes a packed copy of every
                           text file in web/packed/: Brotli (.br) and gzip (.gz). It also makes
                           WebP copies of the two Earth maps. Packing happens once, at build
                           time, because the free server's processor is far too small to do it
                           for every visitor.
  PackedStatic             serves the packed copy when it exists and the browser says it can
                           read it; otherwise the normal file. On a laptop, where nothing was
                           packed, everything works exactly as before.

How long a browser may keep a file:
  a page                       asked for again every time (so a new release shows at once)
  a file with ?v=<version>     a year: a new release has a new version, so a new address
  fonts, pictures, vendor/     a week
  any other script or style    checked every time (a tiny "not changed" reply when it is the same)
"""
import hashlib
import mimetypes
import re
from pathlib import Path

from starlette.datastructures import Headers
from starlette.responses import FileResponse
from starlette.staticfiles import NotModifiedResponse, StaticFiles

from emole import config

STATIC = Path(__file__).resolve().parent / "static"
A_YEAR = "public, max-age=31536000, immutable"
A_WEEK = "public, max-age=604800"
CHECK = "no-cache"                                   # keep it, but ask each time whether it changed
SLOW_CHANGING = (".woff2", ".png", ".jpg", ".webp", ".wav", ".mp3", ".wasm")
OWN_FILE = re.compile(r'((?:src|href)=")(/static/(?:css|js)/[^"?]+|/vendor/plotly\.min\.js)(")')


def packed_copy(name: str, headers: Headers, small: bool = False):
    """(path, headers) of the best packed copy this browser can read, or (None, {}). `small`:
    a phone asked for the half-size copy of an Earth map (?size=1024, Step 6, E-189)."""
    base = config.PACKED_DIR / name
    if name.endswith(".png"):
        webp = base.with_name(base.name + ".webp")
        if small and base.with_name(base.name + ".1024.webp").is_file():
            webp = base.with_name(base.name + ".1024.webp")
        if "image/webp" in headers.get("accept", "") and webp.is_file():
            return webp, {"Vary": "Accept", "Content-Type": "image/webp"}
        return None, {}
    accepted = {part.split(";")[0].strip().lower() for part in headers.get("accept-encoding", "").split(",")
                if not re.search(r";\s*q=0(\.0*)?\s*$", part)}
    for coding, ending in (("br", ".br"), ("gzip", ".gz")):
        path = base.with_name(base.name + ending)
        if coding in accepted and path.is_file():
            return path, {"Vary": "Accept-Encoding", "Content-Encoding": coding}
    return None, {}


def send(path: Path, name: str, scope, cache: str):
    """The file, packed when possible, or a tiny "not changed" reply."""
    asked = Headers(scope=scope)
    packed, extra = packed_copy(name, asked, b"size=1024" in scope.get("query_string", b""))
    if packed and packed.stat().st_mtime < path.stat().st_mtime:      # packed before the file changed
        packed, extra = None, {}
    kind = extra.pop("Content-Type", None) or mimetypes.guess_type(name)[0] or "application/octet-stream"
    chosen = packed or path
    reply = FileResponse(chosen, media_type=kind, stat_result=chosen.stat(),
                         headers={"Cache-Control": cache, **extra})
    if asked.get("if-none-match") and reply.headers["etag"] in \
            [t.strip().removeprefix("W/") for t in asked["if-none-match"].split(",")]:
        return NotModifiedResponse(reply.headers)
    return reply


class PackedStatic(StaticFiles):
    async def get_response(self, path: str, scope):
        name = path.replace("\\", "/")
        full, stat = self.lookup_path(path)          # refuses anything outside the folder
        if stat is None or scope["method"] not in ("GET", "HEAD") or not Path(full).is_file():
            return await super().get_response(path, scope)
        versioned = b"v=" in scope.get("query_string", b"")
        slow = name.endswith(SLOW_CHANGING) or name.startswith("vendor/")
        cache = A_YEAR if versioned else A_WEEK if slow else CHECK
        if name.endswith((".wav", ".mp3")):                    # sound: players ask for parts of the file
            reply = await super().get_response(path, scope)
            reply.headers["Cache-Control"] = cache
            return reply
        return send(Path(full), name, scope, cache)


def site_version() -> str:
    """A short mark that changes when any script, style or the chart library changes."""
    mark = hashlib.sha256()
    for path in sorted([*STATIC.glob("css/*.css"), *STATIC.glob("js/*.js"), chart_library()]):
        mark.update(path.name.encode())
        mark.update(path.read_bytes())
    return mark.hexdigest()[:10]


def page(name: str, version: str) -> str:
    """A page with ?v=<version> added to each of its own scripts and styles."""
    html = (STATIC / name).read_text(encoding="utf-8")
    return OWN_FILE.sub(rf"\g<1>\g<2>?v={version}\g<3>", html)


def chart_library() -> Path:
    """Plotly for the browser. The "basic" edition (lines, bars, pies: all Emolé draws) is a
    quarter of the size; it is used once scripts/download_browser_voice.py has fetched it. The
    full edition from the installed plotly package is the fallback. Same version, so the same
    charts (a test checks that)."""
    basic = config.VENDOR_DIR / "plotly-basic.min.js"
    if basic.is_file():
        return basic
    import plotly
    return Path(plotly.__file__).resolve().parent / "package_data" / "plotly.min.js"
