"""A recipe and the files it includes, as ONE text that keeps their comments (item 667, question 107).

A comment of a recipe file is what its author wrote for whoever reads the recipe. The one flat file a session keeps (D-0975, D-1034) was written from the parsed dictionary, so every comment was
lost. Here it is made from the TEXT: each `!include` is replaced by the text of its file, at its place and indented; nothing else is changed (Windows line ends become plain ones, which YAML
reads the same).

The rule: the text is used only when reading it gives exactly the recipe the loader read from the files (same keys in the same order, same values of the same types). Otherwise it is refused with
the reason (`Unplaced`) and the caller writes the parsed recipe as before, and says that the comments are not kept. A placement fault can therefore never change what runs.

`comment_spans(text)` says where the comments of a YAML text are, for a page that shows them apart from the settings. It reads tokens only: nothing is built from the text.

# @deps
# provides: class:Unplaced, function:one_text, function:comment_spans, function:as_yaml_lines
# consumes: libs/utils/src/utils/recipe_loader.py (load_recipe), libs/utils/src/utils/strict_yaml.py (_StrictLoader), libs/utils/src/utils/recipe_edit.py (same_recipe)
# consumed_by: app/modules/recipe_copy.py, app/shared/recipe_text_view.py, libs/utils/tests/test_recipe_flat_text.py
# doc: .claude/design/session_workspace.md (W2), .claude/knowledge/decision_ledger.md (D-0975, D-0977, D-0979, D-1034)
# @end_deps
"""
from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional, Tuple, Union

import yaml

from utils.recipe_edit import same_recipe
from utils.recipe_loader import load_recipe
from utils.strict_yaml import _StrictLoader

MAX_DEPTH = 20      # an include inside an include; the loader reads them, so this only stops a fault of this module


class Unplaced(ValueError):
    """The files cannot be written as one text that reads as the recipe; the message is the reason. `may_pass`: the reason is not in the content of the files (a file could not be read just
    now), so asking again can succeed."""

    def __init__(self, message: str, *, may_pass: bool = False):
        super().__init__(message)
        self.may_pass = may_pass


class _Reader(_StrictLoader):
    """The app's strict reading, with `!include` left as a node (not followed)."""


_Reader.add_constructor("!include", lambda loader, node: loader.construct_scalar(node))


def _read(path: str) -> str:
    text = Path(path).read_text(encoding="utf-8-sig")
    return text.replace("\r\n", "\n")


def _include_nodes(node, found: list, seen: set) -> None:
    if id(node) in seen:
        return
    seen.add(id(node))
    if node.tag == "!include":
        found.append(node)
    elif isinstance(node, yaml.SequenceNode):
        for item in node.value:
            _include_nodes(item, found, seen)
    elif isinstance(node, yaml.MappingNode):
        for key, value in node.value:
            _include_nodes(key, found, seen)
            _include_nodes(value, found, seen)


def _without_markers(text: str) -> str:
    """An included file without the line that starts or ends a YAML document: inside another file they would cut it in two."""
    lines = text.split("\n")
    for number, line in enumerate(lines):
        if line.strip() and not line.lstrip().startswith("#"):
            if line.rstrip() == "---":
                lines[number] = ""
            break
    return "\n".join(line for line in lines if line.rstrip() != "...")


