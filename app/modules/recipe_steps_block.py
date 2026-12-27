"""The block "Recipe steps" of one place in the right panel of HOME in Audit mode (item 579): the recipe's own steps, one line each, grouped under the headings the recipe writes.

A recipe with no heading is drawn as before: one numbered list. With headings, each group shows its heading and sentence and keeps its lines, and the formulas they hold, in a fold
that is closed at first. The numbers of the lines run on through the groups. The fold remembers being opened like every box of the panel (`audit_sections`, `data-fold`).

# @deps
# provides: function:recipe_steps_block
# consumes: shiny (ui), app/modules/audit_tiers.py (recipe_groups), app/modules/audit_sections.py (AuditFolds, section)
# consumed_by: app/handlers/audit_stack.py, app/tests/test_recipe_steps_block.py
# doc: .claude/design/spaces/HOME.md section 13
# @end_deps
"""
from __future__ import annotations

from typing import Callable, Optional

from shiny import ui

from app.modules.audit_sections import AuditFolds, section
from app.modules.audit_tiers import recipe_groups

NO_STEPS = "The recipe writes no steps of its own here."


def _list(rows: list, start: int, formulas: bool):
    items = [ui.tags.li(line, *([ui.tags.pre("\n".join(held), class_="spv-step-formula")] if formulas and held else []), class_="audit-node-tier2") for line, held in rows]
    return ui.tags.ol(*items, class_="spv-sec-recipe", start=str(start) if start != 1 else None)


def recipe_steps_block(folds: AuditFolds, key: str, raw: dict, place: str, counts: Optional[Callable] = None, counts_note: str = "", counts_hover: Optional[str] = None):
    """`key`: the fold key of the part (`audit_sections.recipe_part`). `counts(groups)`: {start of a headed group: the words of its counts} (`step_counts`), asked only here. `counts_note`: one line under the counts when there are some ("" for none). `counts_hover`: the words in full, where the counts hold cut ones."""
    groups = recipe_groups(raw, place)
    if not groups:
        return ui.div(NO_STEPS, class_="text-muted spv-text-sm")
    if not any(group.heading for group, _ in groups):
        return _list([row for _, rows in groups for row in rows], 1, False)
    out, loose = [], []
    counted = counts([g for g, _ in groups]) if counts is not None else {}

    def flush() -> None:
        if loose:
            out.append(_list([row for _, row in loose], loose[0][0] + 1, False))
            loose.clear()

    for group, rows in groups:
        if not group.heading:
            loose.extend((group.start, row) for row in rows)
            continue
        flush()
        count = len(rows)
        out.append(ui.div(
            ui.div(group.heading, class_="spv-step-heading"),
            ui.div(counted[group.start], class_="spv-step-count", title=counts_hover) if group.start in counted else None,
            ui.div(group.sentence, class_="spv-step-sentence") if group.sentence else None,
            section(folds, f"{key}:g{group.start}", f"{count} step{'s' if count != 1 else ''}", _list(rows, group.start + 1, True), level=2),
            class_="spv-step-group"))
    flush()
    if counted and counts_note:
        out.insert(0, ui.div(counts_note, class_="spv-step-count-note text-muted spv-text-sm"))
    return ui.div(*out, class_="spv-step-groups")
