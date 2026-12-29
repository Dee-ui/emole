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

What is said (speech_chunks, decision E-167): the whole answer, then its notes. A list is
read as sentences ("- Ghana: from 3,721 in 2005 to 7,358 in 2025" becomes "Ghana, from ...").
A list under headings (the list of measures) is read heading by heading, names only
("Movement: air passengers, airline departures, ..."), because the details are dates and
counts that are tiring to hear. Only a very long list is cut ("And 9 more, on screen"), and
the whole is capped at MAX_SPOKEN_CHARS. Until the close-out of Step 4 a list was skipped
with "The full details are on screen"; the owner found that defeated the point of a voice.
Sentences come one by one, so the first can play while the next is made.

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


def _item(line: str) -> str:
    """One list line as a spoken sentence: "- Ghana: from 3,721 ..." -> "Ghana, from 3,721 ..."."""
    body = LIST_LINE.sub("", line).strip()
    body = re.sub(r"^([^:]{1,60}):\s+", r"\1, ", body, count=1)
    return body if body.endswith((".", "!", "?")) else body + "."


def _name_only(line: str) -> str:
    """A catalogue line's name: "- Internet users, % of population: newest ..." -> "internet users"."""
    name = LIST_LINE.sub("", line).split(":", 1)[0].split(",", 1)[0].strip()
    if len(name) > 1 and name[0].isupper() and name[1].islower():
        name = name[0].lower() + name[1:]
    return name


def _and_list(names: list) -> str:
    return names[0] if len(names) == 1 else ", ".join(names[:-1]) + " and " + names[-1]


def _is_heading(line: str) -> bool:
    """A short title line in a list, such as "Movement (M)"."""
    line = line.strip()
    return 0 < len(line) <= 40 and not LIST_LINE.match(line) and not line.endswith((".", "!", "?", ":"))


def _spoken_lines(lines: list) -> list:
    """The answer as a list of spoken sentences (before rewriting numbers and words)."""
    bullets = [i for i, line in enumerate(lines) if LIST_LINE.match(line)]
    if not bullets:
        return [" ".join(line.strip() for line in lines)]
    first, last = bullets[0], bullets[-1]
    catalogue = any(not LIST_LINE.match(lines[i]) for i in range(first, last + 1))
    start = first - 1 if catalogue and first > 0 and _is_heading(lines[first - 1]) else first
    out = [line.strip() for line in lines[:start]]
    if out and out[-1].endswith(":"):
        out[-1] = out[-1][:-1] + "."
    if catalogue:
        # A list under headings (the list of measures): each heading with its names only.
        groups = []
        for line in lines[start:last + 1]:
            if LIST_LINE.match(line):
                if not groups:
                    groups.append(["", []])
                groups[-1][1].append(_name_only(line))
            else:
                groups.append([re.sub(r"\s*\([^)]*\)\s*$", "", line.strip()), []])
        for head, names in groups:
            if names:
                said = _and_list(names)
                out.append(f"{head}: {said}." if head else said[0].upper() + said[1:] + ".")
    else:
        items = [_item(lines[i]) for i in bullets]
        if len(items) > config.MAX_SPOKEN_ITEMS:
            more = len(items) - (config.MAX_SPOKEN_ITEMS - 2)
            items = items[:config.MAX_SPOKEN_ITEMS - 2] + [f"And {more} more, on screen."]
        out += items
    out += [line.strip() for line in lines[last + 1:]]
    return out


def speech_chunks(text: str, kind: str, notes=None) -> list:
    """What she says for one answer, as spoken sentences: the answer, then its notes.
    Nothing for an error or an empty text."""
    if not text or kind == "error":
        return []
    lines = [line for line in text.splitlines() if line.strip()]
    if not lines:
        return []
    parts = _spoken_lines(lines)
    parts += [f"A note: {n.strip()}" for n in (notes or []) if str(n).strip()]
    chunks, total = [], 0
    for part in parts:
        for sentence in _SENTENCE.split(part):
            sentence = sentence.strip()
            if not sentence:
                continue
            if chunks and total + len(sentence) > config.MAX_SPOKEN_CHARS:
                chunks.append("The rest is on screen.")
                return [c for c in chunks if c]
            chunks.append(to_speech(sentence))
            total += len(sentence)
    return [c for c in chunks if c]
