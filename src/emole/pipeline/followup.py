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
