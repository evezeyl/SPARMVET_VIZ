"""A reader of HOME that falls back to "nothing" tells a fault of the app's own code instead of hiding it (BROAD-EXCEPT-IN-READERS; D-0050: no silent error).

A reader function (it reads the recipe or a table for the page) may answer "nothing" for the case that is told elsewhere: the recipe cannot be opened now (`RECIPE_CANNOT_OPEN`), or
the table cannot be built because of the recipe or its data (`TOLD_BY_THE_TABLE`: the table, the plot or the theater says why). Any other exception is a fault of the app: a list that stays
empty, a badge that is missing and a step that "has no place" could lead a scientist to a wrong conclusion, and a fault that leaves a reactive effect ends the session. So the reader
keeps its fallback AND tells the user, once per CAUSE (the same exception type and the same text, whichever reader met it first), in one plain line of the Alerts panel and the
Processing issues table; the name of EVERY reader that met the cause goes to the app's log (once per reader and cause).

Pattern (the one place the words and the tuples live):

    try: ...
    except RECIPE_CANNOT_OPEN: return ""                  # told elsewhere
    except Exception as exc: _reader_fault(exc, "_place_words_of", "the name of a place is missing on the page"); return ""

The reporter (`plot_issue_reporter.make_issue_reporter`) writes after the flush and removes a repeated line (same message text), so a reader called by a render at every redraw tells
once. The memory of the causes (`ReaderFaultMemory`) is per session (`memory_for(session)`, held weakly by the session) and holds at most `CAUSE_CAP` causes: the oldest is forgotten.
A cause that goes away and comes back (the recipe is changed and then back): the memory keeps the same line for the cause and every meeting reports it again; the reporter
adds it to the Alerts panel only when it is not there, so the line is not repeated while the user still has it, and it is told again after the user cleared the Alerts. A cause
that was forgotten (more than `CAUSE_CAP` other causes since) is told again with the words of the reader that meets it then.

# @deps
# provides: function:make_reader_fault_teller, function:reader_fault_for, function:memory_for, class:ReaderFaultMemory, constant:TOLD_BY_THE_TABLE, function:fault_line, function:fault_sentence
# consumes: app/modules/recipe_open.py (RECIPE_CANNOT_OPEN), app/modules/audit_view.py (AUDIT_ERRORS), app/shared/failure_kind.py (RECIPE_FAULT_TYPES, of_the_machine: whose fault), libs/utils/src/utils/pipeline_error.py (capture_entry)
# consumed_by: app/handlers/home_theater.py, app/handlers/trial_handlers.py, app/handlers/step_bar_handlers.py, app/handlers/lineage_handlers.py, app/handlers/audit_stack.py, app/handlers/filter_and_audit_handlers.py, app/handlers/opening_handlers.py, app/tests/test_reader_faults.py
# @end_deps
"""
from __future__ import annotations

import logging
import weakref
from collections import OrderedDict

from shiny.types import SilentCancelOutputException, SilentException

from app.modules.audit_view import AUDIT_ERRORS
from app.modules.recipe_open import RECIPE_CANNOT_OPEN
from app.shared.failure_kind import RECIPE_FAULT_TYPES, of_the_machine
from utils.pipeline_error import capture_entry

_log = logging.getLogger(__name__)

# What a reader of a TABLE may answer "nothing" to without a line: the recipe cannot be opened, or the recipe or its data make the table fail (the table, the plot or the
# theater shows that error in its own place). The list of the recipe's and data's error types is the one of `failure_kind` (read here, not written again).
TOLD_BY_THE_TABLE = RECIPE_CANNOT_OPEN + RECIPE_FAULT_TYPES + AUDIT_ERRORS

# Shiny's own signals: "the input is not ready", "stop this output" (not faults).
_SHINY_SIGNALS = (SilentException, SilentCancelOutputException)

CAUSE_CAP = 20      # causes kept per session; the memory does not grow with the number of faults
_LOGGED_CAP = 200   # (cause, reader) pairs kept for the log


