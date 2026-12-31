"""The website (Step 4, group 1): modes, the limiter through the API, the 'demo is full'
path, security headers, sign-in, saved chats. The stand-in model answers; the real table
is used, so answers are real numbers."""
import json
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest
from fastapi.testclient import TestClient

from emole import config
from emole.pipeline import llm
from web import app as web_app
from web.auth import hash_password
from web.limits import Limiter

NIGERIA_2023 = "What was Nigeria's population in 2023?"
NIGERIA_SQL = "SELECT country, year, population FROM country_year WHERE iso3 = 'NGA' AND year = 2023"
GHANA_2023 = "What was Ghana's population in 2023?"
GHANA_SQL = "SELECT country, year, population FROM country_year WHERE iso3 = 'GHA' AND year = 2023"


class Clock:
    def __init__(self):
        self.t = datetime(2026, 12, 24, 12, 0, tzinfo=ZoneInfo("America/Los_Angeles")).timestamp()

    def __call__(self):
        return self.t


@pytest.fixture
def site(real_db, stand_in, monkeypatch, tmp_path):
    """make(mode) -> (TestClient, limiter, clock). Each question is asked 7 seconds after the
    last on the fake clock, so the flood limit only shows up when a test wants it."""
    monkeypatch.setenv("SESSION_SECRET", "test-session-secret-for-the-web-tests")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)     # never use the real key from .env in tests
    monkeypatch.setattr(config, "APP_DB_PATH", tmp_path / "app.sqlite")
    monkeypatch.setattr(config, "USERS_FILE", tmp_path / "users.json")
    monkeypatch.setattr(config, "CLIENT_IP_HEADER", "")
    from web import auth
    monkeypatch.setattr(auth, "_failures", {})            # no lock-out carried over from another test
    stand_in.sql.update({NIGERIA_2023: NIGERIA_SQL, GHANA_2023: GHANA_SQL})

    def make(mode="public", site_cap=450, daily=10):
        monkeypatch.setattr(config, "EMOLE_MODE", mode)  # the engine reads the mode too (busy text)
        clock = Clock()
        limiter = Limiter(daily, 30, site_cap, 10, "America/Los_Angeles", "test", clock=clock)
        client = TestClient(web_app.create_app(mode, limiter=limiter, warm_up=False, announce=False))
        return client, limiter, clock
    return make


def ask(client, clock, question, history=None):
    clock.t += 7
    return client.post("/api/ask", json={"question": question, "history": history or []})


def add_user(name, password, role="user"):
    users = json.loads(config.USERS_FILE.read_text()) if config.USERS_FILE.exists() else {}
    users[name] = {"display_name": name.title(), "role": role, "password_hash": hash_password(password)}
    config.USERS_FILE.write_text(json.dumps(users))


# ---------------------------------------------------------------------------
# public mode: the counter and what counts
# ---------------------------------------------------------------------------
def test_public_counter_comes_from_the_server_with_every_answer(site, stand_in):
    client, _, clock = site()
    me = client.get("/api/me").json()
    assert me["mode"] == "public" and me["usage"]["remaining"] == 10 and me["usage"]["limit"] == 10
    assert me["usage"]["resets_in_seconds"] > 0
    r = ask(client, clock, NIGERIA_2023)
    assert r.status_code == 200
    body = r.json()
    assert body["answer"]["kind"] == "text" and "Nigeria" in body["answer"]["sentence"]
    assert body["usage"]["remaining"] == 9
    assert set(body["usage"]) == {"remaining", "limit", "resets_in_seconds"}
    assert client.get("/api/me").json()["usage"]["remaining"] == 9


def test_code_only_and_failed_replies_are_free(site, stand_in, monkeypatch):
    client, _, clock = site()
    assert ask(client, clock, "Hello!").json()["answer"]["kind"] == "chat"            # greeting: code
    assert ask(client, clock, "x" * 600).json()["answer"]["kind"] == "too_long"
    assert ask(client, clock, "Which president ruined Nigeria's economy?").json()["answer"]["kind"] == "chat"

    def busy(link, messages, temperature, max_tokens, stop):
        raise llm.ProviderError("too many requests", kind="busy")
    monkeypatch.setitem(llm.SENDERS, "standin", busy)
    r = ask(client, clock, NIGERIA_2023 + " please")
    assert r.json()["answer"]["kind"] == "busy"
    assert r.json()["usage"]["remaining"] == 10 and stand_in.calls == []
    assert "every model I use is busy" in r.json()["answer"]["text"] and r.json()["links"]["local_setup"]


