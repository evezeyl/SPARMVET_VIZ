"""HOME's filter form on a Decimal column: the range line, the text boxes, and every digit that is typed reaches the filter.

Before (shown by a run): `range_line_text` raised InvalidOperationError (`is_nan` is not defined on Decimal), and `ui.input_numeric(min=Decimal)` raised
TypeError, so the form could not be opened on a Decimal column that a recipe declares. A number box of the browser also delivers a float, which
loses the digits after about 15 to 17, so a Decimal column is typed in a TEXT box (one value; both ends of `between`); the text is read by
`read_filter_value`, text that is no number is refused in the plain words of every number column, and nothing is applied.
Float and whole-number columns keep the number box and behave as before.

Headless (the form is built and looked at without a browser). Words of the range line are the existing ones. Browser: `test_shiny_filter_decimal.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_decimal_form.py -q
"""
from decimal import Decimal as D
from types import SimpleNamespace
from unittest import mock

import polars as pl
import pytest
from shiny import reactive, ui

import app.handlers.filter_and_audit_handlers as h
from app.modules.t3_audit_engine import (
    column_types, dialog_value, number_range, number_widget_limits, ops_for_column, range_line_text, value_box_kind, value_widget_for,
)
from utils.filter_values import FilterValueError, filter_condition

S = pl.Decimal(20, 18)
EXACT = D("0.100000000000000001")


def _lf(values, dtype=S):
    return pl.DataFrame({"x": pl.Series(values, dtype=dtype)}).lazy()


# ---- 2 and 4: the range line is written, with the exact ends --------------------------------------------------------------------

def test_the_range_line_of_a_decimal_column_is_written_with_the_exact_ends():
    line = range_line_text(_lf([EXACT, D("5.5"), None]), "x")
    assert line == "The column runs from 0.100000000000000001 to 5.500000000000000000. (1 missing, not counted)"


def test_the_ends_are_not_a_float_of_them():
    big = D("12.345678901234567891")
    line = range_line_text(_lf([big, D("99.000000000000000001")], pl.Decimal(22, 18)), "x")
    assert line == "The column runs from 12.345678901234567891 to 99.000000000000000001."
    assert str(float(big)) != "12.345678901234567891"   # the float of the end would have shown other digits


@pytest.mark.parametrize("values, text", [
    ([D("2.500000000000000000")] * 2, "All values are 2.500000000000000000."),
    ([None, None], "No number in this column (all missing)."),
    ([], "No number in this column (all missing)."),
])
def test_one_value_all_missing_and_an_empty_column_are_said_plainly(values, text):
    assert range_line_text(_lf(values), "x") == text


def test_a_decimal_column_with_the_largest_value_of_its_shape_keeps_every_digit():
    top = D("9" * 38)
    line = range_line_text(_lf([D(1), top], pl.Decimal(38, 0)), "x")
    assert line == f"The column runs from 1 to {'9' * 38}."


def test_the_range_line_of_float_and_integer_columns_is_as_before():
    assert range_line_text(pl.LazyFrame({"x": [1.5, float("nan"), 3.5]}), "x").endswith("(1 NaN, not counted)")
    assert range_line_text(pl.LazyFrame({"x": [1, 9, 4]}), "x") == "The column runs from 1 to 9."


# ---- 2: the box is made ---------------------------------------------------------------------------------------------------------

def test_the_limits_of_a_decimal_column_are_never_decimal_objects_a_widget_cannot_take():
    low, high, step = number_widget_limits(_lf([EXACT, D("5.5")]), "x")
    for item in (low, high, step):
        assert item is None or isinstance(item, (int, float))
    ui.input_numeric("fb_value", label=None, value=None, min=low, max=high, step=step)   # does not raise TypeError any more


def test_the_limits_of_float_and_integer_columns_are_as_before():
    assert number_widget_limits(pl.LazyFrame({"x": [3.0, 3.0]}), "x")[:2] == (3.0, 3.0)
    assert number_widget_limits(pl.LazyFrame({"x": [-2, 10]}), "x") == (-2, 10, 1)


def test_number_range_of_a_decimal_column_is_exact():
    assert number_range(_lf([EXACT, D("5.5"), None]), "x") == (EXACT, D("5.500000000000000000"))
    assert number_range(_lf([None]), "x") is None


# ---- 3: a Decimal column is typed in a text box; the others keep the number box ------------------------------------------------------

@pytest.mark.parametrize("op, widget", [("eq", "decimal"), ("ne", "decimal"), ("gt", "decimal"), ("ge", "decimal"), ("lt", "decimal"),
                                        ("le", "decimal"), ("between", "decimal_range")])
def test_a_decimal_column_uses_text_boxes(op, widget):
    assert value_widget_for(S, False, op) == widget == value_box_kind(S, False, op)


