# engine: python-polars (refuses a drop of a join key; it reads the name of the Polars drop action through utils.action_names and spells it only in text)
"""The audit copy of a recipe, in memory: a copy that only ADDS audit steps, each a plain step at the end of the `steps` of its PLACE (ONE form, D-1280: the same as the audit
recipe the export writes), and the places it makes (D-1456).

Two recipes (D-0102, D-0143): the `original_recipe` (what HOME opens; never changed by anything here) and the `audit_recipe` (a deep copy that
carries the steps of the audit). The FORM of the copy (D-1280): in each place the recipe's own steps are never touched and the audit steps are
added after them in the same list `steps`; the engine runs `steps` as written (`utils.recipe_tiers.step_list`). An audit step is
the operation (`action` and its arguments) plus `id: audit_<8 hex>_<k>` (the mark that tells it from the recipe's own steps) and `comment: "<reason>"` (D-0790, D-0321). The audit may take its own
steps out again, any of them (D-0314: one undo control, "Remove step"); an original step can never be removed. "The copy minus its audit steps equals
the original, otherwise it blocks" (ADR-105 point 6, D-0040; `integrity_errors`), said in the words of the graph (D-1456, D-1469, S6 of the `from:` change): the copy minus its
audit steps, minus every place the original does not hold (a place the audit made holds only audit steps), with the `from:` of each plot that reads such a place set back to what the
place read, equals the original.

PLACES (the `from:` form, `.claude/design/studies/from_keyword_2026-12/DESIGN.md` sections 7.1 and 8.2): a place is the id of a node of `utils.recipe_graph`: `T1:<table>` (a source or
joined table), `T2:<named T2 id>` or `T3:<named T3 id>`. An audit step always lives at a place, never on a plot (D-1456), and is added AFTER the steps the place already holds. A plot
holds no steps (D-1426), so there is no `T3:<plot>` any more.

WHERE A STEP GOES (D-1469, the graph rule). A step for ALL the readers of a place goes at that place (`add_step`). A step for ONE plot (`add_step_for_plot`): when the plot is the only
reader of the place it reads, it goes into that place; when other nodes read that place too, the audit MAKES a place that only holds audit steps: a named T2 (`from:` the table) when the
plot read a table, a named T3 (`from:` the named T2) when the plot read a named T2; its id is `audit_for_<plot id>` (`utils.audit_place_id`, D-1612) made unique in the one name space of the recipe (D-1463; the id
used is returned, never a silent clash), its `ui_label` is "steps for this plot" (D-1612), and the plot's `from:` is repointed to it. Where no tier is left (the plot reads a named T3 that
other nodes read too) the node "steps for this plot" would be needed: D-1612 decides it is written in the table beside that named T3, but the graph reader (`recipe_graph`, slice S5) does not yet read a place
that reads a named T3, so it is NOT built here: `NoPlaceLeft` says so and nothing is changed. The audit never puts a step for some readers where it reaches the others, and never inserts a place above a shared place.
A made place goes again when its last audit step is removed (D-0314): the plot's `from:` goes back to what the place read, and a `tier2`/`tier3` mapping the audit made goes with it.

Input and output: the RESOLVED recipe, a dictionary (the loader has merged every `!include`). Pure Python: no file, no data frame, no Shiny, no
other library of this repository except `utils.recipe_tiers` (the one reading of where the places and the audit lists are), `utils.recipe_graph` (who reads a place) and `utils.action_names`.
No function changes its argument except `add_step`, `add_step_for_plot` and `remove_step`, which change the audit copy they are given and never anything else; a call that is
refused changes nothing, not even the counter.

HOW THE NUMBER `k` IS GIVEN (D-0321: "the number at the end of an audit step id counts the order in which the steps were created in that audit"). The
copy is an `AuditCopy`: the recipe dictionary (`.recipe`, what is keyed, checked, run and some day written to a file) and, beside it and outside it, the
audit's two facts: `audit_id` (the 8 hex characters of every id of this audit) and `created` (how many steps this audit ever created). `add_step` adds 1 to
`created` and writes `audit_<audit_id>_<created>`; `remove_step` never lowers it. So the number of a removed step is never given again inside one audit,
and the dictionary stays exactly the recipe (add then remove gives back the dictionary as it was). WHY not "the highest number now present plus 1": that
gives the number of a removed last step again.

WHAT AN AUDIT STEP MAY NOT BE (D-0322, D-0297): its action is one of `AUDIT_ACTIONS` (a filter, a column drop; a removal by key is the filter on the key column), and a
`polars_drop` never names a column that a join step later reads as a key, BY PLACE (D-0358, D-0297): ONE rule, `utils.key_drop`, asked by `add_step` and by `integrity_errors`. `integrity_errors`
also names an audit step written where no tier reads it (a step in a plot entry, in a tier of a table in the form before named places). The engine asks `integrity_errors` of every audit copy before
it builds from it (`orchestrator.refuse_an_unsound_audit_form`).

Consumed by: libs/utils/src/utils/table_keys.py (the audit parts of the keys), app/modules/audit_run.py (the run of a copy), libs/utils/tests/test_audit_copy.py.
If deleted: no audit copy can be made, checked or keyed.

# @deps
# provides: function:start_audit, function:add_step, function:remove_step, function:all_audit_steps, function:with_audit_steps, function:add_step_for_plot, function:base_of, function:plot_only_place, class:NoPlaceLeft, function:integrity_errors, function:live_steps, function:is_audit_id, function:audit_operation, function:parse_place, class:AuditCopy, class:AuditStep, class:AuditCopyError
# consumes: libs/utils/src/utils/key_drop.py (DropGate: a key column cannot be dropped where a join later reads it, D-0358, D-0297; `plans`: the engine's plan book of the original), libs/utils/src/utils/plan_book.py (PlanBook), libs/utils/src/utils/recipe_graph.py (build_graph: the readers of a place), libs/utils/src/utils/recipe_tiers.py (named_place_index, named_places, AUDIT_ID, is_audit_step, collection_bodies, collection_body, plot_entries, plot_entry, plot_targets, without_audit_steps, audit_step_places, old_form_places, TWO_LIST_REMOVED), libs/utils/src/utils/action_names.py (AUDIT_ACTIONS)
# consumed_by: libs/utils/src/utils/table_keys.py, app/modules/audit_run.py, libs/utils/tests/test_audit_copy.py, app/tests/test_audit_keys.py, app/tests/test_audit_run.py
# doc: .claude/knowledge/architecture_decisions.md#adr-101, .claude/knowledge/architecture_decisions.md#adr-105, .claude/design/home_audit_steps.md, .claude/design/recipe_format_spec.md (DEC18)
# @end_deps
"""
import copy
import re
import secrets
from dataclasses import dataclass, field
from typing import Any, Dict, Iterable, List, Optional, Tuple

