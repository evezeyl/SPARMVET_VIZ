"""
@deps
provides: function:export_fault_text, function:reader_reason, function:ask_words, class:ZipMemberCollision
consumes: app/shared/failure_kind.py (failure_kind, MACHINE), app/shared/write_failure.py (reason_words), libs/utils/src/utils/build_failure.py (machine_cause), libs/utils/src/utils/error_notice.py (notice)
consumed_by: app/handlers/export_handlers.py (export_bundle_download), app/tests/test_export_fault.py
doc: .claude/design/export_specification.md, .claude/knowledge/decision_ledger.md (D-0050 no silent error, D-1553 the plain line of a write that failed)
@end_deps

The one plain line when the export ends in a fault that no refusal of the export names (FROM-EXPORT-FIX point 1; wording PROVISIONAL).

A fault of the MACHINE (disk full, no memory, no right to write, an error number of the operating system, also inside a Polars error) is told as that: it is the computer, not
the user's steps or recipe, and the cause is read from the error number, never guessed. Any other error is a fault nobody can classify (a programming error, mostly): the line says that
the export stopped for an unexpected fault and that the log holds the details; the caller writes the traceback to the log. No text for a reader holds the name of an error: the log
(and effective_run.yaml of a bundle) keeps it. Nothing is told as a fault of a step here: a step that cannot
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
BOTH = "read or write"      # which of the two was refused is not known: the words are true for both
_OWN_PACKAGES = frozenset({"app", "utils", "transformer", "viz_factory", "ingestion", "connector", "blueprint_arch", "test_lab"})


def _os_error_of(cause: BaseException) -> OSError | None:
    """The operating-system error that `machine_cause` found, as an OSError (a Polars error carries only the number, in its text)."""
    if isinstance(cause, OSError):
        return cause
    found = _OS_ERROR.search(str(cause))
    return OSError(int(found.group(1)), "") if found else None


def _machine_words(error: BaseException, verb: str = BOTH) -> tuple[str, str]:
    """`(the reason, what to do)` for a fault of the machine."""
    cause = machine_cause(error)
    if isinstance(cause, MemoryError):
        return "the computer ran out of memory", "close other programs or use a computer with more memory, then export again"
    os_error = _os_error_of(cause) if cause is not None else None
    if os_error is not None and os_error.errno == _errno.ENOSPC:
        return "the disk is full", "free some space on the disk that holds the app's folders and the temporary folder, then export again"
    if os_error is not None:
        return reason_words(os_error, verb)
    return "the computer failed", "check the computer, then export again"


def _own_words(error: BaseException) -> str:
    """The words of an error the app (or one of its libraries) defines and writes in plain words, else "". A `KeyError` kind or a bug of the app holds no sentence for a reader; an OSError is told by `reason_words`."""
    if type(error).__module__.split(".")[0] not in _OWN_PACKAGES or isinstance(error, (KeyError, OSError)) or type(error).__name__.endswith("Bug"):
        return ""
    return " ".join(str(error).split()).rstrip(".")


def reader_reason(error: BaseException, verb: str = BOTH) -> str:
    """Why a part is missing, for a reader: the library's own problem, the system's reason, the words of a fault of the recipe or its data, the app's own words for an error it wrote itself, else "a fault inside the app".
    Never the name of the error. `verb` is the right that is missing: "write", "read", or both when that is not known."""
    record = getattr(error, "pipeline_error", None)
    if record is not None and getattr(record, "problem", ""):
        return " ".join(record.problem.split())
    kind = failure_kind(error)
    if kind == MACHINE:
        return _machine_words(error, verb)[0]
    if _own_words(error):
        return _own_words(error)
    if isinstance(error, OSError):
        return reason_words(error, verb)[0] if (error.strerror or str(error)) else "a file could not be used"
    words = " ".join(str(error).split())
    if kind == RECIPE and words:
        return words
    return "a fault inside the app"


def ask_words(contact: str | None) -> str:
    """Whom to ask: the contact of the recipe or of the deployment (ADR-094), else the person who runs the app."""
    return " ".join(str(contact).split()) if contact else "the person who runs this app"


def export_fault_text(error: BaseException, contact: str | None = None) -> tuple[str, bool]:
    """`(the one plain line, is_machine)` for an error that ended the export. `is_machine` is True when the machine failed (no memory, no space, no right)."""
    if failure_kind(error) == MACHINE:
        reason, remedy = _machine_words(error)
        return notice(f"The export was not created: the computer stopped it ({reason}). This is not a fault of your audit steps or your recipe", remedy), True
    if failure_kind(error) == RECIPE:
        # the recipe (or the data) is at fault, not the computer and not a program error: no "unexpected", no "report it"; the checker's own words tell what is wrong
        return notice(f"The export was not created: the recipe or its data could not be used ({reader_reason(error)}). Nothing was exported",
                      "the recipe file may have changed or been damaged since it was opened: have it checked (Validate in BLUEPRINT, or the person who runs this app), open it again in HOME, then export again"), False
    what = f"The export was not created: {_own_words(error)}" if _own_words(error) else "The export was not created: an unexpected fault stopped it"
    return notice(f"{what}. Nothing was exported",
                  f"try again; if it happens again, report it to {ask_words(contact)} with the app's log, which holds the details"), False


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
