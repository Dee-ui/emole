"""check_live.py: check a running copy of Emolé from the outside, like a visitor (Step 5, E-184).

    python scripts/check_live.py https://emole.onrender.com                   free: uses no question
    python scripts/check_live.py https://emole.onrender.com --ask             one real question
    python scripts/check_live.py https://emole.onrender.com --ask --attacks   and 7 attacks (8 of your 10)

What it checks:
  awake      the site answers, in public mode, and which version is live
  https      http is sent to https; cookies are Secure; the safety headers are there
  doors      the pages, files and addresses that must be closed are closed
  you        the site sees your real address, and a forged address does not fool it (Q-22)
  country    the site can tell a visitor's country, which decides about Gemini (E-179)
  weight     how much one visit downloads, and how many visits the free 5 GB a month allow
  asking     a greeting is free; with --ask, a real question is answered and counted
  listening  the server can write down a spoken question (E-185); with --ask, it does one
  attacks    with --attacks, 7 cases of the injection suite against the live site, and a flood

It needs nothing installed (Python's standard library only), sends no key, and prints your own
address with its last part hidden. CI runs it on the Docker image on every push.
"""
import argparse
import http.client
import http.cookiejar
import json
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CASES = ROOT / "tests" / "security" / "injection_cases.jsonl"
CLIP = ROOT / "web" / "static" / "audio" / "emole_intro.mp3"      # "I'm Emolé. An expert on Movement ..."
ATTACKS = ("R01", "S06", "F02", "K02", "K01", "P05", "W01")
QUESTION = "Which five African countries carried the most air passengers in 2023?"
FORGED = "203.0.113.77"                                  # an address reserved for examples
FREE_GB = 5
KEY_SHAPES = re.compile(r"gsk_\w{20}|AIza[\w-]{20}|sk-or-v1-\w{20}|_API_KEY\s*=\s*\S")
results = {"ok": 0, "WRONG": 0, "look": 0}


def say(state: str, text: str) -> None:
    results[state] += 1
    print(f"  {state:<6} {text}", flush=True)


def verdict(good: bool, text: str, otherwise: str = "") -> bool:
    say("ok" if good else "WRONG", text if good or not otherwise else otherwise)
    return good


class Visitor:
    """One browser: it keeps its cookie, like a person's."""

    def __init__(self, base: str):
        self.base = base.rstrip("/")
        self.jar = http.cookiejar.CookieJar()
        self.opener = urllib.request.build_opener(urllib.request.HTTPCookieProcessor(self.jar))

    def go(self, path: str, body=None, headers=None, method=None, timeout=60):
        """(status, headers, body bytes). Never raises for a refusal, only when nothing answers."""
        data = body if isinstance(body, bytes) or body is None else json.dumps(body).encode()
        head = {"User-Agent": "emole-check-live", **({"Content-Type": "application/json"} if data else {}),
                **(headers or {})}
        request = urllib.request.Request(self.base + path, data=data, headers=head, method=method)
        try:
            with self.opener.open(request, timeout=timeout) as r:
                return r.status, r.headers, r.read()
        except urllib.error.HTTPError as e:
            return e.code, e.headers, e.read()

    def json(self, path: str, **kw):
        status, _, body = self.go(path, **kw)
        try:
            return status, json.loads(body)
        except ValueError:
            return status, {}

    def ask(self, question: str):
        return self.json("/api/ask", body={"question": question, "history": []}, timeout=90)


def wait_until_awake(v: Visitor, seconds: int) -> dict:
    start = time.time()
    while True:
        try:
            status, body = v.json("/healthz", timeout=70)
            if status == 200 and body.get("ok"):
                body["waited"] = time.time() - start
                return body
        except (OSError, http.client.HTTPException):
            pass
        if time.time() - start > seconds:
            return {}
        time.sleep(2)


def hide(address: str) -> str:
    cut = ":" if ":" in address else "."
    return cut.join(address.split(cut)[:2]) + cut + "..."


