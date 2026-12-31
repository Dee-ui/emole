"""config.py: one place for paths and settings. Every other file reads from here.

Paths are worked out from where this file sits, so the project runs the same way
from any folder name (your folder is "Project Emole", the repo is "emole"), inside
Docker later, and on a CI machine. Set the EMOLE_ROOT environment variable only if
you ever need to point the code at a different copy of the project.
"""

import datetime as dt
import os
from pathlib import Path

# ---------------------------------------------------------------------------
# PROJECT FOLDERS
# ---------------------------------------------------------------------------
# src/emole/config.py -> parents[0] = src/emole, [1] = src, [2] = project root
PROJECT_ROOT = Path(os.environ.get("EMOLE_ROOT", Path(__file__).resolve().parents[2]))

DATA_DIR = PROJECT_ROOT / "data"
RAW_DIR = DATA_DIR / "raw"                    # downloaded files (git-ignored)
PROCESSED_DIR = DATA_DIR / "processed"        # the committed snapshot
REFERENCE_DIR = DATA_DIR / "reference"        # region and bloc lists (committed)
SOURCES_FILE = DATA_DIR / "sources.yaml"      # the list of all 17 columns and where they come from
DOCS_DIR = PROJECT_ROOT / "docs"
LOGS_DIR = PROJECT_ROOT / "logs"              # git-ignored

DB_PATH = DATA_DIR / "emole.duckdb"           # the database Emolé reads (git-ignored, rebuilt)

# The committed snapshot (decision E-45): rebuilding the database from these files
# needs no internet, so Docker builds and test gold answers stay reproducible.
SNAPSHOT_TABLE = PROCESSED_DIR / "country_year.parquet"
SNAPSHOT_META = PROCESSED_DIR / "column_meta.csv"
SNAPSHOT_INFO = PROCESSED_DIR / "build_info.json"
REMOVED_ROWS = PROCESSED_DIR / "removed_rows.csv"
COVERAGE_REPORT = DOCS_DIR / "coverage_report.md"

# ---------------------------------------------------------------------------
# BUILD SETTINGS
# ---------------------------------------------------------------------------
# Bump this whenever the cleaning or joining code changes, so everyone can tell
# which rules built a given snapshot. It is saved inside the database and snapshot.
#   1: first build (Step 1)
#   2: the database also holds the group-maths macros pop_avg() and gdp_avg() (Step 2)
BUILD_VERSION = 2

# Years kept in country_year (decision E-43). 1970 is where the aviation series
# start. Nothing after the current year is kept, so projections can never slip in.
YEAR_MIN = 1970
YEAR_MAX = dt.date.today().year

# A polite name for our downloads, so data publishers can see who is asking.
# It names the project, never a person or an email address.
USER_AGENT = "EmoleDataBuild/0.1 (+https://github.com/Dee-ui/emole)"
HTTP_TIMEOUT_SEC = 60
HTTP_RETRIES = 3

# Where the data comes from (decision E-03 and E-37).
OWID_CSV_URL = "https://ourworldindata.org/grapher/{slug}.csv?csvType=full&useColumnShortNames=true"
OWID_PAGE_URL = "https://ourworldindata.org/grapher/{slug}"
WB_INDICATOR_URL = ("https://api.worldbank.org/v2/country/all/indicator/{code}"
                    "?format=json&per_page=20000&date={start}:{end}&page={page}")
WB_COUNTRIES_URL = "https://api.worldbank.org/v2/country?format=json&per_page=400&page={page}"
WB_PAGE_URL = "https://data.worldbank.org/indicator/{code}"

# OWID marks its own entities with codes that start with OWID_. Most are groups
# ("World", "Africa") or countries that no longer exist (USSR, Yugoslavia).
# Kosovo is the one real country among them: we keep it, under the World Bank's
# code XKX, so World Bank columns join to the same row (decision E-38).
OWID_CODE_RENAMES = {"OWID_KOS": "XKX"}

