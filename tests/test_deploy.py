"""Step 5: packaging, the public server's settings, small files, and who may be answered by whom."""

import gzip
import json
import os
import re
import subprocess
import sys
import threading
import time

import pytest
import yaml

from emole import config
from emole.pipeline import llm
from tests.test_web import GHANA_2023, NIGERIA_2023, ask, site  # noqa: F401  (site is a fixture)
from web import app as web_app
from web import assets, voice
from web.limits import Limiter

ROOT = config.PROJECT_ROOT


def pins(name: str) -> dict:
    lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
    return dict(
        re.match(r"([A-Za-z0-9_.-]+)==([^\s#]+)", x).groups() for x in lines if re.match(r"[A-Za-z].*==", x)
    )


# ---------------------------------------------------------------- the image and Render's settings
def test_the_server_uses_the_same_versions_as_everything_else():
    everything, server = pins("requirements.txt"), pins("requirements-server.txt")
    build = pins("requirements-build.txt")
    assert len(server) >= 12 and not set(server) & {"pytest", "ruff", "matplotlib", "pyarrow", "ollama"}
    assert {k: v for k, v in server.items() if everything.get(k) != v} == {}
    assert {k: v for k, v in build.items() if k in everything and everything[k] != v} == {}


def test_the_public_site_never_loads_the_heavy_libraries(real_db_path):
    code = (
        "import sys, pathlib; from emole import config; config.DB_PATH = pathlib.Path(sys.argv[1]); "
        "import web.app as a; a.create_app('public', warm_up=False, announce=False); a.get_ready(); "
        "print([m for m in ('matplotlib', 'pyarrow', 'ollama', 'pytest') if m in sys.modules])"
    )
    env = {**os.environ, "EMOLE_MODE": "public", "SESSION_SECRET": "x", "PYTHONPATH": str(ROOT)}
    out = subprocess.run(
        [sys.executable, "-c", code, str(real_db_path)], cwd=ROOT, env=env, capture_output=True, text=True
    )
    # pandas loads pyarrow by itself where it is installed; the server image does not have it.
    assert out.returncode == 0 and out.stdout.strip() in ("[]", "['pyarrow']"), out.stdout + out.stderr


def test_render_yaml_holds_no_key_and_the_settings_that_keep_the_demo_safe():
    service = yaml.safe_load((ROOT / "render.yaml").read_text(encoding="utf-8"))["services"][0]
    env = {e["key"]: e for e in service["envVars"]}
    assert service["plan"] == "free" and service["healthCheckPath"] == "/healthz"
    assert service["region"] in ("virginia", "ohio", "oregon")
    for key in ("GEMINI_API_KEY", "GROQ_API_KEY"):
        assert env[key] == {"key": key, "sync": False}
    assert env["SESSION_SECRET"] == {"key": "SESSION_SECRET", "generateValue": True}
    assert env["EMOLE_MODE"]["value"] == "public" and env["EMOLE_COOKIE_SECURE"]["value"] == "true"
    assert env["EMOLE_CLIENT_IP_HEADER"]["value"] and env["EMOLE_COUNTRY_HEADER"]["value"]
    known = (ROOT / ".env.example").read_text(encoding="utf-8")
    assert [k for k in env if not re.search(rf"^{k}=", known, re.M)] == []


def test_the_docker_build_starts_from_nothing_and_never_sees_env_files():
    lines = [
        x for x in (ROOT / ".dockerignore").read_text(encoding="utf-8").splitlines() if x and x[0] != "#"
    ]
    assert lines[0] == "*" and "**/.env*" in lines and not any(x.startswith("!.env") for x in lines)
    docker = (ROOT / "Dockerfile").read_text(encoding="utf-8")
    assert "\nUSER emole\n" in docker and "API_KEY" not in docker


# ---------------------------------------------------------------- small files
@pytest.fixture
def packed(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "PACKED_DIR", tmp_path / "packed")
    later = time.time() + 60

    def add(name: str, data: bytes):
        path = config.PACKED_DIR / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
        os.utime(path, (later, later))
        return path

    return add


def test_a_browser_gets_the_best_packed_copy_it_can_read(site, packed):  # noqa: F811
    client, _, _ = site()
    packed("js/app.js.gz", gzip.compress(b"small"))
    packed("img/earth/earth_albedo.png.webp", b"RIFFsmall")
    r = client.get("/static/js/app.js", headers={"Accept-Encoding": "gzip"})
    assert (
        r.headers["content-encoding"] == "gzip"
        and r.text == "small"
        and "javascript" in r.headers["content-type"]
    )
    assert r.headers["vary"] == "Accept-Encoding"
    plain = client.get("/static/js/app.js", headers={"Accept-Encoding": "identity"})
    assert "content-encoding" not in plain.headers and "EmoleVoice" in plain.text
    picture = client.get("/static/img/earth/earth_albedo.png", headers={"Accept": "image/webp,*/*"})
    assert picture.headers["content-type"] == "image/webp" and picture.content == b"RIFFsmall"
    old = client.get("/static/img/earth/earth_albedo.png", headers={"Accept": "image/png"})
    assert old.headers["content-type"] == "image/png"