from utils import action_names, key_drop, recipe_tiers
from utils.audit_place_id import AUDIT_PLACE_LABEL, audit_place_id
from utils.action_names import AUDIT_ACTIONS
from utils.plan_book import PlanBook
from utils.recipe_graph import RecipeGraphError, build_graph

# The keys of an audit step that are not part of its operation: the id and the reason, which is the step's `comment` (a note changes no data).
NON_OPERATION_KEYS = ("id", "comment")

_AUDIT_HEX = re.compile(r"^[0-9a-f]{8}$")
_TIER_OF_KIND = {"T1": "tier1", "T2": "tier2", "T3": "tier3"}
# The id and the display name of a place the audit makes for one plot, "steps for this plot" (D-1612): the ONE helper `utils.audit_place_id` spells them.


class AuditCopyError(ValueError):
    """An audit-copy operation that cannot be done; the message says why in plain words and the copy is left as it was."""


class NoPlaceLeft(AuditCopyError):
    """A step for ONE plot that reads a named T3 which other nodes read too: no empty tier is left before the plot, so only the node "steps for this plot" (answer 263, D-1514) could hold
    it, and where that node is written is the open choice N4 (not built). Nothing was changed."""


@dataclass(frozen=True)
class AuditStep:
    """One audit step of a copy: the place of its list (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`), its id and the step as written."""
    place: str
    step_id: str
    step: dict


@dataclass
class AuditCopy:
    """The audit copy of one original recipe, with the two facts of the audit that are not in the recipe (see the module text).

    recipe: the copy, a resolved dictionary: what is keyed, checked, run and written. original: a deep copy of the recipe the audit started from (it says
    which places the original wrote). audit_id: the 8 hex characters of every id. created: how many steps this audit ever created; it only goes up."""
    original: dict
    recipe: dict
    audit_id: str
    created: int = 0


def is_audit_id(value: Any) -> bool:
    """True for a text of the form `audit_<8 hex>_<k>`."""
    return isinstance(value, str) and bool(recipe_tiers.AUDIT_ID.match(value))


def audit_operation(step: dict) -> dict:
    """The operation an audit step stands for: the step without its id and its reason (its `comment`; ADR-101 point 2: "without reasons, dates or initials")."""
    return {k: v for k, v in step.items() if k not in NON_OPERATION_KEYS}


