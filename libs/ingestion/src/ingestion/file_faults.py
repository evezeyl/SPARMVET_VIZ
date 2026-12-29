"""Words that say where the fault of a refused data file is (D-0763: the FILE is refused, and the report says what to correct in it).

Nothing here accepts or refuses a file: the reader does (`ingestion.ingestor`, `ingestion.declared`). These functions are asked only after a refusal, so that a good
file is never read a second time. One place for each rule: the upload check of HOME and the data check at the opening of a recipe both read through `ingestor`.

Consumed by: `ingestion.ingestor` (the refusals), `app/shared/file_check.py` (the separator of a `.csv`). If deleted: a refused file is told in the reader's words
alone, which point elsewhere for a wrong header, title lines, another separator or mixed line ends.

# @deps
# provides: function:numbered_rows, function:wanted_headers, function:header_hints, function:title_line_fault, function:separator_of, function:layout_fault, function:value_places, function:decimal_comma_hint, function:line_end_fault
# consumes: libs/utils/src/utils/value_variants.py (near_miss, spelled), libs/utils/src/utils/text_encoding.py (bare_carriage_return_line)
# consumed_by: libs/ingestion/src/ingestion/ingestor.py, app/shared/file_check.py
# doc: .claude/knowledge/decision_ledger.md (D-0763, D-1289)
# @end_deps
"""
from __future__ import annotations

import csv
import re
from itertools import islice
from pathlib import Path
from typing import Any, Dict, List, Mapping, Optional

from utils import text_encoding
from utils.value_variants import near_miss, spelled

LOOKED_AT = 50       # lines searched for the column names under title lines
PLACES = 3           # lines named for one column
SEPARATORS = {";": "semicolons", ",": "commas"}
# a number written with a comma, with or without a sign of comparison or a percent sign
_COMMA_NUMBER = re.compile(r"^\s*[<>]?=?\s*[+-]?\d+(\.\d+)?,\d+\s*%?\s*$")
_NUMBER_TYPES = ("Int", "UInt", "Float", "Decimal")


def numbered_rows(path: Path):
    """(the line a row starts on, its fields) of every row of a tab-separated file, the header and the blank lines included; a blank line has no field. A quoted
    field may hold a newline, so a row can take several lines."""
    # WHY replace is safe: the whole file was already checked as strict UTF-8 before it is read; only field counts, line numbers, header texts and the
    # comparison of rows with rows of the same file leave here
    with open(path, newline="", encoding="utf-8", errors="replace") as handle:
        reader = csv.reader(handle, delimiter="\t", quotechar='"')
        previous_end = 0
        for row in reader:
            start = previous_end + 1
            previous_end = reader.line_num
            yield start, row


def _head(path: Path) -> list:
    """The first lines of the file as (line, fields); empty when they cannot be read (the refusal then keeps the reader's words)."""
    try:
        rows = list(islice(numbered_rows(path), LOOKED_AT))
    except (OSError, csv.Error):
        return []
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
    if "  " in header.strip() and "  " not in wanted:
        found.append("doubled spaces")
    if spelled(header) != header:
        found.append("a character that cannot be seen or is unusual, written out between < and >")
    plain = [" ".join(v.split()) for v in (header, wanted)]
    if plain[0] != plain[1] and plain[0].casefold() == plain[1].casefold():
        found.append("capital letters")
    return " and ".join(found) or "characters that cannot be seen"


def header_hints(absent: List[str], available: List[str], wanted: List[str]) -> str:
    """For each wanted header that the file lacks, the header of the file that is nearly it, as it stands in the file, and what differs; "" when there is none.
    A header of the file that is another wanted header is never offered."""
    sentences = [f" The file has the header '{spelled(header)}' for the wanted '{name}': it differs by {_differences(header, name)}."
                 for name in absent for header in available if header not in wanted and near_miss(header, name)]
    return "".join(sentences)


def _holds_all(cells: List[str], wanted: List[str]) -> bool:
    return all(any(cell == name or near_miss(cell, name) for cell in cells) for name in wanted)


def _holds_any(cells: List[str], wanted: List[str]) -> bool:
    return any(cell == name or near_miss(cell, name) for cell in cells for name in wanted)


def separator_of(path: Path, wanted: List[str]) -> Optional[str]:
    """"semicolons" or "commas" when the first line of the file holds all the wanted headers once it is cut at that character, else None."""
    rows = _head(path)
    if not wanted or not rows:
        return None
    line = "\t".join(rows[0][1])
    for mark, name in SEPARATORS.items():
        if mark in line and _holds_all([cell.strip('"') for cell in line.split(mark)], wanted):
            return name
    return None


def title_line_fault(path: Path, wanted: List[str]) -> Optional[int]:
    """The line on which the column names stand when lines above them hold none of them, else None."""
    rows = _head(path)
    if not wanted or not rows or _holds_any(rows[0][1], wanted):
        return None          # the first line is the header line (perhaps a wrong one): no title lines
    return next((line for line, cells in rows[1:] if all(name in cells for name in wanted)), None)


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
                f"Remove the lines above line {line}, so that the column names are the first line, and upload the file again.")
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
                    places[slug].append(f"line {line}, column '{headers[slug]}': {repr(text) if text else 'an empty cell'}")
            if not any(waiting[slug] for slug in columns):
                break
    except (OSError, csv.Error):
        return ""
    found = [place for slug in places for place in places[slug]]
    return f" In the file: {'; '.join(found)}." if found else ""


def decimal_comma_hint(values: Mapping[str, List[str]], types: Mapping[str, str]) -> str:
    """The sentence about the decimal mark when a refused value of a number column is written with a comma (D-1289), else ""."""
    if any(_COMMA_NUMBER.match(value) for slug, found in values.items() if types[slug].startswith(_NUMBER_TYPES) for value in found):
        return " HOME reads a dot as the decimal mark, not a comma."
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
