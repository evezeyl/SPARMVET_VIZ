"""The checker, the recipe graph and the declared plan follow `step_complete` (item 514): it adds lines only, so every column keeps its name and type and the marker is a new true/false column.

Without this the checker would stop at the step and say nothing about what comes after it, where a wrong total or a wrong date can be silent.
"""
import copy

import pytest

from utils.declared_plans import declared_plan_book
from utils.recipe_check import check_recipe
from utils.recipe_graph import build_graph

from test_recipe_check import CATALOGS, valid

ACTIONS = {name: {"params": {}} for name in ("step_complete", "polars_sum", "polars_cast", "modif_filter")}
CATALOG = {**CATALOGS, "actions": {**CATALOGS["actions"], **ACTIONS, "polars_with_columns": {"params": {"named_exprs": {"widget": "mapping", "value_widget": "expression", "required": True}}}}}


def complete(marker="added"):
    step = {"action": "step_complete", "columns": ["id", "g"]}
    return step if marker is None else {**step, "new_column": marker}


def recipe(*steps):
    raw = copy.deepcopy(valid())
    raw["data_schemas"]["A"]["input_fields"].update({"g": {"type": "String"}, "n": {"type": "Int32"}})
    raw["data_schemas"]["A"]["tier1"] = {"steps": list(steps)}
    return raw


def codes(*steps):
    return {(p.code, p.path.rsplit(".", 2)[-2]) for p in check_recipe(recipe(*steps), "run", file_stem="r", catalogs=CATALOG).problems}


@pytest.mark.parametrize("code, step", [
    ("ST15", {"action": "polars_sum"}),
    ("ST18", {"action": "polars_cast", "columns": ["g"], "dtype": "Date"}),
    ("ST06", {"action": "polars_with_columns", "named_exprs": {"x": "pl.col('g').cast(pl.Date)"}}),
    ("ST17", {"action": "polars_with_columns", "named_exprs": {"x": "2 ** pl.col('n')"}}),
    ("ST12", {"action": "modif_filter", "column": "n", "op": "gt", "value": "5", "na": "keep"}),
    ("ST12", {"action": "modif_filter", "column": "added", "op": "eq", "value": "no", "na": "keep"}),
])
def test_a_problem_after_the_step_is_still_told(code, step):
    assert code in {c for c, _ in codes(complete(), step)}


def test_a_true_false_condition_on_the_marker_is_accepted():
    assert "ST12" not in {c for c, _ in codes(complete(), {"action": "modif_filter", "column": "added", "op": "eq", "value": False, "na": "keep"})}


@pytest.mark.parametrize("marker, expected", [("added", ("id", "v", "g", "n", "added")), (None, ("id", "v", "g", "n"))])
def test_the_columns_after_the_step_are_the_columns_before_it_and_the_marker(marker, expected):
    raw = recipe(complete(marker))
    graph = build_graph(raw)
    assert graph.columns_of("A") == expected
    plan = declared_plan_book(graph).get("T1:A", 1)
    assert tuple(plan.names) == expected
