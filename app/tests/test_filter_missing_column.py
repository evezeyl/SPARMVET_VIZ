"""An Exploration filter on a column that the table no longer has is never skipped in silence (D-0050, ADR-104 point 1; D-0178, D-0311).

# @deps
# consumes: app/handlers/filter_and_audit_handlers.py (_drop_filters_on_missing_column, _signal_dialog_table), app/modules/t3_audit_engine.py (stale_filter_rows, stale_filters_notice, _apply_filter_rows), app/tests/home_harness.py, app/tests/test_filters_cleared_on_view_change.py (Run)
# doc: .claude/design/spaces/HOME.md section 6
# @end_deps

The key of an Exploration view holds the recipe, the mode and the choice of table, not the columns or the data. New data (Data Import) or a recipe changed on disk
therefore leaves a filter on a table that may no longer have its column, or has it with another type. Before this change the filter was skipped, all rows stayed and the
badge still counted it. Now: the effect `_drop_filters_on_missing_column` removes the staged and the applied rows that no longer fit, with ONE notice that names them; new data
with the same columns and types changes nothing; a value that no longer exists in the data is NOT an error (an empty table is a valid answer); and `_apply_filter_rows` never skips
(the last net). The words are PROVISIONAL.

MUTATION M1 (the effect does nothing): the removal tests fail. MUTATION M2 (the type is not compared): the type test fails. MUTATION M3 (the last net `continue`s again): the
last-net tests fail.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_missing_column.py -q
"""
import json

import polars as pl
import pytest
from shiny import reactive

from app.modules.t3_audit_engine import _apply_filter_rows, stale_filter_rows, stale_filters_notice
from app.tests.test_filters_cleared_on_view_change import AUDIT, Run, _fresh_cache  # noqa: F401  (the autouse fixture)
from utils.filter_values import FilterValueError
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

# What the tier 1 of table T becomes (the file of the recipe changed on disk, or a table whose columns come from the data): `score` gone, or `score` as text.
T1_NO_SCORE = [{"action": "polars_drop", "columns": ["score"]}]
T1_SCORE_AS_TEXT = [{"action": "polars_cast", "columns": ["score"], "dtype": "String"}]
DATA_SAME_COLUMNS_OTHER_ROWS = "sample_id\tgroup\tscore\ns1\tA\t9\ns2\tA\t8\ns3\tB\t7\ns4\tB\t6\ns5\tB\t5\ns6\tB\t5\n"


OLD_T1 = json.dumps({"action": "modif_filter", "column": "score", "op": "le", "value": 4, "na": "remove"})


class SourceRun(Run):
    """HOME on the T1 table of T (plot p_table), with the real filter effects. `settle()` plays what the page does after a change: the schema signal, then the effect.
    (The Source choice cannot lose a column: the strict import refuses a file that lacks a declared one, so it is the tier 1 of the recipe that changes here.)"""

    def __init__(self, tmp_path, monkeypatch):
        super().__init__(tmp_path, monkeypatch, view="T1", subtab="subtab_p_table")
        self.fx = self.home.filter_effects
        self.settle()

    def settle(self):
        with reactive.isolate():
            self.fx["_signal_dialog_table"]()
            self.fx["_drop_filters_on_missing_column"]()

    def row(self, column="score", op="ge", value=3, dtype="Int64"):
        with reactive.isolate():
            key = self.home.readers["current_view_key"]()
        return {"column": column, "op": op, "value": value, "dtype": dtype, "na": "remove", "view": key}

    def put(self, pending=(), applied=()):
        with reactive.isolate():
            self.home.filters_pending.set(list(pending))
            self.home.filters_applied.set(list(applied))

    def change_data(self, text):
        self.home.world.write_data(text)
        clear_data_analysis_recipe_cache()
        self.settle()

    def change_recipe(self, steps):
        path = self.home.world.data_analysis_recipes_dir / "tiny.yaml"
        text = path.read_text()
        assert OLD_T1 in text
        path.write_text(text.replace(OLD_T1, ", ".join(json.dumps(step) for step in steps)))
        clear_data_analysis_recipe_cache()
        self.home.cfg = load_data_analysis_recipe(path).config
        self.settle()

    def says(self):
        return [m for _, m in self.home.notes if "cannot be applied any more" in m]


@pytest.fixture
def run(tmp_path, monkeypatch):
    return SourceRun(tmp_path, monkeypatch)


def test_the_table_loses_the_column_the_filter_is_removed_with_one_notice_that_names_it(run):
    r = run.row()
    run.put(pending=[r], applied=[r])
    run.change_recipe(T1_NO_SCORE)
    assert run.rows() == (0, 0)
    [text] = run.says()
    assert "score" in text and "no longer has the column score" in text and "Audited steps are kept" in text


def test_the_column_changes_type_the_filter_is_removed_and_the_notice_says_the_types(run):
    r = run.row()
    run.put(applied=[r])
    run.change_recipe(T1_SCORE_AS_TEXT)
    assert run.rows() == (0, 0)
    [text] = run.says()
    assert "another type" in text and "String" in text and "Int64" in text


def test_a_staged_row_that_was_not_applied_yet_gets_the_same_care(run):
    run.put(pending=[run.row()])
    run.change_recipe(T1_NO_SCORE)
    assert run.rows() == (0, 0) and len(run.says()) == 1


def test_new_data_with_the_same_columns_and_types_keeps_the_filter_and_says_nothing(run):
    r = run.row()
    run.put(pending=[r], applied=[r])
    run.change_data(DATA_SAME_COLUMNS_OTHER_ROWS)
    assert run.rows() == (1, 1) and run.says() == []


