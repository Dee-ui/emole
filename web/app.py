"""app.py: Emolé's website (Step 4). Run it from the project folder:

    python -m web.app            then open http://127.0.0.1:8000

What lives where:
  web/app.py      the server: pages, sign-in, and the /api/... addresses the page calls
  web/limits.py   the public demo's daily limits (public mode only)
  web/auth.py     sign-in and lock-out (team mode, and local mode if EMOLE_LOCAL_LOGIN is on)
  web/store.py    saved chats (local and team modes; public mode saves nothing)
  web/static/     the pages, styles, scripts, fonts and Earth pictures the browser loads

The pages (Step 4 group 2): / the landing page, /app the chat, /login (team mode), /credits.
The landing and credits pages, and their data (/api/site, /api/credits), open without a
sign-in in every mode: they hold public facts only. The look is described in docs/DESIGN.md.

Every question goes through engine.ask(), exactly like the terminal chat and the evaluation,
so the Step 3 scores measure what a visitor gets.

The three modes (EMOLE_MODE in .env, Context 6.2):
  local    one person on their own computer; chats saved; sign-in optional
  team     inside an organisation; sign-in with lock-out and roles; chats saved per user
  public   the open demo; no sign-in; nothing saved on the server; daily limits
"""
import json
import mimetypes
import os
import secrets
import threading
from collections import OrderedDict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from pydantic import BaseModel, Field
from starlette.middleware.sessions import SessionMiddleware

from emole import config
from emole.data import coverage, sources
from emole.evaluation import security
from emole.pipeline import catalog, engine, llm, prompts, responder, visualizer
from web import assets, auth, store, voice
from web.limits import Limiter
from web.speech_text import speech_chunks

WEB_DIR = Path(__file__).resolve().parent
STATIC = WEB_DIR / "static"
SAMPLES_FILE = STATIC / "samples.json"
SAMPLE_GROUPS = ("M", "O", "L", "É", "How she behaves")
SAMPLE_KINDS = ("Ranking", "Trend", "Compare", "Group", "Cross-industry", "Guardrail")
OPEN_API = ("/api/session", "/api/login", "/api/logout", "/api/site", "/api/credits")  # no sign-in needed
CACHE_KINDS = ("text", "chart", "no_data", "chat", "unknown_name")

# The browser may load files only from this site. Scripts: this site's files only, never
# inline. Styles: inline style attributes are allowed because the chart library (plotly.js)
# sets them as it draws (decision E-133); a style cannot run code.
# Her voice in the browser (E-165, the Step 4 close-out) adds two narrow permissions:
#   'wasm-unsafe-eval'  lets this site's own WebAssembly files run (the voice engine and
#                       eSpeak); it does NOT allow eval() or any script from elsewhere
#   connect-src Hugging Face  the browser may download the model files from there (data
#                       only, never scripts); *.hf.co is where its downloads are served from
CSP = ("default-src 'self'; script-src 'self' 'wasm-unsafe-eval'; style-src 'self' 'unsafe-inline'; "
       "img-src 'self' data: blob:; media-src 'self' blob:; "
       "connect-src 'self' https://huggingface.co https://*.huggingface.co https://*.hf.co; "
       "font-src 'self'; worker-src 'self'; "
       "object-src 'none'; base-uri 'none'; form-action 'self'; frame-ancestors 'none'")

# Windows reads these from its registry, which can be wrong or missing; with "nosniff" a wrong
# type stops a script, so the site states them itself.
for _type, _ext in (("text/javascript", ".js"), ("text/javascript", ".mjs"), ("application/wasm", ".wasm"),
                    ("font/woff2", ".woff2"), ("audio/wav", ".wav"), ("audio/mpeg", ".mp3")):
    mimetypes.add_type(_type, _ext)


# ---------------------------------------------------------------------------
# REQUEST BODIES (checked before anything runs)
# ---------------------------------------------------------------------------
class AskIn(BaseModel):
    question: str = Field(min_length=1, max_length=4000)
    history: list[Annotated[str, Field(max_length=4000)]] = Field(default_factory=list, max_length=10)


class ChatAskIn(BaseModel):
    question: str = Field(min_length=1, max_length=4000)


