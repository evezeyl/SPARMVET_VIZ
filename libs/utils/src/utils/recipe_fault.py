"""The one sentence for a fault of the recipe that is found while audit steps are checked (FROM-EXPORT-FIX, third round).

HOME (the run of the audit, the refusal of a column drop) and the export (the notice of a refused export) say it with this function, so that the cause is told the same way in both: the recipe
is at fault at a place that cannot be built, an audit step cannot be judged because of it, and where to correct it. PROVISIONAL words.

Consumed by: app/modules/audit_run.py, libs/utils/src/utils/key_drop.py, app/modules/export_audit_check.py, app/shared/build.py, app/modules/audit_places.py.
If deleted: HOME and the export tell a fault of the recipe in two different ways again.

# @deps
# provides: function:recipe_fault_words, function:copy_advice_for, constant:SESSION_COPY_ADVICE, constant:OWN_COPY_ADVICE
# consumes: -
# consumed_by: app/shared/build.py, app/modules/audit_places.py, app/modules/audit_run.py, app/modules/export_audit_check.py, libs/utils/src/utils/key_drop.py, libs/utils/tests/test_recipe_fault.py
# doc: .claude/knowledge/decision_ledger.md (D-1514, D-1458)
# @end_deps
"""
from __future__ import annotations

from typing import List, Optional

# PROVISIONAL words. A view that runs its own copy of the recipe, which the user cannot change (HOME), adds one of these two sentences to every advice to change the recipe.
# The one a user gets says only what that setup offers: without a Session panel there is no session to start and there are no audit steps.
SESSION_COPY_ADVICE = ("This session runs its own copy of the recipe, which you cannot change: make the change in the recipe file, then start a new session. "
                       "The audit steps stay in the old session.")
OWN_COPY_ADVICE = "This app runs its own copy of the recipe, which you cannot change here: make the change in the recipe file, then load the page again."


def copy_advice_for(session_panel: bool) -> str:
    """The sentence for a view that runs its own copy of the recipe. `session_panel`: the setup shows the Session panel (`session_management_enabled`)."""
    return SESSION_COPY_ADVICE if session_panel else OWN_COPY_ADVICE


def recipe_fault_words(place: str, blocks: List[str], why: str, judged: Optional[str] = None, copy_advice: str = "") -> str:
    """The recipe is the cause: `place` cannot be built (`why` is the engine's own words); `blocks` (ids of audit steps) or `judged` (a sentence part such as "The drop of the column 'x' at T1:T")
    cannot be judged because of it; and where to correct it. `copy_advice`: the sentence of `copy_advice_for` when the recipe read is the view's own copy, else ""."""
    if judged:
        said = f" {judged} cannot be judged because {place} cannot be built."
    elif blocks:
        said = f" The audit step{'s' if len(blocks) > 1 else ''} {', '.join(blocks)} cannot be judged because {place} cannot be built."
    else:
        said = ""
    return (f"The recipe is at fault, not an audit step: the place {place} cannot be built ({why}).{said} "
            f"Correct the recipe at {place} (Validate in BLUEPRINT, or the person who runs this app); removing an audit step does not help."
            + (f" {copy_advice}" if copy_advice else ""))
