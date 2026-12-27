"""The notice of HOME that the template of the session changed, and its button "Keep my copy" (W7; D-0954, D-0958, D-0979, D-0999).

@deps
provides: function:define_server, output:template_notice_ui
consumes: app/modules/template_notice.py (check, notice_lines, internal_names, keep_my_copy), app/modules/orchestrator.py (recipe_run); the template path through recipe_copy.template_file, app/modules/recipe_start.py (recipe_choice), app/modules/session_manager.py (read_register, add_event), app/src/bootloader.py (copy_gate); recipe_run_version (reactive value of server.py) is handed in
consumed_by: app/src/server.py
doc: .claude/design/session_workspace.md (W7), .claude/design/session_register.md (9m), .claude/knowledge/decision_ledger.md (D-0954, D-0958, D-0979, D-0999 (as changed by D-1062), D-1028 (delete part replaced by D-1061))
@end_deps

When the template of the open recipe is not what the session's copy was taken from, HOME says so above the theater with two buttons. This file holds the notice and "Keep my copy" (one event in the
register, nothing else changes). "Start a new session on the new template" asks first and keeps the old session (D-1061): its question and its effects live in `session_handlers.py`, next to the other
actions on a session, and use the same `template_notice` logic.

Two-Category Law and the reactive rules (ui_implementation_contract.md section 14): the render only reads (R1); the effect that writes a click runs once per click (R3) and acts on the notice AS IT
WAS SHOWN: when the template changed again since, nothing is recorded and the user is told (a choice is never recorded against a template the user has not seen). The output mounts two buttons but reads
no choice of them, so it is an output of its own (R4). It reads `sidebar_nav`, so it is empty outside HOME. PROVISIONAL: every sentence and the placement; the style reuses the amber alert and the
buttons of the CSS catalog (Type 1 primary, the grey outline).
"""
from __future__ import annotations

from shiny import reactive, render, ui

from app.modules import template_notice as tn
from app.shared.notices import make_notifier
from app.modules.recipe_start import recipe_choice

NOTICE_ID = "template_notice_ui"
KEEP_ID = tn.KEEP_BUTTON
NEW_SESSION_ID = tn.NEW_SESSION_BUTTON


def define_server(input, output, session, *, bootloader, orchestrator, safe_input, session_manager, recipe_run_version, data_refresh_trigger=None, notification_log=None):
    _notify = make_notifier(notification_log, "session")
    _notice_version = reactive.Value(0)      # raised when the register changed (Keep): the notice looks again
    _shown: dict = {"key": None}             # the key of the notice as it was last drawn: Keep acts on that one, never on a template the user has not seen
    _handled = {"keep": 0}

    def _recipe_id():
        return recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())

    def _current():
        """The notice of the open recipe now, or None (also when there is no session, no sessions folder, or the session's copy cannot be used: the theater says why)."""
        recipe_id = _recipe_id()
        if not recipe_id or recipe_id not in bootloader.available_data_analysis_recipes:
            return None
        return tn.pending(session_manager, orchestrator, recipe_id, bootloader.copy_gate)

    @output
    @render.ui
    def template_notice_ui():
        """The notice of a template that changed since the session took its copy; empty outside HOME, with no session, or when nothing changed. Writes no reactive value."""
        recipe_run_version.get()
        _notice_version.get()
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()
        if safe_input(input, "sidebar_nav", "Home") != "Home":
            _shown["key"] = None
            return ui.div()
        notice = _current()
        _shown["key"] = notice.template_key if notice else None
        if notice is None:
            return ui.div()
        lines = tn.notice_lines(notice, sessions_offered=bootloader.is_enabled("session_management_enabled"))
        buttons = [ui.input_action_button(KEEP_ID, "Keep my copy", class_="btn btn-primary btn-sm")]
        if notice.can_start_new:
            buttons.append(ui.input_action_button(NEW_SESSION_ID, "Start a new session on the new template", class_="btn btn-outline-secondary btn-sm"))
        internal = tn.internal_names(notice)
        fold = ui.tags.details(ui.tags.summary("Internal names"), ui.tags.ul(*[ui.tags.li(line) for line in internal]), class_="spv-notice-detail", id="home_template_notice_internal") if internal else None
        return ui.div(
            ui.tags.div(lines[0], ui.tags.span(" " + " ".join(lines[1:]), class_="spv-text-sm"), id="home_template_notice_words"),
            fold,
            ui.div(*buttons, class_="d-flex gap-2 mt-2"),
            id="home_template_notice", class_="alert alert-warning m-2 p-2", role="status", style="font-size: 0.8rem;")

    @reactive.Effect
    def _keep_my_copy():
        clicks = int(safe_input(input, KEEP_ID, 0) or 0)
        previous, _handled["keep"] = _handled["keep"], clicks      # a button drawn again sends 0; `button_count.js` keeps its next click higher (`session_handlers._is_new_click`)
        if clicks <= previous:
            return
        with reactive.isolate():
            notice = _current()
            if notice is None or notice.template_key != _shown["key"]:
                _notify("The template changed again since that notice was drawn, so nothing was recorded. Read the new notice and choose again.", type="warning", duration=10)
                _notice_version.set(_notice_version.get() + 1)
                return
            try:
                event = tn.keep_my_copy(session_manager, notice)
            except Exception as exc:      # noqa: BLE001 - never silent: the notice stays and says why
                _notify(f"The choice could not be written into the session record ({exc}); the notice stays. Check that the user data folder can be written and click again.", type="error", duration=12)
                return
            _notify("This session keeps its own copy of the template. The notice comes back only if the template changes again." if event is not None
                    else "This session already keeps its own copy against this template.", type="message", duration=8)
            _notice_version.set(_notice_version.get() + 1)
            recipe_run_version.set(recipe_run_version.get() + 1)      # the theater was withheld until the answer: it, the opening and `active_cfg` look again
