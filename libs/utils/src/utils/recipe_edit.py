"""Edits of recipe files as TEXT edits: only the edited lines change, every comment and every other byte is kept (D-1139).

Why text: the comments of a recipe are pointers for the recipe maker (D-0174, D-0495) and a recipe is read by people. A
recipe that is loaded and written again loses its comments and its layout (spec 6.2), and a comment-keeping YAML library
rewrites the layout of most shipped files (design of BLUEPRINT round 2, F9). So an edit is placed into the text at the
positions the YAML parser reports, and nothing else of the file changes.

The rule of every edit (D-1139): the edit is computed twice, on the recipe in memory (the intended recipe) and on the text;
the new text is read back; if it does not read, or reads as anything but the intended recipe (same keys in the same order,
same values of the same types), the edit is REFUSED with its reason (`EditRefused`) and nothing is written. A placement
fault can therefore only show as a refusal, never as a silently different recipe.

The new text of an element is made by the one writer of recipe text, `utils.recipe_factory` (`recipe_text` for a block,
`inline_text` for a value on one line; D-1135, D-1155): this module only places it. It is not a second writer.

Layers:
- text edits on the text of one file (`set_value`, `add_key`, `remove_key`, `rename_key`, `insert_item`, `remove_item`, `move_item`):
  pure functions, text in, `TextEdit` out (the new text and the region of the old text it replaced, so that a test can
  prove every byte outside it is unchanged);
- edits of a recipe and its included fragments (`SetValue`, `AddKey`, `RemoveKey`, `RenameKey`, `InsertItem`, `RemoveItem`, `MoveItem`,
  `ReplaceFile`, `AddFile`, `SplitInclude`; `change_for` computes the `Change`, writes nothing): a path in the RESOLVED
  recipe is followed through its `!include` files; a fragment included at more than one place is not changed silently
  (`SharedFragment` names the places; the caller chooses "change all" or `SplitInclude`);
- several edits as ONE change (`Compound`): a new element and the new fragment file that holds it, steps copied one by one; computed edit by
  edit on the texts the edits before leave, one journal line, one undo (branch actions, `utils.recipe_branch`);
- the journal (`Journal`): writes a `Change`, keeps the texts before and after by SHA-256, undo (byte-exact) and redo; a
  new change clears the redo list; undo and redo stop when a file was changed outside the journal.

Placement rules (design 1.3): a span ends at the content end of its node (PyYAML's end mark of a block collection lies at
the next token, past comments); an edit inside a flow collection (`{}`, `[]`, `{steps: []}`) rewrites the outermost flow
collection in block style; a comment line above a removed key or item stays where it is; a comment beside or inside a
replaced or removed value goes with it and is named in `TextEdit.removed_comments`; a comment beside the key of a
replaced value stays beside the key. Line endings follow the file (CRLF stays CRLF); a byte-order mark stays.

The input fields of a table (design 2.5, D-1153): `prefill_input_fields`, `set_field_type` and `delete_field` BUILD an edit (a
`SetValue`, `AddKey` or `RemoveKey`) like any other; `change_for` computes it (shown before it is applied), the journal writes it
as one change with one undo. The proposal is made by `utils.field_suggest`, the one place of the suggestion.

Not handled, refused with a reason: a file with YAML anchors and aliases (`&a`, `*a`; the factory never writes them), a key
written twice in one mapping, more than one YAML document in a file, a value that a recipe cannot hold.

What a path is: a tuple of mapping keys (as YAML reads them: `'on'` is the text "on", an unquoted `on` is True) and list
indexes from 0. The checker prints its paths as text with indexes from 1 (`Problem.path`); turning one into the other is
the caller's (BLUEPRINT's check service).

# @deps
# provides: function:apply_in_memory, class:Compound, function:prefill_input_fields, function:set_field_type, function:set_field_format, function:set_field_scale, function:delete_field, function:set_value, function:add_key, function:remove_key, function:rename_key, function:insert_item, function:remove_item, function:move_item, function:read_text, function:same_recipe, function:include_places, function:value_lines, class:ValueLines, function:change_for, class:TextEdit, class:EditRefused, class:SharedFragment, class:Change, class:FileChange, class:Journal, class:SetValue, class:AddKey, class:RemoveKey, class:RenameKey, class:InsertItem, class:RemoveItem, class:MoveItem, class:ReplaceFile, class:AddFile, class:SplitInclude
# consumes: libs/utils/src/utils/recipe_factory.py (recipe_text, inline_text, Include), libs/utils/src/utils/durable_io.py, libs/utils/src/utils/field_suggest.py, libs/utils/src/utils/polars_types.py
# consumed_by: libs/blueprint_arch/src/blueprint_arch/draft_session.py, libs/utils/src/utils/recipe_branch.py, libs/utils/tests/test_recipe_edit.py, libs/utils/tests/test_recipe_edit_property.py, app/blueprint/field_mark.py, libs/utils/tests/test_recipe_value_lines.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (sections 1.3, 1.4), .claude/design/recipe_format_spec.md (6.2)
# @end_deps
"""
from __future__ import annotations

import copy
import dataclasses
import datetime
import hashlib
import json
import math
import os
import re
from bisect import bisect_right
from collections import OrderedDict
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Dict, Iterable, List, Mapping, Optional, Sequence, Tuple, Union

import yaml

from utils.durable_io import fsync_dir, fsync_file
from utils.field_suggest import suggest_input_fields
from utils.polars_types import text_dtype_names
from utils.timestamps import now_iso
from utils.recipe_factory import Include, inline_text, recipe_text

PathPart = Any
RecipePath = Tuple[PathPart, ...]
_BLANK = " \t\ufeff"
# What ends a line is what YAML (PyYAML, the app's reader) says, not only "\n": a helper that knew only "\n" took a comment after U+2028 for part of the line before it.
_BREAKS = "\r\n\x85\u2028\u2029"
_BREAK = re.compile("\r\n|[\r\n\x85\u2028\u2029]")


class EditRefused(Exception):
    """The edit cannot be placed so that the file reads as the intended recipe; nothing was written. `reason` says why."""

    def __init__(self, reason: str) -> None:
        super().__init__(reason)
        self.reason = reason


class SharedFragment(EditRefused):
    """The file to change is included at more than one place of the recipe; `places` lists them (paths in the recipe).

    The caller chooses: change it at every place (`change_for(..., change_shared=True)`), or first give one place its own
    copy (`SplitInclude`)."""

    def __init__(self, file: Path, places: Sequence[RecipePath], others: Optional[Mapping[Path, Sequence[RecipePath]]] = None) -> None:
        self.file = Path(file)
        self.places = tuple(tuple(p) for p in places)
        self.others = {Path(r): tuple(tuple(p) for p in ps) for r, ps in (others or {}).items() if ps}
        where = [_path_words(p) for p in self.places]
        where += [f"{r.name}: {_path_words(p)}" for r, ps in self.others.items() for p in ps]
        super().__init__(f"the file {self.file.name} is included at {len(where)} places ({'; '.join(where)}): a change there changes all of them")


@dataclass(frozen=True)
class TextEdit:
    """The result of a text edit: the new text, the region [start, end) of the OLD text it replaced (every byte outside it
    is unchanged), how it was placed, and the comments of the old text that the edit removed."""

    text: str
    region: Tuple[int, int]
    mode: str
    removed_comments: Tuple[str, ...] = ()


# -- reading

class _Loader(yaml.SafeLoader):
    """The reader of an edit: the app's safe reading, with `!include` kept as an `Include` (not followed)."""


_Loader.add_constructor("!include", lambda loader, node: Include(loader.construct_scalar(node)))


class _PositionLoader(_Loader):
    """The same reading, recording the position of every dash of a block list while the text is scanned (one pass)."""

    def __init__(self, stream: str) -> None:
        super().__init__(stream)
        self.dash_marks: List[int] = []

    def fetch_block_entry(self) -> None:
        self.dash_marks.append(self.get_mark().index)
        super().fetch_block_entry()


def read_text(text: str) -> Any:
    """What a recipe text reads as, `!include` values kept as `Include` (the value the re-read check compares)."""
    return yaml.load(text, Loader=_Loader)


def same_recipe(a: Any, b: Any) -> bool:
    """True when two read recipes are the same: the same keys in the same order (the order of tabs and plots is part of a
    recipe), the same values of the same types (True is not 1, 1 is not 1.0, "1" is not 1)."""
    if type(a) is not type(b):
        return False
    if isinstance(a, dict):
        ka, kb = list(a), list(b)
        return len(ka) == len(kb) and all(same_recipe(x, y) for x, y in zip(ka, kb)) and all(same_recipe(a[k], b[k]) for k in ka)
    if isinstance(a, list):
        return len(a) == len(b) and all(same_recipe(x, y) for x, y in zip(a, b))
    if isinstance(a, float) and math.isnan(a):
        return math.isnan(b)
    return a == b


def _plain(value: Any) -> None:
    """Refuse a value that a recipe file cannot hold (a tuple, a set, an object): the re-read would differ from it."""
    if isinstance(value, dict):
        for k, v in value.items():
            _plain(k)
            _plain(v)
    elif isinstance(value, list):
        for v in value:
            _plain(v)
    elif not (value is None or isinstance(value, (str, bool, int, float, datetime.date, Include))):
        raise EditRefused(f"the value holds a {type(value).__name__}, which a recipe file cannot hold")


