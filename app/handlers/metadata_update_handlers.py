"""The metadata update of a session in HOME (slice S7): after the view reads another metadata in the SAME session, every audit step is applied again, re-measured, or set aside.

The same engine measures the later steps again after a step is removed with the bin (`open_recipe["mark_after_removal"]` and `open_recipe["measure_pending"]`, called by `audit_stack`).

When it runs: the effect sees, in the state of HOME, a committed step whose state was established on another metadata than the one the view reads now (`metadata_update.needs_reapply`:
the hash `metadata_sha256` of each step). That happens after a metadata update in Data Import (the session stays: D-0713), after a Restore of a session saved on another metadata, and once
for a step saved before S7. It runs AFTER HOME's sync of the session (priority -10): the sync is what puts the new metadata into the state, in the same flush.

What it does (D-0715, D-0987): the steps are tried again one by one with the engine of "Try" (`audit_trial.PlaceTrial`, in a trial folder of its own, emptied at the end), on top of the
steps before them that run; each gets its new rows or is set aside (`metadata_update.reapply`); the state gets the new list, the session is saved, the register gets the event
`steps_reapplied`, the user gets one notice, and the result is kept for the Data Import panel (`update_report`). Nothing is silent: a step set aside is red on its card, listed in
Data Import and in the export, and never applied (`audit_places.place_nodes`). When the run itself cannot be made, the user is told once and nothing changes.

Two-Category Law (ADR-045): Shiny wiring only; the rule is `app/modules/metadata_update.py`. The words are PROVISIONAL.

# @deps
# provides: function:define_metadata_update_server
# consumes: app/modules/metadata_update.py (needs_reapply, reapply, trial_try_step, result_lines, event_steps), app/modules/audit_trial.py (PlaceTrial), app/modules/steps_effect.py (new_token, clean_trials), app/modules/audit_view.py (PlaceAudit), app/modules/session_manager.py (note_steps_reapplied, read_register), libs/utils/src/utils/id_completion.py (METADATA_ID)
# consumed_by: app/handlers/home_theater.py
# doc: .claude/design/session_register.md (S7), .claude/design/spaces/HOME.md section 16, .claude/design/session_register.md
# @end_deps
"""
from __future__ import annotations

import contextlib
import io
import logging
import shutil
from typing import Callable

from shiny import reactive

from app.modules.audit_log import NOT_REAPPLIED
from app.modules.audit_session_save import SaveRefused
from app.modules.changed_elsewhere import refuse_if_changed
from app.modules import metadata_update as mu
from app.modules.audit_log_use import entity_id_columns, record_not_done, record_steps_reapplied
from app.modules.audit_places import audited_shape, place_nodes, removal_can_reach
from app.modules.audit_trial import PlaceTrial
from app.modules.steps_effect import new_token
from app.modules.audit_view import PlaceAudit
from utils.timestamps import now_iso
from app.shared.machine_text import bundle_text
from utils.id_completion import METADATA_ID
from utils.recipe_graph import build_graph


