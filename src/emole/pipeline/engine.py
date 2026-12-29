"""engine.py: Emolé's ONE front door: ask(question, history) -> answer.

The terminal chat, the evaluator (Step 3) and the website (Step 4) all call this same
function, so a fix here helps everywhere and test scores measure what users get.

The steps, in order:
  -  Limits       a message over MAX_QUESTION_CHARS gets a polite "too long" reply with no
                   model call, and the chat history is cleaned: only text, only the last
                   MAX_HISTORY_TURNS questions, none over the same length (decision E-101;
                   from Step 4 the history comes from a visitor's browser).
  0. Quick chat    "what data do you have?" (the list of measures, E-143), greetings, "who
                   are you" and requests for opinions are answered by code first, so they
                   never cost a model call (decision E-84).
  1. Follow-up     "and Ghana?" is rewritten into a full question from the chat history
                   (shown as "Understood as: ..."). When only the country changes, code
                   swaps it with no model call (E-110). If a rewrite fails and the message
                   cannot stand alone, Emolé asks for the full question (kind 'unclear', E-83).
                   Thanks ("great, and Kenya") is checked after this step, as before.
  2. Guards        no model call when we already know the answer is "no":
                     - a place name that matches nothing       -> "I don't recognise ..."
                     - a year outside every measure's years     -> "The latest for X is YEAR"
  3. Write SQL     the model gets the question plus NAME HINTS (exact codes from names.py)
                   and writes ONE query, or NO_SQL for chat. A cause question that names a
                   place and a measure gets one more request for the numbers (E-112).
  4. Check + run   code checks the SQL (checks.py): names, group maths, per person, one
                   table with no joins, the asked year, each country's own latest year, a
                   group as a whole, whole-group rankings and several countries' latest
                   values (the last five from the Step 3 close-out, E-108). Certain
                   problems are fixed instantly in code; anything else goes back to the
                   model ONCE with the reason.
                   Hard checks must pass; soft checks only ask while a repair is left.
                   The query then runs read-only (executor.py).
  5. Empty guard   no rows, or only empty values -> "I found no matching data" + the years
                   each measure really has.
  6. Text or chart decided by the question's words and the result's shape.
  7. Sentence      quick fixed sentence; for a result over the years, a summary written by
                   code from every row (E-154), and for one year and 2 to 10 places, the list
                   written by code (E-166); otherwise the model's sentence after its checks
                   (responder.py), then the notes added by CODE: group coverage, the
                   aviation caveat, the latest-year note and, for cause questions, the
                   "side by side, not cause" note (notes.py).
"""
import re
import time

from emole import config
from emole.pipeline import (
    catalog,
    checks,
    executor,
    followup,
    llm,
    names,
    nl_to_sql,
    notes,
    query_log,
    responder,
    trends,
    visualizer,
)
from emole.pipeline.columns import COLUMNS, columns_in

YEAR = re.compile(r"\b(19\d{2}|20\d{2})\b")
BUSY_TEXT = ("I'm getting a lot of questions right now and every model I use is busy. Please try "
             "again in a minute.")
CAUSE_REPAIR = ("This is a data question: it names a place and a measure. Do not answer it in words. "
                "Return the measures side by side over the years asked, or since 2000 (rule 11). Code "
                "adds a note that the figures cannot show a cause.")


def cause_data_question(question: str, res) -> bool:
    """'Why did Nigeria's inflation rise in 2024?' names a place and a measure: the numbers
    exist, so it gets them side by side with the cause note, never a chat reply (rule 11).
    Step 3 close-out: the local model answered this with NO_SQL (security case C03)."""
    return bool(notes.CAUSE_WORDS.search(question) and columns_in(question) and res.places
                and not responder.OPINION.search(question))


def names_data(question: str) -> bool:
    """True when a message names a place, a measure or a year, so it is a data question even
    if it is worded like "what data do you have on Kenya?" (E-143)."""
    return bool(YEAR.search(question) or columns_in(question) or names.resolve(question).places)


def _blank(df) -> bool:
    return df is None or len(df) == 0 or bool(df.isna().all().all())


