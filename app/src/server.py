# engine: python-polars (reads the stored tier 1 table with a Polars Parquet scan)
# @deps
# provides: server (Shiny server function)
# consumes: shiny, polars, pathlib, app.src.bootloader, app.modules.orchestrator, app.modules.orchestrator_helpers, app.modules.session_manager, utils.config_loader, app.shared.engines (PlotEngines: the plot engine chosen per plot), app.shared.catalogues (action_schemas, component_schemas: the old BLUEPRINT's form catalogue), app.shared.notices (make_notifier), app.modules.wrangle_studio (gated: blueprint_enabled or t3_sandbox_enabled), app.modules.test_lab_studio (gated: test_lab_enabled), app.modules.gallery_viewer, app.modules.app_features_validator, app.modules.sidebar_validator, app.modules.deployment_error, app.handlers.home_theater, app.handlers.audit_stack, app.handlers.blueprint_handlers, app.handlers.gallery_handlers, app.handlers.ingestion_handlers, app.blueprint.helper_tab (HelperPanel: the Claude helper's tab of the new BLUEPRINT screen, BP-S20)
# provides: reactive.Value:_selected_lineage_rel (shared between wrangle_studio and blueprint_handlers — BP-LINEAGE-NAV-1)
# consumed_by: app.src.main
# doc: ADR-045, ADR-003, ADR-094 §6 closure (issue #38 — active_cfg() empty-state stand-in)
# @end_deps
# app/src/server.py — Thin Orchestrator (ADR-045, Phase 22)
# ~250 lines at most (rules_app_structure.md section 3): shared state, shared calcs, shared utils,
# five define_server() delegations.
# No business logic. No @render.* or @reactive.* here.

from shiny import reactive
import polars as pl

# Authority: Library Sovereignty (ADR-003)
from app.src.bootloader import bootloader
from app.modules.recipe_start import recipe_choice
from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import SessionManager
from app.modules.recipe_copy import CopyOpener
from app.modules.session_data import remove_intake
from utils.table_keys import load_data_analysis_recipe
from app.handlers.recipe_gate_handlers import usable_config, define_server as _define_recipe_gate_server
from app.shared.catalogues import action_schemas, component_schemas
from app.shared.engines import PlotEngines
from app.modules.wrangle_studio import WrangleStudio
from app.modules.test_lab_studio import TestLabStudio
from app.modules.gallery_viewer import gallery_viewer
from app.modules.app_features_validator import AppFeaturesValidator
from app.modules.sidebar_validator import SidebarValidator
from app.modules.deployment_error import DeploymentError, exit_if_errors
from app.modules.orchestrator_helpers import (
    safe_input as _safe_input,
    DEFAULT_HOME_STATE,
)

# Flags that need the WrangleStudio state object (see server()).
_WRANGLE_STUDIO_FLAGS = ("blueprint_enabled", "t3_sandbox_enabled")

# The old BLUEPRINT's form catalogue (blueprint_arch.schema_registry, ADR-075) is filled from the one place that reads the
# registries (app/shared/catalogues.py, D-1137); the injection goes with the old BLUEPRINT (slice S21).
try:
    from blueprint_arch.schema_registry import register as _register_schema_catalogs
    _register_schema_catalogs(action_schemas(), component_schemas())
