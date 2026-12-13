"""A pipeline deployment hands its data to the session with no question (slice W6; D-0974, D-0976, D-1007, D-1022, D-0966, D-0968, D-0764).

@deps
provides: function:define_server
consumes: app/modules/pipeline_data.py (take_pipeline_data), app/modules/orchestrator.py (pipeline_data, session_files, pipeline_refusal), app/modules/recipe_start.py (recipe_choice); data_refresh_trigger and recipe_run_version (reactive values of server.py) are handed in
consumed_by: app/src/server.py
doc: .claude/design/session_workspace.md (W6), .claude/design/session_register.md (9p), .claude/design/spaces/HOME.md section 16, .claude/design/session_register.md
@end_deps

In a deployment that names a pipeline data file (`DataOrchestrator.pipeline_data`), when HOME shows a recipe and this view holds no file of it yet, the effect below copies the
files the pipeline lists into the session (`pipeline_data.take_pipeline_data`): no question, no "Replace it or continue" (PROVISIONAL, the builder's). A refused handoff (a file
missing, the file for another recipe, ...) imports nothing; HOME's theater names every reason (`recipe_gate_handlers.view_data_status`). HOME's sync then makes or finds the
session (`home_theater._sync_session_provenance`), as after an upload.

Reactive rules (ui_implementation_contract.md section 14): no render here; the effect writes only when what the view reads changed or the refusal changed (R3), so it never
loops on its own refresh. It runs before the outputs of the same flush (priority).
"""
from __future__ import annotations

from shiny import reactive

from app.modules.pipeline_data import take_pipeline_data
from app.modules.recipe_start import recipe_choice


def define_server(input, output, session, *, bootloader, orchestrator, safe_input, session_manager, data_refresh_trigger, recipe_run_version):
    if getattr(orchestrator, "pipeline_data", None) is None:
        return      # not a pipeline deployment: nothing to hand in

    def _recipe_id():
        return recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())

    def _refresh():
        """Every reader looks again: the files of the view changed (the data trigger) and so may the session's copy it runs (the run version, read by `active_cfg`)."""
        with reactive.isolate():
            data_refresh_trigger.set(data_refresh_trigger.get() + 1)
            recipe_run_version.set(recipe_run_version.get() + 1)

    @reactive.Effect(priority=100)
    def _take_pipeline_data():
        """The handoff of the pipeline's data for the recipe HOME shows, when this view holds no file of it (a new page, a deleted session). Writes only on a change."""
        recipe_id = _recipe_id()
        data_refresh_trigger.get()
        if safe_input(input, "sidebar_nav", "Home") != "Home":
            return
        if not recipe_id or recipe_id not in bootloader.available_data_analysis_recipes:
            return
        with reactive.isolate():
            if orchestrator.session_files(recipe_id):
                return      # the view already reads its files (the handoff, a Restore, an upload)
            before = orchestrator.pipeline_refusal(recipe_id)
            taken = take_pipeline_data(orchestrator, session_manager, recipe_id)
            if taken.imported or orchestrator.pipeline_refusal(recipe_id) != before:
                _refresh()
