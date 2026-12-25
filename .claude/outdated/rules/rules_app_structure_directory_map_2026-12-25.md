> Replaced on 2026-12-25 in `.claude/rules/rules_app_structure.md` section 2: the file map was incomplete and repeated the first lines of the modules; the live section keeps the folders and the boundaries. Nothing here is a rule.

---

## 2. Directory Map

```
app/
├── src/
│   ├── server.py          # Thin orchestrator only: wiring, no logic (see §3).
│   ├── ui.py              # Static Shiny UI shell. CSS. No reactive logic.
│   └── bootloader.py      # Path authority & app features bootstrap (ADR-031).
│
├── modules/               # App-layer modules: importable and testable. May import Shiny for UI-helper classes (by design — app layer only).
│   ├── orchestrator.py         # DataOrchestrator — HOME's build: the session's files (locator), the keys and cache (utils.table_keys), the audit copies, the tier 3;
│   │                           # it runs the parts, the store and the explanations of app/shared/build.py (BP-S8a, BP-S8b, BP-S8c).
│   ├── orchestrator_helpers.py # Pure helpers for server.py (safe_input, DEFAULT_HOME_STATE).
│   ├── page_connection.py      # keeps the page of the user connected while the app works for a long time (opening a large recipe). Without it the web server closes the page after 20 seconds without an answer, and the user sees a grey page that never comes back. (No Shiny.)
│   ├── gallery_viewer.py       # GalleryViewer — static gallery browser.
│   ├── test_lab_studio.py      # TestLabStudio — TEST_LAB tools (renamed from dev_studio.py).
│   ├── session_manager.py      # SessionManager — session ghost files, legacy format refusal.
│   ├── session_import.py       # import_zip() — the ONE reader of every import, an export bundle or a session zip: all checks first, then all or nothing; the audit log carried and continued (ADR-108, ES-3, ES-4; it replaced bundle_importer.py).
│   ├── session_part.py         # the ONE writer of the session part of a zip (export bundle `session/<id>/` and session zip), the steps check of the export (C4), the temporary session built at export (ADR-108, ES-2).
│   ├── sidebar_registry.py     # PANEL_REGISTRY — panel type → gate flag → label (ADR-073).
│   ├── sidebar_validator.py    # SidebarValidator — startup check of the slot registry.
│   ├── app_features_validator.py # AppFeaturesValidator — startup check of the flags.
│   ├── data_analysis_recipe_info.py # info_lines() — renders a data analysis recipe's info: block.
│   ├── data_analysis_recipe_validator.py # What HOME says around the gate and what an upload needs: the sentences for a recipe whose data is not usable (DataStatus), the contact, the read of an uploaded file (no Shiny).
│   ├── home_data_check.py      # HOME's reader of the tables for the check of the data (HomeTableReader over DataOrchestrator): check_data_analysis_recipe_data, validate_data_analysis_recipe_data, data_paths_of (BP-S9, no Shiny).
│   ├── data_import_check.py    # Data Import: a file is accepted iff the ingestion reads it; all files or none; writes where the orchestrator reads (no Shiny).
│   ├── t3_audit_engine.py      # Pure helpers for T3 (filter/drop application). No Shiny.
│   ├── audit_add.py            # The audit entry, one place at a time: "Confirm and add", the pending places, the coverage of a decision (no Shiny).
│   ├── audit_log.py            # The audit log of a session: records, hash chain, human view, size warning (no Shiny).
│   ├── audit_log_use.py        # Where the log is and the writes the entry, the bin, the restore and the export make; never stops a step (no Shiny).
│   ├── audit_readers.py        # Who reads a place, said before an audit step is added there: the lines "who reads this place" of the trial panel; informs, refuses nothing (no Shiny).
│   ├── step_reach.py           # Which plots an audit step reaches and which place holds it: the choice "every plot that reads this table" or "only one plot", with the plain sentence (no Shiny).
│   ├── place_path.py           # The places of a plot and HOME's data choice in the `from:` form: plot_path, choices, table_choices, resolve (no Shiny).
│   ├── recipe_open.py          # The one tuple RECIPE_CANNOT_OPEN: what "the open recipe cannot be opened now" means for a reader that runs inside a reactive effect or calc (no Shiny).
│   ├── export_places.py        # The places an export writes as table files (T1, named T2 and T3, `_audited` copies) and the one reader of their tables (no Shiny).
│   ├── export_lineage.py       # The nodes and edges of `lineage/lineage_graph.json` and of the Data Lineage diagram, taken from the recipe graph (no Shiny).
│   ├── export_audit_check.py   # The check of the audit steps before an export writes anything: a failed step is told by name, a fault of the machine is raised as it is (no Shiny).
│   ├── export_fault.py         # The one plain line when an export ends in a fault that no refusal names (no Shiny).
│   ├── audit_tiers.py          # The right panel of Audit mode per tier: which tiers the item shown has, the recipe's own steps (no Shiny).
│   ├── view_badge.py           # What a data/plot panel shows (e.g. "T2 identical to T1").
│   ├── renamed_keys.py         # Old configuration key/flag/name refusal (ADR-091/092).
│   ├── deployment_error.py     # DeploymentError, exit_if_errors — fail-fast error records.
│   └── help_registry.py        # Help content registry (not wired into the running app, F-20).
│
├── blueprint/             # BLUEPRINT's new code (design round 2; slice BP-S14). Imports the libraries and `app/shared` only, never `app.modules`, `app.handlers` or `app.src` (test_import_boundary rule 1).
│   ├── check_service.py        # CheckService: the build check after each change, "What HOME would say" (the shared gate and data check), the Gallery check, the data check of Validate.
│   ├── problem_form.py         # From a problem path of the checker to the form node that fixes it.
│   ├── form_text.py            # What a form box shows for a value of the recipe and how a changed box is read; an untouched box is not read, so Save keeps the recipe as written (no Shiny).
│   ├── draft_reader.py         # The tables of a draft recipe read from its own example data, for the shared data check (app/shared/gate.py TableReader).
│   ├── screen.py               # The BLUEPRINT screen as a Shiny module (blueprint_ui, blueprint_server): top bar, left tree and map panel, centre work tabs with Claude last, right forms (BP-S18); draws and routes clicks only, no rule of its own.
│   ├── screen_model.py         # ScreenModel: the headless controller of one open draft session (tree, steps, forms, check line, each change as ONE undoable edit; no Shiny).
│   ├── settings.py             # BlueprintSettings and ScreenHooks: what the screen needs from the deployment, built by server.py and handed in (the screen imports no bootloader).
│   ├── new_recipe_flow.py      # "New recipe from data files": the uploaded files, the id and join choices, and create_session, which scaffolds the draft into a new BLUEPRINT session (no Shiny).
│   ├── map_panel.py            # The "Map of the data" in the left panel (BP-S19): the shared lineage picture; one selection with the tree; pure parts plus map_ui and map_server.
│   └── helper_tab.py           # The Claude helper as the last tab of the centre panel (BP-S20, D-1364): HelperPanel is made by ui.py and server.py and mounted by the screen; the screen imports no helper module.
│
├── shared/                # What HOME and BLUEPRINT both use (D-1137; slice BP-S7). Imports the libraries (and Shiny for the notices) only,
│   │                      # never app.modules, app.handlers or app.src (rule 2 of app/tests/test_import_boundary.py).
│   ├── catalogues.py           # checker_catalogs(), engine_tables(), action_schemas(), component_schemas(): the registries as plain data, one place.
│   ├── build.py                # The read of a source table (BP-S8a): read_table (the ingestion, the full read check, the completion of the ids), read_plain, id_report,
│   │                           # duplicate_ids_of; the caller hands in the file and its shown name (SourceFile) and a locate for the other tables; ReadMemo.
│   │                           # The parts of tier 1, tier 2 and tier 3 (BP-S8b, BP-S8c): ingredient_parts, join_parts (JoinParts), tier2_parts, tier3_parts, tier3_frames, schemas_of; the store into a folder
│   │                           # the caller names: tier1/2/3_path_for, stored_stem, TIER1/2/3_KEY_META, store_table; the failure explanations: explain_table_failure,
│   │                           # explain_join_failure, explain_tier2_failure, explain_tier3_failure; inputs_changed_during_build_notice; the draw: draw_plot (returns the checked figure), draw_plot_proof (HOME's opening). The keys and the cache stay the caller's.
│   ├── engines.py              # The choice of the engine: REGISTRY, data_entry, plot_entry, PlotEngines (D-0219, D-0247).
│   ├── gate.py                 # HOME's gate, shared with BLUEPRINT (BP-S9, D-1137): the verdict on a recipe (validate_data_analysis_recipe, checker_problems, checker_advices, engine_load_problems) and the check of its data (check_data through a TableReader). HOME's rule of the stored names (name_check) and HOME's reader of the tables are handed in: app/shared imports nothing of app.modules.
│   ├── file_check.py           # TL6 (D-1137, D-1162): check_file, FileCheck, table_kind, reason, say: the check of one file as the data of one or more tables (the format by name, the ingestion's read of the whole file, the repeated id of the metadata), the part of HOME's Data Import that depends on no session; HOME's Data Import and TEST_LAB call it. HOME's session rules are handed in as its two hooks (before_read, after_read).
│   ├── failure_kind.py         # failure_kind(), RECIPE_FAULT_TYPES: a fault of the recipe or its data, or of the machine.
│   └── notices.py              # make_notifier() and the result lines of the panels (result_id, Scope, scope_change, combine).
│
├── handlers/              # Shiny wiring only. One concern per file.
│   ├── __init__.py
│   ├── home_theater.py         # Home mode: tabs, sidebar, plots, tables, panel dispatch.
│   ├── audit_stack.py          # Pipeline Audit: the recipe's tier 2 steps, the audit steps that were added (cards, the bin that removes one and saves the session).
│   ├── filter_and_audit_handlers.py # Filter builder: the condition (the form, mounted once in the Filters panel in both modes) and Apply (Exploration). (FLOW-3, D-0662, D-0672: the audit step is made in the step bar and `trial_handlers.py`.)
│   ├── step_bar_handlers.py    # The step bar (Audit mode): the band, the step in words and where it is written, the column drop's button Try (the Try of a condition is mounted in the Filters panel); mounts the fold-out. Words: app/modules/step_bar.py.
│   ├── trial_handlers.py       # The effects of the ONE way to create an audit step: Try (a condition, or a column drop), the reason, the initials, "Confirm and add" at each place; the fold-out of the step bar.
│   ├── session_handlers.py     # Session panel: import, restore, delete.
│   ├── export_handlers.py      # Export panel and bundle; the key check (ADR-089).
│   ├── data_import_handlers.py # Data Import panel: upload, assign, replace metadata.
│   ├── gallery_handlers.py     # Gallery: filtering, preview, clone, submission.
│   └── test_lab_handlers.py    # Test Lab tools: dummy data, anonymisation (the Prepare and check files screen is app/testlab/).
│
└── assets/                # Static/utility scripts (no Shiny).
    (empty: the export's report.qmd is written by `app/handlers/export_handlers.py`)
```

---
