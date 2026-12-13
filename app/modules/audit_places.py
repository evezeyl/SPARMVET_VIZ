"""The audit steps written at a place (HOME audit): the node, the bucket, the audit copy they make, the words of a place and the records of the export.

Pure: no Shiny, no file, no engine call.

FLOW-3 (2026-11-27): the dialog that offered the places of a step as tick lines ("At a table this plot is built from", with its path, its reach and its choice rule) is gone with the pop-up
(D-0662, D-0675): the places are chosen in "Path of the data" (`lineage_layout`, `trial_handlers`), and the rule of places (at most one place on a path, the first places of several original tables
together) is `RecipeGraph.chosen_places_problem`, written once in `utils.recipe_graph`.

THE NODES THAT ARE WRITTEN AT A PLACE (`place_nodes`, `audit_copy_for`, `nodes_signature`): the audit node of HOME (`session_manager.make_audit_step`) with a `place` (`T1:<table>`,
`T2:<table>` or `T3:<plot>`: the three tiers are ONE mechanism) and the plot it was started from (`started_from`), kept in ONE flat list (`home_state["audit_pipeline"]`, FLOW-3 stage B; PROVISIONAL name). A decision written for several plots or
tables is one node per place, all with the id of the decision (removal by that id removes them all). The audit copy of the recipe (`utils.audit_copy`) is made from them, in the
order they were committed, by the translation of the node into the registered action (`utils.t3_translator`, the one translation of the export too); the reason of the
node is the `comment` of the step, which also carries the audit id (D-1280). The copy is the original plus audit steps and nothing else (`add_step` refuses an action that is not a filter or a column drop,
a key dropped where a later join reads it, a place that does not exist).

Consumed by: app/handlers/audit_stack.py, app/handlers/home_theater.py, app/handlers/export_handlers.py, app/modules/audit_view.py (the run of the copy), app/tests/test_audit_places.py. If deleted: no audit step can be written at a place.

# @deps
# provides: function:audit_comment, function:steps_by_place_yaml, function:place_line, function:plots_below, function:nodes_reaching_plot, function:steps_changing_table, function:own_plot_place, function:place_nodes, function:audit_copy_for, function:nodes_signature, function:place_words, function:place_step_records, function:bake_place_steps, function:_recipe_with_audit_steps, function:audit_recipe_of, function:audit_recipe_sentence, function:t3_file_sentence, function:nodes_reaching_node, class:PlaceLine, class:PlaceLines
# consumes: app/modules/flat_recipe.py (flat_recipe_of: the one-file writer, D-0975), app/modules/metadata_update.py (SET_ASIDE: S7, a step set aside is not applied), libs/utils/src/utils/display_names.py (place_line), libs/utils/src/utils/recipe_graph.py (RecipeGraph: places, below, chosen_places_problem, lineage_back), libs/utils/src/utils/plan_book.py (PlanBook, Plan), libs/utils/src/utils/audit_copy.py (start_audit, add_step, all_audit_steps), libs/utils/src/utils/recipe_tiers.py (collection_body, plot_entry), libs/utils/src/utils/t3_translator.py (translate_t3_node), app/modules/renamed_keys.py (audit_step_defect, FIX_IN_APP)
# consumed_by: app/handlers/audit_stack.py, app/handlers/trial_handlers.py, app/handlers/home_theater.py, app/handlers/export_handlers.py, app/modules/session_manager.py, app/modules/audit_view.py, app/tests/test_audit_places.py
# doc: .claude/design/spaces/HOME.md sections 8, 11, 13, .claude/design/studies/whole_picture_2026-11/PATHS_AND_DERIVED_AGREED.md
# @end_deps
"""
from __future__ import annotations

import hashlib
from datetime import datetime
import json
from typing import Any, Dict, Iterable, List, Optional, Tuple

from utils.t3_translator import translate_t3_node
from app.modules.flat_recipe import flat_recipe_of
from utils import display_names, recipe_tiers
from app.modules.renamed_keys import FIX_IN_APP, audit_step_defect
from app.modules.metadata_update import SET_ASIDE
from utils.audit_copy import AuditCopy, AuditCopyError, add_step, all_audit_steps, require_reason, start_audit
from utils.plan_book import PlanBook
from utils.recipe_graph import RecipeGraph

