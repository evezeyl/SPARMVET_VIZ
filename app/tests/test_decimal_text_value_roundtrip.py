"""A filter value typed as TEXT on a Decimal column keeps every digit from the typing to the run again (Eve, 2026-12-20, N6 = a).

The way of one value, with a 25-digit text no float holds: typed in HOME's form (`dialog_value`) -> the audit step (`make_audit_step`, with its dtype) -> the saved session (JSON)
and its restore -> the translation into `modif_filter` (`translate_t3_node`) -> the audit copy of the export (`add_step`, written as YAML and read back, the way the recipe of an
export travels) -> the engine's action run again. At each stage the same rows stay. Every operator, the lists, `na` keep and remove, a negative value, zero, "0.10" against 0.1.

Mutation index (each seen failing): M4 `translate_t3_node` reads a text value through a float.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_decimal_text_value_roundtrip.py -q
"""
import json
from decimal import Decimal as D

import polars as pl
import pytest
import yaml

from app.modules.session_manager import make_audit_step
from app.modules.t3_audit_engine import column_types, dialog_value
from app.tests.audit_nodes import audited_lf
from transformer.registry import get_action_function
from utils.audit_copy import add_step, start_audit
from utils.strict_yaml import dump_plain
from utils.t3_translator import translate_t3_node

S = pl.Decimal(38, 25)
LONG = "0.1000000000000000000000001"
NEXT = "0.1000000000000000000000002"
COLUMN = [D(LONG), D("0.1"), D(NEXT), D("-0.5"), D(0), None]
LF = pl.LazyFrame({"x": pl.Series(COLUMN, dtype=S)})


def rows(lf):
    return lf.collect()["x"].to_list()


def node_of(op, value, na="remove", **params):
    return make_audit_step("filter_row", {"column": "x", "op": op, "value": value, "dtype": str(S), "na": na, **params}, reason="a reason at least", place="T1:A")


CASES = [
    ("eq", LONG, [D(LONG)]), ("ne", LONG, [D("0.1"), D(NEXT), D("-0.5"), D(0)]), ("gt", LONG, [D(NEXT)]), ("ge", LONG, [D(LONG), D(NEXT)]),
    ("lt", LONG, [D("0.1"), D("-0.5"), D(0)]), ("le", LONG, [D(LONG), D("0.1"), D("-0.5"), D(0)]),
    ("in", [LONG, "-0.5"], [D(LONG), D("-0.5")]), ("not_in", [LONG, "-0.5"], [D("0.1"), D(NEXT), D(0)]),
    ("between", ["-0.5", LONG], [D(LONG), D("0.1"), D("-0.5"), D(0)]),
    ("in", [0.1, LONG, "0.10"], [D(LONG), D("0.1")]),          # a list of a number and texts: "0.10" is 0.1
    ("eq", "0", [D(0)]), ("eq", "0.10", [D("0.1")]), ("eq", 0.1, [D("0.1")]), ("eq", "-0.5", [D("-0.5")]),
]


@pytest.mark.parametrize("op, value, expected", CASES)
def test_the_value_keeps_its_rows_at_every_stage(op, value, expected):
    node = node_of(op, value)
    restored = json.loads(json.dumps(node))                                  # the saved session and its restore
    assert restored == node
    assert rows(audited_lf(LF, [node])) == expected
    assert rows(audited_lf(LF, [restored])) == expected
    step = translate_t3_node(restored)[0]
    audit = start_audit(_recipe())
    add_step(audit, "T1:A", step, "a reason at least")
    written = yaml.safe_load(dump_plain(audit.recipe))                       # the recipe of the export, as text and back
    again = written["data_schemas"]["A"]["tier1"]["steps"][-1]
    assert again["value"] == step["value"] and type(again["value"]) is type(step["value"])
    run = {k: v for k, v in again.items() if k not in ("id", "comment")}
    assert rows(get_action_function(run["action"])(LF, run)) == expected     # run again from the written recipe


def _recipe():
    return {"id": "r", "data_schemas": {"A": {"input_fields": {"x": {"type": "Decimal", "precision": 38, "scale": 25}}, "tier1": {"steps": []}}},
            "analysis_groups": {}}


@pytest.mark.parametrize("op, value", [("eq", LONG), ("gt", LONG), ("in", [LONG]), ("between", [LONG, NEXT])])
def test_na_keep_adds_the_rows_with_no_value_and_na_remove_does_not(op, value):
    keep = rows(audited_lf(LF, [node_of(op, value, na="keep")]))
    remove = rows(audited_lf(LF, [node_of(op, value, na="remove")]))
    assert keep.count(None) == 1 and remove.count(None) == 0
    assert [v for v in keep if v is not None] == remove


def test_the_typed_text_reaches_the_step_with_every_digit_and_the_float_of_it_would_not():
    dtype = column_types(LF)["x"]
    op, value, _ = dialog_value(LF, "x", dtype, False, "eq", operand=LONG)
    assert (op, value) == ("eq", LONG)
    assert rows(audited_lf(LF, [node_of(op, value)])) == [D(LONG)]
    assert rows(audited_lf(LF, [node_of(op, float(LONG))])) == [D("0.1")]   # a YAML or JSON number holds about 16 digits: the text is why this works


def test_an_empty_table_and_a_column_of_missing_values_keep_nothing_and_do_not_fail():
    empty = pl.LazyFrame({"x": pl.Series([], dtype=S)})
    only_none = pl.LazyFrame({"x": pl.Series([None, None], dtype=S)})
    for lf in (empty, only_none):
        assert rows(audited_lf(lf, [node_of("eq", LONG)])) == []


def test_a_word_on_a_decimal_column_is_refused_when_the_step_is_translated_and_run():
    node = node_of("eq", "abc")
    with pytest.raises(Exception) as exc:
        rows(audited_lf(LF, [node]))
    assert "decimal numbers" in str(exc.value)


@pytest.mark.parametrize("dtype", [pl.Float64, pl.Float32, pl.Int64])
def test_a_long_text_stays_refused_by_the_recipe_action_on_float_and_whole_number_columns(dtype):
    """The recipe action is strict. (A step an OLDER session holds as text is read leniently from its dtype, ADR-104 point 7: unchanged here.)"""
    lf = pl.LazyFrame({"x": pl.Series([1, 2], dtype=dtype)})
    step = {"action": "modif_filter", "column": "x", "op": "eq", "value": LONG, "na": "remove"}
    with pytest.raises(Exception) as exc:
        rows(get_action_function("modif_filter")(lf, step))
    assert "is text" in str(exc.value)
