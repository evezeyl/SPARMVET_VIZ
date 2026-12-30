"""ST30 (D-0278, D-0279): the recipe check advises when a recipe asks for a quantile and does not say which interpolation, because Polars then
takes one of the values ('nearest') and not the linear interpolation that numpy and pandas use.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_quantile.py -q
"""
import copy

import polars as pl
import pytest

from utils.formula_check import quantiles_without_interpolation
from utils.recipe_check import check_recipe

from test_recipe_check import CATALOGS, valid

ACTIONS = {
    "polars_quantile": {"params": {"quantile": {"widget": "number"}, "interpolation": {"widget": "text"}}},
    "polars_describe": {"params": {"percentiles": {"widget": "list"}, "interpolation": {"widget": "text"}}},
    "polars_with_columns": {"params": {"named_exprs": {"widget": "mapping", "value_widget": "expression"}}},
    "polars_group_by": {"params": {"by": {"widget": "text"}, "named_aggs": {"widget": "mapping", "value_widget": "expression"}}},
}
CATALOG = {**CATALOGS, "actions": {**CATALOGS["actions"], **ACTIONS}}


def advices(*steps):
    raw = copy.deepcopy(valid())
    raw["data_schemas"]["A"]["input_fields"].update({"x": {"type": "Float64"}})
    raw["data_schemas"]["A"]["tier1"] = {"steps": list(steps)}
    problems = check_recipe(raw, "run", file_stem="r", catalogs=CATALOG).problems
    assert not [p for p in problems if p.severity == "E" and ".A." in p.path], [p.message for p in problems]
    return [p for p in problems if p.code == "ST30"]


def formula(text):
    return {"action": "polars_with_columns", "named_exprs": {"made": text}}


def test_polars_really_takes_a_value_of_the_list_when_nothing_is_written():
    values = pl.DataFrame({"x": [1, 2, 3, 4, 5, 6]})
    assert values.quantile(0.25).item() == 2.0
    assert values.quantile(0.25, interpolation="linear").item() == 2.25
    assert values.select(pl.col("x").quantile(0.25)).item() == 2.0


def test_the_quantile_action_without_interpolation_is_advised_and_never_blocks():
    found = advices({"action": "polars_quantile", "quantile": 0.25})
    assert len(found) == 1 and found[0].severity == "A"
    assert found[0].path.endswith("tier1.steps[1]")
    assert "2.25" in found[0].message and "interpolation: linear" in found[0].fix and "interpolation: nearest" in found[0].fix


@pytest.mark.parametrize("interpolation", ["linear", "nearest", "lower", "higher", "midpoint"])
def test_a_written_interpolation_says_nothing(interpolation):
    assert advices({"action": "polars_quantile", "quantile": 0.25, "interpolation": interpolation}) == []
    assert advices({"action": "polars_describe", "interpolation": interpolation}) == []
    assert advices(formula(f"pl.col('x').quantile(0.25, interpolation='{interpolation}')")) == []
    assert advices(formula(f"pl.col('x').quantile(0.25, '{interpolation}')")) == []


def test_an_interpolation_written_empty_is_not_a_choice():
    assert len(advices({"action": "polars_quantile", "quantile": 0.25, "interpolation": None})) == 1


def test_describe_computes_percentiles_unless_the_list_is_empty():
    assert len(advices({"action": "polars_describe"})) == 1
    assert len(advices({"action": "polars_describe", "percentiles": [0.1]})) == 1
    assert advices({"action": "polars_describe", "percentiles": []}) == []
    # the action drops a parameter written empty (null), so Polars computes its own 25, 50 and 75 %
    assert len(advices({"action": "polars_describe", "percentiles": None})) == 1
    assert "50%" in pl.DataFrame({"x": [1.0]}).describe()["statistic"].to_list()
    assert "percentile" not in pl.DataFrame({"x": [1.0]}).describe(percentiles=[])["statistic"].to_list()


@pytest.mark.parametrize("text", [
    "pl.col('x').quantile(0.5)",
    "pl.col('x').quantile(quantile=0.5)",
    "pl.quantile('x', 0.5)",
    "pl.col('x').rolling_quantile(0.5, window_size=3)",
    "pl.col('x').rolling_quantile_by('x', '2i', quantile=0.5)",
    "pl.col('x').quantile(0.5) - pl.col('x').quantile(0.25, 'linear')",
    "pl.col('x').quantile(0.5).over('x')",
    "pl.when(pl.col('x') > pl.col('x').quantile(0.9)).then(1).otherwise(0)",
    "pl.col('x').implode().list.eval(pl.element().quantile(0.5))",
])
def test_every_form_in_a_formula_is_advised_and_named_at_its_parameter(text):
    found = advices(formula(text))
    assert len(found) == 1 and found[0].severity == "A" and found[0].path.endswith("steps[1].named_exprs")
    assert "quantile" in found[0].message


def test_the_formulas_of_a_group_by_are_read():
    step = {"action": "polars_group_by", "by": "x", "named_aggs": {"q": "pl.col('x').quantile(0.25)", "r": "pl.col('x').quantile(0.75)"}}
    assert len(advices(step)) == 2


def test_a_recipe_with_several_is_told_each_one():
    found = advices({"action": "polars_quantile", "quantile": 0.25}, {"action": "polars_describe"}, formula("pl.col('x').quantile(0.5)"))
    assert [p.path.split(".steps")[1] for p in found] == ["[1]", "[2]", "[3].named_exprs"]


def test_the_calls_a_formula_leaves_open():
    assert quantiles_without_interpolation("pl.col('a').quantile(0.5) + pl.col('b').rolling_quantile(0.5)") == ["quantile", "rolling_quantile"]
    assert quantiles_without_interpolation("pl.quantile('a', 0.5, 'linear')") == []
    assert quantiles_without_interpolation("pl.col('a').rolling_quantile(0.5, 'linear', window_size=3)") == []
    assert quantiles_without_interpolation("pl.col('a').median() + pl.col('a').qcut(4)") == []
    assert quantiles_without_interpolation("pl.col('quantile')") == []
    assert quantiles_without_interpolation("not a formula (") == []
    assert quantiles_without_interpolation(None) == []
