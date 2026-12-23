"""The headless model of the TEST_LAB screen (slice TL9a): "Prepare and check files" from the files to the written copies. No Shiny.

It does not decide anything and has no rule of its own about ids or characters: it holds what the user named (the files, the encoding, the separator, the id column), makes the
`test_lab.assistant.Run` of the libraries, and turns what the libraries found into things a screen draws (the counts, the kinds inside values, the item in hand with its buttons, the
decisions with Undo, the refusal to write, the zip of the copies). Every decision, every count and every copy is the library's (`test_lab.reading`, `cleaning`, `assistant`).

The order the user goes through (design 4.2): the files are added; each text file gets its encoding and separator named (a proposal is shown, never applied by itself); nothing is
read in full until every file has them (`read_files`); the id column of each table is named, or "no id column" (nothing is assumed, D-1181); then the set is checked
(`check`). After that the files are locked: changing them starts again and drops the decisions (`unlock`), and the model says so before it does it.

The user's files are only read. The model keeps its own copy of each file in a folder of its own (`scratch`), removed by `close()`; what is written is a new folder of the run, never beside
an original (`Run.write` refuses that too).

PROVISIONAL (read by Eve in the review of the first screen): the choice "all sheets of a workbook that hold cells are ticked"; the proposal of the separator (the one used most in the header line,
outside quotes); the single field "Type a value" of a group (applied to every member of it); the first suggestion of each item as the value of "Apply to every item of this kind"; the
words that `words.py` marks PROVISIONAL.

# @deps
# provides: class:PrepareModel, class:FileEntry, class:TableEntry, class:ItemView, class:Button, class:BulkView, class:AutoCount, class:InsideLine, class:FileRefused, class:ReadFailed, constant:NO_ID
# consumes: libs/test_lab/src/test_lab/reading.py, cleaning.py, assistant.py, libs/utils/src/utils/value_variants.py, app/testlab/words.py
# consumed_by: app/testlab/screen.py, app/tests/test_testlab_model.py, app/tests/test_testlab_screen_browser.py
# doc: .claude/design/spaces/TEST_LAB.md (sections 4, 5, 6), D-1175, D-1179, D-1180, D-1181, D-1189, D-1192, D-1193
# @end_deps
"""
from __future__ import annotations

import io
import re
import shutil
import tempfile
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional, Sequence

from test_lab import assistant, cleaning, reading
from test_lab.assistant import AssistantError, Run, Source, WriteRefused, Written
from test_lab.cleaning import CleaningInputError, ColumnItem, GroupItem, Repeat, SimilarPair, SingleItem, Table
from test_lab.reading import Damage, HeaderItem, ReadRefused, ShownStored, XlsWholeNumbers
from utils import value_variants as vv

from app.testlab import words

NO_ID = "\u0000no id column"          # the value of "this file has no id column" (a look-up table); never a header
TEXT_SUFFIXES = (".tsv", ".txt", ".csv")
EXCEL_SUFFIXES = reading.EXCEL_SUFFIXES + (reading.OLD_EXCEL_SUFFIX,)
ENCODINGS = tuple(words.ENCODING_NAMES)
SEPARATORS = tuple(reading.SEPARATORS)
ZIP_NAME = "testlab_copies.zip"
_ZIP_TIME = (2026, 1, 1, 0, 0, 0)         # a fixed time, so that the same copies give the same zip bytes


class FileRefused(ValueError):
    """A request the screen refuses, with a plain sentence (`str(error)`)."""


class ReadFailed(FileRefused):
    """Some files could not be read as named; `errors` maps a file name to its sentence. Nothing was read."""

    def __init__(self, errors: dict):
        super().__init__(" ".join(errors.values()))
        self.errors = errors


@dataclass
class TableEntry:
    """One table of the set: a text file, or one sheet of a workbook."""
    label: str
    read: reading.Read
    id_choice: str = ""            # "" not chosen yet; NO_ID; or a header of the table
    sheet: Optional[str] = None


@dataclass
class FileEntry:
    """One file the user added. `kind` is "text" or "excel". For a text file `encoding` and `separator` stay "" until the user names them; `proposal` is only shown."""
    name: str
    path: Path
    kind: str
    encoding: str = ""
    separator: str = ""
    proposed_encoding: str = ""
    proposed_separator: str = ""
    proposal_text: str = ""
    warning: str = ""
    error: str = ""
    workbook: Optional[reading.Workbook] = None
    ticked: tuple[str, ...] = ()
    tables: list = field(default_factory=list)


