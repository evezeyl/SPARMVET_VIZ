"""HOME asks before the first run on the example data of a template: "Replace it" or "Continue" (slice W4b; D-0967, D-1022, D-0966, D-0968).

@deps
provides: function:define_server, output:example_data_notice_ui, input:example_data_answer
consumes: app/modules/example_data_use.py (take_example_data, example_session, follow_example_session, notice_lines, taken_words, QUESTION), app/modules/orchestrator.py (example_offer, example_data_of, decline_example, forget_declined), app/modules/recipe_start.py (recipe_choice); data_refresh_trigger (reactive value of server.py) is handed in
consumed_by: app/src/server.py
doc: .claude/design/session_workspace.md (W4), .claude/design/session_register.md (9o), .claude/design/spaces/HOME.md section 16, .claude/design/session_register.md
@end_deps

While the view must ask (`DataOrchestrator.example_offer`: the template has an example-data file, the view holds no file of it yet, the user did not answer "Replace it"), the
theater builds and reads nothing (`recipe_gate_handlers.view_data_status` says the data is not usable yet) and this output shows the question above it, with each table and the
file the example data names for it. "Continue" copies the listed files into the session (`example_data_use.take_example_data`); "Replace it" opens the Data Import panel and
the tables wait for their files (D-0764). A session of this template is never followed by itself (D-1058): while sessions of the template are listed (`session_list_handlers`) the
question waits; it is asked when the user starts a new session (the same files and template content find the same session, D-0999, D-1062).

Reactive rules (ui_implementation_contract.md section 14): the render only reads (R1); it mounts the two buttons but reads no answer of them (R4); the answer is one input set
by the buttons with the template id and a time stamp (`Shiny.setInputValue`, priority event), so a click is bound to the template it was shown for and a button drawn again does
not repeat or lose a click; the effects write only on a new answer (R3). PROVISIONAL: every sentence, the placement (above the theater, the place of the template notice), the
buttons (Type 1 primary "Continue", the grey outline "Replace it").
"""
from __future__ import annotations

import json

from shiny import reactive, render, ui

from app.modules import example_data_use as edu
from app.modules import session_choice as sc
from app.shared.notices import make_notifier
from app.modules.recipe_start import recipe_choice

NOTICE_ID = "example_data_notice_ui"
ANSWER_ID = "example_data_answer"
CONTINUE = "continue"
REPLACE = "replace"
DATA_IMPORT_PANEL = "Data Import"      # the value of the Data Import panel of HOME's left accordion (`home_theater._render_data_import`)


def _answer_js(recipe_id: str, answer: str) -> str:
    return f"Shiny.setInputValue('{ANSWER_ID}', {{recipe: {json.dumps(recipe_id)}, answer: '{answer}', at: Date.now()}}, {{priority: 'event'}});"


def notice_ui(recipe_id: str, example, can_replace: bool, panel: bool = False):
    """The question (PROVISIONAL words): the sentence of the design page, the tables and their files, the two buttons. Without the Data Import panel in this deployment only
    "Continue" is offered and one line says so."""
    rows = [ui.tags.li(line) for line in edu.notice_lines(example)]
    buttons = [ui.tags.button("Continue", type="button", id="example_data_continue", class_="btn btn-primary btn-sm", onclick=_answer_js(recipe_id, CONTINUE))]
    if can_replace:
        buttons.append(ui.tags.button("Replace it", type="button", id="example_data_replace", class_="btn btn-outline-secondary btn-sm", onclick=_answer_js(recipe_id, REPLACE)))
    lines = [ui.tags.div(edu.QUESTION, id="home_example_data_question", style="font-weight: 600;"),
             ui.tags.div(f"Template '{recipe_id}': nothing is built or shown until you answer. \"Continue\" copies these files into a new session; your files and the "
                         "template's files are not changed." + (" \"Replace it\" opens the Data Import panel for your own files." if can_replace else ""), class_="spv-text-sm"),
             ui.tags.ul(*rows, class_="spv-text-sm mb-1")]
    if not can_replace and panel:
        lines.append(ui.tags.div("The metadata upload is switched off here, so the example metadata cannot be replaced in this setup. If you choose Continue and then upload "
                                 "data files of your own in Data Import, they are used together with the example metadata.", class_="spv-text-sm"))
    elif not can_replace:
        lines.append(ui.tags.div("This deployment has no Data Import panel, so the example data cannot be replaced here.", class_="spv-text-sm"))
    return ui.div(*lines, ui.div(*buttons, class_="d-flex gap-2 mt-1"), id="home_example_data_notice", class_="alert alert-warning m-2 p-2", role="status",
                  style="font-size: 0.8rem;")


