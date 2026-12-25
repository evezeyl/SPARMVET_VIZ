> Replaced on 2026-12-24 in `.claude/rules/rules_ui_dashboard.md`: these rules were written in a second place too (or disagreed with it). The live file points to the one place; nothing here is a rule.

---

**`qa` app features:** Mirrors `developer` flags but sets `automation.ghost_save.enabled: false` for deterministic Playwright runs (no background ghost writes during smoke tests). It is the recommended `SPARMVET_APP_FEATURES` for CI.

---

- **CSS Layer (The High-Density Shell)**:
  - **Background**: Body and Theater background MUST use **Neutral Grey (#d1d1d1)** for premium white-card contrast.
  - **Sidebars**: MUST use **Dark Grey (#c0c0c0)** sidebar backgrounds for visual symmetry.
  - **Gaps**: All structural gaps (between sidebars, theater, and cards) MUST be standardized at **10px** to balance breathing room with screen utility.
  - **Density Optimization**: Navigation sidebars MUST use collapsible accordions and ultra-high-density inputs (uppercase labels, <4px margins) to minimize vertical scrolling.
  - **Alignment**: Primary module headers (e.g., "Pipeline Audit") and theater titles (e.g., "SPARMVET Home") MUST be perfectly centered via flex-alignment.
  - **Buttons**: Action buttons (e.g., "Reset Sync", "Apply") MUST use the standard **SPARMVET Blue (`#345beb`)** `btn-primary` class unless specifically designated as destructive. Note: `#0d6efd` is Bootstrap's default and must NOT be used — it conflicts with the locked accent colour. Destructive = amber `#ffc107`. Teal `#10a395` = export/ingest actions only.
  - **Nodes**: The `violet` (#f3e5f5) inherited rows and `yellow` (#fffde7) sandbox rows must strictly maintain the visual standard.
  - **ID Sanitation**: ALL major theater components MUST use dynamic IDs based on the active sidebar module (ADR-036) to ensure complete DOM clearing during module context switches.

---

  - Filtering logic MUST rely exclusively on the pre-computed `gallery_index.json` (Pivot-Index).

---

  - The index MUST be maintained via the `refresh_gallery.py` utility `assets/scripts/refresh_gallery.py`.

---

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

---

| Full gate (required before merge) | Add `SPARMVET_APP_FEATURES=qa pytest app/tests/test_shiny_smoke.py -v` |