# ---------------------------------------------------------------------------
# COVERAGE CHECKS (Step 1 coverage report)
# ---------------------------------------------------------------------------
# Nigeria first, then the African peers, then global comparisons (Context 4.2).
PEER_COUNTRIES = {
    "NGA": "Nigeria", "GHA": "Ghana", "KEN": "Kenya", "ZAF": "South Africa",
    "EGY": "Egypt", "ETH": "Ethiopia", "CIV": "Cote d'Ivoire", "SEN": "Senegal",
    "MAR": "Morocco",
    "USA": "United States", "GBR": "United Kingdom", "IND": "India", "BRA": "Brazil",
    "IDN": "Indonesia", "CHN": "China", "DEU": "Germany", "ARE": "United Arab Emirates",
}
# A column is FLAGGED (not dropped) for review when one of these is true. The rule
# was written before the first real build, so the result cannot bend it (as in the
# IEEE-CIS project): Nigeria misses it in its latest 5 years, fewer than this share
# of countries have it in its broad-coverage year, or a peer misses more than this
# many of the latest 5 years.
FLAG_MIN_COUNTRY_SHARE = 0.60
FLAG_MAX_PEER_GAPS = 3
RECENT_YEARS = 5

# "Latest year with broad coverage": the newest year in which at least this share
# of the column's usual number of countries (its best year in the last 10) report.
# Example: Ember's 2025 electricity data covers far fewer countries than 2024, so
# for rankings and group answers 2024 is the fairer "latest".
BROAD_COVERAGE_SHARE = 0.80


# ===========================================================================
# STEP 2: THE ENGINE
# ===========================================================================
# Keys and personal settings live in .env (git-ignored). This reads it once, here,
# so every part of Emolé sees the same values. A key is NEVER printed or logged:
# code only ever says whether a key is present.
def _load_env_file() -> None:
    try:
        from dotenv import load_dotenv
    except ImportError:                           # the data build does not need it
        return
    load_dotenv(PROJECT_ROOT / ".env", override=False)


_load_env_file()

# ---------------------------------------------------------------------------
# MODE (Context 6.2): local = your laptop, team = inside an organisation,
# public = the free demo on the internet. Set EMOLE_MODE in .env.
# ---------------------------------------------------------------------------
MODES = ("local", "team", "public")
EMOLE_MODE = os.environ.get("EMOLE_MODE", "local").strip().lower() or "local"

# ---------------------------------------------------------------------------
# MODEL PROVIDERS
# ---------------------------------------------------------------------------
# One entry per provider. "openai" kind = called through the OpenAI-compatible format,
# so a provider is just a web address, a key and a model name.
#   temperature: False for Gemini. Google's Gemini 3 guidance is to leave temperature at
#     its default, and from Gemini 3.5 Flash-Lite on the API ignores it (decision E-63).
#   token_param: the name of the output cap in the request. Groq's API reference says
#     max_tokens is deprecated in favour of max_completion_tokens; Gemini's OpenAI-compatible
#     page documents max_tokens (both read 29 Nov 2026, decision E-80).
PROVIDERS = {
    "ollama": {"kind": "ollama", "host": os.environ.get("OLLAMA_HOST") or "http://127.0.0.1:11434"},
    "groq": {"kind": "openai", "base_url": "https://api.groq.com/openai/v1",
             "key_env": "GROQ_API_KEY", "temperature": True, "token_param": "max_completion_tokens"},
    "gemini": {"kind": "openai", "base_url": "https://generativelanguage.googleapis.com/v1beta/openai/",
               "key_env": "GEMINI_API_KEY", "temperature": False, "token_param": "max_tokens"},
    "openrouter": {"kind": "openai", "base_url": "https://openrouter.ai/api/v1",
                   "key_env": "OPENROUTER_API_KEY", "temperature": True, "token_param": "max_tokens"},
}

OLLAMA_MODEL = "qwen2.5:7b-instruct"

# The chain: tried in order; a provider that is busy, out of quota, too slow or broken
# is skipped for a while and the next one answers. Format "provider:model".
# EMOLE_PROVIDER_CHAIN in .env replaces the mode's default chain in EVERY mode (local,
# team and public), so remove it from .env to go back to the default (decision E-78).
# Example:
#   EMOLE_PROVIDER_CHAIN=groq:openai/gpt-oss-120b,gemini:gemini-3.5-flash-lite
# The public order was set by the pre-registered rule (decision E-95), applied by code to
# the four complete runs of the Step 3 test set, 12 to 14 Dec 2026 (decision E-107,
# docs/EVALUATION.md 3): Gemini 3.5 Flash-Lite 97.4% (median 0.94 s), Groq gpt-oss-120b
# 97.4% (1.89 s), Gemini 3.1 Flash-Lite 98.7% (2.86 s). All three are within 2 points, so
# the faster goes first. tests/test_chain_rule.py checks that this list still matches the
# rule applied to the saved runs in docs/evidence/step3/eval/.
DEFAULT_CHAINS = {
    "local": [f"ollama:{OLLAMA_MODEL}"],
    "team": [f"ollama:{OLLAMA_MODEL}"],
    "public": ["gemini:gemini-3.5-flash-lite",
               "groq:openai/gpt-oss-120b",
               "gemini:gemini-3.1-flash-lite"],
}
PROVIDER_CHAIN = [p.strip() for p in os.environ.get("EMOLE_PROVIDER_CHAIN", "").split(",") if p.strip()]