def define_server(input, output, session, *, bootloader, orchestrator, safe_input, session_manager, data_refresh_trigger, recipe_run_version, notification_log=None):
    _notify = make_notifier(notification_log, "session")
    _handled = {"at": None}

    def _recipe_id():
        return recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())

    def _refresh():
        """Every reader looks again: the files of the view changed (the data trigger) and so may the session's copy it runs (the run version, read by `active_cfg`)."""
        with reactive.isolate():
            data_refresh_trigger.set(data_refresh_trigger.get() + 1)
            recipe_run_version.set(recipe_run_version.get() + 1)

    @reactive.Effect(priority=100)
    def _forget_declined():
        """An answer "Replace it" holds only while its template stays chosen. Runs before the outputs of the same flush."""
        recipe_id = _recipe_id()
        if safe_input(input, "sidebar_nav", "Home") != "Home":
            return
        orchestrator.forget_declined(keep=recipe_id)

    @output
    @render.ui
    def example_data_notice_ui():
        """The question before the first run on example data; empty otherwise and outside HOME. Writes nothing."""
        data_refresh_trigger.get()
        recipe_id = _recipe_id()
        if safe_input(input, "sidebar_nav", "Home") != "Home" or not recipe_id or recipe_id not in bootloader.available_data_analysis_recipes:
            return ui.div()
        if not orchestrator.example_offer(recipe_id):
            return ui.div()
        if sc.pending(session_manager, orchestrator, recipe_id, bootloader.is_enabled("session_management_enabled"))[0]:
            return ui.div()      # D-1058: the sessions of the template are listed first; the question follows when the user starts a new session
        example = orchestrator.example_data_of(recipe_id)
        data_on, meta_on = bootloader.is_enabled("data_ingestion_enabled"), bootloader.is_enabled("metadata_ingestion_enabled")
        return notice_ui(recipe_id, example, edu.can_replace([*example.entries, *example.unlisted], data_on=data_on, meta_on=meta_on), panel=data_on or meta_on)

    @reactive.Effect
    @reactive.event(lambda: safe_input(input, ANSWER_ID, None), ignore_none=True)
    def _answer():
        answer = safe_input(input, ANSWER_ID, None) or {}
        if not isinstance(answer, dict) or answer.get("at") == _handled["at"]:
            return
        _handled["at"] = answer.get("at")
        recipe_id = answer.get("recipe")
        with reactive.isolate():
            if recipe_id != _recipe_id() or not orchestrator.example_offer(recipe_id):
                _notify("That question was for another template or was already answered; nothing was done.", type="warning", duration=8)
                _refresh()
                return
            if answer.get("answer") == REPLACE:
                orchestrator.decline_example(recipe_id)
                ui.update_accordion_panel("nav_accordion", DATA_IMPORT_PANEL, show=True)
                _notify("The example data was not used. Upload a file for each table in the Data Import panel; each table waits for its file.", type="message", duration=10)
                _refresh()
                return
            try:
                taken = edu.take_example_data(orchestrator, recipe_id)
            except OSError as exc:
                _notify(f"The example data could not be copied into the session ({exc}); nothing was imported. Check that the user data folder can be written and try again.",
                        type="error", duration=12)
                return
            if not taken.imported:
                orchestrator.decline_example(recipe_id)      # nothing could be copied: the tables wait for their files, named (D-0764), the question is not asked again
            _notify(edu.taken_words(taken), type="warning" if taken.not_imported or taken.problems else "message", duration=12)
            _refresh()
