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
  asked year   one year asked: the SQL's single "year = N" must be that year  (soft, fixed in code)
  latest year  no year asked: one or a few countries use their OWN latest year
               with a value; rankings and groups use the broad-coverage year  (soft, fixed in code)
  whole group  a group named, nothing country by country asked: one value per year
               for the group, never a row per member country                  (soft, fixed in code)
  whole-group ranking  "rank the Middle East countries" with no number: every member,
               no LIMIT                                                       (soft, fixed in code)
  several latest  two or more countries with ORDER BY year DESC LIMIT 1 keeps one
               country only: keep the latest row of EACH country              (soft, fixed in code)
  rankings     "which countries" must rank countries, not groups              (soft)
  no joins     one table, read once: no JOIN and no "FROM a, b". A join can attach
               one country's number to another country's name (decision E-04, made
               a check in E-85; found by DuckDB's own SQL parser)             (hard)

Hard checks must pass before the query runs. Soft checks only ask for a repair when a
repair attempt is still left, so they never block an answer.

The five checks marked Step 3 close-out (asked year, own latest year, whole group,
whole-group ranking, several latest) were added after the four-model evaluation: each one
is a failure a real model made on the test set (decision E-108, docs/EVALUATION.md 6).
"""
import json
import re

import duckdb

from emole.groupmath import RULE_FUNCTION
from emole.pipeline import catalog, names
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
RANGE_WORDS = re.compile(r"\b(since|from|between|after|before|until|till|through)\b"
                         r"|\bto\s+(19[7-9]\d|20\d\d)\b", re.I)
RANK_ALL = re.compile(r"\b(rank|ranks|ranked|ranking|order|sort|sorted|list)\b", re.I)
NUMBER_WORDS = re.compile(r"\b(top|bottom|first|last|few|one|two|three|four|five|six|seven|eight|nine|ten|"
                          r"eleven|twelve|fifteen|twenty)\b", re.I)
COUNTRY_WISE = re.compile(r"\b(which|rank\w*|order|sort\w*|list|top|bottom|highest|lowest|most|least|"
                          r"fewest|best|worst|countr(y|ies)|each|every|members?|nations?|compare\w*|"
                          r"versus|vs)\b", re.I)
YEAR_EQUALS = re.compile(r"\byear\s*=\s*(\d{4})\b")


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
    return len(_codes(sql)) == 1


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
def _codes(sql: str) -> set:
    """The iso3 codes the query filters on: iso3 = 'NGA' and iso3 IN ('NGA', 'KEN')."""
    codes = set(re.findall(r"\biso3\s*=\s*'([A-Z]{3})'", sql))
    for lst in re.findall(r"\biso3\s+in\s*\(([^)]*)\)", sql, re.I):
        codes |= set(re.findall(r"'([A-Z]{3})'", lst))
    return codes


def _target_year(sql: str, ranking: bool):
    cols = metric_columns(sql)
    if not cols:
        return None
    if ranking:
        return min((catalog.column(c)["broad_year"] or catalog.column(c)["latest_year"]) for c in cols)
    # one or a few named countries: each country's OWN latest year with a value. The column's
    # latest year can have values for only some countries: Morocco's health spending ends in
    # 2023 while the column runs to 2024, and pinning 2024 returned no data (Step 3, LY04).
    own = [catalog.country_latest_year(code, c) for code in _codes(sql) for c in cols]
    own = [y for y in own if y is not None]
    if own:
        return min(own)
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
# ASKED YEAR (soft, fixed in code). Step 3: both Gemini models answered "the 10 countries
# with the highest internet use in 2023" with year = 2024, the broad-coverage year shown
# in DATA FACTS for rankings with NO year named (CT04, RA02).
# ---------------------------------------------------------------------------
def _asked_year(question: str):
    asked = set(YEAR_IN_TEXT.findall(question))
    if len(asked) != 1 or RANGE_WORDS.search(question):
        return None
    return asked.pop()


def asked_year_problem(question: str, sql: str):
    want = _asked_year(question)
    years = set(YEAR_EQUALS.findall(sql))
    if not want or len(years) != 1:
        return None
    got = years.pop()
    if got != want:
        return f"The question asks about {want}, so filter year = {want}, not year = {got}."
    return None


def fix_asked_year(question: str, sql: str):
    if not asked_year_problem(question, sql):
        return None
    return YEAR_EQUALS.sub(f"year = {_asked_year(question)}", sql)


# ---------------------------------------------------------------------------
# WHOLE GROUP (soft, fixed in code). Step 3: "How did air passengers in the Middle East
# change from 2015 to 2023?" came back as one line per member country (ME05). A group
# named with nothing asked country by country means the group as one: one value per year,
# with each column's own group rule, as in the prompt's worked examples.
# ---------------------------------------------------------------------------
def _plain_select(sql: str):
    """(start, end, items) of a SELECT list made only of plain column names, else None."""
    head = re.match(r"(?is)\s*select\s+(.*?)\s+from\s", sql)
    if not head:
        return None
    items = [i.strip() for i in head.group(1).split(",")]
    if not all(re.fullmatch(r"\w+", i) for i in items):
        return None
    return head.start(1), head.end(1), items


def _whole_group_parts(question: str, sql: str, res):
    if len(res.groups) != 1 or res.countries or res.world or COUNTRY_WISE.search(question):
        return None
    if aggregates(sql) or _group_by(sql) or re.search(r"\blimit\b", sql, re.I):
        return None
    plain = _plain_select(sql)
    if not plain:
        return None
    cols = catalog.get_facts()["columns"]
    items = plain[2]
    metrics = [i for i in items if i in cols]
    rest = set(items) - set(metrics)
    if not metrics or "year" not in rest or not rest & {"country", "iso3"}:
        return None
    if rest - {"country", "iso3", "year"}:
        return None
    return plain, metrics


def whole_group_problem(question: str, sql: str, res=None):
    res = res if res is not None else names.resolve(question)
    if not _whole_group_parts(question, sql, res):
        return None
    return (f"The question asks about {res.groups[0].name} as a whole: combine its countries into one "
            "value per year with each column's group rule (GROUP BY year), not one row per country.")


def fix_whole_group(question: str, sql: str, res=None):
    res = res if res is not None else names.resolve(question)
    parts = _whole_group_parts(question, sql, res)
    if not parts:
        return None
    (_, end, _), metrics = parts
    label = re.sub(r"\s*\(.*\)\s*$", "", res.groups[0].name).replace("'", "''")
    select = ", ".join([f"'{label}' AS group_name", "year"]
                       + [f"{RULE_FUNCTION[catalog.column(c)['rule']]}({c}) AS {c}" for c in metrics])
    rest = re.sub(r"(?is)\s+order\s+by\s+.*$", "", sql[end:].rstrip().rstrip(";").rstrip())
    return f"SELECT {select}{rest} GROUP BY year ORDER BY year;"


# ---------------------------------------------------------------------------
# WHOLE-GROUP RANKING (soft, fixed in code). Step 3: "Rank the Middle East countries by life
# expectancy in 2023." stopped at 10 of the 16 countries (ME04). Rule 8 of the prompt says
# "LIMIT the number asked for, or 10", while its own Middle East example has no LIMIT. When
# a named group is ranked and no number is asked, every member is listed.
# ---------------------------------------------------------------------------
LIMIT_AT_END = re.compile(r"\s+limit\s+\d+\s*;?\s*$", re.I)


def _whole_group_limit(question: str, sql: str, res):
    if not RANK_ALL.search(question) or NUMBER_WORDS.search(question):
        return None
    if re.search(r"\d", YEAR_IN_TEXT.sub("", question)):
        return None
    if not res.groups or res.countries or _group_by(sql) or aggregates(sql):
        return None
    if not re.search(r"\border\s+by\b", sql, re.I):
        return None
    if not re.search(r"(?is)^\s*select\b.*?\bcountry\b.*?\bfrom\b", sql):
        return None
    return LIMIT_AT_END.search(sql)


def whole_group_limit_problem(question: str, sql: str, res=None):
    res = res if res is not None else names.resolve(question)
    if not _whole_group_limit(question, sql, res):
        return None
    return (f"The question ranks every country in {res.groups[0].name} and asks for no number, "
            "so list them all: no LIMIT.")


def fix_whole_group_limit(question: str, sql: str, res=None):
    res = res if res is not None else names.resolve(question)
    m = _whole_group_limit(question, sql, res)
    if not m:
        return None
    return sql[:m.start()] + (";" if sql.rstrip().endswith(";") else "")


# ---------------------------------------------------------------------------
# SEVERAL LATEST (soft, fixed in code). Step 3 and the owner's chat on 4 Dec: "the latest life
# expectancy in Ghana and Kenya" was written ORDER BY country, year DESC LIMIT 1, which keeps
# Ghana only (LY06). The fix keeps the latest row of each country instead.
# ---------------------------------------------------------------------------
LATEST_ONE = re.compile(r"(?is)\s+order\s+by\s+([^;]*?)\s+limit\s+1\s*;?\s*$")


def _several_latest(sql: str):
    if len(_codes(sql)) < 2 or aggregates(sql) or _group_by(sql):
        return None
    m = LATEST_ONE.search(sql)
    if not m or not re.search(r"\byear\s+desc\b", m.group(1), re.I):
        return None
    return m


def several_latest_problem(sql: str):
    if not _several_latest(sql):
        return None
    return ("The question names several countries, but ORDER BY year DESC LIMIT 1 keeps one row only. "
            "Keep the latest row of EACH country.")


def fix_several_latest(sql: str):
    m = _several_latest(sql)
    if not m:
        return None
    return (sql[:m.start()] + " QUALIFY row_number() OVER (PARTITION BY iso3 ORDER BY year DESC) = 1 "
            "ORDER BY country;")


# ---------------------------------------------------------------------------
# ALL TOGETHER
# ---------------------------------------------------------------------------
def apply_instant_fixes(question: str, sql: str, res=None):
    """Returns (sql, list of fixes made). Each fix is kept only if its check then passes."""
    res = res if res is not None else names.resolve(question)
    made = []
    steps = (
        ("asked year", lambda s: asked_year_problem(question, s), lambda s: fix_asked_year(question, s)),
        ("whole group", lambda s: whole_group_problem(question, s, res),
         lambda s: fix_whole_group(question, s, res)),
        ("per person", lambda s: per_person_problem(question, s), lambda s: fix_per_person(question, s)),
        ("group maths", group_maths_problem, fix_group_maths),
        ("latest year", lambda s: latest_year_problem(question, s), lambda s: fix_latest_year(question, s)),
        ("whole-group ranking", lambda s: whole_group_limit_problem(question, s, res),
         lambda s: fix_whole_group_limit(question, s, res)),
        ("several latest", several_latest_problem, fix_several_latest),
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


def soft_problem(question: str, sql: str, res=None):
    res = res if res is not None else names.resolve(question)
    return (asked_year_problem(question, sql) or latest_year_problem(question, sql)
            or ranking_problem(question, sql) or whole_group_problem(question, sql, res)
            or whole_group_limit_problem(question, sql, res) or several_latest_problem(sql))
