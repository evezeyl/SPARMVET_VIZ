"""The audit steps written at a place (HOME audit): the node, the bucket, the audit copy they make, the words of a place and the records of the export.

Pure: no Shiny, no file, no engine call.

FLOW-3 (2026-11-27): the dialog that offered the places of a step as tick lines ("At a table this plot is built from", with its path, its reach and its choice rule) is gone with the pop-up
(D-0662, D-0675): the places are chosen in "Path of the data" (`lineage_layout`, `trial_handlers`), and the rule of places (at most one place on a path, the first places of several original tables
together) is `RecipeGraph.chosen_places_problem`, written once in `utils.recipe_graph`.

THE NODES THAT ARE WRITTEN AT A PLACE (`place_nodes`, `audit_copy_for`, `nodes_signature`): the audit node of HOME (`session_manager.make_audit_step`) with a `place` (`T1:<table>`,
`T2:<named T2 id>` or `T3:<named T3 id>`: the three tiers are ONE mechanism; a plot is never a place, D-1456) and the plot it was started from (`started_from`), kept in ONE flat list (`home_state["audit_pipeline"]`, FLOW-3 stage B; PROVISIONAL name). A decision written for several plots or
tables is one node per place, all with the id of the decision (removal by that id removes them all). The audit copy of the recipe (`utils.audit_copy`) is made from them, in the
order they were committed, by the translation of the node into the registered action (`utils.t3_translator`, the one translation of the export too); the reason of the
node is the `comment` of the step, which also carries the audit id (D-1280). The copy is the original plus audit steps and nothing else (`add_step` refuses an action that is not a filter or a column drop,
a key dropped where a later join reads it, a place that does not exist).

Consumed by: app/handlers/audit_stack.py, app/handlers/home_theater.py, app/handlers/export_handlers.py, app/modules/audit_view.py (the run of the copy), app/tests/test_audit_places.py. If deleted: no audit step can be written at a place.

# @deps
# provides: function:audit_comment, function:steps_by_place_yaml, function:place_line, function:plots_below, function:nodes_reaching_plot, function:steps_changing_table, function:steps_changing_place, function:place_nodes, function:reaches_places, function:effective_place, function:audited_shape, function:audit_copy_for, function:node_facts, function:nodes_signature, function:place_words, function:place_namer, function:place_step_records, function:nodes_reaching_node, class:PlaceLine, class:PlaceLines
# consumes: app/modules/metadata_update.py (SET_ASIDE: S7, a step set aside is not applied), libs/utils/src/utils/display_names.py (place_line), libs/utils/src/utils/recipe_graph.py (RecipeGraph: places, below, chosen_places_problem, lineage_back), libs/utils/src/utils/plan_book.py (PlanBook, Plan), libs/utils/src/utils/audit_copy.py (start_audit, add_step), libs/utils/src/utils/t3_translator.py (translate_t3_node), app/modules/renamed_keys.py (audit_step_defect, FIX_IN_APP)
# consumed_by: app/handlers/audit_stack.py, app/handlers/trial_handlers.py, app/handlers/home_theater.py, app/handlers/export_handlers.py, app/modules/session_manager.py, app/modules/audit_view.py, app/tests/test_audit_places.py
# doc: .claude/design/spaces/HOME.md sections 8, 11, 13, .claude/design/studies/whole_picture_2026-11/PATHS_AND_DERIVED_AGREED.md
# @end_deps
"""
from __future__ import annotations

import hashlib
from datetime import datetime
import json
from typing import Any, Callable, Dict, Iterable, List, Optional, Tuple

from utils.t3_translator import UntranslatableNode, translate_t3_node
from utils import display_names
from utils.recipe_tiers import PLACE_KINDS, PLOT_STEPS, named_place_index, tier_number
from app.modules import place_path
from app.modules.renamed_keys import FIX_IN_APP, audit_step_defect
from app.modules.metadata_update import SET_ASIDE
from utils.audit_copy import AuditCopy, AuditCopyError, add_step, add_step_for_plot, require_reason, start_audit
from utils.plan_book import PlanBook
from utils.recipe_graph import RecipeGraph

