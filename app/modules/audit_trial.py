"""The engine side of TRYING an audit step before it is applied (HOME audit, the review of a step; nothing on screen reads it yet).

The model (ledger D-0656, D-0662, D-0669 to D-0671; `.claude/design/home_audit_what_is_true_now.md`): the user stages a step at one or more places; before applying, its effect is
computed (a TRIAL); applying REUSES the tables the trial computed. This file is that mechanism, pure of Shiny. The screen (the list, the three labels, Compare) is a later slice;
it reads `PlaceTrial.trial_table` and `PlaceTrial.trial_plot`, which match `audit_place_view.Readers`.

WHAT A TRIAL IS. The audit copy of the recipe made from the APPLIED steps plus the TRIED step appended LAST in its place's list (a swapped order changes the key). It is run by
`audit_run.run_audit` into a folder of its own, `<app folder>/audit_trial/<token>`, a sibling of the audit folder (`audit_tables`) and never inside it or inside the original's
folder. WHY its own folder and its own `PlaceAudit`: `AuditRun.audited_place_frames` and `place_lazy` read the stored file of a table with no key check, and the audit folder holds
one file per table; a trial that shared the folder could let the export or an audited view read a tried table. With its own folder and its own instance nothing that reads the audit
folder can reach a tried table (proved byte for byte in `app/tests/test_audit_trial.py`). One folder PER SESSION (a token): two browser tabs on one recipe and one set of data have
the same session and the same audit folder (`home_theater._the_place_audit`), so a trial folder named by recipe or key alone could be emptied
or read by the other tab.

THE PLACEHOLDER REASON. `audit_copy.add_step` refuses an empty reason, so the tried steps carry `TRIAL_REASON` inside the trial copy only. It is in no key (the keys hold the operation
and its order, no reason, no id, no date: `nodes_signature`, `table_keys`), in no stored file and in no session or export: the caller's own nodes are never changed (copies are made).

THE SIGNATURE (`PlaceTrial.signature`): recipe id, the hash of the recipe, the hash of the data, `nodes_signature(applied)` and `nodes_signature(tried)` (id, place, kind and parameters of each
node, no reason: the places are in it). The same signature is "the same trial": `try_step` returns the stored result; another signature (the condition, the places or the applied list changed: a
step removed with the bin) discards the old trial and empties its folder, then computes again.

WHAT THE TRIAL SAYS (`TrialResult`): for each chosen place the rows before and after at that table (rows removed = before - after, computed on the trial's tables: no second calculation); what the step
reaches (the tables and plots built from the places, from the lineage), each tagged `table changed` or `no row changed` by comparing with the audited state BEFORE the step (the applied steps, or the
original when there is none) and, for a column drop, with what changed there BESIDES the column (`ReachItem.besides`, measured: rows, other columns, other values); the error when the step cannot be applied, as a plain sentence (today such an error shows only after Apply).

THE REUSE AT APPLY (`apply_trial`): (a) refuses with a plain reason when the live signature differs from the trial's (something changed since the trial; nothing is moved); (b) moves
(`os.replace`) from the trial folder into the audit folder the stored tables whose key in their footer EQUALS the key now wanted for the list that will be stored (the keys are computed again
from the live recipe and data, with the real reason: never a file by name alone, ADR-089), (c) empties the trial folder, (d) returns the list to store: the applied steps plus the tried ones with the
real reason and `applied_at` set NOW. After that `PlaceAudit.run_of(applied list)` builds nothing and gives the tables of a fresh computation. The reuse covers the tables (tier 1 and tier 2); the Result
data (T3) of a plot of an audit copy is stored nowhere (`orchestrator.materialize_tier3`, PROVISIONAL) and is recomputed when read.

NOTHING LEFT BEHIND: the folder is emptied at discard, at apply and at every change of signature (`PlaceTrial.discard`), and `clean_trials` does it for the callers of "leaving Audit mode",
"restore", "change of recipe" (own folder) and "app start" (every folder: a killed process leaves files until the next start).

WHO OWNS WHAT: the owner of a `PlaceTrial` calls `discard()`; `clean_trials(root, token)` is for a trial whose object is gone. A table taken from `trial_table` or `trial_plot` is never kept across a discard, a new
try or an apply (it is read from the trial folder, which these empty). If the folder was emptied by someone else the object notices (`_alive`): the readers answer None, `try_step` computes again and
`apply_trial` refuses with "Try the step again". Apply is all or nothing for a reader: any failure while moving removes what was moved in and discards the trial (`TrialRefused`, the caller's list is not changed).

`applied_at`: the moment a step was APPLIED, set by `apply_trial` and `with_applied_at` (the staging time is `created_at`). The export's "committed at" reads it and falls back to `created_at` for steps
stored before (`audit_places.place_step_records`); it is an optional key of a step, written in UTC to the second with NO zone suffix, like `created_at` (a known point: the audit-log design will set one form with the zone, until then the stored form is not changed); so the format number of the session file does not change (an older file has no such key and is read as before).

PROVISIONAL (the builder's choices): the words of the sentences; the names; that the content comparison collects both tables (as `audit_run` does for a plot); that a trial that failed is kept as a result
with its error (so a second click does not run again) and is refused at apply; that a stale trial is discarded when `apply_trial` refuses; that the trial folder is named by a token per `PlaceTrial`.

Consumed by: app/tests/test_audit_trial.py (the next slice wires it into app/handlers/home_theater.py). If deleted: nothing on screen, until the next slice.

# @deps
# provides: class:PlaceTrial, class:TrialResult, class:PlaceEffect, class:ReachItem, class:TrialRefused, function:clean_trials, function:new_token, function:with_applied_at, constant:TRIAL_FOLDER, constant:TRIAL_REASON, constant:TABLE_CHANGED, constant:NO_ROW_CHANGED
# consumes: app/modules/app_root.py (FOLDERS), app/modules/audit_view.py (PlaceAudit, AUDIT_ERRORS), app/modules/audit_run.py (AuditRun, compare_shapes, changed_besides, removed_ids, same_table), app/modules/audit_places.py (audit_copy_for, nodes_signature), libs/utils/src/utils/place_names.py (place_namer), app/shared/build.py (TIER1_KEY_META, TIER2_KEY_META, tier1_path_for, tier2_path_for), app/modules/orchestrator.py (DataOrchestrator), libs/utils/src/utils/table_keys.py (load_data_analysis_recipe, loaded_from_resolved), libs/transformer/src/transformer/anchor.py (read_anchor_if_key), libs/utils/src/utils/recipe_graph.py
# consumed_by: app/tests/test_audit_trial.py
# doc: .claude/knowledge/decision_ledger.md (D-0302, D-0630, D-0656, D-0662, D-0669, D-0671), .claude/design/home_audit_what_is_true_now.md, .claude/rules/rules_data_engine.md
# @end_deps
"""
from __future__ import annotations