def fault_sentence(machine: bool, missing: str, detail: str) -> str:
    """The plain line (PROVISIONAL words): who is at fault (the app, or a file or the machine; never the recipe), what may be missing on the page, and what to do.
    `detail` is the text after "Detail:". The one place of these words: the readers of HOME (`fault_line`) and the data check of a recipe (D-1687) say them through it."""
    if machine:
        return (f"A file or the machine failed, not your recipe. Something on this page may be missing: {missing}. Check that the data files are still there, then reload "
                f"the page (F5). If it comes back, tell the contact of this app and keep this line. Detail: {detail}")
    return (f"Fault in the app, not in your recipe. Something on this page may be missing: {missing}. Reload the page (F5). "
            f"If it comes back, tell the contact of this app and keep this line. Detail: {detail}")


def fault_line(missing: str, exc: BaseException) -> str:
    """`fault_sentence` for an exception caught by a reader."""
    return fault_sentence(of_the_machine(exc), missing, f"{type(exc).__name__}: {exc}")


class ReaderFaultMemory:
    """What one session has met: cause (exception type name, text) -> the entry and the line told for it, at most `CAUSE_CAP` causes (the oldest is forgotten), and the
    (cause, reader) pairs already written to the log."""

    def __init__(self) -> None:
        self._causes: OrderedDict = OrderedDict()
        self._logged: OrderedDict = OrderedDict()

    def line_for(self, cause: tuple, make):
        if cause not in self._causes:
            self._causes[cause] = make()
            while len(self._causes) > CAUSE_CAP:
                self._causes.popitem(last=False)
        return self._causes[cause]

    def first_log(self, cause: tuple, where: str) -> bool:
        key = (cause, where)
        if key in self._logged:
            return False
        self._logged[key] = True
        while len(self._logged) > _LOGGED_CAP:
            self._logged.popitem(last=False)
        return True


_memories: "weakref.WeakKeyDictionary" = weakref.WeakKeyDictionary()   # one memory per session; it goes with the session (not a global state of the app)


def memory_for(session) -> ReaderFaultMemory:
    """The memory of this session: every reader of HOME (and the opening) of the session shares it, so one cause is one line."""
    try:
        found = _memories.get(session)
        if found is None:
            found = _memories[session] = ReaderFaultMemory()
        return found
    except TypeError:       # an object that cannot be held weakly: a memory of its own for this teller
        return ReaderFaultMemory()


def make_reader_fault_teller(report, memory: ReaderFaultMemory | None = None):
    """`told(exc, where, missing, expected=RECIPE_CANNOT_OPEN, expected_line="")`: for an exception caught by a reader. Nothing is said when `exc` is `expected` (told elsewhere) or one
    of Shiny's own signals, except that a reader whose "nothing" is seen on the page and told nowhere else gives `expected_line`: an `expected` exception is then logged and told with
    that line, as a warning; any other exception is logged with its traceback (every reader, once) and handed, as ONE line per cause, to `report(entry, message, kind)`
    (`make_issue_reporter`). The line and the entry are those of the first reader that met the cause."""
    mem = memory if memory is not None else ReaderFaultMemory()

    def told(exc: BaseException, where: str, missing: str, expected: tuple = RECIPE_CANNOT_OPEN, expected_line: str = "") -> None:
        if isinstance(exc, _SHINY_SIGNALS) or (isinstance(exc, expected) and not expected_line):
            return
        cause = (type(exc).__name__, str(exc))
        if isinstance(exc, expected):      # a fault of the recipe or the data: the words of the reader, never "fault in the app"
            if mem.first_log((expected_line, *cause), where):
                _log.error("a reader of HOME gives nothing in %s: %s", where, expected_line, exc_info=(type(exc), exc, exc.__traceback__))
            line = f"{expected_line} Detail: {cause[0]}: {cause[1]}"
            report(*mem.line_for((expected_line, *cause), lambda: (capture_entry(exc, "HomeReader", where), line)), "warning")
            return
        if mem.first_log(cause, where):
            _log.error("a reader of HOME failed in %s: %s", where, missing, exc_info=(type(exc), exc, exc.__traceback__))
        entry, message = mem.line_for(cause, lambda: (capture_entry(exc, "HomeReader", where), fault_line(missing, exc)))
        report(entry, message, "error")
    return told


def reader_fault_for(session, notification_log, session_processing_issues=None):
    """The teller of a handler that has the session and the Alerts log (and, in HOME, the Processing issues table): a line is written once, after the flush."""
    from app.modules.plot_issue_reporter import make_issue_reporter
    return make_reader_fault_teller(make_issue_reporter(session, session_processing_issues, notification_log), memory_for(session))
