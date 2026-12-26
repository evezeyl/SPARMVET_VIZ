"""Item 418: in a formula or a type step, text becomes a date, date-time or time only with a written format; at the recipe check and at the run.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_text_read_as_date.py -q
"""
import datetime

import polars as pl
import pytest

from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.errors import TransformationError
from utils.formula_check import FormulaError, cast_problems, evaluate_formula, formula_problems

TABLE = pl.DataFrame({"s": ["03/04/2024"], "n": [1], "d": [datetime.date(2024, 4, 3)], "l": [["03/04/2024"]], "c": pl.Series(["24-04-03"], dtype=pl.Categorical)})
SCHEMA = dict(TABLE.schema)


@pytest.mark.parametrize("text", [
    "pl.col('s').str.to_date()", "pl.col('s').str.to_date(None)", "pl.col('s').str.to_datetime()", "pl.col('s').str.to_time()",
    "pl.col('s').str.strptime(pl.Date)", "pl.col('s').str.strptime(pl.Datetime('ms'))", "pl.col('s').str.to_date(format=pl.col('s'))",
    "pl.col('s').str.to_date('%Y')", "pl.col('s').str.strptime(pl.Date, format='')", "pl.when(pl.col('n') > 0).then(pl.col('s').str.to_date())",
    "pl.lit('24-04-03').cast(pl.Date)", "pl.lit('a').str.strip_chars().cast(pl.Datetime)", "pl.col('n').replace_strict({1: '24-04-03'}, return_dtype=pl.Date)",
])
def test_a_formula_that_reads_a_date_from_text_without_a_format_is_refused_without_any_table(text):
    problems = formula_problems(text)
    assert problems and "does not guess how it is written" in problems[0]
    with pytest.raises(FormulaError):
        evaluate_formula(text)


@pytest.mark.parametrize("text", [
    "pl.col('s').str.to_date('%d/%m/%Y')", "pl.col('s').str.to_datetime(format='%d/%m/%Y %H:%M')", "pl.col('s').str.to_time('%H:%M')",
    "pl.col('s').str.strptime(pl.Date, '%d/%m/%Y')", "pl.col('d').cast(pl.Datetime)", "pl.col('n').cast(pl.Date)", "pl.lit(1).cast(pl.Date)",
    "pl.col('d').dt.year()", "pl.col('s').cast(pl.String)", "pl.col('n').replace_strict({1: 2}, return_dtype=pl.Date)",
])
def test_a_written_format_and_a_cast_of_a_date_or_a_number_are_allowed(text):
    assert formula_problems(text) == []


@pytest.mark.parametrize("text", [
    "pl.col('s').cast(pl.Date)", "pl.col('c').cast(pl.Date)", "pl.col('s').str.strip_chars().cast(pl.Datetime)",
    "pl.col('s', 'd').cast(pl.Date)", "pl.col('l').cast(pl.List(pl.Date))", "pl.col('l').list.eval(pl.element().cast(pl.Date))",
])
def test_the_run_refuses_a_cast_of_text_that_the_text_alone_cannot_tell(text):
    assert formula_problems(text) == []
    with pytest.raises(FormulaError, match="does not guess"):
        evaluate_formula(text, SCHEMA)


@pytest.mark.parametrize("text", ["pl.col('d').cast(pl.Datetime)", "pl.col('n').cast(pl.Date)", "pl.col('missing').cast(pl.Date)", "pl.col('d', 'n').cast(pl.Date)"])
def test_the_run_allows_dates_and_numbers_and_leaves_a_missing_column_to_the_engine(text):
    evaluate_formula(text, SCHEMA)


def test_the_check_refuses_only_what_the_known_columns_show():
    assert cast_problems("pl.col('s').cast(pl.Date)", {"s": pl.String}) and not cast_problems("pl.col('s').cast(pl.Date)", {})


def run(action, spec, lf=TABLE.lazy()):
    return AVAILABLE_WRANGLING_ACTIONS[action](lf, {"action": action, **spec})