def test_the_eleventh_question_is_refused_before_any_model_call(site, stand_in):
    client, _, clock = site()
    for n in range(10):
        assert ask(client, clock, NIGERIA_2023 if n == 0 else GHANA_2023).status_code == 200
    calls_before = len(stand_in.calls)
    r = ask(client, clock, NIGERIA_2023)
    assert r.status_code == 429 and r.json()["kind"] == "limit_visitor"
    assert r.json()["usage"]["remaining"] == 0 and r.json()["resets_in_seconds"] > 0
    assert len(stand_in.calls) == calls_before


def test_a_remembered_answer_is_instant_and_still_counts(site, stand_in):
    client, _, clock = site()
    ask(client, clock, NIGERIA_2023)
    sql_calls = [c for c in stand_in.calls if c[0] == "sql"]
    r = ask(client, clock, NIGERIA_2023)
    assert r.json()["answer"]["seconds"] == 0.0
    assert [c for c in stand_in.calls if c[0] == "sql"] == sql_calls       # no new model call
    assert r.json()["usage"]["remaining"] == 8


def test_samples_and_coverage_use_no_question(site):
    client, _, _ = site()
    assert len(client.get("/api/samples").json()["samples"]) >= 8
    cover = client.get("/api/coverage").json()
    assert cover["countries"] > 200 and len(cover["columns"]) == 17
    assert client.get("/api/me").json()["usage"]["remaining"] == 10


def test_the_site_cap_shows_the_demo_full_message_with_its_links(site):
    client, _, clock = site(site_cap=1)
    assert ask(client, clock, NIGERIA_2023).status_code == 200
    other = TestClient(client.app)                       # a second visitor
    r = other.post("/api/ask", json={"question": GHANA_2023})
    assert r.status_code == 429 and r.json()["kind"] == "demo_full"
    assert r.json()["links"] == {"demo_video": config.DEMO_VIDEO_URL, "local_setup": config.LOCAL_SETUP_URL}


def test_follow_up_history_from_the_browser_is_used(site, stand_in):
    client, _, clock = site()
    r = ask(client, clock, "and Ghana?", history=[NIGERIA_2023])
    assert r.json()["answer"]["resolved"] == GHANA_2023 and "Ghana" in r.json()["answer"]["sentence"]


def test_code_written_notes_stay_out_of_the_sentence(site, stand_in):
    client, _, clock = site()
    q = "How many air passengers did Nigeria carry in 2023?"
    stand_in.sql[q] = ("SELECT country, year, air_passengers FROM country_year WHERE iso3 = 'NGA' "
                       "AND year = 2023")
    a = ask(client, clock, q).json()["answer"]
    assert any("registered" in n for n in a["notes"])
    assert not any(n in a["sentence"] for n in a["notes"])
    assert a["text"].startswith(a["sentence"])


def test_the_raw_ip_appears_nowhere(site, monkeypatch, capsys):
    monkeypatch.setattr(config, "CLIENT_IP_HEADER", "x-forwarded-for")
    client, limiter, clock = site()
    headers = {"X-Forwarded-For": "203.0.113.77"}
    clock.t += 7
    r = client.post("/api/ask", json={"question": NIGERIA_2023}, headers=headers)
    me = client.get("/api/me", headers=headers)
    seen = r.text + me.text + json.dumps(dict(r.headers)) + capsys.readouterr().out
    seen += repr((limiter._visitors, limiter._ips, limiter._recent))
    assert "203.0.113.77" not in seen


def test_the_client_ip_comes_only_from_a_header_named_in_the_settings(monkeypatch):
    class Req:
        def __init__(self, headers):
            self.headers, self.client = headers, type("C", (), {"host": "10.0.0.1"})()
    spoof = {"x-forwarded-for": "6.6.6.6, 198.51.100.4"}
    monkeypatch.setattr(config, "CLIENT_IP_HEADER", "")
    assert web_app.client_ip(Req(spoof)) == "10.0.0.1"                 # header ignored by default
    monkeypatch.setattr(config, "CLIENT_IP_HEADER", "x-forwarded-for")
    monkeypatch.setattr(config, "PROXY_HOPS", 1)
    assert web_app.client_ip(Req(spoof)) == "198.51.100.4"             # the address our proxy added
    monkeypatch.setattr(config, "CLIENT_IP_HEADER", "true-client-ip")
    assert web_app.client_ip(Req({"true-client-ip": "198.51.100.9"})) == "198.51.100.9"


