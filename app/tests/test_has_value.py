"""The condition "has a value" (D-1854): a filter and an audit step with no value field. It removes the empty (null) cells and, in a
column of decimal numbers, NaN; an empty text or a text of spaces is a value and stays. The audit recipe says it as the exact Polars
actions (`polars_drop_nulls`, `polars_drop_nans`), and gives the same table as the step.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_has_value.py -q
"""
import datetime
from decimal import Decimal

import polars as pl
import pytest

from transformer.data_wrangler import DataWrangler
from utils.audit_copy import AuditCopyError, add_step, start_audit
from utils.filter_values import FilterValueError, check_filter, filter_condition
from utils.missing_values import EMPTY_TEXT_STAYS, dialog_lines
from utils.recipe_tiers import audit_subset_problem
from utils.t3_translator import UntranslatableNode, translate_t3_node

from app.handlers.audit_stack import _condition_summary
from app.modules.renamed_keys import audit_step_defect
from app.modules.t3_audit_engine import (_apply_filter_rows, audit_params_from_row, describe_filter, dialog_value, ops_for_column,
                                         stale_filter_rows, staged_filter_row, value_box_kind)

NAN = float("nan")

# name: (dtype, values, the values that stay)
COLUMNS = {
    "text": (pl.String, ["a", None, "", "  ", "NA"], ["a", "", "  ", "NA"]),
    "category": (pl.Categorical, ["a", None, ""], ["a", ""]),
    "enum": (pl.Enum(["lo", "hi"]), ["lo", None, "hi"], ["lo", "hi"]),
    "whole": (pl.Int64, [1, None, 0], [1, 0]),
    "decimal_numbers": (pl.Float64, [1.5, None, NAN, 0.0, float("inf")], [1.5, 0.0, float("inf")]),
    "float32": (pl.Float32, [NAN, 2.0, None], [2.0]),
    "exact_decimal": (pl.Decimal(10, 2), [Decimal("1.50"), None], [Decimal("1.50")]),
    "true_false": (pl.Boolean, [True, None, False], [True, False]),
    "date": (pl.Date, [datetime.date(2020, 1, 1), None], [datetime.date(2020, 1, 1)]),
    "date_time": (pl.Datetime("us"), [datetime.datetime(2020, 1, 1, 5), None], [datetime.datetime(2020, 1, 1, 5)]),
    "time": (pl.Time, [datetime.time(10, 30), None], [datetime.time(10, 30)]),
    "duration": (pl.Duration("us"), [datetime.timedelta(days=1), None], [datetime.timedelta(days=1)]),
    "nothing_empty": (pl.Int64, [1, 2], [1, 2]),
    "only_empty": (pl.Float64, [None, NAN], []),
}


def _table(name):
    dtype, values, kept = COLUMNS[name]
    return pl.DataFrame({"v": pl.Series(values, dtype=dtype, strict=False), "n": range(len(values))}), pl.Series(kept, dtype=dtype, strict=False)


def _node(table):
    row = staged_filter_row("v", "has_value", None, str(table.schema["v"]), None)
    return {"id": "n1", "node_type": "filter_row", "params": audit_params_from_row(row), "reason": "why"}


@pytest.mark.parametrize("name", sorted(COLUMNS))
def test_the_step_the_exploration_filter_and_the_audit_recipe_give_one_table(name):
    table, kept = _table(name)
    row = staged_filter_row("v", "has_value", None, str(table.schema["v"]), None)

    explored = _apply_filter_rows(table.lazy(), [row]).collect()
    written = translate_t3_node(_node(table))
    audited = DataWrangler().run(table.lazy(), written).collect()

    assert explored["v"].equals(kept), explored["v"].to_list()
    assert audited.equals(explored), "the audit recipe and the filter differ"
    assert [s["action"] for s in written] == (["polars_drop_nulls", "polars_drop_nans"] if name in ("decimal_numbers", "float32", "only_empty")
                                              else ["polars_drop_nulls"])
    assert all(s["subset"] == ["v"] for s in written)


