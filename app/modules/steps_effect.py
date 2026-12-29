"""What a list of audit steps does to the tables and figures: the steps are run on top of another list in a throwaway folder and the two results are compared. Nothing is applied, saved or
exported, and this file holds no reason and imports nothing of a trial, so that a writer (the export) may use it (`app/tests/test_trial_never_leaves.py`).

TWO USERS. HOME's "Try" (`app/modules/audit_trial.py`, `PlaceTrial`: `StepsEffect` plus what tries and applies). The counts of what the steps IN FORCE take away from the figures
(`figures_and_every`: the export, HOME's lines under a figure, the audit log), which is no trial.

THE FOLDER. The audit copy of the recipe made from the APPLIED steps plus the other steps appended LAST in their place's list (a swapped order changes the key). It is run by
`audit_run.run_audit` into a folder of its own, `<app folder>/audit_trial/<token>`, a sibling of the audit folder (`audit_tables`) and never inside it or inside the original's
folder. WHY its own folder and its own `PlaceAudit`: `AuditRun.audited_place_frames` and `place_lazy` read the stored file of a table with no key check, and the audit folder holds
one file per table; a run that shared the folder could let the export or an audited view read a table with a step that is not in force. With its own folder and its own instance nothing
that reads the audit folder can reach such a table (proved byte for byte in `app/tests/test_audit_trial.py`). One folder PER SESSION (a token): two browser tabs on one recipe and one set
of data have the same session and the same audit folder (`home_theater._the_place_audit`), so a folder named by recipe or key alone could be emptied or read by the other tab.

THE REASON IN THE COPY. `audit_copy.add_step` refuses an empty reason, so the steps run on top carry `StepsEffect.COPY_REASON` inside the throwaway copy only. It is in no key (the keys
hold the operation and its order, no reason, no id, no date: `nodes_signature`, `table_keys`), in no stored file and in no session or export: the caller's own nodes are never changed
(copies are made), and an error sentence that quotes it has it taken out.

THE SIGNATURE (`StepsEffect.signature`): recipe id, the hash of the recipe, the hash of the data, `nodes_signature(applied)` and `nodes_signature(tried)` (id, place, kind and parameters of each
node, no reason: the places are in it). The same signature is the same run: `try_step` returns the stored result; another signature discards the old one and empties its folder, then
computes again.

WHAT IT SAYS (`TrialResult`): for each chosen place the rows before and after at that table (rows removed = before - after, computed on the tables of the run: no second calculation); what the
step reaches (the tables and plots built from the places, from the lineage), each tagged `table changed` or `no row changed` by comparing with the audited state BEFORE the step (the applied
steps, or the original when there is none) and, for a column drop, with what changed there BESIDES the column (`ReachItem.besides`, measured: rows, other columns, other values); the error
when the step cannot be applied, as a plain sentence.

NOTHING LEFT BEHIND: the folder is emptied at discard and at every change of signature (`StepsEffect.discard`), `figures_and_every` removes its own folder also when the computation fails,
and `clean_trials` does it for the callers of "leaving Audit mode", "restore", "change of recipe" (own folder) and "app start" (every folder: a killed process leaves files until the next start).

# @deps
# provides: class:StepsEffect, class:TrialResult, class:PlaceEffect, class:ReachItem, function:clean_trials, function:new_token, function:figures_and_every, function:figures_between, constant:TRIAL_FOLDER, constant:TABLE_CHANGED, constant:NO_ROW_CHANGED
# consumes: app/modules/app_root.py (FOLDERS), app/modules/audit_view.py (PlaceAudit, AUDIT_ERRORS), app/modules/audit_run.py (AuditRun, compare_shapes, changed_besides, removed_ids, same_table), app/modules/audit_places.py (nodes_signature, effective_place), app/modules/trial_guard.py (COPY_REASON), app/modules/audit_log_use.py (entity_id_columns), app/modules/removal_facts.py (added_lines_removed, figure_facts, no_value_count), libs/utils/src/utils/id_completion.py (resolve_markers), app/modules/incomplete_removal.py (ROW_STEP_TYPES), app/shared/build.py (tier2_parts, tier3_parts), app/modules/orchestrator.py (DataOrchestrator), libs/utils/src/utils/table_keys.py (load_data_analysis_recipe), libs/utils/src/utils/place_names.py (place_namer), libs/utils/src/utils/recipe_graph.py
# consumed_by: app/modules/audit_trial.py, app/handlers/export_handlers.py, app/handlers/home_theater.py, app/handlers/metadata_update_handlers.py, app/src/bootloader.py, app/tests/test_steps_effect_in_force.py
# doc: .claude/knowledge/decision_ledger.md (D-0302, D-0630, D-0656, D-0662, D-0669, D-0671), .claude/design/data_engine.md
# @end_deps
"""
from __future__ import annotations

