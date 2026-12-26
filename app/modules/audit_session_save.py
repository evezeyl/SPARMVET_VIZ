"""Saving the audit steps in the session (HOME, Audit mode): the one function that writes the session file after a step is added or removed.

Pure of Shiny (a code module, importable by the handlers and by tests). It was a private function of `app/handlers/audit_stack.py` that `home_theater.py` imported across the handler boundary
(`_write_t3_ghost`); FLOW-3 (2026-11-27) made it a public function of its own module.

WHEN IT IS CALLED. After "Confirm and add" (`trial_handlers.py`) and after a removal of an applied step (the bin of its card, `audit_stack.py`): only applied steps are saved, never a trial
and never a staged condition (D-0302, D-0314). It never raises: a failure to save is a plain warning that the caller shows (D-0050: nothing is lost silently).

PROVISIONAL (the builder's words): every sentence of the warnings.

# @deps
# provides: function:save_audit_session, class:SaveRefused
# consumes: app/modules/session_manager.py (SessionManager.write_t3_ghost), libs/utils/src/utils/error_notice.py (notice), libs/utils/src/utils/pipeline_error.py (PipelineError)
# consumed_by: app/handlers/audit_stack.py, app/handlers/home_theater.py, app/tests/test_write_t3_ghost_warning.py, app/tests/test_session_keys_missing_told.py
# doc: .claude/design/session_register.md, .claude/knowledge/architecture_decisions.md#ADR-094, .claude/knowledge/decision_ledger.md (D-0302, D-0314, D-0680)
# @end_deps
"""
from __future__ import annotations

from app.shared.notices import HOME_SPACE, lines_of_space
from app.modules.changed_elsewhere import CHANGED_WORDS, NO_LOCK_WORDS, REPLACED_WORDS, not_loaded_words
from app.modules.session_register import SessionChangedElsewhere
from app.modules.trial_guard import TrialStepRefused
from utils.error_notice import notice
from utils.pipeline_error import PipelineError


class SaveRefused(str):
    """The warning of a save that the writer REFUSED (the session holds what this page does not): the change must not be made, unlike a save that failed for a fault of the folder."""


def save_audit_session(state: dict, session_manager, notif_log: list | None = None, *, from_reshuffle: bool = False) -> str | None:
    """Write the save of the audit steps; returns a user-facing warning string on failure, None on success. A `SaveRefused` warning: the writer refused, the caller does not make the change.

    The save goes into the session the view is on (`state["session_id"]`, the register of the recipe on its main data) and into its active audit: addressed by the register id, never by a
    hash of the recipe or the data, so steps cannot be written under other data (S1, M721 point 1).

    ADR-094/PIPELINE-ERROR-WIRE-2: a failed save used to print the PipelineError to the console only; a failed save (the audit steps lost on a refresh) is invisible to the user it matters to,
    so the caller shows the returned text.
    """
    session_id = state.get("session_id") or ""
    if not session_id:
        return "⚠️ " + notice(
            "The audit steps were applied in this view but not saved: this view has no session record yet (the session is made when the recipe and its data are loaded), so there is no "
            "session file to write them to; they are lost when the page is reloaded",
            "look in the Alerts panel for a problem with the recipe or its data, then apply "
            "again; export the bundle to keep the steps")
    if not session_manager.writable:
        return "⚠️ " + notice(
            "The audit steps were applied in this view but not saved: the user folder cannot be written",  # PROVISIONAL wording
            "export the bundle to keep the steps, or fix the user folder and restart")
    try:
        session_manager.write_t3_ghost(
            session_id=session_id,
            audit_steps=state.get("audit_pipeline", []),
            plot_overrides=state.get("plot_overrides", {}),
            notification_log=lines_of_space(notif_log or [], HOME_SPACE),      # D-1412: a session is HOME's
            recipe_sha256=state.get("data_analysis_recipe_sha256") or "",
            from_reshuffle=from_reshuffle,      # D-1337: the save of a Reshuffle replaces the newest save when that one is a Reshuffle's too
        )
    except SessionChangedElsewhere:      # item 665: somebody else wrote between the check and this save, or the page never loaded the saved steps
        steps, pins = session_manager.not_loaded(session_id)
        if session_manager.replaced_by_own_import(session_id):
            return SaveRefused("⚠️ " + REPLACED_WORDS)
        return SaveRefused("⚠️ " + (not_loaded_words(steps, pins) if (steps or pins) and not session_manager.changed_elsewhere(session_id) else CHANGED_WORDS))
    except TrialStepRefused as refused:      # trial slice T0: not a problem of the folder; say what it is
        return SaveRefused("⚠️ " + str(refused))
    except Exception as exc:
        pe = PipelineError(
            component="AuditStack",
            problem=f"T3 ghost save failed: {type(exc).__name__}: {exc}",
            location="save_audit_session()",
            fix="Check that the session directory is writable and the deployment 'user_data' path is valid. T3 state was applied in-memory but will not survive a page refresh.",
            who="operator",
            category="t3_apply",
            surface="audit_panel",
            severity="warning",
            evidence={"session_id": session_id, "error_type": type(exc).__name__, "error_detail": str(exc)[:200]},
        )
        print(pe.format())
        return f"⚠️ {pe.problem} {pe.fix}"
    if session_manager.no_lock and not session_manager.no_lock_told:
        session_manager.no_lock_told = True
        return "⚠️ " + NO_LOCK_WORDS
    return None
