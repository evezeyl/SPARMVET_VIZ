"""Where a step for ONE plot goes, and the making and unmaking of the place that takes it (D-1456, D-1469, D-1514, D-1612). One answer for every writer: HOME's audit and the audit copy ask it.

THE RULE. An audit step lives at a place, never on a plot entry. A step meant for one plot goes, in this order, to the first that fits (the node is the last resort, D-1514):

| the plot reads | who else reads that place | the step goes to | case |
|---|---|---|---|
| any place | nobody | that place itself, after the steps already there | `ITSELF` |
| a table (its tier 1) | other plots or places | a new named T2 of that table, read by this plot only | `NEW_T2` |
| a named T2 | other plots or places | a new named T3 of that T2, read by this plot only | `NEW_T3` |
| a named T3 | other plots | the node "steps for this plot" beside that T3, read by this plot only | `NEW_PLOT_STEPS` |

The answer does not depend on the step: every audit step (a filter, a column drop) goes to the same place (D-1520: a row step after an aggregation is told, never moved or refused), so the step is not
an argument. Once a plot has a place of its own, every later step for that plot goes there (`ITSELF`), so a node is never built on a node.

Pure functions on the resolved recipe (a dictionary): nothing given is changed, a new recipe is returned. No engine, no disk, no session. Names and words PROVISIONAL.

WHICH PLACES THE AUDIT MADE. `made_by_the_audit_for(recipe, place_id)` is the one answer for a reader (BLUEPRINT shows such a place read-only, HOME names its plot); see there what it rests on.

Consumed by: the audit copy writer (`audit_copy.add_step_for_plot`, `remove_step`) and HOME's audit. If deleted: a step for one plot of a shared named T3 has no place to go to.

# @deps
# provides: function:place_for_one_plot, function:with_place_for_one_plot, function:with_places_for_plots, function:without_audit_place, function:made_by_the_audit_for, class:PlacePlan, class:AuditPlace, class:NoPlaceError, constant:ITSELF, constant:NEW_T2, constant:NEW_T3, constant:NEW_PLOT_STEPS
# consumes: libs/utils/src/utils/recipe_tiers.py (collection_bodies_in_order, is_audit_step, join_from, named_place_index, place_node, plot_entry, plot_entries, plot_from), libs/utils/src/utils/recipe_graph.py (build_graph), libs/utils/src/utils/audit_place_id.py
# consumed_by: libs/utils/tests/test_step_for_one_plot.py, app/tests/test_steps_for_one_plot_build.py, app/tests/test_steps_for_one_plot_audit.py
# doc: .claude/design/studies/from_keyword_2026-12/DESIGN.md (section 3.7), .claude/knowledge/decision_ledger.md (D-1456, D-1469, D-1514, D-1612)
# @end_deps
"""
from __future__ import annotations

import copy
from dataclasses import dataclass
from typing import Any, Dict, Optional, Tuple

from utils import recipe_tiers
from utils.audit_place_id import AUDIT_PLACE_LABEL, audit_place_id, is_audit_place_id, is_place_id_of_plot
from utils.recipe_graph import RecipeGraphError, build_graph

ITSELF = "itself"                        # the place the plot reads takes the step: nothing is made
NEW_T2 = "new_t2"                        # the empty tier 2 before the plot
NEW_T3 = "new_t3"                        # the empty tier 3 before the plot
NEW_PLOT_STEPS = "new_plot_steps"        # the node "steps for this plot" beside a shared named T3

_NEW_AFTER = {"T1": (NEW_T2, "tier2", "T2"), "T2": (NEW_T3, "tier3", "T3"), "T3": (NEW_PLOT_STEPS, "tier3", recipe_tiers.PLOT_STEPS)}


class NoPlaceError(ValueError):
    """No place can take the step, or a place cannot be taken out; the message says why in one plain sentence. Nothing was changed."""


