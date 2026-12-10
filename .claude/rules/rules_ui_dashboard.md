---
trigger: always_on
deps:
  provides: [rule:ui_orchestration, rule:theatre_layout, rule:sidebar_law]
  documents: [app/handlers/home_theater.py, app/handlers/session_handlers.py, app/handlers/export_handlers.py, app/handlers/filter_and_audit_handlers.py, libs/blueprint_arch/src/blueprint_arch/blueprint_mapper.py]
  consumed_by: [.claude/knowledge/dependency_index.md]
---

## 1. UI Orchestration & Aesthetics (ADR-027–030)

- **Library Sovereignty:** UI MUST NOT duplicate logic; it MUST call libraries in `./libs/`.
- **Dynamic discovery:** Tabs and column filters MUST be derived from data analysis recipes and Polars schemas at runtime.
- **T3 = Publication Finisher (§12, ui_implementation_contract.md):** Tier 3 scope is **permanently locked** to the audit steps: row filters, row exclusions and column drops, each with a reason. Removed (D-0665): the authoring of aesthetic overrides (Plot Style panel; `ui_implementation_contract.md` 12g.9) and `developer_raw_yaml` (`test_removed_audit_step_type.py`). The Reshuffle seed pin stays in `t3_plot_overrides`. It is NOT a wrangling sandbox — no action-picker UI, and no importing of recipe content from elsewhere (not even Gallery, ADR-093). Wrangling belongs in T1/T2 data analysis recipes.
- **audit steps IS the Audit Trace:** There is no separate FILTERS.txt for T3. The T3 YAML audit trail (list of AuditStep dicts) is the complete audit trail. The seed pins of plots are stored separately as `t3_plot_overrides` and are listed in the export report (`plot_seeds`); no `aesthetic_override` node is authored (D-0665).
- **Two kinds of file in a session** (the folder `{app folder}/sessions/{session_id}/`, named by the stable id of its register; see `ui_implementation_contract.md §12d` and `.claude/design/session_register.md`): (1) the register `session.json` — made when the recipe and its data are loaded, updated when the recipe or the metadata changes. (2) A save of the audit steps (`audits/<audit id>/audit_{timestamp}.json`) — written each time a step is added with "Add to audit pipeline" (FLOW-3; there is no Apply and no staged step): only steps added with a reason are saved, and there is no save on a panel switch (D-0302).
- **State Feedback:** When a plot is "In-Calculation" (recalc ONLY applies to Tier 3 since Tiers 1/2 are immutable Parquet caches), the UI must use a dimming overlay with a "recalculating" message.

## 2. Left vs Right Panel Behaviors (ADR-073)

**Sidebars are configured via the app features file, not hardcoded in Python.** Each app features file declares a `workspaces:` section with independent left/right sidebar configs per workspace (Home, Blueprint, Gallery, Test Lab). See `ui_implementation_contract.md §11` and `docs/workflows/ui_app_features.qmd` for the full slot registry spec and panel type reference.

**Two-layer resolution:** (1) The app features file **slot list** controls which panel types appear and in what order. (2) Each panel type has a **gate flag** — if the flag is disabled, the panel is silently skipped. Flags and cascade rules are completely independent of the slot list.

- **Left Sidebar**: Content is workspace-dependent. Switching workspaces physically replaces the left sidebar DOM (not CSS-hide). Panel content per workspace is declared in `workspaces.<ws>.left_sidebar.panels`. Panels are registered in `app/modules/sidebar_registry.py` (`PANEL_REGISTRY`).

  **Available Home panel types** (gate flags in parentheses): `data_analysis_recipe_info` (none), `deployment_info` (none), `data_analysis_recipe_choice` (`data_analysis_recipe_selector.visible`), `filters` (`interactivity_enabled`), `data_import` (`metadata_ingestion_enabled`), `export` (`export_enabled`), `session_management` (`session_management_enabled`). See `ui_implementation_contract.md §11d` for complete table.

  **Filter behavior unchanged:** `_pending_filters` / `applied_filters` state is preserved across workspace switches; filter widgets are only mounted when `workspaces.home.left_sidebar.panels` contains `filters` and the gate flag is on.

