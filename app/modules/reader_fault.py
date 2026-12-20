"""A reader of HOME that falls back to "nothing" tells a fault of the app's own code instead of hiding it (BROAD-EXCEPT-IN-READERS; D-0050: no silent error).

A reader function (it reads the recipe or a table for the page) may answer "nothing" for the case that is told elsewhere: the recipe cannot be opened now (`RECIPE_CANNOT_OPEN`), or
the table cannot be built because of the recipe or its data (`TOLD_BY_THE_TABLE`: the table, the plot or the theater says why). Any other exception is a fault of the app: a list that stays
empty, a badge that is missing and a step that "has no place" could lead a scientist to a wrong conclusion, and a fault that leaves a reactive effect ends the session. So the reader
keeps its fallback AND tells the user, once per cause, in one plain line of the Alerts panel and the Processing issues table; the details go to the app's log.

Pattern (the one place the words and the tuples live):

    try: ...
    except RECIPE_CANNOT_OPEN: return ""                  # told elsewhere
    except Exception as exc: _reader_fault(exc, "_place_words_of", "the name of a place is missing on the page"); return ""

The reporter (`plot_issue_reporter.make_issue_reporter`) writes after the flush and removes a repeated line, so a reader called by a render at every redraw tells once.

# @deps
# provides: function:make_reader_fault_teller, constant:TOLD_BY_THE_TABLE, function:fault_line
# consumes: app/modules/recipe_open.py (RECIPE_CANNOT_OPEN), app/modules/audit_view.py (AUDIT_ERRORS), app/shared/failure_kind.py (RECIPE_FAULT_TYPES), libs/utils/src/utils/pipeline_error.py (capture_entry)
# consumed_by: app/handlers/home_theater.py, app/handlers/trial_handlers.py, app/handlers/step_bar_handlers.py, app/handlers/lineage_handlers.py, app/handlers/audit_stack.py, app/tests/test_reader_faults.py
# @end_deps
"""
from __future__ import annotations

import logging

from shiny.types import SilentException

from app.modules.audit_view import AUDIT_ERRORS
from app.modules.recipe_open import RECIPE_CANNOT_OPEN
from app.shared.failure_kind import RECIPE_FAULT_TYPES
from utils.pipeline_error import capture_entry

_log = logging.getLogger(__name__)

# What a reader of a TABLE may answer "nothing" to without a line: the recipe cannot be opened, or the recipe or its data make the table fail (the table, the plot or the
# theater shows that error in its own place).
TOLD_BY_THE_TABLE = RECIPE_CANNOT_OPEN + RECIPE_FAULT_TYPES + AUDIT_ERRORS


def fault_line(missing: str, exc: BaseException) -> str:
    """The plain line (PROVISIONAL words): what is missing on the page, that it is a fault of the app and not of the recipe, and what to do."""
    return (f"A fault of the app, not of your recipe: {missing}. {type(exc).__name__}: {exc}. "
            f"Reload the page (F5); if it comes back, tell the contact of this app and keep this line.")


def make_reader_fault_teller(report):
    """`told(exc, where, missing, expected=RECIPE_CANNOT_OPEN)`: for an exception caught by a reader. Nothing is said when `exc` is `expected` (told elsewhere) or Shiny's own
    `SilentException` ("the input is not ready"); any other exception is logged with its traceback and handed, as one line, to `report(entry, message, kind)` (`make_issue_reporter`)."""
    def told(exc: BaseException, where: str, missing: str, expected: tuple = RECIPE_CANNOT_OPEN) -> None:
        if isinstance(exc, expected + (SilentException,)):
            return
        _log.error("a reader of HOME failed in %s: %s", where, missing, exc_info=(type(exc), exc, exc.__traceback__))
        report(capture_entry(exc, "HomeReader", where), fault_line(missing, exc), "error")
    return told


def reader_fault_for(session, notification_log, session_processing_issues=None):
    """The teller of a handler that has the session and the Alerts log (and, in HOME, the Processing issues table): a line is written once, after the flush."""
    from app.modules.plot_issue_reporter import make_issue_reporter
    return make_reader_fault_teller(make_issue_reporter(session, session_processing_issues, notification_log))
