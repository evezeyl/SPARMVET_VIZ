"""HOME lists the sessions of the chosen template and never opens one by itself (D-1058; D-1057, D-1059, D-1062).

@deps
provides: function:define_server, output:session_list_ui, input:session_list_choice
consumes: app/modules/session_choice.py (pending, row_lines, words), app/modules/orchestrator.py (choose_new_session, forget_chosen, example_offer), app/modules/recipe_start.py (recipe_choice); data_refresh_trigger (reactive value of server.py) is handed in
consumed_by: app/src/server.py, app/src/ui.py (the output slot); the click "Continue this session" is acted on by app/handlers/session_handlers.py (the Restore of the session panel)
doc: .claude/knowledge/decision_ledger.md (D-1058), .claude/design/session_register.md, .claude/rules/ui_implementation_contract.md (14)
@end_deps

When the user chooses a template and sessions of it exist, the theater shows a plain list of them above everything else: for each, "Continue this session" (the Restore of the session panel:
the session's own data, its own copy of the template, its audit; `session_handlers`) and, once, "Start a new session with data I choose" (the tables wait for the user's upload, or the example
data question follows for a template that has example data). Nothing is loaded before the user clicks.

Reactive rules (ui_implementation_contract.md section 14): the render only reads (R1); it mounts buttons but reads no answer of them (R4); a click is ONE input with the template id, the
session and a time stamp (`Shiny.setInputValue`, priority event), so a button drawn again neither repeats nor loses a click; the effects write only on a new click (R3). The choice "start a
new session" is not saved. PROVISIONAL: every sentence, the placement (above the notices of the theater) and the look (the white card of the catalog, Type 1 primary and the grey outline).
"""
from __future__ import annotations

import json

from shiny import reactive, render, ui

from app.modules.example_data_use import can_replace
from app.modules import session_choice as sc
from app.modules.session_choice import nothing_loaded_words
from utils.errors import SPARMVET_Error
from app.shared.notices import make_notifier
from app.modules.recipe_start import recipe_choice

LIST_ID = "session_list_ui"
CHOICE_ID = "session_list_choice"
CONTINUE = "continue"
NEW = "new"
DATA_IMPORT_PANEL = "Data Import"      # the value of the Data Import panel of HOME's left accordion


def choice_js(recipe_id: str, action: str, session_id: str = "") -> str:
    return (f"Shiny.setInputValue('{CHOICE_ID}', {{recipe: {json.dumps(recipe_id)}, session: {json.dumps(session_id)}, action: '{action}', at: Date.now()}}, "
            "{priority: 'event'});")


def list_ui(recipe_id: str, rows: list, not_openable: int):
    """The list (PROVISIONAL words): the title, one sentence, one block per session with its button, the button for a new session."""
    blocks = []
    for n, row in enumerate(rows):
        lines = sc.row_lines(row)
        mark = [ui.tags.div(lines[-1], class_="spv-text-sm", style="font-weight: 600;")] if row.older_template else []
        body = [ui.tags.div(lines[0], style="font-weight: 600;")] + [ui.tags.div(t, class_="spv-text-sm") for t in lines[1:(-1 if row.older_template else None)]] + mark
        blocks.append(ui.div(
            *body,
            ui.tags.button(sc.CONTINUE_WORDS, type="button", id=f"session_list_continue_{n}", class_="btn btn-primary btn-sm mt-1 spv-session-list-continue",
                           onclick=choice_js(recipe_id, CONTINUE, row.session_id)),
            class_="spv-session-list-row p-2 mb-2", style="border: 1px solid #dee2e6; border-radius: 6px;"))
    extra = [ui.tags.div(sc.NOT_OPENABLE.format(n=not_openable), class_="spv-text-sm mb-2")] if not_openable else []
    return ui.div(
        ui.tags.div(sc.TITLE, style="font-weight: 700;"),
        ui.tags.div(sc.INTRO, class_="spv-text-sm mb-2"),
        *blocks, *extra,
        ui.tags.button(sc.NEW_WORDS, type="button", id="session_list_new", class_="btn btn-outline-secondary btn-sm", onclick=choice_js(recipe_id, NEW)),
        id="home_session_list", class_="spv-panel m-2 p-2", role="region", **{"aria-label": sc.TITLE}, style="font-size: 0.8rem; background: #ffffff;")


def define_server(input, output, session, *, bootloader, orchestrator, safe_input, session_manager, data_refresh_trigger, notification_log=None):
    _notify = make_notifier(notification_log, "session")
    _handled = {"at": None}

    def _recipe_id():
        return recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())

    def _enabled() -> bool:
        return bootloader.is_enabled("session_management_enabled")

    @reactive.Effect(priority=100)
    def _forget_choice():
        """"Start a new session" holds while its template stays chosen (D-1059): choosing another template, or the empty choice, asks again. Runs before the outputs of the same flush."""
        recipe_id = _recipe_id()
        if safe_input(input, "sidebar_nav", "Home") != "Home":
            return
        orchestrator.forget_chosen(keep=recipe_id)

    @output
    @render.ui
    def session_list_ui():
        """The list of the sessions of the chosen template while nothing is loaded; empty otherwise and outside HOME. Writes nothing."""
        data_refresh_trigger.get()
        recipe_id = _recipe_id()
        if safe_input(input, "sidebar_nav", "Home") != "Home" or not recipe_id or recipe_id not in bootloader.available_data_analysis_recipes:
            return ui.div()
        rows, not_openable = sc.pending(session_manager, orchestrator, recipe_id, _enabled())
        if not rows:
            return ui.div()
        return list_ui(recipe_id, rows, not_openable)

    @reactive.Effect
    @reactive.event(lambda: safe_input(input, CHOICE_ID, None), ignore_none=True)
    def _choice():
        """"Start a new session with data I choose": the list goes, the tables wait for the user's files (D-0764). "Continue this session" is acted on by the Restore (`session_handlers`)."""
        answer = safe_input(input, CHOICE_ID, None) or {}
        if not isinstance(answer, dict) or answer.get("action") != NEW or answer.get("at") == _handled["at"]:
            return
        _handled["at"] = answer.get("at")
        recipe_id = answer.get("recipe")
        with reactive.isolate():
            if recipe_id != _recipe_id():
                _notify("That list was for another template; nothing was done.", type="warning", duration=8)
                data_refresh_trigger.set(data_refresh_trigger.get() + 1)
                return
            orchestrator.choose_new_session(recipe_id)
            if orchestrator.example_offer(recipe_id):
                own = ", or replace it with your own files" if can_replace(bootloader.is_enabled) else ""
                _notify(f"Nothing is loaded. Answer the question about the example data{own}.", type="message", duration=10)
            else:
                try:
                    tables = list(orchestrator.dataset_schemas(recipe_id))
                except SPARMVET_Error:      # the template's own problem is told by HOME; the data switch decides here
                    tables = []
                if any(orchestrator.uploads.of(t) for t in tables) or (not tables and orchestrator.uploads.data):
                    ui.update_accordion_panel("nav_accordion", DATA_IMPORT_PANEL, show=True)
                _notify(nothing_loaded_words(tables, orchestrator.uploads), type="message", duration=10)
            data_refresh_trigger.set(data_refresh_trigger.get() + 1)
