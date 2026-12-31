"""app/handlers/export_handlers.py
Export pipeline: results bundle (.zip) + audit report (HTML/DOCX) +
system tools sidebar UI.

Extracted from home_theater.py in Phase 24-C (ADR-051).

Two-Category Law (ADR-045): this module contains @render.* / @reactive.*
decorators only. It MUST NOT be imported by non-Shiny contexts.
"""

from __future__ import annotations

# @deps
# provides: constant:EXPORT_READY_TEXTS, constant:EXPORT_PANEL_FIELDS, constant:EXPORT_WATCHED_FIELDS, function:define_export_server, output:system_tools_ui, output:export_bundle_download, function:_build_methods_section, function:data_file_records, function:data_file_lines (S5: the data files read, by original name, date and hash)
# consumes: libs/utils/src/utils/display_names.py (the plot names of the audit table of the report), app/modules/metadata_update.py (set_aside_nodes: S7, the steps set aside are listed and never applied), libs/utils/src/utils/filter_words.py (value_text, no_value_words: the words of a filter step, one function), app/src/www/export_ready.js (D-0270: greys the Export button until the echo of _confirm_export_inputs matches the screen), app/modules/export_fields_store.py (D-0288, D-0291, D-0296: the Export fields remembered per session, in memory only; defaults D-0294), libs/utils/src/utils/error_notice.py (notice — VERIF-FIX-2), app/modules/session_manager.py, libs/viz_factory/src/viz_factory/viz_factory.py, libs/utils/src/utils/recipe_structure.py (build_plot_lineage, recipe_structure_of_file: the lineage graph, ADR-074), app/modules/audit_places.py (place_step_records, plots_below), libs/utils/src/utils/recipe_tiers.py (schema_bodies: the tables no plot reads, D-0457), libs/utils/src/utils/table_keys.py (audit_steps_hash: D-1330, canonical_hash, engine_fingerprint — REPRO-PROV-1; place_keys: the key recorded per place, the same function the orchestrator uses, D-0240; DataAnalysisRecipeKeys.plot_key_of: the key of the table a plot reads), app/modules/session_import.py (the ONE reader of an import, through session_handlers; the Import control of the Export panel only hands it the file), app/modules/session_part.py (steps_check: C4; build_temporary_session: D-1321; SESSION_PART_DIR; the writer itself is SessionManager.write_session_part, one writer for the bundle and the session zip, D-1317), app/modules/plot_seeds.py (SEED-HOLDS-1), app/modules/plot_issue_reporter.py (plot_warning_text — D-0269), libs/viz_factory/src/viz_factory/checked_plot.py (plot_warnings — D-0269), polars, shiny, app/modules/session_manager.py (add_event: the event export, S4), libs/utils/src/utils/place_names.py (place_namer), libs/utils/src/utils/zip_write.py (ZipWriter, drop_unreadable_source_date_epoch)
# consumes: app/modules/audit_steps_table.py (step_facts, readme_line: what, where, why, rows removed, samples removed, plots and date of each audit step in README.txt, report.qmd and audit_steps.yaml, D-1320, D-1335), app/modules/export_names.py (bundle_label, folder_names, plot_file, render_name, figure_id: the names made from ids and labels; letters kept, a collision guard for the table folders), app/modules/audit_add.py (coverage_sentences, decisions: README.txt, report.qmd and audit_steps.yaml say for each decision the places written and not written and flag a partial decision, D-0782), app/modules/id_check_run.py (run_id_checks, export_log_text: id_log.yaml of the bundle, D-0575, D-0582), libs/utils/src/utils/engines.py (plot_engine_slot — the engine handed to the plot library, D-0237), app/modules/engine_record.py (engine_record, failed_plot_record: the `engines` part of effective_run.yaml, D-0248)
# consumes: app/modules/report_theme.py (REPORT_THEME, REPORT_THEME_NAME: the theme of report.qmd with no web font)
# consumes: app/modules/recipe_guide_view.py (guide_view, readme_lines, report_guide_lines: the guide of the recipe, a file of the bundle, D-1634, D-1639), app/modules/export_lineage.py (lineage_of_recipe: the nodes and edges of lineage_graph.json, FROM-EXPORT-FIX), app/modules/step_text_check.py (the changed headings and sentences told before an export, item 649), app/modules/export_fault.py (export_fault_text, ZipMemberCollision: the plain line of a machine fault and of two members of one name), app/modules/session_register.py (recipe_file_words: no machine path in README.txt and report.qmd, D-1460)
#            reactive.Value:session_processing_issues (DIAG-RUNTIME-AUDIT-1 — included in report.qmd Processing Issues section)
# consumed_by: app/handlers/home_theater.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-045, .claude/knowledge/architecture_decisions.md#ADR-051, .claude/knowledge/architecture_decisions.md#ADR-094 (plot-render error stub now includes the library's fix text), .claude/knowledge/architecture_decisions.md#ADR-097, .claude/design/export_specification.md, .claude/design/reproducible_export_design.md
# @end_deps

import hashlib
import io
import json
import logging
import os
import shutil
import tempfile
import zipfile
from pathlib import Path

from utils.filter_values import HAS_VALUE
from app.modules.changed_elsewhere import NOT_EXPORTED_WORDS, refusal_words, refuse_if_changed
from app.modules.import_switch import NO_SESSION_PANEL
from app.modules.session_register import portable_path, recipe_file_words

from shiny import reactive, render, ui

from app.modules import app_versions as _app_versions
from app.modules.temp_folder import temporary_folder
from app.shared.drawing_note import progress_bar
from app.shared.write_failure import WriteFailure
from app.modules.export_fault import ZipMemberCollision, ask_words, export_fault_text, reader_reason
from app.shared.failure_kind import MACHINE, UNKNOWN, failure_kind
from app.modules.export_lineage import lineage_of_recipe, lineage_recipe_file
from app.modules.program_run import run_group
from app.modules.no_row_reason import why_no_row
from app.shared.machine_text import app_texts_cleaned, bundle_text
from app.modules.export_names import bundle_label, figure_id, folder_names, plot_file, plot_notes_member, plot_picture_error_member, plot_picture_member, render_name
from app.modules import export_places as _ep
from app.modules.lineage_diagrams import cell_lines, diagrams_for
from utils.step_for_one_plot import with_places_for_plots
from utils.table_keys import audit_steps_hash, load_data_analysis_recipe, loaded_from_resolved
from app.shared.plot_rows_line import has_no_row, no_row_line, place_origins, plot_lines
from typing import Callable
from utils import display_names, recipe_tiers
from utils.error_notice import notice, what_failed
from utils.strict_yaml import dump_plain
from utils.zip_write import ZipWriter, drop_unreadable_source_date_epoch
from app.modules.export_fields_store import (
    EXPORT_FIELD_DEFAULTS as _FIELD_DEFAULTS, EXPORT_LABEL_DEFAULT, EXPORT_LABEL_FIELD, REMEMBERED_EXPORT_FIELDS,
    ExportFieldsStore,
)
from app.modules.plot_issue_reporter import figure_sentence, plot_warning_text
from app.modules.figure_notes import FigureNotes, figure_audit_line, figure_notes, notes_file_text
from app.modules.steps_effect import figures_and_every
from app.modules import calculated_run, calculated_values
from app.modules.audit_places import effective_place
from app.modules.incomplete_removal import ROW_STEP_TYPES
from viz_factory.checked_plot import plot_warnings
from viz_factory.checked_plot import with_sentence_below
from viz_factory.errors import NoRowToDraw
from app.modules.export_refusal import export_refusal
from app.modules.import_switch import import_allowed
from app.modules import recipe_guide_view
from app.modules.recipe_copy import recipe_run_words
from app.modules.trial_guard import trial_steps_refusal
from app.modules.step_text_check import (NOT_KEPT, add_state, can_keep, changed_lines, read_record, rebuild_tables, record_path, stop_text, texts_hash, texts_of,
                                         unknown_text)
from app.modules.session_part import SESSION_PART_DIR, build_temporary_session, run_record_of_session, steps_check
from app.modules.id_check_run import export_log_text, id_log_folder, run_id_checks
from app.modules.id_warning import content_fingerprint, export_sentences, read_status, remedies_of
from utils.id_completion import added_line_words
from app.modules.data_analysis_recipe_validator import export_contact_readme_line, export_contact_record, resolve_contact
from app.modules.t3_audit_engine import _op_label, between_prose
from utils.filter_words import no_value_words, value_text
from utils.na_choice import na_of
from app.modules.audit_view import AUDIT_ERRORS
from app.modules.export_audit_check import StepFailure, blocked_audit_notice, check_reads, failure_of
from app.modules.audit_run import AuditRunError, explain_failure
from app.shared.plan_composer import compose_plan_book
from utils.audit_copy import integrity_errors, integrity_refusal
from app.modules import audit_log as _audit_log_mod
from app.modules.audit_add import coverage_sentences, decision_ids, decisions
from app.modules.audit_log import BUNDLE_NOTE as AUDIT_LOG_BUNDLE_NOTE
from app.modules.audit_log_use import log_of as _audit_log_of, record_export as _record_audit_export
from app.modules.metadata_update import set_aside_nodes
from app.modules.session_manager import normalise_audit_steps
from app.modules.audit_steps_table import step_facts, readme_line, removed_names_heading, removed_names_lines, rows_removed_words, samples_removed_words
from utils.entity_words import entity_words
from utils.place_names import place_namer
from app.modules.audit_places import audit_copy_for, node_of_copy_step, steps_by_place_yaml, place_step_records, place_nodes as _committed_place_nodes_of
from utils.recipe_graph import build_graph
from utils.engines import plot_engine_slot
from app.modules.engine_record import engine_record, failed_plot_record
from utils.fix_text import fix_label
from app.modules.report_pdf_layout import REPORT_PDF_FILTER, REPORT_PDF_FILTER_NAME
from app.modules.report_theme import REPORT_THEME, REPORT_THEME_NAME
from app.modules.report_render import render_command, render_timeout
from app.modules.qmd_text import code as _qc, mermaid_label as _qm, plain as _qp, yaml_string as _qy
from app.modules.plot_seeds import (
    export_seed_plan, seed_caption, seed_sources_per_plot,
    seeds_per_layer_record, seeds_per_plot_record, render_seed_args, with_seed_steps,
)


# ---------------------------------------------------------------------------
# Module-level provenance helpers (headless-safe — no Shiny imports)
# ---------------------------------------------------------------------------


# S7 (D-0715): the steps written in the session and SET ASIDE after a metadata update are named in README.txt and report.qmd, never applied (PROVISIONAL words)
_SET_ASIDE_HEADING = ("Audit steps SET ASIDE after a metadata update (written in the session, NOT applied to any table, plot or file of this export, because they cannot run on the "
                      "metadata the session reads now; see audit_steps.yaml, steps_set_aside):")


_APP_FOLDER = Path(__file__).resolve().parents[2]      # the folder of the app itself, whatever folder it was started from


def _set_aside_lines(records: list) -> list[str]:
    return [f"{r['place_words']}: {r['action']} {', '.join(f'{k}={v}' for k, v in r['params'].items())} -- reason: {r['reason']} -- set aside on metadata "
            f"{(r.get('set_aside') or {}).get('metadata_version') or '?'}: {(r.get('set_aside') or {}).get('reason') or ''}" for r in records]

# D-1285: the exported tables are UTF-8 text with no byte-order mark; the README says how to open them in Excel (PROVISIONAL words)
EXCEL_UTF8_LINES = (
    "  The tables (.tsv) are UTF-8 text and carry no byte-order mark. Excel may show letters such as Æ, Ø and Å wrongly when you",
    "  double-click a table. To open one: in Excel choose Data, From Text/CSV, set File origin to UTF-8, then Load.",
)


def exported_tiers(*, has_t2: bool, has_t3: bool) -> list:
    """The tiers listed in the README "Tiers" line and the report: T1 always, T2 when the recipe has a named T2 with steps (it has a file), T3 when it has a named T3 with steps.
    It is NOT the list of files: every table has `T1.tsv`, every named place with steps has its own file, a place with no steps has none (D-1458, D-1516)."""
    return ["T1"] + (["T2"] if has_t2 else []) + (["T3"] if has_t3 else [])


def data_file_records(orchestrator, recipe_id: str, paths: dict) -> dict:
    """{table: the file the export read for it, in words a reader can check}: the original file name, its date, the sha256 of its content, where it was read
    from, and the path as a detail (S5). A table this view reads from the session's copy of an upload (W4a: in the session folder) (`orchestrator.session_files`) is named by the name it was
    uploaded under and its date is the day the app kept the copy; a copy of the template's example data is told apart (`read_from` "app_copy_of_example_data", with its `original_path`, W4b), and so is a copy of a pipeline's data ("app_copy_of_pipeline_data", W6); any other table by its file name and the day the file was last modified. A file that cannot be
    read gives no date and no hash (said as such, never invented)."""
    import hashlib
    from datetime import datetime as _dt, timezone as _tz
    finder = getattr(orchestrator, "session_files", None)
    kept = finder(recipe_id) if callable(finder) else {}
    out: dict = {}
    for table in sorted(paths or {}):
        path = Path(paths[table])
        stored = (kept or {}).get(table)
        try:
            date = _dt.fromtimestamp(path.stat().st_mtime, _tz.utc).strftime("%Y-%m-%d")
            sha = hashlib.sha256(path.read_bytes()).hexdigest()
        except OSError:
            date, sha = None, None
        # W4b (D-0967): a copy of the template's example data is NOT the user's upload; it says so, with the path it was copied from. W6: nor is a copy of a pipeline's data.
        origin = getattr(stored, "origin", "uploaded") if stored is not None else None
        if stored is None:
            read_from = "usual_place"
        elif origin == "example":
            read_from = "app_copy_of_example_data"
        elif origin == "pipeline":
            read_from = "app_copy_of_pipeline_data"
        else:
            read_from = "app_copy_of_upload"
        out[table] = {"original_name": (stored.original_name if stored is not None else None) or path.name, "date": date, "sha256": sha,
                      "read_from": read_from, "path": (getattr(stored, "rel", None) if stored is not None else None) or path.name}
        if read_from in ("app_copy_of_example_data", "app_copy_of_pipeline_data"):
            out[table]["original_path"] = portable_path(getattr(stored, "original_path", "")) or ""
    return out


def data_file_lines(records: dict) -> list[str]:
    """One plain line per table of `data_file_records` (README.txt and report.qmd; PROVISIONAL words): the name, the date and the hash first, the path last."""
    lines = []
    for table, rec in sorted((records or {}).items()):
        sha = rec.get("sha256") or "not readable"
        if rec.get("read_from") == "app_copy_of_upload":
            lines.append(f"{table}: the uploaded file '{rec.get('original_name')}', kept by the app on {rec.get('date') or 'an unknown day'}, sha256 {sha}; "
                         f"read from the session's copy ({rec.get('path')})")
        elif rec.get("read_from") == "app_copy_of_example_data":
            origin = rec.get("original_path")
            lines.append(f"{table}: the example data of the template, file '{rec.get('original_name')}'"
                         + (f" (copied from {origin})" if origin else "")
                         + f", copied into the session on {rec.get('date') or 'an unknown day'}, sha256 {sha}; "
                         f"read from the session's copy ({rec.get('path')}); this is not a file you uploaded")
        elif rec.get("read_from") == "app_copy_of_pipeline_data":
            origin = rec.get("original_path")
            lines.append(f"{table}: delivered by the pipeline, file '{rec.get('original_name')}'"
                         + (f" (copied from {origin})" if origin else "")
                         + f", copied into the session on {rec.get('date') or 'an unknown day'}, sha256 {sha}; "
                         f"read from the session's copy ({rec.get('path')}); this is not a file you uploaded")
        else:
            lines.append(f"{table}: '{rec.get('original_name')}', last modified {rec.get('date') or 'unknown (the file is not there)'}, sha256 {sha}; "
                         f"read from {rec.get('path')}")
    return lines


# EXPORT-PROVENANCE-SILENT (D-0050): a detail of the provenance that could not be read is told on screen and written in the files of the bundle (PROVISIONAL words)
NOT_RECORDED = "not recorded"
NOT_RECORDED_HEADING = "Details this export could NOT record (the export was made without them):"
NOT_WRITTEN_HEADING = "Parts of this bundle that are missing or incomplete:"      # PROVISIONAL words


def not_recorded_lines(missing: list) -> list[str]:
    """One line per detail of `prov["not_recorded"]`, the same in README.txt and report.qmd. `why` is plain words, or the error type kept for effective_run.yaml and shown here as plain words: never the error's own
    message, which can hold a path of this computer (D-1460)."""
    return [f"{m['detail']}: {m['why'] if ' ' in m['why'] else 'it could not be read'}" for m in missing or []]


def _copy_hashes(run) -> str:
    """The two hashes of the copy a view runs, plainly told apart (item 667). PROVISIONAL words."""
    return f"hash of the file, comments included: {run.file_sha256}; hash of what the recipe says, comments not counted: {run.content_sha256}"