@pytest.mark.parametrize("dtype", [pl.Float64, pl.Float32, pl.Int64, pl.Int32, pl.UInt8])
def test_float_and_whole_number_columns_keep_the_number_box(dtype):
    assert {value_widget_for(dtype, False, op) for op in ("eq", "ne", "gt", "ge", "lt", "le")} == {"number"}
    assert value_widget_for(dtype, False, "between") == "range"


def test_a_decimal_column_keeps_its_operators_and_the_list_for_in_and_for_a_discrete_axis():
    assert ops_for_column(S, False) == ["eq", "ne", "gt", "ge", "lt", "le", "between", "has_value"]
    assert value_widget_for(S, False, "in") == value_widget_for(S, True, "eq") == "list"
    assert value_widget_for(S, True, "gt") == "decimal"


def test_the_kind_of_box_is_by_the_family_of_the_operator_for_a_decimal_column():
    one = {value_box_kind(S, False, op) for op in ("eq", "ne", "gt", "ge", "lt", "le")}
    assert one == {"decimal"} and value_box_kind(S, False, "between") == "decimal_range"


def test_the_text_typed_reaches_the_filter_with_every_digit():
    lf = _lf([EXACT, D("0.1"), D("0.100000000000000002"), None])
    dtype = column_types(lf)["x"]
    op, value, _ends = dialog_value(lf, "x", dtype, False, "eq", operand="0.100000000000000001")
    assert (op, value) == ("eq", "0.100000000000000001")                    # the exact text, not a float of it
    kept = lf.filter(filter_condition("x", op, value, dtype)).collect()["x"].to_list()
    assert kept == [EXACT]


def test_the_text_of_between_keeps_every_digit_and_the_ends_are_put_in_order_exactly():
    lf = _lf([EXACT, D("0.1"), D("0.100000000000000002"), D("3")])
    dtype = column_types(lf)["x"]
    op, value, ends = dialog_value(lf, "x", dtype, False, "between", low="0.100000000000000002", high="0.100000000000000001")
    assert value == ["0.100000000000000001", "0.100000000000000002"] and ends == "both"     # swapped by the exact value
    kept = lf.filter(filter_condition("x", op, value, dtype, ends)).collect()["x"].to_list()
    assert kept == [EXACT, D("0.100000000000000002")]


def test_a_float_and_a_text_end_of_between_are_put_in_order_without_an_error():
    lf = _lf([D("0.1"), D("0.5")])
    dtype = column_types(lf)["x"]
    _op, value, _ends = dialog_value(lf, "x", dtype, False, "between", low="0.100000000000000001", high=0.1)
    assert value == [0.1, "0.100000000000000001"]


@pytest.mark.parametrize("bad", ["abc", "1,5", "nan", "inf", "0x10", "1_000", "1e5000", "--1", "0.1.1"])
def test_text_that_is_no_number_is_refused_in_plain_words_for_one_value_and_both_ends(bad):
    lf = _lf([D("1.5")])
    dtype = column_types(lf)["x"]
    with pytest.raises(FilterValueError) as one:
        dialog_value(lf, "x", dtype, False, "eq", operand=bad)
    assert "decimal numbers" in str(one.value)
    with pytest.raises(FilterValueError):
        dialog_value(lf, "x", dtype, False, "between", low="1", high=bad)
    with pytest.raises(FilterValueError):
        dialog_value(lf, "x", dtype, False, "between", low=bad, high="1")


def test_an_empty_box_adds_nothing_for_one_value_and_is_incomplete_for_between():
    from app.modules.t3_audit_engine import BetweenIncomplete
    lf = _lf([D("1.5")])
    dtype = column_types(lf)["x"]
    assert dialog_value(lf, "x", dtype, False, "eq", operand="   ") is None
    assert dialog_value(lf, "x", dtype, False, "eq") is None
    with pytest.raises(BetweenIncomplete):
        dialog_value(lf, "x", dtype, False, "between", low="1", high="")


def test_spaces_round_the_typed_text_are_trimmed_and_a_decimal_comma_is_refused():
    lf = _lf([D("1.5")])
    dtype = column_types(lf)["x"]
    assert dialog_value(lf, "x", dtype, False, "eq", operand=" 1.5 ")[1] == 1.5
    with pytest.raises(FilterValueError):
        dialog_value(lf, "x", dtype, False, "eq", operand="1,5")


def test_a_number_typed_in_a_float_column_is_read_as_before():
    lf = pl.LazyFrame({"x": [1.5, 2.5]})
    dtype = column_types(lf)["x"]
    assert dialog_value(lf, "x", dtype, False, "eq", operand=1.5)[1] == 1.5
    assert dialog_value(lf, "x", dtype, False, "between", low=2.5, high=1.5)[1] == [1.5, 2.5]


# ---- the REAL form (`filter_value_ui` of `define_filter_audit_server`) on a Decimal column --------------------------------------------