@dataclass(frozen=True)
class PlacePlan:
    """Where a step for one plot goes.

    case: `ITSELF`, `NEW_T2`, `NEW_T3` or `NEW_PLOT_STEPS`. node: the graph node that takes the step (`T1:<table>`, `T2:<id>`, `T3:<id>`, `PS:<id>`); for a new place the id it will have.
    reads: the graph node the plot reads today, which a new place will read. table: the table the place belongs to. tier: the key of the table a new place is written under (`tier2`, `tier3`),
    None for `ITSELF`."""
    plot_id: str
    case: str
    node: str
    reads: str
    table: str
    tier: Optional[str] = None

    @property
    def is_new(self) -> bool:
        return self.case != ITSELF

    @property
    def place_id(self) -> str:
        """The id of the place that takes the step, without its kind."""
        return self.node.partition(":")[2]


@dataclass(frozen=True)
class AuditPlace:
    """A place the audit made for one plot. plot_id: that plot, the only reader. node: the graph node (`T2:<id>`, `T3:<id>`, or `PS:<id>` for the node "steps for this plot"). reads: the id of the
    table or the place it reads. table: the table it is written in."""
    place_id: str
    plot_id: str
    node: str
    reads: str
    table: str


def made_by_the_audit_for(recipe: Dict[str, Any], place_id: str) -> Optional[AuditPlace]:
    """The place `place_id` when the audit made it for one plot (and which plot), None for every other name: a table, a place of the recipe's maker, an id the recipe does not have.

    Read from what the audit writes, no key of its own: the id is the reserved id of a place of the audit, ONE plot reads the place and nothing else does, the id is the one of THAT plot
    (`is_place_id_of_plot`), and the place holds audit steps only (or no step yet). It holds for all three places the audit makes (`NEW_T2`, `NEW_T3`, `NEW_PLOT_STEPS`; `node` tells them apart).

    What it rests on: the reserved id. The recipe check refuses it outside an audit recipe (AU05), so in a recipe that passed the check no maker's place has it. In a text that was never checked a
    person can type the id himself; a place with a step of his own is still not taken for one, an EMPTY place typed exactly as the audit writes it is. `info.audit_of` is not asked: the copy HOME works
    on does not always carry it."""
    places = recipe_tiers.named_place_index(recipe)
    if place_id not in places:
        return None
    _tier, table, place = places[place_id]
    plots = [plot_id for plot_id, entry in recipe_tiers.plot_entries(recipe).items() if recipe_tiers.plot_from(entry) == place_id]
    if len(plots) != 1 or not is_place_id_of_plot(place_id, plots[0], places):
        return None
    joins = [source for body in recipe_tiers.collection_bodies_in_order(recipe).values() for source in recipe_tiers.join_from(body)]
    if place_id in joins or any(other.get("from") == place_id for _t, _b, other in places.values()):
        return None
    if not all(recipe_tiers.is_audit_step(step) for step in place.get("steps") or []):
        return None
    return AuditPlace(place_id, plots[0], recipe_tiers.place_node(recipe, place_id), place.get("from"), table)


def place_for_one_plot(recipe: Dict[str, Any], plot_id: str) -> PlacePlan:
    """Which place takes a step meant for the plot `plot_id` only (the table of the module text). Nothing is changed.

    Raises `NoPlaceError` for a plot the recipe does not have, a plot with no `from:`, the metadata table (D-0632) and a recipe that cannot be drawn as a graph."""
    entry = recipe_tiers.plot_entry(recipe, plot_id)
    if not isinstance(entry, dict):
        raise NoPlaceError(f"The recipe has no plot '{plot_id}', so there is no place for a step for it.")
    try:
        graph = build_graph(recipe)
    except RecipeGraphError as error:
        raise NoPlaceError(f"The places of the recipe cannot be read, so there is no place for a step for the plot '{plot_id}': {error}") from error
    reads = graph.plot_from(plot_id)
    node = graph.node(reads)
    if graph.is_metadata_node(reads):
        raise NoPlaceError(recipe_tiers.METADATA_NOT_A_PLACE)
    if [child for child in graph.children(reads) if child != f"P:{plot_id}"] == []:
        return PlacePlan(plot_id, ITSELF, reads, reads, node.table)
    if node.kind not in _NEW_AFTER:      # a place "steps for this plot" that something else reads: the checker refuses it (F12); no place is made on top of it
        raise NoPlaceError(f"The place '{node.name}' holds the steps of one plot and something else reads it too, so no step can be added to it.")
    case, tier, kind = _NEW_AFTER[node.kind]
    return PlacePlan(plot_id, case, f"{kind}:{_free_id(recipe, plot_id)}", reads, node.table, tier)


