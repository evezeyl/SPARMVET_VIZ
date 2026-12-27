"""HOME: "Show these rows" under a figure (D-1854, slice C). The rows that a line under the figure names are shown in the data preview of the shown table, with all its columns.

It only looks: nothing is stored, nothing is exported and nothing is a filter (D-0327). The view ends by its button, or as soon as what it was made from changes (`rows_key`: recipe, data,
session, mode, plot, place shown, data choice, audit steps, trial). The words are PROVISIONAL.

# @deps
# provides: function:define_plot_rows_server, function:offered, function:show_rows_button, function:shown_rows_now, class:ShownRows, constant:SHOW_ROWS_IN_EXPLORATION
# consumes: app/modules/removal_facts.py (plot_filtered), app/shared/plot_rows_line.py (Line)
# consumed_by: app/handlers/home_theater.py
# doc: .claude/design/spaces/HOME.md section 12
# @end_deps
"""
from __future__ import annotations

import json
import logging
from dataclasses import dataclass
from typing import Any, Callable, Optional

from shiny import reactive, render, ui

from app.modules.removal_facts import plot_filtered

logger = logging.getLogger(__name__)

SHOW_ROWS_IN_EXPLORATION = False      # the one switch for the mode: question 150.1 is open; today Audit mode only
CLICK = "show_rows_click"
BUTTON = "Show these rows"
BACK = "Show the whole table"
CANNOT = "These rows cannot be shown: the table of the figure does not give the same number of rows as the figure was drawn from."


@dataclass(frozen=True)
class ShownRows:
    """The rows asked for: `key` is what they were made from, `rows` the table of them, `total` the rows of the table of the figure, `line` the sentence under the figure."""
    key: tuple
    rows: Any
    total: int
    line: str


def offered(in_audit: bool) -> bool:
    return in_audit or SHOW_ROWS_IN_EXPLORATION


def shown_rows_now(shown_rows: Any, rows_key: Callable[[], Optional[tuple]]) -> Optional[ShownRows]:
    """The rows asked for, only while what they were made from is still what is on the screen: a view that is out of date is never shown."""
    record = shown_rows.get()
    if record is None or record.key != rows_key():
        return None
    return record


def show_rows_button(recipe_and_session: list, plot_id: str, index: int):
    """The button beside the line number `index` of the lines about rows not drawn of the plot `plot_id`; the click carries the recipe and session it was drawn for."""
    value = json.dumps([*recipe_and_session, plot_id, index])
    return ui.tags.button(BUTTON, type="button", class_="btn btn-sm btn-outline-secondary ms-2 spv-show-rows",
                          onclick=f"Shiny.setInputValue('{CLICK}', {value}, {{priority: 'event'}})")


def define_plot_rows_server(input, output, session, *, shown_rows: Any, rows_key: Callable[[], Optional[tuple]], figures: dict, click_is_open: Callable[[list, str], bool],
                            notify: Callable, in_audit: Callable[[], bool]) -> None:
    """`figures`: plot id -> (the calc of the picture, the calc of the figure before it is drawn), filled by HOME for each plot."""

    @reactive.Effect
    def _close_when_changed():
        key = rows_key()
        with reactive.isolate():
            record = shown_rows.get()
        if record is not None and record.key != key:
            shown_rows.set(None)

    @reactive.Effect
    @reactive.event(lambda: input[CLICK](), ignore_init=True)
    def _show():
        recipe, session_id, plot_id, index = input[CLICK]()
        if not offered(in_audit()) or plot_id not in figures or not click_is_open([recipe, session_id], plot_id):
            return
        picture_of, built_of = figures[plot_id]
        picture, built = picture_of(), built_of()
        key = rows_key()
        if key is None or built is None or built.table is None or not 0 <= index < len(picture.not_drawn) or not picture.not_drawn[index].rows:
            notify(CANNOT, type="warning", duration=12)
            return
        line = picture.not_drawn[index]
        try:
            table = plot_filtered(built.table, (built.spec or {}).get("filters") or []).collect()
            if table.height != len(picture.figure.data):
                notify(CANNOT, type="warning", duration=12)
                return
            rows = table[list(line.rows)]
        except Exception:      # noqa: BLE001 - told: a view of rows never costs the screen
            logger.warning("the rows under a figure could not be shown", exc_info=True)
            notify("These rows cannot be shown: the table could not be read.", type="warning", duration=12)
            return
        shown_rows.set(ShownRows(key, rows, table.height, line.text))

    @reactive.Effect
    @reactive.event(input.show_rows_back)
    def _back():
        shown_rows.set(None)

    @output
    @render.ui
    def shown_rows_ui():
        """The line that says that only the named rows are shown, and the way back."""
        record = shown_rows_now(shown_rows, rows_key)
        if record is None:
            return ui.div()
        number = record.rows.height
        said = (f"Only {number} of the {record.total} rows of the table of this figure {'is' if number == 1 else 'are'} shown, with all columns: "
                f"the rows of this line under the figure: \"{record.line}\"")
        return ui.div(ui.tags.span(said, class_="me-2"), ui.input_action_button("show_rows_back", BACK, class_="btn-sm"), class_="spv-figure-notes spv-shown-rows", role="status")
