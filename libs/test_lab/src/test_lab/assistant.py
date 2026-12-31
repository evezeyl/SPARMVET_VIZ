"""The cleaning assistant: decisions, Undo log, open count, and the ONE pass that writes the corrected copies and their records (TL5b).

Design: `.claude/design/studies/testlab_2026-12/round4/design.md`, sections 5.2 to 5.6 (decisions, when and what is written, revert and replay), 5.7, 5.8,
section 13 (tests) and the TL5b row of section 14. Decisions: D-1175 (ids are corrected in the FILES, never as a recipe step), D-1179 (the copy is written only when
every item is decided, "keep separate" counts; a table of id changes id_before -> id_after; the decisions are recorded), D-1180 (earlier choices are reused only when
the user says yes; a decision can be reverted; one run is expected), D-1186 and D-1192 (characters inside a value: offered ticked, one click accepts all, each kind
can be unticked, everything in the change table), D-1187 and D-1193 (similar spellings always listed, a suggestion only, never in bulk), D-1189 (e) (field items
block the copy too), D-1184 (built after BLUEPRINT S8b).

What a `Run` is: the tables of one set check (`Source`: the original file and the `cleaning.Table` of TL4 and TL5a), and a LOG of what the user did, in order. Nothing
else is state: the cells of the copy, the items still open and the change tables are computed from the tables and the log, so the same files and the same log give
the same bytes (the order of the files does not count; a time is written only in the log of `decisions.yaml`). The app keeps nothing after the run (ADR-084 section 1):
the record (`decisions.yaml`) is a file the user holds and gives back.

The log holds five kinds of entry: `fixes` (the user's one click "Accept the ticked fixes": the ticked kinds of 5.8 are fixed, the unticked are kept as written),
`undo_fix` (a kind back to "not decided"), `decide` (one item), `bulk` (every open group of one kind and scope, one entry naming the items; never for similar
spellings), `undo` (a decision reverted: its item is open again). A decision is applied by the VALUES it names (the member values of a group, the cell it types, ...),
so it is checked before it is applied: when an Undo leaves a later decision naming values that are no longer there, that decision is reverted too, with its own log
entry that says why (never silently).

The items: the findings of TL5a (`cleaning.findings`) made again on the cells as the copy would hold them (the re-check of design 5.2): a decided group that became one
value is gone; a repeat made by a decision is a new item. An item is decided when a decision names it with the same values (its id and its signature); an item whose
values changed is open again. A kind of 5.8 that is not yet accepted is viewed as the copy would hold it with the default tick (TL5a), and blocks the copy.

The one pass (`Run.write`): refused while anything is open (D-1179) and into a folder that is not new or empty (so a user's file is never written over); the copies
(UTF-8, LF, no byte-order mark, tab-separated, a quote only around a cell holding a tab, a quote or a line break), `changes.tsv` (every changed cell, header and removed
row, one row per step, chained), `id_changes.tsv` (derived from `changes.tsv`: the id cells, from the text as read to the text written), `decisions.yaml` (the record:
first line the firewall of ADR-084 section 4) and `report.txt`. A test applies `changes.tsv` to the originals with an applier written apart and must get the copies byte for byte.

Reuse (D-1180): `reuse_plan(record)` says, without changing anything, which files are the same (SHA-256), which changed, and which earlier choices would apply (the
same item with the same values is found again and is open); `reuse(plan)` applies them only when the user says yes. The new record names the copies the earlier one wrote.

PROVISIONAL (an agent's choices; the owner has not read them; listed in the report of the slice): the place of this module (the design names `test_lab.cleaning`); the
choices of each kind of item (`CHOICES`); bulk per kind AND scope (ids, or the field columns); bulk refused when two of its groups share a value (a design detail of this module, not a decision of the owner: D-1205 answers question 144 for HOME's warning only);
a header that equals another after the trim offers only "rename"; a typed value is refused when it is empty, starts or ends with a space, holds a character of 5.8 or a
line break; the `.xls` choice "I will save it as .xlsx and add it again" is not a decision here (the user removes the file from the set); the column `by` of
`changes.tsv` has a third value "reader" (an Excel cell written as text by the reader of TL4) and a column `column_number`; a row of another width is written as it
is; the words of the messages and of `report.txt` (read by the owner in TL-W).

Open question, not decided here (`FOR_EVE/QUESTIONS.md`): 146 (the anonymiser). Overlapping groups: D-1205 decides HOME's warning (one line per kind, even when one group holds
the other); here both are items, and deciding one changes the values of the other, which then is a new item or is gone; the refusal of a bulk over groups that share a
value is a design detail of this module, listed as PROVISIONAL above. The capitals kind uses lower() after NFC (D-1201, answer to 143).

Consumed by: `app/testlab` (TL9). If deleted: TEST_LAB cannot write a corrected copy.
"""
# @deps
# provides: class:Run, class:Source, class:LogEntry, class:OpenCount, class:Written, class:ReusePlan, class:AssistantError, class:WriteRefused, function:read_record, function:record_yaml, function:typed_problem, constant:CHOICES, constant:RECORD_FIRST_LINE
# consumes: test_lab.affixes (find, strip), test_lab.change_tables (the change tables), test_lab.cleaning (findings, fix_value, inside_keys, Table), test_lab.reading (Automatic, Read, header_items, rules), utils.value_variants (cleaned, spelled, STRIP_SET, RULES_VERSION), utils.timestamps (now_iso), pyyaml (safe_load of a record), standard library
# consumed_by: libs/test_lab/tests/test_assistant.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md#5, .claude/design/studies/testlab_2026-12/round4/design.md#13, D-1175, D-1179, D-1180, D-1186, D-1187, D-1189, D-1192, D-1193
# @end_deps
from __future__ import annotations

import hashlib
import re
import unicodedata
from dataclasses import dataclass, replace
from importlib import metadata
from pathlib import Path
from typing import Callable, Iterable, Mapping, Optional, Sequence

import yaml

from test_lab import affixes, cleaning, reading
from test_lab.change_tables import CHANGE_COLUMNS, ID_CHANGE_COLUMNS, change_row, id_change_row, tsv_bytes, tsv_line
from test_lab.cleaning import ColumnItem, GroupItem, Linked, LostPartner, Repeat, SimilarPair, SingleItem
from test_lab.reading import Damage, HeaderItem, ShownStored, XlsWholeNumbers
from utils import timestamps
from utils.portable_names import fold_key
from utils.strict_yaml import load_no_shortcuts
from utils import value_variants as vv

RECORD_FIRST_LINE = "# NOT a data analysis recipe. Decisions of the TEST_LAB set check; read by TEST_LAB only."
RECORD_FORMAT = 1
RECORD_FILES = ("changes.tsv", "id_changes.tsv", "decisions.yaml", "report.txt")

# the choices (the words on a screen are TL-W's)
USE, TYPE, KEEP, LEAVE = "use", "type", "keep", "leave"
CONVERT, KEEP_LINE, KEEP_ALL = "convert", "keep_line", "keep_all"
CLEAN, RENAME = "clean", "rename"
AS_SHOWN, AS_STORED, NOT_SAME = "as_shown", "as_stored", "not_same"
CHOICES: dict[str, tuple[str, ...]] = {
    "GroupItem": (USE, TYPE, KEEP),
    "SingleItem": (USE, TYPE, LEAVE),
    "ColumnItem": (CONVERT, LEAVE),
    "Repeat": (KEEP_LINE, KEEP_ALL),
    "HeaderItem": (CLEAN, KEEP, RENAME),            # a header equal to another after the trim: RENAME only
    "ShownStored": (AS_SHOWN, AS_STORED),
    "Damage": (TYPE, LEAVE),
    "XlsWholeNumbers": (AS_STORED,),
    "SimilarPair": (USE, NOT_SAME),
    "LostPartner": (LEAVE,),
}
# the kinds of 5.8 in the change table (PROVISIONAL words)
_FIX_RULE = {
    cleaning.NO_BREAK_SPACE: "no-break space to a space",
    cleaning.OTHER_SPACE: "unusual space to a space",
    cleaning.ZERO_WIDTH: "zero-width character removed",
    cleaning.SOFT_HYPHEN: "soft hyphen removed",
    cleaning.DIRECTION_MARK: "direction mark removed",
    cleaning.CONTROL: "control character removed",
}
_BREAK = re.compile(r"\r\n|\r|\n")
_LINE_BREAKS = "\n\r" + chr(0x2028) + chr(0x2029)
PENDING, ACCEPTED, KEPT = "pending", "accepted", "kept"


def numbers_only_line(ids: int, check: bool = True) -> str:
    """The one line about the ids without a match that differ only in their numbers from another id and get no suggestion for it; with the check for a typing error turned
    off it says so."""
    what = "1 id without a match differs" if ids == 1 else f"{ids:,} ids without a match differ"
    pairs = f"{what} only in the numbers from other ids"
    if not check:
        return f"The check for a typing error in the numbers is off: {pairs}, and no suggestion is made for that."
    return f"{pairs}: no suggestion is made for those pairs (only for one different digit, or two swapped neighbours, between two ids without a match)."


class AssistantError(ValueError):
    """A request the assistant refuses, with a plain message (`str(error)`)."""


class WriteRefused(AssistantError):
    """The copy is not written (an item is open, a kind of 5.8 is not accepted, the folder is not new or empty, two copies would have one name)."""



@dataclass(frozen=True)
class Source:
    """One table of the run: `path` is the user's original file (read, never written), `table` the `cleaning.Table` made from it by TL4 (`reading.automatic`)."""
    path: Path
    table: cleaning.Table


@dataclass(frozen=True)
class TableNow:
    """One table as the copies would hold it with the decisions in force: its label, its column names, the position of its id column (-1: it has none), its rows
    (the removed ones left out) and whether it is a metadata table. A copy: changing it changes nothing in the run."""
    label: str
    headers: tuple
    id_column: int
    rows: tuple
    is_metadata: bool


@dataclass(frozen=True)
class Glance:
    """What there was after some of the decisions of a run: every item, and the ids of those not answered."""
    items: tuple
    open: frozenset


@dataclass(frozen=True)
class LogEntry:
    """One entry of the Undo log (design 5.3). `number` counts from 1; `time` comes from the run's clock. The other fields depend on `action`."""
    number: int
    time: str
    action: str                                   # fixes, undo_fix, decide, bulk, undo
    item: Optional[str] = None                    # decide: the item id
    category: Optional[str] = None
    kind: Optional[str] = None                    # decide: the payload class ("GroupItem", ...); bulk: the group kind
    scope: Optional[str] = None                   # bulk: "ids" or "field"
    choice: Optional[str] = None
    value: Optional[str] = None                   # USE, TYPE (one value), RENAME
    typed: tuple[tuple[str, str], ...] = ()       # TYPE of a group: (member, typed)
    line: Optional[int] = None                    # KEEP_LINE
    signature: Optional[str] = None
    names: tuple = ()                             # what the decision names: ((value, spelled, ((table, line), ...)), ...)
    bulk: tuple[tuple[str, str, Optional[str]], ...] = ()     # bulk: (item, signature, value used)
    accepted: tuple[str, ...] = ()                # fixes
    kept: tuple[str, ...] = ()                    # fixes
    key: Optional[str] = None                     # undo_fix
    undoes: Optional[int] = None                  # undo
    reason: Optional[str] = None                  # undo: "by the user", or why it was reverted with another
    reused_from: Optional[int] = None
    similar_from: Optional[str] = None            # a "leave it" about an id left alone: the value of the similar spellings when it was taken ("0.70")
    numbers_from: Optional[bool] = None           # and whether the check for a typing error in the numbers was on then
    why: Optional[str] = None                     # a pair that was suggested for another reason than alike spellings (test_lab.mismatches): the reason it gave
    effects: tuple = ()                           # decide, bulk: (item, _Effect) for each item: what the decision does, made when it was decided


