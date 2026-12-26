"""How a screen shows the explanation of a column (items 645, 649): one renderer for every user space (D-1014).

The words come from `utils.column_notes`. A column name that has an explanation can be focused and carries the lines in `data-column-note`;
`app/src/www/column_notes.js` shows them in one box on hover and on focus. A column without an explanation is its plain name."""

# @deps
# provides: function:header, function:header_html, function:under, function:grid_map
# consumes: —
# consumed_by: app/handlers/home_theater.py, app/handlers/filter_and_audit_handlers.py, app/blueprint/screen.py
# @end_deps

import html
import json
from typing import Any, Mapping, Sequence

from shiny import ui

NOTE_CLASS = "spv-colnote"


def header(column: str, lines: Sequence[str]) -> Any:
    """The column name as a table header shows it."""
    if not lines:
        return column
    return ui.span(column, tabindex="0", class_=NOTE_CLASS, data_column_note="\n".join(lines))


def header_html(column: str, lines: Sequence[str]) -> str:
    """`header` for a table that is built as a text of HTML."""
    if not lines:
        return html.escape(column)
    note = html.escape("\n".join(lines), quote=True)
    return f'<span tabindex="0" class="{NOTE_CLASS}" data-column-note="{note}">{html.escape(column)}</span>'


def under(lines: Sequence[str]) -> Any:
    """The lines of the chosen column, as text under the control that chooses it."""
    return ui.tags.small(*[ui.div(line) for line in lines], class_="text-muted d-block spv-text-meta")


def grid_map(output_id: str, notes: Mapping[str, Sequence[str]]) -> Any:
    """For a data grid, whose headers the server does not write: the explanations by column name, read by the page script."""
    held = {column: "\n".join(lines) for column, lines in notes.items() if lines}
    return ui.div(class_="d-none", data_column_notes_for=output_id, data_column_notes=json.dumps(held))
