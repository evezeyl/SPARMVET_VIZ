"""Words that say where the fault of a refused data file is (D-0763: the FILE is refused, and the report says what to correct in it).

Nothing here accepts or refuses a file: the reader does (`ingestion.ingestor`, `ingestion.declared`). These functions are asked only after a refusal, so that a good
file is never read a second time. A hint is given only when the app is sure of it: a person follows it, so a wrong one is worse than none. One place for each rule: the upload check of HOME and the data check at the opening of a recipe both read through `ingestor`.

Consumed by: `ingestion.ingestor` (the refusals), `app/shared/file_check.py` (the separator of a `.csv`). If deleted: a refused file is told in the reader's words
alone, which point elsewhere for a wrong header, title lines, another separator or mixed line ends.

# @deps
# provides: function:shown, function:numbered_rows, function:wanted_headers, function:header_hints, function:title_line_fault, function:separator_of, function:layout_fault, function:value_places, function:decimal_comma_hint, function:line_end_fault
# consumes: libs/utils/src/utils/value_variants.py (near_miss, spelled), libs/utils/src/utils/text_encoding.py (bare_carriage_return_line)
# consumed_by: libs/ingestion/src/ingestion/ingestor.py, app/shared/file_check.py
# doc: .claude/knowledge/decision_ledger.md (D-0763, D-1289)
# @end_deps
"""
from __future__ import annotations

import csv
import io
import re
from itertools import islice
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from utils import text_encoding
from utils.value_variants import near_miss, spelled

LOOKED_AT = 50       # lines searched for the column names under title lines
HEAD_CHARS = 64 * 1024   # the most of a file that is read to see how it is laid out
SHOWN = 80           # the most characters of a cell or a header that a message writes out
PLACES = 3           # lines named for one column
SEPARATORS = {";": "semicolons", ",": "commas"}
# a number written with commas or dots between its digits, with or without a sign of comparison or a percent sign
_MARKED_NUMBER = re.compile(r"^\s*[<>]?=?\s*[+-]?\d+([.,]\d+)*\s*%?\s*$")
_NUMBER_TYPES = ("Int", "UInt", "Float", "Decimal")


def shown(text: str) -> str:
    """A cell or a header of a file as a message writes it: unusual characters written out, a long one cut, with its full length."""
    if len(text) <= SHOWN:
        return spelled(text)
    return f"{spelled(text[:SHOWN])}... ({len(text)} characters)"


def _rows(handle):
    reader = csv.reader(handle, delimiter="\t", quotechar='"')
    previous_end = 0
    for row in reader:
        start = previous_end + 1
        previous_end = reader.line_num
        yield start, row


def numbered_rows(path: Path):
    """(the line a row starts on, its fields) of every row of a tab-separated file, the header and the blank lines included; a blank line has no field. A quoted
    field may hold a newline, so a row can take several lines."""
    # WHY replace is safe: the whole file was already checked as strict UTF-8 before it is read; only field counts, line numbers, header texts and the
    # comparison of rows with rows of the same file leave here
    with open(path, newline="", encoding="utf-8", errors="replace") as handle:
        yield from _rows(handle)


def _head(path: Path) -> list:
    """The first lines of the file as (line, fields), from a bounded head of it; empty when they cannot be read (the refusal then keeps the reader's words)."""
    try:
        with open(path, newline="", encoding="utf-8", errors="replace") as handle:
            text = handle.read(HEAD_CHARS)
        rows = list(islice(_rows(io.StringIO(text, newline="")), LOOKED_AT + 1))
    except (OSError, csv.Error):
        return []
    if len(text) == HEAD_CHARS and len(rows) <= LOOKED_AT:
        rows = rows[:-1]          # the last one is cut off
    rows = rows[:LOOKED_AT]
    if rows and rows[0][1]:
        rows[0][1][0] = rows[0][1][0].removeprefix("\ufeff")
    return rows


def wanted_headers(schema: Mapping[str, Any]) -> List[str]:
    """The header the file must hold for each declared field: its `original_name`, else its slug."""
    return [(props or {}).get("original_name") or slug for slug, props in (schema.get("input_fields") or {}).items()]


def _differences(header: str, wanted: str) -> str:
    """What differs between a header of the file and the wanted one, when they are nearly the same (`near_miss`)."""
    found = []
    for end, strip in (("start", str.lstrip), ("end", str.rstrip)):
        extra = len(header) - len(strip(header))
        if extra != len(wanted) - len(strip(wanted)):
            found.append(f"spaces at the {end}" if extra > 1 else f"a space at the {end}" if extra else f"no space at the {end}")
    held, asked = ([len(run) for run in re.findall(" +", v.strip())] for v in (header, wanted))
    if len(held) == len(asked) and held != asked:
        have, want = next((a, b) for a, b in zip(held, asked) if a != b)
        found.append(f"the number of spaces between two words ({have} in the file, {want} in the wanted name)")
    if spelled(header) != header:
        found.append("a character that cannot be seen or is unusual, written out between < and >")
    plain = [" ".join(v.split()) for v in (header, wanted)]
    if plain[0] != plain[1] and plain[0].casefold() == plain[1].casefold():
        found.append("capital letters")
    return " and ".join(found) or "characters that cannot be seen"


