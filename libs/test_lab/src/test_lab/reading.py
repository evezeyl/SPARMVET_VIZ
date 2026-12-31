# engine: python-polars (trims cells with Polars' own strip, the one HOME's recipes use)
"""Read a user's file into TEXT CELLS with their original lines: the one reader of TEST_LAB (TL4; D-1162, D-1164, D-1176, D-1189, D-1195).

A file is read as text, never as numbers: `001` stays `001`, a cell is a string, and nothing is guessed from a column name (D-1181). Three inputs, one result:

- A text file (`read_text`): the user NAMES the encoding (D-1164). The named encoding is applied strictly: a byte it cannot decode stops the read, with its line and
  byte (never a substitute character). The proposal for the name comes from `utils.text_encoding.propose`, the detector of HOME's ingestion, moved there in TL3
  (`proposal` below only calls it: there is no second detector). The separator is named too (tab, comma or semicolon). Cells are read with the quote rules of HOME's
  reader (`csv.reader`, a quote opens a quoted cell, `""` is one quote); a quoted line break stays inside its cell and the row keeps the line it STARTS on (the header
  is line 1), so every message and the change table can name the line of the original file. A quote followed by text (`"x"y`), a quote never closed and a field of
  another width than the header are never read in silence.
- An Excel `.xlsx` or `.xlsm` file (`read_workbook`): openpyxl, which gives each cell its stored value and its display format. One table per sheet; an empty sheet
  is said and stops nothing (F7). The line of a row is its sheet row.
- An old `.xls` file (`read_workbook`): converted, not refused (D-1189 (d)), with fastexcel (the calamine reader), sheet by sheet. An `.xls` gives no display format
  (F9), so each column of whole numbers is a candidate for the loss that D-1195 names (leading zeros Excel only showed, digits beyond 15); the columns the user or the
  recipe marks become items. calamine starts a sheet at its first filled row and column, so the lines of an `.xls` are counted from the first filled row (`lines_relative`);
  Excel's own row number may be higher (verified on an `.xlsx` read through fastexcel; an `.xls` made with leading empty rows could not be made here).

One cell-to-text rule for both Excel kinds (design 4.3, PROVISIONAL): a whole number as digits (`2023`, never `2023.0`), another number in its shortest form (`0.5`), a date
as `YYYY-MM-DD` (a date-time keeps its time unless it is midnight), TRUE and FALSE as Excel writes them, text as written. A value written differently from its cell is a
`Change` (D-1189 (b)). What a cell SHOWED (`.xlsx` only): the shown text is rendered from the number format for the formats this module knows (zero padding, fixed decimals,
thousands, percent, scientific, plain dates); where it differs from the stored text the column is a `ShownStored` item the user decides (D-1189 (c)); a format it cannot
render is named in `unrendered_formats`, never guessed. Damage Excel did before the file came here (a name turned into a date, scientific notation, more than 15 digits)
is a `Damage` item: it cannot be repaired here.

The automatic tier (`automatic`; D-0707, D-1161, D-1176): the byte-order mark, the Windows (CRLF) and old-Mac (CR) line ends between rows, the spaces at the start and
end of every cell (the characters HOME's strip removes: the same Polars call, `str.strip_chars()`, so "a space at the end" means the same in TEST_LAB and in HOME), and
the rows whose every cell is empty after the trim. Each is counted; each changed cell and removed row is a `Change` with its original line. Inner spaces and invisible
characters inside a value are NOT touched here (they are the findings of TL5a). A HEADER is never trimmed here: `header_items` lists every header the trim or an
unusual character would change, and two headers equal after the trim, for the user to decide (D-1189 (a)).

What this module does not do: it writes no file, decides nothing for the user, and knows no HOME file. It returns facts; the words of a screen belong to `app/testlab`.

Consumed by: later `test_lab.cleaning` (TL5a, TL5b), `test_lab.anonymiser` (TL8), `app/testlab` (TL9).
If deleted: TEST_LAB cannot read a user's file, and every later slice of the set check loses its cells.
"""
# @deps
# provides: function:read_text, function:first_lines, function:read_workbook, function:automatic, function:header_items, function:proposal, function:spell, function:whole_number_columns, function:xls_items, class:Read, class:Workbook, class:Automatic, class:Change, class:Counts, class:HeaderItem, class:ShownStored, class:Damage, class:XlsWholeNumbers, class:ReadRefused
# consumes: utils.text_encoding (the one detector), utils.size_limits and utils.zip_check (what a workbook unpacks to), hashlib (the SHA-256 of the bytes parsed), polars (the trim), openpyxl (.xlsx), fastexcel (.xls), standard library
# consumed_by: libs/test_lab/src/test_lab/cleaning.py, libs/test_lab/tests/test_reading.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md#4, .claude/design/studies/testlab_2026-12/round4/design.md#5.7, D-1164, D-1176, D-1189, D-1195, D-1199
# @end_deps
from __future__ import annotations

import codecs
import csv
import hashlib
import datetime as dt
import io
import re
import unicodedata
import zipfile
import zlib
from dataclasses import dataclass
from decimal import Decimal
from pathlib import Path
from typing import Iterable, Optional

import polars as pl

from utils import size_limits, text_encoding
from utils.portable_names import nfc
from utils.zip_check import unpacks_to_more_than

