"""The session was changed somewhere else since this page loaded it (item 665): the sentence, and the question that offers the newest state.

WHAT COUNTS. `SessionManager.changed_elsewhere` compares what this page holds of the session (the current audit, its newest save, the metadata version) with the record on disk; no
clock. The check and the write of a save are one action under one lock (`session_register.save_lock`). Every place that would write the steps or the metadata of the page over the
session, or give them out in an export, asks `refuse_if_changed` first; the writer itself refuses too.

PROVISIONAL words.

# @deps
# provides: function:refuse_if_changed, constant:CHANGED_WORDS, constant:LOAD_ID
# consumes: app/modules/session_manager.py (SessionManager.changed_elsewhere)
# consumed_by: app/handlers/trial_handlers.py, app/handlers/audit_stack.py, app/handlers/home_theater.py, app/handlers/data_import_handlers.py, app/handlers/export_handlers.py,
#              app/handlers/session_handlers.py, app/modules/audit_session_save.py
# doc: .claude/design/session_register.md
# @end_deps
"""
from __future__ import annotations

from shiny import ui

CHANGED_WORDS = ("This session was changed somewhere else (another tab or another copy of the app) since this page loaded it, so nothing was saved over it: "
                 "load the newest state first.")
NOT_EXPORTED_WORDS = ("This session was changed somewhere else (another tab or another copy of the app) since this page loaded it, so no export was made from the older steps: "
                      "load the newest state first.")
LOAD_ID = "session_load_newest"
LOAD_WORDS = "Load the newest state"
KEPT_WORDS = "A step you are trying is tried again on the newest state."


def _dialog(words: str):
    return ui.modal(ui.p(words, class_="spv-changed-elsewhere"), ui.p(KEPT_WORDS),
                    footer=ui.TagList(ui.modal_button("Not now"), ui.input_action_button(LOAD_ID, LOAD_WORDS, class_="btn-primary")),
                    title="Changed somewhere else", easy_close=False)


def refuse_if_changed(session_manager, session_id: str, words: str = CHANGED_WORDS) -> bool:
    """True when the session was changed somewhere else: the question is put on the page and the caller writes nothing."""
    if session_manager is None or not session_id or not session_manager.changed_elsewhere(session_id):
        return False
    ui.modal_show(_dialog(words))
    return True
