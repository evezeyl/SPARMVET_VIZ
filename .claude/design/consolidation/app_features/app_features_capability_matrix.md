# Checklist: `.claude/design/app_features_capability_matrix.md` (141 lines)

**Complete: yes.** Method: the whole file read (headings at lines 1, 20, 32, 42, 54, 65, 76, 88, 100, 117). It stays as a source file; the current matrix is the page section 3.2, computed from `config/app_features/*.yaml` on 2026-12-12.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-16 | Title, the two historical notes (`audit_report_enabled`, tier toggles), companions, legend | the page section 3.1 / 3.2 (the notes are the same two points; the legend is the page's `Y`, `-`) |
| 20-28 | VIEW: `default_tier`, `tier_toggle_*` per set | dropped: the keys do not exist (D-0350); not rows of any shipped file |
| 32-38 | FILTER: `passive_filter_enabled` per set | dropped: not a key; exploration is `interactivity_enabled`: page 3.2 (row 1) |
| 42-50 | T3-AUDIT: `t3_sandbox_enabled`, `comparison_mode_enabled`, `audit_report_enabled` per set | page 3.2 (row 2); the values of the first two match the yaml: static N, demo N, web N, simple N, advanced Y, standalone Y, developer Y, qa Y; `audit_report_enabled` dropped |
| 54-61 | SESSION: `session_management_enabled`, `ghost_save.enabled` per set | page 3.2 (rows 2 and 12): matches the yaml; "ghost_save required when T3 active" is wrong as built (qa has the audit and no ghost save) |
| 65-72 | EXPORT: `export_enabled` per set | page 3.2 (row 3): matches (static Y, demo N, web N, simple Y, advanced Y, standalone Y, developer Y, qa Y) |
| 76-84 | INGEST: `metadata_ingestion_enabled`, `import_helper_enabled` | page 3.2 (rows 4, 5): matches; "`import_helper_enabled` implies `metadata_ingestion_enabled`": wrong as built (page 3.1) |
| 88-96 | DEV: `gallery_enabled`, `blueprint_enabled`, `test_lab_enabled` | page 3.2 (rows 6, 7, 8): matches |
| 100-113 | UI-LAYOUT: badge, `data_analysis_recipe_selector_visible`, `ui_title`/`ui_subtitle` of `web-demo`, `show_navigation`, `sidebar_deployment` | badge and selector: page 3.2 (rows 10, 11) match the yaml (badge N for demo and web; selector Y for advanced, standalone, developer, qa); `ui_title`, `ui_subtitle` dropped (D-0410, D-0411); `show_navigation`, `sidebar_deployment` dropped: not read by code |
| 117-141 | Proposed `web-showcase` and `lightweight-exploration` | dropped: never created; no decision |
