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
# provides: class:PrepareModel, class:FileEntry, class:TableEntry, class:ItemView, class:Button, class:BulkView, class:AutoCount, class:InsideLine, class:FileRefused, class:StaleItem, class:NeedsConfirm, class:Question, class:ReadFailed, function:merge_check, function:merge_problem, constant:LIBRARY_REFUSALS, constant:NO_ID
# consumes: libs/test_lab/src/test_lab/reading.py, cleaning.py, assistant.py, libs/utils/src/utils/value_variants.py, libs/utils/src/utils/portable_names.py, app/testlab/words.py
# consumed_by: app/testlab/screen.py, app/tests/test_testlab_model.py, app/tests/test_testlab_fixes.py, app/tests/test_testlab_screen_browser.py
# doc: .claude/design/spaces/TEST_LAB.md (sections 4, 5, 6), D-1175, D-1179, D-1180, D-1181, D-1189, D-1192, D-1193
# @end_deps
"""
from __future__ import annotations

import errno
import io
import logging
import re
import shutil
import tempfile
import uuid
import zipfile
from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Optional, Sequence

from test_lab import affixes, assistant, cleaning, reading
from test_lab.assistant import RECORD_FILES, AssistantError, Run, Source, WriteRefused, Written
from test_lab.cleaning import CleaningInputError, ColumnItem, GroupItem, LostPartner, Repeat, SimilarPair, SingleItem, Table
from test_lab.reading import Damage, HeaderItem, ReadRefused, ShownStored, XlsWholeNumbers
from utils import path_length
from utils import portable_names as pn
from utils import value_variants as vv
from utils.error_notice import notice

from app.testlab import words

_log = logging.getLogger(__name__)

NO_ID = "\u0000no id column"          # the value of "this file has no id column" (a look-up table); never a header
TEXT_SUFFIXES = (".tsv", ".txt", ".csv")
EXCEL_SUFFIXES = reading.EXCEL_SUFFIXES + (reading.OLD_EXCEL_SUFFIX,)
ENCODINGS = tuple(words.ENCODING_NAMES)
SEPARATORS = tuple(reading.SEPARATORS)
ZIP_NAME = "testlab_copies.zip"
TOKEN_HEX = 12              # the random part of the folder's name (as HOME's intake folder: short on purpose, Windows paths are limited)
_ZIP_TIME = (2026, 1, 1, 0, 0, 0)         # a fixed time, so that the same copies give the same zip bytes


class FileRefused(ValueError):
    """A request the screen refuses, with a plain sentence (`str(error)`)."""


class StaleItem(FileRefused):
    """A press or an Undo that names something that is no longer there (an item already decided, gone or renumbered by an earlier decision, a decision already undone): a second click, or a
    page that was not yet redrawn. The screen ignores it quietly; nothing was changed."""


class NeedsConfirm(FileRefused):
    """The press is not made: it would join samples (its value is the id of another sample). The model holds a `Question` with its own two controls; pressing the same button again
    never confirms (PROVISIONAL, a question for Eve)."""


@dataclass(frozen=True)
class Question:
    """The open question of a press that would make samples ONE: its sentence (the id, the files, the samples), the labels of its two controls, and the item it belongs to."""
    text: str
    confirm_label: str
    back_label: str
    item_id: str
    details: tuple[str, ...] = ()      # per file: whether the rows of the two samples are identical or differ, and what happens to a repeated id there (item 341)


LIBRARY_REFUSALS = (AssistantError, CleaningInputError, ReadRefused)      # what the libraries raise for a request they refuse; the screen shows each as one plain line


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
    separator_why: str = ""
    warning: str = ""
    error: str = ""
    workbook: Optional[reading.Workbook] = None
    ticked: tuple[str, ...] = ()
    tables: list = field(default_factory=list)
    replaced_gone: Optional[tuple[str, ...]] = None      # None: not a file that replaced one of the same name; else the choices of the former file that are gone
    replaced_had_choices: bool = False                   # the file it replaced had at least one choice of the user
    mark: str = field(default_factory=lambda: uuid.uuid4().hex[:TOKEN_HEX])      # of THIS upload: the page's card carries it, so that a late click on a former card is not applied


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
    title: str = ""      # the kind of the items in the words of the item's own title, so that the screen can say which kind and how many share it (289.5)
    use_effect: str = ""      # what the button "use" would change (item 338)
    keep_effect: str = ""


@dataclass(frozen=True)
class ItemView:
    item_id: str
    number: int
    position: int            # the place of this item among the open items, from 1 (the only item number the user reads)
    open_total: int
    decisions: int
    title: str
    lines: tuple[str, ...]
    buttons: tuple[Button, ...]
    typed_label: str
    bulk: Optional[BulkView]
    note: str = ""
    typed_value: str = ""      # the text of the box when a question was closed with "Go back"
    scope: str = ""            # where a decision can change the files (item 338), said before it is taken
    effects: tuple[str, ...] = ()      # one sentence for each button, in their order: what it would change
    reason_label: str = ""             # the label of the box for an optional reason; "" when the item takes none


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
class Settled:
    """What one decision did to the OTHER items (the library re-checks the files after every decision): `gone` are (what the item asked, why it is settled), `new` are what appeared."""
    gone: tuple[tuple[str, str], ...] = ()
    new: tuple[str, ...] = ()


@dataclass(frozen=True)
class Counts:
    """The one source of the numbers on the screen: the top line, the item card and the right panel all read this."""
    open_items: int
    decisions: int


@dataclass(frozen=True)
class AffixView:
    """A proposal of `test_lab.affixes` and whether the user took it."""
    proposal: affixes.AffixProposal
    taken: bool


@dataclass(frozen=True)
class DecisionView:
    number: int                 # the log's number: what Undo takes
    text: str
    ordinal: int = 0            # 1, 2, 3 in the order the decisions in force were made: what the user reads
    settled: Optional[Settled] = None


def _quoted(text: str) -> str:
    return f"`{text}`"


def _where(places: Sequence[tuple]) -> str:
    by: dict = {}
    for table, line in places:
        by.setdefault(str(table), []).append(line)
    return "; ".join(f"{t} {'line' if len(ls) == 1 else 'lines'} {', '.join(str(n) for n in ls)}" for t, ls in by.items())


def separator_counts(path: Path, encoding: str) -> dict:
    """The number of each separator (tab, comma, semicolon) in the first non-empty line, outside quotes; all zero when there is no such line."""
    counts = {s: 0 for s in SEPARATORS}
    try:
        head = path.read_bytes()[:65536].decode(encoding, errors="replace")
    except (LookupError, OSError):
        return counts
    for raw in head.splitlines():
        if raw.strip():
            quoted = False
            for ch in raw:
                if ch == '"':
                    quoted = not quoted
                elif not quoted and ch in counts:
                    counts[ch] += 1
            break
    return counts


def proposed_separator(path: Path, encoding: str) -> str:
    """PROVISIONAL: the separator of the first non-empty line, outside quotes (the one used most: tab, comma or semicolon; a tab when none). Only a proposal."""
    counts = separator_counts(path, encoding)
    best = max(SEPARATORS, key=lambda s: (counts[s], s == "\t"))
    return best if counts[best] else "\t"


TOTAL_SIZE_WARNING = 200 * 1024 * 1024        # PROVISIONAL (bytes): above this total of the files added the screen warns that the check is slow and uses a lot of memory; nothing is refused


class PrepareModel:
    """The state of one run of "Prepare and check files" (see the module text). `scratch_parent`: where the model makes its own folder (None: the system's temporary folder)."""

    def __init__(self, scratch_parent: Optional[Path] = None, *, scratch_prefix: Optional[str] = None, name_budget: Optional[int] = None,
                 windows: Optional[bool] = None, clock: Optional[Callable[[], str]] = None, similar_cap: Optional[int] = None):
        self._scratch_parent = Path(scratch_parent) if scratch_parent is not None else None
        self._scratch_prefix = scratch_prefix
        self._scratch: Optional[Path] = None      # made at the first file (an unwritable folder must not stop the rest of the app at the start of a session)
        self._name_budget = name_budget
        self._windows = windows
        self._clock = clock
        self._similar_cap = similar_cap          # None: the library's cap (`SIMILAR_CAP`); a test gives a small one
        self._threshold = cleaning.SIMILAR_THRESHOLD      # how alike two spellings must be to be suggested; the user sets it, it stays when the files are changed
        self._numbers_check = True                        # suggest a likely typing error in the numbers of two ids; the user may turn it off, it stays too
        self._files: dict[str, FileEntry] = {}
        self._run: Optional[Run] = None
        self._written: Optional[tuple[int, Written, bytes, str]] = None      # (log length when written, what, zip bytes, the words)
        self._current: str = ""                                               # the item in hand
        self._closed = False
        self._metadata = ""
        self._remembered_ids: dict[str, str] = {}
        self._question: Optional[tuple[Question, tuple, list]] = None          # (the question shown, the press it holds, what it meets): decided only by `confirm_question`
        self._back: tuple[str, str] = ("", "")                                 # (item, typed text) of a question that was closed: the box is filled again
        self._merges: dict[int, tuple] = {}                                    # decision number -> ((value, the item's own ids), ...) the user confirmed would join samples
        self._ticks: Optional[tuple] = None                                    # the ticks of the characters she sent while a question about them was open
        self._affixes: list[tuple[str, str, str]] = []                          # the proposals of a shared ending or beginning the user took: (table, side, text), applied by `check`

    @property
    def scratch(self) -> Path:
        """The model's own working folder, made when it is first needed. Refused, in one plain sentence, when it cannot be made."""
        if self._scratch is None:
            try:
                if self._scratch_parent is not None:
                    self._scratch_parent.mkdir(parents=True, exist_ok=True)
                if self._scratch_parent is not None and self._scratch_prefix is not None:
                    while True:      # a folder of its own, named for the owner process and a random token (the way HOME names an intake folder); a taken name gets another token
                        folder = self._scratch_parent / (self._scratch_prefix + uuid.uuid4().hex[:TOKEN_HEX])
                        try:
                            folder.mkdir()
                            break
                        except FileExistsError:
                            continue
                else:
                    folder = Path(tempfile.mkdtemp(prefix="testlab_", dir=str(self._scratch_parent) if self._scratch_parent else None))
                (folder / "in").mkdir()
            except OSError as error:
                raise FileRefused(words.work_folder_refused(str(self._scratch_parent or tempfile.gettempdir()), error.strerror or type(error).__name__)) from error
            self._scratch = folder
        return self._scratch

    def close(self) -> None:
        """Remove the model's own folder (only that: the user's files were never here)."""
        if self._scratch is not None:
            shutil.rmtree(self._scratch, ignore_errors=True)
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
            raise FileRefused(words.FILES_LOCKED)

    def mark_of(self, label: str) -> str:
        """The mark of the file that holds the table `label` ("" when no file holds it now)."""
        return next((f.mark for f in self._files.values() if any(t.label == label for t in f.tables)), "")

    def still_shown(self, mark: str) -> None:
        """Refuse, quietly (`StaleItem`), what was pressed on a card whose file is no longer there: removed, or replaced by a new upload of the same name."""
        if not any(f.mark == mark for f in self._files.values()):
            raise StaleItem(words.STALE)

    def add_path(self, path) -> FileEntry:
        """Add a file the user has on disk (a test, or a command line): its bytes are copied; the file is never written."""
        path = Path(path)
        return self.add(path.name, path.read_bytes())

    def add(self, name: str, data: bytes) -> FileEntry:
        """Add a file the user gave (its name and its bytes). Refused, with the reason, when the format is not one TEST_LAB reads or a workbook cannot be opened.

        A name that is already there is REPLACED by the new file (the newest file given under a name is the one used). A new file that is refused changes nothing."""
        self._open()
        name = Path(name).name
        suffix = Path(name).suffix.lower()
        if not name or name.startswith("."):
            raise FileRefused(words.NO_USABLE_NAME)
        if suffix not in TEXT_SUFFIXES + EXCEL_SUFFIXES:
            raise FileRefused(words.not_a_format(name))
        former = self._files.get(name)
        if former is None:
            self._judge_name(name)
        path = self.scratch / "in" / name
        kept = former.path.read_bytes() if former is not None else None
        if kept == data:
            former.replaced_gone, former.replaced_had_choices = (), self._has_choices(former)
            return former
        path.write_bytes(data)
        try:
            entry = self._make_entry(name, path, suffix)
        except Exception:      # whatever refused it, the file that was there stays as it was
            if kept is None:
                path.unlink(missing_ok=True)
            else:
                path.write_bytes(kept)
            raise
        if former is None:
            self._files[name] = entry
        else:
            self._replace(former, entry)
        return entry

    def _make_entry(self, name: str, path: Path, suffix: str) -> FileEntry:
        entry = FileEntry(name=name, path=path, kind="text" if suffix in TEXT_SUFFIXES else "excel")
        if entry.kind == "text":
            self._propose(entry)
            return entry
        try:
            entry.workbook = reading.read_workbook(path)
        except ReadRefused as error:
            raise FileRefused(error.message) from error
        entry.ticked = tuple(t.sheet for t in entry.workbook.tables)
        if not entry.workbook.tables:
            raise FileRefused(words.no_sheet_with_cells(name))
        return entry

    def _has_choices(self, entry: FileEntry) -> bool:
        """Whether the user chose something that belongs to this file: how it is read, its tabs, an id column or a shared beginning or ending to remove."""
        ids = [t.label for t in self.tables() if t.id_choice] + list(self._remembered_ids)
        unticked = entry.kind == "excel" and entry.ticked != tuple(t.sheet for t in entry.workbook.tables)
        return bool(entry.encoding or entry.separator or unticked or self._affixes
                    or any(label == entry.name or label.startswith(entry.name + " (") for label in ids))

    def _replace(self, former: FileEntry, entry: FileEntry) -> None:
        """Put `entry` in the place of the file of the same name. A choice of the former file is kept only when it still fits the new one; the others are named in `entry.replaced_gone`.

        A named encoding or separator fits when the new file proposes it, or proposes the same as the former file did, and the new file reads with it: otherwise a choice made for other
        bytes would be applied to these without the user seeing it."""
        gone: list[str] = []
        headers: dict[str, list] = {}
        if entry.kind == "text" and (former.encoding or former.separator):
            encoding_fits = bool(former.encoding) and (former.encoding == entry.proposed_encoding or entry.proposed_encoding == former.proposed_encoding)
            separator_fits = bool(former.separator) and (former.separator == entry.proposed_separator or entry.proposed_separator == former.proposed_separator)
            encoding = former.encoding if encoding_fits else ""
            separator = former.separator if separator_fits else ""
            if encoding and separator:
                try:
                    reading.read_text(entry.path, encoding, separator)
                except ReadRefused:
                    encoding = separator = ""
            entry.encoding, entry.separator = encoding, separator
            if former.encoding and not encoding:
                gone.append(words.GONE_ENCODING)
            if former.separator and not separator:
                gone.append(words.GONE_SEPARATOR)
        if entry.kind == "excel":
            known = [t.sheet for t in entry.workbook.tables]
            former_known = [t.sheet for t in former.workbook.tables]
            if former.ticked != tuple(former_known):      # the user unticked a tab: the ticks that exist are kept, a tab that is new is ticked like any tab of a new file
                entry.ticked = tuple(s for s in known if s in former.ticked or s not in former_known)
                missing = [s for s in former.ticked if s not in known]
                if missing:
                    gone.append(words.gone_sheets(missing))
            for table in entry.workbook.tables:
                if table.sheet in entry.ticked:
                    headers[f"{entry.name} ({table.sheet})"] = list(table.headers)
        # the id columns: every table is read again (the read is all or nothing), so the choices of all files are remembered and put back at the next read
        remembered = dict(self._remembered_ids)
        remembered.update({t.label: t.id_choice for t in self.tables() if t.id_choice})
        mine = [label for label in remembered if label == former.name or label.startswith(former.name + " (")]
        if entry.kind == "text" and mine:
            # the headers of the new file, to judge the id column (read as named, or as proposed where a choice is gone; the proposal is applied to nothing)
            try:
                headers[entry.name] = list(reading.read_text(entry.path, entry.encoding or entry.proposed_encoding, entry.separator or entry.proposed_separator).headers)
            except ReadRefused:
                pass
        for label in mine:
            choice = remembered[label]
            if choice != NO_ID and choice not in headers.get(label, []):
                del remembered[label]
                gone.append(words.gone_id(label, choice))
                if self._metadata == label:
                    self._metadata = ""
                    gone.append(words.GONE_METADATA)
        if self._affixes:
            gone.append(words.GONE_AFFIXES)
        entry.replaced_gone, entry.replaced_had_choices = tuple(gone), self._has_choices(former)
        self._files[entry.name] = entry
        self._remembered_ids = remembered
        self._invalidate_read()

    def total_bytes(self) -> int:
        """The size of all files added, as they are on disk."""
        return sum(f.path.stat().st_size for f in self._files.values() if f.path.exists())

    def size_notes(self) -> tuple[str, ...]:
        """The total size of the files added (when there are files) and, above `TOTAL_SIZE_WARNING`, the warning. The limit is ONE constant and is not a refusal."""
        if not self._files:
            return ()
        total = self.total_bytes()
        return (words.total_size(total),) + ((words.size_warning(total, TOTAL_SIZE_WARNING),) if total > TOTAL_SIZE_WARNING else ())

    def _judge_name(self, name: str) -> None:
        """The name of a file is judged when it is added (step 1), by the rules that exist: `utils.portable_names` (a name no system can hold, one that is too long, a name Windows reserves,
        two names that are one under capitals or the Unicode form). The copy is written as `<name>.tsv`: it may not be a name of the record either."""
        stem = Path(name).stem
        problem = pn.id_problem(stem, kind="file name", free_text=True) or pn.name_length_problem(name)
        if problem:
            raise FileRefused(words.name_problem(name, problem))
        copy = stem + ".tsv"
        if self._name_budget is not None and path_length.on_windows(self._windows) and max(len(name), len(copy)) > self._name_budget:
            raise FileRefused(words.name_too_long_for_path(name, self._name_budget))
        if pn.fold_key(copy) in {pn.fold_key(r) for r in RECORD_FILES}:
            raise FileRefused(words.record_name(name, copy))
        for other in self._files:
            if pn.fold_key(Path(other).stem) == pn.fold_key(stem):
                raise FileRefused(words.one_name(name, other, copy))

    def _judge_copy(self, book: str, sheet: str, stem: str) -> None:
        """The copy made from a workbook and one of its tabs, `<book>_<tab>.tsv`, follows the rules of an uploaded name (`_judge_name`): no character a system
        cannot hold, not too long, not a name Windows reserves, not a name of the record."""
        copy = stem + ".tsv"
        problem = pn.id_problem(copy, kind="file name", free_text=True) or pn.name_length_problem(copy)
        if problem:
            raise FileRefused(words.tab_name_problem(book, sheet, copy, problem))
        if self._name_budget is not None and path_length.on_windows(self._windows) and len(copy) > self._name_budget:
            raise FileRefused(words.tab_name_too_long_for_path(book, sheet, copy, self._name_budget))
        if pn.fold_key(copy) in {pn.fold_key(r) for r in RECORD_FILES}:
            raise FileRefused(words.tab_name_problem(book, sheet, copy, words.TAB_NAME_OF_A_RECORD))

    def _propose(self, entry: FileEntry) -> None:
        """The encoding proposal of a text file (text 1) and the separator proposal; nothing is applied (D-1164)."""
        proposal = reading.proposal(entry.path)
        # the screen offers ONE "UTF-16": the byte order of a file without a mark is read from the file (`reading.read_text`), so it is not a choice of the person
        encoding = "utf-16" if proposal.encoding.startswith("utf-16-") else proposal.encoding
        entry.proposed_encoding = encoding
        entry.proposed_separator = proposed_separator(entry.path, proposal.encoding)
        entry.separator_why = words.separator_why(separator_counts(entry.path, proposal.encoding), entry.proposed_separator)
        line = proposal.finding.bad_byte.line if proposal.finding.bad_byte else None
        if proposal.finding.family == "UTF-8" or proposal.finding.bad_byte is None:
            entry.proposal_text = words.encoding_proposal_named(entry.name, encoding)
        else:
            text = proposal.finding.line_reading or ""
            entry.proposal_text = words.encoding_proposal(entry.name, encoding, line if line is not None else 0, text) if line is not None else \
                words.encoding_proposal_named(entry.name, encoding)

    def remove(self, name: str) -> None:
        self._open()
        entry = self._files.pop(name, None)
        if entry is not None:
            entry.path.unlink(missing_ok=True)
            self._remembered_ids = {label: c for label, c in self._remembered_ids.items() if label != name and not label.startswith(name + " (")}
            self._invalidate_read()

    def set_format(self, name: str, encoding: str, separator: str) -> None:
        """Name the encoding and the separator of a text file. Naming again after the files were read drops the read (the user chose again)."""
        self._open()
        entry = self._entry(name, "text")
        if encoding not in ("",) + ENCODINGS:
            raise FileRefused(words.bad_encoding(name, [words.encoding_label(e) for e in ENCODINGS]))
        if separator not in ("",) + SEPARATORS:
            raise FileRefused(words.bad_separator(name))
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
            raise FileRefused(words.no_such_sheet(name, wrong[0]))
        entry.ticked = tuple(s for s in known if s in sheets)
        self._invalidate_read()

    def sheet_summary(self, name: str) -> str:
        """The tabs of a workbook that are taken and those that are left out, in one sentence (item 347)."""
        entry = self._entry(name, "excel")
        known = [t.sheet for t in entry.workbook.tables]
        return words.tabs_taken(name, [s for s in known if s in entry.ticked], [s for s in known if s not in entry.ticked])

    def _entry(self, name: str, kind: Optional[str] = None) -> FileEntry:
        entry = self._files.get(name)
        if entry is None:
            raise FileRefused(words.no_such_file(name))
        if kind and entry.kind != kind:
            raise FileRefused(words.not_a_kind(name, kind))
        return entry

    def _invalidate_read(self) -> None:
        self._affixes = []
        for entry in self._files.values():
            entry.tables = []

    def ready_to_read(self) -> Optional[str]:
        """None when every file has what it needs to be read in full, else the sentence that says what is missing (design 4.2: nothing is read before that)."""
        if not self._files:
            return words.NO_FILES
        for entry in self._files.values():
            if entry.kind == "text" and not (entry.encoding and entry.separator):
                return words.name_format_first(entry.name)
            if entry.kind == "excel" and not entry.ticked:
                return words.tick_a_sheet(entry.name)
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
                        raise ReadRefused(words.no_ticked_sheet_cells(entry.name))
            except ReadRefused as error:
                entry.error = words.encoding_fails(entry.name, entry.encoding, error.line) if (entry.kind == "text" and error.value is not None) else error.message
                errors[entry.name] = entry.error
        if errors:
            raise ReadFailed(errors)
        names: dict = {}      # `fold_key` of each copy -> the table: capitals or the Unicode form do not make two names (D-1286)
        for name, tables in made.items():
            for t in tables:
                copy = t.read.name + ".tsv"
                if t.sheet is not None:
                    self._judge_copy(name, t.sheet, t.read.name)
                if pn.fold_key(copy) in names:
                    raise FileRefused(words.would_both(names[pn.fold_key(copy)], t.label, copy))
                names[pn.fold_key(copy)] = t.label
        for name, tables in made.items():
            self._files[name].tables = tables
        for t in self.tables():
            choice = self._remembered_ids.get(t.label, "")
            if choice and (choice == NO_ID or choice in t.read.headers):
                t.id_choice = choice
        self._remembered_ids = {}      # used once: a choice made by hand after this read is never overwritten by one of a former file

    def _table(self, label: str) -> TableEntry:
        for t in self.tables():
            if t.label == label:
                return t
        raise FileRefused(words.no_table(label))

    def set_id(self, label: str, choice: str) -> None:
        """Name the id column of a table (a header of it) or `NO_ID` (a look-up table, D-1181: nothing is assumed)."""
        self._open()
        t = self._table(label)
        if choice != NO_ID and choice not in t.read.headers:
            raise FileRefused(words.no_column(label, vv.spelled(choice)))
        t.id_choice = choice
        self._affixes = []

    # ---- a shared ending or beginning of the ids (item 340): proposed before the check, never applied without the click ------------
    def affix_proposals(self) -> tuple[AffixView, ...]:
        """What `test_lab.affixes.find` proposes for the tables read and named (the id column of each), each marked taken or not. Empty before the files are read."""
        if not self.is_read or self._run is not None:
            return ()
        ids: dict[str, list] = {}
        for t in self.tables():
            if t.id_choice in ("", NO_ID):
                continue
            auto = reading.automatic(t.read)
            c = list(t.read.headers).index(t.id_choice)
            ids[t.label] = [row[c] for row in auto.rows if c < len(row)]
        return tuple(AffixView(p, (p.table, p.side, p.text) in self._affixes) for p in affixes.find(ids))

    def take_affix(self, table: str, side: str, text: str, taken: bool = True) -> str:
        """Take a proposal (it is applied as the first decision when the files are checked) or drop it. A proposal that is not there any more is refused in one line."""
        self._open()
        found = [v for v in self.affix_proposals() if not v.proposal.blocked and (v.proposal.table, v.proposal.side, v.proposal.text) == (table, side, text)]
        if not found:
            raise FileRefused(words.STALE)
        key = (table, side, text)
        if taken and key not in self._affixes:
            self._affixes.append(key)
        if not taken and key in self._affixes:
            self._affixes.remove(key)
        p = found[0].proposal
        return words.affix_taken(p.table, p.side, p.text, p.count) if taken else ""

    def metadata_label(self) -> str:
        return self._metadata

    def set_metadata(self, label: str) -> None:
        """Which table is the metadata ("" for none). At most one; it must have an id column named."""
        self._open()
        if label:
            t = self._table(label)
            if t.id_choice in ("", NO_ID):
                raise FileRefused(words.name_id_first(label))
        self._metadata = label

    def ready_to_check(self) -> Optional[str]:
        if not self.is_read:
            return words.READ_FIRST
        for t in self.tables():
            if not t.id_choice:
                return words.name_id_column(t.label)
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
            self._run = Run(sources, clock=self._clock, what=what, similar_cap=self._similar_cap, similar_threshold=self._threshold,
                            numbers_check=self._numbers_check)
            for table, side, text in self._affixes:
                self._run.remove_affix(table, side, text)         # the user's own first decisions: before the findings, so the check and the cap see the ids as they will be
            self._run.items                                  # the findings are made here, so that a refusal comes now
        except (CleaningInputError, AssistantError) as error:
            self._run = None
            raise FileRefused(str(error)) from error
        self._written = None
        self._current = ""
        self._drop_question()
        self._merges = {}
        self._affixes = []
        self._ticks = None
        return self._run

    def missing_ids(self) -> tuple[tuple[str, tuple[tuple[str, tuple[str, ...]], ...]], ...]:
        """For each table with an id column, the ids of the other tables it lacks, written out: ((table, ((id, tables that have it), ...)), ...). Empty before the check
        and with one table. Information only: nothing is decided from it."""
        if self._run is None:
            return ()
        missing = self._run.set_check().missing
        if len(missing) < 2:
            return ()
        return tuple((m.table, tuple((vv.spelled(value), holders) for value, holders in m.ids)) for m in missing)

    def id_shares(self) -> tuple[str, ...]:
        """One line for each file and each other one: how many of its ids the other has. Empty before the check and with one table."""
        if self._run is None:
            return ()
        return tuple(words.id_share(*share) for share in self._run.set_check().shares())

    # ---- how alike two spellings must be (items 413, 414) --------------------------------------------------------------------
    @property
    def similar_threshold(self) -> float:
        return self._threshold

    def set_similar_threshold(self, value) -> str:
        """Suggest similar spellings from `value` (0 to 1). Before the check it is only kept; after it the set is checked again. Returns the result line ("" before the check). No decision is
        dropped by it."""
        try:
            value = round(float(value), 2)
        except (TypeError, ValueError):
            raise FileRefused(words.STALE) from None
        run = self._run
        if run is None:
            self._threshold = value
            return ""
        if value == run.similar_threshold:
            return ""
        before = {i.id for i in run.open_items() if i.category == "similar"}
        try:
            run.set_similar_threshold(value)
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        self._threshold = value
        self._written = None
        self._current = ""
        self._drop_question()
        now = {i.id for i in run.open_items() if i.category == "similar"}
        return words.similar_set(value, len(now), len(now - before), len(before - now), len(run.not_suggested() - run.not_suggested_by_check()))

    @property
    def numbers_check(self) -> bool:
        return self._numbers_check

    def set_numbers_check(self, on) -> str:
        """Suggest, or not, a likely typing error in the numbers of two ids. Like the value of the similar spellings: before the check it is only kept; after it the set is
        checked again, no decision is dropped. Returns the result line ("" before the check or when nothing changes)."""
        on = bool(on)
        run = self._run
        if run is None:
            self._numbers_check = on
            return ""
        if on == run.numbers_check:
            return ""
        before = {i.id for i in run.open_items() if i.category == "similar"}
        try:
            run.set_numbers_check(on)
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        self._numbers_check = on
        self._written = None
        self._current = ""
        self._drop_question()
        now = {i.id for i in run.open_items() if i.category == "similar"}
        return words.numbers_check_set(on, len(now - before), len(before - now), len(run.not_suggested()))

    def unlock(self) -> None:
        """"Change the files": the decisions are dropped, the choices of the files (encoding, separator, id column) stay."""
        self._run = None
        self._written = None
        self._current = ""
        self._drop_question()
        self._merges = {}
        self._affixes = []
        self._ticks = None

    # ---- what the screen shows after the check -------------------------------------------------------------------------------
    def _need_run(self) -> Run:
        if self._run is None:
            raise FileRefused(words.CHECK_FIRST)
        return self._run

    def automatic(self) -> tuple[AutoCount, ...]:
        """The automatic counts (text 4), each with its list (design 4.2, step 2). The Windows line ends are counted by the library and not listed for the user (text 4)."""
        run = self._need_run()
        trim, empty, bom, excel = [], [], [], []
        for s in run.sources:
            auto = s.table.auto
            label = s.table.label
            if auto.counts.bom:
                bom.append((label, 1, "", "", words.BOM_ROW))
            for c in auto.changes:
                row = (label, c.line, c.column or "", vv.spelled(c.before), vv.spelled(c.after))
                if c.rule == reading.RULE_TRIM:
                    trim.append(row)
                elif c.rule == reading.RULE_EMPTY_ROW:
                    empty.append((label, c.line, "", vv.spelled(c.before), ""))
                else:
                    excel.append(row + (c.rule,))
        text = words.automatic_line(len(trim), len(bom), len(empty), len(excel))
        out = [AutoCount("end_spaces", words.trim_label(len(trim)), len(trim), tuple(trim)),
               AutoCount("bom", words.bom_label(len(bom)), len(bom), tuple(bom)),
               AutoCount("empty", words.empty_label(len(empty)), len(empty), tuple(empty))]
        if excel:
            out.append(AutoCount("excel", words.excel_label(len(excel)), len(excel), tuple(excel)))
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
            ticked = iv.ticked if self._ticks is None else iv.key in self._ticks          # what she unticked stays unticked while a question about it is open or after "Go back"
            out.append(InsideLine(iv.key, words.inside_line(iv.character_count, iv.name, iv.cell_count, iv.fix), ticked, states[iv.key], iv.note, cells))
        return tuple(out)

    def accept_fixes(self, ticked: Sequence[str]) -> None:
        run = self._need_run()
        self._not_stopped()
        ticks = tuple(sorted(set(ticked)))
        lines = self._fix_lines(run, ticked=ticks)
        if lines:
            self._ticks = ticks
            self._question = (Question(words.FIX_ASK, words.FIX_GO_ON, words.QUESTION_GO_BACK, "", tuple(lines)), ("fixes", ticks), [])
            raise NeedsConfirm(words.FIX_ASK)
        self._apply_fixes(run, ticks)

    def _apply_fixes(self, run: Run, ticks: tuple) -> None:
        try:
            run.accept_fixes(set(ticks))
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        self._ticks = None
        self._written = None

    def undo_fix(self, key: str) -> str:
        run = self._need_run()
        lines = self._fix_lines(run, undo=key)
        if lines:
            self._question = (Question(words.FIX_ASK, words.FIX_GO_ON, words.QUESTION_GO_BACK, "", tuple(lines)), ("undo_fix", key), [])
            raise NeedsConfirm(words.FIX_ASK)
        return self._apply_undo_fix(run, key)

    def _apply_undo_fix(self, run: Run, key: str) -> str:
        ordinals = self._ordinals(run)
        try:
            entries = run.undo_fix(key)
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        self._written = None
        return self._said_undone([ordinals.get(e.undoes, e.undoes) for e in entries[1:]])

    def _fix_lines(self, run: Run, **choice) -> list:
        """The sentences of what a choice about the characters would do to the decisions already taken; [] when nothing."""
        try:
            touched = run.fix_consequences(**choice)
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        if not touched:
            return []
        shown = {d.number: d for d in self.decisions()}
        out = []
        for number, what, rows in touched:
            d = shown[number]
            if what == "undone":
                out.append(words.fix_undoes(d.ordinal, d.text))
            elif what == "less":
                out.append(words.fix_reaches_less(d.ordinal, d.text, [(t, line, vv.spelled(v)) for t, line, v in rows]))
            else:
                out.append(words.fix_asks_again(d.ordinal, d.text))
        return out

    def similar_stop(self) -> str:
        """"" when the similar spellings were looked for; else the one plain message that the tool has STOPPED (too many ids that do not match to compare). The check is never skipped:
        while this is not empty nothing is decided and nothing is written; the user adds other files (item 339)."""
        if self._run is None:
            return ""
        stop = self._run.similar_stop()
        return words.similar_stop(stop.unmatched, stop.ids, stop.candidates, stop.cap) if stop else ""

    def _not_stopped(self) -> None:
        why = self.similar_stop()
        if why:
            raise FileRefused(why)

    def counts(self) -> Counts:
        """The items still to decide and the decisions in force, counted once: the top line, the item card and the right panel read this and nothing else."""
        run = self._need_run()
        return Counts(len(run.open_items()), len(run.active_decisions()))

    def summary(self) -> str:
        """The second line of the top bar (design 4.1)."""
        if self._run is None:
            return ""      # the explanation of what the tool does is at the top of the central panel (words.TOOL_*, item 333)
        run = self._run
        counts = self.counts()
        stop = self.similar_stop()
        if stop:
            return stop
        left_out = run.numbers_only()
        return words.read_summary(len(run.sources), self.automatic_text(), len(run.panel), counts.open_items, counts.decisions,
                                  assistant.numbers_only_line(left_out, run.numbers_check) if left_out else "")

    # ---- the items (step 4) ---------------------------------------------------------------------------------------------------
    def open_numbers(self) -> list[int]:
        run = self._need_run()
        return list(range(1, len(run.open_items()) + 1))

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
        self._drop_question()

    def item_view(self, item_id: Optional[str] = None) -> Optional[ItemView]:
        run = self._need_run()
        item_id = item_id or self.current_item()
        if not item_id:
            return None
        try:
            item = run.item(item_id)
        except AssistantError:
            return None                                       # gone or renumbered by an earlier decision: nothing to show
        open_ids = [i.id for i in run.open_items()]
        payload = item.payload
        title, lines, buttons, typed_label, note = self._describe(run, item)
        bulk = self._bulk(run, payload)
        return ItemView(item_id, run.item_number(item_id), open_ids.index(item_id) + 1 if item_id in open_ids else 0, len(open_ids), len(run.active_decisions()), title, tuple(lines), tuple(buttons), typed_label, bulk, note,
                        self._back[1] if self._back[0] == item_id else "", self._scope_line(run, item), self._effects(run, item, buttons),
                        words.REASON_LABEL if isinstance(payload, Repeat) else "")

    @staticmethod
    def _scope_line(run: Run, item) -> str:
        """Where a decision on this item can change the files (item 338)."""
        p = item.payload
        if isinstance(p, GroupItem):
            return words.scope_column(p.column or "", p.table or "") if p.scope == "field" else words.SCOPE_IDS
        if isinstance(p, SimilarPair) or (isinstance(p, SingleItem) and p.scope == "ids"):
            return words.SCOPE_IDS
        if isinstance(p, SingleItem):
            return words.scope_column(p.column or "", p.table or "")
        if isinstance(p, LostPartner):
            return words.SCOPE_NOTHING
        return words.scope_table(item.table or "")

    def _effects(self, run: Run, item, buttons) -> tuple:
        """For each button of the item, in their order, the sentence of what pressing it would change (computed by the run, from the change that would be made)."""
        return tuple(self._effect_of(run, item, b) for b in buttons)

    @staticmethod
    def _effect_of(run: Run, item, button: Button) -> str:
        p = item.payload
        typed = "\u00abtyped\u00bb"          # stands for the value not typed yet: the count is then the most the button can change
        try:
            if isinstance(p, GroupItem):
                if button.key.startswith("use:"):
                    made = run.preview(item.id, assistant.USE, value=p.suggestions[int(button.key[4:])].value)
                elif button.key == "keep":
                    made = run.preview(item.id, assistant.KEEP)
                else:
                    made = run.preview(item.id, assistant.TYPE, values={m.value: typed for m in p.group.members})
            elif isinstance(p, SimilarPair):
                made = run.preview(item.id, assistant.USE, value=(p.first, p.second)[int(button.key[4:])].value) if button.key.startswith("use:") else run.preview(item.id, assistant.NOT_SAME)
            elif isinstance(p, Repeat):
                made = run.preview(item.id, assistant.KEEP_LINE, line=int(button.key[5:])) if button.key.startswith("line:") else run.preview(item.id, assistant.KEEP_ALL)
            else:
                choice = {"use": assistant.USE, "leave": assistant.LEAVE, "type": assistant.TYPE, "convert": assistant.CONVERT, "clean": assistant.CLEAN, "keep": assistant.KEEP,
                          "rename": assistant.RENAME, "as_shown": assistant.AS_SHOWN, "as_stored": assistant.AS_STORED}[button.key]
                made = run.preview(item.id, choice, value=typed if button.kind == "typed" else None)
        except AssistantError as error:
            return f"{button.label}: {error}"
        return words.change_line(button.label, dict(made), removes=button.kind == "line", up_to=button.kind == "typed")

    def _describe(self, run: Run, item) -> tuple:
        p = item.payload
        table = item.table or ""
        if isinstance(p, GroupItem):
            title = p.sentence.split(":")[0]
            buttons = [Button(f"use:{i}", words.use_for_all(vv.spelled(s.value))) for i, s in enumerate(p.suggestions)]
            buttons += [Button("keep", words.BTN_KEEP), Button("type", words.BTN_TYPED_ALL, "typed")]
            return title, [p.sentence], buttons, words.TYPE_A_VALUE, ""
        if isinstance(p, SingleItem):
            where = _where(p.places)
            if p.kind == "unicode_form":
                text = words.single_unicode_form(p.spelled, where, p.suggestion)
                label = words.BTN_ONE_LETTER
            else:
                text = words.single_line_break(p.spelled, where)
                label = words.BTN_SPACE
            return words.TITLE_SINGLE, [text], [Button("use", label), Button("type", words.BTN_TYPED, "typed"), Button("leave", words.BTN_LEAVE)], words.TYPE_A_VALUE, ""
        if isinstance(p, ColumnItem):
            n = p.cell_count
            ex = p.values[0].value if p.values else ""
            if p.kind == "decimal_comma":
                text = words.column_decimal_comma(p.column, p.table, n, ex) if p.convertible else words.column_decimal_comma_mixed(p.column, p.table, n, ex, p.others)
                label = words.change_to(p.values[0].suggestion) if p.values else words.BTN_CHANGE_DOT
            else:
                text = words.column_decoded_twice(p.column, p.table, n, ex, p.values[0].suggestion if p.values else "")
                label = words.BTN_CORRECT
            buttons = ([Button("convert", label)] if p.convertible else []) + [Button("leave", words.BTN_LEAVE)]
            return words.TITLE_COLUMN, [text], buttons, "", ""
        if isinstance(p, Repeat):
            if not p.created_by:
                text = words.repeat_in_file(p.value, p.table, p.lines, p.identical)
            elif p.created_by == ("trim",):
                text = words.repeat_after_trim(p.value, p.table, p.lines, p.identical)
            else:
                ordinals = self._ordinals(run)
                text = words.repeat_after(p.value, p.table, p.lines, p.identical, trimmed="trim" in p.created_by, fixed="fix" in p.created_by,
                                          decisions=[ordinals[n] for n in p.decisions])
            buttons = [Button(f"line:{ln}", words.keep_line(ln), "line") for ln in p.lines] + [Button("keep_all", words.BTN_KEEP_ALL_TWO if len(p.lines) == 2 else words.BTN_KEEP_ALL)]
            diff = words.rows_differ(p.differing_columns) if p.differing_columns else ""
            return words.TITLE_REPEAT, [text + diff], buttons, "", ""
        if isinstance(p, HeaderItem):
            text = words.header_item(p.spelled, table, p.line, p.trimmed, [run_header_name(run, table, c) for c in p.same_as], p.unusual)
            if "same_after_trim" in p.kinds:
                return words.TITLE_HEADER, [text], [Button("rename", words.BTN_TYPED_NAME, "typed")], words.TYPE_A_NAME, ""
            return words.TITLE_HEADER, [text], [Button("clean", words.BTN_CLEAN_HEADER), Button("keep", words.BTN_KEEP_HEADER), Button("rename", words.BTN_TYPED_NAME, "typed")], words.TYPE_A_NAME, ""
        if isinstance(p, ShownStored):
            cells = p.cells
            shown, stored = (cells[0][1], cells[0][2]) if cells else ("", "")
            text = words.shown_stored(p.header, table, len(cells), shown, stored)
            return words.TITLE_SHOWN_STORED, [text], [Button("as_shown", words.keep_shown(shown)), Button("as_stored", words.keep_stored(stored))], "", ""
        if isinstance(p, XlsWholeNumbers):
            return words.TITLE_XLS, [words.xls_whole(p.header, table)], [Button("as_stored", words.BTN_AS_STORED)], "", words.XLS_NOTE
        if isinstance(p, Damage):
            return words.TITLE_DAMAGE, [words.damage(p.cell, table, p.line, p.kind)], [Button("type", words.BTN_TYPED, "typed"), Button("leave", words.BTN_LEAVE)], words.TYPE_THE_RIGHT, ""
        if isinstance(p, LostPartner):
            ordinals = self._ordinals(run)
            linked = [(x.table, vv.spelled(x.was), vv.spelled(x.now), x.same) for x in p.linked]
            text = words.lost_partner(vv.spelled(p.value), p.table, p.lines, [vv.spelled(x) for x in p.was], linked, [ordinals[n] for n in p.decisions if n in ordinals])
            return words.TITLE_LOST, [text], [Button("leave", words.BTN_LEAVE_LOST)], "", ""
        if isinstance(p, SimilarPair):
            a, b = p.first, p.second
            buttons = [Button("use:0", words.use_a_for_b(vv.spelled(a.value), vv.spelled(b.value))), Button("use:1", words.use_a_for_b(vv.spelled(b.value), vv.spelled(a.value))),
                       Button("not_same", words.BTN_NOT_SAME)]
            return words.TITLE_MISMATCH if p.why else words.TITLE_SIMILAR, [cleaning.similar_sentence(p)], buttons, "", ""
        return words.TITLE_ITEM, [str(p)], [], "", ""

    def _bulk(self, run: Run, payload) -> Optional[BulkView]:
        if not isinstance(payload, GroupItem):
            return None
        same = [i for i in run.open_items() if isinstance(i.payload, GroupItem) and i.payload.group.kind == payload.group.kind and i.payload.scope == payload.scope]
        if len(same) < 2:
            return None
        lines = []
        open_ids = [o.id for o in run.open_items()]
        for i in same:
            g = i.payload
            first = vv.spelled(g.suggestions[0].value) if g.suggestions else None
            lines.append(words.bulk_line(open_ids.index(i.id) + 1, g.sentence, words.would_use(first) if first else words.NO_SUGGESTION))
        effects = []
        for label, choice in ((words.BULK_USE, assistant.USE), (words.BULK_KEEP, assistant.KEEP)):
            try:
                effects.append(words.change_line(label, dict(run.preview_kind(payload.group.kind, payload.scope, choice))))
            except AssistantError as error:
                effects.append(f"{label}: {error}")
        return BulkView(payload.group.kind, payload.scope, len(same), tuple(lines), words.BULK_USE, words.BULK_KEEP, payload.sentence.split(":")[0], *effects)

    # ---- an id that already exists (the review of the first screen) -----------------------------------------------------------------
    @staticmethod
    def _ids_now(run: Run) -> dict:
        """The ids of every table as the copies would hold them now (earlier decisions applied): {label: set of ids}. Nothing is changed."""
        out = {}
        for tab in run.tables_now():
            if tab.id_column >= 0:
                out[tab.label] = {row[tab.id_column] for row in tab.rows if tab.id_column < len(row)}
        return out

    def _meets_ids(self, run: Run, payload, key: str, typed: str) -> list:
        """The values this press would write as an id that is already the id of another sample: [(value, files), ...]; [] when none."""
        if isinstance(payload, GroupItem) and payload.scope == "ids":
            own = {m.value for m in payload.group.members}
            if key.startswith("use:"):
                new = [payload.suggestions[int(key[4:])].value]
            elif key == "type":
                new = [typed]
            else:
                return []
        elif isinstance(payload, SingleItem) and payload.scope == "ids":
            own = {payload.value}
            new = [payload.suggestion] if key == "use" else ([typed] if key == "type" else [])
        else:
            return []
        return [(v, f, frozenset(own)) for v, f in merge_check(self._ids_now(run), own, new)]

    @staticmethod
    def _merge_rows(run: Run, own, value: str) -> tuple:
        """What the user must know before she makes samples ONE (item 341): for each table, are the rows of the samples she is changing (`own`) and the rows of the sample that already has
        `value` identical, or do they differ (in which columns when each sample has one row, else how many rows are not in all of them); and what a repeated id means in that kind of table.
        The rows are compared as rows, whatever their order, a row held twice counting twice. Read from the cells as the copies would hold them now; nothing is changed."""
        lines, kinds = [], set()
        samples = [value] + sorted(set(own) - {value})
        for tab in run.tables_now():
            if tab.id_column < 0:
                kinds.add("lookup")
                continue
            held = {s: [] for s in samples}
            for row in tab.rows:
                if tab.id_column < len(row) and row[tab.id_column] in held:
                    held[row[tab.id_column]].append(row)
            present = [rows for rows in held.values() if rows]
            if len(present) < 2:
                if present:
                    lines.append(words.merge_rows_one_side(tab.label))
                continue
            width = max(len(r) for rows in present for r in rows)
            cells = [[tuple(r[c] if c < len(r) else "" for c in range(width) if c != tab.id_column) for r in rows] for rows in present]
            bags = [Counter(rows) for rows in cells]
            if all(bag == bags[0] for bag in bags):
                lines.append(words.merge_rows_same(tab.label, len(present)))
            elif all(len(rows) == 1 for rows in cells):
                names = [tab.headers[c] if c < len(tab.headers) else f"column {c + 1}" for c in range(width) if c != tab.id_column]
                differing = [vv.spelled(name) for k, name in enumerate(names) if len({rows[0][k] for rows in cells}) > 1]
                lines.append(words.merge_rows_differ(tab.label, differing, len(present)))
            else:
                shared = bags[0]
                for bag in bags[1:]:
                    shared = shared & bag
                lines.append(words.merge_rows_apart(tab.label, sum(sum((bag - shared).values()) for bag in bags), len(present)))
            kinds.add("metadata" if tab.is_metadata else "data")
        notes = [words.MERGE_WARNING]
        if "metadata" in kinds:
            notes.append(words.MERGE_METADATA)
        if "data" in kinds:
            notes.append(words.MERGE_DATA)
        return tuple(lines + notes)

    def _drop_question(self) -> None:
        self._question = None
        self._back = ("", "")

    def question(self) -> Optional[Question]:
        """The open question (a press that would make samples ONE), or None. It has two controls of its own; the buttons of the item only close it."""
        return self._question[0] if self._question else None

    def _ask(self, item_id: str, hold: tuple, meets: list, typed: str = "") -> None:
        run = self._need_run()
        text = " ".join(words.merge_problem(v, f) for v, f, _own in meets)
        details = []
        for v, f, own in meets:
            for line in self._merge_rows(run, own, v):
                if line not in details:
                    details.append(line)
        asked = [(v, own) for v, _f, own in meets]
        self._question = (Question(text, words.QUESTION_MAKE_ONE, words.QUESTION_GO_BACK, item_id, tuple(details)), hold, asked)
        self._back = (item_id, typed)
        raise NeedsConfirm(text)

    def cancel_question(self) -> str:
        """"Go back": the question is closed, nothing was decided, the item is as it was (its typed text is back in the box)."""
        had = self._question is not None
        self._question = None
        return words.QUESTION_CLOSED if had else ""

    def confirm_question(self) -> str:
        """"Make them one sample": the press the question holds is made now, once. Nothing open (a second click) raises `StaleItem`."""
        held = self._question
        if held is None:
            raise StaleItem(words.STALE)
        question, hold, meets = held
        self._drop_question()
        run = self._need_run()
        if hold[0] == "item":
            _kind, item_id, key, typed = hold
            if item_id not in {i.id for i in run.open_items()}:
                raise StaleItem(words.STALE)
            return self._decide_item(run, item_id, key, typed, meets)
        if hold[0] in ("fixes", "undo_fix"):
            gone = {e.number for e in run.active_decisions()}
            self._apply_fixes(run, hold[1]) if hold[0] == "fixes" else self._apply_undo_fix(run, hold[1])
            for number in gone - {e.number for e in run.active_decisions()}:
                self._merges.pop(number, None)
            return words.fixes_done(question.details)
        _kind, kind, scope, use = hold
        return self._decide_bulk(run, kind, scope, use, meets)

    def press(self, item_id: str, key: str, typed: str = "", reason: str = "") -> str:
        """Decide an item with one of its buttons (`ItemView.buttons`); returns a plain sentence of what was decided. A refusal of the library is raised as `FileRefused` with its words.
        An item that is not open (decided already, gone, renumbered: a second click) raises `StaleItem` and changes nothing."""
        run = self._need_run()
        self._not_stopped()
        if item_id not in {i.id for i in run.open_items()}:
            self._drop_question()
            raise StaleItem(words.STALE)
        if self._question is not None:
            self._question = None                      # while a question is open the buttons of the item only close it, whichever is pressed and however often
            return words.QUESTION_CLOSED
        self._back = ("", "")
        p = run.item(item_id).payload
        try:
            meets = self._meets_ids(run, p, key, typed)
        except (KeyError, IndexError, ValueError) as error:
            raise FileRefused(words.unknown_choice(key)) from error
        if meets:
            self._ask(item_id, ("item", item_id, key, typed), meets, typed)
        return self._decide_item(run, item_id, key, typed, meets, reason)

    # ---- what a decision settles besides its own items --------------------------------------------------------------------------
    def _label(self, run: Run, item) -> str:
        p = item.payload
        title = self._describe(run, item)[0]
        if isinstance(p, GroupItem):
            names = ", ".join(_quoted(vv.spelled(m.value)) for m in p.group.members)
            if p.scope == "field":                               # two tables may ask the same of a column: the label says which
                names += f" in column {_quoted(p.column)} of {p.table}"
        elif isinstance(p, SimilarPair):
            names = f"{_quoted(p.first.spelled)} and {_quoted(p.second.spelled)}"
        elif isinstance(p, SingleItem):
            names = _quoted(p.spelled)
        elif isinstance(p, Repeat):
            names = f"{_quoted(vv.spelled(p.value))} in {p.table}"
        elif isinstance(p, ColumnItem):
            names = f"column {_quoted(p.column)} in {p.table}"
        elif isinstance(p, LostPartner):
            names = f"{_quoted(vv.spelled(p.value))} in {p.table}"
        else:
            names = ""
        return f"{title}: {names}" if names else title

    def _why_gone(self, run: Run, payload, ids_now: dict) -> str:
        """Why an item that nobody decided is settled now, from the files as the copies would hold them (earlier decisions applied)."""
        if isinstance(payload, SimilarPair):
            for member in (payload.first, payload.second):
                if not any(member.value in ids for ids in ids_now.values()):
                    return words.reason_value_changed(member.spelled)
            for member in (payload.first, payload.second):
                if member.missing_from and all(member.value in ids_now.get(t, ()) for t in member.missing_from):
                    return words.reason_in_every_file(member.spelled)
        return words.REASON_VALUES_CHANGED

    def _settled_now(self, run: Run) -> dict:
        """{log number: Settled} for every decision in force: what it settled besides its own items and what it brought, AS THE FILES ARE NOW. It is made again from the
        decisions in force each time (`Run.steps`), and only what still holds is said: an item a decision settled that is there again is not listed, one it brought that is
        gone is not listed, and the reason is read from the ids of now."""
        present = {i.id: i for i in run.items}
        ids_now = self._ids_now(run)
        entries = {e.number: e for e in run.active_decisions()}
        out = {}
        for number, before, after in run.steps():
            entry = entries[number]
            targets = {b[0] for b in entry.bulk} if entry.action == "bulk" else {entry.item}
            there = {i.id for i in after.items}
            was_there = {i.id for i in before.items}
            gone = tuple((self._label(run, i), self._why_gone(run, i.payload, ids_now)) for i in before.items
                         if i.id in before.open and i.id not in targets and i.id not in there and i.id not in present)
            new = tuple(self._label(run, present[i.id]) for i in after.items if i.id not in was_there and i.id in present)
            out[number] = Settled(gone, new)
        return out

    def _undone_by(self, run: Run, was: dict) -> str:
        """What the library undid on its own with the decision just made (the "leave it" of an id that is not left alone any more); "" when nothing. `was`: {log number: number read}."""
        now = {e.number for e in run.active_decisions()}
        gone = [n for n in was if n not in now]
        for n in gone:
            self._merges.pop(n, None)
        return " " + self._said_undone([was[n] for n in gone]) if gone else ""

    @staticmethod
    def _ordinals(run: Run) -> dict:
        return {e.number: n for n, e in enumerate(run.active_decisions(), 1)}

    def _settled_tail(self, settled: Optional[Settled]) -> str:
        return " " + words.settled_summary(len(settled.gone), len(settled.new)) if settled and (settled.gone or settled.new) else ""

    def _decide_item(self, run: Run, item_id: str, key: str, typed: str, meets: list, reason: str = "") -> str:
        p = run.item(item_id).payload
        was = self._ordinals(run)
        try:
            if isinstance(p, GroupItem):
                if key.startswith("use:"):
                    run.decide(item_id, assistant.USE, value=p.suggestions[int(key[4:])].value)
                elif key == "keep":
                    run.decide(item_id, assistant.KEEP)
                elif key == "type":
                    run.decide(item_id, assistant.TYPE, values={m.value: typed for m in p.group.members})
                else:
                    raise FileRefused(words.unknown_choice(key))
            elif isinstance(p, SingleItem):
                {"use": lambda: run.decide(item_id, assistant.USE), "leave": lambda: run.decide(item_id, assistant.LEAVE),
                 "type": lambda: run.decide(item_id, assistant.TYPE, value=typed)}[key]()
            elif isinstance(p, ColumnItem):
                {"convert": lambda: run.decide(item_id, assistant.CONVERT), "leave": lambda: run.decide(item_id, assistant.LEAVE)}[key]()
            elif isinstance(p, Repeat):
                if key.startswith("line:"):
                    run.decide(item_id, assistant.KEEP_LINE, line=int(key[5:]), reason=reason)
                else:
                    run.decide(item_id, assistant.KEEP_ALL, reason=reason)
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
            elif isinstance(p, LostPartner):
                run.decide(item_id, assistant.LEAVE)
            elif isinstance(p, SimilarPair):
                if key.startswith("use:"):
                    run.decide(item_id, assistant.USE, value=(p.first, p.second)[int(key[4:])].value)
                else:
                    run.decide(item_id, assistant.NOT_SAME)
            else:
                raise FileRefused(words.CANNOT_DECIDE)
        except (AssistantError, KeyError, IndexError) as error:
            raise FileRefused(str(error) if isinstance(error, AssistantError) else words.unknown_choice(key)) from error
        made = next(e for e in reversed(run.log) if e.action == "decide" and e.item == item_id)
        if meets:
            self._merges[made.number] = tuple(meets)
        self._written = None
        return words.DECIDED + self._settled_tail(self._settled_now(run).get(made.number)) + self._undone_by(run, was)

    def press_bulk(self, kind: str, scope: str, use: bool) -> str:
        """"Apply to every item of this kind": one decision that names the items. The library may refuse (two items share a value): its words are raised. When no item of the kind is open
        any more (a second click) it raises `StaleItem`. When it would make samples ONE it asks first, like `press`."""
        run = self._need_run()
        self._not_stopped()
        groups = [i.payload for i in run.open_items() if isinstance(i.payload, GroupItem) and i.payload.group.kind == kind and i.payload.scope == scope]
        if not groups:
            self._drop_question()
            raise StaleItem(words.STALE)
        if self._question is not None:
            self._question = None
            return words.QUESTION_CLOSED
        self._back = ("", "")
        meets = []
        if use and scope == "ids":
            existing = self._ids_now(run)
            for g in groups:
                if g.suggestions:
                    own = {m.value for m in g.group.members}
                    meets += [(v, f, frozenset(own)) for v, f in merge_check(existing, own, [g.suggestions[0].value])]
        if meets:
            self._ask(self.current_item(), ("bulk", kind, scope, use), meets)
        return self._decide_bulk(run, kind, scope, use, meets)

    def _decide_bulk(self, run: Run, kind: str, scope: str, use: bool, meets: list) -> str:
        was = self._ordinals(run)
        try:
            entry = run.decide_kind(kind, scope, assistant.USE if use else assistant.KEEP)
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        if meets:
            self._merges[entry.number] = tuple(meets)
        self._written = None
        return words.bulk_done(len(entry.bulk)) + self._settled_tail(self._settled_now(run).get(entry.number)) + self._undone_by(run, was)

    # ---- the decisions (the right panel) ---------------------------------------------------------------------------------------
    def decisions(self) -> tuple[DecisionView, ...]:
        """The decisions in force, each with its number (Undo takes the number)."""
        run = self._need_run()
        settled = self._settled_now(run)
        below, by_check = run.not_suggested(), run.not_suggested_by_check()
        out = []
        for ordinal, e in enumerate(run.active_decisions(), 1):
            if e.action == "bulk":
                text = words.decision_bulk(len(e.bulk), e.choice == assistant.USE)
            elif e.action == "affix":
                text = words.decision_affix(e.item, e.scope, e.value, len(set(run.reached(e.number).values())))
            else:
                shown = ", ".join(f"`{s}`" for _v, s, _p in e.names[:4]) + (", ..." if len(e.names) > 4 else "")
                if e.choice == assistant.USE and e.value:
                    text = words.decision_use(vv.spelled(e.value), [s for v, s, _p in e.names if v != e.value])
                elif e.choice == assistant.TYPE and e.typed:
                    text = words.decision_typed_many([(vv.spelled(m), vv.spelled(t)) for m, t in e.typed[:3]], len(e.typed) > 3)
                elif e.choice == assistant.TYPE and e.value:
                    text = words.decision_typed_one(vv.spelled(e.value), shown)
                else:
                    text = f"{_choice_words(e)} {shown}".strip()
            if e.reason:
                text = f"{text}. {words.decision_reason(vv.spelled(e.reason))}"
            if e.number in below:
                text = f"{text} {words.similar_kept_note(check_off=e.number in by_check)}"
            out.append(DecisionView(e.number, text, ordinal, settled.get(e.number)))
        return tuple(out)

    def undo(self, number: int) -> str:
        """Undo a decision. A later decision that named values only this one made is undone with it, and the sentence says so (D-1180). A decision that is not in force (a second click)
        raises `StaleItem`."""
        run = self._need_run()
        if number not in {e.number for e in run.active_decisions()}:
            self._drop_question()
            raise StaleItem(words.STALE)
        said = {d.number: d for d in self.decisions()}
        try:
            entries = run.undo(number)
        except AssistantError as error:
            raise FileRefused(str(error)) from error
        self._written = None
        self._current = ""
        self._drop_question()
        open_now = {self._label(run, i) for i in run.open_items()}
        back = 0
        for e in entries:
            was = said.get(e.undoes)
            back += sum(1 for label, _why in was.settled.gone if label in open_now) if was and was.settled else 0
            self._merges.pop(e.undoes, None) if e.undoes is not None else None
        return self._said_undone([said[e.undoes].ordinal if e.undoes in said else e.undoes for e in entries[1:]]) + (" " + words.settled_back(back) if back else "")

    @staticmethod
    def _said_undone(more: Sequence) -> str:
        """`more`: the numbers, as the user reads them, of the later decisions undone with this one."""
        if not more:
            return words.UNDONE
        return words.undone_more(list(more))

    # ---- write (step 6) ---------------------------------------------------------------------------------------------------------
    def open_choices(self) -> frozenset:
        """What waits for a choice now, each as (the step it is made in, its key): the kinds of characters not yet accepted or kept, and the open items."""
        run = self._need_run()
        kinds = {("inside", key) for key, state in run.kind_states().items() if state == "pending"}
        return frozenset(kinds | {("items", i.id) for i in run.open_items()})

    def reopened_step(self, before: frozenset) -> str:
        """The first step with a choice that was not open in `before` (the `open_choices` of before an Undo); "" when the Undo opened none."""
        new = {step for step, _key in self.open_choices() - before}
        return next((step for step in ("inside", "items") if step in new), "")

    def asked_to_undo(self) -> bool:
        """True while the open question is about taking back a choice about the characters (its confirmation is an Undo)."""
        return self._question is not None and self._question[1][0] == "undo_fix"

    def refusal(self) -> Optional[str]:
        """Why the copies cannot be written now, in the approved words (text 15); None when they can."""
        run = self._need_run()
        stop = self.similar_stop()
        if stop:
            return stop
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
        try:
            counted = run.write(plan)          # a trial pass into the model's own folder, to give the true counts before the user writes
        except AssistantError:
            return words.write_line(len(run.sources), None, None)
        finally:
            shutil.rmtree(plan, ignore_errors=True)
        return words.write_line(len(run.sources), counted.changes, counted.id_changes)

    def _notes(self) -> tuple:
        """What the screen knows and the library's record does not: a value that the user confirmed would join samples, and what a decision settled. Each is made from the
        files and the decisions in force NOW, and names a decision with the number the screen shows. Written as comment lines at the end of `decisions.yaml` (a comment is
        not read back) and as lines of `report.txt`."""
        run = self._need_run()
        decisions = self.decisions()
        ordinals = {d.number: d.ordinal for d in decisions}
        lines = []
        for number, confirmed in sorted(self._merges.items()):
            if number not in ordinals:
                continue
            before = run.before(number)                      # the files as that decision finds them now
            ids = self._ids_now(before)
            for value, own in confirmed:
                for met, files in merge_check(ids, own, [value]):             # nothing when the value is no id any more before that decision
                    lines.append(words.merge_confirmed(ordinals[number], number, vv.spelled(met), files, self._merge_rows(before, own, met)))
        for d in decisions:
            if d.settled and (d.settled.gone or d.settled.new):
                lines.append(words.record_settled(d.ordinal, d.number, d.text, [f"{what} ({why})" for what, why in d.settled.gone], list(d.settled.new)))
        return tuple(lines)

    def _annotated_record(self) -> str:
        text = self._need_run().record_text()
        notes = self._notes()
        return text if not notes else text.rstrip("\n") + "\n" + "".join(f"# {n}\n" for n in notes)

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
        self._written = None      # the folder of an earlier write is gone: nothing is offered for download until this one is complete
        try:
            result = run.write(out)
            notes = self._notes()
            if notes:
                for name, tail in (("decisions.yaml", "".join(f"# {n}\n" for n in notes)), ("report.txt", "\n" + "\n".join(notes) + "\n")):
                    target = out / name
                    target.write_bytes(target.read_bytes().rstrip(b"\n") + b"\n" + tail.encode("utf-8"))
            data = self._zip(out)
            names = [n for n in result.files if n.endswith(".tsv") and n not in ("changes.tsv", "id_changes.tsv")]
            text = words.written(sorted(names))
        except WriteRefused as error:
            raise FileRefused(str(error)) from error
        except Exception as error:      # a fault while the files are made is one plain line, and nothing is offered for download
            _log.exception("test lab: the corrected copies could not be written")
            # the reason without the error's own text: that can name a folder of the app that the user never saw
            reason = (error.strerror if isinstance(error, OSError) else None) or type(error).__name__
            full = isinstance(error, OSError) and error.errno in (errno.ENOSPC, errno.EDQUOT)
            raise FileRefused(notice(words.WRITE_FAULT.format(reason=reason), words.WRITE_FAULT_DISK_FULL if full else words.WRITE_FAULT_OTHER)) from error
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
            raise FileRefused(words.NOTHING_WRITTEN)
        return self._written[2]

    def record_bytes(self) -> bytes:
        """"Save my choices so far": the decision record without the copies."""
        return self._annotated_record().encode("utf-8")


def _choice_words(e) -> str:
    if e.choice == assistant.KEEP_LINE:
        return words.keep_line_words(e.line)
    return words.CHOICE_WORDS.get(e.choice, e.choice or "")


def merge_check(existing: dict, own, new) -> list:
    """[(value, files)] for each value of `new` that is already an id in some table of `existing` ({file: set of ids}) and is not one of `own` (the ids of the item itself)."""
    out = []
    for value in new:
        if value in own:
            continue
        files = [label for label, ids in existing.items() if value in ids]
        if files:
            out.append((value, files))
    return out


def merge_problem(existing: dict, own, new) -> str:
    """The sentence for `merge_check`, or "" when nothing meets another id."""
    return " ".join(words.merge_problem(v, f) for v, f in merge_check(existing, own, new))


def run_header_name(run: Run, label: str, column: int) -> str:
    for s in run.sources:
        if s.table.label == label:
            heads = s.table.auto.read.headers
            return vv.spelled(heads[column]) if column < len(heads) else ""
    return ""
