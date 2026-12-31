"""
@deps
provides: function:export_refusal, function:unavailable_export_text (GATE-GAP-1)
consumes: app/modules/data_analysis_recipe_validator.py (rejected_recipe_text), libs/utils/src/utils/zip_write.py (ZipWriter)
consumed_by: app/handlers/export_handlers.py (export_bundle_download), app/tests/test_export_refusal.py
doc: .claude/design/export_specification.md, .claude/knowledge/architecture_decisions.md#ADR-094
@end_deps

The export of a recipe that is not available (GATE-GAP-1): nothing is exported, the user is told plainly why, and gets the same
`EXPORT_NOT_CREATED.txt` as the key check (.claude/design/export_specification.md, old rule 1), never a failed download.

Not available means: the recipe failed the load gate (ADR-094) after its files changed, or it can no longer be read at all (a
missing include, a YAML syntax error) in the moment before the next gate check.
"""
import io

from app.modules.data_analysis_recipe_validator import rejected_recipe_text
from app.modules.import_switch import NO_SESSION_PANEL
from utils.zip_write import ZipWriter


def _session_cannot_run(error) -> bool:
    """True when the reason is the session itself (its copy of the template cannot be used, or more than one session holds this template on this data), not the template."""
    from app.modules.recipe_copy import CopyError, TemplateUnreadable
    return isinstance(error, CopyError) and not isinstance(error, TemplateUnreadable)   # an unreadable template is the template's fault (no session copy exists to blame)


def unavailable_export_text(recipe_id: str, error, record: dict | None, *, sessions_offered: bool) -> str:
    """The text of EXPORT_NOT_CREATED.txt for a recipe that is not available: what, why, what to do (PROVISIONAL words).

    Two causes with two remedies: the TEMPLATE failed its checks (fix the template in Blueprint), or the SESSION cannot run (its copy of the template is gone or was changed outside the app:
    delete the session and start a new one from the template, D-0962) or two sessions hold the same template on the same data (continue one of them, D-1339)."""
    if _session_cannot_run(error):
        from app.modules.recipe_copy import SeveralSessions
        if not sessions_offered:
            what_to_do = f"What to do: {NO_SESSION_PANEL}\n"
        elif isinstance(error, SeveralSessions):
            what_to_do = ("What to do: open the Session panel and continue the session you want to export (Restore); "
                          "then the export works.\n")
        else:
            what_to_do = ("What to do: the session's copy of the template is never edited. Delete this session in the Session panel and start a new session "
                          "from the template (choose the template again); then the export works.\n")
        return (f"The export was not created: this session cannot run, so nothing was exported.\n\n"
                f"The data analysis recipe '{recipe_id}': {error}\n\n"
                f"{what_to_do}")
    why = rejected_recipe_text(recipe_id, record) if record else (
        f"The data analysis recipe '{recipe_id}' cannot be read any more: {error}")
    return (f"The export was not created: the data analysis recipe '{recipe_id}' is not available, so nothing was exported.\n\n"
            f"{why}\n\n"
            "What to do: the recipe has to be corrected and saved (in Blueprint, or by the person who runs this app); when it passes its checks HOME uses it again "
            "and the export works.\n")


def export_refusal(bootloader, recipe_id: str, error, notify) -> bytes | None:
    """The zip (only EXPORT_NOT_CREATED.txt) to hand to the user when the recipe is not available, else None.

    `error` is what reading the recipe raised (None when it read fine); `notify` shows the error notification."""
    record = bootloader.rejected_data_analysis_recipes.get(recipe_id)
    if record is None and error is None:
        return None
    sessions = bootloader.is_enabled("session_management_enabled")
    text = unavailable_export_text(recipe_id, error, record, sessions_offered=sessions)
    if _session_cannot_run(error):
        from app.modules.recipe_copy import SeveralSessions
        remedy = (NO_SESSION_PANEL if not sessions
                  else "Continue the session you want in the Session panel, then export again." if isinstance(error, SeveralSessions)
                  else "Delete this session in the Session panel and start a new one from the template, then export again.")
        notify(f"Export not created: this session cannot run ({error}). {remedy}", type="error", duration=None)
    else:
        notify(f"Export not created: the data analysis recipe '{recipe_id}' is not available (it failed its checks). "
               "It has to be corrected first; then export again.", type="error", duration=None)
    buffer = io.BytesIO()
    with ZipWriter(buffer) as archive:
        archive.writestr("EXPORT_NOT_CREATED.txt", text)
    return buffer.getvalue()