def header_hints(absent: List[str], available: List[str], wanted: List[str]) -> str:
    """For each wanted header that the file lacks, the header of the file that is nearly it, as it stands in the file, and what differs; "" when there is none.
    A header of the file that is another wanted header is never offered."""
    sentences = [f" The file has the header '{shown(header)}' for the wanted '{shown(name)}': it differs by {_differences(header, name)}."
                 for name in absent for header in available if header not in wanted and near_miss(header, name)]
    return "".join(sentences)


def _holds_all(cells: List[str], wanted: List[str]) -> bool:
    return all(any(cell == name or near_miss(cell, name) for cell in cells) for name in wanted)


def _holds_any(cells: List[str], wanted: List[str]) -> bool:
    return any(cell == name or near_miss(cell, name) for cell in cells for name in wanted)


def separator_of(path: Path, wanted: List[str]) -> Optional[str]:
    """"semicolons" or "commas" when cutting the first line of the file at that character gives all the wanted headers, else None."""
    rows = _head(path)
    if len(wanted) < 2 or not rows:
        return None          # one name among the pieces of a line says too little: "MIC, value" may be the header of one column
    if any(sum(1 for cell in cells if cell) > 1 for _, cells in rows):
        return None          # tabs cut a line into columns, so it may be a tab-separated file: the header can stand below a line that lists the names
    filled = [cell for cell in rows[0][1] if cell]
    if not filled:
        return None
    for mark, name in SEPARATORS.items():
        if mark in filled[0] and _holds_all([cell.strip('"') for cell in filled[0].split(mark)], wanted):
            return name
    return None


def _filled(cells: List[str]) -> int:
    return sum(1 for cell in cells if cell.strip())


def title_line_fault(path: Path, wanted: List[str]) -> Optional[int]:
    """The line on which all the column names stand when the lines above it cannot be the table, else None."""
    rows = _head(path)
    if not wanted or not rows or _holds_any(rows[0][1], wanted):
        return None          # the first line is the header line (perhaps a wrong one): no title lines
    for at, (line, cells) in enumerate(rows[1:], start=1):
        if all(name in cells for name in wanted):
            # WHY: a line of data may hold the words of the names. The lines above cannot be the table when the line of the names has several filled cells and
            # none of them has more than one: the first line would else be the header of a table of several columns. Otherwise it is not sure: no hint.
            return line if _filled(cells) > 1 and all(_filled(above) <= 1 for _, above in rows[:at]) else None
    return None


def layout_fault(path: Path, wanted: List[str]) -> Optional[tuple[str, str]]:
    """(why the wanted headers are not found, the way out) when the file is laid out in another way than the app reads: another separator, or lines above the
    column names. None when the header line is simply wrong."""
    separator = separator_of(path, wanted)
    if separator:
        return (f"its fields are separated by {separator}, not by tabs, so the column names are not found",
                "Save the file as tab-separated text (.tsv) and upload it again; the app does not convert files.")
    line = title_line_fault(path, wanted)
    if line:
        return (f"the column names stand in line {line}, below other lines",
                f"Look at the lines above line {line}: the column names must be the first line of the file. Correct the file and upload it again.")
    return None


def value_places(path: Path, values: Mapping[str, List[str]], headers: Mapping[str, str], strips: Mapping[str, bool]) -> str:
    """Where the refused values stand, as " In the file: line 3, column 'x': '0,5'; ..." ("" when none is found). `values` is {slug: the refused values}, `headers`
    {slug: header in the file}, `strips` {slug: the field strips its text}. The first line of each value is named, at most `PLACES` for a column."""
    waiting = {slug: list(dict.fromkeys(found))[:PLACES] for slug, found in values.items()}
    places: Dict[str, list] = {slug: [] for slug in waiting}
    columns: Dict[str, int] = {}
    try:
        for index, (line, cells) in enumerate(numbered_rows(path)):
            if index == 0:
                names = [cell.removeprefix("\ufeff") for cell in cells]
                columns = {slug: names.index(headers[slug]) for slug in waiting if headers[slug] in names}
                continue
            for slug, at in columns.items():
                if not waiting[slug] or at >= len(cells):
                    continue
                text = cells[at].strip() if strips[slug] else cells[at]
                if text in waiting[slug]:
                    waiting[slug].remove(text)
                    cell = f"'{shown(text)}'" if text else "an empty cell"
                    places[slug].append(f"line {line}, column '{shown(headers[slug])}': {cell}")
            if not any(waiting[slug] for slug in columns):
                break
    except (OSError, csv.Error):
        return ""
    found = [place for slug in places for place in places[slug]]
    return f" In the file: {'; '.join(found)}." if found else ""


def decimal_comma_hint(values: Mapping[str, List[str]], types: Mapping[str, str]) -> str:
    """The sentence about the decimal mark when a refused value of a number column is written with a comma (D-1289), else "". A comma may be meant as the mark of
    thousands, so the sentence never leads to writing a dot in its place."""
    if any("," in value and _MARKED_NUMBER.match(value) for slug, found in values.items() if types[slug].startswith(_NUMBER_TYPES) for value in found):
        return " The comma is what cannot be read: HOME reads a dot as the decimal mark, so a thousand is written 1024, without any mark."
    return ""


def line_end_fault(path: Path) -> Optional[tuple[str, str]]:
    """(what, way out) when a file with usual line ends also holds a carriage return on its own, else None."""
    try:
        line = text_encoding.bare_carriage_return_line(path)
    except OSError:
        return None
    if line is None:
        return None
    return (f" The line ends of the file are mixed: line {line} holds a carriage return on its own, which is not read as the other line ends are.",
            "Give every line of the file the same usual line end and upload it again.")
