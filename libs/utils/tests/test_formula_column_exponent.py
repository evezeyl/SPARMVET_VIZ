"""A column, or minus a column, may be the exponent of a power in a recipe formula (decided 2026-12-20, item 284.1).

The usual qPCR formula is `2 ** -pl.col('dCt')`. Exactly `pl.col('<name>')` and minus that are accepted, nothing wider; every other
exponent keeps its refusal and the limits on exponents written out as numbers are unchanged (D-0064). A column known to hold whole
numbers gets the advice ST17 (cast it to decimal numbers first); a cast to a decimal type before the step silences it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_formula_column_exponent.py -q
"""
import copy

import polars as pl
import pytest

from utils.formula_check import evaluate_formula, exponent_columns, formula_problems
from utils.recipe_check import check_recipe
from test_recipe_check import CATALOGS, valid


@pytest.mark.parametrize("formula", ["2 ** pl.col('x')", "2 ** -pl.col('x')", "pl.col('a') ** pl.col('x')", "pl.col('a') ** -pl.col('x')",
                                     "2 ** pl.col('a b')", "(2 ** -pl.col('x')) * 100"])
def test_a_column_or_minus_a_column_is_allowed_as_exponent(formula):
    assert formula_problems(formula) == []


@pytest.mark.parametrize("formula", [
    "2 ** (pl.col('a') + pl.col('b'))",   # a formula of columns
    "2 ** pl.col('a').abs()",             # a method on the column
    "2 ** pl.col('^a.*$')",               # a pattern
    "2 ** pl.col('*')",                   # every column
    "2 ** pl.col('a', 'b')",              # several names
    "2 ** pl.col(['a', 'b'])",            # a list of names
    "2 ** pl.lit(3)",                     # a literal made with pl.lit
    "2 ** +pl.col('a')",                  # a plus sign is not accepted
    "2 ** --pl.col('a')",                 # a sign of a sign
    "2 ** pl.col('')",                    # an empty name
    "2 ** pl.col()",                      # no name
    "2 ** pl.exclude('a')",               # not pl.col
    "10 ** 10 ** 9",                      # a power written out as exponent
    "pl.col('a') ** 101",                 # a number above the limit
    "pl.col('a') ** pl.col('b') ** 2",    # a power as exponent
])
def test_every_other_exponent_is_still_refused_and_the_words_name_the_allowed_forms(formula):
    problems = formula_problems(formula)
    assert problems, formula
    assert "written out, from -100 to 100" in problems[0] and "pl.col('name')" in problems[0], problems


def test_empty_and_damaged_input_gives_no_exponent_column():
    assert exponent_columns("") == [] and exponent_columns(None) == [] and exponent_columns("2 ** (") == []
    assert exponent_columns("pl.col('x') * 2") == []
    assert exponent_columns("2 ** 3") == [] and exponent_columns("2 ** (pl.col('a') + 1)") == []
    assert exponent_columns("2 ** -pl.col('x') + 3 ** pl.col('y') + 2 ** pl.col('x')") == ["x", "y"]


def test_the_qpcr_formula_gives_the_values_of_plain_python_and_a_missing_value_stays_missing():
    values = [1.5, -2.0, 0.0, None, 10.0]
    frame = pl.DataFrame({"dCt": values})
    built = frame.with_columns(fold=evaluate_formula("2 ** -pl.col('dCt')"))["fold"].to_list()
    expected = [None if v is None else 2 ** -v for v in values]
    assert built[3] is None and expected[3] is None
    for got, want in zip(built, expected):
        assert (got is None and want is None) or got == pytest.approx(want, rel=1e-12), (built, expected)
    positive = frame.with_columns(fold=evaluate_formula("2 ** pl.col('dCt')"))["fold"].to_list()
    assert positive[3] is None and positive[0] == pytest.approx(2 ** 1.5)


def test_a_very_large_result_of_a_decimal_column_is_infinite_and_not_a_wrong_number():
    built = pl.DataFrame({"x": [5000.0]}).with_columns(r=evaluate_formula("2 ** pl.col('x')"))["r"].to_list()
    assert built == [float("inf")]


# ---- ST17: the advice for a column known to hold whole numbers --------------------------------------------------------
CATALOG = {**CATALOGS, "actions": {**CATALOGS["actions"], **{
    "polars_with_columns": {"params": {"named_exprs": {"widget": "mapping", "value_widget": "expression"}}},
    "polars_cast": {"params": {}}, "polars_select": {"params": {}}, "polars_filter": {"params": {}}}}}
FORMULA = {"action": "polars_with_columns", "named_exprs": {"fold": "2 ** -pl.col('n')"}}


def recipe(steps, kind="Int64"):
    raw = copy.deepcopy(valid())
    raw["data_schemas"]["A"]["input_fields"]["n"] = {"type": kind}
    raw["data_schemas"]["A"]["tier1"] = {"steps": steps}
    return raw


def advice(steps, kind="Int64"):
    return [p for p in check_recipe(recipe(steps, kind), "run", catalogs=CATALOG).advices if p.code == "ST17"]


@pytest.mark.parametrize("kind", ["Int8", "Int32", "Int64", "UInt32", "UInt64"])
def test_a_whole_number_exponent_column_gets_the_advice(kind):
    found = advice([FORMULA], kind)
    assert len(found) == 1 and found[0].severity == "A"
    assert "'n'" in found[0].message and kind in found[0].message and "wrap around" in found[0].message
    assert "Float64" in found[0].fix and found[0].fix.startswith("Suggestion: ")


@pytest.mark.parametrize("kind", ["Float64", "Float32", "String"])
def test_a_decimal_or_other_type_gets_none(kind):
    assert advice([FORMULA], kind) == []


def test_a_cast_to_decimal_before_the_step_silences_it_and_a_cast_to_whole_brings_it_back():
    assert advice([{"action": "polars_cast", "columns": ["n"], "dtype": "Float64"}, FORMULA]) == []
    assert len(advice([{"action": "polars_cast", "columns": ["n"], "dtype": "Int32"}, FORMULA], "Float64")) == 1


def test_a_type_that_is_not_known_gives_no_advice_and_no_guess():
    assert advice([{"action": "polars_select"}, FORMULA]) == []   # a step that may change the columns ends the check
    made = {"action": "polars_with_columns", "named_exprs": {"n": "pl.col('n') * 2"}}
    assert advice([made, FORMULA]) == []                          # the column was made by a formula: its type is not known
    assert advice([{"action": "polars_with_columns", "named_exprs": {"fold": "2 ** -pl.col('other')"}}]) == []   # not declared
    assert advice([]) == []                                       # nothing to do


def test_a_formula_without_a_column_exponent_gets_none_and_the_advice_never_blocks():
    plain = {"action": "polars_with_columns", "named_exprs": {"d": "pl.col('n') ** 2"}}
    assert advice([plain]) == []
    result = check_recipe(recipe([FORMULA]), "run", catalogs=CATALOG)
    assert "ST17" not in [p.code for p in result.errors] and "ST06" not in [p.code for p in result.errors]


def test_it_is_shown_to_the_author():
    from app.shared.gate import SHOWN_ADVICES
    assert "ST17" in SHOWN_ADVICES
