"""Check which Groq and Gemini models your keys can use, and Groq's limits.

Run from the project folder (where .env lives):
    python scripts/check_providers.py

Optional: test other model IDs
    python scripts/check_providers.py --groq openai/gpt-oss-20b --gemini gemini-3.1-flash-lite

It never prints your keys: only "key set" or "KEY MISSING". It sends one tiny
"Reply with OK" request per model. Only the Python standard library is used, so nothing
needs installing. Run it before trusting any model ID or free limit (decision E-89):
on 29 Nov 2026 it found that Groq had retired llama-3.3-70b-versatile.
"""

import argparse
import json
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent      # the project folder, where .env lives
GROQ_BASE = "https://api.groq.com/openai/v1"
GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta"

# The chain's Groq model and the two Step 3 may compare it with (Q-16).
DEFAULT_GROQ = ["openai/gpt-oss-120b", "openai/gpt-oss-20b", "qwen/qwen3.8-27b"]
DEFAULT_GEMINI = ["gemini-3.5-flash-lite", "gemini-3.1-flash-lite"]


def read_env(path=ROOT / ".env"):
    """Read KEY=value lines from .env without printing anything."""
    values = {}
    p = Path(path)
    if not p.exists():
        return values
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        values[key.strip()] = value.strip().strip('"').strip("'")
    return values


def call(url, headers, body=None):
    """Return (status, response headers, parsed JSON or text)."""
    data = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=data, headers=headers)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    # Groq sits behind Cloudflare, which can refuse Python's default user agent.
    req.add_header("User-Agent", "emole-check/1.0")
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            raw = resp.read().decode("utf-8", "replace")
            return resp.status, dict(resp.headers), _parse(raw)
    except urllib.error.HTTPError as err:
        raw = err.read().decode("utf-8", "replace")
        return err.code, dict(err.headers), _parse(raw)
    except urllib.error.URLError as err:
        return None, {}, str(err.reason)


def _parse(raw):
    try:
        return json.loads(raw)
    except ValueError:
        return raw


def short_error(payload):
    if isinstance(payload, dict):
        err = payload.get("error", payload)
        if isinstance(err, dict):
            return str(err.get("message", err))[:160]
        return str(err)[:160]
    return str(payload)[:160]


def verdict(status):
    if status == 200:
        return "WORKS"
    if status in (400, 404):
        return "NOT AVAILABLE (wrong ID or shut down)"
    if status in (401, 403):
        return "KEY PROBLEM (wrong key, or no access)"
    if status == 429:
        return "BUSY / LIMIT REACHED (model exists, try later)"
    if status is None:
        return "NO CONNECTION"
    return f"ERROR {status}"


def check_groq(key, models):
    print("\n=== GROQ ===")
    auth = {"Authorization": f"Bearer {key}"}

    status, _, payload = call(f"{GROQ_BASE}/models", auth)
    if status != 200:
        print(f"Model list failed: {verdict(status)}. {short_error(payload)}")
        return
    listed = sorted(m["id"] for m in payload.get("data", []) if m.get("active", True))
    print("Models your key can see right now:")
    for mid in listed:
        print(f"  - {mid}")

    print("\nTest calls:")
    for model in models:
        body = {
            "model": model,
            "messages": [{"role": "user", "content": "Reply with OK"}],
            "max_completion_tokens": 64,
        }
        status, headers, payload = call(f"{GROQ_BASE}/chat/completions", auth, body)
        h = {k.lower(): v for k, v in headers.items()}
        print(f"  {model}: {verdict(status)}")
        if status == 200:
            print(f"      requests per day (RPD):  {h.get('x-ratelimit-limit-requests', '?')}")
            print(f"      tokens per minute (TPM): {h.get('x-ratelimit-limit-tokens', '?')}")
        else:
            print(f"      {short_error(payload)}")


def check_gemini(key, models):
    print("\n=== GEMINI ===")
    auth = {"x-goog-api-key": key}

    status, _, payload = call(f"{GEMINI_BASE}/models?pageSize=1000", auth)
    if status != 200:
        print(f"Model list failed: {verdict(status)}. {short_error(payload)}")
        return
    names = sorted(
        m["name"].removeprefix("models/")
        for m in payload.get("models", [])
        if "generateContent" in m.get("supportedGenerationMethods", [])
        and "flash" in m["name"]
    )
    print("Flash and Flash-Lite models your key can see right now:")
    for name in names:
        print(f"  - {name}")

    print("\nTest calls:")
    for model in models:
        body = {"contents": [{"parts": [{"text": "Reply with OK"}]}]}
        status, _, payload = call(
            f"{GEMINI_BASE}/models/{model}:generateContent", auth, body
        )
        print(f"  {model}: {verdict(status)}")
        if status != 200:
            print(f"      {short_error(payload)}")
    print("\n  Gemini does not send its limits back. Read them in AI Studio (see the guide).")


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--groq", nargs="*", default=DEFAULT_GROQ, help="Groq model IDs to test")
    parser.add_argument("--gemini", nargs="*", default=DEFAULT_GEMINI, help="Gemini model IDs to test")
    args = parser.parse_args()

    env = read_env()
    groq_key = env.get("GROQ_API_KEY", "")
    gemini_key = env.get("GEMINI_API_KEY", "")

    print("Keys found in .env (values hidden):")
    print(f"  GROQ_API_KEY:   {'key set' if groq_key else 'KEY MISSING'}")
    print(f"  GEMINI_API_KEY: {'key set' if gemini_key else 'KEY MISSING'}")

    if groq_key:
        check_groq(groq_key, args.groq)
    if gemini_key:
        check_gemini(gemini_key, args.gemini)
    if not (groq_key or gemini_key):
        print(f"\nNo keys found in {ROOT / '.env'}.")


if __name__ == "__main__":
    main()