class SpeakIn(BaseModel):
    text: str = Field(min_length=1, max_length=1200)


PHONEME_LETTERS = r"^[ˈˌːaæɑɐɒbdðeəɛɜfɡhiɪjklmnŋoɔprɹsʃtθuʊʌvwzʒ ]+$"   # sounds Kokoro knows


class TryIn(BaseModel):
    """The voice test page (local mode): one candidate voice and way of saying her name."""
    voice: str = Field(min_length=4, max_length=20, pattern=r"^[ab][fm]_[a-z]+$")
    phonemes: str = Field(min_length=2, max_length=40, pattern=PHONEME_LETTERS)
    text: str = Field(default="Hello, I'm Emolé, an expert on Movement, Output, Life and Energy.",
                      max_length=300)


class LoginIn(BaseModel):
    username: str = Field(min_length=1, max_length=100)
    password: str = Field(min_length=1, max_length=200)


class TitleIn(BaseModel):
    title: str = Field(min_length=1, max_length=80)


# ---------------------------------------------------------------------------
# SMALL HELPERS
# ---------------------------------------------------------------------------
def client_ip(request: Request) -> str:
    """The visitor's address. Empty CLIENT_IP_HEADER = the connection itself. A header is read
    only when it is named in the settings, because anyone can send any header: only the one
    your own proxy writes can be trusted (docs/LIMITS.md)."""
    header = config.CLIENT_IP_HEADER
    if header:
        value = request.headers.get(header, "")
        if header == "x-forwarded-for":
            parts = [p.strip() for p in value.split(",") if p.strip()]
            if len(parts) >= config.PROXY_HOPS > 0:
                return parts[-config.PROXY_HOPS]
        elif value.strip():
            return value.strip()
    return request.client.host if request.client else "?"


def country_of(request: Request) -> str:
    """The visitor's two-letter country from the trusted header, or "" when it is not known."""
    code = request.headers.get(config.COUNTRY_HEADER, "") if config.COUNTRY_HEADER else ""
    code = code.strip().upper()
    return code if len(code) == 2 and code.isalpha() and code != "XX" else ""


def left_out_for(request: Request) -> tuple:
    """Providers this visitor may not be answered by (E-179): Gemini's free quota is not for
    people in the EEA, Switzerland or the UK. A country we cannot tell is treated as one."""
    if not config.COUNTRY_HEADER:
        return ()
    code = country_of(request)
    return ("gemini",) if not code or code in config.NO_FREE_GEMINI else ()


def load_samples(path: Path = None) -> list:
    """The one list of sample questions (decision E-129), checked. A broken list stops the
    server at start-up rather than showing visitors a half-working sidebar."""
    items = json.loads(Path(path or SAMPLES_FILE).read_text(encoding="utf-8"))
    if not isinstance(items, list) or not 8 <= len(items) <= 10:
        raise ValueError("samples.json must hold 8 to 10 questions")
    for s in items:
        if set(s) != {"text", "group", "kind", "landing"}:
            raise ValueError(f"sample {s!r} must have exactly text, group, kind and landing")
        if not isinstance(s["text"], str) or not 10 <= len(s["text"]) <= 160:
            raise ValueError(f"sample text must be 10 to 160 characters: {s['text']!r}")
        if s["group"] not in SAMPLE_GROUPS or s["kind"] not in SAMPLE_KINDS:
            raise ValueError(f"sample {s['text']!r}: group must be one of {SAMPLE_GROUPS}, "
                             f"kind one of {SAMPLE_KINDS}")
        if not isinstance(s["landing"], bool):
            raise ValueError(f"sample {s['text']!r}: landing must be true or false")
    if sum(s["landing"] for s in items) != 3:
        raise ValueError("exactly three samples must have landing: true")
    for letter in ("M", "O", "L", "É"):
        if not any(s["group"] == letter for s in items):
            raise ValueError(f"no sample for {letter}")
    return items