class _Doc:
    """One parsed text: its node tree, its value, the read value of every key node, the positions of the dashes of block
    lists. Cached by text (the nodes are never changed)."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.nl = "\r\n" if "\r\n" in text else "\n"
        loader = None
        try:
            loader = _PositionLoader(text)          # it refuses a character YAML does not allow (vertical tab, form feed) at once
            try:
                self.root = loader.get_single_node()
            except yaml.composer.ComposerError as error:
                raise EditRefused(f"the file holds more than one YAML document ({_one_line(error)})")
            self.value = loader.construct_object(self.root, deep=True) if self.root is not None else None
            self._objects = loader.constructed_objects
            self.dashes = sorted(loader.dash_marks)
        except yaml.YAMLError as error:
            raise EditRefused(f"the file does not read as YAML ({_one_line(error)})")
        finally:
            if loader is not None:
                loader.dispose()
        self._scalar_spans: Optional[List[Tuple[int, int]]] = None
        self.has_alias = self.root is not None and _repeats_a_node(self.root)

    def key_value(self, key_node: yaml.Node) -> Any:
        return self._objects[key_node]

    def col(self, index: int) -> int:
        """The column of a position, the byte-order mark of the first line not counted."""
        start = _line_start(self.text, index)
        return index - start - (1 if start == 0 and self.text[:1] == "\ufeff" else 0)

    def content_end(self, node: yaml.Node) -> int:
        """The index just after the last character of a node's own content (trailing line breaks of a block scalar and the
        comments after a block collection are not part of it)."""
        if isinstance(node, yaml.ScalarNode):
            start, end = node.start_mark.index, node.end_mark.index
            while end > start and self.text[end - 1] in " \t" + _BREAKS:
                end -= 1
            return end
        if node.flow_style:
            return node.end_mark.index
        children = node.value if isinstance(node, yaml.SequenceNode) else [n for pair in node.value for n in pair]
        return self.content_end(children[-1]) if children else node.end_mark.index

    def dash_of(self, item: yaml.Node) -> int:
        """The index of the `-` of an item of a block list (the last dash before the item; an empty item starts just after it)."""
        return self.dashes[bisect_right(self.dashes, item.start_mark.index - 1) - 1]

    def comments_in(self, start: int, end: int) -> List[str]:
        """The `#` comments that lie in [start, end): a `#` at a line start or after a blank, outside every scalar."""
        if self._scalar_spans is None:
            spans: List[Tuple[int, int]] = []

            def walk(node: yaml.Node) -> None:
                if isinstance(node, yaml.ScalarNode):
                    spans.append((node.start_mark.index, node.end_mark.index))
                elif isinstance(node, yaml.SequenceNode):
                    for item in node.value:
                        walk(item)
                elif isinstance(node, yaml.MappingNode):
                    for k, v in node.value:
                        walk(k)
                        walk(v)
            if self.root is not None:
                walk(self.root)
            self._scalar_spans = sorted(spans)
        found = []
        i = self.text.find("#", start)
        while 0 <= i < end:
            inside = any(a <= i < b for a, b in self._scalar_spans)
            if not inside and (i == 0 or self.text[i - 1] in _BLANK + _BREAKS):
                stop = _eol(self.text, i)
                found.append(self.text[i:stop])
                i = self.text.find("#", stop)
            else:
                i = self.text.find("#", i + 1)
        return found


_DOCS: "OrderedDict[str, _Doc]" = OrderedDict()


# Every file of a recipe is parsed once and kept by its text: a change of a draft session (BP-S12) then parses only the file it
# changed (the demo recipe has 67 files; 16 was too few and every change parsed every file again, about 1 s per change).
_DOCS_KEPT = 256


def _doc(text: str) -> _Doc:
    doc = _DOCS.get(text)
    if doc is None:
        doc = _Doc(text)
        _DOCS[text] = doc
        if len(_DOCS) > _DOCS_KEPT:
            _DOCS.popitem(last=False)
    else:
        _DOCS.move_to_end(text)
    return doc


def _repeats_a_node(root: yaml.Node) -> bool:
    seen = set()
    stack = [root]
    while stack:
        node = stack.pop()
        if id(node) in seen:
            return True
        seen.add(id(node))
        if isinstance(node, yaml.SequenceNode):
            stack.extend(node.value)
        elif isinstance(node, yaml.MappingNode):
            for k, v in node.value:
                stack.extend((k, v))
    return False


def _one_line(error: Exception) -> str:
    return " ".join(str(error).split())


def _counted(part: Any) -> Any:
    """A position of a list as a person counts it, from 1; a key stays as it is. For words only, never to reach an item."""
    return part + 1 if isinstance(part, int) and not isinstance(part, bool) else part


def _path_words(path: Sequence[PathPart]) -> str:
    """A path in words, in the form of every other place the app names: `joins.J.tier1.steps[1]` is the first step."""
    words = "".join(f"[{_counted(p)}]" if isinstance(p, int) and not isinstance(p, bool) else f".{p}" for p in path)
    return words.removeprefix(".") or "(the whole file)"


# -- positions

def _line_start(text: str, index: int) -> int:
    if 0 < index < len(text) and text[index] == "\n" and text[index - 1] == "\r":
        index -= 1                                                              # inside a "\r\n": the same line
    while index > 0 and text[index - 1] not in _BREAKS:
        index -= 1
    return index


def _line_end(text: str, index: int) -> int:
    """The index just after the line break that ends the line holding the character at `index - 1`."""
    found = _BREAK.search(text, max(index - 1, 0))
    return len(text) if found is None else found.end()


def _eol(text: str, index: int) -> int:
    """The index of the line break (the `\r` of `\r\n`) of the line holding `index`, or the end of the text."""
    found = _BREAK.search(text, index)
    if found is None:
        return len(text)
    j = found.start()
    return j - 1 if j > index and text[j] == "\n" and text[j - 1] == "\r" else j


def _ends_line(text: str) -> bool:
    return bool(text) and text[-1] in _BREAKS


def _last_break(text: str) -> str:
    """The line break `text` ends with, as written ("" when it ends with none)."""
    return "\r\n" if text.endswith("\r\n") else text[-1] if _ends_line(text) else ""


def _is_blank(s: str) -> bool:
    return all(c in _BLANK for c in s)


def _block(value: Any, indent: int, nl: str) -> str:
    """The factory's block text of `value`, every line indented by `indent`, each line ended by `nl`."""
    body = recipe_text(value)
    lines = body.rstrip("\n").split("\n")
    return "".join((" " * indent + line if line else line) + nl for line in lines)


def _placed(value: Any, column: int, nl: str) -> str:
    """The text of `value` that starts at a position of column `column` (after `key: ` or `- `): a block whose first line
    is not indented and whose other lines are indented to that column; no line break at the end."""
    if isinstance(value, (dict, list)) and value:
        return _block(value, column, nl)[column:].rstrip("\r\n")
    return inline_text(value)


# -- the chain of nodes along a path

@dataclass
class _Step:
    node: yaml.Node
    parent: Optional[yaml.Node]
    key: Optional[yaml.Node]   # the key node when the parent is a mapping
    index: Optional[int]       # the index when the parent is a list


def _chain(doc: _Doc, path: Sequence[PathPart]) -> List[_Step]:
    if doc.root is None:
        if path:
            raise EditRefused(f"no {_path_words(path)}: the file holds no value")
        return [_Step(None, None, None, None)]  # type: ignore[arg-type]
    if doc.has_alias:
        raise EditRefused("the file uses YAML anchors and aliases (& and *): edit it as text")
    steps = [_Step(doc.root, None, None, None)]
    node = doc.root
    for depth, part in enumerate(path):
        if isinstance(node, yaml.MappingNode):
            hits = [(k, v) for k, v in node.value if same_recipe(doc.key_value(k), part)]
            if not hits:
                raise EditRefused(f"there is no key {part!r} at {_path_words(path[:depth])}")
            if len(hits) > 1:
                raise EditRefused(f"the key {part!r} is written {len(hits)} times at {_path_words(path[:depth])}: remove one of them first")
            steps.append(_Step(hits[0][1], node, hits[0][0], None))
            node = hits[0][1]
        elif isinstance(node, yaml.SequenceNode):
            if isinstance(part, bool) or not isinstance(part, int) or not 0 <= part < len(node.value):
                raise EditRefused(f"there is no item {_counted(part)!r} at {_path_words(path[:depth])} ({len(node.value)} items)")
            steps.append(_Step(node.value[part], node, None, part))
            node = node.value[part]
        elif node.tag == "!include":
            raise EditRefused(f"{_path_words(path[:depth])} is an include of {node.value}: the value is edited in that file")
        else:
            raise EditRefused(f"{_path_words(path[:depth])} holds a single value, not a mapping or a list")
    return steps


def _get(value: Any, path: Sequence[PathPart]) -> Any:
    for part in path:
        value = value[part]
    return value


def _outermost_flow(steps: Sequence[_Step], upto: int) -> Optional[int]:
    """The index in `steps[:upto]` of the outermost flow collection, or None."""
    for i, step in enumerate(steps[:upto]):
        if step.node is not None and not isinstance(step.node, yaml.ScalarNode) and step.node.flow_style:
            return i
    return None


# -- the core placement: replace the value of one node

def _block_end(doc: _Doc, node: yaml.Node) -> int:
    """The end of a block collection's text: its content end, and the comment beside its last line (it belongs to it)."""
    end = doc.content_end(node)
    stop = _eol(doc.text, end)
    return stop if doc.text[end:stop].strip(" \t").startswith("#") else end


