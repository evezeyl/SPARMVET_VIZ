"""HOME: "Show these rows" under a figure (D-1854, slice C). The rows that a line under the figure names are shown in the data preview of the shown table, with all its columns.

"Show these rows" only looks: nothing is stored, nothing is exported and nothing is a filter (D-0327).

Beside it, "Prepare a step that removes these rows" (slice D): it shows the table the figure reads and puts the condition "has a value" in the step being built, as "+ Add" would. For a figure refused for 0, a negative or an infinite value the condition is on the values (D-1859). It tries, adds and
removes nothing: Try, the reason and "Confirm and add" stay the user's. A prepared condition is taken away when the recipe, the data, the session or the audit steps change (`prepared_stamp`). The view ends by its button, or as soon as what it was made from changes (`rows_key`: recipe, data,
session, mode, plot, place shown, data choice, audit steps, trial). The words are PROVISIONAL.

# @deps
# provides: function:define_plot_rows_server, function:rows_title, function:rows_note, function:offered, function:show_rows_button, function:shown_rows_now, class:ShownRows, constant:SHOW_ROWS_IN_EXPLORATION, function:define_prepare_removal_server, function:prepare_buttons, function:why_no_step
# consumes: app/modules/view_badge.py (PREVIEW_ROW_LIMIT, row_count_note), app/modules/removal_facts.py (plot_filtered), app/shared/plot_rows_line.py (Line), app/modules/prepare_removal.py (removable_columns, step_condition), app/modules/recipe_open.py (RECIPE_CANNOT_OPEN), app/modules/audit_try.py (request_to_show), app/modules/step_reach.py, app/modules/t3_audit_engine.py (staged_filter_row, describe_filter)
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

from app.modules import step_reach
from app.modules.audit_shown import request_to_show
from app.modules.prepare_removal import removable_columns, step_condition
from app.modules.recipe_open import RECIPE_CANNOT_OPEN
from app.modules.removal_facts import plot_filtered
from app.modules.t3_audit_engine import describe_filter, staged_filter_row
from app.modules.view_badge import PREVIEW_ROW_LIMIT, row_count_note
from app.shared.plot_rows_line import show_rows_words
from utils.filter_values import HAS_VALUE
from utils.na_choice import na_of

logger = logging.getLogger(__name__)

SHOW_ROWS_IN_EXPLORATION = False      # the one switch for the mode: question 150.1 is open; today Audit mode only
CLICK = "show_rows_click"
BUTTON = show_rows_words(False)
BUTTON_ONE = show_rows_words(True)
BACK = "Show the whole table"
CANNOT = "These rows cannot be shown: the table of the figure does not give the same number of rows as the figure was drawn from."


PREPARE_CLICK = "prepare_removal_click"
PREPARE = "Prepare a step that removes these rows"                                   # PROVISIONAL words, as the next ones
PREPARE_ONE = "Prepare a step that removes this row"
PREPARE_OF = "Prepare a step that removes the rows with no value in {column}"
PREPARE_OF_ONE = "Prepare a step that removes the row with no value in {column}"
NOT_PREPARED = {
    "trial": "A step is being tried. Add it or discard it first. Nothing was prepared.",
    "building": "A condition is already being built in the Filters panel. Try it or remove it first. Nothing was prepared.",
    "places": "Other places are chosen in \"Path of the data\". Clear that choice first. Nothing was prepared.",
    "reach": "\"This step reaches\" is set to another plot. Change it first. Nothing was prepared.",
    "gone": "This step cannot be prepared now: the table of the figure has changed or cannot be read. Nothing was prepared.",
}
_NO_STEP = "No step is prepared here: "
WHY_NO_STEP = {      # beside "Show these rows", where the button is not (D-1799: never missing without a word); PROVISIONAL words. The fields are filled by `why_no_step`
    "broken": _NO_STEP + "the figure has a gap at {these}, and removing {them} would close it.",
    "axis": _NO_STEP + "the app knows no condition for the values this axis can show. Write the step in the Filters panel, or change the recipe.",
    "layer": _NO_STEP + "another layer draws {these}.",
    "polygon": _NO_STEP + "each row is a corner of a polygon, and without {these} the shape can be another one.",
    "reasons": _NO_STEP + "there is more than one reason why {these} {are} not drawn.",
    "more": _NO_STEP + "the step would remove more rows than are counted here.",
    "partly": _NO_STEP + "the figure still draws part of {these}.",
    "shape": _NO_STEP + "this line is about a shape calculated from several rows.",
    "colour": _NO_STEP + "the recipe can be changed to draw {these}, so nothing has to be removed from the data.",
    "panel": _NO_STEP + "the panel of {these} has nothing to draw.",
    "other": _NO_STEP + "the app cannot tell why {these} {are} not drawn.",
    "value": _NO_STEP + "{these} {are} not missing a value.",
    "unknown": _NO_STEP + "the app cannot tell which rows it would remove.",
    "trial": "No step is prepared while a step is being tried.",
}


def why_no_step(why: str, one: bool = False) -> str:
    """The sentence beside a line that has no button for a step; `one`: the line names one row."""
    words = {"these": "this row", "them": "it", "are": "is"} if one else {"these": "these rows", "them": "them", "are": "are"}
    return WHY_NO_STEP.get(why, WHY_NO_STEP["unknown"]).format(**words)


PREPARED = "Prepared: {condition}, at {place}. Nothing is removed yet: press Try to see what it removes."
UNPREPARED = "The prepared condition was taken away: the recipe, the data, the session or the audit steps changed. Prepare it again from the line under the figure."


@dataclass(frozen=True)
class ShownRows:
    """The rows asked for: `key` is what they were made from, `rows` the table of them, `total` the rows of the table of the figure, `line` the sentence under the figure,
    `figure` the name of the figure, `table_name` the name of the table it reads, `acts_on` the name of the table shown and `trial` whether the figure is a trial."""
    key: tuple
    rows: Any
    total: int
    line: str
    figure: str = ""
    table_name: str = ""
    acts_on: str = ""      # the table shown, on which the Filters panel and Try keep acting while the rows stand in its place
    trial: bool = False    # the rows are of the figure of the step being tried


def rows_title(record: ShownRows, all_rows: bool) -> str:
    """The title above the rows: it names them as the rows a figure does not draw, never as a table."""
    trial = " (TRIAL, not applied)" if record.trial else ""      # as the title of every table of a trial
    capped = "" if all_rows else f" (max. first {PREVIEW_ROW_LIMIT} rows)"
    return f"Data Preview: rows of {record.table_name} that the figure \"{record.figure}\" does not draw{trial}{capped}"


def rows_note(record: ShownRows, all_rows: bool) -> str:
    """The badge above the rows: their own count, as the grid holds it."""
    return f"Rows not drawn: {row_count_note(record.rows.height, all_rows)}"


def offered(in_audit: bool) -> bool:
    return in_audit or SHOW_ROWS_IN_EXPLORATION


def shown_rows_now(shown_rows: Any, rows_key: Callable[[], Optional[tuple]]) -> Optional[ShownRows]:
    """The rows asked for, only while what they were made from is still what is on the screen: a view that is out of date is never shown."""
    record = shown_rows.get()
    if record is None or record.key != rows_key():
        return None
    return record


def show_rows_button(recipe_and_session: list, plot_id: str, index: int, one: bool = False):
    """The button beside the line number `index` of the lines about rows not drawn of the plot `plot_id`; the click carries the recipe and session it was drawn for."""
    value = json.dumps([*recipe_and_session, plot_id, index])
    return ui.tags.button(BUTTON_ONE if one else BUTTON, type="button", class_="btn btn-sm btn-outline-secondary ms-2 spv-show-rows",
                          onclick=f"Shiny.setInputValue('{CLICK}', {value}, {{priority: 'event'}})")


def prepare_buttons(recipe_and_session: list, plot_id: str, index: int, columns: tuple, why: str, of_several: bool = False, one: bool = False) -> list:
    """One button for each column of the line that may be offered (`removable_columns`), or, when there is none, the line that says why. With one empty column in the line the words speak of
    "these rows" (`one`: the line names one row, "this row"); `of_several`: the line has more, so a button names its column."""
    if not columns:
        return [ui.tags.span(why_no_step(why, one), class_="ms-2 text-muted spv-no-prepare")]
    return [ui.tags.button((PREPARE_ONE if one else PREPARE) if not of_several else (PREPARE_OF_ONE if one else PREPARE_OF).format(column=column), type="button", class_="btn btn-sm btn-outline-secondary ms-2 spv-prepare-removal",
                           onclick=f"Shiny.setInputValue('{PREPARE_CLICK}', {json.dumps([*recipe_and_session, plot_id, index, column])}, {{priority: 'event'}})")
            for column in columns]


def define_prepare_removal_server(input, output, session, *, pending_filters: Any, shown_item: Any, trial_state: Any, in_audit: Callable[[], bool], figures: dict,
                                  click_is_open: Callable[[list, str], bool], notify: Callable, open_graph: Callable, lineage_calc: Callable, table_at: Callable[[str], Any],
                                  shown_place: Callable[[], Optional[str]], view_key: Callable[[], Any], stamp: Callable[[], Optional[tuple]], safe_input: Callable,
                                  place_name: Callable[[str], str]) -> Callable[[str, int], tuple]:
    """Registers the button. Returns `offer(plot_id, index)`: (the place, the columns that may be offered, why none is) for the line `index` of the plot; HOME draws from it.

    `table_at(place)`: the audited table at the place (None when it cannot be read). `stamp()`: what a prepared condition is true of (recipe, data, session, audit steps)."""
    wish = reactive.Value(None)      # (place, column, stamp): waits until the table of the place is the one shown

    def offer(plot_id: str, index: int) -> tuple:
        """(the place, the columns that may be offered, why none is)."""
        picture_of, built_of = figures[plot_id]
        picture, built = picture_of(), built_of()
        if built is None or built.table is None or not 0 <= index < len(picture.not_drawn):
            return None, (), "unknown"
        if not picture.not_drawn[index].can_remove:
            return None, (), picture.not_drawn[index].no_removal
        try:
            place = open_graph().plot_from(plot_id)
            at_place = table_at(place)
            drawn_from = plot_filtered(built.table, (built.spec or {}).get("filters") or []).collect()
            if at_place is None or drawn_from.height != len(picture.figure.data):
                return place, (), "unknown"
            return place, *removable_columns(picture.not_drawn[index], drawn_from, at_place)
        except Exception:      # noqa: BLE001 - no button, and the log has the reason: a figure never costs the screen
            logger.warning("whether rows under a figure can be removed could not be told", exc_info=True)
            return None, (), "unknown"

    @reactive.Effect
    @reactive.event(lambda: input[PREPARE_CLICK]())      # without ignore_init, as "Show these rows"
    def _prepare():
        recipe, session_id, plot_id, index, column = input[PREPARE_CLICK]()
        if not in_audit() or plot_id not in figures or not click_is_open([recipe, session_id], plot_id):
            return

        def refuse(why: str) -> None:
            notify(NOT_PREPARED[why], type="warning", duration=10)

        if trial_state.get() is not None:
            return refuse("trial")
        if pending_filters.get():
            return refuse("building")
        place, columns, _why = offer(plot_id, index)
        if column not in columns:
            return refuse("gone")
        chosen = step_reach.chosen_of(safe_input(input, "lineage_chosen", []))
        if chosen and set(chosen) != {place}:
            return refuse("places")
        try:
            graph = open_graph()
            reach = step_reach.effective_choice(graph, (place,), safe_input(input, "step_reach", step_reach.ALL))
            if step_reach.plot_of_choice(reach) not in (None, plot_id):
                return refuse("reach")
            lineage, _why = lineage_calc()
            outcome = None if lineage is None else request_to_show(place, [], graph, lineage)
        except RECIPE_CANNOT_OPEN:      # the recipe stopped opening since the button was drawn: the click is told, the session goes on
            return refuse("gone")
        if outcome is None or outcome.place != place:
            return refuse("gone")
        if shown_item.get() != place:
            shown_item.set(place)
        picture_of, built_of = figures[plot_id]
        line = picture_of().not_drawn[index]
        chosen_step = step_condition(line, column, plot_filtered(built_of().table, (built_of().spec or {}).get("filters") or []).collect())
        if chosen_step is None:
            return refuse("gone")
        wish.set((place, column, chosen_step, stamp()))

    @reactive.Effect(priority=-10)      # after the clearing of the conditions built on the table shown before (`filter_and_audit_handlers`), whatever order they were registered in
    def _stage():
        wanted = wish.get()
        if wanted is None:
            return
        place, column, (op, value, closed), true_of = wanted
        with reactive.isolate():
            wish.set(None)
            table = table_at(place) if in_audit() and shown_place() == place and stamp() == true_of else None
            if table is None:
                return notify(NOT_PREPARED["gone"], type="warning", duration=10)
            keep_empty = None if op == HAS_VALUE else True      # a condition on values keeps the rows with no value: they have their own line
            row = staged_filter_row(column, op, value, str(table.collect_schema()[column]), keep_empty, closed=closed, view=view_key())
            pending_filters.set([{**row, "prepared": true_of}])
            said = f"{column} has a value" if op == HAS_VALUE else describe_filter(column, op, value, na_of(row), row.get("closed"))
            notify(PREPARED.format(condition=said, place=place_name(place)), type="message", duration=10)

    @reactive.Effect
    def _take_away_when_no_longer_true():
        now = stamp()
        if trial_state.get() is not None:      # the trial ends by itself when one of these changes, and this effect runs again then
            return
        with reactive.isolate():
            rows = list(pending_filters.get())
            kept = [row for row in rows if "prepared" not in row or row["prepared"] == now]
            if len(kept) != len(rows):
                pending_filters.set(kept)
                notify(UNPREPARED, type="warning", duration=10)

    return offer


def define_plot_rows_server(input, output, session, *, shown_rows: Any, rows_key: Callable[[], Optional[tuple]], figures: dict, click_is_open: Callable[[list, str], bool],
                            notify: Callable, in_audit: Callable[[], bool],
                            all_rows: Callable[[], bool], describe: Callable[[str], tuple]) -> None:
    """`figures`: plot id -> (the calc of the picture, the calc of the figure before it is drawn), filled by HOME for each plot. `all_rows`: the "All rows" switch of the preview.
    `describe(plot_id)`: (the name of the figure, the name of the table it reads[, the name of the table shown, whether the figure is a trial])."""

    @reactive.Effect
    def _close_when_changed():
        key = rows_key()
        with reactive.isolate():
            record = shown_rows.get()
        if record is not None and record.key != key:
            shown_rows.set(None)

    @reactive.Effect
    @reactive.event(lambda: input[CLICK]())      # without ignore_init: the input does not exist before the first click, which would then be the one ignored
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
        shown_rows.set(ShownRows(key, rows, table.height, line.text, *describe(plot_id)))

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
        if number > PREVIEW_ROW_LIMIT and not all_rows():
            said = (f"Of the {record.total} rows of the table of this figure, the first {PREVIEW_ROW_LIMIT} of the {number} rows of this line under the figure are shown, "
                    f"with all columns (\"All rows\" shows the others): \"{record.line}\"")
        else:
            said = (f"Only {number} of the {record.total} rows of the table of this figure {'is' if number == 1 else 'are'} shown, with all columns: "
                    f"the rows of this line under the figure: \"{record.line}\"")
        acts = ui.div(f"Filters and Try act on {record.acts_on}.", class_="spv-shown-rows-acts") if record.acts_on else None      # PROVISIONAL words
        return ui.div(ui.tags.span(said, class_="me-2"), ui.input_action_button("show_rows_back", BACK, class_="btn-sm"), acts, class_="spv-figure-notes spv-shown-rows", role="status")