def test_only_the_stale_filter_goes_the_one_that_still_fits_stays(run):
    run.put(applied=[run.row(), run.row(column="group", op="eq", value="A", dtype="String")])
    run.change_recipe(T1_NO_SCORE)
    with reactive.isolate():
        left = run.home.filters_applied.get()
    assert [f["column"] for f in left] == ["group"]
    [text] = run.says()
    assert "score" in text and "group" not in text


def test_a_value_that_no_longer_exists_is_not_an_error_an_empty_table_is_an_answer(run):
    run.put(applied=[run.row(column="score", op="gt", value=1000)])
    run.change_data(DATA_SAME_COLUMNS_OTHER_ROWS)
    assert run.rows() == (0, 1) and run.says() == []


def test_a_row_built_on_another_view_is_left_to_the_clearing_effect(run):
    other = run.row()
    other["view"] = run.row()["view"][:4] + ("T1:M",)      # the key of another table
    run.put(applied=[other])
    run.change_recipe(T1_NO_SCORE)
    assert run.rows() == (0, 1) and run.says() == []


def test_nothing_staged_nothing_said(run):
    run.change_recipe(T1_NO_SCORE)
    assert run.says() == []


def test_the_pure_rule(run):
    types = {"a": pl.Int64, "b": pl.String}
    rows = [{"column": "a", "op": "eq", "value": 1, "dtype": "Int64"}, {"column": "b", "op": "eq", "value": 1, "dtype": "Int64"},
            {"column": "c", "op": "eq", "value": "x", "dtype": "String"}, {"column": "a", "op": "eq", "value": 1}, {"column": None}]
    assert [r["column"] for r, _ in stale_filter_rows(rows, types)] == ["b", "c"]
    assert stale_filter_rows(rows, {}) == [], "a table that could not be read judges nothing"
    assert stale_filters_notice([]) is None


# ---- a type that is spelled another way but still fits keeps the filter (judged by the shared typing, filter_condition)

def _stale(row, types):
    return [r["column"] for r, _ in stale_filter_rows([row], types)]


def test_an_enum_that_gains_a_category_keeps_the_filter():
    row = {"column": "g", "op": "eq", "value": "a", "dtype": str(pl.Enum(["a", "b"]))}
    assert _stale(row, {"g": pl.Enum(["a", "b", "c"])}) == []


def test_an_enum_that_loses_the_filtered_category_is_judged_by_the_shared_rule():
    # filter_condition accepts a value of Enum type that is not a category and gives no rows (an empty table is an answer); evidence in the report.
    row = {"column": "g", "op": "eq", "value": "c", "dtype": str(pl.Enum(["a", "b", "c"]))}
    types = {"g": pl.Enum(["a", "b"])}
    assert _stale(row, types) == []
    lf = pl.DataFrame({"g": ["a", "b"]}, schema={"g": pl.Enum(["a", "b"])}).lazy()
    assert _apply_filter_rows(lf, [row]).collect().height == 0


def test_a_datetime_unit_change_keeps_the_filter():
    import datetime as dt
    row = {"column": "t", "op": "ge", "value": dt.datetime(2020, 1, 1), "dtype": str(pl.Datetime("us"))}
    assert _stale(row, {"t": pl.Datetime("ns")}) == []


def test_a_column_that_is_gone_is_stale_and_a_type_the_value_cannot_follow_is_stale():
    assert _stale({"column": "g", "op": "eq", "value": 1, "dtype": "Int64"}, {"h": pl.Int64}) == ["g"]
    assert _stale({"column": "g", "op": "eq", "value": 1, "dtype": "Int64"}, {"g": pl.String}) == ["g"]
    assert _stale({"column": "g", "op": "eq", "value": "x", "dtype": "String"}, {"g": pl.Int64}) == ["g"]


def test_a_number_column_that_becomes_a_decimal_one_keeps_the_filter():
    assert _stale({"column": "g", "op": "ge", "value": 1, "dtype": "Int64"}, {"g": pl.Float64}) == []


def test_a_fault_that_is_not_a_type_clash_is_not_turned_into_a_stale_row(monkeypatch):
    import app.modules.t3_audit_engine as engine

    def boom(*a, **k):
        raise RuntimeError("machine fault")
    monkeypatch.setattr(engine, "filter_condition", boom)
    with pytest.raises(RuntimeError):
        stale_filter_rows([{"column": "a", "op": "eq", "value": 1}], {"a": pl.Int64})


# ---- the last net: _apply_filter_rows never skips

def test_apply_filter_rows_never_skips_a_column_the_table_does_not_have():
    lf = pl.DataFrame({"a": [1, 2, 3]}).lazy()
    rows = [{"column": "gone", "op": "eq", "value": "x"}, {"column": "a", "op": "ge", "value": "2"}]
    with pytest.raises(FilterValueError) as err:
        _apply_filter_rows(lf, rows)
    assert "gone" in str(err.value) and "Suggestion" in str(err.value)


def test_the_data_preview_shows_the_error_in_the_place_of_the_table(tmp_path, monkeypatch):
    """The preview handler: a filter that cannot run (the effect has not run) is told in the table's place, never skipped. MUTATION M3 makes this fail."""
    run = SourceRun(tmp_path, monkeypatch)
    run.put(applied=[run.row()])
    path = run.home.world.data_analysis_recipes_dir / "tiny.yaml"      # the recipe changed and the effect has NOT run yet
    path.write_text(path.read_text().replace(OLD_T1, json.dumps(T1_NO_SCORE[0])))
    clear_data_analysis_recipe_cache()
    run.home.cfg = load_data_analysis_recipe(path).config
    with reactive.isolate():
        grid = run.home.outputs["home_data_preview"]()
    text = str(getattr(grid, "data", grid))
    assert "Error" in text and "score" in text
