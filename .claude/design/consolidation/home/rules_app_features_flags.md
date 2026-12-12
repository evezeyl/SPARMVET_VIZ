# Checklist: `.claude/rules/rules_app_features_flags.md` (what HOME shows)

**Complete: yes, for HOME.** Method: the whole file (258 lines, headings at lines 9, 15, 19, 31, 61, 82, 105, 156, 200, 227, 245) read. It is the authoritative flag RULE file and STAYS until the app features document exists; HOME.md section 22 keeps only what HOME shows per flag and links this file.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-14 | Front matter, purpose | belongs to app features document |
| 15-29 | Group A: `export_enabled`, no dependency | HOME.md section 22 (the Export panel; independent of interactivity) |
| 31-59 | Group B: `interactivity_enabled` master gate; header strip; `t3_sandbox_enabled` (mode control, Audit mode, right panel); `comparison_mode_enabled`; `session_management_enabled`; Exploration and Audit; structural consequences (no strip, no Filters accordion, no column chooser) | HOME.md sections 4, 5, 22 (D-0016, D-0018, D-0019, D-0179, D-0310, D-0327) |
| 61-80 | Group C: `import_helper_enabled`, `data_ingestion_enabled`, `metadata_ingestion_enabled` semi-independent; deployment override | HOME.md sections 16, 22 |
| 82-103 | Group D: `test_lab_enabled`, `gallery_enabled`, `blueprint_enabled`, recipe edit, agent | dropped from HOME.md: other user spaces (the navigation pills of HOME.md section 2 follow these flags) |
| 105-154 | Full flag matrix; Phase 25 and 31 fields; vestigial `data_import_panel_visible` | belongs to app features document; HOME.md section 22 (`data_analysis_recipe_selector.visible`, `testing_mode`) |
| 156-198 | Cascade enforcement (soft and fatal); BLUEPRINT folder start check; the Claude helper; TEST_LAB switch | belongs to app features document; HOME.md section 22 keeps the fatal audit cascade (D-0018) |
| 200-225 | Anti-pattern: no app features name comparisons | HOME.md section 22 ("No code compares app feature names; only flags gate", ADR-053) |
| 227-243 | Consequences of misconfiguration | belongs to app features document; the HOME rows (default template missing with the selector hidden) are in HOME.md section 3 |
| 245-258 | Files governed | stays in the rule file |