def test_a_packed_copy_older_than_its_file_is_not_used(site, packed):  # noqa: F811
    client, _, _ = site()
    os.utime(packed("js/app.js.gz", b"old"), (1, 1))
    assert (
        "content-encoding" not in client.get("/static/js/app.js", headers={"Accept-Encoding": "gzip"}).headers
    )


def test_pages_name_a_version_and_files_say_how_long_to_keep_them(site):  # noqa: F811
    client, _, _ = site()
    for page in ("/", "/app", "/credits"):
        r = client.get(page)
        own = re.findall(r'(?:src|href)="(/static/(?:css|js)/[^"]+|/vendor/[^"]+)"', r.text)
        assert own and all(f"?v={assets.site_version()}" in x for x in own), page
        assert r.headers["cache-control"] == "no-cache"
        assert "immutable" in client.get(own[0]).headers["cache-control"]
    r = client.get("/static/js/kokoro-worker.js")
    assert r.headers["cache-control"] == "no-cache"
    again = client.get("/static/js/kokoro-worker.js", headers={"If-None-Match": r.headers["etag"]})
    assert again.status_code == 304 and again.content == b""
    assert client.get("/static/%2e%2e/app.py").status_code == 404


def test_the_small_chart_library_is_the_same_version_as_the_full_one():
    import plotly

    full = (assets.Path(plotly.__file__).parent / "package_data" / "plotly.min.js").read_text(
        encoding="utf-8"
    )[:200]
    script = (ROOT / "scripts" / "download_browser_voice.py").read_text(encoding="utf-8")
    assert (
        re.search(r"plotly\.js v([\d.]+)", full)[1] == re.search(r"basic-dist-min-([\d.]+)\.tgz", script)[1]
    )


# ---------------------------------------------------------------- who may be answered by whom (E-179)
def test_gemini_is_left_out_where_its_free_terms_do_not_apply(site, stand_in, monkeypatch):  # noqa: F811
    client, _, clock = site()
    monkeypatch.setattr(config, "COUNTRY_HEADER", "cf-ipcountry")
    used = []
    monkeypatch.setitem(config.PROVIDERS, "gemini", {"kind": "standin"})
    monkeypatch.setitem(config.PROVIDERS, "groq", {"kind": "standin"})
    monkeypatch.setitem(
        llm.SENDERS, "standin", lambda link, *a: used.append(link.provider) or stand_in(link, *a)
    )
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["gemini:a", "groq:b"])

    def provider_for(country):
        used.clear()
        clock.t += 7
        head = {"cf-ipcountry": country} if country is not None else {}
        r = client.post("/api/ask", json={"question": NIGERIA_2023, "history": []}, headers=head)
        assert r.status_code == 200
        return set(used)

    assert provider_for("NG") == {"gemini"}
    assert provider_for("DE") == {"groq"}  # and not the answer remembered for Nigeria
    assert provider_for("GB") == provider_for("CH") == provider_for(None) == provider_for("XX") == set()
    assert [link.provider for link in llm.chain()] == ["gemini", "groq"]  # nobody else is affected
    assert {"DE", "FR", "NO", "CH", "GB"} <= config.NO_FREE_GEMINI and "NG" not in config.NO_FREE_GEMINI


def test_a_visitor_sees_only_what_the_site_sees_of_them(site, monkeypatch):  # noqa: F811
    client, _, _ = site()
    monkeypatch.setattr(config, "CLIENT_IP_HEADER", "cf-connecting-ip")
    seen = client.get(
        "/api/address", headers={"cf-connecting-ip": "198.51.100.7", "X-Forwarded-For": "1.1.1.1"}
    ).json()
    assert seen["address"] == "198.51.100.7" and seen["read_from"] == "cf-connecting-ip"
    assert client.get("/api/address").json()["read_from"] == "the connection"
    local, _, _ = site("local")
    assert local.get("/api/address").status_code == 404


def test_one_ipv6_home_is_one_connection():
    lim = Limiter(10, 30, 450, 10, "America/Los_Angeles", "s", clock=lambda: 1_800_000_000.0)
    a, b = lim.ip_key("2001:db8:1:2:aaaa::1"), lim.ip_key("2001:db8:1:2:bbbb::9")
    assert a == b and a != lim.ip_key("2001:db8:1:3::1")
    assert lim.ip_key("102.89.1.1") != lim.ip_key("102.89.1.2")


# ---------------------------------------------------------------- what is kept, what is said
def test_the_public_site_keeps_no_diary_of_questions():
    code = "from emole import config; print(config.LOG_QUERIES)"
    for mode, kept in (("public", "False"), ("local", "True"), ("team", "True")):
        out = subprocess.run(
            [sys.executable, "-c", code],
            env={**os.environ, "EMOLE_MODE": mode},
            capture_output=True,
            text=True,
            cwd=ROOT,
        )
        assert out.stdout.strip() == kept, mode


