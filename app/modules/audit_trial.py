"""The engine side of TRYING an audit step before it is applied (HOME audit, the review of a step).

The model (ledger D-0656, D-0662, D-0669 to D-0671; `.claude/design/home_audit_what_is_true_now.md`): the user stages a step at one or more places; before applying, its effect is
computed (a TRIAL); applying REUSES the tables the trial computed. This file is that mechanism, pure of Shiny. The screen reads `PlaceTrial.trial_table` and `PlaceTrial.trial_plot`, which
match `audit_place_view.Readers`.

WHAT A TRIAL IS. `PlaceTrial` is `steps_effect.StepsEffect` (the run of the tried steps on top of the applied ones in a throwaway folder, and the comparison: see that file for the folder,
the signature and what the result says) plus what tries and applies.

THE PLACEHOLDER REASON. The tried steps carry `TRIAL_REASON` inside the trial copy only; `trial_guard.py` makes the writers of a save, an export and the log refuse it.

THE REUSE AT APPLY (`apply_trial`): (a) refuses with a plain reason when the live signature differs from the trial's (something changed since the trial; nothing is moved); (b) moves
(`os.replace`) from the trial folder into the audit folder the stored tables whose key in their footer EQUALS the key now wanted for the list that will be stored (the keys are computed again
from the live recipe and data, with the real reason: never a file by name alone, ADR-089), (c) empties the trial folder, (d) returns the list to store: the applied steps plus the tried ones with the
real reason and `applied_at` set NOW. After that `PlaceAudit.run_of(applied list)` builds nothing and gives the tables of a fresh computation. The reuse covers the tables (tier 1 and tier 2); the Result
data (T3) of a plot of an audit copy is stored nowhere (`orchestrator.materialize_tier3`, PROVISIONAL) and is recomputed when read.

WHO OWNS WHAT: the owner of a `PlaceTrial` calls `discard()`; `steps_effect.clean_trials(root, token)` is for a trial whose object is gone. A table taken from `trial_table` or `trial_plot` is never kept across a discard, a new
try or an apply (it is read from the trial folder, which these empty). If the folder was emptied by someone else the object notices (`_alive`): the readers answer None, `try_step` computes again and
`apply_trial` refuses with "Try the step again". Apply is all or nothing for a reader: any failure while moving removes what was moved in and discards the trial (`TrialRefused`, the caller's list is not changed).

`applied_at`: the moment a step was APPLIED, set by `apply_trial` and `with_applied_at` (the staging time is `created_at`). The export's "committed at" reads it and falls back to `created_at` for steps
stored before (`audit_places.place_step_records`); it is an optional key of a step, written in UTC to the second with NO zone suffix, like `created_at` (a known point: the audit-log design will set one form with the zone, until then the stored form is not changed); so the format number of the session file does not change (an older file has no such key and is read as before).

PROVISIONAL (the builder's choices): the words of the sentences; the names; that the content comparison collects both tables (as `audit_run` does for a plot); that a trial that failed is kept as a result
with its error (so a second click does not run again) and is refused at apply; that a stale trial is discarded when `apply_trial` refuses; that the trial folder is named by a token per `PlaceTrial`.

# @deps
# provides: class:PlaceTrial, class:TrialRefused, function:with_applied_at, constant:TRIAL_REASON
# consumes: app/modules/steps_effect.py (StepsEffect, clean_trials), app/modules/trial_guard.py (TRIAL_REASON), app/modules/audit_view.py (PlaceAudit), app/modules/audit_places.py (audit_copy_for), app/shared/build.py (TIER1_KEY_META, TIER2_KEY_META), libs/utils/src/utils/table_keys.py (load_data_analysis_recipe, loaded_from_resolved), libs/transformer/src/transformer/anchor.py (read_anchor_if_key)
# consumed_by: app/handlers/home_theater.py, app/handlers/trial_handlers.py, app/handlers/metadata_update_handlers.py, app/tests/test_audit_trial.py
# doc: .claude/knowledge/decision_ledger.md (D-0302, D-0630, D-0656, D-0662, D-0669, D-0671), .claude/design/home_audit_what_is_true_now.md, .claude/rules/rules_data_engine.md
# @end_deps
"""
from __future__ import annotations

import os
import shutil
from pathlib import Path
from typing import Any, Iterable, List, Optional

from app.modules.audit_places import audit_copy_for
from utils.table_keys import load_data_analysis_recipe, loaded_from_resolved
from utils.timestamps import now_iso
from app.shared.build import TIER1_KEY_META, TIER2_KEY_META
from transformer.anchor import read_anchor_if_key
from app.modules.audit_view import PlaceAudit
from app.modules.steps_effect import StepsEffect, clean_trials
from app.modules.trial_guard import TRIAL_REASON
from utils.plan_book import PlanBook


class TrialRefused(Exception):
    """A trial cannot be applied; the message is one plain sentence and nothing was moved or applied."""


def with_applied_at(nodes: Iterable[dict], when: Optional[str] = None) -> List[dict]:
    """Copies of the nodes with `applied_at` set to `when` (now): the moment the steps were APPLIED, not staged (`created_at`). The argument is not changed."""
    stamp = when or now_iso()
    return [{**node, "applied_at": stamp} for node in nodes]


class PlaceTrial(StepsEffect):
    """The trial of one session's step: what `StepsEffect` computes, plus applying it."""

    COPY_REASON = TRIAL_REASON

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
            raise TrialRefused(f"The step could not be added: {self._without_copy_reason(str(error)) or type(error).__name__}. Nothing was applied.{tail} Try the step again.") from error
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
