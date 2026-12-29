# engine: python-polars (the HOME handlers; holds Polars tables; its error pictures are made by the plot factory)
"""app/handlers/home_theater.py
Home Theater Shiny wiring (ADR-043 / ADR-044 / ADR-045).

Entry point:
    define_server(input, output, session, *,
                  bootloader, dev_studio,
                  orchestrator, viz_factory, gallery_viewer,
                  current_app_features, anchor_path, tier1_anchor,
                  active_cfg,
                  active_collection_id, safe_input, active_home_subtab, home_mode, data_view, source_table,
                  home_state=None, session_manager=None)

Slice 3a (shown item): in Audit mode the table of the preview, its title, badge, column chooser, filter form and key is the item SHOWN from "Path of the data" (`shown_item`); "Table to view" is Exploration only.
Slice 3b (one plot area): in Audit mode there are no plot tabs: `home_plots_area_ui` draws the plot shown (or a note while a table is shown); the plot shown IS the open plot (`active_home_subtab`,
`home_state.active_plot_subtab`, written by `_sync_open_plot`), `_exploration_subtab` keeps the tab of Exploration (D-0657).

Concern: dynamic_tabs, sidebar_nav_ui, sidebar_tools_ui,
         right_sidebar_content_ui, home_data_preview/col_selector,
         (the button of the drop is the step bar's Try). Slice B (D-0310, D-0311): the mode switch "Exploration | Audit" (only with the audit on) and the data
         choice "Source | T1 | T2 | T3" replace the two old choices of the header strip.
         The legacy plot_reference/table_reference/plot_leaf/table_leaf outputs and the T3 brush modal
         were never mounted after ADR-043 and were removed 2026-11-06 (ADR-045-SERVER-SIZE-1).

Sub-handlers (Phase 24, ADR-051) — called from inside define_server():
  app/handlers/session_handlers.py            session panel
  app/handlers/export_handlers.py             system tools + bundle + audit reports
  app/handlers/filter_and_audit_handlers.py   filter UI + T3 audit + propagation modal
  app/modules/t3_audit_engine.py             pure helpers (_apply_filter_rows, _op_label)

Two-Category Law (ADR-045): This file contains @render.* and @reactive.*
decorators only. It MUST NOT be imported by non-Shiny contexts.
"""

from __future__ import annotations

# @deps
# provides: function:define_server (home_theater), output:dynamic_tabs, output:home_mode_row_ui, output:home_mode_title_ui, effect:_sync_mode_row_shown, calc:_home_gate (MODE-ROW-REDRAW-1), output:home_plots_area_ui, output:home_data_preview, output:home_col_selector_ui, output:step_bar_ui (mounted here, defined in step_bar_handlers), output:sidebar_nav_ui, output:sidebar_tools_ui, output:right_sidebar_content_ui, output:plot_cell_{p_id} (per-plot); HELP-INLINE-1: btn_help_ws + _show_workspace_help; 22-J-10: mounts aesthetic_style_panel_ui slot; PROP-2: output:source_table_ui, output:mode_caption_ui, output:compare_switch_ui, output:plot_cmp_label_{p_id}, output:plot_badge_{p_id}, output:plot_reshuffle_{p_id} (Audit mode only, D-0341), output:data_strip_ui (Table to view, Exploration only, slice 3a), output:tables_list_ui (the Tables section of the left panel, D-1397), effect:_track_table_pick, effect:_open_plot_from_pick, effect:_end_pick_on_reclick, calc:_pick_holder, effect:_clear_pick_on_tab, effect:_mark_the_list, output:shown_band_ui (the band of the shown item, slice 3a), output:filters_target_text (the table named in the heading of Filters), output:trial_plot_label_ui, output:trial_left_switch_ui, effect:_track_trial_left, output:plot_cmp_left_label_{p_id}, effect:_forget_shown_item, effect:_tab_shows_its_plot, effect:_track_mode_input, effect:_track_data_view_input, effect:_track_source_table_input, effect:_track_compare_input, effect:_drive_right_panel, effect:_open_audit_mode_after_restore, effect:_sync_active_space (the open user space as a value of its own, D-0502)
# consumes: app/shared/helper_deployment.py (helper_off_reason, D-1300; read by the Bootloader for the sidebar note)
# consumes: app/modules/restore_gate.py (RestoreGate: the question before a Restore, D-1706), app/modules/recipe_open.py (RECIPE_CANNOT_OPEN: the one definition of "the recipe cannot be opened now"), app/modules/tables_list.py (tables_listed, pick_from_choice, exploration_view, plots_of_table, plot_buttons: the pure parts of the Tables section), libs/utils/src/utils/portable_names.py (ascii_token: the browser id made from a group, plot or table id), app/handlers/metadata_update_handlers.py (define_metadata_update_server: S7, the audit steps applied again after a metadata update), app/handlers/step_bar_handlers.py (define_step_bar_server: the step bar, the one entry that creates an audit step, mounted as step_bar_ui), app/modules/audit_session_save.py (save_audit_session: the session save after Confirm and add), app/modules/log_wait.py and app/modules/audit_log_use.py (a Reshuffle and the removal of its pin write their line first, item 577), app/handlers/trial_handlers.py (FLOW-1: the Try of an audit step, its panel and its ends; FLOW-2: the reason and Confirm and add), app/modules/audit_try.py (the words and rules of a trial), app/modules/audit_trial.py (PlaceTrial: the engine of a trial), app/modules/steps_effect.py (figures_and_every: what the steps take away from the figures), app/modules/audit_place_view.py (viewed, table_for, view_identity, Readers: the ONE reader of the table shown in Audit mode, slice 3a), app/modules/audit_shown.py (band_lines, others_chosen, open_subtab_of, plot_area_title, table_shown_lines), app/modules/incomplete_removal.py (check_conditions, note_of: the note "incomplete removal" under the counts, questions 322, 367, 368 and 412), app/modules/audit_places.py (plots_below: the plots built from a table shown), libs/utils/src/utils/lineage_layout.py (line_text: the name of a place), libs/utils/src/utils/lineage_data.py (lineage_of), libs/utils/src/utils/filter_words.py (value_text, no_value_words: the words of a filter step, one function), app/handlers/lineage_handlers.py (the lineage panel it mounts: output lineage_panel_ui), app/shared/plan_composer.py (kept_plan_book: the engine's plan of the open recipe, for the rule of a key drop), app/modules/orchestrator.py (plot_read_error_text, read_source: the Source view, D-0310), app/modules/test_lab_studio.py, app/modules/gallery_viewer.py, libs/viz_factory/src/viz_factory/viz_factory.py (render, show_draw_errors), libs/utils/src/utils/config_loader.py, app/modules/t3_audit_engine.py (_apply_filter_rows, stored_table_identity, source_table_identity, rows_built_on, view_key, viewed_table), app/modules/audit_places.py (nodes_reaching_plot, place_nodes: the audit steps of a plot at every tier), app/modules/audit_view.py (PlaceAudit, AUDIT_ERRORS: the audit copy that gives every audited table), app/modules/view_badge.py (view_badge, plot_badge, PREVIEW_ROW_LIMIT), libs/utils/src/utils/recipe_graph.py (build_graph, source_tables_of_plot), app/modules/session_manager.py (LegacySessionError), app/modules/plot_seeds.py, app/modules/sidebar_registry.py, app/modules/sidebar_open_panels.py (open_panels_after_redraw: the left panels the user has open stay open, D-0502), app/handlers/session_handlers.py, app/handlers/export_handlers.py, app/handlers/filter_and_audit_handlers.py, app/handlers/data_import_handlers.py, app/shared/build.py (tier1_path_for, inputs_changed_during_build_notice)
#              libs/utils/src/utils/pipeline_error.py (PipelineError — DIAG-RUNTIME-AUDIT-1, via session.on_flushed capture)
# consumes: app/src/www/preview_switch.js (the "All rows" switch it mounts in the header of the data panel needs this script so that a click does not fold the panel; mounted by app/src/ui.py)
# consumes: app/shared/safe_markdown.py (plain_markdown: every text shown as plain formatted text)
# consumes: app/handlers/recipe_guide_handlers.py (the slot recipe_line_ui above the Info panel; define_recipe_guide_server: the recipe and its guide, D-1635, items 638, 639)
# consumes: app/modules/frame_widths.py (right_panel_open: the right panel follows the mode, D-0375, D-0385, and the guide of the recipe, D-1655; HOME, BLUEPRINT: the nav values)
# consumes: app/handlers/opening_handlers.py (define_server: the opening of the recipe; opening_waits), app/handlers/id_warning_handlers.py (define_server: the red warning of the ids), app/shared/opening_build.py (opening_signature), libs/utils/src/utils/plot_render_recipe.py (plot_render_recipe: the recipe handed to the plot engine, D-0237, D-0239)
# consumes: app/shared/notices.py (alert_row, lines_of_space: each user space shows only its own Alerts lines, D-1412; a BLUEPRINT line is a button that opens the place that fixes it, D-1407)
# consumed_by: app/src/server.py
# doc: .claude/knowledge/architecture_decisions.md#ADR-043, .claude/knowledge/architecture_decisions.md#ADR-044, .claude/knowledge/architecture_decisions.md#ADR-045, .claude/knowledge/architecture_decisions.md#ADR-047, .claude/knowledge/architecture_decisions.md#ADR-051, .claude/knowledge/architecture_decisions.md#ADR-073, .claude/knowledge/architecture_decisions.md#ADR-085, .claude/knowledge/architecture_decisions.md#ADR-094, .claude/knowledge/architecture_decisions.md#ADR-097, .claude/knowledge/architecture_decisions.md#ADR-099, .claude/design/spaces/HOME.md sections 2 to 14, .claude/design/spaces/HOME.md sections 2 to 14
# @end_deps

import html as _html
import json
import secrets
from pathlib import Path
import logging
from types import SimpleNamespace
from typing import Callable, NamedTuple, Optional

from typing import NamedTuple

import polars as pl
from shiny.types import SilentException
from shiny import reactive, render, ui
from shiny.session import session_context
from app.shared import dialogs
from app.handlers.recipe_gate_handlers import unusable_heading, view_data_status
from app.modules.recipe_start import NO_RECIPE_LINE, recipe_choice
from app.shared.drawing_note import announce_drawing
from app.modules import frame_widths
from app.modules.panel_of_space import panel_of_space
from app.shared.notices import BLUEPRINT_SPACE, HOME_SPACE, alert_row, lines_of_space
from app.shared import column_note_view
from app.shared.safe_markdown import plain_markdown
from utils.entity_words import entity_words
from utils.error_notice import notice
from utils import recipe_tiers
from utils.column_notes import column_notes
from app.modules.recipe_banner import recipe_banner_title
from utils.table_keys import load_data_analysis_recipe
from app.modules.data_change_notice import data_change_notice_for
from app.handlers.plot_rows_handlers import define_plot_rows_server, define_prepare_removal_server, prepare_buttons, offered, rows_note, rows_title, show_rows_button, shown_rows_now
from app.modules.figure_notes import facts_block, figure_audit_line, figure_notes, notes_block, plot_entry_of
from app.modules.incomplete_removal import ROW_STEP_TYPES
from app.shared.plot_rows_line import place_origins, plot_lines
from viz_factory.checked_plot import plot_warnings
from app.shared.build import inputs_changed_during_build_notice, rows_of
from app.modules.data_analysis_recipe_validator import data_status_text, rejected_recipe_text
from app.modules.session_choice import CHOOSE_TEXT, NO_LIST_TEXT, new_session_made_words, steps_left_on_same_data_words, left_out_remedy, reopened_words
from app.modules.held_files_view import held_file_blocks
from app.modules.source_view import source_entries
from app.modules.orchestrator import InputsChanged, plot_read_error_text
from app.shared.build import TIER2_KEY_META, TIER3_KEY_META, tier1_path_for, tier2_path_for, tier3_path_for
from app.modules.plot_error_figure import error_figure, plot_error_line, readable_error
from app.modules.view_badge import PREVIEW_ROW_LIMIT, TRIAL_LABEL, ViewBadge, filters_only_plot, filters_places, filters_target, row_count_note, plot_badge, view_badge
from app.shared.opening_build import opening_signature
from utils.plot_render_recipe import plot_render_recipe
from app.shared.plan_composer import PlanComposerBug, kept_plan_book, plan_book_for_the_gate
from app.modules import place_path
from app.modules import incomplete_removal, place_samples, step_counts, step_reach
from app.modules.audit_log import SEED_STEP
from app.modules.audit_log_use import entity_id_columns, folder_away_of, record_added, record_removed, record_not_done
from app.modules.audit_log import NOT_ADDED, NOT_REMOVED
from app.modules.log_wait import LogWait
from utils.timestamps import now_iso
from app.modules.audit_places import audited_shape, effective_place, nodes_reaching_plot, nodes_signature, place_nodes, plots_below
from utils.recipe_tiers import plot_table_of
from app.modules.audit_view import AUDIT_ERRORS, PlaceAudit
from app.modules.audit_place_view import AUDIT, AUDITED, TRIAL, Readers, Viewed, columns_digest, table_for, view_identity, viewed as viewed_item
from app.modules.audit_trial import PlaceTrial
from app.modules.steps_effect import TRIAL_FOLDER, figures_and_every
from app.modules.metadata_update import SET_ASIDE
from app.modules.removal_facts import figure_records
from app.modules import audit_try
from app.modules.source_view import BAND_LINE, source_name
from app.modules.audit_shown import band_lines, open_subtab_of, others_chosen, plot_and_table_line, plot_area_title, plot_kept_above, table_shown_lines
from utils.lineage_layout import line_text
from app.handlers.id_warning_handlers import define_server as define_id_warning_server
from app.handlers.result_lines_handlers import define_result_lines_server
from app.handlers.opening_handlers import define_server as define_opening_server, opening_cover_text, opening_waits
from utils.missing_values import column_missing_words
from utils.polars_types import exact_times_as_text
from utils.pipeline_error import capture_entry
from app.modules.plot_seeds import RESHUFFLE_TITLE, export_seed_plan, reshuffle_offered, seed_caption, seed_in_use, seed_pin_steps
from viz_factory.errors import NoRowToDraw
from viz_factory.checked_plot import can_be_drawn
from viz_factory.viz_factory import show_draw_errors
from app.modules.no_row_reason import why_no_row
from app.modules.trial_guard import TRIAL_REASON
from app.shared.machine_text import bundle_text
from app.shared.plot_rows_line import has_no_row, no_row_line

from app.modules.t3_audit_engine import (
    _apply_filter_rows, rows_built_on, source_table_identity, stored_table_identity,
    view_key, viewed_table)
from utils.recipe_graph import RecipeGraphError, build_graph, source_tables_of_plot, source_tables_of_table
from utils.lineage_data import lineage_of
from utils import display_names, portable_names
from app.modules.recipe_open import RECIPE_CANNOT_OPEN, NoRecipeChosen
from app.modules.reader_fault import TOLD_BY_THE_TABLE, make_reader_fault_teller, memory_for
from app.modules import tables_list
from app.modules.sidebar_registry import is_panel_active
from app.modules.sidebar_open_panels import open_panels_after_redraw
from app.modules.orchestrator_helpers import accordion_open
from app.handlers.recipe_guide_handlers import define_recipe_guide_server
from app.handlers.session_handlers import define_session_server
from app.handlers.export_handlers import define_export_server
from app.handlers.filter_and_audit_handlers import define_filter_audit_server
from app.modules.audit_sections import AuditFolds
from app.handlers.lineage_handlers import define_server as define_lineage_server
from app.handlers.step_bar_handlers import define_step_bar_server
from app.handlers.trial_handlers import define_trial_server
from app.modules.audit_session_save import SaveRefused, save_audit_session
from app.modules import changed_elsewhere
from app.modules.session_register import SessionChangedElsewhere
from app.handlers.data_import_handlers import define_data_import_server
from app.handlers.metadata_update_handlers import define_metadata_update_server

# ADR-096: same check as main.py's docs_available — duplicated here, not imported, to
# avoid a circular import (main.py imports server, which imports this module).
_DOCS_AVAILABLE = (Path(__file__).parent.parent.parent / "docs" / "_site").exists()
_GITHUB_REPO_URL = "https://github.com/evezeyl/SPARMVET_VIZ"
class _Built(NamedTuple):
    """The figure of a plot before it is drawn: `plot` (what `viz_factory.render` returned), or `failed` (the title and the words of the figure that says why there
    is none). `why_no_row` says which audit step took every row of the table."""
    plot: object = None
    failed: tuple = ()
    on_error: Optional[Callable] = None
    why_no_row: Optional[Callable] = None
    spec: Optional[dict] = None      # the plot entry: its `ui_label` is said while it is drawn and on the lines under it
    table: object = None             # the lazy table it is drawn from, before the plot's own `filters` ("Show these rows")


# D-1097: the documentation is linked twice. The copy that ships with the app is linked RELATIVELY (no leading slash), so the link works behind a reverse proxy or under a path
# of a server; the online documentation (GitHub Pages) is linked as well, also when the app has no copy of its own.
_DOCS_BUNDLED_HREF = "docs/index.html"
_DOCS_ONLINE_URL = "https://evezeyl.github.io/SPARMVET_VIZ/"

# ADR-036: the id of an element of the page is made from ASCII letters, digits and underscores only (Shiny reads a hyphen as the separator of a module). A group, plot or table id may hold
# any letter (D-1279, D-1286), so the id of the element is a token made from it, one to one, which the user never sees (the visible names keep their letters).
def _bid(identifier) -> str:
    """The browser id of a group, plot or table id: an ASCII token, one to one (`utils.portable_names.ascii_token`), so that ids that differ only in letters (the Nordic ones, D-1279) are two
    browser ids and the user never sees the token: every visible name keeps its letters. PROVISIONAL form. An id of small ASCII letters, digits and underscores is its own browser id."""
    return portable_names.ascii_token("" if identifier is None else str(identifier))


def group_tab_label(group_id: str, group: dict) -> str:
    """The text of a group tab: its `ui_label`. The recipe check requires it (G01), so no other text is invented here (D-0409)."""
    return group["ui_label"]


def plot_tab_label(p_id: str, entry: dict) -> str:
    """The text of a plot tab: its `ui_label`. The recipe check requires it (P01), so no other text is invented here (D-0409)."""
    return entry["ui_label"]


def plot_list_label(p_id: str, entry: dict | None) -> str:
    """The name of a plot in a list of the audit dialogs: its `ui_label`, else the plot id as written (a plot that is not in the recipe has no entry)."""
    return (entry or {}).get("ui_label") or p_id


def _collect_all_group_plot_ids(bootloader) -> list[tuple[str, dict]]:
    """Enumerate all (plot_id, plot entry) pairs from analysis_groups AND top-level plots.

    The entry is the plot content (D-0237): `target_dataset`, `mapping`, `layers` are written in it, with the app-side keys beside them.
    Called once at server init to register dynamic @render.plot handlers.
    Returns list of (p_id, entry) tuples.
    """
    seen = set()
    results = []
    # every discovered recipe, not only the ones that passed the gate at start: one that fails now and is repaired later
    # must find its plot slots (GATE-GAP-1); a recipe that does not load is skipped below
    for data_analysis_recipe_id, data_analysis_recipe_path in bootloader.discovered_data_analysis_recipes.items():
        try:
            cfg = load_data_analysis_recipe(data_analysis_recipe_path).config
            # Collect from analysis_groups
            groups = cfg.raw_config.get("analysis_groups", {})
            for _gid, gspec in groups.items():
                for p_id, plot_entry in gspec.get("plots", {}).items():
                    if p_id not in seen:
                        seen.add(p_id)
                        results.append((p_id, plot_entry))
            # Collect from top-level plots (fallback when no analysis_groups)
            top_plots = cfg.raw_config.get("plots", {})
            for p_id, plot_spec in top_plots.items():
                if p_id not in seen:
                    seen.add(p_id)
                    results.append((p_id, plot_spec))
        except (Exception, SystemExit):
            # SystemExit from ConfigManager structural validation must not propagate
            # into the Shiny connection handler — bad data analysis recipes are silently skipped here.
            pass
    return results


def register_comments_lines(output, bootloader, line) -> None:
    """The line about the recipe's comments in the Export panel and in the Session panel: an output exists only where the flag of its panel is on (ADR-071).
    `line` draws it."""
    def export_comments_line():
        return line()

    def session_comments_line():
        return line()

    if bootloader.is_enabled("export_enabled"):
        output(render.ui(export_comments_line))
    if bootloader.is_enabled("session_management_enabled"):
        output(render.ui(session_comments_line))


class Picture(NamedTuple):
    """One figure of HOME as it is now: what is drawn (None when the recipe has no such plot), its plot entry, and the lines the app says about its drawing."""
    figure: object
    spec: dict | None = None
    lines: tuple = ()
    not_drawn: tuple = ()      # the lines about rows not drawn (`plot_rows_line.Line`), the first entries of `lines`


