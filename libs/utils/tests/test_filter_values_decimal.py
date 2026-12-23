"""A filter on a Decimal column compares exactly (ADR-104 point 7; rules_viz_factory section 4: values are compared in the type of the column).

The value is read as a Decimal, never as a float: Decimal(20,18) = [0.100000000000000001, 0.1, 0.100000000000000002] must not
keep three rows for `eq 0.1`. A YAML number (a Python float) is taken by its written form. A value finer than the scale of the
column lies between two values the column can hold: it equals no row, and gt and lt stay right (nothing is cut, nothing refused).
"""
from decimal import Decimal as D

import polars as pl
import pytest

import transformer.actions  # noqa: F401
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.errors import TransformationError
from utils.filter_values import FilterValueError, check_filter, filter_condition, read_filter_value

S = pl.Decimal(20, 18)
LOW, MID, HIGH = D("0.100000000000000001"), D("0.1"), D("0.100000000000000002")
TRIO = [LOW, MID, HIGH]


def rows(values, op, value, dtype=S, closed="both", strict=False):
    df = pl.DataFrame({"x": pl.Series(values, dtype=dtype)})
    return df.filter(filter_condition("x", op, value, dtype, closed, strict=strict))["x"].to_list()


# ---- the defect shown by a run -----------------------------------------------------------------------------------------

@pytest.mark.parametrize("value", [0.1, "0.1", D("0.1")])
def test_eq_on_a_decimal_column_keeps_only_the_row_that_is_equal(value):
    assert rows(TRIO, "eq", value, strict=isinstance(value, D)) == [MID]


@pytest.mark.parametrize("value", [0.1, "0.1"])
def test_gt_keeps_the_greater_rows_and_ge_the_equal_row_too(value):
    assert rows(TRIO, "gt", value) == [LOW, HIGH]
    assert rows(TRIO, "ge", value) == TRIO
    assert rows(TRIO, "lt", value) == []
    assert rows(TRIO, "le", value) == [MID]


def test_ne_drops_only_the_equal_row():
    assert rows(TRIO, "ne", "0.1") == [LOW, HIGH]


def test_a_value_with_every_digit_picks_the_one_row():
    assert rows(TRIO, "eq", "0.100000000000000001") == [LOW]
    assert rows(TRIO, "gt", "0.100000000000000001") == [HIGH]
    assert rows(TRIO, "ge", "0.100000000000000001") == [LOW, HIGH]
    assert rows(TRIO, "lt", "0.100000000000000002") == [LOW, MID]
    assert rows(TRIO, "le", "0.100000000000000002") == TRIO


def test_a_yaml_number_is_taken_by_its_written_form_not_by_its_binary_value():
    # Decimal(0.1) is 0.1000000000000000055...: it would equal no row. The user wrote 0.1.
    dtype = pl.Decimal(10, 2)
    column = [D("0.50"), D("0.10"), D("2.00")]
    assert rows(column, "eq", 0.1, dtype) == [D("0.10")]
    assert rows(column, "eq", 2, dtype) == [D("2.00")]
    assert rows(column, "ge", 0.1, dtype) == column[:3]


def test_text_a_whole_number_and_a_yaml_number_give_the_same_rows():
    dtype = pl.Decimal(10, 2)
    column = [D("2.50"), D("3.00"), D("-1.25")]
    for value in ("3", 3, 3.0, "3.00"):
        assert rows(column, "eq", value, dtype) == [D("3.00")], value
    for value in ("2.5", 2.5):
        assert rows(column, "gt", value, dtype) == [D("3.00")], value
        assert rows(column, "le", value, dtype) == [D("2.50"), D("-1.25")], value


# ---- every operator ---------------------------------------------------------------------------------------------------

def test_in_and_not_in_compare_the_exact_values():
    assert rows(TRIO, "in", ["0.1", "0.100000000000000002"]) == [MID, HIGH]
    assert rows(TRIO, "not_in", ["0.1"]) == [LOW, HIGH]
    assert rows(TRIO, "in", [0.1]) == [MID]