def _read_efforts(text: str) -> dict:
    """'groq:openai/gpt-oss-120b=low, gemini:gemini-3.5-flash-lite=minimal' -> a dict."""
    out = {}
    for item in text.split(","):
        name, _, effort = item.strip().rpartition("=")
        if name.strip() and effort.strip():
            out[name.strip()] = effort.strip().lower()
    return out


# Reasoning effort, per "provider:model" (decision E-81). EMPTY by default: nothing is sent
# and each model uses its own default (Groq's API reference says gpt-oss defaults to
# "medium"). Step 3 measures the values. Set it here or in .env, for example:
#   EMOLE_REASONING_EFFORT=groq:openai/gpt-oss-120b=low
# Groq gpt-oss accepts low, medium, high; Gemini's OpenAI-compatible endpoint accepts
# minimal, low, medium, high. A value the model does not accept is refused (HTTP 400).
REASONING_EFFORT = _read_efforts(os.environ.get("EMOLE_REASONING_EFFORT", ""))

# Free-tier limits, for the evaluation's pacer (Step 3, decision E-98). Per model, keyed
# "provider:model", or by provider when every model we use there has the same limits.
#   Groq: owner's console 29 Nov 2026, and scripts/check_providers.py on 4 Dec 2026
#         (gpt-oss-120b, gpt-oss-20b and qwen/qwen3.8-27b all 30 RPM, 1,000 RPD, 8,000 TPM;
#         200,000 tokens a day). scripts/check_providers.py on 24 Dec 2026: the same three
#         now show 100 requests a day (8,000 tokens a minute unchanged); the tokens-a-day
#         figure is not sent back, so 200,000 is kept until the console says otherwise.
#   Gemini Flash-Lite: owner's AI Studio 29 Nov 2026 (Gemini does not send its limits back).
# Re-check before a long run. A number here only slows a run down; it never lifts a real limit.
RATE_LIMITS = {
    "groq": {"rpm": 30, "rpd": 100, "tpm": 8000, "tpd": 200000},
    "gemini": {"rpm": 15, "rpd": 500, "tpm": 250000},
    "ollama": {},                                  # your own laptop: no limits
}

LLM_TIMEOUT_SEC = 180         # Ollama on a laptop CPU can be slow on the first call
HOSTED_TIMEOUT_SEC = 30       # a hosted provider slower than this is skipped for the next one
MAX_SQL_TOKENS = 400          # cap on SQL length (a model can never ramble forever)
MAX_ANSWER_TOKENS = 150       # cap on the answer sentence
# Hosted reasoning ("thinking") models spend part of the output cap thinking before they
# answer: Gemini 3.x (thinking cannot be switched off) and Groq's gpt-oss-120b (it reasons
# before every answer; Groq returns the thinking in a separate field, never in the answer,
# but counts it as written tokens). Their caps are raised to this, so the SQL is never cut
# off half-way. Why not higher: on Groq's free tier (8,000 tokens per minute) the SQL prompt
# (about 4,950 tokens) plus this cap stays under 8,000, in case Groq counts the cap against
# the limit before the call. If the thinking still uses the whole cap and no answer is left,
# llm.py moves straight to the next provider with a clear message (decision E-79).
HOSTED_MIN_TOKENS = 2048
RATE_LIMIT_COOLDOWN_SEC = 60  # skip a provider this long after "too many requests" or a timeout
ERROR_COOLDOWN_SEC = 600      # ... and this long after a broken key or a wrong model name
SQL_REPAIR_ATTEMPTS = 1       # if the SQL fails a check or errors, the model may fix it once