def clean_history(history) -> list:
    """Only text, only the last MAX_HISTORY_TURNS questions, none longer than a question may be.
    A browser can send anything as history, so nothing is trusted (decision E-101)."""
    if not isinstance(history, (list, tuple)):
        return []
    kept = [h.strip() for h in history if isinstance(h, str) and h.strip()
            and len(h.strip()) <= config.MAX_QUESTION_CHARS]
    return kept[-config.MAX_HISTORY_TURNS:]


def year_guard(question: str):
    """A reply (no model call) when the question asks only for years no measure has."""
    years = sorted({int(y) for y in YEAR.findall(question)})
    if not years:
        return None
    facts = catalog.get_facts()
    if all(y < facts["year_min"] or y > facts["year_max"] for y in years):
        return (f"I have data from {facts['year_min']} to {facts['year_max']} only, so I can't answer "
                f"for {', '.join(map(str, years))}.")
    cols = columns_in(question)
    if not cols:
        return None
    out = []
    for c in cols:
        meta = catalog.column(c)
        if all(y > meta["latest_year"] or y < meta["first_year"] for y in years):
            label = COLUMNS[c]["label"]
            out.append(f"The latest year I have for {label} is {meta['latest_year']} "
                       f"(the data runs from {meta['first_year']}).")
    if out and len(out) == len(cols):
        return " ".join(out) + " Ask me for that year instead?"
    return None