@pytest.mark.parametrize("column", ["s", "c"])
@pytest.mark.parametrize("dtype", ["Date", "Datetime", "Time"])
def test_the_type_step_refuses_to_read_a_text_column_as_a_date(column, dtype):
    with pytest.raises(TransformationError, match=f"polars_cast of the column '{column}' reads a {dtype} from text") as info:
        run("polars_cast", {"columns": [column], "dtype": dtype}).collect()
    assert "str." in info.value.tip


def test_the_type_step_still_casts_dates_and_numbers():
    assert run("polars_cast", {"columns": ["d"], "dtype": "Datetime"}).collect()["d"].dtype == pl.Datetime
    assert run("polars_cast", {"columns": ["n"], "dtype": "Date"}).collect()["n"].dtype == pl.Date


@pytest.mark.parametrize("action, spec", [
    ("polars_with_columns", {"named_exprs": {"x": "pl.col('s').cast(pl.Date)"}}),
    ("polars_group_by", {"by": ["n"], "maintain_order": True, "named_aggs": {"x": "pl.col('s').cast(pl.Date).max()"}}),
    ("polars_remove", {"predicates": ["pl.col('s').cast(pl.Date) > pl.date(2024, 1, 1)"]}),
])
def test_every_step_with_a_formula_refuses_it_at_the_run(action, spec):
    with pytest.raises(TransformationError, match="does not guess"):
        run(action, spec).collect()


def test_a_join_on_conditions_reads_the_columns_of_both_tables():
    spec = {"right_ingredient": "r", "predicates": ["pl.col('d') >= pl.col('start').cast(pl.Date)"], "__right_df__": pl.LazyFrame({"start": ["2024-01-01"]})}
    with pytest.raises(TransformationError, match="does not guess"):
        run("modif_join_where", spec).collect()


def test_a_written_format_is_read_as_written():
    got = run("polars_with_columns", {"named_exprs": {"x": "pl.col('s').str.to_date('%d/%m/%Y')"}}).collect()
    assert got["x"].to_list() == [datetime.date(2024, 4, 3)]


@pytest.mark.parametrize("pattern", ["^s$", "^[sc]$", "*"])
def test_a_column_pattern_is_resolved_before_the_rule_is_applied(pattern):
    with pytest.raises(TransformationError, match="does not guess"):
        run("polars_cast", {"columns": [pattern], "dtype": "Date"}).collect()


def test_a_column_pattern_cannot_cut_decimals_either():
    with pytest.raises(TransformationError, match="would drop them"):
        run("polars_cast", {"columns": ["^x.*$"], "dtype": "Int64"}, pl.LazyFrame({"x1": [1.9]})).collect()


# The inner values of a list or a struct have their own type: a cast of them is judged by that type (dates and numbers run, text is refused).
INSIDE = pl.DataFrame({"dates": [[datetime.datetime(2024, 4, 3, 10)]], "numbers": [[1, 2]], "texts": [["03/04/2024"]], "v": [1], "st": [{"n": 1, "w": "03/04/2024"}],
                       "nested": [[[1]]], "nested_texts": [[["03/04/2024"]]]})


@pytest.mark.parametrize("text", [
    "pl.col('dates').list.eval(pl.element().cast(pl.Date))",
    "pl.col('numbers').list.eval(pl.element().cast(pl.Date))",
    "pl.col('numbers').list.eval(pl.element().cast(pl.Datetime))",
    "pl.col('numbers').list.eval(pl.col('').cast(pl.Date))",
    "pl.col('nested').list.eval(pl.element().list.eval(pl.element().cast(pl.Date)))",
    "pl.col('v').cumulative_eval(pl.element().first().cast(pl.Date))",
    "pl.col('st').struct.with_fields(pl.field('n').cast(pl.Date))",
])
def test_a_cast_of_inner_dates_or_numbers_runs(text):
    out = INSIDE.lazy().select(evaluate_formula(text, dict(INSIDE.schema))).collect()
    assert "Date" in str(out.dtypes[0])


