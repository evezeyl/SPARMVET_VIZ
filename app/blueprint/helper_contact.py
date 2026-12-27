"""The contact of a recipe (`info.contact`) is not sent to BLUEPRINT's Claude helper (question 561, choice B).

It can hold the name or the address of a person who did not agree to it being sent. `redact` reads the recipe files as YAML nodes (nothing is
constructed, so `!include`, anchors, aliases and merge keys can all be followed) and replaces the text of the value by `NOT_SENT`, keeping the
line breaks, so the line numbers of problems and answers stay right. Every way to write it ends at a node: one line, quoted, a block, `info` or the
contact in an included file, an alias (the anchored text is replaced). A file that does not read as YAML and may hold the contact is not sent at all.

Free text (a description, a comment) may name a person too; it is sent as written and the panel says so. No search for names is made.

The person's message and the conversation are sent as written: the helper never saw the contact, so only the person can have typed it. In the
texts the app makes from the recipe (the problems), a whole value of the contact and a mail or web address in it are replaced, never single words.

A part of the contact longer than `MAX_SEARCHED` characters is not searched for addresses (the search grows with the square of one long word): it is
not sent either, `too_long` says so, and the person is told (`helper_tab.unread_sentence`).

PROVISIONAL (the builder's): the marker, that length, the withholding of a file that does not read, and the 3 characters a value needs to be replaced.

# @deps
# provides: function:redact, class:Redacted, constant:NOT_SENT, constant:MAX_SEARCHED
# consumed_by: app/blueprint/helper_request.py, app/blueprint/helper_tab.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 7), FOR_EVE/QUESTIONS.md (item 561)
# @end_deps
"""
from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, FrozenSet, List, Optional, Set, Tuple

import yaml

NOT_SENT = "(contact not sent)"          # words nobody writes by accident, so a proposal that holds them can be told
MAX_SEARCHED = 500                        # characters of one part of a contact; a name, an address of mail and of a page are far shorter
_EMPTY = ("", "~", "null", "Null", "NULL")
_LINE_END = re.compile(r"\r\n|[\r\n\x85\u2028\u2029]")     # what YAML counts as the end of a line
_ADDRESS = re.compile(r"[\w.+\-]+@[\w\-]+(?:\.[\w\-]+)+|(?:https?://|www\.)[^\s<>()\[\],;\"']*[^\s<>()\[\],;\"'.:]")


@dataclass(frozen=True)
class Redacted:
    texts: Dict[Path, str]          # the files of the recipe read here, without the contact
    withheld: FrozenSet[Path]       # files that do not read as YAML and may hold it: none of their text is sent
    values: Tuple[str, ...]         # the whole values of the contact and the addresses in them, to take out of the texts the app makes from the recipe
    too_long: bool = False          # a part of the contact was not searched: a text the app makes from the recipe may hold it and is not sent

    def clean(self, text: str) -> str:
        """`text` with a whole contact value, or a mail or web address of it, replaced (whatever the capitals or the line breaks)."""
        for value in self.values:
            words = r"(?:\s|\\n)+".join(re.escape(word) for word in value.split())
            text = re.sub(rf"(?<!\w){words}(?!\w)", NOT_SENT, text, flags=re.I)
        return text


def redact(recipe_file: Path) -> Redacted:
    recipe_file = Path(os.path.normpath(Path(recipe_file).absolute()))
    queue: List[Tuple[Path, str]] = [(recipe_file, "recipe")]
    seen: Set[Tuple[Path, str]] = set()
    visited: Set[Tuple[int, str]] = set()
    nodes: List[yaml.Node] = []                     # kept alive, so that `visited` (by id) stays right
    texts: Dict[Path, str] = {}
    spans: Dict[Path, Set[Tuple[int, int]]] = {}
    withheld: Set[Path] = set()
    values: Set[str] = set()
    unsearched = False

    def walk(file: Path, node: yaml.Node, role: str) -> None:
        """`role`: what the node stands for: the recipe, its `info`, or the contact (or a part of it)."""
        if (id(node), role) in visited:
            return
        visited.add((id(node), role))
        if isinstance(node, yaml.ScalarNode) and node.tag == "!include":
            # an include is relative to the folder of the RECIPE, also inside a fragment (utils.recipe_loader)
            queue.append((Path(os.path.normpath(recipe_file.parent / node.value)), role))
            return
        if role == "contact":
            take(file, node)
        elif isinstance(node, yaml.MappingNode):
            for key, value in node.value:
                name = key.value.lower() if isinstance(key, yaml.ScalarNode) else ""
                if name == "<<":
                    walk(file, value, role)
                elif name == "contact":
                    walk(file, value, "contact")
                elif name == "info":
                    walk(file, value, "info")
        elif isinstance(node, yaml.SequenceNode):   # a list of merged mappings
            for item in node.value:
                walk(file, item, role)

    def take(file: Path, node: yaml.Node) -> None:
        nonlocal unsearched
        if isinstance(node, yaml.ScalarNode):
            if node.value in _EMPTY:
                return
            searched = len(node.value) <= MAX_SEARCHED
            unsearched = unsearched or not searched
            # the whole value and the addresses in it, never single words: a word of a contact can be an ordinary word
            for part in (node.value, *_ADDRESS.findall(node.value)) if searched else ():
                if len(part.strip()) >= 3:
                    values.add(" ".join(part.split()))
        elif isinstance(node, yaml.MappingNode):
            for _, value in node.value:
                walk(file, value, "contact")
        else:
            for item in node.value:
                walk(file, item, "contact")
        spans.setdefault(file, set()).add((node.start_mark.index, node.end_mark.index))

    while queue:
        file, role = queue.pop()
        if (file, role) in seen:
            continue
        seen.add((file, role))
        try:
            text = file.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue                                # none of its text is sent (`recipe_files_text`)
        texts[file] = text
        try:
            root: Optional[yaml.Node] = yaml.compose(text, Loader=yaml.SafeLoader)
        except (yaml.YAMLError, RecursionError):
            if role == "contact" or "contact" in text.lower():
                withheld.add(file)
            continue
        if root is not None:
            nodes.append(root)
            walk(file, root, role)

    for file, found in spans.items():
        texts[file] = _replaced(texts[file], found)
    # longest first, so that a whole value is taken before one of its lines
    return Redacted(texts, frozenset(withheld), tuple(sorted(values, key=len, reverse=True)), unsearched)


def _replaced(text: str, spans: Set[Tuple[int, int]]) -> str:
    merged: List[List[int]] = []
    for start, end in sorted(spans):
        end = start + len(text[start:end].rstrip())     # a block ends where the next key starts: that space stays
        if merged and start < merged[-1][1]:
            merged[-1][1] = max(merged[-1][1], end)
        elif end > start:
            merged.append([start, end])
    for start, end in reversed(merged):
        text = text[:start] + NOT_SENT + "".join(_LINE_END.findall(text[start:end])) + text[end:]
    return text