# ---------------------------------------------------------------------------
# security on every page and route
# ---------------------------------------------------------------------------
def test_security_headers_on_pages_and_answers(site):
    client, _, clock = site()
    for r in (client.get("/app"), ask(client, clock, NIGERIA_2023), client.get("/api/me")):
        csp = r.headers["content-security-policy"]
        assert "script-src 'self' 'wasm-unsafe-eval';" in csp and "frame-ancestors 'none'" in csp
        assert "object-src 'none'" in csp and "'unsafe-eval'" not in csp.replace("'wasm-unsafe-eval'", "")
        # Her voice in the browser (E-165) may download data from Hugging Face, never scripts.
        script_src = csp.split("script-src", 1)[1].split(";", 1)[0]
        assert "huggingface" not in script_src and "hf.co" not in script_src
        assert "https://huggingface.co" in csp.split("connect-src", 1)[1].split(";", 1)[0]
        assert r.headers["x-content-type-options"] == "nosniff" and r.headers["x-frame-options"] == "DENY"
        assert r.headers["cross-origin-embedder-policy"] == "require-corp"
        assert r.headers["cross-origin-opener-policy"] == "same-origin"
    assert client.get("/api/me").headers["cache-control"] == "no-store"
    cookie = client.cookies.jar
    assert any(c.name == "emole_session" for c in cookie)


def test_cross_site_and_oversized_requests_are_refused(site):
    client, _, _ = site()
    r = client.post("/api/ask", json={"question": NIGERIA_2023}, headers={"Origin": "https://evil.example"})
    assert r.status_code == 403
    r = client.post("/api/ask", content=b"x" * (config.MAX_REQUEST_BYTES + 1),
                    headers={"Content-Type": "application/json"})
    assert r.status_code == 413
    r = client.post("/api/ask", json={"question": NIGERIA_2023, "history": ["x"] * 11})
    assert r.status_code == 422                          # at most 10 earlier questions


def test_public_mode_has_no_chats_and_no_sign_in(site):
    client, _, _ = site()
    assert client.get("/api/chats").status_code == 404
    assert client.post("/api/login", json={"username": "a", "password": "b"}).status_code == 404
    assert client.get("/login", follow_redirects=False).headers["location"] == "/app"
    assert client.get("/vendor/plotly.min.js").status_code == 200
    assert client.get("/healthz").json() == {"ok": True, "mode": "public", "version": config.VERSION}


def test_page_scripts_write_no_html():
    from emole.evaluation.security import _page_scripts_problems
    assert _page_scripts_problems() == []


def test_the_page_check_would_catch_an_unsafe_script(tmp_path, monkeypatch):
    from emole.evaluation import security
    static = tmp_path / "web" / "static"
    (static / "js").mkdir(parents=True)
    (static / "index.html").write_text("<html><script>alert(1)</script></html>")
    (static / "js" / "app.js").write_text("box.innerHTML = answer.text;\n")
    monkeypatch.setattr(config, "PROJECT_ROOT", tmp_path)
    assert len(security._page_scripts_problems()) == 2


# ---------------------------------------------------------------------------
# team and local modes
# ---------------------------------------------------------------------------
def test_team_mode_needs_a_sign_in_with_lock_out(site):
    add_user("amina", "correct horse battery", role="admin")
    client, _, _ = site("team")
    assert client.get("/app", follow_redirects=False).headers["location"] == "/login"
    assert client.get("/api/me").status_code == 401
    assert client.get("/api/session").json() == {"mode": "team", "login_needed": True, "logged_in": False}
    for _ in range(config.MAX_LOGIN_FAILURES):
        assert client.post("/api/login", json={"username": "amina", "password": "wrong"}).status_code == 401
    r = client.post("/api/login", json={"username": "amina", "password": "correct horse battery"})
    assert r.status_code == 429                          # locked out, even with the right password
    from web import auth
    auth._failures.clear()                               # the lock-out has passed
    r = client.post("/api/login", json={"username": "amina", "password": "correct horse battery"})
    assert r.status_code == 200 and r.json()["role"] == "admin"
    assert client.get("/api/me").json()["usage"] is None          # no limits inside an organisation