def build_export_provenance(
    *,
    now,
    data_analysis_recipe_id: str,
    safe_name: str,
    app_features: str,
    preset: str,
    dpi: int,
    plot_width: float = 8.0,
    plot_height: float = 5.0,
    all_plots: list,
    tiers_exported: list,
    data_analysis_recipe_sha: str,
    data_sha: str,
    bootloader,
    stage_keys: dict | None = None,
    plot_keys: dict | None = None,
    orchestrator=None,
    audit_pipeline: list | None = None,
    plot_overrides: dict | None = None,
) -> dict:
    """Collect all export provenance fields for README, QMD, and image metadata.

    ADR-069: all 8 required provenance fields + git info + software versions.
    ADR-097 (REPRO-PROV-1, issue #39): adds the fourth verification leg
    (``audit_steps_sha256``) and an environment-aware engine fingerprint
    (``containerized``/``image_ref`` vs. ``git_commit``/``uv_lock_sha256`` — detected
    automatically, never asked of the user, decision 3). Field names checked against
    RO-Crate's Provenance Run Crate profile (arXiv:2312.07852, W3C-PROV-aligned) where they
    naturally overlap — not full adoption, just aligned naming, so a future move to full
    adoption starts from something traceable.
    Headless-safe: takes plain Python objects, no Shiny imports.

    A detail that cannot be read does not stop the export: it is listed in `not_recorded` (for the files of the bundle) and named in `problems` (for the screen).
    """
    import hashlib
    import os
    import sys

    from utils.table_keys import engine_fingerprint

    # Git info (EXPORT-VERSION-1)
    # W1 (D-0961): the app version, polars, plotnine and the commit come from the ONE function that reads them (`app/modules/app_versions.py`); `unknown` when a value cannot be read
    versions = _app_versions.current_versions()
    no_history = _app_versions.has_no_git_history()      # no release and no git checkout: the record says so plainly, it is no detail that "could not be recorded" (item 465)
    git_commit = _app_versions.NO_GIT_HISTORY if no_history else versions["git_commit"]
    missing: list[dict] = []      # {"detail": what is not in the bundle, "why": error type or plain words}

    already_said: set[str] = set()      # details that have a line of their own on screen: the combined line does not say them twice

    def _missing(detail: str, why, *, said: bool = False) -> None:
        missing.append({"detail": detail, "why": type(why).__name__ if isinstance(why, BaseException) else why})
        if said:
            already_said.add(detail)

    for _key, _label in (("app", "the version of the app"), ("polars", "the version of Polars"), ("plotnine", "the version of plotnine"), ("git_commit", "the git commit of the app")):
        if versions[_key] == _app_versions.UNKNOWN and not (_key == "git_commit" and no_history):
            _missing(_label, "it could not be read")
    release_version = _app_versions.release_field("release")      # a release build has no git: it says what it is in VERSION.txt
    if no_history:
        release_version = _app_versions.NO_GIT_HISTORY
    elif release_version == _app_versions.UNKNOWN and _app_versions.is_release():      # never the git of a repository around a release
        release_version = NOT_RECORDED
        _missing("the release version", "VERSION.txt does not say it")
    elif release_version == _app_versions.UNKNOWN:
        release_version = NOT_RECORDED
        try:
            release_version = _app_versions.git_describe(_app_versions.git_checkout_root())      # git describes the folder of the app, never the one it was started from
        except Exception as exc:
            _missing("the release version (git describe)", exc)

    # A commit alone would be a false record of a checkout with changes of its own. Information, not a failure.
    if not no_history and not _app_versions.is_release() and versions["git_commit"] != _app_versions.UNKNOWN:
        try:
            if _app_versions.has_uncommitted_changes():
                git_commit += _app_versions.UNCOMMITTED_WORDS
                if release_version != NOT_RECORDED:
                    release_version += _app_versions.UNCOMMITTED_WORDS
        except Exception as exc:
            _missing("whether the app had changes that are not in the commit", exc)

    # Software versions (EXPORT-AUDIT-COMPLETE-1)
    sw_versions: dict[str, str] = {"python": sys.version.split()[0], "app": versions["app"], "polars": versions["polars"], "plotnine": versions["plotnine"]}
    try:
        import shiny as _shiny
        sw_versions["shiny"] = _shiny.__version__
    except Exception as exc:
        _missing("the version of Shiny", exc)
    try:
        import PIL as _pillow       # it writes the pictures of the bundle
        sw_versions["pillow"] = _pillow.__version__
    except Exception as exc:
        _missing("the version of Pillow", exc)

    # Data analysis recipe info (EXPORT-AUDIT-COMPLETE-1)
    data_analysis_recipe_path_str = NOT_RECORDED
    data_analysis_recipe_name = NOT_RECORDED
    try:
        # W2: the recipe the view RAN, the session's flat copy of its template: `orchestrator.recipe_file`
        _mp = orchestrator.recipe_file(data_analysis_recipe_id) if orchestrator is not None else bootloader.available_data_analysis_recipes.get(data_analysis_recipe_id)
        if _mp:
            data_analysis_recipe_path_str = recipe_file_words(_mp, getattr(bootloader, "project_root", None) or _APP_FOLDER)      # D-1460: the path from the project root (without one: the app's own folder, D-1596, never the start folder), else the file name
            data_analysis_recipe_name = Path(str(_mp)).stem
        else:
            _missing("the name and the place of the recipe file", "the app knows no file for this recipe")
        _ran_on = orchestrator.recipe_run(data_analysis_recipe_id) if orchestrator is not None else None
        if _ran_on is not None:
            # W4a (D-1034): the copy is the file `<template id>.yaml` in the session's own folder; the bundle names it by the session and its hash (a path of this machine is not a reference)
            data_analysis_recipe_path_str = (f"the session's copy of the template, sessions/{_ran_on.session_id}/{Path(_ran_on.path).name} ({_copy_hashes(_ran_on)})" if _ran_on.session_id
                                             else f"a copy of the template that is in no session yet ({_copy_hashes(_ran_on)})")
    except Exception as exc:
        _missing("the name and the place of the recipe file", exc)
    # which recipe the figures came from, in words a reader can check (W2): the session's flat copy of its template and the day it was taken, written in every bundle
    from app.modules.recipe_copy import run_record
    recipe_run_info = run_record(orchestrator.recipe_run(data_analysis_recipe_id) if orchestrator is not None else None, data_analysis_recipe_id, data_analysis_recipe_sha)

    # Data source paths (EXPORT-AUDIT-COMPLETE-1)
    data_source_paths: dict[str, str] = {}
    data_files: dict = {}        # S5: per table, the original name, date, hash and where it was read from (`data_file_records`)
    problems: list[str] = []     # what could not be recorded, in plain words: the caller shows them (D-0050)
    if orchestrator is not None:
        try:
            _src = orchestrator.get_source_files(data_analysis_recipe_id)
            data_files = data_file_records(orchestrator, data_analysis_recipe_id, {k: str(v) for k, v in (_src or {}).items()})
            data_source_paths = {k: Path(v).name for k, v in (_src or {}).items()}      # D-1460: the file name only, never a machine path
        except Exception as exc:
            _missing("the data files (names, dates, sha256)", exc, said=True)
            problems.append(notice(
                f"The paths of the data files could not be read ({bundle_text(bootloader)(reader_reason(exc, 'read'))}), so this export records no data file paths",
                "reload the page (F5), check that the data folder of the recipe can be read and export again"))
            logging.getLogger(__name__).warning("The paths of the data files could not be read", exc_info=exc)

    for _table, _rec in sorted(data_files.items()):
        if _rec.get("sha256") is None:
            _missing(f"the date and the sha256 of the data file of the table {_table}", "the file could not be read")

    # hash of the audit steps and Reshuffle seed pins (it covers the audit steps and the Reshuffle seed pins, D-1330) — the fourth verification leg (ADR-097 decision 3). Confirmed missing
    # before this: the original export spec (.claude/design/export_specification.md) named this exact
    # field and it was never computed anywhere. A snapshot, not a seal — recomputed fresh
    # here every export; T3 itself stays fully editable in the live session (§6d).
    # D-1330: the ONE hash of the audit steps, the one a save writes and a restore checks: `audit_pipeline` and `plot_overrides` as the session file stores them.
    audit_steps_sha256 = audit_steps_hash(audit_pipeline, plot_overrides)

    # Engine/environment leg, detected automatically (ADR-097 decision 3 / §6b): our image by its VERSION.txt, else the traces of a container (`app_versions.runs_in_container`).
    # SPARMVET_IMAGE_REF is set by the image build, not by the app (the name and tag given to the build; a digest is the only real pin and is not known then).
    # uv.lock is in a checkout and in every build of a release. A value that should be there and is not is listed: an empty field is never silent (item 465).
    containerized = _app_versions.runs_in_container(os.environ)
    image_ref = (os.environ.get("SPARMVET_IMAGE_REF") or None) if containerized else None
    if containerized and image_ref is None:
        _missing("the name of the container image", "the image does not say it (SPARMVET_IMAGE_REF)")
    uv_lock_sha256 = None
    try:
        uv_lock_sha256 = hashlib.sha256(_app_versions.uv_lock_file().read_bytes()).hexdigest()
    except OSError as exc:
        _missing("the sha256 of uv.lock", exc)

    unsaid = [m for m in missing if m["detail"] not in already_said]
    if unsaid:
        problems.append(notice(
            "This export was made, but it could not record: " + "; ".join(not_recorded_lines(unsaid)) + ". README.txt, report.qmd and effective_run.yaml of the bundle say so",
            "if you need these details, check that the app runs from a complete copy and that its files can be read, then export again"))

    return {
        "created_at": now.astimezone().isoformat(timespec="seconds"),
        "data_analysis_recipe_id": data_analysis_recipe_id,
        "data_analysis_recipe_name": data_analysis_recipe_name,
        "data_analysis_recipe_path": data_analysis_recipe_path_str,
        "recipe_run": recipe_run_info,
        "app_features": app_features,
        "bundle_label": safe_name,
        "preset": preset,
        "dpi": dpi,
        "plot_width": plot_width,
        "plot_height": plot_height,
        "plot_count": len(all_plots),
        "tiers_exported": tiers_exported,
        "data_analysis_recipe_sha256": data_analysis_recipe_sha,
        "data_batch_hash": data_sha,
        "stage_keys": stage_keys or {},
        # {plot id: key of the table the plot reads}, only for a plot with tier-3 steps in the recipe (its table is not its target's Tier 2)
        "plot_keys": plot_keys or {},
        "git_commit": git_commit,
        "release_version": release_version,
        "software_versions": sw_versions,
        "app_version": versions["app"],      # W1: also in `software_versions`; a field of its own beside git_commit
        "data_source_paths": data_source_paths,
        "data_files": data_files,
        "problems": problems,
        "not_recorded": missing,
        # ADR-097 decision 3 — the four verification legs (recipe/data above; engine + T3 here):
        "audit_steps_sha256": audit_steps_sha256,
        "engine_fingerprint": engine_fingerprint(),
        "containerized": containerized,
        "image_ref": image_ref,
        "uv_lock_sha256": uv_lock_sha256,
    }


def changed_since_view(view_keys, current_keys, tables=None) -> list[str]:
    """What changed between the keys the view was built on and the keys now (empty: nothing).

    ADR-089 / EXPORT-KEYCHECK-1. The view is built once per session from the data analysis recipe files and
    the data files; the export recomputes the keys. A difference means a file changed on disk
    after the user opened the view, so what is on screen is not what an export would contain.

    The identity hashes (the recipe file set, all the data files) are compared as before. The third check compares the Tier 1 key of
    each table IN SCOPE (`tables`: the tables the export reads; every table of the view when None), ADR-101.
    """
    changes: list[str] = []
    if view_keys is None or current_keys is None:
        return changes
    if view_keys.data_analysis_recipe_sha256 != current_keys.data_analysis_recipe_sha256:
        changes.append("the data analysis recipe (the data analysis recipe file or a file it includes)")
    if view_keys.data_batch_hash != current_keys.data_batch_hash:
        changes.append("the data files")
    if not changes and any(view_keys.tier1_key_of(t) != current_keys.tier1_key_of(t) for t in _scope_tables(view_keys, tables)):
        changes.append("the processing rules (the engine version or the Tier 1 parts of the data analysis recipe)")
    return changes


def _scope_tables(keys, tables) -> list[str]:
    """The tables whose keys are compared and recorded: those named, else every table the keys hold."""
    return sorted(set(tables)) if tables is not None else sorted(keys.tier1_keys)


def blocked_export_notice(changes: list[str], view_keys, current_keys, during_build: bool = False, tables=None) -> str:
    """Plain-language explanation shown (and written in the bundle) when an export is refused.

    `during_build`: the change was seen while a table of the export was being built (STALE-KEY-STORE-1), so a table of the
    export may mix the files from before and after it."""
    lines = [
        "EXPORT NOT CREATED",
        "",
        "Something changed on disk " + ("while a table of this export was being built: " if during_build
                                        else "after this view was opened: ") + "; ".join(changes) + ".",
        "",
        *(["A table built while its files change can mix the old and the new state, and an export must never hold that without a word.",
           ""] if during_build else []),
        "What it means: the plots and tables on your screen were built from the earlier files. An export",
        "made now would be built from the new files, so it could differ from what you looked at. In a",
        "scientific export that must never happen silently, so nothing was exported.",
        "",
        "What to do:",
        "  1. Reload the page (F5). The view is rebuilt from the current files.",
        "  2. Look at the plots and tables again.",
        "  3. Export again.",
        "",
        "If you did not change any file yourself, find out what did (a pipeline writing new results, a",
        "data analysis recipe edit, a data import) before you trust either version.",
        "",
        "Keys (for the record)",
        f"  view  data analysis recipe {view_keys.data_analysis_recipe_sha256}",
        f"        data     {view_keys.data_batch_hash}",
        *(f"        tier1    {t}: {view_keys.tier1_key_of(t)}" for t in _scope_tables(view_keys, tables)),
        f"  now   data analysis recipe {current_keys.data_analysis_recipe_sha256}",
        f"        data     {current_keys.data_batch_hash}",
        *(f"        tier1    {t}: {current_keys.tier1_key_of(t)}" for t in _scope_tables(current_keys, tables)),
    ]
    return "\n".join(lines)


def clean_refusal(data: bytes, shown: Callable[[object], str]) -> bytes:
    """A zip that holds only `EXPORT_NOT_CREATED.txt` (a refused export) with its text written as `shown`; any other bytes as they are."""
    if not data.startswith(b"PK"):
        return data
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        if archive.namelist() != ["EXPORT_NOT_CREATED.txt"]:
            return data
        text = archive.read("EXPORT_NOT_CREATED.txt").decode("utf-8")
    if shown(text) == text:
        return data
    logging.getLogger(__name__).warning("The export was refused: %s", text)      # the log keeps the full paths
    return blocked_export_zip(shown(text))


def blocked_export_zip(text: str) -> bytes:
    """The zip handed to the user in place of an export that is refused: only `EXPORT_NOT_CREATED.txt`."""
    blocked = io.BytesIO()
    with ZipWriter(blocked) as archive:
        archive.writestr("EXPORT_NOT_CREATED.txt", text)
    return blocked.getvalue()


def refusal_for_build_changes(changes: list[str], view_keys, current_keys, notify, tables=None) -> bytes | None:
    """The refusal (zip with only EXPORT_NOT_CREATED.txt, plus the error notification) when a table of the export was built while
    its recipe or data changed, else None. The same refusal as a change since the view; the tables were returned but not stored,
    and the export records the held keys, so nothing may be exported (D-0005: the export refuses when files changed)."""
    if not changes:
        return None
    view_keys = view_keys if view_keys is not None else current_keys     # no view (a headless caller): the keys of this export
    notify("Export blocked: " + "; ".join(changes) + " while a table of this export was being built. "
           "Reload the page (F5), check the plots, then export again.", type="error", duration=None)
    return blocked_export_zip(blocked_export_notice(changes, view_keys, current_keys, during_build=True, tables=tables))


# What is true for a user who has a bundle and wants the figures of its report (VERIF-FIX-2): the pictures are in the folders
# `<table>/plots/`; report.qmd links its figures as `_render/<plot>.<ext>`, a folder that only exists while Quarto renders and is not
# in the bundle. The layout is not changed here (a choice for Eve), the text says what is there.
_NO_FIGURES_REMEDY = (
    "look at the plots in the folders <table>/plots/ of the bundle: report.qmd links its figures to a _render/ folder that is "
    "not in the bundle, so a report rendered by hand from the bundle shows no figures")


def failed_plot_stub(exc: Exception) -> str:
    """The text of `plots/<id>_ERROR.txt`: the message once. The one error form (VIZ-STANDARD-1) already holds the fix, so the
    fix line is added only for an error whose message does not say it."""
    first = "No figure was drawn for this plot:" if isinstance(exc, NoRowToDraw) else "Plot render failed:"      # an empty table is no failure; PROVISIONAL words
    stub = f"{first}\n{exc}"
    pipeline_error = getattr(exc, "pipeline_error", None)
    if pipeline_error is not None and pipeline_error.fix and pipeline_error.fix not in str(exc):
        stub += f"\n\n{fix_label(pipeline_error.fix, pipeline_error.who)}"
    return stub


def _quote(name) -> str:
    """A file name inside a Markdown link target (a space or a bracket would end the link)."""
    from urllib.parse import quote
    return quote(str(name), safe="")


def export_plot_entries(raw_config: dict) -> list[tuple[str, dict]]:
    """[(plot_id, plot entry)] of the recipe, in the order of its groups: the plots an export draws.

    The entry IS the plot content (D-0237): `target_dataset`, `mapping` and `layers` are written in it, with the app-side keys
    (`ui_label`, `plot_engine`, ...) beside them. An empty entry is not a plot. A recipe with no group falls back to a
    root `plots` mirror (the loader's)."""
    found = [(p_id, entry)
             for gspec in (raw_config.get("analysis_groups") or {}).values()
             for p_id, entry in (gspec.get("plots") or {}).items() if entry]
    return found or list((raw_config.get("plots") or {}).items())


def export_plot_groups(raw_config: dict) -> list[tuple[str | None, list[tuple[str, dict]]]]:
    """[(group ui_label, [(plot_id, plot entry)])] in the order of the groups: the report is built by group (D-0484).

    The label of a group is its `ui_label`, the same text as its tab in HOME (D-0409); the recipe check requires it (G01), so none is invented.
    A group with no plot keeps its place with an empty list, so that the report says it has none. A recipe with no group falls back to the
    root `plots` mirror, which has no group: its label is None."""
    groups = [(g["ui_label"], [(p_id, entry) for p_id, entry in (g.get("plots") or {}).items() if entry])
              for g in (raw_config.get("analysis_groups") or {}).values()]
    if groups:
        return groups
    mirror = list((raw_config.get("plots") or {}).items())
    return [(None, mirror)] if mirror else []


def plot_report_name(entry, p_id: str) -> str:
    """The name of a plot in the report (headings, captions, audit prose): its `ui_label`, the same text as its tab in HOME (D-0409).

    The recipe check requires `ui_label` (P01); a plot that is not in the recipe (an audit step of a plot the recipe no longer has) is
    named by its id as written, never by a text made from it. The text of the figure is not read here: it is written only in the `labs` layer."""
    entry = entry if isinstance(entry, dict) else {}
    return entry.get("ui_label") or p_id


def plot_report_lines(p_id: str, label: str, caption: str, fig_id: str, plot_ext: str, failure: str | None, data_lines: list | None = None, folder: str | None = None, picture: str | None = None,
                      notes_lines: list | None = None) -> list:
    """The lines of one plot in `report.qmd`: the figure, or, when the plot was not drawn, a note that says so and why.

    A failed plot has no picture in the bundle, so a figure link would be a broken one (VIZ-STANDARD-1)."""
    named = [f"*Plot file: {_qc(f'{folder}/plots/{picture}')}*  "] if picture and folder else []      # the label with its file name (D-1506)
    below = list(data_lines or [])
    notes = list(notes_lines or [])      # the caption and remarks of the figure, under it (D-1948); they stand with a refusal too (D-2027)
    if failure is None:
        return [f"### {_qp(label)}", "", f"![{caption}](_render/{_quote(render_name(p_id))}.{plot_ext}){{#{fig_id} width=95%}}", "", *notes, *named, *below, ""]
    reason = " ".join(str(failure).split())
    return [f"### {_qp(label)}", "", f"> **This plot was not drawn.** {_qp(reason)}  ",
            f"> The same text is in {_qc(f'plots/{plot_file(p_id)}_ERROR.txt')} of its dataset folder.", "", *notes, *below, ""]


def report_note_lines(notes: FigureNotes) -> list:
    """The caption and the remarks of a figure in `report.qmd` (`figure_notes`, the one list of HOME, the report and the notes file): the caption as a paragraph, then the remarks as a list.
    The texts come from a recipe or from the data: each is escaped, none is markup."""
    lines: list = [_qp(notes.caption), ""] if notes.caption else []
    lines += [f"- {_qp(remark)}" for remark in notes.remarks]
    return lines + [""] if notes.remarks else lines


def ignored_missing_lines(all_plots: list) -> list:
    """One Methods line for each layer of a plot that says `na_rm: true`: nothing under the figure says what it left out (D-1509)."""
    found = []
    for p_id, spec in all_plots:
        for number, layer in enumerate((spec or {}).get("layers") or [], start=1):
            if not ((layer or {}).get("params") or {}).get("na_rm"):
                continue
            name = str(layer.get("name", ""))
            for prefix in ("plotnine_", "modif_", "step_", "geom_", "stat_"):
                name = name.removeprefix(prefix)
            found.append(f"Missing values were ignored on layer {number} ({_qp(name.replace('_', ' '))}) of plot "
                         f"*{_qp(plot_report_name(spec, p_id))}*, as the recipe says (`na_rm: true`).")
    return found


def report_warning_lines(rows: list | None, unreadable: bool = False) -> list:
    """The warnings of one plot under its figure in `report.qmd` (D-0269): the figure leaves the app there. PROVISIONAL words."""
    said = [f"> **Warning for this plot.** {_qp(' '.join(figure_sentence(row['problem']).split()))}" for row in rows or []]
    if unreadable:
        said.append("> **The warnings of this plot could not be read.**")
    # the empty line first: a quote written directly under a line of text is read as more of that text, with its ">" shown
    return ([""] if said else []) + [line for one in said for line in (one, "")]


def _embed_png_provenance(
    png_bytes: bytes, prov: dict, plot_id: str, dataset_key: str = "", on_problem=None
) -> bytes:
    """Embed provenance as iTXt chunks in PNG bytes (EXPORT-IMG-META-1).

    When the keys cannot be written the picture is returned as it was and `on_problem(exc)` is called (D-0050)."""
    try:
        from PIL import PngImagePlugin
        import struct
        import zlib
        if png_bytes[:8] != b"\x89PNG\r\n\x1a\n" or png_bytes[12:16] != b"IHDR":
            raise ValueError("the picture is not a PNG file")
        info = PngImagePlugin.PngInfo()
        fields = {
            "sparmvet:plot_id": plot_id,
            "sparmvet:data_analysis_recipe_id": prov.get("data_analysis_recipe_id", ""),
            "sparmvet:app_features": prov.get("app_features", ""),
            "sparmvet:data_analysis_recipe_sha256": prov.get("data_analysis_recipe_sha256", ""),
            "sparmvet:data_batch_hash": prov.get("data_batch_hash", ""),
            "sparmvet:tier1_key": prov.get("stage_keys", {}).get(dataset_key, {}).get("tier1_key", ""),
            "sparmvet:table_key": prov.get("plot_keys", {}).get(plot_id, ""),      # the key of the table this plot was drawn from, at the place it reads (S6)
            "sparmvet:git_commit": prov.get("git_commit", ""),
            "sparmvet:created_at": prov.get("created_at", ""),
        }
        for k, v in fields.items():
            if v:
                info.add_itxt(k, v)
        # the chunks are put in after the header chunk (8 bytes of signature, 25 of IHDR); the picture is not written again, so its pixels,
        # its resolution mark and what was already written in it stay as they are
        added = b"".join(struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data)) for kind, data, *_ in info.chunks)
        return png_bytes[:33] + added + png_bytes[33:]
    except Exception as exc:
        if on_problem is not None:
            on_problem(exc)
        return png_bytes


def _embed_svg_provenance(
    svg_bytes: bytes, prov: dict, plot_id: str, dataset_key: str = "", on_problem=None
) -> bytes:
    """Embed provenance as SVG <metadata> XML block (EXPORT-IMG-META-1).

    When the keys cannot be written the picture is returned as it was and `on_problem(exc)` is called (D-0050)."""
    try:
        import xml.etree.ElementTree as _ET
        _ET.register_namespace("", "http://www.w3.org/2000/svg")
        root = _ET.fromstring(svg_bytes)
        meta_el = _ET.SubElement(root, "metadata")
        meta_el.text = "\n".join([
            f"sparmvet:plot_id={plot_id}",
            f"sparmvet:data_analysis_recipe_id={prov.get('data_analysis_recipe_id', '')}",
            f"sparmvet:app_features={prov.get('app_features', '')}",
            f"sparmvet:data_analysis_recipe_sha256={prov.get('data_analysis_recipe_sha256', '')}",
            f"sparmvet:data_batch_hash={prov.get('data_batch_hash', '')}",
            f"sparmvet:tier1_key={prov.get('stage_keys', {}).get(dataset_key, {}).get('tier1_key', '')}",
            *([f"sparmvet:table_key={prov['plot_keys'][plot_id]}"] if plot_id in prov.get("plot_keys", {}) else []),
            f"sparmvet:git_commit={prov.get('git_commit', '')}",
            f"sparmvet:created_at={prov.get('created_at', '')}",
        ])
        return _ET.tostring(root, encoding="unicode").encode("utf-8")
    except Exception as exc:
        if on_problem is not None:
            on_problem(exc)
        return svg_bytes


