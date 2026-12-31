"""The findings of the set check: what is wrong or doubtful in a SET of files, found and listed, never decided and never written (TL5a).

Design: `.claude/design/studies/testlab_2026-12/round4/design.md`, sections 5 (the set check and the cleaning assistant), 6.1 (`utils.value_variants`) and 13.
Decisions: D-1160 (the set check informs and a helper offers suggestions the user accepts or corrects), D-1161 (one function, the same words as HOME), D-1175 (ids
are corrected in files, never as a recipe step), D-1176 (the ends of every cell are trimmed, inner spaces never), D-1177 (another Unicode form is the user's decision),
D-1181 (data agnostic: no column name is assumed), D-1186 and D-1192 (unusual spaces and invisible characters inside a value: offered ticked, never changed before
the user accepts), D-1187 and D-1193 (similar spellings are kept, always listed, a suggestion only).

What this module does, and nothing else: it takes the tables of TL4 (`reading.automatic`, the cells after the automatic tier, each with the original line) and
returns `Findings`. It writes no file, applies no decision and keeps no state; the decisions, the Undo log, the copy and the change tables are TL5b. Calling `findings`
again on cells that a decision changed is the re-check before Write (design 5.2): the copy that would be written is checked again, so a repeat made by the trim, by a
fix of 5.8 or by a "use" decision is a new item.

The stage the id findings are made at (PROVISIONAL, one rule for all of them): the ids and values AFTER the trim of TL4 and AFTER the fixes of 5.8 that are ticked
(`ticked`, default: the default ticks of `Findings.inside_values`), that is, as the copy would hold them if the user accepts the ticked fixes. So a fix that is unticked
shows its look-alikes as groups (`S010<U+200B>` and `S010`), and a fix that stays ticked makes them one value, which can create a repeat in the metadata (an item).

Groups are made by `utils.value_variants.variant_groups`, never by a second grouping here. The id columns of all the files form ONE set (a group may span the metadata
and a data table); every other column is grouped inside its own column of its own file (a choice for `NO` in `country` never reaches `NO` in another column). Nothing is
merged: a group is a list of distinct written forms with their places.

The capitals kind groups values that differ only by capitals after Unicode NFC and `lower()` (D-1201, not `casefold`): `ss` and the German sharp s, or `fi` and
the ligature, are not capitals of each other. The rule is the one function `_capitals_key` in `utils.value_variants`; nothing here repeats it.

Question 144 (a smaller group inside a bigger one) is answered for HOME's warning only: D-1205 shows one line per kind of detection, even when one group holds the other
(`FOR_EVE/QUESTIONS.md`). The overlapping groups of this module stay as they are: both are listed, each group says which others share a value with it (`GroupItem.overlaps`).

PROVISIONAL (an agent's choices, listed in the report of the slice; the owner has not read them): the field kinds (`FIELD_KINDS`: the strong and medium kinds only, the
weak ones are patterns of ids); the safe default of U+200C and U+200D (not ticked when the cell holds a letter of a script other than Latin, Greek or Cyrillic, or a
symbol); the list of missing-value words (`MISSING_WORDS`) and the few-values limit (`FEW_VALUES`); the comparison cap of the similar spellings (`SIMILAR_CAP`); the
order of the items (`CATEGORY_ORDER`); the shape of a decimal-comma or text-decoded-twice item.

Consumed by: `test_lab.cleaning` decisions and writing (TL5b), `app/testlab` (TL9). If deleted: the set check has nothing to show and the cleaning assistant has no items.
"""
# @deps
# provides: function:findings, function:fix_value, function:inside_keys, class:Findings, class:Table, class:Item, class:GroupItem, class:InsideValue, class:SimilarPair, class:Repeat, constant:INSIDE_KINDS, constant:CATEGORY_ORDER
# consumes: test_lab.reading (the cells, the lines, the automatic tier), utils.value_variants (the groups, the similar spellings, the suggested forms, the strip set), standard library
# consumed_by: libs/test_lab/src/test_lab/assistant.py, libs/test_lab/tests/test_cleaning.py, libs/test_lab/tests/test_assistant.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md#5, .claude/design/studies/testlab_2026-12/round4/design.md#6.1, D-1160, D-1161, D-1176, D-1177, D-1186, D-1187, D-1192, D-1193
# @end_deps
from __future__ import annotations

import functools
import hashlib
import json
import re
import sys
import unicodedata
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
from typing import Collection, Iterable, Mapping, Optional, Sequence

from test_lab import affixes, mismatches, reading
from test_lab.reading import Automatic, Counts, Damage, HeaderItem, ShownStored, XlsWholeNumbers
from utils import value_variants as vv

# ---- kinds of characters inside a value (design 5.8) ----------------------------------------------------------------------------

NO_BREAK_SPACE = "no_break_space"
OTHER_SPACE = "other_space"
ZERO_WIDTH = "zero_width"
SOFT_HYPHEN = "soft_hyphen"
DIRECTION_MARK = "direction_mark"
OTHER_FORMAT = "other_format"          # one finding for each code point: the key is `other_format:U+200C`
CONTROL = "control"

INSIDE_KINDS: dict[str, tuple[str, str]] = {      # key -> (shown name, what the ticked fix does); the order is the order of the findings
    NO_BREAK_SPACE: ("no-break spaces (U+00A0, U+202F, U+2007)", "a plain space"),
    OTHER_SPACE: ("other Unicode spaces", "a plain space"),
    ZERO_WIDTH: ("zero-width spaces and joiners used as spaces (U+200B, U+2060, U+FEFF inside a value)", "removed"),
    SOFT_HYPHEN: ("soft hyphens (U+00AD)", "removed"),
    DIRECTION_MARK: ("direction marks", "removed"),
    OTHER_FORMAT: ("other invisible format characters", "removed"),
    CONTROL: ("control characters", "removed"),
}
_SPACE_KEYS = (NO_BREAK_SPACE, OTHER_SPACE)
_NO_BREAK = frozenset({0xA0, 0x202F, 0x2007})
_ZERO_WIDTH = frozenset({0x200B, 0x2060, 0xFEFF})
_DIRECTION = frozenset({0x200E, 0x200F, *range(0x202A, 0x202F), *range(0x2066, 0x206A)})
_JOINERS = frozenset({0x200C, 0x200D})
_KEPT_CONTROLS = "\t\n\r"
_LINE_BREAKS = "\n\r" + chr(0x2028) + chr(0x2029)
_PLAIN_SCRIPTS = ("LATIN", "GREEK", "CYRILLIC")

