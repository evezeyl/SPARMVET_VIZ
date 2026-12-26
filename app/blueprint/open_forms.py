"""Which element an open form of BLUEPRINT belongs to, when the element has no name: a step of a tier, a layer of a plot. No Shiny.

Such an element is known by its number, and any writer (Undo, Up, Down, Delete, the Claude helper, the recipe text, another window, a shared file) can put another
element at that number. So an open form remembers the element itself as it was when the form was opened, and writes only where that element still is.

# @deps
# provides: class:Held, function:mark
# consumes: —
# consumed_by: app/blueprint/screen.py, app/blueprint/form_panels.py, app/tests/test_blueprint_open_forms.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.2)
# @end_deps
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from typing import Any, Optional, Sequence

CHANGED_MEANWHILE = "What you clicked was changed or moved meanwhile. Nothing was changed; it is shown again as it is now."


def mark(element: Any) -> str:
    """A short text that is the same for the same element, whatever the order of its keys."""
    return hashlib.sha1(json.dumps(element, sort_keys=True, default=repr).encode("utf-8")).hexdigest()


@dataclass(frozen=True)
class Held:
    """The element number `index` of a list of the chosen part `key`, as it was: its `mark`, and how many elements of the list were like it."""

    key: str
    index: int
    mark: str
    alike: int

    @classmethod
    def of(cls, key: str, items: Sequence[Any], index: int) -> Optional["Held"]:
        """None when there is no element `index`."""
        if not 0 <= index < len(items):
            return None
        own = mark(items[index])
        return cls(key, index, own, sum(mark(item) == own for item in items))

    def found(self, items: Sequence[Any]) -> Optional[int]:
        """The number the element has now: the same one, or the one it moved to. None when it was changed or taken away, or when it cannot be told from another."""
        places = [i for i, item in enumerate(items) if mark(item) == self.mark]
        if len(places) != self.alike:
            return None
        if self.index in places:
            return self.index
        return places[0] if len(places) == 1 else None


__all__ = ["CHANGED_MEANWHILE", "Held", "mark"]
