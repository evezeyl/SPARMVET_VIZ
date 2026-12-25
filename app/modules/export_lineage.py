"""
@deps
provides: function:lineage_of_recipe, function:lineage_ids_of, lineage_recipe_file
consumes: libs/utils/src/utils/recipe_structure.py (build_plot_lineage, build_place_lineage, recipe_files, RecipeStructure), libs/utils/src/utils/recipe_graph.py (the recipe graph: the one source of the edges)
consumed_by: app/handlers/export_handlers.py (lineage/lineage_graph.json and the Data Lineage diagram of the report), app/tests/test_export_lineage_graph.py
doc: .claude/design/export_specification.md, .claude/knowledge/decision_ledger.md (D-1273: the file keeps its name and shape; D-1425 a plot reads one place)
@end_deps

The nodes and edges of `lineage/lineage_graph.json` and of the Data Lineage diagram of the report (FROM-EXPORT-FIX point 6).

Before: the edges were guessed from the order of the steps of each plot (an ingredient to the first join, the join to the plot), so a named place (a named T2 or T3, the steps for one plot)
stood in `lineage_per_plot` but no edge touched it. Now the edges are the EDGES OF THE RECIPE GRAPH (`utils.recipe_graph`): for every edge (parent, child) between two nodes of the file,
an edge from the node that stands for the parent to the node that stands for the child. A node of the file stands for one or two nodes of the graph:

- a source table `S` is the node `S__data_source` (the data, graph node `DS:S`) and, when the recipe writes its tier 1 steps in a file of its own, `S__wrangling` (graph node `T1:S`); without
  that file `T1:S` is the same node as the data source;
- a join is `J__join`; a named place is `<id>__wrangling`; a plot is `<plot>__plot_spec`.

Every place of the recipe is in the file, also a place that no plot reads (the lineage of such a place is traced as the lineage of a plot, ending at the place), so each place has its parent
and its children as the graph says. The shape of the file does not change (D-1273): `nodes`, `edges`, `plot_ids`, `lineage_per_plot`. No Shiny.
"""
from __future__ import annotations

from pathlib import Path
from typing import Dict, List, Optional, Sequence, Set, Tuple

import yaml

from utils import recipe_tiers
from utils.strict_yaml import dump_plain
from utils.recipe_structure import RecipeStructure, build_place_lineage, build_plot_lineage, recipe_files


def _id_of(step: dict) -> str:
    return f"{step['schema_id']}__{step['type']}"


def _add(nodes: Dict[str, dict], steps: Sequence[dict]) -> List[str]:
    """Put the nodes of a chain of steps in `nodes` (once each) and return their ids in the order of the chain."""
    ids: List[str] = []
    for step in steps:
        node_id = _id_of(step)
        nodes.setdefault(node_id, {"id": node_id, "type": step["type"], "schema_id": step["schema_id"], "label": step["label"], "rel": step.get("rel", "")})
        ids.append(node_id)
    return ids


def lineage_ids_of(graph_node: str, graph, nodes: Dict[str, dict]) -> Tuple[str | None, str | None]:
    """`(entry, exit)`: the id of the node of the file that a graph node enters at and leaves from, or `(None, None)` when the file has no node for it. A source's `T1` is its wrangling node when
    the file has one, else its data source."""
    found = graph.node(graph_node)
    name = found.name
    if found.kind == "DS":
        node_id = f"{name}__data_source"
        return (node_id, node_id) if node_id in nodes else (None, None)
    if found.kind == "T1":
        if found.collection_kind == "join":
            node_id = f"{name}__join"
        else:
            node_id = f"{name}__wrangling" if f"{name}__wrangling" in nodes else f"{name}__data_source"
        return (node_id, node_id) if node_id in nodes else (None, None)
    if found.kind == "P":
        node_id = f"{name}__plot_spec"
        return (node_id, node_id) if node_id in nodes else (None, None)
    node_id = f"{name}__wrangling"      # a named place
    return (node_id, node_id) if node_id in nodes else (None, None)


def lineage_of_recipe(structure: RecipeStructure, recipe_path: str, plot_ids: Sequence[str]) -> Tuple[Dict[str, dict], Set[Tuple[str, str]], Dict[str, List[str]]]:
    """`(nodes {id: node}, edges {(from, to)}, per_plot {plot id: [node ids of its chain]})` of a recipe. A plot with no lineage is not in `per_plot`; a graph the recipe cannot give gives
    nothing (the caller says the lineage could not be made)."""
    nodes: Dict[str, dict] = {}
    per_plot: Dict[str, List[str]] = {}
    graph = structure.graph
    files = recipe_files(recipe_path, structure)      # the file is read once for all plots and places
    for plot_id in plot_ids:
        steps = build_plot_lineage(plot_id, recipe_path, structure, files)
        if steps:
            per_plot[plot_id] = _add(nodes, steps)
    if graph is None:
        return nodes, set(), per_plot
    for node_id in graph.nodes():       # every place of the recipe, also one that no plot reads
        if graph.node(node_id).kind in recipe_tiers.PLACE_KINDS:
            _add(nodes, build_place_lineage(node_id, recipe_path, structure, files))
    edges: Set[Tuple[str, str]] = set()
    for parent, child in graph.edges():
        _, left = lineage_ids_of(parent, graph, nodes)
        right, _ = lineage_ids_of(child, graph, nodes)
        if left and right and left != right:
            edges.add((left, right))
    return nodes, edges, per_plot


def lineage_recipe_file(recipe_path: str, audit_recipe: dict, scratch: Optional[str]) -> str:
    """The recipe file the lineage is read from: the recipe the view ran, or, when the audit made a copy (`audit_recipe` is not empty), the copy written into the folder `scratch`
    (D-1514: a place the audit made is shown in the lineage and exported like a named place). The copy is the resolved recipe, so it holds no `!include`."""
    if not audit_recipe or not scratch:
        return recipe_path
    target = Path(scratch) / Path(recipe_path).name
    target.write_text(dump_plain(audit_recipe, sort_keys=False, allow_unicode=True), encoding="utf-8")
    return str(target)
