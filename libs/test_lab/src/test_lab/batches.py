"""Stack batches, step A (TB1) and step B (TB2): the files of several batch runs of one pipeline are stacked, a column names the batch of each row (step A); the user then
chooses, for each id that several batches hold, the one batch that is kept (step B).

Design: `.claude/design/spaces/TEST_LAB.md` section 10 "Stack batches" (order E). Decisions: D-1211, D-1213, D-1216 to D-1220, D-1223, D-1224, D-1227 to D-1237, D-1248, D-1253,
D-1254, D-1549, D-1554, D-1555. The tool stays simple (D-1227): it concatenates, adds the column `batch`, and cleans nothing and changes no id and no cell (D-1247, the part D-1254 keeps). The
user cleans the combined files afterwards with TEST_LAB's own file check and cleaning tool (D-1228, D-1254); step B (TB2: repeated ids, choices, rows not kept, the one
log of the run) is the second half of this module, below the line "step B".

What stops the run (every problem is listed at once, with file and line; nothing is stacked, filled in or written):
an Excel file (D-1223); a file that cannot be read in the named encoding (strict, `test_lab.reading`); a file with no header, a header name twice, a row of another width;
a file that already has a column called `batch` (D-1216); a type with another set of columns (D-1233) or another order (D-1234) in one batch; a column that holds another kind
of values in one batch (D-1217, D-1235); a file missing in a batch without the user's tick (D-1218). What only warns: empty rows (removed; those at the end of a file without a
word, D-1237), a batch with no rows, a file that is in one batch only, a missing file that the user ticked.

The id column (D-1231): the user names it. A type whose files do not hold it is named "not processed automatically" and is not stacked; it is no stop.

PROVISIONAL (no decision covers it; the owner reads it in TB-W): the batch name must be unique, at most 40 characters (D-1229), without tab or line break; the kinds are
number (whole or decimal with a point), date (YYYY-MM-DD, with an optional time) and text, empty cells and the missing-value words of `test_lab.cleaning` count as no value, and
the id column is not compared for kinds (an id is text everywhere, D-1181); the `batch` column is the last column; the output is tab-separated UTF-8 with LF (`change_tables.tsv_bytes`);
the name of the log file; an empty row is one whose cells are all empty after the trim of `test_lab.reading.automatic` (the trim only decides, the cells are written as read).

No Shiny, no `ingestion`; no clock and no random value: the same files give the same bytes (D-1248).

Step B (TB2), on the cleaned combined files (order E, D-1254): `read_combined` reads them (each with the `batch` column and the id column); `analyse` lists the repeated ids
(an id in two or more batches, read from the `batch` column, D-1238; an id repeated inside one batch is not a repeat), the look-alike ids (strong: "same"; the others:
"possible, check"; listed, never merged, D-1239) and the rows with no id; `Choices` holds the user's choices (nothing preselected, no keep-all, one choice for every output
type, D-1214, D-1215, D-1241), the one button `keep_batch_for_all` (D-1242), the summary before writing (D-1244), `apply` (refused while an id is open, D-1240) and the reuse of
an earlier record (D-1220); `write_choices` writes the combined files without the rows not kept, one file of the rows not kept for each type (D-1245, D-1253) and ONE log
(D-1246). The log holds every choice, so that applying it to the files given gives the written files byte for byte (D-1253); a line of the log that starts with `@` is
the machine-readable part. No time and no random value: the same files and choices give the same bytes (D-1248).

PROPOSAL points of the design built as written, read by the owner in TB-W: the batch names of step A may be given and a name that differs stops; `batch` and the id column
must be there; rows with no id are kept, counted and listed with file and line; ids that are in some output types and not in others are listed; "keep batch X" fills only the ids
that have rows in batch X; a metadata type with an id repeated inside one batch is refused; the summary words about "missing in original table"; the name of the log file; an earlier
choice is offered only for an id with the same batches and row counts and is applied after the user's call to `reuse`. PROVISIONAL (not in the design, an agent's choice): the label
"possible, check" is given to every kind that is not strong (dash and separator kinds, weak kinds, similar spellings); the Excel-date kind is not listed (it is no look-alike of another
id); `keep_batch_for_all` does not overwrite a choice the user already made unless asked (`overwrite=True`); `reuse` applies only to ids still open; a row with no batch value stops the run.

Name patterns (TB1b, D-1549, D-1554, D-1555): an output type is a NAME PATTERN (`*` any characters, `?` one character, capitals count, every other character is itself, a
path separator is refused), not an exact file name; an exact name is a pattern without wildcards. `stack(batches, {name of the combined file: pattern}, ..., picks=)` finds the
files of each batch DIRECTLY in its folder (`Batch.from_folder`; subfolders are not searched, hidden files are never taken). When two or more files of a batch match, nothing is
chosen: the run is refused naming the batch, the pattern and every file with its number of rows, and the caller hands back `picks` ((batch, type) -> file name); a pick that matches
no file, or where one file matches, is refused. A file found by two patterns is refused. The log records, for each type, the pattern, for each batch the file taken (size, SHA-256),
the files left out and the files no pattern took (`Stacked.selection`, `Stacked.unmatched`, `read_stack_record`); with the same folders, patterns and picks the same bytes come
out. PROVISIONAL (no decision covers it): hidden files and subfolders are listed and never taken; `[` and `]` are letters; a wildcard in a plain list of names is refused (the name
of the combined file is the caller's); the name of a combined file is the whole file name the caller gives; an Excel file in the batch is refused even when no pattern takes it.
A symbolic link that matches is TAKEN like a file (Nextflow delivers its results as links) and is marked "symbolic link" in the grid (`Cell.linked`) and in the log (`FileRef.link`);
the bytes and the SHA-256 are those of the file it points to, read once and hashed as parsed; the target path is not recorded; a broken link that matches is a problem naming the
file, one that matches nothing is listed as not taken. File names that look alike (a decomposed letter, a space at an end, an invisible character) are written out in the messages
and the log (`reading.spell`).

Consumed by: `app/testlab` (TB-W). If deleted: TEST_LAB cannot stack the results of several batch runs.
"""
# @deps
# provides: function:propose_types, function:match_pattern, function:check_pattern, function:read_stack_record, class:Matching, class:TypeSelection, class:Unmatched, function:stack, function:write_stacked, function:log_text, function:read_combined, function:analyse, function:write_choices, function:choices_log_text, function:read_record, class:Batch, class:Proposal, class:Stacked, class:StackRefused, class:Combined, class:Analysis, class:Choices, class:Applied, constant:BATCH_COLUMN, constant:CHOICES_LOG_FILE
# consumes: test_lab.reading (the strict read, the empty rows), test_lab.change_tables (tsv_bytes), test_lab.cleaning (MISSING_WORDS), utils.value_variants (the look-alike groups), standard library
# consumed_by: libs/test_lab/tests/test_batches.py, libs/test_lab/tests/test_batches_ids.py, libs/test_lab/tests/test_batches_patterns.py
# doc: .claude/design/spaces/TEST_LAB.md#10, D-1211, D-1254
# @end_deps
from __future__ import annotations

import hashlib
import json
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional, Sequence

from test_lab import reading
from test_lab.change_tables import tsv_bytes
from test_lab.cleaning import MISSING_WORDS
from test_lab.reading import ReadRefused
from utils import value_variants as vv
from utils.portable_names import fold_key

BATCH_COLUMN = "batch"
MAX_BATCH_NAME = 40
LOG_FILE = "batch_stack_log.txt"                       # PROVISIONAL name
EXCEL_WORDS = "Excel files are not read here. Convert them to tab-separated text first. Nothing was changed."

_NUMBER = re.compile(r"[+-]?(\d+(\.\d*)?|\.\d+)([eE][+-]?\d+)?")
_DATE = re.compile(r"\d{4}-\d{2}-\d{2}([T ]\d{2}:\d{2}(:\d{2}(\.\d+)?)?)?")


@dataclass(frozen=True)
class Batch:
    """One batch: its name (the name of its folder, at most 40 characters) and the files the user selected in that folder."""
    name: str
    files: tuple[Path, ...]

    def __init__(self, name: str, files: Iterable):
        object.__setattr__(self, "name", name)
        object.__setattr__(self, "files", tuple(Path(f) for f in files))

    @classmethod
    def from_folder(cls, name: str, folder) -> "Batch":
        """A batch made of everything that lies DIRECTLY in `folder` (D-1555: subfolders are not searched, a subfolder is listed as such), in name order, so that the
        order of the file system never matters. Nothing is read."""
        return cls(name, sorted(Path(folder).iterdir(), key=lambda p: p.name))