SEPARATORS = {"\t": "tab", ",": "comma", ";": "semicolon"}
EXCEL_SUFFIXES = (".xlsx", ".xlsm")
OLD_EXCEL_SUFFIX = ".xls"
BIG = 2 ** 31 - 1                                   # the largest field csv reads (its own default is 128 KB)

RULE_TRIM = "end spaces trimmed"
RULE_EMPTY_ROW = "empty row removed"
RULE_DATE = "date written as YYYY-MM-DD"
RULE_WHOLE = "whole number written without a decimal part"
RULE_TIME = "time written as HH:MM:SS"


class ReadRefused(Exception):
    """A file that cannot be read as asked. `message` is plain; `line` and `position` (bytes from the start) and `value` (the byte) are set when a byte of the named
    encoding did not decode (`line` is None for an encoding whose lines cannot be told from the bytes)."""

    def __init__(self, message: str, *, line: Optional[int] = None, position: Optional[int] = None, value: Optional[int] = None):
        super().__init__(message)
        self.message, self.line, self.position, self.value = message, line, position, value


@dataclass(frozen=True)
class Change:
    """One thing written differently from the original: a cell (`column` is its header, `line` its line in the file) or a removed row (`column` is None, `after` empty).
    `automatic` is true for what the automatic tier does; the user's decisions (TL5b) add rows with it false."""
    file: str
    line: int
    column: Optional[str]
    before: str
    after: str
    rule: str
    automatic: bool = True


@dataclass(frozen=True)
class ShownStored:
    """A column of an `.xlsx` where cells are SHOWN differently from how they are STORED (a number format `000`: shown `001`, stored 1). `cells` are (line, shown, stored)."""
    column: int
    header: str
    cells: tuple[tuple[int, str, str], ...]


@dataclass(frozen=True)
class Damage:
    """Damage Excel did before the file came here, which cannot be repaired from the file: `kind` is "name_as_date" (a date whose format shows no year: `2-Sep`),
    "scientific_notation" or "more_than_15_digits" (Excel keeps 15 significant digits). `certain` is false for an `.xls`, where a number cannot be told from a text of digits."""
    kind: str
    line: int
    column: int
    header: str
    cell: str
    shown: str
    stored: str
    certain: bool = True


@dataclass(frozen=True)
class XlsWholeNumbers:
    """A marked column of an `.xls` that holds whole numbers: the file does not say how Excel showed them (leading zeros are lost, digits beyond 15 too), D-1195."""
    column: int
    header: str
    count: int


@dataclass(frozen=True)
class Counts:
    """What the automatic tier did, counted: cells trimmed, a byte-order mark, Windows (CRLF) and old-Mac (CR) line ends between rows, empty rows removed."""
    end_spaces: int = 0
    bom: int = 0
    windows_line_ends: int = 0
    old_mac_line_ends: int = 0
    empty_lines: int = 0


@dataclass(frozen=True)
class HeaderItem:
    """A header for the user to decide (D-1189 (a)): `kinds` has "trim" (the trim would change it: `trimmed` is the result), "unusual" (it holds an invisible or unusual
    character: `unusual` names them), "same_after_trim" (another header is equal to it after the trim: `same_as` are those columns). `spelled` shows invisible characters as `<U+200B>`."""
    column: int
    line: int
    header: str
    spelled: str
    kinds: tuple[str, ...]
    trimmed: Optional[str] = None
    unusual: tuple[str, ...] = ()
    same_as: tuple[int, ...] = ()


@dataclass(frozen=True)
class Read:
    """A table read as text, as the file holds it (nothing trimmed, nothing removed).

    `headers` (the header row as written), `header_line` (its line), `rows` and `lines` (each row's cells and the line of the file where it starts; a row can be shorter or
    longer than the headers: `width_problems` lists them). `kind` is "text", "xlsx" or "xls"; `name` the stem of the copy to write (`<book>_<sheet>` for a sheet).
    `bom`, `crlf`, `cr`, `lf` count the line ends between rows (`lf` is not an automatic change). `skipped_lines` are the empty lines before the header.
    `changes` are the Excel cells written differently from their cell. `preview` is the lines with letters in the named encoding (text files)."""
    file: str
    name: str
    kind: str
    headers: tuple[str, ...]
    header_line: int
    rows: tuple[tuple[str, ...], ...]
    lines: tuple[int, ...]
    sheet: Optional[str] = None
    encoding: Optional[str] = None
    separator: Optional[str] = None
    bom: int = 0
    crlf: int = 0
    cr: int = 0
    lf: int = 0
    width_problems: tuple[tuple[int, int], ...] = ()
    changes: tuple[Change, ...] = ()
    shown_stored: tuple[ShownStored, ...] = ()
    damage: tuple[Damage, ...] = ()
    unrendered_formats: tuple[tuple[str, str], ...] = ()          # (header, number format) of a column whose shown text this module cannot render
    lines_relative: bool = False
    preview: Optional[text_encoding.Preview] = None
    skipped_lines: tuple[int, ...] = ()                            # empty lines before the header (Polars skips them too); removed by the automatic tier
    size: int = 0                                                  # text files: the bytes that were parsed (read once) and the SHA-256 of exactly those bytes
    sha256: str = ""

    @property
    def is_excel(self) -> bool:
        return self.kind in ("xlsx", "xls")


