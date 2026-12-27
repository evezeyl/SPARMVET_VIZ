"""The app waits for the audit log (item 577): a change of a result is made only when its line is on the disk. When the line cannot be written, nothing changes and the user is asked: "Try again" or
"Cancel". One `LogWait` for a page holds the change that waits; nothing loops or sleeps in the server, so a page that waits stops nobody else.

# @deps
# provides: class:LogWait, constant:TRY_ID, constant:CANCEL_ID
# consumed_by: app/src/server.py, app/handlers/log_wait_handlers.py, app/handlers/trial_handlers.py, app/handlers/audit_stack.py, app/handlers/home_theater.py
# @end_deps
"""
from __future__ import annotations

from typing import Callable, Optional

from shiny import ui
from app.shared import dialogs
from app.modules.changed_elsewhere import DELETED_WORDS

TRY_ID = "log_wait_retry"
CANCEL_ID = "log_wait_cancel"
TITLE = "Waiting for the audit log"                                                                             # PROVISIONAL words, all of them
DAMAGED_TITLE = "The audit log is damaged"
DELETED_TITLE = "Session deleted"
NOTHING_CHANGED = "Nothing was changed. A step changes a result only when its line is in the audit log."
ADVICE = "Make the log writable again (free space on the disk, the rights of the folder, another program that holds the file), then press Try again."


class LogWait:
    """The one change of this page that waits for the log: `ask` shows the question, `take` hands the change back once (for "Try again") or drops it (for "Cancel")."""

    def __init__(self) -> None:
        self._retry: Optional[Callable[[], None]] = None

    def ask(self, problem: str, retry: Callable[[], None], damaged: bool = False) -> None:
        """`damaged`: the log of the session cannot take a line, ever: nothing waits and no "Try again" is offered."""
        if damaged:
            self._retry = None
            ui.modal_show(dialogs.modal(ui.p(problem), ui.p("Nothing was changed."), title=DELETED_TITLE if problem == DELETED_WORDS else DAMAGED_TITLE, easy_close=False,
                                   footer=ui.input_action_button(CANCEL_ID, "Close", class_="btn-outline-secondary")))
            return
        self._retry = retry
        ui.modal_show(dialogs.modal(
            ui.p(problem), ui.p(NOTHING_CHANGED), ui.p(ADVICE),
            title=TITLE, easy_close=False,
            footer=ui.TagList(ui.input_action_button(CANCEL_ID, "Cancel", class_="btn-outline-secondary"), ui.input_action_button(TRY_ID, "Try again", class_="btn-primary"))))

    def take(self) -> Optional[Callable[[], None]]:
        retry, self._retry = self._retry, None
        return retry
