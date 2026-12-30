# engine: python-polars (reads the stored tier 1 table with a Polars Parquet scan)
# @deps
# provides: server (Shiny server function)
# consumes: shiny, polars, pathlib, app.src.bootloader, app.modules.orchestrator, app.modules.orchestrator_helpers, app.modules.session_manager, utils.config_loader, app.shared.engines (PlotEngines: the plot engine chosen per plot), app.shared.notices (make_notifier), app.modules.test_lab_studio (gated: test_lab_enabled), app.modules.gallery_viewer, app.modules.app_features_validator, app.modules.sidebar_validator, app.modules.deployment_error, app.handlers.home_theater, app.handlers.audit_stack, app.handlers.open_recipe_handlers (the one writer of the shared value chosen_recipe), app.handlers.log_wait_handlers, app.modules.log_wait (LogWait: a change waits for its line in the audit log), app.modules.stale_outputs (send_no_stale_output: no value is sent for an output that is out of date), app.modules.audit_sections (AuditFolds), app.handlers.gallery_handlers, app.blueprint.helper_tab (HelperPanel: the Claude helper's tab of the new BLUEPRINT screen, BP-S20), app.testlab.screen and app.testlab.settings (the new TEST_LAB screen, gated: test_lab_enabled; TL9a)
# consumed_by: app.src.main
# doc: ADR-045, ADR-003, ADR-094 §6 closure (issue #38 — active_cfg() empty-state stand-in)
# @end_deps
# app/src/server.py — Thin Orchestrator (ADR-045, Phase 22)
# Wiring only (rules_app_structure.md section 3): shared state, shared calcs, shared utils,
# define_server() delegations.
# No business logic. No @render.* or @reactive.* here.

from shiny import reactive
import polars as pl

# Authority: Library Sovereignty (ADR-003)
from app.src.bootloader import bootloader
from app.handlers.open_recipe_handlers import define_server as _define_open_recipe_server
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import SessionManager
from app.modules.recipe_copy import CopyOpener
from app.modules.session_data import remove_intake
from app.modules.import_switch import Uploads
from utils.recipe_tiers import plot_table_of
from utils import size_limits
from utils.table_keys import load_data_analysis_recipe
from app.shared.upload_limit import install as install_upload_limit
from app.shared.notices import make_notifier
from app.modules.stale_outputs import send_no_stale_output
from app.handlers.recipe_gate_handlers import usable_config, define_server as _define_recipe_gate_server
from app.shared.engines import PlotEngines
from app.modules.test_lab_studio import TestLabStudio
from app.modules.gallery_viewer import gallery_viewer
from app.modules.app_features_validator import AppFeaturesValidator
from app.modules.sidebar_validator import SidebarValidator
from app.modules.deployment_error import DeploymentError, exit_if_errors
from app.modules.orchestrator_helpers import (
    safe_input as _safe_input,
    DEFAULT_HOME_STATE,
)



def new_home_orchestrator(bootloader) -> DataOrchestrator:
    """HOME's orchestrator for one browser session, wired to the deployment. The paths inside a pipeline data file start at the deployment's `project_root`
    (D-1048), not at the folder the app is started from; without a `project_root` they start at that folder."""
    return DataOrchestrator(data_analysis_recipes_dir=bootloader.get_location("data_analysis_recipes"),
                            pipeline_data=bootloader.pipeline_data, example_base=bootloader.project_root,
                            allowed_data_folders=bootloader.allowed_data_folders,
                            uploads=Uploads.of_setup(bootloader.is_enabled),
                            session_panel=bootloader.is_enabled("session_management_enabled"))