CATEGORY_ORDER = ("group_strong", "group_medium", "group_weak", "single", "column", "repeat", "header", "excel", "similar", "lost_partner")
FIELD_KINDS = (vv.INVISIBLE_OR_FORM, vv.CAPITALS, vv.DASH, vv.SEPARATOR_KIND)      # the strong and medium kinds; the weak ones are patterns of ids
SIMILAR_THRESHOLD = 0.7                                                                # the value TEST_LAB starts from (answers 413 and 414 of FOR_EVE/QUESTIONS.md); the user changes it. HOME's warning keeps its own (`vv.SIMILAR_THRESHOLD`)
SIMILAR_THRESHOLD_BEFORE = 0.75                                                        # the fixed value of the records written before the value was recorded
SIMILAR_CAP = vv.SIMILAR_CAP                                                           # candidate pairs looked at; more is not compared and the findings say so
FEW_VALUES = 20
MISSING_WORDS = ("na", "n/a", "nan", "null", "none", "-", "--", "?", ".")        # compared in lower case; an empty cell is not a word
_DECIMAL_COMMA = re.compile(r"-?[0-9]+,[0-9]+")
_DECIMAL_DOT = re.compile(r"-?[0-9]+[.][0-9]+")
_NAMED_STRENGTH = {vv.STRONG: "group_strong", vv.MEDIUM: "group_medium", vv.WEAK: "group_weak"}


class CleaningInputError(ValueError):
    """The tables handed to `findings` cannot be checked as they are named (an id column that is not a header, two metadata files, two tables of one name)."""


def _classify(ch: str) -> Optional[str]:
    """The kind of a character inside a value, or None when it is an ordinary character (design 5.8; a line break is an item of its own, a tab stays)."""
    cat = unicodedata.category(ch)
    code = ord(ch)
    if cat == "Zs":
        if ch == " ":
            return None
        return NO_BREAK_SPACE if code in _NO_BREAK else OTHER_SPACE
    if code == 0xAD:
        return SOFT_HYPHEN
    if code in _ZERO_WIDTH:
        return ZERO_WIDTH
    if code in _DIRECTION:
        return DIRECTION_MARK
    if cat == "Cf":
        return OTHER_FORMAT
    if cat == "Cc" and ch not in _KEPT_CONTROLS:
        return CONTROL
    return None


def _key_of(ch: str) -> Optional[str]:
    kind = _classify(ch)
    return f"{OTHER_FORMAT}:U+{ord(ch):04X}" if kind == OTHER_FORMAT else kind


@functools.lru_cache(maxsize=1)
def _scanner() -> re.Pattern:
    """One pattern that finds any character of the kinds above, built once from the Unicode tables of this Python (so it follows `unicodedata`, not a list kept here)."""
    codes = [c for c in range(sys.maxunicode + 1) if _classify(chr(c)) is not None]
    ranges, start = [], None
    for c in codes:
        if start is None:
            start = prev = c
        elif c == prev + 1:
            prev = c
        else:
            ranges.append((start, prev))
            start = prev = c
    if start is not None:
        ranges.append((start, prev))
    body = "".join(f"\\U{a:08x}" if a == b else f"\\U{a:08x}-\\U{b:08x}" for a, b in ranges)
    return re.compile("[" + body + "]")


def _kind_of_key(key: str) -> str:
    return key.split(":", 1)[0]


def inside_keys(value: str) -> tuple[str, ...]:
    """The keys of the kinds of 5.8 that `value` holds (the keys of `Findings.inside_values`), in the order of `INSIDE_KINDS` then of the code point; () for none."""
    if not _scanner().search(value):
        return ()
    found = {k for k in map(_key_of, value) if k is not None}
    order = list(INSIDE_KINDS)
    return tuple(sorted(found, key=lambda k: (order.index(_kind_of_key(k)), k)))


def fix_value(value: str, ticked: Collection[str]) -> str:
    """The value with the fixes of the ticked kinds applied (a space for a no-break or other Unicode space, the character removed for the rest). When a fix changed the
    value its ends are trimmed again with HOME's strip set, because a removal can leave a space at an end (PROVISIONAL). Nothing else is touched: inner plain spaces, case,
    the Unicode form."""
    if not _scanner().search(value):
        return value
    out = []
    for ch in value:
        key = _key_of(ch)
        if key is not None and key in ticked:
            if _kind_of_key(key) in _SPACE_KEYS:
                out.append(" ")
        else:
            out.append(ch)
    text = "".join(out)
    return text.strip(vv.STRIP_SET) if text != value else value


def _joining_context(value: str) -> bool:
    """True when the value holds a letter of a script other than Latin, Greek or Cyrillic, or a symbol: a place where U+200C and U+200D do a job (they join letters in
    Persian or Devanagari and make emoji sequences), so they are not ticked by default."""
    for ch in value:
        cat = unicodedata.category(ch)
        if cat == "So":
            return True
        if cat.startswith("L") and unicodedata.name(ch, "").split(" ")[0] not in _PLAIN_SCRIPTS:
            return True
    return False


# ---- the objects of the findings --------------------------------------------------------------------------------------------------

def _hash(*parts) -> str:
    return hashlib.sha256(json.dumps(list(parts), ensure_ascii=True, default=str).encode("ascii")).hexdigest()[:10]


