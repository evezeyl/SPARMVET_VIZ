"""The INDEPENDENT applier of TL5b's proof "no silent change" (design round4 section 13, first row of the table; TL5b row of section 14).

Written FIRST, before the writer of `test_lab.assistant`, from the FORMAT of the outputs only:

- `decisions.yaml` lists the inputs: `table` (the label used in `changes.tsv`), `file` (the name of the original file), `kind` ("text", "xlsx" or "xls"),
  `encoding` and `separator` ("tab", "comma", "semicolon") of a text file, `sheet` of a workbook table, `copy` (the file name of the corrected copy).
- `changes.tsv` (tab-separated, UTF-8, a quote around a cell that holds a tab, a quote or a line break; a quote doubled inside) has the columns
  `file, line, line_in_copy, column_number, column, before, after, before_spelled, after_spelled, rule, by, decision`, one row for each step that
  changed a cell or removed a row, in the order the steps were made for each line. `column_number` is 1-based; empty for a removed row. `by` is
  "reader" (an Excel cell written as text by the reader: already in the cells the reader gives), "automatic" or "user".
- A copy is UTF-8, LF, no byte-order mark, tab-separated, a quote only around a cell holding a tab, a quote or a line break.

What it does: decode each text original STRICTLY in its named encoding (a leading byte-order mark is dropped), split it into rows with the quote
rules of HOME's reader (`csv`, a quote opens a quoted cell) keeping the line each row STARTS on; for a workbook, take the text cells of the reader
(`test_lab.reading.read_workbook`, never `test_lab.cleaning` or `test_lab.assistant`); apply every row of `changes.tsv` of that table (a cell row
must find `before` in its cell, a reader row must find `after`, a removed row must find `before` as its cells joined by tabs); drop the removed rows;
the first row left is the header; write the copy; and check `line_in_copy`. It never imports the cleaning or the assistant.
"""
from __future__ import annotations

import csv
import io
import re
from pathlib import Path

import yaml

SEPARATOR = {"tab": "\t", "comma": ",", "semicolon": ";"}
BREAK = re.compile(r"\r\n|\r|\n")
BOM = chr(0xFEFF)


class Mismatch(AssertionError):
    pass


def _rows_of_text(text: str, separator: str) -> list[tuple[int, list[str]]]:
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=separator, quotechar='"', strict=True)
    out, end = [], 0
    for row in reader:
        out.append((end + 1, list(row)))
        end = reader.line_num
    return out


def _rows_of_workbook(path: Path, sheet: str) -> list[tuple[int, list[str]]]:
    from test_lab.reading import read_workbook          # the reader of TL4, not the cleaning: the cells as read
    (table,) = [t for t in read_workbook(path, sheets=[sheet]).tables]
    return [(table.header_line, list(table.headers))] + [(line, list(row)) for line, row in zip(table.lines, table.rows)]


def _cell_text(cell: str) -> str:
    if any(ch in cell for ch in ("\t", '"', "\n", "\r")):
        return '"' + cell.replace('"', '""') + '"'
    return cell


def _read_changes(out_dir: Path) -> list[dict]:
    with open(out_dir / "changes.tsv", encoding="utf-8", newline="") as handle:
        return list(csv.DictReader(handle, delimiter="\t"))


def apply(out_dir: Path, originals: dict[str, Path]) -> dict[str, bytes]:
    """The copies made by applying `changes.tsv` to the originals (`originals`: file name -> path). Raises Mismatch at the first row that does not fit."""
    out_dir = Path(out_dir)
    text = (out_dir / "decisions.yaml").read_text(encoding="utf-8")
    record = yaml.safe_load(text)
    changes = _read_changes(out_dir)
    copies: dict[str, bytes] = {}
    for inp in record["inputs"]:
        path = originals[inp["file"]]
        if inp["kind"] == "text":
            decoded = path.read_bytes().decode(inp["encoding"])          # strict: a byte that does not decode raises
            if decoded.startswith(BOM):
                decoded = decoded[1:]
            rows = _rows_of_text(decoded, SEPARATOR[inp["separator"]])
        else:
            rows = _rows_of_workbook(path, inp["sheet"])
        by_line = {line: cells for line, cells in rows}
        if len(by_line) != len(rows):
            raise Mismatch(f"{inp['table']}: two rows start on one line")
        removed: set[int] = set()
        mine = [c for c in changes if c["file"] == inp["table"]]
        for c in mine:
            line = int(c["line"])
            if line not in by_line:
                raise Mismatch(f"{inp['table']}: no row starts on line {line}: {c}")
            cells = by_line[line]
            if c["column_number"] == "":
                if line in removed:
                    raise Mismatch(f"{inp['table']}: line {line} removed twice")
                if "\t".join(cells) != c["before"]:
                    raise Mismatch(f"{inp['table']}: removed line {line} holds {cells!r}, the table says {c['before']!r}")
                removed.add(line)
                continue
            if line in removed:
                raise Mismatch(f"{inp['table']}: a change on line {line} after it was removed")
            col = int(c["column_number"]) - 1
            if col >= len(cells):
                raise Mismatch(f"{inp['table']}: line {line} has no column {col + 1}")
            if c["by"] == "reader":
                if cells[col] != c["after"]:
                    raise Mismatch(f"{inp['table']}: line {line} column {col + 1} holds {cells[col]!r}, the reader wrote {c['after']!r}")
                continue
            if cells[col] != c["before"]:
                raise Mismatch(f"{inp['table']}: line {line} column {col + 1} holds {cells[col]!r}, the table says before {c['before']!r}")
            cells[col] = c["after"]
        kept = [(line, cells) for line, cells in rows if line not in removed]
        if not kept:
            raise Mismatch(f"{inp['table']}: no header is left")
        lines_in_copy: dict[int, int] = {}
        out, at = [], 1
        for line, cells in kept:
            written = "\t".join(_cell_text(c) for c in cells)
            lines_in_copy[line] = at
            at += 1 + len(BREAK.findall(written))
            out.append(written + "\n")
        for c in mine:
            line = int(c["line"])
            want = "" if line in removed else str(lines_in_copy[line])
            if c["line_in_copy"] != want:
                raise Mismatch(f"{inp['table']}: line {line} is line {want or '(removed)'} of the copy, the table says {c['line_in_copy']!r}")
        copies[inp["copy"]] = "".join(out).encode("utf-8")
    return copies
