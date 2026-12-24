"""Item 418: the recipe check refuses a type step (ST18) and a formula (ST06) that read a date from text without a format.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_text_read_as_date.py -q
"""
import pytest

import utils.recipe_check as recipe_check
from utils.recipe_check import check_recipe

from test_recipe_check import CATALOGS

FIELDS = {"id": {"type": "String"}, "s": {"type": "String"}, "c": {"type": "Categorical"}, "n": {"type": "Int64"}, "d": {"type": "Date", "format": "%Y-%m-%d"}}
WITH_FORMULAS = {**CATALOGS, "actions": {**CATALOGS["actions"], "polars_with_columns": {"params": {"named_exprs": {"widget": "mapping", "value_widget": "expression", "required": True}}}}}


def found(*steps):
    recipe = {"id": "r", "data_schemas": {"A": {"input_fields": FIELDS, "tier1": {"steps": list(steps)}}}}
    return [(p.code, p.path, p.message) for p in check_recipe(recipe, "run", file_stem="r", catalogs=WITH_FORMULAS).problems if "does not guess" in p.message]


def cast(column, dtype):
    return {"action": "polars_cast", "columns": [column], "dtype": dtype}


def made(formula, name="x"):
    return {"action": "polars_with_columns", "named_exprs": {name: formula}}


@pytest.mark.parametrize("column", ["s", "c"])
@pytest.mark.parametrize("dtype", ["Date", "Datetime", "Time"])
def test_a_type_step_on_a_declared_text_column_is_refused(column, dtype):
    [(code, path, message)] = found(cast(column, dtype))
    assert code == "ST18" and path.endswith("tier1.steps[1].dtype") and f"column {column!r}" in message


@pytest.mark.parametrize("step", [cast("d", "Datetime"), cast("n", "Date"), made("pl.col('n').cast(pl.Date)"), made("pl.col('s').str.to_date('%d/%m/%Y')")])
def test_a_date_a_number_and_a_written_format_are_accepted(step):
    assert found(step) == []


def test_a_column_that_became_a_date_may_be_cast_and_one_that_became_text_may_not():
    assert found(cast("n", "Date"), cast("n", "Datetime")) == []
    assert [c for c, _, _ in found(cast("n", "String"), cast("n", "Date"))] == ["ST18"]


@pytest.mark.parametrize("formula", ["pl.col('s').cast(pl.Date)", "pl.col('s').str.to_date()", "pl.lit('1').cast(pl.Time)"])
def test_a_formula_is_refused_once_at_its_step(formula):
    [(code, path, _message)] = found(made(formula))
    assert code == "ST06" and path.endswith("tier1.steps[1].named_exprs")


def test_a_column_that_is_not_known_is_left_to_the_run():
    assert found(made("pl.col('other').cast(pl.Date)")) == []
    assert found(made("pl.col('s').str.strip_chars()", "y"), made("pl.col('y').cast(pl.Date)")) == []


def test_the_check_can_fail(monkeypatch):
    monkeypatch.setattr(recipe_check, "cast_problems", lambda *a, **k: [])
    monkeypatch.setattr(recipe_check, "FORMAT_EXAMPLES", {})
    assert found(cast("s", "Date")) == [] and found(made("pl.col('s').cast(pl.Date)")) == []
