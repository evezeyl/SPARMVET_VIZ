"""The two buttons of the question "Waiting for the audit log" (item 577; `app/modules/log_wait.py`).

# @deps
# provides: function:define_log_wait_server
# consumes: app/modules/log_wait.py
# consumed_by: app/handlers/home_theater.py
# @end_deps
"""
from __future__ import annotations

from shiny import reactive, ui

from app.modules.log_wait import CANCEL_ID, TRY_ID, LogWait


def define_log_wait_server(input, output, session, *, log_wait: LogWait):
    """Registers "Try again" and "Cancel"."""

    @reactive.Effect
    @reactive.event(getattr(input, TRY_ID))
    def _try_again():
        retry = log_wait.take()
        ui.modal_remove()
        if retry is not None:
            retry()

    @reactive.Effect
    @reactive.event(getattr(input, CANCEL_ID))
    def _cancel():
        log_wait.take()
        ui.modal_remove()
