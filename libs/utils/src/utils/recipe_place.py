"""The file and the line of a place of a recipe (D-0342): the one function that turns a problem's place into "File <name>, line <n>".

A place is the path of keys the recipe check gives (`data_schemas.Genes.tier1.steps[2].column`, counted from 1). The line is that of the element in the file the
user can correct, also inside an `!include` ("included from <main file>, line <m>"). A line is given only when what that file holds NOW equals what was
checked: for a place in a list, the list from its start to the item (the step, with its position and everything before it); else the element that holds the last key. A file
changed since, a copy that does not match its template, or a place that cannot be found give no line, never a wrong one. A place that ends
with a key that is missing gives the line of the element that should hold it. File names are relative to the folder of the recipe: no path of the computer.

Nothing is read until a place is asked for (a recipe with no problem costs nothing). The YAML is read by the loader of the recipes (`utils.recipe_loader`) and by the
position reader of the recipe editor (`utils.recipe_edit`); there is no second reader.

# @deps
# provides: class:RecipeLines, function:step_number_of, function:step_path, function:add_place, function:with_place
# consumes: libs/utils/src/utils/recipe_loader.py (load_recipe), libs/utils/src/utils/recipe_edit.py (the parsed node tree), libs/utils/src/utils/recipe_tiers.py (named_place_index, schema_bodies)
# consumed_by: app/shared/gate.py, app/shared/build.py, app/modules/orchestrator.py, app/blueprint/check_service.py, app/blueprint/preview_service.py
# doc: .claude/knowledge/decision_ledger.md (D-0338, D-0342)
# @end_deps
"""
from __future__ import annotations

import os
import re
from pathlib import Path
from typing import Any, List, Optional, Tuple, Union

import yaml

from utils.recipe_edit import _doc, _include_target, _read_file
from utils.recipe_loader import load_recipe
from utils.recipe_tiers import named_place_index, schema_bodies

Part = Union[str, int]
_INDEX = re.compile(r"\[(\d+)\]")
_STEP_AT = re.compile(r"\bstep (\d+)")      # in the location a step runner writes
_WRAPPERS = ("input_fields", "source")      # an included file may repeat the key it is included under (ConfigManager un-nests it)
_MISSING = object()


def _text_key(key: Any) -> str:
    return "on" if key is True else str(key)


def _plain(value: Any) -> Any:
    """`value` with an unquoted YAML `on:` (read as True) named 'on', as the loaders normalise it."""
    if isinstance(value, dict):
        return {_text_key(k) if k is True else k: _plain(v) for k, v in value.items()}
    if isinstance(value, list):
        return [_plain(v) for v in value]
    return value


def _child(value: Any, part: Part) -> Any:
    if isinstance(part, int):
        return value[part] if isinstance(value, list) and 0 <= part < len(value) else _MISSING
    if isinstance(value, dict):
        for key, child in value.items():
            if _text_key(key) == part:
                return child
    return _MISSING


def _keys_of(raw: Any, path: str) -> Optional[List[Part]]:
    """The keys and indexes of `path` in `raw` (a key may hold a dot: the longest key that fits is taken); None when the place cannot be found. A last key that is
    missing is dropped: the place is then the element that should hold it."""
    keys: List[Part] = []
    value, rest = raw, path
    while rest:
        found = _INDEX.match(rest)
        if found:
            part: Part = int(found.group(1)) - 1
            if _child(value, part) is _MISSING:
                return None
            rest = rest[found.end():]
        else:
            rest = rest[1:] if rest.startswith(".") and keys else rest
            if not isinstance(value, dict):
                return None
            fits = [_text_key(k) for k in value if rest == _text_key(k) or rest.startswith((_text_key(k) + ".", _text_key(k) + "["))]
            if not fits:
                return keys if keys and not re.search(r"[.\[]", rest) else None
            part = max(fits, key=len)
            rest = rest[len(part):]
        value = _child(value, part)
        keys.append(part)
    return keys or None


def _element(raw: Any, keys: List[Part]) -> Any:
    for part in keys:
        raw = _child(raw, part)
        if raw is _MISSING:
            return _MISSING
    return raw


def _compared(raw: Any, keys: List[Part]) -> Any:
    """What must be the same in the checked recipe and in the file for the line of `keys` to be said: in a list, the items up to and including the one the place is in (so the
    place keeps its position and nothing before it differs); without a list, the element that holds the last key."""
    for depth, part in enumerate(keys):
        if isinstance(part, int):
            held = _element(raw, keys[:depth])
            return held[:part + 1] if isinstance(held, list) and part < len(held) else _MISSING
    return _element(raw, keys[:-1]) if len(keys) > 1 else _element(raw, keys)