def parse_place(place: Any) -> Tuple[str, str]:
    """(`tier1`, `tier2` or `tier3`, the table or place id) of a place such as `T2:J_per_country`; raises `AuditCopyError` for any other text."""
    kind, _, name = place.partition(":") if isinstance(place, str) else ("", "", "")
    if kind not in _TIER_OF_KIND or not name:
        raise AuditCopyError(f"{place!r} is not a place of the recipe: write T1:<table>, T2:<named T2> or T3:<named T3> (for example T1:my_join).")
    return _TIER_OF_KIND[kind], name


def start_audit(original_recipe: dict, audit_id: Optional[str] = None) -> AuditCopy:
    """Begin an audit: a deep copy of the original, a deep copy of the original kept to compare with, an id of 8 hex characters (given, else drawn at random:
    it is a label that tells one audit from another and is in no key) and a counter at 0. The original is never changed."""
    if audit_id is None:
        audit_id = secrets.token_hex(4)
    if not isinstance(audit_id, str) or not _AUDIT_HEX.match(audit_id):
        raise AuditCopyError(f"{audit_id!r} is not an audit identifier: write 8 characters of 0-9 a-f.")
    return AuditCopy(copy.deepcopy(original_recipe), copy.deepcopy(original_recipe), audit_id, 0)


# ---------------------------------------------------------------------------------------------------------------------
# Where the lists are
# ---------------------------------------------------------------------------------------------------------------------
#
# A holder is (place, container, key, owner): `container[key]` is the mapping that holds the list `steps`. For the tier 1 of a table it is the table body and "tier1"; for a named
# place it is `{"place": <the place mapping>}` and "place" (the same shape `recipe_tiers` uses), so one reading serves both.


def _holders(recipe: dict) -> List[Tuple[str, dict, str, str]]:
    """(place, container, key, owner id) of every list of steps an audit may write to: the tier 1 of each table and join, then the named T2s, then the named T3s, each in the
    order of the recipe. The container holds the live dictionaries."""
    found: List[Tuple[str, dict, str, str]] = []
    for name, body in recipe_tiers.collection_bodies_in_order(recipe).items():
        if isinstance(body, dict):
            found.append((f"T1:{name}", body, "tier1", name))
    index = recipe_tiers.named_place_index(recipe)
    for tier, kind in (("tier2", "T2"), ("tier3", "T3")):
        for name, (held_tier, _table, place) in index.items():
            if held_tier == tier:
                found.append((f"{kind}:{name}", {"place": place}, "place", name))
    return found


def _list_in(container: dict, key: str, name: str) -> Optional[list]:
    held = container.get(key)
    found = held.get(name) if isinstance(held, dict) else None
    return found if isinstance(found, list) else None


def live_steps(container: dict, key: str) -> Optional[list]:
    """The LIVE list `steps` of a holder (not a copy), or None when it is not written as a mapping with a list."""
    return _list_in(container, key, "steps")


def all_audit_steps(audit_recipe: dict) -> List[AuditStep]:
    """Every audit step of the copy with its place, in a fixed order: the tier 1 steps, then the named T2 steps, then the named T3 steps (in the order of the recipe); inside a place,
    in list order. An audit step is a step that carries an audit id (`recipe_tiers.is_audit_step`): a step with no audit id is the recipe's own step, never listed here."""
    found: List[AuditStep] = []
    for place, container, key, _ in _holders(audit_recipe):
        for step in recipe_tiers.audit_steps_of(container, key):
            found.append(AuditStep(place, step["id"], step))
    return found


# ---------------------------------------------------------------------------------------------------------------------
# Add and remove
# ---------------------------------------------------------------------------------------------------------------------


