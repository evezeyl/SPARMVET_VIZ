"""D-1222: `factory_id` (the ADR-083 shorthand) is refused by the recipe check, wherever a recipe can hold it.

The coherence script that named it is removed; the checker is the one mechanism. `factory_id` is refused as an unknown key (P01) at the plot entry and in a layer;
a place the checker would not refuse is a finding to report, not a rule to add.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_factory_id.py -q
"""
import copy

from utils.recipe_check import check_recipe
from test_recipe_check import CATALOGS, valid


def plot_of(raw):
    return raw["analysis_groups"]["g"]["plots"]["p"]


def problems(raw):
    return check_recipe(raw, "run", catalogs=CATALOGS).problems


def test_the_valid_recipe_has_no_factory_id_problem():
    assert not [p for p in problems(copy.deepcopy(valid())) if "factory_id" in (p.message + p.path)]


def test_factory_id_in_a_plot_entry_is_refused():
    raw = copy.deepcopy(valid())
    plot_of(raw)["factory_id"] = "bar_logic"
    found = [p for p in problems(raw) if p.severity == "E" and "factory_id" in (p.message + p.path)]
    assert found, [(p.code, p.path, p.message) for p in problems(raw)]


def test_factory_id_in_a_layer_is_refused():
    raw = copy.deepcopy(valid())
    layers = plot_of(raw).setdefault("layers", [])
    layers.append({"name": "plotnine_geom_bar", "factory_id": "bar_logic"})
    found = [p for p in problems(raw) if p.severity == "E" and "factory_id" in (p.message + p.path)]
    assert found, [(p.code, p.path, p.message) for p in problems(raw)]