def _build_methods_section(
    all_plots: list,
    audit_steps: list,
    ds_to_plots: dict,
    tiers_exported: list,
    plot_seeds: dict | None = None,
    place_name: Callable[[str], str] = str,
) -> list[str]:
    """Return QMD lines for the auto-generated Methods section. `place_name` names a place as HOME does (`utils.place_names`, D-1704); the default writes the id of the place.

    Produces human-readable prose from the audit steps (each written at a place) and the seed pins of the plots (exploration filters are never exported).
    Returns an empty list when nothing actionable exists so the section is
    omitted rather than appearing empty.
    """
    _op_prose = {
        "eq": "equal to", "ne": "not equal to",
        "gt": "greater than", "ge": "at least",
        "lt": "less than", "le": "at most",
        "in": "one of", "not_in": "not one of",
    }
    _node_verb = {
        "filter_row": "Rows were filtered",
        "exclusion_row": "Rows were explicitly excluded",
        "drop_column": "Column was permanently removed",
        "random_seed": "The arrangement of the random points was fixed",
    }

    prose_items: list[str] = []

    # The audit steps, in the order added (each says where it was written) and then the seed pins of the plots
    entries = [(None, n) for n in (audit_steps or [])] + [(p_id, n) for p_id, nodes in (plot_seeds or {}).items() for n in nodes]
    for p_id, n in entries:
        plot_label = _qp(next(
            (plot_report_name(s, p_id) for pid, s in all_plots if pid == p_id),
            p_id,
        )) if p_id is not None else ""
        # a step says where it is written, and applies to every plot built from there (a plot's own tier 3 included); a plot is named as the report names it
        place = n.get("place", "") or ""
        place_text = _qp(place_name(place))      # an audit step is written at a place (T1:, T2: or T3:), never at a plot (D-1456)
        where = f" (written at {place_text}; it applies to every plot built from there)"
        nt = n.get("node_type", "")
        params = n.get("params", {})
        reason = n.get("reason", "").strip()
        verb = _node_verb.get(nt, "An adjustment was applied")

        if nt in ("filter_row", "exclusion_row"):
            col = _qp(params.get("column", "?"))
            op = _qp(_op_prose.get(params.get("op", "eq"), params.get("op", "")))
            val = params.get("value", "")
            val_str = (
                ", ".join(f'"{_qp(value_text(v))}"' for v in val) if isinstance(val, list)
                else f'"{_qp(value_text(val))}"'
            )
            if params.get("op") == HAS_VALUE:
                detail = f"where **{col}** has a value" + (" (a NaN, not a number, counts as no value)" if str(params.get("dtype", "")).startswith("Float") else "")
            elif params.get("op") == "between" and isinstance(val, list) and len(val) == 2:
                # ADR-104 point 8: the report says which ends of the range were included (an old step: both)
                detail = f"where **{col}** is " + _qp(between_prose(val, params.get("closed", "both")))
            else:
                detail = f"where **{col}** is {op} {val_str}"
            # NA-RULE-63: the choice made for the rows with no value in the column (an old step removed them)
            detail += ", " + _qp(no_value_words(na_of(params), str(params.get("column", "?"))))
            sentence = f"{verb} {detail}{where}."
        elif nt == "drop_column":
            col = _qp(params.get("column", "?"))
            sentence = f"Column **{col}** was permanently removed from the exported data{where}."
        elif nt == "random_seed":
            sentence = (f"The arrangement of the random points of plot *{plot_label}* was fixed with the seed "
                        f"**{_qp(params.get('seed'))}**.")
        else:
            sentence = f"{verb}{where}."

        if reason:
            sentence += f" *Reason: {_qp(reason)}*"
        prose_items.append(sentence)

    ignored = ignored_missing_lines(all_plots)
    if not prose_items and not ignored:
        return []

    lines = ["## Methods", ""]
    if prose_items:
        lines.append(
            "The following data preparation and analyst adjustments were applied "
            "prior to export:"
        )
        lines.append("")
        for item in prose_items:
            lines.append(f"- {item}")
        lines.append("")
    for item in ignored:
        lines.append(f"- {item}")
    if ignored:
        lines.append("")
    return lines


# The members of a bundle that travel byte for byte: the data, the pictures, the records of what was done (audit steps and log, lineage of the recipe) and the rendered report,
# made from the already cleaned report.qmd. The session part and the guide of the recipe are named where they are written. Every other text file is written by the app and is cleaned.
_BYTE_FOR_BYTE_ENDINGS = (".tsv", ".png", ".svg", ".pdf", ".docx", ".html", ".jsonl", ".json", "audit_log.md", "audit_steps.yaml")
# The text files the app writes, which are cleaned. Every member has one of these endings or one above (a test holds it): a new kind of file gets its rule first.
_CLEANED_ENDINGS = (".txt", ".yaml", ".qmd", ".lua", ".scss")


def _strings_in(value) -> list[str]:
    """Every text held by a nested value (a recipe, the audit steps)."""
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        value = [*value.keys(), *value.values()]
    if isinstance(value, (list, tuple, set)):
        return [text for item in value for text in _strings_in(item)]
    return []


class TextCleaner:
    """Cleans the text the app writes (`shown`, see `bundle_text`) and leaves what the user typed or the recipe says as it is."""

    def __init__(self, shown: Callable[[object], str], typed=(), recipe=None):
        self._shown = shown
        words = {t for t in _strings_in(list(typed))} | {t for t in _strings_in(recipe) if any(c.isspace() for c in t)}
        words = {w for t in words if shown(t) != t for w in (t, _qp(t), _qc(t))}      # as written, and as report.qmd escapes it
        self._kept = sorted(words, key=len, reverse=True)

    def __call__(self, text: str) -> str:
        for i, word in enumerate(self._kept):
            text = text.replace(word, f"\x01{i}\x01")
        text = self._shown(text)
        for i, word in enumerate(self._kept):
            text = text.replace(f"\x01{i}\x01", word)
        return text


class FingerprintedZip:
    """The zip of an export, with the sha256 of the bytes of every member written (D-1324: the output files get a fingerprint, recorded in `effective_run.yaml`). Only `writestr` is used by the export."""

    def __init__(self, archive, clean: Callable[[str], str] | None = None):
        self._archive = archive
        self.sha256: dict[str, str] = {}
        self._clean = clean
        self.byte_for_byte: set[str] = set()      # members named by the caller as not written by the app (the guide of the recipe)

    def writestr(self, name, data, *args, **kwargs):
        if name in self.sha256:        # the one place where members are added: a second member of one name would shadow the first (FROM-EXPORT-FIX point 4)
            raise ZipMemberCollision(str(name))
        # the one point where the text the app writes into a bundle is cleaned of the folders of this computer
        if (self._clean and name not in self.byte_for_byte and f"/{SESSION_PART_DIR}/" not in str(name)
                and not str(name).endswith(_BYTE_FOR_BYTE_ENDINGS)):
            data = self._clean(data if isinstance(data, str) else bytes(data).decode("utf-8"))
        raw = data.encode("utf-8") if isinstance(data, str) else bytes(data)
        self._archive.writestr(name, data, *args, **kwargs)
        self.sha256[name] = hashlib.sha256(raw).hexdigest()


# D-0270: the Export button is ready only when the server holds the values on the screen.
# Every text the user sees about this is here, in one place (PROVISIONAL until Eve has read them).
EXPORT_READY_TEXTS = {
    "waiting": "Getting ready ...",
    "lost": "Your last change may not have been received. Check the box and the label, then press Export.",
    # PROVISIONAL words: the wait ran out and the user had changed nothing (the server announced a session or a notice and did not confirm the panel)
    "unchecked": "The panel could not be checked in time. Wait a moment, then try the export again.",
    # PROVISIONAL words (D-0050): {fields} is replaced by the names below
    "replaced": "What you typed was not kept, the session changed: {fields}. Check these fields, then press Export.",
    # PROVISIONAL words: read out by a screen reader only, when the fields are locked and when they open again
    "fields_wait": "The export fields wait while the session changes.",
    "fields_open": "The export fields are open again.",
}
# The names of the fields in that notice (PROVISIONAL), as the panel names them.
EXPORT_FIELD_NAMES = {
    "export_user_name": "Bundle label / name", "export_preset": "Quality", "export_plot_format": "Plot format",
    "export_report_format": "Report format", "export_plot_width": "Plot width", "export_plot_height": "Plot height",
}
# The inputs that start something which can change the session without a change of the recipe selector: Restore (the list, a session card, the newest save, the yes to the
# question before it), the two imports and their
# answers, the example-data question, new data and a metadata update, a new session, the deletions. The page is told at the start, so that nothing is typed into the
# session that is left. A recipe switch needs no line: the page sees it itself. `test_export_ready_session_change.py` reads the handlers and fails when one that can change
# the session is missing here.
EXPORT_SESSION_CHANGE_INPUTS = (
    "session_list_choice", "session_load_newest", "session_import_upload", "import_bundle_upload", "session_import_replace", "session_import_keep",
    "example_data_answer", "data_import_multi_upload", "data_import_apply", "data_import_new_session_yes", "session_start_for_new_template",
    "session_delete_one_confirm", "session_delete_all_confirm", "session_card_restore", "leave_pending_yes",
)
# The fields of the Export panel the download reads. The page greys the button when one of them changes; the server
# echoes the values it holds for exactly these ids (app/src/www/export_ready.js).
EXPORT_PANEL_FIELDS = (
    "export_user_name", "export_preset",
    "export_plot_format", "export_report_format", "export_plot_width", "export_plot_height",
)
# The recipe selector is watched with the Export fields: a change of recipe greys the button at once, and the button opens
# only when the server holds the selector the page shows (F1 of the review: a press right after a switch exported the new
# recipe with the old recipe's field values).
EXPORT_RECIPE_SELECTOR = "data_analysis_recipe_id"

EXPORT_WATCHED_FIELDS = EXPORT_PANEL_FIELDS + (EXPORT_RECIPE_SELECTOR,)
# How long the button waits for the confirmation before it is active again with the notice above (milliseconds).
EXPORT_READY_TIMEOUT_MS = 5000


def recipe_of_shown_session(previous: str | None, key_changed: bool, selector_recipe: str | None) -> str | None:
    """The recipe the session key shown to the page belongs to: the recipe of the selector when the key changed, the one it had when it did not.

    The selector can show a recipe that has no session: the empty choice, or a recipe the app refused (not usable, no data). The key then stays that of the recipe left,
    and the page must not take that session for the recipe it shows (the page names the recipe a choice belongs to by this value, `export_ready.js`)."""
    return selector_recipe if key_changed else previous


