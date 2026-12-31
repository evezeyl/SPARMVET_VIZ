"""
@deps
provides: function:define_server (the red warning of the ids at the top of HOME, its button "I have read this", the one line of the Export panel), output:id_warning_ui, output:export_id_warning_ui
consumes: app/modules/id_warning.py (warning_lines, read_status, mark_read, quiet_line, log_place_text), app/shared/machine_text.py (bundle_text), app/modules/id_check_run.py (IdCheckRun, through the state the opening writes); id_run_state (a reactive.Value of home_theater.py, written by opening_handlers.py) and safe_input are handed in
consumed_by: app/handlers/home_theater.py
doc: .claude/knowledge/decision_ledger.md (D-0582, D-0585, D-0613), .claude/rules/ui_implementation_contract.md#14, .claude/rules/rules_css_style_spec.md
@end_deps

HOME shows what the checks of the ids found (D-0582): a red warning above the tabs, in every app features file (no flag gates a warning), and a button "I have read
this" that blocks nothing. A click is written in the log of the ids (`utils.id_log.record_read`) and the warning shrinks to one quiet line that can be opened again.

Rules this file keeps (`ui_implementation_contract.md` section 14):
- the two outputs only read: they never write a reactive value (R1); the opening effect writes `id_run_state` with an equality guard;
- the outputs are small and of their own: the warning never draws HOME's tabs or the Export panel's fields again (R4); the Export panel only mounts the slot;
- the buttons set an input with priority `event` and a time stamp, so that a click is always a new value even when the output was drawn again (a plain action
  button that is drawn again starts again at its old count and a second recipe's first click would not be seen).
"""
from __future__ import annotations

from shiny import reactive, render, ui

from app.shared.machine_text import bundle_text
from app.modules.id_warning import (content_fingerprint, ids_differ, log_place_text, mark_read, quiet_line, read_status, remedies_of, warning_count,
                                    warning_lines)

WARNING_ID = "id_warning_ui"
EXPORT_SLOT_ID = "export_id_warning_ui"
TITLE = "Check the ids before you use these results."
LOG_TITLE = "The log of the ids could not be written."    # PROVISIONAL words: the only finding is the log, the ids themselves are equal
NAME_TITLE = "A column the app adds has another name than the recipe writes."    # PROVISIONAL words: the only finding is the name of a marker column (D-1347)
REPEATED_TITLE = "Some lines of your data are there more than once."    # PROVISIONAL words (D-0747)
READ_BUTTON = "I have read this"


def _click(input_id: str) -> str:
    return f"Shiny.setInputValue('{input_id}', Date.now(), {{priority: 'event'}});"


