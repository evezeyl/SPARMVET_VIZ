"""The dialog of the app: a Shiny modal that appears at once, with no fade (DIALOG-CLICK-LOST).

Bootstrap ignores a request to hide a dialog while the dialog is still fading in (about half a second): a click on "Not now", "Cancel" or "Close" made at once was lost, and so was a
removal of the dialog by the app itself. Without the fade there is no such moment. Every dialog of the app is made here (`app/tests/test_dialogs.py`).

# @deps
# provides: function:modal
# consumes: shiny (ui.modal)
# consumed_by: app/blueprint/screen.py, app/handlers/*.py, app/modules/changed_elsewhere.py, app/modules/log_wait.py
# @end_deps
"""
from __future__ import annotations

from shiny import ui


def modal(*args, **kwargs):
    """`ui.modal` without the fade: pass what `ui.modal` takes, except `fade`."""
    return ui.modal(*args, fade=False, **kwargs)
