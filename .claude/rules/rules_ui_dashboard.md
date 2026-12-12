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
- **T3 = Publication Finisher (design: `.claude/design/spaces/HOME.md` sections 8 and 12):** Tier 3 scope is **permanently locked** to the audit steps: row filters, row exclusions and column drops, each with a reason. Removed (D-0665): the authoring of aesthetic overrides (Plot Style panel; `ui_implementation_contract.md` 12g.9) and `developer_raw_yaml` (`test_removed_audit_step_type.py`). The Reshuffle seed pin stays in `t3_plot_overrides`. It is NOT a wrangling sandbox — no action-picker UI, and no importing of recipe content from elsewhere (not even Gallery, ADR-093). Wrangling belongs in T1/T2 data analysis recipes.
- **State Feedback:** When a plot is "In-Calculation" (recalc ONLY applies to Tier 3 since Tiers 1/2 are immutable Parquet caches), the UI must use a dimming overlay with a "recalculating" message.
Design: the audit steps are the audit trace (no `FILTERS.txt`), the recalculating state and the two kinds of file of a session: `.claude/design/spaces/HOME.md` sections 13, 14, 20; `.claude/design/session_register.md`.

## 2. Sidebars and the gatekeeper

Design: sidebars, the slot registry, the panel types and their gate flags, visibility: `.claude/design/app_features_scoping_guide.md` section 4; what HOME shows: `.claude/design/spaces/HOME.md` sections 2, 21, 22.
Design: the Gallery focus mode (the left list of the Gallery): `.claude/design/spaces/GALLERY.md` section 5.
Design: the gatekeeper ("Confirm and add"): `.claude/design/spaces/HOME.md` section 12.
## 3. App features

Design: the matrix of components by app features file, the definitions of exploration and audit, the flags: `.claude/design/app_features_scoping_guide.md` section 3 (the matrix is checked against the files there); `.claude/rules/rules_app_features_flags.md` keeps the flag rules and the matrix that a test reads.
**`qa` app features:** Mirrors `developer` flags but sets `automation.ghost_save: false` for deterministic Playwright runs (no background ghost writes during smoke tests). It is the recommended `SPARMVET_APP_FEATURES` for CI.
Design: the selector flag, `testing_mode`, pipeline sets in production mode, the right sidebar layout: `.claude/design/app_features_scoping_guide.md` sections 2 to 4.
## 4. Coding Standards & Execution

Design: the state object `home_state`: `.claude/design/spaces/HOME.md`, the section "Code names and carried statements from the rules files (D-1260)".
Design: the audit step kinds and the check of an audit recipe (D-0322): `.claude/design/spaces/HOME.md` section 8; `.claude/design/recipe_format_spec.md`.
Design: the unified theater, the mode and the data choice, one plot area in Audit mode: `.claude/design/spaces/HOME.md` sections 4, 5, 10.
Design: group tabs and plot sub-tabs: `.claude/design/spaces/HOME.md` section 5.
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
Design: the BLUEPRINT screen, its layers, branching, the Joint Designer, forms from `ui_schema`, the action picker, the apply gate, the escape hatch: `.claude/design/spaces/BLUEPRINT.md` (sections 0 to 4, 8, 13, 16); the wording "development deferred" is replaced by D-1166.
- **A BLUEPRINT output reads HOME state only while BLUEPRINT is open** (as built, 2026-11-22; a defect fix, not a design decision of the owner). A BLUEPRINT output, calc or effect that reads HOME state (the active recipe's data, `active_cfg`) computes only while BLUEPRINT is the open user space, through `blueprint_is_open` (`app/modules/orchestrator_helpers.py`). Why: a hidden output that recomputes after a HOME recipe change and errors leaves a stale error in the outbound queue, and the browser then discards the whole update that carries HOME's new screen (found 2026-11-22, report of the gate-gap test). Guarded by `app/tests/test_blueprint_computes_only_when_open.py`.