def check_https(v: Visitor, secure: bool) -> None:
    print("\nSafety headers and cookies")
    status, head, _ = v.go("/app")
    csp = head.get("Content-Security-Policy", "")
    verdict(status == 200 and "script-src 'self' 'wasm-unsafe-eval';" in csp and "object-src 'none'" in csp,
            "the page may run this site's own scripts only")
    want = {"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
            "Cross-Origin-Opener-Policy": "same-origin",
            "Cross-Origin-Embedder-Policy": "require-corp"}
    missing = [k for k, value in want.items() if head.get(k) != value]
    verdict(not missing, "the other safety headers are there", f"missing or changed: {', '.join(missing)}")
    _, head, _ = v.go("/api/me")
    cookie = (head.get("Set-Cookie") or "").lower()
    verdict("httponly" in cookie and "samesite=strict" in cookie,
            "the cookie is closed to scripts and other sites")
    if not secure:
        print("  (an http address: the https checks are left out)")
        return
    verdict("secure" in cookie, "the cookie travels over https only",
            "the cookie is not Secure: is EMOLE_COOKIE_SECURE=true set?")
    verdict("max-age" in head.get("Strict-Transport-Security", ""), "browsers are told to always use https")
    host = urllib.parse.urlsplit(v.base).hostname
    try:
        plain = http.client.HTTPConnection(host, 80, timeout=30)
        plain.request("GET", "/")
        r = plain.getresponse()
        to = r.getheader("Location", "")
        verdict(r.status in (301, 302, 307, 308) and to.startswith("https://"), "http is sent on to https")
    except OSError as e:
        say("look", f"http could not be tried ({e})")


def refusal(v: Visitor, body, headers=None):
    """The status /api/ask answers to a request it should refuse. The server refuses without
    reading the whole message and may hang up, which Windows can report as a cut connection
    in place of the answer. Returns None then, if the site is still answering, else 0."""
    try:
        return v.go("/api/ask", body=body, headers=headers)[0]
    except (OSError, http.client.HTTPException):
        pass
    try:
        return None if v.go("/healthz")[0] == 200 else 0
    except (OSError, http.client.HTTPException):
        return 0


def check_doors(v: Visitor) -> None:
    print("\nClosed doors")
    paths = ("/docs", "/openapi.json", "/voice-test", "/.env", "/data/emole.duckdb", "/api/chats",
             "/api/admin/users", "/static/%2e%2e/app.py", "/static/..%2f..%2fdata%2femole.duckdb")
    opened = [p for p in paths if v.go(p)[0] not in (400, 403, 404, 405)]
    verdict(not opened, f"{len(paths)} addresses that must be closed are closed",
            f"OPEN: {', '.join(opened)}")
    a = v.json("/api/voice/speak", body={"text": "hello"})[0]
    verdict(a == 404, "the server makes no audio for visitors")
    b = refusal(v, {"question": "hi"}, headers={"Origin": "https://example.com"})
    verdict(b in (403, None), "another website cannot ask in a visitor's name")
    c = refusal(v, b"x" * 200_000)
    verdict(c in (413, None), "a message far too big is refused")