def plots_below(graph: RecipeGraph, places: Iterable[str]) -> List[str]:
    """The plots that read any of the places, each once, in the order of the recipe: the plots whose figure hangs on the place or on a node below it (`RecipeGraph.plots_reading`,
    D-1475: a step at a place reaches its descendants, and the screen lists the readers). A plot is never a place. KeyError for an id that is not a node."""
    reached = set()
    for nid in places:
        reached.update(graph.plots_reading(nid))
    return [plot for plot in graph.plots() if plot in reached]


def reaches_places(graph: RecipeGraph, node: dict, places: set) -> bool:
    """Whether the audit node changes the table of a node whose own place and places above it are `places`.

    A step for every plot (no `for_plot`) is written at its place and reaches that place and everything built from it. A step for ONE plot (`for_plot`, D-1469, D-1612) reaches only the place the plot
    reads and the plot: in the graph that holds the place the audit made for it (`audited_shape`) that is `graph.plot_from(plot)`, the shared place it started from is NOT reached. In the graph of the
    original recipe, which has no such place, `plot_from` is the place the plot read before: the answer there is only an upper bound (a reader of the original graph that must know asks the shape)."""
    plot = node.get("for_plot")
    if not plot:
        return (node.get("place") or "") in places
    return graph.has_node(f"P:{plot}") and graph.plot_from(plot) in places


def steps_changing_place(graph: RecipeGraph, nodes: Iterable[dict], node_id: str) -> List[dict]:
    """The audit nodes whose place makes the table at `node_id` differ: a step written at the node itself or at a place it is built from (a joined table reads the tier 1 of its tables,
    so a step at the named T2 of one of them does not reach it); a step for one plot only at the place the plot reads and the plot (`reaches_places`). In the order given (the export says which steps
    made the audited file differ from the original). A node whose place the graph does not have changes nothing. KeyError for an id that is not a node."""
    places = {node_id} | set(graph.lineage_back(node_id))
    return [n for n in nodes if reaches_places(graph, n, places)]


def steps_changing_table(graph: RecipeGraph, nodes: Iterable[dict], table: str, tier: str) -> List[dict]:
    """`steps_changing_place` for the tier 1 of a table (`tier` "T1"). A table has several named T2s now, so there is no "T2 of a table": ask `steps_changing_place` with the node of the
    named place (S6 reads this for the export)."""
    if tier != "T1":
        raise ValueError("tier is T1; a named T2 or T3 is asked by its node id with steps_changing_place")
    return steps_changing_place(graph, nodes, f"T1:{table}")


def nodes_reaching_plot(graph: RecipeGraph, nodes: Iterable[dict], plot_id: str) -> List[dict]:
    """The audit nodes whose place the plot is built from: the place its `from:` names or a place above it. In the order given; a node whose place the graph does not have reaches no plot.
    A plot has no place of its own (D-1456: a step never lives on a plot)."""
    built_from = set(graph.lineage_back(f"P:{plot_id}"))
    return [node for node in nodes if (node.get("for_plot") in (None, "", plot_id)) and (node.get("place") or "") in built_from]


def nodes_reaching_node(graph: RecipeGraph, nodes: Iterable[dict], node_id: str) -> List[dict]:
    """The audit nodes whose place the node `node_id` (a tier 1, a named T2 or a named T3) is built from: the place itself or a place above it. In the order given; a node whose place the
    graph does not have reaches nothing. HOME's table views ask it, so a step that cannot run elsewhere is not the error of a table it does not reach."""
    return steps_changing_place(graph, nodes, node_id)


# ---------------------------------------------------------------------------------------------------------------------
# The nodes written at a place, and the audit copy they make
# ---------------------------------------------------------------------------------------------------------------------


def effective_place(graph: RecipeGraph, node: dict) -> str:
    """The place the audit node is really written at in `graph`: its `place`, or for a step for one plot the place that plot reads (the place the audit made for it, or the plot's own place), which
    only a graph made by `audited_shape` holds (D-1514, D-1612). The place marked as holding the step, and the place the step's table is shown at."""
    plot = node.get("for_plot")
    if plot and graph.has_node(f"P:{plot}"):
        return graph.plot_from(plot)
    return node.get("place") or ""


