# Checklist: `.claude/rules/rules_data_analysis_recipe_structure.md (385 lines), engine parts only`

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes (engine parts)**

Read in full for the engine parts: sections 5, 8 (stored-name line), 9 (types), 11, 11a, 11b, 12, 13, 14 (lines 252-385). The recipe-format parts were taken by CONSOL-RECIPE-FORMAT (`consolidation/recipe_format/rules_data_analysis_recipe_structure.md.md`). Rows below are the engine elements only.

| Element of the source (lines) | Where it went |
|---|---|
| 13-41, 47-143, 146-201, 210-251 (sections 1 to 4, 6, 7, the rest of 8, 10) | Recipe format, not engine: taken by `consolidation/recipe_format/rules_data_analysis_recipe_structure.md.md` (spec). Nothing of the data engine in them except the three rows below |
| 42-46 section 5: published columns are the last `polars_select`; `output_fields`, `final_contract` removed | DE section 4 (published columns) |
| 144-145 (section 8) plot ids unique within a recipe; stored files carry the recipe id (D-0771) | DE section 6 (names); the plot-id rule: spec |
| 202-208 (section 9) declared type read strictly; sample id never a number (E03) | DE section 2 (declared type); E03 check: spec |
| 252-262 section 11 intro and status: HOME checks structure at start and data when chosen; `ConfigManager` still `sys.exit` on a broken recipe, never handed one | `ConfigManager` still calls `exit_if_errors` and HOME never hands it a recipe with a bug: DE section 9. The gate on screen: HOME; the loader: spec. DE section 11 names the gate |
| 269-276 the structure check once at start, `validate_data_analysis_recipe`, `rejected_data_analysis_recipes` | Belongs to HOME (what HOME lists and says); code `app/shared/gate.py`: DE section 8 |
| 277-281 the data check when the recipe is chosen, never at start, kept while file size/time unchanged (D-0768) | Belongs to HOME. The data check is `check_data` in `app/shared/gate.py`: DE section 8 |
| 282-284 a missing file waits and is named (D-0764) | DE section 2 (table row "The file is refused, not the recipe"; "A table with no rows") and section 11 (data not usable); words: HOME |
| 285-290 a wrong file is refused as a FILE (D-0763), missing vs wrong decided by whether the file exists (`_file_problem_kind`) | DE section 2; wording of the notice: HOME |
| 291-292 a table with no rows is valid (D-0745); ids checks never block | DE sections 2 and 3 |
| 293 names too long for Windows are a structure problem (D-1117, D-1120, D-1126, D-1165; `name_budget.py`) | Check: spec (structure checks). The path-length check at store: DE section 6 (`store_table`). Guidelines: not engine |
| 294-297 a plot that cannot be drawn at opening keeps the recipe in the list (D-0766) | DE section 11 |
| 298-308 empty choice, user chooses recipe then data, named default with a bug (D-0765, D-0741, D-0762, D-0767) | Belongs to HOME |
| 309-316 two explicit recheck paths; BLUEPRINT "Validate" | Belongs to HOME and BLUEPRINT |
| 317-332 contact resolution; no recipe open (issue #38) | Belongs to HOME |
| 333-334 pre-release testing a separate line of defence (D-0761) | Dropped from the engine page: a study task of D-0761, not an engine fact |
| 335 open: a recipe bug and a file problem cannot yet be told apart (D-0765) | DE section 9 (O8: agent-only, task RECIPE-PRODUCTION-TESTING-STUDY) |
| 338-347 section 11b: shape problems raise `DeploymentFailure` inside `validate_data_analysis_recipe`; scripts catch load problems directly | DE section 9 (row "A recipe error never exits the app": `DeploymentFailure` caught in the gate, scripts exit themselves; `ConfigManager` still exits but HOME never hands it a broken recipe); checks: spec; the gate file: DE section 8 |
| 348-357 the data check `validate_data_analysis_recipe_data` reads the data files and reports a dataset that cannot be loaded; HOME runs it at choice; BLUEPRINT's Validate runs `check_data` through `CheckService`; tests | DE section 8 (`gate.py`); tests named in DE sections 2 and 11; HOME/BLUEPRINT use: their documents |
| 358 where a recipe fails: one function, not built, form not decided (D-0338, D-0342) | DE section 9 (O3: agent-only, task RECIPE-FAIL-PLACE-SENTENCE-1) |
| 359-363 a dataset the collection needs that cannot be loaded makes `materialize_tier1` raise `IngestionError` naming the dataset (issue #18) | DE section 8 ("How tier 1 of a collection is built": the `IngestionError` naming the dataset) and section 9 (the same, in the row "A recipe error never exits the app") |
| 365-369 section 12: the `id:` key equals the file name (ADR-092) | Belongs to spec (recipe format) |
| 371-374 section 13 head: before anything else the app makes the ids equal; code files | DE section 3 |
| 375 who takes part; look-ups never; `cgmlst_hamming` declares no entity id (D-1063, D-0702) | DE section 3 |
| 376 the `completion` block (E04 to E07), marker pattern `<table>_not_in_original_data`, `meaning` free | The block as written: spec (7.3). The marker column kept, `polars_select` drops it: DE section 3 |
| 377 what is never done: nothing removed or changed; line with no usable id stays; no cleaning in HOME (D-0593 to D-0596); the app never changes an id (D-0946, D-0951, D-0996) | DE section 3 |
| 378 the exception: a metadata file does not repeat an entity id (D-0775, D-0828); code `duplicate_ids` | DE sections 2 (table row) and 3 |
| 379 nothing blocks (D-0581); three checks; log `<user_data>/SPARMVET-VIZ_APP/logs/id_logs/<recipe id>.id_log.yaml` | DE section 3 (the log path is per session, D-0894; Built differs row: this source says `<recipe id>`) |
| 380 recipes do not start from the metadata, check J16 (D-0586, D-0633) | Belongs to spec (checks) |
| 381 the cache key of a table that reads a participant holds the id declarations and data files of ALL of them | DE section 3 (The key) and section 7.1 (`rC` completion material) |
| 383-385 section 14: the metadata is declared only with another table (S10, J17, S11; D-0636, D-0637, D-0773); the metadata is not an audit place (D-0632) | Checks: spec. The metadata as no audit place: DE section 10.1 |