@dataclass(frozen=True)
class Workbook:
    """The tables of an Excel file, one per sheet that holds cells, and the names of the empty sheets (said, never an error). `has_formulas` says an `.xlsx` holds formulas:
    the value read is the one Excel saved with the formula; a program that wrote the file may have saved none, and the cell is then read empty (verified)."""
    file: str
    tables: tuple[Read, ...]
    empty_sheets: tuple[str, ...] = ()
    has_formulas: bool = False                                      # an `.xlsx` that holds formulas: only the value Excel saved with each is read; a file written by a program may have none


@dataclass(frozen=True)
class Automatic:
    """The automatic tier applied to a `Read`: the rows trimmed and the empty rows removed, with the original line of each kept row, every `Change`, the counts and the header
    items. The headers are the ones of the file."""
    read: Read
    rows: tuple[tuple[str, ...], ...]
    lines: tuple[int, ...]
    changes: tuple[Change, ...]
    counts: Counts
    header_items: tuple[HeaderItem, ...]


# --- spelling a value ------------------------------------------------------------------------------------------------------------

def _is_unusual(ch: str) -> bool:
    """A character that is invisible or looks like another: a format, control, line or paragraph separator, or a space other than the plain space."""
    cat = unicodedata.category(ch)
    return cat in ("Cf", "Cc", "Zl", "Zp") or (cat == "Zs" and ch != " ")


def spell(text: str) -> str:
    """The text with its invisible characters written out (`S010<U+200B>`), so that what looks equal on screen can be told apart (F12). Combining marks are written out
    only when the text is not in the one-letter form (NFC): `A<U+030A>7`, not `Å7`, so a Thai or Devanagari text in NFC stays readable."""
    spell_marks = not unicodedata.is_normalized("NFC", text)
    return "".join(f"<U+{ord(ch):04X}>" if _is_unusual(ch) or (spell_marks and unicodedata.category(ch) in ("Mn", "Mc", "Me")) else ch for ch in text)


def _unusual_names(text: str) -> tuple[str, ...]:
    seen: dict[str, None] = {}
    for ch in text:
        if _is_unusual(ch):
            seen.setdefault(f"U+{ord(ch):04X} {unicodedata.name(ch, 'CONTROL CHARACTER')}", None)
    return tuple(seen)


def _trim(values: list[str]) -> list[str]:
    """The values with the spaces at both ends removed by Polars' own `str.strip_chars()`, the call HOME's `strip` makes (F6): the same characters, one definition."""
    if not values:
        return []
    return pl.Series(values, dtype=pl.String).str.strip_chars().to_list()


# --- the proposal ----------------------------------------------------------------------------------------------------------------

def proposal(path) -> text_encoding.Proposal:
    """TEST_LAB's proposal of the encoding of a text file: `utils.text_encoding.propose`, the detector HOME's ingestion calls (one detector, D-1190). A proposal only; the user names the encoding."""
    return text_encoding.propose(path)


# --- text files ------------------------------------------------------------------------------------------------------------------

_BREAK = re.compile(r"\r\n|\r|\n")
_SELF_STRIPPING = ("utf-8-sig", "utf-16", "utf-32")          # the codecs that take their own byte-order mark away


def _codec(file: str, encoding: str) -> str:
    try:
        return codecs.lookup(encoding).name
    except LookupError:
        raise ReadRefused(f"{file}: the encoding '{encoding}' is not known. Name an encoding such as UTF-8, Windows-1252, Latin-1 or UTF-16.") from None


def _refuse_bytes(path: Path, file: str, encoding: str, exc: UnicodeDecodeError) -> ReadRefused:
    bad = text_encoding.decode_failure(path, encoding)
    position = bad.position if bad else exc.start
    value = bad.value if bad else (exc.object[exc.start] if exc.start < len(exc.object) else 0)
    line = bad.line if bad else None
    where = f"line {line}, " if line is not None else ""
    return ReadRefused(f"{file} cannot be read as {encoding}: {where}byte {position} ({value:02X}). Nothing was read. Name another encoding.",
                       line=line, position=position, value=value)


def read_text(path, encoding: str, separator: str = "\t", *, name: Optional[str] = None, file: Optional[str] = None) -> Read:
    """Read a text file as cells with the NAMED encoding (strict) and separator.

    Raises ReadRefused when the encoding is unknown, a byte does not decode in it, the separator is not tab, comma or semicolon, the file has no header line, a quote is
    followed by text, or a quote is never closed. A row of another width than the header is not refused: `width_problems` lists it. `file` is the name the user knows,
    said in every message and kept as `Read.file`, when `path` is a copy under another name (an upload)."""
    path = Path(path)
    file = file or path.name
    if separator not in SEPARATORS:
        raise ReadRefused(f"{file}: the separator must be a tab, a comma or a semicolon.")
    codec = _codec(file, encoding)
    raw = path.read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if codec == "utf-16":
        codec = text_encoding.utf16_codec(path)          # without a mark the name says no byte order and Python would take the machine's: the one detector reads it
    try:
        text = raw.decode(codec)
    except UnicodeDecodeError as exc:
        raise _refuse_bytes(path, file, encoding, exc) from exc
    bom = 0
    if text.startswith("\ufeff"):
        text, bom = text[1:], 1
    elif codec in _SELF_STRIPPING and text_encoding.detect(path).bom:
        bom = 1                                          # the one detector says a mark is there
    old = csv.field_size_limit(BIG)
    try:
        rows, starts = _parse(text, separator, file)
    finally:
        csv.field_size_limit(old)
    inner = _inner_breaks(rows)
    total = _count_breaks(text)
    crlf, cr, lf = (total[i] - inner[i] for i in range(3))
    first = next((i for i, row in enumerate(rows) if any(cell != "" for cell in row)), None)
    if first is None:
        raise ReadRefused(f"{file} has no header line: it is empty.")
    headers, header_line = tuple(rows[first]), starts[first]
    skipped = tuple(starts[:first])
    body, lines = rows[first + 1:], starts[first + 1:]
    width = len(headers)
    odd = tuple((line, len(row)) for row, line in zip(body, lines) if row and len(row) != width)
    pre = text_encoding.preview(path, codec) if codec in text_encoding._ASCII_COMPATIBLE else None
    return Read(file=file, name=name or path.stem, kind="text", headers=headers, header_line=header_line, rows=tuple(tuple(r) for r in body), lines=tuple(lines),
                encoding=encoding, separator=separator, bom=bom, crlf=crlf, cr=cr, lf=lf, width_problems=odd, preview=pre, skipped_lines=skipped,
                size=len(raw), sha256=digest)