@dataclass(frozen=True)
class Button:
    """A choice of an item. `kind`: "plain" (a click decides), "typed" (needs the text of the box beside it), "line" (a line to keep)."""
    key: str
    label: str
    kind: str = "plain"


@dataclass(frozen=True)
class BulkView:
    """"Apply to every item of this kind (N)": what it covers and what each item would get, so that the user sees it before she clicks (D-1160)."""
    kind: str
    scope: str
    count: int
    lines: tuple[str, ...]
    use_label: str
    keep_label: str


@dataclass(frozen=True)
class ItemView:
    item_id: str
    number: int
    position: int            # the place of this item among the open items, from 1
    open_total: int
    decided_total: int
    total: int
    title: str
    lines: tuple[str, ...]
    buttons: tuple[Button, ...]
    typed_label: str
    bulk: Optional[BulkView]
    note: str = ""


@dataclass(frozen=True)
class AutoCount:
    """One count of text 4 and the list behind it: rows of (file, line, column, before, after), with invisible characters written out."""
    key: str
    text: str
    count: int
    rows: tuple[tuple, ...]


@dataclass(frozen=True)
class InsideLine:
    """One kind of text 5: the key, the line of words, the default tick, the state ("pending", "accepted", "kept") and its cells (file, line, column, before, after)."""
    key: str
    text: str
    ticked: bool
    state: str
    note: str
    cells: tuple[tuple, ...]


@dataclass(frozen=True)
class DecisionView:
    number: int
    text: str


def _quoted(text: str) -> str:
    return f"`{text}`"


def _where(places: Sequence[tuple]) -> str:
    by: dict = {}
    for table, line in places:
        by.setdefault(str(table), []).append(line)
    return "; ".join(f"{t} {'line' if len(ls) == 1 else 'lines'} {', '.join(str(n) for n in ls)}" for t, ls in by.items())


def proposed_separator(path: Path, encoding: str) -> str:
    """PROVISIONAL: the separator of the first non-empty line, outside quotes (the one used most: tab, comma or semicolon; a tab when none). Only a proposal."""
    try:
        head = path.read_bytes()[:65536].decode(encoding, errors="replace")
    except (LookupError, OSError):
        return "\t"
    for raw in head.splitlines():
        if raw.strip():
            counts = {s: 0 for s in SEPARATORS}
            quoted = False
            for ch in raw:
                if ch == '"':
                    quoted = not quoted
                elif not quoted and ch in counts:
                    counts[ch] += 1
            best = max(SEPARATORS, key=lambda s: (counts[s], s == "\t"))
            return best if counts[best] else "\t"
    return "\t"


