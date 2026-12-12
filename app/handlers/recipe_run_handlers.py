"""The line of HOME that says the session runs on its own copy of the template (W2; D-0954, D-0975).

@deps
provides: function:define_server, output:recipe_run_banner_ui
consumes: app/modules/recipe_copy.py (run_banner_words), app/modules/orchestrator.py (recipe_run), app/modules/recipe_start.py (recipe_choice); recipe_run_version (reactive value of server.py) is handed in
consumed_by: app/src/server.py
doc: .claude/design/session_workspace.md (W2), .claude/knowledge/decision_ledger.md (D-0954, D-0975, D-0958)
@end_deps

Every session runs on its own flat copy of its template, made when the template was imported into the session. HOME says so in one quiet line above the theater: the template's name and
the day the copy was taken. There is no button: an update of a session to the current template is deferred (D-0958), and the notice of a changed template is slice W7. The line mounts
no control, so it is not on the list of `home_return.py`. It only reads (R1) and is an output of its own (R4). PROVISIONAL: every sentence; the style reuses the info alert.
"""
from __future__ import annotations

from shiny import render, ui

from app.modules import recipe_copy
from app.modules.recipe_start import recipe_choice

BANNER_ID = "recipe_run_banner_ui"


def define_server(input, output, session, *, bootloader, orchestrator, safe_input, recipe_run_version, data_refresh_trigger=None, notification_log=None):

    def _recipe_id():
        return recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())

    @output
    @render.ui
    def recipe_run_banner_ui():
        """The line of a view that runs a session's copy of a template; empty outside HOME, with no recipe, or when the copy cannot be used (the theater says why). Writes nothing."""
        recipe_run_version.get()
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()
        if safe_input(input, "sidebar_nav", "Home") != "Home":
            return ui.div()
        recipe_id = _recipe_id()
        if not recipe_id or (recipe_id not in bootloader.available_data_analysis_recipes and not orchestrator.is_copy_only(recipe_id)):
            return ui.div()
        if orchestrator.example_offer(recipe_id):
            return ui.div()      # W4b: no session yet; the question about the example data stands there (example_data_handlers)
        try:
            run = orchestrator.recipe_run(recipe_id)
        except Exception:      # noqa: BLE001 - `recipe_copy.CopyError`: the theater says why (`view_data_status`)
            return ui.div()
        if run is None:
            return ui.div()
        return ui.div(
            ui.tags.div(recipe_copy.run_banner_words(run), id="home_recipe_run_words"),
            (ui.tags.div(recipe_copy.template_absent_words(recipe_id), id="home_recipe_template_absent") if orchestrator.is_copy_only(recipe_id) else None),
            class_="alert alert-info m-2 p-2", role="status", style="font-size: 0.8rem;")