def first_lines(path, encoding: str, separator: str, count: int, *, file: Optional[str] = None) -> tuple[tuple[str, ...], tuple[tuple[str, ...], ...], bool]:
    """The header, the first `count` lines under it and whether the file has any row with a cell, read with the NAMED encoding (strict) and separator as `read_text` reads
    them. Only as much of the file as needed is read. Raises ReadRefused like `read_text`; `file` as there."""
    path = Path(path)
    file = file or path.name
    codec = _codec(file, encoding)
    if codec == "utf-16":
        codec = text_encoding.utf16_stream_codec(path)
    headers: Optional[tuple[str, ...]] = None
    rows: list[tuple[str, ...]] = []
    found = False
    old = csv.field_size_limit(BIG)
    try:
        with open(path, "r", encoding=codec, newline="") as handle:
            for number, row in enumerate(csv.reader(handle, delimiter=separator, quotechar='"', strict=True)):
                if number == 0 and row:
                    row[0] = row[0].removeprefix("\ufeff")
                filled = any(cell != "" for cell in row)
                if headers is None:
                    headers = tuple(row) if filled else None
                    continue
                if len(rows) < count:
                    rows.append(tuple(row))
                found = found or filled
                if found and len(rows) >= count:
                    break
    except UnicodeDecodeError as exc:
        raise _refuse_bytes(path, file, encoding, exc) from exc
    except csv.Error as exc:
        raise ReadRefused(f"{file}: a quote in the first lines cannot be read ({exc}).") from exc
    finally:
        csv.field_size_limit(old)
    if headers is None:
        raise ReadRefused(f"{file} has no header line: it is empty.")
    return headers, tuple(rows), found


def _parse(text: str, separator: str, file: str) -> tuple[list[list[str]], list[int]]:
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=separator, quotechar='"', strict=True)
    rows: list[list[str]] = []
    starts: list[int] = []
    end = 0
    try:
        for row in reader:
            starts.append(end + 1)
            end = reader.line_num
            rows.append(row)
    except csv.Error as exc:
        start = end + 1
        if "end of data" in str(exc):
            raise ReadRefused(f"{file}: the quote opened on line {start} is never closed. Correct the file at its source.", line=start) from exc
        raise ReadRefused(f"{file}: line {start} has text after a closing quote ({exc}). Correct the file at its source.", line=start) from exc
    return rows, starts


def _count_breaks(text: str) -> tuple[int, int, int]:
    """(CRLF, CR, LF) in `text`."""
    found = _BREAK.findall(text)
    return found.count("\r\n"), found.count("\r"), found.count("\n")


def _inner_breaks(rows: list[list[str]]) -> tuple[int, int, int]:
    """The line breaks that sit INSIDE quoted cells (they are not line ends between rows): (CRLF, CR, LF)."""
    a = b = c = 0
    for row in rows:
        for cell in row:
            if "\n" in cell or "\r" in cell:
                x, y, z = _count_breaks(cell)
                a, b, c = a + x, b + y, c + z
    return a, b, c


# --- Excel -----------------------------------------------------------------------------------------------------------------------

_MONTHS = ("January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December")
_DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
_DATE_TOKEN = re.compile(r'"[^"]*"|\\.|_.|\*.|\[\$[^\]]*\]|\[(?:red|blue|green|black|white|cyan|magenta|yellow|color\d+)\]|yyyy|yy|mmmmm|mmmm|mmm|mm|m|dddd|ddd|dd|d|hh|h|ss|s|AM/PM|am/pm|A/P|a/p|[^A-Za-z]|.',
                         re.IGNORECASE)


def _sections(fmt: str) -> list[str]:
    out, cur, quoted, i = [], [], False, 0
    while i < len(fmt):
        ch = fmt[i]
        if ch == "\\" and i + 1 < len(fmt):
            cur.append(fmt[i:i + 2]); i += 2; continue
        if ch == '"':
            quoted = not quoted
        if ch == ";" and not quoted:
            out.append("".join(cur)); cur = []
        else:
            cur.append(ch)
        i += 1
    out.append("".join(cur))
    return out


