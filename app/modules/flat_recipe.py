"""The ONE writer of a recipe as one flat file: the resolved recipe (every `!include` already read by the loader) written as plain YAML (D-0975, D-0977).

What it is for: the session's copy of a template is this file, made ONCE when the template is imported into a session (`app/modules/recipe_copy.py`), and the import of a template into a session is its only caller. No audit recipe is
written any more (D-1311, ADR-108). There is no second writer.

`flat_recipe_of(raw)` is the recipe the loader gave (`LoadedDataAnalysisRecipe.raw`) as a dictionary that can be written to a file and loaded again: a deep copy without the loader's
own root-level `plots` mirror (a recipe written with it does not load again: a root `plots:` is refused). `recipe_text(recipe)` is its text. Loading that text gives the same resolved
recipe as the template (the same dictionary, so the same table keys, ADR-089, ADR-101); `app/tests/test_session_flat_copy.py` checks it on every shipped recipe.

Pure: no Shiny, no file. Consumed by: app/modules/recipe_copy.py (the import of a template), app/modules/audit_places.py (the audit copy HOME runs, in memory).
If deleted: no session can keep its copy of a template.

# @deps
# provides: function:flat_recipe_of, function:recipe_text
# consumes: -
# consumed_by: app/modules/recipe_copy.py, app/modules/audit_places.py, app/handlers/export_handlers.py, app/tests/test_session_flat_copy.py
# doc: .claude/design/session_workspace.md (W2), .claude/knowledge/decision_ledger.md (D-0975, D-0977)
# @end_deps
"""
from __future__ import annotations

import copy

from utils.strict_yaml import dump_plain

LOADER_MIRROR = "plots"      # the loader's own root-level copy of the plots of `analysis_groups` (config_loader.py); never written to a file


def flat_recipe_of(raw: dict) -> dict:
    """The resolved recipe `raw` as a recipe that can be written as one file: a deep copy without the loader's root-level `plots` mirror. The argument is not changed."""
    flat = copy.deepcopy(raw)
    flat.pop(LOADER_MIRROR, None)
    return flat


def recipe_text(recipe: dict) -> str:
    """The text of a recipe dictionary as one YAML file: the keys in their order, unicode kept. The same dictionary always gives the same text, so the same content is the same
    file (the same content hash)."""
    return dump_plain(recipe, sort_keys=False, allow_unicode=True)
