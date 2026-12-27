"""The session was changed somewhere else since this page loaded it (item 665): the sentence, and the question that offers the newest state.

WHAT COUNTS. `SessionManager.changed_elsewhere` compares what this page holds of the session (the current audit, its newest save, the metadata version) with the record on disk; no
clock. The check and the write of a save are one action under one lock (`session_register.save_lock`). Every place that would write the steps or the metadata of the page over the
session, or give them out in an export, asks `refuse_if_changed` first; the writer itself refuses too.

PROVISIONAL words.

# @deps
# provides: function:refuse_if_changed, function:refusal_words, constant:DELETED_WORDS, constant:CHANGED_WORDS, constant:LOAD_ID
# consumes: app/modules/session_manager.py (changed_elsewhere, not_loaded, replaced_by_own_import, deleted), app/modules/session_choice.py (the click "Start a new session")
# consumed_by: app/handlers/trial_handlers.py, app/handlers/audit_stack.py, app/handlers/home_theater.py, app/handlers/data_import_handlers.py, app/handlers/export_handlers.py,
#              app/handlers/session_handlers.py, app/modules/audit_session_save.py
# doc: .claude/design/session_register.md
# @end_deps
"""
from __future__ import annotations

from shiny import ui

from app.shared import dialogs
from app.modules.session_choice import NEW, NEW_WORDS_NO_UPLOAD, choice_js

CHANGED_WORDS = ("This session was changed somewhere else (another tab or another copy of the app) since this page loaded it, so nothing was saved over it: "
                 "load the newest state first.")
NOT_EXPORTED_WORDS = ("This session was changed somewhere else (another tab or another copy of the app) since this page loaded it, so no export was made from the older steps: "
                      "load the newest state first.")
NEWER_DELETED_WORDS = "This session holds newer work than this page knows (saved steps or pinned seeds that are not on this page): deleting it removes that too."
REPLACED_WORDS = ("You replaced this session with an import, and this page still holds the earlier one, so nothing was saved over the imported session: "
                  "load the newest state first.")
REPLACED_NOT_EXPORTED_WORDS = ("You replaced this session with an import, and this page still holds the earlier one, so no export was made from the earlier one: "
                               "load the newest state first.")
DELETED_WORDS = ("This session was deleted (in this tab or another, or in another copy of the app), so nothing was saved or written for it, and it was not made again. "
                 "Choose or start another session.")
NO_LOCK_WORDS = ("This drive gives no file lock: the steps were saved, after a check that nobody else had written. Two copies of the app that save at the same moment can still "
                 "overwrite one another, so use one at a time.")
LOAD_ID = "session_load_newest"
LOAD_WORDS = "Load the newest state"
KEPT_WORDS = "A step you are trying is tried again on the newest state."
KEPT_NOT_LOADED_WORDS = "A step you are trying is kept: it is tried again on the loaded steps, or in the new session. What is saved stays in this session."


def not_loaded_words(steps: int, pins: int) -> str:
    there = [f"{n} {one if n == 1 else many}" for n, one, many in ((steps, "saved step", "saved steps"), (pins, "pinned figure", "pinned figures")) if n]
    one_only = steps + pins == 1
    return (f"This session has {' and '.join(there)} that {'is' if one_only else 'are'} not loaded on this page, so nothing was saved over "
            f"{'it' if one_only else 'them'}.")


def _dialog(words: str, kept: str, title: str, *extra):
    return dialogs.modal(ui.p(words, class_="spv-changed-elsewhere"), ui.p(kept),
                    footer=ui.TagList(ui.modal_button("Not now"), *extra, ui.input_action_button(LOAD_ID, LOAD_WORDS, class_="btn-primary")),
                    title=title, easy_close=False)


def refusal_words(session_manager, session_id: str, words: str) -> str:
    """The sentence about a session that is not what this page holds: its folder that cannot be reached, its deletion, else the user's own import when that is what changed it, else `words`. The dialog and the file of a
    refused export both ask here."""
    away = session_manager.folder_away()
    if away:
        return away
    if session_manager.deleted(session_id):
        return DELETED_WORDS
    if session_manager.replaced_by_own_import(session_id):
        return REPLACED_NOT_EXPORTED_WORDS if words == NOT_EXPORTED_WORDS else REPLACED_WORDS
    return words


def refuse_if_changed(session_manager, session_id: str, words: str = CHANGED_WORDS, *, writing: bool = True) -> bool:
    """True when the caller must write nothing: the session was changed somewhere else, or (only for a writer) its folder cannot be reached, it was deleted or holds saved steps or pinned seeds this page never loaded. The question is put on the page."""
    if session_manager is None or not session_id:
        return False
    away = session_manager.folder_away() if writing else None
    if away or (writing and session_manager.deleted(session_id)):      # an export writes nothing of the session: the session zip says it is gone, the bundle builds its own (D-1321)
        ui.modal_show(dialogs.modal(ui.p(refusal_words(session_manager, session_id, words), class_="spv-changed-elsewhere"), title="Folder not reached" if away else "Session deleted",
                                    footer=ui.modal_button("Close"), easy_close=False))
        return True
    if session_manager.changed_elsewhere(session_id):
        words = refusal_words(session_manager, session_id, words)
        ui.modal_show(_dialog(words, KEPT_WORDS, "Changed somewhere else"))
        return True
    steps, pins = session_manager.not_loaded(session_id) if writing else (0, 0)
    if not (steps or pins):
        return False
    recipe_id = session_manager.read_register(session_id).get("data_analysis_recipe_id") or ""
    new = ui.tags.button(NEW_WORDS_NO_UPLOAD, type="button", id="session_not_loaded_new", class_="btn btn-outline-secondary", onclick=choice_js(recipe_id, NEW), data_bs_dismiss="modal")
    ui.modal_show(_dialog(not_loaded_words(steps, pins), KEPT_NOT_LOADED_WORDS, "Saved work is not loaded", new))
    return True