@dataclass(frozen=True)
class Problem:
    """Something that stops the run. `kind` is one of: batch_name, no_batch, no_type, excel, duplicate_file, read, header_twice, width, batch_column, missing_file,
    columns, order, kinds, broken_link. `file` and `line` are set where a place is known."""
    kind: str
    message: str
    file: Optional[str] = None
    line: Optional[int] = None
    batch: Optional[str] = None


@dataclass(frozen=True)
class Note:
    """Something told that does not stop the run (a warning). `kind`: empty_rows, no_rows, missing_file, one_batch_only, name_gaps."""
    kind: str
    message: str
    file: Optional[str] = None
    batch: Optional[str] = None
    lines: tuple[int, ...] = ()


class StackRefused(Exception):
    """The run is stopped: `problems` lists every one, `notes` the warnings met on the way. Nothing was stacked or written."""

    def __init__(self, problems: Sequence[Problem], notes: Sequence[Note] = ()):
        self.problems, self.notes = tuple(problems), tuple(notes)
        super().__init__("\n".join(p.message for p in self.problems))


@dataclass(frozen=True)
class TypeRow:
    """A file name seen in the batches: `present_in` and `missing_in` are batch names; `proposed` is true when the tool proposes it as an output type (the user confirms)."""
    name: str
    present_in: tuple[str, ...]
    missing_in: tuple[str, ...]
    proposed: bool


@dataclass(frozen=True)
class Proposal:
    """The output types proposed from the file names (D-1230: the same file name in every batch; no part of a name is dropped), with the warnings and the refused Excel files."""
    types: tuple[TypeRow, ...]
    notes: tuple[Note, ...]
    problems: tuple[Problem, ...]
    matching: Optional["Matching"] = None       # set when patterns were given: what each pattern finds in each batch

    @property
    def proposed(self) -> tuple[str, ...]:
        return tuple(t.name for t in self.types if t.proposed)


@dataclass(frozen=True)
class FileCount:
    """What was read of one file of one batch."""
    batch: str
    file: str
    rows_read: int
    rows_kept: int
    empty_rows_removed: int


@dataclass(frozen=True)
class StackedType:
    """One combined file: `headers` end with the batch column, every row ends with its batch name."""
    name: str
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]
    counts: tuple[FileCount, ...]

    def to_bytes(self) -> bytes:
        return tsv_bytes(self.headers, self.rows)


@dataclass(frozen=True)
class NotProcessed:
    """A type whose files hold no id column: named and not stacked (D-1231)."""
    name: str
    message: str


@dataclass(frozen=True)
class Stacked:
    """The result of step A: the combined files, the types not processed, the warnings, and what the run was given (for the log)."""
    batches: tuple[str, ...]
    id_column: str
    types: tuple[StackedType, ...]
    not_processed: tuple[NotProcessed, ...]
    notes: tuple[Note, ...]
    missing_ticked: tuple[tuple[str, str], ...] = ()
    selection: tuple["TypeSelection", ...] = ()
    unmatched: tuple["Unmatched", ...] = ()
    encoding: str = "utf-8"
    separator: str = "\t"


@dataclass(frozen=True)
class FileRef:
    """A file of a batch as the log records it: name, size in bytes and SHA-256 of its bytes."""
    file: str
    size: int
    sha256: str
    link: bool = False          # the file is a symbolic link (Nextflow delivers results as links); the bytes are those of the file it points to, the target is not recorded


@dataclass(frozen=True)
class BatchSelection:
    """What a pattern took in one batch: the file taken (None when the batch has none), the files left out (the user picked another one, D-1554) and, when the user had to pick,
    that pick (the file name)."""
    batch: str
    taken: Optional[FileRef]
    left_out: tuple[FileRef, ...]
    picked: bool = False


@dataclass(frozen=True)
class TypeSelection:
    """One output type: the name of its combined file, the pattern and what it took in every batch (in the order of the batches)."""
    name: str
    pattern: str
    batches: tuple[BatchSelection, ...]


@dataclass(frozen=True)
class Unmatched:
    """A thing in a batch folder that no pattern took: `reason` is "no pattern", "hidden file", "folder, not searched", "no pattern, symbolic link" or "broken symbolic link, not taken"."""
    batch: str
    file: str
    reason: str


@dataclass(frozen=True)
class Written:
    folder: Path
    files: dict


# ---- the proposal -----------------------------------------------------------------------------------------------------------------

def _is_excel(path: Path) -> bool:
    return path.suffix.lower() in reading.EXCEL_SUFFIXES + (reading.OLD_EXCEL_SUFFIX,)


def _label(batch: str, file: str) -> str:
    return f"{_shown_name(file)} (batch {batch})"


def propose_types(batches: Sequence[Batch], types=None, picks=()) -> Proposal:
    """Propose the output types from the exact file names (D-1223, D-1230). A name in every batch is a type; a name in two or more batches but not all is a type with gaps
    (each gap needs the user's tick, D-1218); a name in one batch only, with several batches, is not proposed (the user may still confirm it); with one batch every name is a type.
    Nothing is read. An Excel file is refused with its words. No part of a name is dropped.

    With `types` (the patterns the user chose: output name -> pattern, or a list of exact names, D-1549) the proposal also holds `matching`: for each type and each batch the
    files the pattern finds (`cells`), what is taken (a pick is needed when there are two or more, D-1554; `picks` are the user's: (batch, type) -> file name) and the files no
    pattern took. Nothing is chosen for the user and nothing is stacked."""
    problems: list[Problem] = []
    names: dict[str, list[str]] = {}
    for b in batches:
        scan = _scan(b, problems)
        for n in scan.regular:
            names.setdefault(n, []).append(b.name)
    order = [b.name for b in batches]
    rows, notes = [], []
    for name in sorted(names):
        present = tuple(n for n in order if n in names[name])
        missing = tuple(n for n in order if n not in names[name])
        proposed = len(order) == 1 or len(present) >= 2
        rows.append(TypeRow(name, present, missing, proposed))
        if len(order) > 1 and len(present) == 1:
            notes.append(Note("one_batch_only", f"{name} is in batch {present[0]} only, so it is not used. Names must be the same in every batch; no part of a name is dropped. "
                                                f"If it is the same output as a file of another batch, rename the file at its source and try again.", file=name, batch=present[0]))
        elif missing:
            notes.append(Note("name_gaps", f"{name} is not in batch {', '.join(missing)}. A batch without this file needs your tick.", file=name))
    matching = None
    if types is not None:
        matching = _match_files(batches, types, picks, problems, count_rows=False)
    return Proposal(tuple(rows), tuple(notes), tuple(problems), matching)


# ---- name patterns (D-1549) --------------------------------------------------------------------------------------------------------

_BAD_IN_NAME = "/\\\0\t\r\n"


def check_pattern(pattern: str) -> Optional[str]:
    """None when `pattern` is a name pattern this tool accepts, else why not (words for the user). A pattern is a file name: no path separator (the files lie directly in the
    batch folder, D-1555), no tab or line break, not empty. `*` stands for any characters (none too) and `?` for exactly one; every other character, `[` included, is itself
    (PROVISIONAL: no character classes)."""
    if not isinstance(pattern, str) or pattern == "":
        return "The pattern is empty. Write a file name, with `*` for the part that differs per batch."
    if any(c in pattern for c in _BAD_IN_NAME):
        return (f"The pattern `{reading.spell(pattern)}` holds a path separator, a tab or a line break. The files lie directly in the batch folder; subfolders are not searched, "
                f"so a pattern is a file name only.")
    return None


def _regex(pattern: str):
    return re.compile("".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in pattern), re.DOTALL)


def match_pattern(pattern: str, name: str) -> bool:
    """True when the whole file `name` matches `pattern` (`*` any characters, `?` one character; capitals count on every system; no other character is special)."""
    return _regex(pattern).fullmatch(name) is not None


def _type_specs(types, problems: list) -> list:
    """The output types as [(output file name, pattern)]. A mapping gives the name of each combined file; a plain list holds exact file names and each is its own pattern; a
    wildcard in a plain list is refused (the tool does not invent the name of the combined file)."""
    if isinstance(types, dict):
        items = list(types.items())
    else:
        items = [(t, t) for t in dict.fromkeys(types)]
        for name, _ in items:
            if "*" in name or "?" in name:
                problems.append(Problem("type_name", f"`{name}` holds a wildcard, so it cannot also be the name of the combined file. Give the type a name of its own, "
                                                     f"for example `summary.tsv`. Nothing was written.", file=name))
    specs = []
    for name, pattern in items:
        if not isinstance(name, str) or name == "" or name in (".", "..") or any(c in name for c in _BAD_IN_NAME):
            problems.append(Problem("type_name", f"The name of a combined file must be a file name (no path separator, no tab or line break, not empty): `{reading.spell(str(name))}`. "
                                                 f"Nothing was written.", file=str(name)))
            continue
        why = check_pattern(pattern)
        if why:
            problems.append(Problem("pattern", f"Type {name}: {why} Nothing was written.", file=name))
            continue
        if "*" in name or "?" in name:
            continue
        specs.append((name, pattern))
    written: dict = {}      # every file this list would write: the combined file of each type and its file of rows not kept
    for name, _ in specs:
        for output in (name, _not_kept_name(name)):
            other = written.setdefault(fold_key(output), name)
            if other != name:
                problems.append(Problem("type_name", f"The types `{other}` and `{name}` would both write the file `{output}` (capitals and the way an accented "
                                                     "letter is stored do not make two names). Give one of them another name. Nothing was written.", file=name))
    return specs


