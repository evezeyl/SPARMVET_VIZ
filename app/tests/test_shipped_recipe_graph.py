"""The recipe graph over every shipped recipe.

Moved from libs/utils/tests/test_recipe_graph.py (D-0801, M751 point 2a): these tests read the shipped app recipes, data or examples, so they belong to the app and not to the library.
"""
import glob
from pathlib import Path
import pytest
from utils.recipe_check import check_recipe
from utils.recipe_graph import RecipeGraphError, build_graph
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[2]


SHIPPED = sorted(
    glob.glob(str(ROOT / "testing" / "recipes" / "*.yaml")) + glob.glob(str(ROOT / "testing" / "recipes" / "retest" / "*.yaml"))
    + glob.glob(str(ROOT / "assets" / "gallery_data" / "*" / "data_analysis_recipe.yaml"))
    + glob.glob(str(ROOT / "app" / "tests" / "equality" / "recipes" / "*.yaml")))


def test_there_are_shipped_recipes_to_sweep():
    assert len(SHIPPED) >= 40


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_the_graph_builds_over_every_shipped_recipe_and_every_plot_reaches_a_source_table(path):
    raw, problems = load_recipe(path)
    assert raw, f"{path} loads as no recipe"
    graph = build_graph(raw)
    for plot_id in graph.plots():
        assert graph.source_tables(f"P:{plot_id}"), f"plot {plot_id} reaches no source table"
        assert graph.plot_table(plot_id) in graph.collections()
    position = {n: i for i, n in enumerate(graph.nodes())}
    assert all(position[a] < position[b] for a, b in graph.edges())
    for column_node in graph.nodes():
        info = graph.column_info(column_node)
        assert (info.names is None) == (info.how == "unknown")
