# Emolé's design: a calm paradise garden, with the Earth as her orb

The look the owner reviewed on a design canvas on 12 December 2026 (five boards: landing
page, chat page, design note, the "What she knows" drawer, the daily limits), with the
changes he asked for on 19, 24 and 25 December 2026. This file is the reference for every
page; the decision numbers (E-...) point to the project's decision log, which the owner keeps
on his own computer.

**Built in:** Step 4 group 2 (25 December 2026); her voice in group 3 (section 7).

---

## 1. The feeling

- Calm, fresh air, light through leaves. Paradise without drawing a literal garden.
- **No stock photos.** Every visual is made in code. The Earth is drawn from public-domain
  map shapes (Natural Earth), never from a photograph.
- Readable and accessible: every text colour meets WCAG AA on its background (section 2),
  everything works with the keyboard, and every page works on a phone.

## 2. Colours, with their contrast

AA needs 4.5:1 for normal text, 3:1 for large text and for lines and shapes. Every ratio
below was measured on 25 December 2026 with the WCAG formula.

| Name | Hex | Used for | Measured |
|---|---|---|---|
| Deep forest | `#0F2A1E` | hero, top bar, Earth panel, trust band, drawer head | light text `#EAF3EC` on it 13.5:1 |
| Forest | `#1B4332` | main buttons, Start fresh, send, letter circles | white on it 11.1:1; on mint 9.8:1 |
| Leaf | `#2D6A4F` | icons, step circles, chart second series | white on it 6.4:1 |
| Soft sage | `#A9C7B2` | quiet text on deep forest, mode pill | on deep forest 8.4:1; on the trust tiles 6.9:1 |
| Hero text | `#C9DDCE` | paragraphs on deep forest | 10.7:1 |
| Sunlight gold | `#E3B448` | highlights, the main buttons on dark | on deep forest 7.9:1; deep forest text on gold 7.9:1 |
| Light gold | `#F3D67E` | the counter at 2 or fewer questions | on deep forest 10.8:1 |
| Mint surface | `#EAF3EA` | side panel, example rows, credits card | ink on it 14.0:1 |
| Ground | `#F6F8F2` | page background | |
| Ink | `#14261C` | main text | on ground 14.8:1 |
| Moss | `#4A5E52` | secondary text | on ground 6.5:1, mint 6.1:1, note box 6.4:1, white 7.0:1 |
| Deep gold | `#8A6510` | gold text and big letters on light pages | on ground 5.0:1, white 5.3:1 |
| Supporting | card border `#DCE8DD`, side border `#D3E3D5`, user bubble `#DDEBDF` (ink on it 12.9:1), note and SQL box `#F3F7EF`, trust tiles `#163A2A`, chart grid `#E4EEE5` | | |

**Chart colours** (in `src/emole/pipeline/visualizer.py`): first series `#B07D12` (3.6:1 on
white), second `#2D6A4F`, then `#6E9C7F`, `#8A6510`, `#1B4332`, `#4A5E52` and four more, every
one at least 3:1 on white. The design note named soft sage as the third colour, but sage has
only 1.8:1 on white, too pale for a line or a bar, so a darker sage takes its place
(decision E-147; a test checks every chart colour). Titles in ink, labels in moss, Inter.

## 3. Type

All three fonts are free under the SIL Open Font Licence 1.1 and are **served by the site
itself** from `web/static/fonts/` (decision E-121): visitors' browsers never call Google,
and the site's security policy allows fonts from this site only.

| Font | Used for | Files |
|---|---|---|
| **Fraunces** (soft serif) | headlines, the big letters, the brand | variable, weights 400 to 600 used, with optical sizes |
| **Inter** (sans-serif) | everything you read, 15 to 18 px | variable |
| **JetBrains Mono** | only "Show the SQL Emolé ran" | regular |

- `python scripts/download_fonts.py` fetches the exact Fontsource packages from the npm
  registry, checks each file against a pinned SHA-256 fingerprint, and writes nothing if
  any check fails. The fonts and their licence texts are committed; a test checks them.
- Each font comes in three character sets (basic Latin, extended Latin, and the set that
  holds the dotted vowels and tone marks). The browser fetches a set only when a page uses it.
- **The Yoruba word ìmọ́lẹ̀ is set in Inter**, even inside a Fraunces headline. Fraunces has
  no way to place an accent above a dotted letter (it has no mark positioning at all;
  checked in the font files on 25 December 2026), so ọ́ lost its accent. Inter places both
  marks correctly (decision E-145).