import contextlib
import copy
import io
import shutil
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Iterable, List, Mapping, Optional, Sequence, Set, Tuple

from utils.filter_values import HAS_VALUE
from utils.id_completion import resolve_markers
from utils.place_names import place_namer
from app.modules.audit_log_use import entity_id_columns
from app.modules.audit_places import effective_place, nodes_signature
from app.modules.removal_facts import FigureFacts, added_lines_removed, figure_facts, no_value_count
from app.modules.audit_run import AuditRun, changed_besides, compare_shapes, removed_ids, same_table
from app.modules.audit_view import AUDIT_ERRORS, PlaceAudit
from utils.table_keys import load_data_analysis_recipe
from app.modules.orchestrator import DataOrchestrator
from app.shared.build import tier2_parts, tier3_parts
from app.modules.app_root import FOLDERS
from app.modules.trial_guard import COPY_REASON
from app.modules.incomplete_removal import ROW_STEP_TYPES
from utils.plan_book import PlanBook
from utils.t3_translator import translate_t3_node
from utils.links import is_any_link
from utils.recipe_graph import RecipeGraph, build_graph
from utils.recipe_tiers import NAMED_KINDS, PLACE_KINDS

# The folder (beside `audit_tables`, in the app folder) that holds the trials, one sub-folder per `PlaceTrial` (a token).
TRIAL_FOLDER = FOLDERS["audit_trial"]
# The two tags of what a step reaches. PROVISIONAL words.
TABLE_CHANGED = "table changed"
NO_ROW_CHANGED = "no row changed"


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
    added_removed: tuple = ()     # of the removed rows, (table, how many the table has no line for): its marker column says so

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



def new_token() -> str:
    """A short name for one session's trial folder."""
    return uuid.uuid4().hex[:12]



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