def _target(audit_recipe: dict, place: str) -> Tuple[dict, str]:
    """(container, key) of the list a place writes to, or an `AuditCopyError` that says what the recipe lacks."""
    tier, name = parse_place(place)
    if name == recipe_tiers.METADATA_SCHEMA:                                      # the reserved id, in one name space with the named places (D-1463)
        raise AuditCopyError(recipe_tiers.METADATA_NOT_A_PLACE)                    # D-0632
    if tier == "tier1":
        body = recipe_tiers.collection_body(audit_recipe, name)
        if not isinstance(body, dict):
            raise AuditCopyError(f"The recipe has no table or join '{name}', so there is no {place} to add a step to.")
        held = body.get("tier1")
        if held is not None and (not isinstance(held, dict) or _list_in(body, "tier1", "steps") is None):
            raise AuditCopyError(f"The tier 1 of '{name}' is not written as a mapping with a list of steps, so no step can be added to {place}.")
        return body, "tier1"
    held = recipe_tiers.named_place_index(audit_recipe).get(name)
    if held is None or held[0] != tier:
        what = "named T2" if tier == "tier2" else "named T3"
        raise AuditCopyError(f"The recipe has no {what} '{name}', so there is no {place} to add a step to.")
    if held[1] == recipe_tiers.METADATA_SCHEMA:
        raise AuditCopyError(recipe_tiers.METADATA_NOT_A_PLACE)
    if not isinstance(held[2].get("steps"), list):
        raise AuditCopyError(f"The place '{name}' is not written with a list of steps, so no step can be added to {place}.")
    return {"place": held[2]}, "place"


def _append(container: dict, key: str, written: dict) -> None:
    if key not in container:
        container[key] = {"steps": []}
    container[key]["steps"].append(written)


def _refuse_if_not_allowed(step: Any, recipe: dict, place: str, plans: Optional[PlanBook] = None) -> None:
    if not isinstance(step, dict) or not isinstance(step.get("action"), str):
        raise AuditCopyError("A step is a mapping with an action (for example {action: modif_filter, column: ..., op: ..., value: ..., na: ...}).")
    if step["action"] not in AUDIT_ACTIONS:
        raise AuditCopyError(f"An audit step is a filter, a column drop or a removal by key: {', '.join(AUDIT_ACTIONS)}. '{step['action']}' is not one of them.")
    problem = _key_drop(step, recipe, place, plans=plans)
    if problem:
        raise AuditCopyError(problem)


def _key_drop(step: Any, recipe: dict, place: str, gate: Optional[key_drop.DropGate] = None, plans: Optional[PlanBook] = None) -> Optional[str]:
    """The plain sentence when the step drops a key column AT THIS PLACE (D-0358, D-0297), or a column the app cannot follow to the end (D-0460: red, not written), else None: ONE rule,
    `utils.key_drop`. A caller that asks several times on one recipe passes the same `gate`; `plans` is the engine's plan book of the ORIGINAL recipe (the caller that has the engine gives it; without it the rule reads the names the recipe declares)."""
    if isinstance(step, dict) and step.get("action") == action_names.DROP:
        return (gate or key_drop.DropGate(recipe, plans)).problem(place, step.get("columns"))
    return None


def require_reason(reason: Any) -> None:
    """The one rule that an audit step has a reason: a text that is not empty and not only spaces (the audit gatekeeper). Raises `AuditCopyError`."""
    if not isinstance(reason, str) or not reason.strip():
        raise AuditCopyError("An audit step needs its reason: a text that is not empty.")


def add_step(audit: AuditCopy, place: str, step: dict, comment: str, plans: Optional[PlanBook] = None) -> str:
    """Write ONE audit step as a plain step at the end of the `steps` of `place`, after the ones already there, and return its id (changes the copy; a refused call changes nothing).

    This is the step for ALL the readers of the place (D-1469): it reaches every node below it. For a step for one plot only see `add_step_for_plot`.

    `step` is the operation: `action` (one of `AUDIT_ACTIONS`) and its arguments, without `id` or `comment` (the copy writes the id and takes the reason
    from `comment`, the argument, and writes it as the step's `comment`). `comment` is the reason, a text that is not empty. The id is `audit_<audit_id>_<created + 1>`: see the module text for what the number counts.

    `plans`: the engine's plan book of the ORIGINAL recipe (`app/modules/plan_composer.py`), for the rule of a key drop (`utils.key_drop`); without it the rule reads only the
    names the recipe declares: a column behind a step it cannot read is then refused as not followed, and a key behind such a step is named as a key only by the run of the copy, which composes the engine's plan."""
    container, key = _target(audit.recipe, place)
    _refuse_if_not_allowed(step, audit.recipe, place, plans)
    given = [k for k in ("id", "comment") if k in step]
    if given:
        raise AuditCopyError(f"The step already holds {', '.join(given)}; the copy writes the id, and the reason is the argument comment.")
    stale = [k for k in (recipe_tiers.OLD_AUDIT_LIST, recipe_tiers.OLD_AUDIT_REASON) if k in step]
    if stale:
        raise AuditCopyError(f"The step holds {', '.join(stale)}. {recipe_tiers.TWO_LIST_REMOVED}")
    require_reason(comment)
    written = copy.deepcopy(step)
    written["id"] = f"audit_{audit.audit_id}_{audit.created + 1}"
    written["comment"] = comment
    _append(container, key, written)
    audit.created += 1
    return written["id"]