def audited_shape(original_raw: dict, nodes: Iterable[dict], plans: Optional[PlanBook] = None) -> dict:
    """The recipe whose PLACES are the original's and the ones the audit made for steps "this plot only" (D-1514, D-1612), as a resolved dictionary: what the lineage and the graph of HOME's Audit mode
    are made from, so that the place a step for one plot made is a place of the path of the data (listed, drawn, shown, read by its plot). It is the audit copy of the nodes that carry `for_plot` alone;
    the steps for every plot are not in it (they are marks on places and tables the views read from the audit run). The original recipe itself when no node carries `for_plot`.
    Raises what `audit_copy_for` raises."""
    chosen = [n for n in nodes if n.get("for_plot")]
    return audit_copy_for(original_raw, chosen, plans).recipe if chosen else original_raw


def place_nodes(steps: Iterable[dict]) -> List[dict]:
    """The committed audit nodes written at a place (the flat list of the audit steps) that APPLY: active and not set aside, in the order they were committed.

    S7 (D-0715): a step that cannot run on the metadata the session reads now is set aside (`metadata_update.SET_ASIDE`) and is not applied: this is the one place that leaves
    it out, so the audit copy, the plots, the tables, the trial and the export never apply it. The full list (the cards, the session save) still holds it."""
    return [n for n in (steps or []) if n.get("place") and n.get("active", True) and not n.get(SET_ASIDE)]


def step_key(node: dict) -> Tuple[Any, ...]:
    """What makes a step the same step: its place, kind and parameters (not its id, reason or date). The one comparison: `nodes_signature` and the trial's "same step" warning (D-0819) both use it."""
    return (node.get("place"), node.get("node_type"), json.dumps(node.get("params") or {}, sort_keys=True, default=str))


def nodes_signature(nodes: Iterable[dict]) -> Tuple[Any, ...]:
    """What decides the DATA of the audit copy: for each node its id, place, kind and parameters (not the reason, not the date). Two lists with the same signature build the same tables."""
    return tuple((n.get("id"), *step_key(n)) for n in nodes)


NOTE_PREFIX = "Note at this place: "


def _local_day(when: str) -> str:
    """The day (YYYY-MM-DD) written in an ISO 8601 moment, as written (its own offset, no conversion); "" for an empty or invalid text."""
    if not when:
        return ""
    try:
        return datetime.fromisoformat(when).date().isoformat()
    except ValueError:
        return ""


def audit_comment(node: dict) -> str:
    """The `comment` of the audit step(s) of a node (D-1291): "<reason>; Note at this place: <note>; <date>". The note part is left out when the place has no note (a note of spaces only
    is none); the date part is the DAY of "User verified" (D-1312: the local day written in `verified_at`, no conversion to UTC; only a pointer for the user, `audit_steps.yaml` keeps the full moment) and is left out for a node that has none or whose `verified_at` is not a valid ISO 8601 moment (never a broken date). Nothing
    reads the comment back into its parts (it is text for people; the records are in `audit_steps.yaml`), so a "; " inside the reason or the note changes nothing."""
    require_reason(node.get("reason"))   # before the comment is built: "; <date>" must not pass for a reason
    parts = [node["reason"]]
    note = str(node.get("place_note") or "").strip()
    if note:
        parts.append(NOTE_PREFIX + note)
    when = str(node.get("verified_at") or "").strip()
    day = _local_day(when)
    if day:
        parts.append(day)
    return "; ".join(parts)


def node_facts(node: dict) -> dict:
    """What an error about the audit step `node` carries (`AuditCopyError`): its id, its place, the reason given for it, the step in a few words and the plot it was sent for (PROVISIONAL words)."""
    params = node.get("params") or {}
    words = str(node.get("node_type") or "step") + (" " + ", ".join(f"{k}: {v}" for k, v in params.items()) if isinstance(params, dict) and params else "")
    return {"step_id": None if node.get("id") is None else str(node["id"]), "place": node.get("place") or None, "reason": node.get("reason") or None,
            "step_words": words, "plots": [node["for_plot"]] if node.get("for_plot") else []}


def _audit_label(listed: List[dict]) -> str:
    """The 8 hex characters shared by every step id of the audit copy made from `listed` (a label made from the ids of the nodes; `audit_copy_for`)."""
    return hashlib.sha256("|".join(str(n.get("id")) for n in listed).encode("utf-8")).hexdigest()[:8]


