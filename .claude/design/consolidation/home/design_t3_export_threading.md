# Checklist: `.claude/design/design_t3_export_threading.md` (HOME view)

**Complete: yes.** Method: the whole file (19 lines) read. The export consolidation already has a checklist for it (`.claude/design/consolidation/export/design_t3_export_threading.md`) that carries every row to the export document; this checklist only says what the HOME screen shows of each row. The file is not edited.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-5 | Title; banner: partly superseded by ADR-099 (steps at T1, T2 or T3 written into a copy of the recipe); "last cleaned 2026-11-13", evidence class | HOME.md section 8 (the audit copy, the place model, D-0662); the export side belongs to export format (export_specification.md section 4) |
| 7-12 | "What the export does with T3 today": audited filters, exclusions and column drops applied to the plot and to `T3_data_<plot>.tsv` | what HOME shows: sections 8, 10, 13 (the audited table at a place); the files belong to export format (export_specification.md sections 5, 7) |
| 9 | Exploration filters never exported, from any view | HOME.md section 5 (never saved, never exported), section 18 (reminders) |
| 10 | `t3_plot_overrides` recorded in `audit_steps.yaml`; not applied to the rendered plot | HOME.md section 14 (the Plot Style panel is removed; the Reshuffle seed pin stays); the file field: export format ("Where the built code differs", C2) |
| 11 | No new T3 node types (rename, derive, pivot); two kinds of step only | HOME.md section 8 ("Two kinds of step", D-0022, D-0322) |
| 13-15 | The lineage trail in the bundle: `lineage/lineage_graph.json` and the recipe files | belongs to export format (export_specification.md sections 3 and 10); HOME's own lineage view is HOME.md section 9 |
| 17-19 | Not built, kept in the plan: the audit-recipe copy, the hash legs, the exclusion and attrition tables | belongs to export format (export_specification.md section 4 and section 6); "attrition per step" as a figure caption count (D-0026): now HOME.md section 25, "Decided, not built" (D-0026: attrition, caption count and the first list of checks) |