def define_export_server(input, output, session, *,
                         chosen_recipe,
                         bootloader, orchestrator, viz_factory,
                         current_app_features, active_cfg,
                         home_state, safe_input,
                         notification_log=None,
                         session_processing_issues=None,
                         view_keys=None,
                         session_manager=None,
                         home_visits=None,
                         steps_recipe=None):
    """Register export-bundle + system-tools handlers.

    Reactive deps (kwargs):
      bootloader         : Path Authority (ADR-031)
      orchestrator       : tier1/tier2 materialiser
      viz_factory        : plot renderer
      current_app_features    : reactive.Value[str]
      active_cfg         : reactive.Calc[ConfigManager]
      home_state         : reactive.Value[dict] | None
      safe_input         : helper (input, key, default) → value
      view_keys          : reactive.Calc[DataAnalysisRecipeKeys]  the keys the open view was built on
      steps_recipe       : () -> str | None, the recipe the audit steps of the view belong to (None: none seen yet)
      home_visits        : () -> int, the returns of HOME from another user space: the panel is drawn again at each (`home_return.py`)
    The export makes the audit copy of the recipe itself from the committed audit steps (`audit_places.audit_copy_for`) and reads the tables of its places and plots through
    `export_places.PlaceReader` (the orchestrator): the same reader as HOME's plot, so a table file equals the table its plot is drawn from. The audit steps are applied to the
    plots whatever the mode on screen is: the export is the Result plus the audit.
    """
    from app.shared.notices import make_notifier
    from app.modules.session_manager import SessionManager
    # Positive inclusion (ADR-071): with the export off nothing of it is registered, so that a changed page cannot reach it
    if not bootloader.is_enabled("export_enabled"):
        return
    _notify = make_notifier(notification_log, "export")

    # D-0288, D-0291, D-0296: the Export fields belong to the loaded recipe and its session (recipe plus data batch). They are
    # remembered here while the app runs, one set per session key, in memory only: nothing is written to disk, and a session
    # Restore or import does not touch them. One store per page session, like home_state.
    _fields_store = ExportFieldsStore()
    _shown = {"key": None, "recipe": None}      # the session key whose fields the panel was last set to show, and the recipe that session belongs to
    _told_texts = {"at": None, "n": 0}          # item 649: the headings and sentences this page was told about (record path, their hash) and the number of that notice

    def _texts_of_recipe(recipe_id: str):
        """(the recipe as it is on disk for this view, its headings and sentences): what an export carries."""
        raw = load_data_analysis_recipe(orchestrator.recipe_file(recipe_id)).raw
        return raw, texts_of(raw)

    def _changed_texts_stop(recipe_id: str, export_keys, told) -> tuple:
        """(the words that say the export is not made, or None; what to record when it is made). A heading or a sentence that was not checked is told first, and the tables are built
        again (item 649, D-2063). Checked is per recipe, not per session: a changed text reaches a page with a new session.

        The next press exports only when the page says it has SHOWN the notice (`export_notice_seen` = its number, export_ready.js). A press that was made before that, such as the
        second of a double click, waits in the queue while the tables are built: it gets the notice again, never the export. No waiting time is used."""
        raw, now = _texts_of_recipe(recipe_id)
        path = record_path(bootloader.get_app_folder("logs"), recipe_id)
        states = read_record(path)
        if states and texts_hash(now) in {state["hash"] for state in states}:
            return None, (path, now)
        if states is None and (not any(now.values()) or can_keep(path)):      # the first export of this recipe: nothing to compare with
            return None, (path, now)
        stamp = (str(path), texts_hash(now))
        with reactive.isolate():
            seen = safe_input(input, "export_notice_seen", 0)
        if _told_texts["at"] == stamp and seen == _told_texts["n"]:
            return None, (path, now)
        graph = build_graph(raw)
        namer = place_namer(raw, graph)

        def place_name(place):
            return namer(place) if graph.has_node(place) else place.split(":", 1)[-1]

        if _told_texts["at"] != stamp:
            rebuild_tables(orchestrator, recipe_id, bootloader.get_app_folder("tables"), export_keys, graph, told)
            _told_texts.update(at=stamp, n=_told_texts["n"] + 1)
        if states:
            return stop_text(changed_lines(states[-1], now, place_name)), None
        why = "The record of the words you checked cannot be read." if states == [] else NOT_KEPT
        return unknown_text(now, why, place_name), None

    def _keep_checked_texts(path, texts) -> None:
        """The texts of the export that is made are checked from now on. An export is never lost because they cannot be kept: that is said, and they are asked about again."""
        if not any(texts.values()) and not can_keep(path):      # no text anywhere: nothing to tell the user about
            return
        try:
            add_state(path, texts)
        except OSError:
            logging.getLogger(__name__).warning("The checked texts could not be recorded in %s", path, exc_info=True)
            with reactive.isolate():
                _notify(NOT_KEPT, type="warning", duration=None)

    def _session_key() -> str:
        """The session key of the loaded recipe and data (the same rule as the session files); empty until both are known.
        A reactive read of home_state: call it inside `reactive.isolate()` unless the caller wants to follow the session."""
        state = home_state.get() if home_state is not None else {}
        return state.get("session_id") or ""

    @output
    @render.ui
    def system_tools_ui():
        # What the panel shows when it is drawn (first time, or again after a user-space switch): the remembered fields of the session that is loaded now. A return to HOME is the only thing
        # that draws it again. The page forgets the panel's last draw when HOME is left (`home_return.py`), so that one draw is made and nothing typed or chosen is wiped by a second one; the
        # user space itself is not read here, because a draw made when HOME is left would be replayed, old, on the return. A recipe switch or a plot tab change never draws it again, the
        # effects below set the fields in place (EXPORT-FLAKE-1). The label always starts empty (D-0296, D-0300).
        if home_visits is not None:
            home_visits()
        with reactive.isolate():
            remembered = _fields_store.fields_for(_session_key())

        # Reminder (Eve, 2026-11-06): only steps sent to audit are exported. Anything tried while
        # exploring (filters on Source, T1, T2 or T3) is a sandbox and is never part of the bundle.
        audit_reminder = ui.div()
        if bootloader.is_enabled("interactivity_enabled"):
            audit_reminder = ui.tags.small(
                "Only steps sent to audit are exported. Filters you are only exploring with are not.",
                class_="text-muted d-block mb-1",
                style="font-size:0.7em;",
            )

        # D-1315 (it replaces D-0298): one bundle, always whole, no tick boxes. The raw data files are always in it (the session part), so the warning of D-0301 stands beside the button
        # that makes the bundle (PROVISIONAL placement and words: the line proposed in D-0301). This output never reads the recipe or the plot tab outside `isolate`: a redraw of the whole panel
        # would put every field back to its default (EXPORT-FLAKE-1, rule R4 of ui_implementation_contract.md section 14).
        raw_data_warning = ui.tags.small(
            "The raw data files go into the zip. Check that they may be shared.",
            class_="text-muted d-block mb-1",
            style="font-size:0.7em;",
        )

        return ui.div(
            # REPRO-IMPORT-1 (#48, ADR-097): put Import first and give it its own
            # bold heading — Eve, 2026-11-10, still couldn't find it after it was given
            # a visible label but left buried below ~10 export form fields and an <hr>.
            # This is a different action from configuring an export, so it gets its own
            # clearly-headed block at the top of the panel, not a line at the bottom.
            # GUARDED: test_shiny_smoke.py::TestPhase25Panels::
            # test_import_a_bundle_block_is_findable_above_export_form asserts this Import
            # block renders ABOVE the "Bundle label / name" Export field by actual pixel
            # position, not just DOM presence — mutation-tested against exactly this ordering
            # regressing. If you reorder these two blocks, that test will fail; update it
            # deliberately, don't just delete it.
            *(
                [ui.div(
                    ui.tags.div(
                        "⬇ Import bundle",
                        style="font-weight:700;font-size:0.85em;margin-bottom:4px;",
                    ),
                    ui.input_file(
                        "import_bundle_upload", "Import bundle (.zip)",
                        accept=[".zip"], multiple=False,
                    ),
                    ui.tags.small(
                        "Only a reproducibility bundle can be imported here"
                        + ("; a session zip is imported in the Session panel (Import session). "
                           if bootloader.is_enabled("session_management_enabled") and import_allowed(bootloader.is_enabled, "session_zip") else ". ")
                        + ("The session of the bundle is stored in the Session panel (it is not opened: press Restore there)."
                           if bootloader.is_enabled("session_management_enabled") else f"The session of the bundle is stored but cannot be restored here. {NO_SESSION_PANEL}"),
                        class_="text-muted d-block mb-1",
                        style="font-size:0.7em;",
                    ),
                    class_="upload-row",
                    style="background:#f8f9fa;border-radius:4px;padding:6px 8px;margin-bottom:8px;",
                ), ui.hr(class_="my-2")]
                # D-1334: off means the whole block is not created, not hidden (ADR-071)
                if import_allowed(bootloader.is_enabled, "bundle") else []
            ),
            ui.div(
                ui.tags.div(
                    "⬆ Export bundle",
                    style="font-weight:700;font-size:0.85em;margin-bottom:4px;",
                ),
                ui.input_text(
                    "export_user_name", label="Bundle label / name",
                    placeholder="label (no spaces, no special characters)…",
                    value=EXPORT_LABEL_DEFAULT,
                ),
                ui.input_radio_buttons(
                    "export_preset",
                    label="Quality",
                    choices={"web": "Web / Presentation", "publication": "Publication (≥600 DPI)"},
                    selected=remembered["export_preset"],
                    inline=False,
                ),
                ui.input_radio_buttons(
                    "export_plot_format",
                    label="Plot format",
                    choices={"png": "PNG", "svg": "SVG", "pdf": "PDF"},
                    selected=remembered["export_plot_format"],
                    inline=True,
                ),
                ui.tags.small(
                    "SVG is resolution-independent — rescale or convert to any dimension or format without quality loss.",
                    class_="text-muted d-block mb-1",
                    style="font-size:0.7em;",
                ),
                ui.input_radio_buttons(
                    "export_report_format",
                    label="Report format",
                    choices={"html": "HTML", "pdf": "PDF", "docx": "DOCX"},
                    selected=remembered["export_report_format"],
                    inline=True,
                ),
                ui.panel_conditional(
                    "input.export_plot_format === 'pdf' && input.export_report_format === 'html'",
                    ui.tags.small("An HTML report shows PNG copies of the figures, not the PDF files.", class_="text-muted d-block mb-1", style="font-size:0.7em;"),
                ),
                ui.panel_conditional(
                    "input.export_plot_format === 'pdf' && input.export_report_format === 'docx'",
                    ui.tags.small("A DOCX report shows SVG copies of the figures, not the PDF files.", class_="text-muted d-block mb-1", style="font-size:0.7em;"),
                ),
                ui.div(
                    ui.tags.label("Plot size (inches)", class_="d-block mb-1"),
                    ui.div(
                        ui.input_numeric("export_plot_width",  "W", value=remembered["export_plot_width"],  min=2, max=30, step=0.5),
                        ui.input_numeric("export_plot_height", "H", value=remembered["export_plot_height"], min=2, max=30, step=0.5),
                        class_="d-flex gap-2",
                    ),
                    class_="mb-1",
                ),
                audit_reminder,
                # The one line about the log of the ids (D-0582): a slot of its own, so that a change of the warning never draws this panel's fields again (R4).
                ui.output_ui("export_id_warning_ui"),
                raw_data_warning,
                ui.output_ui("export_comments_line"),
                ui.download_button(
                    "export_bundle_download",
                    "💾 Export Bundle",
                    class_="btn-success btn-sm w-100 mt-1",
                    # the start of an export is a new action of the panel: the result of the one before goes (result lines of the panels)
                    onclick="Shiny.setInputValue('export_started', Date.now(), {priority: 'event'});",
                ),
                class_="mb-2 px-2",
                style="font-size:0.8em;",
                id="export_ready_panel",
                **{
                    "data-ready-fields": json.dumps(list(EXPORT_WATCHED_FIELDS)),
                    "data-recipe-field": EXPORT_RECIPE_SELECTOR,
                    "data-remember-fields": json.dumps(list(REMEMBERED_EXPORT_FIELDS)),
                    "data-text-waiting": EXPORT_READY_TEXTS["waiting"],
                    "data-text-lost": EXPORT_READY_TEXTS["lost"],
                    "data-text-unchecked": EXPORT_READY_TEXTS["unchecked"],
                    "data-text-replaced": EXPORT_READY_TEXTS["replaced"],
                    "data-field-names": json.dumps(EXPORT_FIELD_NAMES),
                    "data-text-fields-wait": EXPORT_READY_TEXTS["fields_wait"],
                    "data-text-fields-open": EXPORT_READY_TEXTS["fields_open"],
                    "data-timeout-ms": str(EXPORT_READY_TIMEOUT_MS),
                },
            ),
            class_="px-2",
            style="font-size:0.8em;"
        )

    def _announce_change_of(input_id: str) -> None:
        # before every handler of that input (priority), and sent at once: the handler may work for a long time
        @reactive.effect(priority=1000)
        @reactive.event(lambda: safe_input(input, input_id, None), ignore_none=True)
        async def _say_the_session_is_changing():
            await session.send_custom_message("export_session_changing", {})

    for _input_id in EXPORT_SESSION_CHANGE_INPUTS:
        _announce_change_of(_input_id)

    # The session key as a value of its own, so that what follows it runs when the KEY changes and not at every other change of
    # home_state (a filter, a tab): each run tells the page and greys the button.
    _key_now = reactive.Value("")

    @reactive.Effect
    def _follow_the_session_key():
        key = _session_key()
        with reactive.isolate():
            if _key_now.get() != key:
                _key_now.set(key)

    @reactive.effect(priority=-50)
    async def _tell_the_page_its_session():
        """Tell the page which session its Export fields belong to, and with the fields when the session changed (D-0288, D-0296).

        Runs when the session key changes, after every change of the recipe selector (after the work of that change, which has
        priority 0, so the key it sets is final), and when the page asks (it missed the message at load). The message carries
        the key and, when the session changed, the session's remembered fields with an empty label; the page puts them in the
        panel and takes the key in one step, so the key and the values it shows never part. The panel is not drawn again for
        this (EXPORT-FLAKE-1). Nothing here reads the Export inputs: the server's copy of them is whatever the page last sent,
        which is what the echo below compares with the screen (D-0270)."""
        recipe = safe_input(input, EXPORT_RECIPE_SELECTOR, None)     # a dependency: the work of a recipe switch is done when this runs, so the key below is the key of THIS recipe
        safe_input(input, "export_page_ready", 0)           # a dependency: the page asks again after its handlers exist
        key = _key_now.get()
        with reactive.isolate():
            changed = key != _shown["key"]
            _shown["key"] = key
            _shown["recipe"] = recipe_of_shown_session(_shown["recipe"], changed, recipe)
            # the page must know whose key it is: while the selector shows another recipe (or none, or one that was refused and left the key as it was), a choice is not of this session
            message = {"key": key, "recipe": _shown["recipe"]}
            if changed and key:
                _fields_store.begin_session(key)
                message["values"] = {**_fields_store.fields_for(key), EXPORT_LABEL_FIELD: EXPORT_LABEL_DEFAULT}
        await session.send_custom_message("export_session", message)

    @reactive.effect(priority=-100)
    async def _confirm_export_inputs():
        """Tell the page which values of the Export panel the server holds, and for which session (D-0270).

        Runs after every change of a field and after every ping of the page (`export_client_ping`, sent at each change,
        so that a change that leaves the values as they were is confirmed too). It reads every field the download reads, and
        the recipe selector, and sends them back with the last ping it has seen and the session the server shows; the page
        opens the Export button when the key is the one the page was told last and the values equal what is on the screen.
        Its priority is below the effect that tells the page its session, so in one round of work the page is told first.
        This effect runs after the input messages were applied, so a download pressed after the echo reads the same values
        (the race of question 20: input messages are applied under the reactive lock, a download request is handled without
        it)."""
        ping = safe_input(input, "export_client_ping", 0)
        held = {}
        for field in EXPORT_WATCHED_FIELDS:
            try:
                held[field] = getattr(input, field)()
            except Exception:
                continue    # a field that is not on the page: the page skips it too
        with reactive.isolate():
            key = _shown["key"] or ""
        await session.send_custom_message("export_ready_echo", {"ping": ping, "key": key, "values": held})

    @reactive.Effect
    @reactive.event(input.export_field_change)
    def _remember_what_the_page_shows():
        """Remember a choice the user made, under the session the PAGE says it was showing when the user made it (D-0288).

        The page sends the key it was last told with each change. The key that is current when the report arrives may be another
        one (two quick recipe switches), and writing the value there would store one session's choice under the other (F2 of the
        review). A report for a key the server never announced is dropped; the page then gets the fields of the real session
        from the message above, so the user sees what the server holds and nothing is lost unseen (D-0050)."""
        report = input.export_field_change() or {}
        key = str(report.get("key") or "")
        value = report.get("value")
        if value is None:
            return          # an empty number box is not a choice
        try:
            stored = _fields_store.remember(key, report.get("field"), value)
        except ValueError as error:
            _notify(f"An Export choice could not be remembered: {error}", type="error", duration=10)
            return
        if not stored and key:
            _notify("An Export choice was made for a session this app did not announce and was not remembered: check the Export "
                    "fields before you export.", type="warning", duration=10)

    @render.download(filename=lambda: _export_bundle_filename())
    async def export_bundle_download():
        """The download of the export; a refusal names no folder of this computer (`clean_refusal`)."""
        shown = bundle_text(bootloader)
        if drop_unreadable_source_date_epoch():      # before a figure or the report is written: matplotlib, Quarto and LaTeX read it and fail on it
            logging.getLogger(__name__).warning("SOURCE_DATE_EPOCH of this computer is no date: it is not used.")
        async for _chunk in _export_bundle_guarded():
            yield clean_refusal(_chunk, shown)

    async def _export_bundle_guarded():
        """The export, with the one plain line (D-1553) for a scratch folder that cannot be written: the user gets the notification and a zip that says the export was not made,
        never a failed download with no message, and never a wrong cause."""
        with reactive.isolate():
            _session = (home_state.get() or {}).get("session_id") or "" if home_state is not None else ""
            if refuse_if_changed(session_manager, _session, NOT_EXPORTED_WORDS, writing=False):      # item 665: the bundle would hold the older steps of this page
                _words = refusal_words(session_manager, _session, NOT_EXPORTED_WORDS)
                _notify("\u274c " + _words, type="error", duration=None)
                yield blocked_export_zip(_words)
                return
        try:
            # the bar of the export, which draws every figure; the page puts the time passed beside the bar (item 657)
            with progress_bar(session, "Making the export bundle"):
                async for _chunk in _export_bundle_body():
                    yield _chunk
        except WriteFailure as _write_failure:
            with reactive.isolate():
                _notify("\u274c " + _write_failure.text, type="error", duration=None)
            yield blocked_export_zip(_write_failure.text)
        except ZipMemberCollision as _collision:      # FROM-EXPORT-FIX 4: two files of one name are refused with the plain line, never a zip with a shadowed table
            with reactive.isolate():
                _notify("\u274c " + _collision.text, type="error", duration=None)
            yield blocked_export_zip(_collision.text)
        except Exception as _fault:      # FROM-EXPORT-FIX 1: a fault of the machine or an unexpected one is told in one plain line, never a failed download with no word
            _fault_text, _machine = export_fault_text(_fault, _contact_name())
            _fault_text = bundle_text(bootloader)(_fault_text)      # the screen too: the log below keeps the full paths
            if failure_kind(_fault) == UNKNOWN:
                logging.getLogger(__name__).exception("The export stopped for an unexpected fault")      # a programming error stays in the log
            else:
                logging.getLogger(__name__).warning("The export stopped: %s: %s", type(_fault).__name__, _fault)      # the log keeps the name
            with reactive.isolate():
                _notify("\u274c " + _fault_text, type="error", duration=None)
            yield blocked_export_zip(_fault_text)

    async def _export_bundle_body():
        """
        Phase 21-I: Export Results Bundle.

        Produces a zip file containing (ADR-097, #45 — Publication content, never the
        recipe or raw data; see effective_run.yaml below for the shared verification
        record, and the optional Mode 2 add-on for the recipe/data themselves):
        - plots/          one picture per plot, in the plot format of the panel (SVG by default, D-0294)
        - data/           T1 TSV for each dataset referenced by active plots, and for each table that no plot reads (D-0457)
        - audit_steps.yaml human-readable audit record backing the Methods prose (when the session holds an audit step)
        - effective_run.yaml   the four verification hashes, per-plot seeds, environment —
                          written identically whether or not Mode 2 is checked
        - report.qmd      Quarto source report embedding all plots and datasets
        - README.txt      Bundle data analysis recipe (timestamp, data analysis recipe, app features, preset)
        - session/<session id>/ the session as the app stores it, byte for byte (the register, the copy of the original recipe, the data copies, every save of the audit steps) with the
                          copies of the id log and the audit log beside it (ES-2: one writer with the session zip of the Session panel, D-1317; always, D-1315)
        """
        import io
        import zipfile
        import tempfile
        import datetime
        import copy

        now = datetime.datetime.now()
        ts = now.strftime("%Y%m%d_%H%M%S")
        raw_name = safe_input(input, "export_user_name", "user").strip() or "user"
        # The label as a name: letters kept (the Nordic ones too, D-1279), any other character `_`, NFC (D-1283)
        safe_name = bundle_label(raw_name)
        preset = safe_input(input, "export_preset", _FIELD_DEFAULTS["export_preset"])
        plot_fmt = safe_input(input, "export_plot_format", _FIELD_DEFAULTS["export_plot_format"])
        report_fmt = safe_input(input, "export_report_format", _FIELD_DEFAULTS["export_report_format"])
        plot_width  = float(safe_input(input, "export_plot_width",  _FIELD_DEFAULTS["export_plot_width"]))
        plot_height = float(safe_input(input, "export_plot_height", _FIELD_DEFAULTS["export_plot_height"]))
        app_features = current_app_features.get()
        dpi = 300 if preset == "web" else 600
        _shown = bundle_text(bootloader)      # every text about a fault that goes into the bundle: no folder of this computer

        data_analysis_recipe_id = chosen_recipe()
        try:
            cfg = active_cfg()
            # ADR-089: one set of chained keys for the whole export; every stored stage is checked
            # against it instead of being reused by file name.
            export_keys = orchestrator.compute_data_analysis_recipe_keys(data_analysis_recipe_id)
            _unreadable = None
        except (ValueError, FileNotFoundError) as _error:  # GATE-GAP-1: the recipe cannot be read any more
            _unreadable = _error
        with reactive.isolate():
            # W2: a view exports from the session's copy of its template; the template on disk failing its checks is not what this export is made from
            _refusal = None if (_unreadable is None and orchestrator.recipe_run(data_analysis_recipe_id) is not None) else export_refusal(bootloader, data_analysis_recipe_id, _unreadable, _notify)
        if _refusal is not None:
            yield _refusal
            return

        # EXPORT-KEYCHECK-1: the keys of the open view must equal the keys now. If a data analysis recipe or
        # data file changed after the view was opened, refuse: what is exported must be what the
        # user looked at.
        with reactive.isolate():
            _view = view_keys() if view_keys is not None else None
        # The tables in scope: the collections the plots of this export read (every export holds all plots of the recipe), and the tables no plot reads.
        # D-0457: it also reads the tables no plot reads (their Tier 1 file is in the bundle), so their keys are checked too.
        _graph0 = build_graph(cfg.raw_config)       # the places and plots of the recipe as written
        _place_name = place_namer(cfg.raw_config, _graph0)      # the report names a place as HOME does (D-1704)
        _readme_plot = lambda _p: display_names.plot_name_with_id(cfg.raw_config, _p)      # the text files of the bundle: the files are named by the id
        _all_tables = _ep.tables_of_recipe(_graph0)
        _scope_tables_now = sorted(_all_tables)
        _changes = changed_since_view(_view, export_keys, _scope_tables_now)
        if _changes:
            _text = blocked_export_notice(_changes, _view, export_keys, tables=_scope_tables_now)
            with reactive.isolate():
                _notify("Export blocked: " + "; ".join(_changes) + " changed since this view was opened. "
                        "Reload the page (F5), check the plots, then export again.",
                        type="error", duration=None)
            yield blocked_export_zip(_text)
            return

        # A table of this export built while its recipe or data changed is returned but not stored: the orchestrator tells
        # through this list, and the export is refused at the end (STALE-KEY-STORE-1, D-0005, D-0050).
        _build_changes: list[str] = []

        def _on_build_change(change):
            if change.text not in _build_changes:
                _build_changes.append(change.text)

        groups = cfg.raw_config.get("analysis_groups", {})

        # Collect all (plot_id, entry) pairs for this export
        all_plots = export_plot_entries(cfg.raw_config)

        # ── SEED-HOLDS-1 (ADR-104 point 3, ADR-097 decision 2): one seed per random layer of each plot ──
        # audit pin > the number the recipe writes on that layer > the factory's seed (0) when it writes none.
        # HOME draws no seed and a recipe cannot ask for a random one (S1).
        # The plot is rendered with these seeds, the record holds them, and the saves of the session carry the Reshuffle pins (C7).
        # The pin is read from home_state with no audit-trail flag in between (plot_seeds.export_seed_plan):
        # Reshuffle is not gated by it, so the export holds what the user saw.
        with reactive.isolate():
            _home_state_now = home_state.get() if home_state is not None else None
        # Just after the recipe is changed the view still holds the audit steps and Reshuffle pins of the recipe before: they are never read as this recipe's (the page greys the button too).
        _of = steps_recipe() if steps_recipe is not None else None
        if _of not in (None, data_analysis_recipe_id) and any((_home_state_now or {}).get(f) for f in ("audit_pipeline", "plot_overrides")):
            _text = notice(f"The audit steps in this view belong to the recipe '{_of}', not to the recipe '{data_analysis_recipe_id}' that is exported, so nothing was exported",
                           "wait until the page shows the recipe you chose, then export again")
            with reactive.isolate():
                _notify("\u274c " + _text, type="error", duration=None)
            yield blocked_export_zip(_text)
            return
        _plot_seeds = export_seed_plan(
            dict(all_plots), _home_state_now, default=viz_factory.default_random_state,
            recipe_default=(cfg.raw_config.get("plot_defaults") or {}).get("random_state"),
        )

        # ── Collect the audit data: every audit step at every tier is one node written at a place (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`) ──────────
        # The audit steps (demo steps 4 and 7): one step is one record, always applied to every plot built from its place (its own tier 3 or a table above it).
        _place_nodes_all: list[dict] = []
        _place_records: list[dict] = []
        _place_plot_ids: set[str] = set()
        _set_aside_records: list[dict] = []      # S7: steps written and SET ASIDE after a metadata update (not applied): listed, never applied (D-0715)
        _all_steps_of_view: list = []
        if home_state is not None and bootloader.is_enabled("t3_sandbox_enabled"):
            _all_steps = home_state.get().get("audit_pipeline", []) or []
            _all_steps_of_view = _all_steps
            _place_nodes_all = _committed_place_nodes_of(_all_steps)
            _set_aside_nodes = set_aside_nodes(_all_steps)
            if _place_nodes_all or _set_aside_nodes:
                # a step may be written AT a place the audit made for one plot: the recipe as written does not have it, so the names of the places and the plots built from them
                # are both read from the recipe with those places
                _named_raw = with_places_for_plots(cfg.raw_config, [n["for_plot"] for n in _place_nodes_all + _set_aside_nodes if n.get("for_plot")])
                _graph = build_graph(_named_raw)
                _place_name = place_namer(_named_raw)
                _place_records = place_step_records(_graph, _place_nodes_all, _named_raw)
                _set_aside_records = place_step_records(_graph, app_texts_cleaned(_set_aside_nodes, bundle_text(bootloader)), _named_raw)
                _place_plot_ids = {p for rec in _place_records for p in rec["plots"]}
        _set_aside_pairs = [(str(r["id"]), str(r["place"])) for r in _set_aside_records]

        # C4 (D-1324): the session part of the bundle is the session as it was SAVED. A view whose steps (and Reshuffle pins) differ from the newest save of its session is not exported:
        # the bundle would not give the figures on the screen again at an import. No session, or a session with no save while the view has steps: the session part is built at export (D-1321).
        _view_steps = normalise_audit_steps(_all_steps_of_view)
        _trial_refusal = trial_steps_refusal(_view_steps)      # trial slice T0: a tried step is never exported
        if _trial_refusal:
            with reactive.isolate():
                _notify(_trial_refusal, type="error", duration=None)
            yield blocked_export_zip(_trial_refusal)
            return
        _view_overrides = dict((_home_state_now or {}).get("plot_overrides") or {})
        with reactive.isolate():
            _session_id_now = _session_key()
        _session_mode, _session_refusal = steps_check(session_manager, _session_id_now, _view_steps, _view_overrides)
        if _session_mode == "refused":
            with reactive.isolate():
                _notify(_session_refusal, type="error", duration=None)
            yield blocked_export_zip(_session_refusal)
            return

        # Item 649: a changed heading or sentence stops this press (after the refusals above, before anything of the bundle is made)
        _texts_stop, _texts_checked_at_export = _changed_texts_stop(data_analysis_recipe_id, export_keys, _on_build_change)
        if _texts_stop is not None:
            with reactive.isolate():
                _notify(_texts_stop, type="warning", duration=None)
            await session.send_custom_message("export_texts_notice", {"n": _told_texts["n"]})      # after the notice, in the same order: the page has shown it when it answers
            yield blocked_export_zip(_texts_stop)
            return

        # The audit copy (D-1456, D-1469): made once from the committed place nodes, as HOME makes it; the audit steps are applied to the plots whatever the mode on screen is.
        # A copy that cannot be made or run blocks the export with the reason (never a bundle that differs from its figures).
        _audit_graph = None
        _audit_recipe: dict = {}
        _audit_loaded = _audit_keys = _audit_dir = _plans = None
        _audit_failure: list = []
        if _place_nodes_all:
            try:
                _original = load_data_analysis_recipe(orchestrator.recipe_file(data_analysis_recipe_id))
                _plans = compose_plan_book(orchestrator, data_analysis_recipe_id, _original)
                _audit_copy = audit_copy_for(_original.raw, _place_nodes_all, _plans)
                _integrity = integrity_errors(_audit_copy.recipe, _original.raw, _plans)
                if _integrity:
                    raise AuditRunError(integrity_refusal(_integrity))
                _audit_loaded = loaded_from_resolved(_original, _audit_copy.recipe, _plans)
                _audit_keys = orchestrator.compute_data_analysis_recipe_keys(data_analysis_recipe_id, loaded=_audit_loaded)
                _audit_graph = build_graph(_audit_copy.recipe)
                _audit_recipe = _audit_copy.recipe
                _audit_dir = Path(tempfile.mkdtemp(prefix="sparmvet_export_audit_"))     # the audit's own tables, never the folder of the original's (removed with the reader)
            except AUDIT_ERRORS as _error:
                _audit_failure.append(failure_of(_error, _audit_recipe, _graph0, [_pid for _pid, _ in all_plots]))
        _reader = _ep.PlaceReader(orchestrator, data_analysis_recipe_id, bootloader.get_app_folder("tables"), export_keys, _on_build_change,
                                  audit_loaded=_audit_loaded, audit_dir=_audit_dir, audit_keys=_audit_keys, owns_audit_dir=True)

        def _plot_is_audited(p_id: str) -> bool:
            """True when an audit step changes the table of the plot (the table file of its place is also written audited)."""
            return _audit_graph is not None and _ep.table_file_of_plot(_graph0, p_id, _audit_graph)[1] is not None

        def _read_plot_table(p_id: str):
            """The table a plot is drawn from, lazy: the audited one when an audit step reaches its place, else the table of its place (`materialize_plot_table`). The ONE read of the
            export: the plot and the check before the export read it, as HOME's plot does."""
            return _reader.plot(p_id, audited=_plot_is_audited(p_id))

        _audit_graph_files = _audit_graph       # D-1622 (280.5): the audited table files are written whatever the view the export is made from; a trial never reaches the export (only the committed steps do)

        # The audit pin of a plot (Reshuffle, or an audit override) is a step of the audit trail too, whatever the
        # audit-trail flag: listed in audit_steps.yaml, the Methods text and the report's audit table, and hashed.
        _plot_seed_steps = with_seed_steps({}, _plot_seeds)

        # The export is the Result plus the AUDITED steps (committed with a reason, e.g. removing poor quality data): the user's decision for the publication, always applied.
        # Exploration (filters tried on any table of the view, not sent to audit) is a sandbox and is never exported (Eve, 2026-11-06). What was on screen is not recorded in the bundle (Eve, 2026-12-17).
        audited_plots = {p for p, _ in all_plots if p in _place_plot_ids}      # the plots an audit step reaches (listed in the README and the report)

        # PLOT-TABLE-ORDER-1: check before anything is written. If the audit steps cannot run (in their recorded order), the table, the plot and the exported recipe would differ or
        # fail: nothing is exported. The one read of the export builds the audit copy, which names the step and its place; one error is told, not one per plot.
        _failing: list[StepFailure] = list(_audit_failure)
        _undrawn: dict = {}      # {plot: why} a plot that reads a place the recipe cannot build: not drawn, so not one of the plots the audit steps reach
        if not _failing and _audit_graph is not None:
            # every audited place the export writes and every audited plot table is read once; a failure of a step is named (step, reason, place, plots) by the audit run's own way of finding
            # the step, a failure of the machine or an unknown one is raised, never told as a fault of a step (`export_audit_check`)
            _reads = [(place_namer(cfg.raw_config, _audit_graph)(_n), _n, None, (lambda _n=_n: _reader.place(_audit_graph, _n, audited=True).collect())) for _n in sorted(_ep.audited_nodes(_audit_graph))]
            _reads += [(f"plot {_p}", None, _p, (lambda _p=_p: _read_plot_table(_p).collect_schema())) for _p, _s in all_plots if _p in audited_plots]
            _failing = check_reads(
                _reads,
                lambda _error, _node, _plot: explain_failure(orchestrator, data_analysis_recipe_id, _audit_recipe, bootloader.get_app_folder("tables"), _audit_dir, _error, node=_node, plot=_plot),
                _audit_recipe, _audit_graph, [_pid for _pid, _ in all_plots], _undrawn)
        for _p, _why in _undrawn.items():
            logging.getLogger(__name__).warning("The plot %s is not drawn: %s", _p, _why)
            _undrawn[_p] = _shown(_why)
        audited_plots -= set(_undrawn)
        if _failing:
            with reactive.isolate():
                _named = place_namer(cfg.raw_config, _audit_graph)      # the places as HOME names them, the places the audit made included
                _notify("Export blocked: an audit step cannot run (" + "; ".join(f"{_f.step_id or 'a step'} at {_named(_f.place) if _f.place else 'a place'}" for _f in _failing)
                        + "). See EXPORT_NOT_CREATED.txt in the zip.", type="error", duration=None)
            _blocked = io.BytesIO()
            with ZipWriter(_blocked) as _bz:
                _bz.writestr("EXPORT_NOT_CREATED.txt", blocked_audit_notice(_failing, _named, copy_advice=orchestrator.copy_advice, plot_name=_readme_plot))
            yield _blocked.getvalue()
            return

        # Dataset → plots mapping (used for folder structure + README + report)
        ds_to_plots: dict[str, list[str]] = {}
        for p_id, spec in all_plots:
            ds_key = _ep.plot_table_of(_graph0, p_id)      # the table whose folder holds the plot: the table of the place its `from:` names
            ds_to_plots.setdefault(ds_key, []).append(p_id)

        # ONE folder name for each table key, decided once for the whole export: letters are kept, and two tables never share a folder (TABLE-FOLDER-COLLISION-GUARD, D-1286)
        _folder_of = folder_names(_all_tables)

        def _safe_ds_name(ds_key: str) -> str:
            return _folder_of.get(ds_key) or folder_names([ds_key])[ds_key]

        # FROM-EXPORT-FIX 4: two places that would write one file name are refused before anything is written, with both places named (the zip writer refuses it too, as the last guard)
        _place_names = place_namer(cfg.raw_config, _audit_graph_files or _graph0)      # the places as HOME names them (D-1766)
        _collisions = _ep.colliding_members(_graph0, _safe_ds_name, _audit_graph_files, _place_names)
        if _collisions:
            _member, _whats = next(iter(_collisions.items()))
            _collision = ZipMemberCollision(_member, tuple(_whats))
            with reactive.isolate():
                _notify("\u274c " + _collision.text, type="error", duration=None)
            yield blocked_export_zip(_collision.text)
            return

        buf = io.BytesIO()
        with ZipWriter(buf, mode="w", compression=zipfile.ZIP_DEFLATED) as _archive:
            _clean_text = TextCleaner(_shown, typed=[raw_name, _all_steps_of_view], recipe=cfg.raw_config)
            zf = FingerprintedZip(_archive, clean=_clean_text)
            bundle_dir = f"{ts}_{safe_name}"

            # ── Hashes + Provenance (before tmpdir so image embedding can use it) ──
            # The keys of this export (ADR-089): the file-set hash of the data analysis recipe, the content
            # hash of the data, and the chained key of every stored stage the export reads.
            data_analysis_recipe_sha = export_keys.data_analysis_recipe_sha256
            data_sha = export_keys.data_batch_hash
            # The keys of the tables and of the places with steps (a place with no steps has no table of its own), and of every plot (the key of the place it reads, D-1425).
            stage_keys: dict[str, dict] = {}
            for _table in _all_tables:
                stage_keys[_table] = {"tier1_key": export_keys.tier1_key_of(_table), "place_keys": {}}
            for _node in _graph0.nodes():
                _n = _graph0.node(_node)
                if _n.kind in recipe_tiers.NAMED_KINDS and _n.steps:
                    stage_keys[_n.table]["place_keys"][_n.name] = export_keys.place_key_of(_n.name)
            plot_keys = {_p: export_keys.plot_key_of(_p) for _p, _spec in all_plots}

            tiers_exported = exported_tiers(has_t2=any(_graph0.node(_n).kind == "T2" and _graph0.node(_n).steps for _n in _graph0.nodes()),
                                            has_t3=any(_graph0.node(_n).kind in ("T3", "PS") and _graph0.node(_n).steps for _n in _graph0.nodes()))
            prov = build_export_provenance(
                now=now,
                data_analysis_recipe_id=data_analysis_recipe_id,
                safe_name=safe_name,
                app_features=app_features,
                preset=preset,
                dpi=dpi,
                plot_width=plot_width,
                plot_height=plot_height,
                all_plots=all_plots,
                tiers_exported=tiers_exported,
                data_analysis_recipe_sha=data_analysis_recipe_sha,
                data_sha=data_sha,
                bootloader=bootloader,
                stage_keys=stage_keys,
                plot_keys=plot_keys,
                orchestrator=orchestrator,
                audit_pipeline=normalise_audit_steps((_home_state_now or {}).get("audit_pipeline") or []),
                plot_overrides=(_home_state_now or {}).get("plot_overrides") or {},
            )
            # The notices of the build are held and shown only when the bundle is handed over: an export that is refused
            # (the files changed) hands over a zip with the refusal only, and a text about a bundle nobody receives would mislead.
            _deferred: list[tuple[str, str, int]] = []

            def _later(text: str, type_: str = "warning", duration: int = 12) -> None:
                _deferred.append((text, type_, duration))

            for _prov_problem in prov.get("problems", []):
                _later("⚠️ " + _prov_problem)

            # Parts of this export that are replaced by a `*_ERROR.txt` file inside the zip (D-0050: the user is told on
            # screen too, once, when the export is finished) and pictures that could not take the keys.
            _unwritten: list[tuple[str, str, str]] = []
            _picture_failures: list[tuple[str, Exception]] = []
            _not_written: list[dict] = []      # for effective_run.yaml: the part and the technical name of its error
            _not_written_lines: list[str] = []      # the same parts for README.txt, in plain words

            def _missing_part(what: str, error_type: str, why: str) -> None:
                _not_written.append({"part": what, "error_type": error_type})
                _not_written_lines.append(f"  {what}: {why}")

            def _lost(what: str, exc) -> None:
                """Remember a part that was replaced by a `*_ERROR.txt`. The library's own error carries its remedy apart from
                its problem (`pipeline_error`): the reason is the problem only, the remedy is kept for the Suggestion: list."""
                record = getattr(exc, "pipeline_error", None)
                reason = _shown(reader_reason(exc))
                fix = (getattr(record, "fix", "") or "") if record is not None else ""
                if reason == "a fault inside the app":
                    fix = f"ask {ask_words(_contact_name())}; effective_run.yaml of the bundle and the app's log name the error"
                logging.getLogger(__name__).warning("A part of the export could not be written: %s", what, exc_info=exc)
                _unwritten.append((what, reason, _shown(fix)))
                _missing_part(what, type(exc).__name__, reason)

            # ── Render and save plots ─────────────────────────────────────
            # plot_bytes  → zip's plots/   in the user's chosen format (always).
            # qmd_plot_bytes → _render/    in a Quarto-compatible format.
            #
            # _QUARTO_NATIVE_PLOT_FMTS is the extension point: when adding a new
            # output format (epub, revealjs, …) add one entry here.
            # SVG in PDF output depends on rsvg-convert being available at runtime.
            import shutil as _shutil
            _has_rsvg = _shutil.which("rsvg-convert") is not None
            _QUARTO_NATIVE_PLOT_FMTS: dict[str, set[str]] = {
                # report_fmt → plot formats Quarto can embed natively
                "html":  {"png", "svg", "jpg", "gif", "webp"},
                "pdf":   {"png", "jpg", "pdf"} | ({"svg"} if _has_rsvg else set()),
                "docx":  {"png", "svg", "jpg", "emf"},
            }
            # Per-output fallback format when the user's plot format isn't native.
            # DOCX uses SVG (vector, crisp at any zoom) instead of PNG.
            # PDF and HTML fall back to PNG.
            _QUARTO_PLOT_FALLBACK: dict[str, str] = {
                "html": "png",
                "pdf":  "png",
                "docx": "svg",
            }
            _native = _QUARTO_NATIVE_PLOT_FMTS.get(report_fmt, {plot_fmt})
            _fallback = _QUARTO_PLOT_FALLBACK.get(report_fmt, "png")
            qmd_plot_fmt = plot_fmt if plot_fmt in _native else _fallback
            plot_bytes: dict[str, bytes] = {}      # p_id → bytes (user format)
            qmd_plot_bytes: dict[str, bytes] = {}  # p_id → bytes for Quarto (_render/)
            # D-0269: the warnings of every picture this export draws (a missing font ...), per plot, whether or not the plot
            # was shown in HOME. The same words as HOME's Alerts panel (plot_warning_text).
            _plot_warning_rows: dict[str, list[dict]] = {}
            _warnings_unreadable: list[str] = []
            failed_plots: dict[str, str] = {}      # p_id → why it was not drawn (the report says so, no figure link)
            rows_lines: dict[str, list] = {}       # p_id → the sentences about the rows of its table that the figure does not draw
            _split_plans: list = []                # the plan of the recipe's columns, made only when an empty value is to be explained

            def _plans_for_split():
                if not _split_plans:
                    _split_plans.append(_plans if _plans is not None else compose_plan_book(
                        orchestrator, data_analysis_recipe_id, load_data_analysis_recipe(orchestrator.recipe_file(data_analysis_recipe_id))))
                return _split_plans[0]

            drawn_records: dict[str, dict] = {}    # p_id → the engine and the theme of the plot as it was drawn (effective_run.yaml, D-0248)
            with temporary_folder() as tmpdir:
                tmpdir_path = Path(tmpdir)
                for p_id, spec in all_plots:
                    _ds_key = _ep.plot_table_of(_graph0, p_id)
                    _safe_ds = _safe_ds_name(_ds_key)
                    try:
                        # Build synthetic data analysis recipe with applied filters
                        plot_spec = copy.deepcopy(spec)
                        synthetic_data_analysis_recipe = {
                            "plots": {p_id: plot_spec},
                            "plot_defaults": cfg.raw_config.get("plot_defaults", {}),
                            # the recipe's default engine; the dispatcher reads the plot's own (D-0237)
                            **plot_engine_slot(cfg.raw_config),
                        }

                        # The table the plot reads (ADR-086): the one reader of HOME's plot; the audited table when an audit step reaches the place of the plot
                        lf = _read_plot_table(p_id)

                        # lf is the table of the audit copy when an audit step reaches the plot: the same table as HOME's table and plot, and the file of the bundle

                        # the seed pin of the plot (Reshuffle) is the only per-plot setting the render reads
                        # an audited figure keeps the colours of the original (item 690), in the report as in HOME
                        # read inside the drawing: an original that cannot be read leaves the audited figure in the export, with a warning (item 690)
                        _original = (lambda p=p_id: _reader.plot(p, audited=False)) if p_id in audited_plots else None
                        fig = viz_factory.render(lf, synthetic_data_analysis_recipe, p_id,
                                                 colours_of=_original, **render_seed_args(_plot_seeds[p_id]))
                        # before anything draws the figure: a drawn plot cannot always be counted
                        # the place is looked up inside the call that catches: the line about a figure never costs the figure
                        picture = fig
                        if has_no_row(fig):   # the figure is empty axes: it says so, in the report and in the picture itself
                            _why = lambda in_picture, _p=p_id: why_no_row(   # noqa: E731
                                orchestrator, data_analysis_recipe_id, bootloader.get_app_folder("tables"), cfg.raw_config, _p,
                                _place_nodes_all, _plans, in_picture=in_picture) if _p in audited_plots else ""
                            rows_lines[p_id] = [no_row_line(_why(False))]
                            picture = with_sentence_below(fig, no_row_line(_why(True)).text, plot_width)
                        else:
                            rows_lines[p_id] = plot_lines(fig, lambda columns, _p=p_id: place_origins(
                                cfg.raw_config, _graph0, _plans_for_split, _ep.plot_place(_graph0, _p))(columns))
                        # the record comes from the plot that was just drawn, by the dispatcher that drew it (D-0248)
                        drawn_records[p_id] = viz_factory.record_of(fig, synthetic_data_analysis_recipe, p_id)
                        # WHY: a failure to read the warnings must not lose the picture; it is named in the bundle
                        try:
                            _found = plot_warnings(fig)
                        except Exception:
                            _found = []
                            _warnings_unreadable.append(p_id)
                        if _found:
                            logging.getLogger(__name__).info("Warnings of the plot %s: %s", p_id, [plot_warning_text(w) for w in _found])
                            _plot_warning_rows[p_id] = [
                                {"text": _shown(plot_warning_text(w)), "problem": _shown(w.problem), "fix": _shown(w.fix) if w.fix else w.fix,
                                 "component": w.component, "location": w.location} for w in _found]

                        # Save user-chosen format → zip under {dataset}/plots/
                        plot_path = tmpdir_path / f"{render_name(p_id)}.{plot_fmt}"
                        picture.save(str(plot_path), verbose=False,
                                 format=plot_fmt, dpi=dpi,
                                 width=plot_width, height=plot_height)

                        with open(plot_path, "rb") as f:
                            raw = f.read()
                        # EXPORT-IMG-META-1: embed provenance in image bytes
                        _no_keys = lambda exc, _p=p_id: _picture_failures.append((_p, exc))   # noqa: E731
                        if plot_fmt == "png":
                            raw = _embed_png_provenance(raw, prov, p_id, _ds_key, on_problem=_no_keys)
                        elif plot_fmt == "svg":
                            raw = _embed_svg_provenance(raw, prov, p_id, _ds_key, on_problem=_no_keys)
                        plot_bytes[p_id] = raw
                        zf.writestr(f"{bundle_dir}/{_safe_ds}/plots/{plot_picture_member(p_id, plot_fmt)}", raw)

                        # When SVG plots + PDF report: also render PNG for Quarto
                        # (LuaLaTeX cannot embed SVGs without rsvg-convert)
                        if qmd_plot_fmt != plot_fmt:
                            qmd_path = tmpdir_path / f"{render_name(p_id)}.{qmd_plot_fmt}"
                            picture.save(str(qmd_path), verbose=False,
                                     format=qmd_plot_fmt, dpi=dpi,
                                     width=plot_width, height=plot_height)
                            with open(qmd_path, "rb") as f:
                                qmd_plot_bytes[p_id] = f.read()
                        else:
                            qmd_plot_bytes[p_id] = raw

                    except Exception as e:
                        if isinstance(e, NoRowToDraw) and p_id in audited_plots:      # the same sentence as at the figure in HOME
                            e = e.because(why_no_row(orchestrator, data_analysis_recipe_id, bootloader.get_app_folder("tables"), cfg.raw_config, p_id,
                                                     _place_nodes_all, _plans))
                        # Write error stub so bundle is still complete. ADR-094/
                        # PIPELINE-ERROR-WIRE-2: include the library's real fix text when
                        # the exception carries one (errors.py pipeline_error= kwarg) --
                        # detection without guidance in a file nobody can ask a follow-up
                        # question about is worse than in a live UI.
                        failed_plots[p_id] = _shown(e)
                        drawn_records[p_id] = failed_plot_record(cfg.raw_config, spec, e)
                        drawn_records[p_id]["not_drawn_because"] = _shown(drawn_records[p_id]["not_drawn_because"])
                        _lost(f"the plot '{p_id}'", e)
                        zf.writestr(
                            f"{bundle_dir}/{_safe_ds}/plots/{plot_picture_error_member(p_id)}",
                            _shown(failed_plot_stub(e)),
                        )

                if _picture_failures:
                    _names = ", ".join(f"'{_p}'" for _p, _ in _picture_failures[:8]) + (
                        f" and {len(_picture_failures) - 8} more" if len(_picture_failures) > 8 else "")
                    logging.getLogger(__name__).warning("The keys could not be written into a picture", exc_info=_picture_failures[0][1])
                    _later("⚠️ " + notice(
                        f"The recipe and data keys could not be written into {len(_picture_failures)} picture(s) ({_names}), "
                        f"so those files carry no keys ({_shown(reader_reason(_picture_failures[0][1]))})",
                        "the keys of this export are in README.txt, report.qmd and effective_run.yaml of the bundle; export "
                        "again if you need them inside the pictures"))

                # ── Export data by place (D-1458, D-1516) ─────────────────
                # T1.tsv for every table; T2_<id>.tsv and T3_<id>.tsv for every named place with steps (a place with no steps has no file: it equals the place before it); in an
                # audit step in the session (D-1622: no mode), the `_audited` forms for the places an audit step reaches. A plot has no table file of its own: it reads the place its `from:` names,
                # and the README and the report say which file that is. Whatever the mode and the data choice on screen when Export was pressed (they decide nothing here).
                _written = _ep.write_table_files(_graph0, _reader, _safe_ds_name, lambda name, data: zf.writestr(f"{bundle_dir}/{name}", data),
                                                 audit_graph=_audit_graph_files, on_error=_lost, name_of=_place_names, say=_shown)
                _index = _ep.ExportIndex(_graph0, _written, _safe_ds_name, _audit_graph_files, name_of=_place_names)
                _audited_written = [w for w in _written if w.audited]

                # ── The audit log of the session (D-0679, D-0681, D-0748): this export is an EVENT of it; the log is read back and its last hash is written in the run file (a block of its own) ──
                _audit_records: list = []
                _audit_jsonl = ""
                _audit_log_error = None
                _audit_log_session = ""
                _audit_export_args = None
                try:
                    _audit_state = home_state.get() if home_state is not None else {}
                    _audit_log_session = str((_audit_state or {}).get("session_id") or "")
                    _audit_user_data = bootloader.get_location("user_data")
                    # The export is recorded in the log only AFTER the bundle is complete and handed over (`_record_audit_export_made`, below): a bundle that is refused or fails is never in the log as made.
                    # The copy of the log inside the bundle therefore ends BEFORE its own export; the run file and the README name the hash it ends on, and the EXPORT MADE record names the same hash.
                    _audit_export_args = (_audit_user_data, _audit_state or {}, data_analysis_recipe_id, list(decision_ids(_place_nodes_all)), prov["data_analysis_recipe_sha256"], prov["data_batch_hash"])
                    _alog = _audit_log_of(_audit_user_data, _audit_state or {}, data_analysis_recipe_id)
                    if _alog is not None:
                        # a record of an older version of the app may still name a folder of this computer in a text the app wrote: the views made from the records get a cleaned
                        # copy; audit_log.jsonl stays the file as stored, because each record is hashed in a chain
                        _audit_records = app_texts_cleaned(_alog.read(), bundle_text(bootloader))
                        _audit_jsonl = _alog.path.read_text(encoding="utf-8")
                except Exception as _ale:      # AuditLogError or a disk error: the export goes on, the bundle says so (D-0581: nothing blocks)
                    _audit_log_error = f"{type(_ale).__name__}: {_shown(_ale)}"      # effective_run.yaml keeps the technical name
                    _audit_log_why = _shown(reader_reason(_ale, "read"))
                    _lost("the audit log", _ale)
                _audit_unrecorded = _audit_log_mod.unrecorded_steps(_audit_records, _place_nodes_all)
                # D-1292, D-1320, D-1335: what, where, why, rows removed, samples removed (from the audit log, no second definition), plots and date of each step, for audit_steps.yaml, the README and the report
                _step_facts = step_facts(_place_records, _audit_records, entity_words(cfg.raw_config))
                # the audit recipe's step ids (`audit_<8 hex>_<k>`) stand nowhere else in the bundle: the report names each step by its condition and place and gives the id audit_steps.yaml holds
                _copy_step_node = node_of_copy_step(_place_nodes_all)
                _fact_of_node = {_r["id"]: _f for _r, _f in zip(_place_records, _step_facts)}
                _step_words = {_cid: f"{_fact_of_node[_nid]['what']} at {_fact_of_node[_nid]['where']} (step {_nid} in audit_steps.yaml)"
                               for _cid, _nid in _copy_step_node.items() if _nid in _fact_of_node}
                for _fact in _step_facts:
                    _fact["plots"] = [_p for _p in _fact["plots"] if _p not in _undrawn]      # a plot that reads a place the recipe cannot build is not drawn: no step reaches it

                # The sentences the app says at a figure, after the recipe's remarks: the audit steps that change it (items 650, 689; the line of HOME), then the rows that are not drawn (a refused figure has none)
                _every_figure = None
                if any(_r["action"] in ROW_STEP_TYPES for _r in _place_records):
                    _, _every_figure, _figures_why = figures_and_every(orchestrator, bootloader.get_app_folder("tables"), bootloader.get_app_folder("audit_trial"),
                                                                       data_analysis_recipe_id, [], _place_nodes_all)
                    if _figures_why:
                        logging.getLogger(__name__).warning("what the audit steps take away from the figures could not be computed: %s", _figures_why)

                # Whether the values the recipe works out followed the steps (D-2045), measured by one more run; only a row step can make them not follow
                _calculated = {}
                if any(_r["action"] in ROW_STEP_TYPES for _r in _place_records):
                    _calculated = calculated_run.measure(orchestrator, bootloader.get_app_folder("tables"), bootloader.get_app_folder("audit_trial"), data_analysis_recipe_id, _place_nodes_all)
                    if _calculated is None:      # the measure failed before it knew the figures: every figure a row step reaches says that the app cannot tell
                        _calculated = {p: calculated_values.Verdict(calculated_values.CANNOT_TELL, why=calculated_values.NOT_RUN)
                                       for _r, _f in zip(_place_records, _step_facts) if _r["action"] in ROW_STEP_TYPES for p in _f["plots"]}

                # A column drop takes no line, so nothing is measured for it: told where the recipe works something out from the column (D-2045)
                _drops = [(_n, effective_place(_graph, _n)) for _n in _place_nodes_all if _n.get("node_type") == "drop_column"] if _place_records else []

                def _app_remarks(p_id: str) -> list[str]:
                    reaching = [_r for _r, _f in zip(_place_records, _step_facts) if p_id in _f["plots"]]
                    said = figure_audit_line(p_id, [_r["action"] for _r in reaching], len(_plot_seed_steps.get(p_id, ())), _every_figure, entity_words(cfg.raw_config))
                    worked_out = calculated_values.sentence(_calculated[p_id], entity_words(cfg.raw_config)) if p_id in _calculated and p_id not in failed_plots else None
                    unchecked = calculated_values.dropped_line(_graph, _drops, f"P:{p_id}") if _drops and p_id not in failed_plots and _graph.has_node(f"P:{p_id}") else None
                    return [x for x in (said, worked_out, unchecked) if x] + ([] if p_id in failed_plots else [line.text for line in rows_lines.get(p_id) or []])

                # The notes file beside each picture (D-1948, D-1964): written for a refused figure too (D-2027)
                for p_id, spec in all_plots:
                    _label = plot_report_name(spec, p_id)
                    zf.writestr(f"{bundle_dir}/{_safe_ds_name(_ep.plot_table_of(_graph0, p_id))}/plots/{plot_notes_member(p_id)}", notes_file_text(
                        plot_id=p_id, label=_label, recipe_id=data_analysis_recipe_id, version=(cfg.raw_config.get("info") or {}).get("version"),
                        picture=None if p_id in failed_plots else plot_picture_member(p_id, plot_fmt), refused=failed_plots.get(p_id),
                        notes=figure_notes(spec, _app_remarks(p_id)), steps=_step_facts, seed_steps=_plot_seed_steps, entity=entity_words(cfg.raw_config),
                        warnings=[figure_sentence(row["problem"]) for row in _plot_warning_rows.get(p_id, [])], warnings_unreadable=p_id in _warnings_unreadable,
                        seed_line=seed_caption(_plot_seeds.get(p_id, ())), plot_name=_readme_plot))

                # ── audit_steps.yaml (when T3 has committed changes) — Mode 1 content: the
                # human-readable audit record backing the Methods prose, not the recipe. ──
                if _plot_seed_steps or _place_records or _set_aside_records:
                    try:
                        import yaml as _yaml
                        t3_steps_data = {
                            "generated": now.astimezone().isoformat(timespec="seconds"),
                        }
                        # the seed pins of the plots (Reshuffle): not a step on data, listed apart (PROVISIONAL name `plot_seeds`; before FLOW-3 they sat in a per-plot list `t3_steps`)
                        if _plot_seed_steps:
                            t3_steps_data["plot_seeds"] = {
                                _pid: [
                                    {
                                        "action": n.get("node_type", "unknown"),
                                        **n.get("params", {}),
                                        "reason": n.get("reason", ""),
                                        "committed_at": n.get("created_at", ""),
                                    }
                                    for n in _nodes
                                ]
                                for _pid, _nodes in _plot_seed_steps.items()
                            }
                        # the audit steps, at every tier: where each is written (a table's tier 1 or tier 2, a plot's tier 3), its reason and the plots built from there
                        if _place_records:
                            t3_steps_data["steps_by_place"] = steps_by_place_yaml([
                                {**_r, "what": _f["what"], "rows_removed": _f["rows_removed"], "samples_removed": _f["samples_removed"], "samples_removed_note": _f["samples_note"], "date": _f["date"],
                                 **({"removed_ids": _f["removed_ids"]} if _f["removed_ids"] is not None else {})}
                                for _r, _f in zip(_place_records, _step_facts)])
                            # D-0782 point 5: for each decision the places written and not written, with the rows before and after at each place written; `partial` flags a decision applied at only some places
                            t3_steps_data["decisions"] = [{k: d[k] for k in ("id", "title", "reason", "intended", "written", "not_written", "set_aside", "partial")} | {"rows_before_after": {p: list(v) for p, v in d["rows"].items()}}
                                                          for d in decisions(_place_records + _set_aside_records, set_aside=_set_aside_pairs)]
                        # S7 (D-0715): the steps written and set aside after a metadata update: listed apart, never applied to a table, a plot or this export
                        if _set_aside_records:
                            t3_steps_data["steps_set_aside"] = steps_by_place_yaml(_set_aside_records)
                        zf.writestr(
                            f"{bundle_dir}/audit_steps.yaml",
                            dump_plain(t3_steps_data, sort_keys=False, allow_unicode=True),
                        )
                    except Exception as e:
                        _lost("audit_steps.yaml (the audit steps with their reasons)", e)
                        zf.writestr(f"{bundle_dir}/audit_steps_ERROR.txt", _shown(e))

            # ── effective_run.yaml — written UNCONDITIONALLY, identical content either
            # way, bundle root (ADR-097, #45 corrected scope, Eve 2026-11-09): the single
            # shared, machine-comparable file both modes carry, so two bundles exported
            # SEPARATELY (Mode 1 today, Mode 2 next week) can be proven to match — or, if
            # they differ, show exactly which field differs (recipe/data/audit steps and Reshuffle seed pins changed
            # vs. only engine_fingerprint/git_commit changed, i.e. a software update
            # explains a result difference, not a problem with the analysis). Comparison
            # is per-field, not a single collapsed code and not eyeball-only — #48's
            # per-leg verify logic is the actual comparison tool.
            _audit_last_hash = _audit_records[-1]["hash"] if _audit_records else ""
            import yaml as _yaml
            _contact = export_contact_record(
                (cfg.raw_config.get("info") if isinstance(cfg.raw_config.get("info"), dict) else None),
                bootloader.get_contact(),
            )
            effective_run = {
                "_about": (
                    "Retrospective provenance for this export (field names checked "
                    "against RO-Crate's Provenance Run Crate profile, arXiv:2312.07852, "
                    "where they naturally overlap) — what was actually used, not just "
                    "what the recipe declares as its default. Written identically by "
                    "Publication and Reproducibility exports — compare two separately "
                    "exported copies field by field to confirm they're the same analysis."
                ),
                "generated": now.astimezone().isoformat(timespec="seconds"),
                "data_analysis_recipe_sha256": prov["data_analysis_recipe_sha256"],
                # W2: the recipe the view ran: the session's flat copy of its template, with its hash and the day it was taken
                "recipe_run": prov["recipe_run"],
                "data_batch_hash": prov["data_batch_hash"],
                "audit_steps_sha256": prov["audit_steps_sha256"],
                "engine_fingerprint": prov["engine_fingerprint"],
                "containerized": prov["containerized"],
                "image_ref": prov["image_ref"],
                "uv_lock_sha256": prov["uv_lock_sha256"],
                "git_commit": prov["git_commit"],
                "app_version": prov["app_version"],
                "release_version": prov["release_version"],
                "contact": _contact["contact"],
                "contact_source": _contact["contact_source"],
                "software_versions": prov["software_versions"],
                **({"not_recorded": prov["not_recorded"]} if prov["not_recorded"] else {}),
                "data_source_paths": prov["data_source_paths"],
                # S5: which data the figures came from, in words a reader can check: original name, date, sha256, read from the app's copy or the usual place
                "data_files": prov.get("data_files", {}),
                # the engine of each tier and plot, the theme as applied, the versions of the libraries behind them (D-0248):
                # the Publication export carries no recipe, so this is the only place the engine of the export is written
                "engines": engine_record(cfg.raw_config, all_plots, drawn_records),
                "seeds_per_plot": seeds_per_plot_record(_plot_seeds),
                "seed_source_per_plot": seed_sources_per_plot(_plot_seeds),
                "seeds_per_layer": seeds_per_layer_record(_plot_seeds),
                "plot_warnings": _plot_warning_rows,
                "plot_warnings_unreadable": list(_warnings_unreadable),
                # the audit log of the session (D-0681): the hash of its last record, so that a later cut of the end of the log can be seen; a block of its own, not one of the fields compared to prove "same analysis"
                "audit_log": {"file": "audit_log.jsonl", "records": len(_audit_records), "last_record_hash": _audit_last_hash, "session_id": _audit_log_session, "error": _audit_log_error},
                # S10: the ids and versions of the register the export was made from (a block of its own: not a field compared to prove "same analysis")
                "session": _session_record(),
            }
            _not_counted = {p: line.why_not_counted for p, lines in rows_lines.items() for line in lines if line.why_not_counted}
            if _not_counted:
                effective_run["rows_not_counted"] = _not_counted
            # effective_run.yaml is written at the very end (after the README and the session part), because it holds the fingerprint of every other file of the bundle (D-1324).

            # data_analysis_recipe_sha, data_sha, tiers_exported, prov — all computed before tmpdir block.

            # ── Lineage graph (ADR-074) ───────────────────────────────────
            # Shared-node DAG: one lineage_graph.json per export.
            # Nodes are deduplicated by schema_id+type so datasets shared
            # across multiple plots appear only once.
            _lineage_nodes: dict[str, dict] = {}
            _lineage_edges: set[tuple[str, str]] = set()
            _lineage_per_plot: dict[str, list[str]] = {}
            _lineage_ok = False
            try:
                from utils.recipe_structure import recipe_structure_of_file as _rsf
                _mnf_path_obj = orchestrator.recipe_file(data_analysis_recipe_id)      # W2: the recipe the view ran (the session's copy)
                if _mnf_path_obj:
                    # D-1514: a place the audit made (steps for one plot, a named place the audit created) is shown in the lineage like a named place, so the lineage is read from the
                    # audit copy when there is one (it is the original plus the audit's places); without audit steps it is the recipe the view ran, unchanged
                    _lineage_scratch = tempfile.mkdtemp(prefix="sparmvet_export_lineage_") if _audit_recipe else None
                    try:
                        _mnf_str = lineage_recipe_file(str(_mnf_path_obj), _audit_recipe, _lineage_scratch)
                        _mnf_structure = _rsf(_mnf_str)  # the recipe is loaded once for all plots
                        # FROM-EXPORT-FIX 6: the nodes are the places of the recipe and its plots, the edges are the edges of the recipe graph (app/modules/export_lineage.py)
                        _lineage_nodes, _lineage_edges, _lineage_per_plot = lineage_of_recipe(_mnf_structure, _mnf_str, [_p for _p, _ in all_plots])
                    finally:
                        if _lineage_scratch:
                            shutil.rmtree(_lineage_scratch, ignore_errors=True)

                    if _lineage_nodes:
                        import json as _json
                        _graph_payload = {
                            "generated": now.astimezone().isoformat(timespec="seconds"),
                            "nodes": list(_lineage_nodes.values()),
                            "edges": [
                                {"from": _f, "to": _t}
                                for _f, _t in sorted(_lineage_edges)
                            ],
                            "plot_ids": [_p for _p, _ in all_plots],
                            "lineage_per_plot": _lineage_per_plot,
                            "description": (
                                "Shared-node directed acyclic graph (DAG) of the data "
                                "lineage for this export. "
                                "Nodes are deduplicated by schema_id+type — a dataset "
                                "shared by multiple plots appears only once. "
                                "Every place of the recipe is a node, also a place that no plot reads; "
                                "the edges are the edges of the recipe graph. "
                                "Edge direction: upstream → downstream "
                                "(data_source → wrangling → join → named place → plot_spec)."
                            ),
                        }
                        zf.writestr(
                            f"{bundle_dir}/lineage/lineage_graph.json",
                            _json.dumps(_graph_payload, indent=2),
                        )
                        _lineage_ok = True
            except Exception as _le:
                _lost("the lineage graph", _le)
                zf.writestr(
                    f"{bundle_dir}/lineage/lineage_graph_ERROR.txt",
                    f"Lineage graph generation failed:\n{_shown(_le)}",
                )

            # ── The log of the ids (D-0575, D-0576, D-0582, D-0592) ────────────────────────────────────────────────
            # What the checks of the ids found for the recipe and the data of THIS export, with the log of the user folder (the entries that say a person
            # read it too). Always in the bundle when a table takes part: "the person utilizing the results MUST read that log" (D-0582).
            _user_data = bootloader.get_location("user_data")
            _id_run = run_id_checks(orchestrator, data_analysis_recipe_id, cfg.raw_config, export_keys, _user_data)
            _id_log = export_log_text(_user_data, _audit_log_session, data_analysis_recipe_id, _id_run, export_keys.data_analysis_recipe_sha256, export_keys.data_batch_hash, say=_shown)
            if _id_log is not None:
                zf.writestr(f"{bundle_dir}/id_log.yaml", _id_log)
                if _id_run.report is None:      # no table takes part: the file is there for the repeated lines, and no ids were compared
                    id_log_line = ("  id_log.yaml       — the log of the ids: the lines that are in a data file more than once (no table takes part in the check of the ids, "
                                   "so no ids were compared); read it before you rely on the results")
                else:
                    id_log_line = ("  id_log.yaml       — the log of the ids: the ids that tables lack, the lines added for them (the app's words for such a line: "
                                   f"\"{added_line_words()}\"; what it means for each table is the sentence of the recipe maker, given beside) and the lines with no usable id"
                                   + (", and the lines that are in a data file more than once" if _id_run.repeated else "")
                                   + "; read it before you rely on the results" + (f" (the ids are equal in {'every table that was compared' if _id_run.not_compared else 'every table'})" if not _id_run.lines else ""))
            elif _id_run.error:
                zf.writestr(f"{bundle_dir}/id_log_ERROR.txt", _shown(_id_run.error))
                _lost("the log of the ids", _id_run.fault)
                id_log_line = f"  id_log_ERROR.txt  — the log of the ids could not be made ({reader_reason(_id_run.fault, 'read')})"
            else:
                id_log_line = None   # no table of the recipe takes part in the completion of the ids: there is no log
            # ── The audit log in every bundle, at the top level (D-0679): the history file and its human view, made from the file now; with no step the view says so plainly ──
            zf.writestr(f"{bundle_dir}/audit_log.jsonl", _audit_jsonl)
            zf.writestr(f"{bundle_dir}/audit_log.md", _audit_log_mod.render_view(_audit_records, session_label=_audit_log_session, recipe_id=data_analysis_recipe_id,
                                                                                    id_log_line=("Id log: id_log.yaml (the log of the ids is a file of its own)" if id_log_line else ""), unrecorded=_audit_unrecorded,
                                                                                    note=AUDIT_LOG_BUNDLE_NOTE))
            _audit_size_line = _audit_log_mod.size_line(len(_audit_jsonl.encode("utf-8")), max((len(x) for x in _audit_jsonl.splitlines()), default=0))
            audit_log_line = (f"  audit_log.jsonl, audit_log.md — the audit log of the session: every audit step added or removed, with who, when, why and what it removed (the ids of the removed rows, all of them); "
                              f"audit_log.md is the human view made from it. {len(_audit_records)} record(s); last record hash {_audit_last_hash or 'none'} (also in effective_run.yaml). "
                              f"This export is written into the log of the session only after the bundle is complete, so this copy does not hold it: the EXPORT MADE record names this last hash."
                              + (f" {_audit_size_line}" if _audit_size_line else "") + (f" The log could not be fully read or written ({_audit_log_why}); ask {ask_words(_contact_name())}, effective_run.yaml names the error." if _audit_log_error else "")
                              + (f" {_audit_unrecorded} applied step(s) have no record in it." if _audit_unrecorded else ""))
            # What the README and the report say about the ids (D-0582): what was found, in the app's words with the sentence of the recipe maker, and whether
            # the warning was read in the app or the log is "automatic, no user". Never a reason to refuse the export.
            _id_sentences = export_sentences(_id_run, read_status(id_log_folder(_user_data), _audit_log_session,
                                                                   export_keys.data_analysis_recipe_sha256, export_keys.data_batch_hash,
                                                                   content_fingerprint(_id_run)),
                                              bootloader.is_enabled("test_lab_enabled"), remedies_of(bootloader.is_enabled))

            # ── The guide of the recipe, beside the audit steps: the author's file, byte for byte, nothing added (D-1634, D-1639, D-1660) ──
            # A fault of the guide never stops the export (D-1656): the bundle is written without it and says so in README.txt, the report and the notice. A fault of the MACHINE (no memory, no space,
            # no right) is not hidden: it goes to the one handler of the export (`export_fault_text`), as every other fault of the machine does.
            try:
                _guide = recipe_guide_view.guide_view(orchestrator, data_analysis_recipe_id, orchestrator.recipe_run(data_analysis_recipe_id), cfg.raw_config)
            except Exception as _guide_fault:
                if failure_kind(_guide_fault) == MACHINE:
                    raise
                logging.getLogger(__name__).exception("The guide of the recipe could not be read for an export")
                _guide = recipe_guide_view.guide_failed(data_analysis_recipe_id, _guide_fault)
                _missing_part("the guide of the recipe", type(_guide_fault).__name__, reader_reason(_guide_fault, "read"))
                _later("⚠️ " + _guide.notices[0])
            if _guide.data:
                zf.byte_for_byte.add(f"{bundle_dir}/{_guide.file_name}")
                zf.writestr(f"{bundle_dir}/{_guide.file_name}", _guide.data)

            # ── Generate Quarto .qmd report ───────────────────────────────
            # QMD image refs use qmd_plot_fmt (PNG when PDF+SVG mismatch)
            plot_ext = qmd_plot_fmt

            # Build mapping table rows for QMD and README
            mapping_rows = [
                (ds_key, _safe_ds_name(ds_key), plot_list)
                for ds_key, plot_list in ds_to_plots.items()
            ]

            qmd_lines = [
                "---",
                f"title: {_qy('Results Report — ' + str(data_analysis_recipe_id))}",
                f"date: {_qy(now.strftime('%Y-%m-%d'))}",
                f"author: {_qy(safe_name)}",
                'format:',
                '  html:',
                '    self-contained: true',
                '    toc: true',
                '    toc-depth: 3',
                '    toc-title: "Contents"',
                '    number-sections: true',
                '    theme: [cosmo, report_theme.scss]',
                '    fontsize: 11pt',
                '  pdf:',
                '    documentclass: article',
                '    fig-pos: "H"',      # the figure stands where it is written, so its caption and remarks stay under it (D-1948)
                '    toc: true',
                '    number-sections: true',
                '    fontsize: 11pt',
                '    geometry: margin=2cm',
                '    filters: [report_pdf_layout.lua]',
                '    include-in-header:',
                '      text: |',
                '        \\usepackage{etoolbox}',
                '        \\AtBeginEnvironment{longtable}{\\footnotesize}',
                '        \\setlength{\\emergencystretch}{3em}',
                '  docx:',
                '    toc: true',
                '    number-sections: true',
                "---",
                "",
                "## Overview",
                "",
                f"Data analysis recipe: **{_qp(data_analysis_recipe_id)}**  ",
                f"App features: **{_qp(app_features)}**  ",
                f"Export preset: **{_qp(preset)}**  ",
                f"Generated: {_qp(now.astimezone().isoformat(timespec='seconds', sep=' '))}  ",
                "",
                # said in the report itself: its reader has no other way to know that the figures are not the files of the plots folders (PROVISIONAL words)
                *([f"The figures in this HTML report are PNG copies at {dpi} dpi, not the PDF files of the plots folders.", ""]
                  if report_fmt == "html" and plot_fmt == "pdf" and qmd_plot_bytes else []),
                *(["The figures in this DOCX report are SVG copies, not the PDF files of the plots folders.", ""]
                  if report_fmt == "docx" and plot_fmt == "pdf" and qmd_plot_bytes else []),
                "## Dataset → Plot Mapping",
                "",
                "| Dataset | Plots |",
                "|---------|-------|",
            ]
            _front_end = qmd_lines.index("## Overview")
            for ds_key, safe_ds, plot_list in mapping_rows:
                plots_str = ", ".join(_qc(p, True) for p in plot_list)
                qmd_lines.append(f"| {_qc(ds_key, True)} | {plots_str} |")
            qmd_lines.append("")

            # The key rows of the QMD provenance table
            _key_qmd_rows = []
            for _ds_k, _k in prov.get("stage_keys", {}).items():
                _key_qmd_rows.append(
                    f"| Tier 1 key ({_qp(_ds_k)}) | {_qc(_k['tier1_key'], True)} | "
                    "Key of the Tier 1 parquet of this table: engine and version, the definition of the table and of what it reads, the data files it reads |"
                )
                for _place_id, _place_key in (_k.get("place_keys") or {}).items():
                    _key_qmd_rows.append(
                        f"| Key of the place {_qp(_place_id)} ({_qp(_ds_k)}) | {_qc(_place_key, True)} | "
                        "Key of the stored table of this named place: the key of the place before it and the steps of the place |"
                    )
            for _pk, _pkey in prov.get("plot_keys", {}).items():
                _key_qmd_rows.append(
                    f"| Table key of the plot ({_qp(_pk)}) | {_qc(_pkey, True)} | "
                    "Key of the table this plot reads: the key of the place it reads (a table, a named T2 or a named T3) |"
                )
            if not _key_qmd_rows:
                _key_qmd_rows.append("| Keys of the tables | none recorded | No table has a key in this export |")
            # Software version row
            _sw_qmd = prov.get("software_versions", {})
            _sw_qmd_str = _qp("; ".join(f"{k}={v}" for k, v in _sw_qmd.items()) if _sw_qmd else "n/a")

            qmd_lines += [
                "## Provenance",
                "",
                f"**App version:** {_qc(prov['app_version'])}  ",
                f"**Git commit:** {_qc(prov['git_commit'])}  ",
                f"**Release:** {_qc(prov['release_version'])}  ",
                f"**Software:** {_sw_qmd_str}  ",
                f"**Data analysis recipe:** {_qc(prov['data_analysis_recipe_name'])} — {_qc(prov['data_analysis_recipe_path'])}  ",
                f"**Recipe the figures ran on:** {_qc(recipe_run_words(prov['recipe_run']))}  ",
                "",
                *([f"**{_qp(NOT_RECORDED_HEADING)}**", "", *[f"- {_qp(_line)}" for _line in not_recorded_lines(prov["not_recorded"])], ""]
                  if prov["not_recorded"] else []),
                "> The full verification record — recipe/data/audit steps and Reshuffle seed pins/engine hashes, per-plot",
                "> seeds, environment — is in **`effective_run.yaml`**, included in this bundle.",
                "> Every export is written the same way (it holds the whole session, data files",
                "> included), so a copy from a separately exported bundle can be diffed against",
                "> this one, field by field, to confirm",
                "> they are the same analysis.",
                "",
                "| Hash | Value | Meaning |",
                "|----|------------------------|---------------|",
                *_key_qmd_rows,
                "",
                "## About the data in this report",
                "",
                "The data behind these results exists in up to three versions, called **tiers**:",
                "",
                "| Tier | What it is |",
                "|----|----------------|",
                "| **T1 — The table** | The table as the recipe builds it from the data files (a source table, or a joined table). Every table has its own `T1.tsv`. |",
                "| **T2 — A named result** | A named place written in a table: the table with the processing steps of that place applied. The figures show these results. A place has a file `T2_<id>.tsv` only when it has steps; a place with no steps equals the place before it and has no file. |",
                "| **T3 — A named table result** | A named place that reads a named T2 and has steps of its own, saved as `T3_<id>.tsv`. A plot is drawn from the table of the place its `from:` names: the line under each plot says which place and which file. |",
                "| **With the audit steps** | The table of every place an audit step reaches is also written with the audit steps applied (`..._audited.tsv`), each step with its reason. Only audited steps are exported: filters tried while exploring are never included. The audit steps are listed under *Methods*. |",
                "",
            ]
            if _id_sentences:
                qmd_lines += ["## The ids of the tables", ""]
                _after_bullet = False
                for _sentence in _id_sentences:
                    _bullet = _sentence.startswith("- ")
                    if _after_bullet and not _bullet:
                        qmd_lines.append("")
                    qmd_lines.append(("- " if _bullet else "") + _qp(_sentence[2:] if _bullet else _sentence))
                    if not _bullet:
                        qmd_lines.append("")
                    _after_bullet = _bullet
                qmd_lines.append("")
            # ── Methods section (auto-generated from the audited T3 steps) ───
            _methods_lines = _build_methods_section(
                all_plots=all_plots,
                audit_steps=_place_nodes_all,
                plot_seeds=_plot_seed_steps,
                ds_to_plots=ds_to_plots,
                tiers_exported=tiers_exported,
                place_name=_place_name,
            )
            _i_results_start = len(qmd_lines)      # the parts of `# Results` start here: the groups of plots; the Methods go in with the audit steps (D-1505)

            # QMD image paths point to _render/ (Quarto-compatible copies).
            # _render/ is written into the Quarto temp dir alongside report.qmd.
            # The user-facing plots/ folder in the zip keeps the chosen format.
            # The report is built by group (D-0484): the `ui_label` of a group is a `##` heading, the `ui_label` of each of its plots a `###`.
            # PROVISIONAL (heading levels not decided by D-0484 alone; D-0491 adds two parts, `# Results` and `# Technical`, and is not built here).
            for _group_label, _group_plots in export_plot_groups(cfg.raw_config):
                qmd_lines += [f"## {_qp(_group_label) if _group_label is not None else 'Plots'}", ""]
                if not _group_plots:
                    qmd_lines += ["This group has no plot.", ""]   # PROVISIONAL wording (D-0491 leaves it open)
                for p_id, spec in _group_plots:
                    label = plot_report_name(spec, p_id)
                    ds_note = _ep.plot_table_of(_graph0, p_id)
                    fig_id = figure_id(p_id)
                    caption = f"{_qp(label)} — dataset: {_qc(ds_note)}"
                    qmd_lines += plot_report_lines(p_id, label, caption, fig_id, plot_ext, failed_plots.get(p_id),
                                                   report_warning_lines(_plot_warning_rows.get(p_id), p_id in _warnings_unreadable)
                                                   + _ep.report_plot_data_lines(_index, p_id, _qp, _qc),
                                                   _safe_ds_name(ds_note), plot_picture_member(p_id, plot_fmt),
                                                   report_note_lines(figure_notes(spec, _app_remarks(p_id))))

            _i_data_start = len(qmd_lines)
            qmd_lines += [
                "## Data files",
                "",
                "> **Keep the folder structure intact.**  ",
                "> Data files live under `<table>/` subfolders alongside their plots.",
                "> The report does not include the data: it points to every table by its file name, in the order of the lineage (the data are in the files).",
                "",
            ]
            _read_lines = data_file_lines(prov.get("data_files") or {})
            if _read_lines:
                qmd_lines += ["**Data files read** (the name, the date and the sha256 of each; an upload is read from the copy the app keeps):", ""]
                qmd_lines += [f"- {_qp(line)}" for line in _read_lines]
                qmd_lines.append("")
            qmd_lines += _ep.report_technical_pointer_lines(_index, _qp, _qc)
            qmd_lines.append("")
            for _line in _ep.completion_lines(cfg.raw_config):
                qmd_lines += [_qp(_line), ""]

            _i_audit_start = len(qmd_lines)
            # ── The audit steps, at every tier (demo steps 4 and 7) ──────────
            if _place_records or _plot_seed_steps:
                _titles = display_names.shown_names(cfg.raw_config)      # as the right panel of HOME names a plot (D-0409)
                _named_plot = lambda _p: display_names.shown_name(_titles, display_names.PLOT, _p)      # noqa: E731
                qmd_lines += ["### Audit steps", "",
                              "Each step below was written at the table or plot named; every table and plot built from that place is built again from it, and the figures and data files of this bundle are those.", "",
                              *([f"Not drawn, because the table they read cannot be built (the recipe is at fault there, not an audit step): {_qp('; '.join(f'{_named_plot(_p)} ({_why})' for _p, _why in sorted(_undrawn.items())))}.", ""] if _undrawn else []),
                              f"| Step | What | Where | Why | Rows removed | {_qp(entity_words(cfg.raw_config).title())} removed | Plots affected | Date |",
                              "|--|--------|-------|---------------|-----|-----------|--------|-----|"]
                for _i, (_r, _f) in enumerate(zip(_place_records, _step_facts), 1):
                    _plots = _qp(", ".join(map(_named_plot, _f["plots"])) or "none")
                    qmd_lines.append(f"| {_i} | {_qp(_f['what'])} | {_qp(_f['where'])} | {_qp(_f['why'] or '—')} | {_qp(rows_removed_words(_f))} | {_qp(samples_removed_words(_f))} | {_plots} | {_qp(_f['date'] or '—')} |")
                # the seed pin of a plot (Reshuffle) is a row of the same table: it is written at the plot, and changes only its picture
                _seed_rows = [(_pid, _n) for _pid, _seed_nodes in _plot_seed_steps.items() for _n in _seed_nodes]
                for _i, (_pid, _n) in enumerate(_seed_rows, len(_place_records) + 1):
                    _plot_name = _qp(next((plot_report_name(s, _pid) for p, s in all_plots if p == _pid), _pid))
                    _params = _n.get("params", {})
                    _details = _qp("; ".join(f"{k}={v}" for k, v in _params.items())) if _params else "—"
                    qmd_lines.append(f"| {_i} | {_qc(_n.get('node_type', '?'), True)} {_details} | Plot {_plot_name} | {_qp(_n.get('reason') or '—')} | none (the picture only) | none (the picture only) | {_plot_name} | {_qp(str(_n.get('created_at') or '')[:10] or '—')} |")
                qmd_lines.append("")
                # D-2064: the names, under the audit table and never at a figure; a long list is shortened, audit_steps.yaml holds it all
                _named = removed_names_lines(_step_facts, entity_words(cfg.raw_config))
                if _named:
                    qmd_lines += [_qp(removed_names_heading(entity_words(cfg.raw_config))), ""] + [f"- {_qp(_line)}" for _line in _named] + [""]
            if _set_aside_records:
                qmd_lines += [_qp(_SET_ASIDE_HEADING), ""] + [f"- {_qp(_line)}" for _line in _set_aside_lines(_set_aside_records)] + [""]
            if _place_records:
                for _sentence in coverage_sentences(_place_records + _set_aside_records, _place_name, _set_aside_pairs):   # D-0782 point 5: for each decision the places written and not written, the rows before and after, and a flag when it is partial
                    qmd_lines.append(_qp(_sentence))
                    qmd_lines.append("")
                # which table file is which (PROVISIONAL words): the audited table is written beside its original
                if _audited_written:
                    qmd_lines += ["The table file of every place an audit step reaches comes twice, the original and the audited one (`..._audited.tsv`):", ""]
                    qmd_lines += [f"- {_qp(_l)}" for _l in _ep.audited_file_sentences(_index, _qp, _qc, _step_words)]
                else:
                    qmd_lines += ["The table files are the tables as the recipe builds them: no audit step changes a table here.", ""]
                qmd_lines.append("")

            # the report in two parts (D-0491, D-1447, D-1503 to D-1507): `# Results` is what a user reads (the plots by group, the table results, the Methods with the audit steps),
            # `# Technical` is the guide to the bundle (the overview, the keys, the tables as pointers with their file names, the processing issues, the lineage). PROVISIONAL: the report is a template
            _table_results = _ep.report_table_result_lines(_index, _qp, _qc)
            _groups_block = qmd_lines[_i_results_start:_i_data_start]
            _audit_block = qmd_lines[_i_audit_start:]
            qmd_lines = (qmd_lines[:_front_end] + ["# Results", ""] + recipe_guide_view.report_guide_lines(_guide, _qp, _qc) + _groups_block
                         + (["## Table results", "", "A table result is a named table of the recipe that holds a result of its own, or a table no plot reads. Its data are in the file named under it.", ""] + _table_results if _table_results else [])
                         + (_methods_lines + _audit_block if _methods_lines else _audit_block)
                         + ["# Technical", ""] + qmd_lines[_front_end:_i_results_start] + qmd_lines[_i_data_start:_i_audit_start])

            # ── Processing Issues section ───────────────────────────────────
            _pe_entries = (
                session_processing_issues.get()
                if session_processing_issues is not None else []
            )
            if _pe_entries:
                qmd_lines += ["## Processing Issues During Session", ""]
                qmd_lines.append(
                    "> The following runtime errors or warnings occurred during this session. "
                    "Review these before publishing results."
                )
                qmd_lines.append("")
                qmd_lines += [
                    "| Time | Component | Severity | Problem |",
                    "|-------|--------|-----|--------------------|",
                ]
                for _pe in _pe_entries:
                    _ts = _qp((_pe.get("timestamp") or "")[:19].replace("T", " "))
                    _comp = _pe.get("component", "?")
                    _sev = _qp(_pe.get("severity", "error").upper())
                    _prob = _qp((_pe.get("problem") or "Unknown error")[:120])
                    qmd_lines.append(f"| {_ts} | {_qc(_comp, True)} | {_sev} | {_prob} |")
                qmd_lines.append("")

            # ── Data Lineage section ──────────────────────────────────────
            if _lineage_ok and _lineage_nodes:
                qmd_lines += ["## Data Lineage", ""]
                # One diagram per analysis group (cut into parts when a group has many plots) so that each fits a page of the PDF and Word forms
                # (app/modules/lineage_diagrams.py; D-1116: one diagram of the whole recipe was a picture of 45 inches).
                _lineage_diagrams = diagrams_for(
                    _lineage_nodes, _lineage_edges, _lineage_per_plot,
                    [(_gl, [_gp for _gp, _ in _gplots]) for _gl, _gplots in export_plot_groups(cfg.raw_config)], _qm)
                qmd_lines += [
                    "Each diagram shows the lineage of the plots of one analysis group, from the data files (cylinders) through the wrangling and the joins to the plots. "
                    "A table that two groups read is drawn in both.", ""]
                for _dg in _lineage_diagrams:
                    qmd_lines += cell_lines(_dg, _qy)

                # Step summary table
                _ln_type_order = {
                    "data_source": 0, "wrangling": 1, "join": 2, "plot_spec": 3
                }
                qmd_lines += [
                    "### Lineage Step Summary",
                    "",
                    "| Type | Schema ID | Label | Path |",
                    "|-----|---------|---------|-----------|",
                ]
                for _nd in sorted(
                    _lineage_nodes.values(),
                    key=lambda x: (_ln_type_order.get(x["type"], 9), x["schema_id"]),
                ):
                    _nd_rel = _nd.get("rel") or "—"
                    qmd_lines.append(
                        f"| {_qc(_nd['type'], True)} | {_qc(_nd['schema_id'], True)} "
                        f"| {_qp(_nd['label'])} | {_qc(_nd_rel, True)} |"
                    )
                qmd_lines += [
                    "",
                    "> **`lineage/lineage_graph.json`** contains the full machine-readable DAG.",
                    "> Nodes are deduplicated — a dataset shared by multiple plots appears only once.",
                    "> Edge direction: upstream → downstream (source → wrangling → join → plot).",
                    "",
                ]

            qmd_lines += [
                "---",
                "",
                "> Report generated by SPARMVET-VIZ.",
                "> Full verification record — recipe/data/audit steps and Reshuffle seed pins/engine hashes, per-plot",
                "> seeds, fingerprints of the output files — in `effective_run.yaml`.",
            ]

            qmd_source = _clean_text("\n".join(qmd_lines))      # cleaned here too: Quarto renders this text
            zf.writestr(f"{bundle_dir}/report.qmd", qmd_source)
            zf.writestr(f"{bundle_dir}/{REPORT_PDF_FILTER_NAME}", REPORT_PDF_FILTER)
            zf.writestr(f"{bundle_dir}/{REPORT_THEME_NAME}", REPORT_THEME)

            # ── Render report with Quarto ─────────────────────────────────
            out_ext = {"html": "html", "pdf": "pdf", "docx": "docx"}.get(report_fmt, "html")
            rendered_report_bytes = None
            render_stderr = ""
            _render_error = "no output file"
            with temporary_folder() as report_tmp:
                report_tmp_path = Path(report_tmp)
                qmd_tmp = report_tmp_path / "report.qmd"
                qmd_tmp.write_text(qmd_source, encoding="utf-8")
                (report_tmp_path / REPORT_PDF_FILTER_NAME).write_text(REPORT_PDF_FILTER, encoding="utf-8")
                (report_tmp_path / REPORT_THEME_NAME).write_text(REPORT_THEME, encoding="utf-8")
                # Write Quarto-compatible plot copies to _render/ inside the temp dir.
                # _render/ is separate from the user-facing plots/ in the zip so
                # format conversions (e.g. SVG→PNG for PDF output) stay internal.
                render_tmp = report_tmp_path / "_render"
                render_tmp.mkdir()
                for p_id, raw in qmd_plot_bytes.items():
                    (render_tmp / f"{render_name(p_id)}.{qmd_plot_fmt}").write_bytes(raw)
                try:
                    result = run_group(
                        render_command(str(qmd_tmp), out_ext, os.environ),
                        encoding="utf-8", errors="replace", timeout=render_timeout(out_ext),
                        cwd=str(report_tmp_path),
                    )
                    render_stderr = result.stderr or ""
                    candidate = report_tmp_path / f"report.{out_ext}"
                    if candidate.exists():
                        rendered_report_bytes = candidate.read_bytes()
                except Exception as exc:
                    render_stderr = str(exc)
                    _render_error = type(exc).__name__
                    logging.getLogger(__name__).warning("The report could not be rendered", exc_info=exc)

            if render_stderr and not rendered_report_bytes:
                logging.getLogger(__name__).warning("Quarto did not render the report: %s", render_stderr)      # the log keeps the full paths
            render_stderr = _shown(render_stderr) if render_stderr else ""
            if rendered_report_bytes:
                zf.writestr(f"{bundle_dir}/report.{out_ext}", rendered_report_bytes)
            else:
                _quarto_words = " ".join((render_stderr or "").split())[:240] or "it produced no output file"
                _later("⚠️ " + notice(
                    f"Quarto could not render report.{out_ext}, so the bundle holds the report source report.qmd and "
                    f"no rendered report ({_quarto_words})",
                    ["install Quarto (quarto.org) if it is missing", _NO_FIGURES_REMEDY]), duration=15)
                _missing_part(f"the rendered report (report.{out_ext})", _render_error, "Quarto could not render it; see report_RENDER_FAILED.txt")
                zf.writestr(
                    f"{bundle_dir}/report_RENDER_FAILED.txt",
                    f"Quarto could not render report.{out_ext}.\n\n"
                    f"stderr:\n{render_stderr}\n\n"
                    "The report.qmd source is still included. Install Quarto (quarto.org) if it is missing.\n"
                    f"{_NO_FIGURES_REMEDY[0].upper()}{_NO_FIGURES_REMEDY[1:]}.\n",
                )

            # EXPORT-PDF-REPORT-PNG-SILENT-1: without rsvg-convert a PDF report cannot hold SVG figures and takes PNG copies; said only when it happened (a report.pdf was made with figures). PROVISIONAL words.
            _png_in_pdf = None
            if rendered_report_bytes and report_fmt == "pdf" and plot_fmt == "svg" and qmd_plot_fmt == "png" and qmd_plot_bytes:
                _png_in_pdf = (f"report.pdf shows PNG copies of the figures at {dpi} dpi, not the SVG files of the plots folders: the tool rsvg-convert, "
                               "which puts SVG figures into a PDF, is not installed where the app runs")
                _later("⚠️ " + notice(_png_in_pdf, "for sharp figures use the SVG files of the plots folders, or have rsvg-convert installed where the app runs and export again"))

            # ── README.txt ────────────────────────────────────────────────
            rendered_note = (
                f"  report.{out_ext} — rendered report ({out_ext.upper()})"
                if rendered_report_bytes
                else "  (report rendering failed — see report_RENDER_FAILED.txt)"
            )
            # The tables and the plots, for README (D-1458, D-1516; PROVISIONAL words): per table folder its files with the id, label and why of each place; per plot the place it reads and its file;
            # the tables that take part in the completion of the ids together (an edge `from:` does not show, D-0613)
            _plot_labels = {_p: plot_report_name(_s, _p) for _p, _s in all_plots}
            mapping_block = _ep.readme_table_lines(_index, _plot_labels, lambda _p: plot_picture_member(_p, plot_fmt))
            mapping_block += ["", *_ep.completion_lines(cfg.raw_config)] if _ep.completion_lines(cfg.raw_config) else []

            # The keys block of README
            _dsp = prov.get("data_source_paths", {})
            _sw = prov.get("software_versions", {})
            _sw_str = ", ".join(f"{k}={v}" for k, v in _sw.items()) if _sw else "n/a"
            _key_lines = []
            for _ds_k, _k in prov.get("stage_keys", {}).items():
                _key_lines.append(f"  {_ds_k}: tier1_key={_k['tier1_key']}")
                for _place_id, _place_key in (_k.get("place_keys") or {}).items():
                    _key_lines.append(f"  {_ds_k}: place {_place_id}: key={_place_key}")
            for _pk, _pkey in prov.get("plot_keys", {}).items():
                _key_lines.append(f"  plot {_pk}: table_key={_pkey}")
            if not _key_lines:
                _key_lines.append("  none recorded")
            _dsp_lines = [f"  {line}" for line in data_file_lines(prov.get("data_files") or {})]
            if not _dsp_lines:
                for _ds_k, _ds_p in _dsp.items():
                    _dsp_lines.append(f"  {_ds_k}: {_ds_p}")

            # ── The session part (EXPORT-AS-SESSION, ES-2; D-1292, D-1315, D-1317, D-1321): `session/<session id>/`, the session folder byte for byte, the copies of the id log and the
            # audit log beside it, written by the ONE writer that the session zip of the Session panel uses too. With no saved session the folder is built here in a temporary place and removed again.
            _session_prefix = f"{bundle_dir}/{SESSION_PART_DIR}/"
            _session_part_record: dict = {"folder": None, "built_at_export": _session_mode == "temporary"}
            try:
                if _session_mode == "real":
                    session_manager.write_session_part(zf, _session_id_now, prefix=_session_prefix)
                    _session_part_record["folder"] = f"{SESSION_PART_DIR}/{_session_id_now}"
                else:
                    with temporary_folder() as _scratch:
                        _temp_manager, _temp_id = build_temporary_session(
                            Path(_scratch), orchestrator, data_analysis_recipe_id, _view_steps, _view_overrides, recipe_sha256=prov["data_analysis_recipe_sha256"])
                        _temp_manager.write_session_part(zf, _temp_id, prefix=_session_prefix)
                        # an import compares these two with the session part (row 9). They stand here and not under `session`: they are of the session built into the bundle, and `session`
                        # says only what was read of the open one
                        _session_part_record.update(run_record_of_session(_temp_manager.read_register(_temp_id)))
                    _session_part_record["folder"] = f"{SESSION_PART_DIR}/{_temp_id}"
            except WriteFailure:
                raise      # D-1553: the plain line of the scratch folder is shown by export_bundle_download
            except Exception as _se:      # D-1315, D-1321: every bundle holds the session part and can be imported again; a bundle without it is not made
                logging.getLogger(__name__).warning("The session part of the export could not be built", exc_info=_se)
                _session_text = notice(
                    f"The session part of this export could not be built ({_shown(reader_reason(_se, 'read'))}), so nothing was exported: a bundle without it cannot be imported again",
                    f"check that the user folder can be read and the session files are there, then export again; if it happens again, ask {ask_words(_contact_name())}")
                with reactive.isolate():
                    _notify("⚠️ " + _session_text, type="error", duration=None)
                yield blocked_export_zip(_session_text)
                return

            readme_lines = [
                "SPARMVET-VIZ Export Bundle",
                "=" * 40,
                f"Timestamp        : {prov['created_at']}",
                f"Data analysis recipe: {prov['data_analysis_recipe_id']}",
                f"Data analysis recipe name    : {prov['data_analysis_recipe_name']}",
                f"Data analysis recipe path    : {prov['data_analysis_recipe_path']}",
                f"Recipe the figures ran on    : {recipe_run_words(prov['recipe_run'])}",
                f"User             : {prov['bundle_label']}",
                f"App features     : {prov['app_features']}",
                f"Preset           : {prov['preset']} (DPI={prov['dpi']}, {prov['plot_width']}×{prov['plot_height']} in)",
                f"Plot format      : {plot_fmt}",
                *([f"Report figures   : {_png_in_pdf}."] if _png_in_pdf else []),
                f"Session part     : {_session_part_record['folder']}/ ("
                + ("built at export: no session was saved for these audit steps" if _session_part_record["built_at_export"] else "the saved session, copied as it is") + ")",
                f"Plots            : {prov['plot_count']} (all plots of the recipe are exported)",
                (f"Plot warnings    : {sum(len(v) for v in _plot_warning_rows.values())} (listed under 'Plot warnings' below)"
                 if _plot_warning_rows else "Plot warnings    : none"),
                f"Tiers            : {', '.join(prov['tiers_exported'])}   (T2 and T3 files are written only for a named place that has steps; a plot has no table file of its own)",
                "",
                "Software",
                "-" * 40,
                f"Versions         : {_sw_str}",
                f"App version      : {prov['app_version']}",
                f"Git commit       : {prov['git_commit']}",
                f"Release version  : {prov['release_version']}",
                export_contact_readme_line(_contact),
                "",
                *([NOT_RECORDED_HEADING, *[f"  {_line}" for _line in not_recorded_lines(prov["not_recorded"])], ""] if prov["not_recorded"] else []),
                *([NOT_WRITTEN_HEADING, *_not_written_lines, f"  effective_run.yaml names each error; ask {ask_words(_contact_name())}.", ""] if _not_written_lines else []),
                "Reproducibility",
                "-" * 40,
                "See effective_run.yaml (included in this bundle) for the full verification",
                "record: recipe/data/audit steps and Reshuffle seed pins/engine hashes, per-plot seeds, environment, and the",
                "fingerprint of every output file.",
                "",
                *([f"Plot warnings could not be read for: {', '.join(_warnings_unreadable)}", ""]
                  if _warnings_unreadable else []),
                *(["Plot warnings (these plots were drawn; read each warning before you rely on the plot):",
                   *[f"  {_pid}: {_row['text']}" for _pid, _rows in _plot_warning_rows.items() for _row in _rows],
                   ""] if _plot_warning_rows else []),
                "Stage keys (per dataset; the Tier 1 key of each table, then its Tier 2 key):",
                *_key_lines,
                "",
                "Data files read (the name, the date and the sha256 of each; an upload is read from the copy the app keeps):",
                *(_dsp_lines if _dsp_lines else ["  n/a"]),
                "",
                *mapping_block,
                "",
                "Plots reached by audit steps (the steps are always applied to the plot and its data):",
                *([f"  {_readme_plot(_p)}: {sum(1 for _r in _place_records if _p in _r['plots'])} step(s), see audit_steps.yaml (steps_by_place) and the report"
                   for _p in sorted(audited_plots)] or ["  none"]),
                *(["", "Plots NOT drawn, because the table they read cannot be built (the recipe is at fault there, not an audit step):",
                   *[f"  {_readme_plot(_p)}: {_why}" for _p, _why in sorted(_undrawn.items())]] if _undrawn else []),
                *(["", "Audit steps, each at the place it is written (every table and plot built from that place is built again from it; always applied):",
                   *[readme_line(_i, _f, entity_words(cfg.raw_config), _readme_plot) for _i, _f in enumerate(_step_facts, 1)],
                   *[f"  {_v}" for _v in coverage_sentences(_place_records + _set_aside_records, _place_name, _set_aside_pairs)],
                   "  The table of every plot built from a place holds the audited table, and the figures are drawn from it. (see audit_steps.yaml, steps_by_place, and the report)",
                   *(["  The audited table of every place an audit step reaches is written BESIDE its original (a place no step reaches has only its original):",
                      *[f"    {_l}" for _l in _ep.audited_file_sentences(_index, step_words=_step_words)]]
                     if _audited_written else
                     ["  The table files are the tables as the recipe builds them: no audit step changes a table here."]),
                   ] if _place_records else []),
                *(["", _SET_ASIDE_HEADING, *[f"  {_line}" for _line in _set_aside_lines(_set_aside_records)]] if _set_aside_records else []),
                "",
                "Contents:",
                "  <dataset>/plots/  — rendered figures, grouped by source dataset",
                "  <dataset>/plots/<plot>_notes.txt — beside each figure: its caption and remarks and the audit steps that change it, with their reasons. Check it before you share it",
                "  <table>/T1.tsv — the table as the recipe builds it (every table has one)",
                "  <table>/T2_<id>.tsv, T3_<id>.tsv — a named place of the table that has steps (a place with no steps has no file: it equals the place before it)",
                *(["  <table>/T1_audited.tsv, T2_<id>_audited.tsv, T3_<id>_audited.tsv — the same tables with the audit steps applied (only for a place an audit step reaches, whatever the screen was when Export was pressed;",
                   "                     the original file beside it is unchanged)"] if _audited_written else []),
                "  <table>/*_ERROR.txt — in place of a table that could not be written, with the reason",
                "  session/<session id>/ — the session as the app stores it: the register, the copy of the original recipe, the data copies, every save of the audit steps,",
                "                     and the copies of the id log and the audit log beside them",
                "  A plot has no table file of its own: it is drawn from the table of the place its `from:` names; 'Tables and plots' above says which place and which file",
                *recipe_guide_view.readme_lines(_guide),
                "  audit_steps.yaml  — human-readable audit record (when the session holds an audit step)",
                *([id_log_line] if id_log_line else []),
                *([f"      {_s}" for _s in _id_sentences]),
                audit_log_line,
                "  effective_run.yaml — the full verification record: recipe/data/audit steps and Reshuffle seed pins/engine",
                "                     hashes, per-plot seeds, the engine of each tier and plot, the theme as",
                "                     applied and the library versions (`engines`). Written the same way either way.",
                "  lineage/          — lineage_graph.json (shared-node DAG)",
                "  report.qmd        — Quarto source (re-render: quarto render report.qmd)",
                f"  {REPORT_THEME_NAME} — the look of report.html: no font is loaded from another computer",
                rendered_note,
                "  README.txt        — this file",
                "  Do not edit the files of this export by hand: a changed file no longer matches the hashes recorded in effective_run.yaml, and the app refuses a session whose audit steps do not match their hash.",
                "",
                "The session (session/<session id>/)",
                "  This folder is the session as the app kept it: the original recipe, unchanged, the data files, and the audit steps, each save with its checksum.",
                "  The app builds the audited tables and plots from the original recipe and the audit steps; there is no separate audited recipe file.",
                "  To work on this analysis again, give this zip to Import bundle (Reproducibility bundle panel) in an app that has a Session panel, and press Restore there.",
                "  Do not edit any file of this folder by hand: the app refuses a changed file at import and at Restore.",
                "",
                "IMPORTANT — keep the folder structure intact.",
                "  The report contains relative links to the dataset subfolders.",
                "  Always share or archive the full export folder.",
                "",
                "About the places:",
                "  T1 = a table as the recipe builds it from the data files.",
                "  T2 = a named place of a table: the table with the steps of that place applied.",
                "  T3 = a named place that reads a named T2 and has steps of its own.",
                "  A plot is drawn from the place its `from:` names. The audit steps of the session (rows or columns removed, each with a reason) are applied to every place they reach;",
                "  only audited steps are exported, exploration filters never are.",
                "",
                "Open the tables in Excel:",
                *EXCEL_UTF8_LINES,
            ]
            # one entry is one line of the file: a reason typed on several lines cannot look like another line of it (`audit_steps.yaml` keeps it as typed)
            zf.writestr(f"{bundle_dir}/README.txt", "\n".join(" ".join(line.splitlines()) for line in readme_lines))

            # ── effective_run.yaml, last: it holds the fingerprint (sha256) of the audit steps file and of every output file of the bundle, and of every file of the session part (D-1324) ──
            _bundle_prefix = f"{bundle_dir}/"
            _all_sha = {name[len(_bundle_prefix):]: digest for name, digest in zf.sha256.items()}
            effective_run["session_part"] = _session_part_record
            if _not_written:      # written here, after every part was tried
                effective_run["not_written"] = _not_written
            effective_run["fingerprints"] = {
                "_about": ("sha256 of the bytes of each file as it is in this bundle; the audit steps themselves have the checksum `audit_steps_sha256` above (the audit steps plus the Reshuffle pins, "
                           "as the saves of the session store them). A file changed by hand no longer matches."),
                "audit_steps_yaml": _all_sha.get("audit_steps.yaml"),
                "output_files": {n: d for n, d in sorted(_all_sha.items()) if not n.startswith(f"{SESSION_PART_DIR}/")},
                "session_files": {n: d for n, d in sorted(_all_sha.items()) if n.startswith(f"{SESSION_PART_DIR}/")},
            }
            zf.writestr(f"{bundle_dir}/effective_run.yaml", dump_plain(effective_run, sort_keys=False, allow_unicode=True))

        with reactive.isolate():
            _build_refusal = refusal_for_build_changes(_build_changes, _view, export_keys, _notify, tables=_scope_tables_now)
        if _build_refusal is not None:
            yield _build_refusal
            return

        _keep_checked_texts(*_texts_checked_at_export)      # the texts in this bundle are now the checked ones (item 649)

        # one action, one line: what the end of the export says (the notices of its build, its size, the copy on the computer) is shown together, so no line takes the place of another
        with _notify.action():
            # The bundle is handed over: now the notices of its build are shown (D-0050).
            with reactive.isolate():
                for _text, _type, _duration in _deferred:
                    _notify(_text, type=_type, duration=_duration)

            if _unwritten:
                _listed = "; ".join(f"{_what} ({_why})" for _what, _why, _ in _unwritten)
                # what happened, with the reason only; then one Suggestion: per remedy (the libraries' own remedies first)
                _remedies = list(dict.fromkeys(_fix for _, _, _fix in _unwritten if _fix)) + [
                    "open the *_ERROR.txt files of the bundle for the reason of each, fix the cause and export again; do not "
                    "publish this bundle as complete"]
                with reactive.isolate():
                    _notify("⚠️ " + notice(
                        f"{len(_unwritten)} part(s) of this export could not be written and are missing or incomplete in the bundle "
                        f"(README.txt lists them): {_listed}", _remedies), type="error", duration=None)

            # S4: the bundle is handed over: the event `export` in the register of the session the view is on (what was made, on which recipe and data); the content of the bundle is
            # slice S10. A record that cannot be written is told, and the bundle is still given.
            _record_audit_export_made(_audit_export_args, _audit_last_hash)
            _record_export(bundle_dir, export_keys)
            from app.modules.session_manager import export_size_warning
            _size_line = export_size_warning(buf.getbuffer().nbytes, bootloader.get_session_import_limits())
            if _size_line:
                with reactive.isolate():
                    _notify("⚠️ " + _size_line, type="warning", duration=None)
            buf.seek(0)
            _bytes = buf.read()
            _reader.close()           # the audit's own tables were scratch of this export
            _write_server_copy(f"{ts}_{safe_name}_results.zip", _bytes)
        yield _bytes

    def _write_server_copy(name: str, data: bytes) -> None:
        """D-1095, D-1100: the same bytes the browser gets are also written to the exports folder inside the user data folder, and the user is told where; a copy that cannot be written is
        told in one sentence and never stops the download."""
        from app.modules.export_copy import write_export_copy
        _path, _problem = write_export_copy(bootloader.get_app_folder("exports"), name, data)
        with reactive.isolate():
            if _problem:
                _notify("⚠️ " + _problem, type="warning", duration=None)
            else:
                _notify(f"A copy of this export was also written on the computer that runs the app: {_path}", type="message", duration=10)

    def _session_record() -> dict:
        """S10: what the bundle says about the session it was made from: the session id, the audit, the metadata version, the main data hash and the events written so far (the
        event of this export is written after the bundle is handed over). Plain words when there is no session or it cannot be read; never stops the export."""
        from app.modules import session_register as sr
        with reactive.isolate():
            sid = _session_key()
        if session_manager is None or not sid:
            return {"session_id": None, "note": "no session was open when this bundle was made"}
        try:
            register = session_manager.read_register(sid)
        except Exception as exc:      # noqa: BLE001 - the export goes on and the bundle says why the record is missing
            logging.getLogger(__name__).warning("The register of the session could not be read", exc_info=exc)
            return {"session_id": sid, "note": "the register of this session could not be read", "error_type": type(exc).__name__}
        if register is None:
            return {"session_id": sid, "note": "the register of this session was not found"}
        audit = sr.current_audit(register) or {}
        metadata = sr.current_metadata(register) or {}
        return {"session_id": register.get("session_id"), "session_label": register.get("label"), "register_revision": register.get("revision"),
                "recipe_id": register.get("data_analysis_recipe_id"),
                **run_record_of_session(register), "audit_id": audit.get("id"), "audit_of": audit.get("audit_of"),
                "metadata_version": metadata.get("id"), "metadata_sha256": metadata.get("sha256"), "events": list(register.get("events") or []),
                # W1: the software the session was made with (the running app's is in `software_versions` and `git_commit` of this file); None for a session made before the versions were recorded
                "versions": register.get("versions")}

    def _record_audit_export_made(args, bundle_last_hash: str) -> None:
        """The EXPORT MADE record of the audit log, written when the bundle is complete and about to be handed over (D-0679; not before: an export that is refused or fails is not "made"). It names the hash
        the bundle's own copy of the log ends on. A log that cannot be written is told in one notice; the bundle is given anyway (D-0581: nothing blocks)."""
        if args is None:
            return
        warning = _record_audit_export(*args, bundle_last_hash=bundle_last_hash)
        if warning:
            with reactive.isolate():
                _notify("⚠️ " + warning, type="warning", duration=10)

    def _contact_name() -> str | None:
        """Whom to ask about a fault: the contact of the open recipe, else of the deployment (ADR-094)."""
        try:
            with reactive.isolate():
                info = active_cfg().raw_config.get("info")
            return resolve_contact(info if isinstance(info, dict) else None, bootloader.get_contact())
        except Exception:      # noqa: BLE001 - a text about a fault must not fail itself
            return None

    def _record_export(bundle_name: str, keys) -> None:
        with reactive.isolate():
            sid = _session_key()
        if session_manager is None or not sid:
            return
        try:
            session_manager.add_event(sid, "export", bundle=bundle_name, detail=f"exported the bundle {bundle_name}",
                                      recipe_sha256=getattr(keys, "data_analysis_recipe_sha256", None), data_batch_hash=getattr(keys, "data_batch_hash", None))
        except Exception as exc:      # noqa: BLE001 - the bundle is given anyway; the missing record is told
            with reactive.isolate():
                logging.getLogger(__name__).warning("The record of the export could not be written", exc_info=exc)
                _notify("⚠️ " + notice(f"The record of this export could not be written in session {sid[:24]} ({bundle_text(bootloader)(reader_reason(exc))})",
                                       "check that the user data folder can be written; the bundle itself is complete"), type="warning", duration=10)

    def _export_bundle_filename() -> str:
        """Generate timestamped zip filename for the export bundle."""
        import datetime
        now = datetime.datetime.now()
        ts = now.strftime("%Y%m%d_%H%M%S")
        raw_name = safe_input(input, "export_user_name", "user").strip() or "user"
        # a name with letters: Shiny sends it as `filename*=utf-8''<percent-encoded>` (RFC 5987, shiny/session/_session.py), so the browser saves it with its letters
        return f"{ts}_{bundle_label(raw_name)}_results.zip"
