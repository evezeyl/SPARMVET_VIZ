# Checklist: `.claude/rules/rules_app_features_flags.md` (258 lines; NOT edited by this task)

**Complete: yes.** Method: the whole file read (headings at lines 9, 15, 19, 31, 61, 82, 105, 156, 200, 227, 245). The file is the agent rule that keeps the flag matrix and the cascades; the rules split is task CONSOL-RULES-SPLIT. "Design: copied to section N" means the statement is in the page `.claude/design/app_features_scoping_guide.md`; "agent rule: stays" means it is an instruction to agents and stays in the rule file. The matrix of lines 112-146 equals the yaml (`app/tests/test_flag_matrix_doc.py`; checked cell by cell on 2026-12-12).

| Line(s) | Element | Disposition |
|---|---|---|
| 1-14 | Front matter; "single source of truth for flags, groupings, dependency chains and consequences"; governs `config/app_features/*.yaml` and the bootloader | agent rule: stays (the page is the design; this file stays the rule) |
| 15-17 | Enabling a flag without its parent gate has no effect; the bootloader resolves effective flags and logs a warning | design: copied to section 3.1 |
| 19-29 | Group A: `export_enabled`, no dependency; default true for static; false for demo-vetinst and web-demo | design: copied to section 3.1 and the matrix 3.2 |
| 31-43 | Group B: `interactivity_enabled` master gate; the tree of the children | design: copied to section 3.1 |
| 45 | Exploration and Audit (D-0016, D-0019, D-0179, D-0310, D-0327): no "My view"; header strip; the mode switch needs `t3_sandbox_enabled`; Source, T1 and T2 always show originals | belongs to HOME: HOME.md sections 4, 5, 22 |
| 47 | The bootloader ignores `t3_sandbox_enabled`, `comparison_mode_enabled`, `session_management_enabled` when interactivity is off (`bootloader.py:760-769` as cited) and logs a warning | design: copied to section 3.1 (soft cascade; the line number is the file's own citation: I checked the soft cascade lives in `_load_app_features_config`, `bootloader.py:937-1055`) |
| 49 | `export_enabled` is not in Group B | design: copied to section 3.1 |
| 51-55 | Structural consequences: no strip, no Filters accordion, no column chooser when interactivity is off | belongs to HOME: HOME.md section 22 |
| 57 | Right sidebar controlled by `workspaces.home.right_sidebar.visible`; the audit panel gated by `t3_sandbox_enabled` | design: copied to section 4; the audit panel: HOME.md section 2 |
| 61-76 | Group C: `import_helper_enabled` master of `data_ingestion_enabled`; `metadata_ingestion_enabled` semi-independent; the panel in the three combinations | design: copied to section 3.1; the panel: HOME.md section 16 |
| 78-80 | Deployment override: `app_features_override`; `metadata_ingestion_enabled` is not overridden | design: copied to sections 2.3 and 3.1 |
| 82-103 | Group D: `test_lab_enabled`, `gallery_enabled` independent, `blueprint_enabled`, `data_analysis_recipe_edit_enabled` (escape hatch editable when true), `blueprint_agent_enabled` (agent panel, `blueprint_agent:` block), both fatal when `blueprint_enabled` is false; default values per set | design: copied to section 3.1 and 7; the escape hatch and chat panel behaviour: BLUEPRINT design |
| 105-126 | The matrix of 13 flags for eight files | design: copied to section 3.2 (recomputed from the yaml; equal) |
| 128-146 | Phase 25, 31 additions: `data_analysis_recipe_selector.visible`, `testing_mode`, the `blueprint_agent` block (`claude_cli` developer, `disabled` qa) | design: copied to sections 3.1 and 3.2 |
| 148 | "The full `blueprint_agent:` block is present in `developer.yaml` and `qa.yaml` only" | design: section 7; checked: no other file in `config/app_features/` or `release/` carries the block |
| 150-154 | Vestigial `data_import_panel_visible`: all eight files declare it; no code reads it; removal task LEGACY-DATAIMPORT-FLAG-1 | dropped: the flag is in no file and no code now (page Built differs 13) |
| 156-158 | Cascade enforcement in `_load_app_features_config` and `AppFeaturesValidator` Rule 5 | design: copied to section 3.1 |
| 160-169 | Soft cascades 1 and 2 (interactivity off sets three children off; import helper off sets data ingestion off), printed warnings; export is not forced | design: copied to section 3.1 |
| 171-173 | Cascade 3: `app_features_override: {data_ingestion_enabled: false}` an absolute lock; metadata not overridden | design: copied to section 3.1 |
| 175-182 | Fatal cascades 4 and 5 (ADR-077): `data_analysis_recipe_edit_enabled`, `blueprint_agent_enabled` need `blueprint_enabled`; no silent suppression | design: copied to section 3.1 |
| 184-188 | Fatal cascade 6 (D-0018): the audit needs comparison, sessions, export; comparison needs the audit; the error names the two flags and says whether the override caused it | design: copied to section 3.1 |
| 189 | 7a: the BLUEPRINT folder inside HOME's recipe folder is fatal at start (BP-S12c, D-1144) | design: copied to section 7 and 5 |
| 190 | 7: right sidebar suppression is structural, no name comparison | design: copied to section 4 |
| 192 | Soft vs fatal cascades and why | design: copied to section 3.1 (ADR-077) |
| 194 | The Claude helper and the users of a deployment (D-1146, D-1151, D-1152, D-1157; TEST_LAB one switch D-1185, D-1158) | design: copied to section 7 |
| 196 | `bootloader.is_enabled(flag)` is the one accessor | design: copied to section 3.1 and 5 |
| 200-222 | Anti-pattern: no app features name comparisons (ADR-053); the correct and wrong code; the corollary (add a flag to all templates); the verification of 2026-05-09 and the grep command | design: the rule copied to section 3.1; the code example, the grep command and the verification status: agent rule: stays |
| 227-241 | Consequences of misconfiguration (11 rows) | design: rows 1-2 in section 3.1; the BLUEPRINT agent rows (234-238: the missing block, `claude_cli` not installed or not logged in, `claude_api` without the key variable) in section 7 (`DisabledAdapter`, "agent unavailable"); the row on `default_data_analysis_recipe` absent with the selector hidden (239) in section 2.2; the `app_features_override` row (240) in section 3.1; the IRIDA token row (241) in section 9 |
| 245-258 | Files governed by this rule | agent rule: stays; the file list of the design is section 2.1 and 3 |
