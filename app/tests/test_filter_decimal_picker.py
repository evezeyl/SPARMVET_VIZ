"""The list of values of a Decimal column (and of Int64 and Float64) shows and keeps the exact values; the typed text of a Decimal box reaches the row.

Before (shown by a run): `value_choices` turned a Decimal column into floats, so a column [99999999999999999999999999999999999999, 1] was
listed as {'1.0', '1e+38'} and picking both values kept only the row 1, with no message. Now each entry of a Decimal column is the exact
value as text (label and value), in the order of the numbers. Int64 beyond 2**53 and Float64 are held: every value picked alone selects
exactly its rows (compared with plain Polars).

Headless. Browser: `test_shiny_filter_decimal.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_decimal_picker.py -q
"""
from decimal import Decimal as D
from types import SimpleNamespace
from unittest import mock

import polars as pl
import pytest
from shiny import reactive

import app.handlers.filter_and_audit_handlers as h
from app.modules.t3_audit_engine import column_types, dialog_value, pick_values, value_choices
from app.tests.home_harness import box_sent
from utils.filter_values import FilterValueError, filter_condition

TOP = D("9" * 38)
S0 = pl.Decimal(38, 0)
S18 = pl.Decimal(20, 18)


def _lf(values, dtype):
    return pl.DataFrame({"x": pl.Series(values, dtype=dtype)}).lazy()


def _kept(lf, op, value):
    dtype = column_types(lf)["x"]
    return lf.filter(filter_condition("x", op, value, dtype)).collect()["x"].to_list()


# ---- 1: a Decimal column is listed by exact text -----------------------------------------------------------------------------------

def test_a_decimal_list_holds_the_exact_text_as_label_and_value():
    choices = value_choices(_lf([TOP, D("1")], S0), "x")
    assert choices == {"1": "1", "9" * 38: "9" * 38}


def test_picking_every_value_of_a_decimal_column_keeps_every_row():
    lf = _lf([TOP, D("1"), D("1")], S0)
    choices = value_choices(lf, "x")
    picked = pick_values(choices, list(choices))
    assert sorted(_kept(lf, "in", picked)) == [D("1"), D("1"), TOP]
    assert _kept(lf, "not_in", picked) == []


def test_each_value_picked_alone_selects_exactly_its_rows_on_a_fine_scale():
    values = [D("0.100000000000000001"), D("0.100000000000000000"), D("5.5"), D("0.100000000000000001")]
    lf = _lf(values, S18)
    choices = value_choices(lf, "x")
    assert len(choices) == 3
    for label in choices:
        want = [v for v in values if v == D(label)]
        assert _kept(lf, "in", pick_values(choices, [label])) == want
        assert len(_kept(lf, "not_in", pick_values(choices, [label]))) == len(values) - len(want)


def test_the_order_is_that_of_the_numbers_not_of_the_texts():
    lf = _lf([D("10"), D("9"), D("-2"), D("100")], pl.Decimal(10, 0))
    assert list(value_choices(lf, "x")) == ["-2", "9", "10", "100"]


def test_missing_values_are_not_listed_and_an_empty_or_all_missing_column_gives_nothing():
    assert list(value_choices(_lf([None, D("1.5"), None], pl.Decimal(10, 2)), "x")) == ["1.50"]
    assert value_choices(_lf([None, None], S0), "x") == {}
    assert value_choices(_lf([], S0), "x") == {}


def test_the_dialog_value_of_a_list_on_a_decimal_column_keeps_both_rows():
    lf = _lf([TOP, D("1")], S0)
    dtype = column_types(lf)["x"]
    op, value, _ends = dialog_value(lf, "x", dtype, False, "in", picked=list(value_choices(lf, "x")))
    assert sorted(_kept(lf, op, value)) == [D("1"), TOP]


def test_a_discrete_axis_on_a_decimal_column_uses_the_same_exact_list():
    lf = _lf([TOP, D("1")], S0)
    dtype = column_types(lf)["x"]
    op, value, _ends = dialog_value(lf, "x", dtype, True, "eq", picked=["1"])
    assert op == "in" and _kept(lf, op, value) == [D("1")]


