"""trends.py: the sentence for a result that runs over the years, written by code (Step 4 group 3).

Why (decision E-154, answering Q-14 and Q-19): the model is shown at most 30 rows of a
result. Two countries over 54 years are 108 rows, so on 25 Dec 2026 a hosted model
described only 1970 to 1984 ("with the rest of the years available in the table"), and the
local model said Nigeria's figures were "not included" when the chart showed them. The
number check cannot catch a sentence that leaves things out. For these results the useful
sentence is always the same shape (where each series started, where it ended, how much it
changed, and its highest point when that was in the middle), so code writes it from the
whole result, exactly, and no model call is spent on it.

Rankings and comparisons in one year (decision E-166, the Step 4 close-out): the same is
true of a result with one year and 2 to 10 places, such as "which countries had the highest
inflation in 2024". A model wrote "Argentina at 219.9% and Egypt at 28.3%, while the rest of
the countries are listed in the table" in the owner's sample review. Code now lists every
place with its value, in the result's own order, saying "from highest" or "from lowest" only
when the values really are in that order. See ranking().

When it applies (over the years): a "year" column with at least 3 years, measures Emolé knows (columns.py),
and either one measure for 1 to 8 places, or two measures for one place (the cross-industry
questions). Anything else still goes to the model, with its five checks.

Every number in the sentence comes from the result: first and last values and years, the
highest value and its year, and a change worked out from them (in percentage points for
measures that are already percentages, as a per cent otherwise).
"""
import pandas as pd

from emole.pipeline.columns import COLUMNS

MIN_YEARS = 3
MAX_SERIES = 8
MAX_RANKED = 10
IGNORED_TEXT = {"iso3", "iso_code", "code", "continent_code"}
SERIES_ORDER = ("country", "region", "subregion", "continent", "income_group", "group", "name", "bloc")
POINTS = {"gdp_growth_pct", "inflation_cpi_pct"}   # can be negative: a per cent change means nothing
UNIT = {                                                # how a value is written in a line
    "life_expectancy_years": " years",
    "co2_per_capita_t": " tonnes",
}
HEADER_UNIT = {                                         # said once, in the first line
    "gdp_per_capita_ppp": " (international dollars, PPP)",
    "health_spend_per_capita_ppp": " (international dollars, PPP)",
    "under5_deaths_per_1000": " (deaths per 1,000 live births)",
    "mobile_subs_per_100": " (per 100 people)",
    "air_freight_mtkm": " (million tonne-km)",
    "co2_per_capita_t": " (tonnes per person)",
}
SMALL = {1: "one", 2: "two", 3: "three", 4: "four", 5: "five", 6: "six", 7: "seven", 8: "eight"}
THE_PREFIXES = ("United ", "Democratic Republic", "Central African", "Dominican Republic", "Czech Republic")
THE_NAMES = {"Philippines", "Netherlands", "Gambia", "Bahamas", "Maldives", "Comoros", "Seychelles",
             "Marshall Islands", "Solomon Islands", "Cayman Islands", "Faroe Islands",
             "British Virgin Islands",
             "Virgin Islands", "Turks and Caicos Islands", "Northern Mariana Islands", "Channel Islands",
             "Congo", "Vatican City", "World", "Americas"}
NUMBER_WORDS = {2: "both", 3: "all three", 4: "all four", 5: "all five", 6: "all six", 7: "all seven",
                8: "all eight"}


def the(name: str) -> str:
    """'the United States', 'the Philippines', but 'Nigeria' (said inside a sentence)."""
    return f"the {name}" if name in THE_NAMES or name.startswith(THE_PREFIXES) else name


def _fmt(col: str, value) -> str:
    from emole.pipeline.responder import fmt
    shown = fmt(float(value), COLUMNS[col]["decimals"])
    if col.endswith("_pct"):
        return shown + "%"
    return shown + UNIT.get(col, "")