except ImportError:
    pass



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

    @reactive.Calc
    def active_collection_id():
        """Agnostic Discovery: fetches the first collection (join) in the data analysis recipe.

        Issue #24 (Eve, 2026-11-08): if there is no join in the recipe, there is just no
        join — plots can be made directly from a data schema that isn't joined with
        anything else (materialize_tier1's "Path A"). So when `joins:` is empty, fall back
        to the first plot's bare `target_dataset` instead of the placeholder
        "Untitled_Collection", which Path A doesn't recognise as a real dataset id.
        """
        cfg = active_cfg()
        collections = list(cfg.raw_config.get("joins", {}).keys())
        if collections:
            return collections[0]
        for group_spec in cfg.raw_config.get("analysis_groups", {}).values():
            for plot_entry in group_spec.get("plots", {}).values():
                target = plot_entry.get("target_dataset")
                if target:
                    return target
        return "Untitled_Collection"  # no joins and no plot has a target_dataset either

    # GATE-GAP-1: the gate version, published by recipe_gate_handlers (it checks the load gate when the user chooses a recipe or enters a user space, ADR-094, D-0768: no periodic check); active_cfg depends on it
    recipe_gate_version = reactive.Value(0)
    # W2: raised whenever this view moves to another session's flat copy of its template (`DataOrchestrator.set_recipe_run`: the sync, a Restore): `active_cfg` and every reader of the
    # recipe look again. The orchestrator holds the run; this value only says "it changed".
    recipe_run_version = reactive.Value(0)
    # The recipe HOME is showing (or opening) in this session: written by the opening and by the selector, read by the gate follower so that a recipe
    # refused on the very first screen (the selector value has not reached the server yet) is still named in the "no longer passes its checks" notice.
    shown_recipe = reactive.Value(None)

    # 1. Reactive Data Analysis Recipe Authority (Universal Architecture)
    @reactive.Calc
    def active_cfg():
        recipe_gate_version()
        recipe_run_version()
        # When the selector is hidden the deployment (or SPARMVET_DATA_ANALYSIS_RECIPE) names the data analysis recipe;
        # fall back to the data_analysis_recipe_id widget only when the selector is visible.
        data_analysis_recipe_id = recipe_choice(_safe_input(input, "data_analysis_recipe_id", None), bootloader.get_default_data_analysis_recipe())
        # issue #38 and GATE-GAP-1: none, or a recipe that is not usable (it failed the load gate): an empty stand-in; every
        # caller only reads `.raw_config` and renders its own "nothing to show" state (recipe_gate_handlers.usable_config)
        return usable_config(bootloader, data_analysis_recipe_id, load_data_analysis_recipe, orchestrator)      # W2: the session's flat copy of the template

    def _new_orchestrator():
        return DataOrchestrator(data_analysis_recipes_dir=bootloader.get_location("data_analysis_recipes"),
                                pipeline_data=bootloader.pipeline_data)
    orchestrator = _new_orchestrator()      # HOME's: its copy opener is set below, with the session manager (W2)
    # BP-COLOR-3: inject deployment palettes from deployment registry.
    # A factory works with built-ins alone when no registry is passed (library independence). `viz_factory` draws each plot with the
    # plot engine its entry or its recipe names (D-0219); today that is the plotnine factory.
    viz_factory = PlotEngines(palette_registry=bootloader.get_palettes())

    # Module Initialization (Phase 11-F / ADR-039 / ADR-071 positive inclusion)
    # WrangleStudio holds the Blueprint Architect state (logic stack, active component) that the
    # BLUEPRINT handlers and the Pipeline Audit panel read. It is created when any of them is on:
    # blueprint_enabled or t3_sandbox_enabled. (Until 2026-11-07 a separate developer_mode_enabled flag
    # created it, so app features with the audit panel but without it, standalone and
    # pipeline-exploration-advanced, ended on a blank page. That flag and wrangle_studio_enabled are retired:
    # blueprint_enabled alone controls the Blueprint Architect.)
    wrangle_studio = (WrangleStudio(session.id)
                      if any(bootloader.is_enabled(f) for f in _WRANGLE_STUDIO_FLAGS) else None)
    dev_studio = TestLabStudio() if bootloader.is_enabled("test_lab_enabled") else None

    # State Management
    anchor_path = reactive.Value(None)
    gallery_state = reactive.Value({})         # what the user left in the Gallery; survives a switch of space
    data_refresh_trigger = reactive.Value(0)   # incremented after data import to bust plot cache
    notification_log = reactive.Value([])      # UX-NOTIF-1: persistent alert log (last 20)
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
        from app.shared.notices import make_notifier

        @reactive.Effect
        def _warn_user_folder_not_writable():
            with reactive.isolate():
                make_notifier(notification_log)(_start_warning, type="warning", duration=15)
            _warn_user_folder_not_writable.destroy()

    # Per-session Blueprint Architect state (declared here so wrangle_studio.define_server
    # can reference them via lambda before blueprint_handlers registers them)
    _includes_map: reactive.Value = reactive.Value({})      # rel_path → abs_path for !include files
    _component_ctx_map: reactive.Value = reactive.Value({}) # rel_path → {role, schema_id, ...}
    _schema_registry: reactive.Value = reactive.Value({})   # schema_id → structural entry
    # BP-LINEAGE-NAV-1: shared signal — both lineage rail clicks and btn_import_data_analysis_recipe write
    # here; a single @reactive.Effect in blueprint_handlers calls _do_load_component() directly,
    # eliminating the js_eval → DOM click → input race condition.
    _selected_lineage_rel: reactive.Value = reactive.Value(None)

    print(f"DEBUG: Initializing Server with App features: {bootloader.app_features_label_with_id}")
    current_app_features = reactive.Value(bootloader.app_features_label_with_id)

    # Dependency Resolution: Data Tiers
    @reactive.Calc
    def tier1_anchor():
        """Scans the physical Parquet anchor (Predicate Pushdown ready)."""
        data_analysis_recipe_id = recipe_choice(_safe_input(input, "data_analysis_recipe_id", None), "default") or "default"   # "" (the prompt) is no recipe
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
    if wrangle_studio is not None and bootloader.is_enabled("blueprint_enabled"):
        wrangle_studio.define_server(
            input, output, session, lambda: tier1_anchor().collect_schema().names(), tier1_anchor, viz_factory,
            get_schema_registry=lambda: _schema_registry.get(),
            get_includes_map=lambda: _includes_map.get(),
            bootloader=bootloader,
            selected_lineage_rel=_selected_lineage_rel,
        )
    if bootloader.is_enabled("test_lab_enabled"):
        from app.handlers.test_lab_handlers import define_server as _define_testlab_server
        _define_testlab_server(input, output, session, dev_studio=dev_studio, bootloader=bootloader)

    # ── Handler Delegations (ADR-045 — Two-Category Law) ──────────────────────

    # HOME follows the load gate: the check on a choice, the recipe selector and its notes (GATE-GAP-1)
    _define_recipe_gate_server(input, output, session, bootloader=bootloader, safe_input=_safe_input,
                               recipe_gate_version=recipe_gate_version, notification_log=notification_log, shown_recipe=shown_recipe,
                               orchestrator=orchestrator)

    # W2: the line that says the session runs on its copy of the template
    from app.handlers.recipe_run_handlers import define_server as _define_recipe_run_server
    _define_recipe_run_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input,
                              recipe_run_version=recipe_run_version, data_refresh_trigger=data_refresh_trigger, notification_log=notification_log)

    # D-1058: the sessions of the chosen template are listed, never opened by themselves
    from app.handlers.session_list_handlers import define_server as _define_session_list_server
    _define_session_list_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input, session_manager=session_manager,
                                data_refresh_trigger=data_refresh_trigger, notification_log=notification_log)

    # W7: the notice that the template changed since the session took its copy, and "Keep my copy"
    from app.handlers.template_notice_handlers import define_server as _define_template_notice_server
    _define_template_notice_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input, session_manager=session_manager,
                                   recipe_run_version=recipe_run_version, data_refresh_trigger=data_refresh_trigger, notification_log=notification_log)

    # W4b: before the first run on a template's example data, "Replace it" or "Continue" (D-0967)
    from app.handlers.example_data_handlers import define_server as _define_example_data_server
    _define_example_data_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input, session_manager=session_manager,
                                data_refresh_trigger=data_refresh_trigger, recipe_run_version=recipe_run_version, notification_log=notification_log)

    # W6: a pipeline deployment hands its data to the session with no question (D-0974, D-0976, D-1007)
    from app.handlers.pipeline_data_handlers import define_server as _define_pipeline_data_server
    _define_pipeline_data_server(input, output, session, bootloader=bootloader, orchestrator=orchestrator, safe_input=_safe_input, session_manager=session_manager,
                                 data_refresh_trigger=data_refresh_trigger, recipe_run_version=recipe_run_version)

    # Home Theater: dynamic_tabs, sidebar_nav_ui, sidebar_tools_ui, right_sidebar, plots/tables
    from app.handlers.home_theater import define_server as _define_home_theater_server
    _define_home_theater_server(
        input, output, session,
        bootloader=bootloader,
        wrangle_studio=wrangle_studio,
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
    )

    # Pipeline Audit: the recipe's tier 2 steps and the audit steps that were added (requires t3_sandbox_enabled)
    if bootloader.is_enabled("t3_sandbox_enabled"):
        from app.handlers.audit_stack import define_server as _define_audit_server
        _define_audit_server(
            input, output, session,
            wrangle_studio=wrangle_studio,
            active_cfg=active_cfg,
            active_collection_id=active_collection_id,
            home_mode=home_mode,
            home_state=home_state,
            session_manager=session_manager,
            notification_log=notification_log,
            bootloader=bootloader,
            session_processing_issues=session_processing_issues,
            audit_initials=audit_initials,
        )

    # Blueprint Architect: data analysis recipe import, TubeMap, Lineage Rail, upload/save/download
    if bootloader.is_enabled("blueprint_enabled"):
        from app.handlers.blueprint_handlers import define_server as _define_blueprint_server
        _define_blueprint_server(
            input, output, session,
            bootloader=bootloader,
            wrangle_studio=wrangle_studio,
            orchestrator=_new_orchestrator(),      # W2: BLUEPRINT edits TEMPLATES (D-0847, D-0848): its own orchestrator, with no session copy, reads the template it edits
            safe_input=_safe_input,
            includes_map=_includes_map,
            component_ctx_map=_component_ctx_map,
            schema_registry=_schema_registry,
            selected_lineage_rel=_selected_lineage_rel,
            active_cfg=active_cfg,
        )

    def _blueprint_alert(text: str, kind: str = "warning") -> None:
        """One line of the new BLUEPRINT screen in HOME's Alerts panel (D-1383); no pop-up, the panel keeps the last 20 lines."""
        from datetime import datetime
        with reactive.isolate():
            notification_log.set((notification_log.get() + [{"ts": datetime.now().strftime("%H:%M:%S"), "msg": str(text), "type": kind}])[-20:])

    # The new BLUEPRINT screen (slice BP-S18): replaces the old one at once (Eve, question 233). Its sessions live in BLUEPRINT's own folder of the app folder (D-1144).
    if bootloader.is_enabled("blueprint_enabled"):
        from app.blueprint.helper_tab import HelperPanel
        from app.blueprint.screen import blueprint_server
        from app.blueprint.settings import BlueprintSettings
        from app.modules.name_budget import name_problem
        blueprint_server("bp", BlueprintSettings(bootloader.get_app_folder("blueprint"), edit_text_enabled=bootloader.is_enabled("data_analysis_recipe_edit_enabled"),
                                                 name_check=name_problem, plot_engines=viz_factory, alerts=_blueprint_alert,
                                                 helper=HelperPanel.from_bootloader(bootloader)))      # the Claude helper's tab, None when the deployment does not offer it (BP-S20)

    # Gallery: filtering and preview only — static reference browser (rules_ui_dashboard.md §5)
    if bootloader.is_enabled("gallery_enabled"):
        from app.handlers.gallery_handlers import define_server as _define_gallery_server
        _define_gallery_server(
            input, output, session,
            bootloader=bootloader,
            safe_input=_safe_input,
            gallery_state=gallery_state,
        )

    # Ingestion & app features switching
    from app.handlers.ingestion_handlers import define_server as _define_ingestion_server
    _define_ingestion_server(
        input, output, session,
        bootloader=bootloader,
        current_app_features=current_app_features,
        safe_input=_safe_input,
    )
