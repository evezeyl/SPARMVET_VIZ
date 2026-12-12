"""Stack batches, step A (TB1): the files of several batch runs of one pipeline are stacked, a column names the batch of each row, nothing else is done.

Design: `.claude/design/spaces/TEST_LAB.md` section 10 "Stack batches" (order E). Decisions: D-1211, D-1213, D-1216 to D-1220, D-1223, D-1224, D-1227 to D-1237, D-1248, D-1253,
D-1254. The tool stays simple (D-1227): it concatenates, adds the column `batch`, and cleans nothing and changes no id and no cell (D-1247, the part D-1254 keeps). The
user cleans the combined files afterwards with TEST_LAB's own file check and cleaning tool (D-1228, D-1254); step B (TB2: repeated ids, choices, rows not kept, the one
log of the run) is not in this module yet.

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

No Shiny, no `ingestion`, no `id_reconciliation`; no clock and no random value: the same files give the same bytes (D-1248).

Consumed by: step B of this module (TB2), `app/testlab` (TB-W). If deleted: TEST_LAB cannot stack the results of several batch runs.
"""
# @deps
# provides: function:propose_types, function:stack, function:write_stacked, function:log_text, class:Batch, class:Proposal, class:Stacked, class:StackRefused, constant:BATCH_COLUMN
# consumes: test_lab.reading (the strict read, the empty rows), test_lab.change_tables (tsv_bytes), test_lab.cleaning (MISSING_WORDS), standard library
# consumed_by: libs/test_lab/tests/test_batches.py
# doc: .claude/design/spaces/TEST_LAB.md#10, D-1211, D-1254
# @end_deps
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable, Optional, Sequence

from test_lab import reading
from test_lab.change_tables import tsv_bytes
from test_lab.cleaning import MISSING_WORDS
from test_lab.reading import ReadRefused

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


@dataclass(frozen=True)
class Problem:
    """Something that stops the run. `kind` is one of: batch_name, no_batch, no_type, excel, duplicate_file, read, header_twice, width, batch_column, missing_file,
    columns, order, kinds. `file` and `line` are set where a place is known."""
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


@dataclass(frozen=True)
class Written:
    folder: Path
    files: dict


# ---- the proposal -----------------------------------------------------------------------------------------------------------------

def _is_excel(path: Path) -> bool:
    return path.suffix.lower() in reading.EXCEL_SUFFIXES + (reading.OLD_EXCEL_SUFFIX,)


def _label(batch: str, file: str) -> str:
    return f"{file} (batch {batch})"


def propose_types(batches: Sequence[Batch]) -> Proposal:
    """Propose the output types from the exact file names (D-1223, D-1230). A name in every batch is a type; a name in two or more batches but not all is a type with gaps
    (each gap needs the user's tick, D-1218); a name in one batch only, with several batches, is not proposed (the user may still confirm it); with one batch every name is a type.
    Nothing is read. An Excel file is refused with its words. No part of a name is dropped."""
    problems: list[Problem] = []
    names: dict[str, list[str]] = {}
    for b in batches:
        seen: set[str] = set()
        for f in b.files:
            if _is_excel(f):
                problems.append(Problem("excel", f"{_label(b.name, f.name)}: {EXCEL_WORDS}", file=f.name, batch=b.name))
                continue
            if f.name in seen:
                problems.append(Problem("duplicate_file", f"Batch {b.name} holds two files called {f.name}. Select each file once.", file=f.name, batch=b.name))
                continue
            seen.add(f.name)
            names.setdefault(f.name, []).append(b.name)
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
    return Proposal(tuple(rows), tuple(notes), tuple(problems))


# ---- reading one file -------------------------------------------------------------------------------------------------------------

@dataclass
class _File:
    batch: str
    name: str
    headers: tuple[str, ...]
    header_line: int
    rows: list            # (cells, line) kept
    count: FileCount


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
    return _File(batch, path.name, heads, read.header_line, kept, count)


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

def stack(batches: Sequence[Batch], types: Sequence[str], id_column: str, *, missing_ok: Iterable[tuple[str, str]] = (),
          encoding: str = "utf-8", separator: str = "\t") -> Stacked:
    """Step A. `types` are the file names the user confirmed as output types; `id_column` is the common id column (D-1231); `missing_ok` are the (type, batch name) pairs the user
    ticked as "this batch has no such file" (D-1218). The files are only read, with the named encoding and separator. Raises `StackRefused` with every problem; otherwise the
    combined files hold the cells as read, the batches in the order given, each row ending with its batch name."""
    problems: list[Problem] = []
    notes: list[Note] = []
    ticked = {tuple(p) for p in missing_ok}
    types = tuple(dict.fromkeys(types))
    if not batches:
        problems.append(Problem("no_batch", "No batch was given. Nothing was written."))
    if not types:
        problems.append(Problem("no_type", "No output type was confirmed. Confirm at least one file name as an output type. Nothing was written."))
    names = [b.name for b in batches]
    for i, n in enumerate(names):
        if n == "" or n != n.strip() or len(n) > MAX_BATCH_NAME or any(c in n for c in "\t\r\n"):
            problems.append(Problem("batch_name", f"The batch name `{n}` must have 1 to {MAX_BATCH_NAME} characters and no tab or line break. Nothing was written.", batch=n))
        elif names.count(n) > 1 and names.index(n) == i:
            problems.append(Problem("batch_name", f"Two batches are called `{n}`. Give each batch its own name. Nothing was written.", batch=n))
    prop = propose_types(batches)
    problems.extend(prop.problems)
    notes.extend(n for n in prop.notes if n.kind == "one_batch_only" and n.file not in types)

    by_batch: dict[str, dict[str, Path]] = {}
    for b in batches:
        by_batch.setdefault(b.name, {})
        for f in b.files:
            if not _is_excel(f):
                by_batch[b.name].setdefault(f.name, f)

    loaded: dict[str, dict[str, _File]] = {}
    for t in types:
        loaded[t] = {}
        for b in batches:
            path = by_batch[b.name].get(t)
            if path is None:
                if (t, b.name) in ticked:
                    notes.append(Note("missing_file", f"Batch {b.name} has no file {t}; you ticked that it has none. The combined file holds no row of this batch.", file=t, batch=b.name))
                else:
                    problems.append(Problem("missing_file", f"Batch {b.name} has no file {t}. If that is right, tick it for this batch. Nothing was written.", file=t, batch=b.name))
                continue
            f = _read_file(b.name, path, encoding, separator, problems, notes)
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
    return Stacked(tuple(names), id_column, tuple(out), tuple(not_processed), tuple(notes), tuple(sorted(ticked)))


# ---- the log and the files --------------------------------------------------------------------------------------------------------

def log_text(stacked: Stacked) -> str:
    """The log of step A (PROVISIONAL form): batches, id column, one block per combined file with the rows read and kept per file, the warnings, the types not processed.
    No date and no machine value: the same run gives the same text."""
    lines = ["Stack batches, step A: the files of the batches were stacked. Nothing was cleaned, filled in or reordered. Your files were not changed.",
             f"Batches, in the order of the stack: {', '.join(stacked.batches)}",
             f"Id column: {stacked.id_column}"]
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
    return "\n".join(lines) + "\n"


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
