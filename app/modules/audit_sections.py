"""The foldable boxes of the right panel of HOME in Audit mode (items 495, 578, 581 to 584, 637; look v1).

One box for each tier with the parts "Recipe steps" and "Audit steps", "Step being added" only while a step is tried, "Samples" last. Every box is a native `details` element, so the keyboard
and a screen reader get its state without any code of the app.

WHO DECIDES WHETHER A BOX IS OPEN. `AuditFolds`, one for each browser page (made in `app/src/server.py`), never saved in the session (D: until the page is closed). A box is folded until
  - the user opens it (the page sends a real click or key press on a title, `app/src/www/audit_folds.js`; a redraw sends nothing), or
  - an EVENT changes what it holds: a step added, removed, set aside or applied again, a Restore, a Try (`follow`, `restored`, `set`). Never a redraw and never a change of the table shown.
Another recipe or other main data (another session) starts again with every box folded; a change of mode or a visit to another user space keeps them.
The open state is a property of the draw, read isolated: a click on a title draws nothing again (contract section 14, R4).

A warning stands in the title of every box that holds it, and the style sheet shows it only while that box is folded: so it is on the highest folded title and is never hidden by a fold.

Every sentence here is PROVISIONAL.

# @deps
# provides: class:AuditFolds, function:section, function:warning, function:step_marks, constant:STEP, constant:SAMPLES, constant:ORPHANS
# consumes: shiny (ui), app/modules/metadata_update.py (card_lines, SET_ASIDE)
# consumed_by: app/src/server.py, app/handlers/audit_stack.py, app/handlers/home_theater.py, app/handlers/trial_handlers.py, app/src/www/audit_folds.js (sends `audit_fold`: {key, open}, the key is data-fold), app/tests/test_audit_sections.py
# doc: .claude/design/spaces/HOME.md section 13, .claude/design/home_guardrails.md
# @end_deps
"""
from __future__ import annotations

from typing import Any, Dict, Iterable, Optional, Sequence, Tuple

from shiny import ui

from app.modules.metadata_update import SET_ASIDE, card_lines

STEP = "step"                  # "Step being added"
SAMPLES = "samples"
ORPHANS = "orphans"            # "Steps that cannot be placed"
ROW_STEPS = ("filter_row", "exclusion_row")


def recipe_part(tier: str) -> str:
    return f"{tier}:recipe"


def audit_part(tier: str) -> str:
    return f"{tier}:audit"


def step_marks(nodes: Iterable[Dict[str, Any]]) -> Dict[Tuple[str, str], Tuple[bool, tuple, bool]]:
    """What tells a change of the audit steps: for each (step, place), whether it is set aside, the lines a metadata update wrote on it, and whether it removes rows."""
    return {(str(n.get("id")), str(n.get("place"))): (bool(n.get(SET_ASIDE)), tuple(card_lines(n)), n.get("node_type") in ROW_STEPS) for n in nodes or ()}


