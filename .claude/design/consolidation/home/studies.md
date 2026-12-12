# Checklist: `.claude/design/studies/` (the HOME studies)

**Complete: yes for the list of files and folders; depth is not the same everywhere.** Method: `find` and `wc` on each study folder; the README and index files read; the heads (first 5 to 12 lines) of every top-level page read; the open-task table of `scratch_records_2026-11/README.md` read; the key D-numbers checked with `grep` in `.claude/knowledge/decision_ledger.md`; the pages named by `home_audit_what_is_true_now.md` read (audit_log/DESIGN_FOR_THE_OWNER.md last third, review_queue/BEHAVIOUR.md whole, OLD_THINKING_IN_CODE.md head). The big pages (`whole_picture_2026-11/*.md`, `lineage_scope_2026-11/0x_*.md`, `lineage_tests/*`) were NOT read in full: their disposition rests on their own HISTORICAL banner, their status line and the ledger. Where a row says "not opened", the disposition is by folder name and by the task that names it. Not in this list: `blueprint_2026-12`, `template_versioning_2026-12`, `testlab_2026-12`, `sessions_bring_their_data`, `staruml_text_practice` (other documents' studies).

Only DECIDED lines taken by EVE count. A later ledger line wins. No file is deleted by this list; a study is deleted only after its push is verified (D-1255, D-1256, D-1258).

## 1. `lineage_scope_2026-11/` (78 files)

| File or Line(s) | Element | Disposition |
|---|---|---|
| `README.md` | Index of the study | working record. States: nothing decided; the decisions are D-0627 to D-0637 |
| `01_architect.md` (183) | Architect view of the lineage and scope; demo graph measured (87 nodes, 94 edges, 58 places) | working record; the model it led to is HOME.md section 8 and 9 (D-0627, D-0629, D-0630 to D-0632, D-0662). The measured counts of the demo graph are evidence, not design |
| `02_data_scientist.md` (132) | Worked cases: removing one entity at three places on the demo recipe; "reached" is "recomputed", not "entity gone" | HOME.md section 9 and 11 (what a step reaches is information; D-0662, D-0675). The finding "recomputed is not removed" is carried in HOME.md section 11 ("what the places reach, as information") |
| `03_user.md` (112) | User view: say "recomputed" and "entity removed" apart; what a tier is | HOME.md section 9, 11 (plain names, the text area). Wording advice only: working record |
| `04_possibilities.md` (83) | Survey of graph packages and eight mock-up variants for the map | working record. The choice made is the vendored map in HOME.md section 9 (D-0644, D-0645). Package licences were "not verified online" |
| `05_review_of_test_logic.md` (116) | Second scientist review of the test logic of the lineage walk | belongs to data engine document (lineage walk) and the test register. Findings are in the handoff (the file says so). Not opened in full |
| `TABLE_FOR_THE_OWNER.md` (38) | The options table shown to the owner | replaced by D-0627 to D-0637 (ledger). Working record |
| `review_text_style/` (6: 3 `.dot`, 3 `.png`) | Three drawings compared for the text style of the lineage | working record (no design content; the chosen style is D-0645, D-0866 in HOME.md section 9) |
| `scratch/` (42: `.py`, `.png`, `.json`, `test_out.txt`) | Scripts and screenshots A to H of the mock-ups | working record (no design content) |
| `sources/README.md`, `sources/MAP.tsv` | Old and new path of the copied sources | working record |
| `sources/lineage_open_questions/` (3) | Open lineage questions checked against the ledger (O1 to O11) | ledger D-0445, D-0446, D-0452, D-0454, D-0456 (answers); the answered questions are in HOME.md section 9. The left-over questions: "unique, not yet in a live document" is NOT claimed; they were answered later (D-0460, D-0925, D-0926) |
| `sources/lineage_picker/` (3) | Four viewpoints on a lineage picker in HOME (P0 to P4) | replaced by D-0496 and D-0629 (the panel "Path of the data", HOME.md section 9). Working record |
| `sources/lineage_semi_join/REPORT.md` (94) | Can the lineage follow a semi join (run on the real engine) | belongs to data engine document (lineage walk and `FOLLOWED_JOINS`, `step_effects.py`); HOME.md section 9 says left, inner, semi carry no mark (D-0948, D-0998) |
| `sources/lineage_tests/` (13: `DESIGN.md` 686 lines, `scientist_cases.md` C01-C62, `user_cases.md`, `architect/p1..p6`) | The merged test design of the lineage walk: cases, harness, the rules the decided text leaves undefined (p6) | unique, not yet in a live document: the TEST CASE CATALOGUE (C01-C62, A1-A16, pitfalls P1-P13). It belongs to the data engine document (lineage walk) or to `test_quality_register.md`. Not opened in full. Do not delete before the owner of those documents has taken it |
| `sources/lineage_unread_tables/WHAT_CHANGES.md` (39) | What changes when tables no plot reads become lines of the dialog (D-0451) | HOME.md section 8 ("A table no plot reads is a place", D-0451, D-0627, D-0675). Dialog is gone (D-0672) |

## 2. `whole_picture_2026-11/` (123 files)

All top-level pages carry the banner "HISTORICAL, see `home_audit_what_is_true_now.md`" and say that her words are in the ledger.

| File or Line(s) | Element | Disposition |
|---|---|---|
| `WHOLE_PICTURE.md` (282) | The one document of the model of HOME (actualised 2026-11-24) | replaced by `home_audit_what_is_true_now.md` and HOME.md (D-0605, D-1257). Its decided items: ledger D-0507 to D-0613. Ids and metadata rules: data engine / recipe format documents (`rules_data_analysis_recipe_structure.md` section 13, 14). Not read in full |
| `GOALS_REVIEW.md` (541) | The owner's goals and the path to them | HOME.md section 1 (goal D-0528). Detail: working record |
| `DESIGN_AGREED_AND_QUESTIONS.md` (212) | Points the two agents agreed; eight questions | working record; the questions were answered (ledger D-0551 to D-0613). Agreed points are recommendations, not decisions |
| `PATHS_AND_DERIVED_AGREED.md` (302) | What an independent path is, derived places, a parent reused in another graph | HOME.md section 8 point 5 and section 9 "Choosing" (D-0547, D-0549, D-0553, D-0555). The evidence runs: working record |
| `OVERLAP_AND_POPULATION.md` (256) and its copy in `sources/design_dialogue/` | The contract on ids and metadata, the data check, the declared population | belongs to data engine document (ids completion, D-0568, D-0572 to D-0599). HOME.md section 19 (id warning). The "declared population" pattern: not built; see ledger D-0568 |
| `RECIPES_FROM_THE_MODEL_AGREED.md` (360) | How to build recipes from the directed-graph model; `is_entity_id` rename | belongs to recipe format document (D-0562, D-0586, D-0633 to D-0637) |
| `RECIPE_PROPOSAL_refined.md` (1206) | Where tier 3, `from:` and results go; complete example files | belongs to recipe format document. Header says: not confirmed by the owner (D-0496). Working record |
| `CAUSE_AND_SOLUTIONS_ZEROS.md` (1198) | Why two tables stayed identical; solutions for entities with zero hits | ledger D-0563, D-0564 to D-0571; belongs to data engine document (completion of ids). Working record |
| `sources/design_dialogue/` (72) | Positions, rounds, run registers, applied tables of the two design agents | working record (evidence of the agreed points) |
| `sources/tables_as_results/` (21) | The study "tables as results" with answers and trials | ledger D-0451, D-0627 (tables no plot reads are places); HOME.md section 8. Working record |
| `sources/whole_picture/` (18: DECIDED_*, COLLECT_*, BUILT_*, REVIEW_*) | Collections of decided and built state of 2026-11-22 | working record (superseded by the ledger and `home_audit_what_is_true_now.md`) |
| `sources/tmp_2026-11-23/` (2) | Dry run report of the big move; scan of metadata joins | working record (the script `dry_run_big_move.py` is in `rules_toolchain.md`) |
| `sources/MAP.tsv`, `sources/README.md` | Map of copied files | working record |

## 3. `scratch_records_2026-11/` (568 files)

README says: records that an OPEN task still names; the rest is in `.claude/outdated/design/studies/scratch_records_2026-11/`. A folder here stays only while an open task names it. Disposition is by folder; "not opened" means by folder name and task only.

| Folder (under it) | Files | Element | Disposition |
|---|---|---|---|
| `README.md` | 1 | Index with the open task of each folder | working record |
| `architect/` | 13 | `.py` scripts (attrition demo, lineage scan, unknown keys, UML dump ...) | working record (scripts). `attrition_demo.py` is the evidence of `home_evidence/home_attrition_report_2026-11-12.md` |
| `controls_8f951761/` | 3 | Controls report and cache removal (JOIN-GROWTH-CAUTION-1, ST22-DUPLICATE-ROWS-1) | working record. Not opened |
| `coordinator/` | 32 | Coordinator reports: blueprint_verify (7), data_file_cut, data_import_check, data_import_questions, default_data (3), home_data_picker (2), ledger_words_check (2), panel_statistician_draft, permanent_documents, plot_rows_dropped, recipe_name_rule, remove_from_all_review (1) and review2 (1), report_by_group, uncertainty_catalogue, QUESTIONS_FOR_THE_STOP.md, STATE_2026-11-23_evening.md, progress_2026-11-25.md, briefs, whole_picture, load, lineage_open_questions (pointer) | working record, with these exceptions: `uncertainty_catalogue/TABLE_FOR_THE_OWNER.md` (228) is "unique, not yet in a live document": where the app cannot trace a column and why (open tasks AUDIT-UNCERTAINTY-CATALOGUE, AUDIT-LIMITS-DOCUMENTED, D-0460, D-0461); it should feed `current_limits.md`. `remove_from_all_review*` belong to HOME.md section 13 ("Remove from all the data", D-0498 to D-0501, D-0695): review reports, working record. `data_file_cut`, `data_import_check`, `data_import_questions`, `home_data_picker`, `default_data`: HOME.md section 3 and 16 (D-0426, D-0427, D-0965); working record. `report_by_group`, `recipe_name_rule`: belong to export document / recipe format document |
| `engine_keys/` | 42 | Reports of the engine-keys build (steps 0 to 4), rule sentences for Eve, proofs | belongs to data engine document (keys) and BLUEPRINT document; working record. Not opened |
| `panel/audit_log/` | 1 | `DESIGN_FOR_THE_OWNER.md` (155): the audit log design | ledger D-0673, D-0679, D-0683, D-0688, D-0689, D-0894. The decided design is HOME.md section 15 and the sessions document section 12. UNIQUE, not yet in a live document: the PROPOSAL of the size warning (a record over 1 MB notice, 10 MB strong; whole log over 10 MB and 50 MB; where each line shows; the 20-ids display in the readable view) and the three options for large id lists (a inline, b side file, c compare tables). HOME.md section 15 says its limits, words and place are open (D-0689) |
| `panel/audit_model/` | 27 | Runs of the owner's mental model on the ST22 recipe (scenarios_report, `out/s1..s16`), `orig/FOR_EVE_*` lists | ledger D-0194 to D-0203; evidence of the lineage rules. Working record. The numbers are in no live document |
| `panel/audit_rules/`, `panel/audit_docs/`, `panel/steps_position_help/`, `panel/dialog_preview/` | 1, 1, 1, 3 | Proposals of 2026-11-16 (rules of the audit; the sentence "the node you tick expresses the intent"; end-of-stage position and a help button in the dialog; checking other plots while the dialog is open) | audit_rules and dialog_preview: replaced (the dialog and the ticks are gone, D-0662, D-0672, D-0675). Position at the end of each tier: HOME.md section 8 (D-0146, D-0355). The intent sentence: HOME.md section 8 "Purpose" (D-0199, D-0200); the draft text for the user docs is not in `docs/` (see `docs_pages.md`). The help button in the audit dialog: D-0149 asks agents; no decision; "unique, not yet in a live document" (open: help beside the screen, see `panel/help_beside`). The proposed checker rule "an audit step in the middle of a list is refused" belongs to recipe format document |
| `panel/review_queue/` | 4 | `BEHAVIOUR.md` (71), `DESIGN_FOR_THE_OWNER.md` (49), `FEASIBILITY_recipe_switch.md` (65), `OLD_THINKING_IN_CODE.md` (68) | BEHAVIOUR.md: HOME.md section 8 to 12 (D-0662, D-0663, D-0669 to D-0672, D-0782). DESIGN_FOR_THE_OWNER.md: replaced in its flow (the file itself says so). OLD_THINKING_IN_CODE.md: working record (the old way is removed, D-0665, D-0672). FEASIBILITY_recipe_switch.md: unique, not yet in a live document: the feasibility of a switch of the recipe HOME reads (original or audit recipe), "clean idea, app not ready, medium to large, after the demo" (D-0690, D-0694); HOME.md section 25 lists the item with no facts |
| `panel/check_on_select/` | 1 | Impact of checking a recipe when it is selected (D-0184) | HOME.md section 3 (D-0184, D-0760, D-0768). Working record (measured times) |
| `panel/data_import_words/` | 1 | Data Import messages, old and proposed text | HOME.md section 16 (behaviour). The proposed sentences: working record (the built words are in code and PROVISIONAL) |
| `panel/help_beside/` | 10 | Help that stays open beside the screen (architect, developer, user, facts, runs, table) | "unique, not yet in a live document": the study for a HELP window that stays open beside HOME (open task HELP-BESIDE-THE-SCREEN-STUDY). HOME.md has no section on help. The task cites D-0404 but the ledger D-0404 is about the Gallery filter terms (see the report: no HOME help decision line found) |
| `panel/na_rule/` | 2 | NA rule probe and a pointer | HOME.md section 6 (missing values, D-0042, D-0043, ADR-103). Working record |
| `panel/session_import/`, `panel/sessions/`, `panel/uploaded_data_place/`, `panel/recipe_versions/` | 8, 2, 4, 9 | Session import builder and review reports; one recipe many datasets; where uploaded files are saved; recipe versions | belongs to sessions document (`session_register.md`). Not opened |
| `panel/deployment_io/`, `deployment_no_user/`, `deployment_standard/`, `write_test_at_start/`, `app_root/`, `one_python/`, `path_use_cases/` | 15, 9, 6, 2, 1, 4, 4 | Deployment read/write, no-user deployments, standard keys, write test, interpreter, paths | belongs to deployment / app features document (not HOME). Not opened |
| `panel/export_modes/`, `export_simplify/`, `export_value/` | 3, 8, 1 | Export modes, two ticks, export value findings | belongs to export document (`export_specification.md`); HOME.md section 18 (D-0288 to D-0301). Not opened |
| `panel/formula_d/`, `formula_night/`, `formula_safety/`, `recipe_arguments/`, `recipe_places/`, `key_types/`, `id_vs_key/`, `lookup_table/`, `name_fields/`, `label_trace/`, `wide_split/`, `author_manifest/`, `data_ids/` | 11, 2, 5, 7, 7, 4, 1, 2, 1, 6, 2, 1, 6 | Formulas, recipe arguments, places, key types, labels, ids reference tables | belongs to recipe format document (or data matching). Not opened |
| `panel/gallery_check/`, `gallery_study/`, `gallery_taxonomy/`, `gallery_verify/` | 4, 9, 7, 10 | Gallery studies | not HOME (GALLERY). Not opened |
| `panel/blueprint_gap/`, `blueprint_step4/`, `lab_step4/`, `test_lab_review/` | 8, 8, 14, 2 | BLUEPRINT and TEST_LAB steps | belongs to BLUEPRINT document / TEST_LAB document. Not opened |
| `panel/engines/`, `engine_boundary/`, `viz/`, `viz_rename/`, `test_speed/` | 10, 7, 6, 6, 1 | Engines, engine boundary, plot rename, test speed | belongs to data engine / plot engine document. Not opened |
| `panel/adr/`, `adr_history/` | 2, 110 | ADR history of decisions | not HOME (architecture decisions). Working record. Not opened |
| `panel/round7/` | 46 | Round 7 lists for Eve (categorical migration, filter pickers points, advice texts, original vs audit recipe, questions checked) | working record; `filter_pickers_points_for_eve.md` is HOME.md section 6 (D-0061, D-0774); `original_vs_audit_recipe.md` belongs to export document. Not opened in full |
| `panel/verification/`, `verify/`, `step_order/`, `records/`, `tables_as_results/`, `lineage_tests/` | 19, 1, 1, 1, 1, 1 | Verification runs; pointers | working record |
| `panel/` top files: `QUESTIONS_SORTED_2026-11-19.md`, `READINESS_for_demo_2026-11-18*.md` (2), `brief_*.md` (3), `proposals_for_eve.md`, `viz_plan_for_eve.md` | 8 | Questions and readiness lists of the 2026-11-14 to 2026-11-19 sessions | working record (questions are in the ledger or `FOR_EVE/QUESTIONS.md`) |
| `recipe_format/`, `recipe_review/`, `uml/` | 7, 4, 1 | Scripts and a facts page for the recipe format review and the UML keys | working record (scripts); `uml/keys_facts.md` belongs to export document (hash and key model) |

## 4. `demo_upload_study_2026-11/` (3 files)

| File | Element | Disposition |
|---|---|---|
| `WHAT_HAPPENS_TODAY.md` (143) | What happens when data is uploaded after the recipe, as of 1136ab1a | replaced: the file says it is outdated in part (ADR-107, D-0760 to D-0768). HOME.md section 3 and 16; sessions document. Working record |
| `PAIR_TABLE_IDS_OPTIONS.md` (94) | The ids of a pair table (cgMLST Hamming): options | ledger D-1063, D-0702 (a pair table declares no id key; takes no part in the completion). Belongs to data engine document (completion of ids). Working record |
| `upload_sessions_run.py` | Script of the study | working record (script) |

## 5. `full_join_follow/` (1 file)

| File | Element | Disposition |
|---|---|---|
| `study.md` (69) | Study of following a full join in the lineage walk (LINEAGE-FULL-JOIN-FOLLOW-1; D-0887, D-0897) | unique, not yet in a live document: the findings of the study of why a full join is not followed and the options. HOME.md section 9 lists only that "a study of following a full join" is decided and not built. The lineage walk document (data engine) should take the findings. Keep until the owner has decided (D-0897: a use-case study comes first) |

## 6. `status_2026-11/` (6 files)

| File | Element | Disposition |
|---|---|---|
| `WHAT_IS_TRUE_NOW_HOME_AUDIT.md` | First draft of `home_audit_what_is_true_now.md` | replaced by the page in `.claude/design/` (the file says so) and by HOME.md |
| `DEMO_BUILD_PLAN_2026-11-26.md` | Demo build plan, slices; "the hold is released" block | working record (plan). The slices are built (HOME.md sections 8 to 12) |
| `PLAN_TO_GOOD_ENOUGH_2026-11-27.md` | Plan to "good enough" with estimates | working record |
| `FOR_HER_RETURN.md`, `QUESTIONS_HOME_2026-11-26.md`, `QUESTIONS_GALLERY_2026-11-26.md` | Questions for the owner | retired 2026-11-28 (the file says so): the questions moved to `FOR_EVE/QUESTIONS.md`, answers are in the ledger. Working record |

## Items of these studies that are current HOME design and not in HOME.md

| Source | Element | Decided by | Target in HOME.md |
|---|---|---|---|
| `.claude/design/home_evidence/home_attrition_report_2026-11-12.md` (also `architect/attrition_demo.py` here) | Attrition per step (before and after, the missing values removed, derived not stored) and the count in the figure caption | D-0026 (DECIDED, taken by EVE; "figure caption count on"). Built: no code found (`grep attrition app libs` returns nothing) | MISSING in HOME.md: a short "Attrition and the figure caption" paragraph in section 14 or 11, with "decided, not built" |
| `panel/audit_log/DESIGN_FOR_THE_OWNER.md` last third | The audit log size warning proposal (numbers, where it shows, the readable view shows 20 ids per place) | none (D-0689 says the limits are open) | Already named as open in section 15; the proposal itself is unique and may be added there as "proposal, not decided" |
