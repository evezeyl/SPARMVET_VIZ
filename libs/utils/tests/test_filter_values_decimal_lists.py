"""`in` and `not_in` on a Decimal column: every value of the list is brought to the scale of the column before the list is built.

The defect (found by the review of the exact Decimal filter): Polars reads the scale of a list of Decimals from its FIRST item. Column
Decimal(38,0) holding 99999999999999999999999999999999999999 and 1, filter `in [1.0, "99999999999999999999999999999999999999"]`: the 1.0
gave scale 1, the 38 nines then overflowed to a missing value, and only the row 1 was kept (`not_in` kept the row it had to drop). The
rule: a value the column can hold is written in the unit of the column (as `compare` does with `grid`) before the list is built.

The oracle is plain Python `decimal`: a row is in the list when its Decimal equals the Decimal of one written form of the list.
"""
import itertools
from decimal import Decimal as D

import polars as pl
import pytest

from utils.filter_values import FilterValueError, filter_condition

SHAPES = [(38, 0), (38, 38), (20, 18), (10, 2), (5, 5), (3, 0)]


def _digits(text: str, scale: int, negative: bool = False) -> D:
    """A Decimal read from its digits: arithmetic would round to the 28 digits of the default context, and 38 nines need all of them."""
    text = text.rjust(scale + 1, "0")
    return D(("-" if negative else "") + (text[:-scale] + "." + text[-scale:] if scale else text))


def _largest(precision: int, scale: int) -> D:
    return _digits("9" * precision, scale)


def _column(precision: int, scale: int) -> list:
    """The edge rows of a shape: zero, the smallest step, the largest and the most negative value, one when it fits, and a missing row."""
    rows = [_digits("0", scale), _digits("1", scale), _largest(precision, scale), _digits("9" * precision, scale, True), _digits("1", scale, True)]
    if precision - scale >= 1:
        rows += [_digits("1" + "0" * scale, scale), _digits("1" + "0" * scale, scale, True)]
    return rows + [None]


def _forms(number: D) -> list:
    """The written forms of one number that a user or a recipe may give: plain text, text with a zero fraction, an exponent, an int, a float."""
    plain = format(number, "f")
    forms = [str(number), plain + (".0" if "." not in plain else "0"), format(number, "e")]
    if number == number.to_integral_value() and abs(number) < 10**15:
        forms += [int(number), float(number)]
    return forms


def _oracle(column: list, listed: list, op: str) -> list:
    wanted = {D(repr(item)) if isinstance(item, float) else D(str(item)) for item in listed}
    return [row for row in column if row is not None and (row in wanted) == (op == "in")]


def _kept(column: list, listed: list, op: str, shape: tuple) -> list:
    dtype = pl.Decimal(*shape)
    frame = pl.DataFrame({"x": pl.Series(column, dtype=dtype)})
    return frame.filter(filter_condition("x", op, listed, dtype))["x"].to_list()


@pytest.mark.parametrize("op", ["in", "not_in"])
def test_the_case_of_the_review_a_trailing_zero_value_before_a_value_that_uses_every_digit(op):
    top = "9" * 38
    frame = pl.DataFrame({"x": pl.Series([D(top), D(1)], dtype=pl.Decimal(38, 0))})
    for listed in ([1.0, top], ["1", top], ["1.0", top], [top, 1.0], [top, "1.0"], [1, top]):
        got = frame.filter(filter_condition("x", op, listed, frame.schema["x"]))["x"].to_list()
        assert sorted(got) == (sorted([D(top), D(1)]) if op == "in" else []), listed


@pytest.mark.parametrize("op", ["in", "not_in"])
@pytest.mark.parametrize("shape", SHAPES)
def test_lists_that_mix_written_forms_keep_the_rows_of_a_python_decimal_oracle(shape, op):
    column = _column(*shape)
    numbers = [row for row in column if row is not None]
    for size in (1, 2, 3):
        for chosen in itertools.islice(itertools.combinations(numbers, size), 40):
            for listed in itertools.islice(itertools.product(*[_forms(number) for number in chosen]), 12):
                for ordered in (list(listed), list(reversed(listed))):
                    assert sorted(_kept(column, ordered, op, shape)) == sorted(_oracle(column, ordered, op)), (shape, op, ordered)


@pytest.mark.parametrize("op", ["in", "not_in"])
@pytest.mark.parametrize("shape", SHAPES)
def test_one_and_zero_in_four_written_forms_beside_the_largest_value(shape, op):
    """1, 1.0, "1.00", "1e0" (and 0) in one list with the largest value of the column, the value that uses every digit."""
    column = _column(*shape)
    top = str(_largest(*shape))
    for first in (1, 1.0, "1.00", "1e0", 0, "0.0"):
        for listed in ([first, top], [top, first], [first, top, "1e0"]):
            assert sorted(_kept(column, listed, op, shape)) == sorted(_oracle(column, listed, op)), (shape, op, listed)


@pytest.mark.parametrize("shape", SHAPES)
def test_a_missing_row_is_in_neither_list_the_na_choice_of_the_caller_decides(shape):
    column = _column(*shape)
    assert None not in _kept(column, [0, "0.0"], "in", shape)
    assert None not in _kept(column, [0], "not_in", shape)
    assert sorted(_kept(column, [0], "not_in", shape)) == sorted(_oracle(column, [0], "not_in"))


@pytest.mark.parametrize("op", ["in", "not_in"])
def test_a_value_the_column_cannot_hold_equals_no_row_and_does_not_disturb_the_others(op):
    shape, column = (10, 2), [D("1.00"), D("2.50"), None]
    # 1.005 is finer than the scale, 1e30 is larger than the precision: both are left out, the others still count
    assert sorted(_kept(column, ["1.005", 1, 1e30, "2.5"], op, shape)) == (sorted([D("1.00"), D("2.50")]) if op == "in" else [])
    assert _kept(column, ["1.005", 1e30], op, shape) == ([] if op == "in" else [D("1.00"), D("2.50")])


@pytest.mark.parametrize("op", ["in", "not_in"])
def test_an_empty_list_and_an_empty_column_do_nothing_odd(op):
    assert _kept([D(1), None], [], op, (38, 0)) == ([] if op == "in" else [D(1)])
    assert _kept([], [1.0, "9" * 38], op, (38, 0)) == []


@pytest.mark.parametrize("bad", [["abc"], [1.0, "x1"], [1.0, True], [None], [1.0, float("nan")]])
def test_a_damaged_list_is_refused_in_plain_words_and_builds_no_condition(bad):
    with pytest.raises(FilterValueError):
        filter_condition("x", "in", bad, pl.Decimal(38, 0))


def test_lazy_and_eager_frames_keep_the_same_rows_for_the_case_of_the_review():
    top = "9" * 38
    frame = pl.DataFrame({"x": pl.Series([D(top), D(1), None], dtype=pl.Decimal(38, 0))})
    condition = filter_condition("x", "in", [1.0, top], frame.schema["x"])
    assert frame.lazy().filter(condition).collect()["x"].to_list() == frame.filter(condition)["x"].to_list() == [D(top), D(1)]