@dataclass
class _Scan:
    regular: dict          # file name -> Path (regular, visible, not Excel), name order
    hidden: list
    folders: list
    links: frozenset = frozenset()     # names in `regular` that are symbolic links
    broken: tuple = ()                 # symbolic links that point nowhere (never read)


def _scan(batch: Batch, problems: list) -> _Scan:
    """What a batch folder holds: files, hidden files, folders. An Excel file is refused (D-1223); a name seen twice is refused. Name order, never file system order."""
    regular: dict[str, Path] = {}
    hidden: list[str] = []
    folders: list[str] = []
    links: set[str] = set()
    broken: list[str] = []
    for f in sorted(batch.files, key=lambda p: p.name):
        if f.name.startswith(".") and not f.is_dir():
            hidden.append(f.name)                       # a hidden name is never taken, a broken link included
        elif f.is_symlink() and not f.exists():
            broken.append(f.name)
        elif f.is_dir():
            folders.append(f.name)
        elif _is_excel(f):
            problems.append(Problem("excel", f"{_label(batch.name, f.name)}: {EXCEL_WORDS}", file=f.name, batch=batch.name))
        elif f.name in regular:
            problems.append(Problem("duplicate_file", f"Batch {batch.name} holds two files called {f.name}. Select each file once.", file=f.name, batch=batch.name))
        else:
            regular[f.name] = f
            if f.is_symlink():
                links.add(f.name)
    return _Scan(regular, hidden, folders, frozenset(links), tuple(broken))


@dataclass(frozen=True)
class Cell:
    """One batch for one pattern: the files it finds (name order), the one taken (None when none is found or when two or more are found and the user has not picked)."""
    batch: str
    candidates: tuple[str, ...]
    taken: Optional[str]
    linked: tuple[str, ...] = ()       # the candidates that are symbolic links (marked in the grid and the log)


@dataclass(frozen=True)
class TypeMatch:
    name: str
    pattern: str
    cells: tuple[Cell, ...]


@dataclass(frozen=True)
class Matching:
    types: tuple[TypeMatch, ...]
    unmatched: tuple[Unmatched, ...]
    paths: dict            # (batch, file) -> Path of every regular file seen
    links: frozenset = frozenset()     # (batch, file) of every symbolic link taken as a regular file


def _shown_name(name: str) -> str:
    """A file name as the user reads it when several look alike: invisible and other-form characters written out (`reading.spell`: a decomposed `e<U+0301>` is told from the
    one-letter `\u00e9`), and a space at either end written out too, because it cannot be seen. A plain name is shown as it is."""
    spelled = reading.spell(name)
    lead = len(spelled) - len(spelled.lstrip(" "))
    trail = len(spelled) - len(spelled.rstrip(" "))
    if lead or trail:
        spelled = "<U+0020>" * lead + spelled.strip(" ") + "<U+0020>" * trail
    return spelled


def _plural(n: int, word: str) -> str:
    return f"{n} {word}" + ("" if n == 1 else "s")


def _count_rows(path: Path, encoding: str, separator: str) -> Optional[int]:
    try:
        read = reading.read_text(path, encoding, separator)
    except (ReadRefused, OSError):
        return None
    return len(reading.automatic(read).lines)


def _match_files(batches: Sequence[Batch], types, picks, problems: list, *, count_rows: bool, encoding: str = "utf-8", separator: str = "\t") -> Matching:
    """The shared matching: which files of which batch each pattern finds; the picks of the user decide between two or more (D-1554). Problems are added to `problems`:
    two_patterns (a file found by two patterns), pick_needed, pick_invalid, pick_not_needed, pick_unknown, pattern, type_name. No choice is ever made for the user."""
    specs = _type_specs(types, problems)
    picks = dict(picks or {})
    scans = [(b, _scan(b, problems)) for b in batches]
    known_batches = {b.name for b in batches}
    known_types = {n for n, _ in specs}
    for (pb, pt), pf in sorted(picks.items(), key=lambda kv: (str(kv[0][0]), str(kv[0][1]))):
        if pb not in known_batches or pt not in known_types:
            problems.append(Problem("pick_unknown", f"A pick names batch `{pb}` and type `{pt}`, which are not in this run. Nothing was written.", batch=pb if isinstance(pb, str) else None))
    regexes = {n: _regex(p) for n, p in specs}
    paths: dict = {}
    links: set = set()
    claimed: dict[tuple[str, str], list[str]] = {}
    cells_by_type: dict[str, list[Cell]] = {n: [] for n, _ in specs}
    for b, scan in scans:
        for fname, path in scan.regular.items():
            paths[(b.name, fname)] = path
            if fname in scan.links:
                links.add((b.name, fname))
            for n, p in specs:
                if regexes[n].fullmatch(fname):
                    claimed.setdefault((b.name, fname), []).append(n)
    broken_unclaimed: list[tuple[str, str]] = []
    for b, scan in scans:
        for fname in scan.broken:
            hit = [n for n, _ in specs if regexes[n].fullmatch(fname)]
            if hit:
                problems.append(Problem("broken_link", f"In batch {b.name}, the file {reading.spell(fname)} matches a pattern but is a symbolic link that points to no file. "
                                                       f"Repair the link or remove it. Nothing was written.", file=fname, batch=b.name))
            else:
                broken_unclaimed.append((b.name, fname))
    for (bn, fname), ts in sorted(claimed.items()):
        if len(ts) > 1:
            pats = " and ".join(f"`{dict(specs)[t]}`" for t in ts)
            problems.append(Problem("two_patterns", f"In batch {bn}, the file {fname} is taken by two patterns: {pats}. A file belongs to one output type only: narrow a pattern. "
                                                    f"Nothing was written.", file=fname, batch=bn))
    for b, scan in scans:
        for n, p in specs:
            cands = tuple(f for f in scan.regular if n in claimed.get((b.name, f), ()))
            pick = picks.get((b.name, n))
            taken: Optional[str] = None
            if len(cands) == 1:
                taken = cands[0]
                if pick is not None:
                    if pick == cands[0]:
                        problems.append(Problem("pick_not_needed", f"In batch {b.name}, only one file matches `{p}` ({_shown_name(cands[0])}), so there is nothing to pick. Remove the pick. "
                                                                   f"Nothing was written.", batch=b.name))
                    else:
                        problems.append(Problem("pick_invalid", f"In batch {b.name}, the pick `{reading.spell(str(pick))}` is not a file that matches `{p}`; the file that matches is {_shown_name(cands[0])}. "
                                                                f"Nothing was written.", batch=b.name))
            elif len(cands) == 0:
                if pick is not None:
                    problems.append(Problem("pick_invalid", f"In batch {b.name}, the pick `{reading.spell(str(pick))}` is not a file that matches `{p}`: no file matches. Nothing was written.", batch=b.name))
            else:
                if pick is None:
                    shown = []
                    for c in cands:
                        r = _count_rows(scan.regular[c], encoding, separator) if count_rows else None
                        mark = ", symbolic link" if c in scan.links else ""
                        shown.append(f"{_shown_name(c)} ({_plural(r, 'row')}{mark})" if r is not None else (f"{_shown_name(c)} (symbolic link)" if mark else _shown_name(c)))
                    listing = shown[0] if len(shown) == 1 else ", ".join(shown[:-1]) + " and " + shown[-1]
                    problems.append(Problem("pick_needed", f"In batch {b.name}, {len(cands)} files match `{p}`: {listing}. Choose one, or narrow the pattern. Nothing is chosen "
                                                           f"for you and nothing is stacked until you do. Nothing was written.", batch=b.name))
                elif pick in cands:
                    taken = pick
                else:
                    problems.append(Problem("pick_invalid", f"In batch {b.name}, the pick `{reading.spell(str(pick))}` is not one of the files that match `{p}`: {', '.join(_shown_name(c) for c in cands)}. "
                                                            f"Nothing was written.", batch=b.name))
            cells_by_type[n].append(Cell(b.name, cands, taken, tuple(c for c in cands if c in scan.links)))
    unmatched: list[Unmatched] = []
    for b, scan in scans:
        rows = [(f, "no pattern, symbolic link" if f in scan.links else "no pattern") for f in scan.regular if not claimed.get((b.name, f))]
        rows += [(f, "broken symbolic link, not taken") for f in scan.broken if (b.name, f) in broken_unclaimed]
        rows += [(f, "hidden file") for f in scan.hidden] + [(f, "folder, not searched") for f in scan.folders]
        unmatched += [Unmatched(b.name, f, why) for f, why in sorted(rows)]
    return Matching(tuple(TypeMatch(n, p, tuple(cells_by_type[n])) for n, p in specs), tuple(unmatched), paths, frozenset(links))