@pytest.mark.parametrize("text", [
    "pl.col('texts').list.eval(pl.element().cast(pl.Date))",
    "pl.col('texts').list.eval(pl.col('').cast(pl.Date))",
    "pl.col('nested_texts').list.eval(pl.element().list.eval(pl.element().cast(pl.Date)))",
    "pl.col('numbers').list.eval(pl.element().cast(pl.String).cast(pl.Date))",
    "pl.col('st').struct.with_fields(pl.field('w').cast(pl.Date))",
])
def test_a_cast_of_inner_text_is_refused(text):
    with pytest.raises(FormulaError, match="does not guess how it is written"):
        evaluate_formula(text, dict(INSIDE.schema))


def test_the_type_step_to_decimal_is_refused_in_plain_words_that_name_the_ways_that_work():
    with pytest.raises(TransformationError, match="no place to write the number of decimals") as told:
        run("polars_cast", {"columns": ["n"], "dtype": "Decimal"})
    assert "precision and scale" in told.value.tip and "pl.Decimal(10, 2)" in told.value.tip
    assert run("polars_with_columns", {"named_exprs": {"made": "pl.col('n').cast(pl.Decimal(10, 2))"}}).collect()["made"].dtype == pl.Decimal(10, 2)


# `%Y` accepts a two-digit year and reads `24` as the year 24: only the data shows it, so the step refuses at the run (PROVISIONAL, item 418).
def make(formula, *values):
    return AVAILABLE_WRANGLING_ACTIONS["polars_with_columns"](pl.DataFrame({"s": list(values)}).lazy(),
                                                              {"action": "polars_with_columns", "named_exprs": {"made": formula}})


@pytest.mark.parametrize("formula, value", [
    ("pl.col('s').str.to_date('%d/%m/%Y')", "03/04/24"),
    ("pl.col('s').str.to_datetime('%d/%m/%Y %H:%M')", "03/04/24 10:00"),
    ("pl.col('s').str.strptime(pl.Date, '%Y-%m-%d')", "24-04-03"),
    ("pl.col('s').str.to_date('%d/%m/%Y').dt.year()", "03/04/24"),
    ("pl.when(pl.col('s') == 'x').then(None).otherwise(pl.col('s').str.to_date('%F'))", "24-04-03"),
])
def test_a_year_not_written_with_four_digits_is_refused_at_the_run(formula, value):
    with pytest.raises(TransformationError, match="the year is not written with four digits") as told:
        make(formula, value).collect()
    assert repr(value) in str(told.value) and "read as the year 24" in str(told.value) and "0024" in told.value.tip


def test_a_year_written_with_four_digits_and_a_two_digit_branch_that_gives_the_value_are_read():
    assert make("pl.col('s').str.to_date('%d/%m/%Y')", "03/04/2024", "03/04/0024").collect()["made"].to_list() == [datetime.date(2024, 4, 3), datetime.date(24, 4, 3)]
    # each reading gets only the rows written its way: a change of type may not go on past a text it cannot read (FOR_EVE item 558)
    mixed = ("pl.coalesce(pl.when(pl.col('s').str.len_chars() == 8).then(pl.col('s')).str.to_date('%d/%m/%y'), "
             "pl.when(pl.col('s').str.len_chars() == 10).then(pl.col('s')).str.to_date('%d/%m/%Y'))")
    assert make(mixed, "03/04/24", "03/04/2024").collect()["made"].to_list() == [datetime.date(2024, 4, 3)] * 2


@pytest.mark.parametrize("action, spec", [
    ("polars_group_by", {"by": [], "maintain_order": True, "named_aggs": {"made": "pl.col('s').str.to_date('%d/%m/%Y').min()"}}),
    ("polars_remove", {"predicates": ["pl.col('s').str.to_date('%d/%m/%Y') < pl.date(2000, 1, 1)"]}),
])
def test_the_other_steps_with_a_formula_refuse_it_too(action, spec):
    with pytest.raises(TransformationError, match="the year is not written with four digits"):
        run(action, spec, pl.DataFrame({"s": ["03/04/24"]}).lazy())