def _free_id(recipe: Dict[str, Any], plot_id: str) -> str:
    """`audit_for_<plot>`, or that with `_2`, `_3`, ... when a table, a joined table or a named place of the recipe already has the id (one name space, D-1463)."""
    taken = set(recipe_tiers.collection_bodies_in_order(recipe)) | set(recipe_tiers.named_place_index(recipe))
    wanted, number = audit_place_id(plot_id), 1
    candidate = wanted
    while candidate in taken:
        number += 1
        candidate = f"{wanted}_{number}"
    return candidate


def with_place_for_one_plot(recipe: Dict[str, Any], plot_id: str) -> Tuple[Dict[str, Any], PlacePlan]:
    """(a copy of the recipe in which the place for a step for this plot exists, the plan of that place).

    For `ITSELF` the copy equals the recipe. For the other cases the new place is written last under its tier, with no step yet, and the plot's `from:` names it; nothing else changes. The caller adds
    its step to `plan.node`; a place left with no step is taken out with `without_audit_place`. Raises what `place_for_one_plot` raises."""
    plan = place_for_one_plot(recipe, plot_id)
    made = copy.deepcopy(recipe)
    if not plan.is_new:
        return made, plan
    body = recipe_tiers.collection_body(made, plan.table)
    if body.get(plan.tier) is None:
        body[plan.tier] = {}
    body[plan.tier][plan.place_id] = {"ui_label": AUDIT_PLACE_LABEL, "from": plan.reads.partition(":")[2], "steps": []}
    recipe_tiers.plot_entry(made, plot_id)["from"] = plan.place_id
    return made, plan


def with_places_for_plots(recipe: Dict[str, Any], plot_ids) -> Dict[str, Any]:
    """The recipe with the places the audit makes for a step for each plot of `plot_ids`, in that order, with no step in them; a plot that gets no place (not in the recipe) is passed over.
    For the NAMES of places (`utils.place_names`): a step may be written at a made place, and the recipe as its author wrote it does not have it. Judges no step. `recipe` is not changed."""
    for plot_id in plot_ids:
        try:
            recipe = with_place_for_one_plot(recipe, plot_id)[0]
        except (NoPlaceError, RecipeGraphError, KeyError):
            continue
    return recipe


def without_audit_place(recipe: Dict[str, Any], place_id: str, original: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
    """A copy of the recipe without the place `place_id` that the audit made for one plot: the plot's `from:` names again what the place read. The inverse of `with_place_for_one_plot`:
    the result is the recipe as it was, key order included.

    The tier that held the place goes too when it is empty now; `original` (the recipe the audit started from) tells whether the author had written that tier empty himself, and then it is put back
    as he wrote it. Raises `NoPlaceError`, and changes nothing, when the place is not one the audit made, still holds a step, or is read by something that is not a plot."""
    held = recipe_tiers.named_place_index(recipe).get(place_id)
    if held is None or not is_audit_place_id(place_id):
        raise NoPlaceError(f"'{place_id}' is not a place the audit made for one plot, so it is not taken out.")
    tier, table, place = held
    if place.get("steps"):
        raise NoPlaceError(f"The place '{place_id}' still holds a step, so it is not taken out.")
    if any(other.get("from") == place_id for _tier, _table, other in recipe_tiers.named_place_index(recipe).values()):
        raise NoPlaceError(f"Another place reads '{place_id}', so it is not taken out.")
    restored = copy.deepcopy(recipe)
    body = recipe_tiers.collection_body(restored, table)
    del body[tier][place_id]
    if not body[tier]:
        before = recipe_tiers.collection_body(original, table) if isinstance(original, dict) else None
        if isinstance(before, dict) and tier in before and not before[tier]:
            body[tier] = copy.deepcopy(before[tier])
        else:
            del body[tier]
    for entry in recipe_tiers.plot_entries(restored).values():
        if entry.get("from") == place_id:
            entry["from"] = place["from"]
    return restored
