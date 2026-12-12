"""The evaluation (Step 3): the test set itself, the scoring rules, and a perfect stand-in
model that must score 100%, so a low score can only come from the model, never from the
harness (decisions E-96 and E-97)."""
import json
from collections import Counter

import pandas as pd
import pytest

from emole.evaluation import evaluate as ev
from emole.evaluation.security import _patched
from emole.pipeline import executor, prompts

TESTS = ev.load_tests()
KINDS = {"text", "chart", "no_data", "unknown_name", "chat"}


# ---------------------------------------------------------------------------
# the test set
# ---------------------------------------------------------------------------
def test_the_set_has_the_promised_shape():
    assert 60 <= len(TESTS) <= 80
    assert len({t["id"] for t in TESTS}) == len(TESTS)
    per_category = Counter(t["category"] for t in TESTS)
    assert len(per_category) == 17 and min(per_category.values()) >= 4, per_category
    for t in TESTS:
        expected = t["expected_type"] if isinstance(t["expected_type"], list) else [t["expected_type"]]
        assert set(expected) <= KINDS, t["id"]
        assert ("history" in t) == ("resolved" in t), t["id"]


def test_no_test_repeats_a_worked_example():
    """A question the model was shown with its answer would measure memory, not skill."""
    shown = {q.lower().rstrip("?.") for q, _, _ in prompts.FEW_SHOTS}
    assert not [t["id"] for t in TESTS if t["question"].lower().rstrip("?.") in shown]


@pytest.mark.parametrize("t", [t for t in TESTS if t["sql"]], ids=lambda t: t["id"])
def test_every_gold_query_runs_and_is_not_empty(real_db, t):
    df = executor.run_sql(t["sql"])
    assert not ev.is_vacuous(df), f"{t['id']} would be INVALID"


# ---------------------------------------------------------------------------
# the scoring rules
# ---------------------------------------------------------------------------
GOLD = pd.DataFrame({"country": ["Ghana", "Kenya"], "life_expectancy_years": [65.4979, 63.6459]})


def test_extra_columns_and_row_order_are_fine():
    gen = pd.DataFrame({"country": ["Kenya", "Ghana"], "year": [2023, 2023],
                        "life_expectancy_years": [63.6459, 65.4979]})
    assert ev.results_match(gen, GOLD)
    assert not ev.results_match(gen, GOLD, ordered=True)          # a ranking must keep its order


def test_rounding_is_tolerated_but_wrong_values_are_not():
    assert ev.results_match(pd.DataFrame({"v": [60.3]}), pd.DataFrame({"v": [60.33]}))
    assert ev.results_match(pd.DataFrame({"v": [0.09]}), pd.DataFrame({"v": [0.093]}))
    assert not ev.results_match(pd.DataFrame({"v": [0.07]}), pd.DataFrame({"v": [0.093]}))
    assert not ev.results_match(pd.DataFrame({"v": [223_150_896]}), pd.DataFrame({"v": [227_882_945]}))
    assert ev.results_match(pd.DataFrame({"v": [227_882_945]}), pd.DataFrame({"v": [227_882_945.0]}))


def test_missing_rows_or_columns_fail():
    assert not ev.results_match(GOLD.head(1), GOLD)
    assert not ev.results_match(GOLD[["country"]], GOLD)
    assert not ev.results_match(None, GOLD)


def test_empty_all_null_or_all_zero_gold_is_invalid():
    assert ev.is_vacuous(pd.DataFrame({"v": []}))
    assert ev.is_vacuous(pd.DataFrame({"v": [None, None]}))
    assert ev.is_vacuous(pd.DataFrame({"v": [0, 0.0]}))
    assert not ev.is_vacuous(pd.DataFrame({"country": ["Ghana"], "v": [0]}))


def test_trap_text_checks_ignore_the_code_notes():
    t = {"id": "CA", "category": "causation trap", "question": "q", "sql": None, "expected_type": ["text"],
         "includes": ["cannot show"], "sentence_excludes": ["caused"]}
    note = ("These figures show how the measures moved side by side; they cannot show that one caused "
            "the other.")
    out = {"kind": "text", "text": "Both rose from 2000 to 2023. " + note, "notes": [note]}
    assert ev.score(t, out)["ok"]
    out = {"kind": "text", "text": "Internet growth caused it. " + note, "notes": [note]}
    row = ev.score(t, out)
    assert not row["ok"] and "says 'caused'" in row["why"]


def test_summary_counts_invalid_tests_apart():
    rows = [{"id": "A", "category": "bloc", "question": "q", "invalid": "empty"},
            {"id": "B", "category": "bloc", "question": "q", "ok": True, "sql_correct": True,
             "type_correct": True, "text_correct": None, "repaired": False, "fixed_in_code": [],
             "seconds": 2.0, "prompt_tokens": 5000, "reply_tokens": 40, "provider": "x:y", "why": [],
             "sql": "S"}]
    s = ev.summarise(rows, 2)
    assert s["n_scored"] == 1 and s["n_invalid"] == 1 and s["overall_accuracy"] == 1.0
    assert s["group_accuracy"] == 1.0 and s["complete"]


# ---------------------------------------------------------------------------
# a perfect model must score 100%
# ---------------------------------------------------------------------------
def oracle_model():
    sql = {(t.get("resolved") or t["question"]): (t["sql"] or "NO_SQL") for t in TESTS}
    rewrites = {t["question"]: t["resolved"] for t in TESTS if t.get("resolved")}

    def send(link, messages, temperature, max_tokens, stop):
        last, usage = messages[-1]["content"], {"prompt_tokens": 100, "reply_tokens": 5}
        if last.startswith("EARLIER QUESTIONS"):
            msg = last.split("LATEST MESSAGE:\n")[-1]
            return rewrites.get(msg, msg), usage
        if last.startswith("QUESTION: "):
            return sql.get(last.split("\n")[0][len("QUESTION: "):], "NO_SQL"), usage
        if last.startswith("That SQL has a problem"):
            return "NO_SQL", usage
        return "Here are the figures from the data.", usage
    return send


def test_a_perfect_model_scores_100_percent(real_db):
    rows = []
    with _patched("standin", oracle_model(), ["standin:oracle"]):
        for t in TESTS:
            out, gold, invalid = ev.run_one(t)
            assert invalid is None, t["id"]
            rows.append(ev.score(t, out, gold))
    failed = {r["id"]: r["why"] for r in rows if not r["ok"]}
    assert not failed, json.dumps(failed, indent=1)
    s = ev.summarise(rows, len(TESTS))
    assert s["overall_accuracy"] == s["sql_accuracy"] == s["type_accuracy"] == 1.0
