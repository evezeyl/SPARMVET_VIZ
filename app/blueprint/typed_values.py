"""What the user typed or chose in a box of BLUEPRINT's right panel and has not saved yet, kept while the panel is drawn again. Shiny only.

The panel is drawn again after many clicks that change nothing in a box ("See why", a button that opens a sub-form, a change elsewhere in the draft). A box that
is drawn again shows what is in it as long as its saved value is the same; when the saved value changed (Save, Undo, another writer) it shows the saved one.
A screen forgets boxes when they stop being the same box: another place is chosen, another step is edited, what they were for is done.
What was typed and is not saved never goes without a word (`drop`, and `shown` when another writer changed the saved value).

# @deps
# provides: class:TypedValues, class:RefusedCells, class:TextDrafts, function:resend_after_redraw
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

NOT_SAVED = "What you had typed and not saved was not saved."


def _same(value: Any) -> Any:
    """What a box holds and what it was drawn with, in one form (a list the browser sends is a tuple; nothing chosen is "", None or an empty list)."""
    if isinstance(value, (list, tuple)):
        return tuple(str(one) for one in value) or ""
    return "" if value is None else str(value).replace("\r\n", "\n")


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
            if held is not None and self._typed(box_id, held[0], saved):
                self.say_not_saved()          # another writer changed the value under the box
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

    def _typed(self, box_id: str, *saved: Any) -> bool:
        """True when the box holds something that is none of the `saved` values."""
        with reactive.isolate():
            try:
                value = self._input[box_id]()
            except SilentException:
                return False
        return _same(value) not in [_same(one) for one in saved]

    def forget(self, *groups: str) -> None:
        """Forget the boxes of `groups` (every box when no group is named): what was typed in them was saved or given up by the person."""
        for box_id in [b for b, (_saved, group) in self._drawn.items() if not groups or group in groups]:
            del self._drawn[box_id]

    def drop(self, *groups: str) -> None:
        """`forget` for a form that goes away by another click or another writer: says so when something typed in it was not saved."""
        if any(self._typed(box_id, saved) for box_id, (saved, group) in self._drawn.items() if not groups or group in groups):
            self.say_not_saved()
        self.forget(*groups)

    @staticmethod
    def say_not_saved() -> None:
        ui.notification_show(NOT_SAVED, id="spv-bp-not-saved", type="warning", duration=12)


class RefusedCells:
    """What the user typed in a plain box of the list of fields (scale, format) when the change was refused, so that the box drawn again still holds it. Plain
    memory, no Shiny. An entry goes when the saved value of its box is another one, or when the place is left (`clear`)."""

    def __init__(self) -> None:
        self._held: Dict[Tuple[str, ...], Tuple[str, str]] = {}      # box -> (saved value at the refusal, what was typed)

    def keep(self, box: Tuple[str, ...], saved: str, typed: str) -> None:
        self._held[box] = (saved, typed)

    def forget(self, box: Tuple[str, ...]) -> None:
        self._held.pop(box, None)

    def clear(self) -> None:
        self._held.clear()

    def shown(self, box: Tuple[str, ...], saved: str) -> str:
        held = self._held.get(box)
        if held is None or held[0] != saved:
            self.forget(box)
            return saved
        return held[1]


class TextDrafts:
    """What is typed in the box of the tab "Recipe text" and not applied, per file, until it is applied or the person takes it back (`forget`). Plain memory, no
    Shiny. A file is compared as it was when the typing began (`base`), so a file changed since is seen at "Apply this text"."""

    def __init__(self) -> None:
        self._held: Dict[Any, Tuple[str, str]] = {}          # file -> (the file's text the box was drawn with, what is typed)

    def typed(self, key: Any, base: str, value: str) -> None:
        sent, old = value.replace("\r\n", "\n"), base.replace("\r\n", "\n")
        if sent == old or (old.startswith("\n") and sent == old[1:]):      # a text area drops a first new line
            self.forget(key)
        else:
            self._held[key] = (base, value)

    def shown(self, key: Any, file_text: str) -> Tuple[str, str]:
        """(what to draw in the box, the file's text to compare with at the write)."""
        held = self._held.get(key)
        return (file_text, file_text) if held is None else (held[1], held[0])

    def holds(self, key: Any) -> bool:
        return key in self._held

    def forget(self, key: Any) -> None:
        self._held.pop(key, None)


__all__ = ["RefusedCells", "TextDrafts", "TypedValues"]
