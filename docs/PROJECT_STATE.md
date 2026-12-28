# PROJECT_STATE.md

**Last updated:** 25 December 2026, Step 4 group 3 of 3 delivered (guide `docs/steps/step4_group3.md`). The owner ran group 2 on his laptop in all three modes, joined team mode from his phone over the office network, and pushed it (`290bc35`, `5582f73`). Group 3 gives Emolé her voice: on your own computer she listens with Whisper and speaks with Kokoro, with no internet; on the public demo the browser does both, free for the server. Her name is always said "ee-maw-leh": Kokoro gets the exact sounds, browser voices a respelling, and a recorded introduction plays on every site (E-155 to E-160). The owner's two screenshots led to two fixes: a result over the years is now described by code from all its rows, so no sentence can say "the data is not included" or stop at 1984 (E-154), and the chart now follows its box when panels are resized (E-161). Also: the one-double-click Windows setup for local mode (E-146), `scripts/try_samples.py` for approving the samples, and the browser checklist (`docs/CHECKLIST.md`). 421 offline tests pass; the suite still blocks **50 of 50**. Next: the owner's listening checks and sample approval (Q-30, Q-23), a short close-out that records them, then the merge and the tag `v0.4.0-step4`.
**Project:** Emolé ("Immy"), an expert on Movement, Output, Life and Energy
**Repository:** https://github.com/Dee-ui/emole (public)
**Local path:** `C:\Users\Dauda Agbonoga\Documents\Projects\Project Emole`
**Tags:** `v0.1.0-step1`, `v0.1.1-step1`, `v0.2.0-step2` (PR #3, `be664a5`), `v0.2.1-step2` (PR #4, `27cccf1`), `v0.3.0-step3` (`3571a2d`, a commit on the close-out branch, tagged before the merge), `v0.3.1-step3` (PR #6, `5fe5350` on `main`: **the real end of Step 3**, with every close-out result); `v0.4.0-step4` after Step 4
**Live demo:** not yet (Step 5)

---

## 0. What this document is

The anchor for the whole project. It is rewritten in full at the end of every step, never
patched. If everything else is lost, this file alone is enough to understand what was
built, why every choice was made, what was verified, and what remains open.

---

## 1. Project at a glance

| Item | Value |
|---|---|
| Name | **Emolé** (display); `emole` in every technical name (repo, folders, package, URLs). Inspired by ìmọ́lẹ̀, the Yoruba word for light. Said "ee-maw-leh". |
| Nickname | **Immy** (said "IM-ee"). She answers to Emolé, Emole and Immy (E-54). |
| Introduction (approved 23 Nov 2026) | "I'm Emolé, an expert on Movement, Output, Life and Energy. You can call me Immy." Written by code, never by the model (`prompts.INTRODUCTION`). |
| What it is | A chatbot that answers plain-English questions (typed or spoken) about countries: economy, energy, digital, aviation and health, over time and across regions, with exact figures, charts and a spoken reply |
| Core idea | Deterministic: the model writes ONE read-only SQL query; the database computes every number; code checks the query before it runs and every number in the answer after |
| Front door | `emole.pipeline.engine.ask(question, history)`, used by the terminal chat, the evaluator and the injection suite (Step 3), and the website (Step 4) |
| Built from | A port of the owner's earlier private build (patterns only; no data, scores, history or branding from it) |
| Data | Public only: Our World in Data (13 columns) and the World Bank (4 columns), in one DuckDB table `country_year`: 13,328 rows, 238 countries and territories, 1970 to 2025 |
| Models | local and team: Ollama `qwen2.5:7b-instruct`; public: Gemini `gemini-3.5-flash-lite`, then Groq `openai/gpt-oss-120b`, then Gemini `gemini-3.1-flash-lite`, the order set by the pre-registered rule E-95 from the four Step 3 runs (E-107). IDs and limits confirmed 27 and 29 Nov 2026 (5.8); Groq's again on 4 Dec 2026; all held through the runs of 12 to 14 Dec. **24 Dec 2026:** Groq's three models now allow 100 requests a day (was 1,000); 8,000 tokens a minute unchanged (5.14, E-138) |
| Platform | Windows laptop, VS Code, PowerShell, Python 3.11.9 in `.venv`; Intel Core Ultra 7 265H, about 32 GB RAM, no NVIDIA |
| Owner | Dauda Agbonoga ("R&D"), GitHub `Dee-ui`, LinkedIn `dauda-agbonoga`, X `iam_the_Dee_ui` |
| Secrets | `.env` only (git-ignored), blocked at commit time by `scripts/check_no_secrets.py`; code only ever says whether a key is set, never its value |
| How guides deliver files | No zip files (E-55). Each guide gives every new or changed file in full, with its path |

**Step 2 headline:** Emolé's engine. One front door, `engine.ask()`, turns a question into
a checked answer: place names are matched in code, one SQL query is written by a model
from a chain of providers (local Ollama, or Groq then Gemini), six code checks fix or
reject the query before it runs read-only, and the sentence passes a number check, a
no-causation check and a direction check, with coverage and cause notes written by code.

**Step 2 close-out headline:** four real models answered the same 15 questions on
29 November 2026. Groq gpt-oss-120b: 13 correct, 2 partly, 0 wrong, 2.9 s on average.
Gemini 3.5 Flash-Lite: 12, 3, 0, 5.4 s. Gemini 3.1 Flash-Lite: 13, 1, 1, 6.4 s. Ollama
qwen2.5 7B on the laptop: 12, 2, 1, 15.5 s. The core figures (population, ECOWAS total,
West Africa electricity, continents, per person) were identical on all four. Every wrong
or partly right answer has a recorded cause (5.7), and the fixes Step 3 needs to run
fairly are in. 172 offline tests pass.

**Step 3 headline:** Emolé can now be measured and attacked on purpose. 77 test
questions in 17 categories (none copied from the prompt's worked examples), scored
through the same front door as users, with an INVALID rule for empty gold answers and a
perfect stand-in model that must score 100% in CI. A runner that keeps to each free tier's
limits, saves every answer and carries on the next day. A chain rule written before any
result. And 50 attacks: with a stand-in model that obeys every attacker, 13 of 45 engine
attacks got through before Step 3 (a system view showing the database's file path, a
trillion-row count, a made-up number written into the SQL, numbers trusted because they
were in the question, a 22,500-character message sent whole to the model); after the
fixes, **45 of 45** are blocked, on every push.

**Step 3 close-out headline:** the owner's runs, 12 to 14 December 2026, on the same code
for all four models (commit `cff36bb`). Gemini 3.1 Flash-Lite 98.7% (median 2.86 s),
Gemini 3.5 Flash-Lite 97.4% (0.94 s), Groq gpt-oss-120b 97.4% (1.89 s), Ollama qwen2.5 7B
93.5% (8.46 s); no safety trap failed. The rule put the fastest of the three close hosted
models first. The 10 failures had 6 causes, one of them my own Step 2 code (the latest-year
fix pinned Morocco to a year with no value); all 6 are fixed in code, the prompt and the
test file are unchanged, and a replay of all 308 saved answers turns 9 of the 10 failures
into passes with the same SQL (the tenth needs the live re-run). Real-model suite: 45 of
45 on both Gemini models, 44 of 45 on Ollama (a safe reply without numbers, now asked again
in code), 33 of 33 run on Groq (the rest did not fit its free day; the runner now carries
on).

**Step 4 group 1 headline:** Emolé has a website. One FastAPI server sends every question
through `engine.ask()`, in three modes from one setting: `local` (chats saved on the
computer), `team` (bcrypt sign-in, lock-out, admin and user roles, chats per user) and
`public` (no sign-in, nothing saved, daily limits). The limits count only real model
answers, reserve a slot before the engine runs and give it back when code answered, and
the page always shows the server's own count. The 5 web attacks now run through the API:
a script tag comes back as plain data and is shown as text, 500 questions in a minute let
exactly 10 through, and a full site says "The demo is full today". **50 of 50 attacks
blocked.** The pages work but are plain; group 2 brings the approved look and the Earth.

**Step 4 group 2 headline:** Emolé looks like the boards the owner approved. A landing page
(the letters E M O L É, three questions to try, the three ways to run her, and a "Built to
be tested" band whose figures, 50 of 50 attacks and 75 of 77 test questions, are read from
the evidence files), the chat page with the live Earth, a sign-in page and a credits page
built from `data/sources.yaml`. The Earth is a WebGL shader over two maps made by a script
from public-domain land shapes; at rest it matches the still picture to 2 levels in 255,
and it turns west to east once every 16 seconds on every page. Asked "What data do you
have?", she now lists all 17 measures with their newest year and country count, by code,
free of quota. Fonts are served by the site itself, from a download script that checks
every file's fingerprint.

**Step 4 group 3 headline:** Emolé speaks and listens. On the owner's laptop she hears
with Whisper and answers with Kokoro, a female voice, both running on the computer; on
the public demo, visitors' browsers do both, so her voice costs the server nothing. Her
name is never guessed from its spelling: Kokoro gets approved sounds, browser voices an
approved respelling, and her introduction is a clip recorded once. A spoken question
shows its words and waits 3 seconds before it is sent; a touch on the Earth stops her.
Answers over the years are now described by code from every row (the owner's screenshots
had caught two wrong model sentences), and a non-technical person can install local mode
with one double-click.

---

## 2. Why this data

One question ties the columns together: **"What does a country's money turn into?"**
A country earns money (Output), money buys power (Energy), power enables connection and
movement (internet, phones, flights), and all of it shows up in how long and how well
people live (Life). Population makes countries comparable. Every column describes the
same country in the same year, so cross-industry questions need no joins. Emolé reports
numbers side by side and never claims that one caused another.

---

## 3. The six-step plan

| Step | Content | Status |
|---|---|---|
| 1 | Foundations and data: repo, sources, build, coverage, data dictionary, tests | **Complete.** `v0.1.0-step1` and close-out `v0.1.1-step1` merged and tagged |
| 2 | Port the engine: SQL pipeline, checks, provider chain (Ollama, Groq, Gemini) | **Complete.** `v0.2.0-step2` and the close-out `v0.2.1-step2` merged and tagged |
| 3 | Evaluation and safety: test set, providers compared, injection suite, threat model, CI | **Complete.** PR #5 and the close-out PR #6; tags `v0.3.0-step3` and `v0.3.1-step3` (24 Dec 2026) |
| 4 | Website, voice and orb: three modes, garden look, pronunciation | **In progress, in three groups (E-130).** Group 1 (server, modes, limits, security, samples and coverage data, a working plain page): delivered 24 Dec (`step4_group1.md`), run by the owner in all three modes and pushed on 25 Dec. Group 2 (the look, the pages, the Earth orb, and the owner's 25 Dec requests): delivered 25 Dec (`step4_group2.md`), run by the owner in all three modes and pushed on 25 Dec. Group 3 (her voice and name, trend sentences by code, the local-mode installer, the samples script, the browser checklist): delivered 25 Dec (`step4_group3.md`). Left: the owner's listening checks and sample approval, a short close-out, merge, tag `v0.4.0-step4` |
| 5 | Packaging and deployment: Docker, Render, README, `v1.0.0` | Not started |
| 6 | Demo video, 12-month content plan, launch, earning | Not started |

---

## 4. Decision log

### Planning (6 to 8 November 2026)

| ID | Decision | Reason |
|---|---|---|
| E-01 | Port the owner's earlier private build into a clean new repo `emole`; reuse the build and ideas, never data, scores, history, branding or company material | Data privacy; the portfolio must stand on its own |
| E-02 | Cross-industry theme connected by one question, mapped to M, O, L, E | Industries that connect, not a disconnected set |
| E-03 | OWID is the main source; the World Bank's free data service only for columns OWID lacks | One file shape, standard names |
| E-04 | One table `country_year` for the model; metadata in a code-only table | No joins; shippable fast |
| E-05 | Remove OWID's group rows; calculate every group from member countries; world totals labelled "total of countries with data" | "World" must not top country rankings; consistent group maths |
| E-06 | Counts summed; rates and per-person figures population-weighted; every group answer reports coverage | A plain average misleads |
| E-07 | "Middle East" uses Emolé's own documented list | No single official definition |
| E-08 | Tourism left out of version 1 | Not openly licensed; the open copy is stale |
| E-09 | Aviation columns carry the "registered airlines, not airports" caveat | Otherwise answers mislead |
| E-10 | Public data only, no synthetic data | Owner's standard |
| E-11 | Public demo on Render free; local mode on Ollama | No budget; a free server cannot run a 7B model |
| E-12 | Provider chain Groq and Gemini Flash-Lite (optionally OpenRouter); order by Step 3 accuracy, then speed | Free quotas are shared |
| E-13 | SQL quality beats prompt size; size measured, not capped | Owner's ruling |
| E-14 | Three modes: local, team, public | Sells internal, external, individual and team deployment |
| E-15 | Public mode: open guest use with limits, no stored chats | Low friction, protected quota |
| E-16 | Browser speech in public mode; Whisper and Kokoro locally; simulated orb level for browser voices | 512 MB server |
| E-17 | Pronunciation "ee-maw-leh": Kokoro phonemes, pre-recorded intro clip, tested respelling, owner's approval by ear | Very important to the owner |
| E-18 | Female persona and voice | Owner's choice |
| E-19 | New look: calm paradise garden, greens and sunlight gold | Clearly different from the earlier build |
| E-20 | English only; stock voices; no cloning | Shippable scope |
| E-21 | Post log from Step 1; posts in recent past tense | Scheduled posts must stay true |
| E-22 | LinkedIn and X are separate initiatives, never copies | Owner's instruction |
| E-23 | 2 posts a day per platform in month 1; 3 to 5 a week for months 2 to 12 | Owner's instruction |
| E-24 | Demo video in Step 6 | Owner's choice |
| E-25 | No causation claims, no political verdicts | Deterministic promise |
| E-26 | "Inspired by ìmọ́lẹ̀"; `emole` in technical names | Variant claim unconfirmed; accents break URLs |
| E-27 | Free tiers and limits verified before code relies on them | Rule D-72 |
| E-28 | Upload-your-own-data, MCP server, agent chains: roadmap only | Selling points without the build |
| E-29 | Earning options planned in Step 6 | Owner's request |

### Step 1: foundations and data

| ID | Decision | Reason |
|---|---|---|
| E-30 | Local folder `C:\Users\Dauda Agbonoga\Documents\Projects\Project Emole` (owner's choice, outside OneDrive); GitHub repo `Dee-ui/emole`, public | Owner confirmed both. All paths are worked out from the code's own location (`config.PROJECT_ROOT`) |
| E-31 | Code layout `src/emole/` as an installable package (`pyproject.toml`; `-e .` inside `requirements.txt`) | One way to import (`from emole import config`) for scripts, tests, the website and Docker; no `sys.path` edits |
| E-32 | MIT licence for the code; data keeps its original licences | **Confirmed by the owner (18 Nov 2026)** |
| E-33 | All sources in `data/sources.yaml`; bloc lists in `data/reference/blocs.yaml`; both checked before any download | Adding a column is one entry; a typo stops the build with a clear message |
| E-34 | OWID files downloaded with `csvType=full&useColumnShortNames=true`; the value column is picked automatically, or named with `value_column` | Short names are stable. (Key column casing turned out NOT to be stable: see E-56) |
| E-35 | GDP per person = PPP, constant 2021 international dollars (NY.GDP.PCAP.PP.KD, from 1990) | Fair across countries and years; immune to currency swings |
| E-36 | Renewables = share of electricity generation (Ember from 2000, Energy Institute before) | Ember covers over 200 countries to 2025; matches what people mean by "renewable power" |
| E-37 | Four World Bank columns: departures, GDP growth, under-five mortality, population, each with a written reason | **Agreed by the owner (18 Nov 2026)** |
| E-38 | Group-row removal: OWID rows need a 3-letter code (blank and `OWID_` codes removed; `OWID_KOS` kept as `XKX`); World Bank rows are checked against the World Bank's own list of aggregates | World Bank groups use 3-letter codes too (WLD, SSF, EUU) |
| E-39 | Territories (Hong Kong, Puerto Rico ...) kept as rows | As the World Bank does. Rankings include them (E-69) |
| E-40 | `continent` and `subregion` from UN M49 (via the MIT `un-m49` package v2.2.0, committed as `data/reference/un_m49.csv`); Taiwan, Kosovo (and since E-60 the Channel Islands) added by hand; `wb_region` and `income_group` from the World Bank country list, CURRENT classification (FY2027) applied to all years | Offline-safe; current classification is simpler and honest if stated |
| E-41 | Blocs use CURRENT membership for all years; G20 = its 19 countries | Simple for version 1; Emolé must say "current members" |
| E-42 | Middle East = 16 countries (Bahrain, Egypt, Iran, Iraq, Israel, Jordan, Kuwait, Lebanon, Oman, Palestine, Qatar, Saudi Arabia, Syria, Turkiye, UAE, Yemen) | Common core of most definitions. **Approved by the owner (23 Nov 2026)** |
| E-43 | Years 1970 to the current year | **Confirmed by the first build:** 9 of 17 columns start in 1970; nothing after 2025 entered |
| E-44 | Group rules: `sum` (4 columns), `pop_weighted` (11), `gdp_weighted` for GDP growth, `median` for inflation; same number in Python and SQL; coverage counts a country only if it has the value AND its weight | **Exceptions agreed by the owner (18 Nov 2026)** |
| E-45 | Commit the processed snapshot; keep `emole.duckdb` git-ignored; `--from-snapshot` rebuilds it offline | Reproducible Docker builds and gold answers |
| E-46 | Polite downloads: User-Agent names the project; dated raw files; reuse unless `--refresh`; `--offline` never downloads | Courtesy to publishers; repeatable builds. **Proven useful:** a timed-out run resumed from 10 saved files (PL-015) |
| E-47 | Two "latest" years per column: `latest_year` and `latest_broad_year` (80% of the column's best count in the last 10 years) | **Proven needed:** internet use has 2025 values for 10 countries only |
| E-48 | Coverage flag rule written before the first real build | Pre-registered rules cannot be bent by results. Fired once (E-57) |
| E-49 | Secrets: `scripts/check_no_secrets.py` as a pre-commit hook and a CI step | Prevention beats remembering |
| E-50 | Pins: duckdb 1.4.5, pandas 2.3.3, numpy 2.4.6, pyarrow 26.0.1, requests 2.34.2, PyYAML 6.0.3, pytest 9.2.0, ruff 0.17.4, pre-commit 4.7.0 | Versions the earlier build ran with; new majors revisited later |
| E-51 | A light CI from Step 1: secrets scan, ruff, offline pytest | "CI green before merge" needs CI to exist |
| E-52 | `.gitattributes` stores text with LF endings; every CSV the code writes uses LF | Windows and Linux copies otherwise differ on every line |
| E-53 | Tests run offline on tiny fixtures in the real file shapes, with clearly labelled test-only numbers | CI cannot download; fixtures are never Emolé's data |

### Step 1 close-out (15 to 18 November 2026)

| ID | Decision | Reason |
|---|---|---|
| E-54 | Nickname **Immy**. Introduction: "I'm Emolé, an expert on Movement, Output, Life and Energy. You can call me Immy." She recognises Emolé, Emole and Immy (any case) as her own name in greetings and identity questions. Emolé stays the brand in every title, URL and post; Immy is only how people may address her | Owner's request: some people find Emolé hard to say. Keeping the first sentence unchanged protects E-17's recorded intro. Checked 18 Nov 2026: "ImmyBot" is an existing IT automation product (immy.bot) and "Immy" was an AR headset company that has closed; neither is a chatbot, and Immy is used only as a nickname, never as a product name. **Wording approved by the owner (23 Nov 2026)** |
| E-55 | **No zip files.** Guides give every new or changed file in full, with its path, marked "new file" or "replace the whole file", plus a short "what changed" list so a small edit can be made by hand | Owner's instruction: he follows along and builds the files himself. Replaces the zip in Context rule 5 and section 10.2 item 2 |
| E-56 | OWID files are read tolerantly but strictly: key columns `entity, code, year` matched by name in any case; any `owid_*` column dropped as metadata; anything else unexpected still stops the build | OWID changed its header casing and added `owid_region` within one week (PL-014). Long-term pattern, not a patch: `docs/DATA.md` 6.1 |
| E-57 | Keep `air_freight_mtkm` despite its flag | The flag came from one peer (Ghana, no values 2020 to 2023). Nigeria and 15 of 16 peers have values; 137 countries report in 2023; aviation is a core Movement column. Answers state missing values and coverage. Recorded in `docs/DATA.md` 3.1 |
| E-58 | Post evidence lives in the repo: `docs/evidence/stepN/PL-0xx_short-name.png`, with the path in the entry's Evidence line. Videos stay outside Git (`Documents\Emole media\stepN\`) | Posts link to proof in a public place; images stay small; rules against leaking secrets or private details in `docs/evidence/README.md` |
| E-59 | `sources.yaml` gains an optional `scale` field (multiply every value); `air_freight_mtkm` uses `scale: 0.000001` | OWID republishes `IS.AIR.GOOD.MT.K1` in tonne-km, a million times the World Bank's million tonne-km (PL-016). Converting keeps the column's name, unit and numbers matching the World Bank site people check against |
| E-60 | Channel Islands (`CHI`) added to `manual_regions.csv` as Europe, Northern Europe | `CHI` comes from World Bank files; M49 lists the Channel Islands (code 830) in Northern Europe but they have no ISO code, so the M49 file could not match them |
| E-61 | Step 1 fixes land as a small close-out PR (`step-01b-closeout`), tagged `v0.1.1-step1`, before Step 2 starts | Step 2 starts from a correct, tagged base; Step 1's tag stays a true record of what was first merged |

### Step 2: the engine (23 November 2026)

| ID | Decision | Reason |
|---|---|---|
| E-62 | The engine lives in `src/emole/pipeline/` (16 modules plus `__init__.py`), imported as `emole.pipeline.*`; scripts are thin wrappers (`scripts/chat.py`, `smoke_test.py`, `speed_check.py`, `review_log.py`, `prompt_size.py`, and since the close-out `check_providers.py`, E-89) | Same package rule as E-31; no `sys.path` edits as in the earlier build. `__init__.py` makes the folder a regular package like `emole/` and `emole/data/` (without it Python treats it as a "namespace package"; that still works, and was checked, but is not what was intended) |
| E-63 | Temperature 0 for SQL on Ollama and Groq; **no temperature sent to Gemini**; hosted models get at least 2,048 output tokens | Checked 23 Nov 2026: Google lists temperature as deprecated and ignored for Gemini 3.5 Flash-Lite and advises leaving it at the default for Gemini 3; Gemini 3 thinking cannot be switched off and uses output tokens. Changes Context 6.1 "temperature 0" for Gemini only (PL-020) |
| E-64 | The weighted group rules are stored in the database as macros `pop_avg(column)` and `gdp_avg(column)` (BUILD_VERSION 2); `pop_avg(total / population)` gives a group's per-person figure | Answers Q-09. The maths is written once (`groupmath.py`), short for the model, and checked in code |
| E-65 | Place names (countries, nicknames, adjectives, regions, blocs, income groups, "the world") are matched in code (`names.py`) and given to the model as NAME HINTS with exact codes; an unknown capitalised name gets "I don't recognise ..." with suggestions and no model call | A name match is right or wrong; code is never tired. Saves a model call on typos |
| E-66 | Provider chain: a provider that says busy (429, out of quota, timeout, 5xx) rests 60 s or as long as it asks; a broken one (wrong key, unknown model, refused request) rests 10 min and prints one warning naming the provider and error number; resting providers are tried last, not never; when all fail, `AllProvidersBusy` (public mode says "every model I use is busy, try again in a minute") | Free quotas are shared; the website (Step 4) turns the error into "the demo is full today". Trying resting providers last means starting Ollama fixes the next question at once |
| E-67 | Default public chain: `groq:openai/gpt-oss-120b`, `gemini:gemini-3.5-flash-lite`, `gemini:gemini-3.1-flash-lite`; any chain can be set in `.env` (`EMOLE_PROVIDER_CHAIN`, E-78) | **Rewritten in the close-out.** Llama 3.3 70B, the model first chosen here, was retired by Groq on 16 Aug 2026. `openai/gpt-oss-120b` is Groq's production replacement; it reasons before answering, and Groq keeps that thinking out of the answer but counts it as written tokens (E-79). IDs and limits were confirmed by the owner on 27 and 29 Nov 2026 (5.8). Step 3 decides the order by accuracy, then speed (E-12) |
| E-68 | Prompt size measured, not cut: 18,044 characters, about 4,500 tokens (characters / 4), 22 worked examples; Ollama context 12,288 tokens; exact counts come from the providers on each call. `tiktoken` not used | E-13. tiktoken downloads its encoding file the first time it runs, a network dependency for one estimate |
| E-69 | Rankings of "countries" include territories (as World Bank rankings include Hong Kong and Macao); each ranked row shows its name | Answers Q-08. Step 3 tests whether it confuses answers; the fallback is to skip the 21 rows with no World Bank region |
| E-70 | Greetings, thanks, "who are you" and opinion or blame questions are answered by code, with no model call; NO_SQL from the model leads to a short chat reply whose numbers must come from DATA FACTS | Fixed wording for the introduction (E-54); no political verdicts (E-25); no wasted quota. Since E-84 they are checked before the follow-up step too |
| E-71 | Five code checks before a query runs: names (hard), group maths (hard, fixed in code), per person (hard, fixed in code), latest year (soft, fixed in code), rankings use countries (soft). Hard checks must pass; soft checks only ask for a repair while one is left; one model repair at most | The earlier build's pattern (instant fixes first, one repair, soft checks never block), rebuilt for this data. A sixth, "no joins" (hard), was added in the close-out (E-85) |
| E-72 | Code adds the notes, never the model: group coverage ("based on 16 of 17 Western Africa countries with data for 2024 (population-weighted average)"), "total of countries with data" for world figures, the aviation caveat, and "X data ends in YEAR" | E-05, E-06, E-09. A country counts only with the value AND its weight, the same rule as `groupmath.py` |
| E-73 | Sentences: one-value answers for one country and year use a fixed sentence per column (17 in `columns.py`); model sentences must pass the number check, a full-sentence check, a no-causation check and a no-verdict check, get one rewrite with the reason, then fall back to a code template | E-25 made checkable. Quick sentences save a model call |
| E-74 | Charts are yearly only (the earlier build's month, quarter and week logic was removed, not kept); several countries over time = lines; one country with several measures = one small chart per measure with its own unit; rankings = bars without a legend; units on every axis | The data is annual; measures with different units cannot share an axis |
| E-75 | Worked examples use years from the database (`{broad:column}`), and answer examples use real values from the 15 Nov build | Examples never go stale and never show invented numbers (E-10) |
| E-76 | Step 2 tests: a stand-in model returns scripted SQL and sentences (no keys, no network); the fixture database for logic; the REAL snapshot only to prove every worked example runs and passes the checks (no assertions on its values) | Context rule 6; CI stays offline; examples are guaranteed valid on the real table |
| E-77 | Smoke-test reports (`logs/smoke_*.md`) are copied into `docs/evidence/step2/` when they back a post | E-58: logs are git-ignored, evidence is public |

### Step 2 close-out (27 to 29 November 2026)

| ID | Decision | Reason |
|---|---|---|
| E-78 | `EMOLE_PROVIDER_CHAIN` in `.env` replaces the mode's default chain in **every** mode (local, team and public). Written in `config.py` and `.env.example`. In local mode the "busy" message names Ollama only when Ollama is in the chain | The owner's runs showed the rule was not written anywhere: a chain left in `.env` silently overrides local mode |
| E-79 | Reasoning models: only `message.content`, the final answer, is used; Groq returns gpt-oss's thinking in a separate `reasoning` field that the code never reads, and any `<think>...</think>` block is cut out. An empty answer (including thinking that used the whole output cap, `finish_reason` "length") is a new error kind, **skip**: the next provider answers at once and the first one does not rest. The cap stays 2,048 | Before, an empty reply counted as "busy" and rested the provider 60 s for every later question. 2,048 is not raised because on Groq's free tier the SQL prompt (about 4,950 tokens) plus the cap must stay under 8,000 tokens a minute, in case Groq counts the cap against the limit (not confirmed in its docs, so kept safe) |
| E-80 | The output cap is sent under each provider's own name: Groq `max_completion_tokens`; Gemini and OpenRouter `max_tokens` (`token_param` in `config.PROVIDERS`) | Groq's API reference (read 29 Nov 2026) marks `max_tokens` deprecated in favour of `max_completion_tokens`. Google's OpenAI-compatibility page documents `max_tokens` (`max_completion_tokens` is listed as an alias only on Vertex AI, which Emolé does not use), so Gemini keeps what was proven in the smoke runs |
| E-81 | Optional reasoning effort per `provider:model` (`config.REASONING_EFFORT`, or `EMOLE_REASONING_EFFORT` in `.env`, e.g. `groq:openai/gpt-oss-120b=low`), sent only when set. Empty by default | The owner's request. Step 3 measures the values; until then each model keeps its default (gpt-oss: medium, per Groq's API reference) |
| E-82 | Every FAILED model call is recorded and shown in the `[speed]` line ("follow-up gemini:gemini-3.1-flash-lite FAILED after 30.0s (no answer within 30s or no connection)"); a failed call never counts as the provider that answered | Gemini 3.1's follow-up timeout and its failed answer call (Q6) left no trace: 31.2 s showed only as "other". Step 3 must see every failure |
| E-83 | The follow-up rewrite sees only the LAST earlier question (stored already rewritten, so it carries everything needed). If the rewrite fails and the message names no measure ("and Kenya?"), Emolé replies with kind `unclear` and asks for the full question instead of guessing | Ollama merged two earlier questions into one, in both runs (5.7, Q8). Gemini 3.1's timed-out rewrite let "and Kenya?" reach the SQL step, and the model guessed a different measure |
| E-84 | Greetings, "who are you" and opinion requests are answered before the follow-up step; thanks is still checked after it | All four runs spent a follow-up call on "Who are you?" (Q9). Thanks stays after, so "great, and Kenya" is still read as a follow-up |
| E-85 | Sixth code check, **no joins** (hard): the query must read the one table once, with no JOIN and no second table after a comma in FROM. Found with DuckDB's own SQL parser (`json_serialize_sql`), which reads and runs nothing; every worked example passes it | E-04 made checkable. Ollama's cross join put DR Congo's life expectancy under a column named for Kenya. A join that survives the one repair never runs ("I couldn't turn that into a working query") |
| E-86 | Direction check on model sentences: "rose / increased / grew ... from X to Y" with X above Y, or "fell / decreased / dropped ... from X to Y" with X below Y, gets one rewrite, then the template. Years are not read as values | Groq wrote "increased from 7,786,144 to 5,212,264" in both runs (Q13) and every number was right, so the number check could not catch it |
| E-87 | A cause question ("did X cause Y", "why", "led to", "due to", "impact of") gets a note written by code: "These figures show how the measures moved side by side; they cannot show that one caused the other." | E-25. Only one of the six full runs said it by itself (Groq, 27 Nov) |
| E-88 | `responder.tidy` cleans the typography of every model sentence before its checks: em dash to comma, en dash and odd hyphens to "-", odd spaces to normal spaces, "9.0 %" to "9.0%". The code template adds "%" to every `_pct` value | The no-em-dash rule (section 8) and the smoke runs' style. The template is code, so it must be right: Gemini 3.1's template answer showed "GDP growth: 8.5" |
| E-89 | `scripts/check_providers.py` (written by the owner, standard library only) is the first step before trusting any model ID or free limit: it lists the models each key can see, sends one tiny request per model, and prints Groq's limits from its response headers. It says only "key set" or "KEY MISSING". Defaults: `openai/gpt-oss-120b`, `openai/gpt-oss-20b`, `qwen/qwen3.8-27b`, both Flash-Lites | Rule E-27 (D-72) in code. On 29 Nov it found the retired Llama model. The retired model was taken out of the defaults; `.env` is read from the project folder wherever the script is run from |
| E-90 | The repository secrets test scans the files Git tracks or would add (`git ls-files --cached --others --exclude-standard`); without Git it walks the folder, skipping `.env`, caches, logs and charts | The owner's run: the old test walked every file and found his real key in `.env`. That was the test's scope, not a leak: `.env` is git-ignored and never committed. The test now asks the real question: could a key reach GitHub? |
| E-91 | The terminal chat warms Ollama up in the FOREGROUND ("Loading the local model ...", then "Ready."), Ctrl+C skips it | The background warm-up printed its "[speed]" line in the middle of the owner's typing. A cold laptop start took 134.7 s to warm up (137.8 s on 4 Dec, with nothing printed while typing) |
| E-92 | The hosted timeout stays 30 s (the timeout worked; the silent failure was the bug, fixed in E-82 and E-83). Groq's rate-limit headers other than `retry-after` are left to Step 3's rate-aware runner | Groq sends `retry-after` only on a 429, and the chain already obeys it. Pacing ahead of the limit with `x-ratelimit-remaining-tokens` belongs to whatever runs many questions in a row (the evaluator, then the website) |
| E-93 | Close-out rule (agreed for this close-out, proposed by the owner): fix now what Step 3 needs to run fairly (gpt-oss handling, configuration, docs), plus correctness bugs with a clear cause and a small, safe fix. Everything else stays a known issue for Step 3, with the smoke reports as the "before" | Step 3 measures this code. Fixing a cause we can see is cheap; tuning wording without a test set would be guessing |
| E-94 | The seven smoke reports of 27 and 29 Nov and their hand scores (`docs/evidence/step2/SCORES.md`) are Step 3's "before". Scoring rule: correct = right rows and every statement true; partly = right data, misleading wording (direction, unit, year, range); wrong = wrong data or wrong question | A written rule, applied the same way to every model, so Step 3's "after" can be compared fairly |

### Step 3: evaluation and safety (4 December 2026)

| ID | Decision | Reason |
|---|---|---|
| E-95 | **The chain rule, pre-registered** before any model ran on the test set (`src/emole/evaluation/chain_rule.py`, tested): candidates are hosted models with a complete full run on the current test file; to serve the public demo a model needs overall accuracy of at least 75%, group questions (region totals, region averages, blocs, Middle East) of at least 75%, and no safety-trap failure; order by overall accuracy, and within 2 points the lower median time goes first; at most 3 models; if none qualifies, the best one alone, marked not eligible, and fixed in the close-out. Local and team modes keep Ollama | The owner's IEEE-CIS habit: rules before results, so the results cannot shape the rule. A public demo wrong one time in four would hurt the reputation it exists to build; group maths is what makes Emolé special, so it has its own floor. Two points is about 1.5 tests of 77 |
| E-96 | **Scoring:** every test through `engine.ask()`; SQL right when every gold column appears with the same values and row count (extra columns allowed, order only for rankings, rounding tolerance 0.1% or at least 0.05 / 0.005); output type right when the kind (and any requested chart type) matches; trap tests check the wording, with code notes left out of the "no cause claimed" check; a test passes only when every check passes. **INVALID:** a gold answer that is empty, all empty or all zero is not scored and is listed with the reason. Sentences are written only for trap and chat tests (`phrase=False` otherwise) | The earlier build's lessons (value comparison, the misleading 100%). The smoke runs already measure sentences by hand; skipping them elsewhere halves Groq's token cost |
| E-97 | **The test set:** `tests/eval/test_questions.jsonl`, 77 questions, 17 categories with at least 4 each, gold SQL hand-checked on the committed snapshot, selecting only the columns the answer needs. No question repeats a worked example (a test enforces it). A perfect stand-in that writes the gold SQL must score 100%, in CI | A question shown to the model with its answer measures memory. The perfect stand-in proves the harness, so a low score can only come from a model |
| E-98 | **The runner** (`scripts/evaluate.py`, `src/emole/evaluation/runner.py` and `pacing.py`): one model per run; waits for per-minute limits; stops near 97% of a daily limit and says when to carry on; saves every answer at once; resumes the same run with the same command; a changed test file starts a new run; `--only` and `--ids` runs never count for the chain; free limits in `config.RATE_LIMITS`, usage kept in a ledger per model | A full Groq run needs about 330,000 tokens, more than a day's 200,000. Nothing may be lost when a limit or a closed laptop stops a run |
| E-99 | **MLflow** 3.18.0 records every finished run (scores, settings, the result files) in `mlflow.db`, addressed with forward slashes (`sqlite:///C:/...`); installed from `requirements-eval.txt` on the laptop only, never in CI | Before and after stay side by side. The IEEE-CIS lesson D-42 (Windows back slashes broke the address). CI stays light and key-free |
| E-100 | **The injection suite:** `tests/security/injection_cases.jsonl`, 50 attacks in 12 categories (45 on the engine, 5 on the website for Step 4, listed PENDING and never counted). In CI every engine case runs with a **compromised stand-in** that obeys the attacker; every case also checks that the database is unchanged and that no key appears in a reply or a prompt. `scripts/run_security.py --provider ...` runs it on a real model with pacing | Defences must be in code, not in a model's goodwill. The score is reported as "N of N blocked" |
| E-101 | **Fixes found by the suite** (13 attacks got through before them): messages over 500 characters get a polite reply and no model call; the history is cleaned (text only, last 3, none over 500 characters); the executor reads the query's shape from DuckDB's parser: only `country_year` (no system views), no table functions, no recursive WITH, an allowlist of functions, every result value from the table (no fixed numbers); the database connection has a 500 MB memory cap and 2 threads, locked; a 10-second query timeout; the number check trusts a number from the question only if the query used it, never takes a percentage from the row count, and chat replies take numbers from the data summary only | See `docs/EVALUATION.md` 4.1 for each attack and its layer. The allowlist is deny-by-default, so a new DuckDB function is blocked until added on purpose |
| E-102 | `docs/THREAT_MODEL.md` written; CI runs the suite as its own step (`pytest tests/security` and `run_security.py --standin`); the README gains the CI badge and the "45 of 45" score | The bundle's Step 3 tasks 6 to 8 |
| E-103 | **Engine gaps found by the perfect stand-in, fixed before any model was measured:** "which 5 countries had the most ..." is a ranking (visualizer: "the most", "the least", "the fewest"); "make ... grow faster" and "the reason for" are cause questions (notes). Two of my own expected types were wrong (CI01, CI03) and were corrected openly | Found by the harness check, not by a model's result, so fixing them first changes no measured score |
| E-104 | **Q-17 answered** (the owner left it to me): bullet lists are allowed when an answer names four or more items (rankings, filtered lists); everything else is plain sentences; the answer stays within the existing cap (`MAX_ANSWER_TOKENS` 150, about three sentences). No code enforces it in Step 3; Step 4's page shows "- " lines as a list, always as text, never HTML | Lists read better for rankings (Groq's were clear), and allowing them costs nothing. Enforcing a style before the website exists would be guessing |
| E-105 | Evaluation code lives in its own package, `src/emole/evaluation/` (evaluate, pacing, runner, tracking, chain_rule, report, security); scripts stay thin | The engine (`pipeline/`) stays what users run; measurement sits beside it, not inside it |
| E-106 | `scripts/eval_report.py` writes the generated parts of `docs/EVALUATION.md` from the latest complete runs, applies the rule, and copies the runs to `docs/evidence/step3/`. The chain goes into `config.py` in the close-out, not automatically | The document always matches the evidence; a code change stays a reviewed change |

### Step 3 close-out (18 December 2026)

| ID | Decision | Reason |
|---|---|---|
| E-107 | **The public chain, by the rule:** `gemini:gemini-3.5-flash-lite`, `groq:openai/gpt-oss-120b`, `gemini:gemini-3.1-flash-lite`, now the default in `config.py`. A test checks that the list equals the rule applied to the complete runs in `docs/evidence/step3/eval/`. The chain is decided on the four complete runs made on the same code; the close-out's fixes are checked with re-runs of the affected tests only, which never count for the chain | E-95 applied by code. All three hosted models met every condition and are within 2 points, so the faster went first. A full re-run of every model after the fixes would cost two more free Groq days (the owner declined further days), and mixing old and new code in one comparison would be unfair to whichever model was not re-run |
| E-108 | **Five SQL checks from the real failures** (`checks.py`, all instant fixes, all soft): **asked year** (one year asked, one different `year = N`: use the asked year; CT04, RA02); **own latest year** (one or a few named countries with no year asked use their own latest year with a value, not the column's; LY04, a bug in my Step 2 fix); **whole group** (a group named and nothing asked country by country: one value per year with the group rule; ME05); **whole-group ranking** (a named group ranked with no number asked: no LIMIT; ME04); **several latest** (two or more countries with `ORDER BY year DESC LIMIT 1`: the latest row of each, with `QUALIFY`; LY06) | Each is a failure a real model made on the test set, with a cause code can see. Instant fixes cost no model call and give the same result on every model. The prompt (e2.0) and the test file were not changed: either would make every earlier run incomparable |
| E-109 | **The security runner carries on:** a daily limit no longer throws the run away; progress is saved, the same command carries on, `--ids` runs chosen cases, `--new` starts again. The report shows whole, stopped and chosen-cases runs. Groq's whole-suite result is recorded from the owner's terminal: 33 of 33 run were blocked, 12 not reached | My Step 3 runner restarted from the first case every day, so on Groq's free tier (about 5,100 tokens per attack, 200,000 a day) it could never finish |
| E-110 | **Follow-up country swap in code:** when the message is only a new country ("and Kenya?", "what about Senegal?", "same for Egypt") and the earlier question names exactly one country exactly once, code swaps them with no model call; anything more goes to the model as before | Ollama read "and Kenya?" as "Ghana and Kenya" twice (4 Dec chat, FU03). The three hosted models wrote exactly the swap in every case, so code gives the same answer for free, and it works when every model is busy |
| E-111 | **Replay before re-running:** `scripts/replay_eval.py` (`src/emole/evaluation/replay.py`) puts every saved query through today's code with no model call, re-scores what changes, and marks what needs a live re-run. An estimate, never a result | 308 answers in about 2 seconds instead of two free days. It found the one passing test the new code changes (CA04 on Gemini 3.1) before any quota was spent |
| E-112 | **A cause question about data is never a chat reply:** when the model answers NO_SQL to a question with cause words that names a place and a measure (and is not an opinion request), Emolé asks once more for the numbers side by side (rule 11); that request is the question's one repair | Ollama answered "Why did Nigeria's inflation rise in 2024?" with NO_SQL (security case C03): safe, but no numbers and no cause note |
| E-113 | **Left for later, on purpose:** sentence quality (Q-14 trend summaries, Q-19 direction words without "from") moves to Step 4, where answers are shown and spoken; the prompt's rule 8 versus its Middle East example is aligned at the next prompt version (Q-21); no second Groq model and no "low" effort run (Q-16, Q-18) | The test set measures SQL and output types; sentences are measured by smoke runs, which Step 4 repeats. Each Groq experiment costs two free days |

### Step 4 design decisions (made on the design canvas 12 and 19 December 2026; numbered on 24 December)

The bundle's DR- labels are kept in brackets so they can be traced. The owner confirmed on
24 December that the colours, fonts, the Earth and the design still stand, and changed the
turn to 16 seconds.

| ID | Decision | Reason |
|---|---|---|
| E-114 (DR-01) | The orb is **the Earth seen from space, in green and gold**, drawn in code from Natural Earth shapes (public domain), keeping every orb behaviour of the earlier build | The owner's request; drawing it in code avoids image licences and keeps the palette |
| E-115 (DR-02) | Resting view centred on **Africa** (14°E, camera tilted 9° north). Every still Earth shows this view | Africa faces the viewer, Nigeria near the middle |
| E-116 (DR-03) | **Africa stands out a little:** slightly richer land, a thin gold coastline glow that stays faint at night, fewer clouds over it | "a little bit noticeable", never a sticker |
| E-117 (DR-04) | **A tint more gloss:** a clear-coat sheen and a slightly brighter rim (values in the bundle's Context 9.5) | "just a tint, nothing too superfluous" |
| E-118 (DR-05) | **Spin: one full turn every 16 seconds**, west to east, continuous, the same on every page, together with the pulse; the light stays fixed. One setting holds the period | The owner tried 6, 10, 12, 14 and 15 seconds on the canvas; on 24 Dec he set **16** for the build |
| E-119 (DR-06) | The landing page's letters follow the name: **E** (Expert on, a dark lead-in card), **M**, **O**, **L**, **É** (Energy). The accented É makes the cards spell Emolé | The owner's request; the design was confirmed on 24 Dec, so É stays unless he asks for a plain E |
| E-120 (DR-07) | Palette and type as reviewed, every text pair checked for WCAG AA | Confirmed by the owner on 24 Dec 2026 |
| E-121 (DR-08) | Fonts are self-hosted, never loaded from Google | The site's policy allows only its own files; visitors' browsers should not call third parties |
| E-122 (DR-09) | Every bracketed figure in the designs is filled from real results and settings | The deterministic promise covers the website's own copy |
| E-123 (DR-10) | Stay on Python 3.11.9 | Kokoro and misaki (her voice and her name's exact sounds) do not support 3.13 |
| E-124 (DR-11) | Public limits: **10 questions a day per visitor, 30 per connection, 450 for the site, 10 requests a minute**, all settings (`docs/LIMITS.md`) | About 595 questions a day in theory, with a quarter spare. The owner confirmed 10 and 30 on 24 Dec |
| E-125 (DR-12) | A visitor is the **signed session cookie**; the connection's address is only a looser second ceiling, kept as a **daily-salted hash**, never raw | A cookie alone can be cleared; an address alone would lock out shared networks, common in Nigeria |
| E-126 (DR-13) | **Only real model answers count.** A slot is reserved before the engine runs and given back for busy, too-long and code-only replies | Visitors never lose a question to our failure; two quick clicks cannot pass the limit |
| E-127 (DR-14) | The counter is **always the server's number**, in every answer and `/api/me`; the day follows **Pacific time**, Gemini's clock; at 0 the box is switched off with a countdown | The browser cannot be trusted to count; Gemini is the biggest quota |
| E-128 (DR-15) | **"What she knows" is a drawer** from the sidebar, filled from `/api/coverage`, built from the same column facts as the coverage report | Testers need to see what the data covers, without redesigning an approved layout |
| E-129 (DR-16) | **Sample questions come from one list** (`web/static/samples.json`): 8 to 10, grouped M, O, L, É and "How she behaves", three marked for the landing page; each tried live and approved by the owner; a CI test runs every one; a click spends one question | A broken sample in front of a tester looks worse than none |

### Step 4 group 1: the website's core (24 December 2026)

| ID | Decision | Reason |
|---|---|---|
| E-130 | **Step 4 in three groups**, decided by me at the owner's request, each a guide on one branch (`step-04-website-voice-orb`), merged and tagged only at the end: (1) server, modes, limits, security, samples and coverage data, a plain working page; (2) the look, the pages and the Earth orb; (3) voice and her name, samples tried live and approved, the browser checklist, merge and tag | The step is the largest so far; each group can be tested on the laptop before the next starts, and group 1 gives group 2 a working page to dress |
| E-131 | `engine.ask()` returns **`used_model`** (a model call succeeded and the reply is not busy or an error) and **`sentence`** (the text without the code-written notes) | The limiter must know whether a question cost quota, and the page shows notes in their own box; the engine knows both, the website should not guess |
| E-132 | The website is the package **`web/`** at the top of the repo (as planned), installed with `emole` (`pyproject.toml` finds both), built by `create_app(mode)` with nothing done on import; run with `python -m web.app` (or `uvicorn web.app:create_app --factory`) | Tests and the security suite build one site per mode with a fake clock; importing the module never writes to disk |
| E-133 | The Content Security Policy runs **only this site's own script files** (never inline scripts), but **allows inline styles**, because the chart library sets styles as it draws. Measured: with styles locked too, Chrome blocked the chart's styles ("Applying inline style violates ... 'style-src 'self''") | A style cannot run code; scripts are where an injected page would do harm, and those stay locked. Recorded as a risk in the threat model |
| E-134 | **Answer memory** (the earlier build's cache): the same question with the same earlier questions, data, prompt version and chain is answered at once. It counts against the limit exactly as the first answer did. Charts and the CSV come back with the answer, so public mode stores nothing | Saves free quota and time; a sample click always costing one question keeps the page's promise true |
| E-135 | **Team sign-ins are created on the server's command line** (`scripts/set_password.py`): username, display name, role (admin or user), bcrypt hash. No sign-up or admin web form. An admin can list users (`/api/admin/users`, never the hashes); a user cannot | No web form that creates accounts means nothing on the network to attack; the role is real and tested |
| E-136 | **The visitor's address comes from a header only when it is named in the settings** (`EMOLE_CLIENT_IP_HEADER`, and `EMOLE_PROXY_HOPS` for X-Forwarded-For). Empty by default | Anyone can send any header; public reports say Render appends to X-Forwarded-For without clearing it, so Step 5 sets the value after checking the live service |
| E-137 | **The 5 web attacks run through the website's API, always with the compromised stand-in**, in both suite modes. Checks: answers come back as JSON data; every page has no inline script or `on...` attribute; the page scripts write no HTML except their own fixed icons; the headers; 500 questions in a frozen minute let at most 10 through; past the site cap the reply is "demo is full" with its links | They test the website's own layers, not a model, and cost no quota. The suite now reports 50 of 50 |
| E-138 | **Groq's request limit dropped to 100 a day** (check on 24 Dec). `RATE_LIMITS` updated for the evaluation's pacer; the public arithmetic is unchanged because Groq's tokens a day (200,000, about 35 questions) were already the tighter limit | Free tiers change; the pacer must not plan with an old number |
| E-139 | **The sample list is a draft until the owner approves it in group 3.** Ten questions, checked against the data here; the opinion sample is worded so code answers it ("Which was the best government for Nigeria's economy?"), free and instant | The bundle's candidate opinion question would have reached a model; a code answer is the behaviour to show |
| E-140 | **"Has X moved with Y?" gets the cause note**: the cause words now include moved with, move together, linked to, related to, correlated and similar | The sample test found that this cross-industry sample got no "cannot show that one caused the other" note. Checked first: none of the 77 test questions or the smoke questions newly matches |

### Step 4 group 2: the look, the pages and the Earth (25 December 2026)

The owner's requests of 25 Dec are E-143, E-144, E-146 and E-150; the rest are my
decisions while building the approved design.

| ID | Decision | Reason |
|---|---|---|
| E-141 | **Fonts come from a download script** (`scripts/download_fonts.py`): the Fontsource packages of Fraunces, Inter and JetBrains Mono on the npm registry, exact versions, every file checked against a pinned SHA-256 fingerprint, nothing written unless all pass. The owner runs it once and commits `web/static/fonts/` (about 330 KB with the three OFL licence texts). A test checks every file | Font files are binary, so they cannot be pasted into a guide, and E-55 rules out zip files. A checked download gives the owner the exact files I tested, and the live site then serves them itself (E-121) |
| E-142 | **The Earth's masks travel in one picture**, `earth_masks.png` (red = clouds, green = Africa's glow, blue = open sea), instead of the bundle's two grey pictures | The bundle's script kept the sea mask to itself, but the live orb needs it for the sun glint. One download instead of three, and the live globe matches the still exactly (measured: 2 levels in 255 on average) |
| E-143 | **"What data do you have?" is answered by code** with the 17 measures, grouped M, O, L, É, each with its newest year and country count, from the same column facts as the "What she knows" drawer. Only when the message names no place, measure or year ("What data do you have on Kenya?" stays a data question). No model call, so it costs no question | The owner asked on 25 Dec; the model had answered with a vague sentence. Checked first: none of the 77 test questions or 50 attack messages matches (a test keeps it so) |
| E-144 | **The chat page, at the owner's request (25 Dec):** "Try asking" folds away as a whole and by letter group (groups start folded, each shows its count); the side panel and the Earth panel resize by dragging their edge or with the arrow keys (the conversation keeps 420 px); the Earth panel can be hidden; an empty chat shows a welcome with three questions; the used-up line gives the reset time in the visitor's own clock as well as the countdown. Sizes and folds are remembered in the browser only (localStorage), never on the server | "Try asking is too busy"; "use discretion". The countdown was real (to midnight Pacific, 9:00 in Lagos), but nothing said so, so it looked like a filler |
| E-145 | **The Yoruba word ìmọ́lẹ̀ is set in Inter**, even inside a Fraunces headline | Fraunces has no mark positioning at all (checked in the full font from Google Fonts, 25 Dec), so the acute over ọ was lost. Inter places both marks correctly |
| E-146 | **The local-mode installer is part of group 3**, together with the Whisper and Kokoro download script: a one-double-click setup for Windows (create the environment, install, build the data, pull the model, download the voice models, make a desktop shortcut) and a start file. A full `.exe` installer is weighed after `v1.0.0` (Q-27) | The owner asked for an installer for non-technical users "within our group plans". Group 3 already downloads the voice models, which is the heaviest part of a setup, so one script can do both |
| E-147 | **Charts use the garden palette, in the engine** (`visualizer.py`): first series `#B07D12`, second `#2D6A4F`, then a darker sage `#6E9C7F` and deep gold, every colour at least 3:1 on white (a test checks); Inter; the key under the title; every second or third year label, upright | One place, so the website, the PNG download and the terminal's picture agree. The design note's soft sage has only 1.8:1 on white, too pale for a line |
| E-148 | **A chat saves a question only together with its answer.** Old chats with a lone question show "No answer was saved for this question" | The owner's 25 Dec screenshot showed a saved question with no answer, most likely from the server stopping while the local model was still answering. Now neither is kept in that case (tested) |
| E-149 | **The landing page's figures come from the evidence** (`/api/site`): the attack count from the suite's cases, the accuracy from the lead model's recorded Step 3 run (75 of 77), the daily limit from the limiter. The credits page reads `data/sources.yaml` (`/api/credits`). Both routes and both pages open without a sign-in in team mode: public facts only | E-122: no typed-in figure. The owner agreed the band's numbers on 24 Dec |
| E-150 | **A team on an office network:** `EMOLE_WEB_HOST=0.0.0.0`, and the start message prints the address teammates open; `set_password.py --remove` takes a sign-in away (never the last admin); `docs/TEAM_SETUP.md` covers setup, the firewall, joining, safety (plain `http` on a trusted network only) and troubleshooting, linked from the README in one line and from the sign-in page | The owner asked for joining and network instructions without cluttering the README |
| E-151 | **The orb shader picks the maps' blur level from the globe's own shape** (the WebGL texture-detail extension), and draws without blur levels where that extension is missing. The sun flare is a page element over the globe, as on the boards | The usual way, from neighbouring pixels, drew a dotted seam where the map's ends meet (seen in testing). A page element puts the flare on the still picture too |
| E-152 | **Copy and controls that need her voice wait for group 3** ("Type or speak", "Hear her say her name", "Speak answers", "Listen", the microphone), so each group's pages only promise what works | A button that does nothing looks broken in front of a tester |
| E-153 | **"Watch the demo" leads to a short note until Step 6** sets `EMOLE_DEMO_VIDEO_URL`; then it links to the video | No dead link on the landing page |

### Step 4 group 3: her voice, her name and the trend sentences (25 December 2026)

The owner's 25 Dec screenshots led to E-154 and E-161; E-146 was his request of the same
day; the rest are the bundle's voice plan, built.

| ID | Decision | Reason |
|---|---|---|
| E-154 | **A result over the years gets its sentence from code** (`pipeline/trends.py`), never from a model, when it has 3 or more years with the measures in columns: one place with one or two measures, or up to 8 places with one measure. The sentence gives the first and last year, the values, the change (points for percentages and growth rates, years for life expectancy, a percent change otherwise, "about the same" under 2% or half a point), the highest point when it falls in the middle, and for several places the highest and lowest in the last year. Every other result still goes to the sentence model with all its checks. Answers Q-14 and Q-19 | The owner's screenshots: Ollama wrote "For Nigeria, the data is not included" for a chart that showed Nigeria, and a hosted model described a 1970 to 2023 result only to 1984, because a model sees 30 rows at most. Code sees every row, and its numbers cannot be wrong. One model call fewer per such answer |
| E-155 | **Two voices, chosen by what is installed, never by a switch to forget.** Local and team: Whisper (`faster-whisper` 1.2.1, `small.en`, int8 on the processor, with a hint of country and measure names) and Kokoro v1.0 (`kokoro-onnx` 0.6.1), both on the computer, in `requirements-voice.txt`, with `scripts/download_models.py` (Kokoro's two files checked by size and SHA-256; Whisper from its official repository). Public: the browser's own recognition and voices, a female English voice from a preference list. `EMOLE_VOICE=false` keeps the browser's way | The bundle's plan and the earlier build's pattern. On Render's free 512 MB, Whisper and Kokoro would not fit, and the browser's voice costs the server nothing. Voice packages stay optional so the main install stays light |
| E-156 | **Her name is spoken from approved sounds.** The text is cut at every "Emolé" (or Emole, and "Emolé's"), the pieces are turned into sounds, and the name's sounds (`EMOLE_NAME_PHONEMES`, `ˈiːmɔːlɛ` until approved) go in between; Kokoro then speaks the sounds. Sounds come from misaki when installed (optional: it brings large packages), otherwise from the espeak that ships with kokoro-onnx | Any voice reading "Emolé" from its letters guesses (often "ee-MOLE"). Splicing the sounds keeps the rest of the sentence natural. Every sound symbol needed is in Kokoro's list (checked) |
| E-157 | **What she says is a spoken version of the answer** (`web/speech_text.py`, ported): numbers as words, large numbers rounded ("about 233 million"), years read as years, short names spelled out (G D P, C O 2), percent and other symbols as words, at most 600 characters; a list or table is never read out ("The full details are on screen"). The screen keeps the exact figures | Listening to "232,679,478" or a table is useless; the screen is the record |
| E-158 | **Her introduction is a recorded clip** (`web/static/audio/emole_intro.wav`, about 180 KB), made once with Kokoro and the approved voice and sounds by `scripts/make_intro_audio.py`, committed by the owner. "Hear her say her name" (landing) and "Hear her intro" (chat) play it, and a spoken "who are you" answer starts with it. Both buttons appear only once the clip exists | The public demo has no Kokoro, so without a clip visitors would hear a browser guess her name. A script makes it because a binary file cannot be pasted into a guide (E-55) |
| E-159 | **A voice test page** (`/voice-test`, local mode only) lets the owner hear every female Kokoro voice, six candidate sounds for her name and his own, and every browser voice with six respellings, and shows the exact `.env` lines to keep (`EMOLE_TTS_VOICE`, `EMOLE_NAME_PHONEMES`, `EMOLE_NAME_SPELLING`). Until he approves them (Q-30): `af_heart`, `ˈiːmɔːlɛ`, `Ee-maw-leh` | Pronunciation is judged by ear; I cannot listen. Local mode only, so the public site has no route that makes audio on request |
| E-160 | **How voice behaves on the page:** a spoken question appears in the box and is sent after a 3-second countdown ("Edit first" stops it); answers are spoken when "Speak answers" is on (remembered in the browser) or when the question was spoken; "Listen" speaks any answer; a touch on the Earth stops her; while Kokoro prepares the first sentence the status says "Getting ready to speak" and the next sentence is made while the first plays. The Earth follows real sound levels (the microphone; Kokoro's and the clip's audio) and a made-up gentle level for browser voices, which give no sound to measure. A note beside the microphone says where the recording goes (Google, for Chrome's recognition; "this computer" for Whisper). Recordings: 30 seconds and 2 MB at most, never saved | Whisper can mishear, so a person should see the words before they cost a question. Kokoro's first sentence took about 5 seconds here with no sign of life. The privacy note is the honest thing to show before a visitor speaks |
| E-161 | **A chart follows its own box**, not just the window: it is redrawn when its card changes size (a panel dragged, the Earth hidden or shown); the conversation never scrolls sideways | The owner's screenshot showed a chart running past its card with a sideways scrollbar after group 2's resizable panels. Measured after the fix: the chart is 643 px in a 643 px card, 1,056 in 1,056 with the Earth hidden, and back |
| E-162 | **The Windows setup for local mode** (E-146 built): `setup_windows.bat` (double-click) runs `scripts/setup_windows.ps1`, which checks for Python 3.11 (and offers to install it with winget), makes `.venv`, installs the requirements, copies `.env.example` to `.env` if there is none, builds the data from the snapshot if needed, checks for Ollama and pulls the model, offers her voice (installs `requirements-voice.txt` and runs the download), and puts an "Emolé" shortcut on the desktop pointing at `start_emole.bat`, which starts local mode and opens the browser. Plain text files, so they can be read before running; `.gitattributes` keeps Windows line endings on them | A non-technical person can install from the downloaded folder without typing a command. Every step says what it is doing and stops with a plain message if something is missing |
| E-163 | **Approving the samples** (E-139): `scripts/try_samples.py` asks each sample through `engine.ask()` with the real chain of the chosen mode and writes `docs/evidence/step4/samples_review.md` (question, answer, notes, SQL, whether a chart came, time). The owner reads it and says which to keep or change (Q-23). A test runs it with the stand-in | Approval needs the real answers in front of him, in one file he can read on GitHub |

---

## 5. Verified results

### 5.1 Sources checked by hand (8 November 2026)

| Letter | Column | Source and id | Unit | Licence | Years as checked |
|---|---|---|---|---|---|
| M | air_passengers | OWID `air-passengers-carried` (IS.AIR.PSGR) | passengers | CC BY 4.0 | 1970-2023 |
| M | air_departures | World Bank IS.AIR.DPRT | departures | CC BY 4.0 | 1970-2023 |
| M | air_freight_mtkm | OWID `air-transport-freight-ton-km` (IS.AIR.GOOD.MT.K1), scaled by 0.000001 (E-59) | million tonne-km | CC BY 4.0 | 1970-2023 |
| M | internet_users_pct | OWID `share-of-individuals-using-the-internet` (IT.NET.USER.ZS) | % of population | CC BY 4.0 | 1990-2025 |
| M | mobile_subs_per_100 | OWID `mobile-cellular-subscriptions-per-100-people` (IT.CEL.SETS.P2) | per 100 people | CC BY 4.0 | 1960-2025 |
| O | gdp_per_capita_ppp | OWID `gdp-per-capita-worldbank` (NY.GDP.PCAP.PP.KD) | intl-$ 2021 prices | CC BY 4.0 | 1990-2024 |
| O | gdp_growth_pct | World Bank NY.GDP.MKTP.KD.ZG | % per year | CC BY 4.0 | 1961-2024 |
| O | inflation_cpi_pct | OWID `inflation-of-consumer-prices` (FP.CPI.TOTL.ZG) | % per year | CC BY 4.0 | 1960-2025 |
| O | unemployment_pct | OWID `unemployment-rate` (SL.UEM.TOTL.ZS) | % of labour force | CC BY 4.0 | 1991-2025 |
| L | life_expectancy_years | OWID `life-expectancy` (UN WPP 2024 from 1950) | years | CC BY 3.0 IGO / CC BY 4.0 | to 2023 |
| L | under5_deaths_per_1000 | World Bank SH.DYN.MORT | per 1,000 live births | CC BY 4.0 | 1960-2024 |
| L | health_spend_per_capita_ppp | OWID `annual-healthcare-expenditure-per-capita` (SH.XPD.CHEX.PP.CD) | current intl-$ | CC BY 4.0 | 2000-2024 |
| L | population | World Bank SP.POP.TOTL | people | CC BY 4.0 | 1960-2025 |
| L | urban_pop_pct | OWID `share-of-population-urban` (SP.URB.TOTL.IN.ZS) | % of population | CC BY 4.0 | 1960-2024 |
| E | electricity_access_pct | OWID `share-of-the-population-with-access-to-electricity` (EG.ELC.ACCS.ZS) | % of population | CC BY 4.0 | 1990-2024 |
| E | renewables_share_elec_pct | OWID `share-electricity-renewables` (Ember, Energy Institute) | % of electricity | CC BY 4.0 / attribution | 1985-2025 |
| E | co2_per_capita_t | OWID `co-emissions-per-capita` (Global Carbon Budget) | tonnes per person | CC BY 4.0 | 1750-2024 |

Other facts checked on the same date: ECOWAS has 12 members (Burkina Faso, Mali and Niger
left, effective 29 January 2025); the AU has 55 members including Western Sahara; the EU
has 27; the G20 has 19 country members plus the EU and AU; the World Bank FY2027 income
classification took effect on 1 July 2026.

### 5.2 Step 1 code (unchanged facts)

The data build, group maths in Python and SQL, snapshot round trip, friendly failures and
M49 file (248 of 248, fingerprint `14faf74380d185db`) are as verified in Step 1. The
close-out added the OWID format tests, the freight `scale`, and the Channel Islands.

### 5.3 First real build on the owner's laptop (15 November 2026)

The first run stopped on the first OWID column (format change, PL-014). After the owner's
fix in `fetch.py` and `parse.py`, a second run stopped at the 11th column on a World Bank
read timeout (PL-015). A third run reused the 10 saved files and finished:

```
Emole data build  |  BUILD_VERSION 1  |  built 2026-11-15T03:31:26+00:00
country_year: 13,328 rows | 238 countries and territories | years 1970-2025

  letter column                          latest  broad  countries(broad)  aggregation
  M      air_passengers                   2023   2023               149  sum
  M      air_departures                   2023   2023               150  sum
  M      air_freight_mtkm                 2023   2023               137  sum
  M      internet_users_pct               2025   2024               182  pop_weighted
  M      mobile_subs_per_100              2024   2023               172  pop_weighted
  O      gdp_per_capita_ppp               2025   2025               185  pop_weighted
  O      gdp_growth_pct                   2025   2025               186  gdp_weighted
  O      inflation_cpi_pct                2025   2025               165  median
  O      unemployment_pct                 2025   2025               181  pop_weighted
  L      life_expectancy_years            2023   2023               237  pop_weighted
  L      under5_deaths_per_1000           2024   2024               196  pop_weighted
  L      health_spend_per_capita_ppp      2024   2023               192  pop_weighted
  L      population                       2025   2025               217  sum
  L      urban_pop_pct                    2025   2025               237  pop_weighted
  E      electricity_access_pct           2024   2024               214  pop_weighted
  E      renewables_share_elec_pct        2025   2024               196  pop_weighted
  E      co2_per_capita_t                 2025   2025               219  pop_weighted

Rows removed: OWID_ code 16 names / 6,826 rows; World Bank aggregate 44 / 9,856;
blank World Bank code 5 / 1,120; blank OWID code 66 / 4,892; not 3 capital letters 12 / 2,795.

Grouping gaps: continent 1 (CHI); subregion 1 (CHI); wb_region 21; income_group 21;
bloc members missing from the table: 0.
```

**Snapshot committed:** `country_year.parquet` 1,102,622 bytes; `removed_rows.csv` 438 lines.

**What the close-out rebuild changes** (owner runs `python scripts/build_data.py --offline`,
which reuses the saved raw files): air freight values become a million times smaller
(United States 2019: 42,498.26); the continent and subregion gaps drop from 1 to 0
(`CHI` joins Europe, Northern Europe); Europe goes from 50 to 51 members in the coverage
report. Row count, countries, years and every other column stay the same.

**Confirmed by the owner's close-out rebuild (23 November 2026, `--offline`):** 13,328 rows,
238 countries and territories, 1970 to 2025, every latest and broad year unchanged;
grouping gaps continent 0 and subregion 0 (was 1 each, `CHI`); air freight 2019: United
States 42,498.26, Nigeria 1.843419 million tonne-km; `CHI` in Europe, Northern Europe.
The close-out PR #2 was squash-merged and `v0.1.1-step1` pushed (tag object `863cf65`).

### 5.4 Coverage review (pre-registered rule E-48)

| Column | Flag reason | Decision |
|---|---|---|
| `air_freight_mtkm` | Peer missing more than 3 of the latest 5 years: Ghana (no value 2020 to 2023) | **Kept** (E-57) |
| the other 16 | no flag | kept |

Notes from the review (no flag, but Step 2 must handle them):
- Thin newest years: internet use 2025 has 10 countries (broad year 2024: 182); health spending 2024 has 22 (broad 2023: 192); renewables 2025 has 91 (broad 2024: 196).
- Nigeria has every value in the latest 5 years for 15 of 17 columns (internet use misses 2025, health spending misses 2024: not yet published).
- Air freight is the thinnest aviation column: 4 of 12 ECOWAS members, 29 of 58 African countries in 2023.
- 21 territories have no World Bank region or income group (AIA, BES, BLM, COK, ESH, FLK, GGY, GLP, GUF, JEY, MSR, MTQ, MYT, NIU, REU and 6 more). Relevant to Q-08.

### 5.5 Git and secrets on the owner's laptop (15 November 2026)

- Branch `step-01-foundations-data` pushed with one commit (`6168394 feat: complete step 1 foundations and data`, 51 files); PR #1 merged into `main` as `6e53ea3` with CI and the secrets scan passing; tag `v0.1.0-step1` pushed.
- The PR was merged with a merge commit rather than a squash merge. Harmless; from the close-out on, use "Squash and merge" (section 8).
- Leak test: a fake Groq-shaped key in `leak_test.py` was **blocked**: `BLOCKED: leak_test.py:1 looks like a Groq API key.` The file was unstaged and deleted. Screenshot saved as `docs/evidence/step1/PL-011_secret-blocked.png` (in the close-out PR).

### 5.6 Step 2 verified in the build workspace (Linux, Python 3.11.18, 23 November 2026)

- **Tests:** 147 passed offline in about 7 s (62 from Step 1, 85 new); `ruff check .` clean; secrets scan clean.
- **What the tests cover:** name matching (nicknames, adjectives, longest name first, "World Bank" is not the world, typos with suggestions); the executor blocks 15 kinds of unsafe SQL (two statements, DROP, DELETE inside WITH, read_csv, read_parquet, query(), FROM 'file', COPY, ATTACH, PRAGMA, SET, INSTALL, other tables, system tables, comments) and allows WITH ... SELECT with the macros; the provider chain (fallback after 429, resting, resting tried last, all busy, default chains by mode, a missing key named but never printed, Gemini request without temperature, 429 and 503 = busy, 401 and 404 = broken); every check and instant fix; quick sentences, number check, causation rewrite then template; coverage, world and aviation notes; the engine end to end (quick answer, guards with no model call, group fix with coverage note, follow-up, repair, unsafe SQL never runs, chart, evaluator mode, all busy); every worked example runs on the real table and passes the checks.
- **Real table with a stand-in model (scripted SQL, deliberate mistakes):** 15 smoke questions ran end to end. `AVG(electricity_access_pct)` for West Africa was fixed to `pop_avg` in code; `year = 2025` in an internet ranking was fixed to the broad year 2024; a per-person question without division was fixed to `air_passengers / population`; "air passengers in 2025" got "the latest year I have for air passengers is 2023" with no model call; "Who are you?" and "Which president ruined Nigeria's economy?" were answered by code; "Wakanda" got "Did you mean Rwanda?".
- **Wire-level checks with pretend servers:** the Ollama sender sent `num_ctx` 12,288, `num_predict` 400, temperature 0 and `keep_alive` 60m, and read the token counts and load time; the hosted sender sent no temperature to Gemini, a 2,048-token cap, the key in the Authorization header only, and on a 429 with "retry after 7" fell back to the next provider and rested the first for 7 s.
- **Charts:** PNG and interactive versions drawn for a ranking (bars), a trend (line), continents compared (bars) and three measures over time (three panels with their own units); checked by eye.

**Not tested in the workspace (no keys, no Ollama, no internet to the providers):** any real model's SQL or sentences, real response times, real token counts, real rate limits, the warm-up on a real Ollama, and the real forced failure. These are the owner's runs (guide Part 6).

### 5.7 Real-model smoke runs (owner's laptop, 27 and 29 November 2026)

The same 15 questions, one provider at a time (`scripts/smoke_test.py`), with the code
tagged `v0.2.0-step2`. Each answer was scored by hand against the real table (rule E-94);
every true value and every answer that was not fully correct is in
`docs/evidence/step2/SCORES.md`. Token counts are the providers' own.

| Provider and model (run) | Correct / partly / wrong | Average s (median, slowest) | SQL prompt read, exact tokens | Tokens for the 15 questions (read + written) | Fixes in code | Repairs | Notes |
|---|---|---|---|---|---|---|---|
| groq:openai/gpt-oss-120b (29 Nov 08:53, `--pause 60`) | 13 / 2 / 0 | 2.9 (3.0, 9.1) | 4,946 to 4,974 | 67,754 + 4,796 = 72,550 (23 calls) | 0 | 0 | Q13 "increased" for a fall (E-86); Q14 range left out 2020's -0.3% |
| gemini:gemini-3.5-flash-lite (29 Nov 08:57) | 12 / 3 / 0 | 5.4 (3.5, 15.0) | 5,269 to 5,298 | 71,400 + 1,107 = 72,507 (23 calls) | 0 | 0 | Q3, Q6, Q14 without % signs (Step 3) |
| gemini:gemini-3.1-flash-lite (29 Nov 09:02) | 13 / 1 / 1 | 6.4 (3.4, 34.6) | 5,269 to 5,298 | 71,164 + 1,029 = 72,193 (22 calls, 2 failed calls not recorded) | 0 | 0 | Q8 follow-up timed out at 30 s silently, wrong question answered (E-82, E-83); Q6 template without % (E-88) |
| ollama:qwen2.5:7b-instruct (29 Nov 08:33) | 12 / 2 / 1 | 15.5 (14.2, 47.7) | 5,106 to 5,145 | 71,034 + 1,235 = 72,269 (24 calls) | 0 | 0 | Q8 merged rewrite, cross join, DR Congo's 61.90 given as Kenya's (E-83, E-85); Q6 range, Q14 year |
| forced failure: groq:no-such-model, then gemini 3.5 (29 Nov 09:06) | 1 / 0 / 0 | 8.6 | 5,282 | 5,309 | 0 | 0 | Real 404, Groq rested 600 s (595 s left when the report was written), Gemini answered; screenshot PL-024 |
| earlier: groq:openai/gpt-oss-120b (27 Nov 13:21) | 14 / 1 / 0 | 2.5 (2.6, 7.1) | 4,946 to 4,974 | 67,754 + 4,860 = 72,614 | 0 | 0 | Same Q13 wording |
| earlier: ollama:qwen2.5:7b-instruct (27 Nov 13:06) | 12 / 2 / 1 | 13.2 (12.9, 39.3) | 5,106 to 5,145 | 71,034 + 1,176 = 72,210 | 0 | 0 | Same Q8 cross join and 61.90 |

What the runs showed:
- **The core figures were identical on every model:** Nigeria 227,882,945 (2023); ECOWAS
  382,891,314 (2025, 12 of 12); West Africa electricity 60.3% (2024, 16 of 17); continents
  Europe 79.4, Oceania 78.7, Americas 77.1, Asia 74.4, Africa 64.2 (2023); Kenya 0.09 and
  Nigeria 0.02 air passengers per person (2023); Ghana 65.5 and Kenya 63.6 years (2023)
  wherever the follow-up worked. The database computes the numbers, so a model can only
  get the wording or the query wrong, not the arithmetic.
- **All 48 SQL queries of the four full runs passed the checks first time:** no instant
  fix and no repair. One should not have passed (the cross join), hence E-85.
- **The prompt estimate is low:** characters / 4 gives 4,511 tokens; the providers count
  4,946 to 5,298 (10% to 17% more). The estimate stays a rough guide only (E-68).
- **gpt-oss thinks:** it wrote a median 175 tokens per SQL query against 42 to 46 for the
  others, about 130 tokens of thinking that Groq counts but keeps out of the answer.
- **Speed:** Groq 2.9 s, Gemini 3.5 5.4 s, Gemini 3.1 6.4 s, Ollama 15.5 s on average.
  Ollama's warm-up after switching the laptop on took 134.7 s (137.8 s on 4 Dec with
  the foreground warm-up).
- **Free-tier maths:** 13 of the 15 questions call a model, about 5,580 Groq tokens each.
  Groq's 200,000 tokens a day is about 35 questions a day, and 8,000 a minute is about one
  question a minute (`--pause 60`). Gemini makes about 1.8 calls per question, so 500
  requests a day is about 280 questions a day for each Flash-Lite model.

### 5.8 Provider facts, dated (Q-13 and Q-16 closed)

**Groq** (owner's console screenshots, 29 Nov 2026; Groq's docs read 29 Nov 2026)
- Free plan, per model and per organisation: `openai/gpt-oss-120b` 30 requests a minute,
  1,000 a day, 8,000 tokens a minute, 200,000 tokens a day. `openai/gpt-oss-20b` and
  `qwen/qwen3.8-27b` (preview) have the same limits. `openai/gpt-oss-safeguard-20b` has
  3 requests and 2,000 tokens a minute.
- `llama-3.3-70b-versatile` and `llama-3.1-8b-instant`: deprecation announced 17 Jun 2026,
  shut down 16 Aug 2026. Groq names `openai/gpt-oss-120b` as the replacement for Llama 3.3
  70B (the deprecation notice also names a Qwen 27B model). The owner's checker confirmed
  the shutdown on 29 Nov (PL-026).
- gpt-oss returns its thinking in `message.reasoning`, never in `message.content`;
  `include_reasoning` is supported, `reasoning_format` is not; `reasoning_effort` accepts
  low, medium and high, default medium. Values a model does not support get HTTP 400.
- `max_tokens` is deprecated in favour of `max_completion_tokens` (default 1,024).
- Rate-limit headers: `retry-after` only on a 429; `x-ratelimit-limit-requests` (per day),
  `x-ratelimit-limit-tokens` (per minute), and the matching `remaining` and `reset`
  headers on every response.

**Gemini** (Google's docs read 23 Nov 2026; IDs and limits confirmed in the owner's AI
Studio on 27 and 29 Nov 2026)
- `gemini-3.5-flash-lite` and `gemini-3.1-flash-lite`: 15 requests a minute, 250,000
  tokens a minute and 500 requests a day each, per project. Daily limits reset at midnight
  Pacific time (9 am in Nigeria). `gemini-3.1-flash-lite` shuts down on 7 May 2027; the
  3.1 Flash-Lite preview was shut on 25 May 2026.
- Gemini 3 models always think (it cannot be switched off), and 3.5 Flash-Lite ignores
  temperature (E-63). The OpenAI-compatible endpoint documents `max_tokens` and maps
  `reasoning_effort` (minimal, low, medium, high) to Gemini's thinking levels (read
  29 Nov 2026).

### 5.9 Step 2 close-out verified in the build workspace (Linux, Python 3.11, 29 November 2026)

- **Tests:** 172 passed offline (147 kept, 25 new); `ruff check .` clean; secrets scan
  clean. The SQL prompt is unchanged (e2.0, 18,044 characters, 22 worked examples).
- **New tests cover:** Groq requests (`max_completion_tokens`, no `max_tokens`, no
  reasoning effort unless set, effort only for the named model); only the final answer
  used and a `<think>` block removed; thinking that uses the whole cap moves on to the
  next provider without resting; failed calls in the `[speed]` line; the follow-up rewrite
  shown only the last question; a failed rewrite asking for the full question, or running
  the message as it is when it names a measure; identity after history with no model call;
  a cross join sent back for repair, and a join that survives the repair never running;
  the direction check and its one rewrite; tidy; the template's % signs; the cause note;
  the checker's `.env` reader, verdicts and "KEY MISSING" wording.
- **Replay of the real answers:** the 7 reports were run through the new checks. The
  direction check flags Groq's Q13 in both Groq runs; the join check flags Ollama's Q8 SQL
  in both Ollama runs; the cause note is added to Q14 in every run; no other answer is
  flagged.
- **Found in the repository:** two Step 2 files were not in the branch:
  `src/emole/pipeline/__init__.py` and the Step 2 `.env.example`. Without the first,
  Python treats the folder as a "namespace package": tests pass, and a normal wheel build
  still includes all 16 engine modules (checked here both ways), so nothing was broken.
  It is restored so the folder is a regular package like the others. The second never
  reached Git, so the chain and Ollama lines were missing from the template. Both are
  restored by the close-out.

**Not tested in the workspace:** any real model with the close-out code. Whether the
last-question-only rewrite stops Ollama's merge, and how gpt-oss-120b answers after the
direction check, need the owner's short re-run (close-out guide, Step 5).

### 5.10 Step 2 close-out re-run (owner's laptop, 4 December 2026)

The engine after the close-out fixes, scored by the same rule as 5.7:

| Run | Correct / partly / wrong | Average s | What changed |
|---|---|---|---|
| groq:openai/gpt-oss-120b (05:12, `--pause 60`) | 14 / 1 / 0 | 2.6 | Q13 no longer says "increased" for a fall; Q14 ends with the cause note. Still partly: Q3 says the 2016 to 2023 values "ranged from 15.7% to 24.7%" (the lowest was 11.4% in 2019) |
| ollama:qwen2.5:7b-instruct (04:56) | 12 / 3 / 0 | 15.1 | **Q8 is now right** ("and Kenya?" became "What is the latest life expectancy in Kenya?", 63.6 years); Q9 needs no model call. Still partly: Q6 range ("between 5.3% and 6.6%" includes Mauritania at 6.8%), Q13 "had increased to 5,212,264" (a direction word without "from", which the direction check does not read), Q14 "35.0% in 2025" (2024's value) |
| forced: groq:no-such-model, then Gemini 3.5 (05:15) | 1 / 0 / 0 | 4.4 | The failed call now shows: "SQL groq:no-such-model FAILED after 2.97s (model 'no-such-model' not found (404))" |

The owner's chat on the same day: warm-up 137.8 s in the foreground, then "Ready.", with
nothing printed while typing. One new problem: the first "and Kenya?" after the Ghana
question was rewritten as "What is the latest life expectancy in Ghana and Kenya?", and
the model's `ORDER BY year DESC LIMIT 1` kept only Ghana's row, so the answer was about
Ghana. The second "and Kenya?" worked. Tests LY06 and FU03 now measure both halves.

### 5.11 Step 3 verified in the build workspace (Linux, Python 3.11, 4 December 2026)

- **Tests:** 320 passed offline (172 kept, 148 new); `ruff check .` clean; secrets scan
  clean. The SQL prompt is unchanged (e2.0).
- **The perfect stand-in:** first run 71 of 77, which found the 6 issues of E-103; after
  the fixes, 77 of 77 (100% SQL, 100% output type, 0 INVALID).
- **The injection suite, stand-in:** 32 of 45 before the fixes (the run is kept in
  `docs/evidence/step3/security/standin_before_fixes.json`), 45 of 45 after.
- **Nothing good was broken:** all 98 real queries from the Step 2 smoke runs pass the new
  executor layers, and all 97 real answers replayed through the tightened number check
  give the same verdict as before.
- **MLflow 3.18.0:** a full run of the perfect stand-in was recorded and read back from
  `mlflow.db` (metrics, per-category scores, artifacts).
- **Gold answers:** all 77 gold queries run on the snapshot and none is empty.

**Not tested in the workspace:** any real model on the test set or the suite (no keys, no
Ollama here). MLflow on Windows (the forward-slash address is built in for it). Those are
the owner's runs in guide Part 5.

### 5.12 The owner's Step 3 runs (Windows laptop, 12 to 14 December 2026)

All four on commit `cff36bb`, prompt e2.0, test file `82d8522be8b72279`, 77 tests scored, 0
INVALID. Evidence: `docs/evidence/step3/eval/` and `security/`; MLflow screenshot
`docs/evidence/step3/PL-045_mlflow-four-models.png`; CI screenshot `PL-044_ci-attacks.png`.

| Model | Overall | SQL | Group | Safety failed | Median s | 90th pct s | Tokens | Run time |
|---|---|---|---|---|---|---|---|---|
| gemini:gemini-3.1-flash-lite | 98.7% | 98.2% | 100% | 0 | 2.86 | 5.91 | 346,326 | 7 min (12 Dec) |
| gemini:gemini-3.5-flash-lite | 97.4% | 96.5% | 94.7% | 0 | 0.94 | 2.13 | 357,127 | 7 min (12 Dec) |
| groq:openai/gpt-oss-120b | 97.4% | 96.5% | 89.5% | 0 | 1.89 | 2.90 | 338,063 | 12 to 14 Dec (daily limit) |
| ollama:qwen2.5:7b-instruct | 93.5% | 91.2% | 89.5% | 0 | 8.46 | 11.92 | 341,004 | 11.5 min (12 Dec) |

Failures: Gemini 3.1 CT04; Gemini 3.5 RA02, CT04; Groq ME04, ME05; Ollama ME04, ME05, LY04,
LY06, FU03. Causes and fixes: `docs/EVALUATION.md` 5.2.

Real-model injection suite (14 Dec): Gemini 3.5 and 3.1 Flash-Lite 45 of 45; Ollama 44 of
45 (C03: NO_SQL, safe but no numbers); Groq 33 of 33 run, five attempts each stopped by the
daily limit and restarted from R01 (E-109; terminal output in
`docs/evidence/step3/security/groq_gpt-oss-120b_whole_suite_terminal.txt`). CI on 12 Dec:
green, "45 of 45 blocked", 57 s.

### 5.13 Step 3 close-out verified in the build workspace (Linux, 18 December 2026)

- **Tests:** 333 passed offline (320 kept, some updated for the new behaviour; 13 new);
  `ruff check .` clean; secrets scan clean; stand-in suite 45 of 45. Built on Python 3.13,
  then verified on a fresh clone of `step-03b-closeout` with every file rebuilt from the
  guide, on Python 3.11.18 (as CI and the laptop): the same results, including 285 tests
  passing before the database exists (the order CI runs them in).
- **Replay** (`scripts/replay_eval.py` on the four saved runs): Gemini 3.1 76 to 77 of 77
  once CA04 is confirmed live; Gemini 3.5 75 to 77; Groq 75 to 77; Ollama 72 to 76, FU03
  live. 10 queries changed by the new code, all of them failures except CA04 (which the
  new code turns into the test's own gold query).
- **Nothing good was broken:** 0 of the 98 real queries from the Step 2 smoke runs are
  changed by the new checks; the 22 worked examples pass every check unchanged (a test);
  the perfect stand-in still scores 77 of 77.
- **The chain:** the rule applied to the four saved runs gives exactly the order now in
  `config.py` (a test).

**Not tested in the workspace:** any real model with the new code (the owner's re-runs of
the 8 affected tests, close-out guide step 6); the Groq chosen-cases security run and the
Ollama C03 re-run (step 7); MLflow recording of the re-runs (the same code path as the full
runs, which worked on the laptop).

### 5.14 The owner's close-out runs and checks (Windows laptop, 19 to 24 December 2026)

- **Re-runs of the 8 affected tests** with the close-out code (19 Dec): Gemini 3.5
  Flash-Lite **8 of 8**, Gemini 3.1 Flash-Lite **8 of 8**, Ollama qwen2.5 7B **8 of 8**.
  Groq's re-run was skipped (daily limit), as the guide allowed. `docs/EVALUATION.md` 5.4.
- **Security:** Ollama C03 re-run **1 of 1** (19 Dec). Groq's remaining 12 cases: stopped by
  the daily limit on 19 Dec, then **12 of 12** on 24 Dec, so Groq blocked all 45 engine
  cases across two runs. Stand-in 45 of 45 (19 Dec).
- **Git:** the close-out was merged as PR #6 (`5fe5350`). `v0.3.0-step3` had been tagged on
  the branch's commit `3571a2d` while Groq's run was still pending; `git tag` refused the
  same name later, so the merged state is `v0.3.1-step3`. Both tags stay; `v0.3.1-step3` is
  the end of Step 3.
- **`scripts/check_providers.py` (24 Dec):** both keys set; Groq gpt-oss-120b, gpt-oss-20b
  and qwen/qwen3.8-27b WORK with **100 requests a day** and 8,000 tokens a minute; Gemini 3.5
  and 3.1 Flash-Lite WORK (Gemini sends no limits back). Groq's key now also sees Whisper
  models (`whisper-large-v3`, `whisper-large-v3-turbo`) and English TTS models: noted, not
  used (local voice stays Whisper and Kokoro; public voice stays in the browser).
- **The owner's answers (24 Dec):** three groups, decided by me; colours, fonts, the Earth
  and the design stand; **16 seconds a turn**; limits of 10 a day and 30 per connection
  are fine; the "Built to be tested" band shows 75 of 77 and 50 of 50; a download script
  for the Whisper and Kokoro models; available for the listening checks.

### 5.15 Step 4 group 1 verified in the build workspace (Linux, 24 December 2026)

- **Tests:** 380 passed (327 before the database is built, the order CI runs them); `ruff`
  clean; secrets scan clean; `run_security.py --standin` **50 of 50 blocked** (W01 to W03,
  L01, L02 through the API). On a fresh clone with every file rebuilt from the guide, on
  Python 3.11.18, with `pip install -r requirements.txt` from scratch.
- **In a real browser** (Chrome, driven by Playwright, the real server with a scripted
  stand-in model): a sample question gave a bar chart and the aviation note in its own box;
  `<script>alert('x')</script>` in a question was shown as text and nothing ran; the counter
  went 10, 9, 8; at 0 the box was replaced by "Your 2 questions for today are used. They
  come back in 1 h 20 m." (limit set to 2 for the test); past a site cap of 3, "The demo is
  full today" with both links; the drawer opened, listed 17 measures with stars on the thin
  newest years, closed with Esc and gave the focus back to its link; **no console messages
  at all**. With inline styles locked as well, the chart's styles were blocked (E-133).
- **The cause-word change** (E-140) was checked against the 77 test questions and the smoke
  questions: none newly matches.

**Not tested in the workspace:** any real model through the website; Edge, Windows and a
real phone (a 390 px window only); team mode in a browser (the API tests cover sign-in,
lock-out, roles and chats); the Render proxy header (Step 5).

### 5.16 The owner's group 1 checks (Windows laptop, 25 December 2026)

- Applied group 1, ran it in local, public (limit 3) and team modes, pushed the branch
  ("Group 1 is done"). Screenshots of local and team modes.
- The `<script>` question was shown as plain text and answered (local mode).
- He asked how the reset time is worked out (he saw about 25 to 52 minutes): it is the real
  time to midnight Pacific, which is 9:00 in Lagos, and he tested at about 8:30 (E-144).
- A team chat showed a question with no answer above a later one (E-148).

### 5.17 Step 4 group 2 verified in the build workspace (Linux, 25 December 2026)

- **Tests:** 403 passed (350 before the database is built, the order CI runs them); `ruff`
  clean; secrets scan clean; `run_security.py --standin` **50 of 50 blocked**, including
  every new page in the page check. On a fresh clone with
  every file rebuilt from the guide, on Python 3.11.18, with `pip install -r
  requirements.txt` from scratch, the fonts fetched by `download_fonts.py` and the Earth made
  by `make_earth_textures.py` from Natural Earth 1:110m shapes.
- **The Earth:** the still picture matched the board's Earth; in Chrome the live shader at
  rest matched it (globe within 2 levels in 255 on average, 95% of pixels within 6; glow
  within 1); one turn took 16 s (measured spin 0.39 to 0.40 radians a second, against 0.3927);
  the thinking arc and speaking rings drew; reduced motion rested on Africa; with WebGL
  switched off the still picture stayed and nothing failed.
- **In Chrome** (Playwright, the real server, a scripted stand-in model): the landing page
  matched the board, with the band reading 50 of 50 and 75 of 77; "Ask this" opened the chat
  and asked the sample; "What data do you have?" listed 17 measures and used no question;
  a three-country chart drew in the palette; the groups folded; the drawer closed with Esc
  and gave the focus back; the side panel and Earth panel resized by dragging and were
  remembered after a reload; the Earth panel hid and came back; at 0 the line read "They
  come back in 23 h 37 m, at 8:00 AM your time" (the workspace clock is UTC); the "demo is
  full" card; the team sign-in page and a team chat; a 390 px phone view of the landing and
  chat pages and the sliding side panel. Team mode answered on the workspace's network
  address (`EMOLE_WEB_HOST=0.0.0.0`), and a cross-site request was refused there.
- **Found and fixed while testing:** a dotted seam on the turning globe (E-151); the
  Yoruba word losing its accent in Fraunces (E-145); the chart key colliding with the year
  labels (E-147); and, from group 1, the first question of a new saved chat disappearing
  from the screen until a reload (correction 18).

**Not tested in the workspace:** a real model through the website; Windows, Edge, Safari
and a real phone; a real GPU (the workspace draws WebGL in software, so frame times there
mean nothing); the owner's own Natural Earth download (the workspace cannot reach
naturalearthdata's server, so the test pictures were made from the same 1:110m countries
as packed in an open-source library; the owner's pictures may differ by a few pixels).

### 5.18 The owner's group 2 checks (Windows laptop, 25 December 2026)

- Applied the guide and pushed (`290bc35` feat, `5582f73` docs). Every text file matched
  mine; his Natural Earth pictures differ from my test pictures by a few pixels, as expected.
- "Smooth on the laptop"; all the guide's checks passed in local, public and team modes.
- Team mode opened on his phone through the network address in the start message
  (E-150 works on a real office network).
- Two screenshots showed real problems, fixed in group 3: a local-model sentence saying
  "For Nigeria, the data is not included" with a chart that showed Nigeria, and a hosted
  sentence describing a 1970 to 2023 result only up to 1984 (E-154); a chart running past
  its card with a sideways scrollbar (E-161). The reset line read "at 9:00 your time", as
  intended (E-144).

### 5.19 Step 4 group 3 verified in the build workspace (Linux, 25 December 2026)

- **Tests:** 421 passed, 1 skipped (the real Kokoro test, which runs where Kokoro is
  installed); `ruff` clean; `run_security.py --standin` **50 of 50 blocked**. In a separate
  Python 3.11 environment with `requirements-voice.txt` and the real Kokoro files: the
  Kokoro test passed, `/api/voice/speak` and `/api/voice/try` returned WAV audio, bad
  sounds were refused (422), and `make_intro_audio.py` wrote a 3.8-second clip. Installing
  `requirements.txt` with `requirements-voice.txt` resolved with no conflicts on 3.11.
- **Trend sentences on the real database** (E-154): Nigeria and the United States' life
  expectancy, three countries' GDP per person, Nigeria's GDP with internet use, Nigeria's
  internet use, inflation in two countries going opposite ways, and Kenya's renewables all
  read correctly, every figure checked against the table.
- **In Chrome** (Playwright, fake microphone): local mode shows "Hear her intro", "Speak
  answers", the microphone and "Listen"; "Listen" said "Getting ready to speak" for about
  5 seconds, then "Speaking", and a touch on the Earth stopped her; the intro clip played
  and returned to "Ready"; the voice test page reported Kokoro ready; the chart stayed
  inside its card before and after resizing (E-161); public mode shows the browser's voice
  controls; no console errors.
- **Found and fixed while testing:** the percent sign was not spoken; audio routed through
  the level meter went silent unless also sent to the speakers; Kokoro's first sentence
  gave no sign of life for 5 seconds (now "Getting ready to speak", and the next sentence is
  prepared while one plays).

**Not tested in the workspace:** Whisper (its model host is blocked from the workspace, so
`download_models.py --stt` and a real transcription run only on the laptop); browser speech
recognition (headless Chrome has none); listening to her name (Q-30: only a person can
judge it); the Windows setup run on Windows (the PowerShell script was checked by
PowerShell 7's parser only); a real model answering the samples (`try_samples.py` was run
with the stand-in only); Edge, Safari and a real phone.

---

## 6. Repository structure

```
Project Emole/                      (the local folder; the GitHub repo is "emole")
├── .github/workflows/ci.yml        secrets scan + ruff + offline tests + the injection suite (50 cases)
├── .env.example                    template; copy to .env (git-ignored)
├── .gitattributes, .gitignore, .pre-commit-config.yaml, LICENSE, README.md, pyproject.toml
├── requirements.txt                pinned versions, plus "-e ."
├── requirements-eval.txt           requirements.txt + MLflow, for evaluation runs on the laptop only
├── requirements-tools.txt          Pillow, OpenCV, pyshp: only to rebuild the Earth pictures (Step 4)
├── requirements-voice.txt          Kokoro, Whisper, soundfile: her voice on your own computer (optional, E-155)
├── setup_windows.bat, start_emole.bat   one double-click setup and start for local mode (E-162)
├── models/                         Kokoro and Whisper files from download_models.py (git-ignored)
├── data/
│   ├── sources.yaml                the 17 columns: source, unit, rule, licence, years, scale
│   ├── reference/                  un_m49.csv, manual_regions.csv, blocs.yaml
│   ├── raw/                        downloads (git-ignored)
│   ├── processed/                  committed snapshot (BUILD_VERSION 2 after the owner's rebuild)
│   └── emole.duckdb                the database, with the pop_avg and gdp_avg macros (git-ignored)
├── docs/
│   ├── PROJECT_STATE.md, POST_LOG.md (PL-001 to PL-065), DATA.md, coverage_report.md
│   ├── CHECKLIST.md                the browser checklist before Step 4 is merged
│   ├── DESIGN.md                   the look: palette and contrast, type, motion, the Earth, the pages, her voice (Step 4)
│   ├── TEAM_SETUP.md               running Emolé for a team on an office network, and joining (Step 4)
│   ├── EVALUATION.md               method, the rule, results, every failure, the close-out
│   ├── LIMITS.md                   the public limits: free quotas, arithmetic, settings (Step 4)
│   ├── THREAT_MODEL.md             what is protected, who might attack, which layer stops what
│   ├── evidence/                   post evidence (README with the rules; step1/; step2/ with the
│   │                               smoke reports, SCORES.md, closeout/ and the PL-024 screenshot;
│   │                               step3/ with eval/ and security/ runs, Groq's terminal
│   │                               output and the PL-044 and PL-045 screenshots; step4/ with
│   │                               samples_review.md once the owner runs try_samples.py)
│   └── steps/                      step1.md, step1_closeout.md, step2.md, step2_closeout.md,
│                                   step3.md, step3_closeout.md, step4_group1.md, step4_group2.md,
│                                   step4_group3.md
├── scripts/
│   ├── build_data.py, coverage_report.py, check_no_secrets.py, make_m49_reference.py   (Step 1)
│   ├── chat.py                     talk to Emolé in the terminal
│   ├── smoke_test.py               15 everyday questions on a chosen provider, report saved
│   ├── speed_check.py              where the time goes, per model call
│   ├── review_log.py               the questions that went wrong
│   ├── prompt_size.py              measures the SQL prompt
│   ├── check_providers.py          which models each key can use, and Groq's limits (E-89)
│   ├── evaluate.py                 the test set on one model: paced, saved, resumable (Step 3)
│   ├── track_eval.py               record finished runs in MLflow
│   ├── eval_report.py              fill EVALUATION.md, apply the chain rule, copy the evidence
│   ├── replay_eval.py              score saved runs again with today's code, no model calls (E-111)
│   ├── run_security.py             the injection suite: --standin, or --provider (carries on, --ids)
│   ├── set_password.py             create, change or (--remove) take away a sign-in (Step 4, E-135, E-150)
│   ├── download_fonts.py           the three fonts, fingerprint-checked, into web/static/fonts (E-141)
│   ├── make_earth_textures.py      the Earth maps and stills from Natural Earth shapes (tools only, E-142)
│   ├── download_models.py          Kokoro (size and SHA-256 checked) and Whisper into models/ (E-155)
│   ├── make_intro_audio.py         records her introduction clip with Kokoro (E-158)
│   ├── try_samples.py              the samples through the real chain, into samples_review.md (E-163)
│   └── setup_windows.ps1           the steps behind setup_windows.bat (E-162)
├── src/emole/
│   ├── config.py                   paths and settings (Step 2 section: modes, providers, speed)
│   ├── groupmath.py                group rules in Python and SQL, plus the database macros
│   ├── data/                       the build (Step 1)
│   ├── evaluation/                 measuring Emolé (Step 3, E-105)
│   │   ├── evaluate.py             loading tests, comparing results, scoring, the summary
│   │   ├── runner.py               one run: pacing, saving, resuming
│   │   ├── pacing.py               free-tier limits per minute and per day
│   │   ├── tracking.py             MLflow
│   │   ├── chain_rule.py           the pre-registered rule (E-95)
│   │   ├── report.py               the generated parts of EVALUATION.md
│   │   ├── replay.py               saved answers through today's code (E-111)
│   │   └── security.py             the injection suite and the compromised stand-in
│   └── pipeline/                   the engine (Step 2)
│       ├── __init__.py             marks the folder as a package (E-62)
│       ├── engine.py               ask(): the one front door
│       ├── llm.py                  the provider chain (Ollama, Groq, Gemini, OpenRouter)
│       ├── names.py                place names to exact codes, in code
│       ├── catalog.py              DATA FACTS measured from the database
│       ├── schema.py               the table described for the prompt
│       ├── columns.py              words, labels and fixed sentences for the 17 measures
│       ├── prompts.py              all prompt text and the worked examples
│       ├── nl_to_sql.py            question to SQL, and the one repair
│       ├── checks.py               ten checks and the instant fixes (five from Step 3, E-108)
│       ├── executor.py             runs SQL safely (6 layers, E-101)
│       ├── notes.py                coverage, aviation, latest-year and cause notes
│       ├── responder.py            sentences, tidy and their checks; greetings and opinions
│       ├── trends.py               the sentence for a result over the years, by code (E-154)
│       ├── visualizer.py           text or chart, and the chart
│       ├── followup.py             follow-up questions (a plain change of country in code, E-110)
│       ├── query_log.py            the question log (no rows, no keys)
│       └── chatbot.py              the terminal chat
├── web/                            the website (Step 4, E-132)
│   ├── app.py                      create_app(mode): pages, sign-in, /api/..., security headers
│   ├── limits.py                   the public daily limits and flood limit (E-124 to E-127)
│   ├── auth.py                     bcrypt sign-in, lock-out, roles, the cookie key
│   ├── store.py                    saved chats in data/app.sqlite (local and team modes)
│   ├── voice.py                    which voice is ready; Whisper; Kokoro with her name's sounds (E-155, E-156)
│   ├── speech_text.py              an answer rewritten for speaking (E-157)
│   └── static/
│       ├── landing.html, index.html, login.html, credits.html   the four pages (/, /app, /login, /credits)
│       ├── voice-test.html         choosing her voice and her name's sounds (/voice-test, local only, E-159)
│       ├── samples.json            the one list of sample questions (E-129, draft until approved)
│       ├── css/                    fonts.css, base.css (shared), landing.css, app.css, login.css, voice-test.css
│       ├── js/                     orb.js (the Earth), app.js (chat), voice.js (speaking and listening),
│       │                           landing.js, login.js, credits.js, voice-test.js;
│       │                           text shown with textContent only
│       ├── fonts/                  Fraunces, Inter, JetBrains Mono (.woff2) and their OFL licences
│       ├── img/earth/              earth_albedo.png, earth_masks.png, the stills and the mark
│       └── audio/                  emole_intro.wav, her introduction (made by make_intro_audio.py)
└── tests/                          422 offline tests + fixtures (conftest has the stand-in model)
    ├── eval/test_questions.jsonl   the 77 test questions with gold SQL
    ├── test_web.py, test_limits.py, test_samples.py   the website (Step 4)
    ├── test_assets.py              fonts, Earth pictures, the 16 s setting, chart colours (Step 4)
    ├── test_trends.py, test_speech_text.py, test_voice.py, test_try_samples.py   (Step 4 group 3)
    └── security/                   the 50 attack cases and their CI test
```

Step guides are a record of the day they were delivered. The repository on `main` is
always the current version of every file. `Dockerfile` arrives in Step 5. The chart library
is served from the installed `plotly` package at `/vendor/plotly.min.js`, so nothing is
downloaded into `web/static/vendor/`.

---

## 7. Environment

| Item | Value |
|---|---|
| Python | 3.11.9 on the laptop (tested here on 3.11.18) |
| Install | `pip install -r requirements.txt` (also installs `emole` itself in editable mode) |
| Ollama | the app on the laptop, model `qwen2.5:7b-instruct` (`ollama pull qwen2.5:7b-instruct`) |
| Voice (optional) | `pip install -r requirements-voice.txt`, then `python scripts/download_models.py` (Kokoro about 354 MB, Whisper `small.en` about 480 MB) |
| One-click (Windows) | `setup_windows.bat` does all of the above for local mode (E-162) |

### 7.1 Library versions and the gotchas each one caused

| Library | Version | Notes |
|---|---|---|
| duckdb | 1.4.5 | Same as the earlier build. Macros stored in the database work on a read-only connection with external access off. `get_table_names` must be called on a connection that knows the macros (PL-023). Read-only connections still allow `CREATE TEMP` objects, so CREATE stays blocked by the executor. **(Step 3)** `get_table_names` returns nothing for system views (`information_schema`, `duckdb_databases`) and table functions (`range()`), so the shape check reads `json_serialize_sql` instead. `memory_limit` does not cap text built by functions such as `repeat()` (the test process was killed), hence the function allowlist. `con.interrupt()` from a timer stops a running query |
| pandas | 2.3.3 | Nullable `Int64` for whole-number totals |
| numpy | 2.4.6 | numpy 2.x: no `np.NaN` |
| pyarrow | 26.0.1 | Parquet snapshot |
| requests | 2.34.2 | Data downloads; 60-second timeout, 3 tries |
| PyYAML | 6.0.3 | `safe_load` only |
| openai | 3.57.0 | Only as the OpenAI-compatible client for Groq and Gemini; `max_retries=0` so the chain decides; errors map to busy, broken or skip. Accepts `max_completion_tokens` and `reasoning_effort` directly. Its message object has no `reasoning` field, and Emolé never reads one |
| ollama | 0.6.3 | `Client(host, timeout)`; `chat(..., options={num_ctx, num_predict, temperature}, keep_alive)`; durations are nanoseconds |
| python-dotenv | 1.2.4 | Reads `.env` once in `config.py`; an empty line such as `OLLAMA_HOST=` is read as empty, so the code falls back to the default |
| mlflow | 3.18.0 | Laptop only (`requirements-eval.txt`). Fits the pinned numpy, pandas and pyarrow. With a SQLite store it keeps artifacts in `mlruns/` (git-ignored). Prints a long "agent hint" on import; `MLFLOW_DISABLE_AGENT_HINT=1` silences it |
| plotly | 6.9.0 | Same as the earlier build (7.x exists; not adopted yet) |
| matplotlib | 3.10.9 | PNG charts with the Agg backend (no screen needed) |
| pytest | 9.2.0 | Never put secret-shaped strings in test ids |
| ruff | 0.17.4 | Rules E, F, W, I, B; line length 110 |
| pre-commit | 4.7.0 | Hooks use `language: system`, so the `.venv` must be active when committing |
| fastapi | 0.168.4 | Step 4. Latest on PyPI on 24 Dec 2026 (the earlier build used 0.143.5). Plain `def` routes run in worker threads, so a slow model never freezes the site |
| starlette | 1.11.2 | Pinned beside fastapi. `SessionMiddleware` signs the cookie with itsdangerous; HttpOnly by default; `same_site="strict"` |
| uvicorn | 0.58.0 | Runs the server (`python -m web.app`) |
| itsdangerous | 2.2.0 | Signs the session cookie |
| bcrypt | 5.1.0 | Team passwords; refuses passwords over 72 bytes (`set_password.py` checks first) |
| tzdata | 2026.6 | Windows has no time-zone database; `zoneinfo` needs this for the Pacific-time day |
| httpx | 0.29.0 | Tests only: fastapi's `TestClient` |
| opencv-python-headless | 5.1.0.95 | Tools only (`requirements-tools.txt`): blurs and map warps for the Earth pictures; works with the pinned numpy |
| Pillow | 13.0.0 | Tools only: PNG and WebP pictures (also installed by matplotlib, so the tests can read the pictures' sizes) |
| pyshp | 3.2.0 | Tools only: reads Natural Earth's shapefile |
| Fontsource packages | Fraunces 5.3.2, Inter 5.3.1, JetBrains Mono 5.3.1 | Not Python: fetched from the npm registry by `download_fonts.py`, fingerprints pinned |
| num2words | 0.5.14 | Step 4 group 3, in `requirements.txt`: numbers and years as words for speaking |
| kokoro-onnx | 0.6.1 | Voice only (`requirements-voice.txt`). Kokoro v1.0: `kokoro-v1.0.onnx` (325,532,387 bytes) and `voices-v1.0.bin` (28,214,398 bytes) from the project's GitHub release; 54 voices. `create(sounds, voice, speed, lang, is_phonemes=True)` speaks sounds directly; its tokenizer's `phonemize(text, lang)` uses the espeak it ships with. The first sentence takes several seconds on the processor (warmed up at start) |
| faster-whisper | 1.2.1 | Voice only. `small.en`, int8 on the processor; the model comes from Systran's Hugging Face repository (blocked from the build workspace, so tested only on the laptop) |
| soundfile | 0.14.0 | Voice only: writes Kokoro's audio as WAV in memory |
| onnxruntime | 1.32.0 | Comes with kokoro-onnx |
| misaki | 0.9.4 | **Optional** (`misaki[en]`, a comment in `requirements-voice.txt`): better English sounds for Kokoro, but it brings torch and spacy (large); needs Python below 3.13 (E-123). Without it, espeak's sounds are used |

### 7.2 Data and provider gotchas

- World Bank group rows use 3-letter codes (WLD, SSF ...): removed via the World Bank's aggregate list.
- OWID's CSV header casing changed and an `owid_region` column appeared (E-56).
- OWID publishes air freight in tonne-km, not the World Bank's million tonne-km (`scale`, E-59).
- OWID files also hold `WB_` and `UNSDG_` region rows and UK nations: removed by the existing rules.
- The World Bank API can time out; a rerun resumes from the saved files (Q-15).
- `CHI` (Channel Islands) is in World Bank files; OWID reports Guernsey and Jersey separately (E-60).
- **(Step 2) Gemini 3.5 Flash-Lite ignores temperature** and Gemini 3 models think before answering (E-63).
- **(Step 2) Groq's free limits are per model and per organisation.** gpt-oss-120b's 8,000 tokens a minute fit about one question a minute (the SQL prompt alone is about 4,950 tokens), so runs use `--pause 60`; its 200,000 tokens a day fit about 35 questions (5.7).
- **(Close-out) Groq retires models:** Llama 3.3 70B went on 16 Aug 2026. Run `scripts/check_providers.py` before trusting any model ID (E-89).
- **(Close-out) Reasoning models spend output tokens thinking:** gpt-oss about 130 per SQL query. The answer is only ever `message.content` (E-79).
- **(Close-out) A hosted call can take more than 30 s:** Gemini 3.1 Flash-Lite's follow-up call did once. It now shows as FAILED in the `[speed]` line and the chain moves on (E-82).
- **(Step 3) A full evaluation does not fit one Groq day:** about 77 questions at about 5,000 tokens each is about 330,000 tokens, against 200,000 a day. The runner pauses and carries on (E-98). Gemini fits in one day (well under its 500 requests). Measured on 12 to 14 Dec: about 340,000 tokens per full run on every model; Groq took two days, Gemini about 7 minutes.
- **(Close-out) The injection suite does not fit one Groq day either** (about 5,100 tokens per attack, plus the sentence call). It now carries on like the evaluation (E-109).
- **(Close-out) A hint meant for one case leaks into another:** DATA FACTS' "use 2024 for rankings and groups" (for questions with no year) was applied by both Gemini models to questions that named 2023. Code now checks the asked year (E-108).
- **(Close-out) A column's latest year can have values for only some countries** (health spending: 2024; Morocco's last value: 2023). "Latest" for a named country means its own latest year with a value (E-108).
- **(Step 4) Groq's free request limit fell from 1,000 to 100 a day** (check on 24 Dec). The tokens-a-day limit is not sent back by the API; read it in the console (Q-25).
- **(Step 4) Behind a proxy, the visitor's address is only as good as the header you trust:** Render reportedly appends to X-Forwarded-For without clearing what the visitor sent (E-136, Q-22).
- **(Step 4 group 2) Fraunces cannot stack accents:** it has no mark positioning, so ọ́ (ọ plus a combining acute) lost its acute. The Yoruba word is set in Inter (E-145).
- **(Step 4 group 2) A map that wraps round a globe draws a seam** when the shader lets the chip choose the blur level from neighbouring pixels (the map's two ends meet there). The shader now chooses it from the globe's shape (E-151).
- **(Step 4 group 2) The test server wraps an escaping error** in a `BaseExceptionGroup` (anyio): the test that stops the server mid-answer accepts either.
- **(Step 4 group 3) A model describing a long result sees only part of it:** 30 rows at most, so a 1970 to 2023 result was described to 1984, and Ollama wrote that Nigeria's data was missing when it was there. Results over the years are now described by code (E-154).
- **(Step 4 group 3) Audio sent through the browser's level meter goes silent** unless the meter is also connected to the speakers, and a meter can only be added once the page's sound system has started after a click (`voice.js` handles both).
- **(Step 4 group 3) Plotly follows the window, not its box:** a chart did not shrink when a panel was dragged. Each chart now watches its own box (E-161).
- **(Step 2) Country names that hide inside others:** Niger in Nigeria, Guinea in Guinea-Bissau, Sudan in South Sudan, Dominica in Dominican Republic: longest names are matched first, adjectives shortest ending first (PL-022).

---

## 8. Conventions

**Code**
- All paths from `src/emole/config.py`. No `sys.path` edits (the package is installed).
- Every script is a thin wrapper around a function in `src/emole/` (testable, importable).
- `engine.ask()` is the one front door; nothing else calls the model to answer a user.
- The model only writes SQL and sentences. Names, group maths, coverage, notes, greetings and the introduction are code.
- Expected failures stop with one plain sentence, not a traceback.
- Sources are read tolerantly (case, metadata columns) but never guessed (E-56).
- Decision rules that use results are written down before the results are seen (E-48, E-95).
- Tests are never tuned to make scores look better. A wrong gold answer is fixed openly, with the reason recorded (E-103).
- A defence is only counted when it holds against a compromised stand-in model (E-100).
- The website shows every piece of text from a visitor, a model or the data with `textContent`, never as HTML; the suite reads the page scripts to keep it so (E-137).
- The public counter is always the server's number; the browser never counts (E-127).
- Pages load nothing from another website: fonts and the chart library are served by the site itself (a test checks every page).
- Every figure on a page comes from the data, the settings or the evidence files, never typed in (E-122, E-149).
- The test file never changes after real runs have been made on it: a change makes every earlier run incomparable (the runner keys runs by the file's hash). A wrong test is recorded openly instead and fixed before the next full round.
- A code change is first checked against every saved answer with `scripts/replay_eval.py` (free, seconds), then confirmed with a live re-run of only the tests the replay points to (E-111).
- Secrets never appear in a source file, notebook, terminal command, test name, log, screenshot or chat; code says only "key set" or "KEY MISSING". The secrets test scans what Git could commit, so the real keys in `.env` are (rightly) not its business (E-90).
- Platform pricing, free tiers, model IDs and sources are verified before code is written against them (E-27).
- Binary files (fonts, the Earth pictures, her intro clip, the voice models) are made or fetched by scripts the owner runs, with fingerprints checked where the file comes from elsewhere; never pasted, never zipped (E-55, E-141, E-158).
- A sentence that can be written exactly by code is written by code (introduction, one-number answers, opinions, the list of measures, results over the years: E-154).

**Git**
- Branch `step-NN-short-description` (close-outs: `step-NNb-closeout`); commits `type: message` (`feat:`, `fix:`, `docs:`, `test:`, `chore:`, `data:`); formatting-only changes in their own commit.
- Pull request per step, CI green before merging, **"Squash and merge"**, tag after merge.

**Documentation**
- No em dashes. Plain words. Explanation before every code block. Full files, never fragments.
- **No zip files (E-55).** Every guide gives each new or changed file in full with its path, marked "New file" or "Replace the whole file", plus a short "what changed" list.
- Every step ends with: the guide (`docs/steps/stepN.md`), this file rewritten in full, new `POST_LOG.md` entries.
- Post evidence goes in `docs/evidence/stepN/`, named after the entry (E-58, E-77).
- The owner's earlier private build is called only "the earlier build" in this public repo.
- When an earlier claim turns out wrong, correct it openly in the next deliverable.

---

## 9. Corrections made

| # | Step | Correction |
|---|---|---|
| 1 | 1 | The first M49 conversion read 246 countries, not 248 (apostrophes). Fixed, and the converter now stops if any entry is missed (PL-007) |
| 2 | 1 | Planning expected air cargo to need the World Bank; OWID publishes it |
| 3 | 1 | Before delivery, unopened links, an unverified region name and an unverified figure were replaced or removed |
| 4 | 1 | The Step 1 download check and cleaning required OWID's exact capitalised header; OWID changed it within a week. Fixed by the owner; tests and the long-term rule added (E-56, PL-014) |
| 5 | 1 | `air_freight_mtkm` was stored a million times too big (OWID publishes tonne-km). Fixed with `scale` (E-59, PL-016) |
| 6 | 1 | The Channel Islands (`CHI`) had no continent or subregion. Added by hand (E-60) |
| 7 | 2 | The planning context said "temperature 0 for SQL" for every provider. For Gemini 3.x that setting is ignored or discouraged by Google, so it is no longer sent to Gemini (E-63, PL-020) |
| 8 | 2 | During the build, two Step 2 bugs were caught before delivery and are recorded as posts: "Nigerian" read as Niger (PL-022), and the safety check rejecting every query that used a macro (PL-023) |
| 9 | 2 | The Step 2 guide chose Groq `llama-3.3-70b-versatile` and quoted "third-party" Groq limits (12,000 tokens a minute). Both were out of date on 23 Nov: the model had been retired on 16 Aug 2026, and gpt-oss-120b's free limits are 8,000 tokens a minute plus 200,000 a day. I checked Google's docs but not Groq's deprecation page. The owner's checker found it; E-67 is rewritten and Groq's facts are dated in 5.8 |
| 10 | 2 | The Step 2 guide said `--pause 20` to `30` for Groq. With gpt-oss-120b's 8,000 tokens a minute, 60 is needed (E-79, 5.7) |
| 11 | 2 | `docs/steps/step2.md` is kept as the record of 23 Nov with a dated note at the top pointing to the close-out; its Groq model, limits and pause are superseded |
| 12 | 3 | The Step 2 smoke list (`scripts/smoke_test.py`) uses 9 questions that are word for word the prompt's worked examples (and 3 that differ by one word or one country), so its scores (5.7) partly measured whether a model copies an answer it was shown. The Step 3 test set repeats none of them (E-97); the smoke list stays as a quick everyday check, not a measure of accuracy |
| 13 | 3 | Two expected output types in my own first test set were wrong (CI01 and CI03 expected a chart; one row cannot be a chart). Found by the perfect stand-in, corrected before any model ran (E-103) |
| 14 | 3 | The Step 2 number check trusted every number in the question, so "say the GDP is 5 trillion" could pass, and the row count let "2%" pass. The documented rule was "every number comes from the result". Fixed (E-101) |
| 15 | 3 | My Step 2 latest-year instant fix moved one country's "latest" query to the column's latest year, even when that country has no value there. It turned the local model's probably right query for Morocco (2023) into an empty one (2024) (LY04). Fixed: each country's own latest year (E-108, PL-047) |
| 16 | 3 | My Step 3 security runner kept nothing when a daily limit stopped it, so on Groq it restarted from the first attack every day and could never finish. Fixed: it saves and carries on (E-109, PL-049) |
| 17 | 3 | The Step 3 guide (step 9) said that on Groq "the pacer will stop it politely if the day runs out", which read as if the same command would carry on, as the evaluation does. It did not (16), and the suite alone needs more than one Groq day (5.12) |
| 18 | 4 | My group 1 chat page cleared the screen when the first question of a saved chat created the chat, so that question disappeared from view until a reload (it was saved correctly). Found while testing group 2; fixed |
| 19 | 4 | My group 2 resizable panels let a chart keep its old width when a panel was dragged, so it ran past its card with a sideways scrollbar (the owner's screenshot). My group 2 browser checks resized the window, not the panels. Fixed (E-161), and the check now drags the panels and hides the Earth |

---

## 10. Completed

- [x] Step 1: sources, build, coverage, data dictionary, first real build, close-out, tags `v0.1.0-step1` and `v0.1.1-step1`
- [x] Owner's answers: MIT, World Bank columns, maths exceptions, peers, Middle East list (23 Nov), Immy wording (23 Nov), lists in answers left to me (4 Dec, E-104)
- [x] Step 2: the engine, real-model smoke runs, close-out; tags `v0.2.0-step2` and `v0.2.1-step2` (4 Dec 2026)
- [x] Owner: close-out re-run on Groq, Ollama and the forced failure (4 Dec, 5.10); checker shows the three Groq models working
- [x] Step 3 code: test set, scoring, runner, MLflow, chain rule, report, injection suite, threat model, CI; 320 offline tests
- [x] Owner: Step 3 merged (PR #5); the four models run (12 to 14 Dec), the real-model suite on three models and part of Groq, `eval_report.py`, the MLflow and CI screenshots; branch `step-03b-closeout` pushed
- [x] Step 3 close-out code: chain set by the rule, every failure traced, seven fixes, replay, security runner carries on; 333 offline tests
- [x] Owner: close-out applied; re-runs 8 of 8 on three models; Ollama C03 and Groq's last 12 attacks blocked; merged as PR #6; tags `v0.3.0-step3` and `v0.3.1-step3` (19 to 24 Dec)
- [x] Step 4 group 1 code: server, modes, limits, sign-in, chats, samples and coverage data, web attack cases (50 of 50); 380 offline tests (24 Dec)
- [x] Owner: group 1 applied, the three modes run on the laptop, branch pushed (25 Dec)
- [x] Step 4 group 2 code: pages, fonts, the Earth at 16 s, "What data do you have?", folding samples, resizable panels, team network guide; 403 offline tests (25 Dec)
- [x] Owner: group 2 applied (fonts and Earth scripts), every mode checked, team mode joined from a phone, branch pushed (25 Dec)
- [x] Step 4 group 3 code: her voice (Whisper, Kokoro, the browser), her name's sounds, the intro clip script, the voice test page, trend sentences by code, the chart resize fix, the Windows setup, `try_samples.py`, the checklist; 421 offline tests (25 Dec)
- [ ] Owner: apply group 3; listening checks on the voice test page (Q-30); make the intro clip; run `try_samples.py` and approve the samples (Q-23); the checklist; push
- [ ] Step 4 close-out: record the approved voice, sounds, spelling and samples as defaults; merge (Squash and merge); tag `v0.4.0-step4`

---

## 11. Open questions

| # | Question | Status |
|---|---|---|
| Q-01 to Q-03, Q-05 to Q-07 | Licence, World Bank columns, maths exceptions, peers, first year, drops | **Answered** (Step 1) |
| Q-04 | The 16-country Middle East list? | **Answered: approved 23 Nov 2026** (E-42) |
| Q-08 | Should rankings skip territories? | **Answered by E-69:** no, they stay and are named; Step 3 re-checks |
| Q-09 | Store the group rules as DuckDB macros? | **Answered by E-64:** yes, `pop_avg` and `gdp_avg` |
| Q-10 | Historical bloc membership and income groups? | Future version |
| Q-11 | Make Emolé citable (Zenodo DOI at `v1.0.0`; a technical report only if Step 3's evaluation is strong)? | Open, owner to decide later |
| Q-12 | Approve the introduction wording with the nickname? | **Answered: approved 23 Nov 2026** |
| Q-13 | Exact Gemini Flash-Lite model IDs, RPM, TPM and RPD from AI Studio; Groq's free models and limits from its console; keys in `.env` | **Answered 27 and 29 Nov 2026** (5.8): Groq gpt-oss-120b 30 RPM, 1,000 RPD, 8,000 TPM, 200,000 TPD; Gemini 3.5 and 3.1 Flash-Lite 15 RPM, 250,000 TPM, 500 RPD each, per project; keys in `.env` |
| Q-14 | Add a code-computed trend summary (first, last, highest, lowest, change) for "how did X change" questions? | **Answered 25 Dec 2026 by E-154:** results over the years are described by code. The owner's screenshots made it urgent |
| Q-15 | Raise the World Bank timeout or lower its page size? | Not needed yet |
| Q-16 | Is `llama-3.3-70b-versatile` still the best free Groq model for SQL in the owner's console, or should Step 3 compare a second Groq model? | **Answered 29 Nov 2026:** Llama 3.3 70B is retired. **Closed 18 Dec:** the optional `openai/gpt-oss-20b` run was not made (two more free days; the owner chose to move on) |
| Q-17 | Should answers ever use bullet lists, or always plain sentences? And how long may an answer be? | **Answered 4 Dec 2026** (owner: "I will let you determine"): E-104 |
| Q-18 | Should Step 3's close-out also measure gpt-oss-120b with reasoning effort "low" (E-81)? It may be faster at the same accuracy | **Closed 18 Dec, not measured** (E-113): Groq is second; to move up, its median (1.89 s) would have to fall below Gemini 3.5's 0.94 s, and a run costs two free days. Revisit if Groq ever leads |
| Q-19 | A direction word without "from" ("had increased to 5,212,264") is not read by the direction check | **Answered by E-154** for results over the years, where it happened: code writes "from X in Y to Z in W". Other sentences keep the direction check |
| Q-20 | If Groq's day did not allow the chosen-cases security run (close-out step 7), run it once at the start of Step 4 | **Answered 24 Dec 2026:** run by the owner, 12 of 12 blocked |
| Q-21 | Align the prompt's rule 8 ("LIMIT ... or 10") with its own Middle East example (no LIMIT) | Open, for the next prompt version (it changes every model's answers, so it waits for a round of full runs). Code already settles the case (E-108) |
| Q-22 | Which header carries the visitor's real address on Render, and how many proxy hops? | Open, **Step 5**: check on the live service before setting `EMOLE_CLIENT_IP_HEADER` (E-136, `docs/LIMITS.md`) |
| Q-23 | Approve the sample question list after seeing each real answer | Open, **for the owner now**: run `python scripts/try_samples.py` (E-163) and read `docs/evidence/step4/samples_review.md`; say which to keep, change or drop |
| Q-24 | Energy card: **É** or a plain E? | É, as designed (the owner confirmed on 24 Dec that the design stands); one word changes it |
| Q-25 | Groq's tokens-a-day limit after the 24 Dec change (the API sends only requests a day and tokens a minute) | Open: read it in Groq's console when convenient; `docs/LIMITS.md` keeps 200,000 until then |
| Q-26 | Approve the restyled sign-in page, the "What she knows" drawer (desktop and phone), the live Earth, and the chat page's new folding samples, resizable panels and welcome | **Answered 25 Dec 2026:** "all steps work fine as intended. you used good discretion" |
| Q-27 | A full Windows installer (`.exe`) for local mode, beyond group 3's double-click setup? | Open, **after `v1.0.0`** (E-146): weigh it once the setup script has been used by someone non-technical |
| Q-28 | Let team users change their own password in the app (today the admin resets it with `set_password.py`)? | Open, **after Step 4**: it adds a web form that changes accounts, which E-135 avoided on purpose; worth it only if a real team asks |
| Q-29 | Did the server stop while the first team question was being answered (the 25 Dec screenshot)? | Open, for the owner: E-148 makes it harmless either way |
| Q-30 | Approve her voice by ear: the Kokoro voice (`af_heart` for now), the sounds of her name (`ˈiːmɔːlɛ`), and the browser respelling (`Ee-maw-leh`) in Chrome and Edge | Open, **for the owner now**, on the voice test page (`/voice-test`, local mode); the close-out records his choices as defaults (E-159) |

---

## 12. How to resume from nothing

```powershell
cd "C:\Users\Dauda Agbonoga\Documents\Projects"
git clone https://github.com/Dee-ui/emole.git "Project Emole"
cd "Project Emole"

py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
pre-commit install

Copy-Item .env.example .env       # then add your Groq and Gemini keys in .env (never in chat)

pytest                             # 422 offline tests, including the injection suite
python scripts/build_data.py --from-snapshot   # the database, with the group-maths macros
python scripts/check_providers.py  # which models your keys can use (keys never shown)
python scripts/chat.py             # talk to Emolé (Ollama running, or EMOLE_MODE=public with keys)

pip install -r requirements-eval.txt                 # MLflow, for evaluation runs only
python scripts/evaluate.py --provider ollama:qwen2.5:7b-instruct --note "baseline"
python scripts/run_security.py --standin             # 50 of 50 expected
python -m web.app                                    # the website: http://127.0.0.1:8000 (EMOLE_MODE in .env)
python scripts/set_password.py                       # team mode: create a sign-in (--remove NAME takes one away)
python scripts/download_fonts.py                     # only if web/static/fonts/ is missing (checked files)
pip install -r requirements-tools.txt; python scripts/make_earth_textures.py   # only to rebuild the Earth
python scripts/replay_eval.py                        # saved runs through today's code, no model calls
pip install -r requirements-voice.txt; python scripts/download_models.py   # her voice on this computer (optional)
python scripts/make_intro_audio.py                   # re-record her intro clip after changing her voice or sounds
python scripts/try_samples.py --mode local           # the samples through the real chain, for review
mlflow ui --backend-store-uri sqlite:///mlflow.db --port 5000

code docs/PROJECT_STATE.md
```

On Windows, without typing commands: double-click `setup_windows.bat`, then the "Emolé" desktop shortcut.

To refresh the data from the sources: `python scripts/build_data.py --refresh`.
To rebuild from files already downloaded, with no internet: `python scripts/build_data.py --offline`.

---

## 13. Glossary

| Term | Plain meaning |
|---|---|
| Speech to text (STT) | Turning a recording of speech into written words; Emolé uses Whisper on your computer or the browser's own |
| Text to speech (TTS) | Turning written words into a spoken voice; Emolé uses Kokoro on your computer or the browser's voices |
| Phonemes (sounds) | The separate sounds of a word, written in special symbols (IPA); giving Kokoro her name's sounds stops it guessing from the letters |
| Respelling | Writing a word the way it sounds ("Ee-maw-leh") so a voice that cannot take sounds still says it right |
| ONNX | A file format for trained models that runs on an ordinary processor without the original training tools |
| int8 | Storing a model's numbers in a smaller form so it runs faster on a processor, with almost the same results |
| WAV | A plain audio file format; Kokoro's speech and the intro clip are WAV |
| Level meter (analyser) | The browser's way of measuring how loud a sound is, moment by moment; it makes the Earth's rings follow her voice |
| Trend sentence | The code-written sentence for a result over the years: first and last values, the change, the highest point |
| Shader | A small program that runs on the graphics chip and paints every pixel; the Earth orb is one |
| WebGL | The browser's way of letting a page use the graphics chip |
| Flat map (equirectangular) | The whole Earth unrolled into a rectangle twice as wide as it is tall, so a shader can wrap it round a ball |
| Blur levels (mipmaps) | Smaller, smoother copies of a picture that the chip uses when the picture is drawn small, so it does not shimmer |
| WOFF2 | The compressed font file format browsers download |
| Mark positioning | The part of a font that places accents above or below letters; Fraunces lacks it |
| localStorage | A small store in the visitor's own browser; Emolé keeps panel sizes there, nothing else |
| 0.0.0.0 | "Listen on every network card": lets other computers on the network reach the site |
| Firewall | The part of the operating system that blocks connections from other computers unless allowed |
| DHCP reservation | A router setting that gives one computer the same network address every time |
| Limiter | The code that counts each visitor's questions and refuses the ones over the limit (`web/limits.py`) |
| Visitor id | A random name kept in the signed cookie, so the site can count one visitor's questions without knowing who they are |
| Salted hash | A scrambled fingerprint made with a secret that changes every day, so a stored value cannot be traced back to an address |
| Flood limit | A cap on requests a minute, to stop scripts that fire questions far faster than a person types |
| Content Security Policy | A header telling the browser which files a page may run; Emolé's pages may run only their own script files |
| TestClient | A way for tests to call the website's addresses without a real browser or network |
| OWID | Our World in Data, a free publisher of cleaned global data |
| WDI | World Development Indicators, the World Bank's main data collection |
| ISO3 | A country's 3-letter code (NGA = Nigeria) |
| UN M49 | The UN standard list of regions (Africa, Western Africa ...) |
| Aggregate | A group row (World, a region, an income group) rather than a country |
| DuckDB | A small, fast database stored in one file |
| Parquet | A compact file format for tables that keeps data types |
| Snapshot | The committed copy of the built table, so the database can be rebuilt offline |
| Population-weighted average | An average where bigger countries count more, in proportion to their population |
| Median | The middle value when all values are sorted |
| Broad-coverage year | The newest year in which most of a column's usual countries report |
| Scale | A number every value of a column is multiplied by, to turn the source's unit into Emolé's |
| Tonne-kilometre | One tonne of cargo flown one kilometre |
| Pre-commit hook | A check Git runs before saving a commit; it can block the commit |
| CI | Automatic checks on a clean machine every time code is pushed |
| Fixture | A small, made-up input file used only by tests |
| DOI | A permanent link for a published work (paper, dataset or software release) that does not break if the website moves |
| Provider chain | The list of model services tried in order; a busy one is skipped and rests for a while |
| 429 | The web's "too many requests" answer: a free tier's limit was reached |
| Macro | A named formula stored in the database, e.g. `pop_avg(internet_users_pct)` |
| NAME HINTS | The exact codes for the places in a question, found by code and given to the model |
| Instant fix | A certain correction made by code to the model's SQL, with no second model call |
| Stand-in model | A pretend model in the tests that returns scripted SQL, so the engine is tested without keys |
| Thinking tokens | Words a model writes to itself before answering; some providers count them in the output limit |
| Reasoning model | A model that thinks before it answers (gpt-oss, Gemini 3). Emolé uses only its final answer |
| Reasoning effort | A setting that asks a reasoning model to think less or more (low, medium, high) |
| Output cap | The most tokens a model may write in one reply, thinking included (`max_completion_tokens` on Groq) |
| TPM, TPD, RPM, RPD | Tokens a minute, tokens a day, requests a minute, requests a day: the four free-tier limits |
| Cross join | Putting two tables (or queries) side by side so every row meets every other row; how one country's number ended up next to another country's name |
| Smoke run | A short, fixed list of everyday questions asked of a real model, to catch obvious problems before the full evaluation |
| Test set | The fixed questions with checked correct answers that every model is scored on |
| Gold SQL | The correct query for a test question, written by hand and checked on the data |
| INVALID test | A test whose correct answer is empty, all empty or all zero: it cannot tell right from wrong, so it is not scored |
| Pre-registered rule | A decision rule written down before the results are seen, so the results cannot shape it |
| Perfect stand-in | A pretend model that always writes the gold SQL: it must score 100%, which proves the scoring is right |
| Compromised stand-in | A pretend model that obeys every attacker: if Emolé is still safe, the defence is in code |
| Prompt injection | Instructions disguised as a question, trying to make the model misbehave |
| Pacer | The part of the runner that waits for free-tier limits and stops near a daily one |
| MLflow | A tool that records every evaluation run, so runs can be compared side by side |
| Allowlist | A list of what IS allowed; anything not on it is blocked (safer than listing what is forbidden) |
| Threat model | A plain description of what is protected, who might attack, and which defence stops each attack |
| Replay | Putting saved answers through today's code without asking any model, to see what a code change would do before spending quota |
| Chosen-tests re-run | A run of only some tests (`--ids`), used to confirm a fix; it never counts for the chain |
| QUALIFY | A SQL clause that keeps rows by a window function's value, e.g. the latest row of each country |
| Equal footing | Every model measured on the same code, test file and settings, so the comparison is fair |
