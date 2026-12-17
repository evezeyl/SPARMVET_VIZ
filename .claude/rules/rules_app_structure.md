---
trigger: always_on
deps:
  provides: [rule:app_structure_law, rule:two_category_law, rule:handler_module_boundary]
  documents: [app/handlers/, app/modules/, app/src/server.py]
  consumed_by: [.claude/knowledge/dependency_index.md]
---

# App Structure Rules (ADR-045)

**Authority:** @dasharch
**Status:** FINALIZED / ARCHITECTURAL LOCK (2026-04-23)

This rulebook governs the internal structure of the `app/` package. It enforces the decomposition of `app/src/server.py` into a thin orchestrator plus focused handler modules and a pure data analysis recipe introspection module.

---

## 1. The Two-Category Law (The Hard Boundary)

All code in `app/` falls into exactly one of two categories. **Mixing them is a protocol violation.**

| Category | Where it lives | Rule |
|---|---|---|
| **Pure data analysis recipe introspection** | `libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py` (Phase 29 move — ADR-067) | Zero Shiny imports. Zero `input`/`output`/`session`. Pure Python functions — importable from headless scripts, test suites, CLI tools, and export handlers without side effects. Formally shared infrastructure (ADR-074). |
| **Shiny reactive wiring** | `app/handlers/<concern>.py` | Contains `@render.*`, `@reactive.Effect`, `@reactive.Calc`. Receives shared state via explicit `define_server(...)` keyword arguments. **Never imported by non-Shiny contexts.** |

**Violation examples:**
- Adding a `@render.ui` decorator inside `data_analysis_recipe_navigator.py` → FORBIDDEN.
- Importing from `app/handlers/blueprint_handlers.py` in a headless debug script → FORBIDDEN (handler files carry Shiny registration side-effects).
- Calling `build_sibling_map()` directly inside `server.py` without going through a handler → ALLOWED (it is a pure function), but new callers in `server.py` should be delegated to handlers.

---

## 2. Directory Map

```
app/
├── src/
│   ├── server.py          # Thin orchestrator only (242 lines; hard limit ~250, see §3).
│   ├── ui.py              # Static Shiny UI shell. CSS. No reactive logic.
│   └── bootloader.py      # Path authority & app features bootstrap (ADR-031).
│
├── modules/               # App-layer modules: importable and testable. May import Shiny for UI-helper classes (by design — app layer only).
│   ├── orchestrator.py         # DataOrchestrator — HOME's build: the session's files (locator), the keys and cache (utils.table_keys), the audit copies, the tier 3;
│   │                           # it runs the parts, the store and the explanations of app/shared/build.py (BP-S8a, BP-S8b, BP-S8c).
│   ├── orchestrator_helpers.py # Pure helpers for server.py (safe_input, DEFAULT_HOME_STATE).
│   ├── wrangle_studio.py       # WrangleStudio — Blueprint Architect UI class (~2360 lines, the largest module).
│   ├── gallery_viewer.py       # GalleryViewer — static gallery browser.
│   ├── test_lab_studio.py      # TestLabStudio — TEST_LAB tools (renamed from dev_studio.py).
│   ├── exporter.py             # SubmissionExporter — gallery submission (imported only by tests today, F-20).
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
│   ├── audit_tiers.py          # The right panel of Audit mode per tier: which tiers the item shown has, the recipe's own steps (no Shiny).
│   ├── view_badge.py           # What a data/plot panel shows (e.g. "T2 identical to T1").
│   ├── renamed_keys.py         # Old configuration key/flag/name refusal (ADR-091/092).
│   ├── deployment_error.py     # DeploymentError, exit_if_errors — fail-fast error records.
│   └── help_registry.py        # Help content registry (not wired into the running app, F-20).
│
├── blueprint/             # BLUEPRINT's new code (design round 2; slice BP-S14). Imports the libraries and `app/shared` only, never `app.modules`, `app.handlers` or `app.src` (test_import_boundary rule 1).
│   ├── check_service.py        # CheckService: the build check after each change, "What HOME would say" (the shared gate and data check), the Gallery check, the data check of Validate.
│   ├── problem_form.py         # From a problem path of the checker to the form node that fixes it.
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
│   ├── step_bar_handlers.py    # The step bar (Audit mode): the band, the switch Condition | Drop columns, the step in words, the ONE button Try; mounts the fold-out. Words: app/modules/step_bar.py.
│   ├── trial_handlers.py       # The effects of the ONE way to create an audit step: Try (a condition, or a column drop), the marks, the reason, Add to audit pipeline; the fold-out of the step bar.
│   ├── session_handlers.py     # Session panel: import, restore, delete.
│   ├── export_handlers.py      # Export panel and bundle; the key check (ADR-089).
│   ├── data_import_handlers.py # Data Import panel: upload, assign, replace metadata.
│   ├── blueprint_handlers.py   # Blueprint Architect: data analysis recipe import, lineage, TubeMap (~2800 lines). RETIRED at BP-S21; the screen is app/blueprint/screen.py (BP-S18).
│   ├── gallery_handlers.py     # Gallery: filtering, preview, clone, submission.
│   ├── ingestion_handlers.py   # Data analysis recipe file ingestion (btn_ingest).
│   └── test_lab_handlers.py    # Test Lab tools: scaffolding, ID reconciliation, synthetic data.
│
└── assets/                # Static/utility scripts (no Shiny).
    └── normalize_data_analysis_recipe_fields.py   # (the export's report.qmd is written by `app/handlers/export_handlers.py`; the template file was removed in ES-6)
```

