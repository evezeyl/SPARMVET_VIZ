"""
@deps
provides: function:write_failure_text, function:reason_words, function:is_write_cause, class:WriteFailure
consumes: libs/utils/src/utils/error_notice.py (notice)
consumed_by: app/modules/temp_folder.py, app/modules/session_manager.py, app/handlers/export_handlers.py, app/src/bootloader.py, app/tests/test_write_first_error.py
doc: .claude/knowledge/decision_ledger.md (D-1553: every first write gives a plain error, no switch, no write test at start; D-0050 no silent error)
@end_deps

The one plain line when the app could not write somewhere (D-1553; wording PROVISIONAL): which place, what could not be written, the system's reason in plain words, and what to do.

The cause is told from the operating system's own error number, never guessed: a full disk is not called a permission problem, and an error that is neither is passed on in the
system's own words (`strerror`). The text has the one form of every message of the app (`utils.error_notice.notice`: what happened, then "Suggestion: ...").
"""
from __future__ import annotations

import errno

from utils.error_notice import notice

# errno -> (the reason in plain words, what to do). Only the causes the number proves.
_REASONS = {
    errno.EACCES: ("the app has no right to {verb} there", "give the user that runs the app the right to {verb} in that folder, or name another folder"),
    errno.EPERM: ("the app has no right to {verb} there", "give the user that runs the app the right to {verb} in that folder, or name another folder"),
    errno.EROFS: ("the folder is read-only", "make the folder writable, or name another folder"),
    errno.ENOSPC: ("the disk is full", "free some space on that disk, then try again"),
    errno.EDQUOT: ("the disk quota of the user is used up", "free some space or ask for a larger quota, then try again"),
}


def is_write_cause(error: BaseException) -> bool:
    """True when the OSError carries the number of a cause that the user can act on (no right, read-only, disk full, quota): a missing file or any other error is not one."""
    return getattr(error, "errno", None) in _REASONS


def reason_words(error: BaseException, verb: str = "write") -> tuple[str, str]:
    """`(the reason, what to do)` for an OSError: the plain words of a known cause, else the system's own words and a general remedy. `verb` is "write" or "read": the right that is missing."""
    code = getattr(error, "errno", None)
    if code in _REASONS:
        reason, remedy = _REASONS[code]
        return reason.format(verb=verb), remedy.format(verb=verb)
    own = (getattr(error, "strerror", None) or str(error) or type(error).__name__).strip()
    return (f"the system says: {own}", "check that place (it must exist, be a folder and be writable), then try again")


def write_failure_text(what: str, place, error: BaseException, *, reading: bool = False) -> str:
    """One plain line: `<what> could not be written in <place>: <the reason>. Suggestion: <what to do>` (`reading=True`: "read", for a folder that cannot be read)."""
    reason, remedy = reason_words(error, "read" if reading else "write")
    return notice(f"{what} could not be {'read' if reading else 'written'} in {place}: {reason}", remedy)


class WriteFailure(OSError):
    """A write that failed, with its plain line as `.text` (the message). Raised where the app cannot go on without the write; the caller shows `.text` and stops the action."""

    def __init__(self, what: str, place, error: BaseException):
        self.text = write_failure_text(what, place, error)
        super().__init__(getattr(error, "errno", None), self.text)

    def __str__(self) -> str:
        return self.text
