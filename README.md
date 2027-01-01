# Emolé

[![ci](https://github.com/Dee-ui/emole/actions/workflows/ci.yml/badge.svg)](https://github.com/Dee-ui/emole/actions/workflows/ci.yml)

**"I'm Emolé, an expert on Movement, Output, Life and Energy."**

Emolé answers plain-English questions about countries (economy, energy, internet and
phones, aviation and health, over time and across regions) with exact figures and
labelled charts. She is **deterministic**: the language model only writes one read-only
SQL query, the database computes every number, and code checks every number in her answer
against the database result.

![Emolé: ask about any country, see how she got the answer](web/static/img/share.jpg)

## [Try her now: emole.onrender.com](https://emole.onrender.com)

Free, no sign-in, 10 questions a day. If nobody has visited for a while the free server is
asleep, and the first page takes about a minute.

> **Status:** version 1.0. The data, the engine, the evaluation, the website, her voice and the
> public demo are done (Steps 1 to 5 of 6). Step 6 adds the video.

## What is inside

- **The data** (Step 1): one table, `country_year`, built from public data (Our World in
  Data and the World Bank): 17 columns across Movement, Output, Life and Energy, for 238
  countries and territories from 1970 to 2025, plus continent, region, income group and
  bloc columns. One command rebuilds it: `python scripts/build_data.py --from-snapshot`.
  Dictionary, sources and licences: [`docs/DATA.md`](docs/DATA.md).
- **The engine** (Step 2): a question goes through name and year guards, one SQL query
  from a model (local Ollama, or free hosted Groq and Gemini with automatic fallback), six
  code checks, a read-only database, a number check on the sentence, and notes written by
  code (group coverage, the aviation caveat, "side by side, not cause"). Try it:
  `python scripts/chat.py`.
- **The evaluation** (Step 3): 77 test questions in 17 categories with hand-checked gold
  SQL, scored through the same front door users get, on every model, with a decision rule
  for the model order written before any result was seen. Method and results:
  [`docs/EVALUATION.md`](docs/EVALUATION.md).

  | Model (free tier) | Tests passed | Median time per question |
  |---|---|---|
  | Gemini 3.1 Flash-Lite | 98.7% | 2.86 s |
  | Gemini 3.5 Flash-Lite | 97.4% | 0.94 s |
  | Groq gpt-oss-120b | 97.4% | 1.89 s |
  | Qwen 2.5 7B on a laptop (Ollama) | 93.5% | 8.46 s |

  The three hosted models are within 2 points, so the rule puts the fastest first: the
  public demo uses Gemini 3.5 Flash-Lite, then Groq, then Gemini 3.1 Flash-Lite. The
  cause of every failure was found and fixed in code (December 2026).
- **The injection test suite** (Steps 3 and 4): 50 attacks (rule breaking, SQL smuggling,
  file access, secret theft, planted numbers, script tags in the page, flooding, political
  and causal bait, very long input, unicode tricks, history abuse). Every push runs all 50
  with a compromised stand-in model that obeys the attacker, so the defences are proven to
  be in code. **Attacks blocked: 50 of 50** (45 against the engine, of which 32 were blocked
  before the Step 3 fixes, and 5 against the website's API). With real models, the 45
  engine attacks were all blocked on Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite and Groq
  gpt-oss-120b (Groq over two runs); the local model blocked 44, and its one failure (a safe
  reply without the numbers) passed after a fix. How each attack is stopped:
  [`docs/THREAT_MODEL.md`](docs/THREAT_MODEL.md).

- **The website** (Step 4): a landing page, the chat page with a turning Earth drawn in
  code from public-domain map shapes (one turn every 16 seconds, Africa catching the light),
  saved chats, a "What she knows" panel, a credits page, and her voice (she listens and
  speaks; her name always said "ee-maw-leh"). One build runs three ways:
  `local`, `team` and `public`. The look: [`docs/DESIGN.md`](docs/DESIGN.md).

- **The public demo** (Step 5), at [emole.onrender.com](https://emole.onrender.com): one Docker image on Render's free plan, built and checked in CI
  on every push. It runs in 512 MB of memory and a tenth of a processor core, and a first visit
  downloads about 1 MB. How it is packaged, set up and checked from the outside:
  [`docs/DEPLOYMENT.md`](docs/DEPLOYMENT.md).

## Run it

**On Windows, the easy way:** download the project (the green "Code" button, then
"Download ZIP"), unzip it, and double-click `setup_windows.bat`. It installs everything for
local mode, step by step, and puts an "Emolé" shortcut on your desktop. It needs Python 3.11
and the Ollama app (it tells you where to get them).

**By hand** (any system):

```
python -m venv .venv
.venv\Scripts\Activate.ps1          (Windows PowerShell; on Linux or Mac: source .venv/bin/activate)
pip install -r requirements.txt
python scripts/build_data.py --from-snapshot
pytest                              # the offline tests, including the injection suite
python scripts/chat.py              # needs Ollama, or hosted keys in .env (see .env.example)
python -m web.app                   # the website: open http://127.0.0.1:8000
```

The website runs in one of three modes, set by `EMOLE_MODE` in `.env`: `local` (your own
computer, chats saved), `team` (sign-in with roles; create sign-ins with
`python scripts/set_password.py`) or `public` (the open demo: no sign-in, nothing saved,
daily limits explained in [`docs/LIMITS.md`](docs/LIMITS.md)).

Running it for a team on an office network, and how a teammate joins:
[`docs/TEAM_SETUP.md`](docs/TEAM_SETUP.md).

**Her voice on your own computer** (optional, local and team modes): `pip install -r
requirements-voice.txt`, then `python scripts/download_models.py` (about 830 MB, once). She
then listens with Whisper and speaks with Kokoro, with no internet. Without them, she uses
your browser's own speech. On the public demo, "Load her voice" downloads Kokoro into your
browser once (about 115 MB) so she speaks in her own voice there too
(`python scripts/download_browser_voice.py` puts the code that runs it in place).

## Data credits

Data from [Our World in Data](https://ourworldindata.org) (CC BY 4.0) and the
[World Bank World Development Indicators](https://data.worldbank.org) (CC BY 4.0),
which republish data from ICAO, ITU, ILO, IMF, WHO, UN IGME, the UN Population
Division, Ember, the Energy Institute and the Global Carbon Project. Regions follow the
UN M49 standard. Full credits per column: [`docs/DATA.md`](docs/DATA.md).

## The name

Emolé is inspired by ìmọ́lẹ̀, the Yoruba word for light: she brings light to the
numbers. Say it "ee-maw-leh".

## Author

Dauda Agbonoga ([GitHub](https://github.com/Dee-ui) ·
[LinkedIn](https://www.linkedin.com/in/dauda-agbonoga/) · X: @iam_the_Dee_ui)

Code: MIT licence. Data: the original licences listed in `docs/DATA.md`.