@dataclass(frozen=True)
class OpenCount:
    """What is still open (design 5.6: always visible): items to decide, items decided, kinds of 5.8 not yet accepted. The copy is written only when `total` is 0."""
    items_open: int
    items_decided: int
    kinds_pending: int

    @property
    def total(self) -> int:
        return self.items_open + self.kinds_pending


@dataclass(frozen=True)
class Written:
    """What one pass wrote: `files` (name -> path) and `sha256` (name -> hex digest), the counts of the two change tables."""
    folder: Path
    files: dict
    sha256: dict
    changes: int
    id_changes: int


@dataclass(frozen=True)
class ReuseDecision:
    number: int
    kind: Optional[str]
    choice: Optional[str]
    names: tuple
    applies: bool
    reason: str


@dataclass(frozen=True)
class ReusePlan:
    """What a record would do on this run if the user says "Reuse" (nothing is applied by the plan). `files` are (table, status) with status "same" (same content),
    "changed", "new"; `missing` the record's tables not in the run; `kinds` the kinds of 5.8 whose recorded choice applies; `decisions` every earlier decision, with
    `applies` and the reason; `note` a sentence when the rules or the Unicode version differ."""
    base: int
    files: tuple[tuple[str, str], ...]
    missing: tuple[str, ...]
    kinds: tuple[tuple[str, str], ...]
    decisions: tuple[ReuseDecision, ...]
    note: Optional[str]
    replaces: tuple[tuple[str, str], ...]
    entries: tuple[LogEntry, ...]
    similar_threshold: float                      # the value of the similar spellings the run has after "Reuse"
    similar_note: str                             # which value the record used, and whether reusing it sets that value
    numbers_check: bool = True                    # the check for a typing error in the numbers after "Reuse" (the record's own)

    @property
    def applies(self) -> int:
        return sum(1 for d in self.decisions if d.applies)


# ---- the effect of a decision: what it names, what it changes ------------------------------------------------------------------------

@dataclass(frozen=True)
class _Effect:
    """`target`: "ids" (the id column of every table), "field" (`table`, `column`), "cells" (`table`: `cells` (line, column, before, after)), "header" (`table`,
    `column`: `before`, `after`), "row" (`table`: the id `before` is kept on `line` only), "affix" (`table`: the text `before` is removed from the side `after` of every id that
    has it when the effect is applied, a rule and not a list of values, so that a change of the character fixes does not undo it). `names` are the values that must be in the target
    for the decision to apply; `mapping` (before, after) the values it changes."""
    target: str
    rule: str
    table: Optional[str] = None
    column: Optional[int] = None
    names: tuple[str, ...] = ()
    mapping: tuple[tuple[str, str], ...] = ()
    cells: tuple[tuple[int, int, str, str], ...] = ()
    before: Optional[str] = None
    after: Optional[str] = None
    line: Optional[int] = None


@dataclass
class _Tab:
    source: Source
    label: str
    read: reading.Read
    headers: list
    idcol: int
    marked: tuple
    rows: list
    lines: list
    alive: list
    by_line: dict


@dataclass
class _Change:
    table: str
    line: int
    col: Optional[int]
    before: str
    after: str
    rule: str
    by: str
    decision: str
    seq: int


@dataclass
class _State:
    tabs: list
    changes: list
    findings: cleaning.Findings
    failed: list                                   # active decisions whose names are not there (they are reverted by the run, with a log entry)
    decided: dict                                  # item id -> decision number
    numbers: dict                                  # item id -> its number in the list (1-based)


def _h(*parts) -> str:
    return hashlib.sha256(repr(parts).encode("utf-8", "surrogatepass")).hexdigest()[:16]


def _signature(payload) -> str:
    """The values of an item: an item whose values changed is not the item a decision named (a group with a new member, a column with a new value)."""
    if isinstance(payload, GroupItem):
        return _h("group", payload.scope, payload.table, payload.column, payload.group.kind, tuple(sorted(m.value for m in payload.group.members)))
    if isinstance(payload, SingleItem):
        return _h("single", payload.kind, payload.scope, payload.table, payload.column, payload.value)
    if isinstance(payload, ColumnItem):
        return _h("column", payload.kind, payload.table, payload.column_index, tuple(sorted(v.value for v in payload.values)), payload.convertible)
    if isinstance(payload, Repeat):
        return _h("repeat", payload.table, payload.value, payload.lines)
    if isinstance(payload, HeaderItem):
        return _h("header", payload.column, payload.header, payload.kinds)
    if isinstance(payload, ShownStored):
        return _h("shown", payload.column, payload.cells)
    if isinstance(payload, Damage):
        return _h("damage", payload.kind, payload.line, payload.column, payload.stored)
    if isinstance(payload, XlsWholeNumbers):
        return _h("xls", payload.column, payload.count)
    if isinstance(payload, SimilarPair):
        return _h("similar", payload.first.value, payload.second.value)
    if isinstance(payload, LostPartner):
        return _h("lost", payload.table, payload.value, payload.was, tuple((x.table, x.was, x.now, x.same) for x in payload.linked))
    raise AssistantError(f"An item of an unknown kind: {type(payload).__name__}.")


def _choices_of(payload) -> tuple[str, ...]:
    kind = type(payload).__name__
    if isinstance(payload, HeaderItem) and "same_after_trim" in payload.kinds:
        return (RENAME,)
    if isinstance(payload, ColumnItem) and not payload.convertible:
        return (LEAVE,)
    return CHOICES[kind]


def _checked_threshold(value) -> float:
    try:
        number = -1.0 if isinstance(value, bool) else float(value)
    except (TypeError, ValueError):
        number = -1.0
    if not 0.0 < number <= 1.0:
        raise AssistantError(f"How alike two spellings must be is a number above 0 and at most 1, not `{value}`.")
    return round(number, 2)


def _recorded_threshold(data: dict) -> float:
    """The value a record was made with; a record without it was made with the fixed value of then."""
    return _checked_threshold(data["similar_threshold"]) if "similar_threshold" in data else cleaning.SIMILAR_THRESHOLD_BEFORE


def typed_problem(value: str) -> Optional[str]:
    """Why a typed value cannot be written (PROVISIONAL), or None: empty, a space at an end, a character of 5.8, a line break."""
    if value == "":
        return "A typed value cannot be empty."
    if value.strip(vv.STRIP_SET) != value:
        return f"The typed value `{vv.spelled(value)}` starts or ends with a space; the copy trims every cell."
    if cleaning.inside_keys(value):
        return f"The typed value `{vv.spelled(value)}` holds an invisible or unusual character."
    if any(b in value for b in _LINE_BREAKS):
        return f"The typed value `{vv.spelled(value)}` holds a line break."
    return None


def _clean_header(header: str) -> str:
    keys = cleaning.inside_keys(header)
    fixed = cleaning.fix_value(header, keys) if keys else header
    return fixed.strip(vv.STRIP_SET)


def _fix_rule(keys: Iterable[str]) -> str:
    parts = []
    for key in keys:
        kind = key.split(":", 1)[0]
        parts.append(f"{key.split(':', 1)[1]} removed" if kind == cleaning.OTHER_FORMAT else _FIX_RULE[kind])
    return "inside values: " + "; ".join(parts)


def _n(count: int, word: str, plural: Optional[str] = None) -> str:
    """`1 cell`, `2 cells`: the count with its word in the right number."""
    return f"{count} {word if count == 1 else (plural or word + 's')}"


# ---- the record: a small YAML writer that escapes every invisible character -----------------------------------------------------------

def _escape(text: str) -> str:
    """A YAML double-quoted scalar. Letters stay readable (`Tromsø`); every character that cannot be seen (control, format, line and paragraph separators,
    spaces other than the plain space, private use, unassigned, a combining mark of a text not in the one-letter form) is written as an escape, so the record
    holds no invisible character and reads back the exact text (PyYAML writes such characters as they are, and changes U+0085)."""
    marks = not unicodedata.is_normalized("NFC", text)
    out = ['"']
    for ch in text:
        cat = unicodedata.category(ch)
        code = ord(ch)
        if ch == "\\":
            out.append("\\\\")
        elif ch == '"':
            out.append('\\"')
        elif cat in ("Cc", "Cf", "Cn", "Co", "Cs", "Zl", "Zp") or (cat == "Zs" and ch != " ") or (marks and cat in ("Mn", "Mc", "Me")) or code == 0xFEFF:
            out.append(f"\\u{code:04X}" if code <= 0xFFFF else f"\\U{code:08X}")
        else:
            out.append(ch)
    out.append('"')
    return "".join(out)


def _scalar(value) -> str:
    if value is None:
        return "null"
    if value is True:
        return "true"
    if value is False:
        return "false"
    if isinstance(value, int):
        return str(value)
    return _escape(str(value))


def _emit(value, indent: int = 0, spaced: bool = False) -> list[str]:
    pad = " " * indent
    lines: list[str] = []
    if isinstance(value, dict):
        if not value:
            return [pad + "{}"]
        for key, item in value.items():
            if isinstance(item, (dict, list)) and item:
                lines.append(f"{pad}{key}:")
                lines.extend(_emit(item, indent + 2, spaced=(key == "log")))      # a blank line between the decisions of the log, to be read (item 334)
            elif isinstance(item, (dict, list)):
                lines.append(f"{pad}{key}: {'{}' if isinstance(item, dict) else '[]'}")
            else:
                lines.append(f"{pad}{key}: {_scalar(item)}")
        return lines
    if isinstance(value, list):
        if not value:
            return [pad + "[]"]
        for position, item in enumerate(value):
            if spaced and position:
                lines.append("")
            if isinstance(item, (dict, list)) and item:
                sub = _emit(item, indent + 2)
                lines.append(pad + "- " + sub[0][indent + 2:])
                lines.extend(sub[1:])
            else:
                lines.append(f"{pad}- {_scalar(item) if not isinstance(item, (dict, list)) else ('{}' if isinstance(item, dict) else '[]')}")
        return lines
    return [pad + _scalar(value)]


def record_yaml(data: dict) -> str:
    """The text of a record: the firewall line, then `data` (dicts, lists, strings, ints, booleans, None) with every string double-quoted and escaped."""
    return RECORD_FIRST_LINE + "\n" + "\n".join(_emit(data)) + "\n"


def read_record(record) -> dict:
    """A decision record given back by the user (a path or its text). Raises AssistantError when it is not a record of this tool."""
    text = Path(record).read_text(encoding="utf-8") if isinstance(record, Path) else str(record)
    if not text.startswith(RECORD_FIRST_LINE):
        raise AssistantError("This file is not a decision record of the TEST_LAB set check (its first line is not the record's).")
    try:
        data = load_no_shortcuts(text)
    except yaml.YAMLError as exc:
        raise AssistantError(f"The decision record cannot be read: {exc}.") from exc
    if not isinstance(data, dict) or data.get("format") != RECORD_FORMAT:
        raise AssistantError(f"The decision record has another format ({data.get('format') if isinstance(data, dict) else None}); this tool reads format {RECORD_FORMAT}.")
    return data


def _entry_dict(e: LogEntry) -> dict:
    d: dict = {"number": e.number, "time": e.time, "action": e.action}
    for name in ("item", "category", "kind", "scope", "choice", "value", "line", "signature", "key", "undoes", "reason", "reused_from", "similar_from", "numbers_from", "why"):
        v = getattr(e, name)
        if v is not None:
            d[name] = v
    if e.typed:
        d["typed"] = [{"member": m, "member_spelled": vv.spelled(m), "typed": t} for m, t in e.typed]
    if e.names:
        d["names"] = [{"value": v, "spelled": s, "places": [{"table": t, "line": ln} for t, ln in p]} for v, s, p in e.names]
    if e.bulk:
        d["items"] = [{"item": i, "signature": s, "value": v} for i, s, v in e.bulk]
    if e.action == "fixes":
        d["accepted"] = list(e.accepted)
        d["kept"] = list(e.kept)
    if e.effects:
        d["effects"] = [_effect_dict(i, eff) for i, eff in e.effects]
    return d


