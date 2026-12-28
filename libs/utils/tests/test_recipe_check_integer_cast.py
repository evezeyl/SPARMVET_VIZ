"""ST29 (D-0376): the recipe check advises when a column of decimal numbers is made whole numbers, because Polars drops the decimals with no message.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_integer_cast.py -q
"""
import copy

import polars as pl
import pytest

from utils.formula_check import integer_casts
from utils.recipe_check import check_recipe

from test_recipe_check import CATALOGS, valid

ACTIONS = {name: {"params": {key: {"widget": "text"} for key in keys}} for name, keys in (("polars_cast", ("columns", "dtype")), ("polars_select", ("exprs",)), ("polars_rename", ("mapping",)))}
CATALOG = {**CATALOGS, "actions": {**CATALOGS["actions"], **ACTIONS, "polars_with_columns": {"params": {"named_exprs": {"widget": "mapping", "value_widget": "expression", "required": True}}}}}


def advices(steps):
    raw = copy.deepcopy(valid())
    raw["data_schemas"]["A"]["input_fields"].update({"x": {"type": "Float64"}, "y": {"type": "Int64"}})
    raw["data_schemas"]["A"]["tier1"] = {"steps": list(steps)}
    problems = check_recipe(raw, "run", file_stem="r", catalogs=CATALOG).problems
    assert not [p for p in problems if p.severity == "E" and ".A." in p.path], [p.message for p in problems]
    return [p for p in problems if p.code == "ST29"]


def cast(column="x", dtype="Int64"):
    return {"action": "polars_cast", "columns": [column], "dtype": dtype}


def test_a_decimal_column_cast_to_whole_numbers_is_advised_and_never_blocks():
    found = advices([cast()])
    assert len(found) == 1 and found[0].severity == "A" and "'x'" in found[0].message and "2.7 becomes 2" in found[0].message


def test_polars_really_drops_the_decimals_with_no_message():
    assert pl.Series([2.7, -2.7, None]).cast(pl.Int64).to_list() == [2, -2, None]


@pytest.mark.parametrize("dtype", ["Int8", "Int32", "UInt16"])
def test_every_whole_number_type_counts(dtype):
    assert len(advices([cast(dtype=dtype)])) == 1


def test_a_whole_number_column_and_a_cast_to_text_or_decimal_say_nothing():
    assert advices([cast("y", "Int32"), cast("x", "Float32"), cast("x", "String")]) == []


def test_the_two_step_cast_of_a_year_says_nothing():
    assert advices([cast(), cast("x", "String")]) == []
    assert len(advices([cast(), cast("y", "String")])) == 1


def test_the_type_is_followed_through_a_select_a_rename_and_a_cast():
    steps = [{"action": "polars_select", "exprs": ["x", "y"]}, {"action": "polars_rename", "mapping": {"x": "z"}}, cast("z")]
    assert len(advices(steps)) == 1
    assert len(advices([cast("y", "Float64"), cast("y", "Int64")])) == 1


def test_a_formula_that_casts_the_column_is_advised_and_the_label_of_a_year_is_not():
    formula = lambda text: [{"action": "polars_with_columns", "named_exprs": {"made": text}}]
    assert len(advices(formula("pl.col('x').cast(pl.Int64)"))) == 1
    assert advices(formula("pl.col('x').cast(pl.Int64).cast(pl.String)")) == []
    assert advices(formula("pl.col('y').cast(pl.Int32)")) == []


def test_the_columns_a_formula_casts():
    assert integer_casts("pl.col('a').cast(pl.Int64) + pl.col('b').cast(dtype=pl.UInt8)") == ["a", "b"]
    assert integer_casts("(pl.col('a') * 2).cast(pl.Int64)") == []
    assert integer_casts("pl.col('a').cast(pl.Int64).cast(pl.Utf8)") == []
    assert integer_casts("not a formula (") == []
