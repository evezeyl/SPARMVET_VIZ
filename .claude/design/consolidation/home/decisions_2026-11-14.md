# Checklist: `.claude/design/decisions_2026-11-14/` (README, 6 pages, 4 briefs, 9 evidence files, 1 ADR proposal, 24 rule-file proposals)

**Complete: yes for the list (45 files; 2810 lines).** Method: `find` and `wc`; the README, the head (5 to 10 lines) of every page and the first section of `proposals_for_eve.md` read; the ledger checked for the N-numbers; grep for who reads the folder (see below). The bodies were not read in full. The folder is a copy of the working documents of the coordinator session of 2026-11-14 ("nothing here is a decision"); most of its content is about the recipe format, the plot engine and the rule files, not HOME. Only DECIDED lines taken by EVE count.

**Do not move or delete these files without changing their readers** (found by `grep -rn "decisions_2026-11-14" app/tests libs`):

| Reader | Reads | Line |
|---|---|---|
| `app/tests/test_decision_compliance_files.py` | `rule_file_proposals/RULE_FILE_CHANGES.md` | 183 and 220 |
| `app/tests/test_decision_compliance_files.py` | `decision_rules_points_for_eve.md` | 203 |
| code comments (`# doc:` lines) in `libs/viz_factory/src/viz_factory/parameters.py:26`, `errors.py:7`, `checked_plot.py:8`, `libs/utils/src/utils/signature_params.py:11`, `libs/viz_factory/tests/test_exact_parameters_equal_plotnine.py:14` | `viz_plan_for_eve.md` (V3, V4, V6, V7) | |
| `libs/utils/src/utils/plot_text_check.py:10` | `evidence/plot_text_code_execution_2026-11-16.md` | |

The task brief named three files read by a test; the test reads two files (RULE_FILE_CHANGES.md twice, `decision_rules_points_for_eve.md` once). The viz plan and the plot-text evidence are cited only in comments.

| File or Line(s) | Element | Disposition |
|---|---|---|
| `README.md` | Index of the folder | working record |
| `adr_sync_changes.md` | ADR log brought in line (ADR-SYNC-1) | belongs to architecture decisions (`architecture_decisions.md` is the record). Working record |
| `decision_rules_points_for_eve.md` | Eight points about the decision rules (DECISION-RULES-1); the answers are D-0164 to D-0166 | ledger D-0125, D-0164 to D-0166 (decision compliance); read by a test: stays |
| `proposals_for_eve.md` (272) | Batch 1: the HOME view and the export disagree (N10, N9, N11 a filter value stored as text; N13 a drop and a filter on one column); batch 2 joins and gallery; small points; NA rule; records check; batch 3b C2 missing values, C12 formulas | Batch 1 typed value: HOME.md section 6 "Values keep their type" (ADR-104 point 7, D-0863). N13 order of filter and drop: HOME.md section 11 (a drop refused when a later step or a plot reads the column, D-0927; a step is applied in the order added, section 8, D-0096). NA rule: HOME.md section 6 (D-0042, D-0043). Batch 2 and C12: belong to recipe format document and GALLERY. Working record; the options were answered later |
| `viz_plan_for_eve.md` (84) | Plan and 12 questions for the visualisation library to the recipe standard | belongs to plot engine document; cited in code comments: stays |
| `adr_proposals/audit_history_log.proposal.md` (21) | The audit history log and who/when on audit steps (N7-2, M118 "yes to the wording") | HOME.md section 15 and 12 (D-0673, D-0677, D-0679, D-0683); sessions document section 12. The ADR text is a proposal "not in the ADR log": belongs to architecture decisions (check if the ADR exists; not checked) |
| `briefs/brief_joins_gallery.md`, `brief_na_default_formulas.md`, `brief_view_vs_export.md`, `brief_viz_standard.md` | The questions as put to the viewpoints | working record |
| `evidence/export_value_findings.md` (52) | Root cause: one filter value from the panel to the exported recipe | HOME.md section 6 (typed values); export document. Working record |
| `evidence/na_rule_gap.md` (45) | NA rule (#63): the gap between the decision of 2026-11-14 and the code | HOME.md section 6 "Missing values" (D-0042, D-0043, ADR-103). Working record |
| `evidence/step_order_findings.md` (51) | N13: why HOME and the exported recipe disagree (drop and filter on one column) | HOME.md section 11 (D-0927); export document. Working record |
| `evidence/verify_results.md`, `evidence/records_corrections.md` | Verification runs; the records check of 2026-11-14 | working record |
| `evidence/plot_text_code_execution_2026-11-16.md` (122) | How plot text could run code; the safety rule | belongs to plot engine document (`plot_text_check.py` cites it): stays |
| `evidence/viz_survey_impact.md`, `viz_survey_state.md`, `viz_verify_results.md` | Surveys and verification of the viz library | belongs to plot engine document. Working record |
| `rule_file_proposals/README.md` and `RULE_FILE_CHANGES.md` (234) | The dated list of rule-file changes (16 proposals) | read by a test: stays. Ledger D-0125 and the rule |
| `rule_file_proposals/ui_implementation_contract.md.proposal.md` (83) | Corrections to the contract: T1/T2 isolation invariant, ADR-098 | HOME.md section 7 and 8 (what HOME reads in Audit mode). Applied or superseded by later edits of the contract (not checked line by line). Working record |
| `rule_file_proposals/rules_ui_dashboard.md.proposal.md` (29) | T3 wording synced with the contract | HOME.md section 1 ("What HOME does not do"; D-0665). Working record |
| `rule_file_proposals/filter_pickers.proposal.md` (34) | Operators and controls by column type (FILTER-PICKERS-1; seven PROVISIONAL points) | HOME.md section 6 table (D-0061, D-0774, ADR-104). Working record |
| `rule_file_proposals/developer_raw_yaml_removed.proposal.md` (43) | The audit step type `developer_raw_yaml` is removed | HOME.md section 1 and 14 (removed, D-0665); the contract section 12a. Working record |
| `rule_file_proposals/rules_app_features_flags.md.proposal.md` (25) | Target cascade of ADR-099 point 11 | HOME.md section 22 (D-0018). Belongs to app features document |
| `rule_file_proposals/rules_viz_factory_seed.proposal.md` (28) and `rules_viz_factory.md.proposal.md` (75) | The seed default; parity mandate | HOME.md section 14 (Reshuffle, seed: D-0052, D-0056, D-0341); belongs to plot engine document |
| `rule_file_proposals/rules_data_analysis_recipe_structure.md.proposal.md` (233), `rules_agent_role_bioscientist.md.proposal.md` (213), `rules_data_engine.md.proposal.md` (126), `rules_data_engine_tier2.proposal.md`, `categorical_types.proposal.md` | Recipe format and data engine rule changes | belongs to recipe format document / data engine document |
| `rule_file_proposals/rules_test_lab.md.proposal.md`, `rules_gallery_standards.md.proposal.md`, `rules_app_structure.md.proposal.md`, `rules_code_quality.md.proposal.md`, `rules_toolchain.md.proposal.md`, `rules_asset_scripts.md.proposal.md`, `rules_verification_testing.md.proposal.md`, `dasharch.md.proposal.md`, `workspace_standard.md.proposal.md`, `plot_text_safety.proposal.md`, `doc_links.proposal.md`, `helper_scripts_removed.proposal.md` | Proposals for the other rule files | not HOME (TEST_LAB, GALLERY, toolchain, code quality, structure). Working record |

## Items of this folder that are current HOME design and not in HOME.md

None found. The N9/N10/N11/N13 and NA-rule content is carried in HOME.md section 6 and 11.