def _replace(doc: _Doc, step: _Step, value: Any) -> Tuple[int, int, str]:
    """(start, end, new text) that replaces the text of `step.node` by `value`, placed for its parent (a block mapping,
    a block list, or the whole file)."""
    text, nl, node = doc.text, doc.nl, step.node
    inline = not (isinstance(value, (dict, list)) and value)
    block_node = isinstance(node, (yaml.MappingNode, yaml.SequenceNode)) and not node.flow_style
    if step.parent is None:                                     # the whole file
        if node is None:
            at = len(text)
            lead = nl if text and not _ends_line(text) else ""
            return at, at, lead + (inline_text(value) + nl if inline else _block(value, 0, nl))
        start, end = node.start_mark.index, doc.content_end(node)
        return start, end, inline_text(value) if inline else _block(value, doc.col(start), nl).lstrip(" ").rstrip("\r\n")
    if isinstance(step.parent, yaml.MappingNode):
        key = step.key
        colon = text.find(":", key.end_mark.index)
        key_col = doc.col(key.start_mark.index)
        empty = isinstance(node, yaml.ScalarNode) and node.start_mark.index == node.end_mark.index
        if inline:
            if not block_node and not empty:
                return node.start_mark.index, doc.content_end(node), inline_text(value)
            if empty:
                return colon + 1, colon + 1, " " + inline_text(value)
            # a block collection becomes one value on the key's line; a comment beside the key stays beside it
            tail = text[colon + 1:_eol(text, colon)]
            tail = tail if not _is_blank(tail) else ""
            return colon + 1, _block_end(doc, node), " " + inline_text(value) + tail
        if block_node:
            start = node.start_mark.index
            column = doc.col(start)
            if isinstance(value, dict) and column <= key_col:
                column = key_col + 2
            return _line_start(text, start), _block_end(doc, node), _block(value, column, nl).rstrip("\r\n")
        # a value on the key's line (or a plain value on the next line) becomes a block under the key
        end = doc.content_end(node) if not empty else colon + 1
        stop = _eol(text, end)
        after = text[end:stop]
        keep = after if not _is_blank(after) else ""
        return colon + 1, stop, keep + nl + _block(value, key_col + 2, nl).rstrip("\r\n")
    # an item of a block list
    dash = doc.dash_of(node)
    empty = isinstance(node, yaml.ScalarNode) and node.start_mark.index == node.end_mark.index
    if empty:
        return dash + 1, dash + 1, " " + _placed(value, doc.col(dash) + 2, nl)
    start = node.start_mark.index
    end = _block_end(doc, node) if block_node else doc.content_end(node)
    return start, end, _placed(value, doc.col(start), nl)


def _reread(new_text: str) -> Any:
    """Read the new text back (the app's reading, PyYAML's SafeLoader); the parsed text is kept for the next edit."""
    try:
        new_doc = _doc(new_text)
    except EditRefused as refusal:
        raise EditRefused(f"the edit could not be placed: the text would not read as YAML ({refusal.reason})")
    return new_doc.value


def _finish(doc: _Doc, start: int, end: int, piece: str, intended: Any, mode: str) -> TextEdit:
    """Apply the piece, read the new text back and compare it with the intended recipe; refuse on any difference."""
    new_text = doc.text[:start] + piece + doc.text[end:]
    if not same_recipe(_reread(new_text), intended):
        raise EditRefused("the edit could not be placed: the text would read as another recipe than the one intended")
    removed = list(doc.comments_in(start, end))
    for kept in [c for c in removed if c in piece]:
        removed.remove(kept)
    return TextEdit(new_text, (start, end), mode, tuple(removed))


def _rewrite_flow(doc: _Doc, steps: Sequence[_Step], f: int, path: Sequence[PathPart], intended: Any) -> TextEdit:
    """Write the flow collection at `steps[f]` again, in block style, holding its intended value."""
    start, end, piece = _replace(doc, steps[f], _get(intended, path[:f]))
    return _finish(doc, start, end, piece, intended, "flow rewritten as block")


def _rewrite_value(doc: _Doc, steps: Sequence[_Step], i: int, path: Sequence[PathPart], intended: Any) -> TextEdit:
    """The fall-back: write the whole value at `steps[i]` again (the comments inside it are named as removed)."""
    start, end, piece = _replace(doc, steps[i], _get(intended, path[:i]))
    return _finish(doc, start, end, piece, intended, "value rewritten")


# -- the text edits

def set_value(text: str, path: Sequence[PathPart], value: Any) -> TextEdit:
    """Set the value at `path` (a key's value or a list item; `()` is the whole file)."""
    _plain(value)
    path = tuple(path)
    doc = _doc(text)
    steps = _chain(doc, path)
    intended = copy.deepcopy(doc.value)
    if path:
        _get(intended, path[:-1])[path[-1]] = copy.deepcopy(value)
    else:
        intended = copy.deepcopy(value)
    target = steps[-1].node
    flow = _outermost_flow(steps, len(steps) - 1)
    if flow is not None:
        scalar_in_place = (isinstance(target, yaml.ScalarNode) and target.start_mark.index < target.end_mark.index
                           and not (isinstance(value, (dict, list)) and value))
        if not scalar_in_place:
            return _rewrite_flow(doc, steps, flow, path, intended)
        return _finish(doc, target.start_mark.index, doc.content_end(target), inline_text(value, flow=True), intended, "set")
    start, end, piece = _replace(doc, steps[-1], value)
    return _finish(doc, start, end, piece, intended, "set")


def _put_key(mapping: dict, key: Any, value: Any, before: Any) -> None:
    """Put `key: value` in `mapping` at its end, or just before the key `before` when the mapping has it."""
    after = []
    if before is not None and any(same_recipe(k, before) for k in mapping):
        hit = False
        for k in list(mapping):
            hit = hit or same_recipe(k, before)
            if hit:
                after.append((k, mapping.pop(k)))
    mapping[copy.deepcopy(key)] = copy.deepcopy(value)
    for k, v in after:
        mapping[k] = v


def add_key(text: str, path: Sequence[PathPart], key: PathPart, value: Any, before: Any = None) -> TextEdit:
    """Add `key: value` at the end of the mapping at `path`, or just before the key `before` of it (the comment lines right above that key stay with it)."""
    _plain(key)
    _plain(value)
    path = tuple(path)
    doc = _doc(text)
    steps = _chain(doc, path)
    intended = copy.deepcopy(doc.value)
    mapping = _get(intended, path) if path or doc.root is not None else None
    if not isinstance(mapping, dict):
        raise EditRefused(f"{_path_words(path)} is not a mapping: a key cannot be added there")
    if any(same_recipe(k, key) for k in mapping):
        raise EditRefused(f"the key {key!r} is already at {_path_words(path)}")
    _put_key(mapping, key, value, before)
    flow = _outermost_flow(steps, len(steps))
    if flow is not None:
        return _rewrite_flow(doc, steps, flow, path, intended)
    node = steps[-1].node
    if before is not None:
        for k_node, _v in node.value:
            if k_node.value == before:
                at = _line_start(doc.text, k_node.start_mark.index)
                key_col = doc.col(k_node.start_mark.index)
                while at > 0:
                    prev = _line_start(doc.text, at - 1)
                    line = doc.text[prev:at]
                    # a comment indented deeper than the key is the trailing comment of the section above: it stays with that section
                    if not line.lstrip().startswith("#") or len(line) - len(line.lstrip(" ")) > key_col:
                        break
                    at = prev
                piece = _block({key: value}, key_col, doc.nl)
                return _finish(doc, at, at, piece, intended, "add")
    last_key, last_value = node.value[-1]
    at = _line_end(doc.text, doc.content_end(last_value))
    piece = _block({key: value}, doc.col(last_key.start_mark.index), doc.nl)
    if at == len(doc.text) and not _ends_line(doc.text):
        piece = doc.nl + piece.rstrip("\r\n")
    return _finish(doc, at, at, piece, intended, "add")


def remove_key(text: str, path: Sequence[PathPart]) -> TextEdit:
    """Remove the key at `path` (its last part) and its value. The comment lines above the key stay."""
    path = tuple(path)
    if not path:
        raise EditRefused("say which key to remove")
    doc = _doc(text)
    steps = _chain(doc, path)
    if not isinstance(steps[-1].parent, yaml.MappingNode):
        raise EditRefused(f"{_path_words(path)} is a list item, not a key: remove it as an item")
    intended = copy.deepcopy(doc.value)
    del _get(intended, path[:-1])[path[-1]]
    flow = _outermost_flow(steps, len(steps) - 1)
    if flow is not None:
        return _rewrite_flow(doc, steps, flow, path, intended)
    mapping, key, value = steps[-1].parent, steps[-1].key, steps[-1].node
    text = doc.text
    if len(mapping.value) == 1:                                 # the mapping becomes empty: `{}` in its place
        start, end, piece = _replace(doc, steps[-2], {})
        return _finish(doc, start, end, piece, intended, "emptied")
    value_end = doc.content_end(value)
    line_start = _line_start(text, key.start_mark.index)
    if not _is_blank(text[line_start:key.start_mark.index]):
        # the first key of a list item, on the line of its dash (`- action: x`): the next key moves up to the dash
        nxt = mapping.value[1][0]
        # a comment beside the removed key goes with it; a comment LINE before the next key is kept (below)
        if _is_blank(_BREAK.sub("", text[_line_end(text, value_end):nxt.start_mark.index])):
            return _finish(doc, key.start_mark.index, nxt.start_mark.index, "", intended, "remove")
        start = key.start_mark.index
        while start > line_start and text[start - 1] == " ":
            start -= 1
        return _finish(doc, start, _eol(text, value_end), "", intended, "remove")
    return _finish(doc, line_start, _line_end(text, value_end), "", intended, "remove")