@dataclass(frozen=True)
class Table:
    """One table of the set as the user named it (D-1181: nothing is assumed). `auto` is the table after the automatic tier of TL4; `id_column` is the HEADER (as written)
    of its id column, or None for a table with no id column (a look-up); `is_metadata` marks the metadata file (at most one); `marked` are further headers the user marks
    (an `.xls` whole-number column is an item only when it is marked, D-1195)."""
    auto: Automatic
    id_column: Optional[str] = None
    is_metadata: bool = False
    marked: tuple[str, ...] = ()

    @property
    def read(self) -> reading.Read:
        return self.auto.read

    @property
    def label(self) -> str:
        r = self.auto.read
        return r.file if r.sheet is None else f"{r.file} ({r.sheet})"


@dataclass(frozen=True)
class Occurrence:
    """A cell (or a header) that holds a character of a kind of 5.8. `after` is the value with this kind's fix alone (then trimmed)."""
    table: str
    line: int
    column: str
    where: str                      # "cell" or "header"
    value: str
    spelled: str
    after: str
    is_id: bool


@dataclass(frozen=True)
class InsideValue:
    """A kind of unusual space or invisible character found inside values, with its count, offered ticked (D-1186, D-1192). Nothing changes before the user accepts.
    `characters` are (code point, name, how many); `ticked` is the default tick: false for U+200C and U+200D where they do a job (note says so)."""
    key: str
    kind: str
    name: str
    fix: str
    characters: tuple[tuple[int, str, int], ...]
    cell_count: int
    character_count: int
    ticked: bool
    occurrences: tuple[Occurrence, ...]
    note: str = ""


@dataclass(frozen=True)
class Suggestion:
    """A value the user may accept for a group (D-1160): always a cleaned form (never one that holds an invisible character, F12). `in_metadata` says it is the form in the
    metadata, `count` how many cells hold a member that cleans to it."""
    value: str
    spelled: str
    in_metadata: bool
    count: int


@dataclass(frozen=True)
class GroupItem:
    """Two or more distinct written forms of one thing, from `utils.value_variants`. `scope` is "ids" (the id columns of all files, one set) or "field" (one column of one
    table: `table` and `column` are set). `tables` are the tables the members occur in. `overlaps` are the ids of the other groups of the same scope that share a member
    (question 144, see the module header). Nothing is merged, nothing is preselected."""
    id: str
    scope: str
    table: Optional[str]
    column: Optional[str]
    group: vv.Group
    suggestions: tuple[Suggestion, ...]
    tables: tuple[str, ...]
    sentence: str
    overlaps: tuple[str, ...] = ()
    category: str = ""


@dataclass(frozen=True)
class SingleItem:
    """A single value with a problem (design 5.2): another Unicode form ("unicode_form": the one-letter form is the suggestion) or a line break inside the cell
    ("line_break": a space is the suggestion). `places` are (table, line)."""
    id: str
    kind: str
    scope: str
    table: Optional[str]
    column: Optional[str]
    value: str
    spelled: str
    suggestion: str
    places: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class ColumnValue:
    value: str
    suggestion: str
    lines: tuple[int, ...]


@dataclass(frozen=True)
class ColumnItem:
    """A problem of a whole column that the user decides for the column (design 5.1): "decoded_twice" (`TromsÃ¸` for `Tromsø`) or "decimal_comma" (`0,5`).
    `convertible` is false for a decimal-comma column that also holds other numbers (`1.024`, listed in `others`, never converted)."""
    id: str
    kind: str
    table: str
    column: str
    column_index: int
    values: tuple[ColumnValue, ...]
    cell_count: int
    convertible: bool = True
    others: tuple[str, ...] = ()


@dataclass(frozen=True)
class Repeat:
    """An id that is written on more than one row of a table. `created_by` says what made the rows repeat: "trim" (the ends of the cells), "fix" (a ticked fix of 5.8),
    "decision" (the user's own, made by `Run`, which holds their log numbers in `decisions`), several of them, or nothing (a repeat in the file). `item` is true for the metadata (HOME refuses a repeated id there, D-0775); for another table it is information. `lines` are the lines
    of the ORIGINAL file; `raw_ids` are the written forms, exactly as the file has them (a screen spells them)."""
    id: str
    table: str
    value: str
    lines: tuple[int, ...]
    raw_ids: tuple[str, ...]
    created_by: tuple[str, ...]
    identical: bool
    differing_columns: tuple[str, ...]
    item: bool
    decisions: tuple[int, ...] = ()


@dataclass(frozen=True)
class Linked:
    """A place of another file that an id was linked to when the files were first checked: `was` its id then, `now` its id now ("" when its line is gone). `same` is True when
    it held the same id, False when the two were asked together (a look-alike or a similar spelling)."""
    table: str
    was: str
    now: str
    same: bool


@dataclass(frozen=True)
class LostPartner:
    """An id of `table` that is in no other file now, though it was linked to another file when the files were first checked (item 338). Made by `Run`, never by `findings`.
    `value` is the id now, `was` the ids its lines had at the first check, `lines` the lines of the original file, `linked` what they were linked to and the user has not said
    is another sample. `decisions` are the log numbers of the decisions in force that changed one of these ids."""
    id: str
    table: str
    value: str
    was: tuple[str, ...]
    lines: tuple[int, ...]
    linked: tuple[Linked, ...]
    decisions: tuple[int, ...] = ()


@dataclass(frozen=True)
class SimilarMember:
    value: str
    spelled: str
    found_in: tuple[str, ...]
    missing_from: tuple[str, ...]
    places: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class SimilarPair:
    """Two ids that are written alike but are not the same value, one of which is missing from a file the other is in (design 5.9). A GUESS (`ratio`, 0 to 1): they may be
    two real samples. Never preselected, never applied without the user, never in bulk. `why` is empty for two spellings that are alike; else why `test_lab.mismatches`
    suggests them, whatever their `ratio`, and `several` the ids of the two that fit more than one."""
    id: str
    first: SimilarMember
    second: SimilarMember
    ratio: float
    differ_by_one: bool
    why: str = ""
    several: tuple[tuple[str, tuple[str, ...]], ...] = ()