class AuditFolds:
    """The folds of one browser page (module docstring). Plain memory: nothing reads it reactively."""

    def __init__(self) -> None:
        self._open: set = set()
        self._fresh: set = set()                  # (step, place) changed by an event and not drawn yet: its card opens the boxes it is drawn in
        self._samples: Optional[str] = None       # "note" (open if there is a note) or "changed" (only if the note is not the one last drawn)
        self._note = ""
        self._last: Optional[Tuple[Tuple[str, str, str], dict]] = None
        self._restoring = False

    def is_open(self, key: str) -> bool:
        return key in self._open

    def set(self, key: str, is_open: bool) -> None:
        (self._open.add if is_open else self._open.discard)(key)

    def restored(self) -> None:
        """A Restore is about to put the steps of a session in the view: every one of them counts as changed."""
        self._restoring = True

    def follow(self, scope: Tuple[str, str, str], nodes: Iterable[Dict[str, Any]]) -> None:
        """The audit steps of the view as they are now. `scope`: (session id, recipe id, hash of the main data; "" when not known). Another view starts again with every box folded, and what it
        holds is no change. The same view: the same session; or, without a session, the same recipe and data. A view that gets its session record keeps its folds when recipe and data are the
        same, and what it holds then is no change: it is the OPENING of the session (a step the user added before the record was already seen)."""
        now = step_marks(nodes)
        restoring, self._restoring = self._restoring, False
        previous_scope, previous = self._last if self._last is not None else (None, None)
        self._last = (scope, now)
        other, opening = False, False
        if previous_scope is not None:
            (old_session, *old_view), (session, *view) = previous_scope, scope
            opening = not old_session and bool(session)
            if old_session or opening:
                other = session != old_session and not (opening and view == old_view and bool(view[1]))
            else:
                other = view != old_view
        if other:
            self._open.clear()
            self._fresh.clear()
            self._samples, self._note = None, ""
        if restoring:
            previous = {}
        elif other or opening or previous is None:
            return
        changed = {key for key, mark in now.items() if key not in previous or previous[key][:2] != mark[:2]}
        removed_rows = any(mark[2] for key, mark in previous.items() if key not in now)
        self._fresh = (self._fresh | changed) & set(now)
        if changed:
            self._samples = "note"
        elif removed_rows:
            self._samples = "changed"

    def draw_card(self, node: Dict[str, Any], *keys: str) -> None:
        """A card is drawn in the boxes `keys`: a changed step opens them, once."""
        mark = (str(node.get("id")), str(node.get("place")))
        if mark in self._fresh:
            self._fresh.discard(mark)
            self._open.update(keys)

    def draw_samples(self, note: str) -> None:
        """The samples box is drawn with the words `note` of the note on removed samples ("" for none)."""
        if note and (self._samples == "note" or (self._samples == "changed" and note != self._note)):
            self._open.add(SAMPLES)
        self._samples, self._note = None, note


def removal_rows(said: Sequence, hover: Optional[str] = None) -> list:
    """The sentences of what steps take away from the figures (`removal_facts.Line`), each with the ids it speaks of behind a fold; [] when there is nothing to say. `hover`: the words in full, where the sentences hold cut ones."""
    if not said:
        return []
    rows = [ui.div(line.text, ui.tags.details(ui.tags.summary(line.ids_title), ", ".join(line.ids), class_="spv-trial-removal-ids") if line.ids else None, class_="spv-trial-removal-line")
            for line in said]
    return [ui.div(*rows, class_="spv-trial-removal", role="note", title=hover)]


def warning(text: str, kind: str = "amber"):
    """One warning of a title: words and "!", so that it does not rest on the colour. `kind`: amber (look), teal (not finished), red (not applied)."""
    return ui.tags.span(f"! {text}", class_=f"spv-sec-warn spv-sec-warn-{kind}")


def section(folds: AuditFolds, key: str, title: str, *body, level: int = 1, count: Optional[int] = None, sub: str = "", warnings: Sequence = (), tooltip: Optional[str] = None):
    """One box (`level` 1) or one part inside a box (`level` 2). `count` stands at the right of the title, `sub` under it, `warnings` (from `warning`) under it while the box is folded."""
    # the spaces are text of their own: without them a screen reader or a copy reads the title and the number as one word ("Tier 120 recipe steps")
    head = [ui.tags.span(ui.tags.span(title, class_="spv-sec-title"), *((" ", ui.tags.span(sub, class_="spv-sec-sub")) if sub else ()), class_="spv-sec-words"),
            *((" ", ui.tags.span(str(count), class_="spv-sec-count")) if count is not None else ())]
    return ui.tags.details(ui.tags.summary(ui.tags.span(*head, class_="spv-sec-line"), *warnings, class_="spv-sec-head", title=tooltip),
                           ui.div(*body, class_="spv-sec-body"),
                           class_="spv-sec" if level == 1 else "spv-sec-part", open="" if folds.is_open(key) else None, **{"data-fold": key})
