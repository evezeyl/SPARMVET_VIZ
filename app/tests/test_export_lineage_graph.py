"""`lineage/lineage_graph.json` and the Data Lineage diagram follow the recipe graph (FROM-EXPORT-FIX point 6; D-1273: the file keeps its name and shape).

Before the fix a named place (a named T2 or T3, the steps for one plot) stood in `lineage_per_plot` but no edge touched it: the edges were guessed from the order of the steps of a plot.
Now every place of the recipe, also a place that no plot reads, has its parents and its children in the file, equal to the recipe graph (`utils.recipe_graph`). Proved on the shipped demo
recipe (ST22), on a recipe with named places and on a recipe that holds a place made for one plot (PS), and through the real download.

The test states the mapping on its own (not by the code under test): `DS:S` is `S__data_source`, `T1:S` of a source is `S__wrangling` when the recipe writes that file, else the data source, a
join is `J__join`, a named place `<id>__wrangling`, a plot `<plot>__plot_spec`.

Mutation index (each seen failing): MUTATION L1 `lineage_of_recipe` returns no edge that touches a named place (the old form); MUTATION L2 the places that no plot reads are left out (a place has no
children in the file); MUTATION L3 the edges are those of the old guess (an ingredient to the first join, the join to the plot).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_lineage_graph.py -q
"""
import io
import json
import zipfile
from pathlib import Path

import pytest
import yaml

from app.modules.export_lineage import lineage_of_recipe
from app.modules.lineage_diagrams import diagrams_for
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_audited_tables import _fresh_cache, step, world_of  # noqa: F401 (the fixture is used by name)
from app.tests.test_export_download_path import _download_function, _run
from utils.audit_copy import add_step_for_plot, start_audit
from utils.recipe_graph import build_graph
from utils.recipe_structure import recipe_structure_of_file

PROJECT = Path(__file__).resolve().parents[2]
ST22 = PROJECT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"


def standing_for(graph, node_id, nodes):
    """The node of the file that stands for a graph node (None: no node)."""
    found = graph.node(node_id)
    if found.kind == "DS":
        return f"{found.name}__data_source"
    if found.kind == "T1":
        if found.collection_kind == "join":
            return f"{found.name}__join"
        return f"{found.name}__wrangling" if f"{found.name}__wrangling" in nodes else f"{found.name}__data_source"
    if found.kind == "P":
        return f"{found.name}__plot_spec"
    return f"{found.name}__wrangling"


def expected_edges(graph, nodes):
    found = set()
    for parent, child in graph.edges():
        left, right = standing_for(graph, parent, nodes), standing_for(graph, child, nodes)
        if left != right:
            found.add((left, right))
    return found


def check_against_the_graph(path):
    structure = recipe_structure_of_file(str(path))
    graph = structure.graph
    plots = graph.plots()
    nodes, edges, per_plot = lineage_of_recipe(structure, str(path), plots)
    # every place and every plot of the recipe is a node of the file
    for node_id in graph.nodes():
        assert standing_for(graph, node_id, nodes) in nodes, f"{node_id} has no node in the file"
    # the edges ARE the edges of the recipe graph (a node of the file that stands for two graph nodes has no edge between them)
    assert edges == expected_edges(graph, nodes)
    # a place has its parents and its children: read both from the file for every named place
    for node_id in graph.nodes():
        if graph.node(node_id).kind in ("T2", "T3", "PS"):
            mine = standing_for(graph, node_id, nodes)
            assert {f for f, t in edges if t == mine} == {standing_for(graph, p, nodes) for p in graph.parents(node_id)}, f"parents of {node_id}"
            assert {t for f, t in edges if f == mine} == {standing_for(graph, c, nodes) for c in graph.children(node_id)}, f"children of {node_id}"
    for plot_id, ids in per_plot.items():
        assert all(i in nodes for i in ids)
    return nodes, edges, per_plot, graph


def test_the_edges_of_the_shipped_demo_recipe_are_the_edges_of_the_recipe_graph():
    nodes, edges, per_plot, graph = check_against_the_graph(ST22)
    assert len(edges) > 20 and len(per_plot) > 5, "an empty comparison proves nothing"
    assert any(n["type"] == "join" for n in nodes.values())


def test_a_place_that_no_plot_reads_has_its_node_and_its_edges(tmp_path):
    world = world_of(tmp_path, False)
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    text = path.read_text()
    marker = "analysis_groups:"
    # a table nobody reads and a named place on it: two places no plot reads
    extra = ("  U:\n    from: [T]\n    tier1: {steps: []}\n    tier2:\n      u_t2: {ui_label: Unread, from: U, steps: [{action: modif_filter, column: score, op: ge, value: 1, na: remove}]}\n")
    path.write_text(text.replace(marker, extra + marker, 1))
    nodes, edges, per_plot, graph = check_against_the_graph(path)
    assert "u_t2__wrangling" in nodes and "U__join" in nodes
    assert ("U__join", "u_t2__wrangling") in edges and ("T__wrangling", "U__join") in edges
    assert not any("u_t2" in ids for ids in per_plot.values()), "no plot reads it"