def define_server(input, output, session, *,
                  bootloader, dev_studio,
                  orchestrator, viz_factory, gallery_viewer,
                  current_app_features, anchor_path, tier1_anchor,
                  active_cfg,
                  active_collection_id, safe_input,
                  active_home_subtab, home_mode, data_view, source_table,
                  home_state=None, session_manager=None,
                  data_refresh_trigger=None,
                  notification_log=None,
                  session_processing_issues=None,
                  recipe_gate_version=None, shown_recipe=None,
                  gallery_state=None, audit_initials=None, recipe_run_version=None, open_recipe=None, audit_folds=None, log_wait=None):
    """Register all Home Theater reactive handlers.

    Parameters
    ----------
    bootloader : Bootloader
        Path Authority (ADR-031).
    dev_studio : TestLabStudio
        Shared TestLabStudio state.
    orchestrator : DataOrchestrator
        Used for Tier 1 materialization in dynamic_tabs.
    viz_factory : VizFactory
        Plotting engine.
    gallery_viewer : GalleryViewer
        Gallery explorer module.
    current_app_features : reactive.Value[str]
        Active app features (ADR-030).
    anchor_path : reactive.Value[str | None]
        Path to active Parquet anchor.
    tier1_anchor : reactive.Calc
        Tier 1 LazyFrame.
    active_cfg : reactive.Calc
        Active ConfigManager.
    active_collection_id : reactive.Calc
        Active collection ID string.
    safe_input : callable
        Shared utility: safe_input(input_obj, key, default) → value.
    active_home_subtab : reactive.Value[str]
        Phase 21-B: tracks the active plot sub-tab id across groups.
    home_mode : reactive.Value[str]
        "exploration" or "audit" (D-0016). Audit exists only with `t3_sandbox_enabled`; PROVISIONAL P-B7 (name).
    data_view : reactive.Value[str]
        The data choice: "SRC" (Source), "T1", "T2" or "T3" (D-0310). PROVISIONAL P-B1: it starts on "T3", the table the plot shows.
    source_table : reactive.Value[str | None]
        The source table the Source choice shows (one of the tables that feed the open plot); None until the user picks one.
    home_state : reactive.Value[dict] | None
        §13 Home Module State Object — survives all panel switches.
        Contains audit_steps, applied_filters and navigation state. The mode and the data choice are not in it (D-0312).
    session_manager : SessionManager | None
        §12d Session ghost save/restore manager.
    session_processing_issues : reactive.Value[list] | None
        DIAG-RUNTIME-AUDIT-1: accumulates structured runtime error entries.
    recipe_gate_version : reactive.Value[int] | None
        The version of the load gate (GATE-GAP-1); the opening of a recipe moves it when it refuses the recipe (D-0326).
    shown_recipe : reactive.Value | None
        The recipe HOME shows in this session; the opening writes the recipe it opens, so the gate follower can name it when it is refused on the first screen.
    """
    log_wait = log_wait if log_wait is not None else LogWait()
    audit_folds = audit_folds if audit_folds is not None else AuditFolds()      # the boxes of the right panel of Audit mode that are open

    from app.shared.notices import make_notifier
    _notify = make_notifier(notification_log)
    _notify_session = make_notifier(notification_log, "session")      # the result line of the session panel: a later result of that panel (a Restore) replaces it
    _notify_data_changed = make_notifier(notification_log, "data_import", "changed")      # a consequence of a Data Import (or of a change outside the app): a part of that panel's result

    # How many tables were built and returned without being stored since the app started (inputs changed during the build). A table
    # returned and not stored has no file that carries a key for it, so the filter form cannot tell its rows from another table's
    # by a key: the count is part of the identity it reads (`t3_audit_engine.stored_table_identity`), so a later table differs.
    _unstored_builds = [0]

    # What the opening of the open recipe finished: {"signature", "status"}; written by `opening_handlers` (an effect), read by `dynamic_tabs`.
    opening_state = reactive.Value({})
    # What the checks of the ids found for the open recipe (D-0582): written by `opening_handlers`, read by `id_warning_handlers` (the red warning of HOME).
    id_run_state = reactive.Value(None)

    def _tell_inputs_changed(change):
        """The orchestrator built a table while its recipe or data changed (STALE-KEY-STORE-1): say so, in the form of the
        data-change notice. Told after the flush, under isolate: the tables are built inside renders, which may not write
        the Alerts log (R1). Nothing is re-read and nothing is blocked."""
        _unstored_builds[0] += 1
        text = "⚠️ " + inputs_changed_during_build_notice(change.text)

        def show():
            with session_context(session), reactive.isolate():
                _notify(text, type="warning", duration=12)

        session.on_flushed(show, once=True)

    # A plot's error or warning goes to the Processing issues table and to the Alerts panel, once, after the flush and under
    # reactive.isolate() (a render may not write a reactive value; app/modules/plot_issue_reporter.py). VIZ-STANDARD-1, V7.
    from app.modules.plot_issue_reporter import entry_of_error, make_issue_reporter, figure_sentence, plot_warning_text, without_session_choice
    _report_issue = make_issue_reporter(session, session_processing_issues, notification_log)
    _shown_text = bundle_text(bootloader)      # for the error texts stored with the audit (they go into a bundle)

    def _found_in() -> tuple:
        """(session, data, recipe) of what is open: tells an entry of one of them apart from the same words about another."""
        with reactive.isolate():
            keys = _data_analysis_recipe_keys()
            session_id = (home_state.get().get("session_id") or "") if home_state is not None else ""
        return session_id, keys.data_batch_hash, keys.data_analysis_recipe_sha256

    def _report_plot_exception(exc, component, location, reason="", scope=None):
        """`reason` and `scope` are those of an empty table: the step that took the rows, in words that are the same for a tried and an added step, and the session, data and recipe
        it was found in (one entry per figure, reason and scope)."""
        no_row = isinstance(exc, NoRowToDraw)
        # an empty table is information. The record names the figure, which the sentence at the figure does not have to
        if no_row:
            exc = NoRowToDraw(exc.plot_id, reason)
        _report_issue(entry_of_error(exc, component, location), exc.pipeline_error.problem if no_row else str(exc), "message" if no_row else "error", scope if no_row else None)

    # A reader that answers "nothing" for a recipe that cannot be opened or a table that cannot be built (told elsewhere) tells every OTHER fault once (`app/modules/reader_fault.py`).
    _reader_fault = make_reader_fault_teller(_report_issue, memory_for(session))

    def _report_plot_warning(warning):
        _report_issue(warning.with_timestamp().to_audit_row(), plot_warning_text(warning), "warning")

    _issues_session = {"id": ""}

    @reactive.Effect
    def _drop_issues_that_waited_for_a_session():
        """A session is chosen or a new one started: the entry that named the sessions to choose from is no longer true. Other entries stay; the Alerts panel keeps every message."""
        session_id = (home_state.get().get("session_id") or "") if home_state is not None else ""
        changed, _issues_session["id"] = session_id != _issues_session["id"], session_id
        if not (session_id and changed) or session_processing_issues is None:
            return
        with reactive.isolate():
            current = session_processing_issues.get()
            left = without_session_choice(current)
            if len(left) != len(current):
                session_processing_issues.set(left)

    # ── Phase 21-B: Dynamic plot handlers for analysis_groups ─────────────────
    # Enumerate all plot IDs at server init time so Shiny can register each
    # @render.plot slot. Handlers read active_cfg() at render time, not init time.
    _all_group_plot_ids = _collect_all_group_plot_ids(bootloader)

    # The toast that says the recipe is loaded is told by the opening itself, after it, and only when it found nothing (opening_handlers.py; demo walk 2026-12-05, findings 1 and 4).

    # Track selected data analysis recipe across sidebar nav switches (data_analysis_recipe_id input is
    # absent from DOM while Gallery/Blueprint is active; without this, returning
    # to Home re-renders sidebar_tools_ui with the default data analysis recipe selected).
    # issue #38 and D2: the default is None when no recipe is usable or when none is chosen yet (the selector is visible and nothing is named).
    # This line runs once per session, eagerly, outside any @render/@reactive try/except —
    # unlike every other call site below, an uncaught raise here kills session setup itself
    # (no page renders at all, only a terminal traceback). Use the _or_none variant so the
    # empty-recipes state reaches dynamic_tabs()/sidebar_tools_ui() as data, not an exception.
    _last_data_analysis_recipe_id = reactive.Value(bootloader.get_default_data_analysis_recipe())

    @reactive.Effect
    def _track_data_analysis_recipe_id():
        v = safe_input(input, "data_analysis_recipe_id", None)
        if v is not None:
            _last_data_analysis_recipe_id.set(v)

    # ── Phase 21-F: Filter builder state ────────────────────────────────
    # List of dicts: {column, op, value, dtype}  — consumed by plot handlers and data preview.
    # Separate from the sidebar_filters render so tier toggle / tab switches don't reset it.
    applied_filters = reactive.Value([])   # committed on Apply
    _pending_filters = reactive.Value([])  # staging area while user builds rows

    def _resolve_active_spec(p_id: str | None) -> dict | None:
        """Return the plot spec dict for the active plot_id, searching groups then top-level."""
        cfg = active_cfg()
        groups = cfg.raw_config.get("analysis_groups", {})
        top_plots = cfg.raw_config.get("plots", {})
        spec = None
        for _gid, gspec in groups.items():
            if p_id and p_id in gspec.get("plots", {}):
                spec = gspec["plots"][p_id]
                break
        if spec is None and p_id and p_id in top_plots:
            spec = top_plots[p_id]
        if spec is None:
            for _gid, gspec in groups.items():
                for _pid, pentry in gspec.get("plots", {}).items():
                    spec = pentry
                    break
                if spec:
                    break
        if spec is None:
            for _pid, pspec in top_plots.items():
                spec = pspec
                break
        return spec

    @reactive.Calc
    def _data_analysis_recipe_keys():
        """Chained cache keys of the active data analysis recipe (ADR-089), computed once per session.

        Hashes the data files by content, so it re-runs only when the project or the
        imported data changes (data_refresh_trigger), not on every plot render.
        """
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()
        data_analysis_recipe_id = _open_recipe_id()
        return orchestrator.compute_data_analysis_recipe_keys(data_analysis_recipe_id)

    def _comments_travel_line():
        """Beside the export buttons: the export holds the recipe's comments, said only when the copy that runs keeps them (`recipe_copy.comments_travel_words`)."""
        from app.modules import recipe_copy as _rc
        for moved in (recipe_run_version, data_refresh_trigger):
            if moved is not None:
                moved.get()
        try:
            words = _rc.comments_travel_words(orchestrator.recipe_run(_open_recipe_id()))
        except Exception:      # noqa: BLE001 - `recipe_copy.CopyError`: the theater says why (`view_data_status`)
            words = ""
        return ui.tags.small(words, class_="text-muted d-block mb-1", style="font-size:0.7em;") if words else ui.div()

    register_comments_lines(output, bootloader, _comments_travel_line)

    def _resolve_t1_lf(spec: dict | None):
        """Return the T1 LazyFrame for spec, whatever the data choice."""
        # Subscribe to data_refresh_trigger so imports invalidate this computation.
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()
        if spec is None:
            return tier1_anchor()
        target_ds = _spec_table(spec)
        if target_ds:
            anchor_dir = bootloader.get_app_folder("tables")
            data_analysis_recipe_id = _open_recipe_id()
            out_path = tier1_path_for(anchor_dir, data_analysis_recipe_id, target_ds)
            # ADR-089: never reuse an anchor by file name. The orchestrator checks the chained
            # key stored in the file (a cheap metadata read) and rebuilds only when it differs.
            return orchestrator.materialize_tier1(
                data_analysis_recipe_id=data_analysis_recipe_id,
                collection_id=target_ds,
                output_path=out_path,
                keys=_data_analysis_recipe_keys(),
                on_inputs_changed=_tell_inputs_changed,
            )
        return tier1_anchor()

    def _plot_id_of(spec: dict | None) -> str | None:
        """The id of the plot entry `spec` is (the very entry of the open recipe), or None when it is no entry of it."""
        for gspec in active_cfg().raw_config.get("analysis_groups", {}).values():
            for pid, entry in (gspec.get("plots") or {}).items():
                if entry is spec:
                    return pid
        return None

    def _spec_table(spec: dict | None) -> str | None:
        """The TABLE whose place the plot entry `spec` reads (its `from:`: a table, or the table a named T2 or named T3 is written in, D-1425, D-1455), or None. A picked table is the bare
        entry `{"from": table}` (`_resolve_view_spec`)."""
        return plot_table_of(active_cfg().raw_config, spec) if spec else None

    def _recipe_raw() -> dict:
        """The resolved dictionary of the open recipe, for the rule of a key drop (`utils.key_drop`, by place, D-0358). Read without a reactive dependency: the handlers that
        ask it run on an event."""
        with reactive.isolate():
            return active_cfg().raw_config

    _plans_memo: dict = {}

    def _recipe_plans():
        """The engine's plan book of the open recipe (the original, without audit steps), for the rule of a key drop (`utils.key_drop`, by place, D-0358): what every
        place of the recipe has as columns, asked of the engine's own plan without building anything (`plan_composer`, D-0325). Composed once per recipe, files and data (the
        handlers that ask it run on an event; no reactive dependency). None when the recipe cannot be drawn: the rule then reads the names the recipe declares and
        a drop it cannot follow is refused, "The app cannot YET follow ..." (D-0460, `utils.key_drop`), and a key that a join reads behind a step it cannot read is named only when the plan is there. A `PlanComposerBug` is not that case: it is notified and raised (`plan_book_for_the_gate`)."""
        def _compose():
            recipe_id = _open_recipe_id()
            loaded = load_data_analysis_recipe(orchestrator.recipe_file(recipe_id))
            memo_key = (recipe_id, loaded.signature, _data_analysis_recipe_keys().data_batch_hash)
            if memo_key not in _plans_memo:
                _plans_memo.clear()
                _plans_memo[memo_key] = kept_plan_book(orchestrator, recipe_id, loaded)
            return _plans_memo[memo_key]

        with reactive.isolate():
            return plan_book_for_the_gate(_compose, lambda text: _notify("⚠️ " + text, type="error", duration=12))

    # ── Mode and data choice (slice B, D-0016, D-0310) ────────────────────────────────────────────────
    def _audit_available() -> bool:
        """True when the mode switch exists: the audit is on (`t3_sandbox_enabled`) and so is the interactive strip."""
        return bootloader.is_enabled("t3_sandbox_enabled") and bootloader.is_enabled("interactivity_enabled")

    def _in_audit() -> bool:
        """True in Audit mode. Without the audit flag the app is always in Exploration."""
        return _audit_available() and home_mode.get() == "audit"

    _graph_memo: dict = {}

    def _open_recipe_id() -> str:
        """The id of the recipe open in HOME. Raises a plain error when there is none (no recipe chosen yet, D2; or zero usable recipes,
        ADR-094 point 6): a reader that builds a table calls this, so the orchestrator is never called with "" or None."""
        recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        if not recipe_id:
            raise NoRecipeChosen("No data analysis recipe is chosen, so no table can be read.")
        return recipe_id

    # The Tables section of the left panel (D-1397, D-1398): None while the screen follows the open plot; a table id after the user picked a table the open plot does not read.
    # Written only by effects (`_track_table_pick`, `_clear_pick_on_tab`), never inside a render (R1). Exploration only (D-1400): Audit mode reaches tables through "Path of the data".
    table_pick = reactive.Value(None)

    def _picked_table() -> str | None:
        """The table picked in the Tables section, or None (following the open plot, Audit mode, or a pick that is no table of the open recipe). Depends on the pick and the mode."""
        if _in_audit():
            return None
        pick = table_pick.get()
        if pick is None:
            return None
        try:
            return tables_list.valid_pick(pick, _open_graph())
        except Exception as exc:
            _reader_fault(exc, "_picked_table", "the table picked in the Tables list is not followed")
            return None

    def _view_offer():
        """(the values of the choices of what is shown, the choice the radio shows when the user's is not among them): a picked table gives its places and `place_path.fallback_of_table` (D-1699), an open plot the places on its path and
        the start choice; (None, "T3") when nothing is shown."""
        picked = _picked_table()
        try:
            graph, raw = _open_graph(), active_cfg().raw_config
            if picked is not None:
                entries = place_path.table_choices(graph, raw, picked)
                return [c.value for c in entries], place_path.fallback_of_table(entries, data_view.get())
            plot = _open_plot_id()
            if plot and graph.has_node(f"P:{plot}"):
                return [c.value for c in place_path.choices(graph, raw, plot)], place_path.start_choice(graph, plot)
        except Exception as exc:
            _reader_fault(exc, "_view_offer", "the choices of what is shown are cut down to Source and T1")
            if picked is not None:
                return [place_path.SRC, place_path.T1], place_path.T1
        return None, "T3"

    def _exploration_view() -> str:
        """The data choice in force in Exploration (`tables_list.exploration_view`): the user's choice, or what the radio shows when what is shown does not offer it. The one value the radio,
        the rows, the label and the filters read."""
        offered, fallback = _view_offer()
        return tables_list.exploration_view(data_view.get(), offered, fallback)

    def _resolve_view_spec(p_id: str | None) -> dict | None:
        """The "spec" the data preview reads: the open plot's, or with a table picked a bare `{"from": table}` (the readers of the tables need only that key). Plots never use it
        (a plot is drawn from its own spec, D-0327)."""
        picked = _picked_table()
        if picked:
            return {"from": picked}
        return _resolve_active_spec(p_id)

    def _require_open_recipe() -> None:
        """Raise `NoRecipeChosen` (silent for every reader) while HOME has no recipe it reads from (`active_cfg` is the empty stand-in: a recipe just chosen and not opened yet, or one HOME
        says it cannot use). There is then no plot and no source table to speak of, so nothing is told as an issue."""
        if not active_cfg().raw_config:
            raise NoRecipeChosen("The data analysis recipe is not open yet, so no table can be read.")

    def _source_tables_of(p_id: str | None) -> list[str]:
        """The source tables (as the recipe names them) that feed the plot `p_id`, in graph order (`utils.recipe_graph`). Raises the plain error
        of the graph (`KeyError` for a plot the recipe does not have, `RecipeLoadError` or `RecipeGraphError` for a recipe that cannot be
        read or drawn): the caller shows it as the notice of the view, never as a traceback."""
        _require_open_recipe()
        picked = _picked_table()
        if picked:
            # a table picked in the Tables section (D-1397): the source tables that feed that table, not the open plot's
            return source_tables_of_table(_open_graph(), picked)
        if not p_id:
            raise KeyError("No plot is open, so no source table can be listed.")
        return source_tables_of_plot(_open_graph(), p_id)

    @reactive.Calc
    def _column_notes_of_recipe() -> dict:
        """{place: {column: lines}} of the open recipe (items 645, 649). A recipe that cannot be opened has no explanations: the gate and the data status say why. No table is
        read here, so any other fault, an engine error too, is told (nothing else would say it)."""
        try:
            return column_notes(active_cfg().raw_config)
        except SilentException:
            raise
        except Exception as exc:
            _reader_fault(exc, "_column_notes_of_recipe", "the explanations of the columns are not shown")
            return {}

    def _source_column_notes(table: str | None) -> dict:
        """The explanations of the file of the source table `table`, by the name the recipe gives a column and by its header in the file."""
        notes = dict(_column_notes_of_recipe().get(f"DS:{table}", {}))
        fields = (recipe_tiers.schema_bodies(active_cfg().raw_config).get(table) or {}).get("input_fields") if notes else None
        for name, field in (fields.items() if isinstance(fields, dict) else []):
            header = field.get("original_name") if isinstance(field, dict) else None
            if header and name in notes:
                notes.setdefault(str(header), notes[name])
        return notes

    def _shown_column_notes() -> dict:
        """{column: lines} of the table that is shown now (Exploration: the data choice; Audit mode: the item shown; a figure: the table it reads). {} when none can be named."""
        try:
            if _in_audit():
                shown = _audit_viewed_safe()
                node = None if shown is None else (shown.place if shown.tier == "Source" else shown.data_place)
            else:
                p_id = _open_plot_id()
                view = _exploration_view()
                node = f"DS:{_effective_source_table(p_id)}" if view == "SRC" else _place_of_choice(_resolve_view_spec(p_id), view)
            if node and node.startswith("DS:"):
                return _source_column_notes(node[3:])
            if node and node.startswith("P:"):
                node = _open_graph().parents(node)[0]
            return dict(_column_notes_of_recipe().get(node, {}))
        except SilentException:
            raise
        except Exception as exc:
            _reader_fault(exc, "_shown_column_notes", "the explanations of the columns of the table shown are not shown")
            return {}

    @output
    @render.ui
    def home_column_notes_ui():
        """The explanations of the columns of the data preview, for the page script that marks its headers."""
        rows = shown_rows_now(shown_rows, _rows_key) is not None      # the named rows are another table: no explanation of this one's columns on them
        return column_note_view.grid_map("home_data_preview", {} if rows else _shown_column_notes())

    def _held_files_ui(recipe_id: str):
        """The files the session already holds, shown as read (read-only) while the recipe waits for the others (Eve, 2026-12-06; `held_files_view`). Never raises: a recipe or a file
        that cannot be read is told in its place; with nothing to show the block is empty."""
        try:
            tables = [name for _node, name in source_entries(_open_graph())]
            blocks = held_file_blocks(orchestrator, recipe_id, tables)
        except Exception as exc:      # the recipe cannot be drawn as a graph: the message above already says why nothing is shown; any other fault is told
            _reader_fault(exc, "_held_files_ui", "the files this session holds are not listed")
            return ui.div()
        if not any(b.file_name for b in blocks):
            return ui.div()
        parts = [ui.tags.h6("Files this session already holds (read-only, as read, before any step of the recipe)", class_="mt-3 mb-1")]
        for b in blocks:
            if b.file_name is None:
                parts.append(ui.tags.p(f"{b.table}: {b.problem}", class_="small mb-1", id=f"held_file_{_bid(b.table)}"))
            elif b.problem:
                parts.append(ui.tags.p(f"{b.table} ({b.file_name}): {b.problem}", class_="small mb-1", id=f"held_file_{_bid(b.table)}"))
            else:
                notes = _source_column_notes(b.table)
                head = ui.tags.tr(*[ui.tags.th(column_note_view.header(c, notes.get(c, ())), class_="pe-3") for c in b.columns])
                body = [ui.tags.tr(*[ui.tags.td(v, class_="pe-3") for v in row]) for row in b.rows]
                shown = f"first {len(b.rows)} of {b.total_rows} rows" if b.total_rows and b.total_rows > len(b.rows) else f"{b.total_rows} rows"
                parts.append(ui.div(ui.tags.p(f"{b.table} ({b.file_name}), {shown}", class_="small fw-semibold mb-0"),
                                    ui.div(ui.tags.table(ui.tags.thead(head), ui.tags.tbody(*body), class_="small"), style="overflow-x:auto;"),
                                    id=f"held_file_{_bid(b.table)}", class_="mb-2"))
        return ui.div(*parts, id="home_held_files")

    # The PLACES of Audit mode (D-1514, D-1612): the places of the recipe and the ones the audit made for a step "this plot only". The key is what decides them (the steps that carry `for_plot`); it is
    # written by one effect and only when it changed (R3), so a step for every plot or a change of the reason redraws nothing.
    _shape_key = reactive.Value(())

    @reactive.Effect
    def _sync_shape_key():
        nodes = _committed_place_nodes()
        one_plot = [n for n in nodes if n.get("for_plot")]
        key = tuple(zip(nodes_signature(one_plot), (n.get("for_plot") for n in one_plot)))      # the data of the steps: id, place, kind, values (`audit_places.nodes_signature`) and the plot
        with reactive.isolate():
            if _shape_key.get() != key:
                _shape_key.set(key)

    _shape_memo: dict = {}

    def _audited_raw(raw: dict) -> dict:
        """The recipe the places of the open mode are drawn from: in Audit mode the original plus the places the audit made for steps for one plot (`audit_places.audited_shape`), else `raw`.
        A step that cannot be made into a copy leaves the original here: the run of the audit copy says why, at the table (D-0102)."""
        if not _in_audit():
            return raw
        key = _shape_key.get()
        if not key:
            return raw
        memo_key = (id(raw), key)
        if memo_key not in _shape_memo:
            # the two readers (`_open_graph`: the file as loaded; `open_recipe["raw"]`: the session's copy) hold two objects for the same recipe: both entries are kept, an entry of another list of steps goes
            for old in [k for k in _shape_memo if k[1] != key or len(_shape_memo) > 4]:
                del _shape_memo[old]
            with reactive.isolate():
                nodes = [n for n in _committed_place_nodes() if n.get("for_plot")]
                try:
                    _shape_memo[memo_key] = (raw, audited_shape(raw, nodes, _recipe_plans()))      # `raw` is kept so that its id is not reused while the entry lives
                except AUDIT_ERRORS:
                    _shape_memo[memo_key] = (raw, raw)
        return _shape_memo[memo_key][1]

    def _audit_steps_problem(steps):
        """The error that stops the audit for this list of steps (the copy cannot be built, or a table of it cannot be read), else None (D-0817: checked before a step is removed). The same copy and the
        same tables as HOME and the export read."""
        nodes = place_nodes(steps)
        if not nodes:
            return None
        try:
            run = _the_place_audit().run_of(_open_recipe_id(), nodes, _recipe_plans())
            if run is not None:
                run.audited_place_frames()
        except AUDIT_ERRORS as problem:
            return problem
        return None

    def _open_graph():
        """The recipe graph of the open recipe (`utils.recipe_graph`), kept while the recipe file and id are the same. In Audit mode it holds the places the audit made for steps for one plot, with the
        steps (`_audited_raw`). Raises what the load or the graph raises."""
        data_analysis_recipe_id = _open_recipe_id()
        loaded = load_data_analysis_recipe(orchestrator.recipe_file(data_analysis_recipe_id))
        raw = _audited_raw(loaded.raw)
        memo_key = (data_analysis_recipe_id, loaded.signature, id(raw))
        if memo_key not in _graph_memo:
            _graph_memo.clear()
            _graph_memo[memo_key] = (raw, build_graph(raw))        # `raw` is kept so that its id is not reused while the entry lives
        return _graph_memo[memo_key][1]

    if open_recipe is not None:        # the right panel (`audit_stack`) reads the same graph and recipe: the places of the open mode
        open_recipe["graph"] = _open_graph
        open_recipe["raw"] = lambda: _audited_raw(active_cfg().raw_config)
        open_recipe["check"] = lambda steps: _audit_steps_problem(steps)
        open_recipe["samples"] = lambda node: _samples_at(node)
        open_recipe["step_counts"] = lambda node, groups: _step_counts_at(node, groups)
        open_recipe["incomplete"] = lambda node, here: _incomplete_at(node, here)

    def _place_words_of(place: str, table: bool = True) -> str:
        """A place as the screen names it (`place_path.place_text_with_table`: "T3: <ui_label>"); "" when there is no place or the recipe cannot be read now."""
        if not place:
            return ""
        try:
            return place_path.place_text_with_table(_open_graph(), active_cfg().raw_config, place, table)
        except Exception as exc:
            _reader_fault(exc, "_place_words_of", "the name of a place is not shown")
            return ""

    def _plot_reads(p_id: str) -> str:
        """The node the plot `p_id` reads (its `from:`), "" when the recipe cannot say."""
        try:
            return place_path.plot_place(_open_graph(), p_id)
        except Exception as exc:
            _reader_fault(exc, "_plot_reads", "the table a plot reads is not named")
            return ""

    def _steps_are_open() -> bool:
        """True when the steps in the view are those of the open recipe. While the recipe changes, the steps of the recipe left are still in the view until they are set aside (`_move_steps`):
        they are never read with the other recipe (a step is written at a table or a plot by name). THE one rule of every reader of the committed steps."""
        if home_state is not None:
            home_state.get()      # first, so that the reader is drawn again when the steps have moved
        return _steps_recipe["id"] is None or _steps_recipe["id"] == recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())

    def _plot_and_steps_are_open(p_id: str) -> bool:
        """True when the plot `p_id` is in the open recipe and the steps in the view are those of that recipe (`_steps_are_open`): while the recipe changes, the plots of the recipe left are still
        on the page."""
        return _steps_are_open() and bool(plot_entry_of(active_cfg().raw_config, p_id))

    def _audit_nodes_for(subtab_id: str | None) -> list[dict]:
        """The committed audit steps the plot `subtab_id` is built from, at any tier: written at its own tier 3 or at a table it is built from (`nodes_reaching_plot`), each
        decision once. THE one list every reader of the audited plot asks (HOME's plot and tables, the badge, the dialog); the table itself is the audit copy's (`_audited_t3_lf`)."""
        if home_state is None or not subtab_id:
            return []
        nodes = place_nodes(home_state.get().get("audit_pipeline", []) or [])
        if not nodes or not _plot_and_steps_are_open(subtab_id.removeprefix("subtab_")):
            return []
        try:
            graph = _open_graph()
        except Exception as exc:
            _reader_fault(exc, "_audit_nodes_for", "the audit steps of a plot are not listed")
            return []
        found = nodes_reaching_plot(graph, nodes, subtab_id.removeprefix("subtab_"))
        return list({n.get("id"): n for n in found}.values())

    def _effective_source_table(p_id: str | None) -> str | None:
        """The source table the Source choice shows for the plot `p_id`: the user's pick when it feeds this plot, else the first that does
        (a different plot has a different list, so the pick can fall out of it). None when no table feeds the plot. Raises as `_source_tables_of`."""
        tables = _source_tables_of(p_id)
        picked = source_table.get()
        return picked if picked in tables else (tables[0] if tables else None)

    # The plot tab of EXPLORATION (slice 3b, D-0657): written only by the tracker of the tabs, read by the Exploration tabs when they are drawn again (the tab it had) and
    # as the default plot of Audit mode. `active_home_subtab` is the OPEN PLOT for every reader: in Exploration it is this tab, in Audit mode it is the plot shown ("" while a
    # table is shown), written by `_sync_open_plot`.
    _exploration_subtab = reactive.Value("")

    def _open_plot_id() -> str | None:
        """The plot the readers of the open tab read; None while no tab is open. A tab whose plot is not in the open recipe (the server has the new recipe before the page sends its new
        tab) reads the plot `_resolve_active_spec` falls back to, so that the data choice offered, the source tables and the rows are those of ONE plot."""
        subtab = active_home_subtab.get()
        if not subtab:
            return None
        p_id = subtab.removeprefix("subtab_")
        if plot_entry_of(active_cfg().raw_config, p_id):
            return p_id
        return _plot_id_of(_resolve_active_spec(p_id))

    def _view_source_table() -> str | None:
        """The source table of the view on screen, for the filter handlers: None when the data choice is not Source or no table can be named
        (the error is then shown by the table itself)."""
        if _effective_view() != "SRC":
            return None
        try:
            return _effective_source_table(_open_plot_id())
        except Exception as exc:
            _reader_fault(exc, "_view_source_table", "the source table of the view is not known to the filters")
            return None

    def _current_view_key():
        """The view key of the view on screen (`view_key`: recipe, mode, data choice, source table, the table the open plot reads); None without an open recipe. The ONE
        definition: the clearing effect, the rows an exploration filter is stamped with and the preview all read it."""
        # WHY the default: with the selector hidden (the pipeline app features) the input never exists and the deployment names the recipe; with None here the key was None, so no row
        # carried a view and Apply changed nothing (demo, 2026-12-06).
        recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())   # "" (the prompt) is no recipe
        if recipe_id is None:
            return None
        if _in_audit():
            # Audit mode (slice 3a): the key of the TABLE SHOWN (`audit_place_view.view_identity`): two places that show the same table keep a staged condition, another table clears it
            # (D-0311, D-0505, D-0506), and so does a change of the columns of the table shown (a committed drop), by the digest of the columns the key ends with.
            shown = _audit_viewed_safe()
            if shown is None:
                return view_key(recipe_id, "audit", "T3", None, None) + (columns_digest([("?", "none")]),)
            try:
                lf, _facts, _ = _audit_shown_table()
            except SilentException:
                raise
            except Exception as exc:
                _reader_fault(exc, "_current_view_key", "the columns of the table shown are not part of the view key", TOLD_BY_THE_TABLE)
                lf = None
            return view_identity(shown, recipe_id, _shown_columns(lf))
        view = _exploration_view()
        p_id = _open_plot_id()
        spec = _resolve_view_spec(p_id) if view != "SRC" else None
        # D-0505, D-0506, D-1466: the key holds the place the data choice shows, not the plot: two plots that read one place share it
        table = viewed_table(view, _place_of_choice(spec, view)) if view != "SRC" else None
        return view_key(recipe_id, "audit" if _in_audit() else "exploration", view, _view_source_table() if view == "SRC" else None, table)

    def _applied_for_view() -> list:
        """The applied exploration filters that were built on the view on screen: all the data preview and the badges may count (review F3)."""
        if _in_audit():
            return []      # exploration filters do not exist in Audit mode (D-0311, D-0361)
        return rows_built_on(list(applied_filters.get()), _current_view_key())

    _source_memo: dict = {}

    def _read_source_lf(spec: dict | None):
        """One source table as read from its file, before any recipe step (`DataOrchestrator.read_source`, D-0310): the table the Source choice
        shows for the plot of `spec`. The call reads the file once to validate it, so the frame is kept per (recipe, table, data files hash) of
        the open view; a reload or an import (new keys) reads again. Errors are the plain `IngestionError` / `KeyError` texts, shown by the caller."""
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()
        _require_open_recipe()
        plot_id = _plot_id_of(spec)
        picked = _picked_table()
        if plot_id is None and picked is None:
            raise RuntimeError("The plot of this view is not a plot of the open data analysis recipe, so its source tables cannot be listed.")
        table = _effective_source_table(plot_id)
        if table is None:
            raise RuntimeError(f"The table '{picked}' reads no source table, so there is no Source view for it." if picked
                               else f"The plot '{plot_id}' reads no source table, so there is no Source view for it.")
        data_analysis_recipe_id = _open_recipe_id()
        # the key holds the recipe's own hash too (review F1): after an edit of how a source table is declared the table is read again.
        # It holds the file that is read too: the kept table is a lazy read of that path, and the same bytes move to another path (the intake
        # copy of a first use, then the session's own copy, the first one removed)
        keys = _data_analysis_recipe_keys()
        key = (data_analysis_recipe_id, table, keys.data_batch_hash, keys.data_analysis_recipe_sha256,
               str(orchestrator.locate_dataset_file(data_analysis_recipe_id, table, {})))
        if key not in _source_memo:
            if len(_source_memo) >= 8:
                _source_memo.clear()
            _source_memo[key] = orchestrator.read_source(data_analysis_recipe_id, table)
        return _source_memo[key]

    _place_audit: list = []      # [PlaceAudit] once made: it keeps the run of the audit copy between two reads

    def _the_place_audit() -> PlaceAudit:
        if not _place_audit:
            _place_audit.append(PlaceAudit(orchestrator, bootloader.get_app_folder("tables"), bootloader.get_app_folder("audit_tables")))
        return _place_audit[0]

    def _committed_place_nodes() -> list[dict]:
        """The audit steps of the view that are steps of the open recipe (`_steps_are_open`); none while those of the recipe left are still in the view."""
        if home_state is None or not _steps_are_open():
            return []
        return place_nodes(home_state.get().get("audit_pipeline", []) or [])

    def _audited_t3_lf(plot_id: str, told=None):
        """The table `plot_id` reads in the audit copy made from the audit steps written at a place upstream (`audit_view.PlaceAudit`), lazy; None when no such step
        lies above the plot (it then reads its original table). Audit mode only: the caller asks `_in_audit()`. Raises what the run raises (an `AuditRunError` that names the
        step and its place, an `AuditCopyError`): the callers show it in the place of the plot, never skip a step."""
        nodes = _committed_place_nodes()
        return _the_place_audit().plot_lazy(_open_recipe_id(), plot_id, nodes, _recipe_plans() if nodes else None, told or _tell_inputs_changed)

    def _audit_run_for_export(told=None):
        """The run of the audit copy made from every committed audit step, for the export's audited table files; None when no step is committed. Raises what the run raises."""
        nodes = _committed_place_nodes()
        if not nodes:
            return None
        run = _the_place_audit().run_of(_open_recipe_id(), nodes, _recipe_plans())
        if run is not None and told is not None:
            for text in run.inputs_changed:
                told(InputsChanged(text))
        return run

    def _audited_place_lf(node: str | None):
        """The audited table of the place `node` (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`) for HOME's views in Audit mode (D-0622): the table of the audit copy, lazy, the same one the export
        writes as `<place>_audited.tsv` in the folder of its table (`export_names.place_file_name`, D-1516). None when it is not Audit mode, no step reaches this place, or the copy leaves the table as it is: the view then shows the original. Raises what the
        run raises (an audit step that cannot run: the preview shows it in the table's place), only for a place a step reaches."""
        if not node or not _in_audit():
            return None
        nodes = _committed_place_nodes()
        return _the_place_audit().place_lazy(_open_recipe_id(), node, nodes, _recipe_plans() if nodes else None, _tell_inputs_changed)

    def _samples_at(node: str):
        """The samples before and after the committed audit steps at the table place `node` (`place_samples.sample_counts`; D-1650), or None when the place has no entity id column. Raises what
        the readers raise: the right panel (`audit_stack`) tells the fault and shows no line."""
        raw = active_cfg().raw_config
        return place_samples.sample_counts(_original_place_lf(node), _audited_place_lf(node), entity_id_columns(raw))

    _step_counts_memo: dict = {}

    def _step_counts_at(node: str, groups):
        """({start of a headed group of the recipe steps of `node`: its counts}, the recipe declares an entity id column, the fault or None) (`step_counts`, item 579). The tables read are those of
        the view: in Audit mode the audited ones. Kept while the recipe, the data, the steps and the place are the same; a count with a fault is taken again."""
        raw = active_cfg().raw_config
        ids = entity_id_columns(raw)
        keys = _data_analysis_recipe_keys()
        memo_key = (_open_recipe_id(), keys.data_batch_hash, keys.data_analysis_recipe_sha256, _in_audit(), nodes_signature(_committed_place_nodes()), node, tuple(groups))
        if memo_key not in _step_counts_memo:
            def table_of(other: str):
                audited = _audited_place_lf(other)
                return audited if audited is not None else _original_place_lf(other)

            counted, fault = step_counts.counts_at(node, groups, raw, _open_recipe_id(), orchestrator, table_of, ids)
            if fault is not None:
                return counted, bool(ids), fault
            if len(_step_counts_memo) >= 32:
                _step_counts_memo.clear()
            _step_counts_memo[memo_key] = (counted, bool(ids), None)
        return _step_counts_memo[memo_key]

    _incomplete_memo: dict = {}

    def _incomplete_at(node: str, here: bool) -> incomplete_removal.Note:
        """The note "incomplete removal" under the sample counts of the table place `node` (`incomplete_removal`; D-1650, questions 322, 367, 368 and 412): for every committed row condition, what
        the figures hold now and where to act, and the ids that look like a removed one at this place. The conditions are those of all committed steps, whatever table is shown, so the note does
        not vanish when the view changes. The check of the figures is kept while the steps, the recipe and the data are the same, so that the walk and the reads are not repeated at every draw of
        the panel. A table that cannot be read is said as not checked (and the check is then not kept, so that it is read again); what else the readers raise, the right panel (`audit_stack`)
        tells."""
        nodes = _committed_place_nodes()
        if not nodes:
            return incomplete_removal.Note(())
        raw = active_cfg().raw_config
        keys = _data_analysis_recipe_keys()
        graph = _open_graph()
        ids = entity_id_columns(raw)
        memo_key = (_open_recipe_id(), keys.data_batch_hash, keys.data_analysis_recipe_sha256, nodes_signature(nodes))
        conditions = _incomplete_memo.get(memo_key)
        if conditions is None:
            written = {}
            for n in nodes:        # where the step is written, and for a step for one plot also the shared place it started from: the walk runs from each that it can
                written.setdefault(str(n.get("id")), []).extend(p for p in dict.fromkeys((effective_place(graph, n), n.get("place") or "")) if p)

            def place_table(place):
                audited_here = _audited_place_lf(place)
                return audited_here if audited_here is not None else _original_place_lf(place)

            def figure_table(plot_id):
                audited_here = _the_place_audit().plot_lazy(_open_recipe_id(), plot_id, nodes, _recipe_plans(), _tell_inputs_changed)
                return audited_here if audited_here is not None else _original_place_lf(f"P:{plot_id}")

            conditions = incomplete_removal.check_conditions(graph, _recipe_plans(), nodes, lambda gid: written.get(gid, []), figure_table, place_table, ids, faults=TOLD_BY_THE_TABLE)
            if incomplete_removal.storable(conditions):        # an answer from a read fault is read again at the next draw
                if len(_incomplete_memo) >= 8:
                    _incomplete_memo.clear()
                _incomplete_memo[memo_key] = conditions
        audited = _audited_place_lf(node) if node else None      # `node` is "" while a figure is shown: there is no table to compare the ids of
        found = incomplete_removal.lookalikes_remaining(_original_place_lf(node), audited, ids) if audited is not None else None

        def figure_name(plot_id):      # the plot's shown name, as "Path of the data" writes it
            lineage, _ = _lineage_calc()
            node_id = f"P:{plot_id}"
            if lineage is not None and any(n.id == node_id for n in lineage.nodes):
                return lineage.node(node_id).shown
            return plot_id

        return incomplete_removal.note_of(conditions, found, figure_name, _place_name, here, entity=entity_words(raw).short())

    def _place_of_choice(spec: dict | None, view: str) -> str | None:
        """The graph node the data choice `view` of Exploration stands for (`place_path.resolve`): with a plot open the path of the plot decides, with a table picked the places of that table.
        None for the Source view and for a stale choice (a place another recipe had): never another place picked for the user."""
        if view == "SRC" or not recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe()):
            return None        # no recipe is chosen (zero usable recipes): there is no place to name
        picked = _picked_table()
        try:
            return place_path.resolve(_open_graph(), None if picked else _open_plot_id(), picked or _spec_table(spec), view)
        except Exception as exc:      # a recipe that cannot be opened has no place; the gate, the data status or the session panel says why (`app/modules/recipe_open.py`); any other fault is told
            _reader_fault(exc, "_place_of_choice", "the place that the data choice shows is not known")
            return None

    def _original_place_lf(node: str, keys=None):
        """The table of the place `node` as the recipe builds it, with no audit step: by the kind of the node, the orchestrator's reader of Tier 1, a named T2, a named T3 or the table a plot
        reads (`P:`: the table of the place its `from:` names, D-1425). One reader for every place (D-1466)."""
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()
        keys = keys or _data_analysis_recipe_keys()
        anchors = bootloader.get_app_folder("tables")
        recipe_id = _open_recipe_id()
        place = _open_graph().node(node)
        if place.kind == "T1":
            return orchestrator.materialize_tier1(
                data_analysis_recipe_id=recipe_id, collection_id=place.name, output_path=tier1_path_for(anchors, recipe_id, place.name),
                keys=keys, on_inputs_changed=_tell_inputs_changed)
        if place.kind == "T2":
            return orchestrator.materialize_tier2(
                data_analysis_recipe_id=recipe_id, place_id=place.name, tier1_path=tier1_path_for(anchors, recipe_id, place.table),
                keys=keys, on_inputs_changed=_tell_inputs_changed)
        if place.kind in ("T3", "PS"):
            return orchestrator.materialize_tier3(
                data_analysis_recipe_id=recipe_id, place_id=place.name, anchors_dir=anchors, keys=keys, on_inputs_changed=_tell_inputs_changed)
        if place.kind == "P":
            return orchestrator.materialize_plot_table(
                data_analysis_recipe_id=recipe_id, plot_id=place.name, anchors_dir=anchors, keys=keys, on_inputs_changed=_tell_inputs_changed)
        raise RuntimeError(f"The place {node} holds no table.")

    def _badge_words(choice: str, node: str | None) -> tuple[str, str]:
        """(equals, place_text) of `view_badge` for the data choice `choice` showing the place `node`: for a T3 that equals the place a plot reads, the words of that place (`T3 = T1`,
        `T3 = T2: <ui_label>`); for a named T2 or named T3, its words (`T2: <ui_label>`); nothing for T1 and Source."""
        if not node:
            return "", ""
        try:
            words = place_path.place_text(_open_graph(), active_cfg().raw_config, node)
            kind = _open_graph().node(node).kind
        except Exception as exc:
            _reader_fault(exc, "_badge_words", "the words of the place are missing in the badge of the table")
            return "", ""
        if choice == "T3" and kind not in ("T3", "PS"):
            return words, ""
        return "", (words if kind in ("T2", "T3", "PS") else "")

    def _audit_view_state(spec: dict | None, view: str) -> bool | None:
        """For the badge: in Audit mode on a place, True when the view shows the audited table and False when it shows the original (no audit step changes it); None for the Source view, in
        Exploration, or when the table cannot be built (the table's place shows why)."""
        if view == "SRC" or not _in_audit():
            return None
        try:
            shown = _audit_viewed_safe()
            if shown is None or shown.nothing_chosen or shown.data_place is None:
                return None
            return _audited_place_lf(shown.data_place) is not None
        except Exception as exc:
            _reader_fault(exc, "_audit_view_state", "the badge does not say whether the table is audited", TOLD_BY_THE_TABLE)
            return None

    def _plot_table_changed(plot_id: str) -> bool | None:
        """Whether the audit steps (at any tier) changed the CONTENT of the table of `plot_id` (a step that removes nothing moves a key and no row, ADR-101 point 6);
        None when it cannot be told (the run fails: the plot itself shows why)."""
        nodes = _committed_place_nodes()
        if not nodes:
            return None
        try:
            return plot_id in _the_place_audit().affected_plots(_open_recipe_id(), nodes, _recipe_plans())
        except Exception as exc:
            _reader_fault(exc, "_plot_table_changed", "the page does not say whether the audit steps changed the table of a plot", TOLD_BY_THE_TABLE)
            return None

    # ── The shown item of Audit mode (slice 3a of the new Audit flow; D-0653, D-0654, D-0655, D-0657) ────────────────────────────────
    # Choosing a place in "Path of the data" only stages it. "Show" makes a place the SHOWN ITEM: the data preview, its title, its badge, the column chooser, the
    # filter form and the band read the table of the shown item, through `audit_place_view` (the one reader). None = nothing shown yet: the preview shows the table the open
    # plot reads (her answer 1, a). Written only by effects (`_forget_shown_item`, `_tab_shows_its_plot`, `_open_audit_mode_after_restore`) and by the handler of the Show
    # button (`lineage_handlers`); never inside a render (R1). Not saved in the session (D-0302).
    shown_item = reactive.Value(None)
    # The trial of a step (FLOW-1; `app/handlers/trial_handlers.py`, `app/modules/audit_try.py`): None, or the `TrialRecord` of the step being tried. The readers below depend on it, so what is
    # shown follows it. It is held here and nowhere else: the session file, the export and the audit folder never read it (D-0302, D-0327). The trial's tables are in the trial's own folder.
    trial_state = reactive.Value(None)
    _trial_left_original = reactive.Value(False)      # Compare beside a trial shows the original on the left instead of "before this step" (D-0671)
    _trial_holder: list = []

    def _the_trial() -> PlaceTrial:
        """The `PlaceTrial` of this browser session (made on first use): its folder is `<user data>/audit_trial/<token>`, a sibling of the audit folder and never inside it."""
        if not _trial_holder:
            _trial_holder.append(PlaceTrial(orchestrator, _the_place_audit(), bootloader.get_app_folder("audit_trial")))
        return _trial_holder[0]

    def _trial_place_reader(node: str):
        """The lazy table of the place `node` with the step being tried, or None (no trial, or the tried step does not change this place). Depends on `trial_state`."""
        return _the_trial().trial_place(node) if trial_state.get() is not None else None

    def _trial_plot_reader(plot_id: str):
        """The table a plot reads, with the step being tried, or None. Depends on `trial_state`."""
        return _the_trial().trial_plot(plot_id) if trial_state.get() is not None else None

    def _trial_reaches(plot_id: str | None) -> bool:
        """True when a trial exists and the step being tried changes the table this plot reads (what the plot shows is then the trial)."""
        return bool(plot_id) and _trial_plot_reader(plot_id) is not None
    # The plot that stays above while a table of its lineage is shown (D-1423): the plot last shown, kept while the tables shown lie in its lineage, forgotten when a table outside it is shown or
    # Audit mode is left. Written only by `_track_held_plot` (R1); the plot area reads it.
    shown_rows = reactive.Value(None)      # "Show these rows": the rows the data preview shows instead of its table (`plot_rows_handlers.ShownRows`)
    figures_of_plots: dict = {}
    _removal_offer: dict = {}      # "of" -> offer(plot id, line index), registered with the button (`plot_rows_handlers.define_prepare_removal_server`)
    held_plot = reactive.Value(None)
    # The number of audit steps of a restored session, told by the band until the user shows something or leaves Audit mode (PROVISIONAL words).
    restored_steps = reactive.Value(0)

    @reactive.Calc
    def _lineage_calc():
        """The lineage of the open recipe (`utils.lineage_data.lineage_of`), or (None, the plain reason). Follows the recipe and the data; never reads the choice, the shown item or the
        audit steps. One calc for the panel "Path of the data" and for the reader of the shown item."""
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()
        raw = _audited_raw(active_cfg().raw_config)
        try:
            return lineage_of(raw, _recipe_plans()), ""
        except PlanComposerBug:
            return None, "The engine's plan of the recipe could not be made (it was reported)."
        except (RecipeGraphError, KeyError, TypeError, ValueError) as exc:
            return None, f"The recipe cannot be drawn as a lineage: {exc}"

    def _audit_default_plot(graph) -> str | None:
        """The plot of Audit mode when nothing is shown: the plot that was open in Exploration (its tab) when the recipe has it, else the first plot of the recipe (what HOME does with no
        tab open), else None. Reads the tab of Exploration, never the open plot (which in Audit mode follows the shown item: that would be a circle)."""
        subtab = _exploration_subtab.get()
        plot = subtab.removeprefix("subtab_") if subtab else None
        if plot and graph.has_node(f"P:{plot}"):
            return plot
        plots = graph.plots()
        return plots[0] if plots else None

    def _audit_viewed() -> Viewed:
        """What is on screen in Audit mode (`audit_place_view.viewed`): the shown item, or with none the table the default plot reads. Raises what the graph load raises.
        The OPEN plot of the reader is the plot shown (slice 3b: there are no plot tabs in Audit mode); while a table is shown no plot is open."""
        graph = _open_graph()
        default_plot = _audit_default_plot(graph)
        lineage, problem = _lineage_calc()
        place = shown_item.get()
        if lineage is None:
            # the lineage cannot be drawn: the panel says why; the preview keeps the table the default plot reads, as before this slice
            if default_plot is None:
                raise RuntimeError(problem)
            return Viewed(AUDIT, "T3", graph.plot_table(default_plot), f"P:{default_plot}", default_plot, default_plot, True, True, data_place=graph.plot_from(default_plot), choice="T3")
        candidate = default_plot
        if place and graph.has_node(place):
            node = graph.node(place)
            candidate = node.name if node.kind == "P" else None
        found = viewed_item(AUDIT, "T3", None, candidate, [place] if place else [], graph, lineage)
        if place and found.refused:
            # a place that is not valid (a stale id after a change of recipe): the default, never another place picked for the user
            found = viewed_item(AUDIT, "T3", None, default_plot, [], graph, lineage)
        return found

    def _audit_viewed_safe() -> Viewed | None:
        """`_audit_viewed`, or None when the recipe cannot be read (the table's place says why): for the readers that only need to know the tier or the place."""
        try:
            return _audit_viewed()
        except SilentException:
            raise
        except Exception as exc:
            _reader_fault(exc, "_audit_viewed_safe", "the table shown in Audit mode is not known to the page", TOLD_BY_THE_TABLE)
            return None

    def _audit_readers(with_trial: bool = False) -> Readers:
        """The reads `audit_place_view.table_for` is handed: the orchestrator's original tables and the audit copy's tables (the same ones the export writes). `with_trial=True`: and the trial's
        tables where the step being tried changes them (the data preview, the band, the badge; never the filter form, the dialog or the column chooser: a condition is built on the table as it is
        before the step)."""
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()
        recipe_id = _open_recipe_id()
        keys = _data_analysis_recipe_keys()
        anchors = bootloader.get_app_folder("tables")
        nodes = _committed_place_nodes()
        plans = _recipe_plans() if nodes else None
        audit = _the_place_audit()
        return Readers(
            source=lambda t: orchestrator.read_source(recipe_id, t),
            place=lambda node: _original_place_lf(node, keys),
            audited_place=lambda node: audit.place_lazy(recipe_id, node, nodes, plans, _tell_inputs_changed),
            audited_plot=lambda plot: audit.plot_lazy(recipe_id, plot, nodes, plans, _tell_inputs_changed),
            committed_steps=len(nodes),
            trial_place=_trial_place_reader if with_trial else None)

    def _audit_shown_table(with_trial: bool = False):
        """The ONE read of the table shown in Audit mode: (lazy table or None, its facts, the `Viewed`). The table is the audited one where a committed audit step changes it, the original
        otherwise (D-0622); the facts say which. With `with_trial` and a trial that changes it, the trial's table (state "trial"). Raises what the readers raise (an audit step that cannot run,
        a table that cannot be built): the callers show it in the table's place."""
        shown = _audit_viewed()
        lf, facts = table_for(shown, _audit_readers(with_trial))
        return lf, facts, shown

    def _effective_view() -> str:
        """The data choice as the readers of the preview understand it: in Exploration the choice of "Table to view"; in Audit mode the tier of the item shown (the choice is hidden)."""
        if _in_audit():
            shown = _audit_viewed_safe()
            if shown is not None and shown.tier == "Source":
                return "SRC"
            return ("T3" if shown.tier == "PS" else shown.tier) if shown is not None and shown.tier in ("T1", "T2", "T3", "PS") else "T3"
        return _exploration_view()

    # a handle with the one method the filter handlers call on the data choice
    _view_for_handlers = SimpleNamespace(get=_effective_view)

    def _audit_write_ok() -> bool:
        """True when an audit step may be written from the screen as it is: what is shown draws the data of a place where a step can be written (the figure of the plot open draws the place its
        `from:` names, and the step is written at that place; a table or a named place shown is itself the place). A source file is not a place. PROVISIONAL (slice 3a)."""
        shown = _audit_viewed_safe()
        return bool(shown is not None and not shown.nothing_chosen and shown.data_place is not None and shown.tier != "Source")

    def _effective_shown_place() -> str | None:
        """The place shown in Audit mode (the default open plot's node included): what the lineage marks as shown; None when nothing can be shown."""
        shown = _audit_viewed_safe()
        return shown.place if shown is not None and not shown.nothing_chosen else None

    def _shown_name(shown: Viewed) -> str:
        """The name of the item shown, as the lineage panel writes it (`lineage_layout.line_text`)."""
        if shown.tier == "Source":
            return source_name(shown.table or "")      # a source file opened read-only (D-0842)
        lineage, _ = _lineage_calc()
        if lineage is not None and shown.place and any(n.id == shown.place for n in lineage.nodes):
            return line_text(lineage.node(shown.place))
        return shown.table or ""

    def _place_name(node_id: str) -> str:
        """The name of a place in a message: HOME's form (`utils.place_names`, D-1766). A plot or a source file (not a place) as the lineage panel writes it; the id itself when neither is known."""
        if node_id.partition(":")[0] in recipe_tiers.PLACE_KINDS:
            return _place_words_of(node_id) or node_id
        lineage, _ = _lineage_calc()
        if lineage is not None and any(n.id == node_id for n in lineage.nodes):
            return line_text(lineage.node(node_id))
        return node_id

    def _table_at_place(place: str):
        """The table present at `place` in the AUDITED state (the applied steps, no trial), or None when it cannot be told. Raises what the table raises."""
        lineage, _ = _lineage_calc()
        if lineage is None:
            return None
        lf, _facts = table_for(viewed_item(AUDIT, "T3", None, None, [place], _open_graph(), lineage), _audit_readers())
        return lf

    def _columns_at_place(place: str):
        """The names and types of the table present at `place` in the AUDITED state (the applied steps, no trial): what a condition must fit for a step to be written there. None when it cannot be
        read (the lineage's plan then decides, `audit_place_view.condition_fits`)."""
        try:
            lf = _table_at_place(place)
            if lf is None:
                return None
            schema = lf.collect_schema()
            return [(name, str(schema[name])) for name in schema.names()]
        except SilentException:
            raise
        except Exception as exc:
            _reader_fault(exc, "_columns_at_place", "the columns of a place are not listed", TOLD_BY_THE_TABLE)
            return None

    def _shown_columns(lf) -> list:
        """The names and types of the table shown, for the key of the view (a column drop changes them, so a condition built before it is cleared). A table that cannot be read gives a
        fixed pair so that the key keeps its shape."""
        if lf is None:
            return [("?", "none")]
        try:
            schema = lf.collect_schema()
            return [(name, str(schema[name])) for name in schema.names()]
        except Exception as exc:
            _reader_fault(exc, "_shown_columns", "the columns of the table shown are not part of the view key", TOLD_BY_THE_TABLE)
            return [("?", "error")]

    def _resolve_active_lf(spec: dict | None, tier: str | None = None, original: bool = False, with_trial: bool = False):
        """Return a LazyFrame for the table the data choice names, for the plot of `spec` (or tier1_anchor).

        In Audit mode the T3 table is the AUDITED one when an audit step is written at the plot's own tier 3 or at a place upstream of it (`_audited_t3_lf`: the table of the audit
        copy, the same for the plot, the table, the dialog and the export); `original=True` asks for the plot's own table whatever the mode (the "Original" pane of Compare).

        "SRC" is one source table as read from its file (`_read_source_lf`). "T1" is the plot's table after tier 1. "T2" reads the assembly's
        stored Tier 2 parquet (issue #10; equal to T1 when the table has no tier2 steps). "T3" reads the table the plot reads
        (`materialize_tier3`: that Tier 2 plus the plot's own `tier3` steps of the recipe; the same table when the plot has none): the
        table the plot shows. The audit steps of Audit mode (filters, drops, at any tier) are in the audit copy's table, not applied on top by the callers.

        `tier` defaults to the data choice (`data_view`). Plot handlers and the audit write pass "T3" explicitly: a plot is drawn from the
        table it reads, in Exploration as in Audit mode (D-0310, D-0019), and audit steps are written at the table the plot reads.

        In Audit mode, with no `tier` asked (the data preview, the column chooser, the filter form), the table is the one of the item SHOWN (slice 3a, D-0655): `_audit_shown_table`,
        through `audit_place_view`, whatever `spec` the caller passes (the open plot's). The data choice is hidden in Audit mode.
        """
        if tier is None and not original and _in_audit():
            lf, facts, _shown = _audit_shown_table(with_trial)
            if lf is None:
                raise RuntimeError(facts.why_original)
            return lf
        chosen = tier or _exploration_view()
        if chosen == "SRC":
            return _read_source_lf(spec)
        table = _spec_table(spec)
        if not table:
            return _resolve_t1_lf(spec)
        plot_id = _plot_id_of(spec)
        if chosen == "T3" and plot_id is not None:
            # the table a plot reads: the table of the place its `from:` names (D-1425); audit steps are written at that place (D-1466)
            node = f"P:{plot_id}"
        else:
            node = place_path.resolve(_open_graph(), plot_id, table, chosen)
            if node is None:
                raise RuntimeError(f"The choice '{chosen}' is not a place of the open data analysis recipe, so the table it shows cannot be built.")
        if not original and _in_audit():
            if with_trial:
                tried = _trial_plot_reader(plot_id) if node.startswith("P:") else _trial_place_reader(node)
                if tried is not None:
                    return tried          # the step being tried changes this table (FLOW-1): the figure shows the trial
            audited = _audited_t3_lf(plot_id) if node.startswith("P:") else _audited_place_lf(node)
            if audited is not None:
                return audited
        return _original_place_lf(node)

    def _colours_of(plot_id: str, spec: dict):
        """What reads the original table of the plot when the figure to draw in Audit mode is another one (audit steps or a trial change its table),
        else None. The factory reads from it the colour of each category, so that the audited figure keeps the colours of the original (item 690);
        an original that cannot be read leaves the figure drawn, with a warning."""
        if not (_trial_reaches(plot_id) or _plot_table_changed(plot_id)):
            return None
        return lambda: _resolve_active_lf(spec, tier="T3", original=True)

    def _identity_of_place(node: str, keys):
        """`stored_table_identity` of the place `node` (`P:` is the place its `from:` names): the table, the Tier 1 file and, for a named T2 or named T3, its own file and footer key.
        The place read is the view name of the identity, not the data choice that led to it: the same table read through two choices has ONE identity (B1: the form is not mounted again)."""
        graph = _open_graph()
        if node.startswith("P:"):
            node = graph.plot_from(node.removeprefix("P:"))
        place = graph.node(node)
        anchors = bootloader.get_app_folder("tables")
        recipe_id = _open_recipe_id()
        tier1 = tier1_path_for(anchors, recipe_id, place.table)
        own, meta = None, None
        if place.kind == "T2":
            own, meta = tier2_path_for(tier1, place.name), TIER2_KEY_META
        elif place.kind in ("T3", "PS"):
            own, meta = tier3_path_for(anchors, recipe_id, place.table, place.name), TIER3_KEY_META
        return stored_table_identity(place.table, recipe_id, node, tier1, _unstored_builds[0], own, meta)

    def _dialog_table_identity(spec: dict | None, tier: str):
        """Which table `_resolve_active_lf(spec, tier)` reads, for the filter form: the stored table (`stored_table_identity`), or for the
        Source choice the source table (`source_table_identity`); None when the plot names no table (the table then comes from the app's
        open anchor, which no key of this view describes)."""
        if _in_audit():
            # Audit mode (slice 3a): the table is the one SHOWN, not the open plot's; the audit steps that change it are part of what identifies it
            shown = _audit_viewed_safe()
            if shown is None or shown.nothing_chosen or not shown.data_place:
                return None
            base = _identity_of_place(shown.data_place, _data_analysis_recipe_keys())
            return None if base is None else (base, shown.place, repr(nodes_signature(_committed_place_nodes())))
        # Nothing is asked of the recipe or the keys until there is a plot to identify: with no plot (zero usable recipes) there is no table, so no
        # identity and no log line (found in review: the recipe id used to be read first, and with zero recipes that raised).
        plot_id = _plot_id_of(spec)
        table = _spec_table(spec)
        if (tier == "SRC" and plot_id is None and _picked_table() is None) or (tier != "SRC" and not table):
            return None
        data_analysis_recipe_id = _open_recipe_id()
        keys = _data_analysis_recipe_keys()
        if tier == "SRC":
            src = _effective_source_table(plot_id)
            return None if src is None else source_table_identity(data_analysis_recipe_id, src, keys.data_analysis_recipe_sha256, keys.data_batch_hash)
        node = f"P:{plot_id}" if tier == "T3" and plot_id is not None else place_path.resolve(_open_graph(), plot_id, table, tier)
        return None if node is None else _identity_of_place(node, keys)

    def _spec_discrete_axes(spec: dict | None) -> tuple[set[str], set[str]]:
        """
        Return (discrete_x_cols, discrete_y_cols) — columns declared as discrete
        by scale_x_discrete / scale_y_discrete layers in the plot spec.
        Used by the filter builder to choose widget type for numeric columns.
        """
        if spec is None:
            return set(), set()
        mapping = spec.get("mapping", {})
        x_col = mapping.get("x")
        y_col = mapping.get("y")
        layers = spec.get("layers", [])
        layer_names = {l.get("name", "") for l in layers}
        disc_x = {x_col} if x_col and "plotnine_scale_x_discrete" in layer_names else set()
        disc_y = {y_col} if y_col and "plotnine_scale_y_discrete" in layer_names else set()
        return disc_x, disc_y

    def _refuses_changed(words: str = changed_elsewhere.CHANGED_WORDS) -> bool:
        """Item 665: True when the session was changed somewhere else since this page loaded it (the question is put on the page): the caller writes and gives out nothing."""
        with reactive.isolate():
            session_id = (home_state.get() or {}).get("session_id") or "" if home_state is not None else ""
        return changed_elsewhere.refuse_if_changed(session_manager, session_id, words)

    def _save_pins_of_session(state: dict) -> "str | None":
        """D-1337 (Eve's answer to question 224): a Reshuffle or the removal of a pin saves the session, so that the newest save holds the pins and an export made after it
        is not refused by the steps check (ES-2, C4). Repeated clicks do not pile up saved versions: the save replaces the newest save when that one was a Reshuffle's too
        (`write_t3_ghost(from_reshuffle=True)`), so the last arrangement and its seed stay saved. Only where a session exists and saving is on (ghost_save; off in qa: then no save exists and the export builds its session part
        at export instead). A failed save is told, never silent (D-0050)."""
        if not state.get("session_id"):
            return None
        warning = _save_session_after_step(state, from_reshuffle=True)
        if warning:
            _notify(warning, type="warning", duration=12)
        return warning

    def _pin_seed(p_id: str, subtab: str, seed, drawn_for) -> None:
        """Pin (`seed`) or take away (None) the seed of a plot: an audit step, so its line is written in the audit log FIRST (item 577); with no line nothing changes and the app waits for it."""
        with reactive.isolate():
            try:
                now = _drawn_for()
            except NoRecipeChosen:
                now = None
            if now != drawn_for:
                _notify("The recipe or the session changed, so the seed of the plot was not changed.", type="warning", duration=8)      # PROVISIONAL words
                return
            away = folder_away_of(bootloader.get_location("user_data"), home_state.get()) if bootloader is not None else None
            if away:      # item 577: the app waits for the folder and asks; the seed is not changed
                _notify(away, type="warning", duration=10)
                log_wait.ask(away, lambda: _pin_seed(p_id, subtab, seed, drawn_for))
                return
            if _refuses_changed():      # item 665: before the line of the log is written
                return
            hs = home_state.get()
            overrides = dict(hs.get("plot_overrides", {}))
            before = overrides.get(subtab) or {}
            if (seed is None) == ("random_state" not in before):
                return                                              # pinned or unpinned already
            the_seed = before["random_state"] if seed is None else seed
            node = {"id": f"seed:{p_id}:{the_seed}", "node_type": SEED_STEP, "params": {"random_state": the_seed}, "place": f"P:{p_id}", "applied_at": now_iso(), "reason": ""}
            logged = None
            if bootloader is not None:
                about = dict(place_words=f"the plot {p_id}", initials=audit_initials.get() if audit_initials is not None else "")
                if seed is None:
                    logged = record_removed(bootloader.get_location("user_data"), hs, _open_recipe_id(), [node], place_words=lambda n: about["place_words"], initials=about["initials"],
                                            now_in_force=())
                else:
                    logged = record_added(bootloader.get_location("user_data"), hs, _open_recipe_id(), [node], what_words=lambda n: f"the seed of the random arrangement is pinned to {the_seed}",
                                          removed_ids={"column": None, "ids": None, "distinct": None, "why": "a seed removes no rows"}, **about)
                if not logged.written:
                    _notify(logged.message, type="warning", duration=10)
                    log_wait.ask(logged.message, lambda: _pin_seed(p_id, subtab, seed, drawn_for), damaged=logged.damaged)
                    return
            plot_overrides = {k: v for k, v in before.items() if k != "random_state"}
            if seed is not None:
                plot_overrides["random_state"] = seed
            if plot_overrides:
                overrides[subtab] = plot_overrides
            else:
                overrides.pop(subtab, None)
            new_state = {**hs, "plot_overrides": overrides}
            warning = _save_pins_of_session(new_state)      # before the page changes: a refused save leaves nothing to undo
            if isinstance(warning, SaveRefused):            # item 665
                if logged is not None:
                    said = record_not_done(bootloader.get_location("user_data"), hs, _open_recipe_id(), [node], place_words=lambda n: f"the plot {p_id}", initials=about["initials"],
                                           not_done=NOT_ADDED if seed is not None else NOT_REMOVED, why=str(warning), shown=_shown_text)
                    if not said.written:
                        _notify(f"{said.message} The log holds a line for a seed change that was NOT made.", type="error", duration=None)
                _refuses_changed()
                return
            home_state.set(new_state)
            if logged is not None and logged.message:
                _notify(logged.message, type="warning", duration=10)

    def _drawn_for() -> list:
        """The recipe and session a button of a plot cell is drawn for. It travels with the click (RESHUFFLE-AFTER-RECIPE-SWITCH): the click is judged against what is open when
        it is processed, and the two can differ when the recipe was changed just before."""
        return [_open_recipe_id(), (home_state.get() if home_state is not None else {}).get("session_id") or ""]

    def _click_script(input_id: str) -> str:
        return f"Shiny.setInputValue({json.dumps(input_id)}, {json.dumps(_drawn_for())}, {{priority: 'event'}})"

    def _click_is_for_what_is_open(clicked, p_id: str, not_done: str) -> bool:
        """True when the recipe and session of the click are the ones open now; else one line says that nothing was written."""
        try:
            now = _drawn_for()
        except NoRecipeChosen:
            now = None
        if now is not None and list(clicked) == now and _steps_recipe["id"] in (None, now[0]):
            return True
        _notify(f"{not_done} was not done for the plot '{p_id}': the recipe or session changed while your click was on its way. Nothing was changed. "
                f"Click again on the plot shown now.", type="warning", duration=12)      # PROVISIONAL words
        return False

    def _lines_of(raw: dict, p_id: str, built, figure) -> tuple:
        """The lines about a figure that come with its drawing, as (their sentences, the lines about rows not drawn among them, which hold their rows): the rows it does not draw
        (the function of the export), then the warnings of the draw (grey groups, colours).
        A figure whose table has no row has the sentence that says so instead (question 117 A): none when it cannot be drawn at all, since it then holds the sentence itself."""
        try:
            empty = has_no_row(figure)
        except Exception:      # noqa: BLE001 - a line about the figure never costs the figure; `plot_lines` then says that the rows could not be counted
            empty = False
        rows: list = []
        if empty:
            said = ()
            if can_be_drawn(built.plot, p_id):
                said = (no_row_line(built.why_no_row() if built.why_no_row is not None else "").text,)
        else:
            rows = plot_lines(figure, lambda columns: place_origins(raw, _open_graph(), _recipe_plans, _open_graph().plot_from(p_id))(columns))
            said = tuple(line.text for line in rows)
        return said + tuple(figure_sentence(warning.problem) for warning in plot_warnings(figure)), tuple(rows)

    def _audit_line_of(p_id: str) -> str | None:
        """The line about the audit steps of the figure `p_id` (`figure_notes.figure_audit_line`, the line of the report)."""
        if not _plot_and_steps_are_open(p_id):
            return None
        try:
            raw = active_cfg().raw_config
            state = home_state.get() if home_state is not None else {}
            nodes = _committed_place_nodes()
            reaching = nodes_reaching_plot(_open_graph(), nodes, p_id)
            entry = plot_entry_of(raw, p_id)
            seeds = export_seed_plan({p_id: entry}, state, default=viz_factory.default_random_state, recipe_default=(raw.get("plot_defaults") or {}).get("random_state"))
            pins = len(seed_pin_steps(seeds).get(p_id, []))
            every = None
            if any(node.get("node_type") in ROW_STEP_TYPES for node in reaching):
                every = _removal_both([], [n for n in nodes if not n.get(SET_ASIDE)])[1]
            return figure_audit_line(p_id, [node.get("node_type") for node in reaching], pins, every, entity_words(raw).short())
        except SilentException:
            raise
        except Exception as exc:      # noqa: BLE001 - a line about the figure never costs the figure
            _reader_fault(exc, "_audit_line_of", "the line about the audit steps of a figure is not given", TOLD_BY_THE_TABLE)      # it reads tables: the figure says their failure
            return "The app could not count the audit steps that change this figure."

    def _picture_of(built, raw: dict, p_id: str) -> Picture:
        """What HOME shows for a `_Built`: the plot that explains its own draw errors, with its lines, or the figure that says why there is none."""
        if built is None:
            return Picture(None)
        if built.plot is None:
            return Picture(error_figure(*built.failed))
        # VIZ-STANDARD-1 V7: plotnine draws after the handler returns; `show_draw_errors` draws the one-form message in the place of the plot and
        # reports it to the alerts panel. The plot itself is drawn once, by Shiny. The lines are asked before it is drawn: a drawn plot cannot always be counted.
        try:
            figure = show_draw_errors(built.plot, on_error=built.on_error, on_warning=_report_plot_warning, why_no_row=built.why_no_row)
            lines, not_drawn = _lines_of(raw, p_id, built, figure)
            return Picture(figure, built.spec, lines, not_drawn)
        except Exception as e:      # noqa: BLE001 - told: `on_error` is the report of this plot (the alerts panel), and the figure says why
            built.on_error(e)
            return Picture(error_figure("Render error", plot_error_line(raw, p_id, e)))


    def _make_group_plot_handler(p_id: str):
        """Factory: the outputs plot_group_{p_id} (the figure) and plot_facts_{p_id} (the lines under it), built from one figure."""
        this_subtab = f"subtab_{p_id}"

        @reactive.Calc
        def _built_plot():
            """The figure before it is drawn (`_Built`), or None for a plot the recipe no longer names."""
            cfg = active_cfg()
            groups = cfg.raw_config.get("analysis_groups", {})
            # Find the spec for this p_id across all groups
            spec = None
            for _gid, gspec in groups.items():
                plot_entry = gspec.get("plots", {}).get(p_id)
                if plot_entry is not None:
                    spec = plot_entry
                    break
            # Fall back to top-level plots if not found in any group
            if spec is None:
                top_plot = cfg.raw_config.get("plots", {}).get(p_id)
                if top_plot is not None:
                    spec = top_plot
            if spec is None:
                return None

            # Build synthetic data analysis recipe so viz_factory.render can be used.
            # Phase 21-F-2: Inject committed filters into plot spec.
            # _apply_filter_rows handles coercion and eq/ne→in/not_in promotion for lists.
            # Here we just strip the 'dtype' key before passing to VizFactory
            # (VizFactory filter dicts don't need it).
            # Phase 22-J: per-plot T3 stack — query by this plot's subtab id,
            # not by the active subtab (this plot may not be the active one
            # when its render runs in re-renders). `this_subtab` comes from the
            # enclosing factory scope (shared with _effective_random_state above).
            # Slice B (D-0019, D-0180, D-0311): in Exploration there is ONE plot, the Result, drawn from the plot's own table
            # (T3 of the recipe) with no exploration filter and no audited step on it: preview filters (Apply) change the data
            # TABLE of the view shown and never a plot. In Audit mode the plot is the audited plot: the same table plus the plot's
            # audited steps (Apply-gated); Compare's left pane never carries them (its own handler).
            # GUARDED by test_home_view_choices.py::test_an_exploration_filter_changes_the_table_of_the_view_shown_and_never_the_plot (headless, mutation V1) and test_shiny_smoke.py::TestPreviewFiltersOnReferenceViews.
            in_audit_plot = _in_audit()
            # PLOT-TABLE-ORDER-1: the plot gets its data from the same frame as the table of the audited T3 view: the table of the audit
            # copy (`_resolve_active_lf`), in which the audit steps of every tier run in one order (tier 1, tier 2, tier 3; inside a tier the order written).
            # Nothing is handed to the factory's `filters` key (that key is for what a recipe's plot spec writes), so the audited steps are
            # applied once, in one order, and a step that cannot run is an error, never a skip.
            # the recipe the plot engine draws from: the same call as the opening's proof of drawing (`utils.plot_render_recipe`)
            synthetic_data_analysis_recipe = plot_render_recipe(cfg.raw_config, p_id, spec)

            try:
                lf = _resolve_active_lf(spec, tier="T3", with_trial=True)   # the table the plot reads (in Audit mode the audit copy's, or the trial's where the step being tried changes it), in every data choice (D-0310)
            except AUDIT_ERRORS as e:
                # a step that cannot run is shown in the plot's place and in the Alerts panel, never skipped (D-0102)
                _report_plot_exception(e, "T3Audit", f"audit steps of plot '{p_id}'")
                return _Built(failed=("Audit step error", readable_error(e)))
            except Exception as e:
                # ADR-094: data materialization (ingestion/assembly) failures get the same
                # session_processing_issues capture the VizFactory render path already has
                # (below) — same deferred-write pattern (R1-safe), same "Processing Issues"
                # panel (audit_stack.py:processing_issues_ui). capture_entry() reads the real
                # PipelineError the library already built (errors.py's pipeline_error= carry
                # kwarg, PIPELINE-ERROR-WIRE-2) when the exception has one; falls back to the
                # exception's own message otherwise — same as before this change.
                _report_plot_exception(e, "DataOrchestrator", f"materialize(plot_id='{p_id}')")
                return _Built(failed=("Data error", readable_error(e)))

            # VIZFAC-T3-OVERRIDE-1: Extract the per-plot override from home_state (the Reshuffle pin; the render reads nothing else of it, D-1304). D-0341: only the audited plot of
            # Audit mode carries it; the Exploration plot is the recipe's plot and equals the "Original" pane of Compare, whatever is stored.
            _t3_overrides = (
                (home_state.get() if home_state is not None else {})
                .get("plot_overrides", {})
                .get(this_subtab)
            ) if in_audit_plot else None

            # SEED-HOLDS-1 (ADR-104): HOME draws no seed. A layer that writes a number keeps it, a layer that
            # writes none uses the factory's seed (0), an audit pin (Reshuffle) is in `_t3_overrides` and beats both:
            # the same seeds as the comparison reference pane, the gallery, Blueprint and the export.

            def _report_draw_error(e):
                reason, scope = _empty_table_of() if isinstance(e, NoRowToDraw) else ("", None)
                _report_plot_exception(e, "VizFactory", f"render(plot_id='{p_id}')", reason, scope)

            _original = _colours_of(p_id, spec) if in_audit_plot else None

            # read now: the figure is drawn after this function has returned
            _nodes = _committed_place_nodes() if in_audit_plot else []
            _why = (_open_recipe_id(), _recipe_plans() if _nodes else None, _trial_reaches(p_id)) if in_audit_plot else None

            def _why_no_row():
                if _why is None:
                    return ""
                recipe_id, plans, tried = _why
                return why_no_row(orchestrator, recipe_id, bootloader.get_app_folder("tables"), cfg.raw_config, p_id, _nodes, plans, tried=bool(tried))

            # for the Alerts entry of an empty table: the steps in force AND the one being tried are one list, so the words are the same before and after it is added
            _record = trial_state.get() if _why is not None and _why[2] else None
            def _empty_table_of():
                """(the step that took the rows, in words; where it was found)."""
                if _why is None:      # Exploration: no step to name, but the figure is still that of this session, data and recipe
                    return "", _found_in()
                recipe_id, plans, _tried = _why
                # a tried step has no reason yet and the audit copy applies no step without one (the trial gives a placeholder the same way)
                _asked = _nodes + [{**n, "reason": n.get("reason") or TRIAL_REASON} for n in _record.nodes] if _record is not None else _nodes
                return why_no_row(orchestrator, recipe_id, bootloader.get_app_folder("tables"), cfg.raw_config, p_id, _asked, plans), _found_in()

            try:
                plot = viz_factory.render(lf, synthetic_data_analysis_recipe, p_id, seed_pin=_t3_overrides, colours_of=_original)
            except Exception as e:
                _report_draw_error(e)
                return _Built(failed=("Render error", plot_error_line(cfg.raw_config, p_id, e)))
            return _Built(plot=plot, on_error=_report_draw_error, why_no_row=_why_no_row, spec=spec, table=lf)

        # The figure and the lines the app says about it are made together, once: the picture output draws the one and the output under it writes the other, so a line can never stand
        # under the figure of another state (a calc, not a value written by a render, R1).
        @reactive.Calc
        def _picture():
            return _picture_of(_built_plot(), active_cfg().raw_config, p_id)

        @output(id=f"plot_group_{_bid(p_id)}")
        @render.plot(alt=f"Plot: {p_id}")
        def _group_plot_handler():
            home_mode.get()      # drawn again at every change of mode: the page forgot the last picture (`home_return.MODE_OUTPUTS`)
            picture = _picture()
            if picture.spec is not None:
                announce_drawing(session, f"plot_group_{_bid(p_id)}", _pane_name(p_id, picture.spec.get("ui_label"), left=False), rows_of(picture.figure))
            return picture.figure

        @output(id=f"plot_facts_{_bid(p_id)}")
        @render.ui
        def _plot_facts_ui():
            """What the app says about the figure as it is now: the audit steps that change it (Audit mode, not under a trial), the rows it does not draw, the warnings of its drawing."""
            home_mode.get()      # as the figure above it
            picture = _picture()
            lines = list(picture.lines)
            before = 0
            hover = {}
            if _in_audit() and not _trial_reaches(p_id):
                said = _audit_line_of(p_id)
                if said:
                    lines.insert(0, said)
                    before = 1
                    hover[0] = entity_words(active_cfg().raw_config).full_on_hover()
            buttons = {}
            if offered(_in_audit()):
                drawn_for = _drawn_for()
                for i, line in enumerate(picture.not_drawn):
                    if not line.rows:
                        continue
                    one = len(line.rows) == 1
                    drawn = [show_rows_button(drawn_for, p_id, i, one=one)]
                    if _in_audit():
                        columns, why = (), "trial"
                        if trial_state.get() is None:
                            _place, columns, why = _removal_offer["of"](p_id, i)
                        drawn += prepare_buttons(drawn_for, p_id, i, columns, why, of_several=len(line.can_remove) > 1, one=one)
                    buttons[before + i] = ui.tags.span(*drawn)
            entry = plot_entry_of(active_cfg().raw_config, p_id)
            if not entry:
                return ui.div()      # as the notes: the recipe open now has no such plot
            return facts_block(lines, label=plot_tab_label(p_id, entry), ident=f"facts-{_bid(p_id)}", buttons=buttons, hover=hover)

        figures_of_plots[p_id] = (_picture, _built_plot)
        return _group_plot_handler

    # Register one handler per discovered plot ID
    for _p_id, _spec in _all_group_plot_ids:
        _make_group_plot_handler(_p_id)

    # "Show these rows" (D-1854): it only changes what the data preview shows. `_rows_key` is everything the rows were made from.
    def _rows_key() -> tuple | None:
        try:
            keys = _data_analysis_recipe_keys()
            state = home_state.get() if home_state is not None else {}
            shown = _audit_viewed_safe() if _in_audit() else None
            record = trial_state.get()
            return (_open_recipe_id(), keys.data_analysis_recipe_sha256, keys.data_batch_hash, state.get("session_id") or "", _in_audit(), active_home_subtab.get(),
                    data_view.get(), None if shown is None else (shown.place, shown.shown_plot, shown.table), nodes_signature(_committed_place_nodes()),
                    None if record is None else record.serial, _home_visits.get())      # a visit to another user space ends the view
        except SilentException:
            raise
        except Exception as exc:      # what is open cannot be read: there is nothing the rows could belong to
            _reader_fault(exc, "_rows_key", "the rows under the figure are no longer shown", TOLD_BY_THE_TABLE)
            return None

    def _all_rows() -> bool:
        return bool(safe_input(input, "preview_all_rows", False))

    def _figure_and_table(p_id: str) -> tuple:
        entry = plot_entry_of(active_cfg().raw_config, p_id)
        try:
            table = _place_name(_open_graph().parents(f"P:{p_id}")[0])
        except Exception as exc:      # the name is all that is missing: the rows are still shown
            _reader_fault(exc, "_figure_and_table", "the table of the figure is not named above the rows")
            table = "the table of the figure"
        shown = _audit_viewed_safe() if _in_audit() else None
        acts_on = _shown_name(shown) if shown is not None and not shown.nothing_chosen and shown.table else ""
        return (plot_tab_label(p_id, entry) if entry else p_id), table, acts_on, _in_audit() and _trial_reaches(p_id) and trial_state.get() is not None

    def _prepared_stamp() -> tuple | None:
        """What a prepared condition is true of: the recipe, the data, the session and the audit steps in force."""
        try:
            keys = _data_analysis_recipe_keys()
            state = home_state.get() if home_state is not None else {}
            return (_open_recipe_id(), keys.data_analysis_recipe_sha256, keys.data_batch_hash, state.get("session_id") or "", repr(nodes_signature(_committed_place_nodes())))
        except SilentException:
            raise
        except Exception as exc:
            _reader_fault(exc, "_prepared_stamp", "a prepared condition is taken away", TOLD_BY_THE_TABLE)
            return None

    define_plot_rows_server(input, output, session, shown_rows=shown_rows, rows_key=_rows_key, figures=figures_of_plots, all_rows=_all_rows, describe=_figure_and_table,
                            click_is_open=lambda clicked, p_id: _click_is_for_what_is_open(clicked, p_id, "Showing the rows"), notify=_notify, in_audit=_in_audit)

    # Phase 21-E / slice B: the original plot (the Result) for Compare, in Audit mode.
    # Identical to the regular handlers but skips all T3 audit nodes: always the plot's own table,
    # so the user can see what the audited steps did.
    def _make_cmp_baseline_handler(p_id: str):
        """Factory: the left pane of Compare, plot_group_{p_id}_cmp_base and the lines under it: WITHOUT audited steps (the original plot), or beside a trial the steps already added."""
        @reactive.Calc
        def _built_original():
            cfg = active_cfg()
            groups = cfg.raw_config.get("analysis_groups", {})
            spec = None
            for _gid, gspec in groups.items():
                plot_entry = gspec.get("plots", {}).get(p_id)
                if plot_entry is not None:
                    spec = plot_entry
                    break
            if spec is None:
                top_plot = cfg.raw_config.get("plots", {}).get(p_id)
                if top_plot is not None:
                    spec = top_plot
            if spec is None:
                return None

            # No audited steps — this is the original plot (the Result)
            # the recipe the plot engine draws from: the same call as the opening's proof of drawing (`utils.plot_render_recipe`)
            synthetic_data_analysis_recipe = plot_render_recipe(cfg.raw_config, p_id, spec)
            before_trial = None      # what took the rows, when this pane holds the audit steps already added (beside a trial)
            _original = None   # the pane "before this step" shows the audited state: it keeps the colours of the original, as the pane beside it
            try:
                if _in_audit() and _trial_reaches(p_id) and not _trial_left_original.get():
                    # Compare beside a trial (D-0671): the left pane is "before this step", the audited state as it is now (the applied steps, no trial); the switch shows the original instead
                    lf = _resolve_active_lf(spec, tier="T3")
                    _original = _colours_of(p_id, spec)
                    nodes, plans, recipe_id = _committed_place_nodes(), _recipe_plans(), _open_recipe_id()

                    def before_trial():
                        return why_no_row(orchestrator, recipe_id, bootloader.get_app_folder("tables"), cfg.raw_config, p_id, nodes, plans)
                else:
                    lf = _resolve_active_lf(spec, tier="T3", original=True)  # original = the Result plot (D-0147): the table the plot reads, no exploration, no audit nodes
            except Exception as e:
                # ADR-094/PIPELINE-ERROR-WIRE-2: was silent (no session_processing_issues
                # capture at all) — the comparison-mode twin of _group_plot_handler's
                # already-fixed first except block, previously missed.
                _report_plot_exception(e, "DataOrchestrator", f"materialize(plot_id='{p_id}', mode='cmp_base')")
                return _Built(failed=("Data error", readable_error(e)))

            # SEED-HOLDS-1: the original pane draws with the same seeds as the audited plot (recipe numbers, the factory's
            # seed); an audit pin is a change the user made and is not applied here.
            def _report_cmp_error(e):
                empty = isinstance(e, NoRowToDraw)
                _report_plot_exception(e, "VizFactory", f"render(plot_id='{p_id}', mode='cmp_base')", before_trial() if empty and before_trial else "", _found_in() if empty else None)

            try:
                plot = viz_factory.render(lf, synthetic_data_analysis_recipe, p_id, colours_of=_original)
            except Exception as e:
                _report_cmp_error(e)
                return _Built(failed=("Render error", plot_error_line(cfg.raw_config, p_id, e)))
            return _Built(plot=plot, on_error=_report_cmp_error, why_no_row=before_trial, spec=spec)

        @reactive.Calc
        def _original_picture():
            return _picture_of(_built_original(), active_cfg().raw_config, p_id)

        @output(id=f"plot_group_{_bid(p_id)}_cmp_base")
        @render.plot(alt=f"Baseline: {p_id}")
        def _cmp_baseline_handler():
            home_mode.get()      # drawn again at every change of mode: the page forgot the last picture (`home_return.MODE_OUTPUTS`)
            picture = _original_picture()
            if picture.spec is not None:
                announce_drawing(session, f"plot_group_{_bid(p_id)}_cmp_base", _pane_name(p_id, picture.spec.get("ui_label"), left=True), rows_of(picture.figure))
            return picture.figure

        @output(id=f"plot_facts_{_bid(p_id)}_cmp_base")
        @render.ui
        def _cmp_facts_ui():
            home_mode.get()      # as the figure above it
            picture = _original_picture()
            entry = plot_entry_of(active_cfg().raw_config, p_id)
            if not entry:
                return ui.div()
            return facts_block(list(picture.lines), label=plot_tab_label(p_id, entry), ident=f"facts-{_bid(p_id)}-cmp-base")

        return _cmp_baseline_handler

    for _p_id, _spec in _all_group_plot_ids:
        _make_cmp_baseline_handler(_p_id)

    # Per-plot cell wrappers — own the single/comparison layout decision so that
    # dynamic_tabs never reads input.comparison_mode. Only the active plot_cell
    # re-renders when the compare switch toggles; the tab structure stays stable.
    def _badge_ui(badge):
        """The view badge as HTML (issue #17): a small label, plus short remarks such as T2=T1.

        HTML next to the plot, never part of the image, so it is never exported.
        """
        return ui.div(
            ui.tags.span(badge.label, class_=f"badge spv-view-badge spv-view-badge-{badge.tone}"),
            *[ui.tags.span(note, class_="spv-view-note") for note in badge.notes],
            class_="spv-view-badge-row",
        )

    def _audited_step_count(subtab_id) -> int:
        """How many audited steps (filters and column drops, at any tier) this plot is built from: what Audit mode puts on its T3 table and its plot (issue #17)."""
        return len(_audit_nodes_for(subtab_id))

    def _upstream_step_count(subtab_id) -> int:
        """How many of them were written at a table the plot is built from (not at its own tier 3)."""
        try:
            own = _open_graph().plot_from((subtab_id or "").removeprefix("subtab_"))      # the place the plot reads: its own place (a plot owns none, D-1456)
        except Exception as exc:
            _reader_fault(exc, "_upstream_step_count", "the number of audit steps written upstream is not given")
            return 0
        return len([n for n in _audit_nodes_for(subtab_id) if n.get("place") != own])

    # Compare (Audit mode only, D-0147): a switch of the strip. Its value is kept here, so that a rebuild of the strip (a workspace switch)
    # or a stay in Exploration does not forget it. PROVISIONAL P-B7: the input is called `audit_compare`.
    _audit_compare = reactive.Value(False)

    def _pane_name(p_id: str, name, *, left: bool):
        """The figure's name in the drawing sign. In Compare both panes draw, so the sign says which, in the words the pane's own label carries. Read isolated: naming a
        drawing must not draw it again. PROVISIONAL words."""
        with reactive.isolate():
            if not (_in_audit() and _audit_compare.get() and bootloader.is_enabled("comparison_mode_enabled")):
                return name
            if _trial_reaches(p_id):
                word = ("Original" if _trial_left_original.get() else "Before this step") if left else "TRIAL"
            else:
                word = "Original" if left else "Audited"
        return f"{name} ({word})"

    def _make_plot_cell_handler(p_id: str):
        _acc_id = f"plot_acc_{_bid(p_id)}"
        _panel_val = f"plot_panel_{p_id}"
        _this_subtab = f"subtab_{p_id}"
        _reshuffle_output_id = f"plot_reshuffle_{_bid(p_id)}"
        _reshuffle_btn_id = f"plot_reshuffle_btn_{_bid(p_id)}"
        _unpin_btn_id = f"plot_unpin_btn_{_bid(p_id)}"
        _reshuffle_click_id = f"plot_reshuffle_click_{_bid(p_id)}"      # what the button sends when clicked: the recipe and session it was drawn for
        _unpin_click_id = f"plot_unpin_click_{_bid(p_id)}"

        def _seeds_in_use():
            """The seed of every random layer of this plot as it is drawn (plot_seeds.seed_in_use: the resolver's
            precedence, audit pin > the layer's number > plot_defaults.random_state > 0). Reads home_state, so the
            two outputs below re-render the moment a pin is set or removed."""
            spec = _resolve_active_spec(p_id)
            plot_defaults = (active_cfg().raw_config.get("plot_defaults") or {})
            # D-0341: the pin is applied by the audited plot only; in Exploration the seed shown is the one the plot is drawn with (no pin)
            return seed_in_use((spec or {}).get("layers", []), plot_defaults,
                               home_state.get() if home_state is not None and _in_audit() else None, p_id,
                               default=viz_factory.default_random_state)

        @output(id=_reshuffle_output_id)
        @render.ui
        def _plot_reshuffle_ui():
            """REPRO-RESHUFFLE-1 (#49): a UI control to deliberately redraw and pin a plot's random seed. Its own
            narrow output next to the badge, not a revival of the Plot Style panel (fork issue #15). Offered under
            the same precedence as the resolver (plot_seeds.reshuffle_offered): only where the plot has a random
            layer and no seed is written anywhere (no number on a layer, no plot_defaults.random_state) and no pin
            exists yet. A pin applies to every random layer of the plot. The way back is the seed line's
            "Remove the pinned seed" (below), which removes the pin.

            Deliberately NOT reactive.isolate() here: this output must re-render and hide itself the moment
            _handle_reshuffle pins the seed into home_state."""
            if not _in_audit() or not reshuffle_offered(_seeds_in_use()):
                return ui.div()   # D-0341: the button belongs to Audit mode; Exploration shows the recipe's plot
            return ui.input_action_button(
                _reshuffle_btn_id, "🔀 Reshuffle arrangement",
                class_="btn-outline-secondary btn-sm",
                style="font-size:0.7em; padding:1px 6px;",
                title=RESHUFFLE_TITLE,
                onclick=_click_script(_reshuffle_click_id),
            )

        @reactive.Effect
        @reactive.event(getattr(input, _reshuffle_click_id, lambda: None))
        def _handle_reshuffle():
            if home_state is None or not _in_audit():
                return
            try:
                clicked = getattr(input, _reshuffle_click_id)()
            except SilentException:
                return          # the button is not drawn yet: nothing was clicked
            except Exception as exc:
                _notify("⚠️ " + notice(
                    f"The Reshuffle click of the plot '{p_id}' could not be read, so the arrangement was not changed",
                    "reload the page (F5) and click Reshuffle again", exc), type="error", duration=10)
                return
            if not clicked or not _click_is_for_what_is_open(clicked, p_id, "'Reshuffle'"):
                return
            _pin_seed(p_id, _this_subtab, secrets.randbits(31), _drawn_for())

        @output(id=f"plot_seed_{_bid(p_id)}")
        @render.ui
        def _plot_seed_ui():
            """The seed this plot's random layers use and where it comes from, as one short line with the plot (HTML next
            to the plot, never part of the image, so never exported). Nothing for a plot without a random layer. With
            a pinned seed it also offers the way back: removing the pin."""
            seeds = _seeds_in_use()
            caption = seed_caption(seeds)
            if caption is None:
                return ui.div()
            parts = [ui.tags.span(caption, class_="spv-view-note")]
            if any(ls.source == "audit" for ls in seeds):
                parts.append(ui.input_action_button(
                    _unpin_btn_id, "Remove the pinned seed", class_="btn-link btn-sm spv-view-note",
                    style="padding:0 6px;",
                    title="Remove this audit step: the plot goes back to the seed of the recipe.",
                    onclick=_click_script(_unpin_click_id)))
            return ui.div(*parts, class_="spv-view-badge-row")

        @reactive.Effect
        @reactive.event(getattr(input, _unpin_click_id, lambda: None))
        def _handle_unpin():
            """The way back from Reshuffle: remove the pinned seed (the audit step) of this plot."""
            if home_state is None:
                return
            try:
                clicked = getattr(input, _unpin_click_id)()
            except SilentException:
                return          # the button is not drawn yet: nothing was clicked
            except Exception as exc:
                _notify("⚠️ " + notice(
                    f"The click on 'Remove the pinned seed' of the plot '{p_id}' could not be read, so the seed stays pinned",
                    "reload the page (F5) and click again", exc), type="error", duration=10)
                return
            if not clicked or not _click_is_for_what_is_open(clicked, p_id, "'Remove the pinned seed'"):
                return
            _pin_seed(p_id, _this_subtab, None, _drawn_for())

        @output(id=f"plot_badge_{_bid(p_id)}")
        @render.ui
        def _plot_badge_ui():
            """What the plot shows now (issue #17). Its own output, so that a filter change redraws only
            this small badge and never the plot. In Compare each pane already has its own label."""
            if not bootloader.is_enabled("interactivity_enabled") or not _plot_and_steps_are_open(p_id):
                return ui.div()
            audit = _in_audit()
            if audit and _audit_compare.get() and bootloader.is_enabled("comparison_mode_enabled"):
                return ui.div()
            if audit and _trial_reaches(p_id):
                # FLOW-1: the figure is drawn from the trial (the step being tried, not applied): the badge says so in words
                return _badge_ui(ViewBadge("PLOT", TRIAL_LABEL, (audit_try.TRIAL_WORDS,), "trial"))
            return _badge_ui(plot_badge("audit" if audit else "exploration", reads=_place_words_of(_plot_reads(p_id), table=False),
                                        preview_filters=len(_applied_for_view()), audited_steps=_audited_step_count(f"subtab_{p_id}"),
                                        upstream_steps=_upstream_step_count(f"subtab_{p_id}"),
                                        table_changed=_plot_table_changed(p_id) if audit and _audited_step_count(f"subtab_{p_id}") else None))

        @output(id=f"plot_cmp_left_label_{_bid(p_id)}")
        @render.ui
        def _plot_cmp_left_label_ui():
            """The label of the left pane of Compare. PROVISIONAL (slice 1, 2026-11-26): "Original (before your audit steps)". Beside a trial (FLOW-1, D-0671) it says "before this step" (the applied steps) or,
            when the switch says so, the original. Its own output, so that a trial relabels the pane and never redraws the plot cell."""
            if _in_audit() and _trial_reaches(p_id):
                text = audit_try.compare_left_label(_audited_step_count(f"subtab_{p_id}") > 0, _trial_left_original.get())
            else:
                text = "Original (before your audit steps)"
            return ui.tags.div(text, class_="badge bg-secondary mb-1 spv-text-xs")

        @output(id=f"plot_cmp_label_{_bid(p_id)}")
        @render.ui
        def _plot_cmp_label_ui():
            """The label of the audited pane of Compare: "Audited (after N steps)", N = the committed audit steps that reach this plot (at its own
            tier 3 or at a table it is built from). Beside a trial that reaches this plot it is the label of the trial (D-0671). Its own output, so that a new step relabels the pane and never redraws the plot."""
            if _in_audit() and _trial_reaches(p_id):
                return ui.tags.div(audit_try.compare_right_label(), class_="badge mb-1 spv-text-xs spv-view-badge-trial")
            n = _audited_step_count(f"subtab_{p_id}")
            words = "no steps yet" if n == 0 else ("after 1 step" if n == 1 else f"after {n} steps")
            return ui.tags.div(f"Audited ({words})", class_="badge mb-1 spv-text-xs", style="background:#ffc107; color:#212529;")

        @output(id=f"plot_notes_{_bid(p_id)}")
        @render.ui
        def _plot_notes_ui():
            """The caption and remarks of this figure (D-1948): its own output, so that drawing the figure again never takes them away. They stay when the figure is refused (D-2027)."""
            raw = active_cfg().raw_config
            entry = plot_entry_of(raw, p_id)
            if not entry:
                return ui.div()      # the recipe open now has no such plot (the cell of the recipe before is still on the page)
            return notes_block(figure_notes(entry), label=plot_tab_label(p_id, entry), trial=_in_audit() and _trial_reaches(p_id))

        def _figure(plot_output, pane: str = ""):
            """The picture, tied to its caption and remarks, and to the lines of its own pane, for a screen reader."""
            return ui.div(plot_output, role="figure", aria_describedby=f"plot_notes_{_bid(p_id)} plot_facts_{_bid(p_id)}{pane}")

        @output(id=f"plot_cell_{_bid(p_id)}")
        @render.ui
        def _plot_cell_ui():
            _home_visits.get()     # drawn again when HOME returns from another user space, so that the folded plot panel is as the user left it (the browser would replay the last draw)
            home_mode.get()        # drawn again at every change of mode: the page forgot the last draw (`home_return.MODE_OUTPUTS`)
            _picked_holder = _pick_holder()
            if _picked_holder:
                # D-1397, D-1413, D-1416: a table is picked in the Tables section: the plot area draws no plot; it lists the plots built from the table, or says there is none. The table is in the Data Preview below.
                return _pick_holder_ui(_picked_holder)
            # Compare lives in Audit mode only (D-0016, D-0018): the original plot beside the audited plot.
            in_comparison = (
                _in_audit()
                and _audit_compare.get()
                and bootloader.is_enabled("comparison_mode_enabled")
            )

            # Read initial collapse state without creating a reactive dependency (Rule R4).
            # Client-side accordion preserves state across sub-tab switches; server state
            # is only used when the component is fully re-mounted (e.g. Home → Gallery → Home).
            with reactive.isolate():
                _hs = home_state.get() if home_state else {}
            _is_open = _hs.get("plot_collapse_state", {}).get(p_id, True)

            if in_comparison:
                content = ui.div(ui.output_ui(f"plot_seed_{_bid(p_id)}"), ui.layout_columns(
                    ui.div(
                        ui.output_ui(f"plot_cmp_left_label_{_bid(p_id)}"),
                        _figure(ui.output_plot(f"plot_group_{_bid(p_id)}_cmp_base", height="440px"), "_cmp_base"),
                        ui.output_ui(f"plot_facts_{_bid(p_id)}_cmp_base"),
                    ),
                    ui.div(
                        ui.output_ui(f"plot_cmp_label_{_bid(p_id)}"),
                        _figure(ui.output_plot(f"plot_group_{_bid(p_id)}", height="440px")),
                        ui.output_ui(f"plot_facts_{_bid(p_id)}"),
                    ),
                    col_widths=[6, 6],
                    class_="spv-compare-panes",
                ), ui.output_ui(f"plot_notes_{_bid(p_id)}"))
            else:
                content = ui.div(
                    ui.div(
                        ui.output_ui(f"plot_badge_{_bid(p_id)}"),
                        ui.output_ui(f"plot_reshuffle_{_bid(p_id)}"),
                        class_="d-flex justify-content-between align-items-start",
                    ),
                    ui.output_ui(f"plot_seed_{_bid(p_id)}"),
                    _figure(ui.output_plot(f"plot_group_{_bid(p_id)}", height="480px")),
                    ui.output_ui(f"plot_notes_{_bid(p_id)}"),
                    ui.output_ui(f"plot_facts_{_bid(p_id)}"),
                )

            return ui.accordion(
                ui.accordion_panel(
                    # No visible title (HOM-38): the tab above names the plot and the plot has its
                    # own title. The name stays for screen readers, visually hidden.
                    ui.span("Plot", class_="visually-hidden"),
                    content, value=_panel_val),
                id=_acc_id,
                open=_panel_val if _is_open else None,
                multiple=False,
                class_="spv-plot-accordion",
            )

        # Track per-plot accordion collapse → home_state (Rule R2: state writes in Effect)
        @reactive.Effect
        def _track_plot_collapse():
            val = safe_input(input, _acc_id, None)
            if home_state is None:
                return
            _hs = home_state.get()
            _state = dict(_hs.get("plot_collapse_state", {}))
            _now_open = val is not None
            if _state.get(p_id) != _now_open:  # idempotent guard (Rule R3)
                _state[p_id] = _now_open
                home_state.set({**_hs, "plot_collapse_state": _state})

        return _plot_cell_ui

    for _p_id, _spec in _all_group_plot_ids:
        _make_plot_cell_handler(_p_id)

    # W2: the slots of the plots are registered at the start from the templates on disk. A session runs on its own flat copy of its template, and that copy may hold a plot the template
    # does not have any more (it was removed or renamed after the session was made). The slots of such a plot are registered here, without a restart, before the theater is drawn (`priority`: this
    # runs before the outputs that mount the cells). A slot is never removed: an id that no recipe names is simply not mounted.
    _plot_slots_done = {p for p, _ in _all_group_plot_ids}

    def _plot_ids_of(raw: dict) -> list[str]:
        ids = [p for g in (raw.get("analysis_groups") or {}).values() if isinstance(g, dict) for p in (g.get("plots") or {})]
        return ids + [p for p in (raw.get("plots") or {}) if p not in ids]

    @reactive.effect(priority=1000)
    def _plot_slots_follow_recipe():
        for p_id in _plot_ids_of(active_cfg().raw_config):
            if p_id in _plot_slots_done:
                continue
            _plot_slots_done.add(p_id)
            _make_group_plot_handler(p_id)
            _make_cmp_baseline_handler(p_id)
            _make_plot_cell_handler(p_id)

    # 2b. The gate of the HOME theater, shared by `dynamic_tabs` and the mode row (MODE-ROW-REDRAW-1). Returns None when HOME can show its theater, else the
    # alert that stands in its place. Only HOME reads it.
    @reactive.Calc
    def _home_gate():
        # issue #38: Home has nothing to run without at least one usable data analysis recipe
        # (ADR-094's explicitly-deferred all-rejected / zero-recipes case). Point the user at
        # whichever authoring workspaces this deployment actually enables, instead of either
        # crashing (the bug) or a generic "Data Assembly Failed" exception message (unhelpful —
        # there is no recipe to assemble yet, this is not a failure of one).
        active_cfg()  # GATE-GAP-1: depends on the gate answer, so this output redraws when a recipe passes or fails
        if not bootloader.has_usable_data_analysis_recipe:
            _next_steps = []
            if bootloader.is_enabled("blueprint_enabled"):
                _next_steps.append("**Blueprint** to build one")
            if bootloader.is_enabled("test_lab_enabled"):
                _next_steps.append("**Test Lab** to bootstrap one from a file")
            if _next_steps:
                _hint = " or ".join(_next_steps) + "."
            else:
                _hint = "Ask this deployment's operator to add one."
            _rejected = bootloader.rejected_data_analysis_recipes
            _why = (
                f"{len(_rejected)} data analysis recipe(s) exist but failed validation "
                "(also listed in Data analysis templates in the sidebar)."
                if _rejected else
                "No data analysis recipe files were found."
            )
            return ui.div(
                ui.tags.h5("No data analysis recipes yet", class_="mb-2"),
                plain_markdown(f"{_why} Open {_hint}"),
                *[ui.tags.p(rejected_recipe_text(_name, _rec), class_="small mb-1")
                  for _name, _rec in sorted(_rejected.items())],
                class_="alert alert-info m-3",
            )

        # GATE-GAP-1: the recipe open in HOME failed its checks after its files changed: say so, show nothing computed from it
        _open_recipe = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        if _open_recipe is None:
            # D2 (D-0741): no recipe is chosen yet; nothing is built or read until the user chooses (PROVISIONAL words)
            _named_failure = bootloader.named_recipe_failure()   # D-0767: the named recipe has a bug: its error is shown here, no other recipe is opened for the user
            if _named_failure is not None:
                return ui.div(
                    ui.tags.h5("The data analysis recipe named for this deployment has a bug", class_="mb-2"),
                    ui.tags.p(rejected_recipe_text(*_named_failure), id="home_named_recipe_failure"),
                    ui.tags.p(NO_RECIPE_LINE, class_="mb-0"),
                    class_="alert alert-warning m-3", id="home_no_recipe_chosen")
            return ui.div(ui.tags.p(NO_RECIPE_LINE, class_="mb-0"), class_="alert alert-info m-3", id="home_no_recipe_chosen")
        if _open_recipe in bootloader.rejected_data_analysis_recipes:
            return ui.div(
                ui.tags.h5("This data analysis recipe is not available", class_="mb-2"),
                ui.tags.p(rejected_recipe_text(_open_recipe, bootloader.rejected_data_analysis_recipes[_open_recipe])),
                class_="alert alert-warning m-3",
            )

        # W4b (D-0967): before the first run on the template's example data the question stands above the theater (`example_data_handlers`); nothing is built or read here
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()      # W4b: an answer to the question changes what this view reads
        if orchestrator.example_offer(_open_recipe):
            return ui.div(id="home_example_data_waiting")
        # D-0760, D-0763, D-0764: the recipe is fine; its data is not usable (a file is missing, or a file is refused): say which file and what is wrong, build and
        # read nothing. The data is checked now, when the recipe is chosen (D-0768); the user can go back to the empty choice and choose another recipe (D-0765).
        _data = view_data_status(bootloader, orchestrator, _open_recipe)      # W2: the session's copy of the template and the data this view reads (D-1002)
        if _data.other[:1] in ((CHOOSE_TEXT,), (NO_LIST_TEXT,)):      # the list above the theater is where the user chooses (none without session management); nothing is opened until then
            return ui.div(ui.tags.h5(unusable_heading(_data.other), class_="mb-2"), ui.div(*[ui.tags.p(line, class_="mb-0") for line in _data.other], id="home_choose_session"), class_="alert alert-info m-3")
        if not _data.usable:
            return ui.div(
                ui.tags.h5(unusable_heading(_data.other), class_="mb-2"),
                ui.tags.p(data_status_text(_open_recipe, _data, bootloader.recipe_contact(_open_recipe), has_example_data=orchestrator.example_data_file(_open_recipe).is_file(), uploads=orchestrator.uploads), id="home_recipe_waiting_data"),
                _held_files_ui(_open_recipe),
                class_="alert alert-info m-3",
            )

        # D-0326: the tables of the recipe are built and stored by its opening (`opening_handlers`), in one place. This render waits for it and then only reads
        # the stored tables; a plot the opening cannot draw is told by name with its reason (D-0766) and the recipe stays listed.
        try:
            _opening_signature = opening_signature(_open_recipe, _data_analysis_recipe_keys())
        except Exception as exc:
            _reader_fault(exc, "_home_gate", "the wait for the opening of the recipe is skipped", TOLD_BY_THE_TABLE)
            _opening_signature = None   # the recipe or its data cannot be read: the assembly below says why
        if recipe_gate_version is not None and _opening_signature is not None and opening_waits(opening_state.get(), orchestrator.listed_recipes(bootloader.available_data_analysis_recipes), _open_recipe, _opening_signature):
            # PROVISIONAL (D-0334 asks for a progress line, not for this waiting sentence): the text of the alert that stands in the place of the theater while the
            # opening runs is the builder's
            return ui.div(ui.tags.p(opening_cover_text(_open_recipe), class_="mb-0"), class_="alert alert-info m-3")

        # 2. Results Theater (Home) Logic — ADR-043 Unified Home Theater
        try:
            data_analysis_recipe_id = _open_recipe_id()
            coll_id = active_collection_id()
            # ADR-024: Materialize to persistent session location
            anchor_dir = bootloader.get_app_folder("tables")
            if not anchor_dir.exists():
                anchor_dir.mkdir(parents=True, exist_ok=True)
            out_path = tier1_path_for(anchor_dir, data_analysis_recipe_id, coll_id)

            lf_full = orchestrator.materialize_tier1(
                data_analysis_recipe_id=data_analysis_recipe_id,
                collection_id=coll_id,
                output_path=out_path,
                keys=_data_analysis_recipe_keys(),
                on_inputs_changed=_tell_inputs_changed,
            )

        except Exception as e:      # told: the alert in the place of the theater carries the reason
            return ui.div(plain_markdown(f"**Data Assembly Failed**: {e}"), class_="alert alert-danger")
        lf_full.collect_schema().names()      # the stored table can be read (a failure here was never the alert above)
        return None

    def _mode_row_exists() -> bool:
        """True when this app has the mode control at all: the audit is on (a fact of the app features file, fixed for the session)."""
        return bootloader.is_enabled("interactivity_enabled") and _audit_available()

    def _recipe_title_text() -> str:
        """The recipe banner text: info.ui_label (the file name when there is none), hidden by branding.show_recipe_name: false in the deployment file
        (D-0410, D-0470, D-0474). It reads nothing from the app features file and not info.subtitle (D-0482)."""
        return recipe_banner_title(active_cfg().raw_config.get("info"), _open_recipe_id(), bootloader.show_recipe_name())

    # The mode row exists while HOME shows its theater (MODE-ROW-REDRAW-1). It is its own output above `dynamic_tabs`: the radio is mounted by an output that is
    # drawn again only when the row appears or goes, never by what redraws the theater (section 14 R4). The value is written by an effect with an equality guard (R3).
    # While another user space is open the value is left as it is (the page hides the row, `only_in_space`): emptied at the departure, the row was drawn again at the return with
    # the mode the app knew then, and a click made on the control before that draw arrived was undone (MODE-AFTER-GALLERY).
    _mode_row_shown = reactive.Value(False)

    @reactive.Effect
    def _sync_mode_row_shown():
        if _active_space.get() != frame_widths.HOME:
            return
        shown = _mode_row_exists() and _home_gate() is None
        with reactive.isolate():
            if _mode_row_shown.get() != shown:
                _mode_row_shown.set(shown)

    @output
    @render.ui
    def home_mode_row_ui():
        """The row at the level of the recipe title: the title (its own output) and the control "Exploration | Audit", then the caption. It reads only whether the row
        exists; the mode is read isolated (HOM-08), so a click on the control never draws it again."""
        if not _mode_row_shown.get():
            return ui.div()
        with reactive.isolate():
            _cur_mode = home_mode.get()
        mode_choices = {
            "exploration": ui.HTML('<span title="Exploration: one plot, the Result. Filters change the table you view, never the plot. '
                                   'Nothing here is saved or exported.">Exploration</span>'),
            "audit": ui.HTML('<span title="Audit: filters and column drops become audit steps with a reason. They change the plot, '
                             'are saved with the session and are exported.">Audit</span>'),
        }
        return ui.div(
            ui.div(
                ui.div(
                    ui.output_ui("home_mode_title_ui"),
                    ui.input_radio_buttons(
                        "home_mode", label=ui.span("Mode", class_="visually-hidden"), choices=mode_choices,
                        selected=_cur_mode if _cur_mode in mode_choices else "exploration", inline=True),
                    class_="spv-mode-row-line",
                ),
                ui.output_ui("mode_caption_ui"),
                class_="view-title-banner spv-mode-row",
            ),
            class_="spv-mode-row-slot",
        )

    @output
    @render.ui
    def home_mode_title_ui():
        """The recipe title inside the mode row; a change of recipe draws this output only, never the control beside it. Empty when the deployment hides the name."""
        text = _recipe_title_text() if _mode_row_shown.get() else ""
        return ui.tags.span(text, class_="banner-title", title=text) if text else ui.span()

    # 3. Reactive Tab Components (Discovery Architecture)
    @render.ui
    def dynamic_tabs():
        """
        Routes to TestLab, Gallery, or the Unified Home Theater.
        ADR-043 / Phase 21-A: 'Analysis Theater / Viz' nav mode eliminated.
        Home renders exclusively from data analysis recipe analysis_groups.
        """
        active_sidebar = safe_input(input, "sidebar_nav", "Home")
        p = current_app_features.get()

        # 1. Module Routing (ADR-031 Compliance)
        if active_sidebar == frame_widths.BLUEPRINT:
            # the BLUEPRINT screen (app/blueprint/screen.py) is mounted once by ui.py
            return ui.div()
        if active_sidebar == "Test Lab":
            # the TEST_LAB screen (its tools, only the one open) is mounted once by ui.py (slice TL9b)
            return ui.div()
        if active_sidebar == "Gallery":
            return ui.div(gallery_viewer.render_explorer_ui(), class_="theater-container-main")

        # The gate (what stands in the place of the theater when HOME has nothing to show) is `_home_gate`: the same reads, in a calc that the mode row
        # reads too, so that the row and the theater agree on when they exist (MODE-ROW-REDRAW-1).
        blocked = _home_gate()
        if blocked is not None:
            return blocked

        cfg = active_cfg()

        # --- The recipe banner. With the audit on, the title and the mode control "Exploration | Audit" are the mode row (slice 1, 2026-11-26): it is NOT drawn here but by
        # `home_mode_row_ui`, above this output, so that a redraw of the theater never replaces the control while a click on it is on its way (MODE-ROW-REDRAW-1, section 14 R4).
        # Without the audit (no `t3_sandbox_enabled`, or no interactivity) there is no control and the banner is the title alone, as it was.
        _has_mode_row = _mode_row_exists()
        _title_text = _recipe_title_text()
        if _has_mode_row:
            home_title_banner = None
        elif _title_text:
            home_title_banner = ui.div(
                ui.tags.span(_title_text, class_="banner-title", title=_title_text),
                class_="view-title-banner",
                style="margin-bottom: 8px;",
            )
        else:
            home_title_banner = ui.div()

        # --- Thin header: the data choice "Table to view" (slice B, D-0016, D-0310). It is its own output (`data_strip_ui`): it exists in Exploration only, because in
        # Audit mode the table shown is the one chosen in "Path of the data" (slice 3a, D-0652, D-0655). Without interactivity there is no strip at all (STATIC-VIEW-1a).
        theater_header = ui.output_ui("data_strip_ui") if bootloader.is_enabled("interactivity_enabled") else ui.div()

        # Data preview slot — always rendered regardless of groups presence
        # so the Shiny output ID is always mounted.
        # The step bar (D-0663): the region that holds the band (what is shown), the switch and the step being built, Try and its fold-out. It is one output, empty in Exploration.
        # (An empty container must keep its box: Shiny does not run an output whose container is not visible, so the bar could never appear.)
        # What the user did with the two controls that this output mounts itself is read here, isolated (R4), from the value the server still holds for them, so that this output drawn
        # again (a return from another user space, a recipe change) does not put them back: "All rows" and the folded data panel (HOME-RETURN-STATE).
        with reactive.isolate():
            _all_rows_now = bool(safe_input(input, "preview_all_rows", False))
            _all_rows_seen = safe_input(input, "preview_all_rows_click", 0)
            # `open=None` of an accordion opens its FIRST panel; an empty list closes all (the folded state must be written as the empty list)
            _data_panel_open = ["data_panel"] if accordion_open(input, "acc_home_data", "data_panel", True) else []
        data_preview_section = ui.div(
            ui.output_ui("step_bar_ui"),
            ui.accordion(
                ui.accordion_panel(
                    ui.div(
                        ui.tags.span(
                            ui.output_text("home_data_preview_title", inline=True),
                            ui.output_ui("home_data_preview_badge", inline=True),
                            title="Preview the table shown",
                            class_="me-3",
                        ),
                        # PREVIEW-ALLROWS-1: "Show all rows" toggle — off by default (100-row cap).
                        # the switch sits inside the panel's header button; app/src/www/preview_switch.js keeps its click from folding the panel
                        ui.div(ui.input_switch("preview_all_rows", "All rows", value=_all_rows_now),
                               data_click_of="preview_all_rows", data_seen_click=str(_all_rows_seen)),
                        class_="d-flex align-items-center justify-content-between w-100 pe-3",
                    ),
                    # Phase 21-F-3: Column selector above the DataGrid
                    ui.output_ui("home_col_selector_ui"),
                    ui.output_ui("shown_rows_ui"),
                    ui.output_data_frame("home_data_preview"),
                    ui.output_ui("home_column_notes_ui"),
                    value="data_panel",
                ),
                id="acc_home_data",
                open=_data_panel_open,
            ),
            class_="spv-panel overflow-visible",
        )

        # The plots area is its own output (slice 3b, D-0657): Exploration draws the group and plot tabs, Audit mode draws ONE plot (the plot shown) or a note while a table is shown.
        # It reads the mode and, in Audit mode, the shown item; this output does not, so a Show never draws the lineage panel, the band or the data preview again (R4).
        return ui.div(
            home_title_banner,
            ui.output_ui("compare_switch_ui"),
            ui.output_ui("trial_left_switch_ui"),
            ui.output_ui("lineage_panel_ui"),
            ui.output_ui("home_plots_area_ui"),
            # HOME-TABLE-STRIP-POSITION-1 (D-0851): the strip sits below the plots, just above the data preview
            theater_header,
            data_preview_section,
            class_="theater-container-main spv-below-mode-row" if _has_mode_row else "theater-container-main"
        )

    def _exploration_tabs_ui(cfg):
        """The group tabs and the plot tabs of Exploration (ADR-043), as they always were: a pill per group of the recipe and a card of tabs per plot. The tab it had is restored
        (`_exploration_subtab`, read isolated: a click on a tab never draws this again)."""
        groups = cfg.raw_config.get("analysis_groups", {})

        # --- No groups: fallback to top-level plots or show guidance ---
        if not groups:
            # Attempt to fall back to top-level plots in the data analysis recipe
            top_plots = cfg.raw_config.get("plots", {})
            if top_plots:
                # Wrap top-level plots in a synthetic single group
                plot_subtabs = []
                for p_id, plot_spec in top_plots.items():
                    tab_label = plot_tab_label(p_id, plot_spec)
                    plot_subtabs.append(
                        ui.nav_panel(
                            tab_label,
                            ui.output_plot(f"plot_group_{_bid(p_id)}", height="480px"),
                            ui.output_ui(f"plot_facts_{_bid(p_id)}"),
                            value=f"subtab_{p_id}"
                        )
                    )
                plots_card = ui.navset_card_tab(
                    *plot_subtabs, id="subtabs_default_group"
                )
                return ui.div(plots_card, class_="spv-panel p-2")
            return ui.p(
                "Define analysis_groups (or top-level plots) in your data analysis recipe to populate this view.",
                class_="text-muted p-4"
            )

        # --- Group nav panels — plots only inside each group (Option B) ---
        # Data preview lives OUTSIDE the group navset (single output ID, no duplicates).
        # Phase 21-E: Comparison Mode layout is owned by per-plot plot_cell_{p_id}
        # outputs (registered in _make_plot_cell_handler above). dynamic_tabs no
        # longer reads input.comparison_mode — only the active cell re-renders when
        # the compare switch toggles, leaving the tab structure (and all other plots)
        # untouched.

        # Restore the tab Exploration had after a Gallery/Blueprint nav switch or a round trip through Audit mode (isolated read: a click on a tab never draws this again)
        with reactive.isolate():
            _saved_subtab = _exploration_subtab.get()  # e.g. "subtab_year_distribution"
        _saved_group = None
        if _saved_subtab:
            _saved_p_id = _saved_subtab.removeprefix("subtab_")
            for _gid, _gspec in groups.items():
                if _saved_p_id in _gspec.get("plots", {}):
                    _saved_group = f"group_{_bid(_gid)}"
                    break

        group_nav_panels = []
        for group_id, group_spec in groups.items():
            # ADR-036 ID sanitation
            safe_sub_id = _bid(group_id)
            group_label = group_tab_label(group_id, group_spec)
            plot_ids = list(group_spec.get("plots", {}).keys())

            plot_subtabs = []
            for p_id in plot_ids:
                tab_label = plot_tab_label(p_id, group_spec["plots"][p_id])
                plot_cell = ui.output_ui(f"plot_cell_{_bid(p_id)}")

                plot_subtabs.append(
                    ui.nav_panel(
                        tab_label,
                        plot_cell,
                        value=f"subtab_{p_id}"
                    )
                )

            # navset_card_tab: gives the card border + built-in tab header — no extra label needed
            # selected= restores the previously active plot after a Gallery/Blueprint nav round-trip.
            # Eve, 2026-11-08: guard it the same way _saved_group is guarded above (line ~964) —
            # on a data analysis recipe switch, _saved_subtab is the OLD recipe's plot id and will
            # not match any of THIS group's plot_ids. Passing it anyway hands Bootstrap/Shiny a
            # selected= value matching no real nav_panel: the first tab's header still looks active
            # (default styling) but no pane is genuinely marked shown server-side, so the plot output
            # never fires and stays blank until the user clicks a tab (forcing a real selection event).
            _subtab_valid = _saved_subtab in {f"subtab_{p}" for p in plot_ids}
            plots_card = (
                ui.navset_card_tab(*plot_subtabs, id=f"subtabs_{safe_sub_id}",
                                   selected=_saved_subtab if _subtab_valid else None)
                if plot_subtabs
                else ui.card(ui.p("No plots defined for this group.", class_="text-muted p-3"))
            )

            group_nav_panels.append(
                ui.nav_panel(group_label, ui.div(plots_card, class_="p-2"),
                             value=f"group_{safe_sub_id}")
            )

        # Group pill nav wrapped in spv-panel for consistent rounding
        return ui.div(
            ui.navset_pill(
                *group_nav_panels,
                id="home_groups_nav",
                selected=_saved_group,
            ),
            class_="spv-panel",
            style="padding: 8px 10px 0 10px;",
        )

    def _audit_area_frame(header: str, *body, extra=None):
        """The frame of the plot area of Audit mode: the same nesting and padding as the plot tabs of Exploration (a panel, a padded block, a card), so that a plot is drawn at the same width in
        both modes and the audited plot with no step is the picture of the Result (`test_shiny_plot_tier3.py`). The card header holds the line that tells what is shown, where Exploration has its tabs."""
        return ui.div(
            ui.div(
                ui.div(ui.div(ui.tags.span(header, class_="spv-view-note spv-two-lines", title=header), extra if extra is not None else ui.span(), class_="card-header"), ui.div(*body, class_="card-body"), class_="card"),
                class_="p-2"),
            class_="spv-panel spv-audit-plot-area",
            style="padding: 8px 10px 0 10px;",
        )

    def _audit_plot_area_ui(cfg):
        """The plot area of Audit mode (slice 3b, D-0657): ONE item at a time and no tabs. The plot shown is drawn with its Compare (`plot_cell_<id>`, the cell of that plot only: a plot
        that is not shown is not on the page and is not computed); while a table is shown a note says that it is not a plot's final data and names the plots built from it, as information.
        The words are PROVISIONAL (the builder's; the owner reads them)."""
        shown = _audit_viewed_safe()
        if shown is None:
            return _audit_area_frame("Nothing to show", ui.p("What is shown cannot be told: the recipe cannot be read.", class_="spv-view-note m-0"))
        if shown.nothing_chosen:
            return _audit_area_frame("Nothing to show", ui.p(shown.note, class_="spv-view-note m-0"))
        names = display_names.shown_names(cfg.raw_config)
        if shown.shown_plot:
            name = display_names.shown_name(names, display_names.PLOT, shown.shown_plot)
            return _audit_area_frame(plot_area_title(name), ui.output_ui(f"plot_cell_{_bid(shown.shown_plot)}"), extra=ui.output_ui("trial_plot_label_ui", inline=True))
        if shown.tier == "Source":
            # a source file opened to be seen (D-0842): the figure area says so and nothing else
            return _audit_area_frame("As received file shown", ui.p(BAND_LINE, class_="spv-view-note m-0"))
        above = plot_kept_above(_open_graph(), shown.place, held_plot.get())
        if above:
            # D-1423: the plot stays above, the table is shown below (the data preview), and one line says which is which
            plot_name = display_names.shown_name(names, display_names.PLOT, above)
            return _audit_area_frame(plot_area_title(plot_name), ui.output_ui(f"plot_cell_{_bid(above)}"), ui.p(plot_and_table_line(plot_name, _shown_name(shown)), class_="spv-view-note mt-1 mb-0 spv-plot-table-line"),
                                     extra=ui.output_ui("trial_plot_label_ui", inline=True))
        lineage, _ = _lineage_calc()
        plot_names = []
        if lineage is not None and shown.place:
            graph = _open_graph()
            plot_names = [display_names.shown_name(names, display_names.PLOT, p) for p in plots_below(graph, [shown.place])]
        title_name = _shown_name(shown)
        lines = table_shown_lines(title_name, plot_names)
        if not plot_names:
            # D-0808, D-0850: an empty plot holder, an intended empty state (muted text, no error colour); the table is in Data Preview below
            return _audit_area_frame("Table shown", ui.div(ui.p(lines[0], class_="text-muted m-0"), class_="spv-no-plot-holder d-flex align-items-center justify-content-center"))
        return _audit_area_frame("Table shown", *[ui.p(line, class_="spv-view-note mb-1") for line in lines])

    @output
    @render.ui
    def home_plots_area_ui():
        """The plots area of HOME: the group and plot tabs in Exploration, the one plot (or the note of a table) in Audit mode (slice 3b). Its own output, so that a Show or a change of
        mode draws this area only (R4); it mounts the inputs of the tabs and never reads them."""
        _home_visits.get()     # drawn again when HOME returns from another user space, with the tab it had (HOME-RETURN-STATE)
        cfg = active_cfg()
        if _in_audit():
            return _audit_plot_area_ui(cfg)
        return _exploration_tabs_ui(cfg)

    @output
    @render.ui
    def trial_plot_label_ui():
        """Beside the title of the plot shown (Audit mode): "TRIAL" in words when the figure is drawn from the step being tried, a plain line when a trial exists and does not change this plot (FLOW-1,
        PROVISIONAL words). Its own output (R4): it reads the trial and the open plot, mounts no input, and never draws the plot cell again."""
        if not _in_audit() or not audit_try.trial_has_state(trial_state.get()):
            return ui.span()
        plot = (active_home_subtab.get() or "").removeprefix("subtab_")
        if not plot:
            return ui.span()
        if _trial_reaches(plot):
            return ui.tags.span(audit_try.TRIAL_WORDS, class_="badge ms-2 spv-text-xs spv-view-badge-trial")
        return ui.tags.span(audit_try.NOT_CHANGED, class_="spv-view-note ms-2")

    @output
    @render.ui
    def trial_left_switch_ui():
        """The switch beside Compare during a trial that changes the plot shown: show the original on the left instead of "before this step" (D-0671). Its own output; the value is read isolated (R4)."""
        if not (_in_audit() and bootloader.is_enabled("comparison_mode_enabled") and trial_state.get() is not None and _audit_compare.get()):
            return ui.div()
        plot = (active_home_subtab.get() or "").removeprefix("subtab_")
        if not _trial_reaches(plot):
            return ui.div()
        _home_visits.get()     # see data_strip_ui
        with reactive.isolate():
            left = _trial_left_original.get()
        return ui.div(ui.input_switch("trial_left_original", "Show the original on the left", value=left), class_="spv-compare-line")

    @reactive.Effect
    def _track_trial_left():
        value = safe_input(input, "trial_left_original", None)
        with reactive.isolate():
            if value is not None and _trial_left_original.get() != bool(value):
                _trial_left_original.set(bool(value))

    # ── The Tables section of the left panel (D-1397 to D-1400) ───────────────────────────────────────────────────
    def _open_plot_target() -> str | None:
        """The table the open plot reads (the tab in Exploration; with no tab the first plot, as the preview does), or None."""
        return _spec_table(_resolve_active_spec(_open_plot_id()))

    @reactive.Effect
    def _track_table_pick():
        """What the user clicks in the list becomes the pick (R2: the write is here, in an effect; it follows the input only, the rest is read isolated). A click on the table the open plot
        reads is following, not a pick (`tables_list.pick_from_choice`)."""
        choice = safe_input(input, "tables_pick", None)
        if choice is None:
            return
        with reactive.isolate():
            if _in_audit():
                return
            try:
                tables = _open_graph().collections()
            except Exception as exc:
                _reader_fault(exc, "_track_table_pick", "a table picked in the Tables list is not followed")
                return
            new = tables_list.pick_from_choice(choice, _open_plot_target(), tables)
            if table_pick.get() != new:        # R3: the write is guarded
                table_pick.set(new)

    @reactive.Effect
    def _clear_pick_on_tab():
        """D-1398: a click on a plot tab (the tab changes) shows that plot's own table, so a pick does not stay under another plot."""
        _exploration_subtab.get()
        with reactive.isolate():
            if table_pick.get() is not None:
                table_pick.set(None)

    @reactive.Effect
    def _mark_the_list():
        """The list marks the pick, else the table the open plot reads (D-1398). The radio is not drawn again for a click or a tab (R4): this effect moves its mark."""
        if _in_audit() or not bootloader.is_enabled("interactivity_enabled"):
            return
        marked = tables_list.marked_table(_picked_table(), _open_plot_target())
        with reactive.isolate():
            shown = safe_input(input, "tables_pick", None)      # what the page shows now; read isolated, so a click never runs this effect (R4)
        to_send = tables_list.mark_to_send(marked, shown)
        if to_send:
            ui.update_radio_buttons("tables_pick", selected=to_send, session=session)

    @reactive.Calc
    def _pick_holder() -> str | None:
        """The table picked in the Tables section while the plot area stands empty for it (D-1413: any picked table, whether a plot reads it or not), else None. A Calc: a pick that stays
        or goes draws the plot cells; a pick between two tables draws only the small holder."""
        return _picked_table()

    def _pick_holder_ui(table: str):
        """The empty plot area of a picked table: the plots built from it as buttons (D-1416), or "No plot for this table". Real buttons, named by the name of the plot tab; a click sends the plot id."""
        try:
            buttons = tables_list.plot_buttons(active_cfg().raw_config, tables_list.plots_of_table(_open_graph(), table))
        except RECIPE_CANNOT_OPEN:      # told by the gate; any other fault shows at this output (never a false "No plot for this table")
            buttons = []
        if not buttons:
            return ui.div(ui.p(tables_list.NO_PLOT_WORDS, class_="text-muted m-0"), class_="spv-no-plot-holder d-flex align-items-center justify-content-center")
        items = [ui.tags.button(label, type="button", class_="btn btn-sm btn-primary spv-pick-plot-btn",
                                onclick=f"Shiny.setInputValue('tables_open_plot', {{plot: {json.dumps(plot)}, at: Date.now()}}, {{priority: 'event'}});")
                 for plot, _group, label in buttons]
        return ui.div(ui.p(tables_list.PICK_PLOTS_WORDS, class_="text-muted"), ui.div(*items, class_="d-flex flex-wrap gap-2"), class_="spv-no-plot-holder spv-pick-plots p-3")

    @reactive.Effect
    def _open_plot_from_pick():
        """D-1416: a click on a plot button opens that plot's tab (its group, then the tab) with the plot's own table, so the pick ends. The write is guarded (R3); no plot opens without a click."""
        click = safe_input(input, "tables_open_plot", None)
        if not click:
            return
        with reactive.isolate():
            if _in_audit():
                return
            try:
                found = tables_list.plot_buttons(active_cfg().raw_config, [click.get("plot")])
            except Exception as exc:
                _reader_fault(exc, "_open_plot_from_pick", "a click on a plot of the picked table did not open it")
                return
            if not found:
                return
            plot, group, _label = found[0]
            if table_pick.get() is not None:
                table_pick.set(None)
            ui.update_navset("home_groups_nav", selected=f"group_{_bid(group)}", session=session)
            ui.update_navset(f"subtabs_{_bid(group)}", selected=f"subtab_{plot}", session=session)

    @reactive.Effect
    def _end_pick_on_reclick():
        """D-1415: a click on the tab of the plot that is already open ends the pick and brings the plot back (the page sends `tab_reclick` only for a click on the active tab, `tab_reclick.js`)."""
        if safe_input(input, "tab_reclick", None) is None:
            return
        with reactive.isolate():
            if not _in_audit() and table_pick.get() is not None:
                table_pick.set(None)

    @output
    @render.ui
    def tables_list_ui():
        """The list of the Tables section: every table of the recipe, the metadata included, tables only. Exploration only: Audit mode says where tables are chosen. The mark is read isolated
        (R4: the list does not read what it mounts); `_mark_the_list` moves it."""
        _home_visits.get()     # drawn again when HOME returns from another user space (HOME-RETURN-STATE)
        if not bootloader.is_enabled("interactivity_enabled"):
            return ui.div()
        if _in_audit():
            return ui.p(tables_list.AUDIT_NOTE, class_="spv-tables-note")
        try:
            entries = tables_list.tables_listed(_open_graph(), active_cfg().raw_config)
        except Exception as exc:      # told: the line in the place of the list carries the reason
            return ui.p(f"The tables of this recipe cannot be listed: {exc}", class_="spv-tables-note text-danger")
        if not entries:
            return ui.p("The recipe has no table.", class_="spv-tables-note")
        with reactive.isolate():
            marked = tables_list.marked_table(_picked_table(), _open_plot_target())
        choices = {
            e.id: ui.HTML(f'<span class="spv-table-name spv-two-lines" title="{_html.escape(e.label)}">{_html.escape(e.label)}</span>'
                          f'<span class="spv-table-note">{_html.escape(e.read_words)}</span>')
            for e in entries}
        return ui.div(ui.input_radio_buttons("tables_pick", label=None, choices=choices, selected=marked if marked in choices else None), class_="spv-tables-list")

    @output
    @render.ui
    def data_strip_ui():
        """The data choice "Table to view: Source | T1 | T2 | T3" and the source-table list (slice B, D-0016, D-0310). Exploration only: in Audit mode this output is empty, because
        the table shown follows the place chosen in "Path of the data" (slice 3a). It reads the mode only; the choice itself is read isolated (R4), and Exploration keeps its choice
        while Audit mode is open (HOM-08: the value is the reactive `data_view`)."""
        if not bootloader.is_enabled("interactivity_enabled") or _in_audit():
            return ui.div()
        _home_visits.get()     # drawn again when HOME returns from another user space: the browser would give back the radio as this output last drew it (HOME-RETURN-STATE)
        picked = _picked_table()      # a table picked in the Tables section (D-1397): T3 is greyed; this output is drawn again when the pick appears or goes (the radio itself is read isolated, R4)

        def _tier_label(label: str, sub: str, tooltip: str) -> object:
            return ui.HTML(
                f'<span title="{tooltip}">'
                f'{label}<br>'
                f'<span style="font-size:0.65em;color:#9ca3af;font-weight:400">{sub}</span>'
                f'</span>'
            )

        # PROVISIONAL (slice B, the coordinator's wording; the owner reads it): the texts of the data choice. The entries come from the recipe (`place_path`): Source, T1, each named T2 and named T3
        # on the path of the open plot (`T2: <ui_label>`, `T3: <ui_label>`, the id on hover, D-1461), and the T3 that equals the place the plot reads; with a table picked, the places of that table.
        sub_texts = {
            "SRC": ("as read from the file", "Source: one source table as read from its file with its declared types, before any step of the recipe. A second list names the source tables that feed this plot."),
            "T1": ("after tier 1", "T1: the table after the tier-1 steps of the recipe (cleaning, joins)."),
            "T2": ("a named place", "A named place the recipe writes after tier 1; it reads the table before it."),
            "T3": ("a named place", "A named place the recipe writes after a named T2; a plot may read it."),
            "PS": ("steps for one plot", "The place of the audit steps of one plot: it reads a named T3 and only that plot reads it."),
        }
        try:
            graph, raw = _open_graph(), active_cfg().raw_config
            plot = _open_plot_id()
            entries = place_path.table_choices(graph, raw, picked) if picked else (place_path.choices(graph, raw, plot) if plot and graph.has_node(f"P:{plot}") else [])
        except Exception as exc:
            _reader_fault(exc, "data_strip_ui", "the choices of what is shown are missing")
            entries = []
        data_choices = {}
        for entry in entries:
            if entry.value == place_path.T3_EQUAL:
                sub, tip = "the table the plot shows", f"T3: the table the open plot is drawn from. It equals {entry.equals}: the plot's recipe writes no steps of its own after it."
            else:
                sub, tip = sub_texts.get(entry.tier, ("", ""))
                if entry.hover:
                    tip = f"{tip} ({entry.hover})"
            data_choices[entry.value] = _tier_label(_html.escape(entry.text), sub, _html.escape(tip, quote=True))
        if not data_choices:
            # No plot is open yet (the first draw, before the tab is known) or the recipe has no plot: there is no place to choose from. A radio with no entry cannot be drawn (it raises), so
            # the strip says what to do; this output is drawn again when a plot is open or a table is picked. PROVISIONAL words.
            return ui.div(ui.tags.span("Open a plot or pick a table to choose what to view.", class_="text-muted spv-strip-label"), class_="theater-header-strip")
        with reactive.isolate():
            _cur_data_view = _exploration_view()        # the choice in force: what the rows, the label and the filters read
            seen = _clicks_seen.get("data_view", 0)
        radios = ui.input_radio_buttons(
            "data_view", label=None, choices=data_choices,
            selected=_cur_data_view if _cur_data_view in data_choices else None, inline=True)
        return ui.div(
            ui.div(
                ui.tags.span("Table to view:", class_="fw-semibold me-3 spv-strip-label"),
                ui.div(radios, data_click_of="data_view", data_seen_click=str(seen)),
                class_="d-flex align-items-center",
            ),
            ui.output_ui("source_table_ui"),
            class_="theater-header-strip spv-header-strip-rows",
        )

    # Slice B: what the radios and the switch of the header strip say is copied into the reactive values the handlers read
    # (`home_mode`, `data_view`, `source_table`, `_audit_compare`). An input that is not on the page (another workspace is open, or the
    # strip has no such row) reports nothing and changes nothing. The values are read isolated: each effect follows its input only, so a
    # value set from the server (a restored session, a rebuilt strip) is not undone by the older value of an input still on the page.
    # ONE effect for each control (AUDIT-PANEL-STALL-1): when one effect read the four, a change of any of them copied the OLD value of the others.
    # After a Restore (the server sets the mode to Audit) the page sent the new "Table to view" radio before the mode: the mode went back to
    # Exploration and to Audit again, the right panel was closed and opened within one redraw of the page, and its content stayed hidden and empty.
    @reactive.Effect
    def _track_mode_input():
        mode = safe_input(input, "home_mode", None)
        with reactive.isolate():
            if mode in ("exploration", "audit") and (mode == "exploration" or _audit_available()) and home_mode.get() != mode:
                home_mode.set(mode)

    # STRIP-CLICK-1: the count of the last click the app has taken from each control; each draw of the control carries it, and the page (keep_click.js) puts back a later click
    _clicks_seen: dict[str, int] = {}

    @reactive.Effect
    def _track_data_view_input():
        view = safe_input(input, "data_view", None)
        _clicks_seen["data_view"] = safe_input(input, "data_view_click", 0)
        with reactive.isolate():
            if (view == "SRC" or place_path.is_choice(view)) and data_view.get() != view:
                data_view.set(view)

    @reactive.Effect
    def _track_source_table_input():
        pick = safe_input(input, "source_table", None)
        _clicks_seen["source_table"] = safe_input(input, "source_table_click", 0)
        with reactive.isolate():
            if pick and source_table.get() != pick:
                source_table.set(pick)

    @reactive.Effect
    def _track_compare_input():
        compare = safe_input(input, "audit_compare", None)
        with reactive.isolate():
            if compare is not None and _audit_compare.get() != bool(compare):
                _audit_compare.set(bool(compare))

    # The right panel follows the mode in HOME (D-0375, D-0385): closed in Exploration, open in Audit mode, closed again when the user leaves
    # Audit mode. The other user spaces keep it open (D-0381). The rule is the pure function `frame_widths.right_panel_open`. The effect
    # follows the user space, the mode and the guide of the recipe (it stands in this panel, D-1655) only; it sends a change only when the answer differs from the one it sent last (R3), so a panel the
    # user opened by hand stays as she left it until the mode or the user space changes. Where the panel is not in the page (ADR-044) there
    # is nothing to drive.
    _right_panel_sent = {"open": None}
    _guide_open = reactive.Value("")      # what of the recipe stands in the right panel: its guide, the recipe, or nothing (recipe_guide_handlers.py sets it)

    @reactive.Effect
    def _drive_right_panel():
        space = safe_input(input, "sidebar_nav", frame_widths.HOME)
        mode = home_mode.get()
        home_right = bootloader.get_sidebar_config("home", "right").visible
        if not (home_right or bootloader.is_enabled("test_lab_enabled")):
            return
        if home_right:
            wanted = frame_widths.right_panel_open(space, mode, _audit_available(), _guide_open.get())
        else:
            wanted = space == frame_widths.TEST_LAB      # the panel is in the page for TEST_LAB only (D-1888)
        with reactive.isolate():
            if _right_panel_sent["open"] is wanted:
                return
            _right_panel_sent["open"] = wanted
        ui.update_sidebar("audit_sidebar", show=wanted)

    # P-B5 (PROVISIONAL, the coordinator's choice): a restored session that holds audit steps opens Audit mode, so that the user sees the
    # audited plot the steps were made for. The restore (`session_handlers._restore_session`) writes `t3_ghost_file` into `home_state`, and
    # only a restore does; this effect follows a change of it. A second restore of the same file does not change it, so it opens nothing.
    _seen_ghost_file = {"file": None}
    _restored_for = {"session": None}      # the session the band's note "Restored session" is about

    @reactive.Effect
    def _open_audit_mode_after_restore():
        if home_state is None:
            return
        ghost_file = home_state.get().get("t3_ghost_file")
        with reactive.isolate():
            previous, _seen_ghost_file["file"] = _seen_ghost_file["file"], ghost_file
            if not ghost_file or ghost_file == previous or not _audit_available():
                return
            restored = place_nodes(home_state.get().get("audit_pipeline", []) or [])
            if restored and home_mode.get() != "audit":
                home_mode.set("audit")
                ui.update_radio_buttons("home_mode", selected="audit")
            if restored and _audit_available():
                # slice 3a (PROVISIONAL): a restored session shows what the open tab's plot reads (nothing shown yet, the default), so that Send to Audit keeps writing at the open plot, and the
                # band says that the restored steps are applied (the design page proposed the first plot of the recipe: the plot area shows the open tab's plot, so the two would disagree)
                shown_item.set(None)
                _restored_for["session"] = home_state.get().get("session_id")
                restored_steps.set(len({n.get("id") for n in restored}))

    @reactive.Effect
    def _forget_restored_note_of_another_session():
        """The band's note belongs to one session: when the view is on another (a Restore, "Start a new session", other data) it says nothing about steps that are not applied there. The one
        place for it, whatever moved the view; it gives the same result before or after the effect above in one flush (R3)."""
        if home_state is None:
            return
        session_id = home_state.get().get("session_id")
        with reactive.isolate():
            if restored_steps.get() and session_id != _restored_for["session"]:
                restored_steps.set(0)

    # The shown item is forgotten when Audit mode is left or the recipe changes: it is not saved (D-0302), and a place of another recipe means nothing. Idempotent (R3).
    _shown_recipe = {"id": None, "mode": None}

    @reactive.Effect
    def _forget_shown_item():
        mode = safe_input(input, "home_mode", None)      # the control the user moves, not `home_mode`: see below
        recipe = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())   # "" (the prompt) is no recipe
        with reactive.isolate():
            changed = _shown_recipe["id"] is not None and recipe is not None and recipe != _shown_recipe["id"]
            if recipe is not None:
                _shown_recipe["id"] = recipe
            # only the USER's leave of Audit mode forgets: the control goes from "audit" to "exploration". `home_mode` is also set by the server (a restore sets it with the shown item), so it
            # does not say who changed it; the control does (found by `test_shiny_session_restore.py`)
            left = _shown_recipe["mode"] == "audit" and mode == "exploration"
            if mode is not None:
                _shown_recipe["mode"] = mode
            if left or changed:
                if shown_item.get() is not None:
                    shown_item.set(None)
                if restored_steps.get():
                    restored_steps.set(0)

    # STEPS CANNOT MIX ACROSS DATASETS (S1, M721 point 1; M727). An audit step is written at a table or plot BY NAME and was made on ONE main dataset of ONE recipe. The steps in the view belong to
    # the session the view is on (`home_state["session_id"]`, the register of the recipe on its main data). When the view moves to another session (another recipe, or other main data of the same
    # recipe, found on disk or by a Data Import), the steps of the session it leaves are SET ASIDE under its id and the steps of the session it comes to (set aside earlier in this page session)
    # come back, otherwise the view starts with none. Nothing is lost: a step is saved in its own session when it is applied (D-0302; D-0317, retired: its second half is replaced by D-0712). One mechanism for a recipe change and a data
    # change (before S1 two: one per recipe, and none for a change of data, found by `app/tests/test_audit_steps_survive_recipe_change.py` and by the pinning test of the gap). A change of the
    # metadata only is the SAME session: the steps stay (the metadata is updatable, M723 to M726). The words are PROVISIONAL.
    _steps_set_aside: dict = {}      # where the steps belong (`_steps_identity`) -> {"audit_pipeline": the applied steps, "plot_overrides": the seed pins}
    # W2: every session runs on its own flat copy of its template, so steps set aside for a session come back on the copy they were made on (the view runs that session's copy again).
    _steps_recipe = {"id": None}     # the recipe the last sync saw

    from app.modules.steps_aside import swap as _steps_swap

    def _steps_identity(state: dict, recipe_id: str | None) -> str:
        """Where the steps of `state` belong: its session id; with no session record (the user folder cannot be written) the recipe and the MAIN data (never the metadata)."""
        if state.get("session_id"):
            return state["session_id"]
        from app.modules.session_register import main_data_hash_of
        return f"recipe:{recipe_id}:{main_data_hash_of(state.get('data_files') or {})}"

    def _move_steps(cur: dict, fields: dict, new_session_id: str, new_recipe: str) -> tuple[dict, int, str | None]:
        """`(state, steps left, recipe left)` after the view got `fields` and moved to `new_session_id` of `new_recipe`: when it is another session the steps of the session left are set aside
        and those of the session entered come back.

        Reads and writes no reactive value: the caller sets the state and tells the user (`steps left` is the number of steps that were in the view and are now set aside). The state returned
        is `{**cur, **fields}` with the session id, and the steps of the session entered when the view moved."""
        prev_recipe, _steps_recipe["id"] = _steps_recipe["id"], new_recipe
        after = {**cur, **fields, "session_id": new_session_id}
        if prev_recipe is None and not cur.get("session_id"):
            return after, 0, None                                                # the first session of this page: nothing to leave
        prev_key, new_key = _steps_identity(cur, prev_recipe), _steps_identity(after, new_recipe)
        if prev_key == new_key:
            return after, 0, prev_recipe
        if not cur.get("session_id") and prev_key == _steps_identity({**after, "session_id": ""}, new_recipe):
            return after, 0, prev_recipe      # the view had no session id (a failed registration) and now gets one for the SAME recipe on the SAME main data: the steps stay
        leaving = list(cur.get("audit_pipeline", []) or [])
        n = len({node.get("id") for node in place_nodes(leaving)})
        # the seed pins (`plot_overrides`, by plot id) belong to the session as the steps do: two recipes may share a plot id (D-0771, D-1168)
        after = _steps_swap(after, {**cur, "audit_pipeline": leaving}, _steps_set_aside, prev_key, new_key, n)
        # the save that was restored belongs to the session left: kept, a later Continue of that session would be taken for no restore and the band would not say its steps are applied
        after = {**after, "t3_ghost_file": None, "t3_ghost_saved_at": None}
        return after, n, prev_recipe

    def _tell_steps_set_aside(n: int, prev_recipe: str | None, recipe: str, *, same_data: bool = False) -> None:
        """One plain notice when steps were set aside (`n` > 0). Isolated: `_notify` reads and sets the notification log."""
        if not n:
            return
        if prev_recipe is not None and prev_recipe != recipe:
            text = (f"The audit steps of the recipe '{prev_recipe}' ({n}) are not applied to '{recipe}': a step is written at a table or a plot by name, and another recipe can hold one of the "
                    f"same name. They are kept for '{prev_recipe}' and are back when you return to it.")
        elif same_data:
            text = steps_left_on_same_data_words(n, bootloader.is_enabled("session_management_enabled"))
        else:
            text = (f"The audit steps of the data that were loaded before ({n}) are not applied to the data now loaded: this is another session. They stay in the session of the earlier data "
                    "and are back when that data is loaded again; you can also restore them from the session panel.")
        with reactive.isolate():
            _notify(text, type="warning", duration=15)

    @output
    @render.ui
    def shown_band_ui():
        """The band above the data preview in Audit mode: what is shown, original or audited, how many other places are chosen but not shown (slice 3a; PROVISIONAL words). Its own
        output (R4): it reads the shown item, the choice and the steps, and mounts no input."""
        if not _in_audit():
            return ui.div()
        chosen = safe_input(input, "lineage_chosen", [])
        chosen = [chosen] if isinstance(chosen, str) else [c for c in (chosen or []) if isinstance(c, str)]
        try:
            lf, facts, shown = _audit_shown_table(with_trial=True)
        except SilentException:
            raise
        except Exception as exc:
            _reader_fault(exc, "shown_band_ui", "the line of the table shown cannot be given", TOLD_BY_THE_TABLE)
            shown = _audit_viewed_safe()
            if shown is None:
                return ui.div(ui.tags.span("What is shown cannot be told: the recipe cannot be read.", class_="spv-shown-band-line"), class_="spv-shown-band")
            name = _shown_name(shown)
            return ui.div(ui.tags.span(f"Shown: {name}. This table cannot be built now (see the table below).", class_="spv-shown-band-line"), class_="spv-shown-band")
        others = others_chosen(chosen, shown.place)
        lines = band_lines(_shown_name(shown), facts, others, shown.from_open_plot, restored_steps.get())
        # FLOW-1: while a trial exists, the band says it in words and is unmistakable (the amber tokens, a dashed frame); an item the tried step does not change says so
        extra = audit_try.band_trial_line(facts.state, audit_try.trial_has_state(trial_state.get()))
        if extra:
            lines = lines + (extra,)
        # the names of the other places chosen are the hover text of the line that counts them (information; the refusal of `audit_shown.selection_problem` stays)
        others_names = ", ".join(_place_name(c) for c in dict.fromkeys(chosen) if c != shown.place) if others else ""
        spans = [ui.tags.span(line, class_="spv-shown-band-line", title=others_names) if (others_names and "other place" in line) else ui.tags.span(line, class_="spv-shown-band-line") for line in lines]
        return ui.div(*spans, class_="spv-shown-band" + (" spv-shown-band-trial" if facts.state == TRIAL else ""), role="status")

    @output
    @render.ui
    def source_table_ui():
        """The second list of the strip: the source tables that feed the open plot, only while the Source choice is on. Reads the data choice, the
        open plot and the recipe; the pick itself is read isolated (R4: the list does not read what it mounts)."""
        if data_view.get() != "SRC":
            return ui.div()
        _home_visits.get()     # see data_strip_ui
        p_id = _open_plot_id()
        try:
            tables = _source_tables_of(p_id)
        except NoRecipeChosen:
            return ui.div()
        except Exception as exc:
            _report_plot_exception(exc, "RecipeGraph", f"source tables of plot '{p_id}'")
            return ui.div(ui.tags.small(f"The source tables of this plot cannot be listed: {exc}", class_="text-danger"),
                          class_="d-flex align-items-center")
        if not tables:
            return ui.div(ui.tags.small("No source table feeds this plot.", class_="text-muted"), class_="d-flex align-items-center")
        with reactive.isolate():
            picked = source_table.get()
            seen = _clicks_seen.get("source_table", 0)
        return ui.div(
            ui.tags.span("Source table:", class_="fw-semibold me-3 spv-strip-label"),
            ui.input_select("source_table", label=None, choices=tables, selected=picked if picked in tables else tables[0]),
            class_="d-flex align-items-center", data_click_of="source_table", data_seen_click=str(seen),
        )

    @output
    @render.ui
    def mode_caption_ui():
        """One line under the title and the mode control that says what the open mode does. Its own output (R4): it reads the mode, which the
        control it sits beside feeds, and the control itself is not redrawn by it."""
        if _in_audit():
            text = "Audit: your steps change the plot and the export, and are saved with the session."
        else:
            text = "Exploration: look at the data. Filters change the table you view, never a plot. Nothing here is saved."
        return ui.tags.small(text, class_="text-muted spv-mode-caption", title=text)

    @output
    @render.ui
    def compare_switch_ui():
        """The Compare switch, ONE for the whole plot area (a line above the group tabs, shared by all plots; above the lineage panel too, because that panel draws
        a moment after the mode changes and would push a switch below it down while the user is clicking it): only in Audit mode and with
        `comparison_mode_enabled`; absent otherwise, never greyed. It is not in the per-plot cell: each cell reads the compare value, and one input
        id would be mounted once per plot (R4). The value is read isolated, so the switch does not redraw itself."""
        # slice 3b: Compare belongs to a plot. While a table is shown (no plot is open) the switch is absent, not greyed. The open plot is the shim `active_home_subtab`, which this render
        # reads, so showing another plot DOES draw the switch again; its state is kept because `compare_on` is read isolated and is the value the new switch starts with.
        if not (_in_audit() and bootloader.is_enabled("comparison_mode_enabled") and active_home_subtab.get()):
            return ui.div()
        _home_visits.get()     # see data_strip_ui
        with reactive.isolate():
            compare_on = _audit_compare.get()
        return ui.div(
            ui.input_switch("audit_compare", "Compare with the original", value=compare_on),
            class_="spv-compare-line",
        )

    # ADR-045 R1: anchor_path.set() must not live inside dynamic_tabs render.
    # This effect reacts to the same inputs and writes with an idempotent guard.
    @reactive.Effect
    def _sync_anchor_path():
        opening_state.get()   # the opening stores the first table: look again when it finished
        try:
            coll_id = active_collection_id()
            anchor_dir = bootloader.get_app_folder("tables")
            out_path = tier1_path_for(anchor_dir, _open_recipe_id(), coll_id)
            if out_path.exists():
                new_val = str(out_path)
                if anchor_path.get() != new_val:
                    anchor_path.set(new_val)
        except Exception as exc:
            _reader_fault(exc, "_sync_anchor_path", "the first table of the recipe is not followed")

    # Data change detection — runs as a side-effect separate from dynamic_tabs render.
    # Reads data_analysis_recipe_id to react when the user switches data analysis recipes; computes source file
    # hashes, compares to stored data_batch_hash, warns if changed, and always writes
    # data_analysis_recipe_sha256 + data_batch_hash into home_state for session_manager.
    # What the effect told the user and has not told again (D-0050): it re-runs whenever a box it reads changes, so a failure
    # that lasts is told once; after a pass without it, the same failure is told again.
    _provenance_told: dict[str, str | None] = {"keys": None, "record": None}
    _skipped_told: dict = {"ids": None}      # the session folders left out at the last look-up, told once

    def _isolated_notify(text: str, type_: str, duration: int) -> None:
        with reactive.isolate():
            _notify(text, type=type_, duration=duration)

    def _tell_provenance_failure(stage: str, text: str, notify=None) -> None:
        if _provenance_told[stage] != text:
            _provenance_told[stage] = text
            with reactive.isolate():      # `_notify` reads and sets the notification log: the effect must not depend on it
                (notify or _notify)(text, type="error", duration=12)

    def _follow_session_copy(recipe_id: str, register, run) -> str | None:
        """W2: after the register of the session of this data is found or made, the view runs THAT session's flat copy of the template (D-0954, D-0999). Returns the recipe hash of the
        copy the view runs now (None when there is no register). The run is changed only when it is another session's or another copy: a change of copy is published (the run version
        and the data trigger), told in one line, and every reader looks again. A copy that cannot be used is never replaced by the template (D-0960): the run is forgotten and HOME's
        theater says why at the next read. Isolated: it writes reactive values (R2, R3: only when something changed)."""
        from app.modules import recipe_copy as _rc
        from app.modules import session_register as _sr
        record = _sr.copy_record(register) if register else None
        if record is None:
            return None
        if run is not None and run.content_sha256 == record.get("content_sha256") and run.session_id == register["session_id"]:
            return run.sha256
        try:
            new_run = session_manager.run_of_session(register)      # W4a (D-1034): the session's own copy, in its folder, is the file that runs
        except _rc.CopyError:
            orchestrator.set_recipe_run(recipe_id, None)
            return None
        orchestrator.set_recipe_run(recipe_id, new_run)
        if _rc.other_text(run, new_run):
            with reactive.isolate():
                if recipe_run_version is not None:
                    recipe_run_version.set(recipe_run_version.get() + 1)
                if data_refresh_trigger is not None:
                    data_refresh_trigger.set(data_refresh_trigger.get() + 1)
                _notify(f"The data now read belongs to the session '{register.get('label') or register['session_id']}': the view runs that session's copy of the template "
                        f"(taken {str(record.get('taken_at') or '')[:10]}).", type="message", duration=10)
        return new_run.sha256

    _new_session_outcome = reactive.Value(None)      # (recipe id, the session made or "") each time the sync was to make a new one

    @reactive.Effect
    def _sync_session_provenance():
        if home_state is None:
            return
        # issue #38: this @reactive.Effect runs unconditionally once registered, regardless of
        # which workspace/accordion is visible — not gated behind the dynamic_tabs() Home
        # branch like most other calls here. Must not raise when there is no usable recipe.
        data_analysis_recipe_id = recipe_choice(safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        if not data_analysis_recipe_id:
            return
        if data_refresh_trigger is not None:
            data_refresh_trigger.get()      # S5: an upload or a Restore changes which files this view reads (the per-session mapping of the orchestrator): look again
        if recipe_run_version is not None:
            recipe_run_version.get()      # W2: and which session's copy of the template it runs
        _new_asked, _made = orchestrator.wants_new_session(data_analysis_recipe_id), ""      # for a step held for the new session (trial_handlers)
        try:
            from app.modules.session_manager import SessionManager as _SM
            from app.modules.session_manager import extract_primary_keys, data_source_of, files_now, found_on_disk_notice
            from app.modules.session_data import session_intake
            # One read of the data files gives both the batch hash and the per-file hashes the Restore compares (G1: a session is restored only on its own data).
            from utils.table_keys import batch_hash_of as _batch_hash_of
            # W2 (D-0954, D-0975): the view runs the flat copy of the template of the session of this data (`recipe_file` opens it at the first read: found, or imported now)
            _run = orchestrator.recipe_run(data_analysis_recipe_id)
            # item 633: which session is meant where several hold the same data: the one this view is on; after "Start a new session" no earlier one
            _wants_new = orchestrator.wants_new_session(data_analysis_recipe_id)
            new_data_files = files_now(orchestrator, data_analysis_recipe_id)
            new_dbh = _batch_hash_of({k: v["sha256"] for k, v in new_data_files.items()}) if new_data_files else ""
            data_analysis_recipe_path = orchestrator.recipe_file(data_analysis_recipe_id)
            new_msig = _SM.compute_data_analysis_recipe_sha256(data_analysis_recipe_path) if data_analysis_recipe_path.exists() else ""
            new_pks = extract_primary_keys(active_cfg().raw_config)

            cur = home_state.get()
            _prefer = orchestrator.session_of(data_analysis_recipe_id) or (None if _wants_new else cur.get("session_id") or None)
            prev_dbh = cur.get("data_batch_hash") or ""
            prev_msig = cur.get("data_analysis_recipe_sha256") or ""
            # Only warn if the SAME data analysis recipe's source files changed.
            # A data analysis recipe switch (different data_analysis_recipe_sha256) naturally has a
            # different data_batch_hash — that's expected, not an alert.
            same_data_analysis_recipe = prev_msig and prev_msig == new_msig
            if same_data_analysis_recipe and prev_dbh and prev_dbh != new_dbh:
                # The keys of the view are computed once (`_data_analysis_recipe_keys`): unless an import of this
                # session recomputed them, the tables on screen still come from the earlier files.
                try:
                    with reactive.isolate():
                        view_dbh = _data_analysis_recipe_keys().data_batch_hash
                except Exception as exc:
                    _reader_fault(exc, "_sync_session_provenance", "the data of the view is not compared with the data that changed", TOLD_BY_THE_TABLE)
                    view_dbh = None
                _words = data_change_notice_for(cur.get("data_files"), new_data_files, view_dbh, new_dbh)      # walk W6: a hash that differs is not always a file that changed
                if _words:
                    with reactive.isolate():
                        _notify_data_changed("⚠️ " + _words, type="warning", duration=12)
            # The session of this recipe on this main data (S1, M727): found, or made; the folder is named by a stable id, never by a key made of hashes. Other main data is another session.
            # A change of the recipe hash or of the metadata file is recorded in the register; nothing else of it changes.
            new_session_id, register = "", None
            if new_msig and new_dbh and session_manager is not None:
                try:
                    # S4: where the files came from, recorded in the register: opened at the recipe's place, delivered by a pipeline or carried by a bundle, unless this view reads
                    # a copy the app kept of an upload (S5: the per-session mapping of THIS recipe, used for a file only while the file read still has that hash; the record of
                    # an upload therefore never labels a table of another recipe, finding F4 of the S4 review).
                    if _run is not None and _run.session_id and session_manager.find_session(data_analysis_recipe_id, new_data_files, _run.content_sha256, prefer=_prefer, only_prefer=_wants_new) is None:
                        # W2, D-1006: the data now read has no session yet, and the view still runs the copy of the session of the data it read before (a file changed on disk):
                        # the new session starts from the template as it is now, never from another session's copy
                        orchestrator.set_recipe_run(data_analysis_recipe_id, None)
                        _run = orchestrator.recipe_run(data_analysis_recipe_id)
                    register = session_manager.ensure_register(data_analysis_recipe_id, new_data_files, copy=_run, prefer=_prefer, new=_wants_new,
                                                           recipe_name=((active_cfg().raw_config.get("info") or {}).get("ui_label") or None),
                                                           source=data_source_of(orchestrator, data_analysis_recipe_id),
                                                           intake=session_intake(orchestrator.session_files(data_analysis_recipe_id)) or None)
                    new_session_id = (register or {}).get("session_id", "")
                    if new_session_id:
                        orchestrator.use_session(data_analysis_recipe_id, new_session_id)
                        if _wants_new and set(orchestrator.dataset_schemas(data_analysis_recipe_id)) <= set(orchestrator.session_files(data_analysis_recipe_id)):
                            orchestrator.new_session_complete(data_analysis_recipe_id)
                    if _wants_new and session_manager.created_register and session_manager.earlier_on_same_data:
                        with reactive.isolate():
                            _notify_session(new_session_made_words(session_manager.earlier_on_same_data, bootloader.is_enabled("session_management_enabled")), type="message", duration=15)
                    # W4a (D-1034): the view reads the session's OWN copies of its data from now on (the same bytes as the intake copies it read; the intake copies are removed)
                    if session_manager.follow_session_data(orchestrator, data_analysis_recipe_id, register):
                        new_data_files = files_now(orchestrator, data_analysis_recipe_id)
                    new_msig = _follow_session_copy(data_analysis_recipe_id, register, _run) or new_msig
                    if session_manager.metadata_change:
                        # S7, D-1017: the metadata the session reads changed (an upload, a reload that reads the recipe's own file again, a Restore): one plain line, and a record in the audit log
                        from app.modules.metadata_update import metadata_change_line
                        from app.modules.audit_log_use import record_metadata_change
                        _change = dict(session_manager.metadata_change)
                        with reactive.isolate():
                            _notify(metadata_change_line(_change), type="message", duration=15)
                            _log_warning = record_metadata_change(session_manager.location_4, {**cur, "session_id": new_session_id, "data_analysis_recipe_sha256": new_msig,
                                                                                               "data_batch_hash": new_dbh}, data_analysis_recipe_id, _change)
                            if _log_warning:
                                _notify(_log_warning, type="warning", duration=10)
                    if session_manager.found_on_disk:
                        # S4: a file at the recipe's place is not the one an earlier session was made on: said once, in the user's words (name and date first); the event is in the new session
                        with reactive.isolate():
                            _notify("⚠️ " + found_on_disk_notice(session_manager.found_on_disk), type="warning", duration=20)
                    _provenance_told["record"] = None
                    _skipped = [i["session_id"] for i in getattr(session_manager, "skipped_registers", [])]
                    if _skipped and _skipped != _skipped_told["ids"]:
                        _skipped_told["ids"] = _skipped
                        with reactive.isolate():
                            _notify("⚠️ " + notice(f"{len(_skipped)} stored session folder(s) could not be used and were left out when this session was looked up ({', '.join(_skipped[:3])}"
                                                   f"{', ...' if len(_skipped) > 3 else ''})", left_out_remedy(bootloader.is_enabled("session_management_enabled"))),
                                    type="warning", duration=12)
                except Exception as exc:
                    # the record could not be read or written: the view stays on the session it was on while the data and the recipe are the same (the steps are not taken away because of a disk error)
                    if cur.get("data_batch_hash") == new_dbh and _steps_recipe["id"] in (None, data_analysis_recipe_id):
                        new_session_id = cur.get("session_id") or ""
                    from app.modules.session_manager import DuplicateSessions as _DuplicateSessions
                    if isinstance(exc, SessionChangedElsewhere):      # item 665: this page reads older metadata than the session holds: they are not written back
                        with reactive.isolate():
                            _refuses_changed()
                    elif isinstance(exc, _DuplicateSessions):
                        # D-1325, D-1339: several sessions on this data (identical or not). Not a disk error: the line of the exception says what to do, with no suffix about the folder. It is the result line of the
                        # session panel (one fixed id), so the Restore of one of the sessions replaces it (rules: "Result lines of the panels")
                        _tell_provenance_failure("record", "⚠️ " + str(exc), _notify_session)
                    else:
                        _tell_provenance_failure("record", "⚠️ " + notice(
                            "The record of this session could not be written, so the session cannot be exported or restored", "check that the user data folder can be written, then change "
                            "the recipe or data box again (the record is written again at every change)", exc))
            fields = {"data_analysis_recipe_sha256": new_msig, "data_batch_hash": new_dbh, "data_files": new_data_files, "primary_keys": new_pks}
            target, steps_left, left_recipe = _move_steps(cur, fields, new_session_id, data_analysis_recipe_id)
            if target != cur:
                home_state.set(target)
            _made = new_session_id if register is not None else ""
            _tell_steps_set_aside(steps_left, left_recipe, data_analysis_recipe_id, same_data=cur.get("data_batch_hash") == new_dbh)
            # Small point 3: the same recipe on the same main data REOPENS the same session. Told ONCE, when the view arrives at it (an opening, or a change of the data back to data it knew),
            # and only when the session holds saved audit steps; not at every sync. PROVISIONAL words.
            if new_session_id and new_session_id != (cur.get("session_id") or "") and register is not None:
                saved = sum(len(a.get("saves") or []) for a in register.get("audits") or [])
                if saved:
                    with reactive.isolate():
                        _notify(reopened_words(bootloader.is_enabled("session_management_enabled")), type="message", duration=15)
            _provenance_told["keys"] = None
        except Exception as exc:
            with reactive.isolate():
                # the keys of the new recipe could not be computed: the steps of the recipe left must not stay in the view of another one (a step is written by name)
                cur_state = home_state.get()
                if _steps_recipe["id"] not in (None, data_analysis_recipe_id):
                    moved, steps_left, left_recipe = _move_steps(cur_state, {}, "", data_analysis_recipe_id)
                    if moved != cur_state:
                        home_state.set(moved)
                    _tell_steps_set_aside(steps_left, left_recipe, data_analysis_recipe_id)
            from app.modules.recipe_copy import CopyError as _CopyError, SeveralSessions as _SeveralSessions
            if isinstance(exc, _CopyError) and not isinstance(exc, _SeveralSessions):
                return      # W2: the session's copy of the template cannot be used; HOME's theater says why (`view_data_status`), nothing else is told twice. More than one session of this data is told here too: it is an error state the user must act on (D-0999)
            if isinstance(exc, _SeveralSessions):
                # D-1339: not a failure to compute keys: several sessions hold this data and the app opens none. The line of the exception says what to do (continue one from the list); it is the
                # result line of the session panel, like the same state found by the record above, so the Restore of one of the sessions replaces it
                _tell_provenance_failure("keys", "⚠️ " + str(exc), _notify_session)
                return
            _tell_provenance_failure("keys", "⚠️ " + notice(
                "The recipe and data keys of this session could not be computed, so audit steps cannot be saved and a saved "
                "session cannot be compared until they can", "check that the recipe file and the data files can be read, "
                "then pick the recipe again", exc))
        finally:
            if _new_asked:
                _new_session_outcome.set((data_analysis_recipe_id, _made))

    # THE OPEN PLOT (slice 3b, D-0657). `active_home_subtab` and `home_state["active_plot_subtab"]` are what every reader of "the open plot" reads (the filter form, the right panel,
    # the dialog, the badge). In Exploration it is the plot tab; in Audit mode there are no plot tabs, it is the plot SHOWN ("" while a table is shown, nothing is open then).
    def _set_open_subtab(val: str, shown_place: str | None = None) -> None:
        """Write the open plot to both the shim and home_state.active_plot_subtab, and the node of the item shown in Audit mode to home_state.audit_shown_place (None in Exploration).

        Phase 22-J: per-plot T3 stacks key off home_state.active_plot_subtab, so we mirror every shim update there. Idempotent guard avoids loops. The right panel (`audit_stack`) reads
        `audit_shown_place`: it follows the item shown, a plot or a table (slice 3b)."""
        with reactive.isolate():
            if active_home_subtab.get() != val:
                active_home_subtab.set(val)
            if home_state is not None:
                cur = home_state.get()
                if (cur.get("active_plot_subtab") or "") != val or cur.get("audit_shown_place") != shown_place:
                    home_state.set({**cur, "active_plot_subtab": val, "audit_shown_place": shown_place})

    # Phase 21-B/D: Track active plot sub-tab across all group navsets (Exploration only: Audit mode has no tabs, the navsets are not on the page).
    # Polls subtabs_{safe_sub_id} for the active group first, then all others.
    @reactive.Effect
    def _track_active_home_subtab():
        if _in_audit():
            return
        cfg = active_cfg()
        groups = cfg.raw_config.get("analysis_groups", {})
        active_group = safe_input(input, "home_groups_nav", None)

        def _set_active(val: str) -> None:
            with reactive.isolate():
                if _exploration_subtab.get() != val:
                    _exploration_subtab.set(val)
            _set_open_subtab(val)

        for group_id in groups:
            safe_sub_id = _bid(group_id)
            # Prioritise the active group's subtab
            if active_group and active_group != f"group_{safe_sub_id}":
                continue
            val = safe_input(input, f"subtabs_{safe_sub_id}", None)
            if val:
                _set_active(val)
                return
        # Fallback: accept any non-None subtab value from groups
        for group_id in groups:
            safe_sub_id = _bid(group_id)
            val = safe_input(input, f"subtabs_{safe_sub_id}", None)
            if val:
                _set_active(val)
                return
        # No-groups fallback: check the default synthetic group subtab
        val = safe_input(input, "subtabs_default_group", None)
        if val:
            _set_active(val)
            return

    @reactive.Effect
    def _track_held_plot():
        """The plot shown is the plot held (D-1423); a table in its lineage keeps it; a table outside its lineage, or leaving Audit mode, lets it go. Idempotent (R3)."""
        if not _in_audit():
            new = None
        else:
            shown = _audit_viewed_safe()
            if shown is None or shown.nothing_chosen:
                return
            with reactive.isolate():
                if shown.shown_plot:
                    new = shown.shown_plot
                else:
                    try:
                        new = plot_kept_above(_open_graph(), shown.place, held_plot.get())
                    except Exception as exc:      # the recipe cannot be opened now: no plot is kept; the gate or the session panel says why; any other fault is told
                        _reader_fault(exc, "_track_held_plot", "the plot kept above the table shown is not known")
                        new = None
        with reactive.isolate():
            if held_plot.get() != new:
                held_plot.set(new)

    @reactive.Effect
    def _sync_open_plot():
        """The open plot follows the mode (slice 3b). Audit mode: the plot shown (the default plot when nothing is shown, "" while a table is shown). Back in Exploration: the tab it had.
        The tracker above writes the open plot in Exploration at once; this effect makes the change of mode (and of the shown item) reach every reader."""
        if _in_audit():
            shown = _audit_viewed_safe()
            _set_open_subtab(open_subtab_of(shown), shown.place if shown is not None and not shown.nothing_chosen else None)
        else:
            _set_open_subtab(_exploration_subtab.get(), None)

    def _preview_lf(spec, p_id):
        """The lazy table the data preview shows the head of: the view's table, then (Audit mode, T3) the audited steps, or (Exploration) the
        filters built on this view. The grid and the badge's row count both read it, so the count is the count of what the grid is cut from
        (D-0488). Raises what the table raises (an audit step that cannot run, a read error): each caller decides what to show."""
        asked = shown_rows_now(shown_rows, _rows_key)
        if asked is not None:
            return asked.rows.lazy()      # "Show these rows": the rows a line under the figure names, never a filter and never exported
        lf = _resolve_active_lf(spec, with_trial=True)       # the preview shows the trial where the step being tried changes the table (FLOW-1)
        # ADR-098 (issue #56), D-0311: exploration filters change the table of the view shown (Source, T1, T2 or T3), never saved and
        # never a plot. They do not exist in Audit mode, where T3 is the audited table.
        # PLOT-TABLE-ORDER-1: in Audit mode the T3 table is the table of the audit copy (`_resolve_active_lf`): the plot's table after the audit steps of every tier,
        # the same table as the audited plot and the results bundle. A step that cannot run raises (`AUDIT_ERRORS`): it is shown below in the table's place and in the
        # Alerts panel, never skipped.
        if not _in_audit():
            # review F3: only the filters built on this very view; one built on another table is not applied, whatever the clearing effect did
            lf = _apply_filter_rows(lf, _applied_for_view())
        return lf

    def _dropped_columns(p_id: str | None) -> list[str]:
        """The columns the committed audit steps of this plot drop (a column drop written at any tier it is built from): what the audited table no longer has."""
        return [str((n.get("params") or {}).get("column")) for n in _audit_nodes_for(p_id) if n.get("node_type") == "drop_column" and (n.get("params") or {}).get("column")]

    def _chooser_key(p_id: str | None) -> str | None:
        """The key of the table the column chooser is built for: everything `home_col_selector_ui` depends on (the open recipe and the data it
        was built on, the plot, the data choice, the source table, the audited drops of Audit mode on T3). The chooser emits it with itself
        and the badge compares it with the key of the table now shown; one function gives both, so they cannot differ (D-0050). The recipe
        part is the id the keys are computed for and the two hashes of `_data_analysis_recipe_keys` (the same reactive source the tables are
        read through, so a recipe switch or a data refresh changes it and the chooser, which calls this function, depends on it): after a
        switch of recipe the old plot id and the old names must not be taken for the new table's. When the recipe keys cannot be read there
        is NO key (None): a failed key must never equal another key, or a hidden-columns sentence could be said about the wrong table
        (D-0050). The table's place shows why the recipe cannot be read."""
        try:
            keys = _data_analysis_recipe_keys()
            recipe_part = f"{safe_input(input, 'data_analysis_recipe_id', '')}@{keys.data_analysis_recipe_sha256[:12]}:{keys.data_batch_hash[:12]}"
        except Exception as exc:
            _reader_fault(exc, "_chooser_key", "the column chooser cannot be tied to its table", TOLD_BY_THE_TABLE)
            return None
        if _in_audit():
            # Audit mode (slice 3a): the table is the one SHOWN. The key of the view holds the table, its tier and the digest of its columns; the signature of the audit steps is added so
            # that another set of steps (another table, maybe other columns) is another chooser.
            try:
                audited = repr(nodes_signature(_committed_place_nodes()))
            except Exception as exc:
                _reader_fault(exc, "_chooser_key", "the column chooser cannot be tied to the audit steps", ())
                audited = "?"
            # no quotation mark in the key: it travels in an HTML attribute (the chooser emits it with itself)
            return "|".join((recipe_part, "audit", repr(_current_view_key()).replace("'", ""), audited.replace("'", "")))
        picked = _picked_table()
        view = _exploration_view()
        try:
            table = _effective_source_table(p_id) if view == "SRC" else (picked or "")
        except Exception as exc:
            _reader_fault(exc, "_chooser_key", "the column chooser cannot be tied to its table")
            table = ""
        audit_t3 = _in_audit() and view == "T3"
        # the columns the audit steps drop from this table: the chooser is built again when they change (a filter does not change its columns)
        drops = ",".join(sorted(_dropped_columns(p_id))) if audit_t3 else ""
        # in Audit mode the T1 and T2 views are the audit copy's tables: another set of audit steps is another table (and another list of columns)
        audited_view = ""
        if _in_audit() and view in ("T1", "T2"):
            try:
                audited_view = repr(nodes_signature(_committed_place_nodes()))
            except Exception as exc:
                _reader_fault(exc, "_chooser_key", "the column chooser cannot be tied to the audit steps", ())
                audited_view = "?"
        return "|".join((recipe_part, str(p_id), view, str(table), "audit" if audit_t3 else "view", drops, audited_view))

    @output
    @render.ui
    def home_data_preview_badge():
        """What the data preview shows now (issue #17). Its own output: a filter change redraws only
        this badge, not the table. Reads the data choice, the mode and the active plot."""
        asked = shown_rows_now(shown_rows, _rows_key)
        if asked is not None:      # "Show these rows": nothing about another table stands above them
            if asked.trial:      # as every table of a trial: the label, the words and the look of the trial
                return _badge_ui(ViewBadge("PLOT", TRIAL_LABEL, (audit_try.TRIAL_WORDS, rows_note(asked, _all_rows())), "trial"))
            return ui.div(ui.tags.span(rows_note(asked, _all_rows()), class_="spv-view-note"), class_="spv-view-badge-row")
        p_id = _open_plot_id()
        spec = _resolve_view_spec(p_id)
        if not bootloader.is_enabled("interactivity_enabled"):
            # no view choice and no column chooser here, but the preview still says how many rows the table has (D-0488)
            try:
                note = row_count_note(int(_preview_lf(spec, p_id).select(pl.len()).collect().item()),
                                      bool(safe_input(input, "preview_all_rows", False)))
            except Exception as exc:
                _reader_fault(exc, "home_data_preview_badge", "the row count of the table is not shown", TOLD_BY_THE_TABLE)
                note = None
            return ui.div(ui.tags.span(note, class_="spv-view-note"), class_="spv-view-badge-row") if note else ui.div()
        shown_item_view = None
        audit_state = None          # Audit mode: True when the table shown is the audited one, False when it is the original (T1 and T2 only)
        audit_steps = _audited_step_count(f"subtab_{p_id}" if p_id else None)
        equals, place_text = "", ""
        tried_here = False
        if _in_audit():
            # Audit mode (slice 3a): the badge describes the item SHOWN, not the open plot's table
            shown_item_view = _audit_viewed_safe()
            if shown_item_view is None or shown_item_view.nothing_chosen or not shown_item_view.table:
                return ui.div()
            equals, place_text = _badge_words(shown_item_view.choice, shown_item_view.data_place)
            audit_steps = _audited_step_count(f"subtab_{shown_item_view.shown_plot}") if shown_item_view.shown_plot else 0
            view = "SRC" if shown_item_view.tier == "Source" else shown_item_view.tier
            try:
                shown_state = _audit_shown_table(with_trial=True)[1].state
                audit_state = (shown_state == AUDITED) if view in ("T1", "T2", "T3") else None
                tried_here = shown_state == TRIAL
            except Exception as exc:
                _reader_fault(exc, "home_data_preview_badge", "the badge does not say whether the table is audited", TOLD_BY_THE_TABLE)
                audit_state = None
        else:
            view_value = _exploration_view()
            view = "SRC" if view_value == "SRC" else ("T3" if view_value[:3] == "PS:" else view_value[:2]) if view_value[:3] in ("T2:", "T3:", "PS:") else view_value
            node = _place_of_choice(spec, view_value)
            equals, place_text = _badge_words(view_value, node)
        try:
            if view == "SRC" and shown_item_view is not None:
                table = shown_item_view.table
            else:
                table = _effective_source_table(p_id) if view == "SRC" else None
        except Exception as exc:      # the table itself says why it cannot be shown; any other fault is told
            _reader_fault(exc, "home_data_preview_badge", "the source table is not named in the badge")
            table = None
        # D-0488: rows and hidden columns of exactly the table the grid is cut from. A table that cannot be built gives no sentence: the grid
        # shows (and reports) the error in the table's place, the badge stays quiet so that the error is neither hidden nor repeated.
        total_rows, hidden = None, 0
        try:
            lf = _preview_lf(spec, p_id)
            total_rows = int(lf.select(pl.len()).collect().item())   # a lazy count: the table is not held in memory
            chosen = safe_input(input, "preview_col_selector", None)
            # The chooser's value says nothing about the table it was built for, so the chooser carries the key of that table (a hidden input
            # that comes back with it, `_chooser_key`). Right after a switch of table or plot tab (one to two seconds) the chooser still
            # belongs to the PREVIOUS table: its names may all exist in the new one, and "N columns hidden" would say that the user hid columns
            # he did not hide (D-0050). Only a chooser built for the table now shown is read.
            built_for = safe_input(input, "preview_col_selector_key", None)
            now_key = _chooser_key(p_id)
            if chosen and isinstance(chosen, (list, tuple)) and now_key is not None and built_for == now_key:
                names = lf.collect_schema().names()
                kept = [c for c in names if c in chosen]
                # an empty choice shows every column, as the grid does
                hidden = 0 if not kept else len(names) - len(kept)
        except Exception as exc:      # the grid shows the error of a table that cannot be built; any other fault is told
            _reader_fault(exc, "home_data_preview_badge", "the rows and hidden columns of the table are not counted", TOLD_BY_THE_TABLE)
            total_rows, hidden = None, 0
        badge = view_badge(view, equals, len(_applied_for_view()), place_text=place_text,
                           mode="audit" if _in_audit() else "exploration", audited_steps=audit_steps,
                           source_table=table, total_rows=total_rows, all_rows=bool(safe_input(input, "preview_all_rows", False)),
                           hidden_columns=hidden, audit_view=audit_state if _in_audit() else _audit_view_state(spec, view),
                           # FLOW-1: the table shown is the TRIAL (the step being tried, not applied): the badge says so in its label and its note, in the amber of the audited tables with a dashed frame (the label is the signal, not the colour)
                           trial_words=audit_try.TRIAL_WORDS if tried_here else None)
        return _badge_ui(badge)

    @output
    @render.text
    def filters_target_text():
        """What follows "Filters" in the heading of the left panel: the place and the table the filters act on, in the words of "Table to view" (in Audit mode: of the item shown, whose table
        the filters stage a condition on). In Audit mode the places and the plot choice are those a Try would act on (`trial_places`, `step_reach`, as the Try itself reads them): the chosen places
        when more than one, the plot when the step is for one plot only; nothing is named when a Try would refuse the choice. Empty while no table can be named. Its own output (R4): it mounts no input."""
        if not bootloader.is_enabled("interactivity_enabled"):
            return ""      # there is no filter form to name a table for
        try:
            graph, raw = _open_graph(), active_cfg().raw_config
            if _in_audit():
                shown = _audit_viewed_safe()
                if shown is None or shown.nothing_chosen or not shown.table:
                    return ""
                chosen = step_reach.chosen_of(safe_input(input, "lineage_chosen", []))
                places = step_reach.places_of_trial(shown.place, chosen)
                if chosen:
                    lineage, _ = _lineage_calc()
                    if lineage is None:
                        return ""
                    places, problem = audit_try.trial_places(shown.place, chosen, graph, lineage)
                    if problem:
                        return ""
                reach = step_reach.effective_choice(graph, places, safe_input(input, "step_reach", step_reach.ALL))
                if step_reach.choice_problem(graph, places, reach):
                    return ""
                plot = step_reach.plot_of_choice(reach)
                if plot:
                    return filters_only_plot(step_reach.plot_label_of(raw, plot))
                if len(places) > 1:
                    return filters_places([_place_name(p) for p in places])
                table = shown.table
                words = "Source" if shown.tier == "Source" else (place_path.place_text(graph, raw, shown.data_place) if shown.data_place else "")
            else:
                picked = _picked_table()
                plot = _open_plot_id()
                if picked:
                    entries, table = place_path.table_choices(graph, raw, picked), picked
                elif plot and graph.has_node(f"P:{plot}"):
                    entries, table = place_path.choices(graph, raw, plot), graph.plot_table(plot)
                else:
                    return ""
                view = _exploration_view()
                words = next((e.text for e in entries if e.value == view), "")
                if view == place_path.SRC:
                    table = _effective_source_table(plot) or ""
            label = next((e.label for e in tables_list.tables_listed(graph, raw) if e.id == table), "")
        except SilentException:
            raise
        except Exception as exc:
            _reader_fault(exc, "filters_target_text", "the heading of the Filters panel does not name the table", TOLD_BY_THE_TABLE)
            return ""
        return filters_target(words, label)

    @output
    @render.text
    def home_data_preview_title():
        """Accordion title; states the 100-row cap unless 'All rows' is on. Reads only preview_all_rows (ADR-045 R4)."""
        caps = "" if safe_input(input, "preview_all_rows", False) else f" (max. first {PREVIEW_ROW_LIMIT} rows)"
        asked = shown_rows_now(shown_rows, _rows_key)
        if asked is not None:
            return rows_title(asked, _all_rows())
        if _in_audit():
            # Audit mode: the title names the item shown (slice 3a), in the words of the lineage panel
            shown = _audit_viewed_safe()
            if shown is not None and not shown.nothing_chosen and shown.table:
                trial_word = ""
                try:
                    if trial_state.get() is not None and _audit_shown_table(with_trial=True)[1].state == TRIAL:
                        trial_word = " (TRIAL, not applied)"
                except Exception as exc:
                    _reader_fault(exc, "home_data_preview_title", "the title does not say that the table is a trial", TOLD_BY_THE_TABLE)
                    trial_word = ""
                return f"Data Preview: {_shown_name(shown)}{trial_word}{caps}"
        picked = _picked_table()
        if picked:
            try:
                label = next(e.label for e in tables_list.tables_listed(_open_graph(), active_cfg().raw_config) if e.id == picked)
            except Exception:      # cosmetic: the title names the table by its id when its label cannot be read (the Tables list tells why it cannot be listed)
                label = picked
            return f"Data Preview: {label}{caps}"
        return "Data Preview" + caps

    # Phase 21-D/F: Data preview — scoped to the table the active plot reads, with filters + col selector.
    @output
    @render.data_frame
    def home_data_preview():
        """Preview for the table the active plot reads. Applies committed filters + col selector.
        PREVIEW-ALLROWS-1: capped at 100 rows by default; toggle 'preview_all_rows' to uncap."""
        p_id = _open_plot_id()
        spec = _resolve_view_spec(p_id)

        try:
            lf = _preview_lf(spec, p_id)
            # PREVIEW-ALLROWS-1: respect the "Show all rows" toggle; default 100-row cap.
            show_all = safe_input(input, "preview_all_rows", False)
            df = lf.collect() if show_all else lf.head(PREVIEW_ROW_LIMIT).collect()

            # Apply column visibility selection (Phase 21-F-4) — preview-only filter
            visible = safe_input(input, "preview_col_selector", None)
            if shown_rows_now(shown_rows, _rows_key) is None and visible and isinstance(visible, (list, tuple)):      # the named rows are shown with all their columns (their ids)
                visible_cols = [c for c in visible if c in df.columns]
                if visible_cols:
                    df = df.select(visible_cols)

            # summary off: the grid counts the table it is handed (the first 100 rows), so "of 100" would read as the table's total; the badge says the size (D-0488)
            return render.DataGrid(exact_times_as_text(df), filters=False, height="300px", summary=False)
        except NoRecipeChosen:
            return None      # no recipe is open: the theater says so, there is no table and nothing is wrong with one
        except Exception as e:
            if isinstance(e, AUDIT_ERRORS):
                _report_plot_exception(e, "T3Audit", "audit steps of the data preview")
            elif data_view.get() == "SRC":
                # the source table could not be read or listed: the plain text of the error, in the Alerts panel as well as in the table's place
                _report_plot_exception(e, "DataOrchestrator", f"read_source(plot_id='{p_id}')")
            return render.DataGrid(
                pl.DataFrame({"Error": [plot_error_line(active_cfg().raw_config, p_id, e) if p_id else readable_error(e)]}),
                filters=False
            )

    # Phase 21-F-4: Column selector UI for data preview.
    # Split into two renders so the selectize component is NOT re-rendered on
    # every keystroke (which would reset the user's selection). The selectize
    # only re-renders when its data dependencies change (active subtab, the
    # set of columns, committed T3 drops) — not the user's transient selection.
    @output
    @render.ui
    def home_col_selector_ui():
        if not bootloader.is_enabled("interactivity_enabled"):
            return ui.div()
        _home_visits.get()     # drawn again when HOME returns from another user space: the chooser keeps the columns the user chose (below), instead of the last draw's
        if shown_rows_now(shown_rows, _rows_key) is not None:
            # "Show these rows": the grid is not this table, so its chooser is not shown (D-1799). The server keeps the input's last value: the choice is back with the chooser.
            return ui.div()
        p_id = _open_plot_id()
        spec = _resolve_view_spec(p_id)
        try:
            lf = _resolve_active_lf(spec)
            # HOM-41 fix: audited drops remove columns from the T3 table in Audit mode only — every other view is the table as it is. The table
            # of the audit copy already lacks them: the chooser lists the columns of the table it is shown with.
            # D-0878: a column drop is tried at the item shown in Audit mode: a table at T1 or T2, or the table a plot reads (the button "Try the column drop")
            audit_t3 = _in_audit() and _effective_shown_place() is not None
            cols = list(lf.collect_schema().names())
            label_text = (
                "Columns (deselect to drop: use the bar above):"
                if audit_t3
                else "Table columns (view only — no effect on plot):"
            )

            # The columns the user chose stay chosen when this output is drawn again for the SAME table (a return from another user space): the chooser carries the key of its table
            # (`preview_col_selector_key`), and only a chooser built for the table now shown keeps its choice. Any other cause of a new draw (another table, plot, recipe) starts from all columns.
            with reactive.isolate():
                _kept_choice = safe_input(input, "preview_col_selector", None)
                _kept_key = safe_input(input, "preview_col_selector_key", None)
            _key_now = _chooser_key(p_id)
            _selected = cols
            if _kept_choice is not None and _key_now is not None and _kept_key == _key_now:
                _selected = [c for c in cols if c in set([_kept_choice] if isinstance(_kept_choice, str) else _kept_choice)]
            return ui.div(
                # Header row: label left, audit-drop button right
                ui.div(
                    ui.tags.small(label_text,
                                  class_="text-muted fw-semibold"),
                    class_="spv-row-between",
                ),
                ui.input_selectize(
                    "preview_col_selector",
                    label=None,
                    choices=cols,
                    selected=_selected,
                    multiple=True,
                    options={
                        "placeholder": "Select columns…",
                        "plugins": ["remove_button"],
                    },
                ),
                # the table this chooser was built for, read by the preview badge (see `_chooser_key`)
                ui.div(ui.input_text("preview_col_selector_key", None, value=_chooser_key(p_id) or ""), style="display:none;"),
                class_="mb-2 w-100 column-picker-container spv-text-xs",
            )
        except Exception as exc:      # the table says why it cannot be built; any other fault is told
            _reader_fault(exc, "home_col_selector_ui", "the column chooser is missing", TOLD_BY_THE_TABLE)
            return ui.div()


    @output
    @render.ui
    def data_analysis_recipe_info_ui():
        """Info of the open data analysis recipe: its info: block as written, nested keys indented.
        Reads active_cfg only, so a switch of data analysis recipe refreshes this slot and not the sidebar."""
        from app.modules.info_view import info_view_ui
        try:
            info = (active_cfg().raw_config or {}).get("info")
        except Exception as exc:
            _reader_fault(exc, "data_analysis_recipe_info_ui", "the info of the recipe is not shown")
            info = None
        return info_view_ui(info, empty_text="No info in this data analysis recipe.")

    @render.ui
    def sidebar_nav_ui():
        perm = current_app_features.get()
        print(f"DEBUG: Rendering sidebar_nav_ui for App features: {perm}")

        nav_items = [ui.nav_panel(frame_widths.SPACE_LABELS[frame_widths.HOME], value=frame_widths.HOME)]

        # APP_FEATURES-1 (2026-04-30): gates consult the app features feature-flag system
        # via bootloader.is_enabled(...) instead of hardcoded app features names. This
        # matches the design intent of .claude/rules/rules_app_features_flags.md
        # — flags like gallery_enabled are documented as INDEPENDENT and can be
        # flipped per app features file in config/app_features/ without touching code here.
        if bootloader.is_enabled("blueprint_enabled"):
            nav_items.append(ui.nav_panel(frame_widths.SPACE_LABELS[frame_widths.BLUEPRINT], value=frame_widths.BLUEPRINT))

        if bootloader.is_enabled("test_lab_enabled"):
            nav_items.append(ui.nav_panel(frame_widths.SPACE_LABELS[frame_widths.TEST_LAB], value=frame_widths.TEST_LAB))

        if bootloader.is_enabled("gallery_enabled"):
            nav_items.append(ui.nav_panel(frame_widths.SPACE_LABELS[frame_widths.GALLERY], value=frame_widths.GALLERY))

        badge = (
            ui.h6(f"Active: {perm}",
                  class_="text-muted px-2 py-1 mb-1 border-bottom spv-text-meta")
            if bootloader.is_enabled("show_app_features_badge")
            else None
        )
        # Eve, 2026-11-08: one compact icon row, not three stacked full-width buttons.
        # Tooltips (title=) carry the label instead of button text.
        help_btn = ui.input_action_button(
            "btn_help_ws", ui.tags.i(class_="bi bi-question-circle"),
            class_="btn btn-outline-secondary btn-sm flex-fill",
            title="Quick help for this workspace",
        )
        # ADR-096: gated independently of the modal above — on whether `quarto render
        # docs/` was run for this deployment, so quick help keeps working even when the
        # book wasn't built. Opens the book root, new tab.
        docs_link = (
            ui.tags.a(
                ui.tags.i(class_="bi bi-book"),
                href=_DOCS_BUNDLED_HREF, target="_blank",
                title="Full documentation of this version, the copy inside the app (opens in a new tab)",
                class_="btn btn-outline-secondary btn-sm flex-fill",
            )
            if _DOCS_AVAILABLE else None
        )
        docs_online_link = ui.tags.a(
            ui.tags.i(class_="bi bi-globe2"),
            href=_DOCS_ONLINE_URL, target="_blank", rel="noopener",
            title="Documentation online, the newest version (GitHub Pages; opens in a new tab; needs the internet)",
            class_="btn btn-outline-secondary btn-sm flex-fill",
        )
        # Left Navigation stack, not the right sidebar — same reachability reasoning as
        # ui_reachability_map.md. Links to Eve's fork (where issues are actually filed),
        # not the upstream org docs/_quarto.yml's repo-url points at.
        github_link = ui.tags.a(
            ui.tags.i(class_="bi bi-github"),
            href=_GITHUB_REPO_URL, target="_blank",
            title="SPARMVET_VIZ on GitHub — file an issue, browse the source",
            class_="btn btn-outline-secondary btn-sm flex-fill",
        )
        return ui.div(
            ui.navset_pill(
                *nav_items,
                id="sidebar_nav",
                header=badge,
            ),
            ui.div(help_btn, docs_link, docs_online_link, github_link, class_="d-flex gap-1 mt-2"),
        )

    # HELP-INLINE-1: workspace help modal
    _HELP_DIR = Path(__file__).parent.parent / "src" / "help"

    @reactive.Effect
    @reactive.event(input.btn_help_ws)
    def _show_workspace_help():
        ws = safe_input(input, "sidebar_nav", "Home")
        _ws_file_map = {
            "Home": "home.md",
            frame_widths.BLUEPRINT: "blueprint.md",
            "Gallery": "gallery.md",
            "Test Lab": "test_lab.md",
        }
        md_file = _HELP_DIR / _ws_file_map.get(ws, "home.md")
        try:
            md_text = md_file.read_text(encoding="utf-8")
        except Exception:      # the page says so itself: the help text says "No help available" for this user space
            md_text = f"No help available for **{frame_widths.SPACE_LABELS.get(ws, ws)}**."
        m = dialogs.modal(
            plain_markdown(md_text),
            title=f"{frame_widths.SPACE_LABELS.get(ws, ws)} — Help",
            easy_close=True,
            footer=ui.modal_button("Close"),
            size=frame_widths.HELP_MODAL_SIZE,
        )
        ui.modal_show(m)

    # The open user space as a value of its own (D-0502). Before the page has told the server its `sidebar_nav` the read gives the
    # default "Home"; when the input arrives with the same value the sidebar must not be drawn again. A render that reads the input
    # itself is invalidated by that first arrival and closes the panels the user opened in the meantime. The effect writes only
    # when the space really changes (section 14, R3), so the render below follows changes of the space and nothing else.
    _active_space = reactive.Value(frame_widths.HOME)

    # The number of times HOME came back from another user space. A control that HOME mounts from a render is mounted again, in a new place of the page, when the user returns, and the
    # browser first gives it the LAST value the render sent (its cache), which may be older than what the user did since (the render reads the user's choice isolated, R4). The renders
    # that mount such controls read this counter, so that they are drawn again with the choice as it is now when HOME returns, and never otherwise (HOME-RETURN-STATE, Eve 2026-12-02).
    _home_visits = reactive.Value(0)
    if open_recipe is not None:      # the audit panel (`audit_stack`) is drawn again on a return too: its boxes are drawn from the folds as they are now
        open_recipe["home_visits"] = _home_visits.get

    @reactive.Effect
    def _sync_active_space():
        now = safe_input(input, "sidebar_nav", frame_widths.HOME)
        with reactive.isolate():
            before = _active_space.get()
            if before != now:
                _active_space.set(now)
                if now == frame_widths.HOME:
                    _home_visits.set(_home_visits.get() + 1)
    if open_recipe is not None:      # the audit panel (`audit_stack`) is drawn again on a return too: its boxes are drawn from the folds as they are now
        open_recipe["home_visits"] = _home_visits.get

    # What the last draw of the left sidebar held (plain memory of the render, not a reactive value: nothing reads it reactively)
    _left_drawn = {"space": None, "existing": None}
    # The panels of HOME that were open when the user left it, kept for the return: `(the panels that existed, the panels that were open)` (HOME-RETURN-STATE; it replaces the fixed list at a
    # return, D-0502). Plain memory of the render, written only when another user space is drawn after HOME, read when HOME is drawn after another space.
    _left_memory: dict = {}

    def _user_open_panels():
        """The panels the page says are open in the left accordion, or None when the page has not said yet.

        Read isolated: the answer is only kept, so a click on a panel must not draw the sidebar again (section 14, R4). The
        accordion input is absent before the page has sent it (SilentException); an empty selection is an answer (nothing open).
        """
        with reactive.isolate():
            try:
                value = input.nav_accordion()
            except SilentException:
                return None
        if value is None:
            return []
        return [value] if isinstance(value, str) else list(value)

    # 4. Sidebar Tools (Contextual Data analysis recipe Workbench)
    @output(id="sidebar_tools_ui")
    @render.ui
    def sidebar_tools_ui():
        """
        Relocated Sidebar Management (ADR-038).
        Enforces dedicated App features based control clusters.
        """
        active_sidebar = _active_space.get()

        # Gallery's left sidebar is now built via _build_left_sidebar("gallery", ...)
        # further down (issue #42, "gallery_main" freestanding panel type) — see the
        # `if active_sidebar == "Gallery":` branch below the registry helper.

        # BLUEPRINT's left sidebar is built via _build_left_sidebar("blueprint", ...) below (its Alerts panel only; the new screen has its own panels).

        # Standard Operation Sidebar (Home — ADR-043 / ADR-073)
        # Build data analysis recipe state needed by some panel renderers.
        try:
            data_analysis_recipe_choices = list(orchestrator.listed_recipes(bootloader.available_data_analysis_recipes))
            default_data_analysis_recipe = bootloader.get_default_data_analysis_recipe()
        except Exception as exc:
            _reader_fault(exc, "sidebar_tools_ui", "the list of recipes is empty", ())
            data_analysis_recipe_choices = []
            default_data_analysis_recipe = None

        with reactive.isolate():
            _last = _last_data_analysis_recipe_id.get()
            _current_data_analysis_recipe = _last if _last is not None else default_data_analysis_recipe   # "" is a choice: the prompt (D2)

        # Panel renderer map: type → callable() → accordion_panel | None
        # None means the panel type was handled (e.g. notification_log goes outside accordion).
        def _render_data_analysis_recipe_info():
            """Info panel shell. Only mounts a slot: the content is its own output so that reading the
            the data analysis recipe here would not re-render (and destroy) the whole sidebar (shell stability pattern)."""
            return ui.accordion_panel(
                "Info",
                ui.output_ui("data_analysis_recipe_info_ui"),
                icon=ui.tags.i(class_="bi bi-info-circle-fill")
            )

        def _render_gallery_info():
            """Gallery Info panel shell (D-0902, D-0917, D-0937): same place and same look as HOME's Info panel; the content is the
            output `gallery_info_ui` of gallery_handlers, so a pick of another example refreshes the slot and not the sidebar."""
            return ui.accordion_panel(
                "Info",
                ui.output_ui("gallery_info_ui"),
                icon=ui.tags.i(class_="bi bi-info-circle-fill")
            )

        def _render_deployment_info():
            banner = bootloader.get_ui_banner()
            if not banner:
                return None
            return ui.accordion_panel(
                "Deployment",
                ui.div(
                    ui.tags.small(banner.get("ui_label", ""), class_="fw-bold d-block"),
                    ui.tags.small(banner.get("description", ""), class_="text-muted d-block"),
                    class_="p-1"
                ),
                icon=ui.tags.i(class_="bi bi-building")
            )

        def _render_data_analysis_recipe_choice():
            """The selector, and a slot for the notes under it (what is unavailable and why, advices). The notes follow the
            load gate (recipe_gate_handlers.py, GATE-GAP-1) without rebuilding the selector the user is using (R4)."""
            return ui.accordion_panel(
                "Data analysis templates",
                ui.div(
                    ui.input_select("data_analysis_recipe_id", "Data analysis template",
                                    choices=bootloader.recipe_selector_choices(data_analysis_recipe_choices, copy_only=orchestrator.copy_only),
                                    selected=_current_data_analysis_recipe),
                    ui.output_ui("recipe_gate_notes_ui"),
                    class_="d-flex flex-column gap-1"
                ),
                icon=ui.tags.i(class_="bi bi-folder-fill")
            )

        def _render_tables():
            return ui.accordion_panel(
                "Tables",
                ui.div(ui.output_ui("tables_list_ui"), class_="d-flex flex-column gap-0"),
                icon=ui.tags.i(class_="bi bi-table")
            )

        def _render_filters():
            return ui.accordion_panel(
                ui.TagList("Filters", ui.output_text("filters_target_text", inline=True)),      # the heading names the table the filters act on (ADR-099)
                ui.div(
                    ui.output_ui("sidebar_filters"),
                    class_="d-flex flex-column gap-0"
                ),
                value="Filters",      # the panel keeps its name for the open and closed panels (the title is not a string)
                icon=ui.tags.i(class_="bi bi-filter-circle-fill")
            )

        def _render_data_import():
            return ui.accordion_panel(
                "Data Import",
                ui.div(
                    ui.output_ui("data_import_ui"),
                    class_="d-flex flex-column gap-0"
                ),
                icon=ui.tags.i(class_="bi bi-database-fill-down")
            )

        def _render_export():
            # VOCAB NOTE (issue #54, 2026-11-10): the visible label was "Export / Import", now "Reproducibility bundle" (D-1342), but the
            # panel TYPE key stays "export" everywhere else (sidebar_registry.py,
            # config/ui/sidebars/*.yaml `type: export`, this function's name, PANEL_REGISTRY's
            # gate flag export_enabled). Renaming the key too would be a larger, riskier config
            # migration across every app features template for a label-only change -- not worth
            # it. If you're hunting for "Reproducibility bundle" in code and only finding "export", this
            # is why. UML cross-reference: UI-HOME wireframe, the panel named
            # "Export / Import: ..." (old name; docs/UML/app.mdj).
            return ui.accordion_panel(
                "Reproducibility bundle",
                ui.div(
                    ui.output_ui("system_tools_ui"),
                    class_="d-flex flex-column gap-1"
                ),
                icon=ui.tags.i(class_="bi bi-box-arrow-up")
            )

        def _render_session_management():
            return ui.accordion_panel(
                "Session",
                ui.div(
                    ui.output_ui("session_management_ui"),
                    class_="d-flex flex-column gap-1"
                ),
                icon=ui.tags.i(class_="bi bi-clock-history")
            )

        _left_panel_renderers = {
            "data_analysis_recipe_info":       _render_data_analysis_recipe_info,
            "gallery_info":       _render_gallery_info,
            "deployment_info":    _render_deployment_info,
            "data_analysis_recipe_choice":    _render_data_analysis_recipe_choice,
            "tables":             _render_tables,
            "filters":            _render_filters,
            "data_import":        _render_data_import,
            "export":             _render_export,
            "session_management": _render_session_management,
        }

        def _render_gallery_main():
            # Isolated: the shell must not re-render when the Gallery state changes (section 14, rule R4).
            with reactive.isolate():
                return gallery_viewer.build_sidebar_ui(gallery_state.get() if gallery_state is not None else None)

        # Freestanding panel types (issue #42): the renderer returns a complete,
        # already-formed UI block (its own accordion, its own id) rather than a
        # single ui.accordion_panel() to merge into the shared nav_accordion. Needed
        # for workspaces whose sidebar content is itself one cohesive, bespoke unit
        # (Gallery's taxonomy/search, Blueprint's recipe editor) rather than a list of
        # independent generic panels.
        _left_freestanding_renderers = {
            "gallery_main": _render_gallery_main,
        }

        def _build_left_sidebar(workspace_key: str, open_panels: list[str], keep_user_panels: bool = False):
            """Build the left sidebar from a workspace's slot list (ADR-073, extended
            issue #42 to cover every workspace, not just Home/Test Lab).

            keep_user_panels (HOME, D-0502): when the sidebar of the same user space is drawn again, the panels the user has open
            and closed stay as they are; `open_panels` (the fixed list) decides only the first draw after a change of space and
            the panels that are new."""
            sidebar_cfg = bootloader.get_sidebar_config(workspace_key, "left")
            if not keep_user_panels and _left_drawn["space"] == "home" and _left_drawn["existing"] is not None:
                # HOME is being left: the accordion the page still holds is HOME's, so what it says is what the user had open
                _open_when_left = _user_open_panels()
                if _open_when_left is not None:
                    _left_memory["home"] = (list(_left_drawn["existing"]), _open_when_left)
            panels = []
            freestanding = []
            include_notification_log = False
            include_processing_issues = False
            for slot in sidebar_cfg.panels:
                ptype = slot.get("type", "")
                if ptype == "notification_log":
                    include_notification_log = True
                    continue
                if ptype == "processing_issues":
                    include_processing_issues = True
                    continue
                if not is_panel_active(ptype, bootloader):
                    continue
                if ptype in _left_freestanding_renderers:
                    block = _left_freestanding_renderers[ptype]()
                    if block is not None:
                        freestanding.append(block)
                    continue
                renderer = _left_panel_renderers.get(ptype)
                if renderer is None:
                    print(f"[home_theater] No renderer for panel type '{ptype}' — skipping.")
                    continue
                panel = renderer()
                if panel is not None:
                    panels.append(panel)
            if keep_user_panels:
                existing = [p._data_value for p in panels]
                same_space = _left_drawn["space"] == workspace_key
                if same_space:
                    _before_existing, _before_open = _left_drawn["existing"], _user_open_panels()
                else:
                    _before_existing, _before_open = _left_memory.get(workspace_key, (None, None))    # a return: the panels as the user left them
                open_panels = open_panels_after_redraw(open_panels, existing, _before_existing, _before_open)
                _left_drawn["space"], _left_drawn["existing"] = workspace_key, existing
            else:
                _left_drawn["space"], _left_drawn["existing"] = workspace_key, None
            return ui.div(
                # Eve, 2026-11-08: Alerts sits between Navigation (above this whole block,
                # see ui.py) and the accordion, not after it — so it's seen first, not
                # buried under everything else. Moved here from Home's right sidebar
                # config at the same time (ui_reachability_map.md §5), same reasoning as
                # F-26/Processing Issues: the right sidebar doesn't exist at all in
                # pipeline-static/pipeline-exploration-simple.
                (ui.output_ui("notification_log_panel_ui") if workspace_key == "home" else ui.output_ui(f"notification_log_{workspace_key}_ui")) if include_notification_log else ui.div(),
                # items 638, 639: "?Recipe" and "?Recipe guide", above the Info panel and outside the accordion, so that they are there when Info is folded
                ui.output_ui("recipe_line_ui") if workspace_key == "home" else None,
                ui.accordion(
                    *panels,
                    id="nav_accordion",
                    multiple=True,
                    open=open_panels,
                ) if panels else ui.div(),
                *freestanding,
                # F-26 / PROCESSING-ISSUES-RENAME-1: left sidebar, not right — the right
                # sidebar is structurally absent in pipeline-static/pipeline-exploration-simple
                # (ui_reachability_map.md §2), the left sidebar never is.
                ui.output_ui("processing_issues_ui") if include_processing_issues else ui.div(),
            )

        if active_sidebar == "Test Lab":
            return panel_of_space(frame_widths.TEST_LAB, _build_left_sidebar("test_lab", open_panels=[]))

        if active_sidebar == "Gallery":
            return panel_of_space(frame_widths.GALLERY, _build_left_sidebar("gallery", open_panels=[]))

        if active_sidebar == frame_widths.BLUEPRINT:
            return panel_of_space(frame_widths.BLUEPRINT, _build_left_sidebar("blueprint", open_panels=[]))   # D-1383: the Alerts panel of HOME (the screen has its own tree panel)

        _has_data_analysis_recipe = bootloader.get_data_analysis_recipe_selector().get("visible", True)
        open_panels = ["Data analysis templates"] if _has_data_analysis_recipe else []
        return panel_of_space(frame_widths.HOME, _build_left_sidebar("home", open_panels=open_panels, keep_user_panels=True))

    # --- Right Sidebar Context Matrix (ADR-039 / ADR-044) ---
    @output
    @render.ui
    def right_sidebar_content_ui():
        """
        Context-sensitive right sidebar (ADR-039, extended issue #42 Phase 3: every
        workspace's right sidebar now goes through a shared panel registry, same
        mechanism as the left side (ADR-073). Not identical wrapping, though — each
        workspace's outer CSS class and empty-state fallback differ today and that
        difference is preserved exactly, not unified away; see _build_right_sidebar.
        """
        active_sidebar = safe_input(input, "sidebar_nav", "Home")

        def _render_audit_stack():
            return ui.TagList(
                ui.card(
                    ui.card_header(
                        ui.div(ui.h5("Pipeline Audit", class_="mb-0 fw-bold"),
                               class_="d-flex justify-content-center w-100"),
                        style="background:#fffde7;"
                    ),
                    ui.div(
                        ui.output_ui("audit_nodes_header_ui"),
                        ui.output_ui("recipe_guide_link_ui"),     # "Read the recipe guide", above the recipe steps (item 638)
                        ui.output_ui("trial_entry_ui"),          # the step being added: counter, reason, initials, "Confirm and add" at each pending place (D-0778, D-0782)
                        ui.output_ui("audit_nodes_tier3"),
                        class_="p-2 spv-scroll-flex",
                    ),
                    class_="mb-2 shadow-sm border-0 d-flex flex-column spv-flex-1-auto spv-audit-card",
                ),
            )

        def _render_gallery_right_info():
            return ui.card(
                ui.card_header(ui.h5("Gallery Explorer", class_="mb-0 text-center")),
                ui.div(
                    ui.p("📚 Browse visual examples.", class_="text-muted small p-2"),
                    ui.p("Select an example to see its picture, its recipe and its guidance. To reuse it, copy the recipe text by hand.",
                         class_="text-muted small px-2"),
                    class_="p-1"
                ),
                class_="mb-2 shadow-sm border-0"
            )

        def _render_test_lab_decisions():
            """The right panel of TEST_LAB holds the decisions of the tool that is open, with Undo, and nothing else (Eve, 2026-12-20, slice TL9b). The slot is the output of the TEST_LAB screen
            (`tl-right_view`, `app.testlab.screen.RIGHT_SLOT`; a test keeps the two names equal), mounted here by its page id so that this file imports nothing of TEST_LAB (rule T3)."""
            return ui.tags.div(id="tl-right_view", class_="shiny-html-output")      # an output slot by its page id (output_ui refuses a hyphen in an id given outside a module)

        _right_panel_renderers = {
            "audit_stack":             _render_audit_stack,
            "gallery_right_info":      _render_gallery_right_info,
            "test_lab_decisions":      _render_test_lab_decisions,
        }

        def _build_right_sidebar(workspace_key: str) -> list:
            """Build the right sidebar's flat part list from a workspace's slot list
            (ADR-073, issue #42 Phase 3). Returns a list for the caller to wrap --
            each workspace keeps its own outer class and empty-state fallback, which
            differ today (Home/Blueprint: flex-column h-100; Gallery/Test Lab: plain)
            and are preserved exactly, not unified away."""
            sidebar_cfg = bootloader.get_sidebar_config(workspace_key, "right")
            parts = []
            for slot in sidebar_cfg.panels:
                ptype = slot.get("type", "")
                if ptype == "notification_log":
                    parts.append(ui.output_ui("notification_log_panel_ui" if workspace_key == "home" else f"notification_log_{workspace_key}_ui"))
                    continue
                if not is_panel_active(ptype, bootloader):
                    continue
                renderer = _right_panel_renderers.get(ptype)
                if renderer is None:
                    print(f"[home_theater] No right-sidebar renderer for panel type '{ptype}' — skipping.")
                    continue
                block = renderer()
                if block is not None:
                    parts.append(block)
            return parts

        # --- BLUEPRINT: no right sidebar of HOME; the screen has its own right panel and the Claude helper is a tab of its centre (BP-S20) ---
        if active_sidebar == frame_widths.BLUEPRINT:
            return ui.div()

        # --- Home Theater (ADR-043 / ADR-044 / ADR-073) ---
        if active_sidebar in ("Home", None, ""):
            # D-0383: in Exploration the right panel (open by hand) is EMPTY: nothing of the audit panel is rendered there, not the
            # filter summary either. The panel renders again when Audit mode is chosen (it reads the mode, so it is rebuilt then).
            parts = _build_right_sidebar("home") if _in_audit() else []
            if not parts:
                return ui.div(class_="sidebar-content p-0")
            return ui.div(*parts, class_="sidebar-content p-0 d-flex flex-column h-100")

        # --- Gallery ---
        if active_sidebar == "Gallery":
            return ui.div(*_build_right_sidebar("gallery"), class_="sidebar-content p-0")

        # --- Test Lab ---
        if active_sidebar == "Test Lab":
            return ui.div(*_build_right_sidebar("test_lab"), class_="sidebar-content p-0")

        # --- Default fallback ---
        return ui.div(
            ui.p("—", class_="text-muted p-3 text-center"),
            class_="sidebar-content p-0"
        )

    _ALERT_SPACE_OF_NAV = {frame_widths.HOME: HOME_SPACE, frame_widths.BLUEPRINT: BLUEPRINT_SPACE, "Gallery": "gallery", "Test Lab": "test_lab"}      # the value of `sidebar_nav` -> the space tag of the lines

    # ── UX-NOTIF-1: Persistent Alert Log ──────────────────────────────────────
    # One output for each user space, each with the lines of its space. Why not one output that reads the open space: its new value reached the panel of the space being left, and the
    # panel of the space being entered was then given that value and, a moment later, drawn again (DRAWN-TWICE). HOME's keeps the plain name.
    def _alerts_panel(space: str):
        """The last-20 notifications of `space` as a collapsible accordion in the left sidebar, between Navigation and the panel accordion (moved from the right sidebar 2026-11-08 -
        Eve: the right sidebar doesn't exist at all in pipeline-static/pipeline-exploration-simple, see ui_reachability_map.md section 5)."""
        _type_color = {
            "success": "#10a395",
            "warning": "#ca6f00",
            "error": "#dc3545",
            "message": "#345beb",
        }
        # Each user space shows only its own lines (D-1412); a BLUEPRINT line with a place is a button there (D-1407).
        entries = lines_of_space(notification_log.get(), space) if notification_log is not None else []
        count = len(entries)
        rows = []
        for e in reversed(entries):
            color = _type_color.get(e.get("type", "message"), "#345beb")
            rows.append(alert_row(e, color))
        body = (
            ui.div(*rows, class_="spv-scroll-md")
            if rows
            else ui.tags.small("No alerts yet.", class_="text-muted", style="padding:4px;")
        )
        return ui.accordion(
            ui.accordion_panel(
                f"🔔 Alerts ({count})",
                body,
            ),
            id="notification_log_accordion",
            open=False,
        )

    def _register_alerts(output_id: str, space: str) -> None:
        @output(id=output_id, suspend_when_hidden=False)      # part of the left panel, mounted by `sidebar_tools_ui`: drawn in advance, so it is there while a recipe opens
        @render.ui
        def _alerts_ui():
            return _alerts_panel(space)

    _register_alerts("notification_log_panel_ui", HOME_SPACE)
    for space_key, space in (("blueprint", BLUEPRINT_SPACE), ("gallery", "gallery"), ("test_lab", "test_lab")):      # (the key of the sidebar, the space tag of the lines)
        _register_alerts(f"notification_log_{space_key}_ui", space)

    # ── The opening of the recipe (D-0326): build, store, draw once ────────────
    if recipe_gate_version is not None:
        define_opening_server(
            input, output, session,
            bootloader=bootloader,
            orchestrator=orchestrator,
            viz_factory=viz_factory,
            safe_input=safe_input,
            view_keys=_data_analysis_recipe_keys,
            recipe_gate_version=recipe_gate_version,
            opening_state=opening_state,
            notify=_notify,
            reader_fault=_reader_fault,
            recipe_run_version=recipe_run_version,
            shown_recipe=shown_recipe,
            id_run_state=id_run_state,
            home_state=home_state,
        )
    # The result lines of the panels (idle -> action -> ONE result -> idle): one effect removes them when the recipe or the mode changes, and raises `areas_epoch` for the result areas
    # that stay on the page (`app/shared/notices.py`)
    result_areas_epoch = reactive.Value(0)
    define_result_lines_server(input, output, session, bootloader=bootloader, safe_input=safe_input, home_state=home_state, areas_epoch=result_areas_epoch)
    define_id_warning_server(input, output, session, bootloader=bootloader, safe_input=safe_input, id_run_state=id_run_state, recipe_open=lambda: bool(active_cfg().raw_config))

    _session_list_version = reactive.Value(0)      # one counter for the Session panel and the import of a bundle (D-1053)

    # ── Export pipeline (system_tools_ui + bundle + audit reports) ────────────
    # Moved to app/handlers/export_handlers.py (Phase 24-C, ADR-051).
    define_export_server(
        input, output, session,
        bootloader=bootloader,
        orchestrator=orchestrator,
        viz_factory=viz_factory,
        current_app_features=current_app_features,
        active_cfg=active_cfg,
        tier1_anchor=tier1_anchor,
        home_state=home_state,
        safe_input=safe_input,
        notification_log=notification_log,
        session_processing_issues=session_processing_issues,
        view_keys=_data_analysis_recipe_keys,
        home_visits=_home_visits.get,
        session_manager=session_manager,
        steps_recipe=lambda: _steps_recipe["id"],
    )

    # ── 22-D: Session panel Panel ────────────────────────────────────────
    # session_management_ui + _handle_session_import + _handle_session_actions
    # + _restore_session moved to app/handlers/session_handlers.py
    # (Phase 24-B, ADR-051). Imported at module top.
    from app.modules.restore_gate import RestoreGate
    _restore_gate = RestoreGate()      # D-1706: the trial handlers register their question, the Restore asks it
    define_session_server(
        input, output, session,
        restore_gate=_restore_gate,
        session_list_version=_session_list_version,
        session_manager=session_manager,
        current_app_features=current_app_features,
        home_state=home_state,
        safe_input=safe_input,
        notification_log=notification_log,
        session_processing_issues=session_processing_issues,
        recipe_raw=_recipe_raw,
        recipe_plans=_recipe_plans,
        orchestrator=orchestrator,
        data_refresh_trigger=data_refresh_trigger,
        recipe_run_version=recipe_run_version,
        home_visits=_home_visits.get,
        drop_steps_set_aside=lambda ids: [_steps_set_aside.pop(i, None) for i in ids],
        steps_restored=audit_folds.restored,
    )

    # S7: the result of the last metadata update of the session (the check of the file, then the steps applied again), shared by Data Import and the effect of the update
    metadata_update_report = reactive.Value(None)

    # ── Phase 25-F: Data Import panel ────────────────────────────────────────
    define_data_import_server(
        input, output, session,
        orchestrator=orchestrator,
        active_cfg=active_cfg,
        safe_input=safe_input,
        data_refresh_trigger=data_refresh_trigger,
        notification_log=notification_log,
        home_state=home_state,
        session_manager=session_manager,
        update_report=metadata_update_report,
        recipe_run_version=recipe_run_version,
        areas_epoch=result_areas_epoch,
        home_visits=_home_visits.get,
    )


    # The guide of the recipe: the button above Info, the right panel, the pop-up (D-1635, D-1655, D-1658)
    define_recipe_guide_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=safe_input, guide_open=_guide_open, home_mode=home_mode,
                               recipe_run_version=recipe_run_version, data_refresh_trigger=data_refresh_trigger, home_visits=_home_visits.get,
                               session_manager=session_manager)

    # ── Phase 21-F + 22-J: Filter UI + T3 audit + propagation modal ──────────
    # Moved to app/handlers/filter_and_audit_handlers.py (Phase 24-D, ADR-051).
    define_filter_audit_server(
        input, output, session,
        applied_filters=applied_filters,
        _pending_filters=_pending_filters,
        home_state=home_state,
        in_audit=_in_audit,
        data_view=_view_for_handlers,
        audit_write_ok=_audit_write_ok,
        recipe_missing_words=lambda column: column_missing_words(active_cfg().raw_config, column),
        recipe_open=lambda: bool(active_cfg().raw_config),
        home_visits=_home_visits.get,
        view_source_table=_view_source_table,
        current_view_key=_current_view_key,
        active_home_subtab=active_home_subtab,
        safe_input=safe_input,
        _resolve_active_spec=_resolve_view_spec,
        _resolve_active_lf=_resolve_active_lf,
        _spec_discrete_axes=_spec_discrete_axes,
        _table_identity=_dialog_table_identity,
        notification_log=notification_log,
        column_notes_of_shown=_shown_column_notes,
        trial_alive=lambda: trial_state.get() is not None,
    )

    def _save_session_after_step(state: dict, from_reshuffle: bool = False):
        """Write the session file (`audit_session_save.save_audit_session`); a plain warning when it could not be written, None when it was
        or when ghost save is off. Called by "Confirm and add" after the step is in the state."""
        if session_manager is None or not bootloader.get_automation_setting("ghost_save", "enabled"):
            return None
        return save_audit_session(state, session_manager, notif_log=notification_log.get() if notification_log is not None else [], from_reshuffle=from_reshuffle)

    _removal_memo: dict = {}

    def _removal_between(applied: list[dict], tried: list[dict]):
        """(facts, why) of the figures that are told of (`figures_and_every`) for the open recipe and data, kept while the steps, the recipe and the data are the same (an audit run is not repeated at every draw of a panel)."""
        told, _every, why = _removal_both(applied, tried)
        return told, why

    def _removal_both(applied: list[dict], tried: list[dict]):
        """(told, every, why) of `figures_and_every`, remembered."""
        try:
            keys = _data_analysis_recipe_keys()
            key = (_open_recipe_id(), keys.data_batch_hash, keys.data_analysis_recipe_sha256, nodes_signature(applied), nodes_signature(tried))
            if key not in _removal_memo:
                found = figures_and_every(orchestrator, bootloader.get_app_folder("tables"), bootloader.get_app_folder("audit_trial"), _open_recipe_id(), applied, tried, _recipe_plans(), built_dir=bootloader.get_app_folder("audit_tables"))
                if found[0] is None:      # not kept: a table that could not be read is read again. The reason is written in the log of the audit and the export: no folder of this computer
                    if found[2]:
                        logging.getLogger(__name__).warning("What a step takes from the figures could not be computed: %s", found[2])
                    return found[0], found[1], _shown_text(found[2]) if found[2] else found[2]
                if len(_removal_memo) >= 8:
                    _removal_memo.clear()
                _removal_memo[key] = found
            return _removal_memo[key]
        except Exception as exc:      # noqa: BLE001 - told where it is asked (the panel, the record of the log); nothing else is stopped by it
            logging.getLogger(__name__).warning("What a step takes from the figures could not be computed", exc_info=exc)
            return None, None, _shown_text(f"{type(exc).__name__}: {exc}")

    def _removal_now():
        """The figures with the steps in force against the original recipe. A set-aside step does not run, so it takes nothing away."""
        return _removal_between([], [n for n in _committed_place_nodes() if not n.get(SET_ASIDE)])

    def _figure_field(applied: list[dict], tried: list[dict], facts=None):
        """What the audit log keeps of the figures (item 577): `facts` when the Try already computed them, else the steps `tried` on top of `applied` computed now; a column drop takes no line."""
        why = ""
        if facts is None:
            facts, why = _removal_between(applied, tried)
        if facts is None:
            return {"not_computed": why}
        return figure_records(facts, lambda node: _place_name(node).removesuffix(": Figure"), entity_words(_recipe_raw()))

    def _figures_now(steps: list[dict]):
        """The figures with the steps in force (`steps` as stored), against the original recipe. A set-aside step does not run, so it takes nothing away."""
        return _figure_field([], [n for n in place_nodes(steps) if not n.get(SET_ASIDE)])

    if open_recipe is not None:
        open_recipe["figures_now"] = _figures_now
        open_recipe["removal"] = _removal_now

    # "Prepare a step that removes these rows" (D-1854, slice D): it shows the table of the figure and stages the condition; Try and "Confirm and add" stay the user's
    _removal_offer["of"] = define_prepare_removal_server(
        input, output, session, pending_filters=_pending_filters, shown_item=shown_item, trial_state=trial_state, in_audit=_in_audit, figures=figures_of_plots, notify=_notify,
        click_is_open=lambda clicked, p_id: _click_is_for_what_is_open(clicked, p_id, "Preparing the step"), open_graph=_open_graph, lineage_calc=_lineage_calc, table_at=_table_at_place,
        shown_place=_effective_shown_place, view_key=_current_view_key, stamp=_prepared_stamp, safe_input=safe_input, place_name=_place_name)

    # ── FLOW-1: Try an audit step before it is applied; FLOW-2: add it (the button is in the Filters panel; the answer, the reason, Confirm and add, the discard and the ends of a trial are here) ──
    define_trial_server(
        input, output, session,
        shown=_shown_text,
        log_wait=log_wait,
        trial_state=trial_state,
        trial_left_original=_trial_left_original,
        in_audit=_in_audit,
        home_state=home_state,
        pending_filters=_pending_filters,
        safe_input=safe_input,
        figure_field=_figure_field,
        recipe_id=_open_recipe_id,
        recipe_keys=lambda: (lambda k: (k.data_analysis_recipe_sha256, k.data_batch_hash))(_data_analysis_recipe_keys()),
        open_graph=_open_graph,
        lineage_calc=_lineage_calc,
        recipe_plans=_recipe_plans,
        shown_place=_effective_shown_place,
        committed_nodes=_committed_place_nodes,
        columns_at=_columns_at_place,
        place_name=_place_name,
        get_trial=_the_trial,
        shown_item=shown_item,
        restored_steps=restored_steps,
        notification_log=notification_log,
        current_view_key=_current_view_key,
        save_session=_save_session_after_step,
        recipe_raw=_recipe_raw,
        user_data=lambda: bootloader.get_location("user_data"),
        initials_state=audit_initials,
        restore_gate=_restore_gate,
        audit_folds=audit_folds,
        home_visits=_home_visits.get,
        refuses_changed=_refuses_changed,
        new_session_outcome=_new_session_outcome,
    )

    # ── S7: the metadata update of a session: the audit steps applied again, re-measured or set aside (D-0715, D-0987) ──
    def _step_words(node: dict) -> str:
        return f"drop the column {(node.get('params') or {}).get('column')}" if node.get("node_type") == "drop_column" else audit_try.stage_sentence(node.get("params") or {})

    define_metadata_update_server(
        input, output, session,
        shown=_shown_text,
        home_state=home_state,
        session_manager=session_manager,
        orchestrator=orchestrator,
        tables_dir=bootloader.get_app_folder("tables"),
        trial_root=bootloader.get_app_folder("audit_trial"),
        recipe_id=_open_recipe_id,
        recipe_plans=_recipe_plans,
        save_session=_save_session_after_step,
        notification_log=notification_log,
        update_report=metadata_update_report,
        place_name=_place_name,
        condition_of=_step_words,
        recipe_raw=_recipe_raw,
        figures_now=_figures_now,
        open_recipe=open_recipe,
    )

    # ── The step bar: the one entry that creates an audit step (D-0663, D-0672); its button Try is handled by `define_trial_server` above ──
    define_step_bar_server(
        input, output, session,
        rows_shown=lambda: shown_rows_now(shown_rows, _rows_key) is not None,
        in_audit=_in_audit,
        safe_input=safe_input,
        pending_filters=_pending_filters,
        shown_place=_effective_shown_place,
        columns_at=_columns_at_place,
        home_visits=_home_visits.get,
        open_graph=_open_graph,
        recipe_raw=_recipe_raw,
        committed_nodes=_committed_place_nodes,
        place_name=_place_name,
        open_plot=_open_plot_id,
        notification_log=notification_log,
    )

    # ── LINEAGE-VIEW-G: the lineage panel of Audit mode (list and map of dots to choose the place of an audit step, D-0629, D-0634) ──
    define_lineage_server(
        input, output, session,
        active_cfg=active_cfg,
        in_audit=_in_audit,
        recipe_plans=_recipe_plans,
        home_state=home_state,
        safe_input=safe_input,
        notification_log=notification_log,
        data_refresh_trigger=data_refresh_trigger,
        lineage_calc=_lineage_calc,
        shown_item=shown_item,
        restored_steps=restored_steps,
        effective_shown_place=_effective_shown_place,
        open_graph=_open_graph,
        home_visits=_home_visits.get,
    )

