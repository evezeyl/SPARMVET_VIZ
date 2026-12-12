# Checklist: `.claude/knowledge/app_features_traceability_matrix.md` (110 lines)

**Complete: yes.** Method: the whole file read (headings at lines 1, 6, 29, 39, 58, 74, 95, 102). The file is a knowledge file (not edited); most of its cells are older than the built state. Each cell group was compared with `config/app_features/*.yaml` (2026-12-12).

| Line(s) | Element | Disposition |
|---|---|---|
| 1-4 | Title, objective, last update 2026-05-04 | dropped: history header |
| 6-17 | Capability matrix: columns `passive_exploration`, `t3_audit`, Blueprint, Gallery, Session Mgmt, Export Bundle, Export Graph, Metadata Upload, Data Ingestion, Test Lab, `testing_mode`, `data_analysis_recipe_selector.visible` | design: replaced by the page section 3.2 (recomputed). Cells that disagree with the yaml: `pipeline-exploration-simple` Blueprint check and Session Mgmt check (yaml: both off); the other six rows match the yaml (including `web-demo`: interactivity on, export off). "Export Graph" is a removed feature (D-0292) |
| 19-21 | `passive_exploration` and `t3_audit` defined; "propagation modal"; Single Graph Export removed | belongs to HOME and export: HOME.md sections 4, 22; export_specification.md; the modal is removed (D-0662, D-0672) |
| 23 | Ids use hyphens, never underscores; an underscore variant silently fails every gate | design: section 2.1 says the id is the file name, hyphens and underscores both allowed (D-0481): this line is stale (the validator rule 2 and the underscore warning of the old text are replaced by D-0481) |
| 25 | `qa` all flags on, `ghost_save` off | design: copied to section 3.2 |
| 27 | Pipeline sets always production mode (`testing_mode` false; ADR-052 section 3) | design: copied to section 3.1 (other keys) |
| 29-37 | Left sidebar accordion visibility per set; gate flags; "Data Import SHOW (read-only path display)"; Filters "static message" | belongs to HOME: HOME.md section 2 (the panel list) and section 22; the slot lists as built are page section 4 (the `home` left list is the same in all eight files); the "read-only path display" and "static message" wordings are older than the built state |
| 39-56 | Right sidebar excluded for static, simple, demo, web; visible for advanced, standalone, developer, qa; 340 px; Phase 25-D and 25-O fixes | design: copied to section 4 (as built: `audit_stack` right list only in developer, advanced, qa, standalone); the width: `rules_css_style_spec.md` section 12 (belongs to HOME) |
| 58-72 | Filter behaviour per set; the Apply/Audit single button (`Apply (N)`, `Audit (N)`) with the propagation modal | belongs to HOME: replaced (Try and Confirm and add, D-0662, D-0672; HOME.md sections 6, 7, 8); dropped here |
| 74-93 | Element behaviours table (IDs, tier toggle, comparison mode, filters, theater, audit stack, session, export) | belongs to HOME and export: HOME.md sections 2 to 8, session_register.md, export_specification.md; the tier toggle, "Audit drops", propagation modal and `export_audit_report` are removed |
| 95-100 | Comparison mode "Compare Result vs My view" | belongs to HOME: replaced by the Compare switch in Audit mode (D-0179, D-0019; HOME.md section 14); "My view" does not exist |
| 102-110 | Known bugs table (APP_FEATURES-1, AUDIT-4, GALLERY-BUG, LAYOUT-BUG, APP_FEATURES-NAME-CHECKS) | dropped: history of fixed bugs (all but AUDIT-4 marked fixed); AUDIT-4 (comparison toggle resets on plot switch) belongs to HOME: the Compare switch was rebuilt as one line above the plots (HOME.md section 14); not verified as fixed here |