def define_metadata_update_server(input, output, session, *, home_state, session_manager, orchestrator, tables_dir, trial_root, recipe_id, recipe_plans,
                                  save_session, notification_log, update_report, place_name, condition_of=lambda node: "", recipe_raw=None, figures_now=None, shown=None,
                                  open_recipe=None):
    """Register the effect that applies the audit steps again after the metadata of the session changed (see the module text).

    `tables_dir` is the folder of the original's stored tables, `trial_root` the trial folder (`audit_trial`); `save_session(state)` writes the session and returns a warning or None;
    `update_report` a reactive value shared with the Data Import panel; `place_name(place)` the name of a place as the lineage writes it; `condition_of(node)` the step in words;
    `figures_now(steps)` what the steps in force take away from the figures, kept in the audit log (item 577). `open_recipe["mark_after_removal"](before, remaining)` and `open_recipe["measure_pending"](steps)` are published for the bin
    of a step (D-0817): the later steps measured again with the same engine."""
    from app.shared.notices import make_notifier
    _notify = make_notifier(notification_log, "data_import", "steps")
    _told = {"key": None}      # a run that could not be made is told once for the same session, metadata and steps

    def _version_of(session_id: str) -> str | None:
        try:
            register = session_manager.read_register(session_id) if session_manager is not None else None
        except Exception:      # noqa: BLE001 - the version is a label; the steps are still applied again
            register = None
        return (register or {}).get("current_metadata_version")

    def _run(steps: list[dict], version: str | None, sha: str, measure: set | None = None) -> mu.ReapplyResult:
        base_dir = trial_root / new_token()
        trial = PlaceTrial(orchestrator, PlaceAudit(orchestrator, tables_dir, base_dir), trial_root)
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                return mu.reapply(steps, mu.trial_try_step(trial, recipe_id(), recipe_plans(), entity_id_columns(recipe_raw() if recipe_raw is not None else {}), shown=shown), version=version, metadata_sha256=sha, now=now_iso(), condition_of=condition_of,
                                  measure=measure)
        finally:
            trial.discard()
            shutil.rmtree(base_dir, ignore_errors=True)

    def _reaches(before: list[dict]) -> Callable[[dict, dict], bool]:
        """Which later step a removed one can reach, on the places of the recipe with those the audit made for steps of one plot; when they cannot be worked out, every later step is reached."""
        try:
            graph = build_graph(audited_shape(recipe_raw() if recipe_raw is not None else {}, place_nodes(before), recipe_plans()))
        except Exception as exc:      # noqa: BLE001 - measuring too much is safe, measuring too little is not
            logging.getLogger(__name__).warning("Which steps the removal reaches could not be worked out; every later step is measured again", exc_info=exc)
            return lambda removed, node: True
        return lambda removed, node: removal_can_reach(graph, removed, node)

    def _mark_after_removal(before: list[dict], remaining: list[dict]) -> list[dict] | None:
        """`remaining` with the steps the removal reaches marked as not measured yet; None when there is none."""
        version = _version_of(home_state.get().get("session_id") or "")
        return mu.mark_pending(before, remaining, _reaches(before), version=version, now=now_iso())

    def _measure_pending(steps: list[dict]) -> mu.ReapplyResult | None:
        """The steps of `steps` that wait, measured again; None when none waits. When the measurement cannot be made at all, each of them says that its rows and names are not known; no
        step is lost."""
        waiting = mu.pending_keys(steps)
        if not waiting:
            return None
        state = home_state.get()
        meta = (state.get("data_files") or {}).get(METADATA_ID)
        sha = str(meta.get("sha256") or "") if meta else ""
        version = _version_of(state.get("session_id") or "")
        try:
            result = _run(steps, version, sha, waiting)
        except Exception as exc:      # noqa: BLE001 - said on each card and to the user; the steps stay
            logging.getLogger(__name__).warning("The steps could not be measured again after a removal", exc_info=exc)
            reason = (shown or bundle_text())(exc)
            result = mu.reapply(steps, lambda applied, node: reason, version=version, metadata_sha256=sha, now=now_iso(), condition_of=condition_of, measure=waiting)
        result.after_removal = mu.pending_removed(steps)
        return result

    if open_recipe is not None:
        open_recipe["mark_after_removal"] = _mark_after_removal
        open_recipe["measure_pending"] = _measure_pending

    @reactive.Effect(priority=-10)
    def _apply_steps_again_on_new_metadata():
        if home_state is None:
            return
        state = home_state.get()
        session_id = state.get("session_id") or ""
        meta = (state.get("data_files") or {}).get(METADATA_ID)
        sha = str(meta.get("sha256") or "") if meta else None
        steps = list(state.get("audit_pipeline") or [])
        if not session_id or not mu.needs_reapply(steps, sha):
            return
        key = (session_id, sha, tuple((n.get("id"), n.get("place")) for n in steps))
        if _told["key"] == key:
            return
        with reactive.isolate():
            version = _version_of(session_id)
            try:
                result = _run(steps, version, sha)
            except Exception as exc:      # noqa: BLE001 - told once; the steps stay as they are
                _told["key"] = key
                _notify(f"⚠️ The metadata of this session changed, and the audit steps could not be applied again on it: {exc}. The steps stay as they were; "
                        "check the audited plots and tables.", type="warning", duration=15)
                return
            _told["key"] = None
            current = home_state.get()
            if (current.get("session_id") or "") != session_id or list(current.get("audit_pipeline") or []) != steps:
                return      # the view moved while the steps were measured: the effect runs again on the new state
            if refuse_if_changed(session_manager, session_id):      # item 665: nothing is written about steps that are not the newest
                return
            new_state = {**current, "audit_pipeline": result.nodes}
            logged = False
            if session_manager is not None:
                # D-1019: the audit log records the steps applied again, set aside or back
                log_warning = record_steps_reapplied(session_manager.location_4, new_state, recipe_id(), result,
                                                     figures_now=figures_now(result.nodes) if figures_now is not None else None)
                logged = not log_warning
                if log_warning:
                    _notify(log_warning, type="warning", duration=10)
            warning = save_session(new_state) if save_session is not None else None
            if warning:
                _notify(warning, type="warning", duration=10)
            if isinstance(warning, SaveRefused):      # written somewhere else between the check above and this save
                if logged:
                    said = record_not_done(session_manager.location_4, new_state, recipe_id(), result.nodes, place_words=lambda n: place_name(n.get("place") or ""), initials="",
                                           not_done=NOT_REAPPLIED, why=str(warning), shown=shown)
                    if not said.written:
                        _notify(f"{said.message} The log says the steps were applied again, which was NOT saved.", type="error", duration=None)
                refuse_if_changed(session_manager, session_id)
                return
            home_state.set(new_state)
            try:
                if session_manager is not None:
                    session_manager.note_steps_reapplied(session_id, version, mu.event_steps(result))
            except Exception as exc:      # noqa: BLE001 - the register could not be written: said, the steps are applied again anyway
                _notify(f"⚠️ The record of this session could not be written (the steps applied again on the new metadata are not in its history): {exc}", type="warning", duration=10)
            lines = mu.result_lines(result, place_name)
            previous = update_report.get() if update_report is not None else None
            if update_report is not None:
                base = previous if (previous and previous.get("sha256") == sha and previous.get("recipe") == recipe_id()) else {"recipe": recipe_id(), "sha256": sha, "file": None, "warnings": []}
                update_report.set({**base, "session_id": session_id, "version": version, "step_lines": lines, "set_aside": len(result.set_aside)})
            _notify(("⚠️ " if result.set_aside else "") + " ".join(lines), type="warning" if result.set_aside else "message", duration=20)
