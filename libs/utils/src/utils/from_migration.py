"""The migration of a recipe to the `from:` form and the prefixed plot-component names (slice S3 of FROM-KEYWORD-FORMAT; D-1424 to D-1429,
D-1450 to D-1470, D-1515, D-1517, D-1522 to D-1524).

Study: `.claude/design/studies/from_keyword_2026-12/DESIGN.md` sections 11.1 to 11.5.

What it does to a recipe written in the form before `from:` (a text edit: every comment, the order of the keys and the quoting stay):
- a joined table: `ingredients: [{dataset_id: A}, ...]` becomes `from: [A, ...]`, the same order (the first is the base, D-1454);
- a plot: `target_dataset: X` becomes `from: <the place it reads>`; the steps of its own `tier3` move into a named place of its table, by the
  rule of D-1450 (the table has a tier 2: a named T3; only a T1: a named T2), and the plot holds none (D-1426);
- a table's tier 2 becomes ONE named T2 written inside the table with `ui_label`, `from: <its table>` (answer 264) and its steps;
- a tier with no steps is not written (D-1419);
- every plot component of a layer, and the `theme:` of a plot and of `plot_defaults`, gets its prefixed name (the table of the old names is handed in:
  it is the registry's, this module reads no second list). Typed values (`{name, params}`) are left as they are (D-0214).
- two joins that the mapping names are merged into one, only when their `from:` and their tier 1 are the same (D-1462, D-1464, D-1522).

It never guesses: the NAMES of the new places come from a reviewed mapping file; a recipe that needs a name the mapping does not give, or that has a
form this module does not place, is refused whole with the reason, and nothing is written. It lists every repeat it finds (D-1428) and merges only what
the mapping names. A second run finds nothing to do.

# @deps
# provides: function:migrate_recipe, function:write_outcome, function:write_run, function:finish_pending, function:text_by_bytes, class:Outcome
# consumes: libs/utils/src/utils/recipe_migration.py (_content_end)
# consumed_by: assets/scripts/migrate_from_keyword.py, libs/utils/tests/test_from_migration.py
# doc: .claude/design/studies/from_keyword_2026-12/DESIGN.md (11.4, 11.5)
# @end_deps
"""
import bisect
import codecs
import copy
import errno
import hashlib
import json
import os
import re
import shlex
import shutil
import stat
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import yaml

from utils.recipe_migration import _content_end

SCHEMA_SECTIONS = ("data_schemas", "additional_datasets_schemas")
TIER_KEYS = {"steps", "data_engine"}
STEP_COMMENT_KEYS = {"comment"}


class NotPlaced(Exception):
    """A recipe this module cannot place: it is refused whole, with the reason."""


def not_utf8_text(path) -> str:
    """The one plain line for a file that is not UTF-8 text (L-2): which file, and what to do."""
    return f"{path} is not saved as UTF-8 text: open it in an editor, save it as UTF-8, and run again; nothing was written"


@dataclass
class Outcome:
    files: Dict[Path, str] = field(default_factory=dict)     # the new text of every file that changes
    notes: List[str] = field(default_factory=list)            # what was done, one line each
    repeats: List[str] = field(default_factory=list)          # every repeat found (D-1428, D-1462)
    refused: Optional[str] = None                             # why the recipe was not migrated
    unnamed: List[str] = field(default_factory=list)          # places that need a name the mapping does not give
    order: List[Path] = field(default_factory=list)           # the files to write, the included files first and the recipe file last
    not_carried: List[str] = field(default_factory=list)      # texts of the old recipe that the new one does not hold: "file line N: text" (a merge replaced them)
    originals: Dict[Path, str] = field(default_factory=dict)  # the sha256 of the bytes each file to write had when the plan was made
    read: List[Path] = field(default_factory=list)            # every file the plan read (the recipe and the files it includes)


# -- the text of one file ------------------------------------------------------------------------------------------------

class Doc:
    """One YAML file: its text, the parsed nodes, and the edits that are waiting (by line or by character)."""

    def __init__(self, path: Path, text: str):
        self.path = path
        self.text = text
        self.root = yaml.compose(text, Loader=yaml.SafeLoader)
        self.starts = [0] + [m.end() for m in re.finditer("\n", text)]
        self.edits: List[Tuple[int, int, str]] = []

    def line_of(self, index: int) -> int:
        return bisect.bisect_right(self.starts, index) - 1

    def line_text(self, line: int) -> str:
        end = self.starts[line + 1] - 1 if line + 1 < len(self.starts) else len(self.text)
        return self.text[self.starts[line]:end]

    def lines(self, first: int, last: int) -> List[str]:
        return [self.line_text(n) for n in range(first, last + 1)]

    def last_line(self, node: yaml.Node) -> int:
        """The line of the last character of a node's content (comments after it are not content)."""
        line = self.line_of(max(_content_end(node) - 1, node.start_mark.index))
        while line > node.start_mark.line and not self.line_text(line).strip():
            line -= 1
        return line

    def pair_lines(self, key: yaml.Node, value: yaml.Node) -> Tuple[int, int]:
        return key.start_mark.line, self.last_line(value)

    def replace_lines(self, first: int, last: int, new_lines: List[str]) -> None:
        start = self.starts[first]
        end = self.starts[last + 1] if last + 1 < len(self.starts) else len(self.text)
        text = "\n".join(new_lines) + ("\n" if new_lines else "")
        if end == len(self.text) and not self.text.endswith("\n") and new_lines:
            text = text.rstrip("\n")
        self.edits.append((start, end, text))

    def insert_before_line(self, line: int, new_lines: List[str]) -> None:
        index = self.starts[line]
        self.edits.append((index, index, "\n".join(new_lines) + "\n"))

    def insert_after_line(self, line: int, new_lines: List[str]) -> None:
        index = self.starts[line + 1] if line + 1 < len(self.starts) else len(self.text)
        prefix = "" if index != len(self.text) or self.text.endswith("\n") or not self.text else "\n"
        self.edits.append((index, index, prefix + "\n".join(new_lines) + "\n"))

    def replace_span(self, start: int, end: int, new: str) -> None:
        self.edits.append((start, end, new))

    def result(self) -> str:
        edits = sorted(self.edits, key=lambda e: (e[0], e[1]))
        for before, after in zip(edits, edits[1:]):
            if after[0] < before[1] or (after[0] == before[0] and before[0] != before[1] and after[0] != after[1]):
                raise NotPlaced(f"{self.path.name}: two edits overlap (characters {before[0]}-{before[1]} and {after[0]}-{after[1]}); a person must migrate it")
        text = self.text
        for start, end, new in sorted(self.edits, key=lambda e: (e[0], e[1]), reverse=True):
            text = text[:start] + new + text[end:]
        return text


def pairs(node) -> List[Tuple[yaml.Node, yaml.Node]]:
    return list(node.value) if isinstance(node, yaml.MappingNode) else []


def find(node, key: str) -> Optional[Tuple[yaml.Node, yaml.Node]]:
    for k, v in pairs(node):
        if isinstance(k, yaml.ScalarNode) and k.value == key:
            return k, v
    return None


def is_include(node) -> bool:
    return isinstance(node, yaml.ScalarNode) and node.tag == "!include"


def scalar(node) -> Optional[str]:
    return node.value if isinstance(node, yaml.ScalarNode) and node.tag != "!include" else None


def quote(text: str) -> str:
    """A text as a YAML double-quoted scalar (JSON strings are valid YAML)."""
    return json.dumps(text, ensure_ascii=False)


def name_text(name: str) -> str:
    """An id as it must be written so that YAML reads it back as the same text: as it is, or in quotes when YAML would read a number or a word (2024, on)."""
    try:
        if yaml.safe_load(name) == name:
            return name
    except yaml.YAMLError:
        pass
    return quote(name)


STR_TAG = "tag:yaml.org,2002:str"


def word_problem(what: str, node) -> Optional[str]:
    """One plain line when an id is read by YAML as a number or a word (2024, on, yes), not as text; None when it is text."""
    if isinstance(node, yaml.ScalarNode) and node.tag != STR_TAG:
        return (f"{what} {node.value} is read by YAML as a number or a word (true/false), not as text: rename it so that it starts with a letter and is not one "
                f"of the words on, off, yes, no, true, false (or write it in quotes, '{node.value}', everywhere it is used), then run again; nothing was written")
    return None


def plain(node) -> Any:
    """A node as plain Python data (an !include is its path text)."""
    if isinstance(node, yaml.ScalarNode):
        return node.value if node.tag == "!include" else yaml.safe_load(node.value) if node.style is None else node.value
    if isinstance(node, yaml.SequenceNode):
        return [plain(n) for n in node.value]
    if isinstance(node, yaml.MappingNode):
        return {plain(k): plain(v) for k, v in node.value}
    return None


def without_comment_keys(step: Any) -> Any:
    if isinstance(step, dict):
        return {k: without_comment_keys(v) for k, v in step.items() if k not in STEP_COMMENT_KEYS}
    return step


# -- a tier of the old form ----------------------------------------------------------------------------------------------

@dataclass
class OldTier:
    """`tier2` or `tier3` as the form before `from:` wrote it: a mapping of `steps` (and `data_engine`), written in the file or included."""
    doc: Doc                         # the file that holds the mapping
    key: yaml.Node                   # the key node (in the file that writes `tier2:`)
    value: yaml.Node                 # the value node there (the mapping, or the include scalar)
    owner: Doc                       # the file that holds the key
    body: yaml.Node                  # the mapping of steps / data_engine
    include: Optional[str] = None    # the include path text when the tier is a file
    steps: Optional[yaml.Node] = None

    @property
    def count(self) -> int:
        return len(self.steps.value) if isinstance(self.steps, yaml.SequenceNode) else 0