def test_a_recipe_with_a_place_made_for_one_plot_is_drawn_with_it(tmp_path):
    world = world_of(tmp_path, True)         # the named T3 is shared by two plots: an audit step for one plot makes the place PS
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    raw = yaml.safe_load(path.read_text())
    audit = start_audit(raw, "abcd1234")
    add_step_for_plot(audit, "p_steps", {"action": "modif_filter", "column": "score", "op": "ge", "value": 2, "na": "remove"}, "a reason")
    copy = tmp_path / "with_ps.yaml"
    copy.write_text(yaml.safe_dump(audit.recipe, sort_keys=False))
    graph = build_graph(audit.recipe)
    assert any(graph.node(n).kind == "PS" for n in graph.nodes()), "the recipe holds a place made for one plot"
    nodes, edges, per_plot, _ = check_against_the_graph(copy)
    ps = next(graph.node(n).name for n in graph.nodes() if graph.node(n).kind == "PS")
    assert f"{ps}__wrangling" in nodes and any(t == f"{ps}__wrangling" for _, t in edges) and any(f == f"{ps}__wrangling" for f, _ in edges)


def test_the_exported_file_and_the_diagram_hold_the_edges_of_the_named_places(tmp_path, monkeypatch):
    world = world_of(tmp_path, False)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, [])))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    member = next(n for n in archive.namelist() if n.endswith("lineage/lineage_graph.json"))
    payload = json.loads(archive.read(member))
    assert set(payload) >= {"nodes", "edges", "plot_ids", "lineage_per_plot", "description"}, "the shape of the file is kept (D-1273)"
    edges = {(e["from"], e["to"]) for e in payload["edges"]}
    assert ("C__join", "c_t2__wrangling") in edges and ("c_t2__wrangling", "p_steps_t3__wrangling") in edges, "the named places have their parent and their child"
    assert ("p_steps_t3__wrangling", "p_steps__plot_spec") in edges and ("c_t2__wrangling", "p_plain__plot_spec") in edges
    nodes = {n["id"]: n for n in payload["nodes"]}
    diagram = diagrams_for(nodes, edges, payload["lineage_per_plot"], [("G", payload["plot_ids"])], lambda text: text)[0].mermaid
    assert diagram.count("-->") >= 6 and "c_t2" in diagram


# -------------------------------------------------------------------------------------------------- the places the audit made (D-1514; the review's F3a)
def _exported_lineage(tmp_path, monkeypatch, nodes, shared=False):
    world = world_of(tmp_path, shared)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    member = next(n for n in archive.namelist() if n.endswith("lineage/lineage_graph.json"))
    return archive, json.loads(archive.read(member))


def test_a_place_the_audit_made_for_one_plot_is_in_the_exported_lineage_with_its_edge_to_its_plot(tmp_path, monkeypatch):
    """The REAL export (no hand-made audit recipe). Before: the table file of the place was in the zip, the node and the edge were not (the lineage was read from the original recipe)."""
    archive, payload = _exported_lineage(tmp_path, monkeypatch, [step("T2:c_t2", op="ne", value=4, reason="one plot only", for_plot="p_plain")])
    assert any("audit_for_p_plain" in n for n in archive.namelist()), "the table of the place is exported"
    nodes = {n["id"] for n in payload["nodes"]}
    assert "audit_for_p_plain__wrangling" in nodes, sorted(nodes)
    edges = {(e["from"], e["to"]) for e in payload["edges"]}
    assert ("c_t2__wrangling", "audit_for_p_plain__wrangling") in edges and ("audit_for_p_plain__wrangling", "p_plain__plot_spec") in edges, sorted(edges)
    assert ("c_t2__wrangling", "p_plain__plot_spec") not in edges, "the plot reads the audit's place, as the audit recipe has it"
    assert "audit_for_p_plain__wrangling" in payload["lineage_per_plot"]["p_plain"]


def test_without_audit_steps_the_exported_lineage_is_the_one_of_the_recipe(tmp_path, monkeypatch):
    _, payload = _exported_lineage(tmp_path, monkeypatch, [])
    assert not any("audit_for" in n["id"] for n in payload["nodes"])
    edges = {(e["from"], e["to"]) for e in payload["edges"]}
    assert ("c_t2__wrangling", "p_plain__plot_spec") in edges


def test_a_place_the_audit_made_at_a_shared_named_t3_is_in_the_exported_lineage_too(tmp_path, monkeypatch):
    _, payload = _exported_lineage(tmp_path, monkeypatch, [step("T3:p_steps_t3", op="ne", value=4, reason="one plot only", for_plot="p_steps")], shared=True)
    nodes = {n["id"] for n in payload["nodes"]}
    assert "audit_for_p_steps__wrangling" in nodes, sorted(nodes)
    edges = {(e["from"], e["to"]) for e in payload["edges"]}
    assert ("audit_for_p_steps__wrangling", "p_steps__plot_spec") in edges, sorted(edges)