def test_the_tick_of_another_operator_does_not_keep_the_empty_cells():
    row = staged_filter_row("v", "has_value", None, "Int64", True)      # the box of "not equal" left ticked in the page
    assert row["na"] == "remove"


def test_a_step_that_would_keep_the_empty_cells_or_does_not_say_the_type_is_not_translated():
    params = {"column": "v", "op": "has_value", "value": None, "dtype": "Int64", "na": "keep"}
    with pytest.raises(UntranslatableNode, match="cannot keep"):
        translate_t3_node({"node_type": "filter_row", "params": params})
    with pytest.raises(UntranslatableNode, match="type of the column"):
        translate_t3_node({"node_type": "filter_row", "params": {"column": "v", "op": "has_value", "value": None, "na": "remove"}})


def test_a_step_without_a_value_is_complete_only_for_has_a_value():
    step = {"node_type": "filter_row", "params": {"column": "v", "op": "has_value", "value": None}}
    assert audit_step_defect(step) is None
    assert "the value" in audit_step_defect({"node_type": "filter_row", "params": {"column": "v", "op": "eq", "value": None}})


def test_the_filter_is_offered_on_every_type_that_has_a_filter_and_has_no_value_box():
    for dtype in (pl.String, pl.Categorical, pl.Int64, pl.Float64, pl.Boolean, pl.Date, pl.Datetime, pl.Time, pl.Duration):
        for discrete in (False, True):
            assert ops_for_column(dtype, discrete)[-1] == "has_value", dtype
            assert ops_for_column(dtype, discrete)[0] != "has_value", "the operator the form starts on is as before"
    assert ops_for_column(pl.List(pl.Int64), False) == []
    assert value_box_kind(pl.Int64, False, "has_value") == "none"
    assert dialog_value(None, "v", pl.Int64, False, "has_value") == ("has_value", None, "both")


def test_a_row_is_not_stale_and_needs_no_value_to_be_checked():
    check_filter("has_value", None, pl.Int64)
    row = staged_filter_row("v", "has_value", None, "Int64", None)
    assert stale_filter_rows([row], {"v": pl.Int64}) == []
    with pytest.raises(FilterValueError):
        filter_condition("v", "has_value", None, pl.List(pl.Int64))


def test_the_words():
    assert describe_filter("v", "has_value", None, "remove") == "v has a value (rows with no v records are removed)"
    assert _condition_summary({"node_type": "filter_row", "params": {"column": "v", "op": "has_value", "value": None}}) == "v has a value"


def test_the_form_says_that_an_empty_text_stays_only_for_a_text_column():
    frame = pl.DataFrame({"t": ["a", None, ""], "f": [1.0, None, NAN]})
    text = dialog_lines(frame, "t", "has_value", "remove").lines
    assert EMPTY_TEXT_STAYS in text and "1 row has no value in t: it is removed" in text
    numbers = dialog_lines(frame, "f", "has_value", "remove").lines
    assert EMPTY_TEXT_STAYS not in numbers
    assert any("failed calculation: it is removed too" in line for line in numbers), numbers
    assert EMPTY_TEXT_STAYS not in dialog_lines(frame, "t", "eq", "remove").lines


def test_an_audit_step_that_drops_empty_rows_names_exactly_one_column():
    assert audit_subset_problem({"action": "polars_drop_nulls", "subset": ["v"]}) is None
    assert audit_subset_problem({"action": "modif_filter"}) is None
    for bad in ({"action": "polars_drop_nulls"}, {"action": "polars_drop_nans", "subset": []}, {"action": "polars_drop_nulls", "subset": ["a", "b"]},
                {"action": "polars_drop_nulls", "subset": "v"}):
        assert audit_subset_problem(bad), bad
    recipe = {"data_schemas": {"T": {"ui_label": "T", "input_fields": {"v": {"type": "Int64"}}, "tier1": {"steps": []}}}}
    audit = start_audit(recipe, "1a2b3c4d")
    with pytest.raises(AuditCopyError, match="names one column"):
        add_step(audit, "T1:T", {"action": "polars_drop_nulls"}, "why")
    add_step(audit, "T1:T", {"action": "polars_drop_nulls", "subset": ["v"]}, "why")
