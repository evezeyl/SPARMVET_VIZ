"""app/handlers/session_handlers.py
Session panel + import/restore/delete reactive handlers.

Extracted from home_theater.py in Phase 24-B (ADR-051).

Two-Category Law (ADR-045): this module contains @render.* / @reactive.*
decorators only. It MUST NOT be imported by non-Shiny contexts.
"""

from __future__ import annotations

# @deps
# provides: function:define_session_server, effect:_sync_panel_inputs (the panel reads only the session key, the apply count and the metadata version of the open session), output:session_management_ui, output:session_export_active, effect:_handle_delete_one_confirmed (D-0378)
# consumes: app/handlers/export_handlers.py (blocked_export_zip: the zip that says why no export was made), app/modules/changed_elsewhere.py (refusal_words), app/modules/export_fault.py (reader_reason), app/shared/machine_text.py (bundle_text), app/modules/restore_gate.py (RestoreGate: the question before a Restore, D-1706), app/modules/session_import.py (imported_line: the one line after an import; the ONE reader runs inside SessionManager.import_session_zip), app/modules/recipe_copy.py (copy_check_refusal: the recipe check with the profile audit on the session's copy at Restore, D-1313), app/modules/session_manager.py (session_metadata_change, session_metadata_words with the save's metadata version: S7), app/modules/session_data.py (session_files_of_register, stored_data_problem: the session's own data at Restore, in its folder, W4a), app.src.bootloader (get_session_import_limits — D-0283), shiny, utils.error_notice (notice, issue_entry — VERIF-FIX-2), app.modules.plot_issue_reporter (make_issue_reporter), pathlib, app.modules.session_manager (steps_hash_refusal: the audit steps of a save against their hash, refused at Restore, D-1296; normalise_audit_steps, split_key_drops, key_drop_notice, session_id_collisions, session_input_id_parts), app.modules.session_manager (session_metadata_words, S4: the metadata change in the user's words; add_event: the event restore)
# consumed_by: app/handlers/home_theater.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-045, .claude/knowledge/architecture_decisions.md#ADR-051, .claude/knowledge/architecture_decisions.md#ADR-097
# @end_deps

from pathlib import Path

from shiny import reactive, render, ui
from shiny.types import SilentException
from app.shared import dialogs
from app.handlers.export_handlers import blocked_export_zip
from app.modules.changed_elsewhere import NEWER_DELETED_WORDS, NOT_EXPORTED_WORDS, refusal_words, refuse_if_changed
from app.modules.export_fault import reader_reason
from app.shared.machine_text import bundle_text
from app.modules.recipe_start import recipe_choice
from app.modules import audit_log
from app.modules import recipe_copy
from app.modules import session_data
from app.modules import template_notice
from app.modules import session_choice
from app.modules.session_choice import NEW, choice_js
from app.modules import session_register as sr
from app.modules.audit_log_use import record_restored
from utils.error_notice import issue_entry, notice
from app.modules.plot_issue_reporter import make_issue_reporter
from app.modules.orchestrator_helpers import accordion_values
from app.modules.session_register import SessionsFolderAway
from app.modules.session_manager import (
    zip_too_large_words,
    SessionDeleteError,
    SessionDeleteFailed,
    SessionGone,
    key_drop_notice,
    save_data_refusal,
    steps_hash_refusal,
    session_data_refusal,
    session_metadata_change,
    session_version_refusal,
    session_metadata_words,
    normalise_audit_steps,
    identical_sessions,
    SAME_WHAT,
    session_id_collisions,
    session_input_id_parts,
    split_key_drops,
)
from app.src.bootloader import bootloader
from app.modules.session_register import label_tooltip
from app.modules.import_switch import WHERE_NO_SESSION_PANEL, Uploads, import_allowed, import_refusal
from app.shared.plan_composer import PlanComposerBug

# PROVISIONAL words: the sentences of a session export that is not made (the changed-elsewhere one is `NOT_EXPORTED_WORDS`)
NO_SESSION_STORE_WORDS = "The session was not exported: this app has no session store."
NO_ACTIVE_SESSION_WORDS = "No active session yet — assemble data first. No session was exported."
SESSION_GONE_WORDS = ("The session was not exported: it is no longer on the computer that runs the app (it was deleted, perhaps in another tab or another copy of the app). "
                      "Nothing was written, and the session was not made again.")
EXPORT_FAILED_WORDS = "Session export failed, so no zip of the session was made"      # the reason follows


def _size_text(n: int) -> str:
    """The size of a session's data in plain units (PROVISIONAL words)."""
    return f"{n / 1_048_576:.1f} MB" if n >= 1_048_576 else f"{max(n, 0) / 1024:.0f} KB" if n >= 1024 else f"{n} bytes"


def deleted_copies_words(changed, orchestrator, what: str = "deleted") -> str:
    """The sentence after a view forgot the copies of a deleted session (W4a). What the view does next depends on the recipe: it reads the recipe's own data again only where it reads data
    from outside a session; in HOME (it reads a recipe only from a session) it holds no file now, and asks which data to use when the template has example data (PROVISIONAL words)."""
    again = [r for r in changed if not orchestrator.reads_only_session(r)]
    asks = [r for r in changed if orchestrator.reads_only_session(r) and orchestrator.example_offer(r)]
    none = [r for r in changed if r not in again and r not in asks]
    parts = []
    if again:
        parts.append("it reads the template's own data again")
    if asks:
        parts.append("it holds no data now and asks which data to use")
    if none:
        parts.append("it holds no data now")
    return f"This view read data of the {what} session ({', '.join(changed)}): " + "; ".join(parts) + "."


def view_after_delete(state: dict, deleted_ids) -> dict | None:
    """The state of the view after sessions were deleted: when the session the view is on is among them, its audit steps and the pins and save marks that go with it are cleared
    (they went with the session); None when the view is not on a deleted session (nothing changes). One rule for a plain Delete, Delete All and "Start a new session" (W7)."""
    sid = (state or {}).get("session_id")
    if not sid or sid not in set(deleted_ids or ()):
        return None
    return {**state, "session_id": "", "audit_pipeline": [], "audit_saves_count": 0, "plot_overrides": {}, "t3_ghost_file": None, "t3_ghost_saved_at": None}


DELETED_VIEW_TEXT = "The session was deleted; its audit steps are gone from the view."      # PROVISIONAL words
PARTLY_DELETED_VIEW_TEXT = "The session is only partly deleted, so this view has left it; its audit steps are gone from the view."      # PROVISIONAL words


# The input a card's Restore button sends before its own click, so that the Export panel knows a session is about to change (export_handlers, EXPORT_SESSION_CHANGE_INPUTS).
CARD_RESTORE_INPUT = "session_card_restore"
_NOT_READ = object()   # a box of the screen that could not be read (does not exist yet, or failed)