# ---- reading one file -------------------------------------------------------------------------------------------------------------

@dataclass
class _File:
    batch: str
    name: str
    headers: tuple[str, ...]
    header_line: int
    rows: list            # (cells, line) kept
    count: FileCount
    size: int = 0
    sha256: str = ""


def _read_file(batch: str, path: Path, encoding: str, separator: str, problems: list, notes: list) -> Optional[_File]:
    label = _label(batch, path.name)
    try:
        read = reading.read_text(path, encoding, separator)
    except ReadRefused as exc:
        problems.append(Problem("read", f"{label}: {exc.message} Nothing was written.", file=path.name, line=exc.line, batch=batch))
        return None
    ok = True
    heads = read.headers
    dups = sorted({h for h in heads if heads.count(h) > 1})
    for h in dups:
        problems.append(Problem("header_twice", f"{label}, line {read.header_line}: the column name `{reading.spell(h)}` is written twice. Nothing was written.",
                                file=path.name, line=read.header_line, batch=batch))
        ok = False
    if BATCH_COLUMN in heads:
        problems.append(Problem("batch_column", f"{label}, line {read.header_line}: the file already has a column called `{BATCH_COLUMN}`; the tool adds a column with that name. "
                                                f"Rename the column at its source. Nothing was written.", file=path.name, line=read.header_line, batch=batch))
        ok = False
    auto = reading.automatic(read)
    kept_lines = set(auto.lines)
    kept = [(row, line) for row, line in zip(read.rows, read.lines) if line in kept_lines]
    removed = [line for line in read.lines if line not in kept_lines]
    removed_all = sorted(set(removed) | set(read.skipped_lines))
    last_kept = max(kept_lines) if kept_lines else 0
    if kept_lines:
        inner = tuple(n for n in removed_all if n < last_kept)
    else:
        inner = tuple(n for n in removed_all if n < read.header_line)
    if inner:
        shown = ", ".join(str(n) for n in inner[:10]) + (", ..." if len(inner) > 10 else "")
        notes.append(Note("empty_rows", f"{label}: {len(inner)} empty row(s) removed (line {shown}). Check the data.", file=path.name, batch=batch, lines=inner))
    for row, line in kept:
        if len(row) != len(heads):
            problems.append(Problem("width", f"{label}, line {line}: the row has {len(row)} field(s) and the header has {len(heads)}. Nothing was padded or cut. Nothing was written.",
                                    file=path.name, line=line, batch=batch))
            ok = False
    if not kept:
        notes.append(Note("no_rows", f"{label} has a header and no rows.", file=path.name, batch=batch))
    if not ok:
        return None
    count = FileCount(batch, path.name, len(read.rows), len(kept), len(removed_all))
    return _File(batch, path.name, heads, read.header_line, kept, count, read.size, read.sha256)


# ---- kinds of values --------------------------------------------------------------------------------------------------------------

def _class(cell: str) -> Optional[str]:
    v = cell.strip()
    if v == "" or v.casefold() in MISSING_WORDS:
        return None
    if _NUMBER.fullmatch(v):
        return "number"
    if _DATE.fullmatch(v):
        return "date"
    return "text"


def _kind_of(cells: Sequence[tuple[str, int]]) -> tuple[Optional[str], Optional[tuple[str, int]]]:
    """The kind of the values of one column in one batch and one example (cell, line); None when the column holds no value."""
    classed = [(c, ln, _class(c)) for c, ln in cells]
    classed = [t for t in classed if t[2] is not None]
    if not classed:
        return None, None
    kinds = {t[2] for t in classed}
    if len(kinds) == 1:
        c, ln, k = classed[0]
        return k, (c, ln)
    first_text = next((t for t in classed if t[2] == "text"), classed[0])
    return "text", (first_text[0], first_text[1])


_PLURAL = {"number": "numbers", "date": "dates", "text": "text"}


# ---- the stack --------------------------------------------------------------------------------------------------------------------

def stack(batches: Sequence[Batch], types, id_column: str, *, missing_ok: Iterable[tuple[str, str]] = (), picks=(),
          encoding: str = "utf-8", separator: str = "\t") -> Stacked:
    """Step A. `types` are the output types the user confirmed: a mapping (name of the combined file -> name pattern, `*` and `?`, D-1549) or a list of exact file names (each
    is its own pattern; a wildcard in a list is refused: the tool does not invent the name of a file). `id_column` is the common id column (D-1231); `missing_ok` are the
    (type name, batch name) pairs the user ticked as "this batch has no such file" (D-1218); `picks` maps (batch name, type name) to the file the user picked when two or more
    files of that batch match the pattern (D-1554; nothing is picked for the user). The files are only read, with the named encoding and separator. Raises `StackRefused` with every problem; otherwise the
    combined files hold the cells as read, the batches in the order given, each row ending with its batch name, and `selection` and `unmatched` say which file was taken, which
    was left out and which no pattern took (the log, D-1253). The same folders, patterns and picks give the same bytes (D-1248)."""
    problems: list[Problem] = []
    notes: list[Note] = []
    ticked = {tuple(p) for p in missing_ok}
    if not batches:
        problems.append(Problem("no_batch", "No batch was given. Nothing was written."))
    if not types:
        problems.append(Problem("no_type", "No output type was confirmed. Confirm at least one name pattern as an output type. Nothing was written."))
    names = [b.name for b in batches]
    for i, n in enumerate(names):
        if n == "" or n != n.strip() or len(n) > MAX_BATCH_NAME or any(c in n for c in "\t\r\n"):
            problems.append(Problem("batch_name", f"The batch name `{n}` must have 1 to {MAX_BATCH_NAME} characters and no tab or line break. Nothing was written.", batch=n))
        elif names.count(n) > 1 and names.index(n) == i:
            problems.append(Problem("batch_name", f"Two batches are called `{n}`. Give each batch its own name. Nothing was written.", batch=n))
    matching = _match_files(batches, types if types else [], picks, problems, count_rows=True, encoding=encoding, separator=separator)
    types = tuple(t.name for t in matching.types)
    patterns = {t.name: t.pattern for t in matching.types}
    cells = {(t.name, c.batch): c for t in matching.types for c in t.cells}

    loaded: dict[str, dict[str, _File]] = {}
    for t in types:
        loaded[t] = {}
        for b in batches:
            cell = cells[(t, b.name)]
            if cell.taken is None:
                if cell.candidates:
                    continue                                     # two or more files and no pick: already refused, nothing is chosen
                if (t, b.name) in ticked:
                    notes.append(Note("missing_file", f"Batch {b.name} has no file that matches `{patterns[t]}`; you ticked that it has none. The combined file {t} holds no row of this batch.",
                                      file=t, batch=b.name))
                else:
                    problems.append(Problem("missing_file", f"No file in batch {b.name} matches `{patterns[t]}`. If that is right, tick it for this batch: the combined file {t} will have "
                                                            f"no rows from {b.name}. Nothing was written.", file=t, batch=b.name))
                continue
            f = _read_file(b.name, matching.paths[(b.name, cell.taken)], encoding, separator, problems, notes)
            if f is not None:
                loaded[t][b.name] = f

    ok_types: list[tuple[str, list[_File]]] = []
    not_processed: list[NotProcessed] = []
    for t in types:
        files = list(loaded[t].values())
        if not files:
            continue
        ref = files[0]
        agree = True
        for f in files[1:]:
            if f.headers == ref.headers:
                continue
            agree = False
            lack = [h for h in ref.headers if h not in f.headers]
            extra = [h for h in f.headers if h not in ref.headers]
            where = _label(f.batch, f.name)
            if lack or extra:
                parts = []
                if lack:
                    parts.append(f"lacks the column{'s' if len(lack) > 1 else ''} " + ", ".join(f"`{reading.spell(h)}`" for h in lack))
                if extra:
                    parts.append(f"has the column{'s' if len(extra) > 1 else ''} " + ", ".join(f"`{reading.spell(h)}`" for h in extra) + f" that batch {ref.batch} has not")
                problems.append(Problem("columns", f"{where}, line {f.header_line}: batch {f.batch} {' and '.join(parts)}. Nothing was filled in. Nothing was written.",
                                        file=f.name, line=f.header_line, batch=f.batch))
            else:
                problems.append(Problem("order", f"{where}, line {f.header_line}: the columns are the same as in batch {ref.batch} but in another order "
                                                 f"({', '.join(reading.spell(h) for h in f.headers)}). Nothing was reordered. Nothing was written.", file=f.name, line=f.header_line, batch=f.batch))
        if not agree:
            continue
        if id_column not in ref.headers:
            not_processed.append(NotProcessed(t, f"{t} has no column `{id_column}`: it is not processed automatically and is not stacked."))
            continue
        kind_ok = True
        for ci, head in enumerate(ref.headers):
            if head == id_column:
                continue
            seen: dict[str, tuple[str, str, int, str]] = {}
            for f in files:
                kind, example = _kind_of([(row[ci], line) for row, line in f.rows])
                if kind is not None:
                    seen[f.batch] = (kind, example[0], example[1], f.name)
            if len({v[0] for v in seen.values()}) > 1:
                kind_ok = False
                described = "; ".join(f"{_PLURAL[k]} in batch {b} (for example `{reading.spell(ex)}`, {fn} line {ln})" for b, (k, ex, ln, fn) in seen.items())
                first_batch = next(iter(seen))
                problems.append(Problem("kinds", f"{t}, column `{reading.spell(head)}` holds another kind of values in some batches: {described}. Nothing was converted. "
                                                 f"The files given may be wrong. Nothing was written.", file=t, line=seen[first_batch][2], batch=first_batch))
        if kind_ok:
            ok_types.append((t, files))

    if problems:
        raise StackRefused(problems, notes)

    out: list[StackedType] = []
    for t, files in ok_types:
        headers = files[0].headers + (BATCH_COLUMN,)
        rows = tuple(tuple(row) + (f.batch,) for f in files for row, _ in f.rows)
        out.append(StackedType(t, headers, rows, tuple(f.count for f in files)))
    selection = []
    for tm in matching.types:
        t_name = tm.name
        cs = []
        for c in tm.cells:
            link = lambda f, batch=c.batch: (batch, f) in matching.links
            ref = lambda f, batch=c.batch, link=link: _file_ref(matching.paths[(batch, f)], f, link(f))
            # the file taken: the size and SHA-256 of the bytes that were parsed (read once), never of a second read
            taken_ref = None
            if c.taken:
                parsed = loaded[t_name][c.batch]
                taken_ref = FileRef(c.taken, parsed.size, parsed.sha256, link(c.taken))
            cs.append(BatchSelection(c.batch, taken_ref, tuple(ref(f) for f in c.candidates if f != c.taken), picked=len(c.candidates) > 1))
        selection.append(TypeSelection(tm.name, tm.pattern, tuple(cs)))
    return Stacked(tuple(names), id_column, tuple(out), tuple(not_processed), tuple(notes), tuple(sorted(ticked)), tuple(selection), matching.unmatched, encoding, separator)


