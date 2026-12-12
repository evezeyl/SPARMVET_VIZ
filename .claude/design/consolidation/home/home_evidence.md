# Checklist: `.claude/design/home_evidence/` (11 files)

**Complete: yes for the list (all 11 files).** Method: `wc -l` and the first 6 lines of each file (every file carries a banner "HISTORICAL, see `home_audit_what_is_true_now.md`" except where noted); the ledger checked with `grep` for D-0026 and the hash model; `export_specification.md` line 151 and 157 checked for the hash and attrition text. The bodies were NOT read in full (1473 lines in total): dispositions rest on the status lines and on the ledger. Only DECIDED lines taken by EVE count.

| File or Line(s) | Element | Disposition |
|---|---|---|
| `actions_and_polars_2026-11-13.md` (338) | Action names against Polars; steps done at once; the whitelist of audit actions | belongs to recipe format document and data engine document (names `polars_`, `modif_`, `step_`: ledger D-0036, D-0091, D-0210). HOME.md section 8 keeps only "two kinds of step" (D-0022, D-0322). Working record |
| `home_attrition_report_2026-11-12.md` (34) | Attrition per step and the figure caption; reads the CONSORT literature; derived not stored; the flow starts at the source population | ledger D-0026 (DECIDED, EVE, "figure caption count on"). now HOME.md section 25, "Decided, not built" (D-0026: attrition, caption count and the first list of checks).** The proposal text (points 1 to 4: each step reports before and after in the unit of its node; derived from the ordered step list; per-plot flow; caption made of true statements; the reasoned consequence for stage 2) is "unique, not yet in a live document". Built state: no code found with `attrition`. The glossary page `docs/user_guide/glossary_and_feedback.qmd` line 32 lists "Attrition table" as planned. Target: HOME.md section 14 (Compare, figure) or a new short paragraph in section 11, marked decided, not built |
| `home_audit_architect_review_2026-11-12.md` (151) | The app and the audit plan seen by an architect; forensics finding F1 (QA canary) | working record (findings of 2026-11-12 on the old design). Not opened in full |
| `home_audit_forensics_2026-11-12.md` (266) | Forensics of the then-current design and options for what was undecided | replaced by ledger D-0662 and later (places, one entry, model of six sentences) and HOME.md section 8. Working record |
| `home_audit_view_from_copy_2026-11-13.md` (30) | How Audit mode shows data and plots from a copy of the recipe; the invariant "the copy minus its marked steps equals the original" | HOME.md section 8 "The audit copy" (D-0102, D-0135; invariant tested). Export side: `export_specification.md` section 4 |
| `home_design_review_2026-11-12.md` (79) | Independent review of the decided HOME design (four personas) | working record (findings; the decisions are the ledger's) |
| `home_gating_and_test_configs_2026-11-12.md` (231) | Gating of filters by configuration; test configurations | the correction in its head says: audit requires export, Compare and sessions (rule 6 stands); problem P4 and the configurations `test-audit`, `test-audit-no-sessions` are withdrawn. Rule 6: HOME.md section 22 (D-0018). Rest: working record |
| `home_hash_model_2026-11-12.md` (60) | The hash model: what each hash answers; decided points (1) to (5) | belongs to export document: already in `export_specification.md` line 151 ("hash model 2026-11-12, Eve's decisions (1) to (5)") and line 157. Nothing for HOME.md except what the export panel shows (section 18) |
| `home_test_inventory_2026-11-13.md` (57) | Inventory of the tests that encoded superseded behaviour (package P0) | working record (the test adaptation was done; see `test_quality_register.md`) |
| `home_uml_review_2026-11-12.md` (38) | Review of the HOME UML diagrams against the decisions | working record (the UML is in `docs/UML/app.mdj`, checked by `audit_uml_model.py`) |
| `home_where_to_remove_data_science_2026-11-12.md` (189) | Where in the data processing a removal must happen (data scientist investigation, P5) | HOME.md section 8 and 11 (a step is applied at a place in the data; D-0662; the warnings on computed values and on removal after head, sample, unique: D-0820, D-0821). Evidence runs: working record |

## Items of these files that are current HOME design and not in HOME.md

| Source | Element | Decided by | Target in HOME.md |
|---|---|---|---|
| `home_attrition_report_2026-11-12.md` | Attrition per step; the caption count of a figure | D-0026 | now HOME.md section 25, "Decided, not built" (D-0026: attrition, caption count and the first list of checks) |
