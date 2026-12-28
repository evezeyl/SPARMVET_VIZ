"""app/handlers/data_import_handlers.py
Data Import accordion panel — testing_mode-aware data path display + ingestion slots.

New in Phase 25-F (ADR-052). Replaces the data ingestion slots that previously
lived in system_tools_ui.

Two-Category Law (ADR-045): this module contains @render.* / @reactive.*
decorators only. It MUST NOT be imported by non-Shiny contexts.

Display rules
-------------
- testing_mode == False  (pipeline-static, pipeline-exploration-simple):
    Read-only display of the configured/injected data paths derived from
    the active data analysis recipe's data_schemas. The user cannot override paths;
    they are fixed by the deployment configuration.
- testing_mode == True   (developer, qa, pipeline-exploration-advanced,
    standalone):
    The same listing, under the title "Files in use:", accompanied by
    the data analysis recipe replacement upload (gated by metadata_ingestion_enabled)
    and the multi-file ingestion slot (gated by data_ingestion_enabled).

Reactive value passed in: active_cfg (so the listing refreshes on switch of the data analysis recipe
switch).
"""

from __future__ import annotations

# @deps
# provides: function:define_data_import_server, function:kept_file_words, function:import_error_block, output:data_import_ui, output:data_import_assignment_ui, output:data_import_result_ui
# consumes: app/modules/orchestrator.py (session_files: the copies this view reads), app/modules/data_import_check.py (the check, and the copy kept in the view's intake folder, W4a), app/modules/data_import_session.py (S8: what an Apply of other main data does to the session, told before Apply), app/modules/session_manager.py (files_now), app/src/bootloader.py (get_app_folder("tables")), shiny
# consumed_by: app/handlers/home_theater.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-045, .claude/knowledge/architecture_decisions.md#ADR-052
# @end_deps

from pathlib import Path

from shiny import reactive, render, ui

from app.shared import dialogs
from app.handlers.recipe_gate_handlers import view_data_status
from app.modules.changed_elsewhere import refuse_if_changed
from app.modules.recipe_open import RECIPE_CANNOT_OPEN
from app.modules.recipe_start import recipe_choice
from app.modules import data_import_session as dis
from app.modules.session_choice import several_hold_the_data
from app.modules.data_import_check import Candidate, apply_import, check_candidates, missing_copies, offered_tables, picker_accept, refresh_replaced
from app.src.bootloader import bootloader
from utils.id_completion import METADATA_ID



def import_error_block(error: str):
    """Readable banner for a rejected import file (issue #14).

    The check joins the reason and the way out with " — "; show them on separate lines so the
    reason and the suggestion are easy to tell apart. Style: .spv-import-error.
    """
    message, _, hint = error.partition(" — ")
    parts = [ui.div(message, class_="spv-import-error-message")]
    if hint:
        parts.append(ui.div(hint, class_="spv-import-error-hint"))
    return ui.div(*parts, class_="spv-import-error", role="alert")

def kept_file_words(kept) -> str:
    """The line of the Data Import file list for a table read from a copy the app keeps (PROVISIONAL words): an upload says "your upload", the example data of a template
    (W4b, D-0967) says it is the template's example data and not the user's own file."""
    if getattr(kept, "origin", "uploaded") == "example":
        return f"example data of the template '{kept.original_name}', kept by the app (not your own file)"
    return f"your upload '{kept.original_name}', kept by the app"