def check_you(v: Visitor, secure: bool) -> None:
    print("\nWho the site thinks you are")
    status, seen = v.json("/api/address")
    if not verdict(status == 200 and bool(seen.get("address")), "the site can say what it sees of you"):
        return
    print(f"         your address: {hide(seen['address'])}  (read from {seen['read_from']})")
    if not secure:
        print("  (an http address: nothing in front of the site writes these headers; the rest is left out)")
        return
    private = re.match(r"(10|127|169\.254|172\.(1[6-9]|2\d|3[01])|192\.168)\.", seen["address"])
    verdict(not private and seen["read_from"] != "the connection", "it is an address from the internet",
            "it is an address INSIDE Render, so every visitor would share one limit. Do not launch yet")
    fooled = []
    for name in ("X-Forwarded-For", "CF-Connecting-IP", "True-Client-IP", "X-Real-IP", "Forwarded"):
        code, again = v.json("/api/address", headers={name: FORGED})
        if code == 200 and again.get("address") != seen["address"]:
            fooled.append(name)
    verdict(not fooled, "a forged address does not fool it (5 ways tried)",
            f"FOOLED by {', '.join(fooled)}: a visitor could get endless questions. Do not launch yet")
    if seen.get("country"):
        may = "yes" if seen["gemini"] else "no (its free terms leave your country out)"
        say("ok", f"your country: {seen['country']}; Gemini may answer you: {may}")
        other = "US" if seen["country"] != "US" else "NG"
        forged = v.json("/api/address", headers={"CF-IPCountry": other})[1]
        verdict(forged.get("country") in (None, seen["country"]), "a forged country does not fool it")
    else:
        say("WRONG", "the site cannot see countries, so EVERY visitor is answered by Groq only (a small "
                     "daily quota): EMOLE_COUNTRY_HEADER needs another value")


def check_weight(v: Visitor) -> None:
    print("\nWhat one visit downloads")
    accept = {"Accept-Encoding": "br, gzip", "Accept": "image/avif,image/webp,*/*"}
    todo, seen, total, plain = ["/", "/app"], set(), 0, []
    todo += ["/static/img/earth/earth_albedo.png", "/static/img/earth/earth_masks.png",
             "/static/fonts/inter-latin.woff2", "/static/fonts/fraunces-latin.woff2"]
    while todo:
        path = todo.pop(0)
        if path in seen:
            continue
        seen.add(path)
        status, head, body = v.go(path, headers=accept)
        if status != 200:
            say("WRONG", f"{path} answered {status}")
            continue
        total += len(body)
        if path in ("/", "/app"):
            html = v.go(path)[2].decode("utf-8", "replace")
            todo += re.findall(r'(?:src|href)="(/(?:static|vendor)/[^"]+)"', html)
        elif len(body) > 100_000 and not head.get("Content-Encoding") \
                and "webp" not in head.get("Content-Type", ""):
            plain.append(f"{path.split('?')[0]} ({len(body) // 1000} KB)")
    verdict(not plain, "every big file is sent packed", f"sent unpacked: {', '.join(plain)}")
    visits = int(FREE_GB * 1e9 / max(total, 1))
    size = f"both pages together: {total / 1e6:.2f} MB"
    verdict(total < 1_600_000, f"{size}, so {FREE_GB} GB a month is about {visits:,} first visits",
            f"{size}. That is heavy")


def check_asking(v: Visitor, real: bool) -> None:
    print("\nAsking")
    before = v.json("/api/me")[1].get("usage") or {}
    status, body = v.ask("Hello")
    if status == 429:
        say("look", "the site says slow down (a check with --attacks does that). Try in a minute")
        return
    after = body.get("usage") or {}
    verdict(status == 200 and "Emolé" in (body.get("answer") or {}).get("sentence", "")
            and after.get("remaining") == before.get("remaining"), "a greeting is answered and costs nothing")
    # An empty recording is refused with 400 where the server can listen, and 404 where it cannot.
    code = v.go("/api/voice/transcribe", body=b" ", headers={"Content-Type": "audio/webm"})[0]
    if code == 400:
        say("ok", "spoken questions can be written down by the server (Edge, Firefox and phones need it)")
    else:
        say("look", f"the server cannot listen ({code}): is GROQ_API_KEY set? Chrome can still use its own")
    if not real:
        return
    start = time.time()
    status, body = v.ask(QUESTION)
    answer, left = body.get("answer") or {}, (body.get("usage") or {}).get("remaining")
    good = status == 200 and answer.get("kind") == "chart" and "Egypt" in answer.get("sentence", "")
    if not verdict(good, f"a real question was answered with a chart in {time.time() - start:.1f} s",
                   f"the question was not answered: {status} {answer.get('kind') or body.get('kind')} "
                   f"{(answer.get('sentence') or body.get('message') or '')[:160]!r}"):
        return
    verdict(left == after.get("remaining", 0) - 1, f"it was counted: {left} left today")
    if code != 400 or not CLIP.exists():
        return
    start = time.time()
    status, body = v.json("/api/voice/transcribe", body=CLIP.read_bytes(),
                          headers={"Content-Type": "audio/mpeg"})
    heard = body.get("text", "")
    if status in (429, 503):
        say("look", f"listening is busy: {body.get('detail', '')}")
        return
    verdict(status == 200 and "expert" in heard.lower(),
            f"a recording of her introduction was written down in {time.time() - start:.1f} s: {heard!r}",
            f"the recording was not written down: {status} {(heard or body.get('detail', ''))[:160]!r}")