def _file_ref(path: Path, name: str, link: bool = False) -> FileRef:
    """The reference of a file that was NOT parsed (a file left out): one read, the size and the hash are of the same bytes."""
    data = path.read_bytes()
    return FileRef(name, len(data), hashlib.sha256(data).hexdigest(), link)


# ---- the log and the files --------------------------------------------------------------------------------------------------------

STACK_RECORD_FORMAT = 1


def log_text(stacked: Stacked) -> str:
    """The log of step A (PROVISIONAL form): batches, id column, for each type its pattern and, for each batch, the file taken with its size and SHA-256, the files left out
    (the user picked another), the files no pattern took, one block per combined file with the rows read and kept per file, the warnings, the types not processed (D-1253,
    D-1549, D-1554). Then the lines that start with `@`, for a program (`read_stack_record`): with them the same files, patterns and picks give the same combined file. No date,
    no folder path and no machine value: the same run gives the same text."""
    lines = ["Stack batches, step A: the files of the batches were stacked. Nothing was cleaned, filled in or reordered. Your files were not changed.",
             f"Batches, in the order of the stack: {', '.join(stacked.batches)}",
             f"Id column: {stacked.id_column}"]
    for ts in stacked.selection:
        lines += ["", f"Output type {ts.name}, name pattern `{ts.pattern}`:"]
        for bs in ts.batches:
            if bs.taken is None:
                lines.append(f"  batch {bs.batch}: no file (you ticked that this batch has none)" if (ts.name, bs.batch) in stacked.missing_ticked else f"  batch {bs.batch}: no file")
            else:
                how = f"; you picked it among {1 + len(bs.left_out)} files" if bs.picked else ""
                kind = ", symbolic link" if bs.taken.link else ""
                lines.append(f"  batch {bs.batch}: {_shown_name(bs.taken.file)}{kind}, {bs.taken.size} bytes, sha256 {bs.taken.sha256}{how}")
    left = [(ts.name, bs.batch, f) for ts in stacked.selection for bs in ts.batches for f in bs.left_out]
    lines.append("")
    if left:
        lines.append("Files left out (they matched a pattern; you picked another file):")
        lines += [f"  batch {b}, type {t}: {_shown_name(f.file)}{', symbolic link' if f.link else ''}, {f.size} bytes, sha256 {f.sha256}" for t, b, f in left]
    else:
        lines.append("Files left out: none")
    if stacked.unmatched:
        lines.append("Files no pattern took (not stacked):")
        lines += [f"  batch {u.batch}: {_shown_name(u.file)} ({u.reason})" for u in stacked.unmatched]
    else:
        lines.append("Files no pattern took: none")
    for t in stacked.types:
        lines.append("")
        lines.append(f"Combined file {t.name}: {len(t.rows)} row(s); columns: {', '.join(t.headers)}")
        for c in t.counts:
            lines.append(f"  batch {c.batch}: {c.rows_read} row(s) read, {c.rows_kept} kept, {c.empty_rows_removed} empty row(s) removed")
    if stacked.missing_ticked:
        lines += ["", "Files ticked as missing in a batch: " + ", ".join(f"{t} in batch {b}" for t, b in stacked.missing_ticked)]
    if stacked.not_processed:
        lines.append("")
        lines += [n.message for n in stacked.not_processed]
    if stacked.notes:
        lines += ["", "Warnings:"]
        lines += [f"  {n.message}" for n in stacked.notes]
    j = lambda d: json.dumps(d, ensure_ascii=True, sort_keys=True)
    lines += ["", f"@stack_format {STACK_RECORD_FORMAT}",
              "@run " + j({"id_column": stacked.id_column, "encoding": stacked.encoding, "separator": stacked.separator, "batches": list(stacked.batches)})]
    for ts in stacked.selection:
        lines.append("@type " + j({"name": ts.name, "pattern": ts.pattern}))
        for bs in ts.batches:
            if bs.taken is not None:
                lines.append("@taken " + j({"type": ts.name, "batch": bs.batch, "file": bs.taken.file, "size": bs.taken.size, "sha256": bs.taken.sha256, "link": bs.taken.link}))
                if bs.picked:
                    lines.append("@pick " + j({"type": ts.name, "batch": bs.batch, "file": bs.taken.file}))
            for f in bs.left_out:
                lines.append("@left_out " + j({"type": ts.name, "batch": bs.batch, "file": f.file, "size": f.size, "sha256": f.sha256, "link": f.link}))
    lines += ["@missing " + j({"type": t, "batch": b}) for t, b in stacked.missing_ticked]
    lines += ["@unmatched " + j({"batch": u.batch, "file": u.file, "reason": u.reason}) for u in stacked.unmatched]
    lines += ["@output " + j({"name": t.name, "sha256": hashlib.sha256(t.to_bytes()).hexdigest(), "rows": len(t.rows)}) for t in stacked.types]
    return "\n".join(lines) + "\n"