def test_a_list_given_to_eq_is_in_and_to_ne_is_not_in():
    assert rows(TRIO, "eq", ["0.1", "0.100000000000000002"]) == [MID, HIGH]
    assert rows(TRIO, "ne", ["0.1"]) == [LOW, HIGH]


def test_an_empty_list_keeps_no_row_for_in_and_every_row_for_not_in():
    assert rows(TRIO, "in", []) == []
    assert rows(TRIO, "not_in", []) == TRIO


@pytest.mark.parametrize("closed, expected", [("both", [LOW, HIGH]), ("left", [LOW]), ("right", [HIGH]), ("none", [])])
def test_between_includes_exactly_the_ends_it_names(closed, expected):
    column = [D("0.100000000000000000"), LOW, HIGH, D("0.100000000000000003")]
    assert rows(column, "between", ["0.100000000000000001", "0.100000000000000002"], closed=closed) == expected


def test_between_with_ends_that_are_not_rows_keeps_the_rows_inside():
    assert rows(TRIO, "between", ["0.1", "0.100000000000000001"], closed="both") == [LOW, MID]
    assert rows(TRIO, "between", ["0.1", "0.100000000000000001"], closed="none") == []
    assert rows(TRIO, "between", [0, 1], closed="none") == TRIO


# ---- a value finer than the scale, or larger than the precision ----------------------------------------------------------

def test_a_value_finer_than_the_scale_equals_no_row_and_gt_lt_stay_right():
    fine = "0.1000000000000000015"   # between LOW (...001) and HIGH (...002)
    assert rows(TRIO, "eq", fine) == []
    assert rows(TRIO, "ne", fine) == TRIO
    assert rows(TRIO, "gt", fine) == [HIGH]
    assert rows(TRIO, "ge", fine) == [HIGH]
    assert rows(TRIO, "lt", fine) == [LOW, MID]
    assert rows(TRIO, "le", fine) == [LOW, MID]
    assert rows(TRIO, "in", [fine]) == []
    assert rows(TRIO, "not_in", [fine]) == TRIO
    assert rows(TRIO, "in", [fine, "0.1"]) == [MID]


def test_between_with_ends_finer_than_the_scale_keeps_the_rows_inside_them():
    column = TRIO + [D("0.100000000000000003")]
    for closed in ("both", "left", "right", "none"):
        assert rows(column, "between", ["0.1000000000000000005", "0.1000000000000000025"], closed=closed) == [LOW, HIGH], closed


def test_a_value_with_more_digits_than_a_float_holds_is_still_compared_exactly():
    column = [D("12345678901234567890.123456789012345678"), D("12345678901234567890.123456789012345679")]
    dtype = pl.Decimal(38, 18)
    assert rows(column, "eq", "12345678901234567890.123456789012345678", dtype) == column[:1]
    assert rows(column, "gt", "12345678901234567890.123456789012345678", dtype) == column[1:]


def test_precision_38_scale_0_compares_whole_numbers_and_a_fraction_between_them():
    dtype = pl.Decimal(38, 0)
    column = [D(5), D(-5), D(10**37)]
    assert rows(column, "eq", 5, dtype) == [D(5)]
    assert rows(column, "eq", 5.5, dtype) == []
    assert rows(column, "gt", 5.5, dtype) == [D(10**37)]
    assert rows(column, "ge", 5.5, dtype) == [D(10**37)]
    assert rows(column, "lt", 5.5, dtype) == [D(5), D(-5)]
    assert rows(column, "lt", -4.5, dtype) == [D(-5)]
    assert rows(column, "le", "-5", dtype) == [D(-5)]
    assert rows(column, "eq", "10000000000000000000000000000000000000", dtype) == [D(10**37)]


