# Decision panel: TEST_LAB adaptation study (round 1, 2026-12-10)

Repository: the repository root (branch dev). Read only. Scratch checks only under tmpAI/panel/testlab_study/scratch/ (run Python with ./.venv/bin/python). Never read a file named tmp.md, never read .claude/outdated/ as current. Process: this panel on Opus, then a review on Sonnet (D-1132).

## The question

TEST_LAB comes after BLUEPRINT (D-1133); Eve asked to start its study in parallel with the BLUEPRINT design. How should TEST_LAB be adapted so that its tools serve the recipe maker before BLUEPRINT, give BLUEPRINT good starting material, and never break HOME? TEST_LAB is a developer toolbox, stateless (ADR-084, .claude/rules/rules_test_lab.md), with tools: ID reconciliation, recipe scaffold (bootstrapper/scaffolder), synthetic data (AquaSynthesizer), anonymisation, reformatting, Excel extraction. Goal: recipes as good as possible, easy for the user, little overhead for Eve. Science transparent and reproducible; inform the user of pitfalls, never choose silently for them (.claude/workflows/agent_principles.md).

## Facts to start from (cite file:line)

- The scout's page: tmpAI/panel/testlab_study/00_scout_decided_state.md (DECIDED 40, CONFIRM 18, OPEN 15, MINE 3; broken items: the scaffold writes `analysis_groups: {}` which the loader refuses; a numeric-looking id `001` is typed Int64 and refused by E03; types from the first 100 rows crash on a late text value; CSV read as TSV; absolute example-data paths from the upload temp folder; silent default join key `sample_id`; D-0707 LAB cleaning with counts not built; D-0923 unique-id check not built; three scaffolders that disagree; the rule file is stale against the code).
- The BLUEPRINT design (study round 2, revision 4): tmpAI/panel/blueprint_testlab_study/round2/design.md. Decided there: BLUEPRINT reuses the recipe spec and shared libraries, never imports HOME (D-1136); a shared build package `app/shared/` for HOME and BLUEPRINT (D-1137); edits change only the edited lines, comments kept (D-1139); the spec describes the forms, the checker is the only judge of where a step goes (D-1140); hand-over to HOME is a manual export (D-1134). Its export layout: design.md section 6.2.
- The writer of recipes: libs/utils/src/utils/recipe_factory.py; the spec libs/utils/src/utils/recipe_spec.yaml; the checker libs/utils/src/utils/recipe_check.py; the example-data file `<id>.data.yaml`, no data path in a recipe (D-0967, D-1022).
- Code: libs/test_lab/, libs/id_reconciliation/, app/modules/test_lab_studio.py, app/handlers/test_lab_handlers.py, scripts/create_data_analysis_recipe.py.

## Options to judge (you may add one, say why)

- A. Repair in place: fix the broken items, keep the six tools, make the scaffold write through recipe_factory and pass the checker.
- B. Split: the scaffold moves into BLUEPRINT ("new recipe from data files", the one scaffolder); TEST_LAB keeps the data tools (ID reconciliation, cleaning with counts D-0707, anonymisation, reformatting, Excel, synthetic data) and hands their output to BLUEPRINT and HOME as files.
- C. Minimal now: only what blocks a recipe maker (a loadable scaffold, correct types of ids, relative example-data paths, asked join key), the rest deferred to the renewal (VIZAPP_RENEWAL/WORKBENCH).
- D. Defer TEST_LAB entirely to the renewal; recipe makers use scripts/create_data_analysis_recipe.py and the checker.
Also: the hand-over TEST_LAB -> BLUEPRINT/HOME (format and folder layout), which scaffolder survives, what is tested how (tests that can fail), and which pieces are shared with BLUEPRINT (no peer imports, Clear Lines rules in .claude/rules/rules_runtime_environment.md section 4).

## What to answer

Write your answer to tmpAI/panel/testlab_study/<your viewpoint>.md, one round. Aim at 250 words; up to 600 if the layout or the order of work needs it (no padding). Give:
1. Recommendation (one option, or a combination with the order), and why.
2. Table: option | pro | con | evidence (file:line or source).
3. Anything that reconsiders a DECIDED point, changes a result silently, or hides a step from the user: flag it first (do not reject an option only because it reopens a decided point; flag it and judge on merit).
4. What must be decided by Eve (OPEN), as short questions with your recommendation.
Do not read the other viewpoints' answers.
