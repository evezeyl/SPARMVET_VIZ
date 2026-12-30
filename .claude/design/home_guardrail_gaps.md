# The gaps of the guardrails of HOME and the audit: the problem, the options, a recommendation

**What this page is.** For each known gap G1 to G13 of `home_guardrails.md` section 10: the problem exactly (with one example that was run, or read at file:line), what it does to a result, the options to solve it with pros and cons, and a recommendation. Written for the owner (Eve, 2026-11-28, channel block M720). **The page recommends; the owner decides.** Nothing here is built unless a section says so.
**Evidence words:** RAN (run in a scratch script under `tmpAI/gaps/`, not in git), READ (read at file:line), REASONED (an inference), "not checked".
**Order:** the gaps that can give a silently wrong result come first.
**Words.** "Table" is one of the data tables of a recipe. "Place" is where an audit step is written (the T1 of a table, a named T2 or a named T3). "Session" is the saved record of the audit steps on one recipe and one set of data files.

## Summary

| Gap | Silent? | Recommended option | Size | Needs her decision? |
|---|---|---|---|---|
| G1 Restore on other data | yes (it was) | CLOSED by S1: the refusal and the running session (steps are set aside under their own session; one edge named) | done | no |
| G2 Upload replaces the file, no copy; new session by itself | no (it was) | CLOSED: the app keeps a copy per session and asks before other main data starts a new session | done | no |
| G3 CR-only file reads as zero rows | yes (a console line only) | A: refuse a file that reads as zero data rows, with a plain hint | 1 session (2 files) | yes (a refusal at upload) |
| G4 No-break space inside an id | no (it was) | CLOSED: the id warning names ids that differ only by an invisible character, one line per kind (D-1287) | done | no |
| G9 Join through a constant or repeated key doubles or empties rows | yes | B (a declared row-count rule); A (ask for `validate`) is cheaper | 1 to 3 sessions | yes (changes the recipe spec) |
| G5 One id column per table (pair tables) | yes (three wrong effects) | now: no id on the pair table (recipe choice); app: A (ids are the values of both columns) | 4 to 6 files, 2 sessions | yes (3 small points) |
| G6 Ids are checked only before tier 1 | partly (a check is missing, not a wrong value) | B: check and warn at the tier where the id appears (task ID-AT-THE-TIER-IT-COMES-INTO-BEING) | 3 to 5 files, 2 sessions | no (decided D-0702, later) |
| G7 Plot ids across recipes | no (it was) | CLOSED 2026-12-11: plot ids are unique per recipe (D-0771, D-1168), X5 is removed; the Reshuffle seed pins are set aside and given back with the audit steps (`app/modules/steps_aside.py`) | done | no |
| G8 Two processes or tabs on one user place | no (visible, or the trial is simply lost) | A: tell the deployment page that one user place belongs to one process; B: a process mark in the folder name | docs now; B 1 session | yes (a deployment rule) |
| G10 Recipe formulas run through `eval` | no (12 tries refused) | A: keep, add the 12 tries as a test; B: a study before recipes of others are shared | 1 session (test) | no for A |
| G11 Who verified is not recorded | no (it was) | CLOSED: the initials typed once per session are stored with the step and written in the audit log; they are not checked | done | no |
| G12 The audit log is not built | no (it was) | CLOSED: built (one history file per session, a copy in every export) | done | no (the size limits are PROVISIONAL) |
| G13 Split of the checks, no recipe at start, record of uploads, the choice at upload | no (it was) | CLOSED: D1 to D4 built (D1 and D2 as changed by ADR-107) | done | no |


## G1. Steps of one dataset applied to another (Restore on other data)

**CLOSED by S1 (branch `task/register-s1`, 2026-11-28; channel blocks M721 and M727). The Restore half (the guard) and the live half: a session is a register per main dataset; when the data on disk change the view moves to the session of those data, the steps of the earlier data are set aside under their own session and the view starts with none (`app/handlers/home_theater.py` `_move_steps`; tests `test_steps_cannot_mix_live.py` and `test_steps_cannot_mix_restore.py`). One edge is named: a file replaced by hand while the screen shows the old tables is a new session at once and the screen keeps the old tables until F5. The text below is the history of the problem.**

## G2. An upload replaces the data file with no copy; a new session appears by itself

