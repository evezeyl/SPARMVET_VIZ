"""Which lines of the recipe's text hold the value of the box a person is working in (D-1154, design 8.3). No Shiny but for the script tag and the tag attribute.

A box carries, on the page, the part of the recipe it writes (`tagged`: the chosen part and the path of the value). When the box gets the focus, the browser
sends that (`script`); the screen then shows, in the tab "Recipe text", the file that holds the value with its lines marked. Following the focus needs no
button at every box and works with the mouse and the keyboard alike. The tab itself is never brought to the front: opening it is the person's act.

# @deps
# provides: constant:NEW_ENTRY, function:tagged, function:read, function:script, function:find, class:Found, function:sentence, function:list_item_mark
# consumes: libs/utils/src/utils/recipe_edit.py (value_lines), app/blueprint/open_forms.py (content_mark, value_at), app/blueprint/words.py
# consumed_by: app/blueprint/screen.py, app/blueprint/form_panels.py, app/tests/test_blueprint_field_mark.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 8.3)
# @end_deps
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Sequence, Tuple

from shiny import ui

from app.blueprint import words
from app.blueprint.open_forms import content_mark, value_at
from utils.recipe_edit import value_lines

NEW_ENTRY = "(new entry)"      # the last part of the path of a box that adds something: it is written nowhere yet


def tagged(element: Any, at: str, path: Sequence[Any]) -> Any:
    """`element` (the tag of a box) with the part of the recipe it writes: `at` the chosen part, `path` the value's path."""
    element.attrs["data-field"] = json.dumps({"at": at, "path": list(path)})
    return element


def read(sent: Any) -> Optional[Tuple[str, Tuple[Any, ...]]]:
    """(chosen part, path) of what the browser sent, None when it is not what `tagged` wrote."""
    try:
        held = json.loads(sent)
        at, path = held["at"], held["path"]
    except (TypeError, ValueError, KeyError):
        return None
    if not isinstance(at, str) or not isinstance(path, list) or not all(isinstance(p, (str, int)) for p in path):
        return None
    return at, tuple(path)


def script(input_id: str) -> Any:
    """Sends the `data-field` of the box that gets the focus."""
    return ui.tags.script(
        "document.addEventListener('focusin', function (event) {"
        " var box = event.target.closest ? event.target.closest('[data-field]') : null;"
        f" if (box && window.Shiny && Shiny.setInputValue) Shiny.setInputValue({json.dumps(input_id)}, box.getAttribute('data-field'), {{priority: 'event'}});"
        "}, true);")


def list_item_mark(raw: Any, path: Sequence[Any]) -> Optional[str]:
    """What the list item (a step, a layer) that `path` goes through holds now; None when the path goes through no list. A step or a layer is known by its number
    only, so a mark is kept only while the item at that number is the same: it never stands on another one."""
    numbers = [i for i, part in enumerate(path) if isinstance(part, int)]
    return content_mark(value_at(raw, path[:numbers[-1] + 1])) if numbers else None


@dataclass(frozen=True)
class Found:
    """The file of the draft (its path from the recipe's folder) and the lines; `written` False: the lines are those of the part the value belongs to."""
    name: str
    first: int
    last: int
    written: bool
    what: str


def _what(path: Sequence[Any], found: int) -> str:
    for i in range(len(path) - 1):
        if path[i] == "steps" and isinstance(path[i + 1], int):
            if found <= i + 1:
                return words.MARK_NEW_STEP
            if i + 2 == len(path):
                return words.MARK_STEP.format(number=path[i + 1] + 1).capitalize()
    if path and path[-1] == NEW_ENTRY:
        return words.MARK_NEW_ENTRY
    names = [p for p in path if isinstance(p, str)]
    return names[-1] if names else words.MARK_RECIPE


def find(recipe_file: Path, recipe_folder: Path, path: Sequence[Any]) -> Found:
    """Where the value at `path` of the draft is written now. Raises `utils.recipe_edit.EditRefused` when the files do not read."""
    lines = value_lines(recipe_file, tuple(path))
    return Found(lines.file.relative_to(Path(recipe_folder).absolute()).as_posix(), lines.first, lines.last, lines.found == len(path), _what(path, lines.found))


def sentence(found: Found) -> str:
    """The mark in words."""
    shape = words.MARK_ONE if found.first == found.last else words.MARK_MANY
    lines = shape.format(first=found.first, last=found.last, name=found.name)
    return (words.MARK_WRITTEN if found.written else words.MARK_NOT_WRITTEN).format(what=found.what, lines=lines)