@dataclass(frozen=True)
class Similar:
    """The similar spellings: `pairs`, how many pairs were looked at, and `skipped` (a plain sentence) when there were too many to compare. A check that is not made is never passed over
    (item 339): the run then STOPS and nothing can be written. For that the stop carries what the screen says: `cap` (the pairs the check looks at), `unmatched` (for each table, how many of
    its ids are missing from at least one other table), `ids` (how many different ids there are in all) and `candidates` (how many of them are missing from some table).
    `numbers_only`: how many ids without a match are in a pair that differs only in its numbers and is left out (`utils.value_variants.numbers_pair_suggested`, or the check turned off)."""
    pairs: tuple[SimilarPair, ...] = ()
    compared: int = 0
    skipped: Optional[str] = None
    cap: int = 0
    unmatched: tuple[tuple[str, int], ...] = ()
    ids: int = 0
    candidates: int = 0
    numbers_only: int = 0


@dataclass(frozen=True)
class MissingIds:
    """The ids of the other files that this table lacks (design 5.1: both directions are told). `ids` are (id, the tables that have it)."""
    table: str
    ids: tuple[tuple[str, tuple[str, ...]], ...]


@dataclass(frozen=True)
class IdCounts:
    table: str
    rows: int
    distinct_ids: int
    empty_id_lines: tuple[int, ...]


@dataclass(frozen=True)
class SetCheck:
    counts: tuple[IdCounts, ...]
    missing: tuple[MissingIds, ...]

    def shares(self) -> tuple[tuple[str, str, int, int], ...]:
        """For each table and each other one: (table, other, ids of the table the other has, ids of the table)."""
        total = {c.table: c.distinct_ids for c in self.counts}
        out = []
        for one in self.counts:
            for other in self.missing:
                if other.table != one.table:
                    lacked = sum(1 for _value, holders in other.ids if one.table in holders)
                    out.append((one.table, other.table, total[one.table] - lacked, total[one.table]))
        return tuple(out)


@dataclass(frozen=True)
class MissingWords:
    column: str
    words: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class FewValues:
    column: str
    values: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class DataRepeats:
    """Information for a table that is not the metadata: ids written on several rows (a long table has several rows per id) and whole rows that are identical (their lines)."""
    ids_with_several_rows: int
    rows_in_them: int
    identical_rows: tuple[tuple[int, ...], ...]


@dataclass(frozen=True)
class TableFindings:
    """What is true of one table, as information (design 5.1: counts, missing-value words, columns with few values, repeats in a data table, rows of another width, the
    Excel facts of TL4, the headers for the user to decide)."""
    label: str
    rows: int
    columns: int
    id_column: Optional[str]
    is_metadata: bool
    width_problems: tuple[tuple[int, int], ...]
    header_items: tuple[HeaderItem, ...]
    missing_words: tuple[MissingWords, ...]
    few_values: tuple[FewValues, ...]
    data_repeats: Optional[DataRepeats]
    shown_stored: tuple[ShownStored, ...]
    damage: tuple[Damage, ...]
    unrendered_formats: tuple[tuple[str, str], ...]
    xls_whole_numbers: tuple[XlsWholeNumbers, ...]


@dataclass(frozen=True)
class Item:
    """One thing the user decides, whatever its kind: `category` is one of `CATEGORY_ORDER`, `payload` the object (a `GroupItem`, `SingleItem`, `ColumnItem`, `Repeat`,
    `reading.HeaderItem`, a TL4 Excel object or a `SimilarPair`); `id` is stable across runs on the same files (a hash of what the item is)."""
    id: str
    category: str
    table: Optional[str]
    payload: object


@dataclass(frozen=True)
class Findings:
    """Everything the set check found, in one value. Pure: it holds facts and suggestions; nothing is decided and nothing is written. `ticked` are the keys of the fixes
    of 5.8 that the id findings were made after (see the module text). `items` are the things to decide, in the order of `CATEGORY_ORDER`."""
    tables: tuple[TableFindings, ...]
    counts: Counts
    inside_values: tuple[InsideValue, ...]
    ticked: frozenset
    set_check: SetCheck
    groups: tuple[GroupItem, ...]
    singles: tuple[SingleItem, ...]
    column_items: tuple[ColumnItem, ...]
    repeats: tuple[Repeat, ...]
    similar: Similar
    items: tuple[Item, ...]

    def of_category(self, category: str) -> tuple[Item, ...]:
        return tuple(i for i in self.items if i.category == category)


# ---- the work ---------------------------------------------------------------------------------------------------------------------

@dataclass
class _Column:
    """A column as the copy would hold it: `raw` after the trim (a short row gives ""), `values` after the ticked fixes."""
    table: int
    index: int
    header: str
    raw: list
    values: list


def _check(tables: Sequence[Table]) -> list[int]:
    """Validate the tables and return the index of each id column (-1 for none)."""
    labels = [t.label for t in tables]
    dupes = sorted({x for x in labels if labels.count(x) > 1})
    if dupes:
        raise CleaningInputError(f"Two tables are called {dupes}: give each table of the set its own name (file, or file and sheet).")
    if sum(1 for t in tables if t.is_metadata) > 1:
        raise CleaningInputError("At most one table of the set is the metadata.")
    out = []
    for t in tables:
        if t.id_column is None:
            out.append(-1)
            continue
        heads = t.read.headers
        hits = [i for i, h in enumerate(heads) if h == t.id_column]
        if not hits:
            raise CleaningInputError(f"{t.label}: there is no header '{reading.spell(t.id_column)}'. The headers are: {', '.join(reading.spell(h) for h in heads)}.")
        if len(hits) > 1:
            raise CleaningInputError(f"{t.label}: the header '{reading.spell(t.id_column)}' is written {len(hits)} times, so the id column cannot be told. Decide the header items first.")
        out.append(hits[0])
    return out


def _padded_columns(auto: Automatic) -> list[list[str]]:
    width = max([len(auto.read.headers)] + [len(r) for r in auto.rows])
    return [[(row[c] if c < len(row) else "") for row in auto.rows] for c in range(width)]


def _header_of(table: Table, c: int) -> str:
    heads = table.read.headers
    return heads[c] if c < len(heads) else f"(column {c + 1})"


