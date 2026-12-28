"""speech_text.py: turn a written answer into words that are easy to SAY (Step 4 group 3).

Ported from the earlier build (E-157). Voices read text literally: "227,882,945", "CO2",
"GDP" or "36.5%" are clear on screen but come out garbled when spoken. This file rewrites
them into plain spoken English before any voice sees them:
    227,882,945       -> about two hundred and twenty-eight million (rounded when spoken)
    9,490             -> nine thousand, four hundred and ninety
    36.5%             -> thirty-six point five percent
    in 2023           -> in twenty twenty-three
    GDP, CO2, PPP     -> G D P, C O 2, P P P
Only the SPOKEN version changes; the screen always shows the exact numbers.

What is said (speech_chunks): the first sentences of an answer, up to MAX_SPOKEN_CHARS. A
list (lines starting "- ") is not read out: she says its first line and "The full details
are on screen." Sentences come one by one, so the first can play while the next is made.

Her name stays written "Emolé" here: Kokoro says it from the approved phonemes
(web/voice.py), and the browser's voices get the approved respelling (the page swaps it).
"""
import re

from num2words import num2words

from emole import config

SAY_AS = {   # whole words or symbols to replace (matched case-sensitively)
    "GDP": "G D P", "CO2": "C O 2", "PPP": "P P P", "SQL": "S Q L", "CSV": "C S V", "PNG": "P N G",
    "UN": "U N", "USA": "U S A", "UK": "U K", "UAE": "U A E", "DR": "D R", "OWID": "Our World in Data",
    "km": "kilometres", "tonne-km": "tonne kilometres", "&": "and", "%": " percent",
    "e.g.": "for example", "i.e.": "that is", "vs.": "versus", "vs": "versus",
}
KEEP_CAPS = {"I", "A"}                    # single capital words that are real words
LIST_LINE = re.compile(r"^\s*-\s+")
_SENTENCE = re.compile(r"(?<=[.!?])\s+(?=[A-Z\"(])")


def _number_words(text: str) -> str:
    clean = text.replace(",", "")
    value = float(clean)
    if abs(value) >= config.SPEECH_ROUND_FROM:        # big numbers: rounded when spoken
        for size, word in ((1e12, "trillion"), (1e9, "billion"), (1e6, "million")):
            if abs(value) >= size:
                short = round(value / size, 1)
                short = int(short) if float(short).is_integer() else short
                return f"about {num2words(short)} {word}"
    if "." in clean:
        whole, dec = clean.split(".", 1)
        dec = dec.rstrip("0")
        if not dec:
            return num2words(int(whole))
        if len(dec) > 2:                                # 54.3333 -> 54.33
            return num2words(round(value, 2))
        sign = "minus " if whole.startswith("-") else ""
        return sign + num2words(abs(int(whole))) + " point " + " ".join(num2words(int(d)) for d in dec)
    return num2words(int(clean))


def to_speech(text: str) -> str:
    """The spoken version of one piece of text."""
    t = text
    # (1) Brackets: keep the words, drop the brackets.
    t = re.sub(r"([.!?])\s*\(([^)]*)\)", r"\1 \2", t)
    t = re.sub(r"\s*\(([^)]*)\)", r", \1", t)
    t = t.replace("_", " ").replace("international-$", "international dollars")
    # (2) Known words and symbols.
    for word, say in SAY_AS.items():
        if word[0].isalnum():                             # a word: only when it stands alone
            t = re.sub(rf"(?<![\w]){re.escape(word)}(?![\w])", say, t)
        else:                                             # a symbol: wherever it is ("36.5%")
            t = t.replace(word, f" {say} ")
    t = re.sub(r"\$\s*(\d[\d,]*(?:\.\d+)?)", r"\1 dollars", t)
    # (3) Years: a 4-digit number from 1900 to 2099 with no comma, not part of a bigger number.
    t = re.sub(r"(?<![\d,.])(19\d{2}|20\d{2})(?!\d|[,.]\d)", lambda m: num2words(int(m[1]), to="year"), t)
    # (4) All other numbers: 9,490 / 54.3 / 227,882,945 / -2.9
    t = re.sub(r"(?<![\w.])-?\d{1,3}(?:,\d{3})+(?:\.\d+)?|(?<![\w.])-?\d+(?:\.\d+)?",
               lambda m: _number_words(m[0]), t)
    # (5) Leftover short codes in capitals (NGA, OECD): spell them out.
    t = re.sub(r"\b[A-Z]{2,5}\b", lambda m: m[0] if m[0] in KEEP_CAPS else " ".join(m[0]), t)
    t = re.sub(r"\s+([,.;:!?])", r"\1", t)
    return re.sub(r"\s{2,}", " ", t).strip()


def speech_chunks(text: str, kind: str) -> list:
    """What she says for one answer, as spoken sentences. Nothing for an error or an empty text."""
    if not text or kind == "error":
        return []
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return []
    if len(lines) > 1 and any(LIST_LINE.match(line) for line in lines):
        spoken = lines[0].rstrip(":") + ". The full details are on screen."
    else:
        spoken = " ".join(line.strip() for line in lines)
    chunks, total = [], 0
    for sentence in _SENTENCE.split(spoken):
        sentence = sentence.strip()
        if not sentence:
            continue
        if chunks and total + len(sentence) > config.MAX_SPOKEN_CHARS:
            break
        chunks.append(to_speech(sentence))
        total += len(sentence)
    return [c for c in chunks if c]
