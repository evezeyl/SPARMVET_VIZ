"""
@deps
provides: function:export_fault_text, class:ZipMemberCollision
consumes: app/shared/failure_kind.py (failure_kind, MACHINE), app/shared/write_failure.py (reason_words), libs/utils/src/utils/build_failure.py (machine_cause), libs/utils/src/utils/error_notice.py (notice)
consumed_by: app/handlers/export_handlers.py (export_bundle_download), app/tests/test_export_fault.py
doc: .claude/design/export_specification.md, .claude/knowledge/decision_ledger.md (D-0050 no silent error, D-1553 the plain line of a write that failed)
@end_deps

The one plain line when the export ends in a fault that no refusal of the export names (FROM-EXPORT-FIX point 1; wording PROVISIONAL).

A fault of the MACHINE (disk full, no memory, no right to write, an error number of the operating system, also inside a Polars error) is told as that: it is the computer, not
the user's steps or recipe, and the cause is read from the error number, never guessed. Any other error is a fault nobody can classify (a programming error, mostly): the line says that
the export stopped for an unexpected fault and that the log holds the details; the caller writes the traceback to the log. Nothing is told as a fault of a step here: a step that cannot
run is named earlier, by `export_audit_check`. No Shiny.
"""
from __future__ import annotations

import errno as _errno
import re

from app.shared.failure_kind import MACHINE, RECIPE, failure_kind
from app.shared.write_failure import reason_words
from utils.build_failure import machine_cause
from utils.error_notice import notice

_OS_ERROR = re.compile(r"\(os error (\d+)\)")


def _os_error_of(cause: BaseException) -> OSError | None:
    """The operating-system error that `machine_cause` found, as an OSError (a Polars error carries only the number, in its text)."""
    if isinstance(cause, OSError):
        return cause
    found = _OS_ERROR.search(str(cause))
    return OSError(int(found.group(1)), "") if found else None


def export_fault_text(error: BaseException) -> tuple[str, bool]:
    """`(the one plain line, is_machine)` for an error that ended the export. `is_machine` is True when the machine failed (no memory, no space, no right)."""
    if failure_kind(error) == MACHINE:
        cause = machine_cause(error)
        if isinstance(cause, MemoryError):
            reason, remedy = "the computer ran out of memory", "close other programs or use a computer with more memory, then export again"
        else:
            os_error = _os_error_of(cause) if cause is not None else None
            if os_error is not None and os_error.errno == _errno.ENOSPC:
                reason, remedy = "the disk is full", "free some space on the disk that holds the app's folders and the temporary folder, then export again"
            elif os_error is not None:
                reason, remedy = reason_words(os_error, "write")
            else:
                reason, remedy = "the computer failed", "check the computer, then export again"
        return notice(f"The export was not created: the computer stopped it ({reason}). This is not a fault of your audit steps or your recipe", remedy), True
    if failure_kind(error) == RECIPE:
        # the recipe (or the data) is at fault, not the computer and not a program error: no "unexpected", no "report it"; the checker's own words tell what is wrong
        words = " ".join(str(error).split())
        return notice(f"The export was not created: the recipe or its data could not be used ({type(error).__name__}: {words}). Nothing was exported",
                      "the recipe file may have changed or been damaged since it was opened: have it checked (Validate in BLUEPRINT, or the person who runs this app), open it again in HOME, then export again"), False
    return notice("The export was not created: an unexpected fault stopped it. Nothing was exported",
                  "try again; if it happens again, report it with the app's log, which holds the details", error), False


class ZipMemberCollision(Exception):
    """Two members of the export zip with one name (FROM-EXPORT-FIX point 4): the zip writer refuses the second, so that no table is shadowed by another. `.text` is the plain line (PROVISIONAL words);
    `places` names what wrote each one when the caller knows it."""

    def __init__(self, member: str, places: tuple = ()):
        named = f": {' and '.join(places)}" if places else ""
        self.member = member
        self.places = tuple(places)
        self.text = notice(f"The export was not created: two files of the bundle would have the same name, '{member}'{named}. One would hide the other",
                           "give the places of the recipe names that differ by more than the ending _audited, then export again")
        super().__init__(self.text)

    def __str__(self) -> str:
        return self.text