def _scan_distinct(values: Iterable[str]) -> dict[str, dict[str, int]]:
    """For each value that holds a character of a kind of 5.8: the keys found and how many characters of each."""
    search = _scanner().search
    found: dict[str, dict[str, int]] = {}
    for v in values:
        if search(v):
            counts: dict[str, int] = {}
            for ch in v:
                key = _key_of(ch)
                if key is not None:
                    counts[key] = counts.get(key, 0) + 1
            found[v] = counts
    return found


def _inside_values(tables: Sequence[Table], idx: Sequence[int], cols: dict[tuple[int, int], list[str]]) -> list[InsideValue]:
    per_key: dict[str, list[Occurrence]] = defaultdict(list)
    context: dict[str, bool] = defaultdict(bool)

    def note(key, table, line, column, where, value, is_id):
        after = fix_value(value, {key})
        per_key[key].append(Occurrence(table.label, line, column, where, value, vv.spelled(value), after, is_id))
        if key.startswith(OTHER_FORMAT + ":") and int(key.rsplit("U+", 1)[1], 16) in _JOINERS and _joining_context(value):
            context[key] = True

    for ti, table in enumerate(tables):
        auto = table.auto
        # the headers, as written (they are decided one by one, 5.7)
        for head in table.read.headers:
            for counts in _scan_distinct([head]).values():
                for key in counts:
                    note(key, table, table.read.header_line, head, "header", head, False)
        for c, column in sorted((k[1], v) for k, v in cols.items() if k[0] == ti):
            found = _scan_distinct(set(column))
            if not found:
                continue
            head = _header_of(table, c)
            for i, v in enumerate(column):
                counts = found.get(v)
                if counts is None:
                    continue
                for key in counts:
                    note(key, table, auto.lines[i], head, "cell", v, c == idx[ti])
    out = []
    order = list(INSIDE_KINDS)
    for key in sorted(per_key, key=lambda k: (order.index(_kind_of_key(k)), k)):
        kind = _kind_of_key(key)
        name, fix = INSIDE_KINDS[kind]
        occ = tuple(per_key[key])
        # the characters of the kind: (code point, name, count) read back from the values
        cp_counts: Counter = Counter()
        for o in occ:
            for ch in o.value:
                found = _key_of(ch)
                if found is not None and (found == key if kind == OTHER_FORMAT else _kind_of_key(found) == kind):
                    cp_counts[ord(ch)] += 1
        characters = tuple((cp, unicodedata.name(chr(cp), "CONTROL CHARACTER"), n) for cp, n in sorted(cp_counts.items()))
        ticked, note_text = True, ""
        if context[key]:
            ticked, note_text = False, "Not ticked: this character joins letters or makes an emoji in some scripts, and a value here holds such a letter or symbol."
        shown = name if kind != OTHER_FORMAT else f"{name}: U+{characters[0][0]:04X} {characters[0][1]}"
        out.append(InsideValue(key, kind, shown, fix, characters, len({(o.table, o.line, o.column) for o in occ}), sum(n for _, _, n in characters), ticked, occ, note_text))
    return out


def _suggestions(group: vv.Group, in_metadata: Collection[str]) -> tuple[Suggestion, ...]:
    """The cleaned forms of the members: the form found in the metadata first, then the most frequent, then by sort order (design 5.2)."""
    counts: Counter = Counter()
    for m in group.members:
        counts[vv.cleaned(m.value)] += max(len(m.places), 1)
    ranked = sorted(counts, key=lambda v: (v not in in_metadata, -counts[v], v))
    return tuple(Suggestion(v, vv.spelled(v), v in in_metadata, counts[v]) for v in ranked if v)


def _truncate(group: vv.Group, n: int = 5) -> vv.Group:
    return replace(group, members=tuple(vv.Member(m.value, m.places[:n]) for m in group.members))


def _group_items(raw_groups: Sequence[vv.Group], scope: str, table: Optional[str], column: Optional[str], in_metadata: Collection[str], what: str) -> list[GroupItem]:
    # a group id is made of the kind and the values only; the scope and column are added so that the same values in two columns are two items
    item_id = {g.id: _hash(scope, table, column, g.id) for g in raw_groups}
    by_value: dict[str, set] = defaultdict(set)
    for g in raw_groups:
        for m in g.members:
            by_value[m.value].add(item_id[g.id])
    items = []
    for g in raw_groups:
        tables = tuple(sorted({p[0] for m in g.members for p in m.places if p[0] is not None}))
        gid = item_id[g.id]
        overlaps = tuple(sorted({o for m in g.members for o in by_value[m.value]} - {gid}))
        items.append(GroupItem(gid, scope, table, column, g, _suggestions(g, in_metadata), tables, vv.group_sentence(_truncate(g), what), overlaps, _NAMED_STRENGTH[g.strength]))
    return items


def _mojibake(value: str) -> Optional[str]:
    """The text read the right way when `value` is UTF-8 text that was decoded as Windows-1252 or Latin-1 (`TromsÃ¸` -> `Tromsø`); None when it is not."""
    if value.isascii():
        return None
    for codec in ("cp1252", "latin-1"):
        try:
            fixed = value.encode(codec).decode("utf-8")
        except (UnicodeEncodeError, UnicodeDecodeError):
            continue
        if fixed != value:
            return fixed
    return None


def _column_items(label: str, c: int, head: str, counter: Counter, values: list[str], lines: Sequence[int]) -> list[ColumnItem]:
    out = []
    # text decoded twice
    twice = {v: _mojibake(v) for v in counter if not v.isascii()}
    twice = {v: s for v, s in twice.items() if s is not None}
    if twice:
        rows: dict[str, list[int]] = defaultdict(list)
        for i, v in enumerate(values):
            if v in twice:
                rows[v].append(lines[i])
        cv = tuple(ColumnValue(v, twice[v], tuple(rows[v])) for v in sorted(twice))
        out.append(ColumnItem(_hash("decoded_twice", label, c), "decoded_twice", label, head, c, cv, sum(counter[v] for v in twice)))
    # a decimal comma: offered only when every value that is not a missing word has the form digits,digits
    words = {w for w in MISSING_WORDS}
    comma = {v for v in counter if _DECIMAL_COMMA.fullmatch(v)}
    if comma:
        rest = [v for v in counter if v != "" and v.casefold() not in words and v not in comma]
        rows = defaultdict(list)
        for i, v in enumerate(values):
            if v in comma:
                rows[v].append(lines[i])
        cv = tuple(ColumnValue(v, v.replace(",", "."), tuple(rows[v])) for v in sorted(comma))
        others = tuple(sorted(rest))
        out.append(ColumnItem(_hash("decimal_comma", label, c), "decimal_comma", label, head, c, cv, sum(counter[v] for v in comma), not rest, others))
    return out