def test_notes_reach_her_voice():
    """The close-out said notes are read aloud, but the website never passed them on (correction 22)."""
    out = {
        "kind": "chart",
        "sentence": "Egypt carried the most.",
        "notes": ["Airlines registered in a country."],
    }
    assert web_app.shape(out)["spoken"] == [
        "Egypt carried the most.",
        "A note: Airlines registered in a country.",
    ]


def test_a_fixed_reply_plays_its_recording_only_for_the_same_words(site, tmp_path, monkeypatch):  # noqa: F811
    client, _, clock = site()
    monkeypatch.setattr(config, "AUDIO_DIR", tmp_path)
    first = ask(client, clock, "Hello").json()["answer"]
    assert first["recording"] is None  # nothing recorded yet: she speaks it live
    voice.recording(first["spoken"]).write_bytes(b"clip")
    again = ask(client, clock, "good morning").json()["answer"]
    assert again["recording"].startswith("/static/audio/said_") and again["recording"].endswith(".mp3")
    monkeypatch.setattr(config, "NAME_PHONEMES", "other")
    assert ask(client, clock, "hey").json()["answer"]["recording"] is None
    assert ask(client, clock, GHANA_2023).json()["answer"]["recording"] is None


# ---------------------------------------------------------------- the check of the live site
def test_check_live_passes_on_a_running_copy(real_db, monkeypatch, tmp_path, capsys):
    import importlib.util

    import uvicorn

    spec = importlib.util.spec_from_file_location("check_live", ROOT / "scripts" / "check_live.py")
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)
    monkeypatch.setattr(config, "EMOLE_MODE", "public")
    monkeypatch.setenv("SESSION_SECRET", "test")
    server = uvicorn.Server(
        uvicorn.Config(
            web_app.create_app("public", warm_up=False, announce=False),
            host="127.0.0.1",
            port=0,
            log_level="critical",
        )
    )
    threading.Thread(target=server.run, daemon=True).start()
    while not server.started:
        time.sleep(0.05)
    port = server.servers[0].sockets[0].getsockname()[1]
    monkeypatch.setattr(sys, "argv", ["check_live.py", f"http://127.0.0.1:{port}", "--wait", "10"])
    check.main()
    server.should_exit = True
    said = capsys.readouterr().out
    wrong = [line for line in said.splitlines() if line.strip().startswith("WRONG")]
    # Nothing was packed here, so only the two lines about weight may complain.
    assert all("unpacked" in w or "heavy" in w for w in wrong), said
    assert "a greeting is answered and costs nothing" in said


def test_health_answers_a_monitor_that_only_asks_for_the_head(site):  # noqa: F811
    client, _, _ = site()
    assert client.head("/healthz").status_code == 200
    assert json.loads(client.get("/healthz").text)["mode"] == "public"


def test_check_live_reads_a_cut_connection_as_a_refusal_only_if_the_site_is_up():
    """Windows can report a refused big message as a cut connection (E-187)."""
    import importlib.util

    spec = importlib.util.spec_from_file_location("check_live", ROOT / "scripts" / "check_live.py")
    check = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(check)

    class Site:
        def __init__(self, alive):
            self.alive = alive

        def go(self, path, **kw):
            if path == "/healthz" and self.alive:
                return 200, {}, b""
            raise ConnectionResetError(10054, "cut")
    assert check.refusal(Site(alive=True), b"x") is None
    assert check.refusal(Site(alive=False), b"x") == 0


# ---------------------------------------------------------------------------
# Step 6: a lighter first visit on phones (E-189), and the share picture (E-191)
# ---------------------------------------------------------------------------
def test_a_phone_gets_the_half_size_map_and_everyone_else_the_full_one(site, packed):  # noqa: F811
    client, _, _ = site()
    packed("img/earth/earth_masks.png.webp", b"RIFFfull")
    packed("img/earth/earth_masks.png.1024.webp", b"RIFFhalf")
    webp = {"Accept": "image/webp,*/*"}
    address = "/static/img/earth/earth_masks.png"
    assert client.get(address, headers=webp).content == b"RIFFfull"
    assert client.get(address + "?size=1024", headers=webp).content == b"RIFFhalf"
    plain = client.get(address + "?size=1024", headers={"Accept": "*/*"})        # no WebP: the original
    assert plain.headers["content-type"] == "image/png"


def test_the_chat_page_opens_without_waiting_for_the_chart_library(site):  # noqa: F811
    page = site()[0].get("/app").text
    assert not re.search(r"<script[^>]+plotly", page)
    assert re.search(r'<link rel="prefetch"[^>]+id="chartCode" href="/vendor/plotly\.min\.js\?v=\w+"', page)


def test_both_pages_say_what_to_show_when_they_are_shared(site):  # noqa: F811
    client, _, _ = site()
    for address in ("/", "/app"):
        page = client.get(address).text
        assert 'property="og:image" content="https://emole.onrender.com/static/img/share.jpg"' in page
        assert 'name="twitter:card" content="summary_large_image"' in page