import contextlib
import copy
import io
import os
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, List, Optional, Sequence, Set, Tuple

from utils.place_names import place_namer
from app.modules.audit_log_use import entity_id_columns
from app.modules.audit_places import audit_copy_for, nodes_signature
from app.modules.removal_facts import FigureFacts, figure_facts, no_value_count
from app.modules.audit_run import AuditRun, changed_besides, compare_shapes, removed_ids, same_table
from app.modules.audit_view import AUDIT_ERRORS, PlaceAudit
from utils.table_keys import load_data_analysis_recipe, loaded_from_resolved
from utils.timestamps import now_iso
from app.modules.orchestrator import DataOrchestrator
from app.shared.build import TIER1_KEY_META, TIER2_KEY_META, tier2_parts, tier3_parts
from transformer.anchor import read_anchor_if_key
from app.modules.app_root import FOLDERS
from app.modules.trial_guard import TRIAL_REASON
from utils.plan_book import PlanBook
from utils.t3_translator import translate_t3_node
from utils.links import is_any_link
from utils.recipe_graph import RecipeGraph, build_graph
from utils.recipe_tiers import NAMED_KINDS, PLACE_KINDS

# The folder (beside `audit_tables`, in the app folder) that holds the trials, one sub-folder per `PlaceTrial` (a token).
TRIAL_FOLDER = FOLDERS["audit_trial"]
# The reason a tried step carries inside the trial copy only (`add_step` refuses an empty one): one constant, in `trial_guard.py`, where the writers of a save, an export and the log refuse it.
# The two tags of what a step reaches. PROVISIONAL words.
TABLE_CHANGED = "table changed"
NO_ROW_CHANGED = "no row changed"


ROW_STEP_TYPES = ("filter_row", "exclusion_row")     # the tried steps that remove lines by a condition


class TrialRefused(Exception):
    """A trial cannot be applied; the message is one plain sentence and nothing was moved or applied."""


