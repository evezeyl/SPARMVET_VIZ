"""What the user typed or chose in a box of BLUEPRINT's right panel and has not saved yet, kept while the panel is drawn again. Shiny only.

The panel is drawn again after many clicks that change nothing in a box ("See why", a button that opens a sub-form, a change elsewhere in the draft). A box that
is drawn again shows what is in it as long as its saved value is the same; when the saved value changed (Save, Undo, another writer) it shows the saved one.
A screen forgets boxes when they stop being the same box: another place is chosen, another step is edited, what they were for is done.

# @deps
# provides: class:TypedValues, function:resend_after_redraw
# consumes: —
# consumed_by: app/blueprint/screen.py, app/blueprint/form_panels.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.2)
# @end_deps
"""
from __future__ import annotations

import dataclasses
import json
from typing import Any, Dict, Optional, Tuple

from shiny import reactive, ui
from shiny.types import SilentException

from app.blueprint.form_text import Control


def resend_after_redraw(panel_class: str) -> Any:
    """The script a screen with `TypedValues` holds. The browser does not send again a value it sent before for an input of the same id, so a box drawn anew would
    stay unknown to the server: when a box inside `panel_class` goes away, the browser forgets what it last sent for it. An effect on such a box can therefore be
    told the same value again and must not take it for a change."""
    return ui.tags.script(
        "$(document).on('shiny:unbound', function (event) {"
        f" if (event.bindingType === 'input' && event.target.id && $(event.target).closest({json.dumps('.' + panel_class)}).length)"
        " Shiny.forgetLastInputValue(event.target.id); });")


class TypedValues:
    """One per screen. `shown` is called while a box is drawn; `forget` by the events that end what a box was for."""

    def __init__(self, input: Any) -> None:
        self._input = input
        self._drawn: Dict[str, Tuple[Any, str]] = {}          # box id -> (the saved value it was last drawn with, its group)

    def shown(self, box_id: str, saved: Any, group: str) -> Any:
        """The value to draw in the box `box_id` whose saved value is `saved`."""
        held = self._drawn.get(box_id)
        if held is None or held[0] != saved:
            self._drawn[box_id] = (saved, group)
            self._input[box_id].freeze()          # what the server still holds of an older box of this id is not what this one shows
            return saved
        with reactive.isolate():                  # a keystroke never draws the panel again (R4)
            try:
                return self._input[box_id]()
            except SilentException:               # the browser sent nothing since the box was drawn: it shows the saved value
                return saved

    def control(self, box_id: str, control: Control, group: str) -> Control:
        """`control` with what the box holds; a typed value that is not in the list is added to it."""
        value = self.shown(box_id, control.shown, group)
        if value == control.shown:
            return control
        choices = control.choices
        if choices is not None:
            picked = value if isinstance(value, (list, tuple)) else (value,)
            choices = dict(choices) | {one: one for one in picked if one not in choices and not any(one in held for held in choices.values() if isinstance(held, dict))}
        return dataclasses.replace(control, shown=value, choices=choices)

    def forget(self, *groups: str, keep: Optional[str] = None) -> None:
        """Forget the boxes of `groups` (every box when no group is named), but not the box `keep`."""
        for box_id in [b for b, (_saved, group) in self._drawn.items() if (not groups or group in groups) and b != keep]:
            del self._drawn[box_id]


__all__ = ["TypedValues"]
