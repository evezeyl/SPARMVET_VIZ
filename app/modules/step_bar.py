"""The step bar of HOME in Audit mode: the words and the rules of what the bar offers, with no Shiny import (ADR-045, Two-Category Law).

The step bar is the ONE entry that creates an audit step (ledger D-0663, D-0672): it sits with the data preview, names the item it acts on, holds the step being built (a condition or a column
drop, one at a time) and the button "Try"; the answer of Try (the places, the marks "User verified", the reason, "Add to audit pipeline", "Discard") is its fold-out. The screen is
`app/handlers/step_bar_handlers.py`; the effects of Try and Add are `app/handlers/trial_handlers.py`.

All words here are PROVISIONAL (the owner reads them).

# @deps
# provides: function:try_state, function:drop_words, function:kind_of_input, function:fold_summary, const:KIND_CHOICES, const:TRY_BUTTON, const:STEP_BAR_LABEL
# consumes: app/modules/audit_try.py (KIND_FILTER, KIND_DROP, drops_from_selection)
# consumed_by: app/handlers/step_bar_handlers.py, app/handlers/trial_handlers.py, app/tests/test_step_bar.py
# doc: .claude/design/spaces/HOME.md sections 2 to 14, .claude/knowledge/decision_ledger.md (D-0663, D-0672)
# @end_deps
"""
from __future__ import annotations

from typing import Any, Optional, Sequence, Tuple

from app.modules.audit_place_view import step_place_refusal
from app.modules.button_words import FILTER_ADD_LABEL, TRY_LABEL
from utils.recipe_tiers import PLACE_KINDS
from app.modules.audit_try import KIND_DROP, KIND_FILTER, drops_from_selection

STEP_BAR_LABEL = "Create an audit step"                      # the accessible name of the region
KIND_CONDITION_LABEL = "Condition on rows"
KIND_DROP_LABEL = "Drop columns"
KIND_CHOICES = {KIND_FILTER: KIND_CONDITION_LABEL, KIND_DROP: KIND_DROP_LABEL}   # the plain switch: one kind at a time (D-0672)
KIND_LABEL = "Step to create"
TRY_BUTTON = TRY_LABEL
NEEDS_CONDITION = f"Add a condition row first (in the Filters panel on the left: column, operator, value, then {FILTER_ADD_LABEL}), then press {TRY_LABEL}."
CONDITION_HINT = f"No condition yet. Build it in the Filters panel on the left (column, operator, value, then {FILTER_ADD_LABEL})."
CONDITION_EDIT_HINT = "To change it, remove a row or reset in the Filters panel on the left."
NEEDS_PLACE_FOR_DROP = "Show a place (the tier 1 of a table, a named T2 or a named T3) in Path of the data first: columns are dropped at the item shown."   # PROVISIONAL (D-0878: a drop is offered at T1, T2 and T3; a plot is never a place, D-1456)
DROP_PLACE_PREFIXES = tuple(f"{kind}:" for kind in PLACE_KINDS)                  # the nodes a column drop is offered at (D-0878): a tier 1, a named T2, a named T3 (`T3:` is no plot any more, study 7.1); the metadata is never a place (D-0632)
NEEDS_DESELECTED = f"Deselect the columns to drop in the column chooser below the bar, then press {TRY_LABEL}."


def fold_summary(kind: str) -> str:
    """The first line of the fold-out: which kind of step the open trial is (the switch may have been moved since; the trial stays what it was tried as). PROVISIONAL words."""
    what = "a column drop" if kind == KIND_DROP else "a condition"
    return f"Result of Try: {what} (not applied): fold or open"


def kind_of_input(value: Any) -> str:
    """The kind of step the switch names (`KIND_FILTER` or `KIND_DROP`); anything else (no switch on the page, a stale value) is the condition, the default."""
    return KIND_DROP if value == KIND_DROP else KIND_FILTER


def drop_words(columns: Sequence[str]) -> str:
    """The step being built, in words, when it is a column drop (the columns named; no row is removed, said)."""
    if not columns:
        return "No column is deselected: nothing to drop yet."
    names = ", ".join(columns)
    return f"Drop {'the column' if len(columns) == 1 else f'the {len(columns)} columns'}: {names}. No row is removed."


def try_state(kind: str, n_rows: int, shown_place: Optional[str], column_names: Sequence[str], selection: Any, reach_problem: str = "") -> Tuple[bool, str, Tuple[str, ...]]:
    """(enabled, why not, the columns to drop) for the button Try of the bar. Never a silent grey: when the button is off the second item says why in one plain sentence.

    A condition needs at least one staged row. A drop needs a place to be the item shown (the tier 1 of a table, a named T2 or a named T3; D-0878) and at least one column deselected in
    the column chooser. A source file (or any item that is not a place) shown is refused FIRST, whatever the kind: the one sentence of `source_view` says that no step can be written there (D-0842).
    `reach_problem` is the sentence of `step_reach.choice_problem` / `plan_for` when the choice "This step reaches" cannot be used (a stale plot, no place for the plot): Try is off with that sentence."""
    refusal = step_place_refusal(shown_place)
    if refusal:
        return False, refusal, ()
    if reach_problem:
        return False, reach_problem, ()
    if kind == KIND_DROP:
        if not shown_place or not str(shown_place).startswith(DROP_PLACE_PREFIXES):
            return False, NEEDS_PLACE_FOR_DROP, ()
        columns = tuple(drops_from_selection(list(column_names), selection))
        if not columns:
            return False, NEEDS_DESELECTED, ()
        return True, "", columns
    if n_rows <= 0:
        return False, NEEDS_CONDITION, ()
    return True, "", ()