def _literal(token: str) -> Optional[str]:
    """The text a literal token of a format stands for, or None when the token is not a literal."""
    if token.startswith('"'):
        return token[1:-1]
    if token.startswith("\\"):
        return token[1:]
    if token.startswith("_"):
        return " "
    if token.startswith("*") or token.startswith("[") or token == "":
        return ""
    return None


def _render_date(value: dt.datetime, fmt: str) -> Optional[str]:
    """How Excel shows a date or date-time in `fmt` (English names), or None when the format uses something this module does not render."""
    tokens = [m.group(0) for m in _DATE_TOKEN.finditer(fmt.split(";")[0])]
    kinds = []
    for t in tokens:
        low = t.lower()
        kinds.append(low if low in ("yyyy", "yy", "mmmmm", "mmmm", "mmm", "mm", "m", "dddd", "ddd", "dd", "d", "hh", "h", "ss", "s", "am/pm", "a/p") else None)
    out = []
    for i, (t, k) in enumerate(zip(tokens, kinds)):
        if k is None:
            lit = _literal(t)
            if lit is None:
                if t in "-/.:, ()":
                    lit = t
                else:
                    return None
            out.append(lit)
            continue
        if k in ("m", "mm"):
            before = next((kk for kk in reversed(kinds[:i]) if kk), None)
            after = next((kk for kk in kinds[i + 1:] if kk), None)
            if before in ("h", "hh") or after in ("s", "ss"):
                out.append(f"{value.minute:02d}" if k == "mm" else str(value.minute))
                continue
        hour12 = any(kk in ("am/pm", "a/p") for kk in kinds)
        h = (value.hour % 12 or 12) if hour12 else value.hour
        out.append({"yyyy": f"{value.year:04d}", "yy": f"{value.year % 100:02d}", "mmmmm": _MONTHS[value.month - 1][0], "mmmm": _MONTHS[value.month - 1],
                    "mmm": _MONTHS[value.month - 1][:3], "mm": f"{value.month:02d}", "m": str(value.month), "dddd": _DAYS[value.weekday()],
                    "ddd": _DAYS[value.weekday()][:3], "dd": f"{value.day:02d}", "d": str(value.day), "hh": f"{h:02d}", "h": str(h), "ss": f"{value.second:02d}",
                    "s": str(value.second), "am/pm": "AM" if value.hour < 12 else "PM", "a/p": "A" if value.hour < 12 else "P"}[k])
    return "".join(out)


def _year_hidden(fmt: str) -> bool:
    """True for a date format that shows a day and a month but no year (`d-mmm`): what Excel makes of a name such as `SEPT2` or `2-Sep`."""
    kinds = {m.group(0).lower() for m in _DATE_TOKEN.finditer(fmt.split(";")[0])}
    return bool(kinds & {"d", "dd"}) and bool(kinds & {"mmm", "mmmm", "m", "mm", "mmmmm"}) and not kinds & {"yy", "yyyy"}


def _render_number(value: float, fmt: str) -> Optional[str]:
    """How Excel shows the number `value` in `fmt`: zero padding, optional digits, fixed decimals, thousands, percent, scientific, quoted and escaped text around the
    number. None for `General`, text and every format this module does not render (fractions, conditions, scaling commas, elapsed time): the caller then says so and
    keeps the stored text."""
    if value != value or value in (float("inf"), float("-inf")):
        return None
    parts = _sections(fmt)
    if len(parts) >= 3 and value == 0:
        section, signed = parts[2], False
    elif value < 0 and len(parts) > 1:
        section, signed = parts[1], False
    else:
        section, signed = parts[0], value < 0
    if re.search(r"\[[<>=]", section):
        return None
    tokens: list[tuple[bool, str]] = []
    percent = False
    for m in re.finditer(r'"[^"]*"|\\.|_.|\*.|\[[^\]]*\]|[Ee][+\-]|.', section):
        t = m.group(0)
        lit = _literal(t)
        if lit is not None:
            tokens.append((False, lit))
        elif t[0] in "0#,." or re.fullmatch(r"[Ee][+\-]", t):
            tokens.append((True, t))
        elif t == "%":
            percent = True
            tokens.append((False, "%"))
        elif t in " ()-+$":
            tokens.append((False, t))
        else:
            return None
    pattern = "".join(t for is_pattern, t in tokens if is_pattern)
    if not pattern or not re.search(r"[0#]", pattern):
        return None
    mantissa = pattern
    sci = re.search(r"([Ee])([+\-])(0+)$", pattern)
    if sci:
        mantissa = pattern[:sci.start()]
    int_part, _, frac_part = mantissa.partition(".")
    if int_part.endswith(",") or "," in frac_part:
        return None                                        # a comma that scales by a thousand is not rendered
    decimals, required = len(re.sub(r"[^0#]", "", frac_part)), frac_part.count("0")
    min_int = int_part.count("0")
    thousands = re.search(r"[0#],[0#]", int_part) is not None
    number = Decimal(repr(abs(float(value))))
    if percent:
        number = number * 100
    if sci:
        text = f"{float(number):.{decimals}E}"
        lead, exp = text.split("E")
        exponent = int(exp)
        sign = "-" if exponent < 0 else ("+" if sci.group(2) == "+" else "")
        body = f"{lead}E{sign}{abs(exponent):0{len(sci.group(3))}d}"
        if required < decimals and "." in lead:
            head, _, tail = lead.partition(".")
            tail = tail.rstrip("0").ljust(required, "0")
            body = f"{head}{'.' + tail if tail else ''}E{sign}{abs(exponent):0{len(sci.group(3))}d}"
    else:
        rounded = number.quantize(Decimal(1).scaleb(-decimals), rounding="ROUND_HALF_UP")
        whole, _, frac = format(rounded, "f").partition(".")
        whole = whole.lstrip("0")
        if len(whole) < min_int:
            whole = whole.rjust(min_int, "0")
        if thousands and whole:
            groups = []
            while whole:
                groups.append(whole[-3:])
                whole = whole[:-3]
            whole = ",".join(reversed(groups))
        if frac:
            keep = frac.rstrip("0")
            frac = keep if len(keep) >= required else frac[:required]
        body = whole + ("." + frac if frac else "")
    out, placed = [], False
    for is_pattern, t in tokens:
        if is_pattern:
            if not placed:
                out.append(body)
                placed = True
        else:
            out.append(t)
    return ("-" if signed else "") + "".join(out)