**CLOSED (checked 2026-12-24 against the code; D-0712, D-0720, D-1034). An upload is kept as a copy in the session's own folder, with its name, date and hash recorded in the session; the user's files are never written. Before an upload of other main data a dialog says what happens (a new session on the original recipe, or the session already there on these data; the audit stays in the earlier session) and waits for Apply or Cancel (`app/handlers/data_import_handlers.py`, `_show_new_session_dialog`; words PROVISIONAL, `app/modules/data_import_session.py`). A data file replaced by hand still makes another session without asking (`current_limits.md`). The text below is the history of the problem.**

## G3. A file with old Mac line endings (CR only) reads as zero rows

**1. The problem, exactly.** A pair table with three pairs, saved with CR-only line endings (the old Mac form; some lab scripts and spreadsheet exports still write it). RAN (`tmpAI/gaps/g3_g4.py`, the ingestion's own read `ingest_file`, the one Data Import and the load use): the same file with LF endings gives 3 rows; with CR endings it gives **0 rows and no error**. The reader sees one long header line. When every column the recipe declares is among the first columns of the file (here `isolate1`, `isolate2`, `hamming`), the declared columns are found and the table is empty; the only trace is a console line listing garbled "not imported" names such as `note\rA1`. When a declared column lies beyond the first CR (my first test, `dist`), the read is refused, with a misleading message ("column not found").
**2. The consequence.** Silent: an empty table opens, every plot is empty, the id check may add every id from the metadata as "missing in original table". Whoever opens it sees empty figures, not the cause. No result is wrong, but a figure can be empty without a word of why.
**3. Options.**

| Option | What the user sees | Pro | Con | Size | Decided lines |
|---|---|---|---|---|---|
| A. Refuse a file that reads as zero data rows (at upload and in the data check), saying "no data rows were read; the file may use CR line endings: save it with LF" | A plain refusal at upload; a rejected recipe with the reason at start | Fixes the silent case for every cause of an empty read; informs, does not change the data | An empty table that is wanted is refused (the recipe maker can declare none; to decide) | 2 files (`data_import_check.py`, the data check) and a test; 1 session | D-0050 (no silent error); D-0593 to D-0596 kept (no cleaning) |
| B. Only warn (a yellow notice) | A notice | Nothing refused | A warning is easy to miss and the empty figures follow | same | same |
| C. Read CR as a line end | Works | Convenient | The app starts to repair files: against D-0593 to D-0596; reopens them | 1 session | REOPENS D-0593 to D-0596 |
| D. Leave it and keep it on the limits page | silent empty table | none | silent | 0 | none |

**4. Recommendation.** A. **It refuses files that open today (silently empty), so tell her first.** Open point for her: is a recipe whose table is empty on purpose ever valid (a table that has no rows yet)? If yes, refuse at upload only and warn in the data check.
**5. What was not checked.** The app path (HOME opening an empty table) was not run; the rule "empty table at the id check" is READ in `rules_data_analysis_recipe_structure.md` section 13, not run. Her lab script that writes the files (task D6) is not found yet.

## G4. An id with an invisible character inside (a no-break space)

**CLOSED (checked 2026-12-30 against the code; D-1287, D-1205). The id warning names the ids that look alike, one line per kind, invisible characters included, and changes nothing (`libs/utils/src/utils/value_variants.py`, `id_completion.py`; HOME.md section 19).**

## G9. A join through a key that does not identify one row doubles or empties the table

**Correction first.** The first words of this gap said "a cross join". RAN (`tmpAI/gaps/g9.py`, through the registered action `polars_join`, the one a recipe step runs): a cross join written as such is **refused** ("exactly one of on, left_on is wanted"; with a key: "cross join should not pass join keys"). So the problem is not the cross join but the same effect through an ordinary join. I corrected the rows of the guardrails and limits pages.
**1. The problem, exactly.** Her "information" table has exactly one row (a table of constants). The recipe maker joins it to the main table (3 rows) through a key that is the same on every line (a constant `k = 1` added to both tables), or, more commonly, the other table has the same id twice. RAN: inner join with an other table of 0, 1, 2 rows gives 0, 3, 6 rows; left join gives 3, 3, 6. With `validate: m:1` written on the join, the 2-row case is refused ("join keys did not fulfill m:1 validation") (RAN). The app does not ask for `validate` and does not check the row count after a join (READ: `recipe_check.py` has no rule on `validate`; the plain-words diagnosis `join_diagnosis.py` runs only for joins that write it).
**2. The consequence.** Silent and wrong: every table below the join is doubled or empty; figures count twice. Only a person who knows the expected row count notices.
**3. Options.**

| Option | What the user sees | Pro | Con | Size | Decided lines |
|---|---|---|---|---|---|
| A. The recipe check advises (not refuses) a join with no `validate` ("write validate: m:1 or 1:1 so that a repeated key is refused") | An advice line at recipe check | Uses what exists; no new key | An advice can be ignored | 1 file (`recipe_check.py`), 1 session | D-0033 (no new keys) not touched |
| B. A declared rule on a table or join: "exactly N rows" / "no more rows than the left table", checked at load with a plain refusal (task RECIPE-ROW-COUNT-ASSERT) | A refusal that names the table, the expected and the real count | Catches every cause (repeated key, constant key, empty file) | A new recipe key: changes the spec (D-0033: unknown keys are refused) | 3 files + docs, 2 to 3 sessions | REOPENS the recipe spec; D-0033 |
| C. After each join the app shows the row count change in the data preview ("this join took 3 rows to 6") | A note next to the table | Shows the effect to every user, no spec change | Informs only; may not be seen | 2 files, 1 to 2 sessions | none |
| D. Leave it; the preparation script checks the one-row table; keep on the limits page | Nothing | Nothing to build | Silent wrong size stays | 0 | none |

**4. Recommendation.** A and C together are small, change no spec and tell the user; B is the real guard and is hers to decide (it adds a key). **B changes the recipe format: flag first.** Before the demo: the preparation script check and the sentence `validate: m:1` in the recipe help.
**5. What was not checked.** The app path (a recipe with the join opened in HOME): not run. Whether the recipe check refuses `how: cross` at check time (it did not name it; the engine refuses at run time with the quoted words). The `modif_join_where` join with an always-true predicate was not run.

## G5. The id rules read ONE id column per table; a pair table has two

**1. The problem, exactly.** Her cgMLST table has one line per pair of isolates, with two isolate columns. Her real small file (read only, `real_case/small`): 3 lines, `isolate1` holds test1, test2 and `isolate2` holds test1, test3. The isolate `test3` appears only in `isolate2`. RAN (`tmpAI/gaps/g5.py`, the app's own id reading and report): her real files alone give nothing to complete against (her information table is one row of constants with no isolate id column, so it takes no part in the ids), so nothing happens. With a metadata table that lists test1, test2 and test3 (synthetic), the id rules read only `isolate1` (the first id column declared; READ `id_completion.py:211`, marked PROVISIONAL at `:41`): they say "1 id of the metadata is not in this table: test3" and **add a line for test3 to the pair table**, empty distances, marked "missing in original table". The pair table goes from 3 to 4 lines, although test3 is there. The earlier study (RAN, 6 to 15 isolates) found two more effects: an isolate present only in `isolate2` and missing from the metadata (a typo, `ISO99`) is never reported; and "remove isolate X from all the data" removes only the lines where X is `isolate1`, X stays in the lines where it is `isolate2` (a half removal).
**2. The consequence.** Three silent effects: a false added line (distance counts change by one empty line), an invisible typo, a half removal that looks complete. Her recipe today avoids all three by declaring no id on the pair table.
**3. Options** (from the study `PAIR_TABLE_IDS_OPTIONS.md`, main checkout, not in git).

| Option | What the user sees | Pro | Con | Size | Decided lines |
|---|---|---|---|---|---|
| C. No id on the pair table (a recipe choice, works today) | Nothing added; no id check for the pair table; "remove from all" does not offer it | No code; the table stays exactly the file | The typo is not checked; the removal is written by hand on both columns | 0 | D-0589 not met for this table (an exception for her to confirm) |
| A. Ids are the values of BOTH columns; a line is added only for an isolate in neither | The warnings work; no false line; the typo is found | Meets every decided line; no rows doubled | "Remove from all" must write two steps for a table with two id columns (not decided) | 4 to 6 files + tests, 2 sessions | none reopened; the "first column" choice was PROVISIONAL |
| B / E. A "relation table" mark: checked, never completed | As A, no added lines | The table is exactly the file | A new recipe key; reopens D-0574, D-0586 and a sentence of D-0590 | 3 sessions | REOPENS D-0574, D-0586, D-0590 |
| D. Each pair written twice | Works with today's code | No change in the app | Plots count each pair twice; 176 MB at 2,000 isolates (RAN) | 0 | none |
| Leave it | The three effects | none | silent | 0 | none |

**4. Recommendation.** For the demo recipe: C. For the app: A. **It needs her decision on three small points** (the column an added line is written in; what "remove from all" does for two columns; the wording of the log). **B and D are not recommended: B reopens decisions, D changes counts silently.**
**5. What was not checked.** Her real information table has no id, so the false line was run with a synthetic metadata table, not her files together. A and B were simulated in the earlier study, not built. Nothing in a browser.

## G6. The ids are checked and completed only before tier 1

**1. The problem, exactly.** The app makes the ids equal and checks them when it reads a file, before any recipe step (READ `app/shared/build.py` `read_table` (BP-S8a; the old `orchestrator.py` `_read_source` was removed in BP-S8b); `id_completion.py:8`; D-0613: there is no earlier or later place). A table whose isolate column comes into being at a later tier gets no check. RAN (`tmpAI/gaps/g6.py`, her real small pair table): at tier 2 the recipe unpivots the two isolate columns into one `isolate` column. The table after tier 2 holds test1, test2 and test3; the app, before tier 1, looked at `isolate1` only: test1 and test2. With a metadata that also lists `test4` (an isolate with no pair): a check at tier 2 would say "test4 is missing"; the check before tier 1 says "test3 and test4 are missing" (test3 wrongly).
**2. The consequence.** Not a wrong value but a missing or wrong warning: an id that is lost or wrong after a reshape is never reported; the ids after the reshape are never compared with the metadata. Nothing is added to the table at tier 2 (the completion is before tier 1 only), so a left join at tier 2 can leave an isolate out without a word.
**3. Options.**

| Option | What the user sees | Pro | Con | Size | Decided lines |
|---|---|---|---|---|---|
| A. Declare the id at the tier where it comes into being; check and warn there (the decided task, D-0702) | The same id warning for that table | Matches D-0702; no change to the data | A new recipe key (where the id is declared); the check must run on tier tables | 3 to 5 files, 2 sessions | D-0613 ("everything before tier 1") partly extended; D-0702 |
| B. Also add the lines at that tier (complete the reshaped table) | Lines added after the reshape | The "left joins always work" aim holds | More changes to data; reopens D-0613 | 4 sessions | REOPENS D-0613 |
| C. Leave it; the recipe maker checks the reshaped table (a visible step) | Nothing | Nothing to build | The check is missing for reshaped tables | 0 | none |

**4. Recommendation.** A (check and warn only), later, as decided in D-0702. It changes no data and tells the user more. B is not recommended: it adds data at a second place.
**5. What was not checked.** The orchestrator was read, not run on a recipe with a tier-2 reshape; the way the id would be declared is not designed (the task says check and warn only).

## G7. CLOSED 2026-12-11: a plot id is unique within its recipe (D-0771, D-1168); the set check X5 is removed

> **Closed (2026-12-11, task PLOT-ID-RULE-CONFLICT):** the rule is option B below as decided by D-0771 and D-1168: a plot id is unique PER RECIPE and plots may be reused between recipes, each read from the correct recipe and table. X5 (`check_recipe_set`) is removed from the code, the tests and the Wednesday audit; the Gallery keeps two examples with the same plot id. The trace of what is keyed by plot id across recipes (point 1, "What is not known"): the stored and audit tables carry the recipe id and never mix, and HOME's plot outputs read the open recipe when they draw (tested or read: `app/tests/test_stored_files_per_recipe.py`, `app/tests/test_same_plot_id_two_recipes.py`, `home_theater.py` `_make_group_plot_handler`); the audit steps are set aside per session; the Reshuffle seed pins (keyed by plot id) are set aside and given back with the audit steps (`app/modules/steps_aside.py`; test `app/tests/test_steps_aside.py`; checked 2026-12-24). The text below is the record of the analysis of the old rule (D-0534).

**1. The problem, exactly.** The rule (rules file, section 8; check X5, `check_recipe_set`): a plot id is unique over all the recipes of a folder. The check is run by the tests on the shipped folders (`test_every_recipe_follows_the_spec.py:211,217`) and by the Gallery manager (`gallery_manager.py:114`); the app does not run it over the recipes it discovers (READ: `grep check_recipe_set` finds no call in `app/` or in the bootloader). RAN (`tmpAI/gaps/g7.py`): two recipes that both have a plot `hist` give "[X5] the plot id 'hist' is also used in recipe_a". A user recipe copied into the recipe folder with a plot id of another recipe is not reported.
**What would happen** (READ, not run in the app): HOME makes ONE output slot per plot id (`home_theater.py:155-163`, a `seen` set) and each slot reads the plot of the recipe now open when it draws (`:898-912`), so a shared id probably draws the right plot. What is not known: whether anything else is keyed by plot id across recipes (the folder names of the export, the audit places `T1:<table>`, `T2:<named T2>`, `T3:<named T3>`; steps are set aside when the recipe changes, so they do not cross).
**2. The consequence.** Probably none visible today; the rule exists because the two names collide in the page, and a later change could break it silently. The harm is a rule that the tests keep for shipped recipes and nobody keeps for the user's.
**3. Options.**

| Option | What the user sees | Pro | Con | Size | Decided lines |
|---|---|---|---|---|---|
| A. Run `check_recipe_set` at start over the discovered recipes; the later recipe goes to the rejected list with the X5 line | A recipe refused with the reason ("the plot id 'hist' is also used in recipe_a") | Keeps the decided rule; the reason is plain | Refuses recipes that open today; whose copy is "later" depends on order | 1 to 2 files (`bootloader.py`) + test, 1 session | X5, D-0534 (stands) |
| B. Relax the rule to "unique within a recipe" and check that nothing else is keyed by plot id | Nothing refused | Fewer refusals | Reopens the rule and D-0534; needs the checks that are not run | 2 sessions | REOPENS X5 / D-0534 |
| C. Leave it; the tests keep the shipped folders | Nothing | Nothing to build | User recipes unchecked | 0 | none |

**4. Recommendation.** A as a warning first (a line in the alerts, the recipe stays selectable), to see how often it happens; make it a refusal only if she wants it. **A refusal changes what opens today: flag.**
**5. What was not checked.** The behaviour of the app with two recipes sharing a plot id was read, not run; the export folders and the audit places were not run with a shared id.

## G8. Two app processes (or tabs) on one user place

**1. The problem, exactly.** Every try of an audit step is computed into a folder of its own under the user place (`audit_trial/<token>`, one token per browser session). At the start of an app process every folder under `audit_trial` is removed, because a killed process leaves its files (READ `bootloader.py:305-306`, `steps_effect.clean_trials`). RAN (`tmpAI/gaps/g8.py`): process A has a trial folder with a stored table; process B starts on the same user place; B's start removes A's folder (`removed: ['tokenA12345678']`). The code says so itself ("a decision for the owner: separate user places, or a process mark in the folder name").
What A then sees (READ, `StepsEffect._alive` in `steps_effect.py`): a trial whose files are gone is "no trial", never a failing table; the user tries the step again. Two TABS of one process each have their own token, so they do not clean each other. Two tabs on the same recipe and data share the audit folder (`audit_anchors`); a table another tab rewrote is refused with "was changed by another session on the same recipe and data and could not be built again here. Reload ..." (READ `audit_run.py:461`).
**2. The consequence.** Visible or harmless: a lost try, a message with a way out. No wrong result was found. The risk is bounded by the deployment: a server with several workers on one user place would hit it often.
**3. Options.**

| Option | What the user sees | Pro | Con | Size | Decided lines |
|---|---|---|---|---|---|
| A. State it as a deployment rule: one user place per process (docs, `deployment` page, a check at start that writes a lock file and warns when another process holds it) | A warning at start of the second process | Honest, small | A lock file can go stale after a crash | 1 session | D-0439, D-0440 (deployment decides) |
| B. A process mark in the folder name; the start removes only folders of a dead process | Nothing | The cleanup is safe | A way to know a process is dead (a pid file) | 1 session | none |
| C. Leave it and keep it on the limits page | Lost tries when a second process starts | Nothing to build | A multi-worker server loses tries | 0 | none |

**4. Recommendation.** B if a multi-worker deployment is planned (it makes the cleanup safe without any rule for the administrator); otherwise A as one sentence in the deployment page. Neither changes a result.
**5. What was not checked.** Two real processes were not started; the cleanup was run as a function on a scratch folder. The audit folder across two processes was not run.

## G10. A recipe step runs a formula through `eval`

**1. The problem, exactly.** A recipe step such as `polars_with_columns` holds a formula as text (`pl.col('a').cast(pl.Int8)`). The app checks the text against a list of allowed names and methods, then runs it with Python's `eval` with no builtins and only `pl` in scope (READ `formula_check.py:508-520`, `EVAL_GLOBALS`). A recipe written by someone else is therefore code that the check must hold back. RAN (`tmpAI/gaps/g10.py`, `evaluate_formula`): 12 attempts to leave the list were all refused with a plain line: `__import__` (a write to a canary file: **not written**), `getattr`, `__class__.__mro__...__subclasses__()`, `__init__.__globals__`, `__reduce__`, a lambda, a list comprehension, `map_elements` and `map_batches` with a Python function, `pipe(print)`, `pl.read_csv('/etc/passwd')`, `.eval(...)`. A plain `pl.col('a').cast(pl.Int8)` is allowed (the control).
**2. The consequence.** None found. A refused formula stops the recipe with a plain reason. The risk that remains is of other kinds that the check does not look at: a formula that is allowed but costs a lot of time or memory, and a mistake in the allow-list when Polars adds a method (the list is built from Polars itself: `_allowed`, `denied_methods`, so a new Polars method is allowed or denied by a rule, not by hand; not re-read).
**3. Options.**

| Option | What the user sees | Pro | Con | Size | Decided lines |
|---|---|---|---|---|---|
| A. Keep, and keep the 12 tries as a test that fails when one is allowed (mutation: allow `__import__`) | Nothing | Pins what was RAN today | Does not cover a new Polars method | 1 session | none |
| B. The sharing study (PROTOTYPE-SAFE-SHARING-STUDY, split by D-1564 on 2026-12-19): the sharing options are done (release, container, smoke scripts); what a recipe from another person may do (RECIPE-SECURITY-REVIEW) is open | A plan | Needed before recipes are shared between users | Review, no code yet | 1 task | open |
| C. Leave it | Nothing | none | an unpinned guard | 0 | none |

**4. Recommendation.** A now (small, pins the result), B before any deployment in which users load recipes written by others.
**5. What was not checked.** Only the formulas of `evaluate_formula`; the function string of a plot (`function_string_problems`) and the smoother formula were not tried; cost or memory of an allowed formula; a Polars method added after the list was built. The test of A is written (`libs/utils/tests/test_formula_escape_tries.py`, 13 tests; with the check skipped 12 of them fail).

## G11. Who marked "User verified" is not recorded

**CLOSED (checked 2026-12-24 against the code; D-0670, D-0677, D-0815). The initials typed once per session are stored with the step and written in the audit log; the log says they were typed in the app and not checked, else "not recorded" (`app/modules/audit_add.py`, `app/modules/audit_log.py`). They are not a signature. The text below is the state of 2026-11-28.**

## G12. The audit log is not built

**CLOSED (merged 9f1e04757; checked 2026-12-24 against the code). Built: one history file per session and a copy in every export (`app/modules/audit_log.py`, `app/modules/audit_log_use.py`; test `app/tests/test_audit_log.py`). The size warnings exist with PROVISIONAL numbers (`audit_log.LIMITS`); nothing is cut or blocked. The text below is the state of 2026-11-28.**

## G13. The demo-case slices D1 to D4 (decided direction, not built)

**CLOSED (checked 2026-12-24 against the code). D1 to D4 are built: the data is checked when the recipe is chosen (D1, as changed by ADR-107), no recipe is selected at start where the selector is shown and nothing names one (D2), the name, date and hash of each upload are recorded in the session (D3, `app/modules/session_register.py`), and a dialog asks before other main data starts another session (D4, `_show_new_session_dialog`). Other data is a new audit (D-0712); a metadata update keeps the session (D-0985). The text below is the history.**