def plots_below(graph: RecipeGraph, places: Iterable[str]) -> List[str]:
    """The plots that are built from any of the places, each once, in the order of the recipe: the plots below a table's place, and the plot of a `T3:<plot>` place itself
    (its own tier 3 is where it reads). KeyError for an id that is not a node."""
    reached = set()
    for nid in places:
        reached.update(graph.below(nid))
        if graph.node(nid).kind == "T3":
            reached.add(nid)
    return [graph.node(n).name for n in graph.nodes() if n in reached and graph.node(n).kind == "T3"]


def steps_changing_table(graph: RecipeGraph, nodes: Iterable[dict], table: str, tier: str) -> List[dict]:
    """The audit nodes whose place makes the table `table` differ at `tier` (`T1` or `T2`): a step at the tier 1 of the table or of a table it is built from, and (for `T2`) a
    step at its own tier 2. A step at a plot's tier 3 changes no table; a table beside the place is changed by none. In the order given (the export says which steps made the
    audited file differ from the original)."""
    if tier not in ("T1", "T2"):
        raise ValueError("tier is T1 or T2")
    here = f"T1:{table}"
    places = {here} | {n for n in graph.lineage_back(here) if graph.node(n).kind == "T1"}
    if tier == "T2":
        places.add(f"T2:{table}")
    return [n for n in nodes if (n.get("place") or "") in places]


def own_plot_place(plot_id: str) -> str:
    """The place of a plot's own tier 3: `T3:<plot>`."""
    return f"T3:{plot_id}"


def nodes_reaching_plot(graph: RecipeGraph, nodes: Iterable[dict], plot_id: str) -> List[dict]:
    """The audit nodes whose place the plot is built from: a place of its own tier 3, or a table place above it. In the order given; a node whose place the
    graph does not have reaches no plot."""
    plot_node = own_plot_place(plot_id)
    found: List[dict] = []
    for node in nodes:
        place = node.get("place") or ""
        if place == plot_node or (graph.has_node(place) and plot_node in graph.below(place)):
            found.append(node)
    return found


def nodes_reaching_node(graph: RecipeGraph, nodes: Iterable[dict], node_id: str) -> List[dict]:
    """The audit nodes whose place the node `node_id` (a table's `T1:<table>` or `T2:<table>`) is built from: the place itself or a place above it. In the order given; a node
    whose place the graph does not have reaches nothing. HOME's T1 and T2 views ask it, so a step that cannot run elsewhere is not the error of a table it does not reach."""
    found: List[dict] = []
    for node in nodes:
        place = node.get("place") or ""
        if place == node_id or (graph.has_node(place) and node_id in graph.below(place)):
            found.append(node)
    return found


# ---------------------------------------------------------------------------------------------------------------------
# The nodes written at a place, and the audit copy they make
# ---------------------------------------------------------------------------------------------------------------------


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


def audit_copy_for(original_raw: dict, nodes: Iterable[dict], plans: Optional[PlanBook] = None) -> AuditCopy:
    """The audit copy of a recipe that holds one audit step for each action of each node, at the place of the node, in the order of the list.

    The 8 characters of the ids of the steps come from the ids of the nodes (a label, in no key: `audit_copy.start_audit`). `plans` is the engine's plan book of the ORIGINAL
    recipe, for the rule of a key drop (`add_step`). Raises `AuditCopyError` (a step the app cannot apply: a type it does not know or a step that lacks what it needs, see `renamed_keys.audit_step_defect`; a place that does not exist, an action an audit may not use, a key dropped where a later join reads
    it, a node without a reason) or `UntranslatableNode` (a node that has no registered action), each with a plain sentence, and builds nothing then.
    The `comment` of each step is `audit_comment(node)` (D-1291, D-1280: one form in HOME's copy and in the export)."""
    listed = list(nodes)
    label = hashlib.sha256("|".join(str(n.get("id")) for n in listed).encode("utf-8")).hexdigest()[:8]
    audit = start_audit(original_raw, label)
    for number, node in enumerate(listed, start=1):
        defect = audit_step_defect(node)
        if defect:                                   # a step the app cannot apply is refused with a plain message, never skipped (the one rule of the list and the files)
            reason = f', reason: "{node["reason"]}"' if node.get("reason") else ""
            raise AuditCopyError(f"The audit step {number} (id {node.get('id', '?')}{reason}) at {place_words(node.get('place', ''))} is refused: {defect}. Fix: {FIX_IN_APP}.")
        try:
            for step in translate_t3_node(node):
                add_step(audit, node["place"], step, audit_comment(node), plans)
        except AuditCopyError as problem:   # say which step it is: the export writes this sentence into its ERROR.txt
            reason = f', reason: "{node["reason"]}"' if node.get("reason") else ", no reason"
            raise AuditCopyError(f"The audit step {number} (id {node.get('id', '?')}{reason}) at {place_words(node.get('place', ''))} is refused: {problem}") from problem
    return audit


