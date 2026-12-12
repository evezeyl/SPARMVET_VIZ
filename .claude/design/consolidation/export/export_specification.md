# Checklist: export_specification.md (old version, 2026-05-04, cleaned 2026-11-13; in git at f8767fec)

**Complete: yes.** Target: `.claude/design/export_specification.md` ("Export format", rewritten in place, D-0605). Section numbers below are of the new page.

| Element of the old page | Where it went |
|---|---|
| Header: status "AS BUILT", authority ADR-047, EXPORT-REDESIGN-1/2 | Header of the new page; ADR-047 is replaced in part (see `architecture_decisions.md` checklist) |
| 1. One accordion panel "Export" | The panel screen: HOME document. The one-panel rule: section 2 (D-0289) |
| 1.1 Scope toggle Global / Active group / Active plot, tooltips | replaced by D-0292 (scope removed: every export holds all plots), section 2 |
| 1.1 Source of truth for "active" (open plot tab), `active_plot_id`, `active_group_id` | replaced by D-0292 |
| 1.1 Disabled states table (no plot tab, ungrouped plot) | replaced by D-0292 (D-0290 moot) |
| 1.1 Fall back to Global when the user leaves a plot tab | replaced by D-0292 |
| 1.1 Detection of `group_id`; "Active group" hidden without `analysis_groups` | replaced by D-0292 |
| 1.1 App features gate: toggle needs `export_enabled`; default "All plots" | The gate (`export_enabled`) is in section 2; the toggle is replaced by D-0292 |
| 1.2 Presentation controls: Quality, Plot format, Report format with defaults PNG and HTML | section 2, with the new default SVG (D-0294) |
| 1.3 One download button, no separate Export Audit Report button | section 2 (one Export button, D-0298); the audit trail inside the report: section 11 |
| 2. ZIP file name `YYYYMMDD_HHMMSS_<label>_results.zip` | section 1 (words) and section 3 |
| 2. `plots/<plot_id>.<fmt>` | section 3 |
| 2. `data/<dataset>_T1.tsv`, `_T2.tsv`, `_T3.tsv` | section 3 (as built: one folder per table `<table>/T1_data.tsv`; T3 is `T3_data_<plot>.tsv`); the old names are replaced |
| 2. `data_analysis_recipes/<files>` always included | section 3 (row for the recipe folder: stale in the contract) and "Open for Eve" item 1 (the original recipe) |
| 2. `data_analysis_recipes/t3_steps.yaml` | replaced by D-0823 (`audit_steps.yaml`), section 7 |
| 2. `report.<fmt>` Quarto-rendered | section 11 |
| 2. `README.txt` with the three hashes | section 3 and section 6 |
| 2. `FILTERS.txt` (removed 2026-11-06) | dropped: exploration filters are never exported (D-0327), section 1 |
| 3. T3 audit section in report.qmd, conditions (`t3_sandbox_enabled`, committed node) | section 11 (renamed "Audit steps", FLOW-3) |
| 3.1 Section contents: one table, justification from the reason, deactivated nodes excluded | section 11 |
| 3.1 The same section in the Active group and Active plot exports | replaced by D-0292 |
| 4. Serialisation of the steps into `t3_steps.yaml` (per-plot list, `export_scope`) | replaced by D-0823 and FLOW-3 (`steps_by_place`, `plot_seeds`), section 7 |
| 5. Scoped export, lineage backtrace for group and plot | replaced by D-0292; the lineage walk itself is not about the export format: belongs to the recipe-format / data-engine document. The lineage file in the bundle: section 3 and section 10 |
| 6. App features gate summary table (`export_enabled` and the scope flag) | section 2 (gate: `export_enabled` only) |
| 7. Deferred: per-plot size (EXPORT-4), TubeMap SVG (EXPORT-TUBEMAP), per-tier tick boxes (EXPORT-2), configurable content | section 14 "Deferred, not decided" |
| 8. Where it lives table (UI, builder, importer, single plot export, gate) | section 14 (the single-plot export is replaced by D-0292) |