class Recipe:
    """A recipe file and the fragments the migration touches (tier files, plot files)."""

    def __init__(self, path: Path):
        self.path = Path(path)
        self.docs: Dict[Path, Doc] = {}
        self.sha: Dict[Path, str] = {}                           # the sha256 of the bytes of every file read: a write later checks the file is still this
        self.crlf: set = set()                                   # the files written with Windows line ends: written back the same way
        self.main = self.load(self.path)
        if self.main.root is None or not isinstance(self.main.root, yaml.MappingNode):
            raise NotPlaced("the file is not a recipe (no mapping at the top)")

    def load(self, path: Path) -> Doc:
        path = Path(path)
        if path not in self.docs:
            raw = path.read_bytes()
            self.sha[path] = hashlib.sha256(raw).hexdigest()
            try:
                text = raw.decode("utf-8")
            except UnicodeDecodeError:
                raise NotPlaced(not_utf8_text(path)) from None
            if "\r\n" in text:
                if re.search(r"(?<!\r)\n", text):
                    raise NotPlaced(f"{path.name} mixes Windows and Unix line ends: make them the same first")
                self.crlf.add(path)
                text = text.replace("\r\n", "\n")
            if "\r" in text:
                raise NotPlaced(f"{path.name} holds a lone carriage return: this tool does not place it")
            self.docs[path] = Doc(path, text)
        return self.docs[path]

    def follow(self, doc: Doc, node) -> Tuple[Doc, yaml.Node, Optional[str]]:
        """The document and node an `!include` points to (relative to the recipe's folder, as the loader reads it); the node itself when it is not one."""
        if not is_include(node):
            return doc, node, None
        target = self.path.parent / node.value
        if not target.is_file():
            raise NotPlaced(f"the include {node.value} was not found")
        other = self.load(target)
        if other.root is None:
            raise NotPlaced(f"the include {node.value} is empty")
        return other, other.root, node.value

    def old_tier(self, doc: Doc, key: yaml.Node, value: yaml.Node) -> Optional[OldTier]:
        """The tier written in the old form, or None when it is already the new form (a mapping of named places) or empty of both."""
        target_doc, body, include = self.follow(doc, value)
        if not isinstance(body, yaml.MappingNode):
            raise NotPlaced(f"{scalar(key)} is neither a mapping nor an include of one")
        names = {k.value for k, _ in body.value if isinstance(k, yaml.ScalarNode)}
        if names and not (names <= TIER_KEYS):
            return None                                          # the new form: named places
        steps_pair = find(body, "steps")
        return OldTier(doc=target_doc, key=key, value=value, owner=doc, body=body, include=include, steps=steps_pair[1] if steps_pair else None)


# -- the mapping ---------------------------------------------------------------------------------------------------------