# ---------------------------------------------------------------------------------------------------------------------
# What the export says and writes of these steps (demo step 4)
# ---------------------------------------------------------------------------------------------------------------------


def place_words(place: str) -> str:
    """A place in plain words: `T1:ResFinder` is "Table ResFinder (tier 1)", `T3:amr_heatmap` is "Plot amr_heatmap (tier 3)"."""
    tier, _, name = (place or "").partition(":")
    if tier in ("T1", "T2") and name:
        return f"Table {name} (tier {tier[1:]})"
    return f"Plot {name} (tier 3)" if tier == "T3" and name else str(place)


def place_line(place: str, raw: Any) -> str:
    """The place of an audit step as the lineage panel writes a node: "ResFinder: Table, T1", "Year Distribution: Result data, T3" (the same names, `utils.display_names`). A place the recipe does
    not have keeps its readable id; an empty or unreadable place is returned as it is. PROVISIONAL words."""
    tier, _, name = (place or "").partition(":")
    if not name or tier not in ("T1", "T2", "T3"):
        return str(place)
    kind = display_names.PLOT if tier == "T3" else display_names.TABLE
    return display_names.tagged_name(display_names.shown_name(display_names.shown_names(raw), kind, name), tier == "T3", int(tier[1]))


def t3_file_sentence(folder: str, plot_id: str, audited: bool, recipe_steps: bool, reads: str = "T2") -> str:
    """One plain sentence for a `T3_data_<plot>.tsv` file of the export: which table it is (D-1269: a file is written for EVERY plot). A plot is drawn from this table, so it is part of the Result; a recipe's own
    tier-3 steps are never called audit steps (PROVISIONAL words). `audited`: an audit step reaches the plot; `recipe_steps`: the recipe writes tier-3 steps of its own for the plot; `reads`: for a plot with no step of
    its own, the tier of the table it reads ("T1" or "T2")."""
    path = f"{folder}/T3_data_{plot_id}.tsv"
    if audited and recipe_steps:
        what = "the table of this plot after its own steps of the recipe and after the audit steps"
    elif audited:
        what = "the table of this plot after the audit steps (the recipe writes no tier-3 step of its own for this plot)"
    elif recipe_steps:
        what = "the table of this plot after its own steps of the recipe (no audit step reaches this plot; this is the Result, not audited content)"
    elif reads == "T1":
        what = f"the table this plot reads, unchanged: the raw table (T1, {folder}/T1_data.tsv), because the recipe has no tier-2 step for it; no tier-3 step and no audit step reaches this plot"
    else:
        what = f"the table this plot reads, unchanged: the Result (T2, {folder}/T2_data.tsv); no tier-3 step and no audit step reaches this plot"
    return f"{path}: {what}."