def rename_key(text: str, path: Sequence[PathPart], new_key: PathPart) -> TextEdit:
    """Rename the key at `path` (its last part) to `new_key`; its value, its place in the mapping, the comment beside it and every other byte stay. The quote
    style of the key is kept (a quoted key stays quoted). Refused when the mapping has `new_key` already."""
    _plain(new_key)
    path = tuple(path)
    if not path:
        raise EditRefused("say which key to rename")
    doc = _doc(text)
    steps = _chain(doc, path)
    if not isinstance(steps[-1].parent, yaml.MappingNode):
        raise EditRefused(f"{_path_words(path)} is a list item, not a key")
    intended = copy.deepcopy(doc.value)
    mapping = _get(intended, path[:-1])
    if any(same_recipe(k, new_key) for k in mapping if not same_recipe(k, path[-1])):
        raise EditRefused(f"the key {new_key!r} is already at {_path_words(path[:-1])}")
    _rename_in(mapping, path[-1], new_key)
    flow = _outermost_flow(steps, len(steps) - 1)
    if flow is not None:
        return _rewrite_flow(doc, steps, flow, path, intended)
    key = steps[-1].key
    piece = inline_text(new_key)
    if key.style in ('"', "'") and isinstance(new_key, str) and piece == new_key:
        piece = f"{key.style}{new_key}{key.style}"
    return _finish(doc, key.start_mark.index, key.end_mark.index, piece, intended, "rename")


def _rename_in(mapping: dict, old: Any, new: Any) -> None:
    """Rename a key of `mapping` in place, keeping the order of the keys."""
    items = [(new if same_recipe(k, old) else k, v) for k, v in mapping.items()]
    mapping.clear()
    mapping.update(items)


def _list_steps(doc: _Doc, path: RecipePath) -> Tuple[List[_Step], yaml.Node]:
    steps = _chain(doc, path)
    node = steps[-1].node
    if not isinstance(node, yaml.SequenceNode):
        raise EditRefused(f"{_path_words(path)} is not a list")
    return steps, node


def _slot(doc: _Doc, items: Sequence[yaml.Node], k: int) -> int:
    """Where an item placed at position k of `items` starts: before the first item's dash line, or just after the line
    where item k-1 ends (so the comment lines above item k stay with item k)."""
    if k == 0:
        return _line_start(doc.text, doc.dash_of(items[0]))
    return _line_end(doc.text, doc.content_end(items[k - 1]))


def _midline_dash(doc: _Doc, item: yaml.Node) -> bool:
    dash = doc.dash_of(item)
    return not _is_blank(doc.text[_line_start(doc.text, dash):dash])


def insert_item(text: str, path: Sequence[PathPart], index: int, value: Any) -> TextEdit:
    """Insert `value` into the list at `path` so that it becomes item `index` (0 = first, the list's length = last)."""
    _plain(value)
    path = tuple(path)
    doc = _doc(text)
    steps, node = _list_steps(doc, path)
    intended = copy.deepcopy(doc.value)
    items = _get(intended, path)
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index <= len(items):
        raise EditRefused(f"there is no position {_counted(index)!r} in {_path_words(path)} ({len(items)} items)")
    items.insert(index, copy.deepcopy(value))
    flow = _outermost_flow(steps, len(steps))
    if flow is not None:
        return _rewrite_flow(doc, steps, flow, path, intended)
    if index == 0 and _midline_dash(doc, node.value[0]):
        return _rewrite_value(doc, steps, len(steps) - 1, path, intended)
    at = _slot(doc, node.value, index)
    piece = _block([value], doc.col(doc.dash_of(node.value[0])), doc.nl)
    if at == len(doc.text) and not _ends_line(doc.text):
        piece = doc.nl + piece.rstrip("\r\n")
    return _finish(doc, at, at, piece, intended, "insert")


def remove_item(text: str, path: Sequence[PathPart], index: int) -> TextEdit:
    """Remove item `index` of the list at `path`. The comment lines above the item stay."""
    path = tuple(path)
    doc = _doc(text)
    steps, node = _list_steps(doc, path)
    intended = copy.deepcopy(doc.value)
    items = _get(intended, path)
    if isinstance(index, bool) or not isinstance(index, int) or not 0 <= index < len(items):
        raise EditRefused(f"there is no item {_counted(index)!r} in {_path_words(path)} ({len(items)} items)")
    del items[index]
    flow = _outermost_flow(steps, len(steps))
    if flow is not None:
        return _rewrite_flow(doc, steps, flow, path, intended)
    if len(node.value) == 1:                                   # the list becomes empty: `[]` in its place
        start, end, piece = _replace(doc, steps[-1], [])
        return _finish(doc, start, end, piece, intended, "emptied")
    item = node.value[index]
    if _midline_dash(doc, item):
        return _rewrite_value(doc, steps, len(steps) - 1, path, intended)
    text = doc.text
    return _finish(doc, _line_start(text, doc.dash_of(item)), _line_end(text, doc.content_end(item)), "", intended, "delete")


def move_item(text: str, path: Sequence[PathPart], source: int, target: int) -> TextEdit:
    """Move item `source` of the list at `path` so that it becomes item `target`. The item's text moves as it is, with the
    comment lines directly above it (an item other than the first)."""
    path = tuple(path)
    doc = _doc(text)
    steps, node = _list_steps(doc, path)
    intended = copy.deepcopy(doc.value)
    items = _get(intended, path)
    for name, i in (("item", source), ("position", target)):
        if isinstance(i, bool) or not isinstance(i, int) or not 0 <= i < len(items):
            raise EditRefused(f"there is no {name} {_counted(i)!r} in {_path_words(path)} ({len(items)} items)")
    items.insert(target, items.pop(source))
    if source == target:
        return TextEdit(doc.text, (0, 0), "unchanged")
    flow = _outermost_flow(steps, len(steps))
    if flow is not None:
        return _rewrite_flow(doc, steps, flow, path, intended)
    if any(_midline_dash(doc, i) for i in node.value):
        return _rewrite_value(doc, steps, len(steps) - 1, path, intended)
    text, nl = doc.text, doc.nl
    item = node.value[source]
    start = _line_start(text, doc.dash_of(item))
    if source > 0:                                             # carry the comment lines directly above the item
        floor = _line_end(text, doc.content_end(node.value[source - 1]))
        while start > floor:
            above = _line_start(text, start - 1)
            if not text[above:start].strip().startswith("#"):
                break
            start = above
    end = _line_end(text, doc.content_end(item))
    moved = text[start:end]
    if not _ends_line(moved):
        moved += nl
    rest = [n for i, n in enumerate(node.value) if i != source]
    at = _slot(doc, rest, target)
    if at == len(text) and not _ends_line(text):
        brk = _last_break(moved)                     # the moved lines' own break goes before them, so the text still has no last break
        moved = brk + moved[:-len(brk)]
    if at <= start:
        new_text = text[:at] + moved + text[at:start] + text[end:]
        region = (at, end)
    else:
        new_text = text[:start] + text[end:at] + moved + text[at:]
        region = (start, at)
    if not _ends_line(text) and _ends_line(new_text) and region[1] == len(text):
        new_text = new_text[:-len(_last_break(new_text))]
    if not same_recipe(_reread(new_text), intended):
        raise EditRefused("the edit could not be placed: the text would read as another recipe than the one intended")
    return TextEdit(new_text, region, "move")


# -- edits of a recipe and its fragments

@dataclass(frozen=True)
class SetValue:
    """Set the value at `path`. A path that ends at an `!include` sets the CONTENT of that file; a value that is an
    `Include` sets the include itself (the place then reads another file)."""
    path: RecipePath
    value: Any


@dataclass(frozen=True)
class AddKey:
    """Add `key: value` at the end of the mapping at `path`, or, with `before`, just before the key `before` of that mapping (when `before` is not a key there, at the end)."""
    path: RecipePath
    key: Any
    value: Any
    before: Any = None


@dataclass(frozen=True)
class RemoveKey:
    path: RecipePath


@dataclass(frozen=True)
class RenameKey:
    """Rename the key at `path` (its last part) to `new_key`; the value stays where it is."""
    path: RecipePath
    new_key: Any


@dataclass(frozen=True)
class InsertItem:
    path: RecipePath
    index: int
    value: Any


@dataclass(frozen=True)
class RemoveItem:
    path: RecipePath
    index: int


@dataclass(frozen=True)
class MoveItem:
    path: RecipePath
    source: int
    target: int


@dataclass(frozen=True)
class ReplaceFile:
    """Replace the whole text of a file of the recipe (a text written by the user); `file` is relative to the recipe's folder."""
    file: str
    text: str


@dataclass(frozen=True)
class AddFile:
    """Add a new fragment file, relative to the recipe's folder; it must not exist."""
    file: str
    text: str


@dataclass(frozen=True)
class SplitInclude:
    """Give the place at `path` (an `!include`) its own copy of the file, `new_file` (relative to the recipe's folder): the
    copy is byte-identical, so its comments are kept, and only this place reads it."""
    path: RecipePath
    new_file: str


@dataclass(frozen=True)
class Compound:
    """Several edits that are ONE change (one journal line, one undo): a new element and the new fragment file that holds it, the
    steps copied one by one. The edits are computed in order, each on the files as the edits before it leave them, each checked as
    any edit is (read back equal to the intended recipe); the change holds, for each file, its bytes before the first edit and
    after the last one. Nothing is written by the computation. `what` is the plain sentence of the change; `notes` are
    sentences for the user that the caller wants shown with it (they come after the notes of the edits)."""
    edits: Tuple[Any, ...]
    what: str
    notes: Tuple[str, ...] = ()