def server(input, output, session):

    # Startup validation gate (ADR-077, ADR-078). Both validators run; if either
    # produces errors, the formatted block goes to stderr and the process exits
    # with a non-zero code. The operator sees a single readable summary instead
    # of a stack trace.
    _all_errors: list[DeploymentError] = []
    _all_errors.extend(AppFeaturesValidator().validate_file(
        str(bootloader.app_features_path),
        flag_overrides=bootloader.deployment_config.get("app_features_override") or {},
        deployment_config=bootloader.deployment_config))

    _all_errors.extend(SidebarValidator().validate_file(str(bootloader.app_features_path)))

    exit_if_errors(_all_errors, header="SPARMVET startup blocked — app features configuration is invalid")

    # a click is never lost: the page drops a whole message when it holds a value for an output that is out of date (app/modules/stale_outputs.py)
    send_no_stale_output(session)

    @reactive.Calc
    def active_collection_id():
        """Agnostic Discovery: fetches the first collection (join) in the data analysis recipe.

        Issue #24 (Eve, 2026-11-08): if there is no join in the recipe, there is just no
        join — plots can be made directly from a data schema that isn't joined with
        anything else (materialize_tier1's "Path A"). So when `joins:` is empty, fall back
        to the table the first plot's `from:` names instead of the placeholder
        "Untitled_Collection", which Path A doesn't recognise as a real dataset id.
        """
        cfg = active_cfg()
        collections = list(cfg.raw_config.get("joins", {}).keys())
        if collections:
            return collections[0]
        for group_spec in cfg.raw_config.get("analysis_groups", {}).values():
            for plot_entry in group_spec.get("plots", {}).values():
                target = plot_table_of(cfg.raw_config, plot_entry)
                if target:
                    return target
        return "Untitled_Collection"  # no joins and no plot names a table either

    # GATE-GAP-1: the gate version, published by recipe_gate_handlers (it checks the load gate when the user chooses a recipe or enters a user space, ADR-094, D-0768: no periodic check); active_cfg depends on it
    recipe_gate_version = reactive.Value(0)
    # W2: raised whenever this view moves to another session's flat copy of its template (`DataOrchestrator.set_recipe_run`: the sync, a Restore): `active_cfg` and every reader of the
    # recipe look again. The orchestrator holds the run; this value only says "it changed".
    recipe_run_version = reactive.Value(0)
    # The recipe HOME is showing (or opening) in this session: written by the opening and by the selector, read by the gate follower so that a recipe
    # refused on the very first screen (the selector value has not reached the server yet) is still named in the "no longer passes its checks" notice.
    shown_recipe = reactive.Value(None)

    # HOME-TABS-DRAWN-TWICE: the recipe this view works on, one value. It starts at the recipe the deployment names (None: none is chosen) and is written by
    # `open_recipe_handlers` only when the selector reports another one; every reader reads it, never the selector's input with the default as fallback.
    chosen_recipe = reactive.Value(bootloader.get_default_data_analysis_recipe())
    _define_open_recipe_server(input, output, session, safe_input=_safe_input, chosen_recipe=chosen_recipe)

    # 1. Reactive Data Analysis Recipe Authority (Universal Architecture)
    @reactive.Calc
    def active_cfg():
        recipe_gate_version()
        recipe_run_version()
        data_analysis_recipe_id = chosen_recipe()
        # issue #38 and GATE-GAP-1: none, or a recipe that is not usable (it failed the load gate): an empty stand-in; every
        # caller only reads `.raw_config` and renders its own "nothing to show" state (recipe_gate_handlers.usable_config)
        return usable_config(bootloader, data_analysis_recipe_id, load_data_analysis_recipe, orchestrator)      # W2: the session's flat copy of the template

    orchestrator = new_home_orchestrator(bootloader)      # HOME's: its copy opener is set below, with the session manager (W2)
    # BP-COLOR-3: inject deployment palettes from deployment registry.
    # A factory works with built-ins alone when no registry is passed (library independence). `viz_factory` draws each plot with the
    # plot engine its entry or its recipe names (D-0219); today that is the plotnine factory.
    viz_factory = PlotEngines(palette_registry=bootloader.get_palettes(), plot_limits=bootloader.get_plot_limits())
    # a file or a step that is too large is refused with a sentence: the libraries take the numbers of this deployment (they read no file, ADR-011)
    size_limits.use(bootloader.get_size_limits())

    # Module Initialization (Phase 11-F / ADR-039 / ADR-071 positive inclusion)
    dev_studio = TestLabStudio() if bootloader.is_enabled("test_lab_enabled") else None

    # State Management
    anchor_path = reactive.Value(None)
    gallery_state = reactive.Value({})         # what the user left in the Gallery; survives a switch of space
    data_refresh_trigger = reactive.Value(0)   # incremented after data import to bust plot cache
    notification_log = reactive.Value([])      # UX-NOTIF-1: persistent alert log (last 20)

    def _too_large_upload(words: str) -> None:
        make_notifier(notification_log)(words, type="error", duration=None)

    zip_bytes = bootloader.get_session_import_limits().max_zip_bytes
    if bootloader.is_enabled("blueprint_enabled"):
        from app.blueprint.settings import UPLOAD_ZIP_BYTES
        zip_bytes = max(zip_bytes, UPLOAD_ZIP_BYTES)      # BLUEPRINT's import has a limit of its own, and keeps it
    install_upload_limit(session, zip_bytes=zip_bytes, on_refused=_too_large_upload)
    audit_initials = reactive.Value("")        # the initials typed once per session for the audit log (D-0677: not checked); read by the entry (trial_handlers) and by the removal (audit_stack)
    session_processing_issues = reactive.Value([])  # DIAG-RUNTIME-AUDIT-1: structured PipelineError log

    # §13 Home Module State Object — see orchestrator_helpers.DEFAULT_HOME_STATE for schema
    home_state = reactive.Value(dict(DEFAULT_HOME_STATE))

    # Convenience shims — kept so existing home_theater.py code continues to work
    # while Phase 22-B wires everything through home_state.
    active_home_subtab = reactive.Value("")
    # What HOME shows (slice B, D-0310). PROVISIONAL P-B7 (the coordinator's names): the mode (Exploration or Audit), the data choice
    # (Source, T1, T2, T3) and the source table of the Source choice. They are what the radio inputs `home_mode`, `data_view` and
    # `source_table` say, kept here so that every handler reads one value. PROVISIONAL P-B1: the data choice starts on T3, the table
    # the plot shows. The session file holds none of them (D-0312).
    home_mode = reactive.Value("exploration")
    data_view = reactive.Value("T3")
    source_table = reactive.Value(None)

    # Session manager — Location 4 from connector
    session_manager = SessionManager(bootloader.get_location("user_data"), growth_limits=bootloader.get_session_growth_limits())
    orchestrator.copy_opener = CopyOpener(session_manager)      # W2 (D-0954, D-0975): every read of a recipe in this view is the session's flat copy of the template
    orchestrator.intake_dir = session_manager.new_intake_dir()     # W4a (D-1034): this view's uploads and fresh template copy wait here until their session folder exists
    session.on_ended(lambda: remove_intake(orchestrator.intake_dir))      # scratch of this view only (a new page reads the recipe's own data until a Restore, D-0950)
    _start_warning = session_manager.start_warning()
    if _start_warning:
        # D-0581: a warning, not a stop. One plain line, shown once (an Effect with no reactive reads: the notifier
        # reads and writes the log, so it runs isolated; ui_implementation_contract.md section 14).

        @reactive.Effect
        def _warn_user_folder_not_writable():
            with reactive.isolate():
                make_notifier(notification_log)(_start_warning, type="warning", duration=15)
            _warn_user_folder_not_writable.destroy()

    print(f"DEBUG: Initializing Server with App features: {bootloader.app_features_label_with_id}")
    current_app_features = reactive.Value(bootloader.app_features_label_with_id)

    # Dependency Resolution: Data Tiers
    @reactive.Calc
    def tier1_anchor():
        """Scans the physical Parquet anchor (Predicate Pushdown ready)."""
        data_analysis_recipe_id = chosen_recipe() or "default"   # no recipe chosen
        coll_id = active_collection_id()
        cached_lf = bootloader.get_cached_asset(
            data_analysis_recipe_id, coll_id, "anchor", "lf")
        if cached_lf is not None:
            return cached_lf
        path = anchor_path.get()
        if not path:
            return pl.DataFrame().lazy()
        lf = pl.scan_parquet(path)
        bootloader.set_cached_asset(data_analysis_recipe_id, coll_id, "anchor", "lf", lf)
        return lf


    # Module Server Definitions
    if bootloader.is_enabled("test_lab_enabled"):
        from app.handlers.test_lab_handlers import define_server as _define_testlab_server
        _define_testlab_server(input, output, session, dev_studio=dev_studio, bootloader=bootloader)

    # ── Handler Delegations (ADR-045 — Two-Category Law) ──────────────────────

    # HOME follows the load gate: the check on a choice, the recipe selector and its notes (GATE-GAP-1)
    _define_recipe_gate_server(input, output, session, bootloader=bootloader, safe_input=_safe_input,
                               recipe_gate_version=recipe_gate_version, notification_log=notification_log, shown_recipe=shown_recipe,
                               recipe_run_version=recipe_run_version, data_refresh_trigger=data_refresh_trigger,
                               orchestrator=orchestrator)

    # W2: the line that says the session runs on its copy of the template
    from app.handlers.recipe_run_handlers import define_server as _define_recipe_run_server
    _define_recipe_run_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input, chosen_recipe=chosen_recipe,
                              recipe_run_version=recipe_run_version, data_refresh_trigger=data_refresh_trigger, notification_log=notification_log)

    # D-1058: the sessions of the chosen template are listed, never opened by themselves
    from app.handlers.session_list_handlers import define_server as _define_session_list_server
    _define_session_list_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input, chosen_recipe=chosen_recipe, session_manager=session_manager, recipe_run_version=recipe_run_version,
                                data_refresh_trigger=data_refresh_trigger, notification_log=notification_log)

    # W7: the notice that the template changed since the session took its copy, and "Keep my copy"
    from app.handlers.template_notice_handlers import define_server as _define_template_notice_server
    _define_template_notice_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input, chosen_recipe=chosen_recipe, session_manager=session_manager,
                                   recipe_run_version=recipe_run_version, data_refresh_trigger=data_refresh_trigger, notification_log=notification_log)

    # W4b: before the first run on a template's example data, "Replace it" or "Continue" (D-0967)
    from app.handlers.example_data_handlers import define_server as _define_example_data_server
    _define_example_data_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input, chosen_recipe=chosen_recipe, session_manager=session_manager,
                                data_refresh_trigger=data_refresh_trigger, recipe_run_version=recipe_run_version, notification_log=notification_log)

    # W6: a pipeline deployment hands its data to the session with no question (D-0974, D-0976, D-1007)
    from app.handlers.pipeline_data_handlers import define_server as _define_pipeline_data_server
    _define_pipeline_data_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input, chosen_recipe=chosen_recipe, session_manager=session_manager,
                                 data_refresh_trigger=data_refresh_trigger, recipe_run_version=recipe_run_version)

    # Home Theater: dynamic_tabs, sidebar_nav_ui, sidebar_tools_ui, right_sidebar, plots/tables
    from app.handlers.home_theater import define_server as _define_home_theater_server
    from app.modules.audit_sections import AuditFolds
    audit_folds = AuditFolds()      # which boxes of the right panel of Audit mode are open: this page's, never saved in the session (item 583)
    from app.handlers.log_wait_handlers import define_log_wait_server
    from app.modules.log_wait import LogWait
    log_wait = LogWait()      # the one change of this page that waits for the audit log (item 577); the audit entry, the bin and the Reshuffle share it
    if bootloader.is_enabled("t3_sandbox_enabled"):
        define_log_wait_server(input, output, session, log_wait=log_wait)
    open_recipe = {}          # the graph and the recipe of the places of the open mode: HOME fills it, the audit panel reads it (D-1514, D-1612)
    _define_home_theater_server(
        input, output, session,
        log_wait=log_wait,
        bootloader=bootloader,
        dev_studio=dev_studio,
        orchestrator=orchestrator,
        viz_factory=viz_factory,
        gallery_viewer=gallery_viewer,
        gallery_state=gallery_state,
        current_app_features=current_app_features,
        anchor_path=anchor_path,
        tier1_anchor=tier1_anchor,
        active_cfg=active_cfg,
        active_collection_id=active_collection_id,
        safe_input=_safe_input,
        chosen_recipe=chosen_recipe,
        active_home_subtab=active_home_subtab,
        home_mode=home_mode,
        data_view=data_view,
        source_table=source_table,
        home_state=home_state,
        session_manager=session_manager,
        data_refresh_trigger=data_refresh_trigger,
        notification_log=notification_log,
        session_processing_issues=session_processing_issues,
        recipe_gate_version=recipe_gate_version,
        shown_recipe=shown_recipe,
        audit_initials=audit_initials,
        recipe_run_version=recipe_run_version,
        open_recipe=open_recipe, audit_folds=audit_folds,
    )

    # Pipeline Audit: the recipe's tier 2 steps and the audit steps that were added (requires t3_sandbox_enabled)
    if bootloader.is_enabled("t3_sandbox_enabled"):
        from app.handlers.audit_stack import define_server as _define_audit_server
        _define_audit_server(
            input, output, session,
            active_cfg=active_cfg,
            active_collection_id=active_collection_id,
            home_mode=home_mode,
            home_state=home_state,
            session_manager=session_manager,
            notification_log=notification_log,
            bootloader=bootloader,
            session_processing_issues=session_processing_issues,
            audit_initials=audit_initials,
            open_recipe=open_recipe,
            audit_folds=audit_folds,
            log_wait=log_wait,
        )

    from app.shared.notices import make_source_alert
    _blueprint_alert = make_source_alert(notification_log, "blueprint")      # BLUEPRINT's present problems in the Alerts panel (D-1383, D-1395)

    # The new BLUEPRINT screen (slice BP-S18): replaces the old one at once (Eve, question 233). Its sessions live in BLUEPRINT's own folder of the app folder (D-1144).
    if bootloader.is_enabled("blueprint_enabled"):
        from app.blueprint.helper_tab import HelperPanel
        from app.blueprint.screen import blueprint_server
        from app.blueprint.settings import BlueprintSettings
        from app.modules.name_budget import name_problem
        blueprint_server("bp", BlueprintSettings(bootloader.get_app_folder("blueprint"), data_folders=bootloader.allowed_data_folders, edit_text_enabled=bootloader.is_enabled("data_analysis_recipe_edit_enabled"),
                                                 name_check=name_problem, plot_engines=viz_factory, alerts=_blueprint_alert, test_lab_offered=bootloader.is_enabled("test_lab_enabled"),
                                                 helper=HelperPanel.from_bootloader(bootloader)))      # the Claude helper's tab, None when the deployment does not offer it (BP-S20)

    # The new TEST_LAB screen (slice TL9a, "Prepare and check files"): the earlier tools stay as they are until slice TL10. No element and no handler when `test_lab_enabled` is off.
    if bootloader.is_enabled("test_lab_enabled"):
        from app.testlab.screen import testlab_server
        from app.modules.testlab_work import WORK_FOLDER_KEY, settings_values
        from app.testlab.settings import TestLabSettings
        testlab_server("tl", TestLabSettings(**settings_values(bootloader.get_app_folder(WORK_FOLDER_KEY))))      # the working copies on disk, in the app folder (answer 289.6)

    # Gallery: filtering and preview only — static reference browser (rules_ui_dashboard.md §5)
    if bootloader.is_enabled("gallery_enabled"):
        from app.handlers.gallery_handlers import define_server as _define_gallery_server
        _define_gallery_server(
            input, output, session,
            bootloader=bootloader,
            safe_input=_safe_input,
            gallery_state=gallery_state,
        )