# ---------------------------------------------------------------------------------------------------------------------
# A step for one plot: the place it goes to, made when it must be (D-1456, D-1469)
# ---------------------------------------------------------------------------------------------------------------------


def _readers(recipe: dict, node: str) -> List[str]:
    """The nodes that read `node` directly (its children in the graph), in graph order."""
    try:
        return build_graph(recipe).children(node)
    except (RecipeGraphError, KeyError) as error:
        raise AuditCopyError(f"The recipe cannot be drawn as a graph, so the readers of a place are not known: {error}") from error


def _plot_node(recipe: dict, plot_id: str) -> Tuple[dict, str]:
    entry = recipe_tiers.plot_entry(recipe, plot_id)
    if not isinstance(entry, dict):
        raise AuditCopyError(f"The recipe has no plot '{plot_id}', so there is no place to write a step for it.")
    source = recipe_tiers.plot_from(entry)
    if not isinstance(source, str) or not source:
        raise AuditCopyError(f"The plot '{plot_id}' names no `from:`, so no place is known for a step for it.")
    return entry, source


def _node_of(recipe: dict, source: str) -> str:
    """The graph node a plot's `from:` names: a named place `T2:`/`T3:` or the tier 1 of a table."""
    held = recipe_tiers.named_place_index(recipe).get(source)
    return f"{'T2' if held[0] == 'tier2' else 'T3'}:{source}" if held else f"T1:{source}"


def plot_only_place(recipe: dict, plot_id: str) -> Tuple[str, Optional[str]]:
    """Where a step for ONE plot goes (D-1456, D-1469), without changing anything: (the place, the kind of place to make or None).

    The plot is the only reader of the place it reads: that place, None. Other nodes read it too: the empty place before the plot, made by the audit: `"T2"` (the plot reads a table: a named T2
    of that table) or `"T3"` (the plot reads a named T2: a named T3 of it) and the place it reads is returned as the place the new one will read. Raises `NoPlaceLeft` when the plot reads a
    named T3 that other nodes read too, and `AuditCopyError` for a plot or a place the recipe does not have."""
    _, source = _plot_node(recipe, plot_id)
    node = _node_of(recipe, source)
    if node.startswith("T1:") and node[3:] == recipe_tiers.METADATA_SCHEMA:
        raise AuditCopyError(recipe_tiers.METADATA_NOT_A_PLACE)
    others = [n for n in _readers(recipe, node) if n != f"P:{plot_id}"]
    if not others:
        return node, None
    if node.startswith("T1:"):
        return node, "T2"
    if node.startswith("T2:"):
        return node, "T3"
    raise NoPlaceLeft(f"The plot '{plot_id}' reads the named T3 '{source}', which other places read too, and no empty tier is left before the plot. A step for this plot alone would need the place "
                      "\"steps for this plot\" beside that T3 (D-1612), which the recipe graph cannot read yet, so nothing was written. Add the step at the T3 itself (it reaches every plot that reads it).")


def _taken_ids(recipe: dict) -> set:
    taken = set(recipe_tiers.collection_bodies_in_order(recipe))
    taken.update(recipe_tiers.named_place_index(recipe))
    return taken


def _unique_id(wanted: str, taken: set) -> str:
    candidate, number = wanted, 1
    while candidate in taken:
        number += 1
        candidate = f"{wanted}_{number}"
    return candidate


def _make_place(recipe: dict, plot_id: str, kind: str, reads: str) -> str:
    """Make the empty place of kind `kind` (`T2` or `T3`) that reads the node `reads` for the plot, repoint the plot to it and return its id. The new place holds no step yet."""
    entry, source = _plot_node(recipe, plot_id)
    new_id = _unique_id(audit_place_id(plot_id), _taken_ids(recipe))
    if kind == "T2":
        table, tier = reads[3:], "tier2"
    else:
        table, tier = recipe_tiers.named_place_index(recipe)[reads[3:]][1], "tier3"
    body = recipe_tiers.collection_body(recipe, table)
    if not isinstance(body, dict):
        raise AuditCopyError(f"The recipe has no table '{table}' to write a place in.")
    if tier not in body or body[tier] is None:
        body[tier] = {}
    if not isinstance(body[tier], dict) or recipe_tiers.is_old_tier_form(body[tier]):
        raise AuditCopyError(f"The {tier} of '{table}' is written in the form before named places, so no place can be made in it.")
    body[tier][new_id] = {"ui_label": AUDIT_PLACE_LABEL, "from": reads[3:], "steps": []}
    entry["from"] = new_id
    return new_id


