# Review of the Opus panel, BLUEPRINT-TESTLAB-STUDY-1 (Sonnet, 2026-12-10, D-1132)

Read and ran; no repository file edited. Scratch under ~/.cache/sparmvet_scratch/panel_review/ (deleted).

## 1. Claims checked

| # | Claim (who) | Result | Evidence |
|---|---|---|---|
| a | apply_logic swallows failing steps, skips unknown actions, differs from HOME (scientist) | VERIFIED (code and rerun) | wrangle_studio.py:2325-2337 (`except Exception: print`, `if func:`). Rerun of scientist/preview_vs_build.py: column typo and old name `filter` -> preview 5 rows unfiltered, HOME build raises TransformationError; valid step -> both 3 rows |
| b | CLI adapter sends `--system`, no tool limit (architect) | VERIFIED | agent_adapter.py:274-279; `claude --system x -p hi` -> "error: unknown option '--system'"; help lists `--system-prompt`, `--append-system-prompt`, `--tools`, `--allowedTools`; none passed in the adapter. Note: only the FIRST turn uses --system; later turns use --continue |
| c1 | TEST_LAB scaffold output fails to load (architect) | VERIFIED, wording corrected | Scaffolder writes `analysis_groups: {}` (scaffolder.py:224). config_loader.py:193 treats an empty block as "missing the required 'analysis_groups:' block"; validate_data_analysis_recipe gives E03 (Int64 id, twice) and T09 (profile run needs one group with one plot). It is "empty block", not absent |
| c2 | bootstrapper types `001` as Int64 entity id (scientist) | VERIFIED | Run on a.tsv with `001`,`002`: sample_id type Int64, is_entity_id true (bootstrapper.py:55-56, 90); E03 refuses it (D-0225). The scaffolder, not only the bootstrapper, does it |
| c3 | text beyond row 100 of a number-looking column crashes the scaffold (scientist) | VERIFIED | 200 integer rows then `novel`: exception "The current offset in the file is 1585 bytes... increasing infer_schema_length". Two-row case does not crash (it infers String) |
| d | `_undo` never called (both) | VERIFIED | grep over app and libs: only the def at blueprint_handlers.py:381; no button, no call. The undo_stack is saved in the draft (:372, :1013) |
| e | Validate counts a check that could not run as "no problems" (scientist, "read, not run") | WRONG (overstated) | :2865 sets the list to [] but also sets `recipe_rule_check_failed = True` (:2867), used in the pass test (:2894, :2915). A failed check makes Validate fail, plus a notification. The real defect (HOME's run profile used for a draft, user.md/scout) is separate and not re-run by me |
| f | three scaffolders (architect) | VERIFIED | libs/test_lab/scaffolder.py, libs/test_lab/bootstrapper.py (the scaffolder wraps it; the UI uses the scaffolder), assets/scripts/create_data_analysis_recipe.py (calls `check_recipe` at :223; the other two do not). "Bootstrapper tests only" is loose: the scaffolder uses it. Only the script checks |
| g | ruamel not installed, not locked (architect) | VERIFIED | `import ruamel.yaml` fails in .venv; no match in uv.lock or pyproject files |
| h | reusable pieces run on an in-memory recipe without Shiny (architect) | VERIFIED for check_recipe and lineage_of (run: Gallery recipe dict, profile "build" -> 1 problem T05; `lineage_of(dict)` -> Lineage). No shiny import in orchestrator, opening_build, audit_trial. run_opening and the trial need a DataOrchestrator (recipes dir, session copy opener, intake dir): NOT RUN, so "no browser" is read, not shown |
| i | "~5,300 lines, 39 reactive., 76 decorators" (architect) | VERIFIED (5,295 lines; 39; 75 by my pattern) | wc and grep |
| j | WORKBENCH PLAN.md:147 O1(c) | VERIFIED | PLAN.md:147 |
| k | rules_test_lab.md rule 4 forbids analysis_groups (architect) | NOT CHECKED in the file text; the rules file in context says "NEVER generate analysis_groups" (Absolute Prohibition 4): consistent |
| l | scout items B6, B15, B22 and Save overwrite (user) | NOT CHECKED (scout-sourced; the user viewpoint says it did not run anything) |

Score: 9 verified, 1 wrong (e), 2 not checked/partly (h partly run, l). What my checks cannot see: Shiny behaviour in the browser, the real CLI against a model, run_opening on a draft.

## 2. Comparison

| Point | Scientist | Architect | User | Better evidence |
|---|---|---|---|---|
| Option | C on HOME's executor, grow to B | D now (script + docs), then C on B's core, then B | C first, with B's map already in step 1 | All three drop A. Agreement: A out, one executor, Claude only proposes |
| Order of tools | Preview first (flag 1) | S0 scaffold/docs/templates first, in parallel with draft core | the first recipe walk-through (new recipe, upload, map, form) | Architect has the only dated slice plan; user has the best first-use path |
| What is "the store" | the recipe file; undo = file history | one draft model (resolved recipe + file of each part, edits, undo); text, form, Claude produce edits | not discussed (file) | Open (O10). Architect's draft model is stronger for undo and Claude diffs, but it is new code; the file-store is cheaper and keeps comments without ruamel only if every edit is a text patch. Not settled by evidence |
| Scaffold | defer tools; fold scaffold in only after each guessed type/key is shown and confirmed | one scaffold = the script (move to a library), in BLUEPRINT; retire two; keep cleaning tools in TEST_LAB | into BLUEPRINT, key asked, not guessed; others deferred | Architect: the script already runs check_recipe. Scientist and user: confirmation of guessed types/key. Combine |
| Claude | proposals as undoable diffs, same checker; CLI tools restricted | adapter protocol, `--system-prompt`, no/read-only tools; key from ANTHROPIC_API_KEY only; probe `--help` at start | words shown to the user; asks what Claude sees | Architect found the broken flag (verified). Nobody checked the API adapter (my grep: no environ/API-key line in agent_adapter.py, only the CLI class and Disabled; the API adapter may be elsewhere: NOT CHECKED) |
| Preview | rows and NaN/null counts before and after each step | same build as HOME in BLUEPRINT's own folder, fixes B6 | words "20 of 412 rows", join losses in plain words | Scientist (verified divergence) and user (words) complement; architect gives the mechanism |
| Save | not detailed | dated copy in the user's own place, comments kept | always a new dated file | Agree; D-0393 allows replacing in the user's own place (typo), so "always new" is stricter than decided |
| Disagreement most costly | D vs C-first: architect's D-first reconsiders D-1105 (it says so) | | | see 5 |

## 3. Against the decisions, and what is missing

Reconsiders or touches decided points:
- Architect option D now: delays D-1105 preview, undo, Claude panel. The architect flags it itself; its S0 is not D alone but parallel to S1 (draft core), so the real order is "S0 and S1 together". Acceptable if stated that way.
- Retiring TubeMap and wrangle_studio (S7): D-0885 says "rebuilt as a whole" and D-0031 says "Blueprint navigator rebuilt on the recipe graph": supported, not reconsidered. D-1104 "(b)" is not found by anyone (the one hit of my grep is in an unrelated data_ids panel file); the architect asks Eve, correct.
- Moving the scaffold into BLUEPRINT touches ADR-084, rules_test_lab.md rule 4 and D-0596 only if the cleaning tools leave TEST_LAB; the architect keeps them. Not a ledger conflict.
- User: "Save always writes a new dated file" is stricter than D-0393 point 2 and D-0394 (overwrite control allowed in the user's own directory). Not a reversal, but it removes an allowed feature without saying so.
- Silent change of results: none proposed. The scientist's flag (preview differs from HOME) is the main existing silent one.
- D-0063 (BLUEPRINT may author tier 3), D-0847 (separate recipes from HOME): all three respect D-0847 (own place); none builds tier-3 authoring explicitly.

D-1105 item by item:
| Item | Covered? |
|---|---|
| add and choose places (tables, plots) | architect S6 (HOME lineage map), user (map on the left). Scientist: only through B |
| preview tables and plots | all three (architect S3, user, scientist) |
| actions with parameters | architect S6 (forms from ui_schema); user "a form adds a step"; scientist implicit |
| undo | all (file history / draft undo / visible Undo) |
| every element the spec asks for (info, input schemas, rest of format) | WEAK: nobody lists elements (info, completion block, plot_defaults, labels, joins, additional_datasets, tier3...). User: "name, description, which column is the id" only |
| every category of component | WEAK: no answer names the categories (actions polars_/modif_/step_, plot components plotnine_/modif_/step_, themes, palettes, engines, labels) |
| Claude via API and CLI, central foldable panel | architect (adapters), user (foldable), scientist (guards); API adapter not examined by anyone |
| layout: foldable side panels, centre large | user and architect S4; scientist silent |
| import/export of recipe and session | MISSING in all three |
| current BLUEPRINT not adapted to the spec | scientist, architect (verified), user (scout) |

Missed by all three:
- Export/import of recipe and of a session (D-1105 explicit) and how BLUEPRINT's own place relates to sessions (D-0885 point 4: BLUEPRINT sessions differ, perhaps a subfolder).
- Example-data file `<id>.data.yaml` (D-1022, W5: a recipe names no data file): the preview needs data; only the user viewpoint mentions it. A new recipe from data files must write that listing; the script does so? NOT CHECKED. The scaffolder wrote rv.data.yaml in my run, the script's behaviour not checked.
- GALLERY submission: recipes made in BLUEPRINT may become Gallery examples (the gallery profile, info keys GP08, contact, source_url); no answer says whether BLUEPRINT checks the `gallery` profile.
- Audit copy and `info.audit_of`, recipe set check (X5: ids unique across recipes, D-0771 now allows repeated plot ids): BLUEPRINT's own folder must still pass check_recipe_set or be out of the set.
- Engines (D-0238 to D-0240, `data_engine`, `plot_engine`): a new recipe maker must choose them; the check gives T04 "data_engine is required" for a bare draft.
- Windows paths and the name budget (D-1115/1117, `utils.path_length`): a draft named by the user can exceed it; the check covers structure, but the BLUEPRINT folder path is not discussed.
- Renewal fit: WORKBENCH PLAN.md O1(c) (BLUEPRINT as layers outside or inside the app, study V section 14, `curator_vscode` proof of concept in Q81, `recipe_model`) was read by the architect only as a line; nobody read study V section 14 or tested whether a draft model built now would be thrown away by the rewrite. This matters most for the architect's S1 (draft core) and for option D.
- Session plumbing for BLUEPRINT's preview folder, cleanup at start (the trial folder pattern has `clean_trials`).
- Tests: only the architect lists tests; none says how the Claude panel is tested with the real CLI flags beyond a fake `claude`. Also no test that the preview and HOME's build agree on the messy fixtures exists yet (scientist proposes it).

## 4. Open questions, deduplicated (plain words)

1. Is the YAML text or a draft model the one store of a recipe being built? (O10; architect, scientist). Options: text with text patches, keep comments, no new library; draft model with edits and undo, new code; ruamel (new library, D-0174 says a new library needs Eve's yes).
2. May a recipe with errors be saved? (O4; user). Options: refuse, save with the problems listed, save only into the draft place.
3. Does a check that cannot run block Save? (scientist). Options: yes / warn.
4. Does Claude see only column names or also data rows? With the API, rows leave the machine: allowed? Must the user see the exact context sent? (user, architect).
5. Does the recipe record which edits came from Claude? (scientist). Options: no / a comment line / audit-style record.
6. What is "alternative (b)" for BLUEPRINT's lineage? (architect; I could not find it either). Options: Eve names the file or the picture; the study drops the wording.
7. Move the scaffold into BLUEPRINT ("New recipe from my data files"), retire the two Test Lab scaffolders? This changes ADR-084 (architect, user). Options: yes / keep in TEST_LAB and fix / defer.
8. Must every guessed type and key of a scaffold be confirmed one by one, and is the key asked and never guessed? (scientist, user). The sample-id rule D-0225 already says string or Categorical.
9. Show rows and NaN/null counts before and after each preview step? (scientist).
10. Where are BLUEPRINT's own recipes kept, and who may overwrite there (O11; user; D-0393, D-0394)? Options: a folder in the user's data folder, overwrite allowed there; always dated copies.
11. Should BLUEPRINT wait for the renewal decision on O1 (PLAN.md:147)? (architect). Options: build now on libs/utils pieces that the rewrite can keep; wait; build C and treat it as a throw-away.
12. The words that encourage declaring the sample key (O5; user).
(Not raised by anyone, add: import/export of a recipe and a session; Gallery submission; the example-data file; the first screen words.)

## 5. My verdict

Evidence supports: C on HOME's executor and checker, built from the first day on a store that is not Shiny state, with the scaffold fixed and folded in later. In order:
1. Immediate, cheap and safe whatever Eve chooses (they are bugs, not choices): fix the CLI adapter (`--system-prompt`, `--tools` restriction, probe `--help`), stop preview from swallowing step errors (use HOME's build or show the error), fix the scaffold (non-empty `analysis_groups`, id as String, whole-file type inference, no silent `sample_id` key). Architect's S0 and scientist's flags agree.
2. A draft core with no Shiny (check, lineage, edits, undo, preview via the HOME build in BLUEPRINT's own folder): the architect's S1/S3. Choose its store with the debate (question 1).
3. The C screen with HOME's map in step 1 (user's point), then retire wrangle_studio and TubeMap (S7) with tombstones.
4. Option A and option D alone are out: A keeps a second executor (verified), D fails D-1105.

Main risk: building the draft core and screen in the current Shiny app and then having the renewal rewrite redo them (PLAN.md O1(c), study V section 14 not read by any panelist). Second risk: the spec coverage ("every element", "every component category") is not scoped by any answer, so "usable early" may mean a recipe maker cannot yet author most of the format.

A debate round should settle only the two costly-to-reverse points: (1) what the store is (text vs draft model; ruamel yes or no), and (2) whether this is built in the current app or as a layer that survives the renewal (O1(c)), with an agent reading study V section 14 first. The order of S0 versus S1 is cheap to change and need not be debated.
