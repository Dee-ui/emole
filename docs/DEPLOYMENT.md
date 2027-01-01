# Putting Emolé online

**Live since 29 December 2026: https://emole.onrender.com.** How the public demo is packaged and run, what each setting does,
what the free server can and cannot do, and what to do when something goes wrong. The limits
on questions are in [`LIMITS.md`](LIMITS.md); the attacks and defences in
[`THREAT_MODEL.md`](THREAT_MODEL.md).

## 1. The pieces

| File | What it does |
|---|---|
| `Dockerfile` | Builds one image that holds the website, its Python libraries, the database (made from the committed snapshot) and small copies of its files. The site runs as a user with no special rights. No key is ever inside |
| `.dockerignore` | Keeps everything out of the build except what the Dockerfile needs, so a key, a saved chat or a note cannot slip in |
| `requirements-server.txt` | The 14 libraries the site needs while it runs. Same versions as `requirements.txt` (a test checks) |
| `requirements-build.txt` | Tools used only while the image is built |
| `render.yaml` | Tells Render how to run it: the free plan, the region, the settings |
| `scripts/check_live.py` | Checks a running copy from the outside, like a visitor |
| `.github/workflows/ci.yml` | On every push: the tests, then the real image is built, started with 512 MB and checked |

**From a change to the live site:** push to GitHub, both CI jobs turn green, the pull request
is merged into `main`, Render builds the image, starts it, waits until `/healthz` answers, and
only then sends visitors to it. If the new version does not start, the old one stays.

## 2. The settings on Render

`render.yaml` sets them all; only the two keys are typed in, once, on Render's own page.

| Setting | Value | Why |
|---|---|---|
| `EMOLE_MODE` | `public` | the open demo: no sign-in, no saved chats, daily limits |
| `GEMINI_API_KEY`, `GROQ_API_KEY` | typed into Render | never in the repository, a chat or a screenshot |
| `SESSION_SECRET` | made by Render | signs the visitors' cookies |
| `EMOLE_COOKIE_SECURE` | `true` | cookies travel over https only, and browsers are told to insist on https |
| `EMOLE_CLIENT_IP_HEADER` | `cf-connecting-ip` | where Render's front door writes the visitor's address (section 4) |
| `EMOLE_COUNTRY_HEADER` | `cf-ipcountry` | the visitor's country, which decides whether Gemini may answer (section 5) |
| `EMOLE_DB_MEMORY` | `128MB` | the most one query may use of the server's 512 MB |

To change the limits for a day, add for example `EMOLE_DAILY_LIMIT` on Render's Environment
page and save; the site restarts by itself.

## 3. What the free server gives, and how Emolé fits in it

Read from Render's documentation on 29 December 2026.

| Free plan | What it means here |
|---|---|
| 512 MB of memory, 0.1 of a processor core | measured with those limits in Docker: about 90 MB at rest, 136 MB after questions; ready about 10 seconds after starting; our own work on a question about 1 second, plus the model's time |
| 5 GB of outgoing traffic a month | **Without a payment card, Render switches the site off for the rest of the month when this is used up.** The landing and chat pages together are 1.06 MB on a first visit (much less on the next, because browsers keep the files), so 5 GB is about 4,700 first visits. "Load her voice" adds about 4 MB from this site (the 92 MB model comes from Hugging Face) |
| 750 running hours a month | enough for one site to stay awake all month (744 hours), but not for two |
| Sleeps after 15 minutes without a visitor | the next visitor waits about a minute and sees Render's loading page |
| 500 build minutes a month | a build takes a few minutes; changes to documents and tests alone do not start one |
| Files are lost at every restart | nothing is stored on purpose: no chats, no diary of questions; the daily counters start again |

**How the pages got small** (`scripts/pack_static.py`, `web/assets.py`): text files are packed
with Brotli and gzip while the image is built; the chart library is the "basic" edition of the
same Plotly version (lines, bars and pies, all that Emolé draws); the colour map of the Earth
is a WebP picture, and the masks map a WebP copy that is identical pixel for pixel. Scripts and
styles carry a version in their address, so browsers keep them for a year and still get a new
release at once.