@pytest.mark.parametrize("formula", [
    "pl.coalesce(pl.col('a').str.to_date('%d/%m/%Y'), pl.col('b').str.to_date('%d/%m/%Y'))",     # the other column is empty on that row
    "pl.coalesce(pl.col('a').str.to_date('%d/%m/%Y'), pl.col('a').str.to_date('%d/%m/%y'))",     # the four-digit format first reads 24 as the year 24
])
def test_a_reading_that_gives_the_year_24_is_refused_whatever_stands_beside_it(formula):
    table = pl.DataFrame({"a": ["03/04/24"], "b": [None]}, schema={"a": pl.String, "b": pl.String}).lazy()
    with pytest.raises(TransformationError, match="read as the year 24"):
        run("polars_with_columns", {"named_exprs": {"made": formula}}, table)


def test_the_advice_for_a_cast_inside_arr_eval_can_be_followed():
    table = pl.DataFrame({"a": [[1, 2]]}, schema={"a": pl.Array(pl.Int64, 2)}).lazy()
    with pytest.raises(TransformationError, match="inside arr.eval") as told:
        run("polars_with_columns", {"named_exprs": {"made": "pl.col('a').arr.eval(pl.element().cast(pl.Date))"}}, table)
    assert "pl.col('x').arr.to_list().list.eval(...)" in str(told.value) + (told.value.tip or "")
    advised = "pl.col('a').arr.to_list().list.eval(pl.element().cast(pl.Date))"
    assert run("polars_with_columns", {"named_exprs": {"made": advised}}, table).collect()["made"].to_list() == [[datetime.date(1970, 1, 2), datetime.date(1970, 1, 3)]]


def test_the_refusal_names_the_value_when_the_first_column_is_empty():
    table = pl.DataFrame({"a": [None], "b": ["03/04/24"]}, schema={"a": pl.String, "b": pl.String}).lazy()
    formula = "pl.coalesce(pl.col('a').str.to_date('%d/%m/%Y'), pl.col('b').str.to_date('%d/%m/%Y'))"
    with pytest.raises(TransformationError, match="read as the year 24") as told:
        run("polars_with_columns", {"named_exprs": {"made": formula}}, table)
    assert "'03/04/24' (read as the year 24)" in str(told.value) and "None" not in str(told.value)


@pytest.mark.parametrize("first", ["", "  "])
def test_the_refusal_does_not_name_the_empty_text_of_another_column(first):
    table = pl.DataFrame({"p": [first], "q": ["01-01-24"]}).lazy()
    formula = "pl.coalesce(pl.when(pl.col('p').str.strip_chars() != '').then(pl.col('p')).str.to_date('%d-%m-%Y'), pl.col('q').str.to_date('%d-%m-%Y'))"
    with pytest.raises(TransformationError, match="read as the year 24") as told:
        run("polars_with_columns", {"named_exprs": {"made": formula}}, table)
    assert "'01-01-24' (read as the year 24)" in str(told.value) and repr(first) not in str(told.value)


def test_the_refusal_quotes_the_text_that_was_read_wrong_not_an_unreadable_one():
    table = pl.DataFrame({"p": ["unknown"], "q": ["01-01-24"]}).lazy()
    formula = "pl.coalesce(pl.when(pl.col('p') != 'unknown').then(pl.col('p')).str.to_date('%d-%m-%Y'), pl.col('q').str.to_date('%d-%m-%Y'))"
    with pytest.raises(TransformationError, match="read as the year 24") as told:
        run("polars_with_columns", {"named_exprs": {"made": formula}}, table)
    assert "'01-01-24'" in str(told.value) and "unknown" not in str(told.value)


def test_when_the_wrong_text_cannot_be_told_the_columns_are_named_and_no_value():
    table = pl.DataFrame({"p": [None], "q": ["01-01-24"]}, schema={"p": pl.String, "q": pl.String}).lazy()
    # the year of the result does not come from a reading call alone: the second call reads with %y and the step turns its year back
    formula = ("pl.coalesce(pl.col('p').str.to_date('%d-%m-%Y'), "
               "pl.col('q').str.to_date('%d-%m-%y').dt.offset_by('-2000y'))")
    with pytest.raises(TransformationError, match="read as the year 24") as told:
        run("polars_with_columns", {"named_exprs": {"made": formula}}, table)
    said = str(told.value)
    assert "the columns 'p', 'q' holds a date read as the year 24" in said and "None" not in said and "01-01-24" not in said
