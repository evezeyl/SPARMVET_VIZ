"""
@deps
provides: function:initial_recipe (which recipe HOME opens at start, D-0741), function:recipe_choice (the id the selector reports, "" = none chosen), const:NO_RECIPE_PROMPT, const:NO_RECIPE_LINE
consumes: nothing (pure, no Shiny, no I/O)
consumed_by: app/src/bootloader.py, app/handlers/home_theater.py, app/handlers/opening_handlers.py, app/handlers/id_warning_handlers.py, app/handlers/data_import_handlers.py, app/handlers/export_handlers.py, app/src/server.py
doc: .claude/design/spaces/HOME.md sections 2 to 14
@end_deps

Which data analysis recipe HOME opens at start (D2 of HOME-DEMO-UPLOAD; ledger D-0741, D-0745; the words are PROVISIONAL).

The rule: the app chooses a recipe for the user only when it must. With the recipe selector visible and no recipe named (neither
`SPARMVET_DATA_ANALYSIS_RECIPE` nor `default_data_analysis_recipe` of the deployment), HOME opens with NO recipe and the user chooses; a
hidden selector (a static deployment) is unchanged, because the user could not choose.
"""
from __future__ import annotations

from typing import Iterable

NO_RECIPE_PROMPT = "Choose a data analysis template"
NO_RECIPE_LINE = "No data analysis template is chosen yet. Choose one in the list \"Data analysis template\" on the left."


def initial_recipe(selector_visible: bool, run_name: str | None, deployment_recipe: str | None,
                   available: Iterable[str]) -> str | None:
    """The recipe HOME opens with, or None for "no recipe chosen".

    - a recipe named by the run (`SPARMVET_DATA_ANALYSIS_RECIPE`), else by the deployment: that one, if it is available. A named recipe that
      failed its structure check is not opened and not replaced by another one (D-0767): with a visible selector HOME opens on the empty choice and shows
      the error of the named recipe, with a hidden one the bootloader has stopped before;
    - nothing named and the selector visible: None (the user chooses);
    - nothing named and the selector hidden: the first available recipe (unchanged; the bootloader refuses this case before it gets here).
    """
    available = list(available)
    named = run_name or deployment_recipe
    if named:
        if named in available:
            return named
        return None   # D-0767: no other recipe is picked for the user
    if selector_visible:
        return None
    return available[0] if available else None


def recipe_choice(reported: str | None, default: str | None) -> str | None:
    """The recipe a reader of the selector works on: the value the selector reports, the default while the selector is not on the page
    (None), and None when the selector reports the empty choice ("", the prompt). A reader never passes "" on to the orchestrator."""
    if reported is None:
        return default
    return reported or None