- **Right Sidebar**: Same slot registry pattern. Current built-in types: `audit_stack` (gate: `t3_sandbox_enabled`), `notification_log` (none), `blueprint_logic` (gate: `blueprint_enabled`). Visibility is driven by `workspaces.<ws>.right_sidebar.visible` in the app features file — **not** by app features name comparison in `ui.py` (that was an ADR-053 violation, now fixed by ADR-073/task 25-O).

- **Sidebar visibility**: `visible: false` excludes the container from the DOM. Auto-hide: if all panels skip (all gate flags off) and `visible` is unset, sidebar is excluded. `visible: true` with no active panels renders an empty container (allowed for branding/info-only configs).

- **The Focus Mode (ADR-038)**: Gallery workspace left sidebar shows only `gallery_search` panel — operation controls (Import/Session) are not in its slot list, providing automatic focus mode without extra gating logic.

- **The Gatekeeper**: the button on screen is "Confirm and add", one per place (`trial_handlers.py:446, 611`; the entry of the right panel, `home_theater.py:2948`); it is locked until the step has a reason (`audit_add.can_add`); one plain line under it says why. There is no separate Apply and no staged ("pending") step since FLOW-3 (D-0672).

## 3. App features Reactivity Matrix (Component Masking)

The UI dynamically alters component availability based on the templates in `config/app_features/`. Below is the authoritative component mapping (updated ADR-052, 2026-05-01):

| App features | passive_exploration | t3_audit | Filters | Right Sidebar | Gallery | Test Lab | Sessions | Export Bundle | Export Graph |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **1. pipeline-static** | ❌ | ❌ | Hidden (static msg) | **Excluded from layout** | ❌ | ❌ | ❌ | ✅ | ❌ |
| **2. pipeline-exploration-simple** | ✅ | ❌ | Exploration disclaimer | **Excluded from layout** | ❌ | ❌ | ❌ | ✅ | ❌ |
| **3. pipeline-exploration-advanced** | ✅ | ✅ | Full + T3 audit | **Visible** | ❌ | ❌ | ✅ | ✅ | ✅ |
| **4. standalone** | ✅ | ✅ | Full + T3 audit | **Visible** | ✅ | ❌ | ✅ | ✅ | ✅ |
| **5. developer** | ✅ | ✅ | Full + T3 audit | **Visible** | ✅ | ✅ | ✅ | ✅ | ✅ |
| **6. qa** | ✅ | ✅ | Full + T3 audit | **Visible** | ✅ | ✅ | ✅ | ✅ | ✅ |

**passive_exploration**: Exploration mode: filters on the table viewed (Source, T1, T2 or T3) change only that table, never the plot; nothing saved, no audit trail (D-0019, D-0310, D-0327).
**t3_audit**: Audit mode: promotes filters/drops to audit steps (mode switch, Compare, right sidebar, Try and Add to audit pipeline with the reason gatekeeper, audit trail export) (D-0016, D-0018).

**App features file flags** (in `config/app_features/<app features>.yaml`):
`interactivity_enabled`, `blueprint_enabled`, `test_lab_enabled`, `gallery_enabled`, `comparison_mode_enabled`, `session_management_enabled`, `import_helper_enabled`, `export_enabled`, `metadata_ingestion_enabled`, `data_ingestion_enabled`.

**`qa` app features:** Mirrors `developer` flags but sets `automation.ghost_save: false` for deterministic Playwright runs (no background ghost writes during smoke tests). It is the recommended `SPARMVET_APP_FEATURES` for CI.

**New flags (Phase 25 / ADR-052):**
`data_analysis_recipe_selector.visible` — hides Data analysis templates dropdown for pipeline app features files (when false, the deployment must name the data analysis recipe with `default_data_analysis_recipe`, or `SPARMVET_DATA_ANALYSIS_RECIPE` for one run; otherwise the app stops, ADR-091).
`testing_mode` — true = pre-fill data selector from data analysis recipe default paths; false = data injected by pipeline or chosen by user.

**Pipeline app features files are always production-mode**: `pipeline-static` and `pipeline-exploration-simple` always have `testing_mode=false` and `data_analysis_recipe_selector.visible=false`. Testing of pipeline integrations uses a more capable app features.

**Right sidebar layout (ADR-073):** Structural exclusion is now driven by `bootloader.get_sidebar_config("home", "right").visible` — set to `false` in `pipeline-static` and `pipeline-exploration-simple` app features files. This replaces the previous `SPARMVET_APP_FEATURES` env-var comparison in `ui.py` (ADR-053 violation, task 25-O, fixed in SIDEBAR-REGISTRY-1). The center column fills full width when the right sidebar is excluded.