## 4. Motion

- Soft spots of light drift very slowly behind the hero and the Earth panel (29 to 41
  seconds a loop). Faint star dust sits behind the Earth (space, not a garden).
- Nothing flashes, bounces or slides in fast. The drawer slides in over a quarter second.
- **Reduced motion on** (the visitor's system setting): the light stands still, the Earth
  rests on the Africa view, and the orb shows its states by a steady glow in their colour.

## 5. The orb: the Earth seen from space (decisions E-114 to E-118)

**What it is.** A real Earth globe recoloured to the garden palette: deep teal seas
(`#041D22` to `#0A3A40`, lighter `#1C6E68` near coasts), land greens (`#235C31` to
`#5C9B50`, sage highlights `#A6C47F`), desert belts in soft gold (`#C7A45A`), polar ice
`#DCEBDF`, sea ice `#CFE2D6`, clouds `#F3F9F1`. Land shapes: Natural Earth 1:110m countries
(public domain).

**Light.** Gold sunlight from the top left, fixed while the Earth turns (direction
`(-0.62, 0.48, 0.62)`); a soft day-night edge into dark forest `#06170F`; a sun glint on the
seas (`(n·h)^70`, `#FFE9B0`); a thin mint rim (`#BFF0CF`, `(1 - z)^3.2`); outside the disc an
atmosphere glow from mint `#7FD6A0` to gold `#F2D27A` on the sun side. The soft sun flare
(a gold-white glow and two faint rays) is a page element over the globe, as on the boards,
so it sits on the still picture too.

**Gloss** ("a tint more", decision E-117): `(n·h)^22 × 0.16 + (n·h)^240 × 0.55`, colour
`#FFF6DC`, on the day side only.

**Africa stands out a little** (E-116): land a touch richer, a thin gold coastline glow
(`#F4D27C`) that stays at 35% on the night side, and up to 55% fewer clouds over it.

**Resting view** (E-115): camera tilted 9° north, centred on 14°E, so Africa and Nigeria
face the viewer. Every still Earth shows this view: the logo, the mark beside each answer,
reduced motion, the no-WebGL fallback, and the moment before the live orb loads.

**Spin** (E-118): west to east (the continents move left to right, as the real Earth
turns), **one full turn every 16 seconds**, continuously, the same on every page, together
with the breathing. The period is one setting: `TURN_SECONDS` at the top of
`web/static/js/orb.js` (a test checks it is 16 and set nowhere else).

**States** (the earlier build's behaviour, restyled):

| State | What the orb does |
|---|---|
| idle | slow breathing (3.9 to 4.9 s a breath); keeps turning |
| listening | sage waves drawn in towards the Earth, their fronts bending with the live microphone level |
| thinking | a gold arc races round the rim, while an answer is on its way |
| speaking | pulses with her voice, with gold waves spreading out like ripples on water |
| touch | a gold ripple spreads from where it was touched, like a drop on still water |

**The waves are water, not rings** (the Step 4 close-out, decision E-171: the owner found
thin perfect circles plain). At most two gold waves travel at once, about half the globe's
radius apart, and each is one soft swell with nothing trailing behind it (Step 5, E-181: with
three waves and small crests behind each, they sat too close together). Its front wobbles a little as it travels (more as it grows, and more
when her voice is louder); its brightness shimmers unevenly round the edge, so parts of it
catch the light and parts fade. With reduced motion, a steady soft glow instead.

**How it is built.**
- `scripts/make_earth_textures.py` (tools-only libraries in `requirements-tools.txt`) makes
  two flat maps, 2048 × 1024: `earth_albedo.png` (colours) and `earth_masks.png` (red =
  clouds, green = Africa's glow, blue = open sea). The bundle's version wrote clouds and the
  glow as two grey pictures and kept the sea mask to itself; the live orb needs the sea mask
  for the glint, so all three travel in one picture (decision E-142). It also makes the
  stills `earth_still.webp` (1200), `earth_still_512.webp` and `earth_mark_96.png`.
- `web/static/js/orb.js` draws a lit, textured sphere in a WebGL shader with the same
  formulas as the still picture, so at spin zero the live globe matches `earth_still.webp`
  (checked on 25 December 2026 in Chrome: on the globe the colours differ by 2 levels out of
  255 on average, 95% of pixels within 6; the glow around it within 1).
- The shader picks the right blur level of the maps from the globe's own shape, so the
  coastlines do not shimmer at the edge, and there is no seam where the map's two ends meet
  (the usual way, from neighbouring pixels, drew a thin dotted seam; seen and fixed on
  25 December 2026).
- No WebGL: the still picture stays and a 2D canvas draws gently wavy outlines round it.
  A slow computer: fewer pixels are drawn. A hidden tab: nothing is drawn.

## 6. The pages

**Landing page** (`/`): the hero on deep forest (nav, "Public data, exact answers", the
introduction line with Movement, Output, Life and Energy in gold, "Say it ee-maw-leh", the
deterministic idea, "Ask your first question" and "Watch the demo", the daily limit), the
turning Earth with two glass cards; the letters E (Expert on, dark), M, O, L, É in the order
of her name (E-119); Try asking (the three `landing` samples, each opening the chat and
asking it); How she answers; One build, three ways to run her; Built to be tested (the
attack count and the accuracy come from the evidence files, never typed in, E-122); About
her name with the credits card; the footer. Until Step 6 sets the video's address,
"Watch the demo" leads to a short line saying it is on its way.

**Chat page** (`/app`): as on the board. Group 2 adds, at the owner's request on
25 December 2026 (decision E-144):
- **Try asking folds away.** The whole list folds under its heading, and each letter group
  (Movement, Output, Life, Energy, How she behaves) opens on its own, showing how many
  questions it holds. Groups start folded. The browser remembers what was open.
- **Resizable panels.** Drag the edge of the side panel (220 to 440 px) or of the Earth
  panel; the conversation always keeps at least 420 px. The edges also move with the arrow
  keys when focused; Home or a double-click puts them back.
- **Hide the Earth.** A small button on the Earth panel hides it; "Show the Earth" brings it
  back. Remembered in this browser only (localStorage), never on the server.
- **A welcome** when a chat is empty: three questions to start with, and a pointer to
  "What data do you have?" and the drawer.
- **The reset time in the visitor's own clock**: "They come back in 25 m, at 9:00 AM your
  time." The day still follows Pacific time, when the free model quotas reset (E-127).
- Phones: the side panel slides in (a tap outside or Esc closes it) and the Earth panel
  becomes a short band above the chat.

**Login page** (`/login`, team mode): not on the canvas. The earlier build's split layout
in the garden style: the resting Earth and the tagline on deep forest, the sign-in card on
the ground colour, and a "How to join" link to `docs/TEAM_SETUP.md`. For the owner's
approval (open question Q-26).

**Credits page** (`/credits`): every measure's producer, source, download day and licence,
read from `data/sources.yaml` (so it always matches the data); regions; the Earth; the
fonts with their licence texts; the models and what happens to questions; the software;
her name.

**The "What she knows" drawer** and **the daily limit states** (counter in sage, light gold
at 2 or fewer, the countdown at 0; the used-up box in the composer's place; the "demo is
full today" card) follow boards G.6 and G.7.

## 7. Her voice (Step 4 group 3 and close-out, decisions E-155 to E-160, E-164 to E-170)

**Two ways, chosen by what is installed** (never a switch to forget), and a third the visitor
chooses:

| | Listening | Speaking | Where |
|---|---|---|---|
| On your own computer | Whisper `small.en`, with a hint of the country and measure names | Kokoro v1.0, a female English voice | local and team modes with `requirements-voice.txt` and `scripts/download_models.py` |
| The browser's own | desktop Chrome: the browser's own speech recognition, words appearing as you speak. Edge, Firefox, Safari and phones: a short recording, written down by Groq's Whisper (E-185) | the browser's voices, a female English voice from a preference list (Edge's natural voices first) | the public demo, and any copy without the models |
| Her own voice in the browser (E-165) | as above | Kokoro, downloaded once into the visitor's browser when they press "Load her voice" (about 115 MB, then from the browser's cache) and run there, off the page's main thread | the public demo, once `scripts/download_browser_voice.py` has put its code in `web/static/vendor/` |

**"Load her voice"** (public mode): a button in the top bar shows the download size. Pressed,
it reads "Loading her voice 34%", then "Her own voice" (gold). Pressed again, it switches back
to the browser's voice and forth. A visitor who chose it before, and whose browser still holds
the model, gets it again quietly on the next visit, with no new download. The model comes from
Hugging Face, pinned to one version (`BROWSER_TTS_REVISION`); the code that runs it is served
by the site itself, so the security policy still allows scripts from the site only. If it
cannot load, she keeps the browser's voice and says so.

**Her name, always "ee-maw-leh"** (E-156, E-158, E-159):
- Kokoro says it from approved sounds (`NAME_PHONEMES`): the text is cut at every "Emolé"
  and the sounds go in between, so no voice ever guesses from the spelling.
- Her fixed replies ("hi", "what is your name", "thanks", and the reply to a question that asks
  for an opinion) are recorded too, each as one small MP3 clip, so they play in her own voice
  with no pause between sentences on every device (Step 5, E-183). A clip is used only for the
  exact words, voice and name sounds it was made with.
- Her introduction ("I'm Emolé. An expert on Movement, Output, Life and Energy.") is a
  recorded clip made once with Kokoro (`scripts/make_intro_audio.py`), so the public site
  says her name right at no cost. "Hear her say her name" (landing) and "Hear her intro"
  (chat) play it; they appear once the clip exists.
- Browser voices get an approved respelling (`BROWSER_NAME_SPELLING`).
- All three were chosen by the owner by ear on the voice test page (`/voice-test`, local mode
  only) on 26 December 2026 (Q-30, E-164): the Kokoro voice `af_alloy`, her name's sounds
  `imˈɔlɛ` (ee-MAW-leh), and the browser respelling `imaulleh`. Her own voice in the browser
  uses the same voice and sounds.

**What she says** (E-167): the whole answer, rewritten for speaking (numbers as words, big
numbers rounded, "GDP" as "G D P", years as "twenty twenty-three"), then any note under it
("A note: ..."). A list is read line by line as sentences ("Ghana, from three thousand ...").
The list of measures is read by heading, names only ("Movement: air passengers, airline
departures ..."). Only a list longer than 12 lines is cut ("And 9 more, on screen"), and the
whole is capped at about 1,500 characters. Until the close-out she read only the first
sentence of a list and said "The full details are on screen"; the owner found that defeated
the point of a voice. The screen always keeps the exact figures (`web/speech_text.py`).

**When she stops listening** (E-186): after 3 seconds of silence, or at once when the microphone
is pressed again; 30 seconds at most. A pause to think does not end a question. The page
learns how loud the room is, so a fan or an air conditioner does not count as speech. If
nothing is said for 10 seconds she says so, and words typed before are put back. While a
recording is being turned into text, the Earth shows the gold arc and "Writing down your words".

**Speaking a question:** the microphone button; the words appear in the box; after a
5-second "Sending in 5..." the question is sent, unless the visitor presses "Edit first",
clicks in the box or types, which stops the countdown and keeps the words (E-182) (E-160, 5 seconds from
the close-out, E-170). While she
listens, a note says where the recording goes: Google in Chrome, Groq elsewhere on the
public demo, or "Listening on this computer" with Whisper. Answers are spoken when "Speak answers" is on,
or when the question was spoken; "Listen" on any answer speaks it; a touch on the Earth
stops her.

**The orb with her voice:** listening follows the real microphone level; speaking follows
the real sound of every Kokoro clip and the intro clip, read from the clip's own samples
before it plays and matched to its playing time (E-169); browser voices give no sound to
measure, so a gentle level is made from their word events, with a timer where a voice sends
none. While Kokoro makes her first sentence, the Earth shows the gold arc and "Getting ready
to speak".

**On a slow device** (Step 6, E-190): when her own voice has loaded, the page times it on one
sentence. If the device needs longer to make a second of speech than the second lasts, there
would be a silence between sentences, so the device's own voice is used and the page says why.
The button still offers hers.

**How sound is played** (E-169): one audio element plays every clip straight to the
speakers. The visitor's first click plays a moment of silence on it, which unlocks it for
every clip after, even one that arrives seconds later. Until the close-out, clips went
through the browser's sound graph to be measured, and Edge played them silently that way.
If a browser still refuses to play, a message says to press Listen.

## 8. Decisions behind this file

E-114 to E-123 (the bundle's DR-01 to DR-10, confirmed by the owner on 24 December 2026),
and from Step 4 group 2: E-142 (one masks map), E-143 ("What data do you have?" answered
by code), E-144 (folding samples, resizable and hideable panels, the reset clock), E-145
(the Yoruba word in Inter), E-146 (the local-mode installer goes in group 3), E-147 (a
darker sage for charts); from group 3, E-154 to E-161; from the close-out, E-164 to E-171.