def place_step_records(graph: RecipeGraph, nodes: Iterable[dict]) -> List[Dict[str, Any]]:
    """One record per committed node written at a place, in commit order, for `audit_steps.yaml`, the README and the report: id, place (as a node id and in words), the plot it was
    started from, the action it is (`node_type`) with its parameters, the reason, the date it was APPLIED (`applied_at`; `created_at`, the staging time, for a step stored before that key existed) and the plots built from the place (`plots`), and, for a step added with "Confirm and add", `user_verified`, `verified_at`, `verified_by`, `decision_places` and the rows and columns before and after at the place (D-0782). A place the graph does not have lists no plot."""
    records: List[Dict[str, Any]] = []
    for node in nodes:
        place = node.get("place") or ""
        records.append({
            "id": node.get("id"), "place": place, "place_words": place_words(place), "started_from": (node.get("started_from") or "").removeprefix("subtab_"),
            "action": node.get("node_type", "unknown"), "params": dict(node.get("params") or {}), "reason": node.get("reason", ""),
            "committed_at": node.get("applied_at") or node.get("created_at", ""),
            "plots": plots_below(graph, [place]) if graph.has_node(place) else [],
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
         **{k: r[k] for k in ("decision_places", "rows_before", "rows_after", "columns_before", "columns_after", "place_note", "remeasured", "set_aside") if k in r}}
        for r in records
    ]


def _recipe_with_audit_steps(raw: dict, nodes: Iterable[dict], plans: PlanBook) -> dict:
    """The ONE form (D-1280): the audit copy of HOME itself (`audit_copy_for`) written as one file (`flat_recipe_of`): each audit step is a plain step at the END of its tier, carrying
    its audit id (`audit_<8 hex>_<k>`, the same ids HOME shows) and its reason as its own `comment` (followed by the optional note of the place, D-0782 point 1); the table or plot says so in its `comment`, with the ids of the audit steps. The day,
    the verification and the node ids are in `audit_steps.yaml` (`place_step_records`), not in the recipe. The argument is not changed; the loader's root-level `plots` mirror is
    left out. Raises what `audit_copy_for` raises (`AuditCopyError`: a defective step, a place the recipe does not have, the metadata, a join key dropped where a join reads it, a missing
    reason; `UntranslatableNode`)."""
    listed = list(nodes)
    audit = audit_copy_for(raw, listed, plans)    # the same checks as "Add to audit pipeline" (one function, no second copy of the rules): a step of an old, edited or damaged session file is refused here, never written
    # the one-file writer (`flat_recipe`): a deep copy without the loader's root-level `plots` mirror (a recipe written with it does not load again), the same writer as the session's copy
    baked = flat_recipe_of(audit.recipe)
    made = sorted(all_audit_steps(baked), key=lambda found: int(found.step_id.rsplit("_", 1)[1]))      # the order the steps were created in: the nodes in order, each with the steps it translates to
    node_of: Dict[str, str] = {}
    cursor = 0
    for node in listed:
        for found in made[cursor:cursor + len(translate_t3_node(node))]:
            node_of[found.step_id] = str(node.get("id"))
        cursor += len(translate_t3_node(node))
    written: Dict[Tuple[str, str], List[str]] = {}
    for found in made:
        tier, _, name = found.place.partition(":")
        tier_key = {"T1": "tier1", "T2": "tier2", "T3": "tier3"}[tier]
        written.setdefault((found.place, tier_key), []).append(f"{found.step_id} (step {node_of[found.step_id]} of audit_steps.yaml)")
    for (place, tier_key), ids in written.items():
        tier, name = place.split(":", 1)
        body = _body_of(baked, tier, name)
        note = f"Written by the export: the audit steps {', '.join(ids)} are added at the end of {tier_key}."
        body["comment"] = f"{body['comment']} {note}" if body.get("comment") else note
    return baked


def bake_place_steps(raw: dict, nodes: Iterable[dict], plans: PlanBook) -> dict:
    """A deep copy of the recipe in which each node written at a place is a PLAIN step at the END of that tier (`tier1.steps` or `tier2.steps` of its table, `tier3.steps` of its plot) with its
    reason as its `comment` and NO audit id, so that the recipe alone, under the id of the original and run by the engine with no audit machinery, builds the audited tables and plots (the
    reproducibility part of the export). The table or plot names the ids of its audit steps in its `comment` (the records of `audit_steps.yaml` carry the same ids). It is the audit recipe's
    form (`audit_recipe_of`, D-1280) minus the audit ids: a recipe that is not an audit recipe holds no audit id (ST08), and this one is read as an original recipe. Until the export
    writes one audit file in one part (D-1268, task EXPORT-REPRODUCIBILITY-TWO-PARTS) the two exist. The argument is not changed. Raises what `audit_copy_for` raises.
    `plans`: REQUIRED, the engine's plan book of the ORIGINAL recipe, for the rule of a key drop (a caller without the engine passes `declared_plans.declared_plan_book(graph)` on purpose: names only, stricter)."""
    baked = _recipe_with_audit_steps(raw, nodes, plans)
    for body in _tier_bodies(baked):
        for tier in ("tier1", "tier2", "tier3"):
            held = body.get(tier)
            if isinstance(held, dict) and isinstance(held.get("steps"), list):
                held["steps"] = [{k: v for k, v in step.items() if k != "id"} if recipe_tiers.is_audit_step(step) else step for step in held["steps"]]
    return baked