def _is_points(col: str) -> bool:
    return col.endswith("_pct") or col in POINTS


def _change(col: str, first: float, last: float):
    """(direction word, change text) for one series, e.g. ("rose", "up 21.4 points")."""
    from emole.pipeline.responder import fmt
    diff = last - first
    if _is_points(col):
        size = abs(diff)
        if size < 0.5:
            return "stayed about the same", "about the same"
        word = "rose" if diff > 0 else "fell"
        return word, f"{'up' if diff > 0 else 'down'} {fmt(size, 1)} points"
    if col == "life_expectancy_years":                  # years of life: say the years gained or lost
        if abs(diff) < 0.5:
            return "stayed about the same", "about the same"
        return ("rose" if diff > 0 else "fell"), f"{'up' if diff > 0 else 'down'} {fmt(abs(diff), 1)} years"
    if first <= 0:
        return ("rose" if diff > 0 else "fell" if diff < 0 else "stayed the same"), ""
    rel = diff / first * 100
    if abs(rel) < 2:
        return "stayed about the same", "about the same"
    word = "rose" if rel > 0 else "fell"
    size = fmt(abs(rel), 0) if abs(rel) >= 10 else fmt(abs(rel), 1)
    return word, f"{'up' if rel > 0 else 'down'} {size}%"


def _series_column(df):
    text = [c for c in df.columns if c not in IGNORED_TEXT and c != "year"
            and not pd.api.types.is_numeric_dtype(df[c])]
    if not text:
        return None
    for name in SERIES_ORDER:
        if name in text:
            return name
    return text[0] if len(text) == 1 else None


def _points(df, col):
    rows = df[["year", col]].dropna().sort_values("year")
    if len(rows) < 2:
        return None
    years = rows["year"].astype(int).tolist()
    values = rows[col].astype(float).tolist()
    top = max(range(len(values)), key=lambda i: values[i])
    return {"y0": years[0], "v0": values[0], "y1": years[-1], "v1": values[-1],
            "ytop": years[top], "vtop": values[top], "middle_top": 0 < top < len(values) - 1}


def _one_line(col, p) -> str:
    word, change = _change(col, p["v0"], p["v1"])
    text = f"from {_fmt(col, p['v0'])} in {p['y0']} to {_fmt(col, p['v1'])} in {p['y1']}"
    if change and change != "about the same":
        text += f" ({change})"
    if p["middle_top"]:
        text += f", highest {_fmt(col, p['vtop'])} in {p['ytop']}"
    return text