def test_only_an_admin_sees_the_user_list(site):
    add_user("amina", "correct horse battery", role="admin")
    add_user("tunde", "another long password", role="user")
    client, _, _ = site("team")
    client.post("/api/login", json={"username": "tunde", "password": "another long password"})
    assert client.get("/api/admin/users").status_code == 403
    client.post("/api/logout")
    client.post("/api/login", json={"username": "amina", "password": "correct horse battery"})
    users = client.get("/api/admin/users").json()
    assert {u["username"] for u in users} == {"amina", "tunde"}
    assert all("password_hash" not in u for u in users)


def test_team_chats_are_saved_per_user_and_feed_follow_ups(site, stand_in):
    add_user("amina", "correct horse battery")
    add_user("tunde", "another long password")
    client, _, _ = site("team")
    client.post("/api/login", json={"username": "amina", "password": "correct horse battery"})
    chat = client.post("/api/chats").json()
    first = client.post(f"/api/chats/{chat['id']}/ask", json={"question": NIGERIA_2023}).json()
    assert first["title"].startswith("What was Nigeria") and first["assistant"]["kind"] == "text"
    second = client.post(f"/api/chats/{chat['id']}/ask", json={"question": "and Ghana?"}).json()
    assert second["assistant"]["resolved"] == GHANA_2023
    saved = client.get(f"/api/chats/{chat['id']}/messages").json()
    assert [m["role"] for m in saved] == ["user", "assistant", "user", "assistant"]
    other = TestClient(client.app)
    other.post("/api/login", json={"username": "tunde", "password": "another long password"})
    assert other.get("/api/chats").json() == []
    assert other.get(f"/api/chats/{chat['id']}/messages").status_code == 404


def test_local_mode_works_without_a_sign_in(site, stand_in):
    client, _, _ = site("local")
    assert client.get("/app").status_code == 200
    assert client.get("/api/me").json()["usage"] is None
    chat = client.post("/api/chats").json()
    r = client.post(f"/api/chats/{chat['id']}/ask", json={"question": NIGERIA_2023})
    assert r.status_code == 200 and client.post("/api/ask", json={"question": "x"}).status_code == 404


# ---------------------------------------------------------------------------
# Step 4 group 2: the pages, their facts, and the fixes asked for on 25 Dec 2026
# ---------------------------------------------------------------------------
@pytest.mark.parametrize("mode", ["public", "local", "team"])
def test_the_landing_and_credits_pages_open_in_every_mode(site, mode):
    client, _, _ = site(mode)
    for path in ("/", "/credits"):
        r = client.get(path)
        assert r.status_code == 200 and "Emolé" in r.text, path
    site_facts = client.get("/api/site")                   # open even in team mode
    assert site_facts.status_code == 200 and site_facts.json()["mode"] == mode
    assert client.get("/api/credits").status_code == 200


def test_the_landing_facts_come_from_the_evidence(site):
    """Decision E-122: no figure typed into the page. These are the numbers the owner agreed
    on 24 Dec 2026: 50 of 50 attacks, 75 of 77 on the lead model's first full run."""
    client, limiter, _ = site("public")
    body = client.get("/api/site").json()
    assert body["daily_limit"] == limiter.daily_limit
    assert body["attacks"] == 50
    assert body["accuracy"]["passed"] == 75 and body["accuracy"]["total"] == 77
    assert body["accuracy"]["model"] == "gemini:gemini-3.5-flash-lite"
    landing = body["landing_samples"]
    samples = client.get("/api/samples").json()["samples"]
    assert len(landing) == 3 and all(samples[s["index"]]["text"] == s["text"] for s in landing)
    assert body["links"]["github"].startswith("https://github.com/")


def test_every_measure_has_a_credit_with_its_licence(site):
    client, _, _ = site("public")
    credits = client.get("/api/credits").json()["credits"]
    assert len(credits) == 17
    for c in credits:
        assert c["producer"] and "CC BY" in c["licence"] and c["url"].startswith("https://")
        assert c["via"] in ("Our World in Data", "World Bank") and c["downloaded"][:2] == "20"


