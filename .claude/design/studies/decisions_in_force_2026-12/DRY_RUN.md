# Decisions in force: dry run for D-1573 (2026-12-19)
Read only. Scripts: tmpAI/decision_dry_run/*.py (extract, candidates, cites, adr). Evidence labels: READ = I read old and new line; HEURISTIC = regex on relation words, not read.

## Summary (15 lines)
1. Ledger: 1573 lines. FULL replacements, READ: 28 (not 41): D-0032 0127 0140 0172 0298 0314 0316 0329 0332 0359 0390 0432 0451 0534 0669 0685 0722 0730 0830 0836 0843 0849 0931 1030 1268 1294 1436 1455. I read 23 pairs; D-0032, 0127, 0140, 0359, 0332, 0931 are self-marked or named in a list (mechanical).
2. PART: 127 olds carry a replace/supersede/lifted edge (HEURISTIC, not 63). Only ~25 read; most are real "in part". 13 more are only "refined", "not replaced" (D-0019 0026 0038 0496 0525 0947 1036 1062 1264 1279 1291 1306 and D-0771): NOT candidates. The true part count needs a full read (about 100 lines); the 63 of the first measure is not reproduced.
3. Self-marked in their own text: 7 genuine (D-0032, 0127, 0140, 1294 full; 0656, 0667 part; 1561 void); D-0161 and D-1567 only mention others. First measure said 9.
4. Not decisions (c, separate question): 16 AGENT lines (PROVISIONAL), 4 NOT STATED (D-1571 and 3 more), 4 REVIEW SESSION (RELAYED); about 39 lines are records of done work or closure (branch deleted, task closed, merged: HEURISTIC list in section c). 24 lines of the first three kinds are by the ledger's own rule not decisions.
5. ADR log: 108 distinct ADR headings (113 heading lines; the first measure said 109). ADRs that carry a 'Superseded by' text: 040, 047, 074, 075, 076, 082, 094, 097, 104 (9, all IN PART; ADR-094 status line says SUPERSEDED but its points 3,4,7,8 stand). ADRs named by a later 'Supersedes' (ADR-109, 108, 107, 105 ...): 013, 014, 039, 042, 050, 085, 086, 089, 099 in part. I found NO ADR replaced in full (not all read). First measure 30 is not reproduced (grep count of the marker, not of ADRs).
6. Files citing a FULL candidate outside the ledger: 263 (live 170, code/tests/data 43, archive/log/tasks 50), by git grep -w on tracked files (first measure 235 counted all replaced numbers differently). All 168 replaced or refined numbers: 955 files. Only the 28 full ones leave; a part line stays, so its citations stay valid.
7. f, rejected idea that would be lost: 5 cases, D-0172, D-0843, D-1294, D-0390, D-0432 (words below).
8. g, checks that must change: test_decision_ledger.py:360 (numbering without gaps), :365 (header counts), :375 and :296-340 (earlier lines unchanged in every field; every git version follows the one before), :605 (relations name numbers that exist), decision_ledger.py (check of cited numbers, the hook that reads it), rules_legacy_management.md section 2b (line 86), CLAUDE.md "archived means moved".
9. BIGGEST RISK: the test that walks every git version of the ledger and demands earlier lines unchanged (:316 to :395, baseline commit) fails on ANY removal; and removal of 28 numbers makes 263 files cite numbers that do not exist, which the cited-number check/hook refuses. Both need a design (allow-list or a migration baseline) before the migration, not after.
10. Second risk: a full replacement that is really a reversal (D-1455, D-0843, D-0172) keeps the reason only in the old line.

## a. Replaced in full (READ): number | subject | replaced by | proof words

| D-0032 | NA rule first version | D-0042 | own text "SUPERSEDED 11-14"; relation "replaced by D-0042" |
| D-0127 | scope of verification, first answer | D-0128 | "replaced by D-0128" |
| D-0140 | scope as written in M152 | D-0141 (D-0161) | "replaced by D-0141 (recorded by D-0161)" |
| D-0172 | multi-resistance, missing phenotype not counted | D-0792 | D-0792 "This replaces D-0172" |
| D-0298 | export two ticks and one button | D-1315 | "replaced by D-1315: one bundle export with no ticks" |
| D-0314 | audit undo "Remove step" of any step | D-0780, D-0782 | "replaced by D-0780 and D-0782 (removal per place)" |
| D-0316 | dialog places all ticked | D-0675 | "3. ok" confirmation: replaced by the place model |
| D-0359 | same, also from one plot | D-0675 | same |
| D-0451 | table no plot reads is a dialog line | D-0675 | same |
| D-0329 | audit_comment key | D-1280 | "replaced by D-1280" (two-list form) |
| D-0332 | two-list audit recipe form | D-1280 | same |
| D-0390 | recipe file name name_date | D-1552 (D-1548) | "replaced in full by D-1552" |
| D-0432 | Data Import option B, dated copy | D-0434 | D-0434 "replaces D-0432"; D-0433 replaces part |
| D-0534 | plot id unique across recipes | D-0771, D-1168 | "replaced by D-0771" |
| D-0669 | step written at all places chosen | D-0782 | "replaced by D-0782 (one place at a time)" |
| D-0685 | locations.logs required | D-0894 | "replaced by D-0894" |
| D-0722 | retention by reference | D-1034 | "replaced in full by D-1034" |
| D-0931 | delete only unused stored files | D-1034 | "replaced in full by D-1034" |
| D-0730 | hash verified at every read (proposal) | D-0744 | "replaced by D-0744" (D-0744 says NOT verified) |
| D-0830 | Gallery axes decided after the demo | D-0895 | "the timing is replaced by D-0895" |
| D-0836 | every session restorable: deferred | D-0966 (D-1001, D-1034) | "replaced by D-0966" |
| D-0843 | drop choice shows reason, not blocked | D-0861 | D-0861 "replaces D-0843" |
| D-0849 | Restore button before demo, reopen after | D-0950 | "replaced by D-0950" |
| D-1030 | item 65 BLUEPRINT sessions deferred | D-1144 | "replaced by D-1144" |
| D-1268 | audit recipe one file final_audited/ | D-1292 | "replaced by D-1292" |
| D-1294 | audit step before own steps refused | D-1280 | "replaced by D-1280" in its own relation |
| D-1436 | data-changed notice second line dropped | D-1485 | D-1485 "replaces D-1436 on this point" |
| D-1455 | named T2 writes no from: | D-1515 | "replaces D-1455 (reverses her answer 257.6)" |

Not a full replacement, though a helper script said so: D-0346, D-0637 (the NOT decided part only), D-0663, D-0743, D-0823, D-0999, D-1029, D-1286, D-0502, D-0848 (all part or changed).

## b. Replaced in part (HEURISTIC list of 127, a subset READ); clause still in force taken from the section 'Superseded lines' of the ledger (its own words 'The rest stands' etc.)
Read examples: D-0088 (the 'broken step blocks the export' part stands), D-0720 (rest stands), D-0848 (rest stands), D-0966 (rest stands), D-0975 (flat-file rule stands), D-0981 (rest stands), D-0994/D-0997 (the numbers stand), D-1098, D-1104, D-1133, D-0896 (rest stands), D-1156, D-1183, D-1119, D-1328, D-1286 (rest stands), D-0622 (first sentence stands), D-0663 (the step bar elements stand), D-0346 (principle not confirmed).
Full candidate list (olds): D-0001 D-0004 D-0009 D-0013 D-0014 D-0016 D-0022 D-0024 D-0034 D-0035 D-0036 D-0045 D-0051 D-0064 D-0078 D-0083 D-0088 D-0097 D-0125 D-0146 D-0154 D-0156 D-0159 D-0161 D-0166 D-0182 D-0187 D-0188 D-0189 D-0192 D-0205 D-0243 D-0253 D-0281 D-0283 D-0293 D-0295 D-0297 D-0301 D-0302 D-0305 D-0315 D-0317 D-0324 D-0333 D-0346 D-0354 D-0358 D-0371 D-0408 D-0414 D-0420 D-0425 D-0426 D-0427 D-0434 D-0437 D-0441 D-0449 D-0492 D-0494 D-0501 D-0502 D-0541 D-0602 D-0622 D-0634 D-0637 D-0643 D-0660 D-0663 D-0670 D-0698 D-0700 D-0701 D-0720 D-0721 D-0723 D-0735 D-0743 D-0744 D-0762 D-0769 D-0810 D-0823 D-0848 D-0887 D-0895 D-0896 D-0914 D-0932 D-0933 D-0934 D-0943 D-0957 D-0966 D-0975 D-0977 D-0978 D-0981 D-0994 D-0997 D-0999 D-1028 D-1029 D-1077 D-1098 D-1104 D-1119 D-1133 D-1156 D-1157 D-1178 D-1183 D-1216 D-1230 D-1247 D-1260 D-1271 D-1272 D-1286 D-1317 D-1325 D-1328 D-1352 D-1353 D-1490
Not candidates (refined, 'not replaced'): D-0019 D-0026 D-0038 D-0496 D-0525 D-0771 D-0947 D-1036 D-1062 D-1264 D-1279 D-1291 D-1306
Needs a read before the migration: each of these lines must be CUT to the clause in force; I did that for no line.

## c. Lines that are not decisions (separate question)
By taken-by: AGENT 16 (D-0038 0649 0650 0652 0658 0667 0668 0674 0687 0690 0730 0864 0952 1036 1041 1059), NOT STATED 4, REVIEW SESSION 4. Records of done work or closures (regex, HEURISTIC, 39): D-0110 0255 0262 0431 0679 0692 0738 0784 0886 0895 0991 1089 1132 1209 1210 1239 1431 1440 1441 1442 1444 1446 1448 1462 1499 1500 1502 1528 1539 1541 1542 1544 1545 1546 1559 1560 1566 1567 1571 (some are real decisions that only contain the word 'merged'; not read). Note D-0667 and D-0730 are AGENT lines that are also replaced.

## d. ADRs
See summary point 5; file architecture_decisions.md lines 563, 962, 2613, 2727, 2934, 3830, 4613, 4850, 5362 are the marked entries. Entries marked inside an ADR point by point ('[Superseded by ADR-109.]' at 2860, 2875, 2903, 3004, 3931) mean that the ADR is cut by points; the migration cuts those points. ADR-109 and ADR-108 hold the replacing text.

## e. Citing files per full candidate (count: live / code,tests,data / archive,log,tasks)

- D-0032: 3 (3/0/0)
- D-0127: 3 (1/1/1)
- D-0140: 6 (3/1/2)
- D-0172: 8 (3/2/3)
- D-0298: 31 (18/2/11)
- D-0314: 41 (30/7/4)
- D-0316: 63 (48/2/13)
- D-0329: 28 (18/2/8)
- D-0332: 73 (47/9/17)
- D-0359: 14 (10/0/4)
- D-0390: 56 (48/0/8)
- D-0432: 11 (6/0/5)
- D-0451: 44 (33/6/5)
- D-0534: 27 (14/0/13)
- D-0669: 23 (10/8/5)
- D-0685: 9 (6/0/3)
- D-0722: 14 (4/5/5)
- D-0730: 2 (0/0/2)
- D-0830: 9 (6/0/3)
- D-0836: 4 (1/0/3)
- D-0843: 3 (1/0/2)
- D-0849: 4 (0/0/4)
- D-0931: 6 (1/1/4)
- D-1030: 4 (3/0/1)
- D-1268: 11 (6/0/5)
- D-1294: 17 (4/11/2)
- D-1436: 2 (0/0/2)
- D-1455: 3 (1/0/2)

Union: 263 files. Appendix lists:

### live (170)
- .claude/design/app_features_scoping_guide.md
- .claude/design/blueprint_revision/01_sources.md
- .claude/design/blueprint_revision/02_planned_vs_existing.md
- .claude/design/blueprint_revision/03_parked_items_and_known_gaps.md
- .claude/design/blueprint_revision/04_what_blueprint_must_be.md
- .claude/design/blueprint_revision/GUIDE.md
- .claude/design/blueprint_revision/prior_work/recipe_places/BRIEF.md
- .claude/design/blueprint_revision/prior_work/recipe_places/TABLE_FOR_THE_OWNER.md
- .claude/design/blueprint_revision/prior_work/recipe_places/architect.md
- .claude/design/blueprint_revision/prior_work/recipe_places/scientist.md
- .claude/design/blueprint_revision/prior_work/recipe_places/user.md
- .claude/design/consolidation/blueprint/blueprint_revision.md
- .claude/design/consolidation/blueprint/studies_blueprint_other.md
- .claude/design/consolidation/export/HOME.md
- .claude/design/consolidation/export/architecture_decisions.md
- .claude/design/consolidation/export/current_limits.md
- .claude/design/consolidation/export/export_specification.md
- .claude/design/consolidation/export/home_audit_what_is_true_now.md
- .claude/design/consolidation/export/reproducible_export_design.md
- .claude/design/consolidation/export/understanding_your_export.qmd.md
- .claude/design/consolidation/gallery/design_inventory.md
- .claude/design/consolidation/gallery/studies_gallery_study.md
- .claude/design/consolidation/gallery/studies_gallery_taxonomy.md
- .claude/design/consolidation/gallery/studies_gallery_verify.md
- .claude/design/consolidation/gallery/studies_questions_gallery_2026-11-26.md
- .claude/design/consolidation/home/architecture_decisions.md
- .claude/design/consolidation/home/docs_pages.md
- .claude/design/consolidation/home/exploration.md
- .claude/design/consolidation/home/home_audit_reading_guide.md
- .claude/design/consolidation/home/home_audit_steps.md
- .claude/design/consolidation/home/home_audit_what_is_true_now.md
- .claude/design/consolidation/home/home_guardrails.md
- .claude/design/consolidation/home/home_redesign_intent_and_consequences.md
- .claude/design/consolidation/home/home_stage2_mechanism_spec.md
- .claude/design/consolidation/home/studies.md
- .claude/design/consolidation/home/ui_implementation_contract.md
- .claude/design/current_limits.md
- .claude/design/data_engine.md
- .claude/design/export_specification.md
- .claude/design/home_audit_steps.md
- .claude/design/home_audit_what_is_true_now.md
- .claude/design/home_guardrail_gaps.md
- .claude/design/home_guardrails.md
- .claude/design/home_stage2_mechanism_spec.md
- .claude/design/lab_revision/01_sources.md
- .claude/design/lab_revision/02_planned_vs_existing.md
- .claude/design/lab_revision/04_what_test_lab_must_be.md
- .claude/design/lab_revision/05_three_ideas.md
- .claude/design/lab_revision/06_panel_brief.md
- .claude/design/lab_revision/06_proposal_architect.md
- .claude/design/lab_revision/06_proposal_developer.md
- .claude/design/lab_revision/06_proposals_one_table.md
- .claude/design/lab_revision/GUIDE.md
- .claude/design/recipe_format_spec.md
- .claude/design/reproducible_export_design.md
- .claude/design/session_register.md
- .claude/design/session_workspace.md
- .claude/design/spaces/BLUEPRINT.md
- .claude/design/spaces/GALLERY.md
- .claude/design/spaces/HOME.md
- .claude/design/studies/blueprint_2026-12/00_scout_decided_state.md
- .claude/design/studies/blueprint_2026-12/round2/design.md
- .claude/design/studies/export_as_session_2026-12/DESIGN.md
- .claude/design/studies/from_keyword_2026-12/DESIGN.md
- .claude/design/studies/lineage_scope_2026-11/01_architect.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_open_questions/ALREADY_ANSWERED.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_open_questions/Q4_TO_Q11_REVIEW.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_open_questions/WHAT_IS_LEFT_TO_ASK.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_picker/FACTS.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/DESIGN.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/architect/p1.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/architect/p2a.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/architect/p2b.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/architect/p2c.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/architect/p2d.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/architect/p3.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/architect/p5.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/architect/p6.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/scientist_cases.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_tests/user_cases.md
- .claude/design/studies/lineage_scope_2026-11/sources/lineage_unread_tables/WHAT_CHANGES.md
- .claude/design/studies/scratch_records_2026-11/coordinator/QUESTIONS_FOR_THE_STOP.md
- .claude/design/studies/scratch_records_2026-11/coordinator/STATE_2026-11-23_evening.md
- .claude/design/studies/scratch_records_2026-11/coordinator/ledger_words_check/RECHECK_AGAINST_TRANSCRIPT.md
- .claude/design/studies/scratch_records_2026-11/coordinator/ledger_words_check/TABLE_FOR_THE_OWNER.md
- .claude/design/studies/scratch_records_2026-11/coordinator/lineage_open_questions/WHAT_IS_LEFT_TO_ASK.md
- .claude/design/studies/scratch_records_2026-11/coordinator/recipe_name_rule/REPORT.md
- .claude/design/studies/scratch_records_2026-11/coordinator/uncertainty_catalogue/TABLE_FOR_THE_OWNER.md
- .claude/design/studies/scratch_records_2026-11/coordinator/whole_picture/goals_quote_scan2.txt
- .claude/design/studies/scratch_records_2026-11/panel/QUESTIONS_SORTED_2026-11-19.md
- .claude/design/studies/scratch_records_2026-11/panel/adr_history/architect.md
- .claude/design/studies/scratch_records_2026-11/panel/adr_history/architect/split_dryrun/ADR-099.md
- .claude/design/studies/scratch_records_2026-11/panel/adr_history/architect/split_dryrun/ADR-105.md
- .claude/design/studies/scratch_records_2026-11/panel/audit_model/orig/FOR_EVE_still_open_2026-11-16.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_io/BRIEF.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_io/FACTS.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_io/TABLE_FOR_THE_OWNER.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_io/architect.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_io/architect_round2.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_io/developer.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_io/scientist.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_io/scientist_round2.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_io/user.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_no_user/TABLE_FOR_THE_OWNER.md
- .claude/design/studies/scratch_records_2026-11/panel/deployment_standard/TABLE_FOR_THE_OWNER.md
- .claude/design/studies/scratch_records_2026-11/panel/engine_boundary/architect.md
- .claude/design/studies/scratch_records_2026-11/panel/recipe_places/BRIEF.md
- .claude/design/studies/scratch_records_2026-11/panel/recipe_places/TABLE_FOR_THE_OWNER.md
- .claude/design/studies/scratch_records_2026-11/panel/recipe_places/architect.md
- .claude/design/studies/scratch_records_2026-11/panel/recipe_places/scientist.md
- .claude/design/studies/scratch_records_2026-11/panel/recipe_places/user.md
- .claude/design/studies/scratch_records_2026-11/panel/recipe_versions/FACTS_NAME_DATE.md
- .claude/design/studies/scratch_records_2026-11/panel/recipe_versions/TABLE_FOR_THE_OWNER.md
- .claude/design/studies/scratch_records_2026-11/panel/recipe_versions/architect.md
- .claude/design/studies/scratch_records_2026-11/panel/review_queue/DESIGN_FOR_THE_OWNER.md
- .claude/design/studies/scratch_records_2026-11/panel/review_queue/FEASIBILITY_recipe_switch.md
- .claude/design/studies/scratch_records_2026-11/panel/round7/FOR_EVE_still_open_2026-11-16.md
- .claude/design/studies/scratch_records_2026-11/panel/uploaded_data_place/BRIEF.md
- .claude/design/studies/scratch_records_2026-11/panel/uploaded_data_place/TABLE_FOR_THE_OWNER.md
- .claude/design/studies/scratch_records_2026-11/panel/uploaded_data_place/architect.md
- .claude/design/studies/scratch_records_2026-11/panel/verification/could_have_deviated.md
- .claude/design/studies/status_2026-11/QUESTIONS_GALLERY_2026-11-26.md
- .claude/design/studies/status_2026-11/QUESTIONS_HOME_2026-11-26.md
- .claude/design/studies/testlab_2026-12/00_scout_decided_state.md
- .claude/design/studies/whole_picture_2026-11/CAUSE_AND_SOLUTIONS_ZEROS.md
- .claude/design/studies/whole_picture_2026-11/DESIGN_AGREED_AND_QUESTIONS.md
- .claude/design/studies/whole_picture_2026-11/GOALS_REVIEW.md
- .claude/design/studies/whole_picture_2026-11/PATHS_AND_DERIVED_AGREED.md
- .claude/design/studies/whole_picture_2026-11/RECIPES_FROM_THE_MODEL_AGREED.md
- .claude/design/studies/whole_picture_2026-11/RECIPE_PROPOSAL_refined.md
- .claude/design/studies/whole_picture_2026-11/WHOLE_PICTURE.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/AGREED_AND_OPEN_v1.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/AGREED_AND_OPEN_v2.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/AGREED_AND_OPEN_v3.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/OPUS_notdetected_1.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/OPUS_notdetected_2.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/OPUS_position_1.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/OPUS_round_2.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/OPUS_signs_v1.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/OPUS_signs_v2.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/PATHS_AGREED_AND_OPEN_v1.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/RECIPES_AGREED_AND_OPEN_v1.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/SONNET_notdetected_2.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/SONNET_notdetected_3.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/SONNET_paths_2.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/SONNET_position_1.md
- .claude/design/studies/whole_picture_2026-11/sources/design_dialogue/SONNET_round_2.md
- .claude/design/studies/whole_picture_2026-11/sources/tables_as_results/BRIEF_5.md
- .claude/design/studies/whole_picture_2026-11/sources/tables_as_results/FACTS.md
- .claude/design/studies/whole_picture_2026-11/sources/tables_as_results/VIEWPOINTS.md
- .claude/design/studies/whole_picture_2026-11/sources/tables_as_results/answers/ANSWERS.md
- .claude/design/studies/whole_picture_2026-11/sources/tables_as_results/answers/DIALOG_WALKTHROUGH_redone.md
- .claude/design/studies/whole_picture_2026-11/sources/tables_as_results/refined/PROPOSAL.template.md
- .claude/design/studies/whole_picture_2026-11/sources/tables_as_results/refined/PROPOSAL_FOR_THE_OWNER.md
- .claude/design/studies/whole_picture_2026-11/sources/tmp_2026-11-23/dry_run_big_move_report.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/AUDIT_PLAN_CHECK.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/BRIEF_DESIGN.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/BUILT_audit_lineage.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/BUILT_format_export_names.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/DECIDED_0001_0200.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/DECIDED_0201_0380.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/DECIDED_0381_end.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/FINAL_CHECK.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/GOALS_CHECK_facts.md
- .claude/design/studies/whole_picture_2026-11/sources/whole_picture/REVIEW_decisions.md
- .claude/knowledge/architecture_decisions.md
- .claude/knowledge/changelog.md
- .claude/knowledge/dependency_index.md
- .claude/rules/rules_data_analysis_recipe_structure.md
- docs/UML/app.mdj
### code/tests/data (43)
- app/handlers/audit_stack.py
- app/handlers/export_handlers.py
- app/handlers/session_handlers.py
- app/handlers/trial_handlers.py
- app/modules/audit_add.py
- app/modules/audit_session_save.py
- app/modules/audit_trial.py
- app/modules/audit_try.py
- app/modules/export_fields_store.py
- app/modules/orchestrator.py
- app/modules/recipe_copy.py
- app/modules/session_data.py
- app/modules/session_growth.py
- app/modules/session_manager.py
- app/tests/test_amr_multiresistance_formula.py
- app/tests/test_audit_add_browser.py
- app/tests/test_audit_check_with_registry.py
- app/tests/test_audit_keys.py
- app/tests/test_audit_readers_see_audit_steps.py
- app/tests/test_audit_run.py
- app/tests/test_audit_trial.py
- app/tests/test_audit_try.py
- app/tests/test_audit_try_browser.py
- app/tests/test_decision_ledger.py
- app/tests/test_lineage_unread_tables_demo.py
- app/tests/test_removed_applied_step_is_saved.py
- app/tests/test_removed_step_recompute.py
- app/tests/test_session_copy_check.py
- app/tests/test_session_growth.py
- app/tests/test_tier_steps_one_reader.py
- libs/utils/src/utils/audit_copy.py
- libs/utils/src/utils/lineage_records.py
- libs/utils/src/utils/lineage_walk.py
- libs/utils/src/utils/recipe_check.py
- libs/utils/src/utils/recipe_tiers.py
- libs/utils/src/utils/table_keys.py
- libs/utils/tests/test_audit_copy.py
- libs/utils/tests/test_lineage_walk.py
- libs/utils/tests/test_lineage_walk_follow.py
- libs/utils/tests/test_lineage_walk_properties.py
- libs/utils/tests/test_recipe_check.py
- libs/utils/tests/test_recipe_tiers.py
- testing/recipes/1_test_data_ST22_dummy/wrangling/ResFinder_Metadata_wrangling.yaml
### archive/log/tasks (50)
- .claude/logs/handoffs/handoff_active.md
- .claude/logs/records_2026-11-25/possible_contradictions.md
- .claude/logs/scratch_sort_2026-11-25/agent_channel_removed_blocks_2026-11-25.md
- .claude/outdated/design/HOME_export_ticks_2026-12-14.md
- .claude/outdated/design/export_as_session_DESIGN_open_choices_2026-12-13.md
- .claude/outdated/design/export_specification_audit_recipe_file_2026-12-14.md
- .claude/outdated/design/export_specification_export_parts_2026-12-14.md
- .claude/outdated/design/export_specification_tick_and_reproducibility_part_2026-12-13.md
- .claude/outdated/design/group1_old_wording_2026-12-11.md
- .claude/outdated/design/home_guardrails_plot_id_x5_2026-12-11.md
- .claude/outdated/design/plot_config_cascade_seed_export_2026-12-14.md
- .claude/outdated/design/recipe_format_spec_plot_id_x5_2026-12-11.md
- .claude/outdated/design/recipe_format_spec_two_list_audit_2026-12-12.md
- .claude/outdated/design/session_register_S6_S6b_2026-12-03.md
- .claude/outdated/design/session_register_W4a_store_2026-12-03.md
- .claude/outdated/design/session_register_d1057_d1063_2026-12-06.md
- .claude/outdated/design/session_workspace_store_wording_2026-12-03.md
- .claude/outdated/design/studies/scratch_records_2026-11/coordinator/lbfb_review_1/FINAL_REPORT.md
- .claude/outdated/design/studies/scratch_records_2026-11/coordinator/progress_2026-11-14_session3.md
- .claude/outdated/design/studies/scratch_records_2026-11/coordinator/slice_c1_final/FINAL_REPORT.md
- .claude/outdated/design/studies/scratch_records_2026-11/coordinator/slice_c1_final3/FINAL_REPORT.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/audit_recipe_file/ZONE_question.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/audit_redesign/SLICES_v3_2026-11-18.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/column_tracking/FACTS.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/default_ticks/BRIEF_COMMON.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/default_ticks/TABLE_FOR_THE_OWNER.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/lab_step4/BRIEF.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/lab_step4/architect.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/lab_step4/developer.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/lbfb/BRIEF.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/lbfb/BUILD_PLAN.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/lbfb/LOGIC_REVIEW.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/lbfb/QUESTIONS_FROM_STEP1.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/lbfb/scientist.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/lbfb/user.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/seed_step/QUESTION_and_FACTS.md
- .claude/outdated/design/studies/scratch_records_2026-11/panel/seed_step/TABLE_FOR_THE_OWNER.md
- .claude/outdated/manifests/wave_2_tasks.md
- .claude/outdated/rules/nordic_names_e2e_old_wording_2026-12-12.md
- .claude/outdated/rules/rules_data_analysis_recipe_structure_plot_id_x5_2026-12-11.md
- .claude/outdated/rules/rules_data_analysis_recipe_structure_plot_ids_2026-12-10.md
- .claude/outdated/rules/ui_implementation_contract_12d_recipe_copy_S6_2026-12-03.md
- .claude/outdated/rules/ui_implementation_contract_audit_entry_2026-12-01.md
- .claude/outdated/rules/ui_implementation_contract_demo_words_2026-11-30.md
- .claude/outdated/rules/ui_implementation_contract_sessions_store_2026-12-03.md
- .claude/tasks/tasks.md
- .claude/tasks/tasks_archive_2026_12.md
- .claude/tasks/tasks_archive_home_audit.md
- .claude/tasks/tasks_archive_tasks_2026_11_17.md
- FOR_EVE/QUESTIONS.md

## f. A rejected idea that would be lost (5 cases, READ); proposed words for the new line
- D-0172 -> D-0792: old reason "missing here means no resistance phenotype detected, so it is not counted" is gone; D-0792 gives the 3-category rule only. Add: "a missing phenotype is not a resistance category".
- D-0843 -> D-0861: old idea "audit steps are not blocked, the user is responsible, can remove the drop" was NOT chosen; D-0861 keeps the refusal but does not give the reason. Add: "not left to the user: a drop of a needed join key breaks the later steps (D-0358)".
- D-1294 -> D-1280: old rule "an audit step before an own step is refused, only a protection against tampering" is not repeated in D-1280's text I read; check whether the checker still refuses it, and say so in D-1280.
- D-0390 -> D-1552: old reason for refusing an upload under an existing name (a silent replace of the file) is dropped with the rule; the new line says "dropped" only. Add: "an upload under an existing name no longer needs a rule: the session holds its own copy (D-1034)".
- D-0432 -> D-0434: the kept dated copy, the confirmation box ("Replace X? N saved sessions will no longer open") were rejected; D-0433 names them withdrawn but D-0433 is itself only in part. Add to D-0434: "no dated copy and no confirmation box".
Not lost (new line names the rejected idea): D-0730/D-0744, D-1436/D-1485, D-1455/D-1515, D-0298/D-1315, D-0849/D-0950.
Part cases not examined for f.

## g. Checks that must change (file:line)
- app/tests/test_decision_ledger.py:360 numbering without gaps; :365 header counts; :375 and :316-:395 every version in git follows the one before, earlier lines unchanged in every field (baseline commit, KNOWN_BAD_COMMITS at :242-:260, check_old_lines_unchanged at :261); :396 mutation test; :446 the one exception; :496 lines added after baseline guarded against git; :605 relations name numbers that exist; :609 relation-fix allow-list.
- assets/scripts/decision_ledger.py:1,:77 (missing_numbers, check of cited numbers) and its readers (hook coordinator_guard; D-0791 removed the quote check but the number check stays if still wired: not verified).
- Header counts at ledger line 24 (the long line holds 'Total' chains) and the 'Line format' text (lines 9-22: "Nobody rewrites a line"; D-0161 exception).
- .claude/rules/rules_legacy_management.md:86 (section 2b, the ADR entry stays marked Superseded) and :39 (archive state) ; D-0769/D-0770 relation; D-1260 text; CLAUDE.md "Superseded content is not current context" (section 3) and the sentence 'archived means moved' in the handoff rule; the ledger section 'Superseded lines (2026-11-29)' (line 1739) would become empty or be removed.
- Not checked: whether a pre-commit hook, the nightly audits (scripts/audit_*.py) or the dependency index read the ledger numbers.
Limits of this dry run: relation field words are free text; part counts HEURISTIC; the citing-file count is git grep -w on tracked files (D-1234 matches in prose too, and the number in a file may mean something else, e.g. 'D-0316' in a code comment is still a citation).