def node_of_copy_step(nodes: Iterable[dict]) -> Dict[str, Any]:
    """Which node (its id, the one `audit_steps.yaml` holds) each step of the audit copy made from `nodes` comes from: `{audit_<label>_<k>: node id}`. The copy writes the steps of the
    nodes in the order of the list, `k` counting every step it creates (`audit_copy_for`, `translate_t3_node`), so the same count gives the same ids; the two ids of one step are otherwise
    unrelated (the copy's id is made from all the node ids together). A node that cannot be translated is left out: the copy was not built from it either."""
    listed = list(nodes)
    label = _audit_label(listed)
    found: Dict[str, Any] = {}
    number = 0
    for node in listed:
        try:
            count = len(translate_t3_node(node))
        except UntranslatableNode:
            continue
        for _ in range(count):
            number += 1
            found[f"audit_{label}_{number}"] = node.get("id")
    return found


def audit_copy_for(original_raw: dict, nodes: Iterable[dict], plans: Optional[PlanBook] = None) -> AuditCopy:
    """The audit copy of a recipe that holds one audit step for each action of each node, at the place of the node, in the order of the list.

    The 8 characters of the ids of the steps come from the ids of the nodes (a label, in no key: `audit_copy.start_audit`). `plans` is the engine's plan book of the ORIGINAL
    recipe, for the rule of a key drop (`add_step`). Raises `AuditCopyError` (a step the app cannot apply: a type it does not know or a step that lacks what it needs, see `renamed_keys.audit_step_defect`; a place that does not exist, an action an audit may not use, a key dropped where a later join reads
    it, a node without a reason) or `UntranslatableNode` (a node that has no registered action), each with a plain sentence, and builds nothing then.
    The `comment` of each step is `audit_comment(node)` (D-1291, D-1280: one form in HOME's copy and in the export)."""
    listed = list(nodes)
    label = _audit_label(listed)
    audit = start_audit(original_raw, label)
    for number, node in enumerate(listed, start=1):
        defect = audit_step_defect(node)
        if defect:                                   # a step the app cannot apply is refused with a plain message, never skipped (the one rule of the list and the files)
            reason = f', reason: "{node["reason"]}"' if node.get("reason") else ""
            raise AuditCopyError(f"The audit step {number} (id {node.get('id', '?')}{reason}) at {place_words(node.get('place', ''))} is refused: {defect}. Fix: {FIX_IN_APP}.", **node_facts(node))
        try:
            for step in translate_t3_node(node):
                if node.get("for_plot"):      # "this plot only" (D-1469): the place is the one the plot is the only reader of, else the empty place the audit makes (PROVISIONAL key of the node)
                    add_step_for_plot(audit, node["for_plot"], step, audit_comment(node), plans)
                else:
                    add_step(audit, node["place"], step, audit_comment(node), plans)
        except UntranslatableNode as untranslatable:     # the step it concerns travels with the error (the export fills its notice from it)
            for key, value in node_facts(node).items():
                setattr(untranslatable, key, value)
            raise
        except AuditCopyError as problem:   # say which step it is: the export writes this sentence into its ERROR.txt
            reason = f', reason: "{node["reason"]}"' if node.get("reason") else ", no reason"
            raise AuditCopyError(f"The audit step {number} (id {node.get('id', '?')}{reason}) at {place_words(node.get('place', ''))} is refused: {problem}", recipe_fault_place=problem.recipe_fault_place, **node_facts(node)) from problem
    return audit


# ---------------------------------------------------------------------------------------------------------------------
# What the export says and writes of these steps (demo step 4)
# ---------------------------------------------------------------------------------------------------------------------


def place_namer(graph: RecipeGraph, raw: Any) -> Callable[[str], str]:
    """The function that names a place in the export report: the SAME function HOME uses on its screen (`place_path.place_text_with_table`: "T2: <ui_label>", "T1: <table>"), so the report and the
    screen cannot drift (D-1704). A place the recipe does not have is named by its id, never by another place; an empty place by an empty text."""
    return lambda place: place_path.place_text_with_table(graph, raw, place) if place else ""


def place_words(place: str) -> str:
    """A place in plain words for a message where no recipe is at hand (NOT the export report: that uses `place_namer`, D-1704): `T1:ResFinder` is "Table ResFinder (tier 1)", `T2:one_row` is "Place one_row (tier 2)", `T3:per_country` is "Place per_country (tier 3)". The words of
    a named place say its id (no recipe is at hand here); `place_line` says its `ui_label`. PROVISIONAL words."""
    tier, _, name = (place or "").partition(":")
    if tier == "T1" and name:
        return f"Table {name} (tier 1)"
    if tier in ("T2", "T3") and name:
        return f"Place {name} (tier {tier[1:]})"
    if tier == PLOT_STEPS and name:
        return f"Steps for one plot {name} (tier 3)"      # PROVISIONAL words
    return str(place)