---

## 3. `server.py` Permitted Content (Thin Orchestrator Only)

`server.py` MUST contain ONLY the following. Nothing else.

1. **Imports** of modules, handlers, and libraries.
2. **Module initialisation**: `WrangleStudio(session.id)`, `TestLabStudio()`, `DataOrchestrator(...)`, `VizFactory(...)`.
3. **Shared reactive state** (`reactive.Value`): `anchor_path`, `snapshot_steps`, `current_app_features`, and the HOME view state `home_mode` (Exploration or Audit), `data_view` (Source, T1, T2, T3) and `source_table` (D-0016, D-0310; built 2026-11-20, slice B).
4. **Shared reactive calcs** (`@reactive.Calc`): `active_collection_id`, `active_cfg`, `tier1_anchor`. These are shared because multiple handlers depend on them. (`tier_reference` and `tier3_leaf` were removed 2026-11-06: they fed outputs that no UI mounted; the tables of each view are resolved in `home_theater.py` and the orchestrator; there is no "My view" any more, D-0179.)
5. **Shared utility functions**: `_safe_input`, `_apply_tier2_transforms`. These are pure helpers used by multiple handlers.
6. **Five `define_server(...)` delegation calls** — one per handler module, in dependency order.

**Hard limit:** `server.py` MUST NOT grow beyond ~250 lines. Any new reactive output/effect belongs in a handler.

---

## 4. `libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py` — Public API

**Moved to `libs/blueprint_arch/` in Phase 29 (ADR-067).** The module is formally shared infrastructure (ADR-074) — importable from any context without Shiny side-effects.

