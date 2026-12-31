"""The ONE form of the change tables of TEST_LAB (D-1179; design round4 section 5.5): `changes.tsv` and `id_changes.tsv`.

The cleaning assistant (`test_lab.assistant`) and the id restore of the anonymiser (`test_lab.anonymiser`) both write their change tables through this module, so
the two tables have one set of columns, one way to quote a cell and one way to spell invisible characters.

Consumed by: `test_lab.assistant`, `test_lab.anonymiser`. If deleted: neither can write its change tables.
"""
# @deps
# provides: constant:CHANGE_COLUMNS, constant:ID_CHANGE_COLUMNS, function:tsv_line, function:tsv_bytes, function:change_row, function:id_change_row
# consumes: utils.value_variants (spelled), standard library
# consumed_by: libs/test_lab/src/test_lab/assistant.py, libs/test_lab/src/test_lab/anonymiser.py, libs/test_lab/tests/test_change_tables.py
# doc: .claude/design/studies/testlab_2026-12/round4/design.md#5
# @end_deps
from __future__ import annotations

from typing import Iterable, Sequence

from utils import value_variants as vv

CHANGE_COLUMNS = ("file", "line", "line_in_copy", "column_number", "column", "before", "after", "before_spelled", "after_spelled", "rule", "by", "decision")
ID_CHANGE_COLUMNS = ("file", "column", "id_before", "id_after", "id_before_spelled", "id_after_spelled", "lines")


def tsv_line(cells: Sequence[str]) -> str:
    """One line of a written TSV (without its line end): a quote only around a cell holding a tab, a quote or a line break; a quote inside is doubled."""
    return "\t".join('"' + c.replace('"', '""') + '"' if any(ch in c for ch in ('\t', '"', "\n", "\r")) else c for c in cells)


def header_text(names: Sequence[str]) -> str:
    """The header line of a data copy. A table of ONE column whose name holds a comma, a semicolon, a vertical bar or a space has that name in double quotes: Dummy data
    and Anonymise take a quoted name as one column, and would otherwise refuse the copy (`utils.read_note.require_columns`, D-0050). A table of more columns is written as
    it is: quoting there would tell those tools that a sign belongs to a name, which only the user knows."""
    if len(names) == 1 and '"' not in names[0] and any(sign in names[0] for sign in ",;| "):
        return f'"{names[0]}"'
    return tsv_line(names)


def tsv_bytes(header: Sequence[str], rows: Iterable[Sequence[str]]) -> bytes:
    """A whole TSV as bytes: UTF-8, LF, no byte-order mark."""
    return "".join(line + "\n" for line in [header_text(header), *(tsv_line(r) for r in rows)]).encode("utf-8")


def change_row(file: str, line: int, line_in_copy: str, column_number: str, column: str, before: str, after: str, rule: str, by: str, decision: str) -> list[str]:
    """One row of `changes.tsv`, in the order of `CHANGE_COLUMNS`. `column_number` is 1-based, empty for a removed row; `by` is automatic, user or reader."""
    return [file, str(line), line_in_copy, column_number, column, before, after, vv.spelled(before), vv.spelled(after), rule, by, decision]


def id_change_row(file: str, column: str, id_before: str, id_after: str, lines: Iterable[int]) -> list[str]:
    """One row of `id_changes.tsv`, in the order of `ID_CHANGE_COLUMNS`."""
    return [file, column, id_before, id_after, vv.spelled(id_before), vv.spelled(id_after), ",".join(str(n) for n in sorted(lines))]
