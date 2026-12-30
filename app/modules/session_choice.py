"""The list of the sessions of the template the user chose (D-1058; D-1057, D-1059, D-1062). Pure: no Shiny, no I/O except what the objects handed in do.

@deps
provides: function:pending, function:rows_for, function:row_lines, constant:TITLE, constant:CONTINUE_WORDS, constant:NEW_WORDS, constant:NEW_WORDS_NO_UPLOAD, constant:OLDER_WORDS, constant:OLDER_EXAMPLE_WORDS, function:new_session_words, function:intro_words, function:several_hold_the_data, function:opens_no_session
consumes: app/modules/session_register.py (copy_content_of), app/modules/session_manager.py (identical_sessions: the "Same as" line, D-1339; version_refusal_of), app/modules/recipe_copy.py (template_content_sha256), app/modules/example_data_use.py (made_on_earlier_example: the mark of earlier example data); a session manager (list_all_sessions, read_register) and an orchestrator (session_files, new_session_chosen, pipeline_data) are handed in
consumed_by: app/handlers/session_list_handlers.py, app/handlers/example_data_handlers.py, app/tests/test_session_choice.py
doc: .claude/knowledge/decision_ledger.md (D-1058, D-1057, D-1059, D-1062), .claude/design/session_register.md
@end_deps

When the user chooses a template and sessions of that template exist, HOME lists them before any data is loaded: "Continue this session" (it runs on its own data and its own
copy of the template, by the Restore of the session panel) or a button for a new session (`new_session_words`: "with data I choose" where data can be uploaded, plain where only the
template's example data can be taken, none where there is neither). Nothing is opened by itself. The list is shown while the view holds no data
file of the template and the user did not choose to start a new session; it goes when either happens. A session whose copy was taken from another content of the template than the
template has now is marked (D-1062: a changed template is another session, the old one stays), and so is a session made from example data whose files differ from the ones listed
now. Every word is PROVISIONAL.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Mapping

from app.modules.import_switch import DATA_UPLOAD_OFF, NO_SESSION_PANEL, SOME_UPLOADABLE, Uploads, upload_way

# The click of the list's buttons; also sent by the Session panel and by the question of `changed_elsewhere`
CHOICE_ID = "session_list_choice"
CONTINUE = "continue"
NEW = "new"


def choice_js(recipe_id: str, action: str, session_id: str = "") -> str:
    return (f"Shiny.setInputValue('{CHOICE_ID}', {{recipe: {json.dumps(recipe_id)}, session: {json.dumps(session_id)}, action: '{action}', at: Date.now()}}, "
            "{priority: 'event'});")


TITLE = "Sessions of this template"
_INTRO = "Nothing is loaded yet. Continue a session (it runs on its own data and its own copy of the template)"
CONTINUE_WORDS = "Continue this session"
NEW_WORDS = "Start a new session with data I choose"
NEW_WORDS_NO_UPLOAD = "Start a new session"      # where data cannot be uploaded: the new session takes the template's example data
OLDER_WORDS = "made on an older version of this template: continuing runs its own copy"
OLDER_EXAMPLE_WORDS = "made with earlier example data"
LOADED_DATA_WORDS = "Made on the data now loaded."
NOT_OPENABLE = "{n} stored session(s) of this template cannot be opened (another app version or an older format); see the Session panel."


def new_session_words(has_example: bool, data_upload: bool) -> str | None:
    """The words of the button for a new session, or None: a new session could get no data, so there is no button."""
    if data_upload:
        return NEW_WORDS
    return NEW_WORDS_NO_UPLOAD if has_example else None


def intro_words(new_words: str | None, several: bool = False) -> str:
    """The sentence above the list: it offers what the buttons below it do. `several`: files are loaded and more than one session holds them (PROVISIONAL words)."""
    if several:
        return "Several sessions were made on the data now loaded (marked below), and the app does not choose between them. Continue one" + (", or start a new one." if new_words else ".")
    if new_words is None:
        return f"{_INTRO}."
    return f"{_INTRO}, or start a new one{' with data you choose' if new_words == NEW_WORDS else ''}."


def nothing_loaded_words(tables, uploads: Uploads) -> str:
    """After "Start a new session with data I choose" (PROVISIONAL words): how the tables get their files, or that no one can give them here."""
    return upload_way(tables, uploads,
                      every="Nothing is loaded. Upload a file for each table in the Data Import panel; each table waits for its file.",
                      none=f"Nothing is loaded; each table waits for its file. {DATA_UPLOAD_OFF}",
                      some="Nothing is loaded; each table waits for its file. " + SOME_UPLOADABLE)


def reopened_words(sessions_offered: bool) -> str:
    """The template on this data already had a session with saved audit steps (PROVISIONAL words)."""
    if sessions_offered:
        return ("This template on this data already has a session: it was reopened. Its saved audit steps are not applied until you restore them in the Session panel. "
                "To start a fresh session, delete this session there and load the data again.")
    return f"This template on this data already has a session: it was reopened. Its saved audit steps are not applied. {NO_SESSION_PANEL}"


def new_session_made_words(earlier: int, sessions_offered: bool) -> str:
    """Item 633: said when "Start a new session" made a session on data that other sessions already hold (PROVISIONAL words)."""
    one = earlier == 1
    if sessions_offered:
        return f"New session. Your earlier {'session is' if one else 'sessions are'} still in the list."
    return f"New session. Your earlier {'session is' if one else 'sessions are'} kept. {NO_SESSION_PANEL}"


def steps_left_on_same_data_words(n: int, sessions_offered: bool) -> str:
    """The view moved to another session on the same data: the audit steps of the session left do not come along (PROVISIONAL words)."""
    back = " Restore it in the Session panel to have them back." if sessions_offered else ""
    return f"The audit steps of the session you left ({n}) are not applied to this session. They stay in that session.{back}"


def left_out_remedy(sessions_offered: bool) -> str:
    """What to do about stored sessions that were left out (PROVISIONAL words)."""
    if sessions_offered:
        return "open the Session panel: each is listed there with its reason and can be deleted"
    return "ask the person who runs this app; this app has no Session panel"


@dataclass(frozen=True)
class SessionRow:
    session_id: str
    label: str
    data: tuple            # "file (date)" for each main data file
    metadata: str
    steps: int
    last_used: str         # "YYYY-MM-DD HH:MM" or ""
    older_template: bool
    changed_by: str = ""   # who last changed it: "not recorded" while the app has no user identity (D-1325)
    same_as: tuple = ()    # the labels of the listed sessions that are identical to this one: the same recipe, data and audit steps (D-1339)
    older_example: bool = False      # the files it copied from the example data differ from the ones listed now
    loaded_data: bool = False        # made on the main data the view holds now (item 633: said only when several sessions hold them)


def _when(text: str) -> str:
    """"2026-12-06T11:00:37+01:00" -> "2026-12-06 11:00": the minute is enough for a person."""
    return (text or "")[:16].replace("T", " ")


def rows_for(sessions: list[dict], registers: Mapping[str, dict | None], recipe_id: str, template_content: str, older_example=None,
             loaded_hash: str = "") -> tuple[list[SessionRow], int]:
    """`(rows, not_openable)`: the sessions of `recipe_id` the user can continue, newest first (the order of `sessions`), and how many of this template are refused (a session
    with `legacy_problem`: another format or app version; they are in the session panel with their Delete button). A row is marked older when its register records a copy
    content and the template now has another one; a register that records none, or a template that cannot be read now (`template_content` ""), is not marked. `older_example(register)`
    says whether the session was made from other example data than is listed now. `loaded_hash`: the hash of the main data the view holds, to mark the sessions made on them ("" marks none)."""
    from app.modules import session_register as sr
    from app.modules.session_manager import identical_sessions
    identical = identical_sessions([s for s in sessions if s.get("data_analysis_recipe_id") == recipe_id])
    labels = {s["session_id"]: (s.get("label") or "").strip() or s["session_id"] for s in sessions}
    rows: list[SessionRow] = []
    refused = 0
    for s in sessions:
        if s.get("data_analysis_recipe_id") != recipe_id:
            continue
        if s.get("legacy_problem"):
            refused += 1
            continue
        sid = s["session_id"]
        recorded = sr.copy_content_of(registers.get(sid) or {}) or ""
        rows.append(SessionRow(session_id=sid, label=(s.get("label") or "").strip() or sid, data=tuple(s.get("data_names") or ()),
                               metadata=s.get("metadata_version") or "", steps=int(s.get("step_count") or 0), last_used=_when(s.get("last_changed_at") or s.get("latest_t3_saved_at") or s.get("last_used") or ""),
                               changed_by=s.get("last_changed_by") or sr.WHO_NOT_RECORDED,
                               older_template=bool(recorded and template_content and recorded != template_content),
                               older_example=bool(older_example and registers.get(sid) and older_example(registers[sid])),
                               same_as=tuple(f"{labels[o]} (id {o})" for o in identical.get(sid, ())),
                               loaded_data=bool(loaded_hash and ((registers.get(sid) or {}).get("main_data") or {}).get("data_hash") == loaded_hash)))
    return rows, refused


def row_lines(row: SessionRow) -> list[str]:
    """The plain lines of one row: the label, the data files with their dates, the metadata version, the number of audit steps, when it was last used, and the marks."""
    from app.modules.session_register import by_words
    lines = [row.label,
             "Data: " + ("; ".join(row.data) if row.data else "none recorded"),
             (row.metadata[0].upper() + row.metadata[1:] if row.metadata else "Metadata: none"),
             f"Audit steps: {row.steps}",
             f"Last changed: {row.last_used or 'not recorded'}{by_words(row.changed_by)}"]
    if row.loaded_data:
        lines.append(LOADED_DATA_WORDS)
    if row.same_as:
        from app.modules.session_manager import SAME_WHAT
        lines.append(f"Same as session {', '.join(row.same_as)}: {SAME_WHAT}. You can continue either one.")      # D-1339, PROVISIONAL words
    if row.older_template:
        lines.append(OLDER_WORDS[0].upper() + OLDER_WORDS[1:] + ".")
    if row.older_example:
        lines.append(OLDER_EXAMPLE_WORDS[0].upper() + OLDER_EXAMPLE_WORDS[1:] + ".")
    return lines


# Eve has not confirmed these words (PROVISIONAL): what HOME says while it waits for the choice, and when a listed session is gone.
CHOOSE_HEADING = "Choose a session"
CHOOSE_TEXT = "Several stored sessions hold this data. Continue one in the list, or start a new one. The app does not choose between them."
NO_LIST_HEADING = "Several sessions hold this data"      # where the deployment has no session management: there is no list, so nothing to choose here
NO_LIST_TEXT = ("Several stored sessions hold this data. The app does not choose between them, and this app has no list of sessions to choose from. "
                "Ask the person who runs this app.")
GONE_WORDS = "That session is no longer there (it was deleted, perhaps in another window). The list was read again."


def several_hold_the_data(session_manager, orchestrator, recipe_id: str) -> bool:
    """True when the files the view holds are the main data of more than one session of the template as it is now and the view is on none of them: the app opens none by itself (D-1058,
    D-1339), so the list is where the user chooses one, or a new one (item 633). Reads registers only."""
    run = orchestrator.held_run(recipe_id)
    if run is not None and run.session_id:
        return False
    found = _on_the_held_data(session_manager, orchestrator, recipe_id)
    return len(found) > 1 and orchestrator.session_of(recipe_id) not in {r["session_id"] for r in found}


def _on_the_held_data(session_manager, orchestrator, recipe_id: str) -> list:
    """The registers of the sessions of the template as it is now whose main data are the files the view holds."""
    from app.modules import recipe_copy as rc
    from app.modules import session_register as sr
    files = {t: {"sha256": f.sha256} for t, f in orchestrator.session_files(recipe_id).items()}
    return sr.find_registers(session_manager.root, recipe_id, sr.main_data_hash_of(files), content_sha256=rc.template_content_sha256(orchestrator, recipe_id))


def opens_no_session(session_manager, orchestrator, recipe_id: str) -> bool:
    """True when HOME will open and make NO session for the files the view has just taken: several stored sessions hold them and none is said (D-1058, D-1339), or the session that holds
    them cannot be opened (another version). A line that says the data is in a session would be false then. Reads registers only."""
    if session_manager is None or not getattr(session_manager, "writable", False) or orchestrator.wants_new_session(recipe_id):
        return False
    found = _on_the_held_data(session_manager, orchestrator, recipe_id)
    if len(found) > 1:
        return orchestrator.session_of(recipe_id) not in {r["session_id"] for r in found}
    return bool(found) and session_manager.version_refusal_of(found[0]) is not None


def pending(session_manager, orchestrator, recipe_id: str, enabled: bool = True) -> tuple[list[SessionRow], int]:
    """`(rows, not_openable)` to list NOW for the chosen template, or `([], 0)`: nothing to list. The list is for the user to answer, so it stays while the view holds no data file of
    the template (or holds files that several sessions were made on, so that the app opens none: `several_hold_the_data`) and the user did not choose "start a new session"; it never shows with no sessions folder, in a pipeline deployment (its data is handed in, W6), or when the sessions
    are not enabled in this deployment (`enabled`). Reads the registers of the sessions of this template, writes nothing."""
    if (not enabled or not recipe_id or session_manager is None or not getattr(session_manager, "writable", False) or orchestrator is None
            # "Start a new session", chosen earlier, hides the list only while that new session is being made or the view holds no data that several sessions hold: while HOME
            # waits for the choice the list is always there
            or (orchestrator.new_session_chosen(recipe_id) and (not orchestrator.session_files(recipe_id) or orchestrator.wants_new_session(recipe_id)
                                                                 or not several_hold_the_data(session_manager, orchestrator, recipe_id)))
            or (orchestrator.session_files(recipe_id) and not several_hold_the_data(session_manager, orchestrator, recipe_id))
            or (getattr(orchestrator, "pipeline_data", None) is not None and not orchestrator.session_files(recipe_id))):
        return [], 0
    from app.modules import example_data_use as edu
    from app.modules import recipe_copy as rc
    from app.modules.session_register import SOURCE_EXAMPLE, main_data_hash_of as sr_main_data_hash_of
    sessions = [s for s in session_manager.list_all_sessions() if s.get("data_analysis_recipe_id") == recipe_id]
    if not sessions:
        return [], 0
    registers = {}
    for s in sessions:
        try:
            registers[s["session_id"]] = session_manager.read_register(s["session_id"])
        except Exception:      # noqa: BLE001 - a register that cannot be read gives no mark, never hides the session
            registers[s["session_id"]] = None
    listed: list = []      # the example data as listed now, read once and only when a session was made from example data

    def older_example(register: dict) -> bool:
        records = [*((register.get("main_data") or {}).get("files") or {}).values(), *(register.get("metadata_versions") or [])]
        if not any(r.get("source") == SOURCE_EXAMPLE for r in records):
            return False
        if not listed:
            listed.append(orchestrator.example_data_of(recipe_id))
        return edu.made_on_earlier_example(register, listed[0])

    files = {t: {"sha256": f.sha256} for t, f in orchestrator.session_files(recipe_id).items()}      # held only when several sessions hold them (above)
    loaded = sr_main_data_hash_of(files) if files else ""
    rows, refused = rows_for(sessions, registers, recipe_id, rc.template_content_sha256(orchestrator, recipe_id), older_example, loaded)
    return (rows, refused) if rows else ([], 0)
