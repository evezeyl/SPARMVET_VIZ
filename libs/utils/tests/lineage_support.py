"""Helpers shared by the lineage walk tests: the setup of a walk, and an independent count of the places of a recipe (from the recipe text, not
from the graph, so a wrong collapse in the walk cannot hide in the expected value).
"""
from __future__ import annotations

from typing import Any, Dict, List, Mapping, Set, Tuple

import lineage_oracle as oracle

from utils.lineage_records import Start, Walk
from utils.lineage_walk import LineageIndex
from utils.plan_book import PlanBook
from utils.recipe_graph import RecipeGraph, build_graph


TIERS = ("T1", "T2", "T3")                  # the levels most tests ask for: everything but the source tables


def setup(recipe: Mapping[str, Any], tables: Mapping[str, Any]) -> Tuple[RecipeGraph, PlanBook]:
    return build_graph(recipe), oracle.replay(recipe, tables).plans


def run(recipe: Mapping[str, Any], tables: Mapping[str, Any], node: str, column: str, group: str = "join_linked", kind: str = "filter",
        levels: Tuple[str, ...] = TIERS) -> Walk:
    """The walk for the chosen levels, restricted to the places of `group` and the narrower ones (the default shows every group the walk returns)."""
    graph, plans = setup(recipe, tables)
    return LineageIndex(graph, plans).walk(Start(node, column), levels=levels, kind=kind).within(group)


def places(walk: Walk) -> List[str]:
    return [line.place for line in walk.lines]


def ticked(walk: Walk) -> List[str]:
    return [line.place for line in walk.lines if line.state == "tick"]


def independent_places(recipe: Mapping[str, Any]) -> Dict[str, Dict[str, Any]]:
    """The places of a recipe as the owner decided them (D-0346, D-1461), counted from the recipe text: {place: {"last": node, "plots": set of plots below}}.
    A table (schema or join) is always a place at its tier 1; a named T2 or T3 is a place only when it has steps (one without steps is the place before it); a plot is always a
    place, `P:<plot>`. The plots below a place are those whose `from:` chain passes it (a join reads the tier 1 of each of its tables, never their named places)."""
    schemas: Dict[str, Any] = {}
    for section in ("data_schemas", "additional_datasets_schemas"):
        schemas.update(recipe.get(section) or {})
    joins = dict(recipe.get("joins") or {})
    plots: Dict[str, Any] = {}
    for group in (recipe.get("analysis_groups") or {}).values():
        plots.update(group.get("plots") or {})
    tables = {**schemas, **joins}
    named: Dict[str, Tuple[str, str, Any]] = {}          # id -> (node id, the node it reads, place)
    for tid, body in tables.items():
        for name, place in (body.get("tier2") or {}).items():
            named[name] = (f"T2:{name}", f"T1:{tid}", place)
        for name, place in (body.get("tier3") or {}).items():
            named[name] = (f"T3:{name}", f"T2:{place['from']}", place)

    def node_of(name: str) -> str:
        return named[name][0] if name in named else f"T1:{name}"

    def parents(node: str) -> List[str]:
        kind, name = node.split(":", 1)
        if kind == "T1" and name in joins:
            return [f"T1:{i}" for i in joins[name].get("from", [])]
        if kind in ("T2", "T3"):
            return [named[name][1]]
        if kind == "P":
            return [node_of(plots[name]["from"])]
        return []

    def below(node: str) -> Set[str]:
        found: Set[str] = set()
        for pid in plots:
            stack, seen = [f"P:{pid}"], set()
            while stack:
                current = stack.pop()
                if current in seen:
                    continue
                seen.add(current)
                stack.extend(parents(current))
            if node in seen:
                found.add(pid)
        return found

    result: Dict[str, Dict[str, Any]] = {}
    for tid in tables:
        result[f"T1:{tid}"] = {"last": f"T1:{tid}", "plots": below(f"T1:{tid}")}
    for name, (node, _read, place) in named.items():
        if place.get("steps"):
            result[node] = {"last": node, "plots": below(node)}
    for pid in plots:
        result[f"P:{pid}"] = {"last": f"P:{pid}", "plots": {pid}}
    return result