def _form(monkeypatch, values, dtype, op, inputs=None, draws=1):
    """Run the real `define_filter_audit_server` with stand-ins (as `home_harness.Home` does) and return the HTML of its value box."""
    outputs = {}
    lf = pl.DataFrame({"x": pl.Series(values, dtype=dtype)}).lazy()
    monkeypatch.setattr(h.render, "ui", lambda fn=None, **k: (outputs.setdefault(fn.__name__, fn) and fn) if fn else (lambda f: f))
    monkeypatch.setattr(h.reactive, "Calc", lambda fn: fn)
    monkeypatch.setattr(h.reactive, "Effect", lambda fn=None, **k: (lambda f: f) if fn is None else fn)
    monkeypatch.setattr(h.reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(h, "bootloader", SimpleNamespace(is_enabled=lambda flag: True))
    seen = dict(fb_col="x", fb_op=op, **(inputs or {}))
    visits = iter(range(100))   # HOME's count of returns: the second draw is a draw after a return from another user space
    h.define_filter_audit_server(
        mock.MagicMock(), lambda *a, **k: (lambda fn: fn) if not (a and callable(a[0])) else a[0], mock.MagicMock(),
        applied_filters=reactive.Value([]), _pending_filters=reactive.Value([]), home_state=reactive.Value({}),
        in_audit=lambda: False, data_view=reactive.Value("T1"), view_source_table=lambda: None, current_view_key=lambda: None,
        active_home_subtab=reactive.Value("subtab_p"), safe_input=lambda inp, key, default=None: seen.get(key, default),
        _resolve_active_spec=lambda p: {"plot": p}, _resolve_active_lf=lambda spec, tier=None: lf,
        _spec_discrete_axes=lambda spec: (set(), set()), _table_identity=lambda spec, tier: ("t",),
        home_visits=lambda: next(visits) if draws > 1 else 0, chosen_recipe=lambda: None)
    with reactive.isolate():
        html = ""
        for _ in range(draws):
            html = str(outputs["filter_value_ui"]())
        return html


@pytest.mark.parametrize("op", ["eq", "ge"])
def test_the_real_form_mounts_one_text_box_for_a_decimal_column(monkeypatch, op):
    html = _form(monkeypatch, [EXACT, D("5.5")], S, op)
    assert 'id="fb_value"' in html and 'type="text"' in html and 'type="number"' not in html


def test_the_real_form_of_between_has_two_text_boxes_the_range_line_and_the_four_ends(monkeypatch):
    html = _form(monkeypatch, [EXACT, D("5.5"), None], S, "between")
    assert 'id="fb_value_lo"' in html and 'id="fb_value_hi"' in html and 'type="number"' not in html
    assert "The column runs from 0.100000000000000001 to 5.500000000000000000. (1 missing, not counted)" in html
    assert 'id="fb_closed"' in html and "min" in html and "max" in html


@pytest.mark.parametrize("dtype, values", [(pl.Float64, [1.5, 2.5]), (pl.Int64, [1, 2])])
def test_the_real_form_keeps_the_number_box_for_float_and_whole_number_columns(monkeypatch, dtype, values):
    assert 'type="number"' in _form(monkeypatch, values, dtype, "ge")
    both = _form(monkeypatch, values, dtype, "between")
    assert both.count('type="number"') == 2 and "The column runs from" in both


def test_an_empty_decimal_column_builds_the_form_and_says_no_number(monkeypatch):
    assert "No number in this column (all missing)." in _form(monkeypatch, [None, None], S, "between")
    assert 'id="fb_value"' in _form(monkeypatch, [], S, "ge")


# ---- 5: going away and back keeps or clears the typed value as it does for number columns (`_kept_value`) --------------------------------

def test_the_text_typed_in_a_decimal_box_is_kept_after_a_return_to_HOME(monkeypatch):
    html = _form(monkeypatch, [EXACT, D("5.5")], S, "ge", inputs={"fb_value": "0.100000000000000001"}, draws=2)
    assert 'value="0.100000000000000001"' in html


def test_both_ends_of_between_are_kept_after_a_return_and_the_closed_choice_too(monkeypatch):
    html = _form(monkeypatch, [EXACT, D("5.5")], S, "between",
                 inputs={"fb_value_lo": "0.100000000000000001", "fb_value_hi": "2.5", "fb_closed": "left"}, draws=2)
    assert 'value="0.100000000000000001"' in html and 'value="2.5"' in html and 'value="left" checked' in html.replace('checked=""', 'checked')


def test_nothing_is_kept_without_a_return(monkeypatch):
    html = _form(monkeypatch, [EXACT, D("5.5")], S, "ge", inputs={"fb_value": "0.100000000000000001"}, draws=1)
    assert "0.100000000000000001" not in html


def test_a_number_left_by_a_number_box_is_not_put_in_the_text_box_of_a_decimal_column(monkeypatch):
    # after a change of column the box that was drawn before held a number; the text box of this column starts empty (nothing is converted in silence)
    html = _form(monkeypatch, [EXACT], S, "ge", inputs={"fb_value": 1.5}, draws=2)
    assert 'id="fb_value"' in html and 'value="1.5"' not in html