def test_what_data_do_you_have_is_free_and_lists_every_measure(site, stand_in):
    client, _, clock = site("public")
    r = ask(client, clock, "What information records do you currently have?")
    body = r.json()
    assert body["answer"]["kind"] == "chat" and body["usage"]["remaining"] == 10   # no question used
    lines = body["answer"]["sentence"].splitlines()
    assert sum(1 for line in lines if line.startswith("- ")) == 17
    assert {"Movement (M)", "Output (O)", "Life (L)", "Energy (É)"} <= set(lines)
    assert stand_in.calls == []                                  # no model call at all


def test_a_chat_keeps_a_question_only_with_its_answer(site, stand_in, monkeypatch):
    """25 Dec 2026: the owner saw a saved question with no answer. The question is now saved
    together with its answer, so if the server stops mid-answer neither is kept."""
    client, _, _ = site("local")
    chat = client.post("/api/chats").json()

    class ServerStopped(BaseException):              # not an Exception, so nothing catches it
        pass

    def server_stops(*args, **kwargs):
        raise ServerStopped("the server was stopped mid-answer")
    monkeypatch.setattr(web_app.engine, "ask", server_stops)
    with pytest.raises((ServerStopped, BaseExceptionGroup)):     # the server may wrap it
        client.post(f"/api/chats/{chat['id']}/ask", json={"question": NIGERIA_2023})
    assert client.get(f"/api/chats/{chat['id']}/messages").json() == []


def test_the_start_message_gives_the_network_address_for_a_team(monkeypatch):
    monkeypatch.setattr(config, "WEB_HOST", "127.0.0.1")
    assert "http://127.0.0.1:" in web_app.ready_message("local")
    monkeypatch.setattr(config, "WEB_HOST", "0.0.0.0")
    monkeypatch.setattr(web_app, "lan_address", lambda: "192.168.1.20")
    text = web_app.ready_message("team")
    assert "http://127.0.0.1:" in text and "http://192.168.1.20:" in text and "TEAM_SETUP" in text


# ---------------------------------------------------------------------------
# Step 4 group 3: the voice routes, and what an answer carries for speaking
# ---------------------------------------------------------------------------
def test_every_answer_carries_its_spoken_sentences_and_the_intro_flag(site, stand_in):
    client, _, clock = site("public")
    body = ask(client, clock, NIGERIA_2023).json()["answer"]
    assert body["spoken"] and "twenty twenty-three" in body["spoken"][0] and body["intro"] is False
    hello = ask(client, clock, "Who are you?").json()["answer"]
    assert hello["intro"] is True and any("Emolé" in c for c in hello["spoken"])


def test_the_voice_status_is_open_and_the_public_demo_speaks_in_the_browser(site):
    client, _, _ = site("public")
    info = client.get("/api/voice").json()
    assert info["tts"] == "browser" and info["stt"] == "browser" and info["name_spelling"]
    assert client.get("/api/me").json()["voice"]["tts"] == "browser"
    assert client.post("/api/voice/speak", json={"text": "Hello."}).status_code == 404
    assert client.post("/api/voice/transcribe", content=b"x" * 500,
                       headers={"Content-Type": "audio/webm"}).status_code == 404
    assert client.get("/voice-test").status_code == 404


def test_local_listening_takes_a_short_recording_only(site, monkeypatch):
    client, _, _ = site("local")
    monkeypatch.setattr(web_app.voice, "status",
                        lambda mode: {"tts": "browser", "stt": "whisper", "why_tts": "", "why_stt": "",
                                      "stt_server": True})
    monkeypatch.setattr(web_app.voice, "transcribe", lambda audio: "What was Nigeria's population in 2023?")
    ok = client.post("/api/voice/transcribe", content=b"x" * 5000, headers={"Content-Type": "audio/webm"})
    assert ok.status_code == 200 and ok.json()["text"].startswith("What was Nigeria")
    too_big = client.post("/api/voice/transcribe", content=b"x" * (config.MAX_AUDIO_BYTES + 1),
                          headers={"Content-Type": "audio/webm"})
    assert too_big.status_code == 413
    assert client.post("/api/voice/transcribe", content=b"x" * 5000,
                       headers={"Content-Type": "text/plain"}).status_code == 415
    empty = client.post("/api/voice/transcribe", content=b"", headers={"Content-Type": "audio/webm"})
    assert empty.status_code == 400


