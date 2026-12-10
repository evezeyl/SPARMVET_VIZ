# Decision panel: BLUEPRINT-TESTLAB-STUDY-1 (round 1, 2026-12-10)

Repository: the repository root (branch dev). Read only. Scratch checks only under tmpAI/panel/blueprint_testlab_study/. Never read a file named tmp.md, never read .claude/outdated/ as current.

## The question (Eve, D-1104, D-1105; ledger .claude/knowledge/decision_ledger.md lines of D-1104 and D-1105)

How should BLUEPRINT be refactored, then TEST_LAB, so that both can already be used and tested before a refactored version exists? Goal: making recipes (data analysis recipes, format 1) as good as possible, easy for the user, as little overhead for Eve as possible. Agents are not spared; Eve's time is.

What BLUEPRINT must let the user do (D-1105, read the full line): add and choose places (tables and plots), preview tables and plots, add actions with their parameters, undo a mistake, add every element the recipe specification asks for (info, input schemas, the rest of the format), every category of recipe component; Claude via the API and the CLI in a central foldable panel; the current BLUEPRINT is not adapted to the current recipe spec. D-1104: the BLUEPRINT lineage may be written as HOME's alternative (b).

## Facts to start from (read these; cite file:line)

- The scout's page: tmpAI/panel/blueprint_testlab_study/00_scout_decided_state.md (sections 0-7: DECIDED 49, CONFIRM 16, OPEN 15, SUPERSEDED 7; what is built and out of date; defects; HOME pieces that could be reused; reusable material in ../VIZAPP_RENEWAL/WORKBENCH). Records were aligned since (commit 3bd46c2b): D-0771 (plot ids may repeat across recipes), D-0063 (BLUEPRINT may author tier 3), D-0896 (spaces deferred until now).
- The recipe format: .claude/design/recipe_format_spec.md; the checker libs/.../recipe_check.py (find it); HOME's lineage view and data function (libs/utils/src/utils/lineage_data.py, app/modules/lineage_view.py), place model (app/modules/audit_places.py, recipe_graph), Try engine (app/modules/audit_trial.py), opening build (app/modules/opening_build.py).
- Current BLUEPRINT: app/handlers/blueprint_handlers.py, app/modules/wrangle_studio.py, libs/blueprint_arch/. TEST_LAB: app/handlers/test_lab_handlers.py, libs/test_lab/, libs/id_reconciliation/; rules .claude/rules/rules_test_lab.md.

## Options to judge (you may add one, say why)

BLUEPRINT:
- A. Repair in place: adapt the current BLUEPRINT (WrangleStudio, blueprint_handlers) to format 1 and to D-1105.
- B. Rebuild BLUEPRINT on HOME's pieces (recipe graph, lineage view as the map, places, the Try engine for previews, the recipe checker), retiring the old code; BLUEPRINT's lineage as HOME's alternative (b).
- C. A usable step first: a recipe editor centred on the recipe file (form plus YAML with live check, preview of tables and plots through the same build HOME uses, undo, the Claude panel), then grow into B.
- D. Keep BLUEPRINT deferred to the renewal rewrite (VIZAPP_RENEWAL); for now give recipe makers documentation, templates and the checker only.
TEST_LAB: keep the six tools and adapt them to format 1 / fold the scaffold into BLUEPRINT / defer.
Also: where the Claude panel's calls go (API key, CLI), and what is tested how (tests that can fail).

## What to answer

Answer as your viewpoint, one round. Aim at 250 words; up to 600 if the layout or the order of work needs it (no padding; Eve's rule D-0160 allows it). Give:
1. Recommendation (one option, or a combination with the order), and why.
2. Table: option | pro | con | evidence (file:line or source).
3. Anything that reconsiders a DECIDED point, changes a result silently, or hides a step from the user: flag it first.
4. What must be decided by Eve (OPEN), as short questions.
Do not read the other viewpoints' answers.