def define_server(input, output, session, *, chosen_recipe, bootloader, safe_input, id_run_state, recipe_open=None):
    """Registers the warning, the line of the Export panel (with `export_enabled` only) and the three clicks. `id_run_state`: HOME's `reactive.Value`, None or a dict
    {signature, recipe_id, recipe_sha256, data_batch_hash, folder, run} written by the opening of a recipe. `recipe_open`: a callable, True while HOME has a usable recipe on data (the
    view's `active_cfg` is not the empty stand-in): without data (the session of the view was deleted and the question of the example data is asked again, or a file is missing) the
    warning and the line of the Export panel say nothing, so they never point to the log of a session that is gone (walk 2026-12-05, finding 5)."""
    read_version = reactive.Value(0)        # moves when a click was written, so the outputs read the log again
    reopened_for = reactive.Value(None)     # the signature whose warning the user opened again from the quiet line
    click_problem = reactive.Value(None)    # (signature, text) of a click that could not be written
    shown = bundle_text(bootloader)         # no folder of this computer on the screen; the log is named by `log_place_text`, and only a write that failed is printed in full to the console

    def _open_recipe_state():
        """The state of the recipe HOME shows now, or None (nothing opened yet, or the state belongs to another recipe)."""
        if recipe_open is not None and not recipe_open():
            return None
        state = id_run_state.get()
        if not state:
            return None
        current = chosen_recipe()
        return state if state["recipe_id"] == current else None

    def _status(state):
        read_version.get()
        return read_status(state["folder"], state.get("session_id"), state["recipe_sha256"], state["data_batch_hash"], content_fingerprint(state["run"]))

    @output
    @render.ui
    def id_warning_ui():
        """The warning of the ids at the top of HOME. Reads the opening's state, the read state (the log file) and the open user space; writes nothing."""
        if safe_input(input, "sidebar_nav", "Home") != "Home":
            return ui.div()
        state = _open_recipe_state()
        if state is None:
            return ui.div()
        run = state["run"]
        lines = warning_lines(run, bootloader.is_enabled("test_lab_enabled"), remedies_of(bootloader.is_enabled))
        if not lines:
            return ui.div()
        status = _status(state)
        signature = state["signature"]
        opened = reopened_for.get() == signature
        if status.read and not opened:
            return ui.div(
                ui.tags.span(quiet_line(status) + " ", class_="spv-id-quiet-text"),
                ui.tags.a("Show again", href="#", class_="spv-id-link", onclick=_click("id_warning_show") + " return false;"),
                class_="spv-id-quiet", role="status")
        problem = click_problem.get()
        problem_text = problem[1] if problem and problem[0] == signature else (
            "The log of the ids cannot be written, so your click cannot be kept." if run.outcome is not None and not run.outcome.written else
            ("No session is open for this recipe and data yet, so your click cannot be kept." if not state.get("session_id") else None))
        action = (ui.tags.a("Hide", href="#", class_="spv-id-link", onclick=_click("id_warning_hide") + " return false;") if status.read else
                  ui.tags.button(READ_BUTTON, type="button", id="id_warning_read", class_="btn btn-primary spv-id-button", onclick=_click("id_warning_read")))
        return ui.div(
            ui.div(TITLE if (ids_differ(run) or run.error) else REPEATED_TITLE if run.repeated else LOG_TITLE if run.log_warning else NAME_TITLE, class_="spv-id-title"),
            ui.tags.ul(*[ui.tags.li(shown(line)) for line in lines], class_="spv-id-lines"),
            ui.div(shown(log_place_text(run)), class_="spv-id-place"),
            ui.tags.details(ui.tags.summary("Show the log of the ids"), ui.tags.pre(run.log_text or "", class_="spv-id-log"), class_="spv-id-detail",
                            open=opened or None),
            ui.div(problem_text, class_="spv-id-problem") if problem_text else ui.div(),
            ui.div(f"Read on {status.when.split('T')[0]}.", class_="spv-id-place") if status.read else ui.div(),
            ui.div(action, class_="spv-id-actions"),
            class_="spv-id-warning", role="alert")

    def export_id_warning_ui():
        """The one line of the Export panel: the bundle holds the log of the ids. Red until the warning was read."""
        state = _open_recipe_state()
        if state is None:
            return ui.div()
        remedies = remedies_of(bootloader.is_enabled)
        lines = warning_lines(state["run"], bootloader.is_enabled("test_lab_enabled"), remedies)
        if not lines:
            return ui.div()
        status = _status(state)
        text = f"This export includes the log of the ids: {warning_count(state["run"], lines, remedies)} warning(s)."
        if status.read:
            return ui.tags.small(f"{text} Read on {status.when.split('T')[0]}.", class_="text-muted d-block mb-1 spv-id-export-note")
        return ui.div(f"{text} Not read yet: see the warning at the top of HOME.", class_="spv-id-export-line")

    if bootloader.is_enabled("export_enabled"):    # the line of the Export panel exists only with the panel (ADR-071)
        output(render.ui(export_id_warning_ui))

    @reactive.Effect
    @reactive.event(input.id_warning_read)
    def _on_read():
        state = id_run_state.get()
        if not state:
            return
        if not state.get("session_id"):
            click_problem.set((state["signature"], "No session is open for this recipe and data yet, so your click cannot be kept."))
            return
        outcome = mark_read(bootloader.get_location("user_data"), state["session_id"], state["recipe_id"], state["recipe_sha256"], state["data_batch_hash"], content=content_fingerprint(state["run"]))
        if outcome.written:
            click_problem.set(None)
            read_version.set(read_version.get() + 1)
        else:
            click_problem.set((state["signature"], shown(f"Your click could not be kept: {outcome.problem}")))

    @reactive.Effect
    @reactive.event(input.id_warning_show)
    def _on_show():
        state = id_run_state.get()
        if state and reopened_for.get() != state["signature"]:
            reopened_for.set(state["signature"])

    @reactive.Effect
    @reactive.event(input.id_warning_hide)
    def _on_hide():
        if reopened_for.get() is not None:
            reopened_for.set(None)