@dataclass(frozen=True)
class PlaceEffect:
    """What the tried step does at one chosen place: `place` (a node id), `words` (plain), the rows of that table before the step (the audited state, or the original) and after it."""
    place: str
    words: str
    rows_before: int
    rows_after: int
    state: str
    columns_before: int = 0       # the columns of that table before and after the step: a drop changes these and no row (FLOW-3: a drop is tried like a condition)
    columns_after: int = 0

    @property
    def rows_removed(self) -> int:
        return self.rows_before - self.rows_after

    @property
    def columns_removed(self) -> int:
        return self.columns_before - self.columns_after


@dataclass(frozen=True)
class ReachItem:
    """A table or a plot built from a chosen place: `node` (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`, `PS:<steps for one plot>` or `P:<plot>`), `words`, `kind` ("table" or "plot") and `state` (`table changed` or `no row changed`)."""
    node: str
    words: str
    kind: str
    state: str
    besides: str = ""           # for a column drop: what changed there besides the dropped columns, measured on the two tables (D-0477, D-0927); "" when nothing else did


@dataclass(frozen=True)
class TrialResult:
    """The answer of `try_step`. `error` is a plain sentence when the step cannot be applied (the other fields are then empty), else None."""
    signature: tuple
    effects: Tuple[PlaceEffect, ...] = ()
    reaches: Tuple[ReachItem, ...] = ()
    error: Optional[str] = None
    figures: Tuple[FigureFacts, ...] = ()           # what the tried row steps take away from each figure they reach (`removal_facts`); empty for a column drop
    no_value: Tuple[Tuple[str, int], ...] = ()      # (column, removed lines that had no value in it) for each tried condition
    every_figure: Tuple[FigureFacts, ...] = ()      # the facts of EVERY figure below the places, also of one that loses nothing (the line under a figure says "none of the N")


@dataclass
class _Stored:
    signature: tuple
    run: Optional[AuditRun]
    result: TrialResult
    changed: Set[str]          # the node ids (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`, `PS:<steps for one plot>`, `P:<plot>`) whose table the tried step changes
    pairs: Optional[dict] = None   # {place: (the table before the step, the table with it)} of the places the step is tried at (lazy, read from the trial's folder): the audit log's removed ids come from it


def _plain(text: str) -> str:
    """The sentence of an error with the placeholder reason taken out: the trial copy carries `TRIAL_REASON`, and an error that quotes the step's reason must not show it to the user."""
    return text.replace(f', reason: "{TRIAL_REASON}"', "").replace(TRIAL_REASON, "").replace("  ", " ")


def new_token() -> str:
    """A short name for one session's trial folder."""
    return uuid.uuid4().hex[:12]


def with_applied_at(nodes: Iterable[dict], when: Optional[str] = None) -> List[dict]:
    """Copies of the nodes with `applied_at` set to `when` (now): the moment the steps were APPLIED, not staged (`created_at`). The argument is not changed."""
    stamp = when or now_iso()
    return [{**node, "applied_at": stamp} for node in nodes]


def clean_trials(trial_root: Path, token: Optional[str] = None) -> List[str]:
    """Empty trial folders: the one of `token` when given, every one when not (the start of the app: a killed process leaves its files until then).
    Returns the names that are really gone (a folder that could not be removed is not named). `trial_root` must be a folder named `audit_trial` (anything else is a bug of the caller: a
    recursive delete must never reach another folder). A folder that is not there is not an error. Never touches the audit folder or the original's folder.

    It never raises for the state of the disk (a folder that cannot be read or removed is left and not named: the start of the app must not stop for it). It never follows a link: when
    `audit_trial` is a symbolic link, or the folder of the token is one, nothing is done (a recursive delete of a link's target must not happen); a link inside `audit_trial` is left too.

    WHO CALLS IT. The owner of a `PlaceTrial` calls `PlaceTrial.discard()` (leaving Audit mode, restore, a change of recipe). `clean_trials(root, token)` is for a trial whose object is gone.
    WITHOUT a token it removes EVERY folder, as the start of the app needs; two app processes that share one user place would therefore remove each other's trials when one of them
    starts (a decision for the owner: separate user places, or a process mark in the folder name)."""
    root = Path(trial_root)
    if root.name != TRIAL_FOLDER:
        raise ValueError(f"The trial folder is called '{TRIAL_FOLDER}', not '{root.name}': nothing was removed.")
    if token is not None and (not token or Path(token).name != token or token in (".", "..")):
        raise ValueError(f"'{token}' is not the name of a trial folder: nothing was removed.")
    try:
        if is_any_link(root) or not root.is_dir():
            return []
        victims = ([root / token] if (root / token).exists() or is_any_link(root / token) else []) if token is not None else sorted(root.iterdir())
    except OSError:
        return []
    removed: List[str] = []
    for path in victims:
        try:
            if is_any_link(path):
                continue
            if path.is_dir():
                shutil.rmtree(path, ignore_errors=True)
            else:
                path.unlink(missing_ok=True)
        except OSError:
            pass
        if not path.exists() and not is_any_link(path):
            removed.append(path.name)
    try:
        if not any(root.iterdir()):
            root.rmdir()
    except OSError:
        pass
    return removed


