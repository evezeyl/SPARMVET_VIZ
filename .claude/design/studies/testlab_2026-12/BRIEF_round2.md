# Decision panel: TEST_LAB functions (round 2, 2026-12-10)

Repository: the repository root (branch dev). Read only. Scratch checks only under tmpAI/panel/testlab_study/scratch/round2/ (run Python with ./.venv/bin/python; no big files in /tmp, it is RAM). Never read a file named tmp.md, never read .claude/outdated/ as current. USER_DIRECTORY is read only and nothing from it goes into a report. Process: panel on Opus, review on Sonnet (D-1132).

## Eve's decision (D-1147, ledger .claude/knowledge/decision_ledger.md; read the line)

TEST_LAB is a set of tools that help the user prepare data for HOME and make, for example, templates. Order: (1) review the functions that were intended: keep, add or modify; (2) adjust the scripts to the current specifications (with or without help to make recipes), reviewing how TEST_LAB helps the user prepare data for HOME and what to improve; (3) then the earlier questions are proposed again. Bug fixes must be done. The dummy-data scripts must give the same set of samples across files unless the deliberate-error options are used. Id matching is to be made homogeneous and may work on a SET of files, with checks: are all ids written the same way, does each file hold the same ids and the same number of ids, are fields homogeneous or is the same thing written in different ways.

Also decided: BLUEPRINT builds recipes (design: tmpAI/panel/blueprint_testlab_study/round2/design.md, revision 5); BLUEPRINT reuses the recipe spec and shared libraries, never HOME (D-1136); one recipe writer (libs/utils/src/utils/recipe_factory.py); Clear Lines library rules (.claude/rules/rules_runtime_environment.md section 4); TEST_LAB is stateless and gated by `test_lab_enabled` (ADR-084, .claude/rules/rules_test_lab.md, which is stale against the code).

## Facts to start from (cite file:line)

- tmpAI/panel/testlab_study/01_function_inventory.md: the inventory (21 tools and scripts, 8 planned and not built, 16 HOME input requirements, 11 gaps, 11 facts, runs). Read it first.
- Round 1 of this study in the same folder: 00_scout_decided_state.md, scientist.md, architect.md, user.md, review_sonnet.md (the defects confirmed by runs: the global id step, guessed pairs at 0.7, the scaffold that does not load, ids like 001 refused, the crash on a late text value, /tmp paths, silent inner join).

## What to answer

Write your answer to tmpAI/panel/testlab_study/round2/<your viewpoint>.md. One round. Up to 700 words (no padding). Give:
1. The FUNCTION SET of TEST_LAB you recommend: a table, one row per function: function | for which data-preparation problem of the user (and which HOME requirement it serves) | keep / modify / add / retire / move to BLUEPRINT | what changes | evidence. Cover every row of the inventory and every gap.
2. The id checks on a set of files (D-1147): what they report, in what words, and what the user does next; what is a check (information) and what, if anything, writes a change (and how it stays visible and reproducible).
3. The dummy data: what it must guarantee (same sample set across files, seed shown and saved, deliberate errors that are realistic and listed), and which generators survive (AquaSynthesizer, generate_demo_data.py, gallery_synthetic_data.py, others).
4. The order of work: bug fixes first (decided), then the rest, as slices with tags [model/effort]; what can run beside the BLUEPRINT build plan (design.md section 12).
5. Anything that reconsiders a DECIDED point, changes a result silently, or hides a step from the user: flag it first (judge on merit; do not reject an option only because it reopens a decision).
6. The questions for Eve, short, each with your recommendation, ordered by what blocks most (these replace the old items 91 to 96).
Do not read the other viewpoints' answers.
