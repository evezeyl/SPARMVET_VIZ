"""The note the page gets just before a figure is drawn, so that it can say what takes long (item 657).

A large figure can take minutes and others wait, so the page is told BEFORE the draw, with a message that goes out at once
(`ui.insert_ui(..., immediate=True)` puts it into a hidden holder of the shell; `app/src/www/drawing_sign.js` reads it and takes it out). The page
keeps its own clock from there. Shared by HOME and BLUEPRINT.

# @deps
# provides: function:announce_drawing, function:note_holder, function:progress_bar, constant:NOTE_HOLDER
# consumes: shiny.ui
# consumed_by: app/src/ui.py, app/handlers/export_handlers.py, app/handlers/home_theater.py, app/blueprint/screen.py, app/src/www/drawing_sign.js, app/tests/test_drawing_note.py
# @end_deps
"""
from contextlib import contextmanager

from shiny import ui

NOTE_HOLDER = "spv_drawing_notes"


def note_holder():
    """The hidden element of the shell that receives the notes."""
    return ui.tags.div(id=NOTE_HOLDER, hidden="")


def announce_drawing(session, output_id: str, name, rows) -> None:
    """Tell the page that the figure of the output `output_id` is about to be drawn from `rows` rows; `name` is the `ui_label` of the plot entry.

    `rows` is None when nothing is drawn from a table (an error figure): then nothing is said and Shiny's own spinner is all there is.
    """
    if rows is None:
        return
    note = ui.tags.span({"data-output": str(session.ns(output_id)), "data-name": str(name or ""), "data-rows": str(int(rows))},
                        class_="spv-drawing-note")
    ui.insert_ui(note, selector=f"#{NOTE_HOLDER}", where="beforeEnd", immediate=True, session=session)


@contextmanager
def progress_bar(session, message: str):
    """The bar of a long work with its one line, shown until the block ends."""
    with ui.Progress(session=session) as bar:
        bar.set(message=message)
        yield bar