def _plot_filters(raw: dict, plot_id: str) -> list:
    """The `filters` of a plot, as the recipe writes them."""
    for group in (raw.get("analysis_groups") or {}).values():
        spec = ((group or {}).get("plots") or {}).get(plot_id)
        if isinstance(spec, dict):
            return list(spec.get("filters") or [])
    return []


class PlaceTrial:
    """The trial of one session's step. `audited`: the `PlaceAudit` of the APPLIED steps (the one HOME reads); its folders are the original's and the audit's. `trial_root`: the folder
    `audit_trial` under the user's data; this object's folder is `trial_root/<token>`."""

    def __init__(self, orchestrator: DataOrchestrator, audited: PlaceAudit, trial_root: Path, token: Optional[str] = None) -> None:
        self.orch = orchestrator
        self.audited = audited
        self.original_dir = audited.original_dir
        self.audit_dir = audited.audit_dir
        self.trial_root = Path(trial_root)
        if self.trial_root.name != TRIAL_FOLDER:
            raise ValueError(f"The trial folder is called '{TRIAL_FOLDER}', not '{self.trial_root.name}'.")
        self.token = token or new_token()
        self.trial_dir = self.trial_root / self.token
        self._reader = PlaceAudit(orchestrator, self.original_dir, self.trial_dir)
        self._stored: Optional[_Stored] = None

    # -- the signature
    def signature(self, recipe_id: str, applied: Iterable[dict], tried: Iterable[dict]) -> tuple:
        """What makes two trials the same: the recipe, its hash, the hash of the data, the applied steps and the tried steps (id, place, kind, parameters; no reason)."""
        keys = self.orch.compute_data_analysis_recipe_keys(recipe_id)
        return ("trial", recipe_id, keys.data_analysis_recipe_sha256, keys.data_batch_hash, nodes_signature(list(applied)), nodes_signature(list(tried)))

    # -- is the stored trial still there
    def _alive(self) -> bool:
        """Whether there is a stored trial AND its files are still there. Someone else may have emptied the folder (`clean_trials(token)`, a start of the app, a person): a stored result
        whose tables are gone is "no trial", never a table that fails when it is read."""
        stored = self._stored
        if stored is None:
            return False
        if stored.run is None:
            return True                                           # the result of a step that could not run holds no table
        if not self.trial_dir.is_dir():
            return False
        for place_run in stored.run.places.values():
            if place_run.source in ("built", "audit store") and (place_run.path is None or not Path(place_run.path).is_file()):
                return False
        return True

    # -- discard
    def discard(self) -> None:
        """Forget the trial and empty its folder (idempotent)."""
        self._stored = None
        self._reader = PlaceAudit(self.orch, self.original_dir, self.trial_dir)
        clean_trials(self.trial_root, self.token)

    # -- try
    def try_step(self, recipe_id: str, applied: Iterable[dict], tried: Iterable[dict], plans: Optional[PlanBook] = None) -> TrialResult:
        """Compute the effect of the tried steps (one node per chosen place, all with the id of the decision) on top of the applied steps, without applying them.

        The tried nodes are appended LAST, in the order given. They need no reason (the trial copy carries `TRIAL_REASON`; the caller's dictionaries are not changed). The same signature
        as the stored trial returns the stored result; another one discards the old trial first. A step the engine cannot apply is returned as `TrialResult.error` (a plain sentence naming the
        step and its place), never raised."""
        applied_list, tried_list = list(applied), list(tried)
        if not tried_list:
            raise ValueError("A trial needs at least one tried step.")
        signature = self.signature(recipe_id, applied_list, tried_list)
        if self._stored is not None and self._stored.signature == signature and self._alive():
            return self._stored.result
        self.discard()
        # AUDIT-ENTRY-REDESIGN (D-0780, D-0782): a decision is written one place at a time, so a tried node may share its decision id with an applied node at ANOTHER place; what must never repeat is the
        # same decision at the same place (two nodes with one (id, place) would be removed together).
        shared = sorted({(str(n.get("id")), str(n.get("place"))) for n in tried_list} & {(str(n.get("id")), str(n.get("place"))) for n in applied_list})
        if shared:
            return TrialResult(signature, error=f"This step cannot be tried: its id ({', '.join(i for i, _ in shared)}) is already the id of an applied step at the same place. "
                                                f"Nothing was tried. Make the step again.")
        trial_nodes = [{**node, "reason": TRIAL_REASON} for node in tried_list]
        try:
            run = self._reader.run_of(recipe_id, applied_list + trial_nodes, plans)
            audited_run = self.audited.run_of(recipe_id, applied_list, plans) if applied_list else None
            assert run is not None
            original = load_data_analysis_recipe(self.orch.recipe_file(recipe_id))
            # the graph of the COPY: a step for one plot is written at a place the audit made (D-1469, D-1612), which the original does not have; the place such a step reaches is
            # the place its plot reads in the copy, so the readers of the shared place are not told that the step reaches them
            graph = run.context.graph if run.context is not None else build_graph(original.raw)
            effects, reaches, changed, pairs = self._compare(graph, run, audited_run, [graph.plot_from(n["for_plot"]) if n.get("for_plot") else n["place"] for n in tried_list],
                                                              [str((n.get("params") or {}).get("column")) for n in tried_list if n.get("node_type") == "drop_column"],
                                                              place_namer(original.raw, graph))
            places = [graph.plot_from(n["for_plot"]) if n.get("for_plot") else n["place"] for n in tried_list]
            figures, no_value, every_figure = self._removal(recipe_id, graph, run, audited_run, tried_list, places, pairs, changed, entity_id_columns(original.raw), original.raw)
        except AUDIT_ERRORS as error:
            self.discard()
            result = TrialResult(signature, error=_plain(str(error)))
            self._stored = _Stored(signature, None, result, set())
            return result
        result = TrialResult(signature, tuple(effects), tuple(reaches), figures=figures, no_value=no_value, every_figure=every_figure)
        self._stored = _Stored(signature, run, result, changed, pairs)
        return result

    def _removal(self, recipe_id: str, graph: RecipeGraph, run: AuditRun, audited_run: Optional[AuditRun], tried: List[dict], places: List[str], pairs: dict, changed: Set[str],
                 id_columns: List[str], raw: dict) -> Tuple[Tuple[FigureFacts, ...], Tuple[Tuple[str, int], ...], Tuple[FigureFacts, ...]]:
        """What the tried row steps take away from each figure built from their places, and how many removed lines had no value in the column of each condition."""
        rows = [(n, p) for n, p in zip(tried, places) if n.get("node_type") in ROW_STEP_TYPES]
        if not rows:
            return (), (), ()
        written_at = {p for _, p in rows}
        below: Set[str] = set(written_at)
        for place in written_at:
            below.update(graph.below(place))
        copy_raw = run.context.audit_raw if run.context is not None else None

        def steps_on(node: str, table: Any, steps: List[dict]) -> Any:
            kind, ident = node.split(":", 1)
            if kind == "T1" or copy_raw is None:
                raise ValueError(f"the steps of {node} read other tables")
            engine = tier2_parts(copy_raw, ident)[0] if kind == "T2" else tier3_parts(recipe_id, copy_raw, ident)[2]
            return engine.wrangler().run(table, [copy.deepcopy(step) for step in steps])

        found, every = [], []
        for node_id in graph.nodes():
            if node_id not in below or graph.node(node_id).kind != "P":
                continue
            plot = graph.node(node_id).name
            facts = figure_facts(graph, plot, lambda n: self._pair(graph, run, audited_run, n), steps_on, id_columns, written_at, _plot_filters(raw, plot))
            every.append(facts)
            if facts.gone or facts.fewer or (facts.why and node_id in changed):
                found.append(facts)
        by_place: dict = {}
        for node, place in rows:
            by_place.setdefault(place, []).extend(translate_t3_node(node))
        counts: dict = {}
        for place, conditions in by_place.items():
            upstream = {p for p in by_place if p != place and place in graph.below(p)}
            conditions_above = {c["column"] for p in upstream for c in by_place[p]}
            before, _ = pairs[place] if place in pairs else self._pair(graph, run, audited_run, place)
            for column, number in no_value_count(before, conditions).items():
                if column in conditions_above or (column in id_columns and not any(f.gone for f in found)):
                    continue
                counts[column] = counts.get(column, 0) + number      # the sum over the places: each table loses its own lines
        return tuple(found), tuple(counts.items()), tuple(every)

    def removed_ids(self, place: str, id_columns: Iterable[str]) -> dict:
        """The entities that lost all their rows at `place` with the step tried (AUDIT LOG, D-0688: all of them): `audit_run.removed_ids` on the table before and after. Call it BEFORE
        `apply_trial` (the trial's tables are read from its folder, which apply empties). `{"column": None, "ids": None, "why": ...}` when there is no trial or the place is not one of the trial's."""
        pair = ((self._stored.pairs or {}).get(place) if self._alive() and self._stored is not None else None)
        if pair is None:
            return {"column": None, "ids": None, "distinct": None, "why": "the trial of this place is not available"}
        return removed_ids(pair[0], pair[1], list(id_columns))

    def _compare(self, graph: RecipeGraph, run: AuditRun, audited_run: Optional[AuditRun], places: List[str], dropped: Sequence[str], name_of: Callable[[str], str]) -> Tuple[List[PlaceEffect], List[ReachItem], Set[str], dict]:
        changed: Set[str] = set()
        pairs: dict = {}
        effects: List[PlaceEffect] = []
        chosen = list(dict.fromkeys(places))
        for place in chosen:
            before, after = self._pair(graph, run, audited_run, place)
            pairs[place] = (before, after)
            rows_before, rows_after, columns_before, columns_after, same = compare_shapes(before, after)
            if not same:
                changed.add(place)
            effects.append(PlaceEffect(place, name_of(place), rows_before, rows_after, NO_ROW_CHANGED if same else TABLE_CHANGED, columns_before, columns_after))
        reached: Set[str] = set()
        for place in chosen:
            reached.update(graph.below(place))
        reached.difference_update(chosen)
        reaches: List[ReachItem] = []
        for node_id in graph.nodes():
            if node_id not in reached:
                continue
            node = graph.node(node_id)
            if node.kind not in (*PLACE_KINDS, "P") or (node.kind in NAMED_KINDS and not node.steps):
                continue                                   # a named place with no steps is the place it reads again (one table, one line)
            before, after = self._pair(graph, run, audited_run, node_id)
            same, besides = changed_besides(before, after, dropped) if dropped else (same_table(before, after), "")
            differs = not same
            if differs:
                changed.add(node_id)
            reaches.append(ReachItem(node_id, name_of(node_id), "plot" if node.kind == "P" else "table", TABLE_CHANGED if differs else NO_ROW_CHANGED, besides))
        return effects, reaches, changed, pairs

    @staticmethod
    def _pair(graph: RecipeGraph, run: AuditRun, audited_run: Optional[AuditRun], node_id: str) -> Tuple[Any, Any]:
        """(the table before the step, the table with the step tried) of one node: the audited state before, else the original; the trial's table, else the same as before. A figure
        (`P:<plot>`) is the table of the place its `from:` names (D-1426)."""
        node = graph.node(node_id)
        if node.kind == "P":
            after = run.plot_table(node.name)
            before = audited_run.plot_table(node.name) if audited_run is not None else None
            if before is None:
                before = run.original_plot_lazy(node.name)
        else:
            after = run.place_lazy(node_id)
            # the place the tried step MAKES (a step for one plot, D-1469, D-1612) is not a place of the audited state before it: the table before is the one of the place it reads, which the
            # plot read until now (the same place, so the two tables are compared where the plot read them)
            was = PlaceTrial._place_before(graph, audited_run, node_id)
            before = audited_run.place_lazy(was) if audited_run is not None else None
            if before is None:
                before = run.original_place_lazy(node_id)
        return before, (before if after is None else after)

    @staticmethod
    def _place_before(graph: RecipeGraph, audited_run: Optional[AuditRun], node_id: str) -> str:
        """`node_id` when the audited state before the trial has that place, else the nearest place above it that it has (the place a step for one plot starts from)."""
        if audited_run is None or audited_run.context is None:
            return node_id
        held = audited_run.context.graph
        while not held.has_node(node_id):
            node_id = graph.parents(node_id)[0]
        return node_id

    # -- the readers of `audit_place_view.Readers`
    def trial_place(self, node: str) -> Optional[Any]:
        """The lazy table of the place `node` (`T1:<table>`, `T2:<id>`, `T3:<id>`, `PS:<id>`) with the tried step, or None when there is no trial or the tried step does not change that place (the audited or the
        original answer then stands). A named place with no steps is the place it reads."""
        if not self._alive() or self._stored.run is None:
            return None
        return self._stored.run.place_lazy(node) if node in self._stored.changed else None

    def trial_plot(self, plot_id: str) -> Optional[Any]:
        """The lazy table a plot reads with the tried step, or None when there is no trial or the tried step does not change it."""
        if not self._alive() or self._stored.run is None or f"P:{plot_id}" not in self._stored.changed:
            return None
        return self._stored.run.plot_table(plot_id)

    # -- apply
    def check_apply(self, recipe_id: str, applied: Iterable[dict], tried: Iterable[dict], reason: str, only: Optional[Iterable[dict]] = None) -> List[dict]:
        """Every refusal of `apply_trial`, with nothing moved: the nodes that would be written. Asked before the line of the audit log is written (item 577), so that the log holds no step that the
        app then refuses."""
        applied_list, tried_list = list(applied), list(tried)
        if self._stored is None:
            raise TrialRefused("There is no trial of this step. Try the step first.")
        if not self._alive():
            self.discard()
            raise TrialRefused("The tables of the trial are gone (the trial folder was emptied). Nothing was applied. Try the step again.")
        if self.signature(recipe_id, applied_list, tried_list) != self._stored.signature:
            self.discard()
            raise TrialRefused("Something changed since you tried this step (the step, its places, the steps already applied, the recipe or the data). Nothing was applied. Try the step again.")
        if self._stored.result.error:
            raise TrialRefused(f"This step cannot be applied: {self._stored.result.error}")
        if not str(reason or "").strip():
            raise TrialRefused("A step needs a reason before it is applied. Nothing was applied.")
        written = tried_list
        if only is not None:
            written = list(only)
            known = {(str(n.get("id")), str(n.get("place"))) for n in tried_list}
            if not written or any((str(n.get("id")), str(n.get("place"))) not in known for n in written):
                raise TrialRefused("The place to add is not a place of the trial. Nothing was applied. Try the step again.")
        return written

    def apply_trial(self, recipe_id: str, applied: Iterable[dict], tried: Iterable[dict], reason: str, plans: Optional[PlanBook] = None, when: Optional[str] = None,
                    only: Optional[Iterable[dict]] = None) -> List[dict]:
        """Apply the trial: the list to store (the applied steps and the tried ones with `reason` and `applied_at`), after moving the trial's stored tables into the audit folder.

        `only` (AUDIT-ENTRY-REDESIGN, D-0780, D-0782: one place at a time): the nodes of the trial that are written NOW (the nodes of one place); `tried` is still the WHOLE trial, whose signature is
        checked, and every node of `only` must be a node of the trial (same id and place). The list to store then holds the applied steps and the nodes of `only` alone: the trial's tables are
        moved only where their key equals the key now wanted for that list (the key check never moves a table that was computed with the places still pending), the rest is computed from its key
        when read. A node that is not of the trial is refused (`TrialRefused`).

        Raises `TrialRefused` (plain sentence, nothing moved) when there is no trial, when the live signature is not the trial's (something changed since: the stale trial is discarded and the
        caller must try again), when the trial found an error, or when the reason is empty. A table is moved only when the key in its footer equals the key now wanted for the list that is
        stored, computed again from the live recipe and data; any other file of the trial folder is not moved. The trial folder is emptied at the end."""
        applied_list, tried_list = list(applied), list(tried)
        written = self.check_apply(recipe_id, applied_list, tried_list, reason, only)
        final = with_applied_at([{**node, "reason": reason} for node in written], when)
        stored_list = applied_list + final
        run = self._stored.run
        assert run is not None
        moved: List[Path] = []
        try:
            original = load_data_analysis_recipe(self.orch.recipe_file(recipe_id))
            wanted = self.orch.compute_data_analysis_recipe_keys(recipe_id, loaded=loaded_from_resolved(original, audit_copy_for(original.raw, stored_list, plans).recipe, plans))
            self.audited.forget()                       # before the first move: a run held for the old list must not be served while the files change
            self.audit_dir.mkdir(parents=True, exist_ok=True)
            for node, place_run in run.places.items():
                if place_run.path is None or not node.startswith(("T1:", "T2:")):
                    continue
                if node.startswith("T1:"):
                    self._move_if_key(place_run.path, TIER1_KEY_META, wanted.tier1_key_of(node[3:]), moved)
                else:
                    self._move_if_key(place_run.path, TIER2_KEY_META, wanted.place_key_of(node[3:]), moved)
            self.discard()
        except BaseException as error:
            left = self._undo(moved)
            if not isinstance(error, Exception):
                raise
            tail = f" These files could not be removed from the audit folder: {', '.join(left)}." if left else ""
            raise TrialRefused(f"The step could not be added: {_plain(str(error)) or type(error).__name__}. Nothing was applied.{tail} Try the step again.") from error
        finally:
            self.audited.forget()                       # whatever happened: the next read computes from keys, it never serves the memo of the old run
        return stored_list

    def _undo(self, moved: List[Path]) -> List[str]:
        """All or nothing for a reader: take out of the audit folder every file this apply moved in (they were tried tables; a table that was there before and was overwritten is rebuilt
        from its key at the next read, which is correct and costs only time), then discard the trial. Returns the names that could not be removed (empty when all went)."""
        left: List[str] = []
        for path in moved:
            try:
                path.unlink(missing_ok=True)
            except OSError:
                left.append(path.name)
        self._stored = None
        self._reader = PlaceAudit(self.orch, self.original_dir, self.trial_dir)
        try:
            clean_trials(self.trial_root, self.token)
        except Exception:
            pass
        shutil.rmtree(self.trial_dir, ignore_errors=True)
        return left

    def _move_if_key(self, source: Path, meta_key: str, key: str, moved: List[Path]) -> bool:
        """Move one stored table of the trial folder into the audit folder when the key in its footer is `key`; never by file name alone (ADR-089). The target is added to `moved` as soon as
        the move is made (a move that fails halfway is undone by `_undo`)."""
        if not source.is_file() or read_anchor_if_key(source, meta_key, key) is None:
            return False
        target = self.audit_dir / source.name
        os.replace(source, target)
        moved.append(target)
        return True