class PrepareModel:
    """The state of one run of "Prepare and check files" (see the module text). `scratch_parent`: where the model makes its own folder (None: the system's temporary folder)."""

    def __init__(self, scratch_parent: Optional[Path] = None, *, clock: Optional[Callable[[], str]] = None):
        if scratch_parent is not None:
            Path(scratch_parent).mkdir(parents=True, exist_ok=True)
        self.scratch = Path(tempfile.mkdtemp(prefix="testlab_", dir=str(scratch_parent) if scratch_parent else None))
        (self.scratch / "in").mkdir()
        self._clock = clock
        self._files: dict[str, FileEntry] = {}
        self._run: Optional[Run] = None
        self._written: Optional[tuple[int, Written, bytes, str]] = None      # (log length when written, what, zip bytes, the words)
        self._current: str = ""                                               # the item in hand
        self._closed = False
        self._metadata = ""

    def close(self) -> None:
        """Remove the model's own folder (only that: the user's files were never here)."""
        shutil.rmtree(self.scratch, ignore_errors=True)
        self._closed = True

    # ---- the files (step 1) ---------------------------------------------------------------------------------------------------
    @property
    def files(self) -> tuple[FileEntry, ...]:
        return tuple(self._files.values())

    @property
    def run(self) -> Optional[Run]:
        return self._run

    @property
    def locked(self) -> bool:
        return self._run is not None

    @property
    def is_read(self) -> bool:
        return bool(self._files) and all(f.tables for f in self._files.values())

    def tables(self) -> tuple[TableEntry, ...]:
        return tuple(t for f in self._files.values() for t in f.tables)

    def _open(self) -> None:
        if self._run is not None:
            raise FileRefused("The files are checked. To change them, use \"Change the files\": your decisions are dropped then.")

    def add_path(self, path) -> FileEntry:
        """Add a file the user has on disk (a test, or a command line): its bytes are copied; the file is never written."""
        path = Path(path)
        return self.add(path.name, path.read_bytes())

    def add(self, name: str, data: bytes) -> FileEntry:
        """Add a file the user gave (its name and its bytes). Refused, with the reason, when the format is not one TEST_LAB reads, the name is already there, or a workbook cannot be opened."""
        self._open()
        name = Path(name).name
        suffix = Path(name).suffix.lower()
        if not name or name.startswith("."):
            raise FileRefused("A file has no usable name.")
        if suffix not in TEXT_SUFFIXES + EXCEL_SUFFIXES:
            raise FileRefused(f"{name} is not a format TEST_LAB reads: .tsv, .txt, .csv, .xlsx, .xlsm or .xls.")
        if name in self._files:
            raise FileRefused(f"A file called {name} is already added. Two files cannot have one name here: rename one of them and add it again.")
        path = self.scratch / "in" / name
        path.write_bytes(data)
        entry = FileEntry(name=name, path=path, kind="text" if suffix in TEXT_SUFFIXES else "excel")
        if entry.kind == "text":
            self._propose(entry)
        else:
            try:
                entry.workbook = reading.read_workbook(path)
            except ReadRefused as error:
                path.unlink(missing_ok=True)
                raise FileRefused(error.message) from error
            entry.ticked = tuple(t.sheet for t in entry.workbook.tables)
            if not entry.workbook.tables:
                path.unlink(missing_ok=True)
                raise FileRefused(f"{name} has no sheet with cells in it.")
        self._files[name] = entry
        return entry

    def _propose(self, entry: FileEntry) -> None:
        """The encoding proposal of a text file (text 1) and the separator proposal; nothing is applied (D-1164)."""
        proposal = reading.proposal(entry.path)
        entry.proposed_encoding = proposal.encoding
        entry.proposed_separator = proposed_separator(entry.path, proposal.encoding)
        line = proposal.finding.bad_byte.line if proposal.finding.bad_byte else None
        if proposal.finding.family == "UTF-8" or proposal.finding.bad_byte is None:
            entry.proposal_text = words.encoding_proposal_utf8(entry.name) if proposal.encoding == "utf-8" else \
                f"{entry.name} is saved as {words.encoding_label(proposal.encoding)} (proposed). Choose the encoding of this file. TEST_LAB saves the copy as UTF-8; your file is not changed."
        else:
            text = proposal.finding.line_reading or ""
            entry.proposal_text = words.encoding_proposal(entry.name, proposal.encoding, line if line is not None else 0, text) if line is not None else \
                words.encoding_proposal_utf8(entry.name).replace("saved as UTF-8 (proposed)", f"saved as {words.encoding_label(proposal.encoding)} (proposed)")

    def remove(self, name: str) -> None:
        self._open()
        entry = self._files.pop(name, None)
        if entry is not None:
            entry.path.unlink(missing_ok=True)
            self._invalidate_read()

    def set_format(self, name: str, encoding: str, separator: str) -> None:
        """Name the encoding and the separator of a text file. Naming again after the files were read drops the read (the user chose again)."""
        self._open()
        entry = self._entry(name, "text")
        if encoding not in ("",) + ENCODINGS:
            raise FileRefused(f"{name}: the encoding must be one of {', '.join(words.encoding_label(e) for e in ENCODINGS)}.")
        if separator not in ("",) + SEPARATORS:
            raise FileRefused(f"{name}: the separator must be a tab, a comma or a semicolon.")
        entry.encoding, entry.separator, entry.error = encoding, separator, ""
        entry.warning = ""
        self._invalidate_read()

    def use_proposal(self, name: str) -> None:
        """The click "Use the proposal": name the proposed encoding and separator."""
        entry = self._entry(name, "text")
        self.set_format(name, entry.proposed_encoding, entry.proposed_separator)

    def set_sheets(self, name: str, sheets: Sequence[str]) -> None:
        self._open()
        entry = self._entry(name, "excel")
        known = [t.sheet for t in entry.workbook.tables]
        wrong = [s for s in sheets if s not in known]
        if wrong:
            raise FileRefused(f"{name} has no sheet {wrong[0]} with cells in it.")
        entry.ticked = tuple(s for s in known if s in sheets)
        self._invalidate_read()

    def _entry(self, name: str, kind: Optional[str] = None) -> FileEntry:
        entry = self._files.get(name)
        if entry is None:
            raise FileRefused(f"There is no file {name} in the list.")
        if kind and entry.kind != kind:
            raise FileRefused(f"{name} is not a {'text file' if kind == 'text' else 'workbook'}.")
        return entry

    def _invalidate_read(self) -> None:
        for entry in self._files.values():
            entry.tables = []

    def ready_to_read(self) -> Optional[str]:
        """None when every file has what it needs to be read in full, else the sentence that says what is missing (design 4.2: nothing is read before that)."""
        if not self._files:
            return "Add at least one file."
        for entry in self._files.values():
            if entry.kind == "text" and not (entry.encoding and entry.separator):
                return f"Name the encoding and the separator of {entry.name}. Nothing is read until every file has them."
            if entry.kind == "excel" and not entry.ticked:
                return f"Tick at least one sheet of {entry.name}."
        return None

    def read_files(self) -> None:
        """Read every file in full as named. All or nothing: when one cannot be read as named, nothing is read and the sentences say which and why (text 2)."""
        self._open()
        why = self.ready_to_read()
        if why:
            raise FileRefused(why)
        errors: dict = {}
        made: dict = {}
        for entry in self._files.values():
            entry.error = ""
            try:
                if entry.kind == "text":
                    r = reading.read_text(entry.path, entry.encoding, entry.separator)
                    made[entry.name] = [TableEntry(r.file, r)]
                    entry.warning = words.latin1_warning(r.preview.windows_only_line) if r.preview is not None and r.preview.warning else ''
                else:
                    book = reading.read_workbook(entry.path, sheets=entry.ticked)
                    made[entry.name] = [TableEntry(f"{t.file} ({t.sheet})", t, sheet=t.sheet) for t in book.tables]
                    if not book.tables:
                        raise ReadRefused(f"{entry.name} has no sheet with cells among the ticked sheets.")
            except ReadRefused as error:
                entry.error = words.encoding_fails(entry.name, entry.encoding, error.line) if (entry.kind == "text" and error.value is not None) else error.message
                errors[entry.name] = entry.error
        if errors:
            raise ReadFailed(errors)
        for name, tables in made.items():
            self._files[name].tables = tables
        names: dict = {}
        for t in self.tables():
            copy = t.read.name + ".tsv"
            if copy in names:
                for entry in self._files.values():
                    entry.tables = []
                raise FileRefused(f"{names[copy]} and {t.label} would both be written as {copy}. Rename one of the files and add it again.")
            names[copy] = t.label

    def _table(self, label: str) -> TableEntry:
        for t in self.tables():
            if t.label == label:
                return t
        raise FileRefused(f"There is no table {label}.")

    def set_id(self, label: str, choice: str) -> None:
        """Name the id column of a table (a header of it) or `NO_ID` (a look-up table, D-1181: nothing is assumed)."""
        self._open()
        t = self._table(label)
        if choice != NO_ID and choice not in t.read.headers:
            raise FileRefused(f"{label} has no column `{vv.spelled(choice)}`.")
        t.id_choice = choice

    def metadata_label(self) -> str:
        return self._metadata

    def set_metadata(self, label: str) -> None:
        """Which table is the metadata ("" for none). At most one; it must have an id column named."""
        self._open()
        if label:
            t = self._table(label)
            if t.id_choice in ("", NO_ID):
                raise FileRefused(f"Name the id column of {label} first: the metadata has one.")
        self._metadata = label

    def ready_to_check(self) -> Optional[str]:
        if not self.is_read:
            return "Read the files first."
        for t in self.tables():
            if not t.id_choice:
                return f"Name the id column of {t.label}, or say that it has none."
        return None

    def check(self, what: str = "id") -> Run:
        """Make the set check: the automatic cleaning, the kinds inside values and the items to decide (the libraries' own). After it the files are locked."""
        self._open()
        why = self.ready_to_check()
        if why:
            raise FileRefused(why)
        sources = []
        meta = self.metadata_label()
        for entry in self._files.values():
            for t in entry.tables:
                id_column = None if t.id_choice == NO_ID else t.id_choice
                table = Table(reading.automatic(t.read), id_column=id_column, is_metadata=(t.label == meta))
                sources.append(Source(entry.path, table))
        try:
            self._run = Run(sources, clock=self._clock, what=what)
            self._run.items                                  # the findings are made here, so that a refusal comes now
        except (CleaningInputError, AssistantError) as error:
            self._run = None
            raise FileRefused(str(error)) from error
        self._written = None
        self._current = ""
        return self._run

    def unlock(self) -> None:
        """"Change the files": the decisions are dropped, the choices of the files (encoding, separator, id column) stay."""
        self._run = None
        self._written = None
        self._current = ""

    # ---- what the screen shows after the check -------------------------------------------------------------------------------
    def _need_run(self) -> Run:
        if self._run is None:
            raise FileRefused("Check the files first.")
        return self._run

    def automatic(self) -> tuple[AutoCount, ...]:
        """The automatic counts (text 4), each with its list (design 4.2, step 2). The Windows line ends are counted by the library and not listed for the user (text 4)."""
        run = self._need_run()
        trim, empty, bom, excel = [], [], [], []
        for s in run.sources:
            auto = s.table.auto
            label = s.table.label
            if auto.counts.bom:
                bom.append((label, 1, "", "", "(an invisible marker at the start of the file)"))
            for c in auto.changes:
                row = (label, c.line, c.column or "", vv.spelled(c.before), vv.spelled(c.after))
                if c.rule == reading.RULE_TRIM:
                    trim.append(row)
                elif c.rule == reading.RULE_EMPTY_ROW:
                    empty.append((label, c.line, "", vv.spelled(c.before), ""))
                else:
                    excel.append(row + (c.rule,))
        text = words.automatic_line(len(trim), len(bom), len(empty), len(excel))
        out = [AutoCount("end_spaces", words._n(len(trim), "space") + " at the ends of cells", len(trim), tuple(trim)),
               AutoCount("bom", words._n(len(bom), "invisible marker") + " at the start of the file", len(bom), tuple(bom)),
               AutoCount("empty", words._n(len(empty), "empty line"), len(empty), tuple(empty))]
        if excel:
            out.append(AutoCount("excel", words._n(len(excel), "Excel cell") + " written as text", len(excel), tuple(excel)))
        self._auto_text = text
        return tuple(out)

    def automatic_text(self) -> str:
        self.automatic()
        return self._auto_text

    def inside_lines(self) -> tuple[InsideLine, ...]:
        """The kinds found inside values (text 5), each with its cells, its default tick and what the user did with it."""
        run = self._need_run()
        states = run.kind_states()
        out = []
        for iv in run.panel:
            cells = tuple((o.table, o.line, o.column, vv.spelled(o.value), vv.spelled(o.after)) for o in iv.occurrences)
            out.append(InsideLine(iv.key, words.inside_line(iv.character_count, iv.name, iv.cell_count, iv.fix), iv.ticked, states[iv.key], iv.note, cells))
        return tuple(out)

    def accept_fixes(self, ticked: Sequence[str]) -> None:
        run = self._need_run()
        try:
            run.accept_fixes(set(ticked))
        except AssistantError as error:
            raise FileRefused(str(error)) from error

    def undo_fix(self, key: str) -> str:
        run = self._need_run()
        try:
            entries = run.undo_fix(key)
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        return self._said_undone(entries[1:])

    def summary(self) -> str:
        """The second line of the top bar (design 4.1)."""
        if self._run is None:
            return ""      # the explanation of what the tool does is at the top of the central panel (words.TOOL_*, item 333)
        run = self._run
        n = len(run.sources)
        count = run.open_count()
        made = len(run.active_decisions())
        return (f"{words._n(n, 'file')} read. {self.automatic_text()} Inside values: {words._n(len(run.panel), 'kind')} offered (ticked). "
                f"{words._n(count.items_open, 'item')} still to decide, {words._n(made, 'decision')} made. Nothing is written until every item is decided.")

    # ---- the items (step 4) ---------------------------------------------------------------------------------------------------
    def open_numbers(self) -> list[int]:
        run = self._need_run()
        return [run.item_number(i.id) for i in run.open_items()]

    def current_item(self) -> str:
        """The id of the item in hand: the one the user went to, else the first open one; "" when none is open."""
        run = self._need_run()
        open_ids = [i.id for i in run.open_items()]
        if self._current in open_ids:
            return self._current
        return open_ids[0] if open_ids else ""

    def go(self, step: int) -> None:
        """Go to the next (+1) or the previous (-1) open item."""
        run = self._need_run()
        open_ids = [i.id for i in run.open_items()]
        if not open_ids:
            return
        here = open_ids.index(self.current_item())
        self._current = open_ids[(here + step) % len(open_ids)]

    def item_view(self, item_id: Optional[str] = None) -> Optional[ItemView]:
        run = self._need_run()
        item_id = item_id or self.current_item()
        if not item_id:
            return None
        item = run.item(item_id)
        open_ids = [i.id for i in run.open_items()]
        payload = item.payload
        title, lines, buttons, typed_label, note = self._describe(run, item)
        count = run.open_count()
        bulk = self._bulk(run, payload)
        return ItemView(item_id, run.item_number(item_id), open_ids.index(item_id) + 1 if item_id in open_ids else 0, len(open_ids), count.items_decided,
                        count.items_open + count.items_decided, title, tuple(lines), tuple(buttons), typed_label, bulk, note)

    def _describe(self, run: Run, item) -> tuple:
        p = item.payload
        table = item.table or ""
        if isinstance(p, GroupItem):
            title = p.sentence.split(":")[0]
            buttons = [Button(f"use:{i}", f"Use {vv.spelled(s.value)} for all") for i, s in enumerate(p.suggestions)]
            buttons += [Button("keep", "Keep separate"), Button("type", "Use the typed value for all", "typed")]
            return title, [p.sentence], buttons, "Type a value", ""
        if isinstance(p, SingleItem):
            where = _where(p.places)
            if p.kind == "unicode_form":
                text = words.single_unicode_form(p.spelled, where, p.suggestion)
                label = "Use the one-letter form"
            else:
                text = words.single_line_break(p.spelled, where)
                label = "Use a space for the line break"
            return "A single value to decide", [text], [Button("use", label), Button("type", "Use the typed value", "typed"), Button("leave", "Leave as written")], "Type a value", ""
        if isinstance(p, ColumnItem):
            n = p.cell_count
            ex = p.values[0].value if p.values else ""
            if p.kind == "decimal_comma":
                text = words.column_decimal_comma(p.column, p.table, n, ex) if p.convertible else words.column_decimal_comma_mixed(p.column, p.table, n, ex, p.others)
                label = f"Change to {p.values[0].suggestion}" if p.values else "Change to a dot"
            else:
                text = words.column_decoded_twice(p.column, p.table, n, ex, p.values[0].suggestion if p.values else "")
                label = "Correct the text"
            buttons = ([Button("convert", label)] if p.convertible else []) + [Button("leave", "Leave as written")]
            return "A whole column", [text], buttons, "", ""
        if isinstance(p, Repeat):
            maker = "trim" in p.created_by
            text = (words.repeat_after_trim if maker else words.repeat_in_file)(p.value, p.table, p.lines, p.identical)
            buttons = [Button(f"line:{ln}", f"Keep line {ln} only", "line") for ln in p.lines] + [Button("keep_all", "Keep both" if len(p.lines) == 2 else "Keep all")]
            diff = f" The rows differ in: {', '.join(p.differing_columns)}." if p.differing_columns else ""
            return "A repeated id", [text + diff], buttons, "", ""
        if isinstance(p, HeaderItem):
            text = words.header_item(p.spelled, table, p.line, p.trimmed, [run_header_name(run, table, c) for c in p.same_as], p.unusual)
            if "same_after_trim" in p.kinds:
                return "A header", [text], [Button("rename", "Use the typed name", "typed")], "Type a new name", ""
            return "A header", [text], [Button("clean", "Use the cleaned header"), Button("keep", "Keep as in the file"), Button("rename", "Use the typed name", "typed")], "Type a new name", ""
        if isinstance(p, ShownStored):
            cells = p.cells
            shown, stored = (cells[0][1], cells[0][2]) if cells else ("", "")
            text = words.shown_stored(p.header, table, len(cells), shown, stored)
            return "Shown and stored differ", [text], [Button("as_shown", f"Keep {shown}, as shown"), Button("as_stored", f"Keep the number {stored}")], "", ""
        if isinstance(p, XlsWholeNumbers):
            return "An old .xls file", [words.xls_whole(p.header, table)], [Button("as_stored", "Keep the number as stored")], "", \
                "If Excel showed `001`, save the file as .xlsx in Excel and add that file instead."
        if isinstance(p, Damage):
            return "Excel damage", [words.damage(p.cell, table, p.line, p.kind)], [Button("type", "Use the typed value", "typed"), Button("leave", "Leave as written")], "Type the right value", ""
        if isinstance(p, SimilarPair):
            a, b = p.first, p.second
            buttons = [Button("use:0", f"Use {vv.spelled(a.value)} for {vv.spelled(b.value)}"), Button("use:1", f"Use {vv.spelled(b.value)} for {vv.spelled(a.value)}"), Button("not_same", "Not the same")]
            return "Similar spelling, a guess", [cleaning.similar_sentence(p)], buttons, "", ""
        return "An item", [str(p)], [], "", ""

    def _bulk(self, run: Run, payload) -> Optional[BulkView]:
        if not isinstance(payload, GroupItem):
            return None
        same = [i for i in run.open_items() if isinstance(i.payload, GroupItem) and i.payload.group.kind == payload.group.kind and i.payload.scope == payload.scope]
        if len(same) < 2:
            return None
        lines = []
        for i in same:
            g = i.payload
            first = vv.spelled(g.suggestions[0].value) if g.suggestions else None
            lines.append(f"Item {run.item_number(i.id)}: {g.sentence}" + (f" Would use `{first}`." if first else " It has no suggestion."))
        return BulkView(payload.group.kind, payload.scope, len(same), tuple(lines), "Use the first suggestion of each item", "Keep all of them separate")

    def press(self, item_id: str, key: str, typed: str = "") -> str:
        """Decide an item with one of its buttons (`ItemView.buttons`); returns a plain sentence of what was decided. A refusal of the library is raised as `FileRefused` with its words."""
        run = self._need_run()
        item = run.item(item_id)
        p = item.payload
        try:
            if isinstance(p, GroupItem):
                if key.startswith("use:"):
                    run.decide(item_id, assistant.USE, value=p.suggestions[int(key[4:])].value)
                elif key == "keep":
                    run.decide(item_id, assistant.KEEP)
                elif key == "type":
                    run.decide(item_id, assistant.TYPE, values={m.value: typed for m in p.group.members})
                else:
                    raise FileRefused(f"Unknown choice {key}.")
            elif isinstance(p, SingleItem):
                {"use": lambda: run.decide(item_id, assistant.USE), "leave": lambda: run.decide(item_id, assistant.LEAVE),
                 "type": lambda: run.decide(item_id, assistant.TYPE, value=typed)}[key]()
            elif isinstance(p, ColumnItem):
                {"convert": lambda: run.decide(item_id, assistant.CONVERT), "leave": lambda: run.decide(item_id, assistant.LEAVE)}[key]()
            elif isinstance(p, Repeat):
                if key.startswith("line:"):
                    run.decide(item_id, assistant.KEEP_LINE, line=int(key[5:]))
                else:
                    run.decide(item_id, assistant.KEEP_ALL)
            elif isinstance(p, HeaderItem):
                if key == "rename":
                    run.decide(item_id, assistant.RENAME, value=typed)
                else:
                    run.decide(item_id, {"clean": assistant.CLEAN, "keep": assistant.KEEP}[key])
            elif isinstance(p, ShownStored):
                run.decide(item_id, {"as_shown": assistant.AS_SHOWN, "as_stored": assistant.AS_STORED}[key])
            elif isinstance(p, XlsWholeNumbers):
                run.decide(item_id, assistant.AS_STORED)
            elif isinstance(p, Damage):
                run.decide(item_id, assistant.TYPE, value=typed) if key == "type" else run.decide(item_id, assistant.LEAVE)
            elif isinstance(p, SimilarPair):
                if key.startswith("use:"):
                    run.decide(item_id, assistant.USE, value=(p.first, p.second)[int(key[4:])].value)
                else:
                    run.decide(item_id, assistant.NOT_SAME)
            else:
                raise FileRefused("This item cannot be decided here.")
        except (AssistantError, KeyError, IndexError) as error:
            raise FileRefused(str(error) if isinstance(error, AssistantError) else f"Unknown choice {key}.") from error
        self._written = None
        return "Decided."

    def press_bulk(self, kind: str, scope: str, use: bool) -> str:
        """"Apply to every item of this kind": one decision that names the items. The library may refuse (two items share a value): its words are raised."""
        run = self._need_run()
        try:
            entry = run.decide_kind(kind, scope, assistant.USE if use else assistant.KEEP)
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        self._written = None
        return f"Decided {len(entry.bulk)} items together."

    # ---- the decisions (the right panel) ---------------------------------------------------------------------------------------
    def decisions(self) -> tuple[DecisionView, ...]:
        """The decisions in force, each with its number (Undo takes the number)."""
        run = self._need_run()
        out = []
        for e in run.active_decisions():
            if e.action == "bulk":
                text = f"Every item of one kind ({len(e.bulk)}): " + ("use the first suggestion" if e.choice == assistant.USE else "keep separate")
            else:
                shown = ", ".join(f"`{s}`" for _v, s, _p in e.names[:4]) + (", ..." if len(e.names) > 4 else "")
                if e.choice == assistant.USE and e.value:
                    text = f"Use `{vv.spelled(e.value)}` for {shown}"
                elif e.choice == assistant.TYPE and e.typed:
                    text = "Typed value " + ", ".join(f"`{vv.spelled(t)}` for `{vv.spelled(m)}`" for m, t in e.typed[:3]) + (", ..." if len(e.typed) > 3 else "")
                elif e.choice == assistant.TYPE and e.value:
                    text = f"Typed value `{vv.spelled(e.value)}` for {shown}"
                else:
                    text = f"{_choice_words(e)} {shown}".strip()
            out.append(DecisionView(e.number, text))
        return tuple(out)

    def undo(self, number: int) -> str:
        """Undo a decision. A later decision that named values only this one made is undone with it, and the sentence says so (D-1180)."""
        run = self._need_run()
        try:
            entries = run.undo(number)
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        self._written = None
        self._current = ""
        return self._said_undone(entries[1:])

    @staticmethod
    def _said_undone(more: Sequence) -> str:
        if not more:
            return "Undone."
        return "Undone. Also undone, because it named values that are not there now: " + "; ".join(f"decision {e.undoes}" for e in more) + "."

    # ---- write (step 6) ---------------------------------------------------------------------------------------------------------
    def refusal(self) -> Optional[str]:
        """Why the copies cannot be written now, in the approved words (text 15); None when they can."""
        run = self._need_run()
        count = run.open_count()
        if count.total == 0:
            return None
        return words.refusal(self.open_numbers(), count.kinds_pending)

    def write_plan(self) -> str:
        run = self._need_run()
        if self.refusal():
            return words.write_line(len(run.sources), None, None)
        plan = self.scratch / "plan"
        if plan.exists():
            shutil.rmtree(plan)
        counted = run.write(plan)          # a trial pass into the model's own folder, to give the true counts before the user writes
        shutil.rmtree(plan, ignore_errors=True)
        return words.write_line(len(run.sources), counted.changes, counted.id_changes)

    def write(self) -> str:
        """Write the corrected copies, the two change tables, the report and the decision record into a new folder of the model, and keep the zip of them. Refused while anything is
        open (the library's `WriteRefused`, in the approved words). Returns text 18."""
        run = self._need_run()
        why = self.refusal()
        if why:
            raise FileRefused(why)
        out = self.scratch / f"out_{len(run.log)}"
        if out.exists():
            shutil.rmtree(out)
        try:
            result = run.write(out)
        except WriteRefused as error:
            raise FileRefused(str(error)) from error
        data = self._zip(out)
        names = [n for n in result.files if n.endswith(".tsv") and n not in ("changes.tsv", "id_changes.tsv")]
        text = words.written(sorted(names))
        self._written = (len(run.log), result, data, text)
        return text

    @staticmethod
    def _zip(folder: Path) -> bytes:
        buffer = io.BytesIO()
        with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as z:
            for path in sorted(p for p in folder.iterdir() if p.is_file()):
                info = zipfile.ZipInfo(path.name, _ZIP_TIME)
                info.compress_type = zipfile.ZIP_DEFLATED
                z.writestr(info, path.read_bytes())
        return buffer.getvalue()

    def written(self) -> Optional[tuple]:
        """(the words of text 18, the changes, the id changes, the files written with their lengths) when the copies were written and nothing was decided since; else None."""
        if self._run is None or self._written is None or self._written[0] != len(self._run.log):
            return None
        _n, result, _data, text = self._written
        files = tuple((name, path.stat().st_size) for name, path in sorted(result.files.items()))
        return text, result.changes, result.id_changes, files

    def zip_bytes(self) -> bytes:
        if self.written() is None:
            raise FileRefused("Nothing is written (or something was decided since). Write the copies first.")
        return self._written[2]

    def record_bytes(self) -> bytes:
        """"Save my choices so far": the decision record without the copies."""
        return self._need_run().record_text().encode("utf-8")


def _choice_words(e) -> str:
    return {assistant.USE: "Use", assistant.TYPE: "Typed value for", assistant.KEEP: "Keep separate:", assistant.LEAVE: "Leave as written:", assistant.CONVERT: "Convert",
            assistant.KEEP_LINE: f"Keep line {e.line} only for", assistant.KEEP_ALL: "Keep all rows of", assistant.CLEAN: "Clean the header", assistant.RENAME: "Rename the header",
            assistant.AS_SHOWN: "Keep as shown:", assistant.AS_STORED: "Keep as stored:", assistant.NOT_SAME: "Not the same:"}.get(e.choice, e.choice or "")


def run_header_name(run: Run, label: str, column: int) -> str:
    for s in run.sources:
        if s.table.label == label:
            heads = s.table.auto.read.headers
            return vv.spelled(heads[column]) if column < len(heads) else ""
    return ""