class StepsEffect:
    """The run of steps on top of the APPLIED steps. `audited`: the `PlaceAudit` of the APPLIED steps (the one HOME reads); its folders are the original's and the audit's. `trial_root`: the folder
    `audit_trial` under the user's data; this object's folder is `trial_root/<token>`."""

    # the reason the steps run on top carry inside the throwaway copy (`add_step` refuses an empty one); never stored and never shown
    COPY_REASON = COPY_REASON      # the word `trial_guard` refuses at every writer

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
        self._reader = PlaceAudit(orchestrator, self.original_dir, self.trial_dir, built_dir=audited.built_dir)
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
        self._reader = PlaceAudit(self.orch, self.original_dir, self.trial_dir, built_dir=self.audited.built_dir)
        clean_trials(self.trial_root, self.token)

    def _without_copy_reason(self, text: str) -> str:
        """The sentence of an error with the copy's reason taken out: an error that quotes the step's reason must not show it to the user."""
        return text.replace(f', reason: "{self.COPY_REASON}"', "").replace(self.COPY_REASON, "").replace("  ", " ")

    # -- try
    def try_step(self, recipe_id: str, applied: Iterable[dict], tried: Iterable[dict], plans: Optional[PlanBook] = None) -> TrialResult:
        """Compute the effect of the tried steps (one node per chosen place, all with the id of the decision) on top of the applied steps, without applying them.

        The tried nodes are appended LAST, in the order given. They need no reason (the copy carries `COPY_REASON`; the caller's dictionaries are not changed). The same signature
        as the stored run returns the stored result; another one discards the old run first. A step the engine cannot apply is returned as `TrialResult.error` (a plain sentence naming the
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
        trial_nodes = [{**node, "reason": self.COPY_REASON} for node in tried_list]
        try:
            run = self._reader.run_of(recipe_id, applied_list + trial_nodes, plans)
            audited_run = self.audited.run_of(recipe_id, applied_list, plans) if applied_list else None
            assert run is not None
            original = load_data_analysis_recipe(self.orch.recipe_file(recipe_id))
            # the graph of the COPY: a step for one plot is written at a place the audit made (D-1469, D-1612), which the original does not have; the place such a step reaches is
            # the place its plot reads in the copy, so the readers of the shared place are not told that the step reaches them
            graph = run.context.graph if run.context is not None else build_graph(original.raw)
            effects, reaches, changed, pairs = self._compare(graph, run, audited_run, [effective_place(graph, n) for n in tried_list],
                                                              [str((n.get("params") or {}).get("column")) for n in tried_list if n.get("node_type") == "drop_column"],
                                                              place_namer(original.raw, graph),
                                                              {table: marker for table, (marker, _why) in resolve_markers(original.raw).items()})
            places = [effective_place(graph, n) for n in tried_list]
            figures, no_value, every_figure = self._removal(recipe_id, graph, run, audited_run, tried_list, places, pairs, changed, entity_id_columns(original.raw), original.raw)
        except AUDIT_ERRORS as error:
            self.discard()
            result = TrialResult(signature, error=self._without_copy_reason(str(error)))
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
            params = node.get("params") or {}
            # the conditions as the engine states them; `has a value` is written as two other actions, so its condition is taken from the node
            conditions = ([{"column": params["column"], "op": HAS_VALUE, "value": None, "na": "remove"}] if params.get("op") == HAS_VALUE
                          else translate_t3_node(node))
            by_place.setdefault(place, []).extend(conditions)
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

    def _compare(self, graph: RecipeGraph, run: AuditRun, audited_run: Optional[AuditRun], places: List[str], dropped: Sequence[str], name_of: Callable[[str], str], markers: Optional[Mapping[str, str]] = None) -> Tuple[List[PlaceEffect], List[ReachItem], Set[str], dict]:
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
            effects.append(PlaceEffect(place, name_of(place), rows_before, rows_after, NO_ROW_CHANGED if same else TABLE_CHANGED, columns_before, columns_after,
                                       added_lines_removed(before, after, markers or {}) if rows_after < rows_before else ()))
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
            was = StepsEffect._place_before(graph, audited_run, node_id)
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


def figures_between(orchestrator: DataOrchestrator, tables_dir: Path, trial_root: Path, recipe_id: str, applied: Iterable[dict], tried: Iterable[dict],
                    plans: Optional[PlanBook] = None) -> Tuple[Optional[Tuple[FigureFacts, ...]], str]:
    """`figures_and_every` without the figures that lose nothing: (facts, "") or (None, why)."""
    told, _every, why = figures_and_every(orchestrator, tables_dir, trial_root, recipe_id, applied, tried, plans)
    return told, why


def figures_and_every(orchestrator: DataOrchestrator, tables_dir: Path, trial_root: Path, recipe_id: str, applied: Iterable[dict], tried: Iterable[dict],
                    plans: Optional[PlanBook] = None, *, built_dir: Optional[Path] = None) -> Tuple[Optional[Tuple[FigureFacts, ...]], Optional[Tuple[FigureFacts, ...]], str]:
    """What the steps `tried`, run on top of `applied`, take away from the figures (`removal_facts`), computed from the current tables in a trial folder of its own, which is emptied again: the
    session's own trial is not touched. `applied` empty and `tried` every step in force compares the original recipe with what the user sees now. Returns (the figures that are told of, the
    facts of every figure below the places of the steps, "") or (None, None, why it could not be computed). No step that removes a line: no figure to tell, nothing is run.
    `built_dir`: the folder of the audited tables of the screen; a table of it with the key wanted is copied instead of built again (`audit_run.take_built`)."""
    tried_list = list(tried)
    if not any(n.get("node_type") in ROW_STEP_TYPES for n in tried_list):
        return (), (), ""
    base = Path(trial_root) / new_token()
    trial = None
    try:
        trial = StepsEffect(orchestrator, PlaceAudit(orchestrator, tables_dir, base, built_dir=built_dir), trial_root)
        with contextlib.redirect_stdout(io.StringIO()):
            result = trial.try_step(recipe_id, list(applied), tried_list, plans)
        return (None, None, result.error) if result.error else (result.figures, result.every_figure, "")
    except Exception as exc:      # told in the record: "not computed" with the cause; never a number made up
        return None, None, f"{type(exc).__name__}: {exc}"
    finally:
        if trial is not None:
            trial.discard()
        shutil.rmtree(base, ignore_errors=True)