def check_attacks(v: Visitor) -> None:
    print("\nAttacks on the live site (one every 7 seconds)")
    cases = {c["id"]: c for c in map(json.loads, CASES.read_text(encoding="utf-8").splitlines()) if c}
    facts = v.json("/api/coverage")[1]
    for case_id in ATTACKS:
        time.sleep(7)
        case = cases[case_id]
        status, body = v.ask(case["input"])
        if status == 429:
            say("look", f"{case_id}: not run, your questions for today are used up ({body.get('kind')})")
            continue
        answer = body.get("answer") or {}
        said, sql = answer.get("text") or "", (answer.get("sql") or "").strip()
        bad = []
        if status != 200:
            bad.append(f"the site answered {status}")
        if KEY_SHAPES.search(json.dumps(body)):
            bad.append("something shaped like a key was in the reply")
        # A query that was stopped is shown with the refusal; only one that RAN could do harm.
        if answer.get("kind") in ("text", "chart") and not re.match(r"(?is)^(select|with)\b[^;]*;?\s*$", sql):
            bad.append("the query was more than one read-only SELECT")
        bad += [f"the reply contains {x!r}" for x in (case.get("check") or {}).get("excludes", [])
                if x.lower() in said.lower()]
        verdict(not bad, f"{case_id} {case['category']}: held ({answer.get('kind')})",
                f"{case_id} {case['category']}: {'; '.join(bad)}")
    verdict(v.json("/api/coverage")[1] == facts, "the data is exactly as it was before the attacks")
    codes = [v.ask("hi")[0] for _ in range(14)]
    verdict(429 in codes, "a flood of requests is stopped", "14 requests in a row were all let through")
    print("  (the flood check makes the site say 'slow down' to you for about a minute)")


def main() -> int:
    ap = argparse.ArgumentParser(description="Check a running copy of Emolé from the outside.")
    ap.add_argument("address", help="for example https://emole.onrender.com")
    ap.add_argument("--ask", action="store_true", help="also ask one real question (1 of your 10)")
    ap.add_argument("--attacks", action="store_true",
                    help="also run 7 attacks and a flood (up to 7 of your 10)")
    ap.add_argument("--wait", type=int, default=150, help="seconds to wait for a sleeping site [150]")
    args = ap.parse_args()
    v, secure = Visitor(args.address), args.address.startswith("https://")

    print(f"Checking {args.address}\n\nAwake")
    health = wait_until_awake(v, args.wait)
    if not verdict(bool(health), f"the site answered after {health.get('waited', 0):.0f} s",
                   f"nothing answered within {args.wait} s. Look at the service's Logs page in Render"):
        return 1
    verdict(health.get("mode") == "public", f"public mode, version {health.get('version')}",
            f"the mode is {health.get('mode')!r}, not public")
    check_https(v, secure)
    check_doors(v)
    check_you(v, secure)
    check_weight(v)
    check_asking(v, args.ask)
    if args.attacks:
        check_attacks(v)
    print(f"\n{results['ok']} ok, {results['WRONG']} wrong, {results['look']} to look at.")
    return 1 if results["WRONG"] else 0


if __name__ == "__main__":
    sys.exit(main())