def _plain(value) -> str:
    """The text of a stored Excel value by the one rule (design 4.3)."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "TRUE" if value else "FALSE"
    if isinstance(value, int):
        return str(value)
    if isinstance(value, float):
        if value != value or value in (float("inf"), float("-inf")):
            return str(value)
        if value.is_integer():
            return str(int(value))
        text = repr(value)
        return format(Decimal(text), "f") if "e" in text.lower() else text
    if isinstance(value, dt.datetime):
        if value.time() == dt.time(0):
            return value.date().isoformat()
        return value.isoformat(sep=" ", timespec="microseconds" if value.microsecond else "seconds")
    if isinstance(value, dt.date):
        return value.isoformat()
    if isinstance(value, dt.time):
        return value.isoformat(timespec="microseconds" if value.microsecond else "seconds")
    if isinstance(value, dt.timedelta):
        seconds = int(value.total_seconds())
        return f"{seconds // 3600}:{seconds % 3600 // 60:02d}:{seconds % 60:02d}"
    return str(value)


_SCI_TEXT = re.compile(r"^[+-]?\d(\.\d+)?E[+-]?\d{2,}$")
_WHOLE = re.compile(r"^(0|-?[1-9]\d*)$")
_DATE_STRING = re.compile(r"^(\d{4}-\d{2}-\d{2}) 00:00:00$")


def _rule_for(value) -> str:
    if isinstance(value, dt.datetime) or isinstance(value, dt.date):
        return RULE_DATE if (not isinstance(value, dt.datetime) or value.time() == dt.time(0)) else "date-time written as YYYY-MM-DD HH:MM:SS"
    if isinstance(value, float):
        return RULE_WHOLE if value.is_integer() else "number written in its shortest form"
    if isinstance(value, (dt.time, dt.timedelta)):
        return RULE_TIME
    return ""


def _column_ref(index: int) -> str:
    out = ""
    index += 1
    while index:
        index, rem = divmod(index - 1, 26)
        out = chr(65 + rem) + out
    return out


def read_workbook(path, *, sheets: Optional[Iterable[str]] = None) -> Workbook:
    """Read every sheet of an `.xlsx`, `.xlsm` or `.xls` file as text cells (or only the `sheets` named). An empty sheet is listed in `empty_sheets` and stops nothing.

    For an `.xls`, `xls_items` lists the marked columns of whole numbers (the file cannot say how Excel showed them, D-1195). Raises ReadRefused with the reason when
    the workbook cannot be opened (an `.xls` that fastexcel cannot open says: save it as .xlsx in Excel, then add it again)."""
    path = Path(path)
    suffix = path.suffix.lower()
    if suffix in EXCEL_SUFFIXES + (OLD_EXCEL_SUFFIX,):
        _refuse_too_large_unpacked(path)
    if suffix in EXCEL_SUFFIXES:
        return _read_xlsx(path, None if sheets is None else tuple(sheets))
    if suffix == OLD_EXCEL_SUFFIX:
        return _read_xls(path, None if sheets is None else tuple(sheets))
    raise ReadRefused(f"{path.name} is not an Excel file (.xlsx, .xlsm or .xls).")


def _refuse_too_large_unpacked(path: Path) -> None:
    """A workbook is a zip: the limit on a data file also holds for what it unpacks to, counted before anything reads it (`utils.zip_check`)."""
    try:
        if not zipfile.is_zipfile(path):
            return                              # the old binary .xls, or no workbook at all: the reader says so
        limits = size_limits.current()
        too_large = unpacks_to_more_than(path, limits.max_data_file_bytes)
    except (zipfile.BadZipFile, zlib.error, OSError, RuntimeError) as exc:
        raise ReadRefused(f"{path.name} cannot be opened as an Excel workbook ({type(exc).__name__}: {exc}). Check that it is a real .xlsx file.") from exc
    if too_large:
        raise ReadRefused(f"{path.name} is too large: unpacked, the workbook holds more than {size_limits.in_mb(limits.max_data_file_bytes)}, the most the app reads "
                          f"of one data file. Delete the sheets, rows or columns you do not need, or save the sheet as tab-separated text. "
                          f"{size_limits.who_changes(f'{size_limits.BLOCK}.max_data_file_mb')}")


def _finish(file: str, kind: str, sheet: str, body: list[list[str]], lines: list[int], *, changes, shown_stored, damage, unrendered, relative) -> Optional[Read]:
    if not body:
        return None
    return Read(file=file, name=nfc(f"{Path(file).stem}_{sheet}"), kind=kind, headers=tuple(body[0]), header_line=lines[0], rows=tuple(tuple(r) for r in body[1:]),
                lines=tuple(lines[1:]), sheet=sheet, changes=tuple(changes), shown_stored=tuple(shown_stored), damage=tuple(damage),
                unrendered_formats=tuple(unrendered), lines_relative=relative)


def _read_xlsx(path: Path, wanted: Optional[tuple[str, ...]]) -> Workbook:
    import openpyxl
    try:
        book = openpyxl.load_workbook(path, read_only=True, data_only=True)
    except Exception as exc:  # noqa: BLE001  (openpyxl raises many kinds for a file it cannot open)
        raise ReadRefused(f"{path.name} cannot be opened as an Excel workbook ({type(exc).__name__}: {exc}). Check that it is a real .xlsx file.") from exc
    tables, empty = [], []
    try:
        for ws in book.worksheets:
            if wanted is not None and ws.title not in wanted:
                continue
            table = _xlsx_sheet(path.name, ws)
            (tables if table else empty).append(table or ws.title)
    finally:
        book.close()
    return Workbook(path.name, tuple(tables), tuple(empty), _has_formulas(path))


def _has_formulas(path: Path) -> bool:
    """True when a worksheet of the `.xlsx` holds a formula element (a cheap scan of the sheets' XML)."""
    try:
        with zipfile.ZipFile(path) as z:
            return any(n.startswith("xl/worksheets/") and n.endswith(".xml") and (b"<f>" in (data := z.read(n)) or b"<f " in data) for n in z.namelist())
    except (zipfile.BadZipFile, OSError):
        return False


def _xlsx_sheet(file: str, ws) -> Optional[Read]:
    texts: list[list[str]] = []
    lines: list[int] = []
    changes: list[Change] = []
    damage: list[Damage] = []
    differ: dict[int, list[tuple[int, str, str]]] = {}
    unrendered: dict[tuple[int, str], None] = {}
    header: list[str] = []
    for number, row in enumerate(ws.iter_rows(), 1):
        values = [getattr(c, "value", None) for c in row]
        if all(v is None or (isinstance(v, str) and v == "") for v in values):
            continue
        if not texts:
            header = [_plain(v) for v in values]
            texts.append(header)
            lines.append(number)
            continue
        out = []
        for col, cell in enumerate(row):
            value = getattr(cell, "value", None)
            stored = _plain(value)
            out.append(stored)
            if value is None:
                continue
            head = header[col] if col < len(header) else _column_ref(col)
            fmt = getattr(cell, "number_format", "General") or "General"
            before = str(value)
            rule = _rule_for(value) if not isinstance(value, bool) else ""
            if rule and before != stored:
                changes.append(Change(file, number, head, before, stored, rule))
            ref = f"{_column_ref(col)}{number}"
            if isinstance(value, (dt.datetime, dt.date)) and not isinstance(value, bool):
                if _year_hidden(fmt):
                    shown = _render_date(value if isinstance(value, dt.datetime) else dt.datetime.combine(value, dt.time()), fmt)
                    damage.append(Damage("name_as_date", number, col, head, ref, shown or fmt, stored))
                continue
            if isinstance(value, (int, float)) and not isinstance(value, bool):
                if float(value).is_integer() and len(str(abs(int(value)))) > 15:
                    damage.append(Damage("more_than_15_digits", number, col, head, ref, stored, stored))
                if fmt not in ("General", "@"):
                    shown = _render_number(float(value), fmt)
                    if shown is None:
                        unrendered.setdefault((head, fmt), None)
                    else:
                        if re.search(r"E[+\-]0", fmt, re.IGNORECASE):
                            damage.append(Damage("scientific_notation", number, col, head, ref, shown, stored))
                        if shown != stored:
                            differ.setdefault(col, []).append((number, shown, stored))
            elif isinstance(value, str) and _SCI_TEXT.match(value.strip()):
                damage.append(Damage("scientific_notation", number, col, head, ref, value, value))
        texts.append(out)
        lines.append(number)
    shown_stored = [ShownStored(col, header[col] if col < len(header) else _column_ref(col), tuple(cells)) for col, cells in sorted(differ.items())]
    return _finish(file, "xlsx", ws.title, texts, lines, changes=changes, shown_stored=shown_stored, damage=damage, unrendered=sorted(unrendered), relative=False)


def _read_xls(path: Path, wanted: Optional[tuple[str, ...]]) -> Workbook:
    import fastexcel
    try:
        book = fastexcel.read_excel(str(path))
        names = list(book.sheet_names)
    except Exception as exc:  # noqa: BLE001  (calamine raises its own error types)
        raise ReadRefused(f"{path.name} cannot be opened as an Excel workbook ({type(exc).__name__}: {str(exc).splitlines()[0]}). "
                          f"Save it as .xlsx in Excel, then add it again.") from exc
    tables, empty = [], []
    for name in names:
        if wanted is not None and name not in wanted:
            continue
        try:
            sheet = book.load_sheet(name, header_row=None, dtypes="string")
            grid = [list(r) for r in sheet.to_polars().rows()]
        except Exception as exc:  # noqa: BLE001
            raise ReadRefused(f"{path.name}: the sheet '{name}' cannot be read ({type(exc).__name__}: {str(exc).splitlines()[0]}). "
                              f"Save the file as .xlsx in Excel, then add it again.") from exc
        table = _xls_sheet(path.name, name, grid)
        (tables if table else empty).append(table or name)
    return Workbook(path.name, tuple(tables), tuple(empty))


def _xls_sheet(file: str, sheet: str, grid: list[list]) -> Optional[Read]:
    texts: list[list[str]] = []
    lines: list[int] = []
    changes: list[Change] = []
    damage: list[Damage] = []
    for number, row in enumerate(grid, 1):
        cells = ["" if v is None else v for v in row]
        if all(c == "" for c in cells):
            continue
        out = []
        for col, text in enumerate(cells):
            if texts and (m := _DATE_STRING.match(text)):
                head = texts[0][col]
                changes.append(Change(file, number, head, text, m.group(1), RULE_DATE))
                text = m.group(1)
            out.append(text)
            if texts and re.fullmatch(r"-?\d{16,}", text):
                damage.append(Damage("more_than_15_digits", number, col, texts[0][col], f"{_column_ref(col)}{number}", text, text, certain=False))
        texts.append(out)
        lines.append(number)
    read = _finish(file, "xls", sheet, texts, lines, changes=changes, shown_stored=(), damage=damage, unrendered=(), relative=True)
    return read


def whole_number_columns(read: Read) -> tuple[int, ...]:
    """The columns whose every non-empty cell is a whole number written without a leading zero (an `.xls` gives no display format, so these are the columns where a
    shown `001` could have been lost); at least one cell is required. A text `007` shows the cell is not a number and rules the column out."""
    out = []
    for col in range(len(read.headers)):
        cells = [row[col] for row in read.rows if col < len(row) and row[col] != ""]
        if cells and all(_WHOLE.match(c) for c in cells):
            out.append(col)
    return tuple(out)


def xls_items(read: Read, marked: Iterable[str]) -> tuple[XlsWholeNumbers, ...]:
    """The items for an `.xls`: each MARKED column (by header) that holds whole numbers (D-1195: not every whole-number column, since counts and years are whole numbers too)."""
    if read.kind != "xls":
        return ()
    names = set(marked)
    return tuple(XlsWholeNumbers(col, read.headers[col], sum(1 for row in read.rows if col < len(row) and row[col] != ""))
                 for col in whole_number_columns(read) if read.headers[col] in names)


# --- the automatic tier ----------------------------------------------------------------------------------------------------------

def header_items(headers: tuple[str, ...], header_line: int) -> tuple[HeaderItem, ...]:
    """The headers for the user to decide (D-1189 (a); F16): every header the trim would change, every header with an invisible or unusual character (spelled), and every
    header equal to another after the trim. Nothing is changed: HOME matches headers exactly, so a header is changed only when the user says."""
    trimmed = _trim(list(headers))
    items = []
    for col, (head, cut) in enumerate(zip(headers, trimmed)):
        kinds, unusual = [], _unusual_names(head)
        if cut != head:
            kinds.append("trim")
        if unusual:
            kinds.append("unusual")
        same = tuple(o for o, other in enumerate(trimmed) if o != col and other == cut and cut != "")
        if same:
            kinds.append("same_after_trim")
        if kinds:
            items.append(HeaderItem(col, header_line, head, spell(head), tuple(kinds), cut if cut != head else None, unusual, same))
    return tuple(items)


def automatic(read: Read) -> Automatic:
    """Apply the automatic tier: trim every cell, remove the rows whose every cell is empty after the trim, count the byte-order mark and the line ends. Returns the rows with
    their original lines, every change, the counts and the header items. Rows are never padded or cut: a row of another width keeps its cells."""
    columns = max([len(read.headers)] + [len(r) for r in read.rows])
    padded = [list(r) + [None] * (columns - len(r)) for r in read.rows]
    cut_cols = []
    for col in range(columns):
        cut_cols.append(_trim_column([row[col] for row in padded]))
    changes: list[Change] = list(read.changes)
    kept_rows, kept_lines = [], []
    trimmed_cells = removed = len(read.skipped_lines)
    changes.extend(Change(read.file, line, None, "", "", RULE_EMPTY_ROW) for line in read.skipped_lines)
    for i, (row, line) in enumerate(zip(read.rows, read.lines)):
        cells = [cut_cols[c][i] for c in range(len(row))]
        if all(c == "" for c in cells):
            removed += 1
            changes.append(Change(read.file, line, None, "\t".join(row), "", RULE_EMPTY_ROW))
            continue
        for col, (before, after) in enumerate(zip(row, cells)):
            if before != after:
                trimmed_cells += 1
                head = read.headers[col] if col < len(read.headers) else f"(column {col + 1})"
                changes.append(Change(read.file, line, head, before, after, RULE_TRIM))
        kept_rows.append(tuple(cells))
        kept_lines.append(line)
    counts = Counts(end_spaces=trimmed_cells, bom=read.bom, windows_line_ends=read.crlf, old_mac_line_ends=read.cr, empty_lines=removed)
    return Automatic(read, tuple(kept_rows), tuple(kept_lines), tuple(changes), counts, header_items(read.headers, read.header_line))


def _trim_column(values: list[Optional[str]]) -> list[str]:
    """The cells of one column trimmed (a missing cell of a short row is skipped)."""
    present = [v for v in values if v is not None]
    cut = iter(_trim(present))
    return [next(cut) if v is not None else "" for v in values]
