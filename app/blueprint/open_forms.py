"""What an open form of BLUEPRINT was drawn from, so that it never writes over what another writer changed since. No Shiny.

An element with no name (a step of a tier, a layer of a plot; `Held`) is known by its number, and any writer (Undo, Up, Down, Delete, the Claude helper, the recipe text, another window, a shared file) can put another
element at that number. So an open form remembers the element itself as it was when the form was opened, and writes only where that element still is.

# @deps
# provides: class:Held, class:Drawn, function:mark, function:mark_at, function:unmoved, function:content_mark, function:is_there
# consumes: —
# consumed_by: app/blueprint/screen.py, app/blueprint/form_panels.py, app/blueprint/form_model.py, app/blueprint/used_panel.py, app/blueprint/drawn_for.py, app/blueprint/screen_model.py, app/blueprint/field_mark.py, app/tests/test_blueprint_open_forms.py, app/tests/test_blueprint_two_windows_browser.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.2)
# @end_deps
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Optional, Sequence, Tuple

CHANGED_MEANWHILE = "What you clicked was changed or moved meanwhile. Nothing was changed; it is shown again as it is now."


def mark(element: Any) -> str:
    """A short text that is the same for the same element, whatever the order of its keys."""
    return hashlib.sha1(json.dumps(element, sort_keys=True, default=repr).encode("utf-8")).hexdigest()


def mark_at(items: Sequence[Any], index: int) -> Optional[str]:
    """The `mark` of element number `index`; None when the list has none."""
    return mark(items[index]) if 0 <= index < len(items) else None


def unmoved(items: Sequence[Any], index: int, own: str, to: Optional[int] = None, beside: Optional[str] = None) -> bool:
    """True when element number `index` is still the one a button was drawn for (`own`, its `mark`). For Up and Down `to` is the number it changes places with, and the
    element there must also be the one shown (`beside`, its `mark_at`)."""
    return mark_at(items, index) == own and (to is None or mark_at(items, to) == beside)


@dataclass(frozen=True)
class Held:
    """The element number `index` of a list of the chosen part `key`, as it was: its `mark`, how many elements of the list were like it, and which of them it was (`rank`,
    counted from the top)."""

    key: str
    index: int
    mark: str
    alike: int
    rank: int

    @classmethod
    def of(cls, key: str, items: Sequence[Any], index: int) -> Optional["Held"]:
        """None when there is no element `index`."""
        if not 0 <= index < len(items):
            return None
        own = mark(items[index])
        places = [i for i, item in enumerate(items) if mark(item) == own]
        return cls(key, index, own, len(places), places.index(index))

    def found(self, items: Sequence[Any]) -> Optional[int]:
        """The number the element has now. Of elements that are alike it stays the same one in their order, wherever others are put or taken away. None when it was changed or taken
        away, or when the number of elements like it changed (it cannot be told from them)."""
        places = [i for i, item in enumerate(items) if mark(item) == self.mark]
        return places[self.rank] if len(places) == self.alike else None


def content_mark(value: Any) -> str:
    """As `mark`, for any part of a recipe, also one whose keys cannot be sorted (an unquoted `on`): a change of the order of the keys counts as a change."""
    return hashlib.sha1(repr(value).encode("utf-8")).hexdigest()


def value_at(raw: Any, path: Sequence[Any]) -> list:
    """[True, the value written at `path`], or [False] when nothing is written there (not the same as an empty value)."""
    value = raw
    for part in path:
        try:
            value = value[part]
        except (KeyError, IndexError, TypeError):
            return [False]
    return [True, value]


def is_there(raw: Any, path: Sequence[Any]) -> bool:
    return value_at(raw, path)[0]


@dataclass(frozen=True)
class Drawn:
    """The boxes of a table, a field or a plot as they were drawn: the places of the recipe they write, and the `mark` of what was written there."""

    paths: Tuple[Tuple[Any, ...], ...]
    mark: str

    @classmethod
    def of(cls, raw: Any, paths: Sequence[Sequence[Any]]) -> "Drawn":
        return cls(tuple(tuple(path) for path in paths), mark([value_at(raw, path) for path in paths]))


__all__ = ["CHANGED_MEANWHILE", "Drawn", "Held", "content_mark", "is_there", "mark", "mark_at", "unmoved", "value_at"]
