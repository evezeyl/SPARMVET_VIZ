"""Boundaries of filter_values: a value at the exact border, the four `closed` readings, the last valid and first invalid hour, minute and second, a number written as text."""
import datetime

import polars as pl
import pytest

from utils.filter_values import FilterValueError, check_filter, filter_condition, read_filter_value

DT = "Datetime(time_unit='us', time_zone=None)"
INT = pl.Int64
FLT = pl.Float64


def rows(values, op, value, dtype, closed="both", strict=False):
    df = pl.DataFrame({"x": values}, schema={"x": dtype})
    return df.filter(filter_condition("x", op, value, dtype, closed, strict=strict))["x"].to_list()


# ---- the real clock -----------------------------------------------------------------------------------------------

def test_the_last_hour_minute_and_second_of_a_day_are_accepted():
    assert read_filter_value("2020-01-31 23:59:59", DT) == "2020-01-31 23:59:59"


@pytest.mark.parametrize("text", ["2020-01-31 24:00:00", "2020-01-31 23:60:00", "2020-01-31 23:59:60", "2020-13-01 10:00:00", "2020-02-30 10:00:00"])
def test_the_first_impossible_date_and_time_is_refused(text):
    with pytest.raises(FilterValueError):
        read_filter_value(text, DT)


def test_the_last_second_of_a_time_of_day_is_accepted_and_the_next_is_refused():
    assert read_filter_value("23:59:59", "Time") == "23:59:59"
    for text in ("24:00:00", "23:60:00", "23:59:60"):
        with pytest.raises(FilterValueError):
            read_filter_value(text, "Time")


def test_a_time_of_day_with_spaces_around_it_is_stored_trimmed():
    assert read_filter_value("  10:30  ", "Time") == "10:30"


# ---- a number written as text -------------------------------------------------------------------------------------

def test_a_whole_number_written_as_text_is_an_int_for_a_whole_number_column():
    got = read_filter_value(" 90 ", INT)
    assert got == 90 and type(got) is int


def test_a_decimal_that_is_a_whole_number_is_an_int_for_a_whole_number_column_and_a_float_for_a_decimal_column():
    assert type(read_filter_value("90.0", INT)) is int and type(read_filter_value(90.0, INT)) is int
    assert read_filter_value("90.5", INT) == 90.5
    assert type(read_filter_value(90, FLT)) is float


def test_a_very_large_whole_number_keeps_every_digit():
    assert read_filter_value("9007199254740993", INT) == 9007199254740993


def test_true_is_not_a_number_and_text_that_is_not_a_number_is_refused():
    for bad in (True, None, [1], "abc", ""):
        with pytest.raises(FilterValueError):
            read_filter_value(bad, INT)


def test_a_decimal_column_type_counts_as_a_number_column():
    assert read_filter_value("1.5", "Decimal(precision=10, scale=2)") == 1.5


def test_true_and_false_are_read_in_any_case_with_spaces_and_nothing_else_is_read():
    assert read_filter_value(" TRUE ", pl.Boolean) is True
    assert read_filter_value("False", pl.Boolean) is False
    assert read_filter_value(" false ", pl.Boolean) is False
    for bad in ("yes", "", 1, None):
        with pytest.raises(FilterValueError):
            read_filter_value(bad, pl.Boolean)


def test_a_number_is_not_text_for_a_category_column_and_text_is_kept_as_it_is():
    with pytest.raises(FilterValueError):
        read_filter_value(5, pl.Categorical)
    assert read_filter_value(" a ", pl.Categorical) == " a "
    assert read_filter_value(5, pl.String) == 5


# ---- the exact border of ge, le, gt, lt ---------------------------------------------------------------------------

def test_ge_keeps_the_border_and_gt_drops_it():
    assert rows([1, 2, 3], "ge", 2, INT) == [2, 3]
    assert rows([1, 2, 3], "gt", 2, INT) == [3]


def test_le_keeps_the_border_and_lt_drops_it():
    assert rows([1, 2, 3], "le", 2, INT) == [1, 2]
    assert rows([1, 2, 3], "lt", 2, INT) == [1]


def test_a_number_written_as_text_filters_a_number_column_in_the_lenient_mode_and_is_refused_in_the_strict_mode():
    assert rows([1, 2, 3], "ge", "2", INT) == [2, 3]
    with pytest.raises(FilterValueError):
        filter_condition("x", "ge", "2", INT, strict=True)


# ---- between: both ends and `closed` four ways --------------------------------------------------------------------

@pytest.mark.parametrize("closed,expected", [("both", [2, 3, 4]), ("left", [2, 3]), ("right", [3, 4]), ("none", [3])])
def test_between_with_each_closed_reading_includes_exactly_the_named_ends(closed, expected):
    assert rows([1, 2, 3, 4, 5], "between", [2, 4], INT, closed) == expected


