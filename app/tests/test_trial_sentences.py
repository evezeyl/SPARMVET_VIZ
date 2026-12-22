"""The trial panel's information sentences (D-0820, D-0821, D-0845). Words PROVISIONAL: the tests check when a sentence shows, not the wording.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_trial_sentences.py -q
Each sentence informs and blocks nothing; a sentence that does not apply is not shown (D-0149).
"""
from types import SimpleNamespace

from app.modules.audit_readers import AFTER_KEEP_SENTENCE, OVER_ROWS_SENTENCE, computes_over_rows, readers_notice
from app.modules.audit_try import NO_ROW_REMOVED, panel_model
from app.tests.from_s5_recipes import raw
from utils.recipe_graph import build_graph

ZSCORE = {"action": "polars_with_columns", "named_exprs": {"z": "(pl.col('identity') - pl.col('identity').mean()) / pl.col('identity').std()"}}
CLEAN = {"action": "polars_with_columns", "named_exprs": {"c": "pl.col('gene').str.to_lowercase()"}}
HEAD = {"action": "polars_head", "n": 10}
SAMPLE = {"action": "polars_sample", "n": 10, "seed": 1}
UNIQUE = {"action": "polars_unique", "subset": ["sample_id"], "keep": "first", "maintain_order": True}
SORT = {"action": "polars_sort", "by": ["sample_id"]}


def lines_with(steps_t2b, kind_is_filter=True, place="T2:t2b"):
    r = raw()
    r["data_schemas"]["T"]["tier2"]["t2b"]["steps"] = steps_t2b
    return readers_notice(build_graph(r), [place], lambda n: n, kind_is_filter)


def has(lines, sentence):
    return any(sentence in line for line in lines)


def test_a_value_computed_over_rows_before_the_place_is_told():
    assert has(lines_with([ZSCORE]), OVER_ROWS_SENTENCE)


def test_a_place_below_inherits_the_sentence():
    assert has(lines_with([ZSCORE], place="T3:t3b"), OVER_ROWS_SENTENCE)


def test_no_sentence_without_such_a_step_or_for_a_plain_column():
    assert not has(lines_with([]), OVER_ROWS_SENTENCE)
    assert not has(lines_with([CLEAN, SORT]), OVER_ROWS_SENTENCE)


def test_a_value_computed_after_the_place_shows_no_sentence():
    # the step is at t2b; the place t2a does not run it
    assert not has(lines_with([ZSCORE], place="T2:t2a"), OVER_ROWS_SENTENCE)


def wc(expr):
    return {"action": "polars_with_columns", "named_exprs": {"v": expr}}


def test_widened_formula_cases_are_told():
    for expr in ("pl.col('x').rolling_mean(3)", "pl.col('x').ewm_mean(com=2)", "pl.col('x').skew()", "pl.col('x').mode()", "pl.col('x').diff()",
                 "pl.col('x').is_duplicated()", "pl.col('x').quantile(0.5)", "pl.col('x').first()", "pl.col('x').last().over('g')", "pl.col('x').rolling_sum(2)",
                 "pl.col('x').fill_null(strategy='mean')", "pl.col('x').fill_null(strategy=\"forward\")", "pl.col('x').fill_null(pl.col('x').median())"):
        assert computes_over_rows(wc(expr)), expr


def test_the_fill_null_action_with_a_strategy_is_told_but_a_literal_is_not():
    assert computes_over_rows({"action": "polars_fill_null", "strategy": "mean"})
    assert not computes_over_rows({"action": "polars_fill_null", "value": 0})
    assert not computes_over_rows(wc("pl.col('x').fill_null(0)"))


def test_per_row_list_math_is_not_told():
    for expr in ("pl.col('l').list.sum()", "pl.col('l').list.mean()", "pl.col('l').list.max()", "pl.col('l').arr.sum()"):
        assert not computes_over_rows(wc(expr)), expr
    assert not has(lines_with([wc("pl.col('l').list.sum()")]), OVER_ROWS_SENTENCE)


def test_top_k_and_bottom_k_are_told_as_keeping_some_rows():
    for a in ("polars_top_k", "polars_bottom_k"):
        assert has(lines_with([{"action": a, "k": 3, "by": "identity"}]), AFTER_KEEP_SENTENCE), a


def test_the_actions_that_compute_over_rows_are_read_by_name():
    for a in ("polars_rank", "polars_cum_sum", "polars_cum_count"):
        assert computes_over_rows({"action": a})
    assert not computes_over_rows({"action": "polars_sort"})
    assert not computes_over_rows({"action": "polars_with_columns", "named_exprs": "not a mapping"})


def test_a_removal_after_head_sample_or_unique_is_told():
    for step in (HEAD, SAMPLE, UNIQUE):
        assert has(lines_with([step]), AFTER_KEEP_SENTENCE), step


def test_no_keep_sentence_after_a_sort_or_a_row_index():
    assert not has(lines_with([SORT]), AFTER_KEEP_SENTENCE)
    assert not has(lines_with([{"action": "polars_with_row_index", "name": "i"}]), AFTER_KEEP_SENTENCE)


def test_both_sentences_together_and_neither_for_a_column_drop():
    both = lines_with([ZSCORE, HEAD])
    assert has(both, OVER_ROWS_SENTENCE) and has(both, AFTER_KEEP_SENTENCE)
    dropped = lines_with([ZSCORE, HEAD], kind_is_filter=False)
    assert not has(dropped, OVER_ROWS_SENTENCE) and not has(dropped, AFTER_KEEP_SENTENCE)


def result(removed, kind_places=("T1:A",)):
    effects = [SimpleNamespace(place=p, rows_removed=removed, rows_before=10, columns_removed=0, columns_before=3, state="trial") for p in kind_places]
    return SimpleNamespace(error=None, effects=effects, reaches=[])


def test_a_step_that_removes_no_row_gets_the_line_at_that_place():
    m = panel_model(result(0), [], lambda n: n, "filter")
    assert any(NO_ROW_REMOVED in w and "T1:A" in w for w in m.warnings)


def test_a_step_that_removes_rows_gets_no_such_line():
    assert not any(NO_ROW_REMOVED in w for w in panel_model(result(2), [], lambda n: n, "filter").warnings)


def test_only_the_places_that_remove_nothing_get_the_line():
    r = result(0, ("T1:A", "T1:B"))
    r.effects[1].rows_removed = 4
    w = [x for x in panel_model(r, [], lambda n: n, "filter").warnings if NO_ROW_REMOVED in x]
    assert len(w) == 1 and "T1:A" in w[0]


def test_a_column_drop_gets_no_row_line():
    r = result(0)
    assert not any(NO_ROW_REMOVED in w for w in panel_model(r, [], lambda n: n, "drop").warnings)


def test_a_step_that_cannot_run_gets_no_row_line():
    r = SimpleNamespace(error="boom", effects=[], reaches=[])
    assert panel_model(r, [], lambda n: n, "filter").warnings == ()