def read_stack_record(record) -> dict:
    """Read the `@` lines of the log of step A (text, or the path of a file). Returns `id_column`, `encoding`, `separator`, `batches`, `types` (name, pattern), `taken`, `picks`,
    `left_out`, `missing` (type, batch), `unmatched`, `outputs` (name, sha256, rows). With the originals, `stack(...)` given these types and picks gives the same combined file;
    the SHA-256 of each file taken says whether an original is still the one that was used."""
    text = Path(record).read_text(encoding="utf-8") if isinstance(record, Path) else record
    out = {"types": [], "taken": [], "picks": [], "left_out": [], "missing": [], "unmatched": [], "outputs": []}
    seen_format = False
    for n, line in enumerate(text.splitlines(), 1):
        if not line.startswith("@"):
            continue
        key, _, rest = line[1:].partition(" ")
        if key == "stack_format":
            if rest.strip() != str(STACK_RECORD_FORMAT):
                raise ValueError(f"The record cannot be read: line {n} names the format `{rest.strip()}`. Nothing was applied.")
            seen_format = True
            continue
        try:
            data = json.loads(rest)
        except ValueError as exc:
            raise ValueError(f"The record cannot be read: line {n} is not in the format of the log. Nothing was applied.") from exc
        if key == "run":
            out.update(id_column=data["id_column"], encoding=data["encoding"], separator=data["separator"], batches=data["batches"])
        elif key == "type":
            out["types"].append(data)
        elif key == "taken":
            out["taken"].append(data)
        elif key == "pick":
            out["picks"].append(data)
        elif key == "left_out":
            out["left_out"].append(data)
        elif key == "missing":
            out["missing"].append([data["type"], data["batch"]])
        elif key == "unmatched":
            out["unmatched"].append(data)
        elif key == "output":
            out["outputs"].append(data)
        else:
            raise ValueError(f"The record cannot be read: line {n} starts with an unknown mark `@{key}`. Nothing was applied.")
    if not seen_format or "batches" not in out:
        raise ValueError("The record cannot be read: it is not a log of step A of this tool. Nothing was applied.")
    return out


def write_stacked(stacked: Stacked, out_dir) -> Written:
    """Write the combined files and the log of step A into `out_dir`, which must be new or empty (your files are never written over). Tab-separated UTF-8, LF."""
    out = Path(out_dir)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"Not written: the folder {out} is not empty. Choose a new or empty folder; your files are never written over.")
    names = [t.name for t in stacked.types]
    if LOG_FILE in names:
        raise ValueError(f"Not written: a combined file would be called {LOG_FILE}, the name of the log. Rename the file and try again.")
    out.mkdir(parents=True, exist_ok=True)
    written = {}
    for t in stacked.types:
        (out / t.name).write_bytes(t.to_bytes())
        written[t.name] = out / t.name
    (out / LOG_FILE).write_bytes(log_text(stacked).encode("utf-8"))
    written[LOG_FILE] = out / LOG_FILE
    return Written(out, written)


# ==== step B: the repeated ids and the choice (TB2) ===============================================================================

CHOICES_LOG_FILE = "batch_log.txt"                     # PROPOSAL name (TEST_LAB.md section 10, "What is written")
RECORD_FORMAT = 1
NOT_KEPT_SUFFIX = "_rows_not_kept"
LOOKALIKE_KINDS = vv.KINDS + (vv.SIMILAR,)             # the Excel-date kind is no look-alike of another id; PROVISIONAL
SAME, CHECK = "same", "possible, check"
MISSING_IN_ORIGINAL = ("A table that takes part in HOME's completion of the ids gets one line for such an id, marked \"missing in original table\"; "
                       "a table that does not take part (a look-up, the cgMLST pair table) gets none: the id is simply not there.")      # PROPOSAL words


class ChoicesOpen(ValueError):
    """The files are not written: a repeated id has no choice yet (D-1240)."""


@dataclass(frozen=True)
class CombinedType:
    """One cleaned combined file: `rows` are the cells as read, `lines` the line of each row in the file."""
    name: str
    headers: tuple[str, ...]
    header_line: int
    rows: tuple[tuple[str, ...], ...]
    lines: tuple[int, ...]
    id_index: int
    batch_index: int
    sha256: str

    def ids(self) -> list[str]:
        return [r[self.id_index] for r in self.rows]


@dataclass(frozen=True)
class Combined:
    """The cleaned combined files given to step B, one per output type (sorted by name), with the batch names in their order."""
    types: tuple[CombinedType, ...]
    id_column: str
    batches: tuple[str, ...]
    notes: tuple[Note, ...] = ()


class ChoicesRefused(StackRefused):
    """Step B stops with the information (a file is not as step B needs it). Nothing was chosen or written."""


def read_combined(files: dict, id_column: str, *, batch_names: Optional[Sequence[str]] = None, metadata: Iterable[str] = (),
                  encoding: str = "utf-8", separator: str = "\t") -> Combined:
    """Read the cleaned combined files (`files`: output type name -> path). Stops, listing every problem with file and line, when a file cannot be read, has a header name twice,
    a row of another width, no `batch` column, no `id_column`, a row with no batch value, a batch name that is not in `batch_names` (the names step A gave, PROPOSAL), or, for a
    type named in `metadata`, an id repeated inside one batch (D-0775, D-0828). The cells are kept as read."""
    problems: list[Problem] = []
    notes: list[Note] = []
    meta = set(metadata)
    types: list[CombinedType] = []
    seen_batches: list[str] = []
    if not files:
        problems.append(Problem("no_type", "No combined file was given. Nothing was written."))
    for name in sorted(files):
        path = Path(files[name])
        try:
            read = reading.read_text(path, encoding, separator, name=name)
        except ReadRefused as exc:
            problems.append(Problem("read", f"{name}: {exc.message} Nothing was written.", file=name, line=exc.line))
            continue
        heads = read.headers
        label = name
        ok = True
        for h in sorted({h for h in heads if heads.count(h) > 1}):
            problems.append(Problem("header_twice", f"{label}, line {read.header_line}: the column name `{reading.spell(h)}` is written twice. Nothing was written.", file=name, line=read.header_line))
            ok = False
        if BATCH_COLUMN not in heads:
            problems.append(Problem("no_batch_column", f"{label} has no column called `{BATCH_COLUMN}`. Give step B the combined files made by step A (cleaned in between). Nothing was written.", file=name))
            ok = False
        if id_column not in heads:
            problems.append(Problem("no_id_column", f"{label} has no column called `{reading.spell(id_column)}`. Nothing was written.", file=name))
            ok = False
        for line, width in read.width_problems:
            problems.append(Problem("width", f"{label}, line {line}: the row has {width} field(s) and the header has {len(heads)}. Nothing was padded or cut. Nothing was written.", file=name, line=line))
            ok = False
        if not ok:
            continue
        bi, ii = heads.index(BATCH_COLUMN), heads.index(id_column)
        for row, line in zip(read.rows, read.lines):
            b = row[bi]
            if b == "":
                problems.append(Problem("batch_cell", f"{label}, line {line}: the row has no batch name. Nothing was written.", file=name, line=line))
                ok = False
            elif b not in seen_batches:
                seen_batches.append(b)
        if name in meta:
            first: dict = {}
            for row, line in zip(read.rows, read.lines):
                if row[ii] == "":
                    continue
                key = (row[bi], row[ii])
                if key in first:
                    problems.append(Problem("metadata_repeat", f"{label}, lines {first[key]} and {line}: the id `{reading.spell(row[ii])}` is written twice in batch {row[bi]} of the metadata. "
                                                               f"A metadata file holds an id once. Nothing was written.", file=name, line=line, batch=row[bi]))
                    ok = False
                else:
                    first[key] = line
        if not read.rows:
            notes.append(Note("no_rows", f"{label} has a header and no rows.", file=name))
        if ok:
            types.append(CombinedType(name, heads, read.header_line, read.rows, read.lines, ii, bi, hashlib.sha256(path.read_bytes()).hexdigest()))
    order = tuple(batch_names) if batch_names is not None else tuple(seen_batches)
    if batch_names is not None:
        for b in seen_batches:
            if b not in order:
                problems.append(Problem("batch_name", f"The batch name `{reading.spell(b)}` is not one of the batches of step A ({', '.join(order)}). Nothing was written.", batch=b))
    if problems:
        raise ChoicesRefused(problems, notes)
    return Combined(tuple(types), id_column, order, tuple(notes))


@dataclass(frozen=True)
class IdRows:
    """The rows of one id in one output type of one batch: `lines` are the lines in the combined file."""
    type: str
    batch: str
    lines: tuple[int, ...]


@dataclass(frozen=True)
class RepeatedId:
    """An id that is in two or more batches (D-1238). `batches` are in the order of the batches; `rows` show each batch with its rows per output type (D-1241)."""
    id: str
    spelled: str
    batches: tuple[str, ...]
    rows: tuple[IdRows, ...]

    def count(self, type_: str, batch: str) -> int:
        return sum(len(r.lines) for r in self.rows if r.type == type_ and r.batch == batch)


@dataclass(frozen=True)
class LookalikeMember:
    value: str
    spelled: str
    batches: tuple[str, ...]
    places: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class Lookalike:
    """Ids that still look alike after the cleaning, listed and never merged (D-1239). `label` is "same" for a strong kind and "possible, check" for every other kind;
    `sentence` is the shared sentence (`utils.value_variants.group_sentence`)."""
    id: str
    kind: str
    strength: str
    label: str
    members: tuple[LookalikeMember, ...]
    sentence: str


