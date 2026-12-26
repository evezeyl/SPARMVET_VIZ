"""The ONE name of a place in text a person reads, the form of HOME's screen (D-1704, D-1766): "T1: <table>", "T2: <ui_label> (of <table>)", "T3: <ui_label> (of <table>)".

The screen of HOME and every message (trial panel, step cards, refusals, the audit log, the export, build errors) ask this function, so two names for one place cannot drift apart.
A node id (`T2:one_row`) stays the machine value: keys, session files and recipe text hold ids, never these words.

Rules (words PROVISIONAL): a table is named by its shown name (`display_names.shown_names`, which already tells two equal names apart); a named place by its `ui_label`, else its id, and
then the table it belongs to, "(of <table id>)", as HOME's lineage list writes it; when two named places of one tier of one table have the same label the id is added
("T2: One per sample (c_t2) (of C)", for a place the audit made the plot's id); the place "steps for this plot" says its plot. `table=False` leaves the table out: for a screen text that
stands inside its table (the data choice, a badge).
A node the recipe does not have, or one that is not a place (a plot `P:`, a source file), is returned as its id, never as another place.

# @deps
# provides: function:place_name, function:place_namer
# consumes: libs/utils/src/utils/display_names.py (shown_names, shown_name), libs/utils/src/utils/recipe_tiers.py (collection_bodies_in_order, named_place_index), libs/utils/src/utils/audit_place_id.py
# consumed_by: app/modules/place_path.py, app/shared/build.py, app/modules/ (audit_places, audit_run, audit_trial, audit_log_use, orchestrator, export_places, session_manager, template_notice), app/shared/opening_build.py, app/handlers/, libs/utils/src/utils/key_drop.py, libs/utils/src/utils/audit_copy.py
# @end_deps
"""
from __future__ import annotations

from typing import Any, Callable, Optional

from utils import display_names, recipe_tiers
from utils.audit_place_id import is_audit_place_id, plot_of_audit_place

_TIERS_OF_NAMED = {"T2": "tier2", "T3": "tier3", recipe_tiers.PLOT_STEPS: "tier3"}


def place_name(raw: Any, node_id: str, graph: Any = None, table: bool = True) -> str:
    """The name of the place `node_id` in the recipe `raw`. `graph` (a `RecipeGraph`), when given, also holds the places the audit made, which `raw` may not. "" for an empty id."""
    if not node_id:
        return ""
    node_id = str(node_id)
    kind, _, name = node_id.partition(":")
    held_by_graph = graph is not None and graph.has_node(node_id)
    if kind == "T1" and name:
        if not held_by_graph and name not in recipe_tiers.collection_bodies_in_order(raw):
            return node_id
        return f"T1: {display_names.shown_name(display_names.shown_names(raw), display_names.TABLE, name)}"
    if kind not in _TIERS_OF_NAMED or not name:
        return node_id
    entry = graph.place_entry(node_id) if held_by_graph else _raw_entry(raw, kind, name)
    if entry is None:
        return node_id
    owner = graph.node(node_id).table if held_by_graph else recipe_tiers.named_place_index(raw)[name][1]
    suffix = f" (of {owner})" if table and owner else ""
    told_apart = plot_of_audit_place(name) if is_audit_place_id(name) else name
    if kind == recipe_tiers.PLOT_STEPS:
        return f"T3: steps for this plot ({told_apart}){suffix}"
    label = _label(entry, name)
    if label != name and _label_taken(raw, graph, kind, name, label, owner):
        return f"{kind}: {label} ({told_apart}){suffix}"
    return f"{kind}: {label}{suffix}"


def place_namer(raw: Any, graph: Any = None, table: bool = True) -> Callable[[str], str]:
    """`place_name` for one recipe, for a caller that is handed a function."""
    return lambda node_id: place_name(raw, node_id, graph, table)


def _label(entry: dict, ident: str) -> str:
    return str(entry.get("ui_label") or "").strip() or ident


def _raw_entry(raw: Any, kind: str, name: str) -> Optional[dict]:
    held = recipe_tiers.named_place_index(raw).get(name)
    return held[2] if held is not None and held[0] == _TIERS_OF_NAMED[kind] else None


def _label_taken(raw: Any, graph: Any, kind: str, name: str, label: str, owner: str) -> bool:
    """True when another named place of the same tier and the table `owner` shows the same label (capitals do not tell two names apart)."""
    wanted = label.casefold()
    others = {other: entry for other, (tier, t, entry) in recipe_tiers.named_place_index(raw).items() if tier == _TIERS_OF_NAMED[kind] and t == owner}
    if graph is not None:
        for node_id in graph.nodes():
            node = graph.node(node_id)
            if node.kind == kind and node.table == owner:
                others[node.name] = graph.place_entry(node_id)
    return any(other != name and _label(entry, other).casefold() == wanted for other, entry in others.items())