def test_between_with_equal_ends_keeps_one_value_only_when_both_ends_are_closed():
    assert rows([1, 2, 3], "between", [2, 2], INT, "both") == [2]
    assert rows([1, 2, 3], "between", [2, 2], INT, "left") == []


def test_between_in_a_decimal_column_with_whole_number_ends():
    assert rows([0.5, 1.0, 2.0, 2.5], "between", [1, 2], FLT, "both") == [1.0, 2.0]


def test_between_in_a_date_column_names_both_days():
    days = [datetime.date(2020, 1, d) for d in (1, 2, 3)]
    assert rows(days, "between", ["2020-01-01", "2020-01-02"], pl.Date, "right") == [datetime.date(2020, 1, 2)]


def test_between_on_a_text_column_and_on_a_true_false_column_is_refused():
    with pytest.raises(FilterValueError):
        filter_condition("x", "between", ["a", "b"], pl.String)
    with pytest.raises(FilterValueError):
        filter_condition("x", "between", [False, True], pl.Boolean)


def test_comparisons_on_a_true_false_column_are_refused_for_each_of_the_four_operators():
    for op in ("gt", "ge", "lt", "le"):
        with pytest.raises(FilterValueError):
            filter_condition("x", op, True, pl.Boolean)


# ---- in, not_in, eq with a list -----------------------------------------------------------------------------------

def test_an_empty_list_for_in_keeps_no_row_and_for_not_in_keeps_every_row():
    assert rows([1, 2], "in", [], INT) == []
    assert rows([1, 2], "not_in", [], INT) == [1, 2]


def test_a_list_given_to_eq_is_one_of_and_given_to_ne_is_none_of():
    assert rows([1, 2, 3], "eq", [1, 3], INT) == [1, 3]
    assert rows([1, 2, 3], "ne", [1, 3], INT) == [2]


def test_not_in_is_the_exact_opposite_of_in_for_numbers_and_text():
    assert rows([1, 2, 3], "not_in", [2], INT) == [1, 3]
    assert rows(["a", "b"], "not_in", ["a"], pl.String) == ["b"]


def test_a_list_of_whole_numbers_and_one_decimal_is_compared_as_decimals():
    assert rows([1.0, 2.0, 2.5], "in", [1, 2.5], FLT) == [1.0, 2.5]


def test_a_column_of_only_missing_values_matches_nothing():
    for op, value in (("eq", 1), ("ge", 1), ("in", [1]), ("between", [0, 2])):
        assert rows([None, None], op, value, INT) == []


def test_a_cyrillic_a_is_not_a_latin_a_in_a_text_filter():
    assert rows(["a", "\u0430"], "eq", "a", pl.String) == ["a"]
    assert rows(["a", "\u0430"], "in", ["\u0430"], pl.String) == ["\u0430"]


def test_nordic_letters_are_compared_exactly():
    assert rows(["\u00e6", "ae", "\u00c6"], "in", ["\u00e6"], pl.String) == ["\u00e6"]


# ---- the check of a whole filter ----------------------------------------------------------------------------------

def test_check_filter_refuses_a_text_for_a_number_column_in_a_list_and_accepts_numbers():
    check_filter("in", [1, 2], INT)
    check_filter("in", [], INT)
    with pytest.raises(FilterValueError):
        check_filter("in", [1, "2"], INT)


# ---- a value finer than the unit of the column is refused, never cut ----------------------------------------------

def test_a_date_and_time_finer_than_the_unit_of_the_column_is_refused_and_the_exact_digits_are_kept():
    with pytest.raises(FilterValueError, match="finer than the unit"):
        filter_condition("x", "eq", "2020-01-01 10:00:00.1234567", DT)
    df = pl.DataFrame({"x": [datetime.datetime(2020, 1, 1, 10, 0, 0, 123456)]})
    assert df.filter(filter_condition("x", "eq", "2020-01-01 10:00:00.123456", DT)).height == 1


@pytest.mark.parametrize("text", ["1.5 ms", "-1.5 ms", "-0.5 ms", "0.5 ms"])
def test_a_duration_that_is_not_a_whole_number_of_the_unit_is_refused_also_when_negative(text):
    with pytest.raises(FilterValueError, match="finer than the unit"):
        filter_condition("x", "eq", text, "Duration(time_unit='ms')")


def test_a_duration_that_is_a_whole_number_of_the_unit_is_accepted_also_when_negative_or_zero():
    for text in ("-2 ms", "0 ms", "2000 us", "0.002 s"):
        filter_condition("x", "eq", text, "Duration(time_unit='ms')")