def test_a_value_larger_than_the_precision_allows_is_greater_than_every_row_and_equals_none():
    dtype = pl.Decimal(5, 2)   # holds -999.99 to 999.99
    column = [D("999.99"), D("-999.99"), D("0.00")]
    assert rows(column, "eq", 1000, dtype) == []
    assert rows(column, "ne", 1000, dtype) == column
    assert rows(column, "gt", 1000, dtype) == []
    assert rows(column, "ge", "1e30", dtype) == []
    assert rows(column, "lt", 1000, dtype) == column
    assert rows(column, "le", 10**38, dtype) == column
    assert rows(column, "gt", -1000, dtype) == column
    assert rows(column, "lt", -1000, dtype) == []
    assert rows(column, "in", [1000, "0"], dtype) == [D("0.00")]
    assert rows(column, "between", [-1000, 1000], dtype) == column
    assert rows(column, "between", [1000, 2000], dtype) == []
    assert rows(column, "eq", "999.99", dtype) == [D("999.99")]
    assert rows(column, "gt", "999.99", dtype) == []


def test_precision_38_with_the_largest_value_and_a_value_one_past_it():
    dtype = pl.Decimal(38, 0)
    biggest, smallest = D("9" * 38), D("-" + "9" * 38)   # (a minus sign applied to a Decimal would round it to 28 digits)
    column = [biggest, smallest, D(0)]
    assert rows(column, "eq", biggest, dtype, strict=True) == [biggest]
    assert rows(column, "eq", 10**38, dtype) == []
    assert rows(column, "lt", 10**38, dtype) == column
    assert rows(column, "gt", -(10**38), dtype) == column


# ---- negative values, missing values, empty column ---------------------------------------------------------------------

def test_negative_values_compare_exactly():
    column = [D("-0.100000000000000001"), D("-0.1"), D("-0.100000000000000002")]
    assert rows(column, "eq", "-0.1") == [D("-0.1")]
    assert rows(column, "gt", -0.1) == []
    assert rows(column, "ge", -0.1) == [column[1]]
    assert rows(column, "lt", -0.1) == [column[0], column[2]]
    assert rows(column, "gt", "-0.100000000000000002") == column[:2]
    assert rows(column, "ge", "-0.100000000000000002") == column
    assert rows(column, "lt", "-0.1000000000000000015") == [column[2]]


def test_a_missing_value_is_never_kept_by_a_comparison_and_is_not_a_row_of_in_or_between():
    column = [MID, None, HIGH]
    for op, value in (("eq", "0.1"), ("ne", "0.1"), ("gt", 0), ("lt", 1), ("le", 1), ("ge", 0), ("in", ["0.1"]), ("between", [0, 1])):
        assert None not in rows(column, op, value), op
    assert rows(column, "ne", "0.1") == [HIGH]
    assert rows(column, "not_in", ["0.1"]) == [HIGH]
    assert rows(column, "eq", "1e30") == []
    assert rows(column, "ne", "0.1000000000000000015") == [MID, HIGH]
    assert rows(column, "in", ["0.1000000000000000015"]) == []
    assert rows(column, "not_in", ["0.1000000000000000015"]) == [MID, HIGH]


def test_a_column_of_only_missing_values_matches_nothing():
    for op, value in (("eq", 0.1), ("gt", 0), ("in", [0.1]), ("between", [0, 1]), ("eq", "1e30"), ("not_in", [0.1])):
        assert rows([None, None], op, value) == [], op


def test_an_empty_column_gives_no_row_for_every_operator():
    for op, value in (("eq", 0.1), ("ne", 0.1), ("gt", 0), ("ge", 0), ("lt", 1), ("le", 1), ("in", [0.1]), ("not_in", [0.1]), ("between", [0, 1])):
        assert rows([], op, value) == [], op



# ---- what is refused, in the plain words of every number column ---------------------------------------------------------

@pytest.mark.parametrize("bad", ["abc", "", "1,5", "nan", "inf", "-inf", "0x10", "1_000", True, None, float("nan"), float("inf"), "1e5000"])
def test_a_value_that_is_no_number_is_refused_in_both_modes(bad):
    for strict in (False, True):
        for op, value in (("eq", bad), ("gt", bad), ("in", [bad]), ("between", [0, bad]), ("between", [bad, 1])):
            with pytest.raises(FilterValueError) as exc:
                filter_condition("x", op, value, S, strict=strict)
            assert exc.value.fix, (op, value)


