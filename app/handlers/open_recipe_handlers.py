"""
@deps
provides: function:define_server (the one writer of server.py's value `chosen_recipe`, HOME-TABS-DRAWN-TWICE)
consumes: app/modules/recipe_start.py (recipe_choice); the reactive.Value `chosen_recipe` (made by server.py) is handed in
consumed_by: app/src/server.py, app/tests/test_open_recipe_value.py
doc: .claude/rules/ui_implementation_contract.md section 14 (R1 to R4)
@end_deps

The recipe this view works on, as one value.

Why: the selector is mounted after HOME's first draw, so its input goes from "not there" to the recipe the app already used (the one the deployment names, or none). A reader of the
input itself is run again by that step although nothing changed: HOME drew its tabs twice, and a click made between the two draws was undone. The value starts at the deployment's recipe
and is written here only when the selector reports another one, so a reader of the value is run again only when the recipe changes.
"""
from shiny import reactive

from app.modules.recipe_start import recipe_choice


def define_server(input, output, session, *, safe_input, chosen_recipe):
    """Keeps `chosen_recipe` (a recipe id, or None for "no recipe chosen") equal to what the selector reports."""

    # priority: the value is written before the other effects of the same message run, so none of them acts on the recipe that was just left
    @reactive.Effect(priority=100)
    def _follow_selector():
        reported = safe_input(input, "data_analysis_recipe_id", None)
        if reported is None:
            return      # the selector is not on the page (not yet drawn, or hidden by the deployment): the value stays
        recipe_id = recipe_choice(reported, None)
        with reactive.isolate():
            if chosen_recipe.get() != recipe_id:      # idempotent guard (section 14, R3)
                chosen_recipe.set(recipe_id)
