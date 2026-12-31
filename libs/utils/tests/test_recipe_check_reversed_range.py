"""Check ST31: a range written the wrong way round (the first value larger than the second) is refused and the step is named (FOR_EVE item 704).

Nothing is turned round; two equal values are a valid range. Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_reversed_range.py -q
"""

# @deps
# consumes: libs/utils/src/utils/filter_values.py (reversed_range), libs/utils/src/utils/recipe_check.py (ST31)
# @end_deps
import datetime as dt

import polars as pl
import pytest

from test_recipe_check import check, valid
from utils.filter_values import reversed_range


def st31(steps, column_type="Int64"):
    raw = valid()
    raw["data_schemas"]["A"]["input_fields"]["n"] = {"type": column_type}
    raw["data_schemas"]["A"]["tier1"]["steps"] = steps
    return [p for p in check(raw).problems if p.code == "ST31"]


def between(low, high, column="n", **extra):
    return {"action": "modif_filter", "column": column, "op": "between", "value": [low, high], "na": "remove", **extra}


@pytest.mark.parametrize("column_type, low, high", [
    ("Int64", 99, 90), ("Float64", 0.5, -0.5), ("Decimal", "0.100000000000000002", "0.100000000000000001"), ("Decimal", 1, "0.5"),
    ("Date", dt.date(2021, 1, 2), dt.date(2020, 1, 1)), ("Datetime", dt.datetime(2020, 1, 1, 12), dt.datetime(2020, 1, 1, 11)),
    ("Datetime", "2020-01-01 00:00:00.000000002", "2020-01-01 00:00:00.000000001"),
    ("Datetime", "2020-01-01 10:00:00+00:00", "2020-01-01 10:30:00+01:00"), ("Time", "10:30:00", "09:00"),
    ("Duration", "2 h", "90 min"),
])
def test_a_reversed_range_is_refused_and_names_the_step(column_type, low, high):
    problems = st31([between(low, high)], column_type)
    assert len(problems) == 1
    p = problems[0]
    assert p.severity == "E" and p.path == "data_schemas.A.tier1.steps[1].value"
    assert "'n'" in p.message and "modif_filter" in p.message and "larger" in p.message and p.fix.startswith("Suggestion:")


@pytest.mark.parametrize("column_type, low, high", [
    ("Int64", 90, 99), ("Int64", 90, 90), ("Date", dt.date(2020, 1, 1), dt.date(2020, 1, 1)), ("Time", "09:00", "10:30:00"),
    ("Duration", "90 min", "2 h"), ("Duration", "60 min", "1 h"),
    ("Datetime", "2020-01-01 10:30:00+01:00", "2020-01-01 10:00:00+00:00"),
])
def test_a_range_in_order_or_with_equal_ends_is_accepted(column_type, low, high):
    assert st31([between(low, high)], column_type) == []


def test_the_range_is_judged_when_the_type_of_the_column_cannot_be_told():
    rename = {"action": "polars_rename", "mapping": {"n": "m"}}
    assert len(st31([rename, between(5, 1, column="m")])) == 1


def test_the_second_step_is_the_one_named():
    assert [p.path for p in st31([between(1, 5), between(5, 1)])] == ["data_schemas.A.tier1.steps[2].value"]


@pytest.mark.parametrize("formula", [
    "pl.col('n').is_between(99, 90)", "pl.col('n').is_between(-1, -5)", "~pl.col('n').is_between(upper_bound=1, lower_bound=2)",
    "pl.col('d').is_between(pl.date(2021, 1, 1), pl.date(2020, 1, 1))", "pl.col('d').is_between(pl.datetime(2020, 1, 1, 12), pl.datetime(2020, 1, 1, 11))",
    "pl.col('d').is_between(pl.time(10), pl.time(9, 30))",
    "pl.col('n').is_between(pl.lit(9), 1, closed='left')",
])
def test_a_reversed_range_in_a_formula_is_refused(formula):
    step = {"action": "polars_with_columns", "exprs": {"inside": formula}}
    problems = st31([step])
    assert len(problems) == 1 and problems[0].path == "data_schemas.A.tier1.steps[1].exprs"
    assert "polars_with_columns" in problems[0].message


@pytest.mark.parametrize("formula", [
    "pl.col('n').is_between(1, 5)", "pl.col('n').is_between(5, 5)", "pl.col('n').is_between(pl.col('a'), 1)",
    "pl.col('n').is_between('2024-02-01', '2024-01-01')", "pl.col('n').is_between('9', '10')", "pl.col('n').is_between('b', 'a')",
    "pl.col('t').is_between(pl.lit('10d'), pl.lit('9h'))", "pl.col('t').is_between(pl.lit('b'), pl.lit('a'))", "pl.col('n').is_between('z', 1)",
])
def test_a_formula_range_in_order_of_columns_or_of_texts_is_accepted(formula):
    assert st31([{"action": "polars_with_columns", "exprs": {"inside": formula}}]) == []


@pytest.mark.parametrize("low, high", [(None, 1), ("abc", "a"), (1, float("nan")), (True, False)])
def test_what_is_not_two_numbers_dates_or_times_is_not_judged(low, high):
    assert reversed_range(low, high) is False


@pytest.mark.parametrize("value", [5, [1], [3, 2, 1], None])
def test_a_value_that_is_no_pair_is_left_to_the_other_checks(value):
    assert st31([{"action": "modif_filter", "column": "n", "op": "between", "value": value, "na": "remove"}]) == []


def test_the_filter_of_the_engine_still_keeps_no_row_for_a_reversed_range():
    """Why the check exists: without it the step runs and silently keeps nothing."""
    from utils.filter_values import filter_condition

    assert pl.DataFrame({"n": [95]}).filter(filter_condition("n", "between", [99, 90], pl.Int64)).height == 0


@pytest.mark.parametrize("formula, row", [
    ("pl.col('n').is_between('2024-02-01', '2024-01-01')", {"n": "2024-01-15", "2024-02-01": "2024-01-01", "2024-01-01": "2024-02-01"}),
    ("pl.col('t').is_between(pl.lit('10d'), pl.lit('9h'))", {"t": "5d"}),
])
def test_the_formulas_let_through_with_texts_do_keep_rows(formula, row):
    """Why they are let through: Polars reads a bare text as a column, and a `pl.lit` text in text order."""
    from utils.formula_check import evaluate_formula

    assert pl.DataFrame([row]).select(evaluate_formula(formula)).to_series().to_list() == [True]
