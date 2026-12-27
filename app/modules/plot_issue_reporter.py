# @deps
# provides: make_issue_reporter() -> report(entry, message, kind), plot_warning_text(warning), figure_sentence(problem), entry_of_error(), without_session_choice()
# consumes: shiny.reactive, datetime, app/modules/recipe_copy.py (SeveralSessions), utils/pipeline_error.py (capture_entry)
# consumed_by: app/handlers/home_theater.py, app/handlers/export_handlers.py (D-0269), app/handlers/session_handlers.py
# doc: .claude/rules/ui_implementation_contract.md section 14 (reactive write discipline)
# @end_deps
"""app/modules/plot_issue_reporter.py
Takes a plot's error or warning from a render function to the user's panels (VIZ-STANDARD-1, V7).

A `@render.plot` function draws, so it may not write a reactive value (R1, `ui_implementation_contract.md` section 14).
The report is therefore queued and written after the flush, in a callback that runs outside any reactive context
(`session.on_flushed`). Two things make it safe:

- the callback reads the two reactive values under `reactive.isolate()`: outside a reactive context a plain `.get()`
  raises `RuntimeError: No current reactive context`, which broke the whole flush (the other plots stayed blank);
- the write is idempotent (R3): an issue that is already in the panel (same component, problem and location) is not added
  again, so a plot that is redrawn on every view, resize or tab change is reported once.

An issue goes to the two places a user looks: `session_processing_issues` (the Processing issues panel and the
"Processing Issues During Session" table of `report.qmd`) and `notification_log` (the Alerts panel, never gated by an
app features file).
"""
from __future__ import annotations

import re
from datetime import datetime

from shiny import reactive

from app.modules.recipe_copy import SeveralSessions
from utils.pipeline_error import capture_entry

from app.shared.notices import ALERT_CAP, HOME_SPACE, append_line, space_of

from utils.fix_text import fix_label

def figure_sentence(problem: str) -> str:
    """The words of one plot warning UNDER its figure (HOME, the report, the notes file): without the figure's name, which the reader sees, and without the
    suggestion for the recipe maker, which the Alerts panel and BLUEPRINT keep."""
    return re.sub(r"^Plot '[^']*': ", "", problem)


def plot_warning_text(warning) -> str:
    """The words of one plot warning, the same in HOME's Alerts panel and in the export bundle (D-0269)."""
    return f"{warning.problem} {fix_label(warning.fix)}"


AWAITS_SESSION = "awaits_session_choice"      # an entry that says several sessions hold the data: it goes when the view is on one of them (result lines of the panels, points 3 and 5)


def entry_of_error(exc: BaseException, component: str, location: str) -> dict:
    """The Processing issues entry of an error, marked when it only says that a session is to be chosen."""
    entry = capture_entry(exc, component, location)
    return {**entry, AWAITS_SESSION: True} if isinstance(exc, SeveralSessions) else entry


def without_session_choice(entries: list) -> list:
    """The entries that are still true once the view is on a session."""
    return [e for e in entries if not e.get(AWAITS_SESSION)]


ISSUE_CAP = 50   # entries kept in session_processing_issues


def make_issue_reporter(session, session_processing_issues, notification_log):
    """Return `report(entry, message, kind)`; `kind` is "error" or "warning" (the Alerts colour)."""
    queue: list = []

    def drain():
        batch = list(queue)
        queue.clear()
        with reactive.isolate():
            for entry, message, kind in batch:
                if session_processing_issues is not None:
                    current = session_processing_issues.get()
                    key = (entry.get("component"), entry.get("problem"), entry.get("location"), entry.get("scope"))
                    known = any((e.get("component"), e.get("problem"), e.get("location"), e.get("scope")) == key for e in current)
                    if not known and len(current) < ISSUE_CAP:
                        session_processing_issues.set(current + [entry])
                if notification_log is not None:
                    current = notification_log.get()
                    scope = entry.get("scope")
                    if not any(e.get("msg") == message and e.get("type") == kind and e.get("scope") == scope and space_of(e) == HOME_SPACE for e in current):
                        alert = {"ts": datetime.now().strftime("%H:%M:%S"), "msg": message, "type": kind, "src": HOME_SPACE}      # plot problems are HOME's (D-1412)
                        notification_log.set(append_line(current, {**alert, "scope": scope} if scope else alert, ALERT_CAP))

    def report(entry: dict, message: str, kind: str = "error", scope: tuple | None = None) -> None:
        """`scope` tells apart two entries of the same words: where it was found (session, data, recipe)."""
        queue.append(({**entry, "scope": scope} if scope else entry, message, kind))
        session.on_flushed(drain, once=True)

    return report