def test_the_voice_test_page_is_for_local_mode_only(site):
    assert site("local")[0].get("/voice-test").status_code == 200
    team, _, _ = site("team")
    assert team.get("/voice-test").status_code in (401, 404)


# ---------------------------------------------------------------------------
# Step 4 close-out: her own voice in the visitor's browser (E-165)
# ---------------------------------------------------------------------------
def _vendor(tmp_path, monkeypatch, files):
    folder = tmp_path / "vendor"
    folder.mkdir()
    for name in files:
        (folder / name).write_text("x")
    monkeypatch.setattr(config, "VENDOR_DIR", folder)


def test_her_voice_in_the_browser_is_offered_once_its_code_is_in_place(site, tmp_path, monkeypatch):
    client, _, _ = site("public")
    _vendor(tmp_path, monkeypatch, config.BROWSER_TTS_FILES)
    offer = client.get("/api/voice").json()["browser_kokoro"]
    assert offer["model"] == "onnx-community/Kokoro-82M-v1.0-ONNX" and offer["dtype"] == "q8"
    assert len(offer["revision"]) == 40 and all(c in "0123456789abcdef" for c in offer["revision"])
    assert offer["voice"] == config.TTS_VOICE and offer["name"] == config.NAME_PHONEMES


def test_no_button_without_the_code_or_where_the_server_speaks(site, tmp_path, monkeypatch):
    client, _, _ = site("public")
    _vendor(tmp_path, monkeypatch, config.BROWSER_TTS_FILES[:-1])       # one file missing
    assert client.get("/api/voice").json()["browser_kokoro"] is None
    local, _, _ = site("local")
    monkeypatch.setattr(web_app.voice, "status",
                        lambda mode: {"tts": "kokoro", "stt": "whisper", "why_tts": "", "why_stt": ""})
    (config.VENDOR_DIR / config.BROWSER_TTS_FILES[-1]).write_text("x")
    assert local.get("/api/voice").json()["browser_kokoro"] is None


def test_the_voice_files_are_served_with_types_a_browser_will_run(site, tmp_path, monkeypatch):
    client, _, _ = site("public")
    for path, kind in (("/static/js/kokoro-worker.js", "javascript"), ("/static/js/voice.js", "javascript")):
        r = client.get(path)
        assert r.status_code == 200 and kind in r.headers["content-type"]


def test_the_browser_voice_download_refuses_a_changed_file(tmp_path, monkeypatch):
    import importlib.util
    spec = importlib.util.spec_from_file_location(
        "download_browser_voice", config.PROJECT_ROOT / "scripts" / "download_browser_voice.py")
    script = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(script)
    monkeypatch.setattr(script, "OUT", tmp_path / "vendor")
    monkeypatch.setattr(script, "fetch", lambda url: b"not the package")
    assert script.main() == 1 and not (tmp_path / "vendor").exists()
    for _, (digest, files) in script.PACKAGES.items():          # every file is pinned
        assert len(digest) == 64 and all(len(d) == 64 for _, d in files.values())


def test_an_empty_line_in_env_means_the_default(monkeypatch):
    """The Step 4 close-out: .env.example has empty lines such as "EMOLE_WEB_HOST=", and a
    copied file made the host empty, which opens the site to the whole network. An empty
    setting now means its default."""
    monkeypatch.setenv("EMOLE_WEB_HOST", "")
    monkeypatch.setenv("EMOLE_TTS_VOICE", "  ")
    assert config._env_str("EMOLE_WEB_HOST", "127.0.0.1") == "127.0.0.1"
    assert config._env_str("EMOLE_TTS_VOICE", "af_alloy") == "af_alloy"
    source = (config.PROJECT_ROOT / "src" / "emole" / "config.py").read_text(encoding="utf-8")
    for name in ("EMOLE_WEB_HOST", "EMOLE_LIMIT_TZ", "EMOLE_DEMO_VIDEO_URL", "EMOLE_STT_MODEL",
                 "EMOLE_TTS_VOICE", "EMOLE_NAME_PHONEMES", "EMOLE_NAME_SPELLING"):
        assert f'_env_str("{name}"' in source


