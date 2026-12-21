"""The ONE definition of "the open recipe cannot be opened now" for the readers of HOME that run inside a reactive effect or calc.

A recipe is not openable when its file cannot be loaded (`RecipeLoadError`, any `DataAnalysisRecipeError`), when it cannot be drawn as a graph (`RecipeGraphError`), when the
plot or table asked for is not in it (`KeyError`), or when the session's copy of the template cannot be used (`recipe_copy.CopyError`, which holds `SeveralSessions`: several
stored sessions of this recipe on this data, D-0999), or when no recipe is chosen (`NoRecipeChosen`, a `RuntimeError` of its own: a plain `RuntimeError` is a fault of the code and is told by a reader, `app/modules/reader_fault.py`). In each case the user is told where the fault lives (the recipe gate, the theater's data status, the line of the session panel,
`home_theater._sync_session_provenance`); a reader that only asks "which place is this" answers "none" and does not raise.

WHY one tuple: an error that leaves a Shiny effect ends the user's session (the screen freezes). The tuple that `_place_of_choice` listed by hand named only the graph and load errors, so
a `CopyError` raised by `orchestrator.recipe_file` went up through the effect that clears the exploration filters. A new reader names this tuple (`app/tests/test_recipe_open_errors.py` fails
when a handler lists the graph or load error by hand, or an effect opens the graph outside a `try`). It is NOT a reason to catch `Exception`: a fault of the code must still be seen.

Pure of Shiny.

# @deps
# provides: constant:RECIPE_CANNOT_OPEN, class:NoRecipeChosen
# consumes: app/modules/recipe_copy.py (CopyError), libs/utils/src/utils/errors.py (DataAnalysisRecipeError), libs/utils/src/utils/recipe_graph.py (RecipeGraphError)
# consumed_by: app/handlers/home_theater.py, app/handlers/trial_handlers.py, app/modules/recipe_guide_view.py, app/tests/test_recipe_open_errors.py
# @end_deps
"""
from __future__ import annotations

from app.modules.recipe_copy import CopyError
from utils.errors import DataAnalysisRecipeError
from utils.recipe_graph import RecipeGraphError

class NoRecipeChosen(RuntimeError):
    """No recipe is chosen yet (the empty choice, D2) or none is usable: HOME shows the choice or the reason, so a reader that asks for the open recipe answers "nothing"."""


RECIPE_CANNOT_OPEN = (RecipeGraphError, DataAnalysisRecipeError, CopyError, KeyError, NoRecipeChosen)
