# @deps
# provides: make_issue_reporter() -> report(entry, message, kind), plot_warning_text(warning)
# consumes: shiny.reactive, datetime, app/modules/flush_now.py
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

from datetime import datetime

from shiny import reactive

from app.modules.flush_now import after_flush_then_flush
from app.shared.notices import ALERT_CAP, HOME_SPACE, append_line, space_of

from utils.fix_text import fix_label

def plot_warning_text(warning) -> str:
    """The words of one plot warning, the same in HOME's Alerts panel and in the export bundle (D-0269)."""
    return f"{warning.problem} {fix_label(warning.fix)}"


ISSUE_CAP = 50   # entries kept in session_processing_issues


def make_issue_reporter(session, session_processing_issues, notification_log):
    """Return `report(entry, message, kind)`; `kind` is "error" or "warning" (the Alerts colour)."""
    queue: list = []

    def drain():
        batch = list(queue)
        queue.clear()
        wrote = False
        with reactive.isolate():
            for entry, message, kind in batch:
                if session_processing_issues is not None:
                    current = session_processing_issues.get()
                    key = (entry.get("component"), entry.get("problem"), entry.get("location"))
                    known = any((e.get("component"), e.get("problem"), e.get("location")) == key for e in current)
                    if not known and len(current) < ISSUE_CAP:
                        session_processing_issues.set(current + [entry])
                        wrote = True
                if notification_log is not None:
                    current = notification_log.get()
                    if not any(e.get("msg") == message and e.get("type") == kind and space_of(e) == HOME_SPACE for e in current):
                        alert = {"ts": datetime.now().strftime("%H:%M:%S"), "msg": message, "type": kind, "src": HOME_SPACE}      # plot problems are HOME's (D-1412)
                        notification_log.set(append_line(current, alert, ALERT_CAP))
                        wrote = True
        return wrote

    def report(entry: dict, message: str, kind: str = "error") -> None:
        queue.append((entry, message, kind))
        after_flush_then_flush(session, drain)   # drain writes reactive values: their readers redraw only at a flush (flush_now)

    return report