Edit = Union[SetValue, AddKey, RemoveKey, RenameKey, InsertItem, RemoveItem, MoveItem, ReplaceFile, AddFile, SplitInclude, Compound]


@dataclass(frozen=True)
class FileChange:
    """One file of a change: its bytes before (None: the file is new) and after (None: the file is removed)."""
    file: Path
    before: Optional[bytes]
    after: Optional[bytes]


@dataclass(frozen=True)
class Change:
    """What one edit changes, computed and checked, not yet written: the files, a plain sentence, and notes for the user
    (comments the edit removed)."""
    what: str
    files: Tuple[FileChange, ...]
    notes: Tuple[str, ...] = ()


def _read_file(path: Path, texts: Mapping[Path, str]) -> Optional[str]:
    if path in texts:
        return texts[path]
    try:
        data = path.read_bytes()
    except OSError:
        return None
    try:
        return data.decode("utf-8")
    except UnicodeDecodeError as error:
        raise EditRefused(f"the file {path.name} is not UTF-8 text ({error.reason} at byte {error.start})")


def _include_target(recipe_file: Path, name: str) -> Path:
    # an include is relative to the folder of the RECIPE, also inside a fragment (utils.recipe_loader, ConfigManager)
    return Path(os.path.normpath(recipe_file.parent / name))


def _walk_includes(recipe_file: Path, doc: _Doc, node: Optional[yaml.Node], here: RecipePath,
                   texts: Mapping[Path, str], found: Dict[Path, List[RecipePath]], stack: Tuple[Path, ...]) -> None:
    if node is None:
        return
    if isinstance(node, yaml.ScalarNode):
        if node.tag == "!include":
            target = _include_target(recipe_file, node.value)
            found.setdefault(target, []).append(here)
            if target in stack:
                return
            text = _read_file(target, texts)
            if text is None:
                return
            try:
                inner = _doc(text)
            except EditRefused:
                return
            _walk_includes(recipe_file, inner, inner.root, here, texts, found, stack + (target,))
        return
    if isinstance(node, yaml.SequenceNode):
        for i, item in enumerate(node.value):
            _walk_includes(recipe_file, doc, item, here + (i,), texts, found, stack)
    else:
        for k, v in node.value:
            _walk_includes(recipe_file, doc, v, here + (doc.key_value(k),), texts, found, stack)


def include_places(recipe_file: Union[str, Path], texts: Optional[Mapping[Path, str]] = None) -> Dict[Path, List[RecipePath]]:
    """Every file the recipe includes (also through other fragments), with the places (paths in the recipe) that read it."""
    recipe_file = Path(os.path.normpath(Path(recipe_file).absolute()))
    texts = {Path(os.path.normpath(Path(p).absolute())): t for p, t in (texts or {}).items()}
    text = _read_file(recipe_file, texts)
    if text is None:
        raise EditRefused(f"the recipe file {recipe_file.name} cannot be read")
    found: Dict[Path, List[RecipePath]] = {}
    doc = _doc(text)
    _walk_includes(recipe_file, doc, doc.root, (), texts, found, (recipe_file,))
    return found


def _resolve(recipe_file: Path, texts: Mapping[Path, str]) -> Any:
    """The recipe as the app reads it, every `!include` replaced by the content of its file (an include that cannot be
    read, or that would include itself again, stays an `Include`, so that two readings can still be compared)."""
    return _resolve_file(recipe_file, recipe_file, texts, (recipe_file,))


def _resolve_file(recipe_file: Path, file: Path, texts: Mapping[Path, str], stack: Tuple[Path, ...]) -> Any:
    # the parsed text of each file is kept (`_doc`); the include values are put in by a copy of the tree, so the kept value
    # is never changed and only a file whose text changed is parsed again
    text = _read_file(file, texts)
    try:
        value = _doc(text or "").value
    except EditRefused as refusal:
        raise EditRefused(f"{file.name} does not read as YAML ({refusal.reason})")

    def put_in(node: Any) -> Any:
        if isinstance(node, Include):
            target = _include_target(recipe_file, node.path)
            if target in stack or _read_file(target, texts) is None:
                return Include(node.path)
            return _resolve_file(recipe_file, target, texts, stack + (target,))
        if isinstance(node, dict):
            return {k: put_in(v) for k, v in node.items()}
        if isinstance(node, list):
            return [put_in(v) for v in node]
        return node

    return put_in(value)


def _locate(recipe_file: Path, path: RecipePath, texts: Mapping[Path, str], follow_last: bool) -> Tuple[Path, RecipePath]:
    """The file that holds the value at `path` of the resolved recipe, and the path inside that file."""
    text = _read_file(recipe_file, texts)
    if text is None:
        raise EditRefused(f"the recipe file {recipe_file.name} cannot be read")
    file, doc, inner = recipe_file, _doc(text), ()
    node = doc.root

    def enter(include: yaml.Node) -> Tuple[Path, _Doc]:
        target = _include_target(recipe_file, include.value)
        target_text = _read_file(target, texts)
        if target_text is None:
            raise EditRefused(f"the included file {include.value} cannot be read")
        return target, _doc(target_text)

    for depth, part in enumerate(path):
        if isinstance(node, yaml.ScalarNode) and node.tag == "!include":
            file, doc = enter(node)
            node, inner = doc.root, ()
        node = _chain_from(doc, node, part, path[:depth])
        inner = inner + (part,)
    if follow_last and isinstance(node, yaml.ScalarNode) and node.tag == "!include":
        file, doc = enter(node)
        inner = ()
    return file, inner


@dataclass(frozen=True)
class ValueLines:
    """Where the value at a path is written: the file that holds it, its first and last line (from 1), and how many leading parts of the path are written
    (`found` < len(path): the value is not written, and the lines are those of the deepest part that is)."""
    file: Path
    first: int
    last: int
    found: int


def value_lines(recipe_file: Union[str, Path], path: RecipePath, texts: Optional[Mapping[Path, str]] = None) -> ValueLines:
    """The lines of the value at `path` of the resolved recipe, in the file that holds it (an `!include` is followed, also when the value itself is one). The key
    of the value and the dash of a list item belong to its lines. Reading only: a file with anchors and aliases is read too. A key is found as the loader reads it:
    an unquoted `on:` is the key "on", and of a key written twice (also one brought in by `<<`) the one the loader takes is marked. Raises `EditRefused` for an
    included file outside the recipe's folder: its place cannot be shown."""
    recipe_file = Path(os.path.normpath(Path(recipe_file).absolute()))
    texts = {Path(os.path.normpath(Path(p).absolute())): t for p, t in (texts or {}).items()}
    text = _read_file(recipe_file, texts)
    if text is None:
        raise EditRefused(f"the recipe file {recipe_file.name} cannot be read")
    file, doc = recipe_file, _doc(text)
    node, key, holder, found = doc.root, None, None, 0
    seen = {recipe_file}

    def follow() -> None:
        nonlocal file, doc, node, key, holder
        while isinstance(node, yaml.ScalarNode) and node.tag == "!include":
            target = _include_target(recipe_file, node.value)
            if not target.is_relative_to(recipe_file.parent):
                raise EditRefused(f"{node.value} is outside the recipe's folder")
            target_text = None if target in seen else _read_file(target, texts)
            if target_text is None:
                return
            seen.add(target)
            file, doc = target, _doc(target_text)
            node, key, holder = doc.root, None, None

    for part in path:
        follow()
        if isinstance(node, yaml.MappingNode):
            hit = _pair_the_loader_takes(doc, node, part)
            if hit is None:
                break
            holder, (key, node) = node, hit
        elif isinstance(node, yaml.SequenceNode) and isinstance(part, int) and not isinstance(part, bool) and 0 <= part < len(node.value):
            holder, key, node = node, None, node.value[part]
        else:
            break
        found += 1
    if found == len(path):
        follow()
    if node is None:
        return ValueLines(file, 1, 1, found)
    if key is not None:
        start = key.start_mark.index
    elif isinstance(holder, yaml.SequenceNode) and not holder.flow_style:
        start = doc.dash_of(node)
    else:
        start = node.start_mark.index
    empty = isinstance(node, yaml.ScalarNode) and node.start_mark.index == node.end_mark.index      # `key:` with nothing: its mark lies on a later line
    end = start + 1 if empty else max(doc.content_end(node), start + 1)
    from utils.recipe_flat_text import as_yaml_lines      # here: that module imports this one
    lines = as_yaml_lines(doc.text)
    return ValueLines(file, lines.count("\n", 0, start) + 1, lines.count("\n", 0, end - 1) + 1, found)


def _pair_the_loader_takes(doc: _Doc, node: yaml.MappingNode, part: PathPart) -> Optional[Tuple[yaml.Node, yaml.Node]]:
    """The (key, value) pair whose value the loader gives for the key `part`, None when there is none. The last pair counts (a `<<` merge is put before the keys
    written beside it); an unquoted `on:` is read as True and renamed "on" by the loader (`utils.config_loader`), where it then wins over a quoted one."""
    if part == "on":
        unquoted = [(k, v) for k, v in node.value if doc.key_value(k) is True]
        if unquoted:
            return unquoted[-1]
    hits = [(k, v) for k, v in node.value if same_recipe(doc.key_value(k), part)]
    return hits[-1] if hits else None


