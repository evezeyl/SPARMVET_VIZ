# Panel round 1: architect + developer (Opus), 2026-12-10

Flags first (verified):
1. The Claude chat cannot work today: CLI adapter sends `--system` (libs/blueprint_arch/src/blueprint_arch/agent_adapter.py:274-279); installed `claude` refuses it ("unknown option '--system'", run). No tool limit passed (--tools/--allowedTools absent): the CLI can read, write, run (B22).
2. The Test Lab scaffold makes recipes the app cannot open: DataAnalysisRecipeScaffolder on two TSVs, loaded -> "missing the required 'analysis_groups:' block". rules_test_lab.md prohibition 4 forbids analysis_groups: the rule contradicts a loadable scaffold.
3. Three scaffolders: test_lab/scaffolder.py (UI), test_lab/bootstrapper.py (tests only), assets/scripts/create_data_analysis_recipe.py. Only the script runs check_recipe before writing and sets no silent key.
4. Undo: _undo (blueprint_handlers.py:381) never called, covers one component's steps only.
5. Comments on save: ruamel not installed; depends on OPEN O10 (D-0174, D-0495).
6. Option D reconsiders decisions: drops D-1105's in-app preview, Claude panel, undo, and D-0885's "rebuilt as a whole".

1. Recommendation (MINE): D's tools now, then C built on B's core, then B. One codebase, old code retired at the cut-over.
All of A, B, C need one draft model with no Shiny: the resolved recipe plus which file each part lives in, a list of edits, undo. Reusable without a browser: check_recipe (recipe_check.py:1439, profile build), lineage_of (lineage_data.py:225), declared_plan_book, run_opening (opening_build.py:226). Preview = the same build HOME uses, in BLUEPRINT's own folder per session (trial-folder pattern of audit_trial.py:8-12; fixes B6). Form, YAML text and Claude all produce edits to that one draft: one store, one path for check and undo.

2.
| Option | Pro | Con | Evidence |
|---|---|---|---|
| A repair | visible soonest | ~5,300 lines tied to Shiny, state in reactive values (ADR-045), a second lineage (TubeMap) that can disagree with HOME's, half-fix risk | wrangle_studio.py:26 (39 reactive.), blueprint_handlers.py (76 decorators) |
| B rebuild on HOME | one graph, checker, build; matches D-0031, D-0885, D-1104 (b) | nothing usable for long | recipe_graph.py:643, lineage_view.py:330 |
| C file-centred | usable early; text edits keep comments without ruamel | form + YAML = two stores unless both edit one draft | O10 |
| D defer | cheapest; checked script exists | fails D-1105; renewal may redo | create_data_analysis_recipe.py:3-30 |

TEST_LAB: make the script the one scaffold (move into a library, offer as "New recipe from data files" in BLUEPRINT), retire the two Test Lab scaffolders; keep the cleaning tools in TEST_LAB (D-0596); defer the rest. Reconsiders ADR-084, developer_workflow.md, rules_test_lab.md rule 4 (all CONFIRM, not ledger decisions).
Claude: one adapter protocol (ADR-076); CLI with no or read-only tools, --system-prompt; API key only from ANTHROPIC_API_KEY, never in a recipe, session or export; Claude only proposes; edits reach the draft only on Apply (ADR-076 invariant).
Tests without a browser: save with no edit is byte-identical; a comment survives an edit; undo gives the same bytes; a preview changes no byte of HOME's store; adapter tested against a fake `claude` (would have caught bug 1). Not caught by tests: whether a recipe is good science; a new CLI version changing flags (probe --help at start); comment placement after structural edits.

3. Build order: S0 (parallel with S1) the one scaffold, fix the rule contradiction, recipe-maker docs and templates; S1 draft core (edits, undo, check, lineage); S2 save as a dated copy in the user's own place, never over HOME's recipes, comments kept (D-0393, D-0394, D-0847); S3 (parallel with S5) preview service; S4 the C screen (centre editor and preview, foldable side panels); S5 Claude adapters; S6 HOME lineage map to choose places, forms from ui_schema per action; S7 retire wrangle_studio, handlers, TubeMap, with tombstones.

4. OPEN for Eve: with the API, data rows may leave the machine: allowed, and must the user see the exact context sent?; is the YAML text or the draft model the store (O10)?; what is "alternative (b)" for the lineage (no source found)?; move the scaffold into BLUEPRINT (changes ADR-084)?; should BLUEPRINT wait for the renewal decision (WORKBENCH PLAN.md:147)?
