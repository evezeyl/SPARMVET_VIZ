"""The rule of places on every shipped recipe and the counts of the demo recipe.

Moved from libs/utils/tests/test_rule_of_places.py (D-0801, M751 point 2a): these tests read the shipped app recipes, data or examples, so they belong to the app and not to the library.
"""
import glob
from pathlib import Path
import pytest
from utils.recipe_graph import build_graph, chosen_places_problem, derived_places, places_of
from utils.recipe_graph import below as below_of
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[2]
DEMO = ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"
SHIPPED = sorted(
    glob.glob(str(ROOT / "testing" / "recipes" / "*.yaml")) + glob.glob(str(ROOT / "testing" / "recipes" / "retest" / "*.yaml"))
    + glob.glob(str(ROOT / "assets" / "gallery_data" / "*" / "data_analysis_recipe.yaml"))
    + glob.glob(str(ROOT / "app" / "tests" / "equality" / "recipes" / "*.yaml")))


def _load(path):
    raw, _ = load_recipe(path)
    if not raw:
        pytest.skip("the file holds no recipe")
    return raw


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_the_rule_holds_on_every_shipped_recipe(path):
    graph = build_graph(_load(path))
    ids = graph.places()
    assert not any(graph.node(i).kind == "DS" for i in ids)
    originals = [f"T1:{t}" for t in graph.collections() if graph.node(f"T1:{t}").collection_kind == "schema" and not graph.is_metadata_node(f"T1:{t}")]
    assert chosen_places_problem(graph, originals) is None
    assert not any(graph.is_metadata_node(i) for i in ids)                  # D-0632: the metadata table is never a place
    for place in ids:
        under = graph.below(place)
        assert place not in under
        assert not set(under) & {n for n in graph.lineage_back(place)}      # no cycle: nothing is both above and below
        for other in under:
            if other in ids:
                assert chosen_places_problem(graph, [place, other]), f"{place} with {other} must be refused"
                assert other in graph.derived_places([place])


def test_the_demo_counts_against_the_study():
    """The nodes and places of the demo recipe, counted from the recipe text and again from the graph (the `from:` format: a plot is a node, not a place; tier 2 and tier 3
    are the named places the recipe writes, D-1424, D-1425)."""
    raw = _load(str(DEMO))
    tables = len(raw["data_schemas"]) + len(raw["additional_datasets_schemas"]) + 1       # the data tables, the look-up tables, the metadata
    joins = len(raw["joins"])
    bodies = list(raw["data_schemas"].values()) + list(raw["joins"].values())
    named_t2 = sum(len(b.get("tier2") or {}) for b in bodies)
    named_t3 = sum(len(b.get("tier3") or {}) for b in bodies)
    plots = sum(len(g["plots"]) for g in raw["analysis_groups"].values())
    assert (tables, joins, named_t2, named_t3, plots) == (15, 16, 10, 4, 20)
    graph = build_graph(raw)
    # a source node and a tier 1 per table and per join, the named T2 and T3, a node per plot
    assert len(graph.nodes()) == tables + (tables + joins) + named_t2 + named_t3 + plots == 80
    # the places: a tier 1 per table and join but the metadata (D-0632: it is not an audit place), the named T2 and T3; a source and a plot are no place
    assert len(graph.places()) == (tables + joins - 1) + named_t2 + named_t3 == 44