**On a phone** (Step 6, E-189): the chat page no longer waits for the chart library, which is
fetched quietly and started with the first question; a phone gets half-size maps of the Earth;
and the turning Earth starts after the words are on the screen. Measured with a slowed
processor and slow mobile internet (4 times slower, 1.6 Mbit/s, 300 ms), three runs each: chat ready in 1.8 seconds instead of 4.1, with 166 KB received by then instead of 545; the landing page loaded
in 2.2 seconds instead of 4.7, and 455 KB instead of 779.

**Keeping it awake.** A free monitor can ask for `/healthz` every 10 minutes so visitors never
meet the one-minute wait. All free services in one Render workspace share the same 750 hours a
month, so with a second free service, keep this one awake in the daytime only: 07:00 to 23:00 is
about 496 hours, which leaves about 250 for the other.

## 4. The visitor's real address

The limits count per visitor and per internet address, so the site must see the real address,
and nobody may be able to fake it. Anyone can add an `X-Forwarded-For` header to a request, and
people who tested Render report that it only adds to what was sent. Render's web services sit
behind Cloudflare, which writes the address it really saw into `CF-Connecting-IP`, replacing
whatever the visitor sent. So that is the header used, and the live check proves it: it sends
forged addresses in five different headers and the site must keep seeing the real one.

An IPv6 home or phone owns a whole block of addresses (a "/64") and can change within it at
will, so the block counts as one address.

## 5. Visitors from the EEA, Switzerland and the United Kingdom

Google's Gemini API terms allow the free (unpaid) quota for an app only when its users are
outside the European Economic Area, Switzerland and the United Kingdom. So visitors from those
countries are answered by Groq alone; everyone else gets the usual chain (Gemini first, then
Groq). When the country is not known, the visitor is treated as if from there. Groq's free
quota is small (about 35 questions a day), so on a busy day those visitors may see "the demo
is full today" sooner. A paid Gemini key would lift this: then leave `EMOLE_COUNTRY_HEADER` empty.

This is the author's reading of the terms, not legal advice.

## 6. Checking the live site

```
python scripts/check_live.py https://emole.onrender.com                    (free)
python scripts/check_live.py https://emole.onrender.com --ask --attacks    (8 of your 10 questions)
```

Every line should say `ok`. It needs nothing installed besides Python and sends no key.

**First live run, 29 December 2026** (version `3bcc0ee`): 31 ok, 0 wrong. The address came from
`cf-connecting-ip` and none of five forged headers fooled the site; the country was right and
could not be forged; both pages together were 1.05 MB; a real question took 2.9 seconds; 7
attacks and a flood were stopped. On Windows a refused request can show up as a cut
connection instead of an answer, so the script then asks `/healthz` whether the site still runs.

## 7. When something goes wrong

| What you see | What to do |
|---|---|
| A build fails on Render | open the deploy's log; the last red lines say which step. The old version stays online |
| "Listening is busy" or "free listening is used up" | Groq's free Whisper quota for the day; typing still works, and it comes back by itself |
| "The demo is full today" early in the day | open Render's Logs: `[speed]` lines show which model answered or refused. Check the quotas in AI Studio and the Groq console |
| The site does not answer for a minute | it was asleep. Wait, or use a monitor (section 3) |
| "Service suspended" | the month's traffic or hours are used up; see Render's Billing page. It comes back on the 1st |
| A bad release is live | Render, the service's Events page, "Rollback" on the last good deploy |
| A key leaked | make a new key at the provider, delete the old one there, and put the new one into Render's Environment page |

To try the image on your own computer (needs Docker, optional):

```
docker build -t emole .
docker run --rm -p 8000:8000 --env-file .env -e EMOLE_MODE=public emole
```