## 4. Coding Standards & Execution

- **Home Module State Object** (`home_state`): A single `reactive.Value` dict holding navigation state, filter state, the audit steps added (`audit_pipeline`) and the Reshuffle pins (`t3_plot_overrides`). Full schema in `ui_implementation_contract.md §13`. Survives all panel switches. `audit_pipeline` (the audit steps, one flat list, each with its place) and `t3_plot_overrides` (the seed pin of a plot, per plot sub-tab) are **separate fields** within it. A step applies when it is added with its reason.
- **The Pipeline Builder Scope**: an audit step is only a filter, a column drop or a removal by key, in every app features file; the check of an audit recipe refuses any other step with a plain line, and the list of allowed steps is kept in one place so that it can be widened later (D-0322; DECIDED, not built as a check on `dev`). There is no `build_polars_pipeline` function in the code; in the exported recipe an audit step is written as the registered action `modif_filter` or `polars_drop` (`libs/utils/src/utils/t3_translator.py`).
- **Unified Home Theater (ADR-043)**: The "Analysis Theater / Viz" nav mode is **eliminated**. Home is the sole results mode. Data analysis recipe-defined `analysis_groups` are the primary tab structure of Home. Plot sub-tabs (`navset_underline`) are wrapped in a **collapsible accordion panel**; data preview panes are in a **separate collapsible accordion panel below**. Both default to expanded. Collapse state is user-driven and must not reset on sub-tab navigation.
- **Mode and data choice (D-0016, D-0019, D-0310, D-0327; built 2026-11-20, slice B)**: the mode switch "Exploration | Audit" sits in a row of its own beside the recipe title (only with `t3_sandbox_enabled`), and the data choice "Table to view: Source | T1 | T2 | T3" sits in the header strip below the plots (Exploration only; starts on T3). The data choice drives the data preview only; the mode drives the plot: Exploration shows one plot, the Result, never changed by an exploration filter; Audit mode shows the audited plot, and its Compare switch (`comparison_mode_enabled`) shows "Original" and "Audited" side by side. Plots never show T1. There is no "My view" any more and no "Data to show" / "Plot to show" (D-0179, D-0180); see `ui_implementation_contract.md §2/§5`.
  > **Built (decided 2026-11-26, D-0652 to D-0657, D-0663; read `.claude/design/home_audit_what_is_true_now.md`):** the toggle "Exploration | Audit" sits in a row beside the recipe title (`app/handlers/home_theater.py`, `home_mode_row_ui`); "Table to view" is for Exploration only (`home_theater.py`, the header strip in `dynamic_tabs`); in Audit mode the preview follows the item shown, chosen in "Path of the data" and "Show" (`app/modules/audit_shown.py`, `app/handlers/lineage_handlers.py`); and there are no plot tabs, one plot area shows one item at a time (`home_theater.py`, `home_plots_area_ui`).
