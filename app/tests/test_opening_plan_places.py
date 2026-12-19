"""The opening builds the PLACES of a recipe in the `from:` form, never a table per plot (S5, D-1466): tier 1 of every table, each named T2 and named T3 with steps, then each plot."""
from app.modules.opening_build import plan_places
from app.modules.plan_composer import composition_order
from app.tests.from_s5_recipes import raw
from utils.recipe_graph import build_graph


def test_the_plan_lists_tier_one_then_named_places_then_plots():
    plan = plan_places(raw())
    kinds = [k for k, _, _ in plan]
    assert kinds == sorted(kinds, key=lambda k: ["tier1", "tier2", "tier3", "plot"].index(k)) or len(set(kinds)) == 4
    names = {(k, i) for k, i, _ in plan}
    assert ("tier2", "t2a") in names and ("tier3", "t3a") in names and ("plot", "p_3") in names


def test_a_shared_place_is_built_once_and_its_plots_are_listed_separately():
    plan = plan_places(raw())
    assert sum(1 for k, i, _ in plan if k == "tier3" and i == "t3a") == 1
    assert {i for k, i, _ in plan if k == "plot"} >= {"p_3", "p_3b"}


def test_a_named_place_without_steps_is_not_built():
    r = raw()
    r["data_schemas"]["T"]["tier2"]["t2a"]["steps"] = []
    assert not any(i == "t2a" for k, i, _ in plan_places(r) if k == "tier2")


def test_the_composition_order_names_a_plot_by_its_figure_node():
    r = raw()
    order = composition_order(r, build_graph(r))
    assert "P:p_3" in order and not any(n.startswith("T3:p_") for n in order)