def _effect_dict(item: str, eff: "_Effect") -> dict:
    """What a decision does, in the record (for a reader; a reuse decides again from the items and never replays this)."""
    d: dict = {"item": item, "target": eff.target, "rule": eff.rule}
    if eff.table is not None:
        d["table"] = eff.table
    if eff.column is not None:
        d["column_number"] = eff.column + 1
    if eff.mapping:
        d["values"] = [{"before": b, "after": a, "before_spelled": vv.spelled(b), "after_spelled": vv.spelled(a)} for b, a in eff.mapping]
    if eff.cells:
        d["cells"] = [{"line": ln, "column_number": c + 1, "before": b, "after": a} for ln, c, b, a in eff.cells]
    if eff.target == "affix":
        d["text"], d["side"] = eff.before, eff.after
    else:
        if eff.before is not None:
            d["before"] = eff.before
        if eff.after is not None:
            d["after"] = eff.after
    if eff.line is not None:
        d["line"] = eff.line
    return d


def _entry_from(d: dict) -> LogEntry:
    return LogEntry(
        number=d["number"], time=d.get("time", ""), action=d["action"], item=d.get("item"), category=d.get("category"), kind=d.get("kind"), scope=d.get("scope"),
        choice=d.get("choice"), value=d.get("value"), typed=tuple((t["member"], t["typed"]) for t in d.get("typed", [])), line=d.get("line"),
        signature=d.get("signature"), names=tuple((n["value"], n.get("spelled", ""), tuple((p["table"], p["line"]) for p in n.get("places", []))) for n in d.get("names", [])),
        bulk=tuple((i["item"], i["signature"], i.get("value")) for i in d.get("items", [])), accepted=tuple(d.get("accepted", [])), kept=tuple(d.get("kept", [])),
        key=d.get("key"), undoes=d.get("undoes"), reason=d.get("reason"), reused_from=d.get("reused_from"),
        similar_from=d.get("similar_from"), numbers_from=d.get("numbers_from"), why=d.get("why"))


def _sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def _tool_version() -> str:
    try:
        return metadata.version("test_lab")
    except metadata.PackageNotFoundError:
        return "unknown"


# ---- the ids that are left alone (item 338) ----------------------------------------------------------------------------------------------
# THE RULE, which looks at the files and at the choices in force, never at the way from one state to the other (so no order of decisions and Undo can leave an id
# alone silently, and the same choices give the same items). An id place is (table, original line).
# It HAD A PARTNER when, before any decision on an item, it held the same id as a place of another file, or one item asked about the two. "Before any decision on an
# item" is what each of these makes, all of them built from the files and the choices in force, and they count together:
#   1. with her choices about the characters and the shared endings and beginnings she takes out;
#   2. the same with the characters as the screen proposes them (the first screen she saw);
#   3. the files as read, with no ending or beginning taken out: the same id only (a question about ids that she has since shortened does not count).
# A place that had a partner and is in no other file now is an item of its own ("leave it" or undo), unless every place it was linked to is answered: the user said
# "Keep separate" or "Not the same" about the id the place has now and the other's id (now, or before the decisions), or (for a link that was only a question, never
# for the same id) an open item is asking about their present ids.

def _id_places(tabs: list) -> dict:
    """{(table, line): id} of the rows that are in the copies now, for the tables with an id column."""
    out = {}
    for t in tabs:
        if t.idcol >= 0:
            for ri, row in enumerate(t.rows):
                if t.alive[ri] and t.idcol < len(row):
                    out[(t.label, t.lines[ri])] = row[t.idcol]
    return out


def _asks_ids(item) -> Optional[tuple]:
    """The members of an item that asks whether ids are the same, each as (value, places); None for every other item."""
    p = item.payload
    if isinstance(p, GroupItem) and p.scope == "ids":
        return tuple((m.value, m.places) for m in p.group.members)
    if isinstance(p, SimilarPair):
        return tuple((m.value, m.places) for m in (p.first, p.second))
    return None


def _link(links: dict, ids: dict, a: tuple, b: tuple, same: bool) -> None:
    """Note both ways that two places of two files are partners, with the id each had then."""
    if a[0] == b[0] or a not in ids or b not in ids:
        return
    for x, y in ((a, b), (b, a)):
        of_x = links.setdefault(x, {})
        if y not in of_x or (same and not of_x[y][0]):
            of_x[y] = (same, ids[x], ids[y])


@dataclass(frozen=True)
class _Before:
    """What each id place had before any decision on an item (the rule above)."""
    links: dict                                   # place -> {place of another file: (True when the same id, this place's id then, the other's id then)}

    @classmethod
    def of(cls, states: Sequence[tuple]) -> "_Before":
        """`states`: (state, whether its questions count), the nearest to what is on the screen first: its ids are the ones an item names. A state in which the two held
        the same id goes before one that only asked."""
        links: dict = {}
        for st, questions in states:
            ids = _id_places(st.tabs)

            by_id: dict = {}
            for place, value in ids.items():
                if value:
                    by_id.setdefault(value, []).append(place)
            for places in by_id.values():
                for n, a in enumerate(places):
                    for b in places[n + 1:]:
                        _link(links, ids, a, b, True)
            for item in st.findings.items if questions else ():
                members = _asks_ids(item)
                for n, (_value, places) in enumerate(members or ()):
                    for _other, others in members[n + 1:]:
                        for a in places:
                            for b in others:
                                _link(links, ids, tuple(a), tuple(b), False)
        return cls(links)


def _answered(said: Sequence[tuple], sig_of: dict) -> dict:
    """{item id: decision number} of the decisions (`said`: item id, signature, number) whose item asks now what it asked when it was decided."""
    return {item_id: number for item_id, sig, number in said if sig_of.get(item_id) == sig}


def _said_apart(entries: Iterable[LogEntry]) -> set:
    """The pairs of ids the user said are two samples, with every "Keep separate" and "Not the same" of the decisions given. It is about the ids as written, not about
    the lines that held them then: a line may have held that id only because of a decision since undone."""
    out = set()
    for e in entries:
        for _item_id, eff in e.effects:
            if eff.target == "ids" and not eff.mapping:
                out |= {frozenset((one, other)) for n, one in enumerate(eff.names) for other in eff.names[n + 1:] if one != other}
    return out


def _lost_partners(before: _Before, tabs: list, open_items: Sequence, apart: set, changes: Sequence, decisions: set) -> tuple:
    """The items of the rule above, for the state `tabs`. `open_items`: the items the user has not answered; `decisions`: the log numbers of the decisions in force."""
    now = _id_places(tabs)
    holders: dict = {}
    for place, value in now.items():
        holders.setdefault(value, set()).add(place[0])
    asked: dict = {}                              # id -> the open items that ask about it
    for number, item in enumerate(open_items):
        for value, _places in _asks_ids(item) or ():
            asked.setdefault(value, set()).add(number)
    found: dict = {}
    for place, partners in before.links.items():
        value = now.get(place)
        if not value or holders[value] - {place[0]}:
            continue
        unanswered = [q for q in partners if not apart & {frozenset((value, now.get(q))), frozenset((value, partners[q][2]))}]
        # a link that was only a question (asked together) may still be asked, with the new spelling; a link that was the same id is always said on its own
        of_value = asked.get(value, set())
        if unanswered and not all(not partners[q][0] and q in now and not of_value.isdisjoint(asked.get(now[q], ())) for q in unanswered):
            found.setdefault((place[0], value), []).append((place, unanswered))
    changed: dict = {}                            # place -> the decisions that changed its id
    idcol = {t.label: t.idcol for t in tabs}
    for c in changes:
        if c.col is not None and c.col == idcol[c.table]:
            changed.setdefault((c.table, c.line), set()).update(n for n in decisions if str(n) == c.decision)
    out = []
    for (label, value), rows in found.items():
        linked = tuple(sorted({(q[0], before.links[place][q][2], now.get(q, ""), before.links[place][q][0]) for place, partners in rows for q in partners}))
        numbers = set()
        for place, partners in rows:
            for x in (place, *partners):
                numbers |= changed.get(x, set())
        was = tuple(sorted({before.links[place][q][1] for place, partners in rows for q in partners}))
        lines = tuple(sorted(place[1] for place, _p in rows))
        payload = LostPartner(_h("lost", label, value), label, value, was, lines, tuple(Linked(*x) for x in linked), tuple(sorted(numbers)))
        out.append(cleaning.Item(payload.id, "lost_partner", label, payload))
    return tuple(sorted(out, key=lambda i: (i.table, i.payload.value)))


# ---- the run ------------------------------------------------------------------------------------------------------------------------------

