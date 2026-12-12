"""On every shipped recipe, what the navigator and the tube map say equals what the recipe graph says.

Moved from libs/blueprint_arch/tests/test_navigator_on_graph.py (D-0801, M751 point 2a): these tests read the shipped app recipes, data or examples, so they belong to the app and not to the library.
"""
import copy
import glob
import json
import re
from pathlib import Path
import pytest
from utils import portable_names
from utils.recipe_factory import minimal_join, minimal_plot, minimal_recipe, minimal_schema, write_recipe
from utils.recipe_graph import build_graph
from utils.recipe_loader import load_recipe
from blueprint_arch import blueprint_mapper, data_analysis_recipe_navigator as navigator
from blueprint_arch.blueprint_mapper import BlueprintMapper
from blueprint_arch.data_analysis_recipe_navigator import (
    build_lineage_chain, build_schema_registry, build_sibling_map, get_plot_ids_in_group)
from utils.recipe_structure import build_plot_lineage, recipe_structure, recipe_structure_of_file

ROOT = Path(__file__).resolve().parents[2]


SHIPPED = sorted(
    glob.glob(str(ROOT / "testing" / "recipes" / "*.yaml")) + glob.glob(str(ROOT / "testing" / "recipes" / "retest" / "*.yaml"))
    + glob.glob(str(ROOT / "assets" / "gallery_data" / "*" / "data_analysis_recipe.yaml"))
    + glob.glob(str(ROOT / "app" / "tests" / "equality" / "recipes" / "*.yaml")))


SHIPPED = [p for p in SHIPPED if "analysis_groups" in Path(p).read_text(encoding="utf-8", errors="replace")]


def safe(text):
    return portable_names.ascii_token(text, keep_case=True)


def cy(raw):
    return json.loads(BlueprintMapper(raw).generate_cy_elements())


def node_ids(elements):
    return {e["data"]["id"] for e in elements if "source" not in e["data"]}


def edges(elements):
    return {(e["data"]["source"], e["data"]["target"]) for e in elements if "source" in e["data"]}


def test_there_are_shipped_recipes_to_sweep():
    assert len(SHIPPED) >= 40


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_on_every_shipped_recipe_the_navigator_and_the_map_say_what_the_graph_says(path):
    raw, _ = load_recipe(path)
    graph = build_graph(raw)
    structure = recipe_structure_of_file(path)
    assert structure.left_out == () and structure.graph.nodes() == graph.nodes(), "a shipped recipe must be drawn whole"

    ctx = build_sibling_map(path)
    registry = build_schema_registry(path, {})
    for table in graph.collections():
        if graph.node(f"T1:{table}").collection_kind != "join":
            continue
        expected = [graph.node(parent).name for parent in graph.parents(f"T1:{table}")]
        assert registry[table]["ingredients"] == expected
        assert {entry["schema_id"]: entry["ingredients"] for entry in ctx.values() if entry["role"] == "join"}[table] == expected
    for plot in graph.plots():
        assert registry[plot]["target_dataset"] == graph.plot_target(plot)
        steps = build_plot_lineage(plot, path)
        assert steps[-1]["type"] == "plot_spec" and steps[-1]["schema_id"] == plot
        sources = [s["schema_id"] for s in steps if s["type"] == "data_source"]
        assert sources == [graph.node(n).name for n in graph.source_tables(f"T3:{plot}")] or set(sources) == {
            graph.node(n).name for n in graph.source_tables(f"T3:{plot}")}, "the sources of a plot are the graph's source tables"
        assert [s["schema_id"] for s in steps if s["type"] == "join"] == (
            [graph.plot_target(plot)] if graph.node(f"T1:{graph.plot_target(plot)}").collection_kind == "join" else [])
    for group in {e["group_id"] for e in ctx.values() if e.get("group_id")}:
        assert get_plot_ids_in_group(group, path) == [p for p in graph.plots() if registry[p]["group_id"] == group]


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_on_every_shipped_recipe_the_tube_map_has_the_edges_of_the_graph(path):
    from utils.config_loader import ConfigManager
    raw = ConfigManager(path).raw_config
    graph = build_graph(raw)
    elements = cy(raw)
    found_edges, found_nodes = edges(elements), node_ids(elements)
    for plot in graph.plots():
        target = graph.plot_target(plot)
        upstream = {f"{safe(target)}__wrn", safe(target)} & found_nodes
        incoming = {source for source, sink in found_edges if sink == safe(plot)}
        assert incoming and incoming <= upstream, f"plot {plot} must be fed by its table {target}"
    for table in graph.collections():
        if graph.node(f"T1:{table}").collection_kind == "join":
            incoming = [e for e in elements if "source" in e["data"] and e["data"]["target"] == safe(table)]
            assert len(incoming) == len(graph.parents(f"T1:{table}")), f"join {table} must have one edge per ingredient"


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_on_every_shipped_recipe_the_lineage_rail_of_a_join_names_the_tables_the_graph_says_it_reads(path):
    raw, _ = load_recipe(path)
    graph = build_graph(raw)
    ctx = build_sibling_map(path)
    for table in graph.collections():
        if graph.node(f"T1:{table}").collection_kind != "join":
            continue
        rel = next(r for r, e in ctx.items() if e["schema_id"] == table and e["role"] == "join" and e.get("tier") != "tier2")
        chain = build_lineage_chain(rel, ctx)
        shown = list(dict.fromkeys(n["schema_id"] for n in chain if n["role"] == "wrangling"))      # a table with a file and an id entry shows twice
        assert shown == [graph.node(p).name for p in graph.parents(f"T1:{table}")]
        assert any(n["is_active"] and n["schema_id"] == table for n in chain)
