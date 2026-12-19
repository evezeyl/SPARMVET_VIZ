"""A source table opened from "Path of the data" to be SEEN, read-only (HOME-SOURCE-TABLE-READONLY-1; D-0842, D-0860, D-0632; pure code, no Shiny).

The original file of a table is the node `DS:<table>` of the recipe graph. It is never a place where an audit step can be written (`RecipeGraph.places()` leaves it out, and
`chosen_places_problem` refuses it), it is not a node of the lineage drawing, and it is never in the audit copy or the export of audit places. In Audit mode the user may
SHOW it: it becomes the shown item like any place, its table is the file as read (`audit_place_view.table_for`, tier "Source"), and the screen says plainly that no audit step
can be written there. This module holds the words and the two small rules around that, so that they can be tested without a browser.

2026-12-01 (Eve): the source files are grey dots at the beginning of the lineage map, each with a "Show" in the list (`lineage_layout.view_data`); the metadata is NOT drawn as its own source
file (the map leaves it out; `source_entries` still lists it, the rule of the graph). PROVISIONAL (the builder's choices): all the words.
"""
from __future__ import annotations

from typing import List, Optional, Tuple

from utils.recipe_graph import RecipeGraph

SOURCE_PREFIX = "DS:"

BAND_LINE = "This is the file as read, before any step of the recipe. No audit step can be written here."   # PROVISIONAL words
TRY_REFUSAL = ("The item shown is the file as received, read-only: no audit step can be written there. "
               "Show the tier 1 of a table, a named T2 or a named T3, then try the step. Nothing was tried.")   # PROVISIONAL words
TITLE_TAG = "As received, read-only"                                                                 # PROVISIONAL words


def is_source_place(place: Optional[str]) -> bool:
    """True for the id of a source file node (`DS:<table>`)."""
    return bool(place) and str(place).startswith(SOURCE_PREFIX)


def source_entries(graph: RecipeGraph) -> List[Tuple[str, str]]:
    """The source files that can be shown: (node id, table id) in graph order. Every original table of the recipe, the metadata's included (it is only seen)."""
    return [(nid, graph.node(nid).name) for nid in graph.nodes() if is_source_place(nid)]


def try_refusal(shown_place: Optional[str]) -> Optional[str]:
    """The one plain sentence that Try gives when the item shown is a source file; None otherwise. To be called by the step bar / the trial before any trial is computed."""
    return TRY_REFUSAL if is_source_place(shown_place) else None


def source_name(table: str) -> str:
    """The name of a shown source file, for the title and the band."""
    return f"{table} ({TITLE_TAG})"