def _single_items(scope: str, table: Optional[str], column: Optional[str], places: Mapping[str, list], skip: Collection[str] = ()) -> list[SingleItem]:
    """The values that are in another Unicode form (not NFC) or that hold a line break; `skip` are values already in a group of the invisible-or-form kind."""
    out = []
    for v in sorted(places):
        pl = tuple(places[v])
        if v not in skip and not unicodedata.is_normalized("NFC", v):
            out.append(SingleItem(_hash("unicode_form", scope, table, column, v), "unicode_form", scope, table, column, v, vv.spelled(v), unicodedata.normalize("NFC", v), pl))
        if any(b in v for b in _LINE_BREAKS):
            out.append(SingleItem(_hash("line_break", scope, table, column, v), "line_break", scope, table, column, v, vv.spelled(v), re.sub("[" + _LINE_BREAKS + "]+", " ", v), pl))
    return out


def pair_ratio(first: str, second: str, memo: Optional[dict] = None) -> float:
    """How alike two spellings are (0 to 1), by the measure of the similar spellings (`utils.value_variants.similar_pairs`), whatever the value the user asks from."""
    held = {} if memo is None else memo.setdefault("pair_ratio", {})
    if (first, second) not in held:
        found = vv.similar_pairs({first: {"1"}, second: {"2"}}, {"1", "2"}, None, 0.0, 1 << 62).pairs
        ratio = found[0].ratio if found else 0.0
        vv.keep(held, (first, second), ratio)
        return ratio
    return held[(first, second)]


def _similar(ids: Mapping[str, list], all_tables: Collection[str], group_of: Mapping[str, set], cap: Optional[int] = None, threshold: Optional[float] = None,
             ids_by_table: Optional[Mapping[str, Collection[str]]] = None, numbers_check: bool = True, memo: Optional[dict] = None) -> Similar:
    """The similar spellings (5.9): ids that are missing from at least one file of the set, against the ids of the other files. The rule is the one function
    `utils.value_variants.similar_pairs` (D-1287: HOME's id warning calls it too, so both find the same things); this wraps its answer with the files of each id. The
    pairs of `test_lab.mismatches` come with them (lab only); `ids_by_table` says which endings and beginnings are offered for a whole table instead. `memo`: see `findings`."""
    found_in = {v: frozenset(p[0] for p in places) for v, places in ids.items()}
    cap = SIMILAR_CAP if cap is None else cap
    result = vv.similar_pairs(found_in, all_tables, group_of, SIMILAR_THRESHOLD if threshold is None else threshold, cap, numbers_check, memo)
    universe = frozenset(all_tables)
    if result.skipped:
        missing_somewhere = {v for v, t in found_in.items() if t != universe}
        unmatched = tuple((label, sum(1 for v in missing_somewhere if label in found_in[v])) for label in sorted(universe))
        return Similar(skipped=result.skipped, cap=cap, unmatched=unmatched, ids=len(found_in), candidates=len(missing_somewhere))

    members: dict = {}                               # one for each id, not one for each pair it is in
    hashes: dict = {} if memo is None else memo.setdefault("pair_id", {})

    def member(v):
        if v not in members:
            members[v] = SimilarMember(v, vv.spelled(v), tuple(sorted(found_in[v])), tuple(sorted(universe - found_in[v])), tuple(sorted(ids[v])))
        return members[v]

    def pair_id(first, second):
        found = hashes.get((first, second))
        if found is None:
            found = _hash("similar", first, second)
            vv.keep(hashes, (first, second), found)
        return found
    offered = {(a.table, a.side, a.text) for a in affixes.find(ids_by_table or {}) if not a.blocked}
    pairs = {(p.first, p.second): SimilarPair(pair_id(p.first, p.second), member(p.first), member(p.second), p.ratio, p.differ_by_one) for p in result.pairs}
    numbers_only = set(result.numbers_only)
    for m in mismatches.find(found_in, group_of, offered, numbers_only, numbers_check):
        pairs[(m.first, m.second)] = SimilarPair(pair_id(m.first, m.second), member(m.first), member(m.second), pair_ratio(m.first, m.second, memo), False, m.why, m.several)
    no_match = {v for pair in numbers_only for v in pair if len(found_in[v]) == 1}
    return Similar(tuple(pairs.values()), result.compared, numbers_only=len(no_match))