# ---------------------------------------------------------------------------
# Step 5 close-out: listening on the public demo, through Groq's Whisper (E-185)
# ---------------------------------------------------------------------------
CLIP = {"content": b"x" * 5000, "headers": {"Content-Type": "audio/webm;codecs=opus"}}


def test_public_listening_needs_the_groq_key(site, monkeypatch):
    client, _, _ = site("public")
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    assert client.get("/api/voice").json()["stt_server"] is False
    assert client.post("/api/voice/transcribe", **CLIP).status_code == 404
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")
    info = client.get("/api/voice").json()
    assert info["stt_server"] is True and info["stt"] == "browser"      # Chrome still uses its own
    assert "not-a-real-key" not in client.get("/api/voice").text


def test_a_spoken_question_costs_no_question_and_has_its_own_limit(site, monkeypatch):
    client, limiter, _ = site("public")
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")
    monkeypatch.setattr(config, "STT_DAILY_LIMIT", 2)
    client = TestClient(web_app.create_app("public", limiter=limiter, warm_up=False, announce=False))
    monkeypatch.setattr(web_app.voice, "transcribe_hosted", lambda audio, kind: f"heard {kind}")
    before = client.get("/api/me").json()["usage"]["remaining"]
    for _ in range(2):
        r = client.post("/api/voice/transcribe", **CLIP)
        assert r.status_code == 200 and r.json()["text"] == "heard audio/webm"
    refused = client.post("/api/voice/transcribe", **CLIP)
    assert refused.status_code == 429 and "type" in refused.json()["detail"]
    assert client.get("/api/me").json()["usage"]["remaining"] == before


def test_a_busy_listener_gives_the_turn_back_and_big_clips_are_refused(site, monkeypatch):
    client, limiter, _ = site("public")
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")
    monkeypatch.setattr(config, "STT_DAILY_LIMIT", 1)
    client = TestClient(web_app.create_app("public", limiter=limiter, warm_up=False, announce=False))

    def busy(audio, kind):
        raise web_app.voice.VoiceNotReady("Listening is busy at the moment. Please type your question.")
    monkeypatch.setattr(web_app.voice, "transcribe_hosted", busy)
    assert [client.post("/api/voice/transcribe", **CLIP).status_code for _ in range(2)] == [503, 503]
    big = client.post("/api/voice/transcribe", content=b"x" * (config.STT_HOSTED_MAX_BYTES + 1),
                      headers={"Content-Type": "audio/mp4"})
    assert big.status_code == 413
    other = client.post("/api/voice/transcribe", content=b"x" * 5000,
                        headers={"Content-Type": "audio/webm", "Origin": "https://example.com"})
    assert other.status_code == 403


def test_the_second_whisper_model_is_tried_when_the_first_is_full(monkeypatch):
    import httpx2 as httpx
    import openai

    from emole.pipeline import llm
    monkeypatch.setenv("GROQ_API_KEY", "not-a-real-key")
    calls = []

    class Said:
        text = " What was Nigeria's population in 2023? "

    def create(**kw):
        calls.append(kw)
        if len(calls) == 1:
            reply = httpx.Response(429, request=httpx.Request("POST", "https://example.com"))
            raise openai.RateLimitError("full", response=reply, body=None)
        return Said()
    fake = type("C", (), {"audio": type("A", (), {"transcriptions": type("T", (), {
        "create": staticmethod(create)})})})
    monkeypatch.setattr(llm, "_hosted_client", lambda provider, key: fake)
    text = web_app.voice.transcribe_hosted(b"x" * 500, "audio/mp4")
    assert text == "What was Nigeria's population in 2023?"
    assert [c["model"] for c in calls] == list(config.STT_HOSTED_MODELS)
    assert calls[0]["file"][0].endswith(".m4a") and len(calls[0]["prompt"]) <= config.STT_PROMPT_CHARS


def test_what_whisper_invents_out_of_silence_is_dropped():
    words = web_app.voice.real_words
    assert words(" Thanks for watching! ") == "" and words("you") == "" and words(None) == ""
    assert words("Questions to Emolé about countries such as Nigeria") == ""
    assert words("Thank you.") == "Thank you." and words("And Kenya?") == "And Kenya?"