class AnswerMemory:
    """Answers kept in memory, so the same question on the same data, prompts and models is
    answered at once (the earlier build's answer cache, decision E-134). Any change to the
    data, the prompt version or the chain starts afresh. A remembered answer counts against
    the daily limit exactly as the first one did."""

    def __init__(self, size: int):
        self.size, self._items, self._lock = size, OrderedDict(), threading.Lock()

    @staticmethod
    def key(question: str, history: list) -> tuple:
        try:
            data_version = config.DB_PATH.stat().st_mtime
        except OSError:
            data_version = None
        chain = tuple(link.name for link in llm.chain())
        norm = lambda q: " ".join(q.lower().split()).strip(" ?.!")  # noqa: E731
        return (norm(question), tuple(norm(h) for h in engine.clean_history(history)), data_version,
                prompts.PROMPT_VERSION, chain)

    def get(self, key):
        with self._lock:
            if key in self._items:
                self._items.move_to_end(key)
                return self._items[key]
        return None

    def put(self, key, value) -> None:
        if not self.size:
            return
        with self._lock:
            self._items[key] = value
            self._items.move_to_end(key)
            while len(self._items) > self.size:
                self._items.popitem(last=False)


def shape(out: dict) -> dict:
    """What the browser gets for one answer: text only, never HTML (the page shows every
    field with textContent). Notes written by code are kept apart from the sentence."""
    df, chart, sql = out.get("df"), out.get("chart"), out.get("sql")
    csv = df.to_csv(index=False) if df is not None and len(df) > 1 else None
    notes = [str(n) for n in out.get("notes") or []]
    kind, sentence = out.get("kind", "error"), out.get("sentence") or out.get("text") or ""
    return {"kind": kind, "sentence": sentence, "spoken": speech_chunks(sentence, kind, notes),
            "notes": notes, "text": out.get("text") or "",
            "resolved": out.get("resolved"), "sql": sql if sql and sql != "NO_SQL" else None,
            "chart": json.loads(chart["figure"]) if chart else None, "csv": csv,
            "seconds": out.get("seconds")}


def lan_address() -> str:
    """This computer's address on the local network, for the start message. Nothing is sent:
    'connecting' a UDP socket only asks the system which network card it would use."""
    import socket
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
    except OSError:
        return ""


def ready_message(mode: str) -> str:
    port = config.WEB_PORT
    online = os.environ.get("RENDER_EXTERNAL_URL")
    if online:
        return f"\nEmolé ({mode} mode, version {config.VERSION}) is ready at {online}\n"
    lines = [f"\nEmolé ({mode} mode) is ready."]
    if config.WEB_HOST in ("0.0.0.0", "::"):
        lines.append(f"  On this computer:            http://127.0.0.1:{port}")
        here = lan_address()
        if here and not here.startswith("127."):
            lines.append(f"  From others on your network: http://{here}:{port}  (docs/TEAM_SETUP.md)")
    else:
        lines.append(f"  Open http://{config.WEB_HOST}:{port}")
    return "\n".join(lines) + "\n"


def get_ready() -> None:
    """Do the slow first-time work before the first visitor asks: load the model clients and
    draw one chart that nobody sees. No model is called. Never stops the website."""
    try:
        import pandas as pd
        llm.prepare_hosted()
        few = pd.DataFrame({"country": ["A", "B", "C"], "year": [2023] * 3, "population": [3.0, 2.0, 1.0]})
        visualizer.build_chart("Which countries have the most people?", few, save_files=False)
    except Exception as e:
        print(f"[ready] first-time work skipped ({type(e).__name__}: {e})")


def site_facts() -> dict:
    """The figures the landing page shows, read from the evidence, never typed in (E-122).
    A missing file shows as None, and the page then leaves that tile out."""
    facts = {"attacks": None, "accuracy": None}
    try:
        facts["attacks"] = len(security.load_cases())
    except Exception:
        pass
    try:
        results = [json.loads(line) for line in
                   (config.SITE_ACCURACY_RUN / "results.jsonl").read_text(encoding="utf-8").splitlines()
                   if line.strip()]
        meta = json.loads((config.SITE_ACCURACY_RUN / "summary.json").read_text(encoding="utf-8"))
        facts["accuracy"] = {"passed": sum(1 for r in results if r.get("ok")), "total": len(results),
                             "model": meta.get("model", ""), "date": str(meta.get("finished", ""))[:10]}
    except Exception:
        pass
    return facts