def summary(question: str, df) -> str:
    """The code-written sentence for a result over the years, or '' when it does not apply."""
    if df is None or df.empty or "year" not in df.columns:
        return ""
    try:
        if pd.to_numeric(df["year"], errors="coerce").dropna().nunique() < MIN_YEARS:
            return ""
    except Exception:
        return ""
    numeric = [c for c in df.columns if c != "year" and pd.api.types.is_numeric_dtype(df[c])
               and not str(c).endswith("_year")]
    measures = [c for c in numeric if c in COLUMNS]
    if not measures or len(measures) != len(numeric) or len(measures) > 2:
        return ""                      # an unknown worked-out column: let the model explain it
    series = _series_column(df)
    if series is None:
        return ""
    names = list(dict.fromkeys(df[series].dropna().astype(str)))
    if not names or len(names) > MAX_SERIES or (len(measures) == 2 and len(names) != 1):
        return ""

    if len(measures) == 2:                             # one place, two measures (cross-industry)
        place = names[0]
        parts = []
        for col in measures:
            p = _points(df, col)
            if p is None:
                return ""
            word, _ = _change(col, p["v0"], p["v1"])
            parts.append(f"{COLUMNS[col]['label']} {word} {_one_line(col, p)}")
        return f"In {the(place)}, {parts[0]}, and {parts[1]}."

    col = measures[0]
    label = COLUMNS[col]["label"]
    found = {}
    for name in names:
        p = _points(df[df[series].astype(str) == name], col)
        if p is not None:
            found[name] = p
    if not found:
        return ""
    if len(found) == 1:
        name, p = next(iter(found.items()))
        word, _ = _change(col, p["v0"], p["v1"])
        title = label[0].upper() + label[1:] + HEADER_UNIT.get(col, "")
        return f"{title} in {the(name)} {word} {_one_line(col, p)}."

    words = {n: _change(col, p["v0"], p["v1"])[0] for n, p in found.items()}
    y0 = min(p["y0"] for p in found.values())
    y1 = max(p["y1"] for p in found.values())
    count = NUMBER_WORDS.get(len(found), f"all {len(found)}")
    kind = "countries" if series == "country" else "places"
    rising = sum(1 for w in words.values() if w == "rose")
    falling = sum(1 for w in words.values() if w == "fell")
    if rising == len(found):
        head = f"rose in {count} {kind}"
    elif falling == len(found):
        head = f"fell in {count} {kind}"
    elif len(found) == 2 and rising == 1 and falling == 1:
        up = next(n for n, w in words.items() if w == "rose")
        down = next(n for n, w in words.items() if w == "fell")
        head = f"rose in {the(up)} and fell in {the(down)}"
    else:
        head = f"rose in {SMALL.get(rising, rising)} of the {SMALL.get(len(found), len(found))} {kind}"
        if falling:
            head += f" and fell in {SMALL.get(falling, falling)}"
    lines = [f"{label[0].upper() + label[1:]}{HEADER_UNIT.get(col, '')} {head} between {y0} and {y1}:"]
    for name, p in found.items():
        lines.append(f"- {name}: {_one_line(col, p)}")
    last = {n: p["v1"] for n, p in found.items() if p["y1"] == y1}
    if len(last) == len(found):
        high = max(last, key=last.get)
        low = min(last, key=last.get)
        lines.append(f"In {y1}, {the(high)} was highest and {the(low)} lowest.")
    return "\n".join(lines)


def ranking(question: str, df) -> str:
    """The code-written answer for one year and 2 to 10 places (a ranking or a comparison),
    or '' when it does not apply."""
    if df is None or df.empty or "year" not in df.columns:
        return ""
    years = pd.to_numeric(df["year"], errors="coerce").dropna().unique()
    if len(years) != 1:
        return ""
    numeric = [c for c in df.columns if c != "year" and pd.api.types.is_numeric_dtype(df[c])
               and not str(c).endswith("_year")]
    measures = [c for c in numeric if c in COLUMNS]
    if len(measures) != 1 or len(numeric) != 1:
        return ""
    series = _series_column(df)
    if series is None:
        return ""
    col = measures[0]
    rows = df[[series, col]].dropna()
    names = rows[series].astype(str).tolist()
    if not 2 <= len(names) <= MAX_RANKED or len(set(names)) != len(names):
        return ""
    values = rows[col].astype(float).tolist()
    label = COLUMNS[col]["label"]
    title = label[0].upper() + label[1:] + HEADER_UNIT.get(col, "")
    year = int(years[0])
    ordered = len(values) >= 3 and values[0] != values[-1]    # two places: no order is claimed
    if ordered and all(a >= b for a, b in zip(values, values[1:], strict=False)):
        head = f"{title} in {year}, from highest:"
    elif ordered and all(a <= b for a, b in zip(values, values[1:], strict=False)):
        head = f"{title} in {year}, from lowest:"
    else:
        head = f"{title} in {year}:"
    lines = [head] + [f"- {name}: {_fmt(col, value)}" for name, value in zip(names, values, strict=True)]
    return "\n".join(lines)


def sentence(question: str, df) -> str:
    """The code-written answer for a result over the years or a one-year ranking, else ''."""
    return summary(question, df) or ranking(question, df)