def _inlined(text: str, base: Path, depth: int) -> str:
    if depth > MAX_DEPTH:
        raise Unplaced("the files include each other too deeply")
    root = yaml.compose(text, Loader=_Reader)
    found: list = []
    if root is not None:
        _include_nodes(root, found, set())
    for node in sorted(found, key=lambda n: n.start_mark.index, reverse=True):      # from the end, so that the positions before stay right
        start, end = node.start_mark.index, node.end_mark.index
        line_start = text.rfind("\n", 0, start) + 1
        line_end = text.find("\n", end)
        line_end = len(text) if line_end < 0 else line_end
        before, after = text[line_start:start].rstrip(), text[end:line_end].strip()
        if not (before.endswith(":") or before.lstrip() == "-") or (after and not after.startswith("#")):
            raise Unplaced(f"the include of {node.value} stands inside brackets or in a place where its text cannot be written")
        child = _without_markers(_inlined(_read(os.path.join(base, node.value)), base, depth + 1))
        child = child[:-1] if child.endswith("\n") else child
        column = len(before) - len(before.lstrip(" -")) + 2
        body = "\n".join(" " * column + line if line else "" for line in child.split("\n"))
        head = f"{before}  {after}" if after else before
        text = f"{text[:line_start]}{head}\n{body}{text[line_end:]}"
    return text


def one_text(path: Union[str, Path], recipe: Optional[dict] = None) -> str:
    """The recipe file `path` with every included file written in its place, comments kept. `recipe`: the recipe the loader read from these files, when the caller has it (without the loader's own
    `plots` mirror); read here otherwise. Raises `Unplaced` when the text would not read as that recipe."""
    path = Path(path)
    if recipe is None:
        recipe, _problems = load_recipe(path)
    try:
        text = _inlined(_read(str(path)), path.parent, 0)
        # read as the app reads the kept copy, with nothing repaired: an unquoted `on:` is the key True there, so such files are refused here (the copy written from the parsed recipe quotes it)
        read = yaml.load(text, Loader=_StrictLoader)
    except OSError as error:      # never `str(error)`: it holds a folder of this computer, and the reason is shown on screen and kept in the session
        raise Unplaced(f"a file cannot be read ({error.strerror}: {Path(str(error.filename)).name})", may_pass=True) from error
    except (UnicodeDecodeError, yaml.YAMLError) as error:
        raise Unplaced(f"the files cannot be written as one text ({' '.join(str(error).split())[:200]})") from error
    if recipe is None or not same_recipe(read, recipe):
        raise Unplaced("the files written as one text would not read as the same recipe")
    return text if text.endswith("\n") else text + "\n"


def as_yaml_lines(text: str) -> str:
    """`text` with every line end YAML reads written as a newline, the length unchanged (a `\r` before a newline stays). Where a line ends is asked of the parser's own reader (it counts the
    lines), so that what is told apart or shown line by line is what the loader reads. A text the parser cannot read at all comes back as it is."""
    try:
        reader = yaml.reader.Reader(text)
        out, line = list(text), 0
        for at in range(len(text)):
            reader.forward()
            if reader.line != line:
                out[at], line = "\n", reader.line
    except yaml.YAMLError:
        return text
    return "".join(out)


def comment_spans(text: str) -> List[Tuple[int, int]]:
    """(first, after last) of every comment of the YAML `text`, the `#` included; [] for a text that does not scan as YAML (nothing is then told apart, the text is shown whole).
    A `#` is a comment at the start of a line or after a blank, outside every value."""
    text = as_yaml_lines(text)
    values: List[Tuple[int, int]] = []
    try:
        for token in yaml.scan(text, Loader=yaml.SafeLoader):
            if isinstance(token, yaml.ScalarToken):
                first = token.start_mark.index
                if token.style in ("|", ">"):      # the indicator line may end with a comment; the value starts on the next line
                    first = text.find("\n", first) + 1 or len(text)
                values.append((first, token.end_mark.index))
    except yaml.YAMLError:
        return []
    out: List[Tuple[int, int]] = []
    k, at = 0, text.find("#")
    while at >= 0:
        while k < len(values) and values[k][1] <= at:
            k += 1
        if not (k < len(values) and values[k][0] <= at) and (at == 0 or text[at - 1] in " \t\n\r"):
            stop = text.find("\n", at)
            stop = len(text) if stop < 0 else stop
            out.append((at, stop))
            at = text.find("#", stop)
        else:
            at = text.find("#", at + 1)
    return out