def _chain_from(doc: _Doc, node: yaml.Node, part: PathPart, where: RecipePath) -> yaml.Node:
    if isinstance(node, yaml.MappingNode):
        hits = [v for k, v in node.value if same_recipe(doc.key_value(k), part)]
        if len(hits) != 1:
            raise EditRefused(f"there is no single key {_counted(part)!r} at {_path_words(where)}")
        return hits[0]
    if isinstance(node, yaml.SequenceNode) and isinstance(part, int) and not isinstance(part, bool) and 0 <= part < len(node.value):
        return node.value[part]
    raise EditRefused(f"there is no {_counted(part)!r} at {_path_words(where)}")


def _inside(folder: Path, name: str) -> Path:
    if os.path.isabs(name) or ".." in Path(name).parts:
        raise EditRefused(f"{name}: a file of the recipe is named by a path inside the recipe's folder")
    return Path(os.path.normpath(folder / name))


def _text_edit(edit: Edit, text: str, inner: RecipePath) -> TextEdit:
    if isinstance(edit, SetValue):
        return set_value(text, inner, edit.value)
    if isinstance(edit, AddKey):
        return add_key(text, inner, edit.key, edit.value, edit.before)
    if isinstance(edit, RemoveKey):
        return remove_key(text, inner)
    if isinstance(edit, RenameKey):
        return rename_key(text, inner, edit.new_key)
    if isinstance(edit, InsertItem):
        return insert_item(text, inner, edit.index, edit.value)
    if isinstance(edit, RemoveItem):
        return remove_item(text, inner, edit.index)
    if isinstance(edit, MoveItem):
        return move_item(text, inner, edit.source, edit.target)
    raise EditRefused(f"{type(edit).__name__} is not an edit of a value")


def apply_in_memory(raw: Any, edits: Sequence[Any]) -> Any:
    """A copy of the resolved recipe `raw` with the plain edits (SetValue, AddKey, RemoveKey, RenameKey, InsertItem, RemoveItem, MoveItem) applied in order, in memory only: for a
    check of what a change would give before anything is written. Nothing is read or written on disk."""
    value = copy.deepcopy(raw)
    for edit in edits:
        value = _mutate(value, edit, tuple(edit.path))
    return value


def _mutate(value: Any, edit: Edit, path: RecipePath) -> Any:
    """Apply `edit` to the resolved recipe in memory at `path` (the intended recipe); returns the new root. The value of the edit holds
    no `Include` that can be read: the caller has put the content of each in (`_deep_resolve`)."""
    if isinstance(edit, SetValue):
        new = copy.deepcopy(edit.value)
        if not path:
            return new
        _get(value, path[:-1])[path[-1]] = new
    elif isinstance(edit, AddKey):
        _put_key(_get(value, path), edit.key, edit.value, edit.before)
    elif isinstance(edit, RemoveKey):
        del _get(value, path[:-1])[path[-1]]
    elif isinstance(edit, RenameKey):
        _rename_in(_get(value, path[:-1]), path[-1], edit.new_key)
    elif isinstance(edit, InsertItem):
        _get(value, path).insert(edit.index, copy.deepcopy(edit.value))
    elif isinstance(edit, RemoveItem):
        del _get(value, path)[edit.index]
    elif isinstance(edit, MoveItem):
        items = _get(value, path)
        items.insert(edit.target, items.pop(edit.source))
    return value


def _what(edit: Edit) -> str:
    if isinstance(edit, SetValue):
        return f"set {_path_words(edit.path)}"
    if isinstance(edit, AddKey):
        return f"add {edit.key} to {_path_words(edit.path)}"
    if isinstance(edit, RemoveKey):
        return f"remove {_path_words(edit.path)}"
    if isinstance(edit, RenameKey):
        return f"rename {_path_words(edit.path)} to {edit.new_key}"
    if isinstance(edit, InsertItem):
        return f"insert an item at position {edit.index + 1} of {_path_words(edit.path)}"
    if isinstance(edit, RemoveItem):
        return f"remove item {edit.index + 1} of {_path_words(edit.path)}"
    if isinstance(edit, MoveItem):
        return f"move item {edit.source + 1} of {_path_words(edit.path)} to position {edit.target + 1}"
    if isinstance(edit, ReplaceFile):
        return f"replace the text of {edit.file}"
    if isinstance(edit, AddFile):
        return f"add the file {edit.file}"
    return f"give {_path_words(edit.path)} its own copy {edit.new_file}"


def change_for(recipe_file: Union[str, Path], edit: Edit, *, change_shared: bool = False,
               texts: Optional[Mapping[Union[str, Path], str]] = None,
               other_recipes: Iterable[Union[str, Path]] = ()) -> Change:
    """Compute and check the change of one edit of the recipe at `recipe_file` and its fragments; nothing is written.

    The path of a value edit is a path in the RESOLVED recipe: it is followed through the `!include` files and the edit is
    placed in the file that holds the value. A file that is included at more than one place (in this recipe, or in one of
    `other_recipes`, the other recipes that may read the same fragments) raises `SharedFragment` unless `change_shared`
    is True. Every change is checked twice: the edited file reads as intended (the text edit), and each recipe, resolved,
    reads as intended afterwards (with the edit at every place that reads the file, unchanged where none does). `texts`
    gives the current text of files (default: the disk)."""
    recipe_file = Path(os.path.normpath(Path(recipe_file).absolute()))
    others = [Path(os.path.normpath(Path(o).absolute())) for o in other_recipes]
    recipes = [recipe_file] + [o for o in dict.fromkeys(others) if o != recipe_file]
    folder = recipe_file.parent
    texts_now = {Path(os.path.normpath(Path(p).absolute())): t for p, t in (texts or {}).items()}

    if isinstance(edit, Compound):
        return _compound(recipe_file, edit, change_shared, texts_now, others)

    def before_bytes(file: Path) -> Optional[bytes]:
        text = _read_file(file, texts_now)
        return None if text is None else text.encode("utf-8")

    if isinstance(edit, (ReplaceFile, AddFile)):
        file = _inside(folder, edit.file)
        old = _read_file(file, texts_now)
        if isinstance(edit, AddFile) and old is not None:
            raise EditRefused(f"the file {edit.file} exists already")
        if isinstance(edit, ReplaceFile) and old is None:
            raise EditRefused(f"the file {edit.file} does not exist")
        try:
            _Doc(edit.text)
        except EditRefused as error:
            raise EditRefused(f"the new text of {edit.file}: {error.reason}")
        after = dict(texts_now)
        after[file] = edit.text
        _resolve(recipe_file, after)
        return Change(_what(edit), (FileChange(file, None if old is None else old.encode("utf-8"), edit.text.encode("utf-8")),))

    places = {r: include_places(r, texts_now) for r in recipes}
    before = {r: _resolve(r, texts_now) for r in recipes}

    if isinstance(edit, SplitInclude):
        holder, inner = _locate(recipe_file, tuple(edit.path), texts_now, follow_last=False)
        holder_text = _read_file(holder, texts_now) or ""
        node = _chain(_doc(holder_text), inner)[-1].node
        if not (isinstance(node, yaml.ScalarNode) and node.tag == "!include"):
            raise EditRefused(f"{_path_words(edit.path)} is not an include")
        source = _include_target(recipe_file, node.value)
        new_file = _inside(folder, edit.new_file)
        if _read_file(new_file, texts_now) is not None:
            raise EditRefused(f"the file {edit.new_file} exists already")
        content = _read_file(source, texts_now)
        if content is None:
            raise EditRefused(f"the included file {node.value} cannot be read")
        rel = os.path.relpath(new_file, folder).replace(os.sep, "/")
        _check_shared(holder, recipe_file, places, change_shared)
        result = set_value(holder_text, inner, Include(rel))
        after = dict(texts_now)
        after[holder] = result.text
        after[new_file] = content
        for r in recipes:
            if not same_recipe(_resolve(r, after), before[r]):
                raise EditRefused(f"the copy would not read as the same recipe ({r.name})")
        return Change(_what(edit), (FileChange(holder, before_bytes(holder), result.text.encode("utf-8")),
                                    FileChange(new_file, None, content.encode("utf-8"))))

    path = tuple(edit.path)
    if isinstance(edit, (RemoveKey, RenameKey)):
        if not path:
            raise EditRefused("say which key to " + ("remove" if isinstance(edit, RemoveKey) else "rename"))
        file, inner_parent = _locate(recipe_file, path[:-1], texts_now, follow_last=True)
        inner = inner_parent + (path[-1],)
    else:
        follow = not (isinstance(edit, SetValue) and isinstance(edit.value, Include))
        file, inner = _locate(recipe_file, path, texts_now, follow_last=follow)
    _check_shared(file, recipe_file, places, change_shared)
    text = _read_file(file, texts_now)
    result = _text_edit(edit, text or "", inner)
    after = dict(texts_now)
    after[file] = result.text

    # each recipe resolved as intended: the edit at every place that reads the edited file, nothing else changed
    for r in recipes:
        prefixes = [()] if file == r else places[r].get(file, [])
        intended = copy.deepcopy(before[r])
        resolved_edit = edit
        if isinstance(edit, (SetValue, AddKey, InsertItem)):
            resolved_edit = dataclasses.replace(edit, value=_deep_resolve(r, edit.value, after))
        for prefix in prefixes:
            intended = _mutate(intended, resolved_edit, tuple(prefix) + tuple(inner))
        if not same_recipe(_resolve(r, after), intended):
            raise EditRefused(f"the edit could not be placed: {r.name} would read as another recipe than the one intended")
    notes = tuple(f"this comment was inside the changed value and is removed: {c}" for c in result.removed_comments)
    return Change(_what(edit), (FileChange(file, before_bytes(file), result.text.encode("utf-8")),), notes)