def place_line(place: str, raw: Any) -> str:
    """The place of an audit step as the lineage panel writes a node: "ResFinder: Table, T1", "Multi-resistant samples per country: Place, T3" (the `ui_label` of a named place, the
    shown name of a table, `utils.display_names`). A place the recipe does not have keeps its readable id; an empty or unreadable place is returned as it is. PROVISIONAL words."""
    tier, _, name = (place or "").partition(":")
    if not name or tier not in PLACE_KINDS:
        return str(place)
    if tier == "T1":
        return display_names.tagged_name(display_names.shown_name(display_names.shown_names(raw), display_names.TABLE, name), 1)
    held = named_place_index(raw).get(name)
    label = display_names.readable_name(held[2].get("ui_label"), name) if held else display_names.readable_name(None, name)
    return f"{label}: Place, T{tier_number(tier)}"


def place_step_records(graph: RecipeGraph, nodes: Iterable[dict], raw: Any) -> List[Dict[str, Any]]:
    """One record per committed node written at a place, in commit order, for `audit_steps.yaml`, the README and the report: id, place (as a node id and in words), the plot it was
    started from, the action it is (`node_type`) with its parameters, the reason, the date it was APPLIED (`applied_at`; `created_at`, the staging time, for a step stored before that key existed) and the plots built from the place (`plots`), and, for a step added with "Confirm and add", `user_verified`, `verified_at`, `verified_by`, `decision_places` and the rows and columns before and after at the place (D-0782). A place the graph does not have lists no plot."""
    records: List[Dict[str, Any]] = []
    name_of = place_namer(graph, raw)      # `raw`: the recipe the graph was built from; the place is named as HOME names it (D-1704)
    for node in nodes:
        place = node.get("place") or ""
        records.append({
            "id": node.get("id"), "place": place, "place_words": name_of(place), "started_from": (node.get("started_from") or "").removeprefix("subtab_"),
            "action": node.get("node_type", "unknown"), "params": dict(node.get("params") or {}), "reason": node.get("reason", ""),
            "committed_at": node.get("applied_at") or node.get("created_at", ""),
            "plots": [node["for_plot"]] if node.get("for_plot") else (plots_below(graph, [place]) if graph.has_node(place) else []),
        })
        if "user_verified" in node:        # a step added with "Confirm and add" says that its place was user verified (D-0782 point 2); a step of the old way carries nothing
            records[-1]["user_verified"] = bool(node["user_verified"])
            if node.get("verified_at"):
                records[-1]["verified_at"] = node["verified_at"]
            if "verified_by" in node:
                records[-1]["verified_by"] = node["verified_by"]
        for extra in ("decision_places", "rows_before", "rows_after", "columns_before", "columns_after", "place_note", "remeasured", "set_aside"):   # what the decision was tried at and what the user saw at this place (D-0782 point 5); S7: measured again after a metadata update, or set aside
            if extra in node:
                records[-1][extra] = list(node[extra]) if extra == "decision_places" else node[extra]
    return records


def steps_by_place_yaml(records: Iterable[dict]) -> List[Dict[str, Any]]:
    """The `steps_by_place` list of `audit_steps.yaml` from the records of `place_step_records`: the parameters of a step sit in the step itself (flat), next to the action. The importer's check reads this shape (`renamed_keys.refused_audit_step_problem(..., type_key="action", flat=True)`): one function writes it, so the two cannot differ."""
    return [
        {"id": r["id"], "written_at": r["place"], "written_at_words": r["place_words"], "started_from_plot": r["started_from"],
         "action": r["action"], **r["params"], "reason": r["reason"], "committed_at": r["committed_at"],
         "plots_built_from_it": r["plots"],
         **({"user_verified": r["user_verified"], **({"verified_at": r["verified_at"]} if r.get("verified_at") else {}), **({"verified_by": r["verified_by"]} if "verified_by" in r else {})}
            if "user_verified" in r else {}),
         **{k: r[k] for k in ("decision_places", "rows_before", "rows_after", "columns_before", "columns_after", "place_note", "remeasured", "set_aside",
                       "what", "rows_removed", "samples_removed", "samples_removed_note", "date") if k in r}}
        for r in records
    ]

