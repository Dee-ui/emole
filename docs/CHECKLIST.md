# Step 4 browser checklist

The last check before Step 4 is merged and tagged `v0.4.0-step4`. Tick each line in each
column you try; write a short note for anything that is not right. Chrome and Edge on the
laptop are needed; one phone browser is enough. Started from the Step 4 bundle's list
(group 3, 25 December 2026).

**How to run each mode:** set `EMOLE_MODE` in `.env` (`local`, `team` or `public`), then
`python -m web.app` and open http://127.0.0.1:8000. For the phone: `EMOLE_WEB_HOST=0.0.0.0`
and the second address in the start message (docs/TEAM_SETUP.md).

## 1. Asking and answers (every mode)

| Check | Chrome | Edge | Phone |
|---|---|---|---|
| A sample question from the landing page opens the chat and is asked | | | |
| A typed question gets an answer; a chart when it helps | | | |
| A result over the years is described from its first to its last year, every place named (E-154) | | | |
| A follow-up ("and Ghana?") shows "Understood as: ..." | | | |
| "Show the SQL Emolé ran" opens | | | |
| Download PNG and Download CSV both save a file | | | |
| A list answer ("What data do you have?") shows as a list of plain text | | | |
| A `<script>` tag typed in a question shows as text and nothing runs | | | |

## 2. Voice

| Check | Chrome | Edge | Phone |
|---|---|---|---|
| The microphone: speak a question, see it typed, "Sending in 5...", then answered | | | |
| A pause of 2 seconds in the middle of a question does not end it; about 3 quiet seconds do (E-186) | | | |
| Pressing the microphone again ends it at once | | | |
| Phone: the chat page is ready to type in within a few seconds; the first chart still draws | | | |
| Phone: "Load her voice" ends with her voice, or says the device is too slow and uses its own (E-190) | | | |
| Say nothing: after about 10 seconds she says she heard nothing, and words typed before are still there | | | |
| "Edit first" during the countdown stops the sending | | | |
| A click in the text box during the countdown stops it too, and the words can be edited | | | |
| "hi" plays as one clip with no pause between sentences (after `make_intro_audio.py`) | | | |
| Public mode: the note says where the recording goes (Chrome: Google; Edge and phones: Groq) | | | |
| Local with voice installed: the note says "Listening on this computer" | | | |
| "Speak answers" on: answers are spoken; off: silent | | | |
| "Listen" on an answer speaks it; a touch on the Earth stops her | | | |
| "Hear her intro" plays the recorded introduction (after `make_intro_audio.py`) | | | |
| Her name sounds like ee-maw-leh in every path (Kokoro, the clip, the browser voice) | | | |
| A list answer is read out line by line, then its note ("A note: ...") | | | |
| Edge, local mode: "Listen" is heard every time, not only the intro (E-169) | | | |
| Public mode: "Load her voice" shows the size, counts up to 100%, then "Her own voice"; answers use it | | | |
| Public mode: press "Her own voice" again: back to the browser's voice, and forth | | | |
| Public mode, reload: her own voice comes back without a new download | | | |
| Firefox, public mode: the microphone works too (E-185) | | | |

## 3. The Earth

| Check | Chrome | Edge | Phone |
|---|---|---|---|
| It turns west to east, one turn in about 16 seconds, on the landing and chat pages | | | |
| Africa's gold coastline glow is visible but subtle | | | |
| States: thinking (gold arc), listening (sage waves), speaking (gold waves like water) | | | |
| Reduced motion on (Windows: Settings, Accessibility, Visual effects, Animation effects off): it rests on Africa | | | |
| Smooth, with the fan quiet; on the phone too | | | |

## 4. Limits (public mode)

| Check | Chrome | Edge | Phone |
|---|---|---|---|
| The counter goes down by one for each real answer | | | |
| It does not move for "Hello" or "What data do you have?" | | | |
| At 0: the box and samples are switched off; the line gives the countdown and your own clock time | | | |
| With `EMOLE_SITE_DAILY_CAP=1`: "The demo is full today" with its two links | | | |

## 5. Team mode

| Check | Chrome | Edge | Phone |
|---|---|---|---|
| The sign-in page; 5 wrong passwords lock the name for a minute | | | |
| Each person sees only their own chats; rename and delete work | | | |
| Opened from another device on the network (docs/TEAM_SETUP.md) | | | |

## Notes

Write anything that was not right here, with the browser and the mode.