def test_the_refusal_says_the_same_words_as_for_a_float_column():
    with pytest.raises(FilterValueError) as decimal:
        read_filter_value("abc", S)
    with pytest.raises(FilterValueError) as plain:
        read_filter_value("abc", pl.Float64)
    assert decimal.value.problem.split("(")[0] == plain.value.problem.split("(")[0]
    assert "in quotes" in decimal.value.fix and "in quotes" not in plain.value.fix   # only a Decimal column takes the number as text
    assert "decimal numbers" in decimal.value.problem


def test_check_filter_takes_numbers_and_numbers_as_text_for_a_decimal_column_and_refuses_the_rest():
    for value in (1, 0.1, "0.1", "-3", D("0.5")):
        check_filter("eq", value, S)
    check_filter("between", ["0.1", 2], S)
    for value in ("abc", True, "nan"):
        with pytest.raises(FilterValueError):
            check_filter("eq", value, S)


# ---- how the value is read and kept -------------------------------------------------------------------------------------

def test_a_value_a_float_holds_stays_a_number_and_one_it_cannot_hold_keeps_its_digits_as_text():
    assert read_filter_value(0.1, S) == 0.1
    assert isinstance(read_filter_value("0.1", S), float) and read_filter_value("0.1", S) == 0.1
    assert isinstance(read_filter_value(5, S), int) and read_filter_value(5, S) == 5
    assert read_filter_value("0.100000000000000001", S) == "0.100000000000000001"
    assert read_filter_value(" 2.50 ", S) == 2.5
    assert read_filter_value("1e3", S) == 1000.0
    assert read_filter_value("12345678901234567890.123456789012345678", pl.Decimal(38, 18)) == "12345678901234567890.123456789012345678"


def test_a_stored_text_that_a_float_cannot_hold_reads_back_to_the_same_rows():
    stored = read_filter_value("0.100000000000000001", S)
    assert rows(TRIO, "eq", stored) == [LOW]
    assert rows(TRIO, "eq", stored, strict=True) == [LOW]


def test_the_dtype_may_be_given_as_its_name():
    df = pl.DataFrame({"x": pl.Series(TRIO, dtype=S)})
    assert df.filter(filter_condition("x", "eq", "0.1", str(S)))["x"].to_list() == [MID]


def test_float_and_integer_columns_are_read_as_before():
    assert read_filter_value("0.1", pl.Float64) == 0.1
    assert type(read_filter_value(90, pl.Float64)) is float
    assert type(read_filter_value("90", pl.Int64)) is int
    assert read_filter_value("90.5", pl.Int64) == 90.5


# ---- the one function serves the recipe action too ----------------------------------------------------------------------

def _action(frame, spec, na="remove"):
    return AVAILABLE_WRANGLING_ACTIONS["modif_filter"](frame.lazy(), {"column": "x", "na": na, **spec}).collect()["x"].to_list()


def test_the_recipe_action_modif_filter_compares_a_decimal_column_exactly():
    frame = pl.DataFrame({"x": pl.Series(TRIO + [None], dtype=S)})
    assert _action(frame, {"op": "eq", "value": 0.1}) == [MID]
    assert _action(frame, {"op": "gt", "value": 0.1}) == [LOW, HIGH]
    assert _action(frame, {"op": "in", "value": [0.1, "0.100000000000000002"]}) == [MID, HIGH]
    assert _action(frame, {"op": "between", "value": [0.1, "0.100000000000000001"], "closed": "right"}) == [LOW]
    assert _action(frame, {"op": "eq", "value": "0.1"}, na="keep") == [MID, None]


def test_the_recipe_action_refuses_text_that_is_no_number_for_a_decimal_column_in_plain_words():
    frame = pl.DataFrame({"x": pl.Series(TRIO, dtype=S)})
    with pytest.raises(TransformationError) as exc:
        _action(frame, {"op": "eq", "value": "abc"})
    assert "decimal numbers" in str(exc.value)


def test_a_cast_step_makes_a_decimal_column_and_the_filter_after_it_compares_exactly():
    frame = pl.DataFrame({"x": ["0.100000000000000001", "0.1", "0.100000000000000002"]}).with_columns(pl.col("x").cast(S))
    assert _action(frame, {"op": "eq", "value": "0.1"}) == [MID]