def test_a_label_that_is_not_in_the_column_is_refused():
    with pytest.raises(FilterValueError):
        pick_values(value_choices(_lf([D("1")], S0), "x"), ["2"])


# ---- 3: Int64 beyond 2**53 and Float64 are held ------------------------------------------------------------------------------------

def test_every_int64_value_beyond_two_to_the_53_selects_exactly_its_rows():
    values = [9007199254740993, 9007199254740992, 9007199254740993]
    lf = _lf(values, pl.Int64)
    choices = value_choices(lf, "x")
    assert len(choices) == 2
    for label in choices:
        picked = pick_values(choices, [label])
        assert _kept(lf, "in", picked) == [v for v in values if v == picked[0]]
    assert sorted(_kept(lf, "in", pick_values(choices, list(choices)))) == sorted(values)


def test_every_float64_value_selects_exactly_its_rows():
    values = [0.1, 1e300, 0.1, 0.30000000000000004, 0.3]
    lf = _lf(values, pl.Float64)
    choices = value_choices(lf, "x")
    assert len(choices) == 4
    for label in choices:
        picked = pick_values(choices, [label])
        assert _kept(lf, "in", picked) == [v for v in values if v == picked[0]]
    assert sorted(_kept(lf, "in", pick_values(choices, list(choices)))) == sorted(values)


def test_an_empty_int_or_float_column_gives_no_choices():
    assert value_choices(_lf([], pl.Int64), "x") == {}
    assert value_choices(_lf([None], pl.Float64), "x") == {}


# ---- 4: the typed text of a Decimal box reaches the row (the real "+ Add" handler) ------------------------------------------------

def _add_row(monkeypatch, values, dtype, op, inputs):
    """Run the real `_filter_add_row` with stand-ins and return the rows it staged. As in the page, the value box is drawn first (the real `filter_value_ui`) and sends back
    what it was drawn for (`fb_box_for`); a line shown to the user would fail the call (no session)."""
    effects, outputs = {}, {}
    lf = pl.DataFrame({"x": pl.Series(values, dtype=dtype)}).lazy()
    monkeypatch.setattr(h.render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    monkeypatch.setattr(h.reactive, "Calc", lambda fn: fn)
    monkeypatch.setattr(h.reactive, "Effect", lambda fn=None, **k: (lambda f: f) if fn is None else (effects.setdefault(fn.__name__, fn), fn)[1])
    monkeypatch.setattr(h.reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(h, "bootloader", SimpleNamespace(is_enabled=lambda flag: True))
    seen = dict(fb_col="x", fb_op=op, **inputs)
    pending = reactive.Value([])
    h.define_filter_audit_server(
        mock.MagicMock(), lambda fn: outputs.setdefault(fn.__name__, fn), mock.MagicMock(),
        applied_filters=reactive.Value([]), _pending_filters=pending, home_state=reactive.Value({}),
        in_audit=lambda: False, data_view=reactive.Value("T1"), view_source_table=lambda: None, current_view_key=lambda: None,
        active_home_subtab=reactive.Value("subtab_p"), safe_input=lambda inp, key, default=None: seen.get(key, default),
        _resolve_active_spec=lambda p: {"plot": p}, _resolve_active_lf=lambda spec, tier=None: lf,
        _spec_discrete_axes=lambda spec: (set(), set()), _table_identity=lambda spec, tier: ("t",),
        home_visits=lambda: 0, chosen_recipe=lambda: None)
    with reactive.isolate():
        seen.update(box_sent(outputs["filter_value_ui"]()))
        effects["_filter_add_row"]()
        return pending.get()


def test_the_text_typed_in_a_decimal_box_is_the_operand_of_the_staged_row(monkeypatch):
    rows = _add_row(monkeypatch, [D("0.100000000000000001"), D("5.5")], S18, "eq", {"fb_value": "0.100000000000000001"})
    assert len(rows) == 1 and rows[0]["value"] == "0.100000000000000001"


def test_an_empty_decimal_box_stages_no_row(monkeypatch):
    assert _add_row(monkeypatch, [D("5.5")], S18, "eq", {"fb_value": ""}) == []