def define_session_server(input, output, session, *,
                          session_manager, current_app_features, home_state,
                          safe_input=None,
                          notification_log=None,
                          session_processing_issues=None,
                          recipe_raw=None, recipe_plans=None,
                          orchestrator=None, data_refresh_trigger=None, recipe_run_version=None, session_list_version=None,
                          home_visits=None, drop_steps_set_aside=None, restore_gate=None, steps_restored=None):
    """Register session-management UI + import/restore/delete reactive handlers.

    Parameters
    ----------
    session_manager : SessionManager | None
        Session persistence facade. May be None when launched without persistence.
    current_app_features : reactive.Value[str]
        Active launch app features (hyphen form, e.g. "pipeline-exploration-advanced").
    home_state : reactive.Value[dict] | None
        Shared home dashboard state (data_analysis_recipe_sha256, audit_steps, etc.).
    safe_input : callable | None
        safe_input(input, key, default) — used by the active-session export
        download to read data_analysis_recipe_id for the filename. Optional for back-compat.
    recipe_raw : callable | None
        recipe_raw() -> the resolved dictionary of the open recipe; `split_key_drops` asks the rule of a key drop (`utils.key_drop`, by place, D-0358) about the stored
        drops of a restored session. None: nothing is judged.
    recipe_plans : callable | None
        recipe_plans() -> the engine's plan book of the open recipe (`app/shared/plan_composer.py`), or None; handed to the same rule so that it follows the column by the
        engine's plan and not by the names the recipe declares.
    orchestrator : DataOrchestrator | None
        S5: the orchestrator of this view; a Restore makes it read the session's own data (its per-session mapping, the copies the app kept), and a deletion makes it
        forget the copies that were deleted. None: the data this view reads is never changed here (as before S5).
    restore_gate : RestoreGate | None
        D-1706: asked at a Restore from the list or from a card, after its checks have passed and before anything is switched; when a trial is written at some places and pending at others it shows the question "N places have no step. Leave them out?"
        and the Restore waits for the answer (Keep going: nothing is restored). None: no question.
    data_refresh_trigger : reactive.Value[int] | None
        Raised when a Restore or a deletion changed which files this view reads, so that HOME looks at the data again.
    """
    from app.shared.notices import make_notifier
    _notify = make_notifier(notification_log, "session")
    # A render may not write a reactive value: what a render finds wrong goes through the plot issue reporter, as a plot's
    # error does (Processing issues table and Alerts panel, once, after the flush).
    _report_issue = make_issue_reporter(session, session_processing_issues, notification_log)

    # Positive inclusion (ADR-071): a handler exists only where its control does, so that a changed page cannot reach what the setup switched off. The Session panel needs
    # `session_management_enabled`; the bundle import is a control of the Export panel (`export_enabled`), and the dialog about an existing session is asked by both. The two
    # import switches are asked inside `_start_import`. The notice of a changed template and "Load the newest state" are HOME's own: they exist in every setup.
    _panel_on = bootloader.is_enabled("session_management_enabled")
    _export_on = bootloader.is_enabled("export_enabled")

    def _panel_effect(fn):
        return reactive.Effect(fn) if _panel_on else fn

    def _bundle_effect(fn):
        return reactive.Effect(fn) if _export_on else fn

    def _answer_effect(fn):
        return reactive.Effect(fn) if _panel_on or _export_on else fn

    # What was told for which box, so that a failure to read a box or to save a label is told once and not at every re-run of
    # the effect below (the effect re-runs whenever any box of the screen changes). `_notify` reads and then sets the
    # notification log, so it is only ever called under `reactive.isolate()`: an effect that called it in its own context would
    # depend on the log it writes and run again at every notice (R1 to R3, ui_implementation_contract.md section 14).
    _told: dict[tuple, tuple] = {}

    def _tell_once(action: str, session_id: str, token, text: str) -> None:
        if _told.get((action, session_id)) == (token, text):
            return
        _told[(action, session_id)] = (token, text)
        with reactive.isolate():
            _notify(text, type="error", duration=10)

    # The click count of every Restore and Delete button the effect below has already acted on. A click count only ever
    # grows, so "the count is above zero" is true for ever after the first click: the effect acts when the count is HIGHER
    # than the one it handled, the pattern of `audit_stack._last_delete_clicks`. A card that is drawn again sends 0; its next click continues above the
    # earlier ones (`app/src/www/button_count.js`), so it is higher than the one handled.
    _handled_clicks: dict[tuple[str, str], int] = {}

    def _is_new_click(kind: str, session_id: str, clicks) -> bool:
        count = int(clicks or 0)
        previous = _handled_clicks.get((kind, session_id), 0)
        _handled_clicks[(kind, session_id)] = count
        return count > previous

    # HOM-53 (Eve, 2026-11-08): session_management_ui had no reactive dependency on
    # anything that changes after a delete — list_all_sessions() was a plain filesystem
    # scan, so the panel never re-rendered until the page reloaded. Read (R1-safe, a
    # plain .get()) at the top of the render to create the dependency; bumped by the
    # delete and delete-all handlers below.
    _session_list_version = session_list_version if session_list_version is not None else reactive.Value(0)

    # HOME-SESSION-PANEL-REDRAWS-ON-ANY-STATE: the panel shows the session key of the open recipe and data and the saves counted per session; nothing else of `home_state`. Reading the whole
    # state in the render drew the panel again on every write (a tab, a Show in Audit mode, a folded accordion) and closed the session group the person had opened. What the panel needs is
    # copied into a value of its own by an effect with an equality guard (section 14, R3): the session key, and the apply count (an Apply writes a save, so the count of saves changes);
    # the render reads only that value (R1).
    _panel_inputs = reactive.Value(("", 0, ""))

    @_panel_effect
    def _sync_panel_inputs():
        key, applies, metadata = "", 0, ""
        if home_state is not None:
            state = home_state.get()
            key = state.get("session_id") or ""
            applies = int(state.get("audit_saves_count", 0) or 0)
            if key and session_manager is not None:
                # the metadata version the card of the open session shows (`words_metadata_version`): HOME's provenance sync writes it into the register, then writes `home_state`
                # (new data files), which runs this effect again; read here, after that write, it is the version of NOW. Without it the card kept "metadata m1" after an upload
                # until some other change drew the panel (walk 2026-12-05, finding 9).
                try:
                    metadata = (session_manager.read_register(key) or {}).get("current_metadata_version") or ""
                except Exception:      # noqa: BLE001 - the card is information; an unreadable register is told by the panel itself
                    metadata = ""
        with reactive.isolate():
            if _panel_inputs.get() != (key, applies, metadata):
                _panel_inputs.set((key, applies, metadata))

    # The click boxes exist for the cards drawn: the effect that reads them must run again when the SET of cards changes (a session made or imported
    # while the page is open), and not when its own action writes state (R1 to R3). The set is copied into a value of its own, written only when it differs.
    _cards_shown = reactive.Value(())

    @_panel_effect
    def _sync_cards_shown():
        _panel_inputs.get()
        _session_list_version.get()
        ids = tuple(s["session_id"] for s in session_manager.scan_sessions()[0]) if session_manager is not None else ()
        with reactive.isolate():
            if _cards_shown.get() != ids:
                _cards_shown.set(ids)

    def _groups_open(existing: list):
        """The groups of the session list that are open when the panel is drawn: the ones the user has open (the accordion's own answer, read isolated: a click on a group must not draw the panel
        again, section 14 R4), so that a redraw of the panel (the session id arrives, HOME returns from another user space) does not close what she opened (D-0502 for this panel). `None` until
        the page has told the app (the accordion's own default then applies); a group that no longer exists is not opened."""
        with reactive.isolate():
            wanted = accordion_values(input, "session_groups_accordion")
        if wanted is None:
            return None
        return [v for v in existing if v in wanted]

    # ── 22-D: Session panel ────────────────────────────────────────

    def session_management_ui():
        """Session panel (registered below only with `session_management_enabled`; never by an app features name, ADR-053)."""
        if session_manager is None:
            return ui.div(ui.p("Session manager unavailable.", class_="text-muted small"))

        _session_list_version.get()  # HOM-53: subscribe, re-render after delete/delete-all
        sessions, unreadable = session_manager.scan_sessions()
        for item in unreadable:
            if item.get("kind") == "save":
                # the session IS in the list; only this save is left out of its count and cannot be restored
                what = (f"The save {item['name']} of the session {item['session_id']} could not be read, so it is not counted "
                        "in the saves of this session and Restore skips it")
                remedy = ("restore the file from a copy, or delete this file by hand; the session and its other saves are "
                          "not affected")
            else:
                what = f"The file {item['name']} of the session {item['session_id']} could not be read, so the session is not in this list"
                remedy = "restore the file from a copy, or delete the session folder by hand and record the steps again"
            _report_issue(*issue_entry("SessionManager", f"{item['session_id']}/{item['name']}", what, remedy, item["reason"]), "error")

        if home_visits is not None:
            home_visits()      # drawn again when HOME returns from another user space: the browser would give back the groups as this output last drew them (HOME-RETURN-STATE)
        active_key, _applies, _metadata = _panel_inputs.get()      # the apply count only draws the panel again: an Apply wrote a save, the list counts it

        export_active_btn = (
            ui.div(
                ui.download_button(
                    "session_export_active",
                    "💾 Export session (.zip)",
                    class_="btn-outline-primary btn-sm w-100 mb-1",
                ),
                ui.tags.small("The data files go into the zip.", class_="text-muted d-block mb-1"),   # D-1792; PROVISIONAL words
                ui.output_ui("session_comments_line"),
            )
            if active_key
            else ui.div()
        )

        # item 679: while a session is open the list of sessions is not on the page, so the panel has its button. It sends the list's own click (`session_list_handlers._choice`): one action, one path
        recipe_id = _open_recipe_id() if active_key and session_manager.writable else None
        new_btn = (ui.tags.button(session_choice.NEW_WORDS_NO_UPLOAD, type="button", id="session_panel_new", class_="btn btn-outline-secondary btn-sm w-100 mb-1",
                                  onclick=choice_js(recipe_id, NEW)) if recipe_id else ui.div())

        header = ui.div(
            new_btn,
            ui.p("Export or import a session", class_="ultra-small fw-bold mb-1"),
            export_active_btn,
            # D-1334: off means the control is not created
            ui.div(
                ui.input_file(
                    "session_import_upload", None,
                    accept=[".zip"], multiple=False,
                ),
                ui.tags.small("Import session (.zip)", class_="text-muted"),
                class_="upload-row mb-1",
            ) if import_allowed(bootloader.is_enabled, "session_zip") else ui.div(),
        )

        growth = session_manager.growth()      # one quiet line above the cards, one warning above the limits; never blocks (D-0722; PROVISIONAL limits and words)
        growth_box = ui.div(*[ui.tags.small(line, class_="d-block " + ("fw-semibold" if growth["level"] else "text-muted"))
                              for line in growth["lines"]], class_="mb-1 spv-growth-warning") if growth["lines"] else ui.div()
        if session_manager.index_write_problem:
            growth_box = ui.div(growth_box, ui.tags.small(session_manager.index_write_problem, class_="text-muted d-block mb-1"))

        if not sessions:
            return ui.div(
                header,
                growth_box,
                ui.p("No saved sessions.", class_="text-muted small"),
            )

        # Group sessions by their template, `data_analysis_recipe_id` (.claude/design/session_register.md). W2: two sessions of one template may hold different copies of it (each its own, D-0954), so the
        # hash of the copy does not name the group; before W2 the group was the first 12 characters of the recipe hash, which put two templates whose sessions had no hash together.
        groups: dict[str, list] = {}
        for s in sessions:
            grp = s.get("data_analysis_recipe_id") or "unknown"
            groups.setdefault(grp, []).append(s)

        id_parts = session_input_id_parts([s["session_id"] for s in sessions])
        collisions = session_id_collisions([s["session_id"] for s in sessions])
        clashing = {k for g in collisions for k in g}
        identical = identical_sessions(sessions)      # D-1339: identical sessions stay, both listed; the card says so, the user picks which to continue
        names_of = {s["session_id"]: (s.get("label") or s["session_id"]) for s in sessions}
        notice_box = ui.div()
        if collisions:
            # PROVISIONAL wording. Nothing silent (D-0050): the user is told why two cards look alike.
            names = "; ".join(" and ".join(f"'{k}'" for k in g) for g in collisions)
            notice_box = ui.div(ui.tags.small(
                f"Some stored session folders have names that differ only in a character the screen cannot tell apart: {names}. "
                "Each of their cards shows the exact folder name; a button acts only on the folder named on its own card.",
                class_="text-danger d-block"), class_="mb-1")
        cards = []
        for grp_key, grp_sessions in groups.items():
            data_analysis_recipe_id = grp_sessions[0].get("data_analysis_recipe_id", grp_key)
            group_panels = []
            for s in grp_sessions:
                sk = s["session_id"]
                if s.get("legacy_problem"):
                    # A refused session can be deleted from the panel (D-0312); it cannot be restored.
                    group_panels.append(ui.div(
                        ui.tags.small(s["legacy_problem"], class_="text-danger d-block"),
                        ui.input_action_button(
                            f"session_delete_{id_parts[sk]}", "Delete Session",
                            class_="btn-outline-danger btn-sm mt-1",
                            style="font-size:0.72em; padding:1px 6px;"),
                        class_="session-card legacy mb-1"))
                    continue
                batch_short = s.get("main_data_hash", "")[:8] or "?"
                t3_count = s.get("t3_count", 0)
                last_saved = s.get("latest_t3_saved_at") or s.get("assembled_at", "")
                label = s.get("label", "")
                safe_sk = id_parts[sk]

                group_panels.append(
                    ui.div(
                        ui.div(
                            ui.tags.small(f"Folder: {sk}", class_="text-danger d-block", style="font-size:0.7em;")
                            if sk in clashing else ui.div(),
                            # PROVISIONAL words: the id is what tells two sessions of one label and one day apart; the message of HOME and of the export names the same id
                            ui.tags.small(f"Session id: {sk}. Same as {', '.join(f'session {names_of[o]} (id {o})' for o in identical[sk])}: {SAME_WHAT}. You can continue either one.",
                                          class_="text-muted d-block", style="font-size:0.7em;")
                            if sk in identical else ui.div(),
                            ui.tags.small(
                                f"Data: {', '.join(s.get('data_names') or []) or batch_short} · {_size_text(s.get('data_size', 0))}",
                                class_="text-muted d-block",
                                style="font-size:0.7em;",
                            ),
                            ui.tags.small(
                                f"{s.get('metadata_version') or 'no metadata'} · session takes {_size_text(s.get('size', 0))} on disk",
                                class_="text-muted d-block",
                                style="font-size:0.7em;",
                            ),
                            ui.tags.small(
                                (f"{s.get('audit_name') or 'Audit'}: {s.get('step_count', 0)} step(s), saved {t3_count} time(s)" if t3_count else f"{s.get('audit_name') or 'Audit'}: none yet")
                                + (f" · last changed {str(s.get('last_changed_at') or s['last_used'])[:16].replace('T', ' ')}{sr.by_words(s.get('last_changed_by'))}"
                                   if (s.get("last_changed_at") or s.get("last_used")) else ""),
                                class_="text-muted d-block",
                                style="font-size:0.7em;",
                            ),
                            # REPRO-SESSION-LABELS-1 (#50): free-text description per
                            # session, saved on blur. Distinguishes sessions of the same
                            # recipe against different data batches better than a raw
                            # hash prefix does.
                            ui.div(
                                ui.input_text(
                                    f"session_label_input_{safe_sk}", None,
                                    value=label, placeholder="Describe this session…",
                                    update_on="blur",
                                    width="100%",
                                ),
                                title=label_tooltip(s.get("data_names") or []) or None,      # the files of the label, each with its date (Eve 2026-12-21)
                            ),
                            ui.tags.small(
                                last_saved[:16].replace("T", " ") if last_saved else "—",
                                class_="text-muted d-block",
                                style="font-size:0.68em;",
                            ),
                        ),
                        ui.div(
                            ui.input_action_button(
                                f"session_restore_{safe_sk}",
                                "Restore",
                                class_="btn-primary btn-sm",
                                style="font-size:0.72em; padding:1px 6px;",
                                onclick=f"Shiny.setInputValue('{CARD_RESTORE_INPUT}', Date.now(), {{priority: 'event'}});",
                            ),
                            ui.input_action_button(
                                f"session_delete_{safe_sk}",
                                "Delete Session",
                                class_="btn-outline-danger btn-sm",
                                style="font-size:0.72em; padding:1px 6px;",
                            ),
                            class_="d-flex gap-1 mt-1 flex-wrap",
                        ),
                        class_="spv-panel p-2 mb-1",
                        style="font-size:0.78em;",
                    )
                )

            cards.append(
                ui.accordion_panel(
                    f"📁 {data_analysis_recipe_id}",
                    *group_panels,
                    value=f"📁 {data_analysis_recipe_id}",
                )
            )

        return ui.div(
            header,
            growth_box,
            notice_box,
            ui.accordion(*cards, id="session_groups_accordion", multiple=True, open=_groups_open([card._data_value for card in cards])),
            # HOM-54: unlike the per-session Delete, this is confirm-gated (a modal) since
            # it removes every session at once — matches the ui.modal/modal_button pattern
            # already used elsewhere (e.g. the propagation modal in
            # filter_and_audit_handlers.py), not the single-delete's immediate-click.
            ui.input_action_button(
                "session_delete_all_btn", "🗑 Delete All Sessions",
                class_="btn-outline-danger btn-sm w-100 mt-2",
                style="font-size:0.72em;",
            ),
        )

    # Session import (D-0281, D-0283): the zip is checked and, when its key exists, the user is asked BEFORE anything is
    # written. The waiting zip is kept in memory only (a cancelled import leaves no file behind); it is plain handler
    # state, written only from the effects below and never read by a render (ui_implementation_contract.md section 14).
    _waiting_import: dict = {}
    _EXPECT = {"session_zip": "session", "bundle": "bundle"}      # the kind of zip each button accepts (D-1342)

    @_notify.as_one_result
    def _finish_import(on_exists: str | None, zip_bytes: bytes, expect: str) -> None:
        from app.modules.session_manager import SessionIdExists, SessionSameRegister
        from app.shared.write_failure import WriteFailure
        try:
            restored_key = session_manager.import_session_zip(
                zip_bytes, limits=bootloader.get_session_import_limits(), on_exists=on_exists, expect=expect)
        except SessionIdExists as exc:
            _waiting_import["zip"] = zip_bytes
            _waiting_import["expect"] = expect
            ui.modal_show(dialogs.modal(
                ui.p("A session with this key already exists. Replace it, keep both, or cancel?"),
                ui.p(f"Key: {exc.session_id}"),
                ui.p("Replace: the stored session is replaced by the imported one. Keep both: the imported one is stored "
                     "next to it and listed as imported. Cancel: nothing is written."),
                title="This session already exists",
                easy_close=False,
                footer=ui.TagList(
                    ui.input_action_button("session_import_cancel", "Cancel", class_="btn btn-outline-secondary btn-sm"),
                    ui.input_action_button("session_import_keep", "Keep both", class_="btn btn-outline-primary btn-sm"),
                    ui.input_action_button("session_import_replace", "Replace", class_="btn btn-outline-danger btn-sm"),
                ),
            ))
            return
        except SessionSameRegister as exc:
            # D-0743: the same recipe on the same main data is the SAME session; no keep-both, no replace (the user reuses it, or deletes it first)
            _notify(f"❌ {exc.text}", type="error", duration=20)
            return
        except WriteFailure as e:
            # D-1553: a write that failed says its place and its real cause in plain words; any other OSError is an import failure below, never told as a write
            _notify("❌ " + e.text, type="error", duration=None)
            return
        except Exception as e:
            _notify(f"❌ Import failed: {e}", type="error", duration=12)
            return
        if orchestrator is not None:
            orchestrator.end_choice_wait()      # the stored sessions changed
        _session_list_version.set(_session_list_version.get() + 1)
        if data_refresh_trigger is not None:
            # the sessions list of the open template (`session_list_handlers`) looks again when this moves
            data_refresh_trigger.set(data_refresh_trigger.get() + 1)
        # ES-3 (D-0950): the import never opens the session; the line says where to find it (PROVISIONAL words)
        from app.modules.session_import import imported_line
        what = {"replace": "replaced the stored session", "keep_both": "stored next to the existing one, listed as imported"}.get(on_exists)
        _notify(f"✅ {imported_line(session_manager, restored_key, sessions_offered=bootloader.is_enabled("session_management_enabled"))}" + (f" ({what})" if what else ""), type="message", duration=10)

    def _start_import(file_info, kind: str) -> None:
        """ONE import (D-1317, D-1342): the same reader takes the file of each import button, but each button accepts only its own kind of zip.

        `kind` is the button the file came from. Its switch is asked here too, on the server, so a request that reaches the handler although the
        control is not created is refused (D-1322, D-1334; PROVISIONAL words).
        """
        refusal = import_refusal(bootloader.is_enabled, kind)
        if refusal:
            if file_info:
                _waiting_import.clear()
                _notify(refusal, type="warning", duration=10)
            return
        if session_manager is None:
            _notify("Sessions are not available in this app, so nothing was imported.", type="warning", duration=8)
            return
        if not file_info:
            return
        _waiting_import.clear()
        try:
            limits = bootloader.get_session_import_limits()
            size = Path(file_info[0]["datapath"]).stat().st_size
            if size > limits.max_zip_bytes:      # before the file is read
                _notify("❌ Import failed: " + zip_too_large_words(size, limits, _EXPECT[kind]), type="error", duration=12)
                return
            zip_bytes = Path(file_info[0]["datapath"]).read_bytes()
        except Exception as e:
            _notify(f"❌ Import failed: {e}", type="error", duration=12)
            return
        _finish_import(None, zip_bytes, _EXPECT[kind])

    @_panel_effect
    @reactive.event(input.session_import_upload)
    def _handle_session_import():
        _start_import(input.session_import_upload(), "session_zip")

    @_bundle_effect
    @reactive.event(input.import_bundle_upload)
    def _handle_bundle_import():
        _start_import(input.import_bundle_upload(), "bundle")

    def _answer_import(on_exists: str | None) -> None:
        zip_bytes = _waiting_import.pop("zip", None)
        expect = _waiting_import.pop("expect", None)
        ui.modal_remove()
        if on_exists is None:
            return
        if zip_bytes is None:
            _notify("No imported zip is waiting; nothing was written. Suggestion: upload the zip again.", type="warning", duration=8)
            return
        _finish_import(on_exists, zip_bytes, expect)

    @_answer_effect
    @reactive.event(input.session_import_replace)
    def _handle_import_replace():
        _answer_import("replace")

    @_answer_effect
    @reactive.event(input.session_import_keep)
    def _handle_import_keep():
        _answer_import("keep_both")

    @_answer_effect
    @reactive.event(input.session_import_cancel)
    def _handle_import_cancel():
        _answer_import(None)

    # ── Phase 25-G: Active-session export (.zip) ─────────────────────────────
    async def session_export_active():
        """Zip the active session directory (SPARMVET-VIZ_APP/sessions/{session_id}/) → bytes. When no export is made, the download is the zip of a refused export (`blocked_export_zip`,
        the sentence in `EXPORT_NOT_CREATED.txt`): a browser saves what it gets, and an empty .zip would say nothing."""
        if session_manager is None or home_state is None:
            yield blocked_export_zip(NO_SESSION_STORE_WORDS)      # PROVISIONAL words
            return
        state = home_state.get()
        sk = state.get("session_id") or ""
        if not sk:
            _notify(
                NO_ACTIVE_SESSION_WORDS,
                type="warning", duration=5,
            )
            yield blocked_export_zip(NO_ACTIVE_SESSION_WORDS)
            return
        if refuse_if_changed(session_manager, sk, NOT_EXPORTED_WORDS, writing=False):      # item 665: what this page shows is not what the zip would hold
            _words = refusal_words(session_manager, sk, NOT_EXPORTED_WORDS)
            _notify("❌ " + _words, type="error", duration=None)
            yield blocked_export_zip(_words)
            return
        try:
            _zip = session_manager.export_session_zip(sk)
        except SessionsFolderAway as e:
            _notify(f"❌ The session was not exported. {e}", type="error", duration=None)
            yield blocked_export_zip(f"The session was not exported. {e}")
            return
        except SessionGone:
            _notify("❌ " + SESSION_GONE_WORDS, type="error", duration=None)
            yield blocked_export_zip(SESSION_GONE_WORDS)
            return
        except Exception as e:
            _notify(f"❌ Session export failed: {e}", type="error", duration=8)
            yield blocked_export_zip(f"{EXPORT_FAILED_WORDS}: {bundle_text(bootloader)(reader_reason(e, 'read'))}")      # the file may be handed on: no folder of this computer
            return
        _write_server_copy(_active_session_export_filename(), _zip)
        yield _zip

    def _write_server_copy(name: str, data: bytes) -> None:
        """D-1095, D-1100: the zip the browser gets is also written to the exports folder inside the user data folder, and the user is told where; a copy that cannot be written is told in one
        sentence and never stops the download."""
        from app.modules.export_copy import write_export_copy
        _path, _problem = write_export_copy(bootloader.get_app_folder("exports"), name, data)
        with reactive.isolate():
            if _problem:
                _notify("⚠️ " + _problem, type="warning", duration=None)
            else:
                _notify(f"A copy of this session export was also written on the computer that runs the app: {_path}", type="message", duration=10)

    def _active_session_export_filename() -> str:
        import datetime
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        data_analysis_recipe_id = ""
        if safe_input is not None:
            data_analysis_recipe_id = safe_input(input, "data_analysis_recipe_id", "") or ""
        proj_tag = f"_{data_analysis_recipe_id}" if data_analysis_recipe_id else ""
        return f"{ts}{proj_tag}_session.zip"

    def _read_input(input_id: str, action: str, session_id: str):
        """The value of a box of the session screen. A box that does not exist yet (SilentException) is the normal state of
        a session whose card is not drawn: nothing is said. Any other failure to read it is told."""
        try:
            return getattr(input, input_id)()
        except SilentException:
            return _NOT_READ
        except Exception as exc:
            _tell_once(f"read_{action}", session_id, input_id, notice(
                f"The {action} control of the session {session_id[:24]} could not be read",
                "reload the page (F5); the session screen does not respond until the control can be read", exc))
            return _NOT_READ

    # D-1058: "Continue this session" of the list of the chosen template (`session_list_handlers`) is THE Restore of the session panel, with no logic of its own: the session's data, its copy of
    # its template, its audit. One click is one input with the template id, the session id and a time stamp (priority event): a click bound to a template that is no longer chosen is refused.
    _list_handled = {"at": None}

    def _restore_asking(session_id: str, on_error) -> None:
        """A Restore of the user's click (the list or a card): `_restore_session`; `on_error(exc)` tells a failure. The question of a half-written trial (D-1706) comes after every check of the
        Restore has passed and before anything is switched, because "Leave them out" ends the trial and a Restore that is refused must not have cost it. When she agrees the Restore runs
        again, checks included, and does not ask; the Restore that goes on by itself after a move to the session's own copy (`_continue_own_copy_restore`) does not ask either."""
        def go(asking: bool) -> None:
            ask = None
            if asking and restore_gate is not None:
                ask = lambda: restore_gate.ask(lambda: go(False))      # noqa: E731
            with reactive.isolate():
                try:
                    _restore_session(session_id, ask)
                except Exception as exc:      # noqa: BLE001 - told to the user by the caller's sentence
                    on_error(exc)
        go(True)

    @_panel_effect
    @reactive.event(lambda: safe_input(input, "session_list_choice", None) if safe_input is not None else None, ignore_none=True)
    def _continue_from_list():
        answer = safe_input(input, "session_list_choice", None) or {}
        if not isinstance(answer, dict) or answer.get("action") != "continue" or answer.get("at") == _list_handled["at"]:
            return
        _list_handled["at"] = answer.get("at")
        with reactive.isolate():
            if session_manager is None or answer.get("recipe") != _open_recipe_id() or not answer.get("session"):
                _notify("That list was for another template; nothing was restored.", type="warning", duration=8)
                return
            if str(answer["session"]) not in {s["session_id"] for s in session_manager.list_all_sessions()}:
                # another window is not watched: a row can be gone by the time it is clicked. The stored sessions are read again and the list is drawn again
                _notify(session_choice.GONE_WORDS, type="warning", duration=10)
                if orchestrator is not None:
                    orchestrator.end_choice_wait()
                _session_list_version.set(_session_list_version.get() + 1)
                for signal in (data_refresh_trigger, recipe_run_version):
                    if signal is not None:
                        signal.set(signal.get() + 1)
                return
            _restore_asking(str(answer["session"]), lambda exc: _notify(notice(f"The session {str(answer['session'])[:24]} could not be continued",
                            "check that the session folder can be read and try again; if it keeps failing, delete the session in the Session panel", exc), type="error", duration=10))

    # What was typed in each label box and already saved, while the box does not show the stored label yet (a number was added).
    _label_typed: dict[str, str] = {}

    # Session restore + delete handlers are registered dynamically per session.
    # Because Shiny requires input IDs to be registered at render time, we use
    # a single reactive scan over all known sessions to catch clicks.
    @_panel_effect
    def _handle_session_actions():
        if session_manager is None or home_state is None:
            return
        # Same dependencies as the panel that draws the cards (R1: read only): a session made, imported or deleted while the page is open
        # draws a new card, and its click boxes must be read. A click already handled is not handled again: `_is_new_click` keeps the last count.
        _cards_shown.get()
        sessions = session_manager.list_all_sessions()
        id_parts = session_input_id_parts([s["session_id"] for s in sessions])
        for s in sessions:
            sk = s["session_id"]
            safe_sk = id_parts[sk]

            # Restore. The effect depends on the click box only: the restore itself runs isolated, because it reads and sets
            # `home_state` and writes the notification log (an effect that depends on what it writes runs again for ever).
            restore_id = f"session_restore_{safe_sk}"
            clicks = _read_input(restore_id, "restore", sk)
            if clicks is not _NOT_READ and _is_new_click("restore", sk, clicks):
                with reactive.isolate():
                    _restore_asking(sk, lambda exc, sk=sk: _notify(notice(
                        f"The session {sk[:24]} could not be restored",
                        "check that the session folder can be read and try Restore again; if it keeps failing, "
                        "delete the session and record the steps again", exc), type="error", duration=10))

            # Delete: D-0378, asks first. The click only opens the confirmation; `_handle_delete_one_confirmed` deletes.
            delete_id = f"session_delete_{safe_sk}"
            clicks = _read_input(delete_id, "delete", sk)
            if clicks is not _NOT_READ and _is_new_click("delete", sk, clicks):
                with reactive.isolate():
                    _ask_delete_one(sk)

            # Label (REPRO-SESSION-LABELS-1, #50): saved on blur (ui.input_text's own
            # update_on="blur"), not a separate button. Idempotent guard (R3,
            # ui_implementation_contract.md §14) against the STORED label, not the
            # rendered default — this effect re-scans every known label input on every
            # session action, so without the guard an unrelated restore/delete click
            # elsewhere would re-write every label to its current (possibly unchanged)
            # box value on every pass; comparing to storage makes repeats no-ops and
            # only ever writes when the user actually edited and blurred this box.
            # Deliberately does NOT bump _session_list_version: the box already shows
            # what the user typed, nothing else in this panel reads the label, and a
            # forced re-render would reset any OTHER session's box mid-edit (R4).
            # A typed label that another session has is stored with a number (D-1764): the box is
            # then updated to the stored name, and `_label_typed` keeps this effect from saying
            # it again before the page sends the new value of the box.
            label_id = f"session_label_input_{safe_sk}"
            label_box = _read_input(label_id, "label", sk)
            if label_box is not _NOT_READ:
                new_label = (label_box or "").strip()
                try:
                    if new_label == session_manager.get_session_label(sk):
                        _label_typed.pop(sk, None)
                    elif _label_typed.get(sk) != new_label:
                        saved = session_manager.set_session_label(sk, new_label)
                        _label_typed[sk] = new_label
                        with reactive.isolate():      # HOME's "Choose a session" names sessions by their label: it asks again and both are drawn with the new one
                            if orchestrator is not None and orchestrator.end_choice_wait():
                                for signal in (data_refresh_trigger, recipe_run_version):
                                    if signal is not None:
                                        signal.set(signal.get() + 1)
                        # A plain confirmation (PROVISIONAL words): the name is saved on Enter or when the box is left, and nothing else on the card shows it.
                        if saved is not None and saved != new_label:
                            ui.update_text(label_id, value=saved)
                            told = f"Name saved as '{saved}': another session has this name."
                        else:
                            told = "Name saved." if new_label else "Name removed."
                        with reactive.isolate():
                            _notify(told, type="message", duration=6 if saved != new_label else 4)
                except Exception as exc:
                    _tell_once("label", sk, new_label, notice(
                        f"The label of the session {sk[:24]} could not be saved",
                        "check that the session folder can be written and type the label again", exc))

    # D-0378: "Delete Session" asks for a confirmation before anything is deleted (the sentence is PROVISIONAL). The key of the
    # session the open dialog is about is kept here, read only when its Delete button is pressed; Cancel changes nothing.
    _delete_asked: dict[str, str] = {}

    def _copies_block(copies, what: str):
        """W4a (D-1034, D-1036 point 6): what the deletion deletes with the session folder besides its record and its saves: how many data files and their size, and the session's own copy
        of its template (PROVISIONAL words); the user's own files are not touched."""
        if copies is None or (not copies.files and not copies.template):
            return ui.div()
        parts = []
        if copies.files:
            parts.append(f"{copies.files} data file(s), {_size_text(copies.size)} in all")
        if copies.template:
            parts.append("the session's own copy of its template")
        return ui.div(ui.p(f"The session folder also holds {' and '.join(parts)} ({what}); they are deleted with it.", class_="mb-1 mt-2"),
                      ui.p("Your own files are not touched, and the template file itself is not touched.", class_="mb-0"), id="session_delete_copies")

    def _holds_newer(sk: str) -> bool:
        """The session holds work this page does not know: saved since it looked, or saved steps it never loaded (the delete question says so)."""
        return session_manager.changed_elsewhere(sk) or any(session_manager.not_loaded(sk))

    def _forget_runs_of(session_ids) -> None:
        """W2: a view that ran the copy of a deleted session forgets that run: its next read imports the template again into a new session (D-1006), never the deleted session's copy."""
        if orchestrator is None:
            return
        if orchestrator.forget_runs_of(set(session_ids)) and recipe_run_version is not None:
            recipe_run_version.set(recipe_run_version.get() + 1)

    def _forget_deleted_copies(session_ids, what: str = "deleted") -> None:
        """W4a: a view that read data of a deleted session (the copies were in its folder) reads the recipe's own data again; said once, and HOME looks at the data again."""
        if orchestrator is None or not session_ids:
            return
        folders = []
        for sk in session_ids:
            try:
                folders.append(session_manager.folder_of(sk))
            except ValueError:
                continue
        changed = orchestrator.forget_copies_in(folders)
        if changed:
            if data_refresh_trigger is not None:
                data_refresh_trigger.set(data_refresh_trigger.get() + 1)
            _notify(deleted_copies_words(changed, orchestrator, what), type="warning", duration=10)

    def _clear_view_of(session_ids, tell: bool = True, words: str = DELETED_VIEW_TEXT) -> None:
        """The view's audit steps of a deleted session are gone with it: the open session's steps are cleared, the steps set aside for a deleted session are dropped, and (when `tell`) the user is told once.
        Without this the next sync would say that the steps 'stay in the session of the earlier data', which a deletion makes false."""
        if drop_steps_set_aside is not None:
            drop_steps_set_aside(session_ids)
        if home_state is None:
            return
        cleared = view_after_delete(home_state.get(), session_ids)
        if cleared is None:
            return
        steps = len(home_state.get().get("audit_pipeline") or [])
        home_state.set(cleared)
        if tell and steps:
            _notify(words, type="warning", duration=10)

    def _leave_partly_deleted(session_ids) -> None:
        """A delete that stopped after something was removed: the view does not go on with a session that is half gone (its runs, its steps and its copies)."""
        if not session_ids:
            return
        _forget_runs_of(session_ids)
        _clear_view_of(session_ids, words=PARTLY_DELETED_VIEW_TEXT)
        _forget_deleted_copies(session_ids, "partly deleted")

    def _ask_delete_one(sk: str) -> None:
        _delete_asked["sk"] = sk
        try:
            label = (session_manager.get_session_label(sk) or "").strip()
        except Exception:
            label = ""
        shown = label or sk
        try:
            copies = session_manager.session_contents([sk])
        except Exception:      # noqa: BLE001 - the list is information
            copies = None
        ui.modal_show(dialogs.modal(
            ui.p("Delete this session? It cannot be undone."),
            ui.p(ui.tags.strong(shown), class_="mb-0 text-break"),
            ui.p(audit_log.delete_notice(sk), class_="text-muted spv-text-sm"),            # D-0683: the audit log goes with the session, and the confirmation says so
            ui.p(NEWER_DELETED_WORDS, class_="spv-changed-elsewhere") if _holds_newer(sk) else None,
            _copies_block(copies, "this session's own"),
            title="Delete session?",
            easy_close=True,
            footer=ui.TagList(
                ui.modal_button("Cancel"),
                ui.input_action_button("session_delete_one_confirm", "Delete", class_="btn btn-sm"),
            ),
        ))

    @_panel_effect
    @reactive.event(input.session_delete_one_confirm)
    @_notify.as_one_result
    def _handle_delete_one_confirmed():
        sk = _delete_asked.pop("sk", None)
        if session_manager is None or sk is None:
            ui.modal_remove()
            return
        try:
            removed = session_manager.delete_session(sk)
        except Exception as exc:
            ui.modal_remove()
            _session_list_version.set(_session_list_version.get() + 1)      # a removal that stopped midway can have taken it off the list
            if isinstance(exc, SessionDeleteFailed):      # its words say what is true now and what to do; nothing is added that could contradict them
                text = notice(f"Delete of the session {sk[:24]}", exc.remedy, exc.what)
            else:
                text = notice(f"The session {sk[:24]} could not be deleted",
                              "close any program that uses the session folder, check that it can be written and try again", exc)
            _notify(text, type="error", duration=10)
            if getattr(exc, "partial", False):
                _leave_partly_deleted([sk])
            return
        _session_list_version.set(_session_list_version.get() + 1)  # HOM-53
        ui.modal_remove()
        _forget_runs_of([sk])
        _clear_view_of([sk])
        n_copies = removed.copies.files if removed is not None else 0
        _notify(f"🗑 Session deleted: {sk[:24]}…" + (f" ({n_copies} data file(s) of its folder deleted with it)" if n_copies else ""), type="message", duration=4)
        _forget_deleted_copies([sk])

    # W7 (D-0954, D-1028; PROVISIONAL words): "Start a new session on the new template", the second button of the notice of a changed template (`template_notice_handlers.py`). A session of this template
    # on these data exists (it is the one the view is on, D-0999), so the app first asks to delete it, naming its audit steps; only the yes deletes it and starts the new one on the template as it is
    # now. Cancel (or closing the question) changes nothing. The logic is `template_notice.start_new_session`; this is the wiring of the question, the tidying a deletion needs, and the view.
    _new_session_asked: dict[str, str] = {}
    _new_session_clicks = {"n": 0}

    @reactive.Effect
    def _ask_new_session_on_template():
        if session_manager is None or orchestrator is None or safe_input is None:
            return
        clicks = int(safe_input(input, template_notice.NEW_SESSION_BUTTON, 0) or 0)
        previous, _new_session_clicks["n"] = _new_session_clicks["n"], clicks      # a button drawn again sends 0; `button_count.js` keeps its next click higher (`_is_new_click`)
        if clicks <= previous:
            return
        with reactive.isolate():
            recipe_id = _open_recipe_id()
            try:
                run = orchestrator.recipe_run(recipe_id) if recipe_id else None
            except Exception:      # noqa: BLE001 - a session whose copy cannot be used: the theater says why
                run = None
            if run is None or not run.session_id:
                _notify("There is no session of this template on these data to replace, so nothing was asked.", type="warning", duration=8)
                return
            sk = run.session_id
            _new_session_asked.update(sk=sk, recipe=recipe_id)
            mapping = orchestrator.session_files(recipe_id)
            question = template_notice.new_session_question(session_manager, sk, mapping)
            lines = template_notice.question_lines(question, sessions_offered=bootloader.is_enabled("session_management_enabled"))
            ui.modal_show(dialogs.modal(
                ui.p(lines[0], id="template_new_session_question"),
                ui.p(lines[1]),
                ui.p(lines[2], id="template_new_session_data"),
                title="Start a new session on the new template?",
                easy_close=True,
                footer=ui.TagList(
                    ui.modal_button("Cancel"),
                    ui.input_action_button("session_start_for_new_template", "Start the new session", class_="btn btn-sm"),
                ),
            ))

    @reactive.Effect
    @reactive.event(input.session_start_for_new_template)
    @_notify.as_one_result
    def _start_new_session_on_template():
        sk, recipe_id = _new_session_asked.pop("sk", None), _new_session_asked.pop("recipe", None)
        ui.modal_remove()
        if session_manager is None or orchestrator is None or home_state is None or sk is None or not recipe_id:
            return
        try:
            started = template_notice.start_new_session(session_manager, orchestrator, sk, recipe_id, recipe_copy.template_file(orchestrator, recipe_id), bootloader.copy_gate)
        except template_notice.NewSessionRefused as exc:
            _notify(f"No new session was started and nothing was changed: {exc}.", type="warning", duration=12)
            return
        except Exception as exc:      # noqa: BLE001 - never silent
            _notify(notice(f"No new session was started ({sk[:24]} is unchanged)", f"check the Session panel {WHERE_NO_SESSION_PANEL} and choose again", exc), type="error", duration=12)
            return
        # the view holds the old session's steps in memory: they are saved in the session (every Add and removal writes a save), so leaving it loses nothing; a Restore brings them back
        _clear_view_of([sk], tell=False)
        _session_list_version.set(_session_list_version.get() + 1)
        if recipe_run_version is not None:
            recipe_run_version.set(recipe_run_version.get() + 1)
        if started.data_changed and data_refresh_trigger is not None:
            data_refresh_trigger.set(data_refresh_trigger.get() + 1)
        kept = (" (see the Session panel; Restore reopens it on its own copy of the old template)" if bootloader.is_enabled("session_management_enabled") else "")
        _notify(f"The old session {sk[:24]} stays as it is{kept}. A new session starts on the template as it is now, with no audit steps and no data: its tables wait for their files.",
                type="message", duration=12)

    # HOM-54: confirm-before-destroy, same ui.modal/modal_button/modal_show/modal_remove
    # pattern as the propagation modal in filter_and_audit_handlers.py.
    @_panel_effect
    @reactive.event(input.session_delete_all_btn)
    def _show_delete_all_confirm():
        if session_manager is None:
            return
        listed = session_manager.list_all_sessions()
        count = len(listed)
        if not session_manager.writable:
            _notify(session_manager.not_writable_text(), type="warning", duration=8)
            return
        try:
            copies = session_manager.session_contents([x["session_id"] for x in listed])
        except Exception:      # noqa: BLE001 - information only
            copies = None
        ui.modal_show(dialogs.modal(
            ui.p(f"This permanently deletes all {count} saved session(s). This cannot be undone."),
            ui.p(audit_log.delete_notice(""), class_="text-muted spv-text-sm"),            # D-0683
            ui.p(NEWER_DELETED_WORDS, class_="spv-changed-elsewhere") if any(_holds_newer(x["session_id"]) for x in listed) else None,
            _copies_block(copies, "in all these sessions"),
            title="Delete all sessions?",
            easy_close=True,
            footer=ui.TagList(
                ui.modal_button("Cancel"),
                ui.input_action_button(
                    "session_delete_all_confirm", "Delete All",
                    class_="btn btn-outline-danger btn-sm",
                ),
            ),
        ))

    @_panel_effect
    @reactive.event(input.session_delete_all_confirm)
    @_notify.as_one_result
    def _handle_delete_all_confirmed():
        if session_manager is None:
            return
        _listed_before = session_manager.list_all_sessions()
        _all_ids = [x["session_id"] for x in _listed_before]
        try:
            n = session_manager.delete_all_sessions()
        except Exception as exc:
            # what was and was not deleted, in plain words; the sessions that were deleted are gone from the list at once
            _session_list_version.set(_session_list_version.get() + 1)
            ui.modal_remove()
            _forget_runs_of(getattr(exc, "deleted", None) or [])
            _clear_view_of(getattr(exc, "deleted", None) or [])
            _forget_deleted_copies(getattr(exc, "deleted", None) or [])
            _leave_partly_deleted([key for key, error in getattr(exc, "failed", None) or [] if getattr(error, "partial", False)])
            if isinstance(exc, SessionDeleteError):
                labels = {x["session_id"]: x.get("label") for x in _listed_before}
                stayed = "; ".join(f"{labels.get(key) or key[:24]} ({error})" for key, error in exc.failed)
                what = f"{len(exc.deleted)} session(s) were deleted; {len(exc.failed)} could not be deleted: {stayed}"
                cause = None
                remedy = "do what is said for each session above"
            else:
                what = "The sessions could not be deleted; it is not known how many are still there"
                cause = exc
                remedy = "close any program that uses the session folders, check that they can be written and click Delete All Sessions again"
            _notify("❌ " + notice(what, remedy, cause), type="error", duration=12)
            return
        _session_list_version.set(_session_list_version.get() + 1)  # HOM-53
        ui.modal_remove()
        _forget_runs_of(_all_ids)
        _clear_view_of(_all_ids)
        _notify(f"🗑 Deleted {n} session(s).", type="message", duration=4)
        _forget_deleted_copies(_all_ids)

    def _tell_skipped_saves(skipped_saves: list[dict], restored: dict | None) -> None:
        """A save that cannot be read is still skipped; the user is told which one, why, and what was restored instead (D-0050).

        File names hold their time stamp, so a skipped name that sorts after the restored one is a NEWER save."""
        for item in skipped_saves:
            if restored is None:
                what = (f"The save {item['name']} of this session could not be read and was skipped; no readable save is left, "
                        "so nothing was restored and the audit steps in this view are unchanged")
            elif item["name"] > Path(restored["file"]).name:
                what = (f"The newest save {item['name']} of this session could not be read and was skipped; the OLDER save of "
                        f"{restored.get('saved_at', '')[:16]} was restored instead")
            else:
                what = f"The older save {item['name']} of this session could not be read and was skipped"
            remedy = (("check the audit steps of this view before you go on; " if restored is None
                       else "check the restored audit steps before you go on; ")
                      + "the damaged file stays in the session folder, keep it or delete it by hand")
            _notify("⚠️ " + notice(what, remedy, item["reason"]), type="warning", duration=12)

    def _open_recipe_id() -> str:
        """The id of the recipe open in this view: the recipe box, or the deployment's default when the box is hidden."""
        finder = getattr(bootloader, "get_default_data_analysis_recipe", None)
        reported = safe_input(input, "data_analysis_recipe_id", None) if safe_input is not None else None
        return recipe_choice(reported, finder() if finder else None) or ""

    def _copy_run_for(ghost: dict, t3_ghosts: list, session_id: str):
        """`(run, refusal)` for a Restore (W2): a session always runs on its OWN flat copy of its template (D-0954, D-0975), whatever the template on disk is now. `run` is the run on that
        copy; `refusal` is the one plain line when the copy cannot be used (gone or changed outside the app, or not carried by a session zip: D-0960, the Restore is refused and nothing is
        applied) or when the newest save was not made on it (a save edited by hand or copied from another session)."""
        if orchestrator is None:
            return None, None
        try:
            copy = recipe_copy.read_kept(session_manager.folder_of(session_id), sr.copy_record(ghost))
        except recipe_copy.CopyError as exc:
            return None, notice(
                f"This session cannot run: {exc}. Nothing was restored",
                "a session works only on its own copy of the template and is never moved to the template file; delete this session in the Session panel and start again from the template")
        saved = (t3_ghosts[0].get("data_analysis_recipe_sha256") if t3_ghosts else "") or ""
        if saved and saved != copy.sha256:
            return None, notice(
                "The newest save of this session was not made on the session's copy of its template (the save was edited by hand or comes from another session). Nothing was restored",
                "check the session folder; delete this session in the Session panel if you do not know where the save comes from")
        # D-1313: the copy is judged by the recipe check with the profile `audit` before the session is opened (it may hold audit steps); a copy that fails is refused, nothing is applied
        stored = session_data.path_in(session_manager.folder_of(session_id), sr.copy_record(ghost).get("copy_path"))      # `read_kept` has just checked that it is inside the folder
        check_refusal = recipe_copy.copy_check_refusal(stored, "restored")
        if check_refusal:
            return None, check_refusal
        return recipe_copy.run_on_session(session_manager.folder_of(session_id), copy, sr.copy_record(ghost), session_id), None      # W4a: the file in the session folder runs

    def _record_restore(session_id: str, outcome: str, detail: str, **fields) -> None:
        """S4: the event `restore` in the register of the session, whether the Restore went through (`outcome` "restored") or was refused ("refused"); `detail` is one plain sentence.
        A record that cannot be written is told (D-0050), never dropped in silence, and never stops the Restore."""
        try:
            session_manager.add_event(session_id, "restore", outcome=outcome, detail=detail, **fields)
        except Exception as exc:      # noqa: BLE001 - the Restore itself must not fail because its record could not be written
            _notify("⚠️ " + notice(f"The record of this Restore could not be written in session {session_id[:24]}",
                                   "check that the user data folder can be written; the Restore itself is not affected", exc), type="warning", duration=10)

    def _view_is_on(recipe_id: str, session_id: str) -> None:
        """A Restore went through: of the sessions that hold the same data, this one is meant (item 633), and an asked-for new session is given up."""
        if orchestrator is not None and recipe_id:
            orchestrator.use_session(recipe_id, session_id)
            orchestrator.new_session_complete(recipe_id)

    def _restore_checks(ghost: dict, session_id: str, recipe_id: str, t3_ghosts: list, run_before):
        """Every check that decides whether a Restore goes through, after the versions: `(run, wanted, current_files)`, or None when it is refused (told and recorded; nothing of
        the view is changed). `recipe_id` is the session's recipe, open or not. `run_before` is the run the view holds for it, put back after the data is read with the session's
        own files. `wanted`: the files the view is to read (None: nothing to switch)."""
        # S5: a copy the app kept of the session's DATA that is gone or changed is refused first, naming the file (D-0744); the copy of the template is checked after it.
        if orchestrator is not None and recipe_id:
            from app.modules.session_data import stored_data_problem as _stored_data_problem
            _store_problem = _stored_data_problem(ghost, session_manager.folder_of(session_id), (t3_ghosts[0].get("metadata_version") if t3_ghosts else None) or None,
                                                 uploads=Uploads.of_setup(bootloader.is_enabled))
            if _store_problem:
                _record_restore(session_id, "refused", "refused: a copy the app kept of the session's data is gone or changed (nothing was applied)")
                _notify("❌ " + _store_problem, type="error", duration=20)
                return None

        # W2 (D-0954, D-0975, D-0960): a session runs on its own flat copy of its template. A copy that cannot be used refuses the Restore with one plain line, nothing is applied.
        run, run_refusal = _copy_run_for(ghost, t3_ghosts, session_id)
        if run_refusal:
            _record_restore(session_id, "refused", "refused: the session's copy of its template cannot be used, does not pass the recipe check, or the save was not made on it (nothing was applied)")
            _notify("❌ " + run_refusal, type="error", duration=25)
            return None

        # S5: the session reads its OWN data: the copies the app kept of its uploads (checked here, at Restore, D-0744: a copy that is gone or changed is refused,
        # named by its file name and date), and its other tables at their usual place. The view is switched to them only when the Restore goes through.
        wanted = None
        with reactive.isolate():
            current_files = home_state.get().get("data_files")
        if orchestrator is not None and recipe_id:
            from app.modules.session_data import session_files_of_register
            from app.modules.session_manager import files_now
            # S7: the metadata the newest save was made on is the one read again (a reload made the recipe's own metadata current in the register); its copies were checked above
            saved_metadata = (t3_ghosts[0].get("metadata_version") if t3_ghosts else None) or None
            wanted = session_files_of_register(ghost, session_manager.folder_of(session_id), saved_metadata)
            before = orchestrator.session_files(recipe_id)
            orchestrator.set_session_files(recipe_id, wanted)
            orchestrator.set_recipe_run(recipe_id, run)      # W2: the files are read as the session's copy names them; the view's own run is put back below (`finally`)
            try:
                current_files = files_now(orchestrator, recipe_id)
            except Exception as exc:      # noqa: BLE001 - told, and the view keeps the data it had
                current_files = None
                _notify("⚠️ " + notice("The data of this session could not be read", "check the files named below and restore again", exc), type="warning", duration=12)
            finally:
                orchestrator.set_session_files(recipe_id, before)      # switched for good only when the Restore goes through (below)
                orchestrator.set_recipe_run(recipe_id, run_before)
            if wanted == before:
                wanted = None      # nothing to switch

        # G1 (Eve 2026-11-28): audit steps never mix across data. A session made on other data is refused: nothing of it is put into the state.
        # Compared: the main data the register recorded with the files this view reads with the session's own data (S5), `session_register.data_problem`.
        data_refusal = session_data_refusal(ghost, current_files, uploads=Uploads.of_setup(bootloader.is_enabled))
        if data_refusal:
            _record_restore(session_id, "refused", "refused: the data now loaded is not the data of the session (nothing was applied)")
            _notify("❌ " + data_refusal, type="error", duration=20)
            return None

        # The save's own main data hash against the register's: refused before anything is said or applied (a file moved or edited by hand).
        if t3_ghosts:
            save_refusal = save_data_refusal(ghost, t3_ghosts[0])
            if save_refusal:
                _record_restore(session_id, "refused", "refused: the save was not made on the data of the session (nothing was applied)")
                _notify("❌ " + save_refusal, type="error", duration=20)
                return None

        # D-1296 (REPRO-RESTORE-HASH-1): the audit steps of the save must match their recorded hash, and a save with no hash is refused too; refused before anything is applied,
        # as the data and the recipe are. The files of a session are not to be edited by hand.
        if t3_ghosts:
            hash_refusal = steps_hash_refusal(ghost, t3_ghosts[0])
            if hash_refusal:
                _record_restore(session_id, "refused", "refused: the audit steps of the save do not match their checksum (nothing was applied)")
                _notify("❌ " + hash_refusal, type="error", duration=20)
                return None
        return run, wanted, current_files

    @reactive.Effect
    @reactive.event(input.session_load_newest)      # `changed_elsewhere.LOAD_ID`
    def _load_newest():
        """Item 665: read the open session again, as it is on disk now."""
        ui.modal_remove()
        session_id = (home_state.get() or {}).get("session_id") or "" if home_state is not None else ""
        if session_id:
            _restore_session(session_id, newest=True)

    _pending_own_copy: reactive.Value = reactive.Value(None)      # (session id, recipe id) of a Restore waiting for the selector to reach the session's own copy (D-1252)

    def _open_on_own_copy(ghost: dict, session_id: str, saved_id: str, ask=None) -> None:
        """The session's recipe is not the open one (D-1252, Eve 2026-12-21). The Restore runs the session on its own copy (the checks that decide whether it may run are the same ones, D-0960):
        a version or a copy that is refused refuses here and the view is not touched; otherwise, when the deployment has no template of that recipe, it is listed in this view as running only on
        the session's copy; the selector moves to it (a template that is listed stays a template: the view runs the session's copy of it), and the Restore goes on when the selector has
        reached it (`_continue_own_copy_restore`)."""
        from app.modules.session_manager import LegacySessionError
        try:
            t3_ghosts, _skipped = session_manager.scan_t3_ghosts(session_id)
        except LegacySessionError as exc:
            _notify(f"❌ {exc}", type="error", duration=12)
            return
        version_refusal = session_version_refusal(ghost, t3_ghosts[0] if t3_ghosts else None)
        if version_refusal:
            _record_restore(session_id, "refused", "refused: the session was made with another app, polars or plotnine version (nothing was applied)")
            _notify("❌ " + version_refusal, type="error", duration=25)
            return
        # RESTORE-REFUSAL-LEAVES-VIEW: EVERY check is made before anything of the view is switched (as the imports of ADR-108: all checks first, then all or nothing), so a
        # refused Restore leaves HOME exactly as it was: the recipe, the mode, the audit steps and the table shown. The data check reads the session's recipe on the session's
        # copy, so the recipe is listed for that reading and taken out again when the Restore is refused.
        added = saved_id not in bootloader.available_data_analysis_recipes and not orchestrator.is_copy_only(saved_id)
        if added:
            orchestrator.add_copy_only(saved_id)      # no usable template in this deployment: the recipe is listed only while the view runs it (D-1252)
        checked = None
        try:
            checked = _restore_checks(ghost, session_id, saved_id, t3_ghosts, orchestrator.held_run(saved_id))
        finally:
            if checked is None and added:
                orchestrator.remove_copy_only(saved_id)
        if checked is None:
            return
        if ask is not None and ask():      # D-1706: the checks passed; nothing is switched until she agrees
            if added:
                orchestrator.remove_copy_only(saved_id)
            return
        run = checked[0]
        orchestrator.set_recipe_run(saved_id, run)
        _pending_own_copy.set((session_id, saved_id))
        ui.update_select("data_analysis_recipe_id", choices=bootloader.recipe_selector_choices(orchestrator.listed_recipes(bootloader.available_data_analysis_recipes), copy_only=orchestrator.copy_only),
                         selected=saved_id)

    @reactive.Effect
    def _continue_own_copy_restore():
        """Goes on with a Restore that moved the view to the session's own copy, once the selector holds that recipe (the readers of the recipe then read it)."""
        open_id = _open_recipe_id()
        with reactive.isolate():
            pending = _pending_own_copy.get()
            if not pending or open_id != pending[1]:
                return
            _pending_own_copy.set(None)
            _restore_session(pending[0])

    @_notify.as_one_result
    def _restore_session(session_id: str, ask=None, newest: bool = False) -> None:
        """Run T1/T2 restore + open T3 ghost picker notification. `ask()` (D-1706) is called once every check has passed; True: the Restore stops here, nothing switched.
        `newest` (item 665, "Load the newest state"): the metadata the session holds now is read, also when it was changed after the newest save."""
        if session_manager is None or home_state is None:
            return

        from app.modules.session_manager import LegacySessionError
        try:
            ghost = session_manager.read_register(session_id)
        except LegacySessionError as exc:
            _notify(f"❌ {exc}", type="error", duration=12)
            return
        if ghost is None:
            _notify("❌ Session assembly record not found.", type="error", duration=6)
            return

        # Eve 2026-12-21 (D-0317, first half, retired and replaced by D-1696; D-1252 extended): a session runs on its OWN copy of its recipe whatever recipe is open and whether or not the deployment lists the
        # recipe (the listed ones are templates; everything of the session is in the session). The view is moved to the session's recipe first, then this Restore goes on. The checks that
        # decide whether the session may run (versions, the copy, the data copies) are the same ones and run in `_open_on_own_copy` and below.
        saved_id = ghost.get("data_analysis_recipe_id") or ""
        if not saved_id:
            _record_restore(session_id, "refused", "refused: the session does not say which recipe it belongs to")
            _notify("❌ " + f"Session {ghost.get('label') or session_id} does not say which recipe it belongs to, so it cannot be restored. Delete it and start a new session.", type="error", duration=12)
            return
        if orchestrator is not None and saved_id != _open_recipe_id():
            _open_on_own_copy(ghost, session_id, saved_id, ask)
            return

        # The saves of the session, scanned before anything is compared: the newest save's own hashes are compared with the session's copy of its template (W2).
        try:
            t3_ghosts, skipped_saves = session_manager.scan_t3_ghosts(session_id)
        except LegacySessionError as exc:
            _notify(f"❌ {exc}", type="error", duration=12)
            return

        if newest and t3_ghosts:
            t3_ghosts = [{**t3_ghosts[0], "metadata_version": ghost.get("current_metadata_version")}, *t3_ghosts[1:]]

        # W1 (D-0956, D-0961, D-0962): a session made with another app, polars or plotnine version is refused, nothing applied; the user deletes it (no conversion). The commit is never compared.
        # A session with no versions recorded (made before W1) is refused the same way (W8, question 66 option b).
        version_refusal = session_version_refusal(ghost, t3_ghosts[0] if t3_ghosts else None)
        if version_refusal:
            _record_restore(session_id, "refused", "refused: the session was made with another app, polars or plotnine version (nothing was applied)")
            _notify("❌ " + version_refusal, type="error", duration=25)
            return

        state = home_state.get()
        recipe_id = _open_recipe_id()
        try:
            run_before = orchestrator.recipe_run(recipe_id) if (orchestrator is not None and recipe_id) else None
        except Exception:      # noqa: BLE001 - the view had no usable copy (`recipe_copy.CopyError`): nothing to put back but "none"
            run_before = None
        checked = _restore_checks(ghost, session_id, recipe_id, t3_ghosts, run_before)
        if checked is None:
            return
        if ask is not None and ask():      # D-1706: nothing of the view is switched yet
            return
        run, wanted, current_files = checked

        def _switch_data() -> None:
            """S5: the view reads the session's own data from now on (called when the Restore goes through)."""
            if wanted is None:
                return
            orchestrator.set_session_files(recipe_id, wanted)
            if run is not None:
                orchestrator.set_recipe_run(recipe_id, run)      # W2: the new files forget the run; the restored session runs its own copy
            if recipe_run_version is not None:
                # `active_cfg` (and so every reader of the recipe) decides from these files whether the recipe is usable; it depends on this value and not on the files. A view
                # that had no data (after the deletion of its session) must not keep the empty recipe it computed then (walk 2026-12-05, finding 5).
                recipe_run_version.set(recipe_run_version.get() + 1)
            if data_refresh_trigger is not None:
                data_refresh_trigger.set(data_refresh_trigger.get() + 1)
            names = ", ".join(f"{t}: '{f.original_name}'" for t, f in sorted(wanted.items())) or "the template's own files"
            _notify(f"The data of this session is loaded: {names}.", type="message", duration=8)

        def _switch_recipe_run() -> None:
            """W2: the view runs the restored session's own copy of its template from now on (called when the Restore goes through). Published only when its file is another (comments included)."""
            if orchestrator is None or not recipe_id or run is None:
                return
            orchestrator.set_recipe_run(recipe_id, run)
            if not recipe_copy.other_text(run_before, run):
                return
            if recipe_run_version is not None:
                recipe_run_version.set(recipe_run_version.get() + 1)
            if data_refresh_trigger is not None:
                data_refresh_trigger.set(data_refresh_trigger.get() + 1)
            _notify(recipe_copy.run_banner_words(run), type="message", duration=12)

        # The metadata is updatable (Eve 2026-11-28): when only it differs the session is restored and the user is told; the recipe is run again with the new
        # metadata and the audit steps are applied again (a step that cannot run is shown by the audit's own error, never dropped).
        _saved_version = (t3_ghosts[0].get("metadata_version") if t3_ghosts else None) or None
        metadata_change = session_metadata_change(ghost, current_files, _saved_version)
        if metadata_change:
            _notify("⚠️ " + notice(
                f"This session was saved with other metadata ({session_metadata_words(ghost, current_files, _saved_version)}). Its audit steps were restored and are applied again on "
                "the data with the new metadata and re-measured (S7)",
                "check the cards in the audit panel: a step that cannot run on the new metadata is set aside in red and not applied"), type="warning", duration=15)

        _tell_skipped_saves(skipped_saves, t3_ghosts[0] if t3_ghosts else None)
        if t3_ghosts:
            # Restore the most recent save into home_state: the audit steps are ONE flat list (`audit_pipeline`, each step with its `place`); a file of another format number never gets here
            # (every reader refuses it as a whole, D-0312).
            latest = t3_ghosts[0]
            steps = latest.get("audit_pipeline") or []

            # NA-RULE-63: steps made before the choice `na` existed are carried as "remove", what they always
            # did.
            steps = normalise_audit_steps(steps)
            # W2: the drop rules below read the recipe the steps are applied to (the session's copy), and that recipe is there only once the session's data is: a view that has
            # read none yet (Continue in the list of sessions) holds an empty stand-in, on which nothing would be judged. So both are switched in first.
            files_before = orchestrator.session_files(recipe_id) if (wanted is not None) else None
            _switch_recipe_run()
            _switch_data()
            # D-0297, by place (D-0358): a stored step that drops a column a join still needs is not restored (a file saved before the rule, or written by hand); the rest
            # is, and the user is told which step and why. The recipe is the open one.
            try:
                steps, refused_key_drops = split_key_drops(steps, recipe_raw() if recipe_raw is not None else None, recipe_plans() if recipe_plans is not None else None)
            except PlanComposerBug:
                if orchestrator is not None and recipe_id and (wanted is not None or run is not None):
                    # nothing is restored: the view gets back the data it read and then the copy it ran (W2). In this order: other data
                    # files forget the held run
                    if wanted is not None:
                        orchestrator.set_session_files(recipe_id, files_before)
                    orchestrator.set_recipe_run(recipe_id, run_before)
                    for changed in (recipe_run_version, data_refresh_trigger):
                        if changed is not None:
                            changed.set(changed.get() + 1)
                return      # the plain notice was shown by `recipe_plans` (an error of the app): nothing is restored
            if refused_key_drops:
                _kept_ids = {n.get("id") for n in steps}
                _notify("⚠️ " + key_drop_notice(refused_key_drops, len(_kept_ids)), type="warning", duration=15)
            new_state = {
                **state,
                "audit_pipeline": steps,
                "plot_overrides": latest.get("plot_overrides", {}),
                "session_id": session_id,                    # saves go on in the session that was restored
                "t3_ghost_file": latest.get("file", ""),
                "t3_ghost_saved_at": latest.get("saved_at", ""),
            }
            if steps_restored is not None:
                steps_restored()      # the boxes of the right panel that hold these steps open (item 495)
            session_manager.loaded(ghost)      # item 665: this page holds the session as it is on disk now
            home_state.set(new_state)
            _view_is_on(recipe_id, session_id)
            saved_log = latest.get("notification_log", [])
            if saved_log and notification_log is not None:
                from app.shared.notices import restore_home_lines
                notification_log.set(restore_home_lines(notification_log.get(), saved_log))      # D-1412: a session holds HOME's lines only
            _record_restore(session_id, "restored", f"restored the save of {str(latest.get('saved_at') or '')[:16].replace('T', ' ')} with {len({n.get('id') for n in steps})} step(s)",
                            save=Path(str(latest.get("file") or "")).name, steps=len({n.get("id") for n in steps}),
                            recipe=(f"ran on the session's copy of the template (hash of what the recipe says, comments not counted: {run.content_sha256[:12]})" if run else "ran on the template in the list"))
            log_warning = record_restored(session_manager.location_4, new_state, _open_recipe_id(), len(steps))       # the audit log says that the session was restored (D-0679)
            if log_warning:
                _notify(log_warning, type="warning", duration=10)
            if orchestrator is not None and orchestrator.is_copy_only(recipe_id):
                _notify(recipe_copy.template_absent_words(recipe_id), type="warning", duration=15)      # D-1252
            _notify(
                f"✅ Session restored ({latest.get('saved_at','')[:16]}). "
                f"{len(t3_ghosts)} save(s) available for this batch.",
                type="message", duration=6,
            )
        else:
            _switch_recipe_run()
            _switch_data()      # S5: no steps to put into the view, but its data is the session's: HOME's sync moves the view to it
            # item 633: another session may hold the same data, so the data alone do not move the view: say which session is meant and let HOME's sync follow (it sets the steps of the session left aside)
            moved = (state.get("session_id") or "") not in ("", session_id)
            session_manager.loaded(ghost)
            _view_is_on(recipe_id, session_id)
            if state.get("session_id") != session_id and data_refresh_trigger is not None:
                data_refresh_trigger.set(data_refresh_trigger.get() + 1)
            _record_restore(session_id, "restored", "restored: the session has no saved audit steps, nothing was put into the view", steps=0,
                            recipe=(f"ran on the session's copy of the template (hash of what the recipe says, comments not counted: {run.content_sha256[:12]})" if run else "ran on the template in the list"))
            if orchestrator is not None and orchestrator.is_copy_only(recipe_id):
                _notify(recipe_copy.template_absent_words(recipe_id), type="warning", duration=15)      # D-1252
            _notify(
                "✅ Session restored. It has no saved audit steps." if moved else
                "✅ Assembly session found. It has no saved audit steps, so nothing was restored and the audit steps in this "
                "view are unchanged.",
                type="message", duration=5,
            )

    # The two outputs of the panel: `render` registers what it wraps, so it is not called where the panel is off.
    if _panel_on:
        output(render.ui(session_management_ui))
        render.download(filename=lambda: _active_session_export_filename())(session_export_active)
