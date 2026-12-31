# Emolé's public limits

**Step 4, 24 December 2026.** The public demo answers with free model quotas that every
visitor shares, and the owner's own test runs use the same keys and the same daily quota.
This page says what the free quotas are, how the limits were worked out from them, every
setting, and how to change them. The code is `web/limits.py`; the decisions are E-124 to
E-127 in the project's decision log, kept by the owner (agreed as DR-11 to DR-14 on 19 December, confirmed by the
owner on 24 December 2026).

## 1. The free quotas behind the public chain

The public chain is set in `src/emole/config.py` by the Step 3 rule: Gemini 3.5 Flash-Lite,
then Groq gpt-oss-120b, then Gemini 3.1 Flash-Lite.

| Model | Free daily limit | Checked | Questions it can serve in a day |
|---|---|---|---|
| Gemini 3.5 Flash-Lite | 500 requests | owner's AI Studio, 29 Nov 2026 (Gemini does not send its limits back) | about 280 (about 1.8 model calls a question) |
| Groq gpt-oss-120b | 100 requests, 8,000 tokens a minute | `scripts/check_providers.py`, 24 Dec 2026 | about 35 (see below) |
| Gemini 3.1 Flash-Lite | 500 requests | owner's AI Studio, 29 Nov 2026 | about 280 |
| **Total, in theory** | | | **about 595** |

