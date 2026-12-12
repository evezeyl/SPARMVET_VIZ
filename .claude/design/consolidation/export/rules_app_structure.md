# Checklist: .claude/rules/rules_app_structure.md (export parts)

**Complete: yes.** The file is a rule file and is NOT changed by this task.

| Element of the source | Where it went |
|---|---|
| Directory map: `export_handlers.py` (Export panel and bundle; the key check), `bundle_importer.py` (import, four-leg verification, ADR-097), `exporter.py` (gallery submission export) | section 14 for the first two; `exporter.py` (gallery submission) is not about the export bundle: belongs to the Gallery document |
| Ownership matrix rows: "Export results bundle (zip / plots / data / Quarto)" and "Import a reproducibility bundle + per-leg hash verification" | section 14 |
| Ownership matrix row: "Session save / restore / import / delete" | not about export: sessions document |
| Section 8 "Export Bundle (Phase 21-I / ADR-047)": symbols `system_tools_ui`, `export_bundle_download`, `_export_bundle_filename()` | section 14 and section 1 (file name) |
| Section 8 "Bundle contents": `plots/`, `data/` (T1; T2 when the join has tier2 steps; `T3_data_<plot>.tsv` per plot with audited steps), `data_analysis_recipes/`, `report.qmd`, `README.txt`; no `FILTERS.txt` since 2026-11-06 | section 3 (the recipe folder: stale, documentation fix D1, and D-1267, the original recipe always; the T3 file for every plot: D-1269) |
| Section 8 Data preview rows `home_data_preview`, `home_col_selector_ui` | not about export: HOME document |
| Section 8 Filter builder (`_pending_filters`, `applied_filters`, shell stability) | not about export: HOME document (exploration filters are never exported: section 1) |
