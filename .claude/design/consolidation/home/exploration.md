# Checklist: `.claude/design/exploration/` (14 files)

**Complete: yes.** Method: `ls`; the README index read (it states: only final reports; nothing decided unless a ledger number is given; ledger D-0221); the first lines of the HOME-related reports read (`audit_step_position_and_dialog_help`); ledger checked for D-0149, D-0194 to D-0203. The other reports are classified by their title in the README index and were not opened. Only DECIDED lines taken by EVE count.

| File or Line(s) | Element | Disposition |
|---|---|---|
| `README.md` | Index of the reports (rule: D-0221) | working record |
| `2026-11-16_audit_rules.md` | Proposals for the rules of the audit, from two runs of the owner's mental model on the ST22 recipe | ledger D-0194 to D-0203 (decided; the tick-everything default D-0194, D-0316, D-0359 is replaced by the place model D-0675). HOME.md section 8. Rest: working record |
| `2026-11-16_audit_step_position_and_dialog_help.md` | Question A: position of an audit step in a stage; Question B: a help button in the audit dialog | A: HOME.md section 8 ("a step is added at the end of its tier", D-0146, D-0355). The sentence for a calculation across samples: HOME.md section 11 warnings (D-0820, D-0821). The checker rule "an audit step in the middle of a list is refused": belongs to recipe format document (not decided; "unique, not yet in a live document"). B: the dialog no longer exists (D-0672); D-0149 asks agents whether a help button helps; no decision line: "unique, not yet in a live document" (open: help beside the screen, see `studies.md` `panel/help_beside`) |
| `2026-11-16_dialog_preview_other_plots.md` | Can the user check other plots and tables while the audit dialog is open (cost measured) | replaced: the dialog is gone; the user shows one place at a time with "Show" (HOME.md section 10, D-0655, D-0805). Working record |
| `2026-11-16_one_recipe_many_datasets_sessions.md` | One recipe, many datasets, several sessions | belongs to sessions document (`session_register.md`; D-0711 to D-1062). Already covered by `.claude/design/consolidation/sessions/` checklists |
| `2026-11-17_author_manifest.md` | Author manifest: who made a recipe and who to ask | belongs to recipe format document (contact: `info.contact`; HOME.md section 3 uses it, D-0079) |
| `2026-11-17_data_scientist_checks_keys_and_formula_members.md` | Which key types a join may use; formula members | belongs to recipe format document |
| `2026-11-17_engine_fields_plan.md` | The engine fields, overrides, keys, dead keys, named themes | belongs to data engine document and plot engine document |
| `2026-11-17_engines_default_and_override.md` | A default engine a tier or plot may override; R engines | belongs to data engine document and plot engine document |
| `2026-11-17_recipe_arguments_without_code.md` | How a recipe carries plotnine and Polars arguments without running code | belongs to recipe format document and plot engine document |
| `2026-11-17_theme_snippets_design_note.md` | Named themes | belongs to plot engine document |
| `2026-11-18_date_keys_and_joins.md` | Date keys and joins | belongs to recipe format document and data engine document |
| `2026-11-18_step_split_wide_design.md` | Split a step into wide columns | belongs to recipe format document |
| `2026-11-18_test_lab_review.md` | TEST_LAB review | belongs to TEST_LAB document (not HOME) |