def add_step_for_plot(audit: AuditCopy, plot_id: str, step: dict, comment: str, plans: Optional[PlanBook] = None) -> Tuple[str, str]:
    """Write ONE audit step meant for ONE plot only and return (its place, its id): D-1469, the graph rule.

    The place is the one the plot reads when the plot is its only reader; else the empty place the audit makes for it (see the module text; the plot's `from:` is repointed). When the step is
    refused or no tier is left (`NoPlaceLeft`) the copy is exactly as it was, a made place included."""
    place, make = plot_only_place(audit.recipe, plot_id)
    if make is None:
        return place, add_step(audit, place, step, comment, plans)
    snapshot = copy.deepcopy(audit.recipe)
    made = _make_place(audit.recipe, plot_id, make, place)
    target = f"{make}:{made}"
    try:
        return target, add_step(audit, target, step, comment, plans)
    except AuditCopyError:
        audit.recipe.clear()
        audit.recipe.update(snapshot)
        raise


def base_of(audit_recipe: dict) -> dict:
    """The copy WITHOUT its audit steps but WITH the places the audit made (empty): the recipe to which `with_audit_steps` writes steps again. A caller that rebuilds part of a copy
    from the original alone would lose the made places."""
    return recipe_tiers.without_audit_steps(audit_recipe)


def with_audit_steps(base_recipe: dict, steps: Iterable[AuditStep]) -> dict:
    """The base plus these audit steps AS THEY ARE WRITTEN (their ids and reasons kept), each after the ones before it in its place: a deep copy.
    The base is the original, or `base_of(copy)` when the copy holds made places. For a caller that needs to rebuild part of a copy (the run names the step that cannot be
    applied by trying them one after the other)."""
    rebuilt = copy.deepcopy(base_recipe)
    for found in steps:
        container, key = _target(rebuilt, found.place)
        _append(container, key, copy.deepcopy(found.step))
    return rebuilt


def _unmake_empty_places(audit: AuditCopy) -> None:
    """Take out every place the original does not hold that has no step left, set back the `from:` of each plot that read it, and the empty `tier2`/`tier3` mapping the audit made."""
    in_original = set(recipe_tiers.named_place_index(audit.original))
    changed = True
    while changed:
        changed = False
        for place_id, (tier, table, place) in list(recipe_tiers.named_place_index(audit.recipe).items()):
            if place_id in in_original or place.get("steps"):
                continue
            body = recipe_tiers.collection_body(audit.recipe, table)
            del body[tier][place_id]
            original_body = recipe_tiers.collection_body(audit.original, table) or {}
            if body[tier] == {} and tier not in original_body:
                del body[tier]
            for entry in recipe_tiers.plot_entries(audit.recipe).values():
                if entry.get("from") == place_id:
                    entry["from"] = place.get("from")
            changed = True
            break


def remove_step(audit: AuditCopy, step_id: str) -> None:
    """Take one audit step out of the copy, whichever it is (the one undo control, D-0314; changes the copy). An id that is not an audit id, or that no audit step has,
    is refused: an original step can never be removed. The counter does not go down.

    A place the audit made goes when it holds no step any more, and the plot's `from:` goes back to what the place read: so an add followed by a remove gives back exactly the
    dictionary the copy was before the add. The tier 1 of a table is never removed."""
    if not is_audit_id(step_id):
        raise AuditCopyError(f"{step_id!r} is not an audit id: only the audit steps of the copy can be removed, never a step of the original recipe.")
    for _place, container, key, _ in _holders(audit.recipe):
        listed = live_steps(container, key)
        for index, step in enumerate(listed or []):
            if isinstance(step, dict) and step.get("id") == step_id:
                del listed[index]
                _unmake_empty_places(audit)
                return
    raise AuditCopyError(f"No audit step of the copy has the id {step_id}, so nothing was removed.")


# ---------------------------------------------------------------------------------------------------------------------
# Integrity: the copy minus its audit steps (and the places it made) equals the original
# ---------------------------------------------------------------------------------------------------------------------


def _normal(recipe: dict) -> dict:
    """A copy of the recipe without an empty `tier2` or `tier3` mapping (`{}`): for the engine it is the same as none."""
    normal = copy.deepcopy(recipe)
    for body in recipe_tiers.collection_bodies_in_order(normal).values():
        if isinstance(body, dict):
            for tier in recipe_tiers.NAMED_TIERS:
                if body.get(tier) == {}:
                    del body[tier]
    return normal