- **Hierarchical Visualization**: Home MUST organize data analysis recipe-defined plots into **Sub-Tabs** (navset_underline) within their respective category tabs to prevent vertical scrolling clutter. These sub-tabs are wrapped in a collapsible accordion as per ADR-043.
- **CSS Layer (The High-Density Shell)**:
  - **Background**: Body and Theater background MUST use **Neutral Grey (#d1d1d1)** for premium white-card contrast.
  - **Sidebars**: MUST use **Dark Grey (#c0c0c0)** sidebar backgrounds for visual symmetry.
  - **Gaps**: All structural gaps (between sidebars, theater, and cards) MUST be standardized at **10px** to balance breathing room with screen utility.
  - **Density Optimization**: Navigation sidebars MUST use collapsible accordions and ultra-high-density inputs (uppercase labels, <4px margins) to minimize vertical scrolling.
  - **Alignment**: Primary module headers (e.g., "Pipeline Audit") and theater titles (e.g., "SPARMVET Home") MUST be perfectly centered via flex-alignment.
  - **Buttons**: Action buttons (e.g., "Reset Sync", "Apply") MUST use the standard **SPARMVET Blue (`#345beb`)** `btn-primary` class unless specifically designated as destructive. Note: `#0d6efd` is Bootstrap's default and must NOT be used — it conflicts with the locked accent colour. Destructive = amber `#ffc107`. Teal `#10a395` = export/ingest actions only.
  - **Nodes**: The `violet` (#f3e5f5) inherited rows and `yellow` (#fffde7) sandbox rows must strictly maintain the visual standard.
  - **ID Sanitation**: ALL major theater components MUST use dynamic IDs based on the active sidebar module (ADR-036) to ensure complete DOM clearing during module context switches.

## 5. Architectural Invariants (Gallery & Caching)

- **Gallery Isolation Boundary (TBD-03, no exceptions as of ADR-093, 2026-11-08)**: The Gallery (`gallery_viewer.py`) MUST strictly operate as a static reference browser. It is explicitly forbidden from generating dynamic Polars materializations or calculating Plotnine objects at runtime, and has no interactive handoff into any other user space — not T3, not BLUEPRINT.
  - The Gallery MUST serve pre-rendered `.png` assets, YAML data analysis recipes, and JSON metadata exclusively from `assets/gallery_data/`.
  - A user who wants to reuse a recipe fragment copies the YAML by hand (`gallery_yaml_preview` output), same as any other file-based handoff (`developer_workflow.md §7`).
- **Hierarchical Asset Caching (TBD-02)**: The Bootloader MUST implement a single source of truth static dict for all materialized/parsed assets natively at runtime to prevent repetitive file-IO overhead.
  - Cache Hierarchy Contract: `_asset_cache[data_analysis_recipe_id][dataset_id][plot_id][asset_type]`
- **Gallery Taxonomy & Indexing (ADR-037)**: The Gallery UI MUST NOT perform direct filesystem scans or YAML parsing for filtering.
  - Filtering logic MUST rely exclusively on the pre-computed `gallery_index.json` (Pivot-Index).
  - The UI is responsible for performing set-intersections against the pivot IDs to provide zero-latency responses.
  - The index MUST be maintained via the `refresh_gallery.py` utility located in the library assets.

## 6. Headless Playwright Smoke Testing (Mandatory Verification Gate)

Any change to `app/handlers/home_theater.py` or its sub-handlers MUST pass the headless
Playwright smoke suite before the commit is accepted. This is the UI verification gate for
Phase 24 and all future Home Theater refactors.

### Home Theater handler map (post-Phase-24, ADR-051 IMPLEMENTED 2026-05-01)

| File | Owns | Entry point |
|---|---|---|
| `app/handlers/home_theater.py` | Coordinator: `_safe_id`, `_collect_all_group_plot_ids`, reactive helpers + closures, `dynamic_tabs`, mode/data-choice and session-provenance trackers, `home_mode_row_ui`/`home_mode_title_ui` (the mode row, MODE-ROW-REDRAW-1: its own output above `dynamic_tabs`, gate `_home_gate`), `home_data_preview`/`home_col_selector_ui`/`col_drop_audit_btn_ui`, `sidebar_nav_ui`, `sidebar_tools_ui`, `right_sidebar_content_ui`, plot/table renders + brush + comparison toggle, calls to all three sub-handlers. | `define_server(...)` |
| `app/modules/t3_audit_engine.py` | Pure helpers (Two-Category Law): `_apply_filter_rows`, `_op_label`. No Shiny imports. | (functions) |
| `app/handlers/session_handlers.py` | Session management panel: `session_management_ui`, `_handle_session_import`, `_handle_session_actions`, `_restore_session`. | `define_session_server(...)` |
| `app/handlers/export_handlers.py` | Export pipeline: `system_tools_ui`, `export_bundle_download`, `export_audit_report_*`, filename helpers. | `define_export_server(...)` |
| `app/handlers/filter_and_audit_handlers.py` | Filter UI + T3 audit: `sidebar_filters` shell, `filter_rows_ui`, `filter_form_ui`, `filter_controls_ui`, all filter effects (the form is mounted once, here, in both modes; the one button Try of Audit mode is the step bar's, `app/handlers/step_bar_handlers.py`), `_make_remove_handler` factory; the audit step itself is made in `trial_handlers.py` (FLOW-3). | `define_filter_audit_server(...)` |

Shared `reactive.Value` instances (`applied_filters`, `_pending_filters`,
`home_state`) are created in `home_theater.define_server()` and
passed as kwargs to the sub-handlers. They are NEVER module-level globals.

### Infrastructure

| File | Role |
|---|---|
| `app/tests/conftest.py` | `shiny_app` fixture — module-scoped `ShinyAppProc` via `shiny.pytest.create_app_fixture` |
| `app/tests/test_shiny_smoke.py` | 12 smoke tests across 4 tiers (T1–T4) |
| `app/tests/test_filter_operators.py` | 21-case filter contract regression (pure logic, fast) |

### Test tiers

- **T1 Startup**: app loads, no startup errors, data analysis recipe load renders group nav tabs
- **T2 App features masking**: sidebar visibility for launch app features (2 tests skip unless non-developer app features)
- **T3 Filter pipeline**: filter form renders, add row, apply no-crash, reset clears rows — highest-risk refactor surface
- **T4 Data preview**: `#home_data_preview` visible after data analysis recipe load

### Commands

```bash
# Core unit tests (fast, ~2 s) — run first
PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_filter_operators.py libs/connector/tests/ libs/viz_factory/tests/test_deco2_components.py -q

# Playwright smoke tests (qa app features — deterministic, ~35 s)
PYTHONPATH=. SPARMVET_APP_FEATURES=qa ./.venv/bin/python -m pytest app/tests/test_shiny_smoke.py -v

# App import must stay clean
python -c "from app.src.main import app; print('OK')"
```

### App features for automated testing

Use `SPARMVET_APP_FEATURES=qa` for all automated runs. The `qa` app features has all flags ON and
`ghost_save.enabled: false` — deterministic behaviour without auto-saves interfering with
DOM state. See `config/app_features/qa.yaml`.

### Critical patterns

- **`_wait_shiny(page)`**: always call after any interaction that triggers a Shiny reactive.
  Uses `document.documentElement.classList.contains('shiny-busy')` — do not skip this.
- **Group tab selectors**: use `.nav-link:has-text('Quality Control')` (partial text, emoji-safe).
  Role-based selectors (`get_by_role("tab")`) fail on emoji-containing labels.
- **`fb_op` select**: `filter_form_ui` re-renders when `fb_col` changes, detaching `fb_op` from DOM.
  Always call `_wait_shiny()` after column selection before touching operator or value fields.
- **No runtime app features selector**: `#app_features_selector` does not exist; app features is launch-time
  config (`SPARMVET_APP_FEATURES`). The old `test_reactive_shell.py` (app features switch, Apply gate label)
  was removed 2026-11-06; its Apply-gate logic is covered by `test_session_manager.py` and a UI-level
  test is open as AUDIT-GATE-UI-1.
- **Libs**: all of `libs/` collects and passes under `pytest libs` (2026-11-06); no lib needs to be
  excluded any more (`generator_utils` was renamed to `test_lab`, ADR-084).

### Decision table

| Test scope | Command |
|---|---|
| Fast regression only | `pytest app/tests/test_filter_operators.py libs/connector/tests/ libs/viz_factory/tests/test_deco2_components.py -q` |
| Full gate (required before merge) | Add `SPARMVET_APP_FEATURES=qa pytest app/tests/test_shiny_smoke.py -v` |
| Home Theater change (Phase 24+) | Both above + `python -c "from app.src.main import app; print('OK')"` |

---

## 7. The Blueprint Architect Invariants (ADR-039, ADR-075, ADR-082)

The Blueprint Architect provides a "Flight Deck" for data analysis recipe design.

**Feature set lock (ADR-082).** BLUEPRINT is four composable layers; the full feature set and the MVP/v2/out-of-scope inventory are authoritative in ADR-082. The tier-3 point of ADR-082 (its section 4, "BLUEPRINT never authors T3") is superseded by D-0063 (2026-11-15): BLUEPRINT may author a plot entry's tier 3 (the recipe's own data steps). HOME's audit steps at T3 stay HOME's (D-0665). Development of BLUEPRINT is deferred (D-0896, 2026-12-01); its study comes after the deployment work (D-1104).

| Layer | Capability | Owning ADR(s) |
|---|---|---|
| L1 — Navigation | TubeMap DAG + Lineage Rail + 3-column contract viewer | ADR-039/040/074 |
| L2 — Forms | Action/component picker + 8-widget `ui_schema` renderer + **Joint Designer pane** (joins) | ADR-075, ADR-082 (BP-JOINT-1) |
| L3 — Data view | Live Data Glimpse (on-Apply) | ADR-082 |
| L4 — Helpers | AI agent + YAML escape hatch + undo + branch | ADR-075/076/082 |

**Branching = lineage bifurcation at a node (ADR-082 Q3, LOCKED).** A "branch" splits one lineage in two **at a chosen node**: upstream stays **shared** (Tier 1 trunk materialized once, branches `scan_parquet` it — no recompute), child lineages diverge downstream. Physically it is the **fragment-per-component** `!include` structure (canonical: `Summary` / `Summary_quality`) — the Bifurcation Point Rule (`rules_data_engine.md`) made interactive. The TubeMap *fan-out* is the visual; the *data analysis recipe branch* is the lineage split. Whole-data analysis recipe duplication is a separate rare path (new data only). **BLUEPRINT never authors T3** — T3 is HOME-only (ADR-082 §4).

- **The Central Vertical Stack (The Theater)**:
  1. **Top Header**: The **Interactive TubeMap** (DAG). Must be collapsible to maximize workspace.
  2. **Central Body**: The **Live Visualization** (Plot).
  3. **Bottom Footer**: The **Live Data Glimpse** (Table).
- **The Joint Designer pane (BP-JOINT-1, ADR-082 Q5)**: A dedicated center-theater tab for authoring `join` steps — left + right ingredient schemas side-by-side, composite-key pickers, and a **real-data** live key-match preview (materialises each ingredient via the orchestrator; overlap computed on String-cast keys, mirroring the assembler). Apply is audit-gated on a justification and emits a canonical `join` step (`on` symmetric / `left_on`+`right_on` asymmetric). Pure logic: `libs/blueprint_arch/src/blueprint_arch/join_designer.py`. Replaces the former fabricated join modal.
- **The Right Sidebar (The Logic)**: Focuses exclusively on the internal transformation steps of the component selected in the Map.
- **Logic Sync**: Any modification in the Right Sidebar MUST trigger a reactive update of the Central Stack (Plot & Table) for immediate verification.

**IDE Build Mode additions (ADR-075):**
- **Form generation from `ui_schema`**: Action and component forms in BLUEPRINT are generated from `ui_schema` dicts embedded in `@register_action` and `@register_plot_component` decorators. The `schema_registry.py` module in `libs/blueprint_arch/` reads these dicts at startup and builds the action/component picker catalog. All form rendering is driven by this catalog — no hardcoded form layouts.
- **Action picker**: searchable by `tags`, filtered by `context` (`t1` / `t2` / `assembly` / `plot`) and `category`. Position rules are enforced by the `context` tag — the picker only shows actions valid for the current node position.
- **Apply gate**: upstream schema propagates on Apply only (not continuously). The form reflects the last-applied schema state between Apply presses.
- **Edit/remove after Apply**: three layers — (1) edit in place + re-Apply, (2) 20-step session undo deque (`BP-UNDO-1`), (3) YAML escape hatch.
- **YAML escape hatch**: always visible for any app features with `blueprint_enabled: true` (read-only view). Becomes an editable textarea only when `data_analysis_recipe_edit_enabled: true` (developer and qa app features files). An editable escape hatch, on save, re-parses the YAML and updates the BLUEPRINT recipe (`BP-ESCAPE-1`, `app/handlers/blueprint_handlers.py:1426-1439`); it writes no audit step (the audit step `developer_raw_yaml` is removed, `test_removed_audit_step_type.py`). Gate: `bootloader.is_enabled("data_analysis_recipe_edit_enabled")` — never an app features name check. See `rules_app_features_flags.md §Group D`.
- Full ADR-075 spec (widget types, color widget model, help system, action naming) lives in `architecture_decisions.md`.

- **A BLUEPRINT output reads HOME state only while BLUEPRINT is open** (as built, 2026-11-22; a defect fix, not a design decision of the owner). A BLUEPRINT output, calc or effect that reads HOME state (the active recipe's data, `active_cfg`) computes only while BLUEPRINT is the open user space, through `blueprint_is_open` (`app/modules/orchestrator_helpers.py`). Why: a hidden output that recomputes after a HOME recipe change and errors leaves a stale error in the outbound queue, and the browser then discards the whole update that carries HOME's new screen (found 2026-11-22, report of the gate-gap test). Guarded by `app/tests/test_blueprint_computes_only_when_open.py`.