@dataclass(frozen=True)
class NoId:
    type: str
    lines: tuple[int, ...]


@dataclass(frozen=True)
class OneTypeOnly:
    """An id that is in some output types and not in all (PROPOSAL: listed, because a sample must not mix batches between types)."""
    id: str
    spelled: str
    types: tuple[str, ...]


@dataclass(frozen=True)
class Analysis:
    repeated: tuple[RepeatedId, ...]
    lookalikes: tuple[Lookalike, ...]
    lookalikes_skipped: Optional[str]
    no_id: tuple[NoId, ...]
    one_type_only: tuple[OneTypeOnly, ...]


def analyse(combined: Combined) -> Analysis:
    """List the repeated ids, the look-alike ids, the rows with no id and the ids that are in some output types only. Changes nothing, merges nothing."""
    rank = {b: i for i, b in enumerate(combined.batches)}
    where: dict[str, dict] = {}                      # id -> (type, batch) -> [lines]
    places: dict[str, list] = {}
    no_id: list[NoId] = []
    for t in combined.types:
        missing = [line for row, line in zip(t.rows, t.lines) if row[t.id_index] == ""]
        if missing:
            no_id.append(NoId(t.name, tuple(missing)))
        for row, line in zip(t.rows, t.lines):
            i = row[t.id_index]
            if i == "":
                continue
            where.setdefault(i, {}).setdefault((t.name, row[t.batch_index]), []).append(line)
            places.setdefault(i, []).append((t.name, line))
    repeated = []
    for i in sorted(where):
        batches = sorted({b for _, b in where[i]}, key=lambda b: rank[b])
        if len(batches) >= 2:
            rows = tuple(IdRows(t, b, tuple(ls)) for (t, b), ls in sorted(where[i].items(), key=lambda kv: (rank[kv[0][1]], kv[0][0])))
            repeated.append(RepeatedId(i, vv.spelled(i), tuple(batches), rows))
    names = [t.name for t in combined.types]
    one_type = tuple(OneTypeOnly(i, vv.spelled(i), tuple(sorted({t for t, _ in where[i]}))) for i in sorted(where) if len({t for t, _ in where[i]}) < len(names))
    groups, skipped = vv.lookalike_groups({i: places[i] for i in where}, names, LOOKALIKE_KINDS)
    looks = []
    for g in groups:
        members = tuple(LookalikeMember(m.value, vv.spelled(m.value), tuple(sorted({b for (_, b) in where[m.value]}, key=lambda b: rank[b])), tuple(places[m.value])) for m in g.members)
        looks.append(Lookalike(g.id, g.kind, g.strength, SAME if g.strength == vv.STRONG else CHECK, members, vv.group_sentence(g, "sample")))
    return Analysis(tuple(repeated), tuple(looks), skipped, tuple(no_id), one_type)


# ---- the choices ------------------------------------------------------------------------------------------------------------------

@dataclass(frozen=True)
class TypeSummary:
    """What the choices do to one output type (D-1244): rows read, rows dropped, rows kept, the ids left with no rows in this type, the rows with no id (kept)."""
    type: str
    rows: int
    dropped: int
    kept: int
    ids_left_without_rows: tuple[str, ...]
    no_id_rows: int


@dataclass(frozen=True)
class Summary:
    types: tuple[TypeSummary, ...]
    open_ids: tuple[str, ...]
    decided: int
    repeated: int

    def text(self) -> str:
        lines = [f"{self.repeated} repeated id(s): {self.decided} decided, {len(self.open_ids)} open."]
        for t in self.types:
            lines.append(f"{t.type}: {t.rows} row(s), {t.dropped} dropped (not kept), {t.kept} kept; {t.no_id_rows} row(s) with no id kept as they are.")
            if t.ids_left_without_rows:
                shown = ", ".join(f"`{vv.spelled(i)}`" for i in t.ids_left_without_rows)
                lines.append(f"  Ids left with no rows in {t.type}: {shown}. {MISSING_IN_ORIGINAL}")
        return "\n".join(lines)


@dataclass(frozen=True)
class Filled:
    """What `keep_batch_for_all` did: the ids it chose, the ids that have no rows in that batch (left as they were, shown), the ids it did not touch because they had a choice."""
    batch: str
    chosen: tuple[str, ...]
    no_rows_in_batch: tuple[str, ...]
    already_chosen: tuple[str, ...]


@dataclass(frozen=True)
class ReuseEntry:
    id: str
    kept: str
    applies: bool
    reason: str


@dataclass(frozen=True)
class ReusePlan:
    """What an earlier record would do if the user says yes (nothing is applied by the plan): `files` are (type, "same" or "changed" or "new") by the digest; an earlier choice
    applies only for an id with the same batches and row counts in every type (D-1220)."""
    entries: tuple[ReuseEntry, ...]
    files: tuple[tuple[str, str], ...]
    note: Optional[str]

    @property
    def applies(self) -> int:
        return sum(1 for e in self.entries if e.applies)


@dataclass(frozen=True)
class OutFile:
    name: str
    headers: tuple[str, ...]
    rows: tuple[tuple[str, ...], ...]

    def to_bytes(self) -> bytes:
        return tsv_bytes(self.headers, self.rows)


@dataclass(frozen=True)
class Applied:
    """The result of `apply`: for each type the combined file and the file of the rows not kept, the summary, the choices and what the log needs."""
    kept: tuple[OutFile, ...]
    not_kept: tuple[OutFile, ...]
    summary: Summary
    choices: tuple[tuple[str, str, tuple[tuple[str, str, int], ...]], ...]       # (id, batch kept, ((type, batch, rows), ...))
    combined: Combined
    notes: tuple[Note, ...] = ()


@dataclass(frozen=True)
class ChoicesWritten:
    folder: Path
    files: dict
    sha256: dict


def _not_kept_name(type_name: str) -> str:
    return Path(type_name).stem + NOT_KEPT_SUFFIX + ".tsv"


