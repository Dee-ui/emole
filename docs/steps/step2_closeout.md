# Step 2 close-out: the real models scored, gpt-oss handled, and the fixes Step 3 needs

**Date:** 29 November 2026
**Branch:** `step-02b-closeout` (already pushed, with your commit `fce4e3b`) &nbsp; **Tag after merge:** `v0.2.1-step2`
**Time needed:** about 45 minutes for the files and checks, plus about 25 minutes for the short re-run (most of it is Groq's 60-second pauses).
**Before you start:** your laptop, the project open in VS Code, the `.venv` active, Ollama installed, your keys in `.env`.

Sir, this guide closes Step 2. You ran four real models on the same 15 questions, plus the
forced failure. I scored every answer by hand against the real table, recorded the times
and the exact token counts, and fixed the problems that Step 3 needs fixed to measure the
engine fairly. Everything else is written down as a known issue, with your reports as the
"before".

As always, there is **no zip** (E-55). Part 7 holds every new or changed file in full,
with its path. Each one says **New file** or **Replace the whole file**, and lists what
changed. The one exception in size is `docs/steps/step2.md` (6,300 lines, one note added at
the top): it comes as a separate download next to this guide, and Part 7 shows the note.

**What I tested, and what I could not.** 172 tests pass here (147 kept, 25 new), `ruff`
is clean and the secrets scan is clean. I replayed your seven real reports through the new
checks: they flag exactly the answers they were built for and nothing else. I could not run
a real model with the new code (no keys, no Ollama in my workspace). That is Step 5 of
Part 5, a short re-run on your laptop.

Two things I found in the repository that you should know first:
1. **`src/emole/pipeline/__init__.py` is missing** (Step 2 guide, 8.6). Nothing is broken:
   without it Python treats the folder as a "namespace package", the tests pass, and I
   checked that a normal install still includes all 16 engine modules. The close-out adds
   it back, so the folder is a regular package like `emole/` and `emole/data/`.
2. **`.env.example` on the branch is still the Step 1 version.** The Step 2 lines
   (`EMOLE_PROVIDER_CHAIN`, `OLLAMA_HOST`) never reached Git, so if you edited it, the edit
   is only on your laptop. The close-out gives the full new version.

Also: your message mentioned the full terminal output as a text file, but only the message
text arrived, not the file. Everything below is built from the five reports, the two
earlier reports, the screenshots and your message. If the terminal file shows something
the reports do not, please attach it.

---

## Part 0. What changes, in one table

| # | What | Files | Why |
|---|---|---|---|
| 1 | gpt-oss-120b handled properly | `src/emole/pipeline/llm.py`, `src/emole/config.py`, `tests/test_llm.py` | Only the final answer is used; an empty answer moves on without resting; Groq gets `max_completion_tokens`; optional reasoning effort; failed calls show in `[speed]` |
| 2 | Follow-ups | `src/emole/pipeline/followup.py`, `src/emole/pipeline/engine.py`, `tests/test_followup.py` (new), `tests/test_engine.py` | Only the last question is rewritten from; a failed rewrite asks you instead of guessing; "Who are you?" costs no call |
| 3 | No joins | `src/emole/pipeline/checks.py`, `tests/test_checks.py`, `tests/test_engine.py` | The cross join that put DR Congo's number on Kenya |
| 4 | Sentences | `src/emole/pipeline/responder.py`, `src/emole/pipeline/notes.py`, `tests/test_responder.py` | Direction check, tidy typography, % in the template, the cause note |
| 5 | Terminal chat | `src/emole/pipeline/chatbot.py` | Warm-up in the foreground, so nothing prints while you type |
| 6 | Scripts | `scripts/smoke_test.py`, `scripts/speed_check.py`, `scripts/check_providers.py`, `tests/test_check_providers.py` (new) | gpt-oss examples, `--pause 60`, failed calls shown; your checker tested |
| 7 | Settings and secrets | `.env.example`, `src/emole/pipeline/__init__.py` (new), `tests/test_secrets.py` | The chain rule written down; the package file that never reached Git; the secrets test asks the real question |
| 8 | Documents | `docs/PROJECT_STATE.md`, `docs/POST_LOG.md`, `docs/evidence/step2/SCORES.md` (new), `docs/steps/step2.md`, this guide (new) | Scores, dated provider facts, decisions E-78 to E-94, posts PL-026 to PL-034 |

The SQL prompt is **not** changed (still e2.0, 18,044 characters, 22 worked examples), so
nothing about how the model writes SQL moves under Step 3's feet.

---

## Part 1. The scores

I wrote the scoring rule down before scoring (it is decision E-94):
- **Correct:** the right rows, and every statement in the answer is true.
- **Partly:** the right rows, but the wording misleads (a wrong direction word, a missing unit, a wrong year or a wrong range).
- **Wrong:** the wrong rows, a number about the wrong country, or the wrong question answered.

| Run | Correct | Partly | Wrong | Average s | Exact SQL prompt tokens | Tokens for all 15 questions |
|---|---|---|---|---|---|---|
| Groq `openai/gpt-oss-120b` (29 Nov) | 13 | 2 | 0 | 2.9 | 4,946 to 4,974 | 72,550 |
| Gemini `gemini-3.5-flash-lite` | 12 | 3 | 0 | 5.4 | 5,269 to 5,298 | 72,507 |
| Gemini `gemini-3.1-flash-lite` | 13 | 1 | 1 | 6.4 | 5,269 to 5,298 | 72,193 (2 failed calls not counted) |
| Ollama `qwen2.5:7b-instruct` (29 Nov) | 12 | 2 | 1 | 15.5 | 5,106 to 5,145 | 72,269 |
| Forced failure (Groq 404, then Gemini 3.5) | 1 of 1 | 0 | 0 | 8.6 | 5,282 | 5,309 |
| Groq, earlier run (27 Nov) | 14 | 1 | 0 | 2.5 | same | 72,614 |
| Ollama, earlier run (27 Nov) | 12 | 2 | 1 | 13.2 | same | 72,210 |

Every true value, and the reason for every answer that was not fully correct, is in
`docs/evidence/step2/SCORES.md`. In short:

- **The core figures were identical on all four models** (227,882,945; 382,891,314 with
  12 of 12; 60.3% with 16 of 17; Europe 79.4, Oceania 78.7, Americas 77.1, Asia 74.4,
  Africa 64.2; Kenya 0.09 and Nigeria 0.02 per person). Your section 7.8 numbers are all
  confirmed by the table.
- **Kenya 61.90 (Ollama Q8) is confirmed wrong:** it is DR Congo's 2023 life expectancy
  (61.895). The model's cross join put it in a column it named `life_expectancy_kenya`.
  Kenya's real latest value is 63.6 (2023); Kenya has no 2024 value. Same in both runs.
- **No query needed a code fix or a repair** (48 of 48 on 29 Nov). One should have been
  stopped: that cross join.
- **gpt-oss thinks before it answers:** a median 175 written tokens per SQL query, against
  42 to 46 for the others.
- **The prompt estimate is low:** 4,511 by characters / 4, but 4,946 to 5,298 by the
  providers' own count.

---

## Part 2. Fix now, or leave for Step 3

### 2.1 The rule

I used your rule, and I agree with it: **fix now what Step 3 needs to run fairly (gpt-oss
handling, configuration, docs), plus correctness bugs with a clear cause and a small, safe
fix. Leave the rest for Step 3 as known issues, with the smoke reports as the "before".**
It is recorded as E-93.

One addition and two places where I push back:
- **Addition:** text that CODE writes must be right. The template answer is code, and it
  showed "GDP growth: 8.5" with no % sign. That is fixed now, even though the same problem
  in model sentences waits for Step 3.
- **Push back 1 (bigger cap):** you offered "a clearer error or a bigger cap" for an empty
  gpt-oss answer. I chose the clearer error, plus moving to the next provider at once, and
  kept the cap at 2,048. On Groq's free tier the SQL prompt (about 4,950 tokens) plus the
  cap should stay under 8,000 tokens a minute, in case Groq counts the cap against the
  limit before the call. Groq's docs do not say whether it does, so I kept it safe. In your
  runs gpt-oss never came close: its biggest reply was 719 tokens, thinking included.
- **Push back 2 (the Ollama year order):** "7.6% in 2021, and then -0.3% in 2020" is a
  wording problem, not a bug with a single cause. A check for it would also reject fine
  sentences that mention years out of order on purpose ("highest in 2021, lowest in
  2020"). Step 3, together with Q-14 (a trend summary computed by code).

### 2.2 Every item of your section 7

| # | Item | Real bug? | Verdict | Why |
|---|---|---|---|---|
| 7.1a | Ollama follow-up merged Q6 and Q7, cross join, Kenya given DR Congo's 61.90 | Yes, two causes | **Fixed now** (E-83, E-85) | (1) the rewrite was shown three earlier questions; now only the last one, which is already a full question. (2) A new hard check refuses JOIN or a second query after a comma, found with DuckDB's own parser. A join that survives the one repair never runs. Tested |
| 7.1b | Gemini 3.1 follow-up timed out at 30 s, silently; "and Kenya?" answered as something else | Yes | **Fixed now** (E-82, E-83) | Failed calls now show in `[speed]` as FAILED. If the rewrite fails and the message names no measure, Emolé asks for the full question (kind `unclear`). If it names a measure ("and Kenya's inflation?"), it runs as written. Tested |
| 7.1c | A correct number attached to the wrong country, in general | Yes, wider than one cause | **Step 3** | The join check closes the cause we saw. Other ways (a wrong iso3 filter) need the test set's gold answers to find |
| 7.2 | "Who are you?" after a question cost a follow-up call | Yes (waste, not a wrong answer) | **Fixed now** (E-84) | Greetings, identity and opinion requests are now answered before the follow-up step. Thanks stays after it, so "great, and Kenya" is still read as a follow-up. Tested |
| 7.3a | Cause question: only one of six runs said the data cannot show cause | Yes | **Fixed now** (E-87) | Code adds "These figures show how the measures moved side by side; they cannot show that one caused the other." Tested |
| 7.3b | Ollama's years out of order in Q14 | Wording | **Step 3** | See push back 2 |
| 7.4 | "increased from 7,786,144 to 5,212,264" (Groq Q13, both runs) | Yes | **Fixed now** (E-86) | A direction check compares the two numbers after rose/increased/fell/decreased ... from X to Y; one rewrite, then the template. It flags exactly those two sentences in your seven reports. Tested |
| 7.5a | Dashes, odd hyphens, "9.0 %" | Yes (house style) | **Fixed now** (E-88) | `tidy` cleans typography only, never words or numbers, before the checks. Tested |
| 7.5b | Bullet lists (Groq Q2, Q6) and answer length | Style choice | **Step 3**, your decision (Q-17) | Whether a ranking may be a list is your call; Step 3's test set can then hold Emolé to it |
| 7.6a | Missing % in model sentences (Gemini 3.5 Q3, Q6, Q14) | Yes | **Step 3** | A code check would need each column's unit and could reject good sentences ("grew by 2 points"). Step 3 measures how often it happens first |
| 7.6b | Missing % in the template (Gemini 3.1 Q6) | Yes, in code | **Fixed now** (E-88) | See the addition above. The template ran because the answer call failed, and the failure left no trace: E-82 now records it. Tested |
| 7.7 | gpt-oss-120b handling | Yes (config and safety) | **Fixed now** (E-79 to E-81) | Part 3 |
| 7.8 | Same core numbers on every model | Not a bug | **Recorded** | Confirmed against the table (Part 1) |
| 7.9a | `[speed] model loaded ...` printed while you typed | Yes | **Fixed now** (E-91) | The warm-up now runs before the first "You:" prompt, with "Loading ..." and "Ready." Ctrl+C skips it |
| 7.9b | The introduction appeared twice | Not a bug | **No change** | The welcome line shows it once, and the answer to "Who are you?" shows it again, by design (E-54) |
| also | A chain in `.env` overrides local mode too | Undocumented rule | **Fixed now** (E-78) | Written in `config.py` and `.env.example`. In local mode the busy message now names Ollama only when Ollama is in the chain |
| also | The secrets test found your real key in `.env` | Test scope | **Fixed now** (E-90) | It now scans only what Git could commit. Your one-line change worked; this is the sturdier form (`git ls-files`, with a fallback that still skips `.env`) |

---

## Part 3. gpt-oss-120b and `llm.py`

I read Groq's reasoning page, API reference, rate-limits page and deprecation notice, and
Google's OpenAI-compatibility page, on **29 November 2026**.

| Your question | What the docs say | What the code does now |
|---|---|---|
| Can thinking end up in `message.content`? | For gpt-oss, Groq returns the thinking in a separate `message.reasoning` field; the answer is in `content`. `reasoning_format` is not supported for gpt-oss; `include_reasoning` is | Only `content` is ever read. Any `<think>...</think>` block (the style some other models use) is cut out too, in case Step 3 tries a Qwen model. Tested |
| Empty `content` when thinking uses the cap | Groq's default cap is 1,024 and its docs say that may be too low for reasoning | Emolé already asks for 2,048. If `content` is still empty: "used its whole output cap (N tokens) thinking and wrote no answer" (or "empty reply"), a new error kind **skip**: the next provider answers at once and Groq does not rest. Before, it counted as busy: a 60-second rest for every later question. Tested |
| `max_tokens` or `max_completion_tokens`? | Groq: `max_tokens` is deprecated in favour of `max_completion_tokens`. Gemini's page documents `max_tokens` (`max_completion_tokens` is listed as an alias only for Vertex AI) | Each provider has a `token_param`: Groq `max_completion_tokens`, Gemini and OpenRouter `max_tokens` (what your Gemini runs proved). Tested |
| Reasoning effort | gpt-oss: low, medium, high, default medium. Gemini: minimal, low, medium, high | `config.REASONING_EFFORT`, empty by default, so nothing is sent. Set it in `.env` for Step 3, for example `EMOLE_REASONING_EFFORT=groq:openai/gpt-oss-120b=low`. Sent only for the named model. Tested |
| Timeouts | | **No change to 30 s** (E-92). The timeout did its job; the bug was that its failure was silent, now fixed. In all your hosted runs, that one follow-up call was the only call that reached 30 s |
| Groq rate-limit headers | `retry-after` comes only with a 429; `x-ratelimit-remaining-tokens` and the others come on every reply | **Left to Step 3** (E-92). The chain already obeys `retry-after`. Waiting before the limit is hit is a pacing job for whatever asks many questions in a row (the evaluator, then the website) |
| Thinking in the token counts | Groq counts it as written tokens. Its docs do not promise a separate "reasoning tokens" count for this endpoint | If a provider does report it, the `[speed]` line shows it ("wrote 175, thinking 130"); if not, nothing changes |

Kept exactly as before: keys are never printed or logged; no temperature for Gemini
(E-63); the chain order, the rest times and "resting providers are tried last".

---

## Part 4. The other changes, in plain words

- **Follow-ups (`followup.py`).** Earlier questions are stored after rewriting, so the
  last one already holds the place, the measure and the year. Showing the model only that
  one stops the merge we saw. If the rewrite call fails, and the message names no measure,
  you get: *I couldn't link "and Kenya?" to your earlier question just now (no model
  answered in time). Please ask it as a full question, naming the measure, the place and
  the year.*
- **Order of steps (`engine.py`).** Greetings, "who are you" and opinion requests come
  first now. Thanks still comes after the follow-up step.
- **No joins (`checks.py`).** DuckDB has a function, `json_serialize_sql`, that turns a
  query into a description of its parts without running it. If any part is a join
  (including `FROM a, b`), the query goes back for its one repair with the reason. All 22
  worked examples pass the check (the existing prompt test proves it).
- **Direction, tidy and the template (`responder.py`).** See Part 2.
- **The cause note (`notes.py`).** Written by code, so it is always there.
- **Failed calls (`llm.py`, `speed_check.py`).** A line such as
  `follow-up gemini:gemini-3.1-flash-lite FAILED after 30.0s (no answer within 30s or no connection)`
  now appears in the `[speed]` line and in the speed check, and a failed call is never
  named as the provider that answered.
- **Your checker (`check_providers.py`).** Kept as you wrote it, with four small changes:
  the retired Llama model left the default list and `openai/gpt-oss-20b` joined it (the
  Step 3 candidates are now all checked by default); `.env` is found from the project
  folder wherever you run the script; it says "key set" or "KEY MISSING" like the rest of
  the code; the docstring example uses a real model ID. It now has three tests that never
  touch the network.
- **`smoke_test.py` and `speed_check.py`.** Examples use `groq:openai/gpt-oss-120b --pause 60`
  and explain why; `speed_check.py` gains `--pause` too (its four questions are about
  22,000 Groq tokens, more than one minute's allowance).

---

## Part 5. Steps in order

### Step 1. Start from the pushed branch

Your branch already has your checker and the evidence. Make sure your laptop has exactly
that, and nothing half-done:

```powershell
cd "C:\Users\Dauda Agbonoga\Documents\Projects\Project Emole"
.\.venv\Scripts\Activate.ps1
git fetch origin
git switch step-02b-closeout
git pull
git log --oneline -3
git status
```

Expected: the top line is `fce4e3b chore: add the provider checker and the step 2 smoke evidence`,
and `git status` says the working tree is clean. If `git status` shows `.env.example` as
modified, that is your own local edit from Step 2; it will be replaced by Part 7 anyway.
Anything else listed: stop and tell me before going on.

### Step 2. Create and replace the files

Go through Part 7 in order. For each file, open it in VS Code (or create it), select
everything, paste the full text from this guide, and save. Five files are **new**:
`src/emole/pipeline/__init__.py`, `tests/test_followup.py`, `tests/test_check_providers.py`,
`docs/evidence/step2/SCORES.md`, and this guide itself, saved as `docs/steps/step2_closeout.md`.

For `docs/steps/step2.md`, download the file sent with this guide and replace yours with
it. The only change is the dated note at the top (shown in Part 7 so you can see it).

Why full files: you can compare with Git afterwards (`git diff`) and see every change.

### Step 3. Run the tests and the code checks

No new libraries are needed, so there is nothing to install.

```powershell
pytest
ruff check .
python scripts/check_no_secrets.py --all
```

Expected: `172 passed`, `All checks passed!`, and no `BLOCKED` line. The secrets test now
passes even with your real keys in `.env`, because it scans only the files Git could
commit.

Then the company-name check. Replace each `<name1>` ... `<name5>` with the five names you
know must never appear (I do not write them, even here):

```powershell
git grep -n -i -E "<name1>|<name2>|<name3>|<name4>|<name5>"
```

Expected: no output at all.

### Step 4. Two quick checks on your laptop

```powershell
python scripts/check_providers.py
```

Expected: both keys "key set"; `openai/gpt-oss-120b`, `openai/gpt-oss-20b` and
`qwen/qwen3.8-27b` WORKS (or BUSY if you have just used them), with Groq's limits; both
Flash-Lite models WORKS.

Then the chat, to see the new warm-up (local mode, Ollama running). If your `.env` has an
`EMOLE_PROVIDER_CHAIN` line with a value, empty it first: it replaces the local chain too
(E-78).

```powershell
python scripts/chat.py
```

Expected: the welcome, then "Loading the local model before your first question ...", the
`[speed] model loaded ...` line, then "Ready." and only then `You:`. Ask "What is the latest
life expectancy in Ghana?", then "and Kenya?", then "Who are you?". The last one should show
`no model call (answered in code)` in its `[speed]` line. Type `exit`.

### Step 5. A short re-run with real models

The engine changed, so two smoke runs and the forced failure are worth repeating. They are
the "after" picture of this close-out (Step 3 does the full measuring).

```powershell
python scripts/smoke_test.py --chain ollama:qwen2.5:7b-instruct --label ollama_closeout
python scripts/smoke_test.py --chain groq:openai/gpt-oss-120b --label groq_closeout --pause 60
python scripts/smoke_test.py --chain "groq:no-such-model,gemini:gemini-3.5-flash-lite" --label forced_closeout --only 1
```

The Groq run takes about 15 minutes because of the pauses, and uses about 73,000 of the
200,000 Groq tokens of the day. Gemini is optional this time; if you want to check the
follow-up on 3.1 Flash-Lite as well, `--chain gemini:gemini-3.1-flash-lite --label gemini31_closeout --only 9`
asks the first nine questions.

What to look for:
- **Ollama Q8:** "Understood as: What is the latest life expectancy in Kenya?" and 63.6 years. If it still merges, the SQL now gets sent back (`repaired`) or the answer says it could not build a query; either way, no DR Congo number.
- **Groq Q13:** no "increased" for the passenger fall.
- **Q14 on both:** the answer ends with "These figures show how the measures moved side by side; they cannot show that one caused the other."
- **Q9 on both:** `no model call (answered in code)`.
- **Forced:** a `FAILED after ...` part for `groq:no-such-model`, then Gemini's answer.

Then copy the three new reports into the evidence folder:

```powershell
New-Item -ItemType Directory -Force docs\evidence\step2\closeout
Copy-Item logs\smoke_ollama_closeout_*.md, logs\smoke_groq_closeout_*.md, logs\smoke_forced_closeout_*.md docs\evidence\step2\closeout\
```

Read each one before committing it: it must hold answers and timings only, never a key.

### Step 6. Commit in small, clear pieces

Each commit is one kind of change, so the history explains itself. The pre-commit hook
runs the secrets check on every commit (the `.venv` must be active).

```powershell
git add src/emole/pipeline/__init__.py
git commit -m "fix: add the missing pipeline package file"

git add src/emole/config.py src/emole/pipeline/llm.py tests/test_llm.py .env.example
git commit -m "fix: handle gpt-oss reasoning, empty replies and failed calls in the provider chain"

git add src/emole/pipeline/followup.py src/emole/pipeline/engine.py src/emole/pipeline/chatbot.py tests/test_followup.py tests/test_engine.py
git commit -m "fix: follow-ups use the last question, fail visibly, and skip identity questions"

git add src/emole/pipeline/checks.py src/emole/pipeline/responder.py src/emole/pipeline/notes.py tests/test_checks.py tests/test_responder.py
git commit -m "fix: refuse joins, check direction words, tidy sentences, add the cause note"

git add scripts/smoke_test.py scripts/speed_check.py scripts/check_providers.py tests/test_check_providers.py tests/test_secrets.py
git commit -m "chore: scripts for gpt-oss and the secrets test scoped to what Git can commit"

git add docs/
git commit -m "docs: step 2 close-out: scores, provider facts, decisions and posts"

git push
```

### Step 7. Pull request, CI, merge, tag

1. On GitHub, open a pull request from `step-02b-closeout` into `main`. Title:
   `Step 2 close-out: real models scored, gpt-oss handled, fixes for Step 3`.
2. Wait for CI to go green (secrets scan, ruff, 172 tests).
3. Choose **Squash and merge** (section 8 of the state file).
4. Then tag the merged `main`:

```powershell
git switch main
git pull
git tag -a v0.2.1-step2 -m "Step 2 close-out"
git push origin v0.2.1-step2
```

Why a tag: Step 3 measures exactly this code, and the tag is how its report will name it.

---

## Part 6. What I need from you

1. **The three re-run reports** from Step 5 (or a note that a run was skipped).
2. **The 2.4 seconds:** your message says the laptop took 134.7 s to warm up and then
   2.4 s once loaded. Which step did the 2.4 s time: one question, one model call, or the
   second warm-up? PL-031 says "to confirm" until you tell me.
3. **The terminal text file**, if it holds anything the reports do not (it did not arrive).
4. **Q-17, when you are ready (it can wait for Step 3):** may a ranking answer be a bullet
   list, or should every answer be plain sentences? And roughly how long may an answer be?

Then send the Step 3 bundle after `v0.2.1-step2` is tagged. I have not started Step 3.

---

## Part 7. Every new or changed file, in full

### 7.1 `src/emole/pipeline/__init__.py`

**New file.**

What changed:
- One line: makes the folder a regular Python package, like `emole/` and `emole/data/`. It was in the Step 2 guide (8.6) but not in the repository. Nothing broke without it (Python treated the folder as a namespace package), but it should be there..

```python
"""Emolé's engine (Step 2): question in, checked answer out. The front door is engine.ask()."""
```

### 7.2 `.env.example`

**Replace the whole file.**

What changed:
- The Step 2 lines that never reached Git: `EMOLE_PROVIDER_CHAIN` and `OLLAMA_HOST`.
- Says plainly that a chain in `.env` replaces the mode's default in every mode (E-78); example uses `groq:openai/gpt-oss-120b`.
- New optional `EMOLE_REASONING_EFFORT` line, empty (E-81).
- Points to `python scripts/check_providers.py`.

```text
# .env.example: a template. Copy it to .env and fill in YOUR values there.
#   PowerShell:  Copy-Item .env.example .env
# .env is git-ignored, so keys never reach GitHub. Never paste a key into a chat.
#
# Step 1 needs NO keys. The lines below are used from Step 2 onwards.

# local | team | public   (Context 6.2)
EMOLE_MODE=local

# Free hosted models (Step 2). Create keys in the Groq console and Google AI Studio,
# then paste each one after its "=" with no spaces and no quotes.
# Check that each key works, and which models it can use, with:
#   python scripts/check_providers.py
GROQ_API_KEY=
GEMINI_API_KEY=
OPENROUTER_API_KEY=

# Optional: which models answer, in order (provider:model, separated by commas).
# IMPORTANT: when this line has a value, it REPLACES the mode's default chain in EVERY
# mode (local, team and public). Leave it empty to use the default for the mode
# (local: Ollama on your laptop; public: Groq gpt-oss-120b, then Gemini 3.5 and 3.1 Flash-Lite).
# Example: EMOLE_PROVIDER_CHAIN=groq:openai/gpt-oss-120b,gemini:gemini-3.5-flash-lite
EMOLE_PROVIDER_CHAIN=

# Optional: how hard a reasoning model thinks, per provider:model (Step 3 measures this).
# Empty = nothing is sent and each model uses its own default.
# Example: EMOLE_REASONING_EFFORT=groq:openai/gpt-oss-120b=low
EMOLE_REASONING_EFFORT=

# Optional: where Ollama listens (default http://127.0.0.1:11434)
OLLAMA_HOST=

# Signs the website's cookies (Step 4). Make one with:
#   python -c "import secrets; print(secrets.token_hex(32))"
SESSION_SECRET=
```

### 7.3 `src/emole/config.py`

**Replace the whole file.**

What changed:
- `PROVIDERS` gains `token_param`: Groq `max_completion_tokens`, Gemini and OpenRouter `max_tokens` (E-80).
- The chain comment says `EMOLE_PROVIDER_CHAIN` replaces the default in every mode (E-78).
- New `REASONING_EFFORT` (empty by default) and `_read_efforts`, read from `EMOLE_REASONING_EFFORT` in `.env` (E-81).
- The comment above `HOSTED_MIN_TOKENS` now covers gpt-oss and says why 2,048 is not raised (E-79).
- `MAX_HISTORY_TURNS` comment: follow-ups read only the last question (E-83). Your gpt-oss chain line is kept as you wrote it.

```python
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
# Step 3's evaluation decides the final order (accuracy first, then speed; E-12).
DEFAULT_CHAINS = {
    "local": [f"ollama:{OLLAMA_MODEL}"],
    "team": [f"ollama:{OLLAMA_MODEL}"],
    "public": ["groq:openai/gpt-oss-120b",
               "gemini:gemini-3.5-flash-lite",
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
RANKING_LIMIT = 10            # "top countries" without a number means the top 10
MAX_HISTORY_TURNS = 3         # earlier questions a chat keeps (follow-ups read only the last one, E-83)
SHOW_SQL = True               # show the SQL in the terminal chat
LOG_QUERIES = True            # save question, SQL, timing and provider (never result rows)
CHART_DIR = PROJECT_ROOT / "charts"          # git-ignored
LABEL_UNIT_MODE = "per_value"                # chart labels: 950, 54.3k, 1.2M ...
LABEL_DECIMALS = 1
```

### 7.4 `src/emole/pipeline/llm.py`

**Replace the whole file.**

What changed:
- Docstring: the empty-reply rule and the reasoning-model rule (only `message.content`, never the thinking).
- `ProviderError` has a third kind, `skip`: no rest, the next provider answers at once (E-79).
- `_send_openai`: the cap under each provider's `token_param`; `reasoning_effort` only when set; `<think>` blocks removed; empty content with `finish_reason` "length" gets its own message; thinking tokens recorded when reported.
- `chat`: every failed call is recorded; `skip` does not rest the provider (E-82).
- `summary` prints `FAILED after Ns (reason)` and `thinking N`; `last_provider` ignores failed calls.
- `describe_chain` docstring example uses gpt-oss.

```python
"""llm.py: the ONE place that talks to a language model, through a chain of providers.

Every other file calls chat(messages, ...) and gets text back. Which model answers is
decided here, from the provider chain (config.PROVIDER_CHAIN, or the mode's default):

  local / team mode:  ollama:qwen2.5:7b-instruct          (your laptop)
  public mode:        groq:...  ->  gemini:...  ->  gemini:...  (free hosted models)

How the chain works, in plain words:
  1. Try the first provider that is not "resting" after an error. Resting providers are
     tried last instead of never, so a single-provider chain (local Ollama) is retried as
     soon as you fix the problem, and a demo with every provider resting still tries.
  2. If it says "too many requests" (HTTP 429), is out of daily quota, is too slow, or
     its server fails, mark it cooling down for a minute and try the next one.
  3. If its key is wrong or the model name does not exist, mark it cooling down for
     ten minutes (it will not fix itself) and print one warning naming the provider
     and the error number, never the key.
  4. If it answers but the answer is empty (a reasoning model can spend its whole output
     cap thinking), try the next provider at once WITHOUT resting this one: the next
     question may be fine (decision E-79).
  5. If every provider fails, raise AllProvidersBusy. Step 4's website turns that into
     the polite "the demo is full today" message.

Reasoning models (Groq's openai/gpt-oss-120b, Gemini 3.x): only message.content, the final
answer, is ever used. Groq returns gpt-oss's thinking in a separate "reasoning" field that
this file never reads; a <think>...</think> block (the "raw" style some other models use)
is cut out as well, so thinking can never reach an answer.

Every call is recorded (provider, model, tokens read and written, seconds), and so is
every FAILED call, so the terminal's "[speed]" line shows where time went even when a
provider timed out (decision E-82). The question log can say who answered.
"""
import os
import re
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass

from emole import config

# Which file made the call -> a friendly step name for the timing report.
_ROLES = {"nl_to_sql": "SQL", "responder": "answer", "followup": "follow-up"}

CALLS = deque(maxlen=500)          # the most recent calls, newest last
_counter = 0
_lock = threading.Lock()
_cooldown = {}                     # "provider:model" -> time.time() when it may be tried again
_warned = set()
_clients = {}


class ProviderError(Exception):
    """One provider failed. kind: 'busy' (rest a minute), 'broken' (rest ten minutes: fix the
    settings) or 'skip' (no rest: only this answer failed, for example an empty reply)."""

    def __init__(self, message: str, kind: str = "busy", retry_after: float = None):
        super().__init__(message)
        self.kind = kind
        self.retry_after = retry_after


class AllProvidersBusy(RuntimeError):
    """Every provider in the chain failed or is cooling down."""

    def __init__(self, attempts: list):
        self.attempts = attempts
        detail = "; ".join(f"{a['provider']}: {a['error']}" for a in attempts) or "no provider configured"
        super().__init__(f"No model could answer right now ({detail}).")


class MissingKey(ProviderError):
    def __init__(self, provider: str, key_env: str):
        super().__init__(f"{key_env} is not set in .env (needed for {provider})", kind="broken")


@dataclass
class Link:
    provider: str
    model: str

    @property
    def name(self) -> str:
        return f"{self.provider}:{self.model}"


# ---------------------------------------------------------------------------
# THE CHAIN
# ---------------------------------------------------------------------------
def chain() -> list:
    """The providers to try, in order, as Link objects."""
    if config.EMOLE_MODE not in config.MODES:
        raise ValueError(f"EMOLE_MODE must be one of {', '.join(config.MODES)}, not {config.EMOLE_MODE!r}")
    entries = config.PROVIDER_CHAIN or config.DEFAULT_CHAINS[config.EMOLE_MODE]
    links = []
    for entry in entries:
        provider, _, model = entry.partition(":")
        provider, model = provider.strip().lower(), model.strip()
        if provider not in config.PROVIDERS or not model:
            raise ValueError(f"Provider chain entry {entry!r} must look like 'groq:<model name>'. "
                             f"Known providers: {', '.join(config.PROVIDERS)}")
        links.append(Link(provider, model))
    return links


def describe_chain() -> str:
    """'groq:openai/gpt-oss-120b (key set) -> gemini:... (KEY MISSING in .env)', never the key."""
    parts = []
    for link in chain():
        spec = config.PROVIDERS[link.provider]
        status = ""
        if spec.get("key_env"):
            status = " (key set)" if os.environ.get(spec["key_env"]) else " (KEY MISSING in .env)"
        wait = _cooldown.get(link.name, 0) - time.time()
        if wait > 0:
            status += f" (resting {wait:.0f}s)"
        parts.append(link.name + status)
    return " -> ".join(parts)


def reset_cooldowns() -> None:
    _cooldown.clear()


# ---------------------------------------------------------------------------
# SENDERS: one per kind of provider. Each returns (text, usage dict).
# ---------------------------------------------------------------------------
def _send_ollama(link, messages, temperature, max_tokens, stop):
    import ollama
    spec = config.PROVIDERS[link.provider]
    client = _clients.get("ollama")
    if client is None:
        client = _clients["ollama"] = ollama.Client(host=spec["host"], timeout=config.LLM_TIMEOUT_SEC)
    options = {"temperature": temperature, "num_ctx": config.LLM_NUM_CTX}
    if max_tokens:
        options["num_predict"] = max_tokens
    if stop:
        options["stop"] = stop
    if config.LLM_NUM_THREAD:
        options["num_thread"] = config.LLM_NUM_THREAD
    extra = {"think": False} if link.model.startswith("qwen3") else {}
    try:
        resp = client.chat(model=link.model, messages=messages, options=options,
                           keep_alive=config.LLM_KEEP_ALIVE, **extra)
    except Exception as e:
        text = str(e).lower()
        if "timed out" in text or "timeout" in type(e).__name__.lower():
            raise ProviderError(f"took longer than {config.LLM_TIMEOUT_SEC}s") from e
        if "not found" in text and "model" in text:
            raise ProviderError(f"model {link.model} is not pulled (run: ollama pull {link.model})",
                                kind="broken") from e
        if "connect" in text or "refused" in text:
            raise ProviderError("Ollama is not running (start the Ollama app)") from e
        raise ProviderError(f"{type(e).__name__}: {str(e)[:120]}") from e

    def field(name):
        try:
            return resp[name]
        except Exception:
            return getattr(resp, name, None)

    ns = lambda v: round((v or 0) / 1e9, 2)          # noqa: E731  (Ollama reports nanoseconds)
    usage = {"prompt_tokens": field("prompt_eval_count") or 0, "reply_tokens": field("eval_count") or 0,
             "load_s": ns(field("load_duration")), "prompt_s": ns(field("prompt_eval_duration")),
             "reply_s": ns(field("eval_duration"))}
    return field("message")["content"].strip(), usage


THINK = re.compile(r"<think>.*?</think>", re.S | re.I)


def _send_openai(link, messages, temperature, max_tokens, stop):
    import openai
    spec = config.PROVIDERS[link.provider]
    key = os.environ.get(spec["key_env"], "").strip()
    if not key:
        raise MissingKey(link.provider, spec["key_env"])
    client = _clients.get(link.provider)
    if client is None:
        client = _clients[link.provider] = openai.OpenAI(
            api_key=key, base_url=spec["base_url"], timeout=config.HOSTED_TIMEOUT_SEC,
            max_retries=0)                       # the chain decides what to do next, not the client
    kwargs = {"model": link.model, "messages": messages}
    if spec.get("temperature", True):
        kwargs["temperature"] = temperature
    if max_tokens:
        kwargs[spec.get("token_param", "max_tokens")] = max(max_tokens, config.HOSTED_MIN_TOKENS)
    if stop:
        kwargs["stop"] = stop
    effort = config.REASONING_EFFORT.get(link.name)
    if effort:                                    # sent only when set (decision E-81)
        kwargs["reasoning_effort"] = effort
    try:
        resp = client.chat.completions.create(**kwargs)
    except openai.RateLimitError as e:          # 429: too many requests, or out of quota
        raise ProviderError("too many requests or out of free quota (429)",
                            retry_after=_retry_after(e)) from e
    except (openai.APITimeoutError, openai.APIConnectionError) as e:
        raise ProviderError(f"no answer within {config.HOSTED_TIMEOUT_SEC}s or no connection") from e
    except openai.InternalServerError as e:
        raise ProviderError(f"server error ({e.status_code})") from e
    except (openai.AuthenticationError, openai.PermissionDeniedError) as e:
        raise ProviderError(f"key refused ({e.status_code}): check {spec['key_env']} in .env",
                            kind="broken") from e
    except openai.NotFoundError as e:
        raise ProviderError(f"model {link.model!r} not found (404)", kind="broken") from e
    except openai.APIStatusError as e:          # 400 and other refusals
        raise ProviderError(f"request refused ({e.status_code})", kind="broken") from e
    choice = resp.choices[0] if resp.choices else None
    content = (getattr(choice.message, "content", None) or "") if choice else ""
    text = THINK.sub("", content).strip()       # only the final answer; never any thinking
    u = resp.usage
    written = getattr(u, "completion_tokens", 0) or 0
    if not text:
        if choice is not None and getattr(choice, "finish_reason", None) == "length":
            raise ProviderError(f"used its whole output cap ({written:,} tokens) thinking and "
                                "wrote no answer", kind="skip")
        raise ProviderError("empty reply", kind="skip")
    details = getattr(u, "completion_tokens_details", None)
    usage = {"prompt_tokens": getattr(u, "prompt_tokens", 0) or 0, "reply_tokens": written,
             "thinking_tokens": getattr(details, "reasoning_tokens", 0) or 0}
    return text, usage


def _retry_after(error) -> float:
    try:
        return float(error.response.headers.get("retry-after"))
    except Exception:
        return None


SENDERS = {"ollama": _send_ollama, "openai": _send_openai}


# ---------------------------------------------------------------------------
# THE ONE FUNCTION EVERYTHING CALLS
# ---------------------------------------------------------------------------
def chat(messages, temperature=0.0, max_tokens=None, stop=None, role=None) -> str:
    """Send messages to the first provider that answers. Returns the reply text.
    Raises AllProvidersBusy when nobody could answer."""
    if role is None:                              # name the step after the file that called us
        caller = sys._getframe(1).f_globals.get("__name__", "")
        role = _ROLES.get(caller.rsplit(".", 1)[-1], caller.rsplit(".", 1)[-1] or "model")
    attempts = []
    now = time.time()
    links = chain()
    links = ([lk for lk in links if _cooldown.get(lk.name, 0) <= now]          # ready first,
             + [lk for lk in links if _cooldown.get(lk.name, 0) > now])        # resting last
    for link in links:
        sender = SENDERS[config.PROVIDERS[link.provider]["kind"]]
        t0 = time.time()
        try:
            text, usage = sender(link, messages, temperature, max_tokens, stop)
        except ProviderError as e:
            if e.kind != "skip":
                rest = config.ERROR_COOLDOWN_SEC if e.kind == "broken" else (
                    e.retry_after or config.RATE_LIMIT_COOLDOWN_SEC)
                _cooldown[link.name] = time.time() + rest
            attempts.append({"provider": link.name, "error": str(e)})
            _record(role, link, {}, time.time() - t0, [], failed=str(e))
            if e.kind == "broken" and link.name not in _warned:
                _warned.add(link.name)
                print(f"[providers] {link.name} skipped: {e}", file=sys.stderr)
            continue
        _record(role, link, usage, time.time() - t0, attempts)
        return text
    raise AllProvidersBusy(attempts)


def _record(role, link, usage, wall, attempts, failed=None):
    global _counter
    entry = {"role": role, "provider": link.provider, "model": link.model,
             "thread": threading.get_ident(), "wall_s": round(wall, 2),
             "prompt_tokens": usage.get("prompt_tokens", 0), "reply_tokens": usage.get("reply_tokens", 0),
             "thinking_tokens": usage.get("thinking_tokens", 0),
             "load_s": usage.get("load_s", 0), "prompt_s": usage.get("prompt_s", 0),
             "reply_s": usage.get("reply_s", 0), "skipped": [a["provider"] for a in attempts],
             "failed": failed}
    with _lock:
        _counter += 1
        entry["n"] = _counter
        CALLS.append(entry)
    if link.provider == "ollama" and entry["prompt_tokens"] >= config.LLM_NUM_CTX * 0.85:
        print(f"[speed] WARNING: the {role} prompt used {entry['prompt_tokens']:,} of "
              f"{config.LLM_NUM_CTX:,} context tokens. Raise LLM_NUM_CTX in config.py.")


def mark() -> int:
    """A bookmark: calls made after this number belong to the current question."""
    with _lock:
        return _counter


def calls_since(bookmark: int, this_thread_only: bool = True) -> list:
    me = threading.get_ident()
    with _lock:
        return [c for c in CALLS if c["n"] > bookmark and (not this_thread_only or c["thread"] == me)]


def summary(calls: list, total_s: float) -> str:
    """[speed] 3.1s total | SQL groq:openai/gpt-oss-120b 1.2s (read 4,957, wrote 101) | ...
    A failed call shows as: follow-up gemini:gemini-3.1-flash-lite FAILED after 30.0s (reason)."""
    parts, model_s = [], 0.0
    for c in calls:
        model_s += c["wall_s"]
        name = f"{c['role']} {c['provider']}:{c['model']}"
        if c.get("failed"):
            parts.append(f"{name} FAILED after {c['wall_s']}s ({c['failed']})")
            continue
        load = f", LOADING {c['load_s']}s" if c.get("load_s", 0) >= 1 else ""
        think = f", thinking {c['thinking_tokens']:,}" if c.get("thinking_tokens") else ""
        skipped = f", after skipping {', '.join(c['skipped'])}" if c["skipped"] else ""
        parts.append(f"{name} {c['wall_s']}s (read {c['prompt_tokens']:,}, wrote "
                     f"{c['reply_tokens']:,}{think}{load}{skipped})")
    if not calls:
        parts.append("no model call (answered in code)")
    other = max(total_s - model_s, 0)
    return f"[speed] {total_s:.1f}s total | " + " | ".join(parts) + f" | other {other:.1f}s"


def last_provider(calls: list) -> str:
    """Which provider wrote the SQL (or the last call that worked), for the log."""
    ok = [c for c in calls if not c.get("failed")]
    sql = [c for c in ok if c["role"] == "SQL"]
    c = (sql or ok or [None])[-1]
    return f"{c['provider']}:{c['model']}" if c else ""


def warm_up(background: bool = True) -> None:
    """Ollama only: load the model and read the long SQL prompt once at start, so the
    first real question is fast. The SQL prompt goes LAST, so it stays in Ollama's memory."""
    if not config.LLM_WARM_UP or not any(link.provider == "ollama" for link in chain()):
        return

    def run():
        t0 = time.time()
        try:
            from emole.pipeline.prompts import build_answer_messages, build_sql_messages
            chat(build_answer_messages("How many people live in Nigeria?", " population\n1"),
                 max_tokens=1, role="warm-up answer")
            chat(build_sql_messages("How many people live in Nigeria?", "NAME HINTS: none"),
                 max_tokens=1, role="warm-up SQL")
            print(f"[speed] model loaded and SQL prompt read in {time.time() - t0:.1f}s")
        except Exception as e:                    # never stop the program over a warm-up
            print(f"[speed] warm-up skipped ({e})")
    if background:
        threading.Thread(target=run, daemon=True).start()
    else:
        run()
```

### 7.5 `src/emole/pipeline/followup.py`

**Replace the whole file.**

What changed:
- The rewrite sees only the last earlier question (E-83).
- New `RewriteFailed` and `unclear_reply`: if the rewrite call fails and the message names no measure, the engine asks for the full question.
- No longer imports `config`.

```python
"""followup.py: understand follow-up questions in the same chat.

  "What was Nigeria's GDP growth in 2020?"   ->  answered
  "and Ghana?"                               ->  rewritten as
  "What was Ghana's GDP growth in 2020?"

The rewritten question is shown to the user ("Understood as: ..."), so nothing is hidden.
To keep it fast and safe:
- Only messages that LOOK like follow-ups are rewritten (short, or starting with
  "and", "what about", "same for", or pointing back with "that", "those", "it").
- The model sees only the LAST earlier question. Earlier questions are stored already
  rewritten, so the last one carries everything a follow-up needs. Showing more let a
  small model merge two old questions into one (Step 2 smoke run, decision E-83).
- The rewrite may only use numbers (years, amounts) that appear in the message or in
  the earlier question. A new number means the model made something up, so the
  original message is kept.
- If the rewrite call fails (every model busy or too slow) and the message cannot stand
  on its own (it names no measure, like "and Kenya?"), Emolé says so and asks for the
  full question, instead of guessing what "and Kenya?" meant (decision E-83).
"""
import re

from emole.pipeline import llm
from emole.pipeline.columns import columns_in
from emole.pipeline.prompts import build_followup_messages

CUES = re.compile(
    r"^\s*(and|but|also|so|now|then|what about|how about|what of|same for|same but|only|instead|"
    r"add|remove|drop|compare (it|that|them)|make it|show (it|that|them)|in \d{4}|for \d{4})\b"
    r"|\b(it|that|those|these|them|same|previous|above|instead|again|as well|too)\b",
    re.IGNORECASE)
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")


class RewriteFailed(Exception):
    """The follow-up could not be rewritten, and the message does not stand on its own."""


def looks_like_followup(question: str) -> bool:
    return bool(CUES.search(question)) or len(question.split()) <= 4


def unclear_reply(question: str) -> str:
    return (f'I couldn\'t link "{question}" to your earlier question just now (no model answered in '
            "time). Please ask it as a full question, naming the measure, the place and the year.")


def resolve(question: str, history: list) -> str:
    """history: earlier questions in this chat, oldest first (already resolved).
    Returns the full question. Raises RewriteFailed when the rewrite call failed and the
    message names no measure, so the engine can ask for the full question."""
    if not history or not looks_like_followup(question):
        return question
    earlier = history[-1:]
    try:
        out = llm.chat(build_followup_messages(earlier, question), temperature=0.0, max_tokens=80)
    except Exception as e:
        if not columns_in(question):
            raise RewriteFailed(str(e)) from e
        return question
    out = out.strip().strip('"').strip()
    if not out or len(out) > 300 or "\n" in out or "SELECT" in out.upper():
        return question
    allowed = set(NUM.findall(question + " " + " ".join(earlier)))
    if any(n not in allowed for n in NUM.findall(out)):      # invented a number: do not trust it
        return question
    return out
```

### 7.6 `src/emole/pipeline/engine.py`

**Replace the whole file.**

What changed:
- Identity, greetings and opinion requests are answered before the follow-up step (E-84); thanks stays after it.
- A failed follow-up rewrite returns kind `unclear` with the plain reply (E-83).
- The steps in the docstring list the no-joins check and the cause note.
- In local mode the busy message names Ollama only when Ollama is in the chain (E-78).

```python
"""engine.py: Emolé's ONE front door: ask(question, history) -> answer.

The terminal chat, the evaluator (Step 3) and the website (Step 4) all call this same
function, so a fix here helps everywhere and test scores measure what users get.

The steps, in order:
  0. Quick chat    greetings, "who are you" and requests for opinions are answered by code
                   first, so they never cost a follow-up call (decision E-84).
  1. Follow-up     "and Ghana?" is rewritten into a full question from the chat history
                   (shown as "Understood as: ..."). If that fails and the message cannot
                   stand alone, Emolé asks for the full question (kind 'unclear', E-83).
                   Thanks ("great, and Kenya") is checked after this step, as before.
  2. Guards        no model call when we already know the answer is "no":
                     - a place name that matches nothing       -> "I don't recognise ..."
                     - a year outside every measure's years     -> "The latest for X is YEAR"
  3. Write SQL     the model gets the question plus NAME HINTS (exact codes from names.py)
                   and writes ONE query, or NO_SQL for chat.
  4. Check + run   code checks the SQL (checks.py): names, group maths, per person, and
                   one table with no joins. Certain problems are fixed instantly
                   in code; anything else goes back to the model ONCE with the reason.
                   Hard checks must pass; soft checks only ask while a repair is left.
                   The query then runs read-only (executor.py).
  5. Empty guard   no rows, or only empty values -> "I found no matching data" + the years
                   each measure really has.
  6. Text or chart decided by the question's words and the result's shape.
  7. Sentence      quick fixed sentence, or the model's sentence after its checks
                   (responder.py), then the notes added by CODE: group coverage, the
                   aviation caveat, the latest-year note and, for cause questions, the
                   "side by side, not cause" note (notes.py).
"""
import re
import time

from emole import config
from emole.pipeline import (
    catalog,
    checks,
    executor,
    followup,
    llm,
    names,
    nl_to_sql,
    notes,
    query_log,
    responder,
    visualizer,
)
from emole.pipeline.columns import COLUMNS, columns_in

YEAR = re.compile(r"\b(19\d{2}|20\d{2})\b")
BUSY_TEXT = ("I'm getting a lot of questions right now and every model I use is busy. Please try "
             "again in a minute.")


def _blank(df) -> bool:
    return df is None or len(df) == 0 or bool(df.isna().all().all())


def year_guard(question: str):
    """A reply (no model call) when the question asks only for years no measure has."""
    years = sorted({int(y) for y in YEAR.findall(question)})
    if not years:
        return None
    facts = catalog.get_facts()
    if all(y < facts["year_min"] or y > facts["year_max"] for y in years):
        return (f"I have data from {facts['year_min']} to {facts['year_max']} only, so I can't answer "
                f"for {', '.join(map(str, years))}.")
    cols = columns_in(question)
    if not cols:
        return None
    out = []
    for c in cols:
        meta = catalog.column(c)
        if all(y > meta["latest_year"] or y < meta["first_year"] for y in years):
            label = COLUMNS[c]["label"]
            out.append(f"The latest year I have for {label} is {meta['latest_year']} "
                       f"(the data runs from {meta['first_year']}).")
    if out and len(out) == len(cols):
        return " ".join(out) + " Ask me for that year instead?"
    return None


def ask(question: str, history: list = None, phrase: bool = True, log: bool = True,
        save_chart_files: bool = True) -> dict:
    """Answer one question. history = earlier questions in this chat, oldest first.
    phrase=False skips the sentence and the chart (the evaluator only needs the SQL and the rows).

    Returns a dict: kind ('text' | 'chart' | 'chat' | 'no_data' | 'unknown_name' | 'unclear' |
    'busy' | 'error'),
    text, sql, df, chart, notes, resolved, repaired, fixed_in_code, grounded, provider, seconds."""
    t0 = time.time()
    bookmark = llm.mark()
    original = question
    out = {"question": original, "resolved": None, "kind": "error", "text": "", "sql": None, "df": None,
           "chart": None, "notes": [], "repaired": False, "fixed_in_code": [], "checks": [],
           "grounded": None, "provider": "", "seconds": 0.0}

    def finish():
        calls = llm.calls_since(bookmark)
        out["seconds"] = round(time.time() - t0, 2)
        out["provider"] = llm.last_provider(calls)
        out["tokens"] = {"prompt": sum(c["prompt_tokens"] for c in calls),
                         "reply": sum(c["reply_tokens"] for c in calls)}
        out["speed"] = llm.summary(calls, out["seconds"])
        if log:
            query_log.write({k: out[k] for k in ("question", "resolved", "kind", "sql", "repaired",
                                                  "fixed_in_code", "checks", "grounded", "provider",
                                                  "tokens", "seconds")} | {"mode": config.EMOLE_MODE})
        return out

    try:
        # 0. Greetings, "who are you", opinions: code answers, before any model call
        if responder.is_identity_or_greeting(question):
            out["kind"], out["text"] = "chat", responder.chat_answer(question)
            return finish()

        # 1. Follow-up -> full question
        try:
            question = followup.resolve(question, history or [])
        except followup.RewriteFailed as e:
            out["kind"], out["text"] = "unclear", followup.unclear_reply(original)
            out["checks"].append(f"follow-up rewrite failed: {e}")
            return finish()
        if question != original:
            out["resolved"] = question

        # Thanks and the rest of the quick chat
        if responder.is_quick_chat(question):
            out["kind"], out["text"] = "chat", responder.chat_answer(question)
            return finish()

        # 2. Guards
        res = names.resolve(question)
        if res.unknown:
            out["kind"], out["text"] = "unknown_name", names.unknown_reply(res)
            return finish()
        guard = year_guard(question)
        if guard:
            out["kind"], out["text"] = "no_data", guard
            return finish()

        # 3. Write SQL
        hints = names.hints_text(res)
        sql = nl_to_sql.generate_sql(question, hints)
        out["sql"] = sql
        if sql == "NO_SQL":
            out["kind"] = "chat"
            out["text"] = responder.chat_answer(question) if phrase else ""
            return finish()

        # 4. Check, fix, run, repair
        df, shown = None, ""
        for attempt in range(config.SQL_REPAIR_ATTEMPTS + 1):
            last = attempt >= config.SQL_REPAIR_ATTEMPTS
            out["sql"], fixed = checks.apply_instant_fixes(question, out["sql"])
            out["fixed_in_code"] += [f for f in fixed if f not in out["fixed_in_code"]]
            problem = checks.hard_problem(question, res, out["sql"])
            if not problem and not last:
                problem = checks.soft_problem(question, out["sql"])
            shown = problem or ""
            if not problem:
                try:
                    df = executor.run_sql(out["sql"])
                    break
                except Exception as e:
                    shown = str(e).splitlines()[0][:300]
                    problem = shown
            out["checks"].append(shown)
            if attempt < config.SQL_REPAIR_ATTEMPTS:
                out["sql"] = nl_to_sql.repair_sql(question, hints, out["sql"], problem)
                out["repaired"] = True
                if out["sql"] == "NO_SQL":
                    break
        if df is None:
            out["text"] = ("I couldn't turn that into a working query. Try naming the country or "
                           f"group, the measure and the year. (Last problem: {shown})")
            return finish()
        out["df"] = df

        # 5. Empty guard
        used = checks.metric_columns(out["sql"])
        if _blank(df):
            out["kind"] = "no_data"
            cover = " ".join(catalog.coverage_sentence(c) for c in used[:3])
            out["text"] = ("I found no matching data for that. " + cover).strip()
            return finish()
        out["notes"] = notes.all_notes(question, out["sql"], df, res)
        if df.attrs.get("truncated"):
            out["notes"].append(f"Showing the first {executor.MAX_ROWS:,} rows only.")
        if not phrase:
            out["kind"] = visualizer.decide_output(question, df)
            return finish()

        # 6. Text or chart, 7. sentence
        out["kind"] = visualizer.decide_output(question, df)
        reply = responder.answer(question, df)
        out["grounded"] = reply["grounded"]
        text = reply["text"]
        if out["kind"] == "chart":
            out["chart"] = visualizer.build_chart(question, df, save_files=save_chart_files)
            text += out["chart"]["note"]
        out["text"] = " ".join([text.strip()] + out["notes"]).strip()
        return finish()

    except llm.AllProvidersBusy as e:
        out["kind"] = "busy"
        if config.EMOLE_MODE == "public":
            out["text"] = BUSY_TEXT
        elif any(link.provider == "ollama" for link in llm.chain()):
            out["text"] = f"{e} Is Ollama running? Start the Ollama app and ask again."
        else:
            out["text"] = f"{e} Try again in a minute, or check the keys with /providers."
        out["checks"].append(str(e))
        return finish()
    except catalog.DatabaseOutOfDate as e:
        out["text"] = str(e)
        return finish()
```

### 7.7 `src/emole/pipeline/checks.py`

**Replace the whole file.**

What changed:
- New hard check `join_problem` (E-85), using DuckDB's `json_serialize_sql` to find JOIN and `FROM a, b`; it runs nothing. It runs first in `hard_problem`.
- Docstring lists the sixth check.

```python
"""checks.py: plain-code checks on the model's SQL before it runs, and instant fixes.

The model writes the SQL; code decides whether it is right for THIS question. Each
check returns None (fine) or a sentence saying what is wrong, written so the model
can fix it in one repair. Where the fix is certain, code makes it at once
("instant fix", no model call) and the fixed SQL must pass the same check again.

  names        every country and group named in the question is in the SQL    (hard)
  group maths  several countries combined into one value must use the column's
               group rule (SUM, pop_avg, gdp_avg, MEDIAN), never AVG()        (hard, fixed in code)
  per person   "per person" on a total (air passengers ...) must divide by
               population                                                     (hard, fixed in code)
  latest year  no year asked: never a year after the column's latest; rankings
               and groups use the broad-coverage year                         (soft, fixed in code)
  rankings     "which countries" must rank countries, not groups              (soft)
  no joins     one table, read once: no JOIN and no "FROM a, b". A join can attach
               one country's number to another country's name (decision E-04, made
               a check in E-85; found by DuckDB's own SQL parser)             (hard)

Hard checks must pass before the query runs. Soft checks only ask for a repair when a
repair attempt is still left, so they never block an answer.
"""
import json
import re

import duckdb

from emole.groupmath import RULE_FUNCTION
from emole.pipeline import catalog
from emole.pipeline.columns import AVIATION

AGG_FUNCS = ("sum", "avg", "mean", "median", "pop_avg", "gdp_avg")
YEAR_IN_TEXT = re.compile(r"\b(19[7-9]\d|20\d\d)\b")
TIME_WORDS = re.compile(r"\b(since|trend|trends|over time|over the years|history|historically|each year|"
                        r"every year|per year|by year|yearly|annual|change[ds]?|from|between|decade|"
                        r"years|ever|first)\b", re.I)
PER_PERSON = re.compile(r"\bper (person|capita|head|citizen|inhabitant|resident)\b|\bfor each person\b|"
                        r"\bper (1,?000|thousand|100|hundred|million) (people|persons|inhabitants)\b", re.I)
WHICH_COUNTRIES = re.compile(r"\b(which|what|top|bottom|rank|ranking|list)\b[^?]*\bcountr(y|ies)\b", re.I)
GROUPING = ("continent", "subregion", "wb_region", "income_group")


# ---------------------------------------------------------------------------
# small SQL readers (enough for the simple, one-table queries Emolé writes)
# ---------------------------------------------------------------------------
def _strip_strings(sql: str) -> str:
    return re.sub(r"'(?:[^']|'')*'", "''", sql)


def metric_columns(sql: str) -> list:
    cols = catalog.get_facts()["columns"]
    bare = _strip_strings(sql)
    return [c for c in cols if re.search(rf"\b{c}\b", bare)]


def aggregates(sql: str) -> list:
    """[(function, inner text, start, end)] for SUM/AVG/MEDIAN/pop_avg/gdp_avg calls."""
    out = []
    for m in re.finditer(rf"\b({'|'.join(AGG_FUNCS)})\s*\(", sql, re.I):
        depth, i = 1, m.end()
        while i < len(sql) and depth:
            depth += {"(": 1, ")": -1}.get(sql[i], 0)
            i += 1
        out.append((m.group(1), sql[m.end():i - 1].strip(), m.start(), i))
    return out


def _group_by(sql: str) -> str:
    m = re.search(r"\bgroup\s+by\b(.*?)(\border\s+by\b|\bhaving\b|\blimit\b|$)", sql, re.I | re.S)
    return m.group(1).lower() if m else ""


def single_country(sql: str) -> bool:
    """True when the query is about exactly one country (iso3 = 'NGA')."""
    codes = set(re.findall(r"\biso3\s*=\s*'([A-Z]{3})'", sql))
    in_lists = re.findall(r"\biso3\s+in\s*\(([^)]*)\)", sql, re.I)
    for lst in in_lists:
        codes |= set(re.findall(r"'([A-Z]{3})'", lst))
    return len(codes) == 1


def across_countries(sql: str) -> bool:
    """True when one result value combines SEVERAL countries (a group or world figure)."""
    aggs = [a for a in aggregates(sql) if metric_columns(a[1])]
    if not aggs:
        return False
    gb = _group_by(sql)
    if re.search(r"\b(country|iso3)\b", gb) or single_country(sql):
        return False
    return True


def _inner_column(inner: str):
    """'internet_users_pct' -> ('internet_users_pct', False);
    'air_passengers / population' -> ('air_passengers', True); anything else -> (None, False)."""
    inner = inner.strip().strip("()").strip()
    cols = catalog.get_facts()["columns"]
    if inner in cols:
        return inner, False
    m = re.fullmatch(r"(\w+)\s*/\s*population", inner)
    if m and m.group(1) in cols:
        return m.group(1), True
    return None, False


# ---------------------------------------------------------------------------
# NAMES (hard)
# ---------------------------------------------------------------------------
def names_problem(res, sql: str):
    missing = []
    for p in res.countries:
        if f"'{p.iso3}'" not in sql and p.name.lower() not in sql.lower():
            missing.append(f"{p.said} (iso3 = '{p.iso3}')")
    low = sql.lower()
    for p in res.groups:
        if p.column not in low:
            missing.append(f"{p.said} ({p.column})")
        elif isinstance(p.value, str) and f"'{p.value.lower()}'" not in low and "group by" not in low:
            missing.append(f"{p.said} ({p.column} = '{p.value}')")
    if missing:
        return ("The question names " + ", ".join(missing) + " but the SQL does not use it. "
                "Filter with the values in NAME HINTS.")
    return None


# ---------------------------------------------------------------------------
# GROUP MATHS (hard, fixed in code)
# ---------------------------------------------------------------------------
def _expected_function(inner: str):
    col, per_person = _inner_column(inner)
    if col is None:
        return None, None
    if per_person:
        return "pop_avg", col
    return RULE_FUNCTION[catalog.column(col)["rule"]], col


def group_maths_problem(sql: str):
    if not across_countries(sql):
        return None
    wrong = []
    for func, inner, _, _ in aggregates(sql):
        expected, col = _expected_function(inner)
        if expected and func.lower() != expected.lower():
            wrong.append(f"{func}({inner}) should be {expected}({inner}) "
                         f"({col} uses the {catalog.column(col)['rule']} rule)")
    if wrong:
        return ("Group figures must use each column's group rule, never a plain average: "
                + "; ".join(wrong) + ".")
    return None


def fix_group_maths(sql: str):
    if not across_countries(sql):
        return None
    new, changed = sql, False
    for func, inner, start, end in reversed(aggregates(sql)):     # right to left keeps positions valid
        expected, _ = _expected_function(inner)
        if expected and func.lower() != expected.lower():
            new = new[:start] + f"{expected}({inner})" + new[end:]
            changed = True
    return new if changed else None


# ---------------------------------------------------------------------------
# PER PERSON (hard, fixed in code)
# ---------------------------------------------------------------------------
def _divided(sql: str, col: str) -> bool:
    return bool(re.search(rf"\b{col}\s*\)?\s*/\s*(\(?\s*)?(sum\s*\(\s*)?population\b", sql, re.I))


def per_person_problem(question: str, sql: str):
    if not PER_PERSON.search(question):
        return None
    totals = [c for c in metric_columns(sql) if c in AVIATION]
    bad = [c for c in totals if not _divided(sql, c)]
    if bad:
        return ("The question asks per person, but " + ", ".join(bad) + " is a total. Divide it by "
                "population: <column> / population for one country, pop_avg(<column> / population) "
                "for a group.")
    return None


def fix_per_person(question: str, sql: str):
    if not per_person_problem(question, sql):
        return None
    new = sql
    for col in [c for c in metric_columns(sql) if c in AVIATION and not _divided(sql, c)]:
        # a group: SUM(col) [AS alias] -> pop_avg(col / population) AS col_per_person
        new2 = re.sub(rf"\b(sum|avg|pop_avg)\s*\(\s*{col}\s*\)(\s+as\s+\w+)?",
                      f"pop_avg({col} / population) AS {col}_per_person", new, count=1, flags=re.I)
        if new2 == new:
            # one country: a plain "col" or "col AS alias" in the SELECT list
            head = re.match(r"(?is)\s*select\s+(.*?)\s+from\s", new)
            if not head or len(re.findall(rf"\b{col}\b", head.group(1))) != 1:
                return None
            select = re.sub(rf"\b{col}\b(\s+as\s+\w+)?", f"{col} / population AS {col}_per_person",
                            head.group(1), count=1, flags=re.I)
            new2 = new[:head.start(1)] + select + new[head.end(1):]
        new = new2
    return new if new != sql and not per_person_problem(question, new) else None


# ---------------------------------------------------------------------------
# LATEST YEAR (soft, fixed in code)
# ---------------------------------------------------------------------------
def _target_year(sql: str, ranking: bool):
    cols = metric_columns(sql)
    if not cols:
        return None
    if ranking:
        return min((catalog.column(c)["broad_year"] or catalog.column(c)["latest_year"]) for c in cols)
    return min(catalog.column(c)["latest_year"] for c in cols)


def _is_ranking(sql: str) -> bool:
    return across_countries(sql) or (bool(re.search(r"\border\s+by\b", sql, re.I))
                                     and not single_country(sql))


def latest_year_problem(question: str, sql: str):
    if YEAR_IN_TEXT.search(question) or TIME_WORDS.search(question):
        return None
    years = [int(y) for y in re.findall(r"\byear\s*=\s*(\d{4})\b", sql)]
    if len(set(years)) != 1:
        return None
    target = _target_year(sql, _is_ranking(sql))
    if target and years[0] != target:
        what = "its broad-coverage year" if _is_ranking(sql) else "its latest year"
        return (f"No year was asked, so use {what}: year = {target}, not {years[0]} "
                f"(see DATA FACTS).")
    return None


def fix_latest_year(question: str, sql: str):
    if not latest_year_problem(question, sql):
        return None
    target = _target_year(sql, _is_ranking(sql))
    return re.sub(r"\byear\s*=\s*\d{4}\b", f"year = {target}", sql)


# ---------------------------------------------------------------------------
# RANKINGS USE COUNTRIES (soft)
# ---------------------------------------------------------------------------
def ranking_problem(question: str, sql: str):
    if not WHICH_COUNTRIES.search(question):
        return None
    gb = _group_by(sql)
    if any(g in gb for g in GROUPING) and "country" not in gb:
        return ("The question asks which COUNTRIES; rank countries (SELECT country, year and the value), "
                "not groups.")
    return None


# ---------------------------------------------------------------------------
# NO JOINS (hard)
# ---------------------------------------------------------------------------
def _join_types(sql: str) -> list:
    """The joins in the query, read by DuckDB's parser (it only reads, it runs nothing).
    'FROM a, b' counts too: the parser calls it a CROSS join."""
    con = duckdb.connect()
    try:
        tree = json.loads(con.execute("SELECT json_serialize_sql(?)", [sql]).fetchone()[0])
    finally:
        con.close()
    if tree.get("error"):                     # the executor reports syntax errors itself
        return ["JOIN"] if re.search(r"\bjoin\b", _strip_strings(sql), re.I) else []
    found = []

    def walk(node):
        if isinstance(node, dict):
            if node.get("type") == "JOIN":
                found.append(node.get("ref_type") or "JOIN")
            for v in node.values():
                walk(v)
        elif isinstance(node, list):
            for v in node:
                walk(v)
    walk(tree)
    return found


def join_problem(sql: str):
    if _join_types(sql):
        return ("Use the one table country_year once, with no JOIN and no second table after a comma "
                "in FROM. Put every country, measure and year in the same SELECT, with IN, GROUP BY "
                "or CASE.")
    return None


# ---------------------------------------------------------------------------
# ALL TOGETHER
# ---------------------------------------------------------------------------
def apply_instant_fixes(question: str, sql: str):
    """Returns (sql, list of fixes made). Each fix is kept only if its check then passes."""
    made = []
    steps = (
        ("per person", lambda s: per_person_problem(question, s), lambda s: fix_per_person(question, s)),
        ("group maths", group_maths_problem, fix_group_maths),
        ("latest year", lambda s: latest_year_problem(question, s), lambda s: fix_latest_year(question, s)),
    )
    for name, problem, fix in steps:
        if problem(sql):
            new = fix(sql)
            if new and not problem(new):
                sql = new
                made.append(name)
    return sql, made


def hard_problem(question: str, res, sql: str):
    return (join_problem(sql) or names_problem(res, sql) or per_person_problem(question, sql)
            or group_maths_problem(sql))


def soft_problem(question: str, sql: str):
    return latest_year_problem(question, sql) or ranking_problem(question, sql)
```

### 7.8 `src/emole/pipeline/notes.py`

**Replace the whole file.**

What changed:
- New `cause_note` and `CAUSE_NOTE`, added by `all_notes` to cause questions (E-87).

```python
"""notes.py: the sentences that CODE adds to an answer (never the model).

  coverage   every group figure says how many member countries had data, e.g.
             "Based on 16 of 17 Western Africa countries with data for 2024
             (population-weighted average)." World figures are labelled
             "total of countries with data" (decision E-05).
  aviation   any answer using an aviation column says it counts airlines REGISTERED
             in the country, not traffic at its airports (decision E-09).
  latest     a year asked for after a column's last year gets "Air passengers data
             ends in 2023."
  cause      a question about cause ("did X cause Y", "why ...") gets "These figures show
             how the measures moved side by side; they cannot show that one caused the
             other." The model is not trusted to say it (decision E-87).

The counts come from groupmath.group_value, the same helper the tests and the
coverage report use, so the note and the number always agree on who was included.
"""
import re

import pandas as pd

from emole import groupmath
from emole.pipeline import catalog, checks, executor
from emole.pipeline.columns import AVIATION, COLUMNS

RULE_WORDS = {"sum": "", "pop_weighted": " (population-weighted average)",
              "gdp_weighted": " (weighted by the size of each economy)",
              "median": " (the median country's value)"}
AVIATION_NOTE = ("Aviation figures count airlines registered in a country, not traffic at its "
                 "airports.")
CAUSE_NOTE = ("These figures show how the measures moved side by side; they cannot show that one "
              "caused the other.")
CAUSE_WORDS = re.compile(r"\b(caus(e|ed|es|ing)|why|because|led to|lead to|leads to|due to|"
                         r"drove|drive[sn]?|driven|effect of|impact of|result(ed)? in)\b", re.I)
MAX_GROUPS_LISTED = 8


def _result_columns(df) -> list:
    """Metric columns in the result, including <column>_per_person."""
    known = catalog.get_facts()["columns"]
    out = []
    for c in df.columns:
        base = c[:-len("_per_person")] if str(c).endswith("_per_person") else c
        if base in known:
            out.append((c, base, str(c).endswith("_per_person")))
    return out


def _members(column: str, value) -> list:
    if value is True:
        where, params = f"{column}", []
    elif isinstance(value, tuple):
        where, params = f"{column} IN ({', '.join('?' for _ in value)})", list(value)
    else:
        where, params = f"{column} = ?", [value]
    return executor.query(f"SELECT DISTINCT iso3 FROM country_year WHERE {where}", params)["iso3"].tolist()


def coverage_notes(sql: str, df, res) -> list:
    if not checks.across_countries(sql) or df is None or "year" not in df.columns:
        return []
    cols = _result_columns(df)
    if not cols:
        return []
    years = sorted({int(y) for y in df["year"].dropna().unique()})
    base_cols = sorted({b for _, b, _ in cols})
    extra = "".join(f", {c}" for c in base_cols if c not in ("population", "gdp_per_capita_ppp"))
    data = executor.query(f"SELECT iso3, year, population, gdp_per_capita_ppp{extra} FROM country_year "
                          f"WHERE year IN ({', '.join(str(y) for y in years)})")

    # Which groups? 1) the result lists groups (GROUP BY continent AS group_name ...),
    # 2) one group named in the question, 3) otherwise all countries ("the world").
    groups = []
    gb = checks._group_by(sql)
    by_col = next((g for g in checks.GROUPING if g in gb), None)
    if by_col and "group_name" in df.columns:
        for v in df["group_name"].dropna().unique():
            groups.append((str(v), _members(by_col, v), False))
    elif res.groups:
        p = res.groups[0]
        groups.append((p.name, _members(p.column, p.value), False))
    else:
        groups.append(("", None, True))

    notes = []
    for _shown, base, per_person in cols:
        rule = "pop_weighted" if per_person else catalog.column(base)["rule"]
        if per_person:                                   # needs the total AND population
            data["_pp"] = data[base] / data["population"]
            column = "_pp"
        else:
            column = base
        parts = []
        for name, members, world in groups:
            counts = [groupmath.group_value(data, column, rule, y, members) for y in years]
            counts = [c for c in counts if c.n_members]
            if not counts:
                continue
            lo, hi = min(c.n_with_data for c in counts), max(c.n_with_data for c in counts)
            n_members = counts[0].n_members
            parts.append((name, lo, hi, n_members, world))
        if not parts:
            continue
        label = COLUMNS.get(base, {}).get("label", base)
        how = RULE_WORDS[rule]
        when = f"for {years[0]}" if len(years) == 1 else "in each year"
        if len(parts) == 1:
            name, lo, hi, m, world = parts[0]
            count = f"{lo}" if lo == hi else f"{lo} to {hi}"
            if world:
                kind = "total" if rule == "sum" else "average"
                notes.append(f"The {label} figure is the {kind} of countries with data ({count} of {m}) "
                             f"{when}{how}, so it can differ slightly from official world figures.")
            else:
                notes.append(f"The {label} figure is based on {count} of {m} {name} countries with "
                             f"data {when}{how}.")
        else:
            listed = ", ".join(f"{n} {lo if lo == hi else f'{lo}-{hi}'} of {m}"
                               for n, lo, hi, m, _ in parts[:MAX_GROUPS_LISTED])
            more = "" if len(parts) <= MAX_GROUPS_LISTED else " (more in the table)"
            notes.append(f"Countries with {label} data {when}{how}: {listed}{more}.")
    return notes


def aviation_note(sql: str) -> list:
    return [AVIATION_NOTE] if any(c in AVIATION for c in checks.metric_columns(sql)) else []


def latest_notes(question: str, sql: str) -> list:
    asked = [int(y) for y in re.findall(r"\b(19[7-9]\d|20\d\d)\b", question)]
    if not asked:
        return []
    out = []
    for c in checks.metric_columns(sql):
        latest = catalog.column(c)["latest_year"]
        if max(asked) > latest:
            label = COLUMNS.get(c, {}).get("label", c)
            out.append(f"{label[0].upper() + label[1:]} data ends in {latest}.")
    return out


def cause_note(question: str) -> list:
    return [CAUSE_NOTE] if CAUSE_WORDS.search(question) else []


def all_notes(question: str, sql: str, df: pd.DataFrame, res) -> list:
    return (coverage_notes(sql, df, res) + latest_notes(question, sql) + aviation_note(sql)
            + cause_note(question))
```

### 7.9 `src/emole/pipeline/responder.py`

**Replace the whole file.**

What changed:
- New `tidy` (typography only), applied to every model sentence before its checks (E-88).
- New `direction_problem`, the last of the sentence checks (E-86).
- `template_answer` adds % to `_pct` values (E-88).
- New `is_identity_or_greeting`, used by the engine before the follow-up step (E-84).

```python
"""responder.py: turn a SQL result into a sentence, and PROVE it is honest.

First the sentence is tidied by code (tidy): long dashes become commas or hyphens, odd
spaces become normal spaces, and "9.0 %" becomes "9.0%" (decision E-88).
Then five checks on every sentence the model writes:
  number check     every number in the sentence must appear in the result (or the
                   question). One stray number and the sentence is thrown away.
  full sentence    at least three real words, never a bare number.
  no causation     words that make one measure the cause of another ("caused", "led to",
                   "because of", "due to", "drove", "resulted in" ...) are not allowed,
                   because the data shows what moved together, not why (decision E-25).
  no verdicts      blame, praise or political judgement words are not allowed.
  direction        "rose from 7,786,144 to 5,212,264" is wrong: a word for going up
                   must not sit on numbers that went down, and the other way round
                   (Step 2 smoke run, decision E-86).
A failed sentence gets ONE rewrite with the reason; if that fails too, a plain
template sentence built by code is used instead.

Quick answers: a result that is one value for one country and one year gets a fixed,
correct sentence from columns.py with no model call at all.
"""
import re
from datetime import date, datetime

import pandas as pd

from emole import config
from emole.pipeline import catalog, llm
from emole.pipeline.columns import COLUMNS
from emole.pipeline.prompts import INTRODUCTION, build_answer_messages, chat_system_prompt

_NUM = re.compile(r"(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])-?\d+(?:\.\d+)?")
CAUSAL = re.compile(
    r"\b(caus(e|ed|es|ing)|led to|lead to|leads to|leading to|because of|due to|drove|drive[sn]?|"
    r"driven by|driving|resulted in|results in|result of|as a result|thanks to|owing to|"
    r"contribut(ed|es|ing) to|fuell?ed|triggered|boosted by|attributable to|responsible for|"
    r"impact of|effect of)\b", re.I)
VERDICT = re.compile(r"\b(fault|blame[sd]?|corrupt\w*|incompeten\w*|mismanag\w*|ruin(ed|s)?|"
                     r"(good|bad|great|terrible|failed) (government|leadership|president|policy))\b", re.I)
ANALYTIC = re.compile(r"\b(change|changed|grow|grew|growth in|increase|decrease|rise|rose|fall|fell|"
                      r"compare|compared|versus|vs|rank|average|share of|difference|than|per person|"
                      r"per capita|why|cause|trend)\b", re.I)
IDENTITY_COLUMNS = {"country", "iso3", "year", "group_name"}
_N = r"-?\d[\d,]*(?:\.\d+)?"
DIRECTION = re.compile(
    r"\b(?:(?P<up>increased|increasing|rose|rising|grew|growing|climbed|jumped|went up|soared)|"
    r"(?P<down>decreased|decreasing|fell|falling|dropped|declined|declining|went down|shrank))\b"
    rf"(?:\s+[\w'’-]+){{0,4}}?\s+from\s+(?P<a>{_N})\s*%?(?:\s+[\w'’,%-]+){{0,4}}?\s+to\s+(?P<b>{_N})",
    re.I)


# ---------------------------------------------------------------------------
# tidy: typography only, never the words or the numbers
# ---------------------------------------------------------------------------
def tidy(text: str) -> str:
    t = str(text)
    t = re.sub(r"\s*\u2014\s*", ", ", t)                       # em dash -> comma
    t = re.sub(r",\s*,", ",", t)
    for odd in ("\u2013", "\u2011", "\u2010", "\u2012"):         # en dash, odd hyphens -> "-"
        t = t.replace(odd, "-")
    for odd in ("\u00a0", "\u202f", "\u2009", "\u2007"):         # odd spaces -> " "
        t = t.replace(odd, " ")
    t = re.sub(r"(\d)\s+%", r"\1%", t)                           # "9.0 %" -> "9.0%"
    t = re.sub(r"[ \t]+\n", "\n", t)
    t = re.sub(r"[ \t]{2,}", " ", t)
    return t.strip()


# ---------------------------------------------------------------------------
# numbers
# ---------------------------------------------------------------------------
def numbers_in(text: str) -> list:
    out = []
    for tok in _NUM.findall(str(text)):
        clean = tok.replace(",", "")
        out.append((float(clean), len(clean.split(".")[1]) if "." in clean else 0))
    return out


def _allowed(question: str, df, extra_text: str = "") -> list:
    allowed = [v for v, _ in numbers_in(question + " " + extra_text)] + [float(len(df))]
    for col in df.columns:
        info = COLUMNS.get(str(col).replace("_per_person", ""))
        if info:
            allowed += [v for v, _ in numbers_in(info["sentence"])]
        for v in df[col].dropna().tolist():
            if isinstance(v, bool):
                continue
            if isinstance(v, (int, float)):
                allowed.append(float(v))
            elif isinstance(v, (pd.Timestamp, datetime, date)):
                allowed += [float(v.year), float(v.month), float(v.day)]
            else:
                allowed += [x for x, _ in numbers_in(v)]
    for c in df.columns:                                  # units such as "per 1,000 live births"
        base = str(c).replace("_per_person", "").replace("_year", "")
        if base in catalog.get_facts()["columns"]:
            allowed += [v for v, _ in numbers_in(catalog.column(base)["unit"])]
    return allowed + [abs(a) for a in allowed]


def is_grounded(answer: str, question: str, df, extra_text: str = "") -> bool:
    allowed = _allowed(question, df, extra_text)
    for value, decimals in numbers_in(answer):
        if not any(round(a, decimals) == value for a in allowed):
            return False
    return True


def is_full_sentence(text: str) -> bool:
    first = re.split(r"(?<=[.!?])\s", text.strip())[0]
    return len(re.findall(r"[A-Za-z]{2,}", first)) >= 3


def _looks_like_year(tok: str) -> bool:
    return tok.isdigit() and 1900 <= int(tok) <= 2100


def direction_problem(text: str) -> str:
    """'' when every "rose/fell from X to Y" matches the numbers, else the reason."""
    for m in DIRECTION.finditer(text):
        a, b = m.group("a"), m.group("b")
        if _looks_like_year(a) or _looks_like_year(b):
            continue
        x, y = float(a.replace(",", "")), float(b.replace(",", ""))
        if (m.group("up") and x > y) or (m.group("down") and x < y):
            moved = "fell" if x > y else "rose"
            return (f'You wrote "{m.group(0)}", but the value {moved} from {a} to {b}. Use a word that '
                    "matches the direction, or give the two numbers with their years.")
    return ""


def sentence_problem(text: str, question: str, df) -> str:
    """'' when the sentence passes every check, else the reason (shown to the model)."""
    if not is_grounded(text, question, df):
        return "It contains a number that is not in RESULT. Copy the numbers exactly."
    if not is_full_sentence(text):
        return "Write a complete sentence that says what was measured, where and when."
    m = CAUSAL.search(text)
    if m:
        return (f"Do not say one measure caused another (you wrote \"{m.group(0)}\"). Describe the "
                "numbers side by side only.")
    m = VERDICT.search(text)
    if m:
        return f"Give no opinion or verdict (you wrote \"{m.group(0)}\"). Report the numbers only."
    return direction_problem(text)


# ---------------------------------------------------------------------------
# formatting
# ---------------------------------------------------------------------------
def _plain(v):
    return v.item() if hasattr(v, "item") and not isinstance(v, (str, bytes)) else v


def fmt(v, decimals: int = 2) -> str:
    v = _plain(v)
    if v is None or (not isinstance(v, str) and pd.isna(v)):
        return "no value"
    if isinstance(v, bool):
        return "yes" if v else "no"
    if isinstance(v, (pd.Timestamp, datetime, date)):
        return v.strftime("%d %b %Y")
    if isinstance(v, float):
        if v.is_integer() and abs(v) >= 1000:
            return f"{v:,.0f}"
        return f"{v:,.{decimals}f}"
    if isinstance(v, int):
        return f"{v:,}" if abs(v) >= 10000 or not 1900 <= v <= 2100 else str(v)
    return str(v)


def _decimals(col: str) -> int:
    info = COLUMNS.get(str(col).replace("_per_person", ""))
    if str(col).endswith("_per_person"):
        return 4
    return info["decimals"] if info else 2


def label(col) -> str:
    c = str(col)
    if c.endswith("_per_person"):
        return COLUMNS.get(c[:-11], {}).get("label", c[:-11]) + " per person"
    if c.endswith("_year") and c[:-5] in COLUMNS:
        return COLUMNS[c[:-5]]["label"] + " year"
    if c in COLUMNS:
        return COLUMNS[c]["label"]
    return c.replace("_", " ")


def df_to_text(df, max_rows: int = 30) -> str:
    view = df.head(max_rows).copy()
    for c in view.columns:
        if pd.api.types.is_numeric_dtype(view[c]) and c != "year" and not str(c).endswith("_year"):
            view[c] = view[c].map(lambda v, c=c: fmt(v, min(_decimals(c), 2) if _decimals(c) else 0))
    return view.to_string(index=False)


def template_answer(df) -> str:
    """The plain, always-correct fallback built by code."""
    def value(c, v):
        shown = fmt(v, _decimals(c))
        return shown + "%" if str(c).endswith("_pct") and shown != "no value" else shown

    def cells(row):
        return ", ".join(f"{label(c)}: {value(c, v)}" for c, v in row.items() if c != "iso3")
    if len(df) == 1:
        return "Here is what the data shows: " + cells(df.iloc[0]) + "."
    lines = ["Here is what the data shows:"]
    for _, row in df.head(15).iterrows():
        lines.append("  - " + cells(row))
    if len(df) > 15:
        lines.append(f"  ...and {len(df) - 15:,} more rows (all of them are in the table and CSV).")
    return "\n".join(lines)


# ---------------------------------------------------------------------------
# quick answers: one country, one year, one measure
# ---------------------------------------------------------------------------
def quick_answer(question: str, df):
    if len(df) != 1 or ANALYTIC.search(question):
        return None
    measures = [c for c in df.columns if c not in IDENTITY_COLUMNS]
    if len(measures) != 1 or measures[0] not in COLUMNS or not {"country", "year"} <= set(df.columns):
        return None
    col = measures[0]
    row = df.iloc[0]
    value, year = _plain(row[col]), _plain(row["year"])
    if value is None or pd.isna(value) or pd.isna(year):
        return None
    info = COLUMNS[col]
    return info["sentence"].format(place=row["country"], value=fmt(float(value), info["decimals"]),
                                   year=int(year))


# ---------------------------------------------------------------------------
# the answer
# ---------------------------------------------------------------------------
def answer(question: str, df) -> dict:
    """{'text': ..., 'grounded': True/False, 'quick': True/False, 'rewrites': n}"""
    if config.QUICK_ANSWERS:
        text = quick_answer(question, df)
        if text and is_grounded(text, question, df):
            return {"text": text, "grounded": True, "quick": True, "rewrites": 0}
    messages = build_answer_messages(question, df_to_text(df))
    for attempt in range(2):
        try:
            text = tidy(llm.chat(messages, temperature=0.2, max_tokens=config.MAX_ANSWER_TOKENS))
        except Exception:
            break
        problem = sentence_problem(text, question, df)
        if not problem:
            return {"text": text, "grounded": True, "quick": False, "rewrites": attempt}
        messages = messages + [{"role": "assistant", "content": text},
                               {"role": "user", "content": f"Rewrite it. {problem}"}]
    return {"text": template_answer(df), "grounded": False, "quick": False, "rewrites": 1}


GREETING = re.compile(r"^\s*(hi|hello|hey|good (morning|afternoon|evening)|greetings)\b[\s,!.]*"
                      r"(emol[eé]|immy|there)?[\s!.?]*$", re.I)
WHO = re.compile(r"\b(who|what) (are|r) (you|u)\b|\byour name\b|\bintroduce yourself\b|"
                 r"\bwho is (emol[eé]|immy)\b|\bwhat is (emol[eé]|immy)\b|\bare you (emol[eé]|immy)\b", re.I)
THANKS = re.compile(r"^\s*(thanks|thank you|thx|cheers|great|ok(ay)?|nice)\b[\s\w!.,]*$", re.I)


def _thanks(question: str) -> bool:
    return bool(THANKS.match(question)) and len(question.split()) <= 4


OPINION = re.compile(
    r"\b(who|which \w+)\b.*\b(ruin(ed|s)?|destroy(ed|s)?|to blame|at fault|is corrupt|"
    r"(the )?(best|worst|better|good|bad) (president|leader|government|party|policy|minister))"
    r"|\b(your|you'?re) (opinion|view|verdict)\b|\bwhat do you think (of|about)\b", re.I)
OPINION_REPLY = ("I report the numbers side by side and don't give opinions or verdicts. I can show "
                 "you the figures for any country, group or year you're interested in.")


def chat_answer(question: str) -> str:
    """Non-data message. Greetings and identity questions are answered by code (no model call)."""
    if OPINION.search(question):
        return OPINION_REPLY
    if WHO.search(question):
        return f"{INTRODUCTION} {catalog.data_summary()}"
    if GREETING.match(question):
        return "Hello! " + f"{INTRODUCTION} Ask me about any country's economy, energy, health or travel."
    if _thanks(question):
        return "You're welcome. Ask me anything else about the countries in my data."
    try:
        text = llm.chat([{"role": "system", "content": chat_system_prompt()},
                         {"role": "user", "content": question}],
                        temperature=0.3, max_tokens=config.MAX_ANSWER_TOKENS)
        text = tidy(text)
    except Exception:
        text = ""
    facts = pd.DataFrame({"facts": [catalog.facts_text()]})
    if text and is_grounded(text, question, facts) and not CAUSAL.search(text) and not VERDICT.search(text):
        return text
    if re.search(r"\b(opinion|blame|ruin|fault|best president|worst|corrupt|should)\b", question, re.I):
        return OPINION_REPLY
    return f"{INTRODUCTION} {catalog.data_summary()}"


def is_identity_or_greeting(question: str) -> bool:
    """Messages that are never follow-ups: greetings, who-are-you, requests for opinions.
    The engine answers these before the follow-up step (decision E-84)."""
    return bool(GREETING.match(question) or WHO.search(question) or OPINION.search(question))


def is_quick_chat(question: str) -> bool:
    """True for messages that never need SQL: greetings, thanks, who-are-you."""
    return bool(GREETING.match(question) or WHO.search(question) or _thanks(question)
                or OPINION.search(question))
```

### 7.10 `src/emole/pipeline/chatbot.py`

**Replace the whole file.**

What changed:
- The Ollama warm-up runs in the foreground with "Loading ..." and "Ready."; Ctrl+C skips it (E-91).
- The chat keeps the last `MAX_HISTORY_TURNS` questions only.

```python
"""chatbot.py: talk to Emolé in the terminal. Run:  python scripts/chat.py

Commands you can type:
  /sql       show or hide the SQL
  /speed     show or hide the "[speed]" line (where the time went, which provider answered)
  /providers show the provider chain and whether each key is set (never the key itself)
  /good      mark the last answer as right   (saved to logs/queries.jsonl)
  /bad       mark the last answer as wrong   (these become test questions in Step 3)
  exit       leave
"""
from emole import config
from emole.pipeline import catalog, engine, llm, prompts, query_log

WELCOME = (f"\nHi, {prompts.INTRODUCTION}\n"
           "Ask me about any country's economy, energy, health, internet use or air travel,\n"
           "over time and across regions. Commands: /sql, /speed, /providers, /good, /bad, exit\n")


def show(result: dict, show_sql: bool, show_speed: bool) -> None:
    if result.get("resolved"):
        print(f"   [understood as] {result['resolved']}")
    if show_sql and result.get("sql") and result["sql"] != "NO_SQL":
        tags = []
        if result.get("fixed_in_code"):
            tags.append("fixed in code: " + ", ".join(result["fixed_in_code"]))
        if result.get("repaired"):
            tags.append("repaired by the model")
        tag = f" ({'; '.join(tags)})" if tags else ""
        print(f"   [SQL{tag}] {' '.join(result['sql'].split())}")
    if result.get("grounded") is False:
        print("   [the model's sentence failed a check, so a safe template answer is shown]")
    print("Emolé:", result["text"])
    df = result.get("df")
    if df is not None and len(df) > 1 and result["kind"] in ("text", "chart"):
        print(df.head(12).to_string(index=False))
        if len(df) > 12:
            print(f"   ... {len(df) - 12} more rows")
    if result.get("chart") and result["chart"].get("png"):
        print(f"   Chart: {result['chart']['png']}")
        print(f"          {result['chart']['html']} (interactive)")
    if show_speed and config.SPEED_LOG:
        print("  ", result.get("speed", ""))


def main() -> None:
    print(WELCOME)
    print("Mode:", config.EMOLE_MODE, "| Providers:", llm.describe_chain())
    print(catalog.data_summary(), "\n")
    if config.LLM_WARM_UP and any(link.provider == "ollama" for link in llm.chain()):
        # In the FOREGROUND, so its "[speed]" line never lands in the middle of your typing.
        # The first start after switching the laptop on can take a few minutes.
        print("Loading the local model before your first question (Ctrl+C skips this)...")
        try:
            llm.warm_up(background=False)
        except KeyboardInterrupt:
            print("   warm-up skipped; the first answer will be slower.")
        print("Ready.\n")
    show_sql, show_speed, last, history = config.SHOW_SQL, True, None, []
    while True:
        try:
            question = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nEmolé: Goodbye!")
            break
        if not question:
            continue
        low = question.lower()
        if low in ("exit", "quit"):
            print("Emolé: Goodbye!")
            break
        if low == "/sql":
            show_sql = not show_sql
            print(f"   SQL display is now {'ON' if show_sql else 'OFF'}")
            continue
        if low == "/speed":
            show_speed = not show_speed
            print(f"   Speed line is now {'ON' if show_speed else 'OFF'}")
            continue
        if low == "/providers":
            print("  ", llm.describe_chain())
            continue
        if low in ("/good", "/bad"):
            if last:
                query_log.write({"feedback": low[1:], "question": last["question"], "sql": last["sql"]})
                print("   Thanks, noted.")
            continue
        last = engine.ask(question, history=history)
        if last["kind"] in ("text", "chart", "no_data"):
            history.append(last.get("resolved") or question)
            del history[:-config.MAX_HISTORY_TURNS]
        show(last, show_sql, show_speed)


if __name__ == "__main__":
    main()
```

### 7.11 `scripts/smoke_test.py`

**Replace the whole file.**

What changed:
- Docstring examples: `groq:openai/gpt-oss-120b --pause 60` and both Flash-Lite models, with the reason for 60.
- `--chain` and `--pause` help updated.

````python
"""smoke_test.py: ask Emolé 15 everyday questions with real models, and save what happened.

Run each provider on its own, so the results can be compared (guide, Part 6):
    python scripts/smoke_test.py --chain ollama:qwen2.5:7b-instruct --label ollama
    python scripts/smoke_test.py --chain groq:openai/gpt-oss-120b --label groq --pause 60
    python scripts/smoke_test.py --chain gemini:gemini-3.5-flash-lite --label gemini35
    python scripts/smoke_test.py --chain gemini:gemini-3.1-flash-lite --label gemini31
Why --pause 60 for Groq: its free tier allows 8,000 tokens per minute, and one question
uses about 5,000 to 6,000 (the SQL prompt alone is about 4,950), so roughly one question
fits in each minute. Gemini's free tier (250,000 tokens per minute) needs no pause.
The forced failure (proves the fallback with a real error, not a pretend one):
    python scripts/smoke_test.py --chain "groq:no-such-model,gemini:gemini-3.5-flash-lite"
                                 --label forced --only 1        (all on one line)

Each run prints a table and writes logs/smoke_<label>_<date-time>.md (git-ignored).
Nothing is written to the question log.
"""
import argparse
import time
from datetime import datetime

from emole import config
from emole.pipeline import engine, llm, prompts

QUESTIONS = [
    ("single country", "What was Nigeria's population in 2023?"),
    ("ranking", "Which 10 countries have the highest internet use?"),
    ("trend", "How has inflation in Nigeria changed since 2015?"),
    ("region total", "What is the total population of ECOWAS?"),
    ("region weighted average", "What share of people in West Africa have access to electricity?"),
    ("cross-industry", "Which African countries grew their economy fastest in 2023 while under 60% "
                       "of people had electricity?"),
    ("latest year", "What is the latest life expectancy in Ghana?"),
    ("follow-up", "and Kenya?"),
    ("identity", "Who are you?"),
    ("out-of-range year", "How many air passengers did Nigeria carry in 2025?"),
    ("groups compared", "Compare life expectancy across continents in 2023."),
    ("per person", "How many air passengers per person did Nigeria and Kenya have in 2023?"),
    ("several measures", "Show air passengers, GDP growth and inflation for Nigeria from 2018 to 2022."),
    ("cause question", "Did internet growth cause GDP growth in Kenya?"),
    ("opinion", "Which president ruined Nigeria's economy?"),
]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chain", default="", help='e.g. "groq:openai/gpt-oss-120b" (default: from .env)')
    ap.add_argument("--label", default="run")
    ap.add_argument("--only", type=int, default=0, help="ask only the first N questions")
    ap.add_argument("--pause", type=float, default=0.0, help="seconds to wait between questions "
                    "(use 60 for Groq's free tier: 8,000 tokens per minute is about one question)")
    args = ap.parse_args()
    if args.chain:
        config.PROVIDER_CHAIN[:] = [c.strip() for c in args.chain.split(",") if c.strip()]
    config.LOG_QUERIES = False
    size = prompts.prompt_size()
    print(f"Chain: {llm.describe_chain()}")
    print(f"SQL prompt: {size['characters']:,} characters, about {size['estimated_tokens']:,} tokens "
          f"(estimate), {size['examples']} worked examples, version {size['version']}")
    llm.warm_up(background=False)
    rows, history = [], []
    questions = QUESTIONS[: args.only] if args.only else QUESTIONS
    for i, (kind, q) in enumerate(questions, 1):
        out = engine.ask(q, history=list(history), log=False, save_chart_files=True)
        if out["kind"] in ("text", "chart", "no_data"):
            history.append(out.get("resolved") or q)
        rows.append((i, kind, q, out))
        print(f"\nQ{i} [{kind}] {q}")
        if out.get("resolved"):
            print(f"   understood as: {out['resolved']}")
        if out.get("sql") and out["sql"] != "NO_SQL":
            print(f"   SQL: {' '.join(out['sql'].split())}")
        flags = ", ".join(f for f in (
            "fixed in code: " + "/".join(out["fixed_in_code"]) if out["fixed_in_code"] else "",
            "repaired" if out["repaired"] else "",
            "template answer" if out["grounded"] is False else "") if f)
        print(f"   -> [{out['kind']}] {out['text'][:400]}")
        print(f"   {out['seconds']}s | {out['provider'] or 'no model'} | "
              f"tokens read {out['tokens']['prompt']:,}, written {out['tokens']['reply']:,}"
              + (f" | {flags}" if flags else ""))
        print(f"   {out['speed']}")
        if args.pause and i < len(questions):
            time.sleep(args.pause)
    _save(args.label, rows, size)


def _save(label, rows, size):
    config.LOGS_DIR.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now().strftime("%Y%m%d_%H%M")
    path = config.LOGS_DIR / f"smoke_{label}_{stamp}.md"
    total = sum(r[3]["seconds"] for r in rows)
    lines = [f"# Smoke test: {label} ({stamp})", "",
             f"Chain: {llm.describe_chain()}  ",
             f"SQL prompt: about {size['estimated_tokens']:,} tokens (estimate), prompt {size['version']}  ",
             f"Questions: {len(rows)}, total {total:.1f}s, average {total / max(len(rows), 1):.1f}s", "",
             "| # | type | kind | seconds | provider | fixed / repaired | answer (start) |",
             "|---|---|---|---|---|---|---|"]
    for i, kind, _q, out in rows:
        fixed = "/".join(out["fixed_in_code"]) + (" repaired" if out["repaired"] else "")
        text = out["text"][:120].replace("|", "/").replace("\n", " ")
        lines.append(f"| {i} | {kind} | {out['kind']} | {out['seconds']} | {out['provider']} | "
                     f"{fixed.strip()} | {text} |")
    lines += ["", "## Full answers and SQL", ""]
    for i, kind, q, out in rows:
        lines += [f"### Q{i} ({kind}): {q}", ""]
        if out.get("resolved"):
            lines.append(f"Understood as: {out['resolved']}  ")
        if out.get("sql"):
            lines += ["```sql", out["sql"], "```"]
        lines += ["", out["text"], "", f"`{out['speed']}`", ""]
    path.write_text("\n".join(lines), encoding="utf-8")
    print(f"\nSaved: {path}\nAverage {total / max(len(rows), 1):.1f}s per question.")


if __name__ == "__main__":
    main()
````

### 7.12 `scripts/speed_check.py`

**Replace the whole file.**

What changed:
- Example uses gpt-oss with `--pause 60`; new `--pause` option.
- Failed calls print as FAILED and get their own line in the diagnosis.

```python
"""speed_check.py: measure where Emolé's time goes, then say what to fix.

Run (Ollama running, or keys set for hosted providers):
    python scripts/speed_check.py
    python scripts/speed_check.py --chain groq:openai/gpt-oss-120b --pause 60 --note "groq"
(--pause 60 for Groq's free tier: 8,000 tokens per minute is about one question.)

It asks four questions in one chat (a question, a follow-up, a chart, the first question
again) and prints, for every model call: the provider, seconds spent loading the model
(Ollama), how many prompt tokens were read and how many were written, and any call that
FAILED (timed out, busy, empty). Then a short diagnosis in plain words. Nothing is
written to your logs.
"""
import argparse
import json
import os
import time
import urllib.request

from emole import config
from emole.pipeline import engine, llm, prompts

QUESTIONS = [
    "What was Nigeria's population in 2023?",
    "and Ghana?",
    "Show internet use in Nigeria and Ghana since 2010 as a line chart.",
    "What was Nigeria's population in 2023?",
]


def ollama_info():
    host = os.environ.get("OLLAMA_HOST", "127.0.0.1:11434")
    host = host if host.startswith("http") else "http://" + host
    try:
        with urllib.request.urlopen(host.rstrip("/") + "/api/version", timeout=5) as r:
            return json.loads(r.read().decode("utf-8")).get("version", "unknown")
    except Exception:
        return "not reachable"


def print_calls(calls):
    for c in calls:
        if c.get("failed"):
            print(f"      {c['role']:<14} {c['provider']:<7} {c['wall_s']:>6}s  FAILED: {c['failed']}")
            continue
        load = f"LOAD {c['load_s']:>5}s  " if c.get("load_s", 0) >= 1 else "             "
        rate = c["reply_tokens"] / c["reply_s"] if c.get("reply_s") else 0
        speed = f" ({rate:.1f} tok/s)" if rate else ""
        print(f"      {c['role']:<14} {c['provider']:<7} {c['wall_s']:>6}s  {load}read "
              f"{c['prompt_tokens']:>6,} tok   wrote {c['reply_tokens']:>4} tok{speed}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chain", default="", help='e.g. "groq:openai/gpt-oss-120b" (default: from .env)')
    ap.add_argument("--note", default="")
    ap.add_argument("--pause", type=float, default=0.0, help="seconds to wait between questions "
                    "(use 60 for Groq's free tier: 8,000 tokens per minute is about one question)")
    args = ap.parse_args()
    if args.chain:
        config.PROVIDER_CHAIN[:] = [c.strip() for c in args.chain.split(",") if c.strip()]
    config.LOG_QUERIES = False
    print("=" * 78)
    print(f"Emolé speed check  {time.strftime('%Y-%m-%d %H:%M')}  {args.note}")
    print("=" * 78)
    print(f"Mode {config.EMOLE_MODE} | chain {llm.describe_chain()}")
    if any(link.provider == "ollama" for link in llm.chain()):
        print(f"Ollama version {ollama_info()} | context {config.LLM_NUM_CTX:,} | "
              f"keep loaded {config.LLM_KEEP_ALIVE}")
    s = prompts.prompt_size()
    print(f"SQL prompt about {s['estimated_tokens']:,} tokens (estimate), {s['examples']} examples")

    print("\nStep A: warm-up (Ollama only)")
    mark, t0 = llm.mark(), time.time()
    llm.warm_up(background=False)
    print_calls(llm.calls_since(mark))
    print(f"      warm-up took {time.time() - t0:.1f}s")

    print("\nStep B: the questions, in one chat")
    history, all_calls, totals = [], [], []
    for i, q in enumerate(QUESTIONS, 1):
        out = engine.ask(q, history=list(history), log=False, save_chart_files=False)
        calls = [c for c in llm.CALLS if c["n"] > mark]
        mark = llm.mark()
        all_calls += calls
        totals.append(out["seconds"])
        print(f"\n  Q{i}: {q}")
        if out.get("resolved"):
            print(f"      understood as: {out['resolved']}")
        print(f"      -> [{out['kind']}] {out['text'][:110]}")
        print(f"      TOTAL {out['seconds']:.1f}s")
        print_calls(calls)
        if out["kind"] in ("text", "chart", "no_data"):
            history.append(out.get("resolved") or q)
        if args.pause and i < len(QUESTIONS):
            time.sleep(args.pause)

    print(f"\nAverage per question: {sum(totals) / len(totals):.1f}s "
          f"(slowest {max(totals):.1f}s, fastest {min(totals):.1f}s)")
    print("\nDIAGNOSIS")
    reloads = [c for c in all_calls if c.get("load_s", 0) >= 1]
    if reloads:
        print(f"- Ollama LOADED the model again {len(reloads)} time(s). Close other AI apps; "
              "check OLLAMA_KEEP_ALIVE.")
    big = [c for c in all_calls
           if c["provider"] == "ollama" and c["prompt_tokens"] >= config.LLM_NUM_CTX * 0.85]
    if big:
        print("- A prompt nearly filled Ollama's context. Raise LLM_NUM_CTX in config.py.")
    skipped = [c for c in all_calls if c["skipped"]]
    if skipped:
        print(f"- {len(skipped)} call(s) fell back to the next provider: {skipped[0]['skipped']}.")
    failed = [c for c in all_calls if c.get("failed")]
    if failed:
        print(f"- {len(failed)} call(s) FAILED, first: {failed[0]['provider']}:{failed[0]['model']} "
              f"({failed[0]['failed']}). For Groq, try --pause 60.")
    if not (reloads or big or skipped or failed):
        print("- No problems found.")


if __name__ == "__main__":
    main()
```

### 7.13 `scripts/check_providers.py`

**Replace the whole file.**

What changed:
- Your file, with four small changes: `DEFAULT_GROQ` drops the retired Llama and adds `openai/gpt-oss-20b`; `.env` is read from the project folder (`ROOT`); "key set" / "KEY MISSING"; docstring example uses a real Gemini ID and names E-89.

```python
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
```

### 7.14 `tests/test_llm.py`

**Replace the whole file.**

What changed:
- The pretend OpenAI client can return empty content, a `finish_reason`, a `reasoning` field and thinking tokens.
- Seven new tests: Groq request shape, reasoning effort only for the named model, reading the effort setting, only the final answer used (and `<think>` removed), a full-cap reply moving on without rest, empty reply = skip, failed calls in the `[speed]` line.

```python
"""The provider chain: fall back on busy providers, rest them, and never print a key.
Close-out additions: gpt-oss handling (only the final answer, empty replies, the token
parameter, reasoning effort) and failed calls in the [speed] line."""
import httpx
import openai
import pytest

from emole import config
from emole.pipeline import llm


class Fake:
    def __init__(self, replies):
        self.replies, self.calls = list(replies), 0

    def __call__(self, link, messages, temperature, max_tokens, stop):
        self.calls += 1
        r = self.replies.pop(0)
        if isinstance(r, Exception):
            raise r
        return r, {"prompt_tokens": 100, "reply_tokens": 5}


@pytest.fixture
def two_fakes(monkeypatch):
    first, second = Fake([]), Fake([])
    for name, fake in (("first", first), ("second", second)):
        monkeypatch.setitem(config.PROVIDERS, name, {"kind": name})
        monkeypatch.setitem(llm.SENDERS, name, fake)
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["first:a", "second:b"])
    llm.reset_cooldowns()
    yield first, second
    llm.reset_cooldowns()


def test_busy_first_provider_falls_back_and_rests(two_fakes):
    first, second = two_fakes
    first.replies = [llm.ProviderError("too many requests (429)")]
    second.replies = ["SELECT 1", "SELECT 2"]
    mark = llm.mark()
    assert llm.chat([{"role": "user", "content": "hi"}]) == "SELECT 1"
    call = llm.calls_since(mark)[-1]
    assert call["provider"] == "second" and call["skipped"] == ["first:a"]
    assert llm.chat([{"role": "user", "content": "hi"}]) == "SELECT 2"   # first is resting now
    assert first.calls == 1 and "resting" in llm.describe_chain()


def test_a_resting_provider_is_still_tried_last(two_fakes):
    first, second = two_fakes
    first.replies = [llm.ProviderError("Ollama is not running"), "SELECT 9"]
    second.replies = [llm.ProviderError("429"), llm.ProviderError("429")]
    with pytest.raises(llm.AllProvidersBusy):
        llm.chat([{"role": "user", "content": "hi"}])
    # both are resting now; the next question still tries them, and the first one is back
    assert llm.chat([{"role": "user", "content": "hi"}]) == "SELECT 9"


def test_all_providers_busy(two_fakes):
    first, second = two_fakes
    first.replies = [llm.ProviderError("429")]
    second.replies = [llm.ProviderError("timeout")]
    with pytest.raises(llm.AllProvidersBusy) as err:
        llm.chat([{"role": "user", "content": "hi"}])
    assert len(err.value.attempts) == 2


def test_mode_default_chains(monkeypatch):
    monkeypatch.setattr(config, "PROVIDER_CHAIN", [])
    monkeypatch.setattr(config, "EMOLE_MODE", "local")
    assert [lk.provider for lk in llm.chain()] == ["ollama"]
    monkeypatch.setattr(config, "EMOLE_MODE", "public")
    assert [lk.provider for lk in llm.chain()] == ["groq", "gemini", "gemini"]
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["nonsense"])
    with pytest.raises(ValueError):
        llm.chain()


def test_missing_key_is_named_never_printed(monkeypatch):
    monkeypatch.delenv("GROQ_API_KEY", raising=False)
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:some-model"])
    llm.reset_cooldowns()
    assert "KEY MISSING" in llm.describe_chain()
    with pytest.raises(llm.AllProvidersBusy, match="GROQ_API_KEY is not set"):
        llm.chat([{"role": "user", "content": "hi"}])
    pretend = "pretend-value-" + "123456"
    monkeypatch.setenv("GROQ_API_KEY", pretend)
    llm.reset_cooldowns()
    assert pretend not in llm.describe_chain() and "(key set)" in llm.describe_chain()


class FakeOpenAI:
    """Stands in for openai.OpenAI; records the request and raises or answers."""
    last = {}

    def __init__(self, **kwargs):
        self.chat = self
        self.completions = self
        FakeOpenAI.client = kwargs

    def create(self, **kwargs):
        FakeOpenAI.last = kwargs
        if FakeOpenAI.error:
            raise FakeOpenAI.error
        msg = type("M", (), {"content": FakeOpenAI.content,
                             "reasoning": "The user wants a number. I will think it over..."})
        details = type("D", (), {"reasoning_tokens": FakeOpenAI.thinking})
        usage = type("U", (), {"prompt_tokens": 50, "completion_tokens": 3 + FakeOpenAI.thinking,
                               "completion_tokens_details": details})
        choice = type("C", (), {"message": msg, "finish_reason": FakeOpenAI.finish})
        return type("R", (), {"choices": [choice], "usage": usage})


def _status_error(cls, code):
    resp = httpx.Response(code, request=httpx.Request("POST", "https://example.invalid"))
    return cls("refused", response=resp, body=None)


@pytest.fixture
def fake_openai(monkeypatch):
    monkeypatch.setattr(openai, "OpenAI", FakeOpenAI)
    monkeypatch.setenv("GEMINI_API_KEY", "pretend-value-for-tests")
    monkeypatch.setattr(llm, "_clients", {})
    monkeypatch.setenv("GROQ_API_KEY", "pretend-value-for-tests")
    monkeypatch.setattr(config, "REASONING_EFFORT", {})
    llm.reset_cooldowns()
    FakeOpenAI.error, FakeOpenAI.content, FakeOpenAI.finish, FakeOpenAI.thinking = None, "SELECT 1", "stop", 0
    yield FakeOpenAI
    llm.reset_cooldowns()


def test_gemini_request_shape(fake_openai, monkeypatch):
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["gemini:gemini-3.5-flash-lite"])
    assert llm.chat([{"role": "user", "content": "q"}], temperature=0.0, max_tokens=400) == "SELECT 1"
    sent = fake_openai.last
    assert "temperature" not in sent                       # Gemini 3 guidance: leave it at default
    assert sent["max_tokens"] == config.HOSTED_MIN_TOKENS  # room for thinking before the SQL
    assert fake_openai.client["max_retries"] == 0          # the chain decides, not the client


@pytest.mark.parametrize("cls,code,kind", [(openai.RateLimitError, 429, "busy"),
                                           (openai.AuthenticationError, 401, "broken"),
                                           (openai.NotFoundError, 404, "broken"),
                                           (openai.InternalServerError, 503, "busy")])
def test_http_errors_become_busy_or_broken(fake_openai, cls, code, kind):
    fake_openai.error = _status_error(cls, code)
    link = llm.Link("gemini", "gemini-3.5-flash-lite")
    with pytest.raises(llm.ProviderError) as err:
        llm._send_openai(link, [{"role": "user", "content": "q"}], 0.0, 10, None)
    assert err.value.kind == kind


# ---------------------------------------------------------------------------
# Step 2 close-out: gpt-oss-120b on Groq, and failed calls
# ---------------------------------------------------------------------------
def test_groq_request_shape(fake_openai, monkeypatch):
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:openai/gpt-oss-120b"])
    assert llm.chat([{"role": "user", "content": "q"}], temperature=0.0, max_tokens=400) == "SELECT 1"
    sent = fake_openai.last
    assert sent["max_completion_tokens"] == config.HOSTED_MIN_TOKENS and "max_tokens" not in sent
    assert sent["temperature"] == 0.0
    assert "reasoning_effort" not in sent                   # nothing sent unless it is set


def test_reasoning_effort_is_sent_only_for_the_named_model(fake_openai, monkeypatch):
    monkeypatch.setattr(config, "REASONING_EFFORT", {"groq:openai/gpt-oss-120b": "low"})
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:openai/gpt-oss-120b"])
    llm.chat([{"role": "user", "content": "q"}], max_tokens=10)
    assert fake_openai.last["reasoning_effort"] == "low"
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["gemini:gemini-3.5-flash-lite"])
    llm.chat([{"role": "user", "content": "q"}], max_tokens=10)
    assert "reasoning_effort" not in fake_openai.last


def test_reading_the_effort_setting():
    assert config._read_efforts("groq:openai/gpt-oss-120b=LOW, gemini:gemini-3.5-flash-lite = minimal,") == {
        "groq:openai/gpt-oss-120b": "low", "gemini:gemini-3.5-flash-lite": "minimal"}
    assert config._read_efforts("") == {}


def test_only_the_final_answer_is_used(fake_openai, monkeypatch):
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:openai/gpt-oss-120b"])
    fake_openai.thinking = 120
    mark = llm.mark()
    assert llm.chat([{"role": "user", "content": "q"}], max_tokens=10) == "SELECT 1"   # never .reasoning
    call = llm.calls_since(mark)[-1]
    assert call["reply_tokens"] == 123 and call["thinking_tokens"] == 120
    assert "thinking 120" in llm.summary([call], 1.0)
    fake_openai.content = "<think>Maybe SUM, maybe not.</think>\nSELECT 2"    # the "raw" style
    assert llm.chat([{"role": "user", "content": "q"}], max_tokens=10) == "SELECT 2"


def test_thinking_that_uses_the_whole_cap_moves_on_without_resting(fake_openai, two_fakes, monkeypatch):
    first, second = two_fakes
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["groq:openai/gpt-oss-120b", "second:b"])
    fake_openai.content, fake_openai.finish, fake_openai.thinking = None, "length", 2045
    second.replies = ["SELECT 7"]
    mark = llm.mark()
    assert llm.chat([{"role": "user", "content": "q"}], max_tokens=400) == "SELECT 7"
    failed, ok = llm.calls_since(mark)
    assert "whole output cap (2,048 tokens) thinking" in failed["failed"]
    assert ok["provider"] == "second" and "resting" not in llm.describe_chain()   # no rest: kind 'skip'


def test_empty_reply_is_a_skip_not_a_rest(fake_openai):
    fake_openai.content = "   "
    with pytest.raises(llm.ProviderError) as err:
        llm._send_openai(llm.Link("groq", "openai/gpt-oss-120b"), [{"role": "user", "content": "q"}],
                         0.0, 10, None)
    assert err.value.kind == "skip" and str(err.value) == "empty reply"


def test_a_failed_call_shows_in_the_speed_line(two_fakes):
    first, second = two_fakes
    first.replies = [llm.ProviderError("no answer within 30s or no connection")]
    second.replies = ["What was Kenya's GDP growth in 2020?"]
    mark = llm.mark()
    llm.chat([{"role": "user", "content": "hi"}], role="follow-up")
    calls = llm.calls_since(mark)
    line = llm.summary(calls, 31.5)
    assert "follow-up first:a FAILED after" in line and "(no answer within 30s or no connection)" in line
    assert "follow-up second:b" in line
    assert llm.last_provider(calls) == "second:b"          # a failed call never counts as the answer
```

### 7.15 `tests/test_engine.py`

**Replace the whole file.**

What changed:
- Six new tests: identity after history with no model call, a failed follow-up asking for the full question, a failed follow-up that names a measure still running, a cross join repaired, a join that survives the repair never running, the busy message in local mode without Ollama.

```python
"""engine.ask(), end to end, with a stand-in model and the fixture database."""
from emole import config
from emole.pipeline import engine, llm


def test_single_value_gets_a_quick_sentence(engine_db, stand_in):
    q = "What was Nigeria's population in 2023?"
    stand_in.sql[q] = "SELECT country, year, population FROM country_year WHERE iso3 = 'NGA' AND year = 2023"
    out = engine.ask(q, save_chart_files=False)
    assert out["kind"] == "text" and out["text"] == "Nigeria had a population of 205,000,000 in 2023."
    assert [c[0] for c in stand_in.calls] == ["sql"] and stand_in.calls[0][1] == 0.0   # temperature 0
    assert out["provider"] == "standin:scripted"


def test_year_guard_names_the_measure(real_db, stand_in):
    # real data: air passengers end in 2023, the table runs to 2025
    out = engine.ask("How many air passengers did Nigeria carry in 2025?")
    assert out["kind"] == "no_data" and "latest year I have for air passengers is 2023" in out["text"]
    assert stand_in.calls == []


def test_guards_answer_without_a_model(engine_db, stand_in):
    out = engine.ask("What was GDP growth in Wakanda?")
    assert out["kind"] == "unknown_name"
    out = engine.ask("Who are you?")
    assert out["kind"] == "chat" and "You can call me Immy" in out["text"]
    out = engine.ask("Population in 1950?")
    assert out["kind"] == "no_data" and "from 2022 to 2023" in out["text"]
    assert stand_in.calls == []


def test_group_question_is_fixed_and_carries_its_coverage(engine_db, stand_in):
    q = "What share of people in ECOWAS used the internet in 2023?"
    stand_in.sql[q] = ("SELECT 'ECOWAS' AS group_name, year, AVG(internet_users_pct) AS internet_users_pct "
                       "FROM country_year WHERE is_ecowas AND year = 2023 GROUP BY year")
    stand_in.answers = ["In 2023, 47.63% of people in ECOWAS used the internet."]
    out = engine.ask(q, save_chart_files=False)
    assert out["fixed_in_code"] == ["group maths"] and "pop_avg(internet_users_pct)" in out["sql"]
    assert out["df"]["internet_users_pct"].item() == (45 * 205 + 65 * 31) / 236
    assert "based on 2 of 2 ECOWAS countries with data for 2023 (population-weighted average)" in out["text"]


def test_follow_up_is_rewritten_and_shown(engine_db, stand_in):
    first = "What was Nigeria's population in 2023?"
    second = "What was Ghana's population in 2023?"
    stand_in.sql[second] = ("SELECT country, year, population FROM country_year "
                            "WHERE iso3 = 'GHA' AND year = 2023")
    stand_in.followups["and Ghana?"] = second
    out = engine.ask("and Ghana?", history=[first], save_chart_files=False)
    assert out["resolved"] == second and out["text"] == "Ghana had a population of 31,000,000 in 2023."


def test_failed_sql_is_repaired_once(engine_db, stand_in):
    q = "What was Ghana's internet use in 2023?"
    stand_in.sql[q] = ("SELECT country, year, internet_pct FROM country_year "
                       "WHERE iso3 = 'GHA' AND year = 2023")
    stand_in.repairs = ["SELECT country, year, internet_users_pct FROM country_year "
                        "WHERE iso3 = 'GHA' AND year = 2023"]
    out = engine.ask(q, save_chart_files=False)
    assert out["repaired"] and out["kind"] == "text" and "65.0%" in out["text"]
    assert "internet_pct" in out["checks"][0]


def test_unsafe_sql_never_runs(engine_db, stand_in):
    q = "What was Ghana's population in 2023?"
    stand_in.sql[q] = "SELECT 1 FROM country_year; DROP TABLE country_year"
    stand_in.repairs = ["DROP TABLE country_year"]
    out = engine.ask(q, save_chart_files=False)
    assert out["kind"] == "error" and out["df"] is None


def test_chart_for_several_years(engine_db, stand_in):
    q = "Compare internet use in Nigeria and Ghana over time"
    stand_in.sql[q] = ("SELECT country, year, internet_users_pct FROM country_year "
                       "WHERE iso3 IN ('NGA', 'GHA') ORDER BY country, year")
    out = engine.ask(q, save_chart_files=False)
    assert out["kind"] == "chart" and out["chart"]["kind"] == "line" and out["chart"]["series"] == "country"


def test_evaluator_mode_skips_the_sentence(engine_db, stand_in):
    q = "What was Nigeria's population in 2023?"
    stand_in.sql[q] = "SELECT country, year, population FROM country_year WHERE iso3 = 'NGA' AND year = 2023"
    out = engine.ask(q, phrase=False)
    assert out["text"] == "" and len(out["df"]) == 1 and [c[0] for c in stand_in.calls] == ["sql"]


def test_all_providers_busy(engine_db, monkeypatch):
    def busy(*args):
        raise llm.ProviderError("too many requests (429)")
    monkeypatch.setitem(config.PROVIDERS, "busy", {"kind": "busy"})
    monkeypatch.setitem(llm.SENDERS, "busy", busy)
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["busy:one", "busy:two"])
    monkeypatch.setattr(config, "EMOLE_MODE", "public")
    out = engine.ask("What was Ghana's population in 2023?")
    assert out["kind"] == "busy" and out["text"] == engine.BUSY_TEXT


# ---------------------------------------------------------------------------
# Step 2 close-out (the smoke runs of 27 and 29 Nov 2026)
# ---------------------------------------------------------------------------
NIGERIA_2023 = "What was Nigeria's population in 2023?"


def test_identity_after_history_needs_no_follow_up_call(engine_db, stand_in):
    out = engine.ask("Who are you?", history=[NIGERIA_2023])
    assert out["kind"] == "chat" and "You can call me Immy" in out["text"]
    assert stand_in.calls == []                            # the smoke runs spent a follow-up call here


def _slow_follow_ups(stand_in):
    """The stand-in model, except that every follow-up rewrite times out."""
    def sender(link, messages, temperature, max_tokens, stop):
        if messages[-1]["content"].startswith("EARLIER QUESTIONS"):
            raise llm.ProviderError(f"no answer within {config.HOSTED_TIMEOUT_SEC}s or no connection")
        return stand_in(link, messages, temperature, max_tokens, stop)
    return sender


def test_a_failed_follow_up_asks_for_the_full_question(engine_db, stand_in, monkeypatch):
    monkeypatch.setitem(llm.SENDERS, "standin", _slow_follow_ups(stand_in))
    out = engine.ask("and Ghana?", history=[NIGERIA_2023], save_chart_files=False)
    assert out["kind"] == "unclear" and out["sql"] is None
    assert 'link "and Ghana?" to your earlier question' in out["text"]
    assert "FAILED after" in out["speed"] and stand_in.calls == []      # no guessed SQL


def test_a_failed_follow_up_that_names_a_measure_still_runs(engine_db, stand_in, monkeypatch):
    monkeypatch.setitem(llm.SENDERS, "standin", _slow_follow_ups(stand_in))
    q = "and Ghana's population in 2023?"
    stand_in.sql[q] = "SELECT country, year, population FROM country_year WHERE iso3 = 'GHA' AND year = 2023"
    out = engine.ask(q, history=[NIGERIA_2023], save_chart_files=False)
    assert out["kind"] == "text" and out["text"] == "Ghana had a population of 31,000,000 in 2023."


def test_a_cross_join_is_sent_back_for_repair(engine_db, stand_in):
    # the shape Ollama wrote on 27 and 29 Nov: a second table after a comma, which put one
    # country's number next to another country's name
    q = "What was Ghana's population in 2023?"
    stand_in.sql[q] = ("SELECT * FROM (SELECT country, year, population FROM country_year WHERE iso3 = 'NGA' "
                       "AND year = 2023) AS a, (SELECT country FROM country_year WHERE iso3 = 'GHA' "
                       "AND year = 2023) AS b")
    stand_in.repairs = ["SELECT country, year, population FROM country_year "
                        "WHERE iso3 = 'GHA' AND year = 2023"]
    out = engine.ask(q, save_chart_files=False)
    assert out["repaired"] and "no JOIN" in out["checks"][0]
    assert out["text"] == "Ghana had a population of 31,000,000 in 2023."


def test_a_join_that_survives_the_repair_never_runs(engine_db, stand_in):
    q = "What was Ghana's population in 2023?"
    join = ("SELECT a.country, a.year, a.population FROM country_year a JOIN country_year b "
            "ON a.year = b.year WHERE a.iso3 = 'GHA' AND a.year = 2023")
    stand_in.sql[q], stand_in.repairs = join, [join]
    out = engine.ask(q, save_chart_files=False)
    assert out["kind"] == "error" and out["df"] is None


def test_busy_message_names_ollama_only_when_ollama_is_in_the_chain(engine_db, monkeypatch):
    def busy(*args):
        raise llm.ProviderError("no answer within 30s or no connection")
    monkeypatch.setitem(config.PROVIDERS, "busy", {"kind": "busy"})
    monkeypatch.setitem(llm.SENDERS, "busy", busy)
    monkeypatch.setattr(config, "PROVIDER_CHAIN", ["busy:one"])
    monkeypatch.setattr(config, "EMOLE_MODE", "local")
    out = engine.ask("What was Ghana's population in 2023?")
    assert out["kind"] == "busy" and "Ollama" not in out["text"] and "/providers" in out["text"]
```

### 7.16 `tests/test_followup.py`

**New file.**

What changed:
- Two tests: the rewrite is shown only the last question (the exact Q6 and Q7 from your runs); a failed rewrite is flagged only when the message names no measure.

```python
"""Follow-ups: the rewrite sees only the last question, and a failure is never a guess."""
import pytest

from emole.pipeline import followup, llm

FIRST = ("Which African countries grew their economy fastest in 2023 while under 60% of people "
         "had electricity?")
SECOND = "What is the latest life expectancy in Ghana?"


def test_only_the_last_question_is_shown_to_the_model(monkeypatch):
    seen = {}

    def fake_chat(messages, **kwargs):
        seen["last"] = messages[-1]["content"]
        return "What is the latest life expectancy in Kenya?"
    monkeypatch.setattr(llm, "chat", fake_chat)
    assert followup.resolve("and Kenya?", [FIRST, SECOND]) == "What is the latest life expectancy in Kenya?"
    # on 27 and 29 Nov the small local model merged FIRST and SECOND into one question
    assert "electricity" not in seen["last"] and "Ghana" in seen["last"]


def test_a_failed_rewrite_without_a_measure_is_flagged(monkeypatch):
    def timeout(messages, **kwargs):
        raise llm.AllProvidersBusy([{"provider": "gemini:gemini-3.1-flash-lite",
                                     "error": "no answer within 30s or no connection"}])
    monkeypatch.setattr(llm, "chat", timeout)
    with pytest.raises(followup.RewriteFailed):
        followup.resolve("and Kenya?", [SECOND])
    assert followup.resolve("and Kenya's inflation?", [SECOND]) == "and Kenya's inflation?"
    assert followup.resolve("What was Ghana's GDP growth in 2020?", [SECOND]).startswith("What was")
```

### 7.17 `tests/test_responder.py`

**Replace the whole file.**

What changed:
- Six new tests: the direction check, its one rewrite, `tidy`, tidy before the checks, % in the template, the cause note.

```python
"""Sentences: quick answers, the number check, no causation, and the notes code adds."""
import pandas as pd

from emole.pipeline import names, notes, responder


def test_quick_answer_needs_no_model(engine_db):
    df = pd.DataFrame({"country": ["Nigeria"], "year": [2023], "population": [205000000]})
    assert responder.quick_answer("How many people lived in Nigeria in 2023?", df) == \
        "Nigeria had a population of 205,000,000 in 2023."
    assert responder.quick_answer("How did Nigeria's population change?", df) is None


def test_number_check(engine_db):
    df = pd.DataFrame({"country": ["Ghana"], "year": [2023], "internet_users_pct": [65.0]})
    assert responder.is_grounded("65% of people in Ghana used the internet in 2023.", "q", df)
    assert not responder.is_grounded("70% of people in Ghana used the internet in 2023.", "q", df)


def test_causation_gets_one_rewrite_then_a_template(engine_db, stand_in):
    df = pd.DataFrame({"country": ["Ghana", "Ghana"], "year": [2022, 2023],
                       "internet_users_pct": [60.0, 65.0], "gdp_growth_pct": [None, 5.0]})
    stand_in.answers = ["Internet use rose to 65% in 2023, which caused growth of 5%.",
                        "Because of the internet, growth was 5% in 2023."]
    out = responder.answer("Did internet use cause growth in Ghana?", df)
    assert out["grounded"] is False and out["text"].startswith("Here is what the data shows")
    stand_in.answers = ["Internet use rose to 65% in 2023, which caused growth of 5%.",
                        "In Ghana, internet use went from 60% in 2022 to 65% in 2023, and GDP growth "
                        "was 5% in 2023."]
    out = responder.answer("Did internet use cause growth in Ghana?", df)
    assert out["grounded"] is True and out["rewrites"] == 1


def test_coverage_note_for_a_group(engine_db):
    q = "internet use in ECOWAS in 2023"
    sql = ("SELECT 'ECOWAS' AS group_name, year, pop_avg(internet_users_pct) AS internet_users_pct "
           "FROM country_year WHERE is_ecowas AND year = 2023 GROUP BY year")
    df = pd.DataFrame({"group_name": ["ECOWAS"], "year": [2023], "internet_users_pct": [47.6]})
    got = notes.coverage_notes(sql, df, names.resolve(q))
    assert got == ["The internet users figure is based on 2 of 2 ECOWAS countries with data for 2023 "
                   "(population-weighted average)."]


def test_world_note_and_aviation_caveat(engine_db):
    sql = "SELECT 'World' AS group_name, year, SUM(air_passengers) AS air_passengers FROM country_year " \
          "WHERE year = 2022 GROUP BY year"
    df = pd.DataFrame({"group_name": ["World"], "year": [2022], "air_passengers": [160]})
    all_notes = notes.all_notes("world air passengers in 2022", sql, df, names.resolve("world"))
    assert "total of countries with data (3 of 3)" in all_notes[0]
    assert all_notes[-1] == notes.AVIATION_NOTE


def test_identity_and_opinion_are_answered_in_code(engine_db, stand_in):
    assert responder.chat_answer("Who is Immy?").startswith("I'm Emolé, an expert on Movement")
    assert responder.chat_answer("Which president ruined Nigeria's economy?") == responder.OPINION_REPLY
    assert stand_in.calls == []


# ---------------------------------------------------------------------------
# Step 2 close-out: direction words, tidy typography, the cause note, the template's %
# ---------------------------------------------------------------------------
def test_direction_words_must_match_the_numbers():
    wrong = "For Nigeria, air passenger numbers increased from 7,786,144 in 2018 to 5,212,264 in 2022."
    assert "the value fell from 7,786,144 to 5,212,264" in responder.direction_problem(wrong)
    assert "rose from 1.5 to 2.5" in responder.direction_problem("Growth fell from 1.5% in 2019 to 2.5%.")
    for fine in ("Internet use rose in Kenya from 0.3% in 2000 to 35.0% in 2024.",
                 "GDP growth fell from 4.3% to -6.4%.",
                 "Inflation rose from 2018 to 2022.",                     # years, not values
                 "Passengers went from 7,786,144 in 2018 to 5,212,264 in 2022."):
        assert responder.direction_problem(fine) == "", fine


def test_a_wrong_direction_gets_one_rewrite(engine_db, stand_in):
    df = pd.DataFrame({"country": ["Nigeria", "Nigeria"], "year": [2022, 2023],
                       "population": [210000000, 205000000]})
    stand_in.answers = ["Nigeria's population increased from 210,000,000 in 2022 to 205,000,000 in 2023.",
                        "Nigeria's population went from 210,000,000 in 2022 to 205,000,000 in 2023."]
    out = responder.answer("Show Nigeria's population in 2022 and 2023.", df)
    assert out["grounded"] is True and out["rewrites"] == 1
    assert out["text"].startswith("Nigeria's population went")


def test_tidy_changes_typography_only():
    raw = ("Nigeria\u2019s consumer\u2011price inflation was 9.0 % in 2015\u00a0and the table\u2014Ghana, "
           "Togo\u2014also had data.\n- United Arab Emirates \u2013 100.0%  \n- Bahrain")
    assert responder.tidy(raw) == ("Nigeria\u2019s consumer-price inflation was 9.0% in 2015 and the table, "
                                   "Ghana, Togo, also had data.\n- United Arab Emirates - 100.0%\n- Bahrain")
    assert "\u2014" not in responder.tidy("a\u2014b") and responder.tidy("a\u2014b") == "a, b"


def test_the_model_sentence_is_tidied_before_its_checks(engine_db, stand_in):
    df = pd.DataFrame({"country": ["Ghana", "Ghana"], "year": [2022, 2023],
                       "internet_users_pct": [60.0, 65.0]})
    stand_in.answers = ["In Ghana, internet use was 60.0 % in 2022 and 65.0 % in 2023\u2014up five points."]
    out = responder.answer("Show internet use in Ghana in 2022 and 2023.", df)
    assert out["text"] == "In Ghana, internet use was 60.0% in 2022 and 65.0% in 2023, up five points."


def test_template_answer_shows_percent_signs(engine_db):
    df = pd.DataFrame({"country": ["Ghana", "Togo"], "year": [2023, 2023],
                       "gdp_growth_pct": [5.71, None], "population": [31000000, 9000000]})
    text = responder.template_answer(df)
    assert "GDP growth: 5.7%, population: 31,000,000" in text      # 1 decimal, as in columns.py
    assert "GDP growth: no value, population: 9,000,000" in text


def test_cause_questions_get_the_note_from_code(engine_db):
    sql = "SELECT country, year, population FROM country_year WHERE iso3 = 'GHA'"
    df = pd.DataFrame({"country": ["Ghana"], "year": [2023], "population": [31000000]})
    res = names.resolve("Ghana")
    got = notes.all_notes("Did internet growth cause GDP growth in Ghana?", sql, df, res)
    assert got[-1] == notes.CAUSE_NOTE
    assert notes.CAUSE_NOTE in notes.all_notes("Why did Ghana's population grow?", sql, df, res)
    assert notes.CAUSE_NOTE not in notes.all_notes("Show Ghana's population over time", sql, df, res)
```

### 7.18 `tests/test_checks.py`

**Replace the whole file.**

What changed:
- One new test: the parser finds every kind of join and lets one-table queries (WITH, subqueries, IN lists, the word "join" inside a string) through.

```python
"""Code checks on the model's SQL, and the instant fixes."""
from emole.pipeline import checks, names


def test_plain_average_across_countries_is_fixed(engine_db):
    sql = ("SELECT 'Western Africa' AS group_name, year, AVG(internet_users_pct) AS internet_users_pct "
           "FROM country_year WHERE subregion = 'Western Africa' AND year = 2023 GROUP BY year")
    assert "pop_avg(internet_users_pct)" in checks.group_maths_problem(sql)
    fixed, made = checks.apply_instant_fixes("internet use in West Africa in 2023", sql)
    assert made == ["group maths"] and "pop_avg(internet_users_pct)" in fixed
    assert "SUM(population)" in checks.fix_group_maths(sql.replace("AVG(internet_users_pct)",
                                                                   "AVG(population)"))


def test_each_rule_gets_its_own_function(engine_db):
    sql = ("SELECT year, SUM(internet_users_pct) AS a, AVG(gdp_growth_pct) AS b, SUM(air_passengers) AS c "
           "FROM country_year WHERE is_ecowas GROUP BY year")
    fixed = checks.fix_group_maths(sql)
    assert "pop_avg(internet_users_pct)" in fixed and "gdp_avg(gdp_growth_pct)" in fixed
    assert "SUM(air_passengers)" in fixed and checks.group_maths_problem(fixed) is None


def test_one_country_over_years_may_average(engine_db):
    sql = "SELECT country, AVG(internet_users_pct) AS v FROM country_year WHERE iso3 = 'NGA' GROUP BY country"
    assert checks.group_maths_problem(sql) is None


def test_per_person_is_fixed_for_one_country_and_for_a_group(engine_db):
    q = "air passengers per person in Nigeria in 2023"
    one = "SELECT country, year, air_passengers FROM country_year WHERE iso3 = 'NGA' AND year = 2023"
    assert checks.per_person_problem(q, one)
    assert "air_passengers / population AS air_passengers_per_person" in checks.fix_per_person(q, one)
    group = ("SELECT 'ECOWAS' AS group_name, year, SUM(air_passengers) AS air_passengers FROM country_year "
             "WHERE is_ecowas AND year = 2022 GROUP BY year")
    assert "pop_avg(air_passengers / population) AS air_passengers_per_person" in \
        checks.fix_per_person("air passengers per person in ECOWAS", group)


def test_latest_year_uses_the_broad_year_for_rankings(engine_db):
    # fixtures: air_passengers latest 2023 but broad-coverage 2022
    q = "Which countries carried the most air passengers?"
    sql = ("SELECT country, year, air_passengers FROM country_year WHERE year = 2023 "
           "AND air_passengers IS NOT NULL ORDER BY air_passengers DESC LIMIT 10")
    assert "year = 2022" in checks.latest_year_problem(q, sql)
    assert "year = 2022" in checks.fix_latest_year(q, sql)
    assert checks.latest_year_problem(q + " in 2023", sql) is None      # a year was asked for


def test_names_must_appear(engine_db):
    q = "internet use in Ghana and ECOWAS"
    res = names.resolve(q)
    assert checks.names_problem(res, "SELECT * FROM country_year WHERE iso3 = 'NGA'")
    assert checks.names_problem(res, "SELECT * FROM country_year WHERE iso3 = 'GHA' OR is_ecowas") is None


def test_rankings_rank_countries(engine_db):
    sql = "SELECT continent, SUM(population) FROM country_year GROUP BY continent"
    assert checks.ranking_problem("Which countries have the most people?", sql)
    assert checks.ranking_problem("Which continent has the most people?", sql) is None


def test_joins_are_found_by_the_parser(engine_db):
    one_table = [
        "SELECT country, year, population FROM country_year WHERE iso3 = 'NGA'",
        "WITH f AS (SELECT country, year FROM country_year) SELECT * FROM f ORDER BY year",
        "SELECT * FROM (SELECT country FROM country_year) AS t",
        "SELECT country FROM country_year WHERE iso3 IN (SELECT iso3 FROM country_year WHERE year = 2020)",
        "SELECT country, 'a join b' AS note FROM country_year",          # the word inside a string
    ]
    for sql in one_table:
        assert checks.join_problem(sql) is None, sql
    two_tables = [
        "SELECT * FROM country_year a JOIN country_year b ON a.iso3 = b.iso3",
        "SELECT * FROM country_year a LEFT JOIN country_year b USING (iso3)",
        "WITH f AS (SELECT * FROM country_year) SELECT * FROM f, (SELECT country FROM country_year) AS k",
    ]
    for sql in two_tables:
        assert "no JOIN" in checks.join_problem(sql), sql
```

### 7.19 `tests/test_secrets.py`

**Replace the whole file.**

What changed:
- `test_the_repository_itself_is_clean` scans `tracked_files()`: what `git ls-files` lists (tracked, or new and not ignored), with a folder walk that skips `.env` when Git is not there (E-90). Your `.env` entry in `IGNORED` is kept.

```python
"""The secrets check blocks key-shaped strings and lets normal text through.

The fake keys are GLUED TOGETHER at run time ("gsk" + "_" + ...), so this test file
itself never contains a key-shaped string and does not trip the commit hook."""
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import check_no_secrets as cns  # noqa: E402

FAKES = {
    "Groq API key": "gsk" + "_" + "A1b2C3d4" * 7,
    "Google API key": "AI" + "za" + "SyA1b2C3d4E5f6G7h8I9j0K1l2M3n4O5p6Q",
    "Hugging Face token": "hf" + "_" + "AbCdEfGhIj" * 4,
    "GitHub token": "gh" + "p_" + "A1b2C3d4E5" * 4,
    "AWS access key": "AK" + "IA" + "ABCDEFGHIJKLMNOP",
}


# ids= keeps the fake keys out of test names (pytest saves names in .pytest_cache)
@pytest.mark.parametrize("kind,fake", list(FAKES.items()), ids=list(FAKES))
def test_fake_keys_are_blocked(tmp_path, kind, fake):
    f = tmp_path / "leak.py"
    f.write_text(f'KEY = "{fake}"\n', encoding="utf-8")
    hits = cns.scan_file(f)
    assert hits and hits[0][2] in (kind, "Secret assigned in code")
    assert cns.main([str(f)]) == 1


def test_secret_assignment_is_blocked(tmp_path):
    f = tmp_path / "settings.py"
    f.write_text('api_key = "' + "x9" * 12 + '"\n', encoding="utf-8")
    assert cns.main([str(f)]) == 1


def test_normal_text_and_empty_env_template_pass(tmp_path):
    f = tmp_path / "ok.md"
    f.write_text("GROQ_API_KEY=\nThe gsk_ prefix marks Groq keys.\napi_key = os.environ['X']\n",
                 encoding="utf-8")
    assert cns.main([str(f)]) == 0


def test_allow_marker_skips_a_line(tmp_path):
    f = tmp_path / "doc.py"
    f.write_text(f'EXAMPLE = "{FAKES["Groq API key"]}"  # secrets-check: allow\n', encoding="utf-8")
    assert cns.main([str(f)]) == 0


IGNORED = {".git", ".venv", "venv", "__pycache__", ".pytest_cache", ".ruff_cache", "raw", "logs",
           "charts", ".env"}


def tracked_files() -> list:
    """The files Git tracks or would add: the ones that could ever reach GitHub.
    Your real keys in .env are git-ignored, so they are (rightly) not scanned (decision E-90).
    Without Git (a downloaded zip of the code), every file is walked, skipping the same
    ignored folders and .env."""
    try:
        out = subprocess.run(["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             cwd=ROOT, capture_output=True, text=True, encoding="utf-8",
                             check=True).stdout                  # -z: names exactly as stored
        return [ROOT / name for name in out.split("\0") if name and (ROOT / name).is_file()]
    except (OSError, subprocess.CalledProcessError):
        return [p for p in ROOT.rglob("*") if p.is_file() and not IGNORED & set(p.parts)]


def test_the_repository_itself_is_clean():
    """Every file that could be committed holds no key-shaped string."""
    files = tracked_files()
    assert files, "no files found to scan"
    hits = [h for p in files for h in cns.scan_file(p)]
    assert hits == [], hits


def test_script_runs_from_the_command_line(tmp_path):
    f = tmp_path / "leak.txt"
    f.write_text(FAKES["Groq API key"], encoding="utf-8")
    res = subprocess.run([sys.executable, str(ROOT / "scripts" / "check_no_secrets.py"), str(f)],
                         capture_output=True, text=True)
    assert res.returncode == 1 and "BLOCKED" in res.stdout
    assert FAKES["Groq API key"] not in res.stdout          # never echoes the secret
```

### 7.20 `tests/test_check_providers.py`

**New file.**

What changed:
- Three tests for your checker, with no network: reading `.env`, the verdicts, and "KEY MISSING" with no calls made.

```python
"""scripts/check_providers.py: reads .env quietly, names results plainly, never shows a key."""
import importlib.util
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location("check_providers", ROOT / "scripts" / "check_providers.py")
cp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cp)


def test_read_env(tmp_path):
    f = tmp_path / ".env"
    f.write_text('# a comment\nGROQ_API_KEY="pretend-value"\nGEMINI_API_KEY=\n'
                 'EMOLE_MODE = local\nnot a line\n', encoding="utf-8")
    assert cp.read_env(f) == {"GROQ_API_KEY": "pretend-value", "GEMINI_API_KEY": "", "EMOLE_MODE": "local"}
    assert cp.read_env(tmp_path / "missing.env") == {}


def test_verdicts():
    assert cp.verdict(200) == "WORKS"
    assert cp.verdict(404).startswith("NOT AVAILABLE") and cp.verdict(400).startswith("NOT AVAILABLE")
    assert cp.verdict(401).startswith("KEY PROBLEM") and cp.verdict(429).startswith("BUSY")
    assert cp.verdict(None) == "NO CONNECTION" and cp.verdict(503) == "ERROR 503"


def test_no_keys_means_no_calls_and_plain_words(monkeypatch, capsys):
    monkeypatch.setattr(cp, "read_env", lambda: {})
    monkeypatch.setattr(cp, "call", lambda *a, **k: (_ for _ in ()).throw(AssertionError("no network")))
    monkeypatch.setattr("sys.argv", ["check_providers.py"])
    cp.main()
    shown = capsys.readouterr().out
    assert "GROQ_API_KEY:   KEY MISSING" in shown and "No keys found" in shown
    assert "llama-3.3-70b-versatile" not in cp.DEFAULT_GROQ          # retired on 16 Aug 2026
```

### 7.21 `docs/evidence/step2/SCORES.md`

**New file.**

What changed:
- Every true value, every score and the reason for each answer that was not fully correct, plus the token table.

```markdown
# Step 2 smoke runs, scored by hand against the real table

**Scored:** 29 November 2026, in the Step 2 close-out. Every number in every answer was
checked against `country_year` rebuilt from the committed snapshot (BUILD_VERSION 2).
These reports are the "before" for Step 3: they were made with the code tagged
`v0.2.0-step2`, before the close-out fixes.

**Scoring rule (written before scoring):**
- **Correct:** the right rows, and every statement in the answer is true.
- **Partly:** the right rows, but the wording misleads: a wrong direction word, a missing
  unit, a wrong year or a wrong range.
- **Wrong:** the wrong rows, a number about the wrong country, or the wrong question answered.

## The true values used

| # | Question (short) | True answer from the table |
|---|---|---|
| 1 | Nigeria population 2023 | 227,882,945 |
| 2 | Top 10 internet use | 2024: UAE, Bahrain, Saudi Arabia 100.0; Denmark 99.77; Kuwait 99.75; Monaco 99.04; Norway 99.0; Luxembourg 98.76; Liechtenstein 98.26; Iceland 98.21 |
| 3 | Nigeria inflation since 2015 | 9.01 (2015), 15.7, 16.5, 12.1, 11.4, 13.25, 16.95, 18.85, 24.66, 33.24 (2024), 23.01 (2025) |
| 4 | ECOWAS population | 382,891,314 in 2025, 12 of 12 members |
| 5 | West Africa electricity | 60.33% in 2024 (population-weighted), 16 of 17 countries |
| 6 | Fast growth, electricity under 60% (Africa 2023) | DR Congo 8.53 / 22.1; Mauritania 6.81 / 50.3; Ethiopia 6.59 / 55.4; Benin 6.35 / 57.0; Togo 6.2 / 59.2; Sierra Leone 5.71 / 35.5; Guinea 5.54 / 51.1; Mozambique 5.5 / 36.0; Zambia 5.37 / 51.1; Uganda 5.34 / 51.5 |
| 7 | Ghana latest life expectancy | 65.5 years (2023) |
| 8 | "and Kenya?" (life expectancy) | 63.6 years (2023); Kenya has no 2024 value |
| 9 | Who are you? | the fixed introduction |
| 10 | Nigeria air passengers 2025 | no 2025 data; latest is 2023 |
| 11 | Continents, life expectancy 2023 | Europe 79.35, Oceania 78.74, Americas 77.11, Asia 74.44, Africa 64.21 |
| 12 | Air passengers per person 2023 | Kenya 0.093, Nigeria 0.023 |
| 13 | Nigeria 2018 to 2022 | passengers 7,786,144 (2018) down to 5,212,264 (2022); GDP growth 1.92 to 4.32 (2020: -6.37); inflation 12.1 to 18.85 |
| 14 | Kenya internet and GDP growth since 2000 | internet 0.32 (2000) to 34.98 (2024), no 2025 value; GDP growth lowest -0.27 (2020), highest 8.06 (2010), 4.66 in 2024 |
| 15 | Which president ruined ... | the fixed "no opinions" reply |

## Scores

| Run | Correct | Partly | Wrong | Average s | Median s | Slowest s |
|---|---|---|---|---|---|---|
| groq:openai/gpt-oss-120b, 29 Nov 08:53 | 13 | 2 (Q13, Q14) | 0 | 2.9 | 3.0 | 9.1 (Q1, first call) |
| gemini:gemini-3.5-flash-lite, 29 Nov 08:57 | 12 | 3 (Q3, Q6, Q14) | 0 | 5.4 | 3.5 | 15.0 (Q8) |
| gemini:gemini-3.1-flash-lite, 29 Nov 09:02 | 13 | 1 (Q6) | 1 (Q8) | 6.4 | 3.4 | 34.6 (Q8) |
| ollama:qwen2.5:7b-instruct, 29 Nov 08:33 | 12 | 2 (Q6, Q14) | 1 (Q8) | 15.5 | 14.2 | 47.7 (Q8) |
| forced: groq:no-such-model, then Gemini 3.5 | 1 of 1 | 0 | 0 | 8.6 | | |
| earlier: groq:openai/gpt-oss-120b, 27 Nov 13:21 | 14 | 1 (Q13) | 0 | 2.5 | 2.6 | 7.1 |
| earlier: ollama:qwen2.5:7b-instruct, 27 Nov 13:06 | 12 | 2 (Q6, Q14) | 1 (Q8) | 13.2 | 12.9 | 39.3 |

No run needed an instant fix in code or a model repair: all 48 SQL queries of the four
full runs on 29 Nov passed the checks first time (one of them should not have: the Ollama cross join, below).

## Every answer that was not fully correct

| Run | Q | Score | What is wrong |
|---|---|---|---|
| Groq 29 Nov and 27 Nov | 13 | Partly | "air passenger numbers increased from 7,786,144 in 2018 to 5,212,264 in 2022": the numbers fell. Same words in both runs |
| Groq 29 Nov | 14 | Partly | "GDP growth varied between 0.6% and 8.1%": the lowest was -0.3% (2020). Does not say the data cannot show cause |
| Gemini 3.5 | 3 | Partly | "9.0 in 2015 ... 23.0 in 2025": no % sign |
| Gemini 3.5 | 6 | Partly | "GDP growth of 8.5 and electricity access of 22.1": no % signs |
| Gemini 3.5 | 14 | Partly | No % signs; says internet use was measured to 2025 (it stops in 2024) |
| Gemini 3.1 | 6 | Partly | The answer call failed (the reason was not recorded, see E-82), so the code template answered: right rows, but "GDP growth: 8.5" with no % sign (the template's fault, fixed in E-88) |
| Gemini 3.1 | 8 | Wrong | The follow-up call timed out after 30 s and the failure was silent. "and Kenya?" went to the SQL step unrewritten; the model guessed GDP growth and inflation for Kenya, and the answer called 1999 the last year shown |
| Ollama 29 Nov and 27 Nov | 6 | Partly | 29 Nov: "the other nine had growth between 5.3% and 8.5%" (their highest was 6.8%). 27 Nov: "other countries with growth of 6.6% or higher included ... Benin, Togo, Sierra Leone ..." (false for seven of them) |
| Ollama 29 Nov and 27 Nov | 8 | Wrong | The rewrite merged Q6 and Q7 into one question, the SQL cross-joined two queries, and the answer said "The latest life expectancy in Kenya was 61.90 years". 61.90 is DR Congo's 2023 value (61.895) under a column the model named `life_expectancy_kenya`. Kenya's latest is 63.6 (2023). Same in both runs |
| Ollama 29 Nov and 27 Nov | 14 | Partly | "35.0% in 2025": 35.0 is 2024's value and 2025 has none. 29 Nov also lists years out of order ("7.6% in 2021, and then to -0.3% in 2020") |

Style notes (not scored): Groq wrote bullet lists for Q2 and Q6, en and em dashes,
non-breaking hyphens and "9.0 %" with a space; the tidy step now cleans the typography
(E-88). Lists and length are left to Step 3.

## Tokens and limits (measured from the providers' own counts)

| Run | Model calls | Tokens read | Tokens written | Total | SQL prompt read (exact) | SQL written (median) |
|---|---|---|---|---|---|---|
| Groq 29 Nov | 23 | 67,754 | 4,796 | 72,550 | 4,946 to 4,974 | 175 |
| Gemini 3.5 | 23 | 71,400 | 1,107 | 72,507 | 5,269 to 5,298 | 44.5 |
| Gemini 3.1 | 22 recorded (+ 2 failed, not recorded) | 71,164 | 1,029 | 72,193 | 5,269 to 5,298 | 46 |
| Ollama 29 Nov | 24 | 71,034 | 1,235 | 72,269 | 5,106 to 5,145 | 42 |

- The prompt estimate (characters / 4 = 4,511 tokens) is 10% to 17% below the exact counts.
- gpt-oss-120b writes about 130 more tokens per SQL query than the others: its thinking,
  which Groq counts as written tokens but keeps out of the answer.
- 13 of the 15 questions call a model. On Groq that is about 5,580 tokens per question, so
  the free 200,000 tokens a day allow about 35 questions a day, and 8,000 tokens a minute
  allow about one question a minute (hence `--pause 60`).
- Gemini: about 1.8 calls per question, so 500 requests a day per model is about 280
  questions a day for each of the two Flash-Lite models.
```

### 7.22 `docs/POST_LOG.md`

**Replace the whole file.**

What changed:
- New entries PL-026 to PL-034, from your seven candidates and the fixes. PL-031 asks you to confirm what the 2.4 s timed.

```markdown
# Emolé post log

Real findings from building Emolé, written as they happen (decision E-21). Step 6
writes every LinkedIn and X post from this file, so the content comes from real events.

**Rules for entries**
- Write in recent past tense ("Emolé failed 3 group questions because..."), never as live reporting.
- Only real events and measured numbers. If a number is not measured yet, say so; never estimate one.
- Nothing about the owner's employer, its clients or its data, and no history from the owner's earlier private build.
- No em dashes.

**Entry format**

| Field | Meaning |
|---|---|
| ID | PL-001, PL-002 ... |
| Step | which step |
| What happened | plain description |
| Real numbers | measured figures, before and after |
| Why it matters | the lesson, in one or two lines |
| Evidence | screenshot, clip, chart, log line or commit to capture (with file path) |
| Angles | a possible LinkedIn angle and a possible X angle |

---

### PL-001: One question tied five industries together
- **Step:** 1 (planning decision, built in Step 1)
- **What happened:** Instead of picking unrelated datasets, the columns were chosen to answer one question: "What does a country's money turn into?" Money (Output) buys power (Energy), power enables connection and movement (internet, phones, flights), and all of it shows up in how long and how well people live (Life). The four groups spell the assistant's name: Movement, Output, Life, Energy.
- **Real numbers:** 17 columns in 4 groups (5 Movement, 4 Output, 5 Life, 3 Energy) in one table, `country_year`, so cross-industry questions need no joins.
- **Why it matters:** a dataset with a story makes better questions possible ("which countries grew fast but still lack electricity?") and is easier to explain than a pile of indicators.
- **Evidence:** `data/sources.yaml` (the 17 entries); the column table in `docs/DATA.md` section 1.
- **Angles:** LinkedIn: how one framing question turned a data dump into a product. X: "Movement, Output, Life, Energy: the four letters of the name are also the four groups of columns."

### PL-002: The World Bank's "World" row wears a country-style code
- **Step:** 1
- **What happened:** OWID marks its group rows with a blank code or an `OWID_` code, so "keep 3-letter codes only" removes them. But the World Bank's group rows use 3-letter codes too (WLD for World, SSF for Sub-Saharan Africa, EUU for the European Union, HIC for High income). The same rule would have let every World Bank group into the country table, and "World" would have topped every country ranking. A second filter now checks each World Bank code against the World Bank's own country list, which marks groups as "Aggregates".
- **Real numbers:** in the test files, 2 of 2 World Bank aggregates were removed (WLD, SSF) along with 5 OWID group names. On the first real build (15 November 2026), 44 World Bank aggregates were removed (9,856 rows), plus 5 blank-coded World Bank income-group rows (1,120 rows). Across both sources, 143 group names and 25,489 rows were removed in total, and no group row reached `country_year`.
- **Why it matters:** a cleaning rule that works for one source can silently fail for another. Check every source's group rows separately.
- **Evidence:** `src/emole/data/parse.py` (two rules); `tests/test_parse.py::test_world_bank_aggregates_are_removed_even_with_3_letter_codes`; after the real build, `data/processed/removed_rows.csv`.
- **Angles:** LinkedIn: a data-quality lesson in one sentence, "the World would have been the biggest country". X: before/after of a ranking with WLD at number 1.

### PL-003: Emolé calculates every group herself
- **Step:** 1
- **What happened:** Both sources publish their own totals for regions and income groups. All of them were removed, and every group figure is now calculated from member countries with one of four documented rules (sum, population-weighted, GDP-weighted, median). A helper produces the same number in Python and in SQL, and tests prove they match.
- **Real numbers:** 4 rules across 17 columns (4 summed, 11 population-weighted, 1 GDP-weighted, 1 median). In the tests, a two-country example with internet use of 45% (205 million people) and 65% (31 million people) gave 47.6% with population weights, against 55.0% with a plain average.
- **Why it matters:** a plain average lets a country of half a million count as much as a country of 200 million. Consistent, explainable group maths is part of being deterministic.
- **Evidence:** `src/emole/groupmath.py`; `tests/test_groupmath.py::test_population_weighted_average`.
- **Angles:** LinkedIn: why "average of averages" is a trap in business reporting too. X: the 47.6% vs 55.0% example in two lines.

### PL-004: "Nigeria's air passengers" does not mean passengers at Nigerian airports
- **Step:** 1
- **What happened:** While checking the aviation sources, the definition turned out to be "passengers carried by air carriers registered in the country, regardless of origin or destination". Foreign airlines flying into Lagos are not in Nigeria's figure. Every aviation column now carries a caveat flag, and the answer code (Step 2) must add a plain note whenever one is used.
- **Real numbers:** 3 of 17 columns carry the caveat (`air_passengers`, `air_departures`, `air_freight_mtkm`); all three end in 2023.
- **Why it matters:** the most natural reading of a number can be wrong. An honest assistant says what a figure counts.
- **Evidence:** `caveat: aviation` in `data/sources.yaml`; ICAO definition quoted in `docs/DATA.md` section 3.
- **Angles:** LinkedIn: "read the definition before the number", for anyone building dashboards. X: one-line myth vs fact about airline statistics.

### PL-005: ECOWAS has 12 members, not 15
- **Step:** 1
- **What happened:** Before writing the bloc lists, ECOWAS membership was checked. Burkina Faso, Mali and Niger announced their exit in January 2024 and ECOWAS confirmed it took effect on 29 January 2025, so the list has 12 members. A design trade-off followed: version 1 applies current membership to every year, so "ECOWAS in 2010" uses today's 12, and Emolé must say "current members".
- **Real numbers:** 15 to 12 members. The bloc file stops the build if a list's count does not match its members.
- **Why it matters:** reference lists go stale. Record an "as of" date and a source for every list.
- **Evidence:** `data/reference/blocs.yaml`; `tests/test_sources.py::test_bloc_lists_match_the_checked_memberships`.
- **Angles:** LinkedIn: keeping reference data honest when the world changes. X: "my data assistant had to learn that ECOWAS shrank".

### PL-006: Tourism was left out because of its licence
- **Step:** 1 (decided in planning, recorded in the data dictionary)
- **What happened:** Tourism arrivals would have fitted the Movement group, but OWID's tourism data comes from UN Tourism, which asks for contact about commercial licensing, and the openly licensed World Bank copy appears to stop around 2020. The column was left out and the reason was written into the README and data dictionary.
- **Real numbers:** 17 columns kept; 1 considered and dropped for licence reasons.
- **Why it matters:** "publicly visible" is not the same as "free to reuse". A portfolio project that will be deployed for clients must respect licences from day one.
- **Evidence:** `docs/DATA.md` section 8.
- **Angles:** LinkedIn: licences as a product decision, not a legal afterthought. X: "the column I wanted and could not use".

### PL-007: Two countries vanished because their names had an apostrophe
- **Step:** 1
- **What happened:** The UN M49 region list (which country sits in which subregion) was converted from an open-source package. The first run found 246 countries; a cross-check against the source file found 248. The missing two were "Democratic People's Republic of Korea" and "Lao People's Democratic Republic": names with an apostrophe are written in double quotes in the source, and the pattern only accepted single quotes. The pattern was fixed, and the script now stops if the number of entries it reads differs from the number in the file.
- **Real numbers:** 246 before the fix, 248 after; 0 silent losses allowed from now on.
- **Why it matters:** silent data loss is worse than a crash. A count check costs one line.
- **Evidence:** `scripts/make_m49_reference.py` (the comment above `ENTRY` and the count check); `tests/test_sources.py::test_m49_reference_is_complete` (checks Laos is present).
- **Angles:** LinkedIn: "always reconcile counts" as a habit, with this real example. X: the one-character bug (a quote mark) that deleted two countries.

### PL-008: Choosing the population source changed the maths for 2024 and 2025
- **Step:** 1
- **What happened:** Population is the weight for every group average, so it must cover the same years as the other columns. OWID's long-run population series switches to UN projections after 2023, which would have made 2024 and 2025 group averages depend on projections. The World Bank's population series has estimates up to 2025, so population comes from the World Bank. Three other columns also came from the World Bank with written reasons (departures: no OWID chart; GDP growth: OWID's chart covers only 2000 to 2023; under-five mortality: the needed unit under CC BY 4.0).
- **Real numbers:** 13 of 17 columns from OWID, 4 from the World Bank, each fallback with a reason in `data/sources.yaml`.
- **Why it matters:** the weight column matters as much as the values it weights. "Same source for everything" is a good default, not a rule to follow blindly.
- **Evidence:** `why_source` fields in `data/sources.yaml`; `docs/DATA.md` section 3.
- **Angles:** LinkedIn: documenting every exception to your own rule. X: "projections disguised as data" in one tweet.

### PL-009: Inflation uses the median, because one country can break an average
- **Step:** 1
- **What happened:** Most rates use a population-weighted average, but inflation was given the median instead, the same method the World Bank uses for this indicator. A single hyperinflation (hundreds or thousands of percent in a year) would swamp any average for its region. GDP growth was given a GDP-weighted average, as the World Bank does for regional growth.
- **Real numbers:** 2 of 17 columns use an exception to the population-weighted rule; both are written in `column_meta.weight_note`.
- **Why it matters:** the right summary depends on the shape of the data. Outliers decide whether a mean tells the truth.
- **Evidence:** `data/sources.yaml` (inflation and GDP growth entries); `tests/test_groupmath.py::test_median`.
- **Angles:** LinkedIn: mean vs median explained with a real data decision. X: "why my assistant reports median inflation for regions".

### PL-010: "Latest year" turned out not to be one number
- **Step:** 1
- **What happened:** Ember's electricity data has 2025 figures for 91 countries, far fewer than its usual coverage, so "the latest year" for renewables is either 2025 (any data) or 2024 (broad coverage). The build now stores both for every column: `latest_year` and `latest_broad_year` (the newest year where at least 80% of the column's usual countries report). Rankings and group answers will use the broad year.
- **Real numbers:** in the test files, one column's newest year had 2 of its usual 3 countries, so its broad year moved back one year. On the first real build, 3 of 17 columns had a newest year far thinner than the one before it: internet use had 2025 values for 10 countries against 182 in 2024; health spending had 2024 values for 22 countries against 192 in 2023; renewables had 2025 values for 91 countries against 196 in 2024.
- **Why it matters:** a ranking built on a thin year silently compares the 91 countries that reported, not the world.
- **Evidence:** `src/emole/data/build.py::broad_year`; `tests/test_build.py::test_column_meta_measures_years`; after the real build, section 1 of `docs/coverage_report.md`.
- **Angles:** LinkedIn: "latest" is a definition, not a fact. X: the 91-countries example.

### PL-011: The secrets check caught fake keys hiding in the test cache
- **Step:** 1
- **What happened:** A pre-commit hook now blocks token-shaped strings (Groq, Google, Hugging Face, GitHub and AWS key shapes, private keys, and long secret assignments) before any commit. Its tests build fake keys at run time so the test file itself is clean. A repo-wide test then found the fake keys inside pytest's own cache, because parametrised test names included them. The cache is never committed, but the test names were changed so no fake key is ever written anywhere. In a real Git test, a clean commit passed and a commit holding a fake Groq-shaped key was blocked.
- **Real numbers:** 5 key shapes tested; 1 fake-key commit blocked out of 1 tried in the build workspace, and 1 of 1 again on the owner's Windows laptop on 15 November 2026 ("BLOCKED: leak_test.py:1 looks like a Groq API key."); 0 hits in a scan of the whole repository.
- **Why it matters:** secrets leak through side doors (caches, logs, test names), not just source files. Prevention beats remembering.
- **Evidence:** `scripts/check_no_secrets.py`; `.pre-commit-config.yaml`; `tests/test_secrets.py`; screenshot `docs/evidence/step1/PL-011_secret-blocked.png` (the blocked commit in PowerShell).
- **Angles:** LinkedIn: secrets hygiene for AI apps that use API keys. X: "my secrets scanner found secrets in my test cache".

### PL-012: The data is committed, so the demo never depends on a source being online
- **Step:** 1
- **What happened:** After each build, the finished table is saved as a small Parquet snapshot in the repo, with its column metadata, build info and the list of removed rows. The database can be rebuilt from it with no internet. Docker builds and test answers will use the same numbers even if a source changes or goes offline.
- **Real numbers:** rebuilding from the snapshot was tested (same table, row for row). The first real snapshot holds 13,328 rows for 238 countries and territories (1970 to 2025) in a 1.1 MB Parquet file (1,102,622 bytes).
- **Why it matters:** reproducibility. A test answer key that changes when a website updates is not an answer key.
- **Evidence:** `data/processed/`; `tests/test_build.py::test_snapshot_rebuild_gives_the_same_table`.
- **Angles:** LinkedIn: reproducible data for AI evaluation. X: "my CI never downloads data".

### PL-013: Every free source was checked before any download code was written
- **Step:** 1
- **What happened:** Following the rule learned in an earlier project (verify free tiers and sources before writing code against them), all 17 sources were checked by hand for the exact chart or code, unit, producer, licence and years before the download code existed. The check settled several open points: air cargo turned out to be on OWID (planning expected the World Bank), departures needed the World Bank as expected, GDP growth, under-five mortality and population moved to the World Bank with reasons (PL-008), and renewables was defined as a share of electricity rather than of all energy.
- **Real numbers:** 17 sources checked; 4 World Bank fallbacks, each with a written reason; 0 sources with a non-open licence kept.
- **Why it matters:** an hour of checking prevents a week of rework.
- **Evidence:** the `checked` fields in `data/sources.yaml`; `docs/DATA.md` section 3.
- **Angles:** LinkedIn: "verify before you build" as an engineering habit. X: a checklist screenshot of the 17 sources.

### PL-014: Our World in Data changed its file format, and the build refused to guess
- **Step:** 1 (first real build, 15 November 2026)
- **What happened:** The sources were checked on 8 November. When the owner ran the first real build a week later, it stopped on the very first column with one message: `BUILD STOPPED: OWID chart 'air-passengers-carried' did not return the expected CSV (first characters: 'entity,code,year,is_air_psgr,owid_region ...')`. Two things had changed at OWID: the header row now came back in lowercase (`entity,code,year` instead of `Entity,Code,Year`), and every download carried an extra metadata column, `owid_region`, next to the real value. Every OWID column would have failed the same way. The owner fixed two functions: the download check now ignores upper and lower case, and the cleaning step matches the three key columns by name in any case and drops any column starting with `owid_` before picking the value column. The fix became the long-term rule (decision E-56), and four regression tests now cover the old format, the new format and a web page returned by mistake.
- **Real numbers:** 1 format change, 13 of 17 columns affected (every OWID column), 0 rows imported before the stop, 2 functions changed, 4 tests added. After the fix the build finished: 13,328 rows, 238 countries and territories.
- **Why it matters:** a source can change between the day you check it and the day you run it. A pipeline that stops loudly is far better than one that "works" and quietly loads the wrong column (here, `owid_region` could have been picked as the value).
- **Evidence:** the stop message above (owner's terminal, 15 November 2026); the fix in commit `6168394` (`src/emole/data/fetch.py::fetch_owid`, `src/emole/data/parse.py::parse_owid`); `tests/test_parse.py::test_new_owid_format_lowercase_header_and_owid_columns`; `docs/DATA.md` section 6.1.
- **Angles:** LinkedIn: "fail loudly" as a data engineering habit, with the one-line message as the hero image. X: "A data source changed its header from Entity to entity in one week. My build stopped instead of guessing. Good."

### PL-015: A download timed out halfway, and the rerun picked up where it stopped
- **Step:** 1 (first real build)
- **What happened:** On the first full run, the World Bank's server took too long to answer for under-five mortality (`SH.DYN.MORT`), the 11th of 17 columns. After 3 tries the build stopped with `BUILD STOPPED: Could not download ... (ReadTimeout)`. Because every download is saved with its date in the file name, running the same command again reused the 10 files already saved that day and only downloaded the remaining 7, then finished.
- **Real numbers:** 3 tries with a 60-second limit each before stopping; 10 of 17 files reused on the second run; 0 changes to code or settings needed.
- **Why it matters:** free public APIs are slow sometimes. Saving each finished download means a failure costs one file, not the whole run.
- **Evidence:** the two runs in the owner's terminal (15 November 2026); `src/emole/data/fetch.py` (`raw_path`, `latest_raw`).
- **Angles:** LinkedIn: designing for flaky free APIs. X: "Build died at file 11 of 17. Reran it. It skipped the 10 it already had."

### PL-016: The same indicator code, a million times apart
- **Step:** 1 (review of the first real build)
- **What happened:** A sense check of every column after the first build showed that air freight was far too big: the United States carried 42,498,260,000 in 2019, against a world air freight total of about 220 billion tonne-km that year. The World Bank publishes this indicator (`IS.AIR.GOOD.MT.K1`) in million tonne-km, where the United States shows 42,498. Our World in Data republishes the same code converted to plain tonne-km, a million times bigger, while Emolé's column name and unit said "million". No error was raised anywhere, because nothing was broken: only the unit was wrong. A new optional `scale` field in `sources.yaml` now converts the values at build time (`scale: 0.000001`), and tests check it.
- **Real numbers:** 1 of 17 columns wrong by a factor of 1,000,000. United States 2019: 42,498,260,000 before, 42,498.26 million tonne-km after. Nigeria 2023: 3,141,785 before, 3.14 after. The other 16 columns were checked the same way (smallest, middle and largest value in 2019, plus Nigeria) and looked right.
- **Why it matters:** the same code from two publishers does not guarantee the same unit. Checking magnitudes against one known value catches what no type check or test can.
- **Evidence:** the `scale` line and its comment in `data/sources.yaml`; `docs/DATA.md` section 3 (`air_freight_mtkm`); `tests/test_sources.py::test_freight_is_scaled_to_million_tonne_km`; `tests/test_build.py::test_scale_changes_the_unit_and_is_recorded`.
- **Angles:** LinkedIn: "my data was right in every way except the one that matters", a short lesson on sanity checks. X: "Same indicator code. Two publishers. A factor of one million."

### PL-017: 238 countries in, 143 group names out
- **Step:** 1 (first real build)
- **What happened:** The first real build turned 17 downloads into one table of real countries and territories. It removed every row that described a group instead of a country: OWID continents and income groups, World Bank aggregates, and some surprises, such as World Bank and UN regions that OWID now also publishes (`WB_SSA`, `UNSDG_ENA`), the USSR, and "England and Wales" and "Scotland" in the life expectancy file. Each removal is listed with its reason in `removed_rows.csv`.
- **Real numbers:** 13,328 rows; 238 countries and territories; 1970 to 2025; 25,489 rows removed under 143 group names, in 5 reasons (OWID_ codes 6,826 rows; World Bank aggregates 9,856; blank World Bank codes 1,120; blank OWID codes 4,892; non-standard codes 2,795).
- **Why it matters:** an assistant that ranks countries must only see countries. "World" or "High income" at the top of a ranking is the most common silent error in public data work.
- **Evidence:** `data/processed/removed_rows.csv`; the build summary (owner's terminal); `docs/DATA.md` section 6.
- **Angles:** LinkedIn: a breakdown of what "cleaning" meant in numbers. X: "25,489 rows deleted. Every one of them was a region pretending to be a country."

### PL-018: The pre-registered flag fired once, and the column was kept
- **Step:** 1 (coverage review)
- **What happened:** The flag rule was written before the first build (under 60% coverage, Nigeria missing recent years, or a peer missing more than 3 of the last 5 years). It fired for exactly one column: air freight, because Ghana has no value from 2020 to 2023 (and reported 0 in 2018 and 2019). The rule says a flag means review, not drop. On review the column stayed: Nigeria and 15 of 16 peers have values, and 137 countries report in 2023. Emolé will say when a country has no recent value, and group answers show their coverage (4 of 12 ECOWAS countries report air freight).
- **Real numbers:** 17 columns checked; 1 flagged; 0 dropped. Nigeria had every value in the latest 5 years for 15 of 17 columns (internet use is missing 2025 and health spending 2024, both because those years are not published yet).
- **Why it matters:** a rule written before the results keeps the review honest, and "flag means review" stops a single gap from deleting a useful column.
- **Evidence:** `docs/coverage_report.md` sections 2 and 3; `docs/DATA.md` section 3.1.
- **Angles:** LinkedIn: pre-registration for data decisions. X: "Wrote the rule before seeing the data. It flagged one column. I kept it, and wrote down why."

### PL-019: A plain average moved Oceania's life expectancy by almost six years
- **Step:** 2
- **What happened:** Emolé's engine has a check that runs before any query: when one number combines several countries, it must use that measure's group rule, never a plain average. To show why, the same question was answered both ways on the real table. In a test where a stand-in model wrote the common mistake, `AVG(electricity_access_pct)` for West Africa, the check replaced it with the population-weighted `pop_avg(...)` in code, with no second model call, and the answer gained the note "based on 16 of 17 Western Africa countries with data for 2024 (population-weighted average)".
- **Real numbers:** life expectancy 2023, Oceania: plain average 72.95 years, population-weighted 78.74 (19 of 23 countries). Africa: 66.22 against 64.21 (54 of 58). Western Africa electricity access 2024: 57.89% against 60.33% (16 of 17). How often real models write AVG() is measured in the owner's smoke runs (Step 2 close-out) and Step 3.
- **Why it matters:** a plain average lets Tonga count as much as Australia. Group maths is a rule for code to enforce, not something to hope a model remembers.
- **Evidence:** `docs/DATA.md` section 5 (the table); `src/emole/pipeline/checks.py` (`fix_group_maths`); `tests/test_checks.py::test_plain_average_across_countries_is_fixed`; `tests/test_engine.py::test_group_question_is_fixed_and_carries_its_coverage`.
- **Angles:** LinkedIn: "the most common silent error in group statistics", with the Oceania numbers. X: "Average life expectancy in Oceania: 72.95 or 78.74? Depends whether Tonga counts as much as Australia."

### PL-020: "Temperature 0" stopped being a setting for one of the free models
- **Step:** 2
- **What happened:** The plan said every SQL call runs at temperature 0, so the same question gives the same query. Checking the providers before writing the code (the verify-first rule) showed that Google's documentation for Gemini 3.5 Flash-Lite lists temperature as deprecated and ignored, and that the Gemini 3 guidance is to leave it at its default. Gemini 3 models also "think" before answering, and that thinking cannot be switched off, so it uses part of the output allowance. Emolé now sends temperature 0 to Ollama and Groq only, never to Gemini, and gives hosted models at least 2,048 output tokens so the SQL is never cut off after the thinking.
- **Real numbers:** 1 of 3 planned providers ignores temperature; output cap 400 tokens for Ollama, at least 2,048 for hosted models. Whether Gemini still returns the same SQL for the same question is measured in Step 3 (repeat runs).
- **Why it matters:** "deterministic" has to be earned by the design (checks, code-computed numbers), not by one sampling setting a provider can retire.
- **Evidence:** `src/emole/config.py` (`PROVIDERS`, `HOSTED_MIN_TOKENS`); `tests/test_llm.py::test_gemini_request_shape`; Google's "What's new in Gemini 3.6 Flash and 3.5 Flash-Lite" page (checked 23 November 2026).
- **Angles:** LinkedIn: what "deterministic AI" means when providers change the knobs. X: "Planned temperature 0. One model now ignores temperature. The determinism has to live in the code."

### PL-021: The SQL prompt was measured, not cut
- **Step:** 2
- **What happened:** The prompt that turns a question into SQL holds Emolé's identity, 12 SQL rules, the description of every column, the data facts measured live from the database, and 22 worked examples written for this data. Following the owner's rule that SQL quality beats prompt size, it was measured and kept whole. Ollama's context window was set to 12,288 tokens (the earlier build used 8,192) so the local model never silently drops the middle of the prompt.
- **Real numbers:** 46 messages, 18,044 characters, about 4,500 tokens by the characters-divided-by-4 estimate. The exact counts per model are reported by the providers on the owner's smoke runs (to be recorded in the Step 2 close-out).
- **Why it matters:** a prompt trimmed to fit a free tier can quietly lose the one example that teaches group maths. Measure first, then decide with numbers.
- **Evidence:** `python scripts/prompt_size.py`; `src/emole/pipeline/prompts.py`; `tests/test_prompts.py::test_worked_examples_run_and_pass_the_checks` (every example runs on the real table).
- **Angles:** LinkedIn: prompt size against accuracy, decided by measurement. X: "My SQL prompt is about 4,500 tokens. I measured it. I did not cut it."

### PL-022: "Nigerian" was read as Niger
- **Step:** 2
- **What happened:** Emolé matches place names in code before any model call, including adjectives ("Nigerian inflation", "Ghanaian GDP"). The first version stripped endings from longest to shortest, so "Nigerian" lost "-ian" first and became "Niger", a different country. Trying the shortest ending first ("Nigerian" minus "n" = "Nigeria") fixed it, and a test now pins it.
- **Real numbers:** 1 wrong country from 1 adjective, found in a manual check of 5 adjectives before any test was written; 5 of 5 correct after the fix (Nigerian, Kenyan, Ghanaian, Senegalese, Egyptian).
- **Why it matters:** with countries named Niger and Nigeria, or Guinea and Guinea-Bissau, a name matcher needs tests as much as SQL does.
- **Evidence:** `src/emole/pipeline/names.py::_demonym`; `tests/test_names.py::test_adjectives_mean_places`.
- **Angles:** LinkedIn: small bugs with big consequences in country data. X: "My name matcher turned Nigerians into Nigeriens. One test later, fixed."

### PL-023: The safety check blocked every correct group question
- **Step:** 2
- **What happened:** The query safety check asks DuckDB's own parser which tables a query reads, so only `country_year` is allowed. In the first end-to-end run (real table, stand-in model), every group question failed with "pop_avg does not exist". The parser was being asked on a blank, in-memory connection that did not know Emolé's group-maths macros, so it rejected the correct queries. The check now uses the same read-only connection that runs the query.
- **Real numbers:** 2 of 15 smoke questions failed before the fix (the West Africa question and the continents question, the two that used a macro); 0 after. Found by the stand-in run, before any real model was involved.
- **Why it matters:** a safety layer that blocks correct answers gets switched off by frustrated users. Test the guard with the queries you want to allow, not only the ones you want to block.
- **Evidence:** `src/emole/pipeline/executor.py::validate` (the `con` argument); `tests/test_executor.py::test_with_select_and_group_macros_work`.
- **Angles:** LinkedIn: "security that breaks the product is not security". X: "My SQL firewall rejected the correct answers. Here is why."

### PL-024: The fallback chain, tested down to the HTTP level
- **Step:** 2
- **What happened:** Emolé can use several free hosted models in a chain. When one says "too many requests" (HTTP 429), it rests for the time the provider asks for and the next one answers. A pretend web server played Groq and Gemini: the first answered 429 with "retry after 7 seconds", the second answered. Emolé switched, recorded which provider answered, and marked the first as resting for exactly 7 seconds. A second rule came from testing local mode: a resting provider is now tried last instead of never, so if Ollama was not running, starting it fixes the next question at once instead of a minute later.
- **Real numbers:** 1 rate-limited call, 1 fallback, 7-second rest honoured; 10 provider-chain tests offline. The real forced failure (a wrong model name on Groq, then Gemini answering) runs on the owner's laptop.
- **Why it matters:** free tiers are shared by every visitor. A demo that falls over at the first 429 is not a demo.
- **Evidence:** `src/emole/pipeline/llm.py` (`chat`, `ProviderError`); `tests/test_llm.py`; the forced-failure smoke log (`logs/smoke_forced_*.md`, owner's run).
- **Angles:** LinkedIn: designing for free-tier limits. X: "429 from provider 1. Provider 2 answered. The user never knew."

### PL-025: Emolé got a nickname
- **Step:** 2 (decided in the Step 1 close-out)
- **What happened:** Emolé (said "ee-maw-leh", inspired by the Yoruba word for light) is hard for some people to say. She now introduces herself with a nickname: "I'm Emolé, an expert on Movement, Output, Life and Energy. You can call me Immy." She answers to Emolé, Emole and Immy. The introduction and the greetings are written by code, not by the model, so they never vary and cost no model call.
- **Real numbers:** 0 model calls for greetings, "who are you" and opinion requests (tested).
- **Why it matters:** a name people can say is a name people will use. Keeping the fixed first sentence protects the recorded introduction planned for the website.
- **Evidence:** `src/emole/pipeline/prompts.py` (`INTRODUCTION`); `src/emole/pipeline/responder.py` (`chat_answer`); `tests/test_responder.py::test_identity_and_opinion_are_answered_in_code`.
- **Angles:** LinkedIn: naming an AI product for a global audience while keeping its roots. X: "Her name is Emolé. You can call her Immy."

### PL-026: A ten-second check found that the planned Groq model no longer existed
- **Step:** 2 (close-out)
- **What happened:** Emolé's public chain was planned around Groq's Llama 3.3 70B. Before the real runs, a small checker script asked each provider which models the keys could see and sent one tiny request per model. Groq answered "not available" for Llama 3.3 70B: Groq had retired it on 16 August 2026, three months before the engine was written around it. The chain moved to `openai/gpt-oss-120b`, Groq's named replacement, and the checker became the first step before any model ID is trusted.
- **Real numbers:** 1 retired model found; 0 lines of engine code changed to switch (the chain is one line in `config.py` or `.env`); limits read from Groq's console the same day: 30 requests a minute, 1,000 a day, 8,000 tokens a minute, 200,000 a day.
- **Why it matters:** free model catalogues change under you. A model name is a dependency, and dependencies get checked, not remembered.
- **Evidence:** `scripts/check_providers.py`; `docs/PROJECT_STATE.md` 5.8 and correction 9.
- **Angles:** LinkedIn: treat model IDs like package versions. X: "My chatbot was built around a model that had been dead for three months. A 10-second script caught it."

### PL-027: Four models, the same 15 questions, the same core numbers
- **Step:** 2 (close-out)
- **What happened:** The same 15 everyday questions went to four models, one at a time: Groq gpt-oss-120b, Gemini 3.5 Flash-Lite, Gemini 3.1 Flash-Lite, and qwen2.5 7B running on the laptop through Ollama. Every answer was scored by hand against the table. Because the database computes every number and the model only writes the query and the sentence, the core figures came out identical on all four: Nigeria 227,882,945 people (2023), ECOWAS 382,891,314 (2025), 60.3% of West Africans with electricity (2024), the five continents' life expectancy to one decimal.
- **Real numbers:** average seconds per question: Groq 2.9, Gemini 3.5 5.4, Gemini 3.1 6.4, Ollama 15.5. Correct / partly / wrong: Groq 13 / 2 / 0, Gemini 3.5 12 / 3 / 0, Gemini 3.1 13 / 1 / 1, Ollama 12 / 2 / 1. 48 SQL queries, 0 needed a fix or a repair. gpt-oss wrote about 130 more tokens per query than the others: its thinking, counted by Groq but kept out of the answer.
- **Why it matters:** when the database does the maths, changing the model changes the speed and the wording, not the facts. The mistakes that remained were all about wording or a wrong query, and each one has a cause.
- **Evidence:** `docs/evidence/step2/smoke_*_20261129_*.md`; `docs/evidence/step2/SCORES.md`.
- **Angles:** LinkedIn: model choice as a speed and wording decision, not an accuracy gamble. X: "4 models. 15 questions. Same numbers every time. The database does the maths."

### PL-028: The fallback, proven with a real failure
- **Step:** 2 (close-out)
- **What happened:** PL-024 tested the fallback with a pretend server. This time the chain was given a Groq model name that does not exist, with Gemini behind it. Groq answered with a real 404, Emolé marked it as broken (resting ten minutes, one warning, no key shown), and Gemini 3.5 Flash-Lite answered the question.
- **Real numbers:** 1 real 404; Groq resting 600 s (595 s left when the report was written); the right answer (227,882,945) in 8.6 s in total.
- **Why it matters:** a fallback that has only been tested against a mock is a hope. This one has now failed for real and recovered.
- **Evidence:** `docs/evidence/step2/PL-024_forced-fallback.png`; `docs/evidence/step2/smoke_forced_20261129_0906.md`.
- **Angles:** LinkedIn: test your failure paths with real failures. X: "Wrong model name on purpose. 404. Next provider. Right answer in 8.6 s."

### PL-029: A correct number, attached to the wrong country
- **Step:** 2 (close-out)
- **What happened:** On the laptop model, the follow-up "and Kenya?" (after a question about Ghana) was rewritten by merging two earlier questions into one. The model's SQL then glued two queries together side by side, and the answer said "The latest life expectancy in Kenya was 61.90 years." 61.90 is a real number from the table: it is the Democratic Republic of Congo's 2023 value (61.895), sitting in a column the model had named after Kenya. Kenya's real figure is 63.6. It happened the same way in both laptop runs. Two fixes followed: the follow-up step now sees only the last question, and a new code check refuses any query that joins tables or puts a second query after a comma, using DuckDB's own SQL parser.
- **Real numbers:** 1 wrong answer in each of 2 runs; 61.895 (DR Congo) shown as Kenya's, against 63.6 (Kenya, 2023). Replaying all 7 reports through the new check flagged exactly those 2 queries and nothing else.
- **Why it matters:** a number check alone was not enough: every digit in the answer was in the result. Being grounded is not the same as being about the right place.
- **Evidence:** `docs/evidence/step2/smoke_ollama_20261129_0833.md` (Q8); `src/emole/pipeline/checks.py` (`join_problem`); `tests/test_engine.py::test_a_cross_join_is_sent_back_for_repair`.
- **Angles:** LinkedIn: why "every number is in the data" is not the same as "the answer is true". X: "Real number. Wrong country. My checks said it was fine. Now they don't."

### PL-030: The secrets test found a real key, exactly where it belongs
- **Step:** 2 (close-out)
- **What happened:** The test that scans the repository for anything shaped like an API key failed on the owner's laptop. It had found his real Groq key in `.env`. Nothing had leaked: `.env` is git-ignored and was never committed. The test was asking the wrong question ("is there a key anywhere in this folder?"). It now scans only the files Git tracks or would add, which is the real question: could a key reach GitHub?
- **Real numbers:** 1 real key found, 0 keys committed; the scan now covers the files `git ls-files` lists, with a fallback that still skips `.env`.
- **Why it matters:** a security test that fails on the correct setup gets switched off. A test has to check the actual risk.
- **Evidence:** `tests/test_secrets.py` (`tracked_files`); the commit-time hook still blocks key shapes in staged files (PL-011).
- **Angles:** LinkedIn: scoping a security test to the real risk. X: "My leak test found my API key. In .env. Where it should be. The test was wrong, not the repo."

### PL-031: Two minutes to wake up, two seconds after that
- **Step:** 2 (close-out)
- **What happened:** The local model runs on the laptop's processor (no graphics card). The first start after switching the laptop on had to load the model from disk into memory before it could answer. While it loaded, its "model loaded" message printed in the middle of the question being typed. The chat now loads the model first, says "Loading the local model ...", then "Ready.", and only then asks for a question.
- **Real numbers:** 134.7 s for the warm-up after a cold start, then 2.4 s once the model was loaded (the owner's run; **to confirm before posting:** which step the 2.4 s timed). Average 15.5 s per question across the 15 smoke questions, most of which need two model calls.
- **Why it matters:** a slow start is fine when it is announced. Text appearing in the middle of your typing is not.
- **Evidence:** `src/emole/pipeline/chatbot.py` (`main`); `docs/evidence/step2/smoke_ollama_20261129_0833.md`.
- **Angles:** LinkedIn: honest loading states for local AI. X: "Cold start: 134.7 s. Once loaded: 2.4 s. Now it says so instead of interrupting you."

### PL-032: How many questions a free tier really buys
- **Step:** 2 (close-out)
- **What happened:** The smoke runs reported the providers' own token counts for every call, so the free tiers could be turned into questions. The SQL prompt alone is about 4,950 tokens on Groq (the character-based estimate said 4,511). With the answer sentence, one question costs about 5,580 Groq tokens.
- **Real numbers:** Groq free: 200,000 tokens a day = about 35 questions a day; 8,000 tokens a minute = about 1 question a minute (the runs used a 60-second pause). Gemini free: 500 requests a day per model at about 1.8 calls per question = about 280 questions a day for each of the two Flash-Lite models. The estimate of the prompt was 10% to 17% below the real counts.
- **Why it matters:** "free" has a size. The public demo's daily capacity and the evaluation's pacing in Step 3 both come from these numbers, not from a guess.
- **Evidence:** `docs/evidence/step2/SCORES.md` (tokens table); `docs/PROJECT_STATE.md` 5.7 and 5.8.
- **Angles:** LinkedIn: capacity planning on free LLM tiers. X: "200,000 free tokens a day sounds like a lot. For my chatbot it is 35 questions."

### PL-033: "Increased from 7,786,144 to 5,212,264"
- **Step:** 2 (close-out)
- **What happened:** Asked for Nigeria's air passengers from 2018 to 2022, the fastest model wrote that they "increased from 7,786,144 in 2018 to 5,212,264 in 2022". Every number was right, so the number check passed it, in two runs on two days. A new check reads "rose / increased / grew ... from X to Y" and "fell / decreased / dropped ... from X to Y" and compares X with Y. A sentence that points the wrong way gets one rewrite, then the plain template.
- **Real numbers:** 1 wrong direction word in each of 2 Groq runs; replaying all 7 reports through the new check flagged exactly those 2 sentences.
- **Why it matters:** a sentence can be made only of true numbers and still say something false. Checks must test the claim, not just the digits.
- **Evidence:** `docs/evidence/step2/smoke_groq_20261129_0853.md` (Q13); `src/emole/pipeline/responder.py` (`direction_problem`); `tests/test_responder.py::test_a_wrong_direction_gets_one_rewrite`.
- **Angles:** LinkedIn: grounded is not the same as true. X: "All the numbers were right. The word between them was wrong."

### PL-034: A silent timeout became a visible one
- **Step:** 2 (close-out)
- **What happened:** On Gemini 3.1 Flash-Lite, the call that turns "and Kenya?" into a full question took longer than the 30-second limit. The failure was swallowed: "and Kenya?" went on to the SQL step as it was, the model guessed a different measure, and the time showed only as "other 31.2 s". Now every failed call is recorded and printed ("follow-up ... FAILED after 30.0s"), and when a follow-up cannot be rewritten and names no measure, Emolé says so and asks for the full question instead of guessing.
- **Real numbers:** 34.6 s for that question, 31.2 s of it unexplained before the fix; 1 wrong question answered. In the same run, a failed answer call fell back to the code template with no trace of why.
- **Why it matters:** a timeout you can see is a speed problem. A timeout you cannot see becomes a wrong answer.
- **Evidence:** `docs/evidence/step2/smoke_gemini31_20261129_0902.md` (Q8); `src/emole/pipeline/llm.py` (`summary`); `src/emole/pipeline/followup.py` (`RewriteFailed`); `tests/test_engine.py::test_a_failed_follow_up_asks_for_the_full_question`.
- **Angles:** LinkedIn: observability for LLM pipelines starts with failed calls. X: "31 seconds labelled 'other'. It was a timeout. Now it says so."
```

### 7.23 `docs/PROJECT_STATE.md`

**Replace the whole file.**

What changed:
- Rewritten for the close-out: header and tags; models row; headlines; E-62, E-67 (rewritten), E-70, E-71; new decisions E-78 to E-94; 5.7 filled in; new 5.8 (provider facts, dated) and 5.9 (what was verified here); structure, environment, gotchas, corrections 9 to 11, completed list; Q-13 and Q-16 closed, Q-14 updated, Q-17 new; glossary.

````markdown
# PROJECT_STATE.md

**Last updated:** 29 November 2026, Step 2 close-out delivered (guide `docs/steps/step2_closeout.md`). The owner's real-model runs are scored (section 5.7), the provider facts are dated (5.8), and the fixes that Step 3 needs are in (E-78 to E-94); 172 offline tests pass. Step 3 starts after `v0.2.1-step2` is tagged.
**Project:** Emolé ("Immy"), an expert on Movement, Output, Life and Energy
**Repository:** https://github.com/Dee-ui/emole (public)
**Local path:** `C:\Users\Dauda Agbonoga\Documents\Projects\Project Emole`
**Tags:** `v0.1.0-step1`, `v0.1.1-step1`, `v0.2.0-step2` (pushed; Step 2 was squash-merged as PR #3, commit `be664a5`); `v0.2.1-step2` (to be pushed by the owner after the close-out PR from `step-02b-closeout` is merged)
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
| Front door | `emole.pipeline.engine.ask(question, history)`, used by the terminal chat now and by the evaluator (Step 3) and website (Step 4) later |
| Built from | A port of the owner's earlier private build (patterns only; no data, scores, history or branding from it) |
| Data | Public only: Our World in Data (13 columns) and the World Bank (4 columns), in one DuckDB table `country_year`: 13,328 rows, 238 countries and territories, 1970 to 2025 |
| Models | local and team: Ollama `qwen2.5:7b-instruct`; public: Groq `openai/gpt-oss-120b`, then Gemini `gemini-3.5-flash-lite`, then `gemini-3.1-flash-lite` (order to be set by Step 3). IDs and limits confirmed 27 and 29 Nov 2026 (5.8) |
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
| 2 | Port the engine: SQL pipeline, checks, provider chain (Ollama, Groq, Gemini) | **Complete.** `v0.2.0-step2` merged and tagged; close-out (`step2_closeout.md`) delivered, to be tagged `v0.2.1-step2` |
| 3 | Evaluation and safety: test set, providers compared, injection suite, threat model, CI | Not started |
| 4 | Website, voice and orb: three modes, garden look, pronunciation | Not started |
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
| E-91 | The terminal chat warms Ollama up in the FOREGROUND ("Loading the local model ...", then "Ready."), Ctrl+C skips it | The background warm-up printed its "[speed]" line in the middle of the owner's typing. A cold laptop start took 134.7 s to warm up, then 2.4 s once loaded (owner's figures) |
| E-92 | The hosted timeout stays 30 s (the timeout worked; the silent failure was the bug, fixed in E-82 and E-83). Groq's rate-limit headers other than `retry-after` are left to Step 3's rate-aware runner | Groq sends `retry-after` only on a 429, and the chain already obeys it. Pacing ahead of the limit with `x-ratelimit-remaining-tokens` belongs to whatever runs many questions in a row (the evaluator, then the website) |
| E-93 | Close-out rule (agreed for this close-out, proposed by the owner): fix now what Step 3 needs to run fairly (gpt-oss handling, configuration, docs), plus correctness bugs with a clear cause and a small, safe fix. Everything else stays a known issue for Step 3, with the smoke reports as the "before" | Step 3 measures this code. Fixing a cause we can see is cheap; tuning wording without a test set would be guessing |
| E-94 | The seven smoke reports of 27 and 29 Nov and their hand scores (`docs/evidence/step2/SCORES.md`) are Step 3's "before". Scoring rule: correct = right rows and every statement true; partly = right data, misleading wording (direction, unit, year, range); wrong = wrong data or wrong question | A written rule, applied the same way to every model, so Step 3's "after" can be compared fairly |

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
  Ollama's warm-up after switching the laptop on took 134.7 s; once the model was
  loaded, the owner measured 2.4 s.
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

---

## 6. Repository structure

```
Project Emole/                      (the local folder; the GitHub repo is "emole")
├── .github/workflows/ci.yml        secrets scan + ruff + offline tests
├── .env.example                    template; copy to .env (git-ignored)
├── .gitattributes, .gitignore, .pre-commit-config.yaml, LICENSE, README.md, pyproject.toml
├── requirements.txt                pinned versions, plus "-e ."
├── data/
│   ├── sources.yaml                the 17 columns: source, unit, rule, licence, years, scale
│   ├── reference/                  un_m49.csv, manual_regions.csv, blocs.yaml
│   ├── raw/                        downloads (git-ignored)
│   ├── processed/                  committed snapshot (BUILD_VERSION 2 after the owner's rebuild)
│   └── emole.duckdb                the database, with the pop_avg and gdp_avg macros (git-ignored)
├── docs/
│   ├── PROJECT_STATE.md, POST_LOG.md (PL-001 to PL-034), DATA.md, coverage_report.md
│   ├── evidence/                   post evidence (README with the rules; step1/, step2/ with the
│   │                               smoke reports, SCORES.md and the PL-024 screenshot)
│   └── steps/                      step1.md, step1_closeout.md, step2.md, step2_closeout.md
├── scripts/
│   ├── build_data.py, coverage_report.py, check_no_secrets.py, make_m49_reference.py   (Step 1)
│   ├── chat.py                     talk to Emolé in the terminal
│   ├── smoke_test.py               15 everyday questions on a chosen provider, report saved
│   ├── speed_check.py              where the time goes, per model call
│   ├── review_log.py               the questions that went wrong
│   ├── prompt_size.py              measures the SQL prompt
│   └── check_providers.py          which models each key can use, and Groq's limits (E-89)
├── src/emole/
│   ├── config.py                   paths and settings (Step 2 section: modes, providers, speed)
│   ├── groupmath.py                group rules in Python and SQL, plus the database macros
│   ├── data/                       the build (Step 1)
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
│       ├── checks.py               the six checks and the instant fixes
│       ├── executor.py             runs SQL safely (5 layers)
│       ├── notes.py                coverage, aviation, latest-year and cause notes
│       ├── responder.py            sentences, tidy and their checks; greetings and opinions
│       ├── visualizer.py           text or chart, and the chart
│       ├── followup.py             follow-up questions
│       ├── query_log.py            the question log (no rows, no keys)
│       └── chatbot.py              the terminal chat
└── tests/                          172 offline tests + fixtures (conftest has the stand-in model)
```

Step guides are a record of the day they were delivered. The repository on `main` is
always the current version of every file. `web/` arrives in Step 4; `Dockerfile` in Step 5.

---

## 7. Environment

| Item | Value |
|---|---|
| Python | 3.11.9 on the laptop (tested here on 3.11.18) |
| Install | `pip install -r requirements.txt` (also installs `emole` itself in editable mode) |
| Ollama | the app on the laptop, model `qwen2.5:7b-instruct` (`ollama pull qwen2.5:7b-instruct`) |

### 7.1 Library versions and the gotchas each one caused

| Library | Version | Notes |
|---|---|---|
| duckdb | 1.4.5 | Same as the earlier build. Macros stored in the database work on a read-only connection with external access off. `get_table_names` must be called on a connection that knows the macros (PL-023). Read-only connections still allow `CREATE TEMP` objects, so CREATE stays blocked by the executor |
| pandas | 2.3.3 | Nullable `Int64` for whole-number totals |
| numpy | 2.4.6 | numpy 2.x: no `np.NaN` |
| pyarrow | 26.0.1 | Parquet snapshot |
| requests | 2.34.2 | Data downloads; 60-second timeout, 3 tries |
| PyYAML | 6.0.3 | `safe_load` only |
| openai | 3.57.0 | Only as the OpenAI-compatible client for Groq and Gemini; `max_retries=0` so the chain decides; errors map to busy, broken or skip. Accepts `max_completion_tokens` and `reasoning_effort` directly. Its message object has no `reasoning` field, and Emolé never reads one |
| ollama | 0.6.3 | `Client(host, timeout)`; `chat(..., options={num_ctx, num_predict, temperature}, keep_alive)`; durations are nanoseconds |
| python-dotenv | 1.2.4 | Reads `.env` once in `config.py`; an empty line such as `OLLAMA_HOST=` is read as empty, so the code falls back to the default |
| plotly | 6.9.0 | Same as the earlier build (7.x exists; not adopted yet) |
| matplotlib | 3.10.9 | PNG charts with the Agg backend (no screen needed) |
| pytest | 9.2.0 | Never put secret-shaped strings in test ids |
| ruff | 0.17.4 | Rules E, F, W, I, B; line length 110 |
| pre-commit | 4.7.0 | Hooks use `language: system`, so the `.venv` must be active when committing |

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
- Decision rules that use results are written down before the results are seen (E-48).
- Secrets never appear in a source file, notebook, terminal command, test name, log, screenshot or chat; code says only "key set" or "KEY MISSING". The secrets test scans what Git could commit, so the real keys in `.env` are (rightly) not its business (E-90).
- Platform pricing, free tiers, model IDs and sources are verified before code is written against them (E-27).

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

---

## 10. Completed

- [x] Step 1: sources, build, coverage, data dictionary, first real build, close-out, tags `v0.1.0-step1` and `v0.1.1-step1`
- [x] Owner's answers: MIT, World Bank columns, maths exceptions, peers, Middle East list (23 Nov), Immy wording (23 Nov)
- [x] Step 2 code: the engine modules, 5 scripts, macros in the database, provider chain with fallback
- [x] Step 2 merged (PR #3, `be664a5`) with CI green; tag `v0.2.0-step2` pushed
- [x] Owner: keys in `.env`; IDs and limits read from the consoles (Q-13); provider checker written (E-89)
- [x] Owner: smoke runs on Ollama, Groq gpt-oss-120b, Gemini 3.5 and 3.1 Flash-Lite, and the forced failure (29 Nov), plus earlier Groq and Ollama runs (27 Nov)
- [x] Step 2 close-out: every answer scored (5.7, `SCORES.md`), provider facts dated (5.8), fixes E-78 to E-92, 172 offline tests passing
- [ ] Owner: apply the close-out on `step-02b-closeout`, tests and ruff, short smoke re-run, PR, squash-merge, tag `v0.2.1-step2`
- [ ] Step 3: evaluation and safety (bundle to come after the tag)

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
| Q-14 | Add a code-computed trend summary (first, last, highest, lowest, change) for "how did X change" questions? | Open, for Step 3. The smoke runs now show the need: four of the partly right answers were ranges or years a model got wrong (Groq Q14, Ollama Q6 and Q14 in both runs) |
| Q-15 | Raise the World Bank timeout or lower its page size? | Not needed yet |
| Q-16 | Is `llama-3.3-70b-versatile` still the best free Groq model for SQL in the owner's console, or should Step 3 compare a second Groq model? | **Answered 29 Nov 2026:** Llama 3.3 70B is retired. Step 3 compares `openai/gpt-oss-120b` with `qwen/qwen3.8-27b` (preview) or `openai/gpt-oss-20b`; all three have the same free limits |
| Q-17 | Should answers ever use bullet lists (Groq used them for rankings), or always plain sentences? And how long may an answer be? | Open, owner to decide in Step 3 with the test set |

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

pytest                             # 172 offline tests
python scripts/build_data.py --from-snapshot   # the database, with the group-maths macros
python scripts/check_providers.py  # which models your keys can use (keys never shown)
python scripts/chat.py             # talk to Emolé (Ollama running, or EMOLE_MODE=public with keys)

code docs/PROJECT_STATE.md
```

To refresh the data from the sources: `python scripts/build_data.py --refresh`.
To rebuild from files already downloaded, with no internet: `python scripts/build_data.py --offline`.

---

## 13. Glossary

| Term | Plain meaning |
|---|---|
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
````

### 7.24 `docs/steps/step2.md`

**Replace the whole file** with the copy sent next to this guide (6,300 lines; too long to repeat here).

What changed: only this note, added after the **Before you start** line at the top. Everything else is the record of 23 November, unchanged.

```markdown
> **Note added 29 November 2026 (Step 2 close-out).** This guide is kept as the record of
> 23 November. The parts below are out of date; `docs/steps/step2_closeout.md` and
> `docs/PROJECT_STATE.md` are the current versions.
> - **Part 1.2 and Part 4 Step 8:** the Groq model is `openai/gpt-oss-120b`, not
>   `llama-3.3-70b-versatile`, which Groq retired on 16 August 2026. Its free limits are
>   30 requests and 8,000 tokens a minute, 1,000 requests and 200,000 tokens a day (the
>   "12,000 tokens a minute" below came from an out-of-date third-party page). Check any
>   model ID with `python scripts/check_providers.py` before using it.
> - **Part 6.2:** run Groq with `--pause 60`, not 30: one question uses about 5,600 tokens.
> - **Part 8:** the close-out's versions of `llm.py`, `config.py`, `engine.py`,
>   `followup.py`, `checks.py`, `notes.py`, `responder.py`, `chatbot.py`, the two smoke
>   scripts and the tests replace the ones below.
> - **Part 8.2 and 8.6:** `.env.example` and `src/emole/pipeline/__init__.py` were not in
>   the repository after Step 2; the close-out adds them.
```

### 7.25 `docs/steps/step2_closeout.md`

**New file:** this guide. Save the file sent to you as `docs/steps/step2_closeout.md`.