def findings(tables: Sequence[Table], *, ticked: Optional[Iterable[str]] = None, similar: bool = True, what: str = "id", similar_cap: Optional[int] = None,
             similar_threshold: Optional[float] = None, numbers_check: bool = True, memo: Optional[dict] = None) -> Findings:
    """The findings of the set check over `tables` (design 5): the facts of each table, the kinds of 5.8 with counts, the groups of ids across all the files, the groups
    inside each column, the single values with a problem, the problems of whole columns, the repeats made by the trim or a fix, the similar spellings, the headers for
    the user to decide; and `items`, the things to decide in order. Pure: it reads the cells it is given and returns values.

    `ticked` are the keys of the fixes of 5.8 the id findings are made after (default: the default ticks of `Findings.inside_values`); `similar` False leaves the similar
    spellings out; `what` is the word the weak kinds use ("Possibly the same id"); `similar_cap` is the number of candidate pairs the similar check looks at (default `SIMILAR_CAP`; a test
    gives a small one, so that no huge file is made); `numbers_check` False leaves out every pair that differs only in its numbers; `similar_threshold` is how alike two spellings must be (default `SIMILAR_THRESHOLD`; the user's value). `memo`: a dict the caller keeps between checks of almost the same tables, so that the same pair of ids is not measured again; it never changes the result. Raises CleaningInputError for tables that cannot be checked."""
    tables = list(tables)
    idx = _check(tables)
    # the cells after the trim, one list for each column
    raw_cols: dict[tuple[int, int], list[str]] = {}
    for ti, t in enumerate(tables):
        for c, col in enumerate(_padded_columns(t.auto)):
            raw_cols[(ti, c)] = col
    inside = _inside_values(tables, idx, raw_cols)
    defaults = frozenset(i.key for i in inside if i.ticked)
    known = {i.key for i in inside}
    if ticked is None:
        ticked_set = defaults
    else:
        ticked_set = frozenset(ticked)
        unknown = sorted(ticked_set - known)
        if unknown:
            raise CleaningInputError(f"Fixes to tick that were not found in these files: {unknown}. The kinds found are {sorted(known)}.")
    # the columns as the copy would hold them
    cols: list[_Column] = []
    for (ti, c), col in raw_cols.items():
        if ticked_set:
            fixmap = {v: fix_value(v, ticked_set) for v in set(col) if _scanner().search(v)}
            vals = [fixmap.get(v, v) for v in col] if fixmap else col
        else:
            vals = col
        cols.append(_Column(ti, c, _header_of(tables[ti], c), col, vals))
    by_table: dict[int, list[_Column]] = defaultdict(list)
    for col in cols:
        by_table[col.table].append(col)

    id_tables = [ti for ti in range(len(tables)) if idx[ti] >= 0]
    meta = next((ti for ti in id_tables if tables[ti].is_metadata), None)
    # ---- the ids of the set
    id_places: dict[str, list] = defaultdict(list)          # id -> [(table label, line)]
    per_table_ids: dict[int, dict[str, list[int]]] = {}
    empty: dict[int, list[int]] = {}
    for ti in id_tables:
        column = by_table[ti][idx[ti]].values
        lines = tables[ti].auto.lines
        seen: dict[str, list[int]] = defaultdict(list)
        e = []
        for i, v in enumerate(column):
            if v == "" or not vv.cleaned(v):
                e.append(lines[i])
                continue
            seen[v].append(lines[i])
            id_places[v].append((tables[ti].label, lines[i]))
        per_table_ids[ti] = seen
        empty[ti] = e
    meta_ids = set(per_table_ids[meta]) if meta is not None else set()
    meta_clean = {vv.cleaned(v) for v in meta_ids}
    id_groups_raw = vv.variant_groups(id_places)
    group_items = _group_items(id_groups_raw, "ids", None, None, meta_clean, what)
    group_of: dict[str, set] = defaultdict(set)
    for g in id_groups_raw:
        for m in g.members:
            group_of[m.value].add(g.id)
    labels = [tables[ti].label for ti in id_tables]
    # the set check: counts, and the ids each table lacks
    counts_ids, missing = [], []
    for ti in id_tables:
        t = tables[ti]
        counts_ids.append(IdCounts(t.label, len(t.auto.rows), len(per_table_ids[ti]), tuple(empty[ti])))
        lacking = sorted(v for v, p in id_places.items() if v not in per_table_ids[ti])
        missing.append(MissingIds(t.label, tuple((v, tuple(sorted({p[0] for p in id_places[v]}))) for v in lacking)))
    # ---- the fields, column by column
    singles: list[SingleItem] = []
    column_items: list[ColumnItem] = []
    field_groups: list[GroupItem] = []
    info: dict[int, dict] = {ti: {"missing": [], "few": []} for ti in range(len(tables))}
    id_single_places: dict[str, list] = defaultdict(list)
    for ti, t in enumerate(tables):
        lines = t.auto.lines
        for col in by_table[ti]:
            counter = Counter(col.values)
            is_id = col.index == idx[ti]
            found_words = {v: n for v, n in counter.items() if v != "" and v.casefold() in MISSING_WORDS}
            if found_words:
                info[ti]["missing"].append(MissingWords(col.header, tuple(sorted(found_words.items()))))
            nonempty = {v: n for v, n in counter.items() if v != ""}
            if not is_id and 1 <= len(nonempty) <= FEW_VALUES:
                info[ti]["few"].append(FewValues(col.header, tuple(sorted(nonempty.items()))))
            interesting = {v for v in counter if v != "" and (not v.isascii())}
            for v in counter:
                if any(b in v for b in _LINE_BREAKS):
                    interesting.add(v)
            if interesting and not is_id:
                places: dict[str, list] = defaultdict(list)
                for i, v in enumerate(col.values):
                    if v in interesting:
                        places[v].append((t.label, lines[i]))
                singles.extend(_single_items("field", t.label, col.header, places))
            elif interesting and is_id:
                for i, v in enumerate(col.values):
                    if v in interesting:
                        id_single_places[v].append((t.label, lines[i]))
            column_items.extend(_column_items(t.label, col.index, col.header, counter, col.values, lines))
            if not is_id and len(counter) > 1:
                where = {v: [(t.label, None)] for v in counter if v != ""}
                raw = vv.variant_groups(where, FIELD_KINDS)
                if raw:
                    rows_of: dict[str, list] = defaultdict(list)
                    wanted = {m.value for g in raw for m in g.members}
                    for i, v in enumerate(col.values):
                        if v in wanted:
                            rows_of[v].append((t.label, lines[i]))
                    full = [replace(g, members=tuple(vv.Member(m.value, tuple(rows_of[m.value])) for m in g.members)) for g in raw]
                    field_groups.extend(_group_items(full, "field", t.label, col.header, (), what))
    in_id_group = {m.value for g in id_groups_raw if g.kind == vv.INVISIBLE_OR_FORM for m in g.members}
    id_singles = _single_items("ids", None, None, id_single_places, skip=in_id_group)
    in_field_group: dict = {}
    for gi in field_groups:
        if gi.group.kind == vv.INVISIBLE_OR_FORM:
            for m in gi.group.members:
                in_field_group.setdefault((gi.table, gi.column), set()).add(m.value)
    singles = [s for s in singles if s.value not in in_field_group.get((s.table, s.column), ())]
    singles = sorted(id_singles + singles, key=lambda s: (s.scope != "ids", s.kind, s.table or "", s.column or "", s.value))
    column_items.sort(key=lambda c: (c.kind, c.table, c.column_index))
    # ---- repeats
    repeats, data_repeats = [], {}
    for ti in id_tables:
        t = tables[ti]
        auto = t.auto
        raw_by_line = dict(zip(t.read.lines, t.read.rows))
        id_col = idx[ti]
        fixed = by_table[ti][id_col].values
        trimmed = by_table[ti][id_col].raw
        by_id: dict[str, list[int]] = defaultdict(list)
        for i, v in enumerate(fixed):
            if v != "" and vv.cleaned(v):
                by_id[v].append(i)
        several = {v: rows for v, rows in by_id.items() if len(rows) > 1}
        if not t.is_metadata:
            ident = []
            rowset: dict[tuple, list[int]] = defaultdict(list)
            for v, rows in several.items():
                for i in rows:
                    rowset[tuple(col.values[i] for col in by_table[ti])].append(auto.lines[i])
            ident = tuple(tuple(ls) for key, ls in sorted(rowset.items(), key=lambda kv: kv[1]) if len(ls) > 1)
            data_repeats[ti] = DataRepeats(len(several), sum(len(r) for r in several.values()), ident)
            continue
        for v in sorted(several):
            rows = several[v]
            raw_ids = [raw_by_line[auto.lines[i]][id_col] if id_col < len(raw_by_line[auto.lines[i]]) else "" for i in rows]
            created = []
            if len(set(raw_ids)) > len(set(trimmed[i] for i in rows)):
                created.append("trim")
            if len(set(trimmed[i] for i in rows)) > 1:
                created.append("fix")
            values_rows = [tuple(col.values[i] for col in by_table[ti]) for i in rows]
            differing = tuple(by_table[ti][c].header for c in range(len(by_table[ti])) if len({r[c] for r in values_rows}) > 1)
            repeats.append(Repeat(_hash("repeat", t.label, v), t.label, v, tuple(auto.lines[i] for i in rows), tuple(dict.fromkeys(raw_ids)), tuple(created),
                                  not differing, differing, True))
    # ---- similar spellings
    sim = (_similar(id_places, labels, group_of, similar_cap, similar_threshold, {tables[ti].label: sorted(per_table_ids[ti]) for ti in id_tables}, numbers_check=numbers_check, memo=memo)
           if similar else Similar())
    # ---- the information of each table
    table_findings = []
    for ti, t in enumerate(tables):
        r = t.read
        marked = tuple(([t.id_column] if t.id_column else []) + list(t.marked))
        table_findings.append(TableFindings(
            t.label, len(t.auto.rows), len(by_table[ti]), t.id_column, t.is_metadata, r.width_problems, t.auto.header_items, tuple(info[ti]["missing"]), tuple(info[ti]["few"]),
            data_repeats.get(ti), r.shown_stored, r.damage, r.unrendered_formats, reading.xls_items(r, marked)))
    total = Counts()
    for t in tables:
        c = t.auto.counts
        total = Counts(total.end_spaces + c.end_spaces, total.bom + c.bom, total.windows_line_ends + c.windows_line_ends, total.old_mac_line_ends + c.old_mac_line_ends,
                       total.empty_lines + c.empty_lines)
    groups = sorted(group_items + field_groups, key=lambda g: (CATEGORY_ORDER.index(g.category), g.scope != "ids", g.table or "", g.column or "", g.group.members[0].value))
    items = _items(groups, singles, column_items, repeats, table_findings, sim)
    return Findings(tuple(table_findings), total, tuple(inside), ticked_set, SetCheck(tuple(counts_ids), tuple(missing)), tuple(groups), tuple(singles), tuple(column_items),
                    tuple(repeats), sim, items)