# ---------------------------------------------------------------------------
# SPEED (kept from the earlier build; they apply to Ollama)
# ---------------------------------------------------------------------------
# Every Ollama call asks for the SAME context size. Too small and Ollama silently cuts
# the middle out of a long prompt; a different size on each call makes it reload the
# model. Emolé's SQL prompt is measured in the guide (decision E-13: measured, not cut).
LLM_NUM_CTX = 12288
LLM_KEEP_ALIVE = "60m"        # keep the model loaded between questions
LLM_NUM_THREAD = 0            # 0 = Ollama decides
LLM_WARM_UP = True            # load the model and read the SQL prompt once at start
QUICK_ANSWERS = True          # one-number answers get a fixed sentence, no model call
ANSWER_CACHE_SIZE = 200       # used by the website (Step 4)
SPEED_LOG = True              # print a "[speed]" line after every question

# ---------------------------------------------------------------------------
# ANSWERS, LOGS AND CHARTS
# ---------------------------------------------------------------------------
MAX_ROWS = 5000               # never pull more rows than this into memory
# Limits that stop one message from costing too much (Step 3 injection suite, E-101):
MAX_QUESTION_CHARS = 500      # longer messages get a polite "too long" reply and no model call
QUERY_TIMEOUT_SEC = 10        # a query still running after this is stopped (real ones take milliseconds)
# The most memory one query may use (the whole table is about 10 MB). Render's free server has
# 512 MB for everything, so render.yaml sets 128MB there.
DB_MEMORY_LIMIT = os.environ.get("EMOLE_DB_MEMORY", "").strip() or "500MB"
DB_THREADS = 2                # processor threads one query may use
RANKING_LIMIT = 10            # "top countries" without a number means the top 10
MAX_HISTORY_TURNS = 3         # earlier questions a chat keeps (follow-ups read only the last one, E-83)
SHOW_SQL = True               # show the SQL in the terminal chat
# Save question, SQL, timing and provider (never result rows), to improve Emolé on your own
# computer. NEVER in public mode: the page promises visitors that nothing they ask is kept on
# the server (Step 5, E-180; until then public mode kept this diary too).
LOG_QUERIES = EMOLE_MODE != "public"
EVAL_DIR = LOGS_DIR / "eval"                 # evaluation runs, resumable (git-ignored)
SECURITY_DIR = LOGS_DIR / "security"         # injection suite runs on real models (git-ignored)
EVIDENCE_DIR = DOCS_DIR / "evidence" / "step3"  # finished runs copied here are public
EVAL_FIRST_GUESS_TOKENS = 6000               # the pacer's guess before a model's first question
MLFLOW_DB = PROJECT_ROOT / "mlflow.db"       # MLflow's SQLite store (git-ignored, decision E-99)
MLFLOW_EXPERIMENT = "emole-text-to-sql"
CHART_DIR = PROJECT_ROOT / "charts"          # git-ignored
LABEL_UNIT_MODE = "per_value"                # chart labels: 950, 54.3k, 1.2M ...
LABEL_DECIMALS = 1


# ---------------------------------------------------------------------------
# WEBSITE (Step 4). Every setting can be changed in .env without touching code.
# ---------------------------------------------------------------------------
def _env_int(name: str, default: int) -> int:
    value = os.environ.get(name, "").strip()
    return int(value) if value else default


def _env_str(name: str, default: str) -> str:
    """A text setting; an empty line in .env (as .env.example has) means the default."""
    return os.environ.get(name, "").strip() or default


def _env_bool(name: str, default: bool) -> bool:
    value = os.environ.get(name, "").strip().lower()
    return default if not value else value in ("1", "true", "yes", "on")


WEB_HOST = _env_str("EMOLE_WEB_HOST", "127.0.0.1")   # 127.0.0.1 = only this computer can open it
WEB_PORT = _env_int("PORT", 8000)                           # Render sets PORT; locally 8000
SECRETS_DIR = PROJECT_ROOT / "secrets"                      # git-ignored
APP_DB_PATH = DATA_DIR / "app.sqlite"                       # saved chats, local and team modes (git-ignored)
USERS_FILE = SECRETS_DIR / "users.json"                     # logins with HASHED passwords (set_password.py)
SESSION_KEY_FILE = SECRETS_DIR / "session.key"              # used only when SESSION_SECRET is not set
SESSION_HOURS = 12                                          # how long a sign-in or a visitor id lasts
COOKIE_SECURE = _env_bool("EMOLE_COOKIE_SECURE", False)     # True when the site is served over https
LOCAL_LOGIN = _env_bool("EMOLE_LOCAL_LOGIN", False)         # local mode: ask for a sign-in too
MAX_LOGIN_FAILURES = 5                                      # wrong passwords before a short lock-out
LOCKOUT_SECONDS = 60
MAX_REQUEST_BYTES = 64 * 1024                               # a question is a few hundred bytes
WEB_WARM_UP = True                                          # warm the model when the website starts

