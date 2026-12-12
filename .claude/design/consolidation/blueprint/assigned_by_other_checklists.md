# Checklist: the elements that other consolidation checklists assigned to the BLUEPRINT page

> **Heading-level (the pointers were taken from the other checklists' rows, not from the sources): not enough for deletion** of any file on this checklist alone.

**Complete for the pointers found in the checklists of `.claude/design/consolidation/` (test_lab, recipe_format, sessions, app_features, data_engine, data_matching, export, home, plot_engine).**

| Assigned in | Element | Where it is in the page | State |
|---|---|---|---|
| test_lab | the scaffold ("New recipe from data files", D-1163, D-1181, D-1188; the type rule of TEST_LAB.md section 13) | 14.2, 16 row 2 (BP-S12d) | open |
| test_lab | F10 the four scaffold defects (`plotting` key, hard-coded metadata, no `joins` stub, baked id steps) | 14.2 | retire with the old scaffolder |
| test_lab | ADR-082 pattern helper shared with TEST_LAB; ADR-076 schema-summary reuse | 16 row 17 (the helper retires, D-1187); 7.3 (the data visibility `schema_summary`) | D-1187 |
| test_lab | `TL-SCAFFOLD-ZIP-RECIPE-RELATIVE` | 14.2 | settled by the retirement |
| recipe_format | the spec's section 18 (the recipe writer) and Q5 (what BLUEPRINT must change); the file-name and id rules (section 16); the example-data file (section 17) | 1.3, 2.3, 6.2; the spec owns the format | CONFIRM |
| sessions | the edit journal, undo, "text edit is not about sessions"; BLUEPRINT sessions (session_register section 14) | 1.4, 6.1 | D-1144 |
| app_features | the `blueprint_agent:` block, `DisabledAdapter`, data visibility, gating, BLUEPRINT's folder, D-0942 and D-1166 | 13, 7.3 | D-1143, D-1146, D-1151, D-1152, D-1157, D-1144 |
| app_features | open item 6 (which sets carry BLUEPRINT, its edit flag, its helper flag) | 13 (D-1166 replaces D-0942 and D-0848 in part), 16 row 14 | CONFIG-REVIEW-1 |
| data_engine | the stored tables and keys the preview uses; `tier3_frames`; the draw | 1.2, 4 | D-1137 |
| data_matching | the check of one file (`file_check`) used by BLUEPRINT's data check | 5 | shared |
| export | HOME's export bundle uses two navigator functions BLUEPRINT's code held | 18 row 4; moved (S21a) | built |
| home | HOME's recipe gate and the Validate action; the entity key encouraged by BLUEPRINT | 5, 15 row 30 | D-0009, D-0500 |
| plot_engine | the plot component names and the cascade used by BLUEPRINT's plot forms | 2.2, 16 row 3 | CONFIRM |
