"""utils.timestamps (moved from app/modules/timestamps.py, BP-S7, D-1137). The ONE form of a time the app writes in a session, an audit step, the audit log and an export (pure code, no Shiny).

ISO 8601, local time of the machine WITH its explicit offset, to the second: `2026-12-01T09:57:10+01:00`. Before, the session and the steps were written in UTC with no zone (`...T08:57:10`) and the audit
log in local time with an offset (`...T09:57:10+01:00`), so one decision could show two hours that looked like two different moments. Local with the offset is what the user's clock showed and what
the audit log already said; the offset makes it exact, a person can read it as it is, and the first 16 characters (`2026-12-01T09:57`) are still the wall clock the user saw. A file written before
this form (no offset) is read as it is (`parse` gives None for text it does not know, and the sort puts it first): format 8 of the session is new, so no older file is in use.

Decided: local time with the UTC offset, not UTC (D-0928). PROVISIONAL: the name of this module.

# @deps
# provides: function:now_iso, function:parse, function:sort_key
# consumed_by: app/modules/audit_trial.py, app/modules/session_manager.py, app/modules/session_register.py, app/modules/audit_log.py, app/modules/template_notice.py, app/handlers/audit_stack.py, app/handlers/metadata_update_handlers.py, app/tests/test_times_one_form.py
# @end_deps
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

_MIN = datetime.min.replace(tzinfo=timezone.utc)


def now_iso() -> str:
    """The time now: ISO 8601, local, with the offset, to the second."""
    return datetime.now().astimezone().isoformat(timespec="seconds")


def parse(text: object) -> Optional[datetime]:
    """The moment a stored time stands for (timezone-aware; a time with no offset is read as local time), or None when the text is not an ISO time."""
    try:
        moment = datetime.fromisoformat(str(text))
    except (TypeError, ValueError):
        return None
    return moment if moment.tzinfo else moment.astimezone()


def sort_key(text: object) -> datetime:
    """A key that orders stored times by the moment they name, not by their characters (two offsets, or the hour the clock goes back, would misorder text). Unknown text sorts first."""
    return parse(text) or _MIN