class RecipeLines:
    """The lines of one recipe file (the one the user can correct), read when the first place is asked for."""

    def __init__(self, recipe_file: Union[str, Path]) -> None:
        self.recipe_file = Path(recipe_file)
        self._raw: Any = _MISSING

    def words(self, checked: Any, path: str) -> Optional[str]:
        """"File <name>, line <n>" (and "(included from <main file>, line <m>)") for `path` of the recipe `checked`, or None."""
        try:
            keys = _keys_of(checked, path)
            if keys is None:
                return None
            expected = _compared(checked, keys)
            if self._raw is _MISSING:
                self._raw = load_recipe(self.recipe_file)[0]
            now = _compared(self._raw, keys)
            if now is _MISSING or _plain(now) != _plain(expected):
                return None
            return self._locate(keys)
        except (Exception, SystemExit):      # noqa: BLE001 - the line is an addition to a message that is being told: it never replaces it
            return None

    def suffix(self, checked: Any, path: Optional[str]) -> Optional[str]:
        """"File <name>, line <n> (<path>)" for a place, or None."""
        words = self.words(checked, path) if path else None
        return f"{words} ({path})" if words else None

    def _locate(self, keys: List[Part]) -> Optional[str]:
        file, doc = self.recipe_file, self._open(self.recipe_file)
        node, line, included_at = doc.root, None, None
        for depth, part in enumerate(keys):
            if isinstance(node, yaml.ScalarNode) and node.tag == "!include":
                included_at = included_at or node.start_mark.line + 1
                file = _include_target(self.recipe_file, node.value)
                doc = self._open(file)
                node = doc.root
                wrapper = keys[depth - 1] if depth else None
                if wrapper in _WRAPPERS and isinstance(node, yaml.MappingNode) and len(node.value) == 1 and doc.key_value(node.value[0][0]) == wrapper != part:
                    node = node.value[0][1]
            if isinstance(part, int):
                node = node.value[part]
                line = node.start_mark.line + 1
            else:
                hits = [(k, v) for k, v in node.value if _text_key(doc.key_value(k)) == part]
                if len(hits) != 1:
                    return None
                line, node = hits[0][0].start_mark.line + 1, hits[0][1]
        if isinstance(node, yaml.ScalarNode) and node.tag == "!include":
            included_at = included_at or node.start_mark.line + 1
            file = _include_target(self.recipe_file, node.value)
            line = self._open(file).root.start_mark.line + 1
        name = os.path.relpath(file, self.recipe_file.parent)
        words = f"File {name}, line {line}"
        return words if included_at is None else f"{words} (included from {self.recipe_file.name}, line {included_at})"

    def _open(self, file: Path):
        text = _read_file(file, {})
        if text is None:
            raise OSError(f"cannot read {file.name}")
        return _doc(text)


def step_path(raw: Any, name: str, tier: int, step: Optional[int]) -> Optional[str]:
    """The path of step `step` (from 1; None: the steps) of a tier: tier 1 of the table or joined table `name`, or the named place `name` of tier 2 or 3."""
    if not isinstance(raw, dict):
        return None
    if tier == 1:
        if name in (raw.get("joins") or {}):
            where = f"joins.{name}.tier1"
        elif name in schema_bodies(raw):
            section = next((s for s in ("data_schemas", "additional_datasets_schemas") if name in (raw.get(s) or {})), None)
            where = f"{section}.{name}.tier1" if section else f"{name}.tier1"
        else:
            return None
    else:
        held = named_place_index(raw).get(name)
        if held is None:
            return None
        kind, table, _ = held
        section = next((s for s in ("data_schemas", "additional_datasets_schemas", "joins") if table in (raw.get(s) or {})), None)
        where = f"{section}.{table}.{kind}.{name}" if section else f"{table}.{kind}.{name}"
    return f"{where}.steps" if step is None else f"{where}.steps[{step}]"


def step_number_of(error: BaseException) -> Optional[int]:
    """The number of the failed step: `error.failed_at` (`utils.errors.FailedAt`), or the one the step runner wrote in the error's `pipeline_error`; None when neither says."""
    at = getattr(error, "failed_at", None)
    if at is not None:
        return at.step
    found = _STEP_AT.search(str(getattr(getattr(error, "pipeline_error", None), "location", "") or ""))
    return int(found.group(1)) if found else None


def with_place(text: str, place: str) -> str:
    """The plain words first, then `place` (`RecipeLines.suffix`): the file and line, then the path of keys in brackets (PROVISIONAL form, D-0342)."""
    text = text.rstrip()
    if not text.endswith((".", "!", "?")):
        text += "."
    return f"{text} {place}"


def add_place(error: BaseException, lines: "RecipeLines", raw: Any, name: Optional[str] = None, tier: int = 1) -> BaseException:
    """`error` with the file and line of its failed step added to its sentence; unchanged when no step or no line is found. The step is `error.failed_at`
    (`utils.errors.FailedAt`), or the number the step runner wrote in the error's `pipeline_error` for the table `name` of `tier`. An error that names several steps
    (`error.failed_ats`: several joins refused at once) says the place of each, told apart by the path in brackets."""
    held = getattr(error, "failed_ats", None) or ([error.failed_at] if getattr(error, "failed_at", None) is not None else [])
    wanted = [(at.name, at.tier, at.step) for at in held] or [(name, tier, step_number_of(error))]
    found = [lines.suffix(raw, step_path(raw, n, t, s)) for n, t, s in wanted if n is not None and s]
    places = "; ".join(place for place in found if place)
    if places:
        error.message = with_place(str(error), places)
        error.args = (error.message,)
    return error