**Groq changed on 24 December.** On 4 December Groq allowed 1,000 requests a day; the check
on 24 December shows 100 for gpt-oss-120b, gpt-oss-20b and qwen3.8-27b alike. Groq does not
send its tokens-a-day limit back; the last reading (200,000, owner's console, 29 November)
is kept until the console says otherwise. At about 5,580 tokens a question that is about 35
questions; at about 1.8 calls a question, 100 requests is about 55. The smaller of the two,
**35**, is what counts, so the total is unchanged by the new request limit. Groq is second
in the chain, so it only answers when Gemini 3.5 Flash-Lite is busy.

Greetings, thanks, the introduction, the opinion decline, unknown names and impossible
years are answered by code and use no quota at all.

## 2. The limits, and why these numbers

| Setting | Default | What it means | Why |
|---|---|---|---|
| `EMOLE_DAILY_LIMIT` | 10 | questions a day for one visitor | at 10 each, about 45 visitors would need to use all of theirs to fill the site |
| `EMOLE_IP_DAILY_LIMIT` | 30 | a looser ceiling for one internet connection | stops someone clearing their cookies for 10 more; loose because offices, campuses and mobile networks put many people behind one address |
| `EMOLE_SITE_DAILY_CAP` | 450 | questions a day for the whole site | about 595 in theory, less a quarter for retries, failed calls and the owner's own tests |
| `EMOLE_FLOOD_PER_MINUTE` | 10 | requests a minute to the ask route, per visitor and per connection | a person types far slower; a script does not. Refused requests count too |
| `EMOLE_LIMIT_TZ` | America/Los_Angeles | when "a day" ends | Gemini, the biggest quota, resets at midnight Pacific time: 9 am in Nigeria in winter, 8 am during US summer time |

To change one, put the new value in `.env` (on Render, in the service's environment
settings) and restart. No code changes. For example, a group of friendly testers could get
`EMOLE_DAILY_LIMIT=20` for a day.

## 3. How the counting works

- **Who is one visitor:** a random id kept in the signed session cookie. The connection's
  address is only the second, looser ceiling.
- **The address is never stored.** Only a short hash of it is kept, made with a secret salt
  that changes every day, so a stored value cannot be tied to anyone after that day. A test
  checks that the raw address appears in no counter, no reply and no log line.
- **What counts as a question:** only a real model answer. A refused request, a "busy"
  reply, a message that is too long, and anything answered by code cost nothing. A
  remembered answer (the same question again, answered at once from memory) counts like the
  first, so a click on a sample question always costs one, as the page says.
- **When it is checked:** before the engine runs, so a refused question costs no quota. A
  slot is reserved under a lock, then given back if the reply does not count, so two quick
  clicks at 9 of 10 cannot both get through (a test sends two at once).
- **What the visitor sees:** the server's own numbers, never the browser's: every answer
  and `/api/me` carry `remaining`, `limit` and `resets_in_seconds`. The top bar shows
  "7 of 10 questions left today", in light gold at 2 or fewer. At 0 the box to type in and
  the sample questions are switched off, and the page says when the questions come back,
  both as a countdown and in the visitor's own clock: "They come back in 25 m, at 9:00 AM
  your time" (Step 4 group 2, decision E-144). **The countdown is real, not a filler:** it
  runs to midnight Pacific time, when the free model quotas reset, which is 9:00 in the
  morning in Nigeria in winter (8:00 during US summer time). A visitor who runs out at
  8:35 in Lagos waits only 25 minutes; one who runs out at 10:00 waits 23 hours.
- **The refusals** are HTTP 429 with a `kind`: `limit_visitor`, `limit_ip`, `slow_down` or
  `demo_full`, a plain message, and the seconds until the reset (or until the minute has
  passed). The whole site full, or every provider busy, shows "The demo is full today" with
  a link to the demo video (Step 6; the landing page until then) and to the local setup.

## 4. What is known and accepted

- **The counters live in memory in one process.** A restart, or Render's free plan going
  to sleep after 15 quiet minutes, resets them. The providers' own limits are the real
  backstop, and the "demo is full today" message also appears when a provider says no
  (tested). If the site ever runs more than one worker, the counters need a shared store:
  the free plan runs exactly one.
- **The visitor's address behind a proxy.** Anyone can send an `X-Forwarded-For` header, so no
  header is trusted unless it is named in `EMOLE_CLIENT_IP_HEADER`. On Render that is
  `cf-connecting-ip`, written by Cloudflare, which stands in front of Render and replaces
  whatever the visitor sent (Step 5; `docs/DEPLOYMENT.md`, section 4). `scripts/check_live.py`
  proves it on the live site. One IPv6 block (/64) counts as one connection.
- **Visitors from the EEA, Switzerland and the UK are answered by Groq only** (Step 5, E-179),
  because Google's terms keep the free Gemini quota for apps whose users are elsewhere. Groq's
  share is about 35 questions a day, so they may meet "the demo is full" sooner.
- **Do not run the evaluation or the security suite on a day the public demo is live.**
  One full evaluation run uses about 340,000 tokens from the same quota. (The suite's 5
  web cases use the stand-in model and cost nothing.)
- **Spoken questions have their own small limits** (Step 5 close-out, E-185). Edge, Firefox,
  Safari and phones send a short recording to Groq's Whisper. Groq's free plan gives each of its two
  Whisper models 100 requests a day (read on 29 December 2026 from pages that quote Groq's
  table; the owner's console has the last word), so the site allows 15 recordings a day per
  visitor, 40 per connection and 180 in all (`STT_...` in `src/emole/config.py`). They are
  separate from Groq's quota for questions. When they run out, the page uses the browser's own
  recognition, or asks the visitor to type. Desktop Chrome uses its own and costs nothing.
- **Her speaking voice costs the server nothing on the public demo** (Step 4 group 3): visitors'
  own browsers read answers aloud. A spoken question costs one question from the 10, exactly
  as a typed one does. Her recorded introduction is a
  small file (about 180 KB) served like any other. Whisper and Kokoro run only in local and
  team modes, on the owner's own computer, with no quota at all.
- **"Load her voice"** (the Step 4 close-out) is free for the server too, with one cost to
  watch: the visitor's browser downloads the 92 MB model from Hugging Face, not from this
  site, but the code that runs it (about 24 MB, mostly one WebAssembly file) is served by
  this site, once per visitor who presses the button (then from their browser's cache).
- **Render's free traffic is 5 GB a month** (its documentation, read 29 December 2026), and
  without a payment card the site is switched off for the rest of the month when it is used
  up. Step 5 packs every file: a first visit is about 1.06 MB, so 5 GB is about 4,700 first
  visits, and the voice code is about 4 MB instead of 24. Numbers: `docs/DEPLOYMENT.md`.
- **Re-check the quotas before launch** with `python scripts/check_providers.py` and in
  AI Studio: free limits change, as Groq's did on 24 December 2026.