def _compound(recipe_file: Path, edit: Compound, change_shared: bool, texts: Mapping[Path, str], others: Sequence[Path]) -> Change:
    """The change of a `Compound`: each edit is computed on the files as the edits before it leave them (the texts are handed on in
    memory, nothing is written), so an edit may place a value that refers to a file an earlier edit adds."""
    if not edit.edits:
        raise EditRefused("there is nothing to change")
    current: Dict[Path, str] = dict(texts)
    before: Dict[Path, Optional[bytes]] = {}
    after: Dict[Path, bytes] = {}
    notes: List[str] = []
    for sub in edit.edits:
        if isinstance(sub, Compound):
            raise EditRefused("a compound edit does not hold another compound edit")
        change = change_for(recipe_file, sub, change_shared=change_shared, texts=current, other_recipes=others)
        for fc in change.files:
            if fc.after is None:
                raise EditRefused("a compound edit does not remove a file")
            before.setdefault(fc.file, fc.before)
            after[fc.file] = fc.after
            current[fc.file] = fc.after.decode("utf-8")
        notes.extend(n for n in change.notes if n not in notes)
    notes.extend(n for n in edit.notes if n not in notes)
    return Change(edit.what, tuple(FileChange(f, before[f], after[f]) for f in before), tuple(notes))


def _resolve_include(recipe_file: Path, include: Include, texts: Mapping[Path, str]) -> Any:
    target = _include_target(recipe_file, include.path)
    if _read_file(target, texts) is None:
        return include
    return _resolve_file(recipe_file, target, texts, (recipe_file, target))


def _deep_resolve(recipe_file: Path, value: Any, texts: Mapping[Path, str]) -> Any:
    """`value` with every `Include` in it (at any depth) replaced by the content of its file as it reads in `texts`, so that the intended
    recipe is compared with the recipe the app reads (an include whose file does not exist stays an `Include`)."""
    if isinstance(value, Include):
        return _resolve_include(recipe_file, value, texts)
    if isinstance(value, dict):
        return {k: _deep_resolve(recipe_file, v, texts) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_deep_resolve(recipe_file, v, texts) for v in value]
    return value


def _check_shared(file: Path, recipe_file: Path, places: Mapping[Path, Mapping[Path, List[RecipePath]]], change_shared: bool) -> None:
    if file == recipe_file or change_shared:
        return
    here = places[recipe_file].get(file, [])
    others = {r: p.get(file, []) for r, p in places.items() if r != recipe_file}
    if len(here) + sum(len(p) for p in others.values()) > 1:
        raise SharedFragment(file, here, others)


# -- the journal: write a change, undo, redo

def _sha(data: Optional[bytes]) -> Optional[str]:
    return None if data is None else hashlib.sha256(data).hexdigest()


_SHA_FORM = re.compile(r"[0-9a-f]{64}")


def _plain_rel(rel: Any) -> bool:
    """True for a file or folder name as the journal writes one: relative, `/` between its parts, no empty, `.` or `..` part,
    no backslash, drive or null character. One file has then one spelling."""
    if not isinstance(rel, str) or "\x00" in rel or "\\" in rel or re.match(r"[A-Za-z]:", rel):
        return False
    try:
        rel.encode("utf-8")
    except UnicodeEncodeError:
        return False
    return all(part not in ("", ".", "..") for part in rel.split("/"))


def _lies_in(path: Path, folder: Path) -> bool:
    """True when `path`, with every link followed, is below `folder`."""
    return os.path.realpath(path).startswith(os.path.realpath(folder).rstrip(os.sep) + os.sep)


def _no_key_twice(pairs: List[Tuple[str, Any]]) -> dict:
    found = dict(pairs)
    if len(found) != len(pairs):
        raise ValueError("a key appears twice")
    return found


def _damaged(detail: str) -> EditRefused:
    return EditRefused(f"The edit history (journal) is damaged or was changed by hand: {detail}. Nothing was changed.")


def _event_problem(event: Any) -> Optional[str]:
    """Why one line of a journal is not a line the journal wrote, or None."""
    if not isinstance(event, dict) or event.get("event") not in ("change", "undo", "redo"):
        return "it is not a change, an undo or a redo"
    if type(event.get("n")) is not int or not isinstance(event.get("time"), str):
        return "it has no number or no time"
    if event["event"] != "change":
        return None
    files, folders = event.get("files"), event.get("folders", [])
    if not isinstance(event.get("what"), str) or not isinstance(event.get("origin"), str) or not isinstance(files, dict) or not isinstance(folders, list):
        return "a part of the change is missing"
    for rel in [*files, *folders]:
        if not _plain_rel(rel):
            return f"it names {str(rel)[:200]!r}, which is not a file or folder inside the recipe's folder"
    if len({rel.casefold() for rel in files}) != len(files):
        return "it names one file twice"
    for shas in files.values():
        if not (isinstance(shas, list) and len(shas) == 2 and all(x is None or (isinstance(x, str) and _SHA_FORM.fullmatch(x)) for x in shas)):
            return "a kept text is not named by its SHA-256"
    return None