# Public limits (Context 6.3, decisions E-124 to E-127; docs/LIMITS.md has the arithmetic).
DAILY_LIMIT = _env_int("EMOLE_DAILY_LIMIT", 10)            # questions a day for one visitor
IP_DAILY_LIMIT = _env_int("EMOLE_IP_DAILY_LIMIT", 30)      # looser ceiling for one (hashed) IP
SITE_DAILY_CAP = _env_int("EMOLE_SITE_DAILY_CAP", 450)     # questions a day for the whole site
FLOOD_PER_MINUTE = _env_int("EMOLE_FLOOD_PER_MINUTE", 10)  # requests a minute to the ask route
LIMIT_TZ = _env_str("EMOLE_LIMIT_TZ", "America/Los_Angeles")   # when "a day" ends (Gemini's clock)
# Where the visitor's IP comes from. Empty = the connection itself (right on a laptop).
# Behind a proxy that you trust, name its header; for X-Forwarded-For, PROXY_HOPS says how
# many addresses at the END of the list were added by proxies you trust. render.yaml sets the
# value for Render, and scripts/check_live.py proves it on the live site (docs/LIMITS.md).
CLIENT_IP_HEADER = os.environ.get("EMOLE_CLIENT_IP_HEADER", "").strip().lower()
PROXY_HOPS = _env_int("EMOLE_PROXY_HOPS", 1)

# Google's Gemini terms let an app use the free (unpaid) quota only for people outside the
# European Economic Area, Switzerland and the United Kingdom (Step 5, E-179). Name the header
# that carries the visitor's country, and visitors from there are answered without Gemini. An
# unknown country is treated the same way. Empty = no check (your own computer).
COUNTRY_HEADER = os.environ.get("EMOLE_COUNTRY_HEADER", "").strip().lower()
NO_FREE_GEMINI = frozenset(
    "AT BE BG HR CY CZ DK EE FI FR DE GR HU IE IT LV LT LU MT NL PL PT RO SK SI ES SE "   # the EU
    "IS LI NO CH GB "                                              # the rest of the EEA, and the two others
    "AX GF GP MQ RE YT MF".split())                                # parts of EU countries with their own code

# What is running: Render gives the commit. Shown by /healthz, so a check can tell which
# version is live.
VERSION = (os.environ.get("RENDER_GIT_COMMIT", "").strip() or "local")[:7]
PACKED_DIR = PROJECT_ROOT / "web" / "packed"      # small copies made by scripts/pack_static.py

# Links on the "demo is full today" card and the landing page. The demo video arrives in
# Step 6; until then the landing page says it is coming (any address starting "/#").
DEMO_VIDEO_URL = _env_str("EMOLE_DEMO_VIDEO_URL", "/#demo")
LOCAL_SETUP_URL = "https://github.com/Dee-ui/emole#run-it"
GITHUB_URL = "https://github.com/Dee-ui/emole"

# The landing page's "Built to be tested" band reads its figures from the evidence itself
# (decision E-122: no typed-in numbers). Accuracy: the lead model's full Step 3 run on the
# 77 test questions, as recorded in docs/EVALUATION.md. Attacks: the number of cases in the
# injection suite, which CI runs on every push and which must all be blocked.
SITE_ACCURACY_RUN = PROJECT_ROOT / "docs" / "evidence" / "step3" / "eval" / \
    "gemini_gemini-3.5-flash-lite__20261212_073106"

# ---------------------------------------------------------------------------
# VOICE (Step 4 group 3, decisions E-155 to E-160; the earlier build's settings, made female)
# ---------------------------------------------------------------------------
# Two ways to speak and listen, chosen by what is installed, never by a switch to forget:
#   local and team modes, with requirements-voice.txt and the models downloaded:
#       listening: Whisper on this computer; speaking: Kokoro on this computer
#   otherwise (always in public mode): the browser's own speech, free for the server
# Downloaded models live in models/ (git-ignored); scripts/download_models.py fetches them.
MODELS_DIR = PROJECT_ROOT / "models"
KOKORO_DIR = MODELS_DIR / "kokoro"
KOKORO_MODEL = KOKORO_DIR / "kokoro-v1.0.onnx"
KOKORO_VOICES = KOKORO_DIR / "voices-v1.0.bin"
STT_MODEL = _env_str("EMOLE_STT_MODEL", "small.en")    # the earlier build's best balance
STT_DIR = MODELS_DIR / "whisper" / STT_MODEL
STT_BEAM_SIZE = 3
MAX_RECORDING_SECONDS = 30