class Choices:
    """The user's choices of the batch to keep for each repeated id. Nothing is preselected and there is no keep-all (D-1241, D-1215); one choice holds for every output type
    (D-1214). A choice is changed by choosing again before writing (D-1243)."""

    def __init__(self, combined: Combined, analysis: Optional[Analysis] = None):
        self._combined = combined
        self._analysis = analysis or analyse(combined)
        self._by_id = {r.id: r for r in self._analysis.repeated}
        self._choices: dict[str, str] = {}

    @property
    def analysis(self) -> Analysis:
        return self._analysis

    @property
    def choices(self) -> dict:
        return dict(self._choices)

    def open_ids(self) -> tuple[str, ...]:
        return tuple(r.id for r in self._analysis.repeated if r.id not in self._choices)

    def choose(self, id_: str, batch: str) -> None:
        """Keep `batch` for the repeated id `id_`. Refused for an id that is not repeated and for a batch the id is not in (nothing is guessed)."""
        rep = self._by_id.get(id_)
        if rep is None:
            raise ValueError(f"`{vv.spelled(id_)}` is not a repeated id: it is in one batch only. Nothing was chosen.")
        if batch not in rep.batches:
            raise ValueError(f"`{vv.spelled(id_)}` has no rows in batch {batch} (it is in {', '.join(rep.batches)}). Nothing was chosen.")
        self._choices[id_] = batch

    def clear(self, id_: str) -> None:
        """Take a choice back: the id is open again."""
        self._choices.pop(id_, None)

    def keep_batch_for_all(self, batch: str, *, overwrite: bool = False) -> Filled:
        """The one button "keep batch X for every repeated id" (D-1242), for the user's click: it chooses `batch` only for the ids that have rows in it; the others stay open and
        are returned. An id that already has a choice keeps it unless `overwrite` is true. Nothing else is chosen."""
        if batch not in self._combined.batches:
            raise ValueError(f"Batch {batch} is not one of the batches ({', '.join(self._combined.batches)}). Nothing was chosen.")
        chosen, none, kept = [], [], []
        for r in self._analysis.repeated:
            if batch not in r.batches:
                none.append(r.id)
            elif r.id in self._choices and not overwrite:
                kept.append(r.id)
            else:
                self._choices[r.id] = batch
                chosen.append(r.id)
        return Filled(batch, tuple(chosen), tuple(none), tuple(kept))

    def _dropped(self, t: CombinedType) -> list[bool]:
        out = []
        for row in t.rows:
            i = row[t.id_index]
            keep = self._choices.get(i)
            out.append(keep is not None and row[t.batch_index] != keep)
        return out

    def summary(self) -> Summary:
        """The summary before writing (D-1244): per file the rows dropped and the ids left with no rows; the ids still open are not counted."""
        out = []
        for t in self._combined.types:
            dropped = self._dropped(t)
            kept_ids = {row[t.id_index] for row, d in zip(t.rows, dropped) if not d}
            had = {row[t.id_index] for row in t.rows if row[t.id_index] != ""}
            left = tuple(sorted(i for i in had if i in self._choices and i not in kept_ids))
            out.append(TypeSummary(t.name, len(t.rows), sum(dropped), len(t.rows) - sum(dropped), left, sum(1 for row in t.rows if row[t.id_index] == "")))
        return Summary(tuple(out), self.open_ids(), len(self._choices), len(self._analysis.repeated))

    def refusal(self) -> Optional[str]:
        open_ = self.open_ids()
        if not open_:
            return None
        shown = ", ".join(f"`{vv.spelled(i)}`" for i in open_[:10]) + (", ..." if len(open_) > 10 else "")
        return f"Not written: {len(open_)} repeated id(s) have no choice yet ({shown}). Choose a batch for each; nothing is chosen for you."

    def apply(self) -> Applied:
        """The combined files without the rows not kept, and the rows not kept. Refused while a repeated id has no choice (D-1240). Changes no cell and no order."""
        why = self.refusal()
        if why:
            raise ChoicesOpen(why)
        kept, not_kept = [], []
        for t in self._combined.types:
            dropped = self._dropped(t)
            kept.append(OutFile(t.name, t.headers, tuple(r for r, d in zip(t.rows, dropped) if not d)))
            not_kept.append(OutFile(_not_kept_name(t.name), t.headers, tuple(r for r, d in zip(t.rows, dropped) if d)))
        recorded = tuple((r.id, self._choices[r.id], tuple((x.type, x.batch, len(x.lines)) for x in r.rows)) for r in self._analysis.repeated)
        return Applied(tuple(kept), tuple(not_kept), self.summary(), recorded, self._combined, self._combined.notes)

    # -- reuse of a record (D-1220) --
    def reuse_plan(self, record) -> ReusePlan:
        """What the record of an earlier run would do here, without changing anything. An earlier choice applies only for an id that is repeated now with the same batches and
        the same number of rows in each output type and batch; a changed id is asked again."""
        data = read_record(record)
        entries = []
        for c in data["choices"]:
            rep = self._by_id.get(c["id"])
            if rep is None:
                entries.append(ReuseEntry(c["id"], c["kept"], False, "the id is not a repeated id in these files"))
                continue
            now = sorted([x.type, x.batch, len(x.lines)] for x in rep.rows)
            if now != sorted(list(s) for s in c["seen"]):
                entries.append(ReuseEntry(c["id"], c["kept"], False, "its batches or row counts changed"))
            elif c["kept"] not in rep.batches:
                entries.append(ReuseEntry(c["id"], c["kept"], False, "the kept batch has no rows of it now"))
            else:
                entries.append(ReuseEntry(c["id"], c["kept"], True, "the same batches and row counts"))
        digests = {i["type"]: i["sha256"] for i in data["inputs"]}
        files = tuple((t.name, "new" if t.name not in digests else ("same" if digests[t.name] == t.sha256 else "changed")) for t in self._combined.types)
        note = None
        if data["id_column"] != self._combined.id_column:
            note = (f"The record used the id column `{data['id_column']}`, these files use `{self._combined.id_column}`. "
                    f"No earlier choice is applied: choose by hand.")
            entries = [ReuseEntry(e.id, e.kept, False, "the record used another id column") for e in entries]
        return ReusePlan(tuple(entries), files, note)

    def reuse(self, plan: ReusePlan) -> tuple[str, ...]:
        """Apply the choices of a plan that apply, after the user said yes. An id that already has a choice keeps it. Returns the ids that were chosen."""
        done = []
        for e in plan.entries:
            if e.applies and e.id not in self._choices:
                self.choose(e.id, e.kept)
                done.append(e.id)
        return tuple(done)


# ---- the log and the files --------------------------------------------------------------------------------------------------------

def choices_log_text(applied: Applied, outputs: Optional[dict] = None) -> str:
    """The ONE log of the run (D-1246, D-1253; PROVISIONAL form): sentences for a person, then lines that start with `@` for a program (`read_record`): the id column, the batch
    column, the batches, each input with its SHA-256, each choice with what the id looked like (type, batch, rows), and each written file with its SHA-256. No time: the same
    files and choices give the same text. `outputs` maps a written file name to its SHA-256."""
    comb = applied.combined
    lines = ["Stack batches, step B: the repeated ids were chosen by the user. Nothing was chosen for the user. Your files were not changed; the rows not kept are in their own files.",
             f"Id column: {comb.id_column}; batch column: {BATCH_COLUMN}; batches: {', '.join(comb.batches)}",
             "", applied.summary.text()]
    for o in applied.not_kept:
        lines.append(f"Rows not kept of {o.name}: {len(o.rows)} (file {o.name}).")
    if applied.choices:
        lines += ["", "The choices (id, batch kept):"]
        lines += [f"  {vv.spelled(i)}: {b}" for i, b, _ in applied.choices]
    no_id = [(t.name, [line for row, line in zip(t.rows, t.lines) if row[t.id_index] == ""]) for t in comb.types]
    no_id = [(n, ls) for n, ls in no_id if ls]
    if no_id:
        lines += ["", "Rows with no id (kept as they are, in no choice): " + "; ".join(f"{n} line {', '.join(str(x) for x in ls)}" for n, ls in no_id)]
    if applied.notes:
        lines += ["", "Warnings:"] + [f"  {n.message}" for n in applied.notes]
    lines += ["", f"@format {RECORD_FORMAT}", f"@id_column {json.dumps(comb.id_column, ensure_ascii=True)}", f"@batch_column {json.dumps(BATCH_COLUMN)}",
              f"@batches {json.dumps(list(comb.batches), ensure_ascii=True)}"]
    for t in comb.types:
        lines.append("@input " + json.dumps({"type": t.name, "sha256": t.sha256, "rows": len(t.rows)}, ensure_ascii=True))
    for i, b, seen in applied.choices:
        lines.append("@choice " + json.dumps({"id": i, "kept": b, "seen": [list(s) for s in seen]}, ensure_ascii=True))
    for name, digest in sorted((outputs or {}).items()):
        lines.append("@output " + json.dumps({"name": name, "sha256": digest}, ensure_ascii=True))
    return "\n".join(lines) + "\n"


def read_record(record) -> dict:
    """Read the `@` lines of a log (text, or the path of a file). Returns `format`, `id_column`, `batch_column`, `batches`, `inputs`, `choices`, `outputs`. A line that cannot be read
    is refused (nothing is guessed)."""
    text = Path(record).read_text(encoding="utf-8") if isinstance(record, Path) else record
    out = {"inputs": [], "choices": [], "outputs": []}
    for n, line in enumerate(text.splitlines(), 1):
        if not line.startswith("@"):
            continue
        key, _, rest = line[1:].partition(" ")
        try:
            value = json.loads(rest)
        except ValueError as exc:
            raise ValueError(f"The record cannot be read: line {n} is not in the format of the log. Nothing was applied.") from exc
        if key in ("input", "choice", "output"):
            out[key + "s"].append(value)
        elif key in ("format", "id_column", "batch_column", "batches"):
            out[key] = value
        else:
            raise ValueError(f"The record cannot be read: line {n} starts with an unknown mark `@{key}`. Nothing was applied.")
    if out.get("format") != RECORD_FORMAT or "id_column" not in out:
        raise ValueError("The record cannot be read: it is not a log of step B of this tool. Nothing was applied.")
    return out


def write_choices(applied: Applied, out_dir) -> ChoicesWritten:
    """Write the combined files without the rows not kept, the files of the rows not kept and the one log into `out_dir`, which must be new or empty (your files are never written
    over). Refuses a name that two files would share or that is the name of the log."""
    out = Path(out_dir)
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(f"Not written: the folder {out} is not empty. Choose a new or empty folder; your files are never written over.")
    contents: dict[str, bytes] = {}
    for f in (*applied.kept, *applied.not_kept):
        if f.name in contents or f.name == CHOICES_LOG_FILE:
            raise ValueError(f"Not written: two files would be called {f.name}" + (", the name of the log" if f.name == CHOICES_LOG_FILE else "") + ". Rename a file and try again.")
        contents[f.name] = f.to_bytes()
    sha = {n: hashlib.sha256(b).hexdigest() for n, b in contents.items()}
    log = choices_log_text(applied, sha).encode("utf-8")
    out.mkdir(parents=True, exist_ok=True)
    files = {}
    for n, b in {**contents, CHOICES_LOG_FILE: log}.items():
        (out / n).write_bytes(b)
        files[n] = out / n
    sha[CHOICES_LOG_FILE] = hashlib.sha256(log).hexdigest()
    return ChoicesWritten(out, files, sha)