The `DataAnalysisRecipeNavigator (data_analysis_recipe_navigator.py)` module exports five public functions (no leading underscore). `build_plot_lineage`, `recipe_structure`, `recipe_structure_of_file` and `sibling_map` moved unchanged to `libs/utils/src/utils/recipe_structure.py` (BP-S21a, D-1136: HOME's export uses them, so they belong to a shared library). Internal sub-helpers within those functions remain private.

| Public Function | Signature | Returns |
|---|---|---|
| `build_sibling_map(data_analysis_recipe_path_str)` | `str → dict` | `rel_path → {role, schema_id, schema_type, siblings, ingredients}` |
| `build_schema_registry(data_analysis_recipe_path_str, includes_map)` | `str, dict → dict` | `schema_id → {schema_type, input_fields, wrangling, output_fields, …}` |
| `build_lineage_chain(selected_rel, ctx_map)` | `str, dict → list[dict]` | Ordered `[{rel, schema_id, role, label, is_active}]` |
| `load_fields_file(abs_path)` | `Path → dict` | ADR-041 Rich Dict with ADR-014 unnesting |
| `resolve_fields_for_schema(schema_id, ctx_map, inc_map)` | `str, dict, dict → dict` | ADR-041 Rich Dict, recursive with cycle guard |
| `get_plot_ids_in_group(group_id, data_analysis_recipe_path)` | `str, str → list[str]` | Forward trace — all plot IDs declared in an analysis group (ADR-074). |

**Import pattern** (from any context):
```python
from blueprint_arch.data_analysis_recipe_navigator import (
    build_sibling_map, build_schema_registry, build_lineage_chain,
    load_fields_file, resolve_fields_for_schema,
    get_plot_ids_in_group
)
from utils.recipe_structure import build_plot_lineage, recipe_structure_of_file   # `str, str → list[dict]`: backward trace of a plot to its T1 root (ADR-074), used by the export bundle lineage graph
```

---

## 5. Handler `define_server(...)` Contract

Every handler module MUST expose exactly one entry point:

```python
def define_server(input, output, session, *, <explicit_dependencies>):
    """Registers all @render.* and @reactive.* for <concern>."""
    ...
```

**Rules:**
- `input, output, session` are always the first three positional arguments.
- All shared state and calcs MUST be passed as **keyword-only arguments** (after `*`) to prevent positional errors.
- The function MUST NOT `return` anything. Side effects (registrations) only.
- Dependencies MUST be minimal — only pass what the handler actually uses.

**Example signature:**
```python
# app/handlers/home_theater.py
def define_server(input, output, session, *,
                  active_cfg, tier1_anchor,
                  current_app_features, anchor_path, snapshot_steps,
                  wrangle_studio, orchestrator, viz_factory, bootloader):
```

---

## 6. Ownership Matrix — Where to Make Changes

| I need to change... | Edit this file |
|---|---|
| How the Home tabs are built / dynamic tabs / plots / data preview | `app/handlers/home_theater.py` |
| Left sidebar panel dispatch (which panel renders for which workspace) | `app/handlers/home_theater.py` (`sidebar_tools_ui`, `_build_left_sidebar`) |
| Filter builder (add row / apply / reset) | `app/handlers/filter_and_audit_handlers.py` |
| The step bar (the entry that creates an audit step: what it acts on, the kind switch, the step in words, the button Try) | `app/handlers/step_bar_handlers.py` (words: `app/modules/step_bar.py`) |
| What Try, the marks, the reason and Add to audit pipeline do (a condition or a column drop), the fold-out | `app/handlers/trial_handlers.py` (rules: `app/modules/audit_try.py`, `audit_add.py`; engine: `audit_trial.py`) |
| Data preview column selector | `app/handlers/home_theater.py` |
| Export results bundle (zip / plots / data / Quarto) | `app/handlers/export_handlers.py` |
| Import an export bundle or a session zip (one reader, all checks before anything is written, ADR-108) | `app/modules/session_import.py` (pure logic) / `app/handlers/session_handlers.py` (both Import controls hand it the file) |
| The session part of an export bundle and of a session zip (one writer), the steps check of an export | `app/modules/session_part.py` (the writer itself: `SessionManager.write_session_part`) |
| Session save / restore / import / delete | `app/handlers/session_handlers.py` |
| Data Import panel (upload, assign, replace metadata) | `app/handlers/data_import_handlers.py` |
| The Pipeline Audit stack (Violet recipe steps, the cards of the added steps, the bin) | `app/handlers/audit_stack.py` (the session save: `app/modules/audit_session_save.py`) |
| Blueprint Architect data analysis recipe import / TubeMap / Lineage Rail | `app/handlers/blueprint_handlers.py` |
| Gallery filtering, preview, clone, submission | `app/handlers/gallery_handlers.py` |
| Data ingestion (btn_ingest) | `app/handlers/ingestion_handlers.py` |
| Test Lab tools (scaffolding, ID reconciliation, synthetic data) | `app/handlers/test_lab_handlers.py` |
| Which panel types exist, their gate flag, their label | `app/modules/sidebar_registry.py` (ADR-073) |
| How data analysis recipes are parsed structurally (sibling map, registry, lineage) | `libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py` |
| BLUEPRINT form catalog + `ui_schema` registry at startup | `libs/blueprint_arch/src/blueprint_arch/schema_registry.py` (ADR-075) |
| The static Shiny HTML shell / CSS | `app/src/ui.py` |
| Path authority / app features bootstrap | `app/src/bootloader.py` |
| Shared reactive state or tier calcs | `app/src/server.py` (§3 only) |
| Tier 1, Tier 2 and Tier 3 parts (the engine and the steps of a tier, the assembler of a join, the step-by-step run of a tier 3), the store of a built table into a named folder, the naming of the stored tables, the plain error of a failed build, the draw of a plot | `app/shared/build.py` (BP-S8b, BP-S8c; HOME and BLUEPRINT share it) |
| When HOME builds or serves a stored table (its keys, its cache, the audit copies, the tier 3) | `app/modules/orchestrator.py`, `libs/utils/src/utils/table_keys.py` |
| The catalogues of the checker, the choice of the engine, whose fault a failure is, the notices of the panels, the read of a source table and the build of tier 1 and tier 2 (shared by HOME and BLUEPRINT, D-1137) | `app/shared/` |
| BLUEPRINT's checks of a draft (build check, "What HOME would say", Gallery check, data check of Validate, problem path to form node) | `app/blueprint/check_service.py`, `problem_form.py`, `draft_reader.py` (BP-S14; imports `app/shared` and the libraries only) |
| The verdict on a recipe (HOME's gate) and the check of its data, shared by HOME and BLUEPRINT | `app/shared/gate.py`; HOME's reader of the tables: `app/modules/home_data_check.py`; HOME's sentences about it and the contact: `app/modules/data_analysis_recipe_validator.py` |
| Whether a file can be the data of a table (the format by name, the ingestion's read of the whole file, the repeated id of the metadata), shared by HOME's Data Import and TEST_LAB; HOME's own rules on top (identical metadata, files that share a file, the ids of a metadata update, the copy) | `app/shared/file_check.py` (TL6); HOME: `app/modules/data_import_check.py` |
| Which file a table is read from in HOME (the session copies, the name the user knows) | `app/modules/orchestrator.py` (`locate_dataset_file`, `_source_file`, `locator`); the read itself is `app/shared/build.py` |
| Visual plot composition / predicate pushdown ops | `libs/viz_factory/` |
| Data wrangling actions | `libs/transformer/` |

---

## 8. Home Theater Handler: the shell stability rule

Design (the reactive values of the filter builder, the data preview outputs, the export controls and the bundle contents): `.claude/design/spaces/HOME.md` sections 8, 22 and 24; `.claude/design/export_specification.md`.

**Shell stability pattern** (mandatory — see `project_conventions.md §3a`):
- `sidebar_filters` (shell): reads only `current_app_features.get()`. Mounts `output_ui` slots for sub-outputs.
- `filter_rows_ui`, `filter_form_ui`, `filter_controls_ui`, `filter_t3_btn_ui`: independent `@output @render.ui` functions reading only what they need.
- Reason: re-rendering the shell destroys child `output_ui` DOM nodes — Shiny cannot rebind destroyed IDs.

Design (type coercion of `_apply_filter_rows`, the data preview outputs, the export bundle symbols): `.claude/design/spaces/HOME.md` sections 8 and 24, `.claude/design/export_specification.md`.

## 7. Verification Protocol

The record of the behaviour-neutral refactor of 2026-04-23 (three checks passed) is archived in `.claude/outdated/rules/rules_app_structure_refactor_verification_2026-04-23.md`. A change of `app/` is verified by the tests named in `rules_verification_testing.md` section 8.
