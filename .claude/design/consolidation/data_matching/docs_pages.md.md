# Checklist: `docs/` pages on the TEST_LAB id tools and encodings

**Complete for its matching part: yes; the rows that went to the TEST_LAB document are closed and name its section (task CONSOL-TEST-LAB, D-1258; the pages of the user book that follow the design are in `consolidation/test_lab/docs_pages.md`).** Method: grep of reconciliation, encoding and UTF terms in `docs/appendix/test_lab_rationale.qmd` (51 lines), `docs/workflows/test_lab_sdk.qmd` (65), `docs/workflows/developer_workflow.qmd`, `docs/reference/debugging_pipelines.qmd`, `docs/reference/developer_how_to.qmd`, `docs/workflows/ingestion.qmd`; each hit read. The pages stay (user documentation, not design).

| Page | Line(s) | Element | Disposition |
|---|---|---|---|
| test_lab_rationale.qmd | 35 | ID Reconciliation described as the single-key library | stale: replaced by D-1147, D-1175, D-1187; Built differs in data_matching.md; record work TL-D |
| test_lab_sdk.qmd | 34-44, 58 | Stage D: `IDReconciliationEngine`, `precheck_compatibility`, `generate_transformation` | stale, same |
| developer_workflow.qmd | 24, 37, 49-54, 71-72 | reconcile ids, scaffolder checkbox to bake id steps | stale: replaced by D-1175, D-1163 |
| debugging_pipelines.qmd | 5-25, 64 | relational reconciliation audit with the engine and its integrity suite | stale until TL10 retires the library |
| developer_how_to.qmd | 65-71 | `libs/id_reconciliation/` and its suite | stale until TL10 |
| ingestion.qmd | 30 | every file is read whole | current; data_matching.md section 7 |