class Journal:
    """The edit list of a folder of recipe files, on disk: every change written, the texts before and after kept by SHA-256.

    `root` is the folder whose files the changes write (the recipe's folder); `store` is the journal's own folder
    (`journal.jsonl`, one line per event, and `texts/<sha256>`). The events are only appended: a change, an undo of the
    last change, a redo. Undo puts the texts before back byte for byte (a file the change made is deleted); redo puts the
    texts after back; a new change after an undo clears the redo list. Undo and redo compare the SHA-256 of every file
    with the journal first: a file changed outside the journal is never overwritten, and nothing is changed.

    The journal on disk is not trusted (it may come with a session from somebody else, or be changed by hand): every line is
    checked before it is used, a file or folder it names lies inside `root` also after links are followed, and a kept text is
    read only from `store` and only when its content has the SHA-256 it is named by."""

    def __init__(self, root: Union[str, Path], store: Union[str, Path], clock: Callable[[], str] = now_iso) -> None:
        self.root = Path(os.path.normpath(Path(root).absolute()))
        self.store = Path(store)
        self.clock = clock
        self._log = self.store / "journal.jsonl"
        self._texts = self.store / "texts"

    # reading the state
    def _events(self) -> List[dict]:
        """The lines of the journal, each checked, in an order that can have happened; `EditRefused` at the first that is not."""
        if not os.path.lexists(self._log):
            return []
        if not _lies_in(self._log, self.store) or not self._log.is_file():
            raise _damaged("journal.jsonl is not a file of the journal's folder")
        try:
            text = self._log.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as error:
            raise _damaged(f"journal.jsonl cannot be read ({type(error).__name__})")
        events: List[dict] = []
        done = undone = 0
        # split at "\n" only: a written line may hold other line separators inside a text (U+2028)
        for number, line in enumerate(text.split("\n"), 1):
            if not line.strip():
                continue
            try:
                event = json.loads(line, object_pairs_hook=_no_key_twice)
            except (ValueError, RecursionError):
                raise _damaged(f"line {number} cannot be read")
            problem = _event_problem(event)
            if problem is None:
                kind = event["event"]
                if (kind == "undo" and not done) or (kind == "redo" and not undone):
                    problem = f"there is nothing to {kind} at this point"
                elif kind == "change":
                    done, undone = done + 1, 0
                else:
                    step = -1 if kind == "undo" else 1
                    done, undone = done + step, undone - step
            if problem:
                raise _damaged(f"line {number}: {problem}")
            events.append(event)
        return events

    def check(self, *, texts: bool = False) -> List[dict]:
        """The lines of the journal when they can all be used, else `EditRefused`; with `texts`, also every kept text a change
        names is there with the SHA-256 it is named by. Nothing is written."""
        events = self._events()
        if texts:
            for sha in {s for e in events if e["event"] == "change" for shas in e["files"].values() for s in shas}:
                self._text(sha)
        return events

    def _state(self) -> Tuple[List[dict], List[dict], bool]:
        """(the changes in force, the changes that can be redone, whether undone changes were dropped by a new change)."""
        done: List[dict] = []
        undone: List[dict] = []
        dropped = False
        for event in self._events():
            if event["event"] == "change":
                if undone:
                    dropped = True
                undone = []
                done.append(event)
            elif event["event"] == "undo":
                undone.append(done.pop())
                dropped = False
            elif event["event"] == "redo":
                done.append(undone.pop())
        return done, undone, dropped

    def changes(self) -> List[dict]:
        """The changes in force, oldest first (each: n, time, origin, what, files {path: [sha before, sha after]})."""
        return self._state()[0]

    def kept_text(self, sha: str) -> bytes:
        """The text a change in force held before or after it (the two sha of `changes()`), refused when it is not there or not what its name says."""
        return self._text(sha)

    def can_undo(self) -> bool:
        return bool(self._state()[0])

    def can_redo(self) -> bool:
        return bool(self._state()[1])

    # writing
    def _rel(self, file: Path) -> str:
        file = Path(os.path.normpath(Path(file).absolute()))
        try:
            rel = file.relative_to(self.root).as_posix()
            self._path(rel)
        except (ValueError, EditRefused):
            raise EditRefused(f"the file {file} is outside the folder of this journal ({self.root})")
        return rel

    def _path(self, rel: str) -> Path:
        """The file or folder `rel` of the journal's root; refused when it is not below the root, also after links are followed."""
        path = self.root / rel
        if not _plain_rel(rel) or not _lies_in(path, self.root):
            raise _damaged(f"{rel[:200]!r} is not inside the recipe's folder")
        return path

    def _keep(self, data: Optional[bytes]) -> None:
        if data is None:
            return
        if not _lies_in(self._texts, self.store):
            raise _damaged("the folder of the kept texts leads outside the journal")
        self._texts.mkdir(parents=True, exist_ok=True)
        target = self._texts / _sha(data)
        if not target.exists():
            _write_bytes(target, data)

    def _text(self, sha: Optional[str]) -> Optional[bytes]:
        if sha is None:
            return None
        path = self._texts / sha
        if not _SHA_FORM.fullmatch(sha) or not _lies_in(path, self.store) or not path.is_file():
            raise _damaged(f"the kept text {sha[:200]!r} is not there")
        data = path.read_bytes()
        if _sha(data) != sha:
            raise _damaged(f"the kept text {sha} does not have the content it is named by")
        return data

    def _current(self, rel: str) -> Optional[str]:
        path = self._path(rel)
        if not path.exists():
            return None
        if not path.is_file():
            raise _damaged(f"{rel!r} is not a file")
        return _sha(path.read_bytes())

    def _put(self, rel: str, data: Optional[bytes]) -> None:
        path = self._path(rel)
        if data is None:
            if path.exists():
                path.unlink()
                fsync_dir(path.parent)
        else:
            _write_bytes(path, data)

    def _folders_to_make(self, rels: Iterable[str]) -> List[str]:
        """The folders (relative to the root, outermost first) that do not exist yet and that writing the files `rels` makes: only these may go when the change is undone."""
        made: List[str] = []
        for rel in rels:
            parent = Path(rel).parent
            chain = [parent, *parent.parents]
            for folder in reversed(chain):
                text = folder.as_posix()
                if text in (".", "") or text in made:
                    continue
                if not (self.root / folder).exists():
                    made.append(text)
        return made

    def _drop_folders(self, folders: Iterable[str]) -> None:
        """After an undo: the folders the change itself made go when they are empty (innermost first); a folder that was there before the change is never in the list."""
        for text in sorted(set(folders), key=lambda f: -len(Path(f).parts)):
            try:
                (self.root / text).rmdir()
            except OSError:
                continue

    def _append(self, event: dict) -> None:
        self.store.mkdir(parents=True, exist_ok=True)
        with open(self._log, "a+b") as handle:
            if handle.seek(0, os.SEEK_END):
                handle.seek(-1, os.SEEK_END)
                if handle.read(1) != b"\n":          # a last line that lost its newline: the new line is never joined to it
                    handle.write(b"\n")
            handle.write((json.dumps(event, ensure_ascii=False) + "\n").encode("utf-8"))
            handle.flush()
            os.fsync(handle.fileno())

    def commit(self, change: Change, origin: str = "form") -> dict:
        """Write a change (checked against the files as they are now) and record it; returns the journal line."""
        files = {self._rel(fc.file): fc for fc in change.files}
        for rel, fc in files.items():
            if self._current(rel) != _sha(fc.before):
                raise EditRefused(f"the file {rel} changed since the edit was computed; nothing was changed")
        for fc in change.files:
            self._keep(fc.before)
            self._keep(fc.after)
        made = self._folders_to_make(rel for rel, fc in files.items() if fc.after is not None)
        events = self._events()          # read before anything is written: a damaged journal stops the change
        for rel, fc in files.items():
            self._put(rel, fc.after)
        line = {"event": "change", "n": sum(1 for e in events if e["event"] == "change") + 1, "time": self.clock(),
                "origin": origin, "what": change.what,
                "files": {rel: [_sha(fc.before), _sha(fc.after)] for rel, fc in files.items()}}
        if made:
            line["folders"] = made          # the folders this change made (they did not exist): undo removes these and no other
        self._append(line)
        return line

    def _restore(self, entry: dict, side: int, word: str) -> dict:
        expected = 1 - side
        for rel, shas in entry["files"].items():
            if self._current(rel) != shas[expected]:
                raise EditRefused(f"The file {rel} was changed outside BLUEPRINT; {word} stopped. Nothing was changed.")
        texts = {rel: self._text(shas[side]) for rel, shas in entry["files"].items()}      # all of them, before anything is written
        folders = entry.get("folders", []) if side == 0 else []
        for folder in folders:
            self._path(folder)
        for rel, data in texts.items():
            self._put(rel, data)
        self._drop_folders(folders)
        self._append({"event": word, "n": entry["n"], "time": self.clock()})
        return entry

    def undo(self) -> dict:
        """Undo the last change in force (byte-exact); returns its journal line."""
        done, _, _ = self._state()
        if not done:
            raise EditRefused("There is nothing to undo.")
        return self._restore(done[-1], 0, "undo")

    def redo(self) -> dict:
        """Redo the last undone change; refused after a new change."""
        _, undone, dropped = self._state()
        if not undone:
            raise EditRefused("Redo is no longer possible after a new change." if dropped else "There is nothing to redo.")
        return self._restore(undone[-1], 1, "redo")


def _write_bytes(path: Path, data: bytes) -> None:
    """Write a file whole: a temporary file in the same folder, flushed, then renamed over the old one."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.tmp-{os.getpid()}")
    tmp.write_bytes(data)
    fsync_file(tmp)
    os.replace(tmp, path)
    fsync_dir(path.parent)


# -- the input fields of a table (design 2.5)

def prefill_input_fields(recipe_file: Union[str, Path], table_path: Sequence[PathPart], data_file: Union[str, Path], *,
                         texts: Optional[Mapping[Union[str, Path], str]] = None) -> Edit:
    """The edit that gives a table the `input_fields` suggested from its data file: one field per column (type, label, exact file
    header). `table_path` is the path of the table in the resolved recipe (for example `("data_schemas", "Summary")`). Only a
    table with no fields is pre-filled: a table that has fields is refused, because the proposal would replace what the recipe
    maker wrote or corrected. Nothing is read from the recipe's files but the text;
    nothing is written."""
    recipe_file = Path(os.path.normpath(Path(recipe_file).absolute()))
    table_path = tuple(table_path)
    texts_now = {Path(os.path.normpath(Path(p).absolute())): t for p, t in (texts or {}).items()}
    try:
        table = _get(_resolve(recipe_file, texts_now), table_path)
    except (KeyError, IndexError, TypeError):
        raise EditRefused(f"{_path_words(table_path)} is not in the recipe")
    if not isinstance(table, dict):
        raise EditRefused(f"{_path_words(table_path)} is not a table")
    if table.get("input_fields"):
        raise EditRefused(f"{_path_words(table_path)} has input fields already: a proposal is made only for a table with no input fields")
    words, strip = table.get("null_values"), table.get("strip")      # the table's own missing-value words and strip: the rule of the type reads the data as the table will
    try:
        fields, _ = suggest_input_fields(data_file, null_values=words if isinstance(words, list) and all(isinstance(w, str) for w in words) else (), strip=strip is True)
    except Exception as error:  # the file cannot be read as a table: the reason is the reader's
        raise EditRefused(f"the data file {Path(data_file).name} cannot be read to suggest the input fields ({_one_line(error)})")
    if not fields:
        raise EditRefused(f"the data file {Path(data_file).name} has no column")
    if "input_fields" in table:
        return SetValue(table_path + ("input_fields",), fields)
    return AddKey(table_path, "input_fields", fields)


def set_field_type(table_path: Sequence[PathPart], field: str, type_name: str) -> SetValue:
    """The edit that gives the input field `field` of a table another type. The type must be one the installed Polars can read
    from text (`utils.polars_types.text_dtype_names`, the list the checker uses, FD02): another name is refused with the list.
    A parameter of the old type (`precision`, `format`, ...) stays where it is: the checker reports it (FD05)."""
    names = text_dtype_names()
    if type_name not in names:
        raise EditRefused(f"{type_name!r} is not a type a text file can hold; the types are: {', '.join(names)}")
    return SetValue(tuple(table_path) + ("input_fields", field, "type"), type_name)


def set_field_format(table_path: Sequence[PathPart], field: str, form: str, *, present: bool) -> Edit:
    """The edit that writes how the text of a date or a time of `field` is read (`format`); an empty text removes the key. `present`: the field has the key now.
    Nothing is judged here: the checker says what a format cannot give (FD07) and where a format does not belong (FD05)."""
    path = tuple(table_path) + ("input_fields", field)
    text = str(form).strip()
    if not text:
        if not present:
            raise EditRefused(f"The field {field} has no format to remove")
        return RemoveKey(path + ("format",))
    return SetValue(path + ("format",), text) if present else AddKey(path, "format", text)


def set_field_scale(table_path: Sequence[PathPart], field: str, scale: str, *, present: bool) -> Edit:
    """The edit that writes how many digits after the point the Decimal `field` keeps (`scale`); an empty text removes the key. `present`: the field has the key now.
    A text that is not a whole number is refused here; what a number cannot be is said by the checker (FD08)."""
    path = tuple(table_path) + ("input_fields", field)
    text = str(scale).strip()
    if not text:
        if not present:
            raise EditRefused(f"The field {field} has no scale to remove")
        return RemoveKey(path + ("scale",))
    if not text.isdigit():
        raise EditRefused(f"The scale of {field} is a whole number (the digits after the point), not {text!r}")
    return SetValue(path + ("scale",), int(text)) if present else AddKey(path, "scale", int(text))


def delete_field(table_path: Sequence[PathPart], field: str) -> RemoveKey:
    """The edit that deletes the input field `field` of a table: the column is then not imported (the ingestion says so in a
    warning). A step, a join key or `is_entity_id` that still uses it is reported by the checker, never blocked here (D-0009)."""
    return RemoveKey(tuple(table_path) + ("input_fields", field))
