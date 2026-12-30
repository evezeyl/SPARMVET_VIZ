"""The header and the first lines of a file, as they were read with a named encoding, shown to the user before a download (item 520): only the user can judge whether
the text is right. Every TEST_LAB tool that reads a file uses this one box. Cells are text on the page (htmltools escapes them), so a file from somebody else can put
nothing active there.

# @deps
# provides: function:box, function:from_file, function:has_rows, constant:CUT, constant:CUT_SIGN, constant:COLUMNS
# consumes: libs/test_lab/src/test_lab/reading.py (first_lines, spell), app/testlab/words.py
# consumed_by: app/testlab/screen.py, app/handlers/test_lab_handlers.py
# doc: .claude/design/spaces/TEST_LAB.md (section 4.2)
# @end_deps
"""
from __future__ import annotations

from typing import Sequence

from shiny import ui

from app.testlab import words

LINES = 5          # PROVISIONAL
COLUMNS = 20       # columns that are shown (PROVISIONAL)
CUT = 60           # characters of a cell that are shown (PROVISIONAL)
CUT_SIGN = "... (cut)"


def has_rows(rows: Sequence[Sequence[str]]) -> bool:
    return any(cell != "" for row in rows for cell in row)


def box(file: str, headers: Sequence[str], rows: Sequence[Sequence[str]], *, encoding: str = "", separator: str = "", open_: bool = False, rows_exist=None, excel: bool = False):
    """The foldable box of one table, and above it the warning when it has a header and no rows. `encoding` and `separator` are the words shown ("" for an Excel file);
    `rows_exist` says whether the file has a row at all, when `rows` holds only its first ones."""
    from test_lab.reading import spell
    spelled = False

    def shown(cell: str) -> str:
        nonlocal spelled
        cut = cell[:CUT]
        text = spell(cut)
        spelled = spelled or text != cut
        return text + (CUT_SIGN if len(cell) > CUT else "")

    first = list(rows)[:LINES]
    columns = max([len(headers), *map(len, first)])
    head = ui.tags.thead(ui.tags.tr(*[ui.tags.th(shown(h)) for h in headers[:COLUMNS]]))
    body = ui.tags.tbody(*[ui.tags.tr(*[ui.tags.td(shown(c)) for c in row[:COLUMNS]]) for row in first])
    inside = [ui.tags.summary(words.first_lines_title(file, LINES, encoding, separator)),
              ui.div(words.FIRST_LINES_HELP, class_="spv-tl-note"),
              ui.div(ui.tags.table(head, body, class_="spv-tl-table spv-tl-first"), class_="spv-tl-tablewrap")]
    if columns > COLUMNS:
        inside.append(ui.div(words.first_columns(COLUMNS, columns), class_="spv-tl-note"))
    if spelled:
        inside.append(ui.div(words.FIRST_LINES_SPELLED, class_="spv-tl-note"))
    parts = []
    if not (has_rows(rows) if rows_exist is None else rows_exist):
        parts.append(ui.div(words.no_rows(file, excel=excel), class_="spv-tl-bad", role="alert"))
    parts.append(ui.tags.details(*inside, class_="spv-tl-details", open="open" if open_ else None))
    return ui.div(*parts)


def from_file(path, file: str, encoding: str, separator: str, open_: bool = False, proposed: bool = False):
    """The box of a text file read now with `encoding` and `separator`; when it cannot be read so, the reason in place of the lines."""
    from test_lab import reading
    label = words.encoding_label(encoding) + (words.PROPOSED_NOT_CHOSEN if proposed else "")
    try:
        headers, rows, rows_exist = reading.first_lines(path, encoding, separator, LINES, file=file)
    except (reading.ReadRefused, OSError) as error:
        return ui.div(words.first_lines_failed(file, getattr(error, "message", None) or type(error).__name__), class_="spv-tl-note")
    return box(file, headers, rows, encoding=label, separator=reading.SEPARATORS[separator], open_=open_, rows_exist=rows_exist)