def restored(audit_recipe: dict, original_recipe: dict) -> dict:
    """The copy turned back into what it was made from: no audit step, no place the original does not hold that is left with no step, the `from:` of every plot that read such a place
    set back to what the place read, no empty `tier2` or `tier3` mapping. A place the original does not hold that still holds a step of its own stays (the integrity check names it)."""
    out = recipe_tiers.without_audit_steps(audit_recipe)
    in_original = set(recipe_tiers.named_place_index(original_recipe))
    changed = True
    while changed:
        changed = False
        for place_id, (tier, table, place) in list(recipe_tiers.named_place_index(out).items()):
            if place_id in in_original or place.get("steps"):
                continue
            del recipe_tiers.collection_body(out, table)[tier][place_id]
            for entry in recipe_tiers.plot_entries(out).values():
                if entry.get("from") == place_id:
                    entry["from"] = place.get("from")
            changed = True
            break
    return _normal(out)


def _short(value: Any, width: int = 60) -> str:
    text = repr(value)
    return text if len(text) <= width else text[:width - 3] + "..."


def _differences(original: Any, other: Any, path: str) -> List[str]:
    """Plain sentences about what differs between the original and the copy without its audit steps, `path` being where in the recipe."""
    here = path or "the recipe"
    if isinstance(original, dict) and isinstance(other, dict):
        found: List[str] = []
        for key in original:
            if key not in other:
                found.append(f"{path + '.' if path else ''}{key} was removed from the copy (the audit only adds steps).")
        for key in other:
            if key not in original:
                found.append(f"{path + '.' if path else ''}{key} was added to the copy outside the audit steps.")
        for key in original:
            if key in other:
                found.extend(_differences(original[key], other[key], f"{path + '.' if path else ''}{key}"))
        return found
    if isinstance(original, list) and isinstance(other, list) and path.endswith("steps"):
        if original == other:
            return []
        if len(other) < len(original):
            return [f"An original step was removed from {here} ({len(original)} steps in the original, {len(other)} in the copy)."]
        if len(other) > len(original):
            return [f"A step that is not an audit step was added to {here} ({len(original)} steps in the original, {len(other)} in the copy)."]
        if sorted(map(repr, original)) == sorted(map(repr, other)):
            return [f"The original steps of {here} were reordered."]
        return [f"Original step {i} of {here} was changed (original {_short(a)}, copy {_short(b)})."
                for i, (a, b) in enumerate(zip(original, other), start=1) if a != b]
    if isinstance(original, list) and isinstance(other, list):
        if original == other:
            return []
        if len(original) != len(other):
            return [f"{here} was changed in the copy ({len(original)} entries in the original, {len(other)} in the copy)."]
        found = []
        for i, (a, b) in enumerate(zip(original, other)):
            found.extend(_differences(a, b, f"{path}[{i}]"))
        return found
    if original != other:
        return [f"{here} was changed in the copy (original {_short(original)}, copy {_short(other)})."]
    return []


def _unread_audit_steps(recipe: dict) -> List[Tuple[str, str]]:
    """(path, what it is) for every audit step written where the engine reads no list of steps: a step in a plot entry (a plot holds no steps, D-1426), or in a `tier2` or `tier3`
    of a table written in the form before named places."""
    found: List[Tuple[str, str]] = []
    for name, body in recipe_tiers.collection_bodies_in_order(recipe).items():
        for tier in recipe_tiers.NAMED_TIERS:
            if isinstance(body, dict) and recipe_tiers.is_old_tier_form(body.get(tier)) and recipe_tiers.audit_steps_of(body, tier):
                found.append((f"{name}.{tier}", f"the {tier} of a table is a mapping of named places"))
    for name, entry in recipe_tiers.plot_entries(recipe).items():
        for tier in ("tier1", "tier2", "tier3"):
            if recipe_tiers.audit_steps_of(entry, tier):
                found.append((f"plot {name}.{tier}", "a plot holds no steps"))
    return found


