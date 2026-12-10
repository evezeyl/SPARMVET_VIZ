# BLUEPRINT study, round 2: the design of the editor (2026-12-10)

Repository: the repository root (dev). Read only, except your own output file. Scratch only under tmpAI/panel/blueprint_testlab_study/round2/ or ~/.cache/sparmvet_scratch/ (never /tmp, it is RAM). Never read a file named tmp.md; .claude/outdated/ is history only.

## Fixed requirements (DECIDED by Eve; read the ledger lines: .claude/knowledge/decision_ledger.md)

- D-1133: BLUEPRINT builds recipes for HOME; each step is set at its correct place (the tier of a table or of a plot; tier 3 allowed, D-0063). Reuse HOME's CODE (checker, build, map of the data, place model) as much as possible, NEVER HOME's STATE (what HOME has open). HOME's rules never block the building: BLUEPRINT reports errors and the user keeps building (D-0009, D-0079). TEST_LAB comes after BLUEPRINT (out of scope here).
- D-1134: BLUEPRINT exports a recipe that works in HOME and cannot break HOME; the user moves the file by hand into the folder HOME reads. No in-app copy into HOME's recipes.
- D-1135: BLUEPRINT is driven by the recipe specification: forms come from libs/utils/src/utils/recipe_spec.yaml and the registries of actions and plot components (their ui_schema, ADR-075), checks from recipe_check.py, writing by the one writer recipe_factory.py; BLUEPRINT adds no rule of its own; the user can fill every field the spec defines (info card, comment fields of every element and step, input fields, sources, completion, joins, groups, plots, layers, plot_defaults, entity, ...), not only places and steps.
- D-1105 (read the full line): add and choose places, preview tables and plots, actions with parameters, undo, every element and component category, foldable side panels to choose the part worked on, the centre for what must be seen large (tables, plots, the Claude panel), import and export of a recipe and of a session, Claude through BOTH the API and the CLI in a central foldable panel.
- D-0847, D-0885: BLUEPRINT's recipes are separate from HOME's; BLUEPRINT has its own read-write place and its own sessions (details OPEN). D-0174, D-0495: a save keeps the comments of a hand-written file and never overwrites silently. D-1132: this study runs on Opus and is reviewed on Sonnet.
- Built now on shared pieces (libs/utils), not waiting for the renewal rewrite (Eve 2026-12-10; read ../VIZAPP_RENEWAL/WORKBENCH/PLAN.md around line 147 and its study V section 14 and say how the design fits it, so that the rewrite can keep the core).

## Round 1 (read): tmpAI/panel/blueprint_testlab_study/ 00_scout_decided_state.md, scientist.md, architect.md, user.md, review_sonnet.md (12 claims checked; open questions in its section 4).
Verified defects to fix first: WrangleStudio.apply_logic swallows failing steps (preview differs from HOME); the CLI adapter passes `--system` (refused) and no tool limit; the TEST_LAB scaffold (out of scope now, but BLUEPRINT must not depend on it).

## What to write

One design document: tmpAI/panel/blueprint_testlab_study/round2/design.md. As long as needed, no padding (D-0160). Sections:
1. The core without Shiny: the draft (what it is, the one store: recipe dict as the spec describes it vs text; how comments of a hand-written file survive, with the options and your recommendation, D-0174; check whether ruamel.yaml or another comment-keeping approach is needed and what it costs), the edit list and undo, where it lives (libs/utils or a new lib; Clear Lines rules: .claude/rules/rules_runtime_environment.md section 4).
2. Generated forms: how recipe_spec.yaml and the registries become forms, element by element (list every element of recipe_spec.yaml and say which form it gets); what is missing in recipe_spec.yaml or ui_schema for that (machine-readable types, allowed values, descriptions), so that BLUEPRINT adds no rule of its own; a test that fails when an element or a registered action/component has no form.
3. Places and steps: how the user chooses a table or plot and a tier and adds a step there; reuse of HOME's place model and map of the data (lineage_data, lineage_view, recipe_graph) without HOME's state; tier 3.
4. Preview of a half-built recipe: each table and plot previewed as far as its steps run, the error shown at the step that fails, using the same build as HOME (one executor; retire apply_logic); its own folder per BLUEPRINT session (trial-folder pattern); example data: how BLUEPRINT gets data files for the preview (the example-data file <id>.data.yaml, D-1022, W5; uploads).
5. Checks: the checker as information (profiles; HOME's gate reason shown, never blocking); the set check (plot ids: D-0771 allows repeats across recipes).
6. Save, export, import: BLUEPRINT's own place and sessions (D-0885, propose details as OPEN questions); export of a recipe for HOME (D-1134) including its example-data file if any; import of a recipe and of a session (D-1105); never overwrite silently (D-0495).
7. Claude panel: one adapter protocol (ADR-076), CLI (correct flags from `claude --help`; tool limit) and API (key only from the environment; which SDK; what context is sent; the user sees it); Claude proposes edits to the draft, shown as a diff, applied only on the user's click, checked like any edit; tests with a fake CLI and a fake API.
8. Layout: the screen, side panels foldable, centre for tables, plots and Claude; a picture in text; the words on screen for the key moments (plain, no jargon).
9. Retiring the old code: what goes (wrangle_studio, the TubeMap, handlers), tombstones, what stays.
10. Slices: an ordered list of build slices, each usable or testable on its own, with its tests (tests that can fail), its rough size, its model tag ([sonnet/medium] etc., CLAUDE.md section 2), and what can run in parallel.
11. OPEN questions for Eve, as few as possible, each with options and your recommendation.
Tag each statement: DECIDED (D-number), MINE (your proposal), or OPEN. Flag first anything that reconsiders a decided point.

Final message: at most 15 lines: the core choice, the store and comment method, the slice list (one line each), the OPEN questions.
