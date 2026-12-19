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
- "and Kenya?", "what about Senegal?", "same for Egypt": when the message is only a
  new country and the earlier question names exactly one country, code swaps the one
  for the other and no model is called (Step 3 close-out, decision E-110). The local
  model once read "and Kenya?" as "Ghana and Kenya" (4 Dec 2026 and test FU03); a swap
  in code cannot, and it also works when every model is busy.
- If the rewrite call fails (every model busy or too slow) and the message cannot stand
  on its own (it names no measure, like "and the EU?"), Emolé says so and asks for the
  full question, instead of guessing what it meant (decision E-83).
"""
import re

from emole.pipeline import llm, names
from emole.pipeline.columns import columns_in
from emole.pipeline.prompts import build_followup_messages

CUES = re.compile(
    r"^\s*(and|but|also|so|now|then|what about|how about|what of|same for|same but|only|instead|"
    r"add|remove|drop|compare (it|that|them)|make it|show (it|that|them)|in \d{4}|for \d{4})\b"
    r"|\b(it|that|those|these|them|same|previous|above|instead|again|as well|too)\b",
    re.IGNORECASE)
NUM = re.compile(r"\d[\d,]*(?:\.\d+)?")
SWAP = re.compile(r"^\s*(?:and|what about|how about|what of|same for|and for|now)\s+(?P<rest>.+?)[\s?.!]*$",
                  re.IGNORECASE)
FILLER = re.compile(r"\b(the|for|please)\b", re.IGNORECASE)


class RewriteFailed(Exception):
    """The follow-up could not be rewritten, and the message does not stand on its own."""


def looks_like_followup(question: str) -> bool:
    return bool(CUES.search(question)) or len(question.split()) <= 4


def unclear_reply(question: str) -> str:
    return (f'I couldn\'t link "{question}" to your earlier question just now (no model answered in '
            "time). Please ask it as a full question, naming the measure, the place and the year.")


def swap_country(question: str, earlier: str):
    """'and Kenya?' after 'What is the latest life expectancy in Ghana?' ->
    'What is the latest life expectancy in Kenya?'. None when the message is more than one
    country, or the earlier question does not name exactly one country exactly once."""
    m = SWAP.match(question)
    if not m:
        return None
    new = names.resolve(m.group("rest"))
    if new.unknown or len(new.places) != 1 or new.places[0].kind != "country":
        return None
    leftover = m.group("rest").replace(new.places[0].said, " ")
    if FILLER.sub(" ", leftover).strip(" ?.!,"):
        return None                                   # "and Kenya's inflation?" says more than a place
    old = names.resolve(earlier)
    if len(old.places) != 1 or old.places[0].kind != "country":
        return None
    said = old.places[0].said
    if len(re.findall(rf"(?<!\w){re.escape(said)}(?!\w)", earlier)) != 1:
        return None
    return re.sub(rf"(?<!\w){re.escape(said)}(?!\w)", lambda _: new.places[0].name, earlier, count=1)


def resolve(question: str, history: list) -> str:
    """history: earlier questions in this chat, oldest first (already resolved).
    Returns the full question. Raises RewriteFailed when the rewrite call failed and the
    message names no measure, so the engine can ask for the full question."""
    if not history or not looks_like_followup(question):
        return question
    earlier = history[-1:]
    try:
        swapped = swap_country(question, earlier[0])
    except Exception:                                 # never let the shortcut break a follow-up
        swapped = None
    if swapped:
        return swapped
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
