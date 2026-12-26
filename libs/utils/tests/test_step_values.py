"""Item 660 (question 111): a step writes no formula text into cells and no value of another type than the column; the check says so before the run."""
import datetime as dt

import polars as pl
import pytest

from utils.step_values import column_value_problems, formula_text_problems, is_formula_text, value_type_problem

DATE, MOMENT = dt.date(2020, 1, 31), dt.datetime(2020, 1, 31, 13)


@pytest.mark.parametrize("text", ["pl.col('b')", "pl.col('a') + pl.col('b')", "pl.lit(0)", " pl.col('b').fill_null(1) ", "pl.when(pl.col('a') > 1).then(1)"])
def test_a_formula_written_as_text_is_seen(text):
    assert is_formula_text(text)


@pytest.mark.parametrize("text", ["no hit", "pl. ", "see pl. 4 of the guide", "Plot pl.col in the text", "pl.col", "Pl.(x)", "apl.col('b')", "pl", "", "None of the 11 preselected genes", "col('b')", None, 3])
def test_words_are_not_a_formula(text):
    assert not is_formula_text(text)


def test_every_value_argument_is_judged_and_named():
    assert [p[0] for p in formula_text_problems({"action": "polars_str_replace_all", "pattern": "pl.col('a')", "value": "pl.col('b')"})] == ["pattern", "value"]
    assert [p[0] for p in formula_text_problems({"action": "modif_filter", "value": ["x", "pl.col('b')"]})] == ["value"]
    assert not formula_text_problems({"action": "polars_with_columns", "named_exprs": {"x": "pl.col('b')"}})


# (dtype, the values that fit, the values that are refused)
TABLE = [
    (pl.String, ["0", "text", 0, 1.5, True, DATE], []),
    (pl.Null, ["0", 0, 1.5, True, DATE], []),
    (pl.Categorical, ["0", "text"], [0, 1.5, True, DATE]),
    (pl.Enum(["a", "b"]), ["a", "b"], ["zz", "0", 0, True]),
    (pl.Int64, [0, -3, 2**62], ["0", 0.0, 0.5, float("nan"), True, DATE, 2**70, "x"]),
    (pl.Int8, [127, -128], [128, 1000]),
    (pl.UInt32, [0, 7], [-1]),
    (pl.Float64, [0, 0.5, float("nan"), float("inf")], ["0", "0.5", True, DATE]),
    (pl.Decimal(10, 2), [0, 7], [0.5, "1", True]),
    (pl.Boolean, [True, False], [0, 1, "true", DATE]),
    (pl.Date, [DATE], [MOMENT, "2020-01-31", 0, True]),
    (pl.Datetime, [DATE, MOMENT], ["2020-01-31", 0]),
    (pl.Time, [], ["12:00", 0]),
    (pl.Duration, [], ["1d", 0]),
    (pl.List(pl.Int64), ["x", 0], []),
]


@pytest.mark.parametrize("dtype,fits,refused", TABLE, ids=[str(row[0]) for row in TABLE])
def test_the_table_of_types(dtype, fits, refused):
    assert [v for v in fits if value_type_problem(v, dtype)] == []
    assert [v for v in refused if not value_type_problem(v, dtype)] == []


def test_the_words_say_what_to_write():
    what, fix = value_type_problem("0", pl.Int64)
    assert "the text '0'" in what and "without quotation marks" in fix and "polars_with_columns" in fix and "polars_cast to String" in fix
    assert "one of its categories: a, b" in value_type_problem("zz", pl.Enum(["a", "b"]))[1]


def test_a_step_names_its_column_and_takes_patterns():
    step = {"action": "polars_fill_null", "columns": ["^n.*$"], "value": "0"}
    types = {"name": pl.String, "n_1": pl.Int64}
    (param, what, _fix), = column_value_problems(step, types, list(types))
    assert param == "value" and "'n_1'" in what
    assert column_value_problems({"action": "polars_fill_null", "columns": ["name"], "value": "0"}, types, list(types)) == []
    assert column_value_problems({"action": "polars_fill_null", "columns": ["unknown"], "value": "0"}, types, list(types)) == []
    assert column_value_problems({"action": "polars_fill_null", "columns": ["n_1"], "strategy": "zero"}, types, list(types)) == []


@pytest.mark.parametrize("action", [{"a": 1}, ["polars_shift"], None, 3])
def test_an_action_that_is_not_a_name_is_left_to_the_step_check(action):
    assert column_value_problems({"action": action, "columns": ["n"], "value": "0"}, {"n": pl.Int64}, ["n"]) == []
    assert formula_text_problems({"action": action, "value": "pl.lit(1)"}) == []