def define_data_import_server(input, output, session, *,
                              orchestrator, active_cfg, safe_input,
                              data_refresh_trigger=None,
                              notification_log=None,
                              home_state=None,
                              session_manager=None,
                              update_report=None,
                              recipe_run_version=None,
                              areas_epoch=None,
                              home_visits=None):
    """Register the Data Import panel render handler.

    Parameters
    ----------
    orchestrator : DataOrchestrator
    active_cfg : reactive.Calc
    safe_input : callable
    data_refresh_trigger : reactive.Value[int] | None
        Increment after a successful import to invalidate plot renders.
    home_state : reactive.Value[dict] | None
        Not read any more (S5): the record of an upload is the per-session mapping of the orchestrator (one per recipe), which HOME's sync reads. Kept in the
        signature for the callers.
    session_manager : SessionManager | None
        S8: read only, to tell the user, before Apply, what an upload of other main data does to the session (its registers are looked up, never written here).
    update_report : reactive.Value[dict | None] | None
        S7: the result of the last metadata update (D-0987): this panel writes the check of the file (the file, the warning that it is not complete); HOME's effect of the update
        (`metadata_update_handlers`) adds the steps applied again, re-measured or set aside; `data_import_result_ui` shows both.
    """
    from app.shared.notices import make_notifier
    _notify = make_notifier(notification_log, "data_import")

    # Pending upload state: list of {name, tmp_path, ds_id, error}
    _import_pending: reactive.Value[list] = reactive.Value([])

    @output
    @render.ui
    def data_import_files_ui():
        """The file each table is read from now. Redrawn when the data or the session changes: before, it was drawn once per recipe and still named the
        example data after an upload that started a new session."""
        active_cfg()
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()
        if home_state is not None:
            home_state.get()
        data_analysis_recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        try:
            source_files = orchestrator.get_source_files(data_analysis_recipe_id) if data_analysis_recipe_id else {}
        except Exception:
            source_files = {}

        kept = orchestrator.session_files(data_analysis_recipe_id) if data_analysis_recipe_id else {}
        # While HOME waits for the choice of a session no table can be looked up (nothing of the template is opened): the files the view holds are listed by their names
        waiting = not source_files and bool(data_analysis_recipe_id) and orchestrator.awaiting_choice(data_analysis_recipe_id) is not None
        if waiting:
            source_files = dict.fromkeys(kept)
        if source_files:
            # S5: a table this view reads from a copy the app kept of an upload says so, by the name it was uploaded under (the copy in the session's folder is not the user's file)
            file_rows = [
                ui.div(
                    ui.tags.small(
                        f"{ds_id}: ",
                        class_="text-muted fw-semibold spv-text-meta",
                    ),
                    (ui.tags.span(kept_file_words(kept[ds_id]), class_="spv-text-meta spv-word-break")
                     if ds_id in kept else
                     ui.tags.code(
                        str(path),
                        class_="spv-text-meta spv-word-break",
                    )),
                    class_="mb-1",
                )
                for ds_id, path in sorted(source_files.items())
            ]
            files_block = ui.div(
                *file_rows,
                class_="px-2 spv-scroll-sm",
            )
        else:
            files_block = ui.tags.small(
                # PROVISIONAL words
                "The data are loaded; choose a session to see the files." if waiting else "No source files resolved for this data analysis recipe.",
                class_="text-muted px-2 d-block spv-text-meta",
            )
        return files_block

    # ── Main panel UI (stable — refreshes only on data analysis recipe switch) ────────────

    def _offered_tables(schemas) -> list[str]:
        """The tables a file can be uploaded for, by the two upload switches."""
        return offered_tables(schemas, data_on=bootloader.is_enabled("data_ingestion_enabled"), meta_on=bootloader.is_enabled("metadata_ingestion_enabled"))

    @output
    @render.ui
    def data_import_ui():
        cfg = active_cfg()  # subscribe to data analysis recipe switches
        data_analysis_recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        testing_mode = bootloader.get_testing_mode()
        # The file list is an output of its own (it mounts no control, R4): it follows the session the view is on and the data it reads now
        files_block = ui.output_ui("data_import_files_ui")

        if not testing_mode:
            return ui.div(
                ui.tags.small(
                    "🔒 Data paths are set by the deployment configuration (read-only).",
                    class_="text-info d-block mb-1 px-2 spv-text-meta",
                ),
                files_block,
                class_="mb-2 spv-text-sm",
            )

        # ── Testing mode: listing + upload slots + assignment table ──────────
        upload_blocks: list = []

        # IMPORT-UI-1: unified single file input — multi when import_helper on,
        # single (metadata only) when only metadata_ingestion on.
        meta_on = bootloader.is_enabled("metadata_ingestion_enabled")
        ingest_on = bootloader.is_enabled("data_ingestion_enabled")
        if meta_on or ingest_on:
            multi = ingest_on  # allow multiple files only when full ingestion enabled
            try:
                schemas = orchestrator.dataset_schemas(data_analysis_recipe_id) if data_analysis_recipe_id else {}
            except RECIPE_CANNOT_OPEN:      # the panel still offers the two formats; the upload is then refused with the reason (`check_candidates`)
                schemas = {}
            accept = picker_accept(schemas, _offered_tables(schemas))
            hint = (
                "💡 Hold Ctrl (Windows/Linux) or ⌘ Cmd (Mac) to select multiple files."
                if multi else
                "Select a tab-separated (.tsv) file to use as the data of this session (the app keeps a copy; your files are not changed)."
            )
            upload_blocks.append(
                ui.div(
                    ui.tags.small(
                        "Data file(s) — assign each file to a dataset below",
                        class_="text-muted fw-semibold d-block mb-1 spv-text-xxs",
                    ),
                    ui.input_file(
                        "data_import_multi_upload", None,
                        accept=accept, multiple=multi,
                    ),
                    ui.tags.small(hint, class_="text-muted d-block spv-text-micro"),
                    ui.tags.small(
                        "The file must have the column headers the recipe reads from its data file. "
                        "CSV and Excel files are refused: convert them to a tab-separated file first.",
                        class_="text-muted d-block spv-text-micro",
                    ),
                    # Assignment table + Apply rendered separately (stable DOM node)
                    ui.output_ui("data_import_assignment_ui"),
                    # S7: the result of the last metadata update (its own output: it mounts no control, R4)
                    ui.output_ui("data_import_result_ui"),
                    class_="mb-2 px-2",
                )
            )

        return ui.div(
            ui.tags.small(
                "Files in use:",      # PROVISIONAL words
                class_="text-muted d-block mb-1 px-2 spv-text-meta",
            ),
            files_block,
            ui.hr(class_="spv-divider") if upload_blocks else ui.div(),
            *upload_blocks,
            class_="mb-2 spv-text-sm",
        )

    # ── Assignment table (dynamic — reacts to uploads and validation state) ──

    # HOME comes back as it was (HOME-RETURN-STATE, D-0938): the table picked for a waiting file and not applied is a choice only the browser holds. It is taken up again on a
    # return only, and only for the list that was on the page (the same files in the same places, for the same recipe)
    _drawn_waiting: dict = {}

    @output
    @render.ui
    def data_import_assignment_ui():
        pending = _import_pending.get()
        visits = home_visits() if home_visits else 0
        if not pending:
            _drawn_waiting.clear()
            return ui.div()

        active_cfg()  # subscribe to recipe switches
        recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        # The tables come from the recipe the view runs (its schemas), not from active_cfg(): active_cfg() is an empty stand-in while a
        # table has no file yet, which is exactly when the user needs to say which file is which table.
        schemas = orchestrator.dataset_schemas(recipe_id) if recipe_id else {}
        ds_ids = _offered_tables(schemas)
        ds_choices = {d: d for d in ds_ids}
        waiting = (recipe_id, tuple((e["name"], e.get("tmp_path")) for e in pending))
        returned = _drawn_waiting.get("visits") not in (None, visits) and _drawn_waiting.get("waiting") == waiting
        _drawn_waiting.update(visits=visits, waiting=waiting)

        rows = []
        for i, entry in enumerate(pending):
            fname = entry["name"]
            error = entry.get("error", "")
            picked = entry.get("ds_id", "")
            if returned:
                with reactive.isolate():
                    picked = safe_input(input, f"data_import_assign_{i}", picked)
            rows.append(
                ui.div(
                    ui.div(
                        ui.tags.small(fname, class_="text-dark fw-semibold spv-text-xxs spv-word-break"),
                        ui.input_select(
                            f"data_import_assign_{i}", label=None,
                            choices={"": "— select dataset —", **ds_choices},
                            selected=picked if picked in ds_choices else "",
                        ),
                        import_error_block(error) if error else ui.div(),
                        class_="flex-grow-1",
                    ),
                    class_="d-flex flex-column mb-2 p-2 border rounded spv-info-bg",
                )
            )

        return ui.div(
            ui.hr(class_="spv-divider-sm"),
            ui.tags.small("Assign each file to a dataset:",
                          class_="text-muted fw-semibold d-block mb-1 spv-text-xxs"),
            *rows,
            ui.input_action_button(
                "data_import_apply", "✅ Validate & Apply",
                class_="btn-success btn-sm w-100 mt-1",
            ),
            class_="spv-text-sm",
        )

    # ── S7: the result of the last metadata update (D-0987) ─────────────────

    @output
    @render.ui
    def data_import_result_ui():
        """The result of the last metadata update of this view: the file and its warnings (this panel's check), then the audit steps applied again, re-measured or set aside (HOME's
        effect of the update). Reads the report and the state; mounts no input (R4). PROVISIONAL words."""
        report = update_report.get() if update_report is not None else None
        if not report:
            return ui.div()
        # the result belongs to the recipe it was made for: another recipe open in this view shows none (its own session has its own updates)
        if report.get("recipe") and report["recipe"] != recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe()):
            return ui.div()
        # ... and to the session it was made in (a report made before its session had a name is read as the current one's)
        here = (home_state.get().get("session_id") or "") if home_state is not None else ""
        if report.get("session_id") and here and report["session_id"] != here:
            return ui.div()
        title = f"Last metadata update: '{report['file']}'" if report.get("file") else "Last metadata change of this session"
        if report.get("version"):
            title += f" (metadata {report['version']})"
        lines = [ui.div(title, class_="spv-metadata-result-title")]
        lines.extend(ui.div("⚠️ " + w, class_="spv-audit-partial") for w in report.get("warnings") or [])
        lines.extend(ui.div(note) for note in report.get("notes") or [])
        steps = report.get("step_lines")
        if steps is None:
            committed = (home_state.get().get("audit_pipeline") or []) if home_state is not None else []
            steps = ["No audit step to apply again in this session."] if not committed else ["The audit steps are being applied again on this metadata..."]
        for line in steps:
            lines.append(ui.div(line, class_="spv-audit-set-aside" if line.startswith("SET ASIDE") else ""))
        return ui.div(*lines, class_="spv-metadata-result", role="status", id="data_import_result")

    # ── Result lines of the panel (`app/shared/notices.py`) ────────────
    # The result of a metadata update belongs to the recipe, the mode and the session it was made in; a change of those takes it away. The files waiting for their table belong to
    # the recipe they were chosen for: another recipe takes them (and their reasons) away.

    @reactive.Effect
    def _forget_the_result_of_the_update():
        if areas_epoch is not None:
            areas_epoch.get()
        if update_report is not None:
            with reactive.isolate():
                if update_report.get() is not None:
                    update_report.set(None)

    _pending_recipe: dict = {"id": None}

    @reactive.Effect
    def _forget_the_waiting_files_at_a_recipe_change():
        rid = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        before, _pending_recipe["id"] = _pending_recipe["id"], rid
        if before is not None and before != rid:
            with reactive.isolate():
                if _import_pending.get():
                    _import_pending.set([])

    # ── Reactive: capture uploaded files ────────────────────────────────────

    # Positive inclusion (ADR-071): one control serves both kinds of upload (the data files and the metadata file), so its effects exist when one of the two
    # flags is on; what a flag that is off would allow is refused with one plain line (`_kind_refusal`). Both off: nothing of the upload is registered.
    _upload_on = bootloader.is_enabled("metadata_ingestion_enabled") or bootloader.is_enabled("data_ingestion_enabled")

    def _effect_if_on(fn):
        return reactive.Effect(fn) if _upload_on else fn

    def _kind_refusal(candidates: list) -> str | None:
        """The plain sentence when a data file is assigned here and the data upload is off (the control only offers what is on), else None. The metadata
        upload is on wherever anything can be uploaded: no setup has the data upload without it (D-1880)."""
        if not bootloader.is_enabled("data_ingestion_enabled") and any(c.ds_id and c.ds_id != METADATA_ID for c in candidates):
            return ("This app is set up without the upload of data files, so nothing was imported. "
                    "Suggestion: ask the person who runs this app to allow it.")
        return None

    @_effect_if_on
    @reactive.event(input.data_import_multi_upload)
    def _handle_multi_upload():
        files = input.data_import_multi_upload()
        if not files:
            return
        # A file given again under the same name keeps the table chosen for it (the list offers only tables that exist: a table that is gone shows as not chosen)
        with reactive.isolate():
            chosen = {e["name"]: safe_input(input, f"data_import_assign_{i}", e.get("ds_id", "")) for i, e in enumerate(_import_pending.get())}
        entries = [
            {"name": f["name"], "tmp_path": f["datapath"], "ds_id": chosen.get(f["name"], ""), "error": ""}
            for f in files
        ]
        _import_pending.set(entries)

    # ── Reactive: validate + write on Apply ──────────────────────────────────

    # S8 and D-1912: the files of an Apply that waits for the user's yes (other main data: a new session; a metadata file that holds only some values of the data);
    # nothing of them is kept until the yes
    _asked: dict = {}

    def _candidates_of(pending: list) -> list[Candidate]:
        return [
            Candidate(name=entry["name"], tmp_path=Path(entry["tmp_path"]), ds_id=safe_input(input, f"data_import_assign_{i}", ""))
            for i, entry in enumerate(pending)
        ]

    def _session_words(recipe_id: str, stays: bool) -> str:
        """What the upload means for the session, as far as it is true now (PROVISIONAL words). `stays`: the view is on a session and the main data do not change (a metadata update, D-0713,
        or a file of the same bytes): no session is made. Where several sessions hold the new data the app opens none and makes none (item 633)."""
        if stays:
            return "The session stays the same one; no new session is made."
        if (session_manager is not None and getattr(session_manager, "writable", False) and not orchestrator.wants_new_session(recipe_id)
                and several_hold_the_data(session_manager, orchestrator, recipe_id)):
            return "Several sessions already hold this data, so none is opened and none is made: continue one, or start a new one, in the list of sessions."
        return "This data is a session of its own (Session panel)."

    def _impact_of(recipe_id: str, verdicts: list) -> "dis.ImportImpact":
        """What this Apply does to the session (S8), read only. When the files the view reads now cannot be read the impact says so (and asks)."""
        from app.modules.session_manager import files_now
        label = ""
        try:
            sid = (home_state.get().get("session_id") if home_state is not None else "") or ""
            earlier = session_manager.read_register(sid) if (session_manager is not None and sid) else None
            label = (earlier or {}).get("label") or ""
        except Exception:      # noqa: BLE001 - the name is information; the dialog is shown without it
            label = ""
        if missing_copies(orchestrator, recipe_id):
            return dis.ImportImpact(new_session=False)      # the check accepted only the files that write the deleted copies back: the session's data do not change
        try:
            now = files_now(orchestrator, recipe_id)
            hashes = dis.hashes_of_uploads(verdicts)
        except Exception:      # noqa: BLE001 - a kept copy that is gone, a file that cannot be read: told in the dialog, never guessed
            now, hashes = None, {}
        try:
            run = orchestrator.recipe_run(recipe_id)      # D-1062: the session reopened is the one of the template content this view runs (no run: not asked)
            content = run.content_sha256 if run is not None else None
        except Exception:      # noqa: BLE001 - no usable copy: no session is named as reopened
            content = ""
        # item 633: after "Start a new session" no earlier session on these data is opened, so none is looked for
        look = session_manager is not None and not orchestrator.wants_new_session(recipe_id)
        return dis.import_impact(now, verdicts, hashes, recipe_id=recipe_id, content_sha256=content,
                                 sessions_root=(session_manager.root if look else None), earlier_label=label)

    def _ask(title: str, lines: list, confirm_label: str, button_id: str) -> None:
        ui.modal_show(dialogs.modal(
            *[ui.p(line, class_="mb-2") for line in lines],
            title=title,
            easy_close=True,
            footer=ui.TagList(
                ui.modal_button(dis.CANCEL_LABEL),
                # a button of its own click count: an action button drawn again restarts at its old count (as the id warning's buttons)
                ui.tags.button(confirm_label, type="button", class_="btn btn-primary btn-sm", id=button_id,
                               onclick="Shiny.setInputValue('data_import_new_session_yes', Date.now(), {priority: 'event'});"),
            ),
        ))

    def _show_new_session_dialog(impact: "dis.ImportImpact", compared: list) -> None:
        confirm_label = dis.CONFIRM_LABEL_SEVERAL if impact.several else dis.CONFIRM_LABEL_REOPEN if impact.reopens else dis.CONFIRM_LABEL
        _ask(dis.dialog_title(impact), dis.dialog_lines(impact, compared), confirm_label, "data_import_confirm_new_session")

    @_notify.as_one_result
    def _finish(pending: list, candidates: list, verdicts: list | None, *, other_data: bool = False) -> None:
        """Keep the files and make the view read them (the old Apply after the check); a refusal or a copy that cannot be made leaves everything as it was."""
        data_analysis_recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        anchor_dir = bootloader.get_app_folder("tables")
        stays = not other_data and bool(home_state is not None and home_state.get().get("session_id"))      # asked before the Apply when the main data change (`other_data`)

        # item 665: a metadata update of a session that was changed somewhere else is not taken (the files stay listed, to be applied after the newest state is loaded)
        if stays and refuse_if_changed(session_manager, home_state.get().get("session_id") or ""):
            return

        # The check is the ingestion's own read of each file, for its dataset (app/modules/data_import_check.py); every file is checked before any is kept.
        # W4a (D-1034): an accepted file is COPIED into the view's intake folder and this view reads it from there; HOME's sync copies it into the session's own folder. The recipe's
        # own file is never written (D-0720).
        # read BEFORE the copies are made: only a recipe that was waiting for its files is opened again after the upload (a metadata update of an open recipe is not a new run)
        was_waiting = not view_data_status(bootloader, orchestrator, data_analysis_recipe_id).usable
        outcome = apply_import(orchestrator, data_analysis_recipe_id, candidates, orchestrator.intake_dir, verdicts, bootloader.is_enabled("test_lab_enabled"))
        verdicts = outcome.verdicts
        updated = [dict(entry, ds_id=v.ds_id, error=v.error) for entry, v in zip(pending, verdicts)]

        if not outcome.ok:
            _import_pending.set(updated)
            n_err = sum(1 for v in verdicts if not v.ok)
            _notify(
                f"⚠️ Nothing was imported: {n_err} of {len(verdicts)} file(s) cannot be used — see the reasons above. "
                "Fix or re-assign the files and apply again.",
                type="warning", duration=8,
            )
            return

        if outcome.write_error:
            # nothing was kept: no table reads anything new
            _notify(f"⚠️ {outcome.write_error}", type="warning", duration=10)
            return

        # Every table that now reads a kept copy is refreshed; HOME's sync reads the per-session mapping and records the upload in the session (S4, S5)
        if refresh_replaced(outcome, data_analysis_recipe_id, anchor_dir, bootloader.set_cached_asset) and data_refresh_trigger is not None:
            data_refresh_trigger.set(data_refresh_trigger.get() + 1)
        if recipe_run_version is not None and was_waiting:
            # A recipe that waited for its files ("Replace it", then an upload) has its data now: HOME reads the session's copy and opens it again, as after "Continue" (W4b)
            recipe_run_version.set(recipe_run_version.get() + 1)

        _import_pending.set([])
        # PROVISIONAL words (S5): what was kept, by name, and that the user's own files were not touched
        names = "; ".join(f"{v.name} -> {', '.join(v.tables)}" for v in verdicts)
        warnings = [w for v in verdicts for w in v.warnings]
        notes = [n for v in verdicts for n in v.notes]
        # a second copy of the session can still be gone: its table cannot be read, so no plot is promised (PROVISIONAL words)
        gone = sorted({f.original_name or f.rel for f in missing_copies(orchestrator, data_analysis_recipe_id).values()})
        plots = ("Plots are refreshing now." if not gone else
                 f"The copy of {', '.join(repr(n) for n in gone)} is still gone, so what reads it stays empty. Upload the same file again.")
        _notify(
            f"✅ {len(outcome.kept)} file(s) imported and kept by the app; your own files were not changed. {plots} {names}. "
            f"{_session_words(data_analysis_recipe_id, stays)}" + "".join(" " + n for n in notes) + ("".join(" ⚠️ " + w for w in warnings)),
            type="warning" if warnings else "success", duration=15 if warnings else 10,
        )
        # S7: the result of a metadata upload is kept for this panel (D-0987); the steps applied again are added by HOME's effect of the update when the view reads the new file
        meta = next(((v, kept) for v, kept in zip(verdicts, outcome.kept) if v.ds_id == METADATA_ID), None)
        _read_now = ((home_state.get().get("data_files") or {}).get(METADATA_ID) or {}).get("sha256") if home_state is not None else None
        if meta is not None and _read_now and meta[1].sha256 == _read_now:
            # D-1017: an upload of the bytes the session reads now changes nothing: said, never silent (PROVISIONAL words)
            _notify(f"'{meta[0].name}' has the same bytes as the metadata this session reads now: nothing changes (no new version, no table built again).", type="message", duration=10)
        if update_report is not None and meta is not None:
            update_report.set({"recipe": data_analysis_recipe_id, "session_id": (home_state.get().get("session_id") if home_state is not None else "") or "",
                               "sha256": meta[1].sha256, "file": meta[0].name, "warnings": list(meta[0].warnings), "notes": list(meta[0].notes), "step_lines": None, "version": None})

    @_effect_if_on
    @reactive.event(input.data_import_apply)
    def _handle_apply():
        pending = list(_import_pending.get())
        if not pending:
            return
        _asked.clear()
        refusal = _kind_refusal(_candidates_of(pending))
        if refusal:
            _notify(f"⚠️ {refusal}", type="warning", duration=10)
            return

        _notify(
            f"⏳ Checking {len(pending)} file(s) — please wait…",
            type="message", duration=8,
        )

        data_analysis_recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        candidates = _candidates_of(pending)
        verdicts = check_candidates(orchestrator, data_analysis_recipe_id, candidates, bootloader.is_enabled("test_lab_enabled"))
        if all(v.ok for v in verdicts):
            # S8: other main data is another session: the user is told before anything is kept, and says yes or no. A file that fails the check never gets here (it writes nothing, as before).
            impact = _impact_of(data_analysis_recipe_id, verdicts)
            compared = [line for v in verdicts for line in v.compared]
            partial = any(v.ask for v in verdicts)      # D-1912: some values match: the user decides, on the one dialog of this Apply
            if impact.asks or partial:
                _asked.update(pending=pending, candidates=candidates, other_data=impact.asks)
                if impact.asks:
                    _show_new_session_dialog(impact, compared)
                else:
                    _ask(dis.PARTIAL_TITLE, dis.partial_lines(compared), dis.PARTIAL_CONFIRM_LABEL, "data_import_confirm_partial")
                return
        _finish(pending, candidates, verdicts)

    @_effect_if_on
    @reactive.event(input.data_import_new_session_yes)
    def _handle_new_session_yes():
        ui.modal_remove()
        asked = dict(_asked)
        _asked.clear()
        if not asked:
            return
        refusal = _kind_refusal(asked["candidates"])
        if refusal:
            _notify(f"⚠️ {refusal}", type="warning", duration=10)
            return
        # checked again: the files are the user's, the recipe may have changed while the dialog was open
        _finish(asked["pending"], asked["candidates"], None, other_data=asked["other_data"])