def credits_list() -> list:
    """One line of credit per measure, from data/sources.yaml (who made it, where Emolé got it,
    the download day, the licence), in the citation form of docs/DATA.md section 9."""
    from emole.pipeline.columns import COLUMNS
    try:
        built = json.loads((config.PROCESSED_DIR / "build_info.json").read_text(encoding="utf-8"))
        downloaded = {k: v.get("download_date", "") for k, v in built.get("sources", {}).items()}
    except Exception:
        downloaded = {}
    out = []
    for c in sources.load_sources():
        label = COLUMNS.get(c["column"], {}).get("label", c["column"])
        out.append({"letter": c["letter"], "label": label[0].upper() + label[1:],
                    "producer": c["producer"], "licence": c["licence"],
                    "via": "Our World in Data" if c["source"] == "owid" else "World Bank",
                    "downloaded": downloaded.get(c["column"], ""), "url": sources.source_url(c)})
    return out


# ---------------------------------------------------------------------------
# THE APP
# ---------------------------------------------------------------------------
def create_app(mode: str = None, limiter: Limiter = None, warm_up: bool = None,
               announce: bool = True) -> FastAPI:
    """Build the website for one mode. Tests build one per mode, with a fake clock in the limiter
    (announce=False keeps the "ready" line out of test output). The engine reads the mode from
    config.EMOLE_MODE (the provider chain, the "busy" wording), so a real server is always
    started with mode=None, which uses that same setting."""
    mode = (mode or config.EMOLE_MODE).strip().lower()
    if mode not in config.MODES:
        raise ValueError(f"EMOLE_MODE must be one of {', '.join(config.MODES)}, not {mode!r}")
    login_needed = mode == "team" or (mode == "local" and config.LOCAL_LOGIN)
    secret = auth.session_secret()
    limiter = limiter or Limiter(config.DAILY_LIMIT, config.IP_DAILY_LIMIT, config.SITE_DAILY_CAP,
                                 config.FLOOD_PER_MINUTE, config.LIMIT_TZ, secret)
    # Spoken questions on the public demo have their own small limits (E-185).
    listening = Limiter(config.STT_DAILY_LIMIT, config.STT_IP_DAILY_LIMIT, config.STT_SITE_DAILY_CAP,
                        config.FLOOD_PER_MINUTE, config.LIMIT_TZ, secret)
    warm_up = config.WEB_WARM_UP if warm_up is None else warm_up
    memory = AnswerMemory(config.ANSWER_CACHE_SIZE)
    samples = load_samples()
    cover = {"stamp": None, "data": None}
    if mode != "public":
        store.init()

    @asynccontextmanager
    async def lifespan(app):
        catalog.get_facts()                              # fail early if the database is missing
        if login_needed:
            try:
                auth.load_users()
            except auth.NoUsers as e:
                print(f"\nWARNING: {e}\n")
        if warm_up and config.LLM_WARM_UP:
            llm.warm_up()
        if warm_up:
            voice.warm_up(mode)
        if warm_up and mode == "public":
            threading.Thread(target=get_ready, daemon=True).start()
        if announce:
            print(ready_message(mode))
        yield

    app = FastAPI(title="Emolé", docs_url=None, redoc_url=None, openapi_url=None, lifespan=lifespan)
    app.state.mode, app.state.limiter = mode, limiter

    # ------------------------------------------------------------------ security, every request
    @app.middleware("http")
    async def security(request: Request, call_next):
        if request.method in ("POST", "PUT", "PATCH", "DELETE"):
            # 1. A change must come from this site's own page.
            origin = request.headers.get("origin")
            if origin and urlsplit(origin).netloc != request.headers.get("host", ""):
                return JSONResponse({"detail": "Cross-site request blocked"}, status_code=403)
            # 2. A question is a few hundred bytes; refuse anything far bigger before reading it.
            try:
                size = int(request.headers.get("content-length") or 0)
            except ValueError:
                size = config.MAX_REQUEST_BYTES + 1
            recording = request.url.path == "/api/voice/transcribe"      # a short voice clip (local)
            cap = config.MAX_AUDIO_BYTES if recording else config.MAX_REQUEST_BYTES
            if size > cap:
                return JSONResponse({"detail": "Request too large"}, status_code=413)
        # 3. Signed-in modes: every /api address except sign-in needs a session.
        path = request.url.path
        if login_needed and path.startswith("/api/") and path not in OPEN_API \
                and not request.session.get("user"):
            return JSONResponse({"detail": "Not signed in"}, status_code=401)
        response = await call_next(request)
        # 4. Browser safety headers.
        response.headers["Content-Security-Policy"] = CSP
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "no-referrer"
        response.headers["Permissions-Policy"] = "microphone=(self), camera=(), geolocation=()"
        response.headers["Cross-Origin-Opener-Policy"] = "same-origin"
        # With the line above, this makes the page "cross-origin isolated": nothing from other
        # sites can be embedded unless it says it may be, and in return the browser lets her
        # voice engine use several processor cores (E-165). The site embeds nothing from
        # elsewhere; the model download from Hugging Face is a checked (CORS) download.
        response.headers["Cross-Origin-Embedder-Policy"] = "require-corp"
        if config.COOKIE_SECURE:
            response.headers["Strict-Transport-Security"] = "max-age=31536000"
        if path.startswith("/api/"):
            response.headers["Cache-Control"] = "no-store"
        return response

    # Added after, so it runs first and the check above can read the session.
    app.add_middleware(SessionMiddleware, secret_key=secret, session_cookie="emole_session",
                       max_age=config.SESSION_HOURS * 3600, same_site="strict",
                       https_only=config.COOKIE_SECURE)
    app.mount("/static", assets.PackedStatic(directory=STATIC), name="static")
    version = assets.site_version()

    def html(name: str) -> HTMLResponse:
        return HTMLResponse(assets.page(name, version), headers={"Cache-Control": "no-cache"})

    def user_of(request: Request) -> str:
        return request.session.get("user") or "local"

    def visitor_of(request: Request) -> str:
        """The random id in this browser's signed cookie (made on the first call)."""
        return request.session.setdefault("visitor", secrets.token_urlsafe(16))

    def links() -> dict:
        return {"demo_video": config.DEMO_VIDEO_URL, "local_setup": config.LOCAL_SETUP_URL}

    def answer(question: str, history: list):
        """(the answer for the browser, whether a model really answered)."""
        key = memory.key(question, history)
        hit = memory.get(key)
        if hit is not None:
            if config.SPEED_LOG:
                print("[speed] 0.0s | answered from memory (the same question was asked before)")
            return dict(hit["payload"], seconds=0.0), hit["used_model"]
        try:
            out = engine.ask(question, history=history, save_chart_files=False)
        except Exception as e:                            # never show the visitor our internals
            print(f"[error] {type(e).__name__}: {e}")
            out = {"kind": "error", "text": "Something went wrong on my side. Please try again.",
                   "used_model": False}
        if config.SPEED_LOG and out.get("speed"):
            print(out["speed"])
        payload, used = shape(out), bool(out.get("used_model"))
        # Her introduction: the page plays the recorded clip instead of a browser voice (E-158).
        payload["intro"] = payload["kind"] == "chat" and bool(responder.WHO.search(question)
                                                               or responder.GREETING.search(question))
        # A fixed reply that was recorded plays as one clip, with no pause inside it (E-183).
        said = voice.recording(payload["spoken"]) if payload["kind"] == "chat" and not used else None
        payload["recording"] = f"/static/audio/{said.name}" if said and said.exists() else None
        if payload["kind"] in CACHE_KINDS:
            memory.put(key, {"payload": payload, "used_model": used})
        return payload, used

    def coverage_data() -> dict:
        try:
            stamp = config.DB_PATH.stat().st_mtime
        except OSError:
            stamp = None
        if cover["stamp"] != stamp or cover["data"] is None:
            cover.update(stamp=stamp, data=coverage.summary())
        return cover["data"]

    def coverage_line() -> str:
        c = coverage_data()
        return f"{c['countries']} countries and territories, {c['year_from']} to {c['year_to']}."

    # ------------------------------------------------------------------ pages
    @app.get("/")
    def home():
        return html("landing.html")      # the same page in every mode

    @app.get("/credits")
    def credits_page():
        return html("credits.html")

    @app.get("/app")
    def chat_page(request: Request):
        if login_needed and not request.session.get("user"):
            return RedirectResponse("/login")
        return html("index.html")

    @app.get("/login")
    def login_page(request: Request):
        if not login_needed or request.session.get("user"):
            return RedirectResponse("/app")
        return html("login.html")

    @app.get("/vendor/plotly.min.js")
    def plotly_js(request: Request):
        """The chart library (same version as the figures the server builds), served by this
        site, so it never comes from another website."""
        cache = assets.A_YEAR if "v" in request.query_params else "public, max-age=86400"
        return assets.send(assets.chart_library(), "plotly.min.js", request.scope, cache)

    @app.api_route("/healthz", methods=["GET", "HEAD"])      # HEAD: what many uptime monitors send
    def health():
        return {"ok": True, "mode": mode, "version": config.VERSION}

    @app.get("/api/address")
    def seen_address(request: Request):
        """Public mode: what this site sees of YOU, the person asking, and nobody else. Nothing
        is stored. scripts/check_live.py uses it to prove that a visitor cannot pretend to be
        someone else and get more questions (Q-22)."""
        if mode != "public":
            raise HTTPException(404, "Not found")
        return {"address": client_ip(request), "read_from": config.CLIENT_IP_HEADER
                if request.headers.get(config.CLIENT_IP_HEADER or "-") else "the connection",
                "country": country_of(request), "country_read_from": config.COUNTRY_HEADER or None,
                "gemini": "gemini" not in left_out_for(request)}

    # ------------------------------------------------------------------ sign-in
    @app.get("/api/session")
    def session_status(request: Request):
        return {"mode": mode, "login_needed": login_needed, "logged_in": bool(request.session.get("user"))}

    @app.post("/api/login")
    def login(body: LoginIn, request: Request):
        if not login_needed:
            raise HTTPException(404, "There is no sign-in in this mode.")
        address = client_ip(request)
        wait = auth.locked_for(body.username, address)
        if wait:
            raise HTTPException(429, f"Too many wrong tries. Try again in {wait} seconds.")
        try:
            user = auth.check_login(body.username, body.password, address)
        except auth.NoUsers:
            raise HTTPException(503, "No sign-in has been set up yet. Run scripts/set_password.py on "
                                     "the server.") from None
        if not user:
            raise HTTPException(401, "Wrong username or password.")
        request.session.clear()
        request.session.update(user=body.username, name=user["display_name"], role=user["role"])
        return {"ok": True, "name": user["display_name"], "role": user["role"]}

    @app.post("/api/logout")
    def logout(request: Request):
        request.session.clear()
        return {"ok": True}

    @app.get("/api/me")
    def me(request: Request):
        body = {"mode": mode, "login_needed": login_needed, "coverage": coverage_line(), "links": links(),
                "user": request.session.get("user"), "name": request.session.get("name"),
                "role": request.session.get("role"), "usage": None, "voice": voice_info()}
        if mode == "public":
            visitor = visitor_of(request)
            body["usage"] = limiter.status(visitor, client_ip(request))
        return body

    # ------------------------------------------------------------------ the landing page's facts
    facts = site_facts()

    @app.get("/api/site")
    def site():
        """Everything the landing page fills in: open in every mode, no secrets, no user data."""
        landing = [{"index": i, "text": s["text"], "group": s["group"], "kind": s["kind"]}
                   for i, s in enumerate(samples) if s.get("landing")]
        return {"mode": mode, "login_needed": login_needed, "daily_limit": limiter.daily_limit,
                "coverage": coverage_line(), "links": links() | {"github": config.GITHUB_URL},
                "attacks": facts["attacks"], "accuracy": facts["accuracy"], "landing_samples": landing,
                "voice": voice_info()}

    @app.get("/api/credits")
    def get_credits():
        return {"credits": credits_list()}

    # ------------------------------------------------------------------ voice (Step 4 group 3)
    def voice_info() -> dict:
        """What the page needs to speak and listen. Cheap: no model is loaded here."""
        clip = next((f"/static/audio/{c.name}" for c in (config.INTRO_CLIP, config.INTRO_CLIP_WAV)
                     if c.exists()), None)
        info = voice.status(mode) | {"name_spelling": config.BROWSER_NAME_SPELLING, "intro_clip": clip,
                                     "intro_text": config.INTRO_TEXT}
        # "Load her voice" (E-165): offered where the server does not speak, once the browser
        # code is in place (scripts/download_browser_voice.py).
        vendor = all((config.VENDOR_DIR / f).exists() for f in config.BROWSER_TTS_FILES)
        info["browser_kokoro"] = {
            "model": config.BROWSER_TTS_MODEL, "revision": config.BROWSER_TTS_REVISION,
            "dtype": config.BROWSER_TTS_DTYPE, "voice": config.TTS_VOICE, "name": config.NAME_PHONEMES,
            "download_mb": config.BROWSER_TTS_DOWNLOAD_MB,
        } if vendor and info["tts"] == "browser" else None
        return info

    @app.get("/api/voice")
    def voice_status():
        return voice_info()

    def local_voice(kind: str):
        if voice.status(mode)[kind] == "browser":
            raise HTTPException(404, "This copy of Emolé uses the browser's own speech.")

    @app.post("/api/voice/speak")
    def speak(body: SpeakIn):
        """Kokoro on this computer: the spoken text (already rewritten for speech) as a WAV clip."""
        local_voice("tts")
        try:
            audio = voice.synthesize(body.text)
        except voice.VoiceNotReady as e:
            raise HTTPException(503, str(e)) from None
        return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})

    @app.post("/api/voice/transcribe")
    async def transcribe(request: Request):
        """A short recording from the microphone as text: Whisper on this computer in local and
        team modes, Groq's Whisper on the public demo (E-185). Never written to disk."""
        if not voice.status(mode)["stt_server"]:
            raise HTTPException(404, "This copy of Emolé uses the browser's own speech.")
        kind = request.headers.get("content-type", "").split(";")[0].strip().lower()
        if kind not in voice.KINDS:
            raise HTTPException(415, "Send the recording as audio.")
        hosted = mode == "public"
        most = config.STT_HOSTED_MAX_BYTES if hosted else config.MAX_AUDIO_BYTES
        audio = bytearray()
        async for chunk in request.stream():               # read at most this much
            audio += chunk
            if len(audio) > most:
                raise HTTPException(413, "That recording is too long. Please keep it under 30 seconds.")
        if len(audio) < 200:
            raise HTTPException(400, "The recording was empty. Press the microphone and speak.")
        slot = None
        if hosted:
            slot, refusal = listening.reserve(visitor_of(request), client_ip(request))
            if refusal:
                why = {"slow_down": "That was a lot of recordings in one minute. Please wait a little.",
                       "demo_full": "Today's free listening is used up. Please type your question."}
                raise HTTPException(429, why.get(refusal["kind"], "You have used today's spoken questions. "
                                                                  "You can still type."))
        from starlette.concurrency import run_in_threadpool
        try:
            text = await (run_in_threadpool(voice.transcribe_hosted, bytes(audio), kind) if hosted
                          else run_in_threadpool(voice.transcribe, bytes(audio)))
        except voice.VoiceNotReady as e:
            listening.release(slot)
            raise HTTPException(503, str(e)) from None
        except ValueError as e:
            raise HTTPException(422 if hosted else 413, str(e)) from None
        return {"text": text}

    @app.get("/api/voice/voices")
    def voice_list():
        """Local mode, for the voice test page: Kokoro's female English voices."""
        if mode != "local":
            raise HTTPException(404, "Not found")
        local_voice("tts")
        names = voice._tts().voices()
        return {"voices": [v for v in names if v.startswith(("af_", "bf_"))], "current": config.TTS_VOICE,
                "phonemes": config.NAME_PHONEMES, "spelling": config.BROWSER_NAME_SPELLING}

    @app.post("/api/voice/try")
    def voice_try(body: TryIn):
        """Local mode, for the voice test page: one candidate, as a WAV clip."""
        if mode != "local":
            raise HTTPException(404, "Not found")
        local_voice("tts")
        from web.speech_text import to_speech
        audio = voice.synthesize(to_speech(body.text), voice=body.voice, name=body.phonemes)
        return Response(audio, media_type="audio/wav", headers={"Cache-Control": "no-store"})

    @app.get("/voice-test")
    def voice_test_page():
        """Local mode only: the owner compares browser voices and spellings of her name (E-159)."""
        if mode != "local":
            raise HTTPException(404, "Not found")
        return html("voice-test.html")

    # ------------------------------------------------------------------ data about the data
    @app.get("/api/samples")
    def get_samples():
        return {"samples": samples}

    @app.get("/api/coverage")
    def get_coverage():
        return coverage_data()

    # ------------------------------------------------------------------ public: ask
    @app.post("/api/ask")
    def ask_public(body: AskIn, request: Request):
        # A plain 'def': FastAPI runs it in a worker thread, so the site stays responsive.
        if mode != "public":
            raise HTTPException(404, "In this mode questions are asked inside a saved chat.")
        question = " ".join(body.question.split())
        if not question:
            raise HTTPException(400, "Please type a question.")
        visitor = visitor_of(request)
        ip = client_ip(request)
        slot, refusal = limiter.reserve(visitor, ip)          # checked BEFORE any model call
        if refusal:
            return JSONResponse(refusal | {"links": links(), "usage": limiter.status(visitor, ip)},
                                status_code=429)
        with llm.without(*left_out_for(request)):
            payload, used_model = answer(question, body.history)
        if not used_model:
            limiter.release(slot)                             # code-only, busy or failed: free
        return {"answer": payload, "usage": limiter.status(visitor, ip), "links": links()}

    # ------------------------------------------------------------------ local and team: chats
    def chats_only():
        if mode == "public":
            raise HTTPException(404, "The public demo saves no chats.")

    def chat_or_404(request: Request, chat_id: str) -> dict:
        chats_only()
        chat = store.get_chat(user_of(request), chat_id)
        if not chat:
            raise HTTPException(404, "Chat not found")
        return chat

    @app.get("/api/chats")
    def chats(request: Request):
        chats_only()
        return store.list_chats(user_of(request))

    @app.post("/api/chats")
    def new_chat(request: Request):
        chats_only()
        return store.create_chat(user_of(request))

    @app.patch("/api/chats/{chat_id}")
    def rename(chat_id: str, body: TitleIn, request: Request):
        chat_or_404(request, chat_id)
        store.rename_chat(user_of(request), chat_id, body.title)
        return store.get_chat(user_of(request), chat_id)

    @app.delete("/api/chats/{chat_id}")
    def delete(chat_id: str, request: Request):
        chat_or_404(request, chat_id)
        store.delete_chat(user_of(request), chat_id)
        return {"ok": True}

    @app.get("/api/chats/{chat_id}/messages")
    def messages(chat_id: str, request: Request):
        chat_or_404(request, chat_id)
        return store.list_messages(chat_id)

    @app.post("/api/chats/{chat_id}/ask")
    def ask_in_chat(chat_id: str, body: ChatAskIn, request: Request):
        chat = chat_or_404(request, chat_id)
        question = " ".join(body.question.split())
        if not question:
            raise HTTPException(400, "Please type a question.")
        history = store.question_history(chat_id)
        # Answer first, then save the question and its answer together, so a chat never keeps
        # a question with no answer (if the server stops mid-answer, neither is kept).
        payload, _ = answer(question, history)
        user_msg = store.add_message(chat_id, "user", {"text": question}, kind="question")
        bot_msg = store.add_message(chat_id, "assistant", payload, resolved=payload["resolved"],
                                    kind=payload["kind"])
        if chat["title"] == store.NEW_CHAT_TITLE:
            store.rename_chat(user_of(request), chat_id, store.title_from_question(question))
        return {"user": user_msg, "assistant": bot_msg,
                "title": store.get_chat(user_of(request), chat_id)["title"]}

    # ------------------------------------------------------------------ team: admins only
    @app.get("/api/admin/users")
    def list_users(request: Request):
        if mode != "team":
            raise HTTPException(404, "Only team mode has users.")
        if request.session.get("role") != "admin":
            raise HTTPException(403, "Only an admin can see the user list.")
        return [{"username": name, "display_name": u.get("display_name", name), "role": u.get("role", "user")}
                for name, u in sorted(auth.load_users().items())]

    return app


# No app is built on import, so importing this file (tests, the security suite) changes
# nothing on disk. To run under uvicorn directly: uvicorn web.app:create_app --factory
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(create_app(), host=config.WEB_HOST, port=config.WEB_PORT, log_level="warning",
                server_header=False)