def _tier_bodies(recipe: dict) -> List[dict]:
    """Every table, join and plot entry of a recipe (the live dictionaries): where a tier is written."""
    return list(recipe_tiers.collection_bodies(recipe).values()) + list(recipe_tiers.plot_entries(recipe).values())


AUDIT_RECIPE_SUFFIX = "_audit"      # the one place that says how the audit recipe is named (D-0977); `name_budget` reads it (D-1126)


def audit_recipe_id(original_id: str) -> str:
    """The id (and file name) of the audit recipe of `original_id` (D-0977)."""
    return f"{original_id}{AUDIT_RECIPE_SUFFIX}"


def audit_recipe_of(raw: dict, nodes: Iterable[dict], original_id: str, made_on: str, plans: PlanBook) -> dict:
    """The AUDIT RECIPE of an export made in Audit mode (D-0622, D-0977; PROVISIONAL form): a copy of the session's FLAT recipe (`raw`, the recipe the view runs: the session's copy of
    its template, flattened once at its import, `recipe_copy`) with every audit step at its place (`_recipe_with_audit_steps`, each step carrying its audit id and its reason), under the id `<original id>_audit`
    (D-0977; the id equals the file name, ADR-092) and an `info` that says in plain words that it is the audit recipe of the original and names it in `info.audit_of`. Nothing is
    resolved again here: the copy is already one file. It is an ordinary recipe of format 1: the app opens it and runs it like any recipe, with the same data references as the
    original, and running it gives the audited tables and plots. The argument is not changed. Raises what `audit_copy_for` raises."""
    audit = _recipe_with_audit_steps(raw, nodes, plans)
    audit["id"] = audit_recipe_id(original_id)
    info = dict(audit.get("info") or {})
    label = str(info.get("ui_label") or original_id)
    info["ui_label"] = f"{label} (audited)"
    info["audit_of"] = original_id   # D-0354, D-0690: the audit recipe names its original; the set check then reads it as a copy of it (not a clash of plot ids)
    said = f"This is the audit recipe of '{original_id}', made on {made_on}: the original recipe with the audit steps written at their places, each with its audit id and its reason in its own comment. Running it gives the audited tables and plots of the export it came with."
    info["description"] = f"{said} {info['description']}" if info.get("description") else said
    audit["info"] = info
    return audit


def audit_recipe_sentence(path: str, original_id: str) -> str:
    """One plain sentence for the README and the report: which folder holds the audit recipe, that the app opens it like any recipe and that running it gives the audited results (PROVISIONAL words)."""
    return (f"{path} is the audit recipe of '{original_id}': the original recipe with every audit step written at its place, each with its reason in its own comment. It is a recipe like any "
            f"other: the app opens it (put the file in the recipes folder) and running it gives the audited tables and plots of this export. It names no data file: next to it write <audit id>.data.yaml, a copy of the original's example-data file with its first line recipe_id changed to the audit id.")


def _body_of(recipe: dict, tier: str, name: str) -> dict:
    """The table, join or plot entry (the live dictionary of `recipe`) that a place names; KeyError in plain words when the recipe has none."""
    if tier == "T3":
        body = recipe_tiers.plot_entry(recipe, name)
        if not isinstance(body, dict):
            raise KeyError(f"the recipe has no plot '{name}'")
        return body
    body = recipe_tiers.collection_body(recipe, name)
    if not isinstance(body, dict):
        raise KeyError(f"the recipe has no table or join '{name}'")
    return body