# Listening on the public demo (Step 5 close-out, E-185). Edge's own speech service often
# answers "network error", Firefox has none, and phones stop at the first pause. There the page
# records a short clip and the server asks Groq's Whisper for the words, with the Groq key it
# already has. Groq's free plan gives each of the two models 100 requests a day (checked 29 Dec
# 2026), so listening has its own small limits, apart from the questions.
STT_HOSTED_MODELS = ("whisper-large-v3-turbo", "whisper-large-v3")      # the second when the first is full
STT_DAILY_LIMIT = 15              # recordings a day for one visitor
STT_IP_DAILY_LIMIT = 40           # for one internet connection
STT_SITE_DAILY_CAP = 180          # for the whole site: 200, less some room
STT_HOSTED_MAX_BYTES = 700 * 1024 # 30 seconds from a phone is about 480 KB at most
STT_PROMPT_CHARS = 800            # Groq refuses a longer hint (its limit is 896)
MAX_AUDIO_BYTES = 2 * 1024 * 1024                           # about 30 s of compressed speech, with room
VOICE_ON = _env_bool("EMOLE_VOICE", True)       # local and team: Whisper and Kokoro, if present

# Her voice, and how she says her own name: chosen by the owner by ear on the voice test
# page on 26 Dec 2026 (Q-30, decision E-164). .env can still override each one.
TTS_VOICE = _env_str("EMOLE_TTS_VOICE", "af_alloy")  # a female voice in Kokoro v1.0
TTS_SPEED = 1.0
NAME_PHONEMES = _env_str("EMOLE_NAME_PHONEMES", "imˈɔlɛ")       # "ee-MAW-leh"
BROWSER_NAME_SPELLING = _env_str("EMOLE_NAME_SPELLING", "imaulleh")   # for browser voices
# Recorded once with Kokoro by scripts/make_intro_audio.py: her introduction, and her fixed
# replies ("Hello! ...", "I'm Emolé ..."), so they play without a pause on every device (E-183).
AUDIO_DIR = PROJECT_ROOT / "web" / "static" / "audio"
INTRO_CLIP = AUDIO_DIR / "emole_intro.mp3"
INTRO_CLIP_WAV = AUDIO_DIR / "emole_intro.wav"        # the first version (eight times the size)
INTRO_TEXT = "I'm Emolé. An expert on Movement, Output, Life and Energy."

# What is said aloud (decision E-167): the whole answer, lists included, read as sentences,
# then any note under it. Only a very long list is cut short ("and 9 more, on screen").
MAX_SPOKEN_CHARS = 1500
MAX_SPOKEN_ITEMS = 12
SPEECH_ROUND_FROM = 1_000_000          # 23,160,068 is said "about twenty-three point two million"

# Her own voice in the visitor's browser (public mode, decision E-165): "Load her voice"
# downloads Kokoro once into the browser (about 115 MB, kept in its cache) and speaks there,
# so the server still pays nothing. The model comes from Hugging Face, pinned to one exact
# version; the code that runs it is served by this site from web/static/vendor/, put there
# by scripts/download_browser_voice.py (fingerprints checked). No files there: no button.
BROWSER_TTS_MODEL = "onnx-community/Kokoro-82M-v1.0-ONNX"
BROWSER_TTS_REVISION = "1939ad2a8e416c0acfeecc08a694d14ef25f2231"   # checked 28 Dec 2026
BROWSER_TTS_DTYPE = "q8"                    # onnx/model_quantized.onnx, 92.4 MB
BROWSER_TTS_DOWNLOAD_MB = 115               # model + runtime, said on the button
VENDOR_DIR = PROJECT_ROOT / "web" / "static" / "vendor"
BROWSER_TTS_FILES = ("transformers.min.js", "phonemizer.js",
                     "ort-wasm-simd-threaded.jsep.mjs", "ort-wasm-simd-threaded.jsep.wasm")