def _items(groups, singles, column_items, repeats, table_findings, sim) -> tuple[Item, ...]:
    out: list[Item] = []
    for g in groups:
        out.append(Item(g.id, g.category, g.table, g))
    for s in singles:
        out.append(Item(s.id, "single", s.table, s))
    for c in column_items:
        out.append(Item(c.id, "column", c.table, c))
    for r in repeats:
        out.append(Item(r.id, "repeat", r.table, r))
    for tf in table_findings:
        for h in tf.header_items:
            out.append(Item(_hash("header", tf.label, h.column, h.header), "header", tf.label, h))
        for s in tf.shown_stored:
            out.append(Item(_hash("shown_stored", tf.label, s.column), "excel", tf.label, s))
        for d in tf.damage:
            out.append(Item(_hash("damage", tf.label, d.kind, d.line, d.column), "excel", tf.label, d))
        for x in tf.xls_whole_numbers:
            out.append(Item(_hash("xls_whole", tf.label, x.column), "excel", tf.label, x))
    for p in sim.pairs:
        out.append(Item(p.id, "similar", None, p))
    return tuple(sorted(out, key=lambda i: CATEGORY_ORDER.index(i.category)))   # stable: the order within a category is the order made above


def similar_sentence(pair: SimilarPair) -> str:
    """The words under a similar-spelling pair (design 5.9; PROVISIONAL, read by the owner in TL-W): a guess, and the risk."""
    both = f"`{pair.first.spelled}` and `{pair.second.spelled}`"
    if pair.why:
        said = f"{pair.why}: {both} (a guess). They may be two different entities."
        for value, others in pair.several:
            said += f" `{vv.spelled(value)}` fits several: {', '.join(f'`{vv.spelled(o)}`' for o in others)}. The tool chooses none."
        return said
    how = "They differ by one character" if pair.differ_by_one else "They are written almost the same"
    return f"{how}: {both} (a guess, {int(round(pair.ratio * 100))}% alike). They may be two different entities."