def _made_place_errors(audit_recipe: dict, original_recipe: dict) -> List[str]:
    """What a place the original does not hold must be: a `ui_label`, a `from:` that its tier allows, and only audit steps (at least one)."""
    errors: List[str] = []
    in_original = set(recipe_tiers.named_place_index(original_recipe))
    for place_id, (tier, _table, place) in recipe_tiers.named_place_index(audit_recipe).items():
        if place_id in in_original:
            continue
        steps = place.get("steps") if isinstance(place.get("steps"), list) else []
        if not any(recipe_tiers.is_audit_step(step) for step in steps):
            errors.append(f"The place '{place_id}' is not in the original recipe and holds no audit step: a place the audit makes only holds audit steps.")
        elif not all(recipe_tiers.is_audit_step(step) for step in steps):
            errors.append(f"The place '{place_id}' is not in the original recipe and holds a step that is not an audit step: a place the audit makes only holds audit steps.")
        if not (isinstance(place.get("ui_label"), str) and place["ui_label"].strip()):
            errors.append(f"The place '{place_id}' made by the audit has no ui_label (D-1451).")
    return errors


def integrity_errors(audit_recipe: dict, original_recipe: dict, plans: Optional[PlanBook] = None) -> List[str]:
    """Plain sentences about what makes the copy different from the original other than by audit steps and the places they need; empty when the copy is sound.

    "The copy minus its audit steps must equal the original, otherwise it blocks" (ADR-105 point 6), in the words of the graph (D-1456, D-1469): the copy minus its audit steps, minus every place the
    original does not hold (such a place holds only audit steps), with the `from:` of each plot that reads one set back to what the place read, equals the original. Checks: neither recipe holds a key of
    the removed two-list form (`audit_steps`, `audit_comment`: refused with the new form named, D-1280); the original holds no audit step; the audit ids are not used twice; every audit step (a step with an
    audit id) has a reason (its `comment`, a text that is not empty) and an action that an audit may use, and drops no key column a join reads; no audit step stands where no list of steps is read; a place the original
    does not hold has a `ui_label` and only audit steps; the audit steps stand after the recipe's own steps (D-1294); and the restored copy equals the original (an original step changed, removed, reordered
    or added; a key changed, added or removed anywhere else, a plot's `from:` changed).
    `plans`: the engine's plan book of the ORIGINAL recipe, for the rule of a key drop (see `add_step`)."""
    errors: List[str] = []
    gate: Optional[key_drop.DropGate] = None                 # built when the first audit step that drops a column needs it
    for which, recipe in (("original", original_recipe), ("audit copy", audit_recipe)):
        for where in recipe_tiers.old_form_places(recipe):
            errors.append(f"The {which} holds {recipe_tiers.OLD_AUDIT_LIST} at {where}. {recipe_tiers.TWO_LIST_REMOVED}")
    for where in recipe_tiers.audit_step_places(original_recipe):
        errors.append(f"The original recipe already holds audit steps (steps with an audit id) at {where}: it is not an original recipe.")
    seen: Dict[str, str] = {}
    for place, container, key, owner in _holders(audit_recipe):
        held = live_steps(container, key) or []
        audit_here = [(number, step) for number, step in enumerate(held, start=1) if recipe_tiers.is_audit_step(step)]
        table = owner if place.startswith("T1:") else (recipe_tiers.named_place_index(audit_recipe).get(owner) or ("", "", {}))[1]
        if table == recipe_tiers.METADATA_SCHEMA and audit_here:
            errors.append(f"The audit steps of {place}: {recipe_tiers.METADATA_NOT_A_PLACE}")
            continue
        for number, step in audit_here:
            step_id = step["id"]
            where = f"step {number} of {place} ({step_id})"
            if step_id in seen:
                errors.append(f"The id {step_id} is used twice ({seen[step_id]} and {place}).")
            else:
                seen[step_id] = place
            reason = step.get("comment")
            if not isinstance(reason, str) or not reason.strip():
                errors.append(f"The audit {where} has no reason: comment is a text that is not empty.")
            if step.get("action") not in AUDIT_ACTIONS:
                errors.append(f"The audit {where} is '{step.get('action')}'; an audit step is one of {', '.join(AUDIT_ACTIONS)}.")
            if step.get("action") == action_names.DROP:
                gate = gate or key_drop.DropGate(audit_recipe, plans)
            problem = _key_drop(step, audit_recipe, place, gate)
            if problem:
                errors.append(f"The audit {where}: {problem}")
    for place, container, key, _ in _holders(audit_recipe):
        for step in recipe_tiers.audit_before_own(container, key):
            errors.append(f"The audit step {step.get('id')} of {place} stands before one of the recipe's own steps; an audit step stands after every one of them (D-1294).")
    for place, kind in _unread_audit_steps(audit_recipe):
        errors.append(f"An audit step is written at {place}, where no list of steps is read ({kind}): nothing would run it.")
    errors.extend(_made_place_errors(audit_recipe, original_recipe))
    errors.extend(_differences(_normal(original_recipe), restored(audit_recipe, original_recipe), ""))
    return errors