class Run:
    """One set check and what the user decided (see the module text). `clock` gives the time of a log entry (default: `utils.timestamps.now_iso`)."""

    def __init__(self, sources: Sequence[Source], *, clock: Optional[Callable[[], str]] = None, what: str = "id", similar_cap: Optional[int] = None,
                 similar_threshold: Optional[float] = None, numbers_check: bool = True):
        sources = list(sources)
        if not sources:
            raise AssistantError("Add at least one file.")
        labels = [s.table.label for s in sources]
        if len(set(labels)) != len(labels):
            raise AssistantError(f"Two tables are called {sorted({x for x in labels if labels.count(x) > 1})}: give each table of the set its own name.")
        self._sources = tuple(sorted(sources, key=lambda s: s.table.label))
        self._clock = clock or timestamps.now_iso
        self._what = what
        self._similar_cap = similar_cap          # None: the library's own cap; a test gives a small one
        self._threshold = _checked_threshold(cleaning.SIMILAR_THRESHOLD if similar_threshold is None else similar_threshold)
        self._numbers_check = bool(numbers_check)
        self._log: list[LogEntry] = []
        self._replaces: tuple[tuple[str, str], ...] = ()
        base = cleaning.findings([s.table for s in self._sources], similar=False, what=what)
        self._panel = base.inside_values
        self._sha: dict[str, str] = {}
        self._cache: Optional[tuple[int, _State]] = None
        self._befores: dict = {}                 # (the value of the similar spellings, the choices about characters, the endings taken out) -> `_Before`; shared with the forks
        self._asked: dict = {}                   # (another value, the choices, the decisions that change values) -> the questions there are at it (`_asked_at_its_value`)
        self._seen: dict = {}                    # (the fixes, the decisions) -> what there was after them (`steps`); shared with the forks
        self._memo: dict = {}                    # what depends only on a pair of written ids (`cleaning.findings`), so that no check measures it again; shared with the forks
        self._previous: Optional[tuple] = None   # ((the fixes, the decisions), `_State`) before the last decision: an Undo of it goes back there without a new check

    # -- forks (the reuse plan works on a copy) --
    def _fork(self) -> "Run":
        other = object.__new__(Run)
        other.__dict__.update(self.__dict__)
        other._log = list(self._log)
        other._cache = self._cache
        other._seen, other._previous, other._asked = {}, None, {}    # a fork numbers its own entries: what it sees is its own
        return other

    # -- the value of the similar spellings --
    @property
    def similar_threshold(self) -> float:
        """How alike two spellings must be to be listed as a similar spelling (0 to 1). It changes what is suggested, never a value."""
        return self._threshold

    def _with_threshold(self, value: float, numbers_check: Optional[bool] = None) -> "Run":
        """A copy of the run that asks from `value` (and with the numbers check set, when given), with no state made with another setting."""
        other = self._fork()
        other._threshold, other._cache = value, None
        if numbers_check is not None:
            other._numbers_check = numbers_check
        return other

    @property
    def numbers_check(self) -> bool:
        """Whether two ids that look like a typing error in their numbers are suggested (`utils.value_variants.numbers_pair_suggested`). It changes what is suggested only."""
        return self._numbers_check

    def set_numbers_check(self, on: bool) -> None:
        """Turn the check for a typing error in the numbers on or off. Like the value of the similar spellings: no decision is dropped."""
        on = bool(on)
        if on == self._numbers_check:
            return
        state = self._with_threshold(self._threshold, on)._state()
        self._numbers_check, self._cache = on, (len(self._log), state)
        self._seen, self._previous = {}, None

    def set_similar_threshold(self, value: float) -> None:
        """Ask similar spellings from `value`. No decision is dropped: a decision about a question that is not asked at the new value stays in force (and in the copy) and is listed
        (`not_suggested`)."""
        value = _checked_threshold(value)
        if value == self._threshold:
            return
        other = self._with_threshold(value)
        state = other._state()
        self._threshold, self._cache = value, (len(self._log), state)
        self._seen, self._previous = {}, None

    def set_check(self) -> cleaning.SetCheck:
        """The counts of each table and the ids of the other files each one lacks, with the decisions taken so far (information only, D-1160)."""
        return self._state().findings.set_check

    def not_suggested(self) -> frozenset:
        """The log numbers of the decisions in force that are about something not asked at the value used now: a similar pair below it, or a "leave it" whose question is only
        asked at the value it was taken at. They stay."""
        left = [e for e in self.active_decisions() if e.kind == "LostPartner"]
        asked = {i.id: _signature(i.payload) for i in self.items if isinstance(i.payload, LostPartner)} if left else {}
        pairs = [e.number for e in self.active_decisions()
                 if e.kind == "SimilarPair" and ((not e.why and cleaning.pair_ratio(e.names[0][0], e.names[1][0], self._memo) < self._threshold
                                                  and not (self._numbers_check and vv.numbers_typing_error(e.names[0][0], e.names[1][0])))
                                                 or (not self._numbers_check and vv.differ_only_in_numbers(e.names[0][0], e.names[1][0])))]
        return frozenset(pairs + [e.number for e in left if asked.get(e.item) != e.signature])

    def not_suggested_by_check(self) -> frozenset:
        """The part of `not_suggested` that is not asked because the check for a typing error in the numbers is off, at any value of the similar spellings."""
        if self._numbers_check:
            return frozenset()
        return frozenset(e.number for e in self.active_decisions() if e.kind == "SimilarPair" and vv.differ_only_in_numbers(e.names[0][0], e.names[1][0]))

    def _asked_at_its_value(self, entry: LogEntry) -> bool:
        """Whether the question a "leave it" answered is still there at the value of the similar spellings it was taken at (so only the value changed, not the question)."""
        if entry.similar_from is None:
            return False
        value = float(entry.similar_from)
        numbers = self._numbers_check if entry.numbers_from is None else entry.numbers_from
        if value == self._threshold and numbers == self._numbers_check:
            return False
        # a "leave it" changes no value, so it changes no question: one evaluation serves all of them until a decision that does, or a choice about characters
        key = (value, numbers, tuple(sorted(self.kind_states().items())), tuple(e.number for e in self.active_decisions() if e.kind != "LostPartner"))
        if key not in self._asked:
            items = self._with_threshold(value, numbers)._evaluate(confirm=False).findings.items
            self._asked[key] = {i.id: i.payload for i in items}
        payload = self._asked[key].get(entry.item)
        return payload is not None and _signature(payload) == entry.signature

    def _before_decisions(self) -> _Before:
        """What each id place had before any decision on an item, with the choices about the characters and the endings and beginnings taken out as they are NOW."""
        undone = {e.undoes for e in self._log if e.action == "undo"}
        affix = [e for e in self._log if e.action == "affix" and e.number not in undone]
        key = self._before_key(affix)
        if key not in self._befores:
            chosen = [e for e in self._log if e.action in ("fixes", "undo_fix")]
            logs = [(chosen + affix, True)]
            if chosen:
                logs.append((affix, True))
            if affix:
                logs.append(([], False))
            states = []
            for log, questions in logs:
                other = self._fork()
                other._log, other._cache = list(log), None
                states.append((other._evaluate(lost=False), questions))
            self._befores[key] = _Before.of(states)
        return self._befores[key]

    def _state_key(self) -> tuple:
        """What the state is made of: the choices about the characters and the decisions in force."""
        return (tuple(sorted(self.kind_states().items())), tuple(e.number for e in self.active_decisions()))

    def _before_key(self, affix: Sequence[LogEntry]) -> tuple:
        return (self._threshold, self._numbers_check, tuple(sorted(self.kind_states().items())), tuple((e.item, e.scope, e.value) for e in affix))

    def _remember(self, st: _State) -> None:
        """Keep what the state on the screen already says, just before a decision is added to it, so that neither `steps` nor the first press makes it a second time."""
        if not self._log:                     # the files with no entry at all: the state before any decision
            self._befores.setdefault(self._before_key(()), _Before.of([(st, True)]))
        key = self._state_key()
        self._previous = (key, st)
        if key not in self._seen:
            self._seen[key] = Glance(st.findings.items, frozenset(i.id for i in st.findings.items if i.id not in st.decided))

    # -- the run after some of its decisions --
    def before(self, number: int) -> "Run":
        """A copy of the run as it would be with the same choices about the characters and only the decisions in force that came before decision `number`."""
        other = self._fork()
        keep = {e.number for e in self.active_decisions() if e.number < number}
        other._log = [e for e in self._log if e.action in ("fixes", "undo_fix") or e.number in keep]
        other._cache = None
        return other

    def steps(self) -> tuple:
        """For each decision in force, in order: (its log number, what there was before it, what there was after it), each a `Glance`. It is made from the decisions in force
        and the fixes as they are NOW, so that nothing it says comes from a state that an Undo has taken away."""
        numbers = [e.number for e in self.active_decisions()]
        fixes = tuple(sorted(self.kind_states().items()))
        glances = []
        for count in range(len(numbers) + 1):
            key = (fixes, tuple(numbers[:count]))
            if key not in self._seen:
                run = self if count == len(numbers) else self.before(numbers[count])
                items = run.items
                self._seen[key] = Glance(items, frozenset(i.id for i in run.open_items()))
            glances.append(self._seen[key])
        return tuple((n, glances[k], glances[k + 1]) for k, n in enumerate(numbers))

    # -- views --
    def tables_now(self) -> tuple[TableNow, ...]:
        """Every table, in the order of the sources, as it is now (`TableNow`)."""
        return tuple(TableNow(t.label, tuple(t.headers), t.idcol, tuple(tuple(row) for row, alive in zip(t.rows, t.alive) if alive), t.source.table.is_metadata)
                     for t in self._state().tabs)

    @property
    def sources(self) -> tuple[Source, ...]:
        return self._sources

    @property
    def log(self) -> tuple[LogEntry, ...]:
        return tuple(self._log)

    @property
    def panel(self) -> tuple[cleaning.InsideValue, ...]:
        """The kinds of 5.8 found in the files (design step 3), with their default tick (TL5a)."""
        return self._panel

    def kind_states(self) -> dict[str, str]:
        """Each kind of the panel: "pending" (not decided), "accepted" (its fix is in the copy) or "kept" (kept as written)."""
        state = {i.key: PENDING for i in self._panel}
        for e in self._log:
            if e.action == "fixes":
                state.update({k: ACCEPTED for k in e.accepted})
                state.update({k: KEPT for k in e.kept})
            elif e.action == "undo_fix":
                state[e.key] = PENDING
        return state

    @property
    def findings(self) -> cleaning.Findings:
        """The findings made again on the cells as the copy would hold them (the re-check of design 5.2)."""
        return self._state().findings

    @property
    def items(self) -> tuple[cleaning.Item, ...]:
        return self._state().findings.items

    def item(self, item_id: str) -> cleaning.Item:
        for it in self.items:
            if it.id == item_id:
                return it
        raise AssistantError(f"There is no item {item_id} now: an earlier decision may have changed its values.")

    def item_number(self, item_id: str) -> int:
        return self._state().numbers[item_id]

    def is_decided(self, item_id: str) -> bool:
        return item_id in self._state().decided

    def open_items(self) -> tuple[cleaning.Item, ...]:
        st = self._state()
        return tuple(i for i in st.findings.items if i.id not in st.decided)

    def open_count(self) -> OpenCount:
        st = self._state()
        n_open = sum(1 for i in st.findings.items if i.id not in st.decided)
        pending = sum(1 for v in self.kind_states().values() if v == PENDING)
        return OpenCount(n_open, len(st.findings.items) - n_open, pending)

    def choices(self, item_id: str) -> tuple[str, ...]:
        return _choices_of(self.item(item_id).payload)

    def active_decisions(self) -> tuple[LogEntry, ...]:
        undone = {e.undoes for e in self._log if e.action == "undo"}
        return tuple(e for e in self._log if e.action in ("decide", "bulk", "affix") and e.number not in undone)

    # -- actions --
    def _append(self, **fields) -> LogEntry:
        entry = LogEntry(number=len(self._log) + 1, time=self._clock(), **fields)
        self._log.append(entry)
        return entry

    def _settle(self) -> tuple[LogEntry, ...]:
        """Revert, with an entry each, the active decisions whose values are no longer there (after an Undo or a change of the fixes)."""
        added = []
        while True:
            st = self._state()
            if not st.failed:
                return tuple(added)
            number, why = st.failed[0]
            added.append(self._append(action="undo", undoes=number, reason=why))

    def reached(self, number: int) -> dict[tuple[str, int], str]:
        """The rows decision `number` changes or removes now: (table, line) -> the value before the change."""
        return {(c.table, c.line): c.before for c in self._state().changes if c.decision == str(number)}

    def fix_consequences(self, *, ticked: Optional[Iterable[str]] = None, undo: Optional[str] = None) -> tuple[tuple[int, str, tuple], ...]:
        """What a choice about the characters inside values would do to the decisions already taken, without doing it: (decision number, what, rows) for each decision it
        would touch. `what` is "undone" (its values are not there any more), "less" (it reaches fewer rows; `rows` are (table, line, value before) no longer reached) or
        "asked" (its item is asked again). `ticked`: the ticks of "accept the ticked fixes"; `undo`: the kind whose choice is undone."""
        fork = self._fork()
        numbers = [e.number for e in self.active_decisions()]
        before = {n: self.reached(n) for n in numbers}
        decided = set(self._state().decided.values())
        if undo is not None:
            fork.undo_fix(undo)
        else:
            fork.accept_fixes(ticked)
        still = {e.number for e in fork.active_decisions()}
        now_decided = set(fork._state().decided.values())
        out = []
        for n in numbers:
            if n not in still:
                out.append((n, "undone", ()))
                continue
            after = fork.reached(n)
            lost = tuple((t, line, value) for (t, line), value in sorted(before[n].items()) if (t, line) not in after)
            if lost:
                out.append((n, "less", lost))
            elif n in decided and n not in now_decided:
                out.append((n, "asked", ()))
        return tuple(out)

    def accept_fixes(self, ticked: Optional[Iterable[str]] = None) -> LogEntry:
        """The one click "Accept the ticked fixes" (D-1192): every kind not yet decided is accepted when ticked and kept as written otherwise. `ticked` None: the default
        ticks of the panel."""
        states = self.kind_states()
        pending = [k for k, v in states.items() if v == PENDING]
        if not pending:
            raise AssistantError("There is no fix of the characters inside values to accept.")
        if ticked is None:
            ticks = {i.key for i in self._panel if i.ticked}
        else:
            ticks = set(ticked)
            unknown = sorted(ticks - set(states))
            if unknown:
                raise AssistantError(f"These kinds were not found in the files: {unknown}.")
        entry = self._append(action="fixes", accepted=tuple(k for k in pending if k in ticks), kept=tuple(k for k in pending if k not in ticks))
        self._settle()
        return entry

    def undo_fix(self, key: str) -> tuple[LogEntry, ...]:
        """Undo the choice for one kind of 5.8: it is not decided again (and blocks the copy until it is accepted or kept)."""
        if self.kind_states().get(key) not in (ACCEPTED, KEPT):
            raise AssistantError(f"The kind {key} has no choice to undo.")
        first = self._append(action="undo_fix", key=key)
        return (first,) + self._settle()

    def decide(self, item_id: str, choice: str, *, value: Optional[str] = None, values: Optional[Mapping[str, str]] = None, line: Optional[int] = None,
               reason: Optional[str] = None) -> LogEntry:
        """Decide one open item (design 5.3). `value`: the form to use (USE), the typed value (TYPE of a single value or an Excel cell), the new header (RENAME);
        `values`: the typed value of each member (TYPE of a group); `line`: the line to keep (KEEP_LINE); `reason`: why, in the user's words, for a repeated id
        only and never required."""
        return self._decide(item_id, choice, value=value, values=values, line=line, reused_from=None, reason=reason)

    def _decide(self, item_id, choice, *, value, values, line, reused_from, reason=None) -> LogEntry:
        st = self._state()
        self._remember(st)
        item = self.item(item_id)
        if item_id in st.decided:
            raise AssistantError(f"Item {st.numbers[item_id]} is decided (decision {st.decided[item_id]}): undo that decision first.")
        payload = item.payload
        allowed = _choices_of(payload)
        if choice not in allowed:
            raise AssistantError(f"Item {st.numbers[item_id]} offers {', '.join(allowed)}, not {choice}.")
        reason = (reason or "").strip() or None
        if reason and not isinstance(payload, Repeat):
            raise AssistantError("A reason is written for a repeated id only.")
        effect = self._effect(st, payload, choice, value=value, values=values, line=line)      # validates
        typed = tuple(sorted((values or {}).items())) if choice == TYPE and isinstance(payload, GroupItem) else ()
        entry = self._append(action="decide", item=item_id, category=item.category, kind=type(payload).__name__, choice=choice,
                             value=value if choice in (USE, TYPE, RENAME) and not typed else None, typed=typed, line=line if choice == KEEP_LINE else None,
                             signature=_signature(payload), names=self._names(payload), reused_from=reused_from, effects=((item_id, effect),),
                             similar_from=f"{self._threshold:.2f}" if isinstance(payload, LostPartner) else None,
                             numbers_from=self._numbers_check if isinstance(payload, LostPartner) else None,
                             why=(payload.why or None) if isinstance(payload, SimilarPair) else None, reason=reason)
        self._settle()
        return entry

    def _bulk_effects(self, st: _State, kind: str, scope: str, choice: str) -> tuple[list, list, list]:
        if choice not in (USE, KEEP):
            raise AssistantError("Every item of a kind: use the suggestions, or keep all separate.")
        if scope not in ("ids", "field"):
            raise AssistantError("The scope of a bulk decision is the ids or the other columns.")
        groups = [i.payload for i in st.findings.items if isinstance(i.payload, GroupItem) and i.id not in st.decided
                  and i.payload.group.kind == kind and i.payload.scope == scope]
        if not groups:
            raise AssistantError(f"No open item of the kind {kind}.")
        seen: dict = {}
        for g in groups:
            for m in g.group.members:
                where = (g.table, g.column)
                if (where, m.value) in seen:
                    raise AssistantError(f"Two of these items share the value `{vv.spelled(m.value)}`: decide them one by one.")
                seen[(where, m.value)] = g.id
        bulk, effects = [], []
        for g in groups:
            if choice == USE and not g.suggestions:
                raise AssistantError(f"The item `{g.sentence}` has no suggestion: decide it on its own.")
            v = g.suggestions[0].value if choice == USE else None
            bulk.append((g.id, _signature(g), v))
            effects.append((g.id, self._effect(st, g, choice, value=v, values=None, line=None)))
        return bulk, effects, groups

    # -- what a choice would change, without deciding it --
    def preview(self, item_id: str, choice: str, *, value: Optional[str] = None, values: Optional[Mapping[str, str]] = None, line: Optional[int] = None) -> tuple[tuple[str, int], ...]:
        """What this choice would change in the copies, without deciding it: (table, places) for each table that would change (a changed cell or header and a removed row count
        as one place). The change is made with the same code as the decision, on a copy of the rows, and thrown away."""
        st = self._state()
        payload = self.item(item_id).payload
        return self._would_change(st, (self._effect(st, payload, choice, value=value, values=values, line=line),))

    def preview_kind(self, kind: str, scope: str, choice: str) -> tuple[tuple[str, int], ...]:
        """`preview` for "apply to every item of this kind" (refused as `decide_kind` refuses)."""
        st = self._state()
        return self._would_change(st, [eff for _i, eff in self._bulk_effects(st, kind, scope, choice)[1]])

    def _would_change(self, st: _State, effects) -> tuple[tuple[str, int], ...]:
        tabs = [replace(t, headers=list(t.headers), rows=[list(r) for r in t.rows], alive=list(t.alive)) for t in st.tabs]
        count: dict = {}

        def record(tab, *_change):
            count[tab.label] = count.get(tab.label, 0) + 1

        for eff in effects:
            self._apply(tabs, eff, 0, record, check_only=False)
        return tuple((t.label, count[t.label]) for t in tabs if t.label in count)

    def decide_kind(self, kind: str, scope: str, choice: str) -> LogEntry:
        """Bulk (design 5.2): every OPEN group of `kind` (a kind of `utils.value_variants`) in `scope` ("ids", or "field": the other columns) gets its first suggestion
        (USE) or is kept separate (KEEP); one entry names every item. Never for similar spellings. Refused when two of the groups share a value."""
        st = self._state()
        self._remember(st)
        bulk, effects, groups = self._bulk_effects(st, kind, scope, choice)
        names = tuple(n for g in groups for n in self._names(g))
        entry = self._append(action="bulk", kind=kind, scope=scope, choice=choice, bulk=tuple(bulk), names=names, effects=tuple(effects))
        self._settle()
        return entry

    def remove_affix(self, table: str, side: str, text: str) -> LogEntry:
        """Item 340: remove a shared ending (`suffix`) or beginning (`prefix`) from the ids of one table, as ONE decision that holds the text (`value`) and the ids it changed.
        The user's file is not changed; the copy and `id_changes.tsv` show every id. Refused when an id would become empty or equal to another id of the table, or when no id has the text."""
        st = self._state()
        tab = next((t for t in st.tabs if t.label == table), None)
        if tab is None or tab.idcol < 0:
            raise AssistantError(f"The table {table} has no id column.")
        if side not in ("suffix", "prefix") or not text:
            raise AssistantError("An ending or a beginning of the ids is needed.")
        ids = list(dict.fromkeys(row[tab.idcol] for ri, row in enumerate(tab.rows) if tab.alive[ri] and tab.idcol < len(row)))
        mapping = tuple((v, affixes.strip(v, side, text)) for v in ids if affixes.strip(v, side, text) != v)
        if not mapping:
            raise AssistantError(f"No id of {table} has `{vv.spelled(text)}` at its {'end' if side == 'suffix' else 'start'}.")
        after = [affixes.strip(v, side, text) for v in ids]
        if any(a == "" for a in after) or len(set(after)) != len(after):
            raise AssistantError(f"Removing `{vv.spelled(text)}` would leave an empty id or make two ids of {table} equal: not done.")
        eff = _Effect(target="affix", rule=f"decision: shared {'ending' if side == 'suffix' else 'beginning'} of the ids removed", table=table, column=tab.idcol,
                      before=text, after=side)
        names = tuple((v, vv.spelled(v), ()) for v, _a in mapping)
        entry = self._append(action="affix", item=table, category="ids", kind="Affix", scope=side, choice="remove_affix", value=text, names=names, effects=((table, eff),))
        self._settle()
        return entry

    def undo(self, number: int) -> tuple[LogEntry, ...]:
        """Revert a decision (D-1180): its item is open again. A later decision that named values only this one made is reverted too, each with its entry."""
        active = {e.number for e in self.active_decisions()}
        if number not in active:
            raise AssistantError(f"There is no decision {number} to undo.")
        first = self._append(action="undo", undoes=number, reason="by the user")
        return (first,) + self._settle()

    # -- the names and the effect of a decision --
    def _names(self, payload) -> tuple:
        def entry(v, places):
            return (v, vv.spelled(v), tuple((t, ln) for t, ln in places if t is not None))
        if isinstance(payload, GroupItem):
            return tuple(entry(m.value, m.places) for m in payload.group.members)
        if isinstance(payload, SingleItem):
            return (entry(payload.value, payload.places),)
        if isinstance(payload, ColumnItem):
            return tuple(entry(v.value, [(payload.table, ln) for ln in v.lines]) for v in payload.values)
        if isinstance(payload, Repeat):
            return (entry(payload.value, [(payload.table, ln) for ln in payload.lines]),)
        if isinstance(payload, HeaderItem):
            return (entry(payload.header, []),)
        if isinstance(payload, ShownStored):
            return tuple(entry(stored, [(None, ln)]) for ln, _shown, stored in payload.cells)
        if isinstance(payload, Damage):
            return (entry(payload.stored, [(payload.header, payload.line)]),)
        if isinstance(payload, SimilarPair):
            return (entry(payload.first.value, payload.first.places), entry(payload.second.value, payload.second.places))
        if isinstance(payload, LostPartner):
            return (entry(payload.value, [(payload.table, ln) for ln in payload.lines]),)
        return ()

    def _tab(self, st: _State, label: str) -> tuple[int, _Tab]:
        for ti, t in enumerate(st.tabs):
            if t.label == label:
                return ti, t
        raise AssistantError(f"There is no table {label}.")

    def _column_of(self, tab: _Tab, header: str) -> int:
        hits = [c for c, h in enumerate(tab.headers) if h == header]
        if len(hits) != 1:
            raise AssistantError(f"{tab.label}: {len(hits)} columns are called `{vv.spelled(header)}`; decide the header items first.")
        return hits[0]

    def _scope(self, st: _State, scope: str, table: Optional[str], column: Optional[str]) -> dict:
        if scope == "ids":
            return {"target": "ids"}
        _ti, tab = self._tab(st, table)
        return {"target": "field", "table": table, "column": self._column_of(tab, column)}

    def _effect(self, st: _State, payload, choice, *, value, values, line) -> _Effect:
        if isinstance(payload, GroupItem):
            where = self._scope(st, payload.scope, payload.table, payload.column)
            members = tuple(m.value for m in payload.group.members)
            if choice == USE:
                if value not in [s.value for s in payload.suggestions]:
                    raise AssistantError(f"`{vv.spelled(str(value))}` is not a suggestion of this item; type a value instead.")
                return _Effect(rule="decision: one written form for all", names=members, mapping=tuple((m, value) for m in members if m != value), **where)
            if choice == TYPE:
                values = dict(values or {})
                if not values or set(values) - set(members):
                    raise AssistantError("Type a value for one or more members of this item, and only for them.")
                for typed in values.values():
                    problem = typed_problem(typed)
                    if problem:
                        raise AssistantError(problem)
                return _Effect(rule="decision: typed value", names=members, mapping=tuple(sorted((m, t) for m, t in values.items() if m != t)), **where)
            return _Effect(rule="decision: kept separate", names=members, **where)
        if isinstance(payload, SingleItem):
            if payload.scope == "ids":
                where = {"target": "ids"}
            else:
                where = self._scope(st, "field", payload.table, payload.column)
            if choice == USE:
                rule = "decision: one-letter form" if payload.kind == "unicode_form" else "decision: a space for the line break"
                return _Effect(rule=rule, names=(payload.value,), mapping=((payload.value, payload.suggestion),), **where)
            if choice == TYPE:
                problem = typed_problem(value if value is not None else "")
                if problem:
                    raise AssistantError(problem)
                return _Effect(rule="decision: typed value", names=(payload.value,), mapping=((payload.value, value),), **where)
            return _Effect(rule="decision: left as written", names=(payload.value,), **where)
        if isinstance(payload, ColumnItem):
            names = tuple(v.value for v in payload.values)
            where = {"target": "field", "table": payload.table, "column": payload.column_index}
            if choice == CONVERT:
                rule = "decision: decimal comma to a dot" if payload.kind == "decimal_comma" else "decision: text decoded twice, corrected"
                return _Effect(rule=rule, names=names, mapping=tuple((v.value, v.suggestion) for v in payload.values), **where)
            return _Effect(rule="decision: left as written", names=names, **where)
        if isinstance(payload, LostPartner):
            return _Effect(rule="decision: id left without a partner", table=payload.table, names=(payload.value,), target="ids")
        if isinstance(payload, Repeat):
            ti, tab = self._tab(st, payload.table)
            if choice == KEEP_LINE:
                if line not in payload.lines:
                    raise AssistantError(f"Keep one of the lines {', '.join(map(str, payload.lines))}.")
                return _Effect(target="row", rule=f"decision: row removed, the id is kept on line {line} only", table=payload.table, column=tab.idcol,
                               before=payload.value, line=line, names=(payload.value,))
            return _Effect(target="field", rule="decision: all rows kept", table=payload.table, column=tab.idcol, names=(payload.value,))
        if isinstance(payload, HeaderItem):
            ti, tab = self._tab(st, self._label_of_header(st, payload))
            current = tab.headers[payload.column]
            if choice == CLEAN:
                new = _clean_header(current)
                if new == "":
                    raise AssistantError("The header would be empty: rename it.")
                return _Effect(target="header", rule="decision: header trimmed and cleaned", table=tab.label, column=payload.column, before=current, after=new)
            if choice == RENAME:
                problem = typed_problem(value if value is not None else "")
                if problem:
                    raise AssistantError(problem)
                if value in tab.headers:
                    raise AssistantError(f"{tab.label} already has a column `{vv.spelled(value)}`.")
                return _Effect(target="header", rule="decision: header renamed", table=tab.label, column=payload.column, before=current, after=value)
            return _Effect(target="header", rule="decision: header kept as in the file", table=tab.label, column=payload.column, before=current, after=current)
        if isinstance(payload, ShownStored):
            label = self._label_of_excel(st, payload)
            cells = tuple((ln, payload.column, stored, shown if choice == AS_SHOWN else stored) for ln, shown, stored in payload.cells)
            rule = "decision: written as Excel showed it" if choice == AS_SHOWN else "decision: written as stored"
            return _Effect(target="cells", rule=rule, table=label, cells=cells)
        if isinstance(payload, Damage):
            label = self._label_of_excel(st, payload)
            _ti, tab = self._tab(st, label)
            ri = tab.by_line.get(payload.line)
            current = tab.rows[ri][payload.column] if ri is not None and payload.column < len(tab.rows[ri]) else None
            if current is None:
                raise AssistantError("This cell is no longer in the table.")
            if choice == TYPE:
                problem = typed_problem(value if value is not None else "")
                if problem:
                    raise AssistantError(problem)
                return _Effect(target="cells", rule="decision: typed value", table=label, cells=((payload.line, payload.column, current, value),))
            return _Effect(target="cells", rule="decision: left as written", table=label, cells=((payload.line, payload.column, current, current),))
        if isinstance(payload, XlsWholeNumbers):
            return _Effect(target="cells", rule="decision: written as stored", table=self._label_of_excel(st, payload))
        if isinstance(payload, SimilarPair):
            pair = (payload.first.value, payload.second.value)
            if choice == USE:
                if value not in pair:
                    raise AssistantError("Use one of the two values of the pair.")
                other = pair[1] if value == pair[0] else pair[0]
                return _Effect(target="ids", rule="decision: similar spelling, one form", names=pair, mapping=((other, value),))
            return _Effect(target="ids", rule="decision: not the same", names=pair)
        raise AssistantError(f"An item of an unknown kind: {type(payload).__name__}.")

    def _label_of_header(self, st: _State, payload: HeaderItem) -> str:
        for it in st.findings.items:
            if it.payload is payload:
                return it.table
        raise AssistantError("This header item is no longer open.")

    _label_of_excel = _label_of_header

    # -- the state: cells, changes, re-check --
    def _state(self) -> _State:
        if self._cache is not None and self._cache[0] == len(self._log):
            return self._cache[1]
        if self._previous is not None and self._previous[0] == self._state_key():
            st = self._previous[1]
        else:
            st = self._evaluate()
        self._cache = (len(self._log), st)
        return st

    def _evaluate(self, lost: bool = True, confirm: bool = True) -> _State:
        """The state the log makes of the files. `lost` False: without the items of the ids left alone (the states of `_before_decisions`, which those items are judged against).
        `confirm` False: without reverting any "leave it" (used to look at the questions of another value)."""
        seq = iter(range(1 << 62))
        tabs: list[_Tab] = []
        changes: list[_Change] = []

        def record(tab, line, col, before, after, rule, by, decision=""):
            changes.append(_Change(tab.label, line, col, before, after, rule, by, decision, next(seq)))

        for src in self._sources:
            t = src.table
            auto, read = t.auto, t.auto.read
            headers = list(read.headers)
            idcol = headers.index(t.id_column) if t.id_column is not None else -1
            marked = tuple(c for c, h in enumerate(headers) if h in t.marked)
            rows = [list(r) for r in auto.rows]
            tab = _Tab(src, t.label, read, headers, idcol, marked, rows, list(auto.lines), [True] * len(rows), {ln: i for i, ln in enumerate(auto.lines)})
            tabs.append(tab)
            raw = dict(zip(read.lines, read.rows))
            # the reader (an Excel cell written as text): already in the cells; listed first
            for ch in read.changes:
                cells = raw.get(ch.line)
                cands = [c for c in range(len(cells or ())) if (headers[c] if c < len(headers) else reading._column_ref(c)) == ch.column and cells[c] == ch.after]
                if not cands:
                    raise AssistantError(f"{t.label}: the reader's change on line {ch.line} ({ch.column}) cannot be placed.")
                record(tab, ch.line, cands[0], ch.before, ch.after, ch.rule, "reader")
            for line in read.skipped_lines:
                record(tab, line, None, "", "", reading.RULE_EMPTY_ROW, "automatic")
            for line, cells in zip(read.lines, read.rows):
                ri = tab.by_line.get(line)
                if ri is None:
                    record(tab, line, None, "\t".join(cells), "", reading.RULE_EMPTY_ROW, "automatic")
                    continue
                for c, (b, a) in enumerate(zip(cells, rows[ri])):
                    if b != a:
                        record(tab, line, c, b, a, reading.RULE_TRIM, "automatic")
        # the fixes of 5.8: accepted, and pending with their default tick (viewed only: the copy waits until they are decided)
        states = self.kind_states()
        default = {i.key for i in self._panel if i.ticked}
        effective = {k for k, v in states.items() if v == ACCEPTED or (v == PENDING and k in default)}
        set_by: dict[str, int] = {}
        for e in self._log:
            if e.action == "fixes":
                set_by.update({k: e.number for k in e.accepted + e.kept})
        if effective:
            for tab in tabs:
                for ri, row in enumerate(tab.rows):
                    for c, v in enumerate(row):
                        keys = [k for k in cleaning.inside_keys(v) if k in effective]
                        if not keys:
                            continue
                        new = cleaning.fix_value(v, set(keys))
                        if new != v:
                            row[c] = new
                            number = ",".join(str(n) for n in sorted({set_by[k] for k in keys if k in set_by}))
                            record(tab, tab.lines[ri], c, v, new, _fix_rule(keys), "user", number)
        # the decisions, in the order of the log
        failed: list = []
        undone = {e.undoes for e in self._log if e.action == "undo"}
        for e in self._log:
            if e.action not in ("decide", "bulk", "affix") or e.number in undone:
                continue
            for _item_id, eff in e.effects:
                why = self._apply(tabs, eff, e.number, record, check_only=True)
                if why:
                    failed.append((e.number, f"its values are no longer there after an earlier undo or a change of the fixes ({why})"))
                    break
            else:
                for _item_id, eff in e.effects:
                    self._apply(tabs, eff, e.number, record, check_only=False)
        findings = cleaning.findings(self._recheck_tables(tabs), ticked=frozenset(), what=self._what, similar_cap=self._similar_cap, similar_threshold=self._threshold,
                                     numbers_check=self._numbers_check,
                                     memo=self._memo if self._log else None)      # the first check keeps nothing: no memory is spent before a decision
        findings = replace(findings, items=tuple(self._repeat_causes(i, tabs, changes) for i in findings.items))
        failed_numbers = {n for n, _ in failed}
        in_force = [e for e in self._log if e.action in ("decide", "bulk", "affix") and e.number not in undone and e.number not in failed_numbers]

        said = [(e.item, e.signature, e.number) for e in in_force if e.action == "decide"]
        said += [(item_id, sig, e.number) for e in in_force if e.action == "bulk" for item_id, sig, _value in e.bulk]
        asked_about = {item_id for item_id, _sig, _number in said}

        def signatures(items) -> dict:       # only of the items a decision names: a signature is costly and there can be thousands of items
            return {it.id: _signature(it.payload) for it in items if it.id in asked_about}

        sig_of = signatures(findings.items)
        if lost and self._log:                  # with no entry this IS the state before any decision: nothing can be left alone
            done = _answered(said, sig_of)      # once: inside the comprehension it was made again for every item
            open_now = [it for it in findings.items if it.id not in done]
            alone = _lost_partners(self._before_decisions(), tabs, open_now, _said_apart(in_force), changes, {e.number for e in in_force})
            findings = replace(findings, items=findings.items + alone)
            sig_of.update(signatures(alone))
        decided = _answered(said, sig_of)
        numbers = {it.id: n for n, it in enumerate(findings.items, 1)}
        for e in self._log:                # "Leave it" on an id that was left alone has no meaning once that item is gone or asks something else: it is reverted, with its entry
            if (confirm and lost and e.action == "decide" and e.kind == "LostPartner" and e.number not in undone and e.number not in failed_numbers
                    and sig_of.get(e.item) != e.signature and not self._asked_at_its_value(e)):
                failed.append((e.number, "the id it was about is not left alone any more, or its question changed"))
        return _State(tabs, changes, findings, failed, decided, numbers)

    def _repeat_causes(self, item, tabs: list, changes: list):
        """A repeated id says what made its rows one: the trim, a fix of characters or the user's own decisions. The findings see the cells as they are now, so only the
        changes tell: the ids of the lines are followed through them, in the order they are made."""
        p = item.payload
        if not isinstance(p, Repeat):
            return item
        tab = next(t for t in tabs if t.label == p.table)
        decisions = {str(e.number) for e in self._log if e.action in ("decide", "bulk", "affix")}
        original = dict(zip(tab.read.lines, tab.read.rows))
        values = {line: original[line][tab.idcol] for line in p.lines}
        made = [c for c in changes if c.table == tab.label and c.col == tab.idcol and c.line in values]
        causes, numbers = [], set()
        for cause, belongs in (("trim", lambda c: c.rule == reading.RULE_TRIM), ("fix", lambda c: c.by == "user" and c.decision not in decisions),
                               ("decision", lambda c: c.decision in decisions)):
            before = len(set(values.values()))
            step = [c for c in made if belongs(c)]
            for c in step:
                values[c.line] = c.after
            if len(set(values.values())) < before:
                causes.append(cause)
                if cause == "decision":
                    numbers = {int(c.decision) for c in step}
        return replace(item, payload=replace(p, created_by=tuple(causes), decisions=tuple(sorted(numbers))))

    def _apply(self, tabs, eff: _Effect, number: int, record, *, check_only: bool) -> Optional[str]:
        """Check (and, when `check_only` is False, apply) one effect. Returns why it does not apply, or None."""
        dec = str(number)
        if eff.target in ("ids", "field"):
            cols = [(t, t.idcol) for t in tabs if t.idcol >= 0 and (eff.table is None or t.label == eff.table)] if eff.target == "ids" else [(t, eff.column) for t in tabs if t.label == eff.table]
            present = set()
            for t, c in cols:
                for ri, row in enumerate(t.rows):
                    if t.alive[ri] and c < len(row):
                        present.add(row[c])
            missing = [v for v in eff.names if v not in present]
            if missing:
                return "`" + "`, `".join(vv.spelled(v) for v in missing) + "` not found"
            if check_only or not eff.mapping:
                return None
            mapping = dict(eff.mapping)
            for t, c in cols:
                for ri, row in enumerate(t.rows):
                    if t.alive[ri] and c < len(row) and row[c] in mapping:
                        before = row[c]
                        row[c] = mapping[before]
                        record(t, t.lines[ri], c, before, row[c], eff.rule, "user", dec)
            return None
        tab = next((t for t in tabs if t.label == eff.table), None)
        if tab is None:
            return f"no table {eff.table}"
        if eff.target == "affix":
            text, side, c = eff.before, eff.after, tab.idcol
            ids = list(dict.fromkeys(row[c] for ri, row in enumerate(tab.rows) if tab.alive[ri] and c < len(row)))
            mapping = {v: affixes.strip(v, side, text) for v in ids if affixes.strip(v, side, text) != v}
            if not mapping:
                return f"no id of {tab.label} has `{vv.spelled(text)}` at its {'end' if side == 'suffix' else 'start'}"
            after = [mapping.get(v, v) for v in ids]
            if "" in after or len(set(after)) != len(after):
                return f"removing `{vv.spelled(text)}` would leave an empty id or make two ids of {tab.label} equal"
            if not check_only:
                for ri, row in enumerate(tab.rows):
                    if tab.alive[ri] and c < len(row) and row[c] in mapping:
                        before = row[c]
                        row[c] = mapping[before]
                        record(tab, tab.lines[ri], c, before, row[c], eff.rule, "user", dec)
            return None
        if eff.target == "header":
            if tab.headers[eff.column] != eff.before:
                return f"the header is `{vv.spelled(tab.headers[eff.column])}`"
            if not check_only and eff.after != eff.before:
                tab.headers[eff.column] = eff.after
                record(tab, tab.read.header_line, eff.column, eff.before, eff.after, eff.rule, "user", dec)
            return None
        if eff.target == "cells":
            for ln, c, before, _after in eff.cells:
                ri = tab.by_line.get(ln)
                if ri is None or not tab.alive[ri] or c >= len(tab.rows[ri]) or tab.rows[ri][c] != before:
                    return f"line {ln} no longer holds `{vv.spelled(before)}`"
            if not check_only:
                for ln, c, before, after in eff.cells:
                    if after != before:
                        ri = tab.by_line[ln]
                        tab.rows[ri][c] = after
                        record(tab, ln, c, before, after, eff.rule, "user", dec)
            return None
        if eff.target == "row":
            keep = tab.by_line.get(eff.line)
            if keep is None or not tab.alive[keep] or tab.rows[keep][eff.column] != eff.before:
                return f"line {eff.line} no longer holds the id `{vv.spelled(eff.before)}`"
            others = [ri for ri, row in enumerate(tab.rows) if tab.alive[ri] and ri != keep and eff.column < len(row) and row[eff.column] == eff.before]
            if not others:
                return f"the id `{vv.spelled(eff.before)}` is on one line only"
            if not check_only:
                for ri in others:
                    tab.alive[ri] = False
                    record(tab, tab.lines[ri], None, "\t".join(tab.rows[ri]), "", eff.rule, "user", dec)
            return None
        return f"an unknown target {eff.target}"

    def _recheck_tables(self, tabs: list[_Tab]) -> list[cleaning.Table]:
        out = []
        for tab in tabs:
            t = tab.source.table
            headers = tuple(tab.headers)
            read = replace(tab.read, headers=headers)
            keep = [ri for ri in range(len(tab.rows)) if tab.alive[ri]]
            auto = reading.Automatic(read, tuple(tuple(tab.rows[ri]) for ri in keep), tuple(tab.lines[ri] for ri in keep), (), t.auto.counts,
                                     reading.header_items(headers, read.header_line))
            out.append(cleaning.Table(auto, id_column=headers[tab.idcol] if tab.idcol >= 0 else None, is_metadata=t.is_metadata,
                                      marked=tuple(headers[c] for c in tab.marked)))
        return out

    # -- writing --
    def refusal(self) -> Optional[str]:
        """Why the copy cannot be written now (D-1179), in plain words; None when nothing is open (PROVISIONAL words, read in TL-W)."""
        st = self._state()
        stop = self.similar_stop()
        if stop is not None:
            return "Not written: " + stop.skipped + " Add other files, or check the files."
        count = self.open_count()
        if count.total == 0:
            return None
        parts = []
        if count.items_open:
            numbers = [st.numbers[i.id] for i in st.findings.items if i.id not in st.decided]
            which = ", ".join(f"item {n}" for n in numbers[:20]) + (", ..." if len(numbers) > 20 else "")
            word = "item is" if count.items_open == 1 else "items are"
            parts.append(f"{count.items_open} {word} still open ({which}).")
        if count.kinds_pending:
            parts.append(f"The fixes of the characters inside values are not accepted yet ({_n(count.kinds_pending, 'kind')}): accept them, or untick a kind to keep it as written.")
        return "Not written: " + " ".join(parts) + " Decide them, or save your choices so far."

    def numbers_only(self) -> int:
        """How many ids without a match are in a pair that differs only in its numbers and is not suggested (items 473, 515)."""
        return self._state().findings.similar.numbers_only

    def similar_stop(self) -> Optional[cleaning.Similar]:
        """The stop of the similar-spellings check (item 339): not None when there were too many ids to compare. The check is never skipped: while this holds nothing can be written."""
        similar = self._state().findings.similar
        return similar if similar.skipped else None

    def write(self, out_dir) -> Written:
        """The ONE pass (design 5.5): the copies, `changes.tsv`, `id_changes.tsv`, `report.txt` and `decisions.yaml`, into `out_dir`, which must be new or empty.
        Refused while anything is open. The user's files are only read."""
        why = self.refusal()
        if why:
            raise WriteRefused(why)
        out = Path(out_dir)
        if out.exists() and (not out.is_dir() or any(out.iterdir())):
            raise WriteRefused(f"Not written: the folder {out} is not empty. Choose a new or empty folder; your files are never written over.")
        st = self._state()
        names = {}        # `fold_key` of each copy -> the table: names that differ only by capitals or the Unicode form are one name (D-1286)
        records = {fold_key(n) for n in RECORD_FILES}
        for tab in st.tabs:
            name = tab.read.name + ".tsv"
            if fold_key(name) in records:
                raise WriteRefused(f"Not written: the copy of {tab.label} would be called {name}, the name of a record file. Rename the file and add it again.")
            if fold_key(name) in names:
                raise WriteRefused(f"Not written: {names[fold_key(name)]} and {tab.label} would both be written as {name} (capitals and the way an accented letter "
                                   "is stored do not make two names). Rename one of the files and add it again.")
            names[fold_key(name)] = tab.label
            if len(set(tab.headers)) != len(tab.headers):
                raise WriteRefused(f"Not written: {tab.label} would hold two columns with the same name. Rename one.")
        originals = {s.path.resolve() for s in self._sources}
        if any((out / n).resolve() in originals for n in [t.read.name + ".tsv" for t in st.tabs] + list(RECORD_FILES)):
            raise WriteRefused("Not written: a written file would replace one of your files. Choose another folder.")
        contents, change_rows, id_rows = self._outputs(st)
        made_dir = not out.exists()
        out.mkdir(parents=True, exist_ok=True)
        written: dict = {}
        try:
            for name, data in contents.items():
                path = out / name
                path.write_bytes(data)
                written[name] = path
            sha = {name: hashlib.sha256(data).hexdigest() for name, data in contents.items()}
            record = self._record_data(st, outputs=sha)
            data = record_yaml(record).encode("utf-8")
            (out / "decisions.yaml").write_bytes(data)
            written["decisions.yaml"] = out / "decisions.yaml"
            sha["decisions.yaml"] = hashlib.sha256(data).hexdigest()
        except OSError as exc:
            for path in written.values():
                path.unlink(missing_ok=True)
            if made_dir:
                try:
                    out.rmdir()
                except OSError:
                    pass
            raise WriteRefused(f"Not written: {exc}. Nothing was left in the folder.") from exc
        return Written(out, written, sha, len(change_rows), len(id_rows))

    def _outputs(self, st: _State) -> tuple[dict, list, list]:
        contents: dict[str, bytes] = {}
        line_in_copy: dict[tuple[str, int], int] = {}
        for tab in st.tabs:
            at = 1
            text_rows = [tab.headers] + [tab.rows[ri] for ri in range(len(tab.rows)) if tab.alive[ri]]
            src_lines = [tab.read.header_line] + [tab.lines[ri] for ri in range(len(tab.rows)) if tab.alive[ri]]
            for line, cells in zip(src_lines, text_rows):
                line_in_copy[(tab.label, line)] = at
                at += 1 + len(_BREAK.findall(tsv_line(cells)))
            contents[tab.read.name + ".tsv"] = tsv_bytes(tab.headers, [tab.rows[ri] for ri in range(len(tab.rows)) if tab.alive[ri]])
        order = {tab.label: i for i, tab in enumerate(st.tabs)}
        heads = {tab.label: tab.read.headers for tab in st.tabs}
        rows = []
        for ch in sorted(st.changes, key=lambda c: (order[c.table], c.line, c.seq)):
            removed = ch.col is None
            in_copy = "" if removed or (ch.table, ch.line) not in line_in_copy else str(line_in_copy[(ch.table, ch.line)])
            orig_heads = heads[ch.table]
            column = "" if removed else (orig_heads[ch.col] if ch.col < len(orig_heads) else f"(column {ch.col + 1})")
            rows.append(change_row(ch.table, ch.line, in_copy, "" if removed else str(ch.col + 1), column, ch.before, ch.after, ch.rule, ch.by, ch.decision))
        contents["changes.tsv"] = tsv_bytes(CHANGE_COLUMNS, rows)
        # the id change table: derived from the change table (the id cells), from the text as read to the text written
        first: dict = {}
        last: dict = {}
        idcol = {tab.label: tab.idcol for tab in st.tabs}
        header_line = {tab.label: tab.read.header_line for tab in st.tabs}
        removed_lines = {(r[0], r[1]) for r in rows if r[3] == ""}
        for r in rows:
            table, line, col = r[0], r[1], r[3]
            if col == "" or int(col) - 1 != idcol[table] or int(line) == header_line[table] or r[10] == "reader" or (table, line) in removed_lines:
                continue
            first.setdefault((table, line), r[5])
            last[(table, line)] = r[6]
        agg: dict = {}
        for key, before in first.items():
            after = last[key]
            if before != after:
                table, line = key
                agg.setdefault((table, before, after), []).append(int(line))
        id_rows = []
        for (table, before, after), lines in sorted(agg.items(), key=lambda kv: (order[kv[0][0]], kv[0][1], kv[0][2])):
            id_rows.append(id_change_row(table, heads[table][idcol[table]], before, after, lines))
        contents["id_changes.tsv"] = tsv_bytes(ID_CHANGE_COLUMNS, id_rows)
        contents["report.txt"] = self._report(st, rows, id_rows).encode("utf-8")
        return contents, rows, id_rows

    def _report(self, st: _State, change_rows, id_rows) -> str:
        """The report as a screen would show it (PROVISIONAL words, read by the owner in TL-W). No time: the same run gives the same report."""
        lines = ["TEST_LAB set check: corrected copies", ""]
        lines.append(f"Files: {len(st.tabs)}")
        for tab in st.tabs:
            r = tab.read
            how = f"encoding {r.encoding}, separator {reading.SEPARATORS.get(r.separator, r.separator)}" if r.kind == "text" else f"sheet {r.sheet}"
            idc = f"id column `{vv.spelled(tab.read.headers[tab.idcol])}`" if tab.idcol >= 0 else "no id column"
            role = "metadata" if tab.source.table.is_metadata else ("data" if tab.idcol >= 0 else "look-up table")
            kept = sum(tab.alive)
            lines.append(f"  {tab.label} ({how}; {idc}; {role}): {_n(len(tab.rows), 'row')} after the automatic cleaning, {kept} written as {r.name}.tsv")
        total = reading.Counts()
        for tab in st.tabs:
            c = tab.source.table.auto.counts
            total = reading.Counts(total.end_spaces + c.end_spaces, total.bom + c.bom, total.windows_line_ends + c.windows_line_ends,
                                   total.old_mac_line_ends + c.old_mac_line_ends, total.empty_lines + c.empty_lines)
        lines += ["", f"Cleaned automatically: {_n(total.end_spaces, 'end space')}, {_n(total.bom, 'byte-order mark')}, {_n(total.windows_line_ends, 'Windows line end')}, "
                      f"{_n(total.old_mac_line_ends, 'old Mac line end')}, {_n(total.empty_lines, 'empty line')} removed."]
        states = self.kind_states()
        if self._panel:
            lines.append("Inside values:")
            for iv in self._panel:
                what = "fixed" if states[iv.key] == ACCEPTED else "kept as written"
                lines.append(f"  {iv.name}: {_n(iv.cell_count, 'cell')}, {what}")
        missing = [m for m in st.findings.set_check.missing if m.ids]
        if len(st.findings.set_check.missing) > 1:
            lines += ["", "Ids missing from a file (information, after your decisions):"]
            lines += [f"  {met} of {total} ids of {one} are in {other}." for one, other, met, total in st.findings.set_check.shares()]
            for m in missing:
                lines.append(f"  {m.table} lacks {_n(len(m.ids), 'id')} of the other files:")
                lines += [f"    `{vv.spelled(value)}` (in {', '.join(holders)})" for value, holders in m.ids]
            if not missing:
                lines.append("  none: every file has every id of the other files.")
        active = self.active_decisions()
        below, by_check = self.not_suggested(), self.not_suggested_by_check()
        lines += ["", f"Similar spellings were suggested from {self._threshold:.2f} alike (0 to 1)."]
        left_out = st.findings.similar.numbers_only
        if left_out:
            lines.append(numbers_only_line(left_out, self._numbers_check))
        elif not self._numbers_check:                    # the report is what is kept: without the line a reader thinks number-only differences were checked
            lines.append("The check for a typing error in the numbers is off.")
        lines += ["", f"Your decisions: {len(active)}"]
        for position, e in enumerate(active, 1):                 # the number the screen shows; the log number is added when it differs
            lines.append("")
            head = f"  Decision {position}" + ("" if position == e.number else f" (number {e.number} in changes.tsv and decisions.yaml)")
            if e.action == "bulk":
                lines.append(f"{head}: every item of the kind {e.kind} ({e.scope}): {e.choice}, {_n(len(e.bulk), 'item')}")
            elif e.action == "affix":
                lines.append(f"{head}: {e.category}: removed `{vv.spelled(e.value)}` from the {'end' if e.scope == 'suffix' else 'start'} of {_n(len(set(self.reached(e.number).values())), 'id')} of {e.item}")
            else:
                shown = ", ".join(f"`{s}`" for _v, s, _p in e.names[:6]) + (", ..." if len(e.names) > 6 else "")
                extra = f" `{vv.spelled(e.value)}`" if e.value is not None else ""
                extra += "".join(f" `{vv.spelled(m)}` -> `{vv.spelled(t)}`" for m, t in e.typed)
                extra += f" line {e.line}" if e.line is not None else ""
                why_not = "not asked: the check for a typing error in the numbers is off" if e.number in by_check else "not asked at the value set now"
                extra_after = f" ({why_not}; the decision stays)" if e.number in below else ""
                if e.why:
                    extra += f" (suggested: {e.why})"
                if e.reason:
                    extra_after += f". Your reason: {vv.spelled(e.reason)}"
                lines.append(f"{head}: {e.category}: {e.choice}{extra} ({shown}){extra_after}")
        user = sum(1 for r in change_rows if r[10] == "user")
        lines += ["", f"Written: {', '.join(tab.read.name + '.tsv' for tab in st.tabs)}, changes.tsv ({_n(len(change_rows), 'change')}, {user} from your decisions), "
                      f"id_changes.tsv ({_n(len(id_rows), 'id')}), decisions.yaml.", "Your original files are not changed."]
        return "\n".join(lines) + "\n"

    def _inputs(self, st: _State) -> list:
        out = []
        for tab in st.tabs:
            r, t = tab.read, tab.source.table
            if tab.source.path not in self._sha:
                self._sha[tab.source.path] = _sha256_file(tab.source.path)
            out.append({
                "table": tab.label, "file": tab.source.path.name, "sha256": self._sha[tab.source.path], "kind": r.kind,
                "encoding": r.encoding, "separator": reading.SEPARATORS.get(r.separator) if r.separator else None, "sheet": r.sheet,
                "header_line": r.header_line, "id_column": t.id_column, "role": "metadata" if t.is_metadata else ("data" if t.id_column is not None else "look-up"),
                "marked": list(t.marked), "copy": r.name + ".tsv",
                "automatic": {"end_spaces": t.auto.counts.end_spaces, "bom": t.auto.counts.bom, "windows_line_ends": t.auto.counts.windows_line_ends,
                              "old_mac_line_ends": t.auto.counts.old_mac_line_ends, "empty_lines": t.auto.counts.empty_lines},
            })
        return out

    def _record_data(self, st: _State, outputs: Optional[dict] = None) -> dict:
        states = self.kind_states()
        data: dict = {
            "format": RECORD_FORMAT, "tool": f"test_lab {_tool_version()}", "rules_version": vv.RULES_VERSION, "unicode_version": unicodedata.unidata_version,
            "similar_threshold": f"{self._threshold:.2f}",
            "numbers_check": self._numbers_check,
            "inputs": self._inputs(st),
            "inside_values": [{"key": iv.key, "name": iv.name, "state": states[iv.key], "cells": iv.cell_count} for iv in self._panel],
            "open": {"items": self.open_count().items_open, "kinds": self.open_count().kinds_pending},
            "log": [_entry_dict(e) for e in self._log],
            "active": [e.number for e in self.active_decisions()],
        }
        if self._replaces:
            data["replaces"] = [{"copy": n, "sha256": s} for n, s in self._replaces]
        if outputs is not None:
            data["outputs"] = [{"file": n, "sha256": s} for n, s in outputs.items()]
        return data

    def record_text(self) -> str:
        """"Save my choices so far" (design 5.6): the decision record without a copy, so an interrupted run can go on later."""
        return record_yaml(self._record_data(self._state()))

    # -- reuse --
    def reuse_plan(self, record) -> ReusePlan:
        """What the record would do here, without doing it (D-1180: asked, never automatic). `record`: a `Path`, its text, or the dict of `read_record`."""
        data = record if isinstance(record, dict) else read_record(record)
        fork = self._fork()
        st = self._state()
        here = {i["table"]: i for i in self._inputs(st)}
        theirs = {i["table"]: i for i in data.get("inputs", [])}
        shas = {i["sha256"] for i in theirs.values()}
        files = []
        for label, i in here.items():
            files.append((label, "same" if i["sha256"] in shas else ("changed" if label in theirs else "new")))
        here_shas = {i["sha256"] for i in here.values()}
        missing = tuple(sorted(label for label, i in theirs.items() if label not in here and i["sha256"] not in here_shas))
        notes = []
        if data.get("rules_version") != vv.RULES_VERSION:
            notes.append(f"the record used the rules version {data.get('rules_version')}; this tool uses {vv.RULES_VERSION}")
        if data.get("unicode_version") != unicodedata.unidata_version:
            notes.append(f"the record used the rules of Unicode {data.get('unicode_version')}; this app uses {unicodedata.unidata_version}")
        note = ("Note: " + "; ".join(notes) + ": the items may differ.") if notes else None
        theirs_value = _recorded_threshold(data)
        said = (f"The record suggested similar spellings from {theirs_value:.2f}." if "similar_threshold" in data else
                f"The record holds no value for the similar spellings: it was made with {theirs_value:.2f}, the fixed value then.")
        if theirs_value != fork._threshold:
            fork = fork._with_threshold(theirs_value)
            said += " Reusing sets that value."
        theirs_numbers = bool(data.get("numbers_check", True))
        if theirs_numbers != fork._numbers_check:
            fork = fork._with_threshold(fork._threshold, theirs_numbers)
            said += f" The record had the check for a typing error in the numbers {'on' if theirs_numbers else 'off'}. Reusing sets that."
        st = fork._state()
        entries = [_entry_from(d) for d in data.get("log", [])]
        # the kinds of 5.8: the state the record ended with, for the kinds found here and not yet decided
        rec_state: dict[str, str] = {}
        for e in entries:
            if e.action == "fixes":
                rec_state.update({k: ACCEPTED for k in e.accepted})
                rec_state.update({k: KEPT for k in e.kept})
            elif e.action == "undo_fix":
                rec_state.pop(e.key, None)
        mine = fork.kind_states()
        kinds = tuple(sorted((k, v) for k, v in rec_state.items() if mine.get(k) == PENDING))
        if kinds:
            fork._append(action="fixes", accepted=tuple(k for k, v in kinds if v == ACCEPTED), kept=tuple(k for k, v in kinds if v == KEPT))
            fork._settle()
        undone = {e.undoes for e in entries if e.action == "undo"}
        decisions = []
        for e in entries:
            if e.action not in ("decide", "bulk") or e.number in undone:
                continue
            parts = [(e.item, e.signature, e.value, e.kind)] if e.action == "decide" else [(i, s, v, "GroupItem") for i, s, v in e.bulk]
            for item_id, sig, value, kind in parts:
                fst = fork._state()
                found = next((it for it in fst.findings.items if it.id == item_id), None)
                if found is None and kind == "SimilarPair" and len(e.names) == 2 and vv.differ_only_in_numbers(e.names[0][0], e.names[1][0]):
                    why, ok = ("the check for a typing error in the numbers is off" if not fork._numbers_check else
                               "the two ids differ only in their numbers and are not suggested as one id here: one of them has a match, or they differ by more than one digit or one swap"), False
                elif found is None:
                    why, ok = "its values are not found again (a file changed, or an earlier choice changed them)", False
                elif _signature(found.payload) != sig:
                    why, ok = "the item has other values now (a new member or a new value): it is asked again", False
                elif item_id in fst.decided:
                    why, ok = "already decided in this run", False
                else:
                    try:
                        fork._decide(item_id, e.choice, value=value, values=dict(e.typed) if e.typed else None, line=e.line, reused_from=e.number, reason=e.reason)
                        why, ok = "the same item with the same values", True
                    except AssistantError as exc:
                        why, ok = f"it cannot be applied here: {exc}", False
                decisions.append(ReuseDecision(e.number, kind, e.choice, e.names, ok, why))
        replaces = tuple((o["file"], o["sha256"]) for o in data.get("outputs", []) if o["file"] not in RECORD_FILES)
        return ReusePlan(len(self._log), tuple(files), missing, kinds, tuple(decisions), note, replaces, tuple(fork._log[len(self._log):]), fork._threshold, said, fork._numbers_check)

    def reuse(self, plan: ReusePlan) -> tuple[LogEntry, ...]:
        """The user's "Reuse": the earlier choices of the plan are applied (each a new log entry naming the earlier number). Refused when the run changed since."""
        if plan.base != len(self._log):
            raise AssistantError("Your decisions changed since this record was read: read it again.")
        self._log.extend(plan.entries)
        if plan.replaces:
            self._replaces = plan.replaces
        if (plan.similar_threshold, plan.numbers_check) != (self._threshold, self._numbers_check):
            self._threshold, self._numbers_check = plan.similar_threshold, plan.numbers_check
            self._befores, self._seen, self._previous = {}, {}, None
        self._cache = None
        return plan.entries + self._settle()