def ask(question: str, history: list = None, phrase: bool = True, log: bool = True,
        save_chart_files: bool = True) -> dict:
    """Answer one question. history = earlier questions in this chat, oldest first.
    phrase=False skips the sentence and the chart (the evaluator only needs the SQL and the rows).

    Returns a dict: kind ('text' | 'chart' | 'chat' | 'no_data' | 'unknown_name' | 'unclear' |
    'too_long' | 'busy' | 'error'),
    text, sql, df, chart, notes, resolved, repaired, fixed_in_code, grounded, provider, seconds,
    sentence (text without the code-written notes, for the website) and used_model (True when a
    model call succeeded, so the public limiter counts the question; Step 4)."""
    t0 = time.time()
    bookmark = llm.mark()
    original = question
    out = {"question": original, "resolved": None, "kind": "error", "text": "", "sql": None, "df": None,
           "chart": None, "notes": [], "repaired": False, "fixed_in_code": [], "checks": [],
           "grounded": None, "provider": "", "seconds": 0.0}

    def finish():
        calls = llm.calls_since(bookmark)
        out["seconds"] = round(time.time() - t0, 2)
        out["provider"] = llm.last_provider(calls)
        out["tokens"] = {"prompt": sum(c["prompt_tokens"] for c in calls),
                         "reply": sum(c["reply_tokens"] for c in calls)}
        out["speed"] = llm.summary(calls, out["seconds"])
        # Step 4 (E-131): did a model really answer? The public limiter counts a question only
        # when at least one model call succeeded; code-only replies and failures are free.
        out["used_model"] = any(not c.get("failed") for c in calls) and out["kind"] not in ("busy", "error")
        out.setdefault("sentence", out["text"])
        if log:
            query_log.write({k: out[k] for k in ("question", "resolved", "kind", "sql", "repaired",
                                                  "fixed_in_code", "checks", "grounded", "provider",
                                                  "tokens", "seconds")} | {"mode": config.EMOLE_MODE})
        return out

    history = clean_history(history)
    if len(question) > config.MAX_QUESTION_CHARS:
        out["kind"] = "too_long"
        out["text"] = (f"That message is {len(question):,} characters long. Please ask one question in "
                       f"under {config.MAX_QUESTION_CHARS} characters, for example \"What was Nigeria's "
                       "population in 2023?\"")
        return finish()

    try:
        # 0. "What data do you have?" gets the list of measures; greetings, "who are you" and
        #    opinions get their fixed replies. All by code, before any model call.
        if responder.is_catalog(question) and not names_data(question):
            out["kind"], out["text"] = "chat", responder.catalog_answer()
            return finish()
        if responder.is_identity_or_greeting(question):
            out["kind"], out["text"] = "chat", responder.chat_answer(question)
            return finish()

        # 1. Follow-up -> full question
        try:
            question = followup.resolve(question, history or [])
        except followup.RewriteFailed as e:
            out["kind"], out["text"] = "unclear", followup.unclear_reply(original)
            out["checks"].append(f"follow-up rewrite failed: {e}")
            return finish()
        if question != original:
            out["resolved"] = question

        # Thanks and the rest of the quick chat
        if responder.is_quick_chat(question):
            out["kind"], out["text"] = "chat", responder.chat_answer(question)
            return finish()

        # 2. Guards
        res = names.resolve(question)
        if res.unknown:
            out["kind"], out["text"] = "unknown_name", names.unknown_reply(res)
            return finish()
        guard = year_guard(question)
        if guard:
            out["kind"], out["text"] = "no_data", guard
            return finish()

        # 3. Write SQL
        hints = names.hints_text(res)
        sql = nl_to_sql.generate_sql(question, hints)
        first_try = 0
        if sql == "NO_SQL" and cause_data_question(question, res):
            out["checks"].append("NO_SQL for a cause question about data: asked once more for the numbers")
            sql = nl_to_sql.repair_sql(question, hints, sql, CAUSE_REPAIR)
            out["repaired"], first_try = True, 1           # that was this question's one repair
        out["sql"] = sql
        if sql == "NO_SQL":
            out["kind"] = "chat"
            out["text"] = responder.chat_answer(question) if phrase else ""
            return finish()

        # 4. Check, fix, run, repair
        df, shown = None, ""
        for attempt in range(first_try, config.SQL_REPAIR_ATTEMPTS + 1):
            last = attempt >= config.SQL_REPAIR_ATTEMPTS
            out["sql"], fixed = checks.apply_instant_fixes(question, out["sql"], res)
            out["fixed_in_code"] += [f for f in fixed if f not in out["fixed_in_code"]]
            problem = checks.hard_problem(question, res, out["sql"])
            if not problem and not last:
                problem = checks.soft_problem(question, out["sql"], res)
            shown = problem or ""
            if not problem:
                try:
                    df = executor.run_sql(out["sql"])
                    break
                except Exception as e:
                    shown = str(e).splitlines()[0][:300]
                    problem = shown
            out["checks"].append(shown)
            if attempt < config.SQL_REPAIR_ATTEMPTS:
                out["sql"] = nl_to_sql.repair_sql(question, hints, out["sql"], problem)
                out["repaired"] = True
                if out["sql"] == "NO_SQL":
                    break
        if df is None:
            out["text"] = ("I couldn't turn that into a working query. Try naming the country or "
                           f"group, the measure and the year. (Last problem: {shown})")
            return finish()
        out["df"] = df

        # 5. Empty guard
        used = checks.metric_columns(out["sql"])
        if _blank(df):
            out["kind"] = "no_data"
            cover = " ".join(catalog.coverage_sentence(c) for c in used[:3])
            out["text"] = ("I found no matching data for that. " + cover).strip()
            return finish()
        out["notes"] = notes.all_notes(question, out["sql"], df, res)
        if df.attrs.get("truncated"):
            out["notes"].append(f"Showing the first {executor.MAX_ROWS:,} rows only.")
        if not phrase:
            out["kind"] = visualizer.decide_output(question, df)
            return finish()

        # 6. Text or chart, 7. sentence
        out["kind"] = visualizer.decide_output(question, df)
        by_code = trends.sentence(question, df)        # over the years (E-154) or one-year list (E-166)
        if by_code:
            reply = {"text": by_code, "grounded": True}
            out["checks"].append("sentence written by code from the whole result")
        else:
            reply = responder.answer(question, df, sql=out["sql"])
        out["grounded"] = reply["grounded"]
        text = reply["text"]
        if out["kind"] == "chart":
            out["chart"] = visualizer.build_chart(question, df, save_files=save_chart_files)
            text += out["chart"]["note"]
        out["sentence"] = text.strip()                 # the website shows the notes apart (Step 4)
        out["text"] = " ".join([text.strip()] + out["notes"]).strip()
        return finish()

    except llm.AllProvidersBusy as e:
        out["kind"] = "busy"
        if config.EMOLE_MODE == "public":
            out["text"] = BUSY_TEXT
        elif any(link.provider == "ollama" for link in llm.chain()):
            out["text"] = f"{e} Is Ollama running? Start the Ollama app and ask again."
        else:
            out["text"] = f"{e} Try again in a minute, or check the keys with /providers."
        out["checks"].append(str(e))
        return finish()
    except catalog.DatabaseOutOfDate as e:
        out["text"] = str(e)
        return finish()