def indent_of(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def shift(lines: List[str], by: int) -> List[str]:
    return [(" " * by + line) if (line.strip() and by > 0) else (line[-by:] if line.strip() and by < 0 else line) for line in lines]


def step_ranges(doc: Doc, key_line: int, steps: yaml.SequenceNode) -> List[Tuple[int, int]]:
    """For each step of a block list: the lines it owns, comments above it included (a comment line belongs to the step below it)."""
    if steps.flow_style:
        raise NotPlaced("a step list written in flow style cannot be split")
    ranges = []
    previous_end = key_line
    for item in steps.value:
        end = doc.last_line(item)
        start = previous_end + 1
        ranges.append((start, end))
        previous_end = end
    return ranges


# -- the migration ---------------------------------------------------------------------------------------------------------

@dataclass
class Place:
    """A named place to write: what the mapping says about it, and where its steps come from."""
    id: str
    kind: str                          # named_t2 | named_t3
    table: str                         # the table it sits in (the new id after a merge)
    source_from: str                   # its `from:`
    ui_label: str
    why: Optional[str]
    take: dict                         # {tier2_of: <table>} or {plot: <plot id>, steps: [1-based indexes]}
    same_as: Optional[dict] = None


@dataclass
class TableInfo:
    id: str
    section: str
    key: yaml.Node
    node: yaml.MappingNode
    tier2: Optional[OldTier] = None
    tier2_pair: Optional[Tuple[yaml.Node, yaml.Node]] = None      # the pair as written, old or new form
    tier3_pair: Optional[Tuple[yaml.Node, yaml.Node]] = None


@dataclass
class PlotInfo:
    id: str
    doc: Doc                           # the file that holds the plot's keys
    node: yaml.MappingNode
    tier3: Optional[OldTier] = None
    tier3_pair: Optional[Tuple[yaml.Node, yaml.Node]] = None
    target: Optional[Tuple[yaml.Node, yaml.Node]] = None          # the `target_dataset` pair
    has_from: bool = False


def has_comment(lines: List[str]) -> bool:
    return any(line.strip().startswith("#") or re.search(r"\s#", line) for line in lines)


def comment_lines(lines: List[str]) -> List[str]:
    found = []
    for line in lines:
        stripped = line.strip()
        if stripped.startswith("#"):
            found.append(stripped)
        else:
            match = re.search(r"\s(#.*)$", line)
            if match:
                found.append(match.group(1))
    return found


class Migration:
    def __init__(self, recipe: Recipe, mapping: Optional[dict], old_components: Dict[str, str], replacements: Dict[str, dict], out: Outcome):
        self.rec = recipe
        self.main = recipe.main
        self.mapping = mapping or {}
        self.old_components = old_components
        self.replacements = replacements
        self.out = out
        self.tables: Dict[str, TableInfo] = {}
        self.plots: Dict[str, PlotInfo] = {}
        self.places: Dict[str, Place] = {}
        self.merge_into: Dict[str, str] = {}                      # old join id -> merged id
        self.plot_from: Dict[str, str] = {}
        self.old_form_found = False
        self.replaced_ranges: List[Tuple[Path, int, int]] = []     # old lines (0-based, first and last) whose texts a merge replaces on purpose

    # -- reading the recipe
    def run(self) -> None:
        self.read_tables()
        self.read_plots()
        self.read_mapping()
        self.check_places()
        self.was_placed = False
        if self.already_placed():
            self.was_placed = True
            self.rename_components()           # a second run: the places are written, only a name that is still old is replaced
            return
        self.plan()
        self.write_joins()
        self.write_places()
        self.write_plots()
        self.rename_components()
        self.find_repeats()

    def already_placed(self) -> bool:
        """True when every place of the mapping is already written as a key of the tier 2 or tier 3 of its table (the recipe was migrated before)."""
        if not self.places:
            return False
        for place in self.places.values():
            table = self.tables.get(self.new_table(place.table))
            if table is None:
                return False
            written = set()
            for pair in (table.tier2_pair, table.tier3_pair):
                if pair is not None and isinstance(pair[1], yaml.MappingNode) and self.rec.old_tier(self.main, pair[0], pair[1]) is None:
                    written.update(k.value for k, _ in pair[1].value)
            if place.id not in written:
                return False
        return True

    def read_tables(self) -> None:
        root = self.main.root
        for section in SCHEMA_SECTIONS + ("joins",):
            pair = find(root, section)
            if pair is None or not isinstance(pair[1], yaml.MappingNode):
                continue
            for key, node in pairs(pair[1]):
                problem = word_problem("the join id" if section == "joins" else "the table id", key)
                if problem:
                    raise NotPlaced(problem)
                self.add_table(section, key, node)
        meta = find(root, "metadata_schema")
        if meta is not None and isinstance(meta[1], yaml.MappingNode):
            self.add_table("metadata_schema", meta[0], meta[1], table_id="metadata_schema")

    def add_table(self, section: str, key: yaml.Node, node: yaml.Node, table_id: Optional[str] = None) -> None:
        if not isinstance(node, yaml.MappingNode):
            raise NotPlaced(f"the table {key.value} is not a mapping written in the recipe file")
        info = TableInfo(id=table_id or key.value, section=section, key=key, node=node)
        pair2, pair3 = find(node, "tier2"), find(node, "tier3")
        if node.flow_style and (section == "joins" or pair2 is not None or pair3 is not None or find(node, "ingredients") is not None):
            raise NotPlaced(f"the table {info.id} is written in flow style ({{...}}): write it in block style first, this tool edits lines")
        if pair2 is not None:
            info.tier2_pair = pair2
            info.tier2 = self.rec.old_tier(self.main, pair2[0], pair2[1])
        if pair3 is not None:
            info.tier3_pair = pair3
            if self.rec.old_tier(self.main, pair3[0], pair3[1]) is not None:
                raise NotPlaced(f"the table {info.id} holds a tier3 in the old form; the form before `from:` had no tier 3 of a table")
        self.tables[info.id] = info

    def read_plots(self) -> None:
        groups = find(self.main.root, "analysis_groups")
        if groups is None or not isinstance(groups[1], yaml.MappingNode):
            return
        for _, group in pairs(groups[1]):
            plots = find(group, "plots") if isinstance(group, yaml.MappingNode) else None
            if plots is None or not isinstance(plots[1], yaml.MappingNode):
                continue
            for key, value in pairs(plots[1]):
                if key.tag != STR_TAG:
                    raise NotPlaced(f"the plot id {key.value} is read by YAML as a number or a word, not as text, so no id of the recipe can be matched to it (and the recipe check "
                                    f"refuses an id that does not start with a letter): rename it, or write it in quotes ('{key.value}') if you want to keep it")
                doc, node, _ = self.rec.follow(self.main, value)
                if not isinstance(node, yaml.MappingNode):
                    raise NotPlaced(f"the plot {key.value} is not a mapping")
                info = PlotInfo(id=key.value, doc=doc, node=node)
                for banned in ("steps", "reads"):
                    if find(node, banned) is not None:
                        raise NotPlaced(f"the plot {key.value} writes `{banned}`, which this tool does not place")
                info.target = find(node, "target_dataset")
                info.has_from = find(node, "from") is not None
                if info.target is not None and info.has_from:
                    raise NotPlaced(f"the plot {key.value} writes both target_dataset and from")
                pair3 = find(node, "tier3")
                if pair3 is not None:
                    if node.flow_style:
                        raise NotPlaced(f"the plot {key.value} is written in flow style ({{...}}) and holds a tier3: write it in block style first")
                    info.tier3_pair = pair3
                    info.tier3 = self.rec.old_tier(doc, pair3[0], pair3[1])
                self.plots[key.value] = info

    def read_mapping(self) -> None:
        self.merged_away = set()
        for merge in self.mapping.get("join_merges") or []:
            if len(merge["tables"]) != 2:
                raise NotPlaced("the mapping merges more or fewer than two joins in one entry; this tool merges two")
            for old in merge["tables"]:
                self.merge_into[old] = merge["into"]
            self.merged_away.add(merge["tables"][1])
        self.check_mapping_shape()
        for pid, entry in (self.mapping.get("places") or {}).items():
            if "why" in entry and (entry["why"] is None or not str(entry["why"]).strip()):
                raise NotPlaced(f"place {pid}: `why:` is empty; write the reason or delete the line")
            self.places[pid] = Place(id=pid, kind=entry["kind"], table=entry["table"], source_from=entry["from"], ui_label=entry["ui_label"],
                                     why=entry.get("why"), take=entry.get("take") or {}, same_as=entry.get("same_as"))

    def check_mapping_shape(self) -> None:
        """What a mistyped mapping can be refused for before it is read as places: an unknown key, an id that YAML read as a number or a word, a missing key."""
        for key in self.mapping:
            if key not in ("join_merges", "places", "plots"):
                raise NotPlaced(f"the mapping entry of this recipe holds `{key}`, which is none of join_merges, places, plots (a typing mistake?)")
        def text(value: Any, what: str) -> None:
            if not isinstance(value, str):
                raise NotPlaced(f"{what} is read as {value!r} ({type(value).__name__}), not as text: write it in quotes, for example '{value}'")
        places = self.mapping.get("places") or {}
        plots = self.mapping.get("plots") or {}
        if not isinstance(places, dict) or not isinstance(plots, dict):
            raise NotPlaced("`places` and `plots` of the mapping must be mappings")
        for pid, entry in places.items():
            text(pid, "a place id of the mapping")
            if not isinstance(entry, dict):
                raise NotPlaced(f"place {pid}: the entry is not a mapping")
            for need in ("kind", "table", "ui_label", "from"):
                if need not in entry:
                    raise NotPlaced(f"place {pid}: `{need}` is missing")
            for field_name in ("kind", "table", "from", "ui_label"):
                text(entry[field_name], f"place {pid}: `{field_name}`")
            take = entry.get("take") or {}
            if "plot" in take:
                text(take["plot"], f"place {pid}: `take.plot`")
            if "tier2_of" in take:
                text(take["tier2_of"], f"place {pid}: `take.tier2_of`")
                if take["tier2_of"] not in self.tables:
                    raise NotPlaced(f"place {pid}: take.tier2_of {take['tier2_of']!r} is not a table of the recipe (tables: {sorted(self.tables)})")
            same = entry.get("same_as")
            for item in (same if isinstance(same, list) else [same] if same else []):
                text(item.get("plot"), f"place {pid}: `same_as.plot`")
        for pid, entry in plots.items():
            text(pid, "a plot id under `plots` of the mapping")
            if pid not in self.plots:
                raise NotPlaced(f"the mapping names plot {pid!r}, which the recipe does not hold (plots: {sorted(self.plots)})")
            if not isinstance(entry, dict) or "from" not in entry:
                raise NotPlaced(f"plot {pid} of the mapping needs `from:`")
            text(entry["from"], f"plot {pid}: `from`")
        for merge in self.mapping.get("join_merges") or []:
            for old in merge.get("tables", []):
                text(old, "a table of join_merges")

    def check_places(self) -> None:
        """What the mapping alone can be refused for: a name that is also a table, a `from:` that breaks D-1450 or D-1470 (a named T3 reads a named T2 of
        its own table and never skips it; a named T2 reads its own table, answer 264), a kind that does not fit the steps it takes."""
        table_ids = {self.new_table(t) for t in self.tables}
        t2_of_table = {p.table for p in self.places.values() if p.kind == "named_t2" and "tier2_of" in p.take}
        for place in self.places.values():
            if place.kind not in ("named_t2", "named_t3"):
                raise NotPlaced(f"place {place.id}: kind {place.kind!r} is neither named_t2 nor named_t3")
            if place.id in table_ids:
                raise NotPlaced(f"place {place.id} has the name of a table of the recipe: one name space per recipe (D-1463); give the place another name")
            if place.table not in table_ids:
                raise NotPlaced(f"place {place.id} sits in {place.table!r}, which is not a table of the recipe (after the merges)")
            if place.kind == "named_t2" and place.source_from != place.table:
                raise NotPlaced(f"place {place.id}: a named T2 reads its own table ({place.table}), the mapping says {place.source_from!r} (answer 264)")
            if place.kind == "named_t3":
                source = self.places.get(place.source_from)
                if source is None or source.kind != "named_t2" or source.table != place.table:
                    raise NotPlaced(f"place {place.id}: a named T3 reads a named T2 of its own table ({place.table}); {place.source_from!r} is not one (D-1470)")
            if "plot" in place.take:
                if place.kind == "named_t2" and place.table in t2_of_table:
                    raise NotPlaced(f"place {place.id}: the table {place.table} has a tier 2, so the own steps of a plot go into a named T3, not a named T2 (D-1450)")
                if place.kind == "named_t3" and place.table not in t2_of_table and not any(
                        q.kind == "named_t2" and q.table == place.table for q in self.places.values()):
                    raise NotPlaced(f"place {place.id}: a named T3 needs a named T2 in table {place.table}")

    # -- the plan: which place takes which steps, and what each plot reads
    def new_table(self, table_id: str) -> str:
        return self.merge_into.get(table_id, table_id)

    def old_steps(self, plot_id: str) -> List[Any]:
        tier = self.plots[plot_id].tier3
        return [without_comment_keys(plain(n)) for n in tier.steps.value] if tier and isinstance(tier.steps, yaml.SequenceNode) else []

    def step_texts(self, plot_id: str, chosen: Optional[List[int]] = None) -> List[Any]:
        """The texts a person wrote in the own steps of a plot (the `comment:` of each step and every `#` comment), for the steps `chosen` (1-based; None: all,
        with the comments of the whole tier). Two plots share one place only when these are the same too: else a text of one would be lost (D-1615)."""
        tier = self.plots[plot_id].tier3
        if tier is None or not isinstance(tier.steps, yaml.SequenceNode):
            return []
        doc = tier.doc
        steps = tier.steps.value
        indexes = chosen or list(range(1, len(steps) + 1))
        texts: List[Any] = [[plain(n).get(k) if isinstance(plain(n), dict) else None for k in sorted(STEP_COMMENT_KEYS)] for n in (steps[i - 1] for i in indexes)]
        if chosen is None or sorted(chosen) == list(range(1, len(steps) + 1)) or tier.steps.flow_style:
            first = 0 if tier.include is not None else tier.key.start_mark.line
            last = len(doc.starts) - 1 if tier.include is not None else doc.last_line(tier.body)
            texts.append(comment_lines(doc.lines(first, last)))
        else:
            ranges = step_ranges(doc, find(tier.body, "steps")[0].start_mark.line, tier.steps)
            texts += [comment_lines(doc.lines(*ranges[i - 1])) for i in indexes]
        return texts

    def plan(self) -> None:
        missing: List[str] = []
        tier2_place: Dict[str, str] = {}                           # old table id -> the place that takes its tier 2
        for place in self.places.values():
            if "tier2_of" in place.take:
                tier2_place[place.take["tier2_of"]] = place.id
        for tid, table in self.tables.items():
            if table.tier2 is not None and table.tier2.count and tid not in tier2_place:
                missing.append(f"the tier 2 of table {tid} ({table.tier2.count} steps) needs a name: write a named T2 for it in the mapping (take: {{tier2_of: {tid}}})")
        covered: Dict[str, List[int]] = {}
        for place in self.places.values():
            if "plot" in place.take:
                plot = place.take["plot"]
                if plot not in self.plots or self.plots[plot].tier3 is None:
                    raise NotPlaced(f"the mapping takes steps of plot {plot} for {place.id}, and the recipe has no such tier 3")
                count = self.plots[plot].tier3.count
                chosen = place.take.get("steps") or list(range(1, count + 1))
                if any(not 1 <= i <= count for i in chosen):
                    raise NotPlaced(f"{place.id} takes steps {chosen} of plot {plot}, which has {count}")
                covered.setdefault(plot, []).extend(chosen)
                for same in (place.same_as if isinstance(place.same_as, list) else [place.same_as] if place.same_as else []):
                    other = same["plot"]
                    other_chosen = same.get("steps") or []
                    if other not in self.plots or self.plots[other].tier3 is None or not all(1 <= i <= self.plots[other].tier3.count for i in other_chosen):
                        raise NotPlaced(f"{place.id}: same_as names plot {other} with steps {other_chosen}, which the recipe does not hold")
                    mine = [self.old_steps(plot)[i - 1] for i in chosen]
                    theirs = [self.old_steps(other)[i - 1] for i in other_chosen]
                    if mine != theirs:
                        raise NotPlaced(f"{place.id} writes once steps that plots {plot} and {other} hold, and they are not the same (the move of D-1469 is not allowed)")
                    if self.step_texts(plot, place.take.get("steps")) != self.step_texts(other, other_chosen or None):
                        raise NotPlaced(f"{place.id} writes once steps that plots {plot} and {other} hold: the steps are the same, their texts (comments) are not, "
                                        f"so one of the texts would be lost. Give each plot its own place in the mapping, with its own texts (D-1615); a new "
                                        f"starter mapping (--write-mapping) does this")
                    covered.setdefault(other, []).extend(other_chosen)
        for plot_id, plot in self.plots.items():
            if plot.tier3 is not None and plot.tier3.count:
                got = sorted(covered.get(plot_id, []))
                if got != list(range(1, plot.tier3.count + 1)):
                    table = plot.target[1].value if plot.target else "?"
                    kind = "named T3" if self.tables.get(table) and self.tables[table].tier2 is not None and self.tables[table].tier2.count else "named T2"
                    missing.append(f"plot {plot_id}: its own steps ({plot.tier3.count}) need a name: write a {kind} of table {table} for them in the mapping (take: {{plot: {plot_id}}})")
        if missing:
            self.out.unnamed = missing
            raise NotPlaced("; ".join(missing))
        # what each plot reads
        for plot_id, plot in self.plots.items():
            if plot.target is None:
                continue
            table = plot.target[1].value
            if table not in self.tables:
                raise NotPlaced(f"plot {plot_id} reads {table!r}, which is not a table of the recipe")
            mapped = ((self.mapping.get("plots") or {}).get(plot_id) or {}).get("from")
            if plot.tier3 is not None and plot.tier3.count:
                if mapped is None:
                    raise NotPlaced(f"plot {plot_id} holds steps: the mapping must say which place it reads (plots: {plot_id}: {{from: ...}})")
                derived = mapped
            elif self.tables[table].tier2 is not None and self.tables[table].tier2.count:
                derived = tier2_place[table]
            else:
                derived = self.new_table(table)
            if mapped is not None and mapped != derived:
                raise NotPlaced(f"plot {plot_id}: the mapping says it reads {mapped}, the rule (D-1450) says {derived}")
            self.plot_from[plot_id] = derived
        self.tier2_place = tier2_place

    # -- writing the joined tables
    def write_joins(self) -> None:
        doc = self.main
        merges = {m["into"]: m for m in (self.mapping.get("join_merges") or [])}
        for tid, table in self.tables.items():
            if table.section != "joins" or tid in self.merged_away:
                continue
            pair = find(table.node, "ingredients")
            if pair is not None:
                names = []
                for item in pair[1].value if isinstance(pair[1], yaml.SequenceNode) else []:
                    got = plain(item)
                    if isinstance(got, dict) and set(got) == {"dataset_id"}:
                        names.append(str(got["dataset_id"]))
                    else:
                        raise NotPlaced(f"the joined table {tid} writes an ingredient this tool does not place: {got!r}")
                first, last = doc.pair_lines(pair[0], pair[1])
                indent = " " * pair[0].start_mark.column
                comments = comment_lines(doc.lines(first, last))
                doc.replace_lines(first, last, [indent + c for c in comments] + [f"{indent}from: [{', '.join(name_text(n) for n in names)}]"])
                self.out.notes.append(f"{tid}: ingredients -> from: [{', '.join(names)}]")
        for into, merge in merges.items():
            self.merge_joins(into, merge)

    def merge_joins(self, into: str, merge: dict) -> None:
        a_id, b_id = merge["tables"]
        a, b = self.tables.get(a_id), self.tables.get(b_id)
        if a is None or b is None or a.section != "joins" or b.section != "joins":
            raise NotPlaced(f"the mapping merges {a_id} and {b_id}, and they are not both joined tables of the recipe")
        doc = self.main
        first_b, last_b = doc.pair_lines(b.key, b.node)
        self.replaced_ranges.append((doc.path, first_b, last_b))                  # the merged-away table is removed with all its texts
        for key_name in ("ui_label", "description", "why"):
            pair_a = find(a.node, key_name)
            if pair_a is not None and merge.get(key_name) is not None:
                self.replaced_ranges.append((doc.path, *doc.pair_lines(*pair_a)))   # the text the mapping replaces
        for what in ("ingredients", "tier1"):
            pa, pb = find(a.node, what), find(b.node, what)
            if pa is None or pb is None:
                raise NotPlaced(f"{a_id} and {b_id} are not merged: `{what}` is missing in one of them")
            ca = plain(self.rec.follow(doc, pa[1])[1])
            cb = plain(self.rec.follow(doc, pb[1])[1])
            if ca != cb:
                raise NotPlaced(f"{a_id} and {b_id} are not merged: their `{what}` differ (D-1462: merge only when nothing says the repeat is wanted)")
        own = {"ui_label", "description", "labels", "tier2", "tier1", "ingredients", "from"}
        for key, value in pairs(a.node):
            if key.value not in own and find(b.node, key.value) is None:
                raise NotPlaced(f"{a_id} and {b_id} are not merged: `{key.value}` is written in one only")
        for key, value in pairs(b.node):
            if key.value not in own:
                other = find(a.node, key.value)
                if other is None or plain(other[1]) != plain(value):
                    raise NotPlaced(f"{a_id} and {b_id} are not merged: `{key.value}` differs")
        # the key, ui_label, description, why of the merged table
        indent = " " * a.node.start_mark.column
        doc.replace_span(a.key.start_mark.index, a.key.end_mark.index, name_text(into))
        for key_name, text in (("ui_label", merge["ui_label"]), ("description", merge.get("description"))):
            pair = find(a.node, key_name)
            if text is None:
                continue
            if pair is not None:
                first, last = doc.pair_lines(*pair)
                doc.replace_lines(first, last, [f"{indent}{key_name}: {quote(text)}"])
            else:
                raise NotPlaced(f"{a_id} writes no {key_name}; the merged table needs one")
        if merge.get("why"):
            pair = find(a.node, "ui_label")
            doc.insert_after_line(doc.pair_lines(*pair)[1], [f"{indent}why: {quote(merge['why'])}"])
        # labels: the union
        la, lb = find(a.node, "labels"), find(b.node, "labels")
        if la is not None or lb is not None:
            merged: Dict[str, Any] = {}
            for pair in (la, lb):
                if pair is None:
                    continue
                if has_comment(doc.lines(*doc.pair_lines(*pair))):
                    raise NotPlaced(f"{a_id} and {b_id} are not merged: a comment sits in `labels`, which cannot be merged without losing it")
                for k, v in plain(pair[1]).items():
                    if k in merged and merged[k] != v:
                        raise NotPlaced(f"{a_id} and {b_id} are not merged: the label of {k} differs")
                    merged[k] = v
            if la is not None:
                first, last = doc.pair_lines(*la)
                body = yaml.safe_dump(merged, default_flow_style=False, allow_unicode=True, sort_keys=False).rstrip("\n").split("\n")
                doc.replace_lines(first, last, [f"{indent}labels:"] + [f"{indent}  {line}" for line in body])
            else:
                raise NotPlaced(f"{b_id} writes labels and {a_id} none: merge them by hand")
        # the second table is removed, with its pair
        first, last = doc.pair_lines(b.key, b.node)
        last_blank = last + 1 if last + 1 < len(doc.starts) - 1 and not doc.line_text(last + 1).strip() else last
        doc.replace_lines(first, last_blank, [])
        self.out.notes.append(f"{a_id} and {b_id} merged into {into} (same from, same tier 1; D-1462, D-1464)")

    # -- writing the named places
    def places_of(self, table_id: str, kind: str) -> List[Place]:
        return [p for p in self.places.values() if p.table == self.new_table(table_id) and p.kind == kind]

    def source_lines(self, place: Place, entry_col: int) -> Tuple[List[str], Optional[str]]:
        """The lines of a place's steps (and data_engine), at `entry_col`; or the include path when the whole tier is a file."""
        if "tier2_of" in place.take:
            tier = self.tables[place.take["tier2_of"]].tier2
            if tier.include is not None:
                return [], tier.include
            doc, body = tier.doc, tier.body
            if body.flow_style:
                lines = []
                for k, v in pairs(body):
                    lines.append(f"{' ' * entry_col}{k.value}: {doc.text[v.start_mark.index:v.end_mark.index]}")
                return lines, None
            first = tier.key.start_mark.line + 1
            last = doc.last_line(body)
            return shift(doc.lines(first, last), entry_col - body.start_mark.column), None
        plot = self.plots[place.take["plot"]]
        tier = plot.tier3
        doc = tier.doc
        chosen = place.take.get("steps")
        body_pairs = dict((k.value, (k, v)) for k, v in pairs(tier.body))
        steps_key, steps_node = body_pairs["steps"]
        everything = chosen is None or sorted(chosen) == list(range(1, tier.count + 1))
        lines: List[str] = []
        for name, (k, v) in body_pairs.items():
            if name != "steps":
                if not everything:
                    raise NotPlaced(f"plot {plot.id}: the tier 3 has `{name}` besides the steps; it cannot be split by this tool")
                first, last = doc.pair_lines(k, v)
                lines += shift(doc.lines(first, last), entry_col - k.start_mark.column)
        if everything and steps_node.flow_style:
            lines.insert(0, f"{' ' * entry_col}steps: {doc.text[steps_node.start_mark.index:steps_node.end_mark.index]}")
            return lines, None
        key_line = steps_key.start_mark.line
        ranges = step_ranges(doc, key_line, steps_node)
        lines.append(f"{' ' * entry_col}steps:")
        for index in (chosen if chosen else range(1, tier.count + 1)):
            first, last = ranges[index - 1]
            lines += shift(doc.lines(first, last), entry_col - steps_key.start_mark.column)
        return lines, None

    def place_text(self, place: Place, place_col: int) -> List[str]:
        pad = " " * place_col
        entry = place_col + 2
        epad = " " * entry
        lines, include = self.source_lines(place, entry)
        head = [f"{epad}ui_label: {quote(place.ui_label)}"]
        if place.why:
            head.append(f"{epad}why: {quote(place.why)}")
        head.append(f"{epad}from: {name_text(place.source_from)}")
        if include is not None:
            return [f"{pad}{name_text(place.id)}: !include {include_text(self.main, self.tables[place.take['tier2_of']].tier2)}"]
        return [f"{pad}{name_text(place.id)}:"] + head + lines

    def write_places(self) -> None:
        doc = self.main
        included_once: Dict[str, str] = {}
        for tid, table in self.tables.items():
            if tid in self.merged_away:
                continue                                           # its block is removed; its tier 2 is written under the merged table
            new_id = self.new_table(tid)
            t2 = self.places_of(tid, "named_t2")
            t3 = self.places_of(tid, "named_t3")
            old_pair = table.tier2_pair
            old_tier = table.tier2
            if old_tier is None and old_pair is not None and (t2 or t3):
                raise NotPlaced(f"the table {tid} already writes named places, and the mapping adds more")
            col = table.node.start_mark.column
            lines: List[str] = []
            if t2:
                lines.append(" " * col + "tier2:")
                for place in t2:
                    lines += self.place_text(place, col + 2)
                    self.out.notes.append(f"{new_id}: named T2 {place.id} ({place.take})")
            if t3:
                lines.append(" " * col + "tier3:")
                for place in t3:
                    lines += self.place_text(place, col + 2)
                    self.out.notes.append(f"{new_id}: named T3 {place.id} ({place.take})")
            for place in t2:
                if "tier2_of" in place.take:
                    tier = self.tables[place.take["tier2_of"]].tier2
                    if tier.include is not None:
                        if tier.include in included_once:
                            raise NotPlaced(f"the tier file {tier.include} is included by {included_once[tier.include]} and {tid}: it would need two different from: lines")
                        included_once[tier.include] = tid
                        self.header_of_include(place, tier)
            if old_tier is not None:
                first, last = doc.pair_lines(*old_pair)
                doc.replace_lines(first, last, lines)
            elif lines:
                last = doc.last_line(table.node)
                doc.insert_after_line(last, lines)

    def header_of_include(self, place: Place, tier: OldTier) -> None:
        """A tier file holds the WHOLE named entry now: ui_label, why and from go above its first key."""
        doc = tier.doc
        first_pair = pairs(tier.body)[0][0]
        header = [f"ui_label: {quote(place.ui_label)}"]
        if place.why:
            header.append(f"why: {quote(place.why)}")
        header.append(f"from: {name_text(place.source_from)}")
        doc.insert_before_line(first_pair.start_mark.line, header)

    # -- writing the plots
    def write_plots(self) -> None:
        done: Dict[Path, str] = {}
        for plot_id, plot in self.plots.items():
            if plot.target is None and plot.tier3 is None:
                continue
            new_from = self.plot_from.get(plot_id)
            if plot.doc.path in done and plot.doc is not self.main:
                if done[plot.doc.path] != new_from:
                    raise NotPlaced(f"the plot file {plot.doc.path.name} is shared by two plots that read {done[plot.doc.path]} and {new_from}")
                continue
            if plot.doc is not self.main:
                done[plot.doc.path] = new_from
            doc = plot.doc
            if plot.target is not None:
                key, value = plot.target
                doc.replace_span(key.start_mark.index, key.end_mark.index, "from")
                doc.replace_span(value.start_mark.index, value.end_mark.index, name_text(new_from))
            if plot.tier3_pair is not None:
                first, last = doc.pair_lines(*plot.tier3_pair)
                doc.replace_lines(first, last, [])
            self.out.notes.append(f"plot {plot_id}: target_dataset -> from: {new_from}")

    # -- the names of the components
    def rename_components(self) -> None:
        for plot in self.plots.values():
            self.rename_in(plot.doc, plot.node)
        defaults = find(self.main.root, "plot_defaults")
        if defaults is not None and isinstance(defaults[1], yaml.MappingNode):
            self.rename_in(self.main, defaults[1])

    def rename_in(self, doc: Doc, node: yaml.MappingNode) -> None:
        if getattr(doc, "_renamed", None) is node:
            return
        doc._renamed = node
        theme = find(node, "theme")
        if theme is not None and scalar(theme[1]) in self.old_components:
            self.rename_scalar(doc, theme[1])
        layers = find(node, "layers")
        if layers is not None and isinstance(layers[1], yaml.SequenceNode):
            for item in layers[1].value:
                name = find(item, "name") if isinstance(item, yaml.MappingNode) else None
                if name is not None and scalar(name[1]) in self.old_components:
                    old = scalar(name[1])
                    self.rename_scalar(doc, name[1])
                    extra = self.replacements.get(old)
                    if extra:
                        self.write_arguments(doc, item, extra)

    def rename_scalar(self, doc: Doc, node: yaml.ScalarNode) -> None:
        old = node.value
        new = self.old_components[old]
        written = doc.text[node.start_mark.index:node.end_mark.index]
        doc.replace_span(node.start_mark.index, node.end_mark.index, written.replace(old, new, 1))
        self.out.notes.append(f"{doc.path.name}: component {old} -> {new}")

    def write_arguments(self, doc: Doc, item: yaml.MappingNode, extra: dict) -> None:
        """The arguments that keep the picture where a component is replaced by another with other defaults (D-0211, D-0254): written, never left to a default."""
        params = find(item, "params")
        pad = " " * item.start_mark.column
        if params is None:
            doc.insert_after_line(doc.last_line(item), [f"{pad}params: {json.dumps(extra, ensure_ascii=False)}"])
        elif isinstance(params[1], yaml.MappingNode) and not params[1].value:
            first, last = doc.pair_lines(*params)
            doc.replace_lines(first, last, [f"{pad}params: {json.dumps(extra, ensure_ascii=False)}"])
        elif isinstance(params[1], yaml.MappingNode) and not params[1].flow_style:
            have = {k.value for k, _ in params[1].value}
            ppad = " " * params[1].start_mark.column
            new = [f"{ppad}{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in extra.items() if k not in have]
            if new:
                doc.insert_after_line(doc.last_line(params[1]), new)
        else:
            raise NotPlaced("a layer writes its params in a form this tool does not extend")

    # -- repeats
    def find_repeats(self) -> None:
        names = list(self.tables)
        for i, a in enumerate(names):
            for b in names[i + 1:]:
                ta, tb = self.tables[a], self.tables[b]
                if ta.section == "joins" and tb.section == "joins":
                    ia, ib = find(ta.node, "ingredients"), find(tb.node, "ingredients")
                    if ia and ib and plain(ia[1]) == plain(ib[1]) and self.new_table(a) != self.new_table(b) or (ia and ib and plain(ia[1]) == plain(ib[1]) and a not in self.merge_into):
                        self.out.repeats.append(f"joins {a} and {b} read the same tables ({[x['dataset_id'] for x in plain(ia[1])]})"
                                                + (" and are merged by the mapping" if self.new_table(a) == self.new_table(b) and a != self.new_table(a) else " and stay two tables"))
        steps_of: List[Tuple[str, int, Any]] = []
        for place in self.places.values():
            if "plot" in place.take and not place.same_as:
                plot = place.take["plot"]
                chosen = place.take.get("steps") or range(1, self.plots[plot].tier3.count + 1)
                for i in chosen:
                    steps_of.append((place.id, i, self.old_steps(plot)[i - 1]))
        for i, (pa, ia, sa) in enumerate(steps_of):
            for pb, ib, sb in steps_of[i + 1:]:
                if pa != pb and sa == sb and self.places[pa].table == self.places[pb].table:
                    self.out.repeats.append(f"step {ia} of {pa} and step {ib} of {pb} are the same step, written twice (D-1428)")


def include_text(doc: Doc, tier: OldTier) -> str:
    """The include path as the file wrote it (with its quotes)."""
    text = doc.text[tier.value.start_mark.index:tier.value.end_mark.index].strip()
    return text[len("!include"):].strip() if text.startswith("!include") else text


COMMENT_FREE_KEYS = {"layers", "theme", "target_dataset", "tier3", "from"}


def loaded_with_includes(main: Path, texts: Dict[Path, str]) -> Any:
    """The recipe as data, the `!include` files read from `texts` (the text a file will have) and else from disk; an include is relative to the recipe's folder."""
    class Loader(yaml.SafeLoader):
        pass

    def include(loader, node):
        target = main.parent / loader.construct_scalar(node)
        text = texts.get(target)
        if text is None:
            try:
                text = target.read_bytes().decode("utf-8").replace("\r\n", "\n")
            except UnicodeDecodeError:
                raise NotPlaced(not_utf8_text(target)) from None
        return yaml.load(text, Loader=Loader)

    Loader.add_constructor("!include", include)
    return yaml.load(texts[main], Loader=Loader)


def table_nodes(data: dict) -> Dict[str, Tuple[str, dict]]:
    found: Dict[str, Tuple[str, dict]] = {}
    for section in SCHEMA_SECTIONS + ("joins",):
        for tid, node in (data.get(section) or {}).items():
            found[tid] = (section, node or {})
    if isinstance(data.get("metadata_schema"), dict):
        found["metadata_schema"] = ("metadata_schema", data["metadata_schema"])
    return found


def plot_nodes(data: dict) -> Dict[str, Tuple[str, dict]]:
    found: Dict[str, Tuple[str, dict]] = {}
    for gid, group in (data.get("analysis_groups") or {}).items():
        for pid, plot in ((group or {}).get("plots") or {}).items():
            found[pid] = (gid, plot or {})
    return found


PROSE_KEYS = ("description", "why", "comment", "ui_label", "meaning", "label", "note", "notes", "title")
PROSE_TREES = ("info", "labels")


def prose_of(root: Optional[yaml.Node]) -> List[Tuple[int, str]]:
    """Every text a recipe maker wrote as words: the value of a prose key (description, why, comment, ui_label, meaning, ...) and every value under `info` and
    `labels`; (line, text), the line 0-based."""
    found: List[Tuple[int, str]] = []
    def walk(node, inside: bool) -> None:
        if isinstance(node, yaml.MappingNode):
            for key, value in node.value:
                name = key.value if isinstance(key, yaml.ScalarNode) else None
                walk(value, inside or name in PROSE_TREES or False)
                if name in PROSE_KEYS and isinstance(value, yaml.ScalarNode) and value.tag == "tag:yaml.org,2002:str" and value.value.strip():
                    found.append((value.start_mark.line, value.value))
        elif isinstance(node, yaml.SequenceNode):
            for item in node.value:
                walk(item, inside)
        elif isinstance(node, yaml.ScalarNode) and inside and node.tag == "tag:yaml.org,2002:str" and node.value.strip():
            found.append((node.start_mark.line, node.value))
    walk(root, False)
    return found


def check_prose(rec: Recipe, mig: "Migration", new_texts: Dict[Path, str]) -> None:
    """No text of the old recipe is dropped silently: every one is in the new text, or was replaced by the mapping on purpose and is listed (`Outcome.not_carried`),
    or the recipe is refused naming file, line and text."""
    new_set = set()
    for text in new_texts.values():
        new_set.update(t for _, t in prose_of(yaml.compose(text, Loader=yaml.SafeLoader)))
    refused = []
    for path, doc in rec.docs.items():
        for line, text in prose_of(doc.root):
            if text in new_set:
                continue
            if any(p == path and first <= line <= last for p, first, last in mig.replaced_ranges):
                mig.out.not_carried.append(f"{path.name} line {line + 1}: {text[:100]}")
            else:
                refused.append(f"{path.name} line {line + 1}: {text[:60]}")
    if refused:
        raise NotPlaced("a text would be lost, move it by hand or tell the tool where it belongs: " + "; ".join(refused[:5]))


def verify(rec: Recipe, mig: "Migration", old_texts: Dict[Path, str], new_texts: Dict[Path, str]) -> None:
    """The new text is read again and compared with the plan (D-1428: nothing dropped, nothing invented): the same tables (merged ones once), the same first
    level, the planned places with their `from:` and exactly their steps, every plot present once with its planned `from:`, and every comment still there."""
    main = rec.path
    try:
        old = loaded_with_includes(main, old_texts)
        new = loaded_with_includes(main, new_texts)
    except yaml.YAMLError as exc:
        raise NotPlaced(f"the new text does not parse ({str(exc).splitlines()[0][:100]}); nothing is written") from None
    if not isinstance(new, dict):
        raise NotPlaced("the new text is not a recipe mapping")
    ot, nt = table_nodes(old), table_nodes(new)
    expected = {mig.new_table(t) for t in ot}
    if set(nt) != expected:
        raise NotPlaced(f"the tables of the new text differ from the plan: missing {sorted(expected - set(nt))}, extra {sorted(set(nt) - expected)}")
    for tid, (section, onode) in ot.items():
        if tid in mig.merged_away:
            continue
        nnode = nt[mig.new_table(tid)][1]
        if onode.get("tier1") != nnode.get("tier1"):
            raise NotPlaced(f"table {tid}: the first level changed")
        if section == "joins":
            wanted = []
            for item in onode.get("ingredients") or onode.get("from") or []:
                name = mig.new_table(item["dataset_id"] if isinstance(item, dict) else item)
                if name not in wanted:
                    wanted.append(name)
            if nnode.get("from") != wanted or "ingredients" in nnode:
                raise NotPlaced(f"join {tid}: its `from:` is {nnode.get('from')!r}, the plan says {wanted!r}")
        elif mig.new_table(tid) == tid:
            skip = {"tier2", "tier3"}
            if {k: v for k, v in onode.items() if k not in skip} != {k: v for k, v in nnode.items() if k not in skip}:
                raise NotPlaced(f"table {tid}: a key other than its tiers changed")
    planned: Dict[str, Dict[str, set]] = {}
    for place in ([] if mig.was_placed else mig.places.values()):
        node = nt[place.table][1]
        tier = node.get("tier2" if place.kind == "named_t2" else "tier3") or {}
        entry = tier.get(place.id)
        if not isinstance(entry, dict):
            raise NotPlaced(f"place {place.id} is not written in table {place.table}")
        if entry.get("from") != place.source_from or entry.get("ui_label") != place.ui_label:
            raise NotPlaced(f"place {place.id}: its label or its `from:` is not the plan's")
        if "tier2_of" in place.take:
            old_tier = (ot[place.take["tier2_of"]][1].get("tier2") or {})
            expected_steps = old_tier.get("steps") or []
            if old_tier.get("data_engine") != entry.get("data_engine"):
                raise NotPlaced(f"place {place.id}: its data_engine differs from the tier it replaces")
        else:
            plot_old = plot_nodes(old)[place.take["plot"]][1]
            all_steps = (plot_old.get("tier3") or {}).get("steps") or []
            chosen = place.take.get("steps") or list(range(1, len(all_steps) + 1))
            expected_steps = [all_steps[i - 1] for i in chosen]
        if (entry.get("steps") or []) != expected_steps:
            raise NotPlaced(f"place {place.id}: its steps are not the steps it takes (an alias, a dropped or a changed step)")
        planned.setdefault(place.table, {"named_t2": set(), "named_t3": set()})[place.kind].add(place.id)
    for table, kinds in planned.items():
        node = nt[table][1]
        if set(node.get("tier2") or {}) != kinds["named_t2"] or set(node.get("tier3") or {}) != kinds["named_t3"]:
            raise NotPlaced(f"table {table}: its named places are not exactly the planned ones")
    op, np_ = plot_nodes(old), plot_nodes(new)
    if set(op) != set(np_):
        raise NotPlaced(f"the plots of the new text differ from the old: dropped {sorted(set(op) - set(np_))}, invented {sorted(set(np_) - set(op))}")
    for pid, (gid, plot) in op.items():
        if np_[pid][0] != gid:
            raise NotPlaced(f"plot {pid} moved from group {gid} to {np_[pid][0]}")
        now = np_[pid][1]
        if "target_dataset" in now or "tier3" in now:
            raise NotPlaced(f"plot {pid}: still holds target_dataset or tier3")
        if "target_dataset" in plot and now.get("from") != mig.plot_from.get(pid):
            raise NotPlaced(f"plot {pid}: reads {now.get('from')!r}, the plan says {mig.plot_from.get(pid)!r}")
        for key in set(plot) | set(now):
            if key in COMMENT_FREE_KEYS:
                continue
            if plot.get(key) != now.get(key):
                raise NotPlaced(f"plot {pid}: the key {key} changed")
        if len(plot.get("layers") or []) != len(now.get("layers") or []):
            raise NotPlaced(f"plot {pid}: the number of layers changed")
    lost = []
    new_comments = set()
    for text in new_texts.values():
        new_comments.update(comment_lines(text.split("\n")))
    for path, text in old_texts.items():
        for number, line in enumerate(text.split("\n"), 1):
            for comment in comment_lines([line]):
                if comment not in new_comments:
                    if any(p == path and first <= number - 1 <= last for p, first, last in mig.replaced_ranges):
                        mig.out.not_carried.append(f"{path.name} line {number}: {comment[:100]}")          # in a table the merge removes: listed, not dropped silently
                    else:
                        lost.append(f"{path.name} line {number}: {comment[:60]}")
    if not lost:
        check_prose(rec, mig, new_texts)
    if lost:
        raise NotPlaced("a comment would be lost, move it by hand or tell the tool where it belongs: " + "; ".join(lost[:5]))


# -- the starter mapping ---------------------------------------------------------------------------------------------------
# For a recipe that needs names and has no mapping: one proposal per place that needs a name, written as a mapping file with comments (what the steps are, which
# plots read the place). Every id and label is a PROPOSAL; nothing is decided by it. Plots whose own steps are identical are proposed as ONE shared place (D-1428,
# D-1467) with an empty `why:` the person must fill (the migration refuses an empty one).

def words_of(step: Any, limit: int = 90) -> str:
    """One step in a short line: the action and its first parameters."""
    if not isinstance(step, dict):
        return str(step)[:limit]
    rest = ", ".join(f"{k}={v}" for k, v in step.items() if k != "action")
    text = f"{step.get('action', '?')}" + (f" ({rest})" if rest else "")
    return text if len(text) <= limit else text[:limit - 3] + "..."


def short_action(step: Any) -> str:
    name = str(step.get("action", "step")) if isinstance(step, dict) else "step"
    for prefix in ("polars_", "modif_", "step_"):
        if name.startswith(prefix):
            return name[len(prefix):].replace("_", " ")
    return name.replace("_", " ")


def token(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "steps"


def starter_mapping(path, key: str) -> Tuple[Optional[str], List[str]]:
    """(the text of a starter mapping for the recipe at `path` under the mapping key `key`, notes). The text is None when the recipe needs no name."""
    recipe = Recipe(Path(path))
    mig = Migration(recipe, None, {}, {}, Outcome())
    mig.read_tables()
    mig.read_plots()
    used = set(mig.tables)
    def free(base: str) -> str:
        name, n = base, 2
        while name in used:
            name, n = f"{base}_{n}", n + 1
        used.add(name)
        return name
    blocks: List[str] = []
    plot_lines: List[str] = []
    t2_name: Dict[str, str] = {}
    for tid, table in mig.tables.items():
        if table.tier2 is not None and table.tier2.count:
            steps = [without_comment_keys(plain(n)) for n in table.tier2.steps.value]
            pid = free(f"{tid}_prepared")
            t2_name[tid] = pid
            blocks.append(starter_block(pid, "named_t2", tid, tid, f"{tid} after: " + ", ".join(short_action(x) for x in steps[:3]) + (", ..." if len(steps) > 3 else ""),
                                        {"tier2_of": tid}, steps, [], None))
    groups: Dict[Tuple[str, str, str], List[str]] = {}
    for plot_id, plot in mig.plots.items():
        if plot.tier3 is not None and plot.tier3.count and plot.target is not None:
            groups.setdefault((plot.target[1].value, repr(mig.old_steps(plot_id)), repr(mig.step_texts(plot_id))), []).append(plot_id)   # the same steps AND texts
    for (table, _, _), plot_ids in groups.items():
        steps = mig.old_steps(plot_ids[0])
        kind = "named_t3" if table in t2_name else "named_t2"
        source = t2_name.get(table, table)
        base = f"{token(plot_ids[0])}_steps" if len(plot_ids) == 1 else f"shared_{token(table)}_steps"
        pid = free(base)
        label = f"{table}, then: " + ", ".join(short_action(x) for x in steps[:3]) + (", ..." if len(steps) > 3 else "")
        count = len(steps)
        blocks.append(starter_block(pid, kind, table, source, label, {"plot": plot_ids[0], "steps": list(range(1, count + 1))}, steps, plot_ids,
                                    [{"plot": o, "steps": list(range(1, count + 1))} for o in plot_ids[1:]] or None))
        for o in plot_ids:
            plot_lines.append(f"      {quote(o)}:\n        from: {quote(pid)}")
    if not blocks:
        return None, []
    text = (f"# STARTER MAPPING for {key}, written by migrate_from_keyword.py --write-mapping.\n"
            "# Every id and every ui_label below is a PROPOSAL made from what the recipe holds: rename them, they are yours to choose.\n"
            "# Fill every `why: ''` below (the reason this place exists) or delete the line: the migration refuses an empty one. Only a place that several\n"
            "# plots share has one; plots with the same steps but other comments get a place each, so that every comment is kept.\n"
            "# The tool never merges two tables and never moves a step by itself; add `join_merges` by hand only if you want it.\n"
            f"recipes:\n  {key}:\n    places:\n" + "\n".join(blocks) + "\n    plots:\n" + "\n".join(plot_lines) + "\n")
    return text, [f"{len(blocks)} place(s) proposed"]


def starter_block(pid: str, kind: str, table: str, source: str, label: str, take: dict, steps: List[Any], plots: List[str], same_as: Optional[list]) -> str:
    lines = [f"      # PROPOSAL (id and ui_label). Steps in words:" if len(plots) < 2 else
             f"      # PROPOSAL (id and ui_label). Plots {', '.join(plots)} hold exactly these steps: proposed as one shared place, written once."]
    lines += [f"      #   {i}. {words_of(x)}" for i, x in enumerate(steps, 1)]
    lines += [f"      {quote(pid)}:", f"        kind: {kind}", f"        table: {quote(table)}", f"        ui_label: {quote(label)}", f"        from: {quote(source)}"]
    if len(plots) > 1:
        lines.append("        why: ''")
    lines.append("        take:")
    for k, v in take.items():
        lines.append(f"          {k}: {quote(v) if isinstance(v, str) else v}")
    if same_as:
        lines.append("        same_as:")
        for item in same_as:
            lines += [f"        - plot: {quote(item['plot'])}", f"          steps: {item['steps']}"]
    return "\n".join(lines)


def migrate_recipe(path, mapping: Optional[dict] = None, old_components: Optional[Dict[str, str]] = None,
                   replacements: Optional[Dict[str, dict]] = None) -> Outcome:
    """Migrate one recipe file and the fragments it includes; nothing is written here: `Outcome.files` holds the new text of every file that changes.

    `mapping` is the entry of this recipe in the reviewed mapping file (or None); `old_components` is the table old name -> new name of the plot components
    (the registry's); `replacements` maps an old component name to the arguments to write where it is replaced by a component with other defaults.
    """
    out = Outcome()
    try:
        if mapping is not None and not isinstance(mapping, dict):
            raise NotPlaced("the mapping entry of this recipe is not a mapping (places, plots, join_merges)")
        recipe = Recipe(Path(path))
        mig = Migration(recipe, mapping, old_components or {}, replacements or {}, out)
        mig.run()
        new = {p: doc.result() for p, doc in recipe.docs.items() if doc.edits}
        new = {p: t for p, t in new.items() if t != recipe.docs[p].text}
        if new:
            old_texts = {p: doc.text for p, doc in recipe.docs.items()}
            verify(recipe, mig, old_texts, {**old_texts, **new})
        out.order = [p for p in new if p != recipe.path] + ([recipe.path] if recipe.path in new else [])
        out.files = {p: (t.replace("\n", "\r\n") if p in recipe.crlf else t) for p, t in new.items()}
        out.originals = {p: recipe.sha[p] for p in new}
        out.read = list(recipe.docs)
    except NotPlaced as refusal:
        out.files = {}
        out.refused = str(refusal)
    except yaml.YAMLError as exc:
        out.files = {}
        out.refused = f"the file cannot be parsed ({str(exc).splitlines()[0][:80]})"
    return out


# -- writing the files -----------------------------------------------------------------------------------------------------
# Every new text is complete and checked before the first byte is written. Nothing is trusted that was not checked by its content (sha256):
#   1. every file to write must still hold the bytes the plan was made from, and every copy `<name>.before-from` that exists already must hold exactly those
#      bytes (a copy that holds anything else is never trusted and never replaced: the write is refused, naming it);
#   2. the copies of the originals are made: each is written to a temporary name in the same folder, flushed and fsynced, read back and compared with the
#      original, renamed into place (it keeps the date and the rights of the original), and the folder is fsynced;
#   3. a manifest `<recipe>.from-migration.pending` is written the same way: for each file the sha256 of its original, the sha256 and the whole new text, the copy;
#   4. each file is written the same way (temporary name, fsync, compared, renamed, folder fsynced), the included files first and the recipe file last;
#   5. the manifest goes.
# An interrupted run is finished by the next one (`finish_pending`), which checks EVERY file first: the original (it is written), already the new text (left
# alone), anything else (a file restored by hand and then edited, a file changed since): everything is refused with one line that names it, and nothing is
# written. A disk write that fails before the manifest undoes what this run made (the folder is as before); after the manifest it stops, and the next run
# finishes it.

TEMP_SUFFIX = ".from-migration.tmp"
PENDING_SUFFIX = ".from-migration.pending"
BACKUP_SUFFIX = ".before-from"
MANIFEST_VERSION = 3
OLD_MANIFEST_VERSIONS = (2,)                                           # written by an earlier version of this script: not finished by this one (N-4)


def pending_file(recipe: Path) -> Path:
    recipe = Path(recipe)
    return recipe.with_name(recipe.name + PENDING_SUFFIX)


def backup_path(path: Path) -> Path:
    """The one place of the copy of an original: `<name>.before-from`. A copy that is not the original of this plan is never replaced (see `write_problem`)."""
    return path.with_name(path.name + BACKUP_SUFFIX)


def temp_path(path: Path) -> Path:
    return path.with_name(path.name + TEMP_SUFFIX)


def sha_of(path: Path) -> Optional[str]:
    """The sha256 of the bytes of a file; None when it is missing or cannot be read."""
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def is_link_or_not_file(path: Path) -> bool:
    path = Path(path)
    return path.is_symlink() or (path.exists() and not path.is_file())


def write_problem(files: Dict[Path, str], backup: bool = True, originals: Optional[Dict[Path, str]] = None) -> Optional[str]:
    """Why these files must not be written now, or None. Checked before the first byte, in the dry run and again in `write_outcome`: a link (the dry run and
    the real run both refuse it), a file changed since the plan was made, a copy `<name>.before-from` that is not the original of this plan (it may be the only
    copy of an older original: it is never trusted and never replaced), a file or a folder that cannot be written (a read-only file is refused, not replaced by
    a new file with other rights)."""
    originals = originals or {}
    for path in files:
        path = Path(path)
        if is_link_or_not_file(path):
            return f"{path.name} is a link or not a plain file: this tool writes only plain files; nothing was written"
        now = sha_of(path) if path.exists() else None
        planned = originals.get(path, now)
        if path in originals and now != planned:
            return f"{path.name} changed after the plan was made (its content is not the one that was read): run the command again; nothing was written"
        copy = backup_path(path)
        if backup and (copy.exists() or copy.is_symlink()):
            if is_link_or_not_file(copy) or sha_of(copy) != planned:
                return (f"{copy.name} exists already and is not a copy of {path.name} as it is now (an earlier run, or a file you edited): look at it, "
                        f"then move it away or delete it and run again; nothing was written")
        if path.exists() and not os.access(path, os.W_OK):
            return f"{path.name} is read-only: make it writable (chmod u+w {path.name}) if you want it migrated; nothing was written"
        if not os.access(path.parent, os.W_OK):
            return f"the folder of {path.name} cannot be written; nothing was written"
    return None


def _write_flushed(path: Path, data: bytes) -> None:
    with open(path, "wb") as handle:
        handle.write(data)
        handle.flush()
        os.fsync(handle.fileno())


def _fsync_folder(folder: Path) -> None:
    """Make a rename in this folder durable. A file system that cannot fsync a folder says EINVAL (or EBADF, EACCES): there is nothing more to do there."""
    try:
        handle = os.open(str(folder), os.O_RDONLY)
    except OSError as exc:
        if exc.errno in (errno.EACCES, errno.EINVAL):
            return
        raise
    try:
        os.fsync(handle)
    except OSError as exc:
        if exc.errno not in (errno.EINVAL, errno.EBADF, errno.EACCES):
            raise
    finally:
        os.close(handle)


def _put(path: Path, data: bytes, like: Optional[Path] = None, keep_dates: bool = False) -> None:
    """Write `data` to `path` so that `path` is either as it was or complete: a temporary name in the same folder, flushed and fsynced, read back and compared
    by content, the rights (and with `keep_dates` the dates) of `like`, renamed into place, the folder fsynced."""
    temp = temp_path(path)
    temp.unlink(missing_ok=True)
    _write_flushed(temp, data)
    if like is not None and like.exists():
        os.chmod(temp, stat.S_IMODE(like.stat().st_mode))
        if keep_dates:
            shutil.copystat(like, temp)
    if sha_of(temp) != hashlib.sha256(data).hexdigest():
        temp.unlink(missing_ok=True)
        raise NotPlaced(f"{temp.name} does not hold what was written to it (a disk problem?): nothing more was written")
    os.replace(temp, path)
    _fsync_folder(path.parent)


def _make_backup(path: Path, original_sha: str) -> bool:
    """Copy the original beside the file, checked by content; False when a copy that IS the original is there already (it is kept as it is)."""
    copy = backup_path(path)
    if copy.exists() or copy.is_symlink():
        if is_link_or_not_file(copy) or sha_of(copy) != original_sha:
            raise NotPlaced(f"{copy.name} exists already and is not a copy of {path.name} as it was read: look at it, then move it away or delete it and run "
                            f"again; nothing was written")
        return False
    data = path.read_bytes()
    if hashlib.sha256(data).hexdigest() != original_sha:
        raise NotPlaced(f"{path.name} changed after the plan was made: run the command again; nothing was written")
    _put(copy, data, like=path, keep_dates=True)
    if sha_of(copy) != original_sha:
        raise NotPlaced(f"the copy {copy.name} is not the same as {path.name}: nothing more was written")
    return True


def write_outcome(recipe: Path, files: Dict[Path, str], order: List[Path], backup: bool = True, originals: Optional[Dict[Path, str]] = None) -> List[Path]:
    """Write the files of ONE migrated recipe: a run of one recipe (`write_run`)."""
    return write_run([(recipe, files, order, originals)], backup)


def _real(path) -> str:
    return os.path.realpath(str(path))


def write_run(items, backup: bool = True, meta: Optional[dict] = None, named: Optional[list] = None) -> List[Path]:
    """Write the files of a whole run as ONE unit: `items` is a list of `(recipe, files, order, originals)`, one per recipe that changes; ONE manifest (beside the
    first recipe) holds the plan of every file of every recipe, so an interruption anywhere is finished for ALL recipes by the next run. A file that two recipes
    include is written once (both must plan the same text for it). The included files come first and the recipe files last. `named` is the list of every recipe the run was started
    for (also those that need no change), kept in the manifest so that a later command that names other recipes is refused; `meta` is kept as it is (the
    script puts there what it needs to tell the person what changed). `originals` holds the sha256 of each file as the plan read it
    (`Outcome.originals`); when it is not given, the files as they are now are taken as the originals. The originals are copied beside the files first when
    `backup`. A refusal before the manifest (NotPlaced) leaves the folder as it was. Returns the files written."""
    items = [(Path(r), f, o, org) for r, f, o, org in items]
    if not items:
        return []
    holder = items[0][0]
    for recipe, _, _, _ in items:
        if pending_file(recipe).exists():
            raise NotPlaced(f"{pending_file(recipe).name} exists: an earlier run was interrupted; finish it first")
    files: Dict[Path, str] = {}
    first: Dict[str, Path] = {}
    given: Dict[Path, Optional[str]] = {}
    for recipe, f, order, org in items:
        for p in order:
            p = Path(p)
            key = _real(p)
            if key in first:
                if files[first[key]] != f[p]:
                    raise NotPlaced(f"{p.name} would get two different new texts in this run; nothing was written")
                continue
            first[key] = p
            files[p] = f[p]
            given[p] = (org or {}).get(p)
    recipe_keys = {_real(r) for r, _, _, _ in items}
    order = [p for p in files if _real(p) not in recipe_keys] + [p for p in files if _real(p) in recipe_keys]
    # a file that already holds the new text (written by an earlier run) is left alone
    order = [p for p in order if not (p.is_file() and not p.is_symlink() and p.read_bytes() == files[p].encode("utf-8"))]
    if not order:
        return []
    originals = {p: given.get(p) or sha_of(p) for p in order}
    problem = write_problem({p: files[p] for p in order}, backup, originals)
    if problem:
        raise NotPlaced(problem)
    leftovers = [temp_path(p) for p in order] + [temp_path(backup_path(p)) for p in order] + [temp_path(pending_file(holder))]
    for name in leftovers:                                            # no manifest: a temporary file of this tool here was never used, it is ours to remove
        name.unlink(missing_ok=True)
    made: List[Path] = []
    try:
        if backup:
            for path in order:
                if path.exists() and _make_backup(path, originals[path]):
                    made.append(backup_path(path))
        manifest = {"version": MANIFEST_VERSION, "recipe": str(holder), "recipes": [str(r) for r in (named if named is not None else [r for r, _, _, _ in items])], "meta": meta or {}, "targets": [
            {"path": str(p), "original_sha256": originals[p], "new_sha256": hashlib.sha256(files[p].encode("utf-8")).hexdigest(), "new_text": files[p],
             "backup": str(backup_path(p)) if backup and p.exists() else None} for p in order]}
        _put(pending_file(holder), json.dumps(manifest, indent=1, ensure_ascii=False).encode("utf-8"))
    except (OSError, NotPlaced) as exc:
        for name in leftovers + made:                                 # undo what this run made before the manifest: the folder is as it was
            name.unlink(missing_ok=True)
        if isinstance(exc, NotPlaced):
            raise
        raise NotPlaced(f"writing stopped before any file was changed ({exc.strerror or exc}): the folder is as it was; fix the cause and run again") from None
    return finish_pending(holder)


def old_manifest_step(manifest: Path, plan: dict) -> Optional[str]:
    """The one line for a manifest of an EARLIER version of this script (N-4): what it is, and the exact step that puts the files back, or None when `plan` is not
    such a manifest. Only a file that holds the new text and has a complete copy of its original beside it is put back by a command; when any file is anything
    else (changed since, or new with no good copy) the line says to look by hand and names it, because a command would lose or overwrite something."""
    targets = plan.get("targets")
    if plan.get("version") not in OLD_MANIFEST_VERSIONS or not isinstance(targets, list) or not targets or not all(
            isinstance(t, dict) and {"path", "original_sha256", "new_sha256", "backup"} <= set(t) for t in targets):
        return None
    back, by_hand = [], []
    for target in targets:
        path, copy = Path(str(target["path"])), (Path(str(target["backup"])) if target["backup"] else None)
        now = sha_of(path)
        if now == target["original_sha256"]:
            continue                                                  # still the original: nothing to put back
        if now == target["new_sha256"] and copy is not None and not is_link_or_not_file(copy) and sha_of(copy) == target["original_sha256"]:
            back.append(f"cp -p {shlex.quote(str(copy))} {shlex.quote(str(path))}")
        else:
            by_hand.append(path.name)
    head = (f"{manifest.name} was made by an earlier version of this script and this version cannot finish it: nothing was written.")
    if by_hand:
        return (f"{head} Look by hand at {', '.join(by_hand)} (changed since, or new with no good {BACKUP_SUFFIX} copy beside it), put every file back from its "
                f"{BACKUP_SUFFIX} copy, then delete {manifest.name} and every file ending in {TEMP_SUFFIX}, and run again")
    return (f"{head} To put your files back as they were, type: " + " && ".join(back + [f"rm {shlex.quote(str(manifest))}"])
            + "  and then run your command again")


def read_manifest(recipe: Path) -> Tuple[Optional[dict], Optional[str]]:
    """(the manifest of an interrupted write, None) or (None, one plain line why it cannot be used)."""
    manifest = pending_file(recipe)
    try:
        plan = json.loads(manifest.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, ValueError):
        plan = None
    old = old_manifest_step(manifest, plan) if isinstance(plan, dict) else None
    if old:
        return None, old
    keys = {"path", "original_sha256", "new_sha256", "new_text", "backup"}
    if not isinstance(plan, dict) or plan.get("version") != MANIFEST_VERSION or not isinstance(plan.get("targets"), list) or not isinstance(
            plan.get("recipes"), list) or not all(
            isinstance(t, dict) and keys <= set(t) for t in plan["targets"]):
        return None, (f"{manifest.name} cannot be read (damaged, or written by an older version of this script): nothing was written. Check by hand every "
                      f"file of the recipe that has a {BACKUP_SUFFIX} or a {TEMP_SUFFIX} beside it, then delete {manifest.name} and every file ending in "
                      f"{TEMP_SUFFIX}, and run again")
    return plan, None


def pending_problem(recipe: Path) -> Optional[str]:
    """Why an interrupted write of this recipe must NOT be finished, or None (nothing pending, or it can be finished). Every file is checked by content first:
    the original (it will be written), already the new text (left alone), anything else (refused, naming it)."""
    if not pending_file(recipe).exists():
        return None
    plan, problem = read_manifest(recipe)
    if problem:
        return problem
    give_up = (f"if you restored or changed it on purpose and want to keep it, delete {pending_file(recipe).name} and every file ending in {TEMP_SUFFIX} "
               f"beside your files, move the {BACKUP_SUFFIX} files to another folder (they hold your originals), then run again")
    for target in plan["targets"]:
        path = Path(target["path"])
        if hashlib.sha256(target["new_text"].encode("utf-8")).hexdigest() != target["new_sha256"]:
            return f"{pending_file(recipe).name} is damaged (the text for {path.name} is not the one planned): nothing was written; {give_up}"
        if is_link_or_not_file(path):
            return f"{path.name} is now a link or not a plain file: nothing was written; {give_up}"
        now = sha_of(path)
        if now not in (target["original_sha256"], target["new_sha256"]):
            what = "is missing" if now is None else "was changed after the interrupted run (it is neither the original nor the new text)"
            return f"{path.name} {what}: nothing was written, so your change is kept; {give_up}"
        copy = Path(target["backup"]) if target["backup"] else None
        if copy is not None and (copy.exists() or copy.is_symlink()) and (is_link_or_not_file(copy) or sha_of(copy) != target["original_sha256"]):
            return (f"{copy.name} is not a copy of the original of {path.name} (cut short, or changed): it is never trusted and nothing was written. Look at "
                    f"{path.name} and {copy.name}; {give_up}")
        if now == target["original_sha256"] and not os.access(path, os.W_OK):
            return f"{path.name} is read-only now: make it writable (chmod u+w {path.name}) and run again; nothing was written"
    return None


def finish_pending(recipe: Path) -> List[Path]:
    """Complete an interrupted write of this recipe, only after every file was checked (`pending_problem`): a file that holds its original gets its copy
    (when there is none yet) and then its new text; a file that holds the new text is left alone; then the manifest goes. Nothing pending: [] ."""
    manifest = pending_file(recipe)
    if not manifest.exists():
        return []
    problem = pending_problem(recipe)
    if problem:
        raise NotPlaced(problem)
    plan, _ = read_manifest(recipe)
    done: List[Path] = []
    for target in plan["targets"]:
        path = Path(target["path"])
        try:
            if sha_of(path) == target["original_sha256"]:
                if target["backup"]:
                    _make_backup(path, target["original_sha256"])
                _put(path, target["new_text"].encode("utf-8"), like=path)
            temp_path(path).unlink(missing_ok=True)
            temp_path(backup_path(path)).unlink(missing_ok=True)
        except OSError as exc:
            temp_path(path).unlink(missing_ok=True)
            temp_path(backup_path(path)).unlink(missing_ok=True)
            raise NotPlaced(f"writing {path.name} stopped ({exc.strerror or exc}): {len(done)} of {len(plan['targets'])} file(s) are written, the others are as "
                            f"they were; fix the cause and run the same command with --apply again to finish") from None
        done.append(path)
    temp_path(manifest).unlink(missing_ok=True)
    manifest.unlink()
    _fsync_folder(manifest.parent)
    return done


# -- the files a recipe includes (for the check of a file that two recipes include) -----------------------------------------------------------------------------

INCLUDE_RE = re.compile(r"""!include\s+(?:'([^']*)'|"([^"]*)"|([^\s#,\]}]+))""")


def text_by_bytes(raw: bytes) -> str:
    """The text of a file read BY BYTES, for a search: a byte order mark (UTF-8 or UTF-16) is taken off, and bytes that are not UTF-8 are read as Latin-1 (that
    never fails), so that a file saved in another encoding is still searched and never hidden. Not for editing: a file that is edited must be UTF-8."""
    if raw.startswith(codecs.BOM_UTF8):
        raw = raw[len(codecs.BOM_UTF8):]
    elif raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        try:
            return raw.decode("utf-16")
        except UnicodeDecodeError:
            pass
    try:
        return raw.decode("utf-8")
    except UnicodeDecodeError:
        return raw.decode("latin-1")


def included_files(recipe: Path) -> set:
    """The real paths of every file a recipe includes, also through an included file (an include is relative to the recipe's folder, as the loader reads it).
    The text is searched BY BYTES (`text_by_bytes`), not loaded, so a recipe that does not parse, has a byte order mark or is not UTF-8 is still searched; a file that cannot be read is skipped. An include in a comment does
    not count."""
    recipe = Path(recipe)
    base = recipe.parent
    seen: set = set()
    todo = [recipe]
    while todo:
        current = todo.pop()
        try:
            text = text_by_bytes(current.read_bytes())
        except OSError:
            continue
        for line in text.splitlines():
            for match in INCLUDE_RE.finditer(line):
                if re.search(r"(^|\s)#", line[:match.start()]):
                    continue
                name = next(g for g in match.groups() if g is not None)
                real = os.path.realpath(base / name)
                if real not in seen:
                    seen.add(real)
                    if os.path.isfile(real):
                        todo.append(Path(real))
    return seen