def figures_between(orchestrator: DataOrchestrator, tables_dir: Path, trial_root: Path, recipe_id: str, applied: Iterable[dict], tried: Iterable[dict],
                    plans: Optional[PlanBook] = None) -> Tuple[Optional[Tuple[FigureFacts, ...]], str]:
    """`figures_and_every` without the figures that lose nothing: (facts, "") or (None, why)."""
    told, _every, why = figures_and_every(orchestrator, tables_dir, trial_root, recipe_id, applied, tried, plans)
    return told, why


def figures_and_every(orchestrator: DataOrchestrator, tables_dir: Path, trial_root: Path, recipe_id: str, applied: Iterable[dict], tried: Iterable[dict],
                    plans: Optional[PlanBook] = None) -> Tuple[Optional[Tuple[FigureFacts, ...]], Optional[Tuple[FigureFacts, ...]], str]:
    """What the steps `tried`, run on top of `applied`, take away from the figures (`removal_facts`), computed from the current tables in a trial folder of its own, which is emptied again: the
    session's own trial is not touched. `applied` empty and `tried` every step in force compares the original recipe with what the user sees now. Returns (the figures that are told of, the
    facts of every figure below the places of the steps, "") or (None, None, why it could not be computed). No step that removes a line: no figure to tell, nothing is run."""
    tried_list = list(tried)
    if not any(n.get("node_type") in ROW_STEP_TYPES for n in tried_list):
        return (), (), ""
    base = Path(trial_root) / new_token()
    trial = None
    try:
        trial = PlaceTrial(orchestrator, PlaceAudit(orchestrator, tables_dir, base), trial_root)
        with contextlib.redirect_stdout(io.StringIO()):
            result = trial.try_step(recipe_id, list(applied), tried_list, plans)
        return (None, None, result.error) if result.error else (result.figures, result.every_figure, "")
    except Exception as exc:      # told in the record: "not computed" with the cause; never a number made up
        return None, None, f"{type(exc).__name__}: {exc}"
    finally:
        if trial is not None:
            trial.discard()
        shutil.rmtree(base, ignore_errors=True)
