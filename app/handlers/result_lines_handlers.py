# @deps
# provides: function:define_result_lines_server
# consumes: app/shared/notices.py (Scope, scope_change, all_result_ids), app/modules/recipe_start.py (recipe_choice)
# consumed_by: app/handlers/home_theater.py
# doc: .claude/rules/ui_implementation_contract.md#result-lines-of-the-panels
# @end_deps
"""Takes the result lines of the panels away when what they talk about is gone (PROVISIONAL; Eve, 2026-12-06).

One effect follows the scope of the view (recipe, mode, session). A change of the recipe or of the mode removes the result line of every panel; a change of the session
from one session to another raises `areas_epoch`, which the panels that keep a result on the page (the report of an imported bundle, the result of a metadata update) read
to forget it. The rule and its reasons are `app/shared/notices.py`. The effect writes the epoch only when the scope really moved (R3).
"""
from __future__ import annotations

from shiny import reactive, ui

from app.modules.recipe_start import recipe_choice
from app.shared.notices import Scope, all_result_ids, scope_change


def define_result_lines_server(input, output, session, *, bootloader, safe_input, home_state, areas_epoch):
    last: dict = {"scope": None}

    @reactive.Effect
    def _follow_the_scope():
        now = Scope(
            recipe=recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe()) or "",
            mode=safe_input(input, "home_mode", "exploration") or "exploration",
            session=((home_state.get() or {}).get("session_id") or "") if home_state is not None else "",
        )
        change = scope_change(last["scope"], now)
        last["scope"] = now
        if change.notices:
            for result in all_result_ids():
                ui.notification_remove(result)
        if change.areas:
            with reactive.isolate():
                areas_epoch.set(areas_epoch.get() + 1)
