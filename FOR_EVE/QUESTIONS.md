# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Before a question is put to her or called settled, the records are verified across all of them (rule D-1262, 2026-12-12). Conflicting records are shown side by side.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here. An answered item is removed from this file once the ledger has it.
- Sections with no open question are not listed.

**Checked 2026-12-12:** questions 162 to 191 were checked against all records on 2026-12-12. The ones that were revised, settled or need no decision were recorded and removed (see the ledger lines D-1267 to D-1282 and the marks in the "Superseded lines" section of the ledger). Question 161 (Nordic letters, with former 162 and 179) was answered on 2026-12-12 (option A, ledger D-1279) and removed. Question 175 (the form of the audit recipe) was answered on 2026-12-12 (option b, ledger D-1280) and removed. Question 187 (the column headings of the map) was answered on 2026-12-12 (option a, ledger D-1281, with the names of D-1282) and removed.

**Checked 2026-12-13:** Eve answered the questions 192 to 195 and 197 to 210 on 2026-12-13 and said she was done; they are recorded in the ledger lines D-1290 to D-1310 and removed from this file: 198 (D-1290), 199 (D-1291), 200 (D-1292 and, for her note that the demo is done, D-1293), 201 (D-1294), 202 (D-1295, and D-1296 for her note on tampering), 203 (D-1297), 204 and 205 (D-1298), 206 (D-1299), 207 (D-1300 and D-1301), 208 (D-1302), 209 (D-1303, with the preference in D-1301), 210 (D-1304), 192 (D-1305), 193 (D-1306 and D-1307), 194 (D-1308), 195 (D-1309), 197 (D-1310). The marks of what they replace are in the "Superseded lines" section of the ledger. Question 196 stays open (below; also in the ledger list "Asked, not decided"). 211 (D-1311), 212 (D-1312), 213 (D-1313) and 214 (D-1314) were answered the same day and are removed.

**Checked 2026-12-13, later:** Eve answered 215 to 219; they are recorded in the ledger lines D-1315 to D-1331 and removed from this file. Question 196 stays open (below).

**Checked 2026-12-14:** Eve answered 220 to 224; recorded in the ledger lines D-1332 to D-1337 and removed from this file. Question 196 stays open.

## Open questions

*Note (not a question, from the coordinator; kept until the ledger carries it):* Restore does not judge the recipe of a session's copy (it checks the copy's bytes and the save's hash). A copy that holds the removed `audit_steps` key is refused by the gate when HOME opens it and by the engine at a build, with a plain line that names the new form; so it is not silent and it changes no result. The user may first see "restored" and then the refusal. (Follow D-1296: a session file whose audit steps do not match their hash, or that has no hash, is refused at restore.)

### 248. Where a recipe writes the tier 3 steps of a table that no plot reads (D-1410)

**In plain words.** A table can have several last versions of itself (T3), each with a name. Each plot says which one it reads. Steps that several plots need are written once, in a named T3.
```
table "counts"
  T3 "per_country_long" --+-- plot 1   (reads per_country_long)
                          +-- plot 2   (reads per_country_long)
  T3 "per_country_wide" ----- plot 3   (reads per_country_wide)
  end of the table      ----- plot 4   (names nothing, as today)
```
- **E** (named T3 on the table): the table holds the T3s, a plot names one. No existing plot changes.
- **F** (new table `from:` another): each variant is a whole new table; `from:` is not designed yet.
- **B** (result entry in the tab group): the T3 sits beside the plots; plots cannot share it.
- **Watch:** a step added to a shared T3 changes every plot that reads it, so HOME must show which plots are affected.

The study now recommends option E (revised 2026-12-17, D-1417 to D-1420; `.claude/design/studies/t3_without_plot_2026-12/DESIGN.md`). A table carries named T3s, for example `per_country_long` and `per_country_wide`, and a plot names the one it reads with `reads: <name>`. A plot without `reads` reads the end of its table, as today. A plot keeps its own tier 3 steps, which run after what it reads.

Nothing changes silently: none of the 67 shipped plots or their tables would change, and their stored keys stay the same.

Flag: a step at a shared T3, in the recipe or in the audit, changes every plot that reads it, so HOME must show which plots are affected.

One more line: branching T1 into a second T2 from one table already works in BLUEPRINT ('New join' with no other table), but nothing on screen says so, a joined table cannot be branched, and no test checks it; this will be a task.

The study compares E with F (a derived table with `from:`) and B; A is part of E, C is excluded by D-1419, and D gives no branching into several T3s. Details: the study, section on options.

Flags:
- C moves the tier 3 steps of 7 shipped plots and reconsiders D-0063, D-0343, D-0539 and D-1269.
- B reconsiders the literal words of D-1409 and D-1365.
- D may not be what D-1410 means.

248.0 ANSWER (Eve, 2026-12-17), the purpose of the tiers and the model. It replaces what I recorded under 247 b about a table's T3 feeding ALL its plots, and changes D-0539.
- Purpose: T1, T2 and T3 are a convention to avoid repeating code (a recipe is a kind of code) and recalculating. What is common goes in the lowest tier possible; the steps after it differ.
- T3 is usually the format a plot needs (for example long or wide).
- The lineage may branch at every tier: T1 to SEVERAL T2 (confirmed by her: the model must allow it), T2 to several T3 (for example "T3 long" and "T3 wide"), a T3 to several plots.
- A T3 may be shared by several plots that need the same table. A shared T3 is a named branch: each plot says what it reads (a T2 or a T3). A plot that needs wide cannot come from a long T3 and is not forced through it.
- A plot is its own place (its steps, if any, and its drawing layers and mapping). A T3 exists only when steps are written there.

Questions:

248.1 Which form: E (named T3 on the table, each plot names what it reads), F (a derived table with `from:`) or B? Recommendation: E, and keep `from:` for tables that continue from a joined table.
   Your answer (Eve, 2026-12-18): neither E, F nor B as written. Every place (table, named T3, plot) says what it reads with a required `from:`; it replaces `target_dataset` and `reads`. Each place has a readable name (to make the lineage understandable) and an optional line saying why it exists. PRIORITY: build as soon as possible, because it changes the recipe specification and affects all user spaces (HOME, BLUEPRINT, TEST_LAB most; GALLERY less). After the change: retest everything; adapt all recipes and find good names for their tables; adapt her demo recipes; remove old sessions (the format changes). (E was recorded by mistake on 2026-12-17, now replaced.)

248.2 May a plot leave `reads` out (the end of its table, as today)? Recommendation: yes.
   Your answer (Eve, 2026-12-18): `from:` is required on every plot; nothing is implicit.

248.3 Keep `tier3` on both the table and the plot, plus `reads`? Recommendation: yes.
   Your answer (Eve, 2026-12-18): NO steps on a plot. A plot only draws (mapping, layers). All data steps for plots are written in named T3s (the T3 gives the steps for the plots). The plot data steps that today sit with the plot in one block are rewritten as named T3s in the recipes, written more clearly.

248.4 What does T3 show in HOME for a picked table with two named T3s? Recommendation: one choice per name.
   Your answer (Eve, 2026-12-18): one choice per named T3 in HOME (for example "T3: per_country_long", "T3: per_country_wide"). The names are to be reviewed afterwards.

248.5 Named T2s too? Recommendation: no, for now.
   Your answer (Eve, 2026-12-18): B. A table may hold several named T2s, each from T1 (and named T3s from a T2), like named T3s. Every table and every T2 and T3 has a name. (Replaces the earlier wrong record "no named T2s".)

248.6 Is the file of a named T3 always exported? Recommendation: yes.
   Your answer (Eve, 2026-12-18): yes, the file of every named T3 is always exported.

### 249. Task-cleaning 2026-12-17: 52 small points on open tasks

The task list was checked against the code and the later decisions (pass 1 08f77250, pass 2 f9542a03). These are the points only you can settle; a short answer per item is enough, and an item left blank keeps the recommendation as PROVISIONAL.

Items 249.29 and 249.34 of the list were dropped because the ledger already answers them (D-0946 for the id script, D-1140 for the old BLUEPRINT lines); the numbers are kept so that the list matches the task file.

#### HOME and the audit

249.1 **HOME-FILTER-T1-T2-SAME-TABLE, HOME-FILTER-APPLIED-MARKER, HOME-PREVIEW-FALLBACK-FIRST-PLOT, UNREAD-TABLES-EXPORTED-AND-VIEWABLE** (yes/no): the new pick model (D-1413 to D-1420) overtakes parts of these four. Park them until the pilot-user HOME design is written, then ask only what is left? Recommend: yes.
   Your answer (Eve, 2026-12-18): the coordinator reviews the four tasks and reports whether each is still needed after the new pick model and `from:`. Nothing is closed or deleted before Eve sees its report.

249.2 **LINEAGE-STEP-AT-TABLE-NO-PLOT-LISTING** (yes/no): D-1416, D-1419, D-1420 (tables and plots are separate places; the empty-plot area lists the plots of a table) seem to cover it. Close? Recommend: yes.
   Your answer (Eve, 2026-12-18): close it.

249.3 **LINEAGE-NAMING-SPACING-1** (absorbed LINEAGE-TIER-COLUMNS and LINEAGE-SHOWN-STAR-PLACE) (yes/no): D-1281 and D-1282 already name the column heads. Do you still want columns by tier (Source files, T1, T2, T3, Plot) as well? Recommend: no.
   Your answer (Eve, 2026-12-18): no columns by tier; we will see how the map works with `from:` and named places, then review.

249.4 **LINEAGE-COLOURS-AND-MARKS-IDEA** (yes/no): an idea only; D-1171 and rule 9g fixed colours and marks. Drop it? Recommend: yes.
   Your answer (Eve, 2026-12-18): keep it (a visual enhancement idea only; low priority).

249.5 **HOME-MODE-SWITCH-SCROLL, HOME-3B-SHOWN-TABLE-STEPS-PROVISIONAL, HOME-STEP-BAR-FORM-IN-BAR (options a, b, c), STEP-BAR-VISUAL-READING, SLICE-B-POINTS-FOR-THE-OWNER**: your own readings of the screen, no decision exists. Options: read them together after the pilot-user HOME / one by one now. Recommend: together, later; a scribe first drops the points already answered (D-1397, D-1398).
   Your answer (Eve, 2026-12-18): a scribe (through the coordinator) first reviews the five tasks and lists what is already answered by a decision; then only what is still necessary comes to Eve to review.

249.6 **OPENING-BLOCKS-THE-SERVER** (yes/no): opening a recipe runs in one reactive effect with no thread offload. Must other sessions stay responsive? Recommend: yes, before any multi-user deployment (D-1301).
   Your answer (Eve, 2026-12-18): defer; we are still single user. Keep the task open, to be done before any multi-user deployment (D-1301).

249.7 **DATA-FILE-CUT-ACCEPTED**: a data file that is cut or ragged can be accepted silently (no truncation check in `libs/ingestion/src`; a result can change silently). Options: build a check that refuses and names the line / warn only / leave. Recommend: build the refusal (silent wrong plot).
   Your answer (Eve, 2026-12-18): build a check that refuses a cut or ragged data file and names the line.

249.8 **RESTORE-TWICE-AUDIT** (yes/no): a second Restore does not reopen Audit mode; the test says this is as built. Close as not a bug? Recommend: yes.
   Your answer (Eve, 2026-12-18): no change now. The first restore of a session that holds an audit must open Audit mode (built and tested); a second restore of an already open session needs no work now. She will review how restore works later. Task kept open for that review (reading of her words, not a choice among a, b, c).

249.9 **DATA-CHANGED-LINE** (yes/no): drop the second line of the data-changed notice (the first says the same)? Recommend: yes.
   Your answer (Eve, 2026-12-18): drop the second line of the data-changed notice.

249.10 **DATA-PATHS-FULL-IN-EXPORT-AND-SESSION**: a) absolute, b) relative to the bundle or session, c) keep as built (`str(v)`). Recommend: b.
   Your answer (Eve, 2026-12-18): b, data paths in the export and the session are written relative to the bundle or session.

249.11 **IMPORT-UNDECLARED-COLUMN-ONLY-IN-CONSOLE, BLUEPRINT-UNDECLARED-COLUMNS, PLOT-ROWS-NOT-DRAWN** (D-0050, no silent error): three places where something is dropped and not shown. One answer for all three: a line in HOME's Alerts (and BLUEPRINT's own Alerts, D-1412)? Recommend: yes.
   Your answer (Eve, 2026-12-18): IMPORT-UNDECLARED-COLUMN-ONLY-IN-CONSOLE and BLUEPRINT-UNDECLARED-COLUMNS: no alert and no message; not importing every column is the recipe maker's choice. Only a declared column that is NOT found is reported (as built, strict import). PLOT-ROWS-NOT-DRAWN (answered later the same day): a line under the plot saying how many rows are not drawn and why, ONLY when the recipe did not specify how missing values are treated; no line when the recipe clearly chooses to ignore them.

249.12 **RESULT-ENTRY-TABLE and RECIPE-OF-TABLES-ONLY-REFUSED** (yes/no): the decided design (D-0485, D-0487) is not built; a recipe with tables only is still refused (T09). Do both still come, after the pilot-user HOME? Recommend: yes, after it; check the design against D-1420 first.
   Your answer (Eve, 2026-12-18): yes, later, after the pilot-user HOME; check the old design (D-0485, D-0487) against D-1420 and `from:` first.

249.13 **AUDIT-OLD-STEP-DECIMAL, FIGSHARE-ROW-ORDER-CONFIRM**: two small confirmations (a saved step with a decimal on an integer column, D-0376; the row order of the figshare table). Say confirm or change for each.
   Your answer (Eve, 2026-12-18): 1. AUDIT-OLD-STEP-DECIMAL: keep as built (an old step or a recipe filter with a decimal on an integer column keeps comparing as a number). 2. FIGSHARE-ROW-ORDER-CONFIRM: confirm the new order.

249.14 **AUDIT-UNCERTAINTY-CATALOGUE and AUDIT-LIMITS-DOCUMENTED**: the study table is gone and `current_limits.md` exists. Options: close both / ask for the catalogue again. Recommend: close both.
   Your answer (Eve, 2026-12-18): no new catalogue now, and nothing is closed as final. The limits (`current_limits.md`) must be re-evaluated after the `from:` and pick-model changes, because current limits may no longer be limits. Both tasks stay open as one review item for after those changes (reading of her words, flagged).

249.15 **CLEAN-SAVED-1, CHECK-ON-SELECT, SESSIONS-MANY-DATASETS, STAT-FUNCTION-NONFINITE-WARN-1, RULE-SECTION-8-BROWSER-FILES**: probably overtaken by the session register (D-1034), ADR-107, the refusal of function curves as text, and D-0798. For each: close or keep. Recommend: close all except CHECK-ON-SELECT (keep until you re-read its eight questions).
   Your answer (Eve, 2026-12-18): as recommended. Close CLEAN-SAVED-1, SESSIONS-MANY-DATASETS, STAT-FUNCTION-NONFINITE-WARN-1 and RULE-SECTION-8-BROWSER-FILES only after the coordinator lists, for each, the decision that covers it; keep CHECK-ON-SELECT until she re-reads its eight questions.

249.16 **QUESTIONS-PARKED-UNTIL-REFACTOR-STEP** (yes/no): split the line: row (i) can be asked now; row (ii) is the old tier-3 button of the old screen (moot). Recommend: yes.
   Your answer (Eve, 2026-12-18): split it. Close row (ii) (the old tier-3 button, moot); write row (i) as its own question for Eve.

249.17 **DEMO-USERS-1** (yes/no): the demo is past. Close as moot? Recommend: yes.
   Your answer (Eve, 2026-12-18): remove the task DEMO-USERS-1 (the user demo of three configurations is no longer wanted).

249.18 **EXPORT-CHECK-1** (yes/no): the manual export retest by a person is due now the export is rebuilt. Do it yourself, or ask for a scripted walk? Recommend: a scripted walk first, then your look.
   Your answer (Eve, 2026-12-18): close EXPORT-CHECK-1 for now. She tests the export herself, not systematically. The automated test `app/tests/test_export_download.py` stays. (Reading of her words, flagged.)

#### Export and sessions

249.19 **EXPORT-BUILT-DIFFERS-C5**: the `# Results` and `# Technical` structure (D-0491) and tables by name: does it stand after D-1320 (the report as a reminder of changes)? Options: keep / replace by the D-1320 form. Recommend: replace; the design-page owner confirms.
   Your answer (Eve, 2026-12-18): keep `# Results` then `# Technical` (D-0491). Results is for the user (groups, plots, table results, the table of changes of D-1320). Technical is a guide to the bundle: pointers that say where each thing is (recipe names, audit steps file, data files, the named T3 files, the session); it holds no copy of the recipe and no "recipe as run" listing (D-1320). (Reading of her words, flagged.)

249.20 **BUNDLE-IMPORT-WITHOUT-RECIPE**: where should "Import bundle" live now? Options: Export panel (as built) / Session panel next to "Import session (.zip)". Recommend: the Session panel.
   Your answer (Eve, 2026-12-18): this is already decided (D-1317 four buttons, D-1340 field "Import bundle" in the Reproducibility bundle panel, D-1342 each import takes only its own zip). No change of place. Only note for the `from:` work: the panel is shown only when a recipe is chosen, while the import needs none; not asked now.

249.21 **HASH-REC-BUILD** (yes/no): the wait for the export design is gone (ES-7 built). May it start? Recommend: yes.
   Your answer (Eve, 2026-12-19): b. The record hash `Rec` (D-1276) is built AFTER the `from:` slices, once, on the final place model (the audit steps live at places).

249.22 **TEMPLATE-VERSIONING-V3** (yes/no): after D-1062 (content decides the session) is the version label of D-1029 still wanted? Recommend: no, drop it (the content hash does the job).
   Your answer (Eve, 2026-12-19): a. Drop the label rule of D-1029 (refusing a template whose content changed while its label did not); D-1062 (content decides the session) stands. `info.version` may stay as an optional free label that is shown and not checked. READING of the last part, flagged.

249.23 **SESSION-NEW-WITHOUT-DELETE** (yes/no): the main part is done by D-1061. Keep only "convert a session later" and "log of template changes" as one small deferred task? Recommend: yes.
   Your answer (Eve, 2026-12-19): a. Keep only "convert a session to the new template later" and "log of template changes" as ONE small deferred task; decide when the `from:` build is done (audit steps live at places).

249.24 **AUDIT-FOLDER-WARNING-AND-DOCS** (yes/no): no audit recipe file exists any more (D-1292). Keep only the warning text in the Session docs? Recommend: yes.
   Your answer (Eve, 2026-12-19): old premise (no audit folder, D-1280, D-1292): rewrite the task to keep only the warning text in the Session docs. READING, flagged: she said old tasks that do not fit are rewritten or dropped.

249.25 **STUDY-RECIPE-VERSIONS** (yes/no): sessions keep their own copy (D-1034) and the export holds the original (D-1292). Close the study? Recommend: yes.
   Your answer (Eve, 2026-12-19): close STUDY-RECIPE-VERSIONS (deprecated: D-1034 session keeps its own copy, D-1292 export holds the original; scout-verified).

249.26 **STUDY-RECIPE-PLACES** (yes/no): still wanted after the BLUEPRINT rebuild (D-1144)? Recommend: close; re-ask if a need appears.
   Your answer (Eve, 2026-12-19): close STUDY-RECIPE-PLACES (deprecated: D-1144 overtook it; re-ask only if a need appears).

#### BLUEPRINT and TEST_LAB

249.27 **RECIPE-UPLOAD-HANDLER-OVERWRITES and INGESTION-DISPLAY-NAME-AS-LAUNCH-VALUE**: the dead upload handler (`btn_ingest` is in no UI file). Options: delete it / give it a button with the D-0390 refusal / leave it guarded by the test. Recommend: delete.
   Your answer (Eve, 2026-12-19): a. Delete the dead ingest handler (`app/handlers/ingestion_handlers.py`, its registration at `app/src/server.py:276`, the CSS rule `config/ui/theme.css:183`, the doc and UML mentions, the guard test `test_ingestion_handler_reachability.py`; check `test_recipe_file_authority.py:36` and the `@deps`/dependency index). Verified not used: the panel was removed on 2026-05-01 (commit fd6dea2c); recipes now come by bundle import and BLUEPRINT, the default datasets of a recipe are in `<recipe>.data.yaml` (D-1022). Closes RECIPE-UPLOAD-HANDLER-OVERWRITES and INGESTION-DISPLAY-NAME-AS-LAUNCH-VALUE with the deletion.

249.28 **TESTLAB-REVIEW-1**: TEST_LAB is rebuilt (D-1187, TL1 to TL10). Close the 15 fixes the rebuild covers and list the rest as new TL tasks? (yes/no) Recommend: yes.
   Your answer (Eve, 2026-12-19): close the 15 fixes of TESTLAB-REVIEW-1 that the rebuild (D-1187, TL1 to TL10) covers; list the rest as new TL tasks (scout-verified; the coordinator lists which are covered). READING, flagged.

249.30 **BLUEPRINT-GLOBAL-PICTURE-1** (yes/no): maybe moot (the design is now `spaces/BLUEPRINT.md`). Close? Recommend: yes.
   Your answer (Eve, 2026-12-19): close BLUEPRINT-GLOBAL-PICTURE-1 (deprecated: the design is `spaces/BLUEPRINT.md`, D-1260).

249.31 **BP-FORM-THEME-FIELDS**: it depended on the old form line. Rewrite on the new BLUEPRINT forms, or keep until you see the theme snippet? Recommend: rewrite on the new forms.
   Your answer (Eve, 2026-12-19): yes. Keep the feature, rewrite BP-FORM-THEME-FIELDS on the NEW BLUEPRINT forms (`libs/utils/src/utils/recipe_forms.py`; the old form file and BP-FORM-FIX are gone) and do it LATER, after the `from:` and plot-component rename migration (themes are plot components, renamed `plotnine_theme_*`). D-0243 and D-0244 stand.

249.32 **AGENT-PROBE-1** (yes/no): no start probe is in the code; the helper was redesigned (D-1157, D-1300). Close as moot? Recommend: yes.
   Your answer (Eve, 2026-12-19): yes, close AGENT-PROBE-1. Verified: no start probe in the code path; `available()` (`app/blueprint/helper_adapters.py:113-125`) has no caller outside tests; a missing `claude` command shows as "not installed" at "Ask Claude" (`helper_adapters.py:136`); the helper was redesigned (D-1157, D-1300).

249.33 **TB-W**: read the "Stack batches" words in `TEST_LAB.md`; they block TB3. Say when you can.
   Your answer (Eve, 2026-12-19): reads the words of "Stack batches" (`spaces/TEST_LAB.md:394`). Sentence 1 CHANGE: not every file of a folder is wanted; the user must select files by a name PATTERN, for example `*_summary.tsv` selects all the summary files, and can add other tables, for example `*_cgMLST.tsv`. (Flag: this reopens in part D-1230, "a type is the exact same file name in every batch, no part of a name is dropped"; a pattern defines a type instead. Open for the design: a pattern that matches two files in one batch.) Sentence 2 CHANGE: the message names the batch (the folder) that lacks the column. Sentence 3 yes. Sentence 4 ok. Sentence 5 ok. Sentence 6 ok (reworded to match the order of work in 4). READING, flagged: the words are confirmed after these two changes; TB3 waits for the pattern design. LATER (2026-12-19, in the coordinator chat): the pattern study asked two points and she answered: Q1 a (a pattern that matches two files in one batch: she picks one, the screen names both with their number of rows, nothing is stacked before she picks, the pick is logged); Q2 the files of a batch lie directly in the batch folder (no subfolders).

249.35 **RECIPE-NAME-RULE and WRITE-TEST-AT-START**: still wanted? Recommend: narrow RECIPE-NAME-RULE to a check in the upload and the BLUEPRINT save only (the writers it names are gone); keep WRITE-TEST-AT-START as it is.
   Your answer (Eve, 2026-12-19) on RECIPE-NAME-RULE: b. Drop the rule: there is a better way now (the session keeps its own copy of the recipe, D-1034; the export holds the original, D-1292). Flag: this reverses the naming-convention part of D-0437 and D-0441 (b) and D-0390 (`name_date`, refusal of a same-name upload; the upload handler is deleted). READING, not asked: no `name_date` check is built and no shipped recipe is renamed. WRITE-TEST-AT-START: a. Split it: build now, as a small task, a plain error at every first write (sessions folder blank page `app/src/server.py:149`, `app/modules/session_manager.py:274`; export blaming Quarto `app/handlers/export_handlers.py:2070`; bootloader clean-up `app/src/bootloader.py:201-216`; bundle import), with no switch; the optional write test (D-0440, D-0441, off by default, with the conditions of the security check) stays a later task for when a deployment asks; the eight open choices wait.

249.36 **RECIPE-SIMPLE-LINEAGES**: a rule of thumb only. Options: move to the recipe-maker guide and close / drop. Recommend: move to the guide.
   Your answer (Eve, 2026-12-19): a. Move the rule of thumb into the recipe-maker guide (with GUIDES-267-RULES-1) and close RECIPE-SIMPLE-LINEAGES; keep the ST22 Anchor table as the worked example of a complex lineage where Try must be checked.

249.37 **DATA-ENGINE-STEP-COMPILER** (yes/no): still wanted after the one-form audit recipe (D-1280, D-1292)? Recommend: no, drop.
   Your answer (Eve, 2026-12-19): a. Drop DATA-ENGINE-STEP-COMPILER. Verified: the piece exists as `utils.t3_translator` (`translate_t3_node`), used by the audit places and the export; D-1278 corrected the 2026-11-12 "ok"; D-1280 and D-1292 removed the two-list form. If the translation needs describing, it is described once in `data_engine.md` under its real name when that page is updated for `from:`.

#### Gallery

249.38 **GALLERY-CHART-TYPE-AXIS and GALLERY-TAXONOMY-REVIEW** (yes/no): they overlap and D-0892 gave the axis choice to the data-science and statistician panels. Merge into one panel task? Recommend: yes.
   Your answer (Eve, 2026-12-19): a. Merge GALLERY-CHART-TYPE-AXIS and GALLERY-TAXONOMY-REVIEW into ONE panel task: the data-science and statistician panels (D-0892) review all axes together, including the new Chart type axis (D-0398), and bring her one table; no recipe changes before she reads it; the 34 Gallery recipes are edited once, AFTER the `from:` and rename migration (READING, flagged: the order after the migration was my proposal, accepted with her "a").

249.39 **GALLERY-VERIFY-ALL-34** (yes/no): do D-0900 to D-0919 count as the critical pass? Recommend: no; a short statistician pass on tags only (GALLERY-TAG-CHECKS).
   Your answer (Eve, 2026-12-19): a. Close GALLERY-VERIFY-ALL-34 as DONE (2026-11-21: all 34 verified read-only, 18 judged wrong or misleading by at least one viewpoint; table `tmpAI/panel/gallery_verify/TABLE_FOR_THE_OWNER.md`). The table is the input of the merged panel task (249.38); the 18 examples are corrected once in the single pass after the migration, and she sees each changed picture first (D-0401). The tag check stays in GALLERY-TAG-CHECKS. Note: D-0900 to D-0919 are example decisions, not verification passes.

249.40 **HELP-BESIDE-THE-SCREEN-STUDY** (yes/no): a study only; the help is a modal today. Still wanted? Recommend: no.
   Your answer (Eve, 2026-12-19): REVERTED her own "a": the help works correctly as a popup (the present modal window); keep it as it is. No drawer is built and the audit-mode cover question falls away. READING, flagged: D-0404 (a small mark with the meaning of each Gallery filter term, from the generated source) is a separate decision and stays unless she says otherwise. The study table stays as the record.

#### Release and deployment

249.41 **Three branches built, not merged**: `task/bp-after-s21` (retires cytoscape and dagre), `task/release-anthropic-zip` (Windows long paths), `task/alerts-per-space`. Merge order? Recommend: bp-after-s21, then alerts-per-space, then release-anthropic-zip with its tests.
   Your answer (Eve, 2026-12-19): drop `task/bp-after-s21` and `task/alerts-per-space` from the list (the branches do not exist, scout-verified from .git; coordinator to confirm with git). Only `task/release-anthropic-zip` remains; its merge status is checked with git before any merge.

249.42 **V1-B-RENAME and VIZ-PARITY-30-1** (yes/no): 43 plotnine names are still not registered; the impact list waits for your yes. Read it and say yes or no.
   Your answer (Eve, 2026-12-18): yes. She accepts the impact list (`.claude/design/viz_rename_impact_2026-11-15.md`: 191 components, 123 `plotnine_`, 46 `modif_`, 22 `step_`; about 3,284 lines to change) and the rename is built TOGETHER with the `from:` change, in one migration of the recipes (a). Pictures must stay identical (a test proves it); old names refused with 'did you mean'.

249.43 **INTERPRETER-ONE-PYTHON-1, ONE-PYTHON-TOMBSTONE-1, ONE-PYTHON-RULE-WORDING-1**: the branch `task/one-python` is gone and the code still needs `runtime.python_interpreter`. Options: rebuild now / drop / keep waiting. Recommend: rebuild after the release work; the rule wording needs your word.
   Your answer (Eve, 2026-12-19): old: the branch `task/one-python` is gone (deleted by D-1047); drop the branch references. The decision D-0263 (remove the interpreter key) is still not built (`app/src/bootloader.py:1159`); the rule wording still needs her word. READING, flagged; to ask later.

249.44 **VIZ-RENAME-BUILD-ORDER** (yes/no): the condition "before BLUEPRINT writes recipes" is overtaken. Drop the condition and wait only for your yes on the impact list? Recommend: yes.
   Your answer (Eve, 2026-12-18): yes. The condition 'before BLUEPRINT writes recipes' is dropped; the rename is built together with the `from:` change (see 249.42).

249.45 **Studies that waited for "demo condition lifted" (D-1293)**: RECIPE-PRODUCTION-TESTING-STUDY, SESSION-DEFAULT-DATA-RESTORABLE-STUDY (now closed as moot), RECIPE-SWITCH-AUDIT-RECIPE (closed), DEPLOYMENT-MODEL-REVIEW, DOC-HOUSEKEEPING-2026-12, PIPELINE-PATHS-GALAXY: go now / later / drop for the rest. Recommend: go for DOC-HOUSEKEEPING-2026-12 and RECIPE-PRODUCTION-TESTING-STUDY; later for DEPLOYMENT-MODEL-REVIEW and PIPELINE-PATHS-GALAXY.
   Your answer (Eve, 2026-12-19): RECIPE-PRODUCTION-TESTING-STUDY, DEPLOYMENT-MODEL-REVIEW and PIPELINE-PATHS-GALAXY: later, AFTER the reformatting of the recipes and the recipe spec is done (too early now). Refined later the same day: these studies are done only when she is sure the app does what it is supposed to do, so AFTER the refactors and after she has inspected BLUEPRINT and TEST_LAB for changes. DOC-HOUSEKEEPING-2026-12: will need to be done (go; READING, flagged: timing not stated, the task is small and independent of the reformatting).

249.46 **DEPLOYMENT-NO-USER-STUDY, DEPLOYMENT-READ-WRITE-STUDY, DEPLOYMENT-STANDARD, RECIPE-PLACES-SAFE-STEPS**: later work (D-1225, W6, `deploy_simple`, D-0767) may have closed them. Recommend: a scout lists what each still lacks, then you close them. For DEPLOYMENT-STANDARD you also confirm or strike the statements added by D-0417, D-0429, D-0431.
   Your answer (Eve, 2026-12-19): ok. DEPLOYMENT-NO-USER-STUDY, DEPLOYMENT-READ-WRITE-STUDY and DEPLOYMENT-STANDARD: later, after the reformatting of the recipes and the recipe spec, together with DEPLOYMENT-MODEL-REVIEW; the added statements of D-0417, D-0429, D-0431 are asked then. RECIPE-PLACES-SAFE-STEPS: closed (its study was replaced by the READ-WRITE study; BLUEPRINT has its own sessions folder, D-1144). The studies and tables are kept.

249.47 **PROTOTYPE-SAFE-SHARING-STUDY and PANEL-SECURITY-AGENT**: the portable release and the container exist. Recommend: close the study, keep the security agent. (yes/no for each)
   Your answer (Eve, 2026-12-19) on PROTOTYPE-SAFE-SHARING-STUDY: a. Split it: close the sharing-options part as done (portable release and container image with smoke scripts exist); keep ONE task, the security review that no malicious code runs through a recipe (the `eval` of `libs/utils/src/utils/formula_check.py:522`, what a recipe can reach; guardrail G10, `home_guardrails.md:109`, "a known gap, not re-verified"). PANEL-SECURITY-AGENT: a. Create it (D-0697): a builder writes `.claude/agents/panel-security.md` on a branch like panel-statistician (Sonnet, read-only, web search); the MERGE waits for her word typed in the coordinator session; the guard and `CLAUDE.md` lines are prepared for her agreement, not changed before. Its first job: the recipe `eval` review (G10).

249.48 **PYPI-INVESTIGATE** (yes/no): drop from the list (D-0441 keeps it in the ledger)? Recommend: yes.
   Your answer (Eve, 2026-12-19): a. Drop PYPI-INVESTIGATE from the task list; the decision stays in the ledger (D-0441, deferred); a task is created again if a need appears.

#### Branches, records and clean-up

249.49 **PLOT-ID-BRANCH-VERIFY and PARKED-BRANCHES-KEEP-OR-DELETE** (yes/no): there is no check across recipes (D-0771, D-1168). Delete the branch `task/plot-id-across-recipes`? Recommend: yes. (D-1047 already deleted the other parked branches and says Eve expects this one deleted after a check.)
   Your answer (Eve, 2026-12-19): yes. Delete the branch `task/plot-id-across-recipes` and close PLOT-ID-BRANCH-VERIFY and PARKED-BRANCHES-KEEP-OR-DELETE. DONE by the questions session after her yes (branch checked first with git: 2 commits ahead of dev, implementing D-0534, replaced by D-0771 and D-1168; no remote copy; no worktree): branch deleted, tip fdc6380f, restore line added to `.claude/logs/branches_deleted.md` (uncommitted). The other three parked branches were already gone.

249.50 **PERMANENT-DOCUMENTS-OUT-OF-TMP, LEDGER-ADD-COMMAND (an `add` command for the ledger script), HANDOFF-ARCHIVE-TRACKED-OR-NOT (track the handoff archive?), SCRATCH-TRASH-EMPTY (what to keep from `.claude/logs/scratch_sort_2026-11-25/KEEP_LIST.md`)**: four small choices, none blocks work. Answer each in a word.
   Your answer (Eve, 2026-12-19): 1 and 2 as recommended (READING, flagged: she answered only 3 and 4 and did not object to 1 and 2): 1. PERMANENT-DOCUMENTS-OUT-OF-TMP closed as done (the permanent documents are in `.claude/design/studies/scratch_records_2026-11/`). 2. LEDGER-ADD-COMMAND: build an `add` command in `decision_ledger.py` (one way to write a line, total updated); no pre-commit hook. 3. HANDOFF-ARCHIVE-TRACKED-OR-NOT: NOT tracked. Not every old thing is kept, because old material can interfere with the new work now; the archive stays git-ignored and old handoffs may be cleaned (the coordinator judges what is still useful). 4. SCRATCH-TRASH-EMPTY: the coordinator evaluates what is still needed and what is to be trashed in `tmpAI/trash_2026-11-25/` and the unclear entries of `.claude/logs/scratch_sort_2026-11-25/KEEP_LIST.md`, and asks her only when uncertain.

249.51 **Rule and ADR sentences needing your double confirmation** (yes/no): DOC-JOIN-CAST-1, TEXTS-OUT-OF-DATE-AFTER-SLICE-A/-B, ONE-PYTHON-RULE-WORDING-1. Approve the corrections in one batch? Recommend: yes.
   Your answer (Eve, 2026-12-19): the rules and ADR texts must be brought up to date with the rules that apply NOW: find which new rules apply (the decisions in force today, in the ledger) and update the texts. READING, flagged: DOC-JOIN-CAST-1, TEXTS-OUT-OF-DATE-AFTER-SLICE-A and -B are replaced by one review of the rule files and ADR texts against the decisions in force today; the agents bring her the exact old and new sentences, and a rule or ADR changes only after her yes (double confirmation, as the project rule says); the `from:` and one-mode changes will change many of these texts again, so the order is the coordinator's to propose. ONE-PYTHON-RULE-WORDING-1 stays a separate later question (D-1546).

249.52 **TEXTS-FOLLOW-UP and ADRS-FOR-DECISIONS-WITHOUT-ONE**: the owner-left texts of 2026-11-20 (probably closed) and your choice between history and ADRs. Recommend: a scribe re-checks the first; you choose for the second (ADR per decision / the ledger as the only record, as D-1260 says for the ledger).
   Your answer (Eve, 2026-12-19): a, in her own idea: keep ONLY the decisions in force. A replaced decision leaves the live ledger and the ADR log; the commit message lists what was removed and by what it was replaced (`removed D-xxxx, replaced by D-yyyy`); history stays in git. Her reason: only current decisions help detect inconsistencies and avoid errors in the app. Consequences agreed (measured): 41 fully replaced ledger lines leave; 63 partly replaced lines are cut to the part still in force; each replacing line keeps its "replaces D-xxxx" note; the ADR log (109 ADRs, 30 marked `Superseded by`) follows the same rule; 235 files cite a replaced number and are fixed in ONE planned migration with a dry-run list first (the ledger check, which fails on a cited number that does not exist, finds them). This REOPENS D-1260 ("replaced lines are marked") and `rules_legacy_management.md` 2b (an ADR entry stays marked `Superseded by`; the ledger and ADR log are the exception named there). ADRS-FOR-DECISIONS-WITHOUT-ONE is therefore closed (no new ADRs for old decisions); TEXTS-FOLLOW-UP folds into the rules review of 249.51. READING, flagged: the timing of the migration is the coordinator's to propose.

### 250. The New join form and the metadata (asked 2026-12-18)

When a recipe has a metadata table, should the "New join" form say that the metadata must also be chosen under "Join with these tables"?
- a. Yes: the form says it, so the user is not surprised by a missing join. Recommended.
- b. No: the form stays as it is; the check reports a missing metadata join.

Your answer (Eve, 2026-12-18): a. When the recipe has metadata, the New join form says under the field that the metadata is chosen there (the field becomes the `from:` list, 257.5).

### 251. A picked table that a plot reads directly, with no buttons (asked 2026-12-18)

A table that the open plot reads directly still draws that plot, with no buttons. D-1413 speaks of "another tab". Is that right?
- a. Yes, as built: the plot draws when its own table is picked. Recommended.
- b. No: show the empty-area sentence even for the plot's own table.

Your answer (Eve, 2026-12-18): a, as built. A table that the open plot reads directly draws that plot; D-1413 is about another plot's tab.

### 252. A double click outside the held plot's lineage (asked 2026-12-18)

After a double click on a table outside the lineage of the held plot, HOME forgets the held plot. "Show" now takes the double-click path. Is that right?
- a. Yes: the double click is the new choice, and the old plot is forgotten. Recommended.
- b. No: keep the held plot, and show the table below it, as for a click inside its lineage.

Your answer (Eve, 2026-12-18): a, as built. A double click on a table outside the held plot's lineage is a new choice; the held plot is forgotten. The Show button takes the same path.

### 253. The slow test SLOW-EXPLORATION-APPLY (asked 2026-12-18)

The test takes 992 s. 57 % of it is the deliberate idle check over four setups.
- a. One setup per change; all four in the full run. Recommended: the full run keeps the whole check, the short tests stay fast. About 57 % moves out of the short runs.
- b. Share the app for the short tests: about 7 % saved, with a risk that state carries over between tests.
- c. A shorter settle window: weakens the check.

Your answer (Eve, 2026-12-18): a. One setup per change in the short runs; all four setups in the full run.

### 254. An indented trailing comment in BLUEPRINT (asked 2026-12-18)

A minor edge: an indented trailing comment of the previous section moves with the next section when a section is added (`add_key`). Fix it, or accept it?
- a. Fix it: the comment stays with its section. Recommended.
- b. Accept it: write it down as a known limit.

Your answer (Eve, 2026-12-18): a. Fix it: an indented trailing comment stays with its own section when a section is added.

### 255. The second line of the data-changed notice (asked 2026-12-18)

After an upload, two lines show. The first is the upload's own line: "N file(s) imported and kept by the app; your own files were not changed. Plots are refreshing now. <file -> tables>. This data is a session of its own". The second line says: "A source data file of this project changed. The tables and plots are rebuilt from the new files. Suggestion: check the new values in the data table." The two lines differ: the second adds the suggestion. The second line also appears after a Restore, after loading the example data and after a session import.
- A. Drop the second line only after an upload. This needs a new signal from Data Import to HOME.
- B. Drop the second line for every cause, and make each action's own line say that the data changed, with the suggestion. This follows the rule "one action, one line". Recommended.
- C. Drop it after an upload and put the suggestion into the upload line; keep it for the other causes.
- D. Keep both lines as they are.

Your answer (Eve, 2026-12-18): D, keep both lines as they are. Her 249.9 answer ('drop the second') rested on the two lines being identical; they differ (the second adds the suggestion), so 249.9 no longer applies.

### 256. A data file that ends with two blank lines (asked 2026-12-18)

A data file that ends with two blank lines gets an extra row in which every value is missing. One trailing newline is fine. The cut-or-ragged file tests found this (`libs/ingestion/tests/test_cut_and_ragged_files.py`, marked as a known failure for now).
- A. Refuse the file and name the line. Nothing changes a result silently. Recommended.
- B. Drop the blank lines at the end silently.
- C. Leave it as it is.

Your answer (Eve, 2026-12-18): A. Refuse the file and name the line (consistent with 249.7).

### 257. The `from:` recipe format: the open design points (asked 2026-12-18)

The design study is done: `.claude/design/studies/from_keyword_2026-12/DESIGN.md`, section 0 holds the 15 points with their options. Three viewpoints (scientist, architect, user) read it and agree with every recommendation (`tmpAI/panel/from_keyword/scientist.md`, `architect.md`, `user.md`). The build (10 slices) waits for these answers; only slice S0 (recording today's values, so that later slices prove that no value changed) runs now.

257.1 Where do the steps go when a table has only some tiers? Steps that prepare one plot go in a named T3, and a named T2 is made only when several readers share the steps. Your reading (the next tier after the last one the table has) is the other option.
Recommendation: the one-plot rule (option b). It keeps the meaning of the tiers, and the stored tables keep their values.
Your answer (Eve, 2026-12-18): option a, with the sharing rule. Steps unique to one plot go in the tier that is empty before the plot (the next available: a named T2 when the table has only T1, a named T3 when it has a T2). Steps shared by several plots go in the lowest tier that still lets all of them work; repeated steps are regrouped there and written once. The order in the recipe is steps, more steps, plot; the plot comes last and only draws. The last table before a plot shows the data the plot uses.

257.2 A named place without `ui_label`: an error or only an advice?
Recommendation: an error, as for a group and a plot.

Your answer (Eve, 2026-12-18): error. A named T2 or T3 without `ui_label` is refused, as for a group and a plot.

257.3 Where are the named T2s and T3s written in the YAML? Inside their table, under `tier2:` and `tier3:`, or in a separate flat list with `from:`?
Recommendation: inside their table, so the table and everything made from it stay together.

Your answer (Eve, 2026-12-18): inside their table, under `tier2:` and `tier3:`.

257.4 Does a source table write `from:`? Its `source:` block already says what it reads. Your word "every place" (D-1424) would say yes.
Recommendation: no, the `source:` block is enough. Please confirm, because this reads D-1424 narrowly.

Your answer (Eve, 2026-12-18): A, keep `source:`. A source table writes no `from:`. `source:` marks where the lineage starts; `from:` always names another place of the recipe. (She asked first whether to harmonize; the recipe names no file, D-0967, so a `from:` there could only be the fixed word `file`.)

257.5 A joined table: does it write `from: [A, B]` instead of `ingredients:`? The first name is the table the others are joined onto.
Recommendation: yes, one word for "what this place reads" everywhere, as D-1424 asks. The same form field is used by your question 250.

Your answer (Eve, 2026-12-18): yes. A joined table writes `from: [A, B]` and replaces `ingredients:`. The first name is the table the others are joined onto.

257.6 Must a named T2 write `from: <its table>`, although it can only read its own table?
Recommendation: yes, required and checked, so that the file can be read alone.

Your answer (Eve, 2026-12-18): no. A named T2 does not write `from:`: it sits inside its table and can only read that table, and a place does not read itself. The question was badly formed (the coordinator's recommendation 'required' is NOT taken). `from:` is written only where a place could read something else: a joined table, a named T3, a plot.

257.7 Where does an audit step for one plot go? Today it goes on the plot's own tier 3, and a plot holds no data steps any more (D-1426). Option a: the user writes it at the T3 the plot reads, which then changes every plot that reads that T3. Option b: the audit copy adds its own named T3 for that plot and points the plot's `from:` to it. Option c: the audit recipe keeps steps on the plot.
Recommendation: option b. Option a removes a capability; option c breaks D-1426.

Your answer (Eve, 2026-12-18), in her words rephrased: option b, with this rule. An audit step always lives at a PLACE, never on a plot. It is added after the steps the place already holds (already decided). To avoid changing a shared place, the user can add the step in an EMPTY place, which the audit creates when it does not exist, only to hold the steps: for a plot it is the tier empty before the plot (e.g. a T3 before the plot), reading the place the plot read, and the plot's `from:` then points to it. A step added at a shared place changes every plot that reads it (the screen lists them). Steps on a plot itself (for example aesthetic changes) are NOT built and are not part of this answer. The `Reading` that she called 'right' was the coordinator's restatement; she added the words above.

257.8 Which files does the export write for the data of a plot? Option a: one file per named place (`<table>/T3_data_<name>.tsv`), and the README says which file each plot reads. Option b: both the place files and a copy per plot.
Recommendation: option a (D-1430). It replaces the per-plot file of D-1269; please confirm.

Your answer (Eve, 2026-12-18): a, with two changes. One file per NON-EMPTY named place (a place with no steps writes no file). The file name has no `_data`: the tier says it is data, e.g. `<table>/T3_<name>.tsv` and `<table>/T2_<name>.tsv`. The README says which place each plot reads.

257.9 An old session or an old export bundle that the app still finds: refuse it with one plain line, hide it silently, or delete it at start?
Recommendation: refuse it with one plain line ("saved by an older version of the app; it cannot be opened"). The line already exists for format 10.

Your answer (Eve, 2026-12-18): refuse with one plain line, as already decided for now. It does not matter much: the sessions can be reproduced, and the app is still in development; she will look again after. She notes that the shorter file names (257.8) also help against long names on Windows.

257.10 Are relative data paths changed in the same change? Sessions break anyway, so one break is better than two.
Recommendation: yes, in the same change (D-1437 says "consider").

Your answer (Eve, 2026-12-18): yes, in the same change if possible (one break instead of two).

257.11 What name does HOME's data choice show? "T3: <name>" (D-1427) or the `ui_label` (D-1429)?
Recommendation: "T3: <ui_label>", with the id on hover. Please confirm.

Your answer (Eve, 2026-12-18): tier plus `ui_label`, e.g. `T2: <ui_label>` and `T3: <ui_label>`, with the id on hover. This covers named T2s too (D-1427 and D-1429 are reconciled this way).

257.12 Two joins that repeat each other (the same first steps): merge them into one joined table with two named T2s, so that the steps are computed once, or keep them as two tables?
Recommendation: merge for cgmlst_hamming, where the first steps are identical and no value changes. Your private recipe is yours to decide: its two tables differ in their last 5 steps.

Your answer (Eve, 2026-12-18): merge if possible, but a repeat can be voluntary for another reason, so it is not forced. READING, flagged (not her words): merge `cgmlst_hamming`; for her private recipe merge the identical first part where nothing else asks for two tables, and tell her each case before changing it; in general the migration lists the repeated steps it finds and merges only where nothing says the repeat is wanted.

Added by Eve (2026-12-18), with 257.13: the merge is fine in the demo apps (her words: 'you can merge in our demo apps').

257.13 One name space per recipe for the ids of named places? A named T2 or T3 id is unique among all table, join and named-place ids of the recipe, so `from:` never needs a table prefix. Plot ids stay in their own name space.
Recommendation: yes, one name space.

Your answer (Eve, 2026-12-18): one name space per recipe. A table, joined table, named T2 and named T3 have unique ids; plot ids stay separate.

257.14 The names of the new places: the migration proposes a name for every new named T2 and T3. Names are reviewed later with you (D-1427); this is a list to read, not a choice to make now.
Recommendation: read the list when the migration is ready.

Your answer (Eve, 2026-12-18): the data scientist agent (`panel-scientist`) chooses good, readable names for the demo recipes' new places and for their `ui_label`; she fixes them afterwards.

257.15 May two plots read the same named T3? Already decided by D-1419 (a T3 may be shared by several plots): no answer needed unless you want to change it.
Recommendation: keep D-1419.

Your answer (Eve, 2026-12-18): no change; keep D-1419 (a named T3 may be shared by several plots).

Your answer 257.1 (D-1450) changed the study; these points come from that update.

257.16 Shared steps on a table that already has a T2 (study section 5.5 i). A shared step that is needed by several plots, when the table already has a named T2, has no lower place that serves all of them.
Decided lines: D-1428 (there is no T4; a repeat is allowed only when no lower place serves every reader, and each kept repeat is listed with its reason); D-1450 (the sharing rule, your answer 257.1).
Options: (1) repeat the shared steps in each plot's named T3 and list each repeat with its reason. (2) Add the shared steps at the end of the existing named T2, but only when no other reader sees that T2; repeat otherwise. (3) Allow a T4 (not decided; D-1428 says there is none).
Proposal of the study: (1) as the default, and (2) only when the T2 has one reader, because moving steps into a T2 changes what every other reader of that T2 sees. No shipped recipe is affected.
Your answer (Eve, 2026-12-18): two plots can read the same named T3 (D-1419). The shared step goes into one named T3 after the existing named T2, read by both plots: no repeat, no T4. FLAG (coordinator's addition, not her words): if each plot also needs its own further steps after the shared step, no place is left; those steps are then repeated and listed with their reason (option 1), unless she decides otherwise.

257.17 The ST22 plots multi_resistance_by_country and multi_resistance_by_source (study section 5.5 ii).
Facts: both read ResFinder_with_metadata. They are the same 9 steps, except the column named in step 1 (polars_fill_null on country or source). Step 2 (polars_unique on sample_id, keep: first, maintain_order: true) is the same in both, but it stands after the step that differs.
Decided lines: D-1428 (shared steps are regrouped and written once), D-1450.
Options: (a) Keep two named T2s, and list the repeated step with its reason. (b) Move step 2 before step 1, so that it becomes one shared named T2. Counts with (b): 2 named T2s and 7 named T3s, instead of 3 named T2s and 5 named T3s.
Status of (b): a reorder of steps. Reasoned to give the same rows, not run. The proof would be the golden values of S0 (the sha256 of both plot tables must stay equal).
Proposal of the study: none is given as a default. The move needs your yes; nothing is moved silently. Without your yes, option (a) stays.
Your answer (Eve, 2026-12-18): b, the logic of the directed graph decides. The rule: a change that must reach all descendants is added at the node; a change that must reach only some descendants is added at those descendants. So the shared step (step 2) moves into one shared named T2 and each plot keeps its own named T2 for its own steps. Safety (coordinator's addition, not her words): the sha256 of both plot tables must stay equal; if not, the move is reverted and the repeat is kept with its reason.

257.18 A named T3 that reads the T1 directly (study section 5.5 iv).
Decided lines: D-1429 allows a named T3 from the T1 when there is no T2. The rule of D-1450 never produces it: a step unique to one plot goes into the next available tier, which is a named T2 when the table has only T1.
Options: (a) BLUEPRINT does not offer it; the check still accepts it when it is written by hand. (b) The check refuses it.
Proposal of the study: (a). You may prefer (b).
Your answer (Eve, 2026-12-18): b, the check refuses it. The tiers are successive levels of nodes: there is no third-level node without a second-level node. A tier with no steps equals the tier before it (T2 = T1, T3 = T2). A named T3 reads a named T2 and cannot skip a level; a table with no named T2 gets a named T2 for the steps (257.1). The refusal message tells the recipe maker to write the steps as a named T2.

257.19 CONFIRM: "T2: <name>" in HOME's data choice (study section 9.1).
Covered by your answers 257.11 and 257.8 (D-1468, D-1461, D-1458).
Decided lines: D-1427 names only "T3: <name>" for HOME's data choice. D-1429 says HOME shows the ui_label wherever the user picks a place.
Reading to confirm: the study extends D-1427 to named T2s, because under D-1450 a named T2 can hold the data of one plot.
Options: (a) One entry "T2: <ui_label>" per named T2 of the table, with the id on hover. (b) Named T2s appear only in the lineage, not in the data choice.
Proposal of the study: (a).
Your answer (Eve, 2026-12-18): confirmed, covered by 257.11: `T2: <ui_label>` and `T3: <ui_label>`, id on hover.

257.20 CONFIRM: the stored label changes from s3 to s2, with one rebuild (study section 7.5).
Decided lines: D-1450 moves the steps of a plot into a named T2, so the stored key of that table changes its label from s3 to s2. The hashes do not change: the same steps and the same engine give the same values.
Reading to confirm: the relay says you accepted "s3 to s2" and the one rebuild when you chose a (channel M-eve-257.1). Line D-1450 does not record those two points; the study states them here as a consequence for you to confirm.
Consequence: the engine's cache version rebuilds every stored table once; the label change adds no extra rebuild.
Your answer (Eve, 2026-12-18): confirmed. The stored label changes from s3 to s2 with one rebuild. She notes that the hashes to calculate follow the directed graph of the places (a stored key is the hash of a place and its parents).

257.21 CONFIRM: a data file per named T2 in the export, named `<table>/T2_<name>.tsv`, as D-1430 does for a named T3 (study section 8.1).
Covered by your answers 257.11 and 257.8 (D-1468, D-1461, D-1458).
Decided lines: D-1430 (the file of every named T3 is always exported, named from its id).
Reading to confirm: the study extends D-1430 to named T2s.
Options: (a) Every named T2 is exported too, as a file of its own. (b) Only named T3s are exported.
Proposal of the study: (a).
Your answer (Eve, 2026-12-18): confirmed, covered by 257.8: one file per non-empty named place, named without `_data`: `<table>/T2_<name>.tsv`, `<table>/T3_<name>.tsv`.

Flags for you to see before you answer:
(a) A step at a shared T3 changes every plot that reads it, so the screen must list its readers before an edit.
(b) A plot that has no steps today reads its table's T2 without saying so: its new `from:` must name that T2, or its data changes. The per-plot comparison guards this, and it also runs on your own demo recipes (their values are kept outside git).
(c) Relative paths (257.10) keep the sha256 of each file but drop its original folder path.
(d) Your 4 saved sessions are of the old format and would be refused after the change. You delete them yourself; agents never write in USER_DIRECTORY.
(e) 257.1 is answered (D-1450, option a with the sharing rule; it closes the open point of D-1443). 257.4 reads D-1424 narrowly. Please confirm 257.4.

Your answer (Eve, 2026-12-18): all 257 points answered above. Flags: (a) answered by the graph rule (257.7, 257.17): a step at a node reaches its descendants, the screen lists the readers; (b) the per-plot comparison guards it, as proposed; (c) accepted with 257.10; (d) she deletes her old sessions herself; (e) 257.1 and 257.4 answered.

### 258. The lost column pick in the filter form, after a plot change (asked 2026-12-18)

Task text (FILTER-FORM-LOST-PICK-1, in tasks.md): a column picked right after a real change of columns, while the plots are being drawn, is lost. The builder's probe lost the pick 15 times out of 15 (switch plot tab, choose `year` 0 to 300 ms later). The cause is reasoned, not proven: the server cannot see a click that waits behind its running work.

DECIDED lines that bear on it: D-0893 (the filter form stays in the left Filters panel; the column drop is next to the table). D-1420 (tables and plots are separate places). Nothing decided says how a pick made during a redraw should behave.

Does it still make sense after the `from:` decision (D-1424 to D-1430)? Yes, most likely: the `from:` change moves which table a plot reads, not the filter form. Not verified by a run.

Options:
A. Accept it and document it: choose the column after the plot has loaded.
B. Make the app less busy on a plot change (a performance task). It narrows the window; it does not remove it.
C. Show a notice. The server would have to guess what was clicked.
D. A small piece in the browser that keeps the last pick across the redraw. It removes the loss, but the present rule excludes a client-side piece unless you allow it.

Recommendation (the builder's reasoning): A now, with B as a task. D only if you accept a client-side piece.

Your answer (Eve, 2026-12-18): A now: accept and document it (choose the column after the plot has loaded). She first asked how the app could be made less busy, 'if possible do it otherwise A'; the coordinator's worker then measures what runs after a plot tab switch and fixes the biggest part only if a cheap fix exists (B as a later task, reading flagged). No client-side piece (D).

### 259. The points of the five HOME and audit tasks (249.5) (asked 2026-12-18)

For each point: the DECIDED line that already answers it (checked in the ledger), then only what is still open. Nothing is closed before you have read this list.

1. HOME-MODE-SWITCH-SCROLL (tasks.md): keep the scroll position when switching Exploration and Audit? No decision found. Options: keep it, or start at the top. Open.
2. HOME-3B-SHOWN-TABLE-STEPS-PROVISIONAL (tasks.md): D-1420 makes a table a place. It does not say which steps the right panel lists for a shown table. Open: (a) only the steps at that table or above it; (b) also the steps below it.
3. HOME-STEP-BAR-FORM-IN-BAR (tasks.md): option (a) is answered by D-0893 (the form stays in the left Filters panel). Open: options (b) one form in the bar in both modes and (c) a two-phase mount. Both go against D-0893, so they need your word.
4. STEP-BAR-VISUAL-READING (tasks.md): no decision; it is your reading of the bar on screen (words, order, the fold-out, 1100 px wide). Open: your reading.
5. SLICE-B-POINTS-FOR-THE-OWNER (tasks.md), point by point:
   a. Data choice starts on T3: no decision. Open.
   b. A change of plot tab or source table removes the exploration filters: D-0311 covers the change of tier only. Open: should the plot-tab and source-table change clear them too?
   c. In Audit mode, "Send to Audit" and the column drop only while T3 is viewed: the column drop placement is covered by D-0893; the rest is not. Open.
   d. A restored session with audit steps opens Audit mode: answered by D-1435 (your answer 249.8). Covered; no question.
   e. The export record line "Screen view": no decision. Open.
   f. A static setup shows T3 where it showed T2: no decision; D-1420 changes when a table has a T3. Open; to rewrite after the `from:` change.
   g. The right sidebar lists exploration filters under "Active Filters": no decision. Open.
   h. The texts of the strip, the badges and the notices: no decision. Open: your confirmation.
   i, j, l. Sessions (a warning for a recipe edited since a save; the session list with cards of other recipes; the script `migrate_config_vocabulary.py --sessions`): these change with the `from:` change. Not asked now; to rewrite after it.
   k. A setup file with interactivity off and comparison on is refused: no ledger line found, code not read. Open: is the refusal wanted? (The check is not verified.)

Your answer (Eve, 2026-12-18), point by point:
1. Keep the scroll position when switching Exploration and Audit (HOME-MODE-SWITCH-SCROLL).
2. The right panel for a shown table lists the steps that correspond to that table (option a, as built); a new step is added after the table's own steps, so she modifies the table she looks at (for example adds a filter). READING, flagged: 'at that table or above it' stays as built; steps below it are not listed.
3. HOME-STEP-BAR-FORM-IN-BAR: the form stays in the left Filters panel (D-0893), and the button Try moves into that panel, to the right of '+ Add', on the same row and aligned. This changes D-0663 (a step bar above the data carrying Try): she says she never wanted the bar above the data to carry Try. The column drop keeps its own Try next to the table. READING, flagged (she did not say): the reason and 'Add to audit pipeline' stay in the bar. Not built.
4. STEP-BAR-VISUAL-READING: she asked whether the bar should go to the right panel or be information to save space; she chose option a: the reason and 'Add to audit pipeline' go to the right panel (the audit stack, next to the list of added steps); the centre keeps one information line (the step in words, the place, the reach); the trial result stays in the centre. She wants the information line to have its own light background colour from the palette, easy to read, so that it does not get lost in the middle. The colour is asked next. Her reading of the bar on screen is taken after this change. This also replaces the assumption of point 3 that the reason and Add stay in the bar.
4b. Colour of the information line: light teal `#d5efec` with text `#0b6358` (palette 1e), quiet: pastel and discreet, not intense (her words: 'pastel and discret not intense'): no bold, no strong border.
5a. The data choice starts on T3: keep as built. Every table has T1, T2 and T3 and then the plot; a tier without steps equals the one before it, so T3 always exists and is the last table before the plot (the data the plot uses). The coordinator's wording 'T3 is no longer always there' was wrong.
5b. A change of plot tab or source table removes the exploration filters, as built (as for a change of tier, D-0311): a filter belongs to the view it was built on.
5c. In Audit mode Try is the preview (so there is no separate preview Apply). The column drop works at any place she views (T1, T2 or T3) as an audit step at that place, not only while T3 is viewed; the old 'Send to Audit' button is removed (D-0663). READING, flagged: the coordinator's wording 'only while T3 is viewed' described slice B as built; it is checked against the code when the slice is built.
5e. No 'Screen view' line in the export record, as built (a test checks it is absent: `app/tests/test_export_unchanged_by_the_view.py`); the export does not depend on the view that was open.
5f. A static setup shows T3 where it showed T2: a, keep (T3 is always the data the plot uses). She also asks whether a setup could show no data table at all, only a plot: it can be done (a new app features flag, positive inclusion ADR-071; today the data panel is always created and only collapsible by hand). This is a REQUEST, not a decision: the coordinator proposes the flag name and which setups use it, and asks her.
5g. The right panel lists audit steps only; the exploration filters stay in the left Filters panel (not under 'Active Filters' in the right panel).
5h. The texts of the strip, the badges and the notices: no reading now. She asks for changes when she tests the UI after the build; no separate word list is needed.
5i, 5j, 5l: dropped as questions (they change with the `from:` format and are rewritten after it; nothing to decide). 5d: answered by D-1435. 5k (a setup with interactivity off and comparison on is refused): PARKED. She wants a study of ONE MODE (no Exploration/Audit toggle): see the channel block M-eve-interactivity-study. She wants to review the interactivity problem as a design discussion (see the channel block M-eve-interactivity); the refusal rule is not confirmed or changed until then.

### 260. The points of four tasks that may be covered by decisions (249.15) (asked 2026-12-18)

Only a list. Nothing is closed. CHECK-ON-SELECT stays open as it is (your answer 249.15).

1. CLEAN-SAVED-1 (remove saved versions made before the new engine; never source data): covered as a rule by D-0090 (DECIDED 2026-11-15). The work is not done yet. The `from:` change adds the removal of old sessions (D-1443, your answer 248.1), so the task needs a re-run after it. Question: close it as covered by D-0090, and keep the re-run as a step of the `from:` change?
2. SESSIONS-MANY-DATASETS (one recipe on many datasets; sessions with a comment; four questions): partly covered by D-0186 (changing data is not a failure; changing a recipe is). The four questions are not covered. The session format changes with `from:`. Question: rewrite the task after the `from:` change, or close it now?
3. STAT-FUNCTION-NONFINITE-WARN-1 (warn on infinite or NaN values in a function curve): covered by D-0275 (DECIDED: deferred until a recipe needs a function curve). Question: keep it deferred? Recommendation: yes.
4. RULE-SECTION-8-BROWSER-FILES (the browser command in the rules gives 4 of the 26 browser files): partly covered by D-0798 (the rule text now selects files by script). The rest of the section was not checked. A change of the rule needs your yes. Question: is the rule to be corrected to the script's list? Recommendation: yes; the builder checks the section first.

Your answer (Eve, 2026-12-18), point by point:
1. CLEAN-SAVED-1: close as covered by D-0090. Its purpose (hers): no old file and no test may read an old session or old stored result and make a test fail because of it (this happened before). She GIVES PERMISSION to remove her old sessions in the app (the old-format ones under the app folder; never source data, recipes, gallery assets or tracked files). Conditions from her: the recipes are adapted to the new specs, the app is retested, the tests are adapted where needed and checked that they run correctly. Coordinator's flag (not her words): do it only when the golden values that the per-plot comparison needs are saved outside git, and tell her in one line what was removed.
2. SESSIONS-MANY-DATASETS: close as superseded by the session register (D-1034, D-1062, D-1325); the same recipe on other data is a separate session. A real gap, if one remains after `from:`, returns as a new clear question.
3. STAT-FUNCTION-NONFINITE-WARN-1: keep deferred (D-0275) until a recipe needs a function curve.
4. RULE-SECTION-8-BROWSER-FILES: close as done by D-0798 (a script selects the browser tests before a merge, with a fixed smoke set; the full list runs on dev). A worker rechecks the rest of section 8 once during a records pass. Her memory: a selection before the merge for speed, everything on dev; it is a selection by what the change touches, not random.

### 261. Export report: the two parts `# Results` and `# Technical` (your answer 249.19, ledger D-1447) (asked 2026-12-18)

The task EXPORT-BUILT-DIFFERS-C5 (`.claude/tasks/tasks.md`, line 1422) changes the export report into two top parts. In plain words: `# Results` comes first, for the user: one section per group, one entry per plot or table result, and the table of changes. Then `# Technical`: a guide to the bundle that says where each file is (the recipe names, the audit steps file, the data files, each named T3 file, the session). Today the report has no top part and every section is at the same level. Neither part holds a copy of the recipe.

The DECIDED lines:
- D-0491 (`.claude/knowledge/decision_ledger.md`, line 525): two top parts, `# Results` first, then `# Technical`.
- D-1320 (line 1475): no "recipe as run" listing and no full recipe in the report; the report is the reminder of what was changed and why.
- D-1447 (line 1602): the two parts stay; Technical is a guide with pointers; Results is for the user, with the table of changes; the named T3 files and the `from:` names go in. The ledger marks the wording as my reading of your words, to confirm.

A draft of the new text, with the outline and sample lines, is in `tmpAI/reports/export_report_parts_draft.md` (sections 2 and 3). Please read it.

The points of the draft that are still open, (a) to (i). "Waits 257" means the point depends on the `from:` design of question 257.
- (a) Are named T3s shown under Results as table results? Options: (1) every named T3 under Results; (2) only the named T3s that no plot reads; (3) none under Results, all under Technical. Recommendation of the draft: (1), so the T3 file a plot reads sits next to the plot. Waits 257.
- (b) Do named T2s appear in the report at all? Recommendation of the draft: pointers under Technical only. Waits 257.
- (c) Where do Methods, Processing Issues and the audit trail sit (Technical or Results), and is the audit trail grouped or flat? Not decided. Does not wait for 257. The draft gives no recommendation.
- (d) The five places that show a plot id instead of its label: the label, the id, or both? Not decided. Does not wait for 257. The draft gives no recommendation.
- (e) A named T2 or T3 without `ui_label`: an advice or an error? Waits 257 (question 257.2 recommends an error). The draft gives no recommendation.
- (f) The rule for steps when a table has only some tiers (D-1443): it decides in which tier an audit step lands. Answered: question 257.1 (D-1450), option a with the sharing rule. The draft gives no recommendation.
- (g) Show the "why" line of a place under its plot in Results? Recommendation of the draft: yes. Waits 257.
- (h) The file name in the bundle comes from the named T3 id, not from the plot. Recommendation of the draft: yes. Waits 257 (question 257.8); the T3-file part of the task waits for item 166 in `tasks.md`.
- (i) Data paths relative to the bundle (D-1437): not decided that they change now. Waits 257 (question 257.10).

Your answer (Eve, 2026-12-18), point by point:
Answered by 257: (e) error (257.2); (f) 257.1; (h) file names come from the place id, e.g. `T3_<name>.tsv` (257.8); (i) relative paths in the same change (257.10).
(a) Option 1: every named T3 is shown under Results as a table result, next to the plot that reads it; tables with no plot are shown too. She adds: 'all existing tables are to be added'; the scope of 'all' (source, joined, named T2?) is settled in (b).
(b) Option 1: Results holds what a user reads (plots, named T3 table results, tables with no plot); EVERY table (source, joined, named T2, named T3) appears under Technical as a pointer with its file name, in order of lineage. Her principle: the report helps the user find their way among the files; it does not include the data (it gives the file name), and the lineage shows how things link.
(c) The audit steps are part of the Methods (what was removed or filtered and why): one section in Results holds the Methods with the audit steps (grouped by place, READING flagged: 'the rest is ok'); Processing Issues go under Technical. Results, for her, are the plots as they show with their groups; it is not perfect (for a user, QC plots are part of the method); the report is a TEMPLATE for the user for now, which can be rearranged.
(d) The user sees BOTH the file name (to find the plot) and the label in plain text (to know what the plot is): the label together with the file name, option b (READING, flagged: in Results and in Technical). She notes that the report is a default template now and that a way to adapt the report to each recipe must be PLANNED in the refactor (A50 of the renewal workbench list, a proposal).
(g) Option a: the 'why' line of a place is shown under its plot in Results, when it exists. She can remove it later after seeing how it works.

### 262. Rows a plot does not draw: what counts as "specified" (task PLOT-ROWS-NOT-DRAWN, your answer 249.11b, D-1439) (asked 2026-12-18)

In plain words: a plot leaves out rows whose number in x or y is empty or not a number. Today the only word about it is a console line: the user never sees it on screen and it is not in the export. The task would add a line under the plot ("N of M rows not drawn: reason").

The DECIDED line: D-1439 (2026-12-18, ledger line 1594): a line says how many plot rows are not drawn, only when the recipe does not state the missing-value treatment (249.11b). What "stated" means is open: that is the question here.

What the study found (`tmpAI/reports/plot_rows_not_drawn_study.md`, run with plotnine 0.15.4):
- Today the drop is silent on screen. plotnine's "Removed N rows" goes to the console only; nothing in viz_factory catches it; the export does not hold it.
- A recipe can state the treatment today in one way: the layer parameter `na_rm: true`. Upstream steps (`polars_drop_nulls`, `polars_drop_nans`, `polars_fill_null`, `polars_fill_nan`, a filter with `na`) also remove the rows before the plot; then the count at the plot is 0 and no line shows anyway.
- A reliable count: the app counts the rows itself from the table and the mapped columns. Reading plotnine's warning text is possible but counts the same row twice when two layers draw it (2 rows, 2 + 2), and it mixes axis-limit removals with missing values.

Silent pitfalls, first:
1. `na_rm: true` also hides rows that the axis limits cut off. plotnine removes them and says nothing (verified).
2. In a line or a smooth, a missing value breaks the line but removes no row, so no count can show it. The picture has a gap and no word.
3. Today the warning reaches neither the screen nor the export. This is a silent loss now, whatever you choose.

The options (each shows the line only when the count is above zero):
- a. "Specified" = `na_rm: true` on the layer. Simplest: one visible switch per layer, already in the recipe. Con: it also hides axis-limit removals; two layers need it on each.
- b. "Specified" = `na_rm: true`, or an upstream step on the mapped columns. Closest to what the recipe does, but the app must trace the steps back from the plot; a wrong match silences a real loss; large effort; when it works the count is 0 anyway.
- c. A new recipe key on the plot (for example `missing_values: drop` or `show`). Clear for the author; a new format key to check, document and migrate; a second way beside `na_rm`.
- d. Always show the line when the count is above zero. No judgment, but it nags a recipe that said "ignore", against D-1439.
- e. Option a plus the reason split, for example "2 missing, 3 outside the limits you set". Most informative; more code and tests.

The panel's view (`tmpAI/panel/plot_rows/scientist.md` and `user.md`): both recommend a. Their points: the app counts the rows itself from the table and the mapped columns and names the column; rows outside the axis limits are counted as not drawn, as a separate number; a line or smooth gap gets its own sentence; the same sentence in HOME, the export report and the Gallery picture. The scientist adds: never show the sum of the warning counts as rows.

Coordinator's recommendation: option a, with the panel's points. Reason: it is the one visible place where the recipe says "ignore missing values" for the drawing; upstream steps already give a count of 0; b and c cost much for little gain; d goes against D-1439. Option e can follow later.

Proposed wording (the user panel):
- "2 of 6 rows not drawn: no value in column 'y'."
- "5 of 6 rows not drawn: 2 have no value in 'y'; 3 are outside the axis limits you set."
- Line plot: "2 rows have no value in 'y': the line is broken there."
- Help text of `na_rm`: "Ignore rows with missing values without any message. This also hides rows cut off by axis limits."

Sub-questions:
(1) Which option: a, b, c, d or e? Recommendation: a.
(2) Should rows cut off by the axis limits count as "not drawn", as a separate number? Recommendation: yes.
(3) Should a line or smooth with a missing value get its own sentence ("2 rows have no value in 'y': the line is broken there")? Recommendation: yes.
(4) Where does the line show: HOME, the export report and the Gallery picture? Recommendation: all three, with the same sentence. The Gallery picture would have to carry the line, and the export must hold what the user sees.
(5) Is the proposed wording right, or do you want other words? Options: accept it, or choose other words; the panel's examples are the starting point.

Your answer (Eve, 2026-12-18), so far:
(1) The missing-value drop must not be silent and must force a decision. Her points: the recipe already handles missing values with earlier steps (then the count at the plot is 0 and no line shows); a plain 'no value in y' does not say WHY, so the missing values may not have been considered adequately. Chosen (option a of the last question): under the plot a line with the number of rows not drawn, the cause split where the app can tell (lines added to complete the ids, by the marker column of D-0586; empty in the data; other, e.g. a calculation), a button 'Show these rows' (look before deciding) and a button that prefills an audit step that removes them explicitly (Try, then reason, then add). The plot is still drawn; the line stays as a visible reminder and is in the export. Not decided yet: whether `na_rm: true` on a layer silences the line.
(1b) Yes: `na_rm: true` on a layer silences the line, and it is written in the Methods of the report ('missing values were ignored on layer X', READING flagged: this was my proposal, she said yes). She adds: the documentation (and the help text of `na_rm`) must say that this must be a CONSCIOUS choice, explain why, and say that the author is sure that in this case there is a good reason to remove those rows.
(2) Yes: rows cut off by the axis limits are counted as 'not drawn', as a separate number. Her point: that is perhaps a recipe error, or a reason to adjust the recipe so the axes are chosen correctly. So the line says to check the axis limits in the recipe; there is no button to remove those rows (an audit step does not change a plot's axes, plot aesthetic steps are not built).
(3) Yes: a line or smooth with a missing value gets its own sentence ('2 rows have no value in 'y': the line is broken there'), with the same 'Show these rows' button.
(4) All three: HOME (with the buttons), the export report and the Gallery picture (sentence only, no buttons: the Gallery has no audit), the same sentence. Her words: 'all three, it must be visible'.
(5) Accepted as a PROVISIONAL start (she asks for changes when she tests the UI). Words: missing values: '5 of 20 rows not drawn: no value in column y. 3 are lines added to complete the ids (table B has no such sample). 2 are empty in the data.'; outside the limits: '3 of 20 rows not drawn: outside the axis limits you set. Check the limits in the recipe.'; both: '5 of 20 rows not drawn: 2 have no value in y; 3 are outside the axis limits you set.'; a line or smooth: '2 rows have no value in y: the line is broken there.'; buttons: 'Show these rows' and 'Remove them as an audit step'; help text of na_rm: 'Ignore rows with missing values without any message. This also hides rows cut off by axis limits. Use it only when you are sure that removing them is right for this plot, and say why.'

### 263. Audit step for a plot that reads a shared named T3 (task FROM-KEYWORD-FORMAT) (asked 2026-12-18)

The task: a user adds an audit step to a plot. The plot reads a named T3 that another plot also reads.

DECIDED lines that bear on it:
- D-1428 and D-1429: no T4.
- D-1456: an audit step is written at a place, after the steps of that place. If the place has no steps of its own, the audit makes an empty place, so that a shared place is not changed.
- D-1419 and D-1467: two plots may read one named T3.

The gap: such a plot has no empty tier after the shared T3. So the audit cannot make a private place by the rule of D-1456.

Options:
a. No private place. The step goes into the shared T3. The screen lists every plot that reads it. (The study proposes this.)
b. A T4, made only by the audit. Both panel viewpoints reject it, because of no-T4.
c. A new place before the T3. The steps of the T3 would then run on changed data, and every other plot that reads it would change. This is a silent change. Rejected.
d. The audit makes a private copy of the shared T3: its steps in the same order, then the user's step. Only this plot's `from:` points to the copy. No T4. The other plots do not change. The copied steps are repeated and listed with the reason. The audit says which T3 it copied.

Panel: the scientist and the architect both recommend d (`tmpAI/panel/audit_place_n1/scientist.md` and `architect.md`). The architect adds: option a leaves the rule of isolation without effect in this case, so a line would be needed in `current_limits.md`. The study proposes a, the panel recommends d.

Flag first: option c changes the data of other plots. Option a, without your confirmation, changes a second plot without a word.

Recommendation: d. The screen shows which plots read the T3, that a copy is made, the copied steps, and the row counts before and after.

Your answer (Eve, 2026-12-18): not d (the private copy is a half fix: the lineage would not be correct). Instead: a plot may hold its own steps before the plot, created ONLY by the audit (a recipe's plots still only draw), shown as a named node 'steps for this plot' between the shared named T3 and the plot, so the lineage stays correct; used as little as possible (her words: 'we must try not to use it as much as possible'): the audit offers the regular places first (an empty tier, or the place itself when the change must reach all plots) and makes this node only for 'this plot only' when no empty tier is left. This narrowly reopens D-1426 (a plot only draws) and D-1428 (no T4) for audit-made nodes only (coordinator's flag, not her words).

### 264. A `from:` written on a source table or on a named T2 (study section 6, point F10, PROPOSAL) (asked 2026-12-18)

DECIDED lines:
- D-1453: a source table writes no `from:`.
- D-1455: a named T2 writes no `from:`.

Options:
a. Refuse it, with one plain line that says why. (The study's proposal: one way to write a recipe.)
b. Accept it when it names the table itself.

Recommendation: a (refuse).

Your answer (Eve, 2026-12-18): the model is 'every node says its previous node': a source table writes `source:` (no `from:`, refused if written); a named T2 writes `from: <table>` meaning the T1 of that table, required (it never reads itself); a joined table writes `from: [A, B]`; a named T3 writes `from:` a named T2 of its table (it cannot skip T2); a plot writes `from:`. This REVERSES her answer 257.6 (named T2 without `from:`): her reason, that the model is much clearer and a recipe may hold several tables. `from:` on a source table is refused with one plain line.

### 265. Rename the other export file names the same way as 257.8? (asked 2026-12-18)

DECIDED lines:
- D-1458: named places are written `<table>/T3_<name>.tsv` and `<table>/T2_<name>.tsv`, without `_data`.
- D-0619: the names of audited files are PROVISIONAL; the final names are not decided.
- D-1269: today there is one T3 file per plot.

The survey (`tmpAI/reports/export_names_survey.md`):
- Names written today: `<table>/T1_data.tsv`, `<table>/T2_data.tsv`, `<table>/T1_data_audited.tsv`, `<table>/T2_data_audited.tsv`, and `*_ERROR.txt`.
- The import reads none of these names. Old bundles still import.
- A rename touches about 24 test files, the links in the report, and one user-guide page.

Options:
a. Rename all of them the same way, in the same `from:` change. One scheme for every bundle.
b. Rename only the named-place files, as decided, and keep the other names.
c. Keep all the names.

Either way, a bundle made before the change keeps its old names.

Recommendation: a. A bundle then has one scheme.

Your answer (Eve, 2026-12-18): a. Rename all the export file names the same way as the named places, in the same `from:` change: no `_data` in any name (for example `<table>/T1.tsv`, `T2_<name>.tsv`, `T3_<name>.tsv`, audited files `T1_audited.tsv` and so on, exact form to be settled by the builder with the tests); a bundle made before the change keeps its old names.

### 266. One mode, no Exploration/Audit toggle: the study's questions (CORRECTED 2026-12-19: the switch stays; see answer (a)) (asked 2026-12-19; study `tmpAI/panel/one_mode/STUDY.md`)

The panel rejects B as worded (a plot that shows a change the export cannot reproduce). Scientist and user recommend C: one screen, no toggle; a trial acts live on the table and the plot, is marked TRIAL inside the figure and on a band with three states in words; it is lost when you leave; save, Restore, export, report and stored keys read only the added steps. The architect agrees C is reachable and says to build it AFTER the `from:` slices and the entry move. 5k of 259 stays parked until (a) and (c).
- (a) May a plot on screen show a change that is not recorded, if it is marked TRIAL inside the figure and never saved or exported? (the real choice between A, the present two modes, and C)
  Your answer (Eve, 2026-12-19) to (a), CORRECTED the same day (the first record said "C, one screen, no toggle", which was a misreading of her answer): the switch between Exploration and Audit STAYS (two views). What changes is Exploration: the user may TRY changes there and they act live on the tables and the plots; a trial is marked TRIAL in the figure and in the band, is never exported or saved unless it is added to the audit, and is lost when she leaves. In Exploration she sees the changes already applied in Audit (answer (d)). NEW: when she switches to Audit, the trial FOLLOWS her: the place chosen follows the trial (the table she was looking at), the condition is already in the Filters panel, and she can adjust WHERE it is applied in the lineage and then apply the step (Try, reason, Add). Reopens: D-0361 (a mode switch clears the exploration filters with a notice: replaced by carrying the trial over), D-0327, D-0311 and D-0016 in part (exploration filters never change a plot: now they may, as a marked trial). Answers (b) to (e) and 259.5k stand; the panel option "C, one screen, no toggle" is NOT chosen.
- (b) The order: C after `from:` and the entry move (recommended), or earlier.
  Your answer (Eve, 2026-12-19) to (b): a. C is built AFTER the `from:` slices and the entry move (one big change at a time, so the identical-results check stays clear).
- (c) With the audit off (simple, web-demo), may the user still filter?
  Your answer (Eve, 2026-12-19) to (c): c. With the audit off the user may still filter, but only as a trial: it is lost when she leaves, and the screen must say plainly that it will NOT be exported or saved (marked TRIAL in the figure and the band, with that sentence). READING, flagged: the parked rule 259.5k (setup with interactivity off and comparison on is refused) was not discussed; asked next.
- (d) By default, does the screen show the original tables or the audited ones?
  Your answer (Eve, 2026-12-19) to (d): the audited result is shown by default (the band says 'Audited: N steps recorded'); the original stays one click away in Compare (Original | Audited).
- (e) Does "User verified" (D-0670) stay?
  Your answer (Eve, 2026-12-19) to (e): a. The "User verified" mark stays (a checkbox per place on a trial; written in the audit log and on the step card; it does not block adding). Can be dropped after her testing if heavy.

Your answer (Eve, 2026-12-19): all five points answered above: (a) C, (b) after `from:` and the entry move, (c) filtering allowed as a trial only when the audit is off, clearly marked not exported or saved, (d) audited result by default, original in Compare, (e) "User verified" stays. Also 259.5k decided: a setup file with interactivity off and comparison on is REFUSED at start, with one plain line naming the two flags.

### 267. The last `from:` points (asked 2026-12-19; the build waits for (a), (c), (d), (e))

- (a) Confirm the reading of D-1469: ONE shared named T2 (`samples_one_row`, the shared `polars_unique`) and one named T3 per ST22 multi-resistance plot reading it. The data-science review found this the only consistent reading.
  Your answer (Eve, 2026-12-19): a. D-1469 is read as: ONE shared named T2 (`samples_one_row`) and one named T3 per plot reading it (not two T2s).
- (b) An audit row step placed after an aggregation leaves the counts stale (the counts are not recomputed). Options a to d are in the study, section 8.2.
  Your answer (Eve, 2026-12-19): a only: the screen INFORMS, nothing is refused. Her reasons: removing a whole group (for example a year with 2 samples among others with 200 and more, for a nicer plot, with the reason written and said in the article) is legitimate and the plot is drawn after the step. Her rule for users: where the step goes depends on the removal REASON; if you want to remove a sample id, remove it as EARLY as possible; to remove groups from the figure, the place before the plot is right. The line says that the numbers already computed (n, interval, label) are not computed again, and points to the earlier place for removing samples; it goes into the recipe-maker and audit guide too.
- (c) D-1462: the two cgmlst joins `typing_qc` and `pairs` have the same ingredients and an identical tier 1. The study merges them into one joined table `pairs_with_information`. Do you confirm the merge?
  Your answer (Eve, 2026-12-19): yes, merge `typing_qc` and `pairs` into one joined table with two named T2s (`isolates`, `pairs`), but the results must be TOTALLY IDENTICAL: the sha256 and the values of both tables (and every plot built from them) are the same before and after, row order included; if not, the merge is reverted and the two tables stay. The constant key `k` workaround stays (her remark: cgMLST was a special case because it had no id).
- (d) The retest recipe `retest_tier2` has two joins `Result` and `All_samples` with the same ingredients and an empty tier 1. Merge or keep two tables?
  Your answer (Eve, 2026-12-19): a. Keep the two tables of `retest_tier2` (a deliberate retest case: with and without a tier 2 step). Her REQUIREMENT, for every recipe: after the whole migration (`from:`, the rename, the merges) every recipe produces the same results as before: same values, hashes, row order and plot pictures, checked by tests.
- (e) The recipe format version stays 1 (D-0469), but the spec header says a change of keys changes the version. Keep 1 and correct the header sentence, or raise the version to 2?

Your answer (Eve, 2026-12-19): 267 is answered point by point above: (a) a; (b) a only (inform, nothing refused); (c) merge, results totally identical; (d) a, keep two tables; (e) a: the recipe format version stays 1 (D-0469) and the sentence in the spec header is corrected (the old recipes are refused by F02 and F06 with the new form named).

### 268. The name_date form of D-0435 at the import of a bundle (asked 2026-12-19; follow-up of 249.35)

D-0435 says: at the import of a bundle the app asks for the recipe's name in the form name_date and refuses a name that exists. You dropped the name_date rule (249.35). In the code no recipe name is asked or refused at an import; only an existing session is refused (`app/modules/session_import.py:265`). The import makes a session with its own copy of the recipe, so no recipe file is written that could overwrite another.
- a. Drop D-0435 as a whole (recommended).
- b. Keep the rest of D-0435 and drop only the name_date form.

Your answer (Eve, 2026-12-19): a. Drop D-0435 as a whole (the import makes a session with its own copy of the recipe; no recipe file is written, so no name is asked or refused).

### 269. Keep the scroll position on a switch of Exploration and Audit? (asked 2026-12-19; from the 266 review)

You decided (259.1) to keep the scroll position. HOME-AUDIT-ENTRY-MOVE includes it (D-1488). Option C (one mode, 266) removes the switch, so this part would be built and then removed. C comes after the `from:` slices and the entry move.
- a. Leave the scroll fix out; the page keeps jumping until C is built (recommended by the coordinator).
- b. Build it now and remove it with C.

Your answer (Eve, 2026-12-19): a (after the correction of 266: the Exploration/Audit switch STAYS). Build the scroll-position fix now, as part of HOME-AUDIT-ENTRY-MOVE (D-1488); it is also needed for the trial that follows her into Audit.

### 270. Gallery taxonomy: five points of the merged panel (D-1559) (asked 2026-12-19; sources `.claude/design/studies/gallery_merged_2026-12/`)

Nothing is decided. The corrections of pictures and texts are made in the one pass after the recipe migration, each changed picture shown to you first (decided).
- (1) "Family" and "what it shows" become one search filter "Question" (compare groups, spread of values, over time, relate two measurements, parts of a whole). (a) the app derives it from the chart type (recommended: 23 of 34 examples say the same thing in both tags; con: an example cannot be an exception); (b) the author types it; (c) keep the two tags.
  Your answer (Eve, 2026-12-19) to (1): a. One search filter "Question", derived by the app from the chart type.
- (2) Sample size: (a) bands of the smallest drawn group (under 10, 10 to 29, 30 to 99, 100 or more, "summary table, n not in the file") and a "needs at least" per chart type (recommended; the limits are conventions and the page must say so); (b) keep the words, rewrite the definitions.
  Your answer (Eve, 2026-12-19) to (2): a. Bands of the smallest drawn group (under 10, 10 to 29, 30 to 99, 100 or more, "summary table, n not in the file") and a "needs at least" per chart type; the page says the limits are conventions; a mismatch stays an advice (D-0403); "large" is dropped from the cheatsheet (no example uses it).
- (3) Difficulty: (a) show the number of layers on the card, no filter (recommended: with today's rule 17 of 34 examples have the wrong tag; reopens D-0402 for this tag); (b) keep the filter with a written rule.
  Your answer (Eve, 2026-12-19) to (3): neither a nor b as worded. Difficulty is for the USER: how hard it is for a person who is not a data scientist or statistician to understand the data science under the plot (a bar plot is simple; a plot with a model underneath can be more difficult), NOT how hard the plot is to build and NOT the number of layers. Therefore the check of difficulty against the number of layers (D-0402) is dropped. The user viewpoint agent (`panel-user`) reviews all 34 examples, proposes the written definition and the value of each, and brings her one table; no tag changes before she reads it. READING, flagged: the filter stays if the rule is written; the "layers: n" on the card is not decided.
- (4) Data pattern: remove "(Faceted)" (a layout, not data) and add words for three numbers with a category and for counts only. Recommended yes.
  Your answer (Eve, 2026-12-19) to (4): a, with a visual tag. Remove "(Faceted)" from the data pattern (the category column of a facet is still counted); add a visual tag "Panels" (yes or no), derived by the app from the facet layers (the group may be named "How it is drawn", starting with Panels only); add words for three numbers with a category and for counts only. Her reasoning: a facet splits the data by a category, so it is about the data, and the visual side deserves its own tag.
- (5) New filter "what a mark is": every observation, a summary made by the plot, a summary already in the file; derived by the app. Recommended yes.

Your answer (Eve, 2026-12-19): points 1 to 4 answered above. (5) a: add the filter "what a mark is" (every observation / a summary made by the plot / a summary already in the file), derived by the app from the layers, collapsed. SUMMARY: (1) one derived filter "Question"; (2) sample-size bands of the smallest drawn group plus "needs at least" per chart type; (3) difficulty = how hard the data science is for a non-specialist to understand, reviewed by the user viewpoint agent, no layer-count check; (4) "(Faceted)" leaves the pattern, a derived visual tag "Panels" is added, new words for three numbers with a category and for counts only; (5) the derived filter "what a mark is". The pictures and texts are corrected once, after the recipe migration, each changed picture shown to her first (decided).

### 271. Names of the 20 new places (D-1465) (asked 2026-12-19; `.claude/design/studies/from_keyword_2026-12/PLACE_NAMES.md`)

It blocks nothing: the migration uses the proposed names as PROVISIONAL and you fix them when you review the demo recipes.
- (1) The table of ids and labels per recipe: yes, or your corrections. The five least sure: one_row_per_sample (or sample_resistance), plasmid_counts (or plasmid_samples), samples_with_era (or samples_2023_2025), hits_by_virulence_count (or rows_by_virulence_count), percent_typed (or isolate_percent_typed).
  Your answer (Eve, 2026-12-19) to (1): yes. The proposed ids and labels of all 20 places are accepted as PROVISIONAL, including the five least sure; she fixes them when she reviews the demo recipes.
- (2) Some ids must be short (at most 15 characters in the PlasmidFinder table, 19 in the ResFinder one) because Windows limits the path length. (a) accept short ids, the label says the rest (recommended); (b) shorten the table ids (stored names change); (c) a longer limit (a smaller choice of folders on Windows).
- (3) The place that keeps one row per sample takes the first gene hit of each sample, so its gene columns show one hit, not the whole sample. (a) the label says it: "One row per sample, with the multi-resistance flag (gene columns show the first hit only)" (recommended, you read the label in Audit); (b) only a comment in the recipe.

Your answer (Eve, 2026-12-19): (1) yes, the proposed ids and labels are accepted as PROVISIONAL (she fixes them when she reviews the demo recipes). (2) a: accept short ids now (at most 15 characters in the PlasmidFinder table, 19 in the ResFinder one); the label says the rest. Her remarks: ids could be generated with the label the user-facing name; the real problem is WINDOWS path length, so a GOOD SOLUTION is needed at the refactor. READING, flagged: study then an id that is independent of the stored name (the author writes a readable id, the stored file name is made from a short code of it, the readable id kept inside the file; touches stored names), not decided. (3) a: the label says it: "One row per sample, with the multi-resistance flag (gene columns show the first hit only)".

### 272. Three safety choices after the review of recipes (task RECIPE-SECURITY-REVIEW; asked 2026-12-19; D-1225, D-0064)

The review is done. Main result: a formula of a recipe cannot run code, write a file, reach the network or read the environment (343 tests hold this). The review page stays out of git for now.
- (1) Text from a recipe, a data file or a gallery note that the app shows on its pages: (a) always shown as plain formatted text, HTML switched off everywhere (recommended: none of the 975 shipped gallery notes uses HTML); (b) the same, except the gallery notes; (c) as today.
  Your answer (Eve, 2026-12-19) to (1): a. Text from a recipe, a data file or a gallery note that the app shows is always plain formatted text; HTML is switched off everywhere (no shipped gallery note uses it).
- (2) A recipe that would keep the app busy for a very long time (very large powers, or a recipe file that repeats itself by YAML shortcuts, the `&` and `*` signs): (a) close the gaps in the limits that exist and refuse the YAML shortcuts in a recipe (recommended; agrees with D-0064, no limit on normal large numbers); (b) also add limits of size and time; (c) only say it in the documentation.
  Your answer (Eve, 2026-12-19) to (2): a. Close the gaps in the limits that exist and refuse the YAML shortcuts (`&`, `*`) in a recipe; no new limit of size or time (D-0064). READING, flagged: the builder first checks that no shipped recipe uses a shortcut.
- (3) An example-data list from somebody else may name any file on your computer (D-1225 allows every path); the app copies that file into the session and into every export you send. (a) one plain line for each file outside the folder of the recipe, before Continue (recommended: it informs and does not refuse); (b) a question per file; (c) as today, the path is shown only.

  Your answer (Eve, 2026-12-19) to (3): NOT the warning proposed; she wants a LIMIT. A path relative to the repo stays allowed (demo data and tests we ship). The allowed folders are the project folder and the folders the deployment names (the user data folder); a path outside them is REFUSED with one plain line that names it. The recipe cannot widen the list; only the deployment file can (the administrator controls it); `~` (the home folder) only if the deployment lists it. REOPENS D-1225 (every form of path allowed, no check inside a folder). READING, flagged: her "a" was given to my restated option (refuse outside the allowed folders), not to the coordinator's (a) warn per file.
Your answer (Eve, 2026-12-19): (1) a, (2) a, (3) refuse outside the allowed folders (above).

### 273. The corrected rule texts (D-1572; task RULES-TEXTS-UP-TO-DATE; asked 2026-12-19)

The page is `tmpAI/reports/rules_texts_for_eve.md`; branch `task/rules-texts-pass1` (de6c8ab4c), checked by a reviewer. Nothing is merged before your yes.
- (1) May the corrected texts be merged as they stand, or which rows not?
- (2) The five small questions at the end of the page, each with options and a recommendation: the size rule of `server.py` (a); the folder name `join/` or `assembly/` (wait for the `from:` change); which editor the rules should name; dead lines in `theme.css` (remove); a small test for the unquoted `on` (add).
  Your answer (Eve, 2026-12-19) to (1): a. Merge the corrected texts as they stand (branch `task/rules-texts-pass1`, de6c8ab4c; 19 files; the three rules that go because their fault is gone are accepted: the Bootstrapper bug rule, the serializer-must-quote-`on` rule, the "Path C should never be reached" warning). The coordinator merges after the last check.
  Your answer (Eve, 2026-12-19) to (2), size rule of `server.py`: a. Change the text to what is true (282 lines, 11 handler calls) and drop the number; keep the principle "wiring only, no logic".
  NOTE FOR THE REFACTORING REVIEW (Eve, 2026-12-19, with this answer): in the review of the app for the refactoring, find ways to make the code more STRUCTURED, more FUNCTIONAL and more EFFICIENT (for example `server.py` at 282 lines and 11 handler calls). Not a task yet; the coordinator puts it in the refactoring plan.
  Your answer (Eve, 2026-12-19) to the folder name of the join files (`join/` or `assembly/`): b. Wait for the `from:` change and decide once on the final layout.
  Your answer (Eve, 2026-12-19) to the IDE line: a. Antigravity is very old and no longer used. Remove the version line ("Antigravity v1.19.6, pinned") from `rules_runtime_environment.md` and rename the title of `workspace_standard.md`; the rules name no editor. Search for other mentions of Antigravity in rules, design and docs.
  Your answer (Eve, 2026-12-19) to the dead rules in `config/ui/theme.css`: a. Remove them in a code task (the eight names: `btn_revert_sync`, `btn_save_internal`, `btn_generate_data`, `btn_export`, `btn_upload_replace`, `btn_upload_append`, `btn_import_data_analysis_recipe`, `central_theater_tabs`), checked with the browser smoke tests.
  Your answer (Eve, 2026-12-19) to the test for the unquoted `on`: a. Add a small test task for `_normalise_yaml_boolean_keys` in `config_loader.py` (the rule relies on it and no test covers it; the test must be able to fail).

Your answer (Eve, 2026-12-19): (1) a, merge as they stand. (2) size rule of `server.py`: a (true text, no number); folder name `join/` or `assembly/`: b, wait for the `from:` change; editor: a, no editor named (Antigravity is old); dead CSS rules: a, remove; test for the unquoted `on`: a, add.

### 274. The difficulty tag: the definition and the table of the 34 examples (task GALLERY-TAXONOMY-2; D-1587; asked 2026-12-19)

The user viewpoint reviewed all 34 examples. The page is `tmpAI/panel/gallery_difficulty/TABLE_FOR_EVE.md` (the definition, one table, four examples where you may think differently). No tag changes before your answer; the change is made in the one Gallery correction pass after the recipe migration.
- a. The definition and the table as they stand (recommended).
- b. With changes you name.
- c. Another definition.

Your answer (Eve, 2026-12-19): a. The definition and the table of 34 as they stand (difficulty = how much a non-specialist must understand of the statistics under the plot). No tag changes before the one Gallery correction pass after the migration.

### 275. What is "leaving" for a trial in Exploration? (task HOME-TRIAL-IN-EXPLORATION-DESIGN; D-1581, D-1583, D-0311, D-1493; asked 2026-12-19)

A trial in Exploration is lost when you leave (D-1581) and follows you into Audit (D-1583). D-0311 says an exploration filter is cleared when the viewed table changes.
- a. The trial stays while you look at other plots and tables of the same recipe and session, always marked TRIAL, and ends with Discard, with Add, when you change recipe or session, or close the app (recommended: a trial that acts on the plots is only useful when you can look at several plots with it; the mark keeps it visible). Counter-argument: a forgotten trial can mislead, so the mark must be on every plot and table it reaches. This changes D-0311 for trials.
- b. It also ends when you go to another user space (Gallery, BLUEPRINT).
- c. As D-0311 today: it ends as soon as you look at another table.

Your answer (Eve, 2026-12-19): a. A trial stays while she looks at other plots and tables of the same recipe and session, always marked TRIAL on every plot and table it reaches. It ends with Discard, Add, a change of recipe or session, or closing the app. This changes D-0311 for trials.

### 276. Keep the result of the four import checks in the session record? (task IMPORT-LEGS-IN-SESSION-EVENT; a consequence of dropping D-0435, D-1579; asked 2026-12-19)

Point 1 of D-0435 also said that the result of the four checks of an import (data, engine, recipe, audit steps) is written in the record of the session. That is built (dev e58ae075). The code stays as it is until you answer.
- a. Keep it: the session record says what did not match when the bundle was imported (recommended: without it nobody can see later that an imported result did not match its data).
- b. Remove it: the user sees the result once on the screen and it is not kept.

Your answer (Eve, 2026-12-19): a. Keep the result of the four import checks (data, engine, recipe, audit steps) in the session record. The code as built (dev e58ae075) stays.

### 277. Plot components: `step_coord_lims` and the exact neighbours of four modified ones (from the review of the component rename; asked 2026-12-19)

**277.1 `step_coord_lims`.** Same call as plotnine's `coord_cartesian`; its description wrongly said points outside the range are dropped. D-0211 applies.
Your answer (Eve, 2026-12-19): a. Remove it. A recipe writes `plotnine_coord_cartesian`; the old name is refused and names the new one.

**277.2 Exact components beside the modified ones (`modif_geom_jitter`, `modif_geom_sina`, `modif_stat_sina`).** Open.
Your answer (Eve, 2026-12-19): a. Add the exact plotnine components beside them, and refuse them when the recipe writes no seed (`random_state`). `stat_function` stays as decided.

### 278. Example-data paths for a pipeline's work folder (follows 272.3; asked 2026-12-19)

Your answer (Eve, 2026-12-19): no new key. The allowed folders that the deployment config already has (`locations.*`) are used. READING, flagged: a pipeline work folder must then be named by the operator in those existing `locations`; whether the folder of the pipeline data file also counts as allowed is asked as a follow-up.
Follow-up answer (Eve, 2026-12-19): a. The folder that holds the pipeline data file (`pipeline_data` or `SPARMVET_PIPELINE_DATA`, named by the operator, never by a recipe) also counts as allowed.

### 279. Last points of the `from:` design (study N4, N5, N6, N7; asked 2026-12-19)

**279.1 (N4) Where is the node "steps for this plot" (D-1514) written in the audit recipe file?**
Your answer (Eve, 2026-12-19): a. In the table, beside the named T3 it comes from, as a place with its own id that only the audit writes; the plot's `from:` names it. Her remark on the trial warning (flag A, trial choices): the screen must warn that the correct place has to be chosen for a trial to mean something. Where a change must be made depends on the reason behind it, and the app cannot choose that and cannot automate it.

**279.2 (N7) Export of a named T3:** Your answer (Eve, 2026-12-19): a. The same pair as T1 and T2: the original table and the `_audited` table beside it.
**279.3 (N5) Plots that share steps and each need their own:** Your answer (Eve, 2026-12-19): a, so it is safe everywhere: each plot gets its own named T3, the shared steps are written again in each, the repeat is stated with its reason (D-1428). Her note, already answered earlier (the rule of thumb of 249.36): usually, when all plots descend from the same node and no other plot depends on that node, the steps can be done once at the common-level table instead.
**279.4 (N6 4) An old bundle is refused with one message:** Your answer (Eve, 2026-12-19): a. One message with the reason in one line (D-1459) and the two "Suggestion:" lines of 249.42. Her reason: the app is still in development, so an old bundle is refused, not converted.

### 280. Six choices on trying steps in Exploration (D-1581, D-1583; asked 2026-12-19)

(Coordinator block M-coord-trial-choices; design: `.claude/design/studies/home_trial_exploration_2026-12/DESIGN.md` section 9; viewpoints in `tmpAI/panel/trial_exploration/`. Nothing is built before the `from:` change is in dev. The decided warning sentences (D-0820, D-0821, D-1520, D-1521) and the word TRIAL inside the figure come in the same delivery as the first trial that changes a plot.)

**280.1 One button (Try) or two (Apply and Try)?** Your answer (Eve, 2026-12-19): a. Try only. A table and its plots always agree; she can still look at the table, and the plot follows (marked TRIAL, not exported). Narrows D-0327. Her note: source files and metadata stay for looking, so the cost is small.
**280.2 The trial was made on one table, she moved to another, then presses Audit: which place does the trial keep?** Your answer (Eve, 2026-12-19): a. The trial keeps the place where it was made; the numbers do not change on the switch and the band says why that table is open. She can still adjust the place before adding the step (D-1583, by its spirit). Departs from the letter of D-1583.
**280.3 She changes the condition while a trial is on:** Your answer (Eve, 2026-12-19): a. The trial stays until she presses Try again; Add is off meanwhile and the page says why. Replaces D-0839 in part.
**280.4 Export while a trial is on:** Your answer (Eve, 2026-12-19, changed): a. A line above the export button says the trial is not exported; no question. Her reason: only steps added to the audit are exported, so it is easier and clear on its own. (Her first answer b, with the question "Export without the trial?", is withdrawn. READING, flagged: her "a" was meant for 280.4.)
**280.5 The audited table files in the export:** Your answer (Eve, 2026-12-19): a. Always written when an audit step changes a table, whatever view the export is made from. Reopens D-0619 and D-0622 in part.
**280.6 Compare in a setup without Audit (web demo):** Your answer (Eve, 2026-12-19): a. No Compare in a setup without Audit.


### 281. A readme for each recipe: a study is requested (Eve, 2026-12-19; not a question)

Eve's request: a plain-text readme (markdown) belongs to each recipe. It says what the steps do and where, written for users who are not specialists ("for dummies"), so that in case of doubt they can look there. It is made AFTER the recipes are rewritten and tested; not an emergency, but BEFORE a new deployment. The data scientist and the user viewpoints work on it together, so that the readme helps the user choose the right place among the steps of the recipe. HOME can show it from both Exploration and Audit (for example a pop-up that renders the readme). The BLUEPRINT agent needs instructions to create such a readme for a recipe. A study is asked to find how this works best.

### 282. Idea for the refactoring: a map of the concepts made by AI (Eve, 2026-12-20; an idea, not a question)

Eve's idea: have an AI build a common logical map (a map of the concepts) from the requirements only, and maybe from the code as well. The aim is to extract the logical essence as the AI understands it, to help the refactoring. Not decided and not a task yet; the coordinator puts it in the refactoring plan next to the note of 273 (find ways to make the code more structured, more functional and more efficient). Added by Eve (2026-12-20): the map should also help to see how to make the code more modular, so the app can be developed in a better way and new features can be added more easily.

### 283. Idea for the refactoring: a template system for reports (Eve, 2026-12-20; an idea, not a question)

Eve's idea: a template system for the reports, so that a report can be adjusted to its purpose and to one specific recipe. Not decided and not a task yet; the coordinator puts it in the refactoring plan.

### 284. Coordinator's questions of 2026-12-19 and 2026-12-20 (asked 2026-12-20)

**284.1 A column as the exponent in a recipe formula (`2 ** -dCt`; D-0064).** Your answer (Eve, 2026-12-20): a. Allow a column, or minus a column, as exponent. When the exponent column holds whole numbers the check says so in one line and tells the user to cast it to decimal numbers first. The limits on written-out numbers stay.
**284.2 `.clinerules` (the rules file Cline reads) is out of date:** Your answer (Eve, 2026-12-20): a. Bring it up to date (worktree place, the memory-limited test runner, the worktree libraries, the handoff file place, and that Cline is used again).
**284.3 BLUEPRINT and comma files (`.csv`):** Your answer (Eve, 2026-12-20, changed): a, by the extension. BLUEPRINT accepts only tab-separated files and judges them by the file extension, like HOME (`.tsv`); a missing or wrong extension is easy for the user to correct. The text says so and the refusal says to save the file as tab-separated text (.tsv). (Her first remark, that the content counts, is withdrawn: "just use the extension, it will be easier".)
**284.4 Three documentation page choices:**
- 284.4.1 `docs/UML/risks_and_technical_debt.md` (old list of risks, names files that no longer exist). Your answer (Eve, 2026-12-20): b. Keep it and rewrite it in dev, AFTER the other tasks are done (we are still fixing). The public documentation is linked to the old app (the release), so it stays as the release has it; the dev documentation must always reflect what the app does.
- 284.4.2 `data_lifecycle_theater.qmd` (marked history and draft, still in the chapter list): Your answer (Eve, 2026-12-20): a. Delete it in dev (git keeps it). The release documentation keeps what it has.
- 284.4.3 A paragraph in "development_rules" (`docs/reference/development_rules.qmd` lines 26 to 28) that calls the lead developer a novice. Your answer (Eve, 2026-12-20): a, after verification. Remove the bracket; rewrite the contact line to point to the issues page and CONTRIBUTING.md (and correct its spelling); open a task to compare the duplicate sections and move the reference parts to their own chapters, in dev, after the other tasks (same order as 284.4.1). Verified by me: the two-tier library rule is also in `docs/foundations/core_architecture_code.qmd` ("Library Dependency Model") and the testing page `developer_how_to.qmd` links to it; the two texts differ (development_rules says the base library may use the packages its own `pyproject.toml` declares, polars, pyarrow, pyyaml; core_architecture_code says stdlib and Polars only), so they have drifted. I found no other chapter that holds the sections "Latent Rule Extraction", the file registry, the wrangling and assembly validation, "Fail-Fast" or the error handling contract: these must be moved, not deleted.
**284.5 Seeds of other exact components (follows D-1603, D-0056):**
- 284.5.1 `plotnine_stat_summary` (resampled uncertainty bars) and any exact component with `position: jitter`. Your answer (Eve, 2026-12-20): a. Refuse them too when the recipe writes no seed; one rule for every random thing.
- 284.5.2 A seed written once for the whole plot (`plot_defaults: random_state`): does it count as written for these exact components? Your answer (Eve, 2026-12-20): a. A seed written once in `plot_defaults` counts as written for these exact components; a layer can still write its own, which wins over the plot-wide one (verified in `viz_factory.py:81-88` and `recipe_format_spec.md` section 7.8).
**284.6 The recipe readme, five choices (tmpAI/reports/recipe_readme_for_eve.md):** (all five answered 2026-12-20; the viewer and the name are suggestions)
- 284.6.0 Where the text lives (the study said inside the recipe file). Your answer (Eve, 2026-12-20): a separate file named `<recipe id>_readme.md` beside the recipe, like the example-data file (D-1022), so that it is found by the name alone and no special field is needed in the recipe; it is added to the session and to the export. READING, flagged: she proposed it as a question ("would it not be easy to associate?") and I recorded it as her choice. Open for the coordinator: check how the data file travels into the session, the template copy, the export, the import and Restore, and carry the readme the same way; rename of a recipe renames its readme; a recipe check advice for a readme without a recipe and a recipe without a readme; the staleness mark (the steps the text was written for) goes in a header of the readme file; the part the app writes (steps, row counts) is generated and never stored; Gallery bundles keep `example_meta.md`.
- 284.6.1 Where it is read in HOME: Your answer (Eve, 2026-12-20): a. The line of a place shows when she chooses that place on the map; a button opens the whole page in the right panel; "open larger" gives the pop-up. Her addition: find a logical place for the button, maybe near the help that belongs to the active recipe (session), and a nice short name for it (name asked next, PROVISIONAL). The coordinator proposes the placement and shows it to her.
  Name and view (Eve, 2026-12-20, CORRECTED): both are SUGGESTIONS, not decisions. The name "?Recipe" is a suggestion (PROVISIONAL); the use of the Gallery markdown view (`plain_markdown_html`, `app/shared/safe_markdown.py`, used at `app/handlers/gallery_handlers.py:253`) is a suggestion too. She wants a good solution found: the coordinator studies how HOME shows the readme (reuse of that viewer, its look, HTML off as decided in 272, one test of a shared renderer D-1014) and brings her the options.
- 284.6.2 Recipe changed after the text was written: Your answer (Eve, 2026-12-20): a2. The recipe maker is responsible that recipe and readme are in line: the readme header names the recipe version (`info.version`, the optional field) it was written for, and a version check tells when the readme and the recipe differ. In addition the app keeps its own mark of the steps, so a changed step with an unchanged version is caught too. This gives `info.version` a job (it stays an optional field of the recipe in general; a recipe with a readme needs it); it bends answer 249.22, which kept it as an unchecked label.
- 284.6.3 Is the text required: Your answer (Eve, 2026-12-20, changed): b. Required in every recipe (not only the delivered ones and the Gallery). (Her first answer a is withdrawn.) The study named the counter-argument: people may write "xxx" to get past the check. Open for the coordinator: what "required" means for a recipe somebody makes (a refusal, or a clear advice that blocks nothing), shown to her; the old contradiction with D-0033 is settled by this.
- 284.6.x Eve's idea (2026-12-20), for the study: the BLUEPRINT agent must be able to generate the readme of a recipe; this needs the data-scientist and the user viewpoints; she suggests two passes with two personalities (the data science first, then a reformulation so the user can understand). Asked of the coordinator: study how it works best (options in the channel block M-eve-284-6-3).
- 284.6.4 `why` and `comment`, one word or two: Your answer (Eve, 2026-12-20, changed): a. Keep both. `why` is why a place exists; `comment` is why a step is done; the difference is written in the guide. (Her first answer b, one word, is withdrawn.)
- 284.6.5 Does the readme go into the export: Your answer (Eve, 2026-12-20): a. Yes, in the export, with the audit steps, so that a reader of the figure can follow it.
**284.7 Dropping a column when a formula reads it (D-0356, D-0444, D-0927; branch of the migration):** Your answer (Eve, 2026-12-20, changed): b. Names only, as decided (D-0444): the lineage reads names, not formulas; a drop is accepted with the warning that the app cannot read formulas, and the user sees a failure or a change at Try. Her reason: the user is warned and the check is the user's responsibility; a step can always be reverted, so it is not a problem. (Her first answer a is withdrawn.) The change of the migration branch (reading the names inside formulas to judge a drop) is taken back; the warning text must say clearly that a result can change.
**284.8 The sketch of the new TEST_LAB screen (`.claude/design/spaces/TEST_LAB.md` section 4.1; `data_matching.md` section 3.2):** Your answer (Eve, 2026-12-20): a. Build it like this, and she reviews the FIRST working screen before more is built. She wants to look at the UI before proposing changes; she assumes it resembles the earlier one and follows her requirements. I checked that the sketch uses the three-panel frame of HOME and BLUEPRINT and cites her decisions; I did not compare it with the old TEST_LAB.
**284.9 Twelve questions about old decisions (tmpAI/reports/decisions_in_force_part_read.md, section "Questions for Eve"; the figures are the coordinator's, not checked by me):**
- 284.9.1 A resistance gene with no phenotype stated (D-0172, D-0792): Your answer (Eve, 2026-12-20): a. Yes, still left out; the sentence goes into the decision that stays.
- 284.9.2 BLUEPRINT used to make recipes: is the old limit gone (D-0848, D-1166): Your answer (Eve, 2026-12-20): a. Yes, the old limit is gone.
- 284.9.3 Uploading a recipe under a name that already exists (D-0390, D-1548, D-1552): Your answer (Eve, 2026-12-20): b. Keep it for a later upload: "a recipe with this name exists; give another name". An upload never silently replaces a recipe in the shared recipe folder.
- 284.9.4 Writing to a file name that already exists (D-0437, D-0438): Your answer (Eve, 2026-12-20): a. For data files the question is gone (an upload goes into the session's own folder). For files the app writes elsewhere (for example an export of BLUEPRINT) the rule stays: say that the name exists and write nothing.
- 284.9.5 Undo in the audit (D-0314, D-0782): Your answer (Eve, 2026-12-20): a. Keep it: one way to undo, remove a chosen step; no "remove last", no "remove all".
- 284.9.6 Deleting old sessions (D-0722, D-1034): Your answer (Eve, 2026-12-20): a. Keep it: the user deletes sessions by hand; the app never deletes a session by itself and only warns when they grow.
- 284.9.7 The name of the session in the export (D-0333): Your answer (Eve, 2026-12-20): a. Keep the session id and its name in the export (in the record file of the export).
- 284.9.8 Numbers of samples in the right panel of HOME (D-0097, D-1277): Your answer (Eve, 2026-12-20): a. Show them at the place shown, as one line ("samples: 42 before, 40 after"), with the line about an incomplete removal; it informs and blocks nothing.
- 284.9.9 Keeping track when old decisions leave the list (D-1573): Your answer (Eve, 2026-12-20): a, and the git message of each change still lists "removed D-xxxx, replaced by D-yyyy", so an old decision can be found again. A small list of retired numbers (old number, replaced by which number, date; no decision text), taught to the automatic check of the ledger.
- 284.9.10 A decision that holds only in part (about 120 lines): Your answer (Eve, 2026-12-20): b. The old line is shortened and keeps its number; she says yes to the shortened texts as one list (the coordinator shows it to her), and the old text stays in git. Her addition (2026-12-20): what was removed must be tracked too, at least in git: the commit message of each shortening says which decision was shortened and what part was removed (also for the retired numbers of 284.9.9).
- 284.9.11 Two kinds of text in the removal (D-1573): Your answer (Eve, 2026-12-20): a. Yes to both: (1) the 24 lines that only say that something was done leave the list; (2) an agent may correct the citations of fully replaced decisions in about 20 rule and design files and show her only the sentences whose meaning changes. Every removal and every corrected citation is listed in the git message (her rule of 284.9.10).
- 284.9.12 The older architecture documents about Exploration and Audit (ADR-085, 086, 098, 099, 105; 040, 076, 082, 097): Your answer (Eve, 2026-12-20): a, with a condition. READING, flagged: she asked for a second agent of a DIFFERENT model to verify the work of the first agent before it is shown to her; I read this as a, with that check. One new document says how Exploration and Audit work today (including the trial decisions of 280), the five old ones leave, the four others are checked part by part and she sees only the doubtful parts; written after the change of the recipe format. The condition applies to this work; whether it becomes a standing rule for every document made for her is not stated.

### 285. Idea for the refactoring: simplify the defensive steps for the user (Eve, 2026-12-20; an idea, not a question)

Eve's idea: find a way to simplify the defensive steps for the user (the checks, warnings, refusals and confirmations that guard a result), and analyse the complexity of the code that belongs to them. Not decided and not a task yet; the coordinator puts it in the refactoring plan. Careful: the guardrails protect results (`.claude/design/home_guardrails.md`), so the study must show, for each one, what it protects from before anything is simplified or removed.

### 286. Coordinator's questions N1 to N8 (asked 2026-12-20)

**N1 The guide (readme) of a recipe, seven choices (`tmpAI/reports/recipe_readme_choices_for_eve.md`).**
- N1.0 The line shown for a place is the `why` written at that place in the recipe; the guide is the whole page only. Your answer (Eve, 2026-12-20): yes (a).
- N1.1 What "required" means: Your answer (Eve, 2026-12-20): b. HOME only says that the guide is missing; nothing is refused. BLUEPRINT is ongoing work for making recipes, so it must work without a guide. Every production recipe must get a guide (we are still in development, so the recipes that ship are adjusted). This refines 284.6.3 (required in every recipe): required means that HOME says it is missing, and the delivered recipes must have one. READING, flagged: to keep this true for the shipped recipes and the Gallery examples, a test in the spec test of every recipe (`app/tests/test_every_recipe_follows_the_spec.py`) could check that each has a guide; this is my suggestion, not hers.
  Her answer on the suggestion (2026-12-20): yes, a check in the spec test that every shipped recipe and Gallery example has a guide; but the guides must be made first, so the check comes AFTER the current development. The guides are requested as work: Claude writes them on request, or she writes them by hand.
- N1.2 How the app knows a guide is out of date: Your answer (Eve, 2026-12-20): b. The version only (the version named in the guide against the recipe version). This differs from her earlier a2 (284.6.2: version plus a steps mark made by the app). Her reason: BLUEPRINT makes the recipe; the recipe maker judges when it is ready for production, not the app. Consequence, said by me and accepted by her: a forgotten version number is never noticed. She also said that BLUEPRINT does not need to write the guide: it is requested from Claude or written by hand, so the "Confirm" button of option a is not built; how the version is written into the guide is open (N1.4). She added: a forgotten version should be noticed, but in HOME, not in BLUEPRINT. OPEN: whether "forgotten" means a missing version (doable with the version only) or a changed step with an unchanged version (needs a mark of the steps); asked of her next. ANSWER (Eve, 2026-12-20): a. HOME notices a missing version only ("this guide names no version", "this recipe has no version"), and a guide whose version differs from the recipe version; a changed step with an unchanged version is not noticed; no mark of the steps.
- N1.3 Where the button is in HOME: Your answer (Eve, 2026-12-20): a. At the top of the Info panel on the left, in both modes, visible also when Info is folded; she thinks it could sit near the documentation help, if it fits. Name (Eve, 2026-12-20): she prefers "?Recipe" to the proposed "Guide" (PROVISIONAL, as all words; READING, flagged: her reply "?Recipe" answered the name proposal).
- N1.4 How the BLUEPRINT helper writes the draft: Your answer (Eve, 2026-12-20, first part): BLUEPRINT has two parts. The manual part cannot write the guide: the user writes it by hand. The Claude helper part, which is not always active, CAN write the guide, and that is where two passes are possible. This corrects my reading of N1.2, where "BLUEPRINT does not need to write the guide" meant the manual part only. Her aim (2026-12-20): a guide that a person who is not a data scientist understands, so that the steps of the recipe are clear to her users. Her correction: thresholds, numbers and rules are important to her users, but each must be JUSTIFIED; the guide is a written part of the data processing method for the specific case the recipe is used for. So the helper does not hide thresholds: the app reads them from the recipe (exact), and the justification comes from the author (the `why` or `comment` of the step), never invented; a threshold with no justification is shown as "no justification given". Counts of data (for example "42 samples") stay out of the guide (the data can change). Second part (Eve, 2026-12-20): a, a plain-words rewrite by a user-viewpoint pass, with the condition that the MEANING stays the same. READING, flagged: she answered "so the meaning yes must stay the same" and I took it as a. The checks: the rewrite is shown beside the draft; the app checks that thresholds, names, numbers and direction words are the same; a last reading as a user lists what is still unclear and the author answers. Limit, said by me: the app can check these words and numbers, not the whole meaning of a sentence; the author who reads draft and rewrite side by side is the real guard, and the text stays marked until a person confirms it.
- N1.5 An exported figure where rows were removed: Your answer (Eve, 2026-12-20): nothing is added at export. The guide describes the template recipe, not the audit steps; its purpose is that the user understands what the recipe does, why and where, and can find the right place for audit steps. A clear sentence at the BEGINNING of every guide says that it does not cover the steps added in the audit and that the user is responsible for those. With that sentence in the guide there is no "N of M rows removed" line at export. The wording of the sentence: proposed by the coordinator (PROVISIONAL). The guide goes into the export as decided in 284.6.5.
- N1.6 What a guide must contain at least: Your answer (Eve, 2026-12-20): a changed list. (1) The question or purpose of the recipe. (2) The data it expects, SHORT, because the recipe is already linked to an analysis pipeline. (3) The steps and places and what happens: a description in plain terms of the data processing steps, including the filters, what is removed and why (this joins the earlier headings 3 and 4). (4) What each figure shows and does not show: it can be added, but it is hard to cover everything (not required; READING, flagged). The test she names: from the guide, can a user understand what is done and make judicious choices for filters in the correct place, helped by the lineage (the directed graph map)? An empty heading is told, not refused (as proposed). The fixed first sentence of N1.5 comes before heading 1.
- N1.8 (from the coordinator's proposals, 2026-12-20): Your answer (Eve, 2026-12-20): yes to both. (1) The first line of the guide file names the version it was written for ("Written for version 1.8"), typed by whoever writes the guide; the app only compares it with the recipe version and says when they differ or when one is missing; no button, nothing written by the app. (2) The fixed first sentence of every guide, after the version line (PROVISIONAL): "This guide describes the recipe as its author wrote it. It does not describe the steps you add in Audit mode. You choose those steps, and you are responsible for them."
- N1.7 Three small ones (pictures from the internet, Gallery text as the guide, sessions made before guides): Your answer (Eve, 2026-12-20): yes to all three. (1) A picture named by a web address in a guide is not loaded; it shows as a link. (2) The Gallery's own text (`example_meta.md`) counts as the guide of a Gallery example. (3) A session made before guides existed shows the recipe's current guide and says so.
**N2 Rule sentences S1 to S6 (the report holds six; `tmpAI/reports/rule_sentences_for_eve_2026-12-20.md`):** Your answer (Eve, 2026-12-20): yes to S1, S2 and S6 (the example-data path limit, the pipeline data file and its folder, the seed rule of exact random layers). REWRITTEN S3, S4, S5 (with purpose and context, `tmpAI/reports/rule_sentences_S3_S5_rewritten.md`): Eve said "that seems more clear" (READING, flagged: a yes; S5 goes in when its test is in dev). Before that: S3 and S4: accepted, but the sentences were not understandable as given; they must be rewritten so that the context and the purpose are clear, and shown to her again. S5 is NOT accepted as written. Her reasoning: the point of not writing new code in the documentation is to avoid examples that diverge from what the app does; making a new small recipe for a test does the same thing. So either an existing tested example is used (a Gallery example, a decorator testing file, a shipped recipe), or the example is written directly in the documentation. Her general rule (standing, she said "always"): every rule text must be tied to the purpose of the rule, because a rule matters through the goal it serves in a specific context; the coordinator writes the purpose into each rule sentence. Her answer on the test (2026-12-20): a. Prefer an existing tested example via `include`; hand-typed examples are allowed where none exists, and the test checks them (the test only runs them in a throwaway wrapper; nothing is written into the pages). The rule sentence S5 is reworded with its purpose and added after the test is merged (it is on the Cline branch `task/cline-docs-examples-gate`, not yet in dev). Her limit on the general rule: it starts from NOW; she does not want to review all current rules. Whenever she explains the context and goal of a rule, the reason is added to that rule, so the reasons are refined little by little; she thinks it helps the refactoring too.
**N3 The two agents for the new architecture document, and whether the second-model check is for this document only:** Your answer (Eve, 2026-12-20): b. The second-model check applies to EVERY document that replaces decisions or rules, from now on. The coordinator's choice for the new architecture document: Opus writes (it brings many decisions together), Sonnet checks every sentence against the code and the decisions and lists what it could not confirm; only then she sees it. Cost, said to her: about one more hour of agent time for each such document.
**N4 Pictures named by a web address in a recipe text or a Gallery note:** Your answer (Eve, 2026-12-20): a. Shown as a link the user can click; nothing is loaded from a web address when a text is opened. This is the same answer as N1.7 point 1 (READING, flagged: the coordinator wrote that N4 has the same answer as that point; she answered N1.7 yes).
**N5 How a problem report reaches the maintainer:** Your answer (Eve, 2026-12-20): a for reports that must not be public: they go through the private report form of the repository host, and a short file `SECURITY.md` says so. Every other kind of problem stays a public issue. She switches the form on once in the repository settings; the coordinator gives the steps.
**N6 Filter value for exact decimal columns:** Your answer (Eve, 2026-12-20): a. Yes: a recipe may write the value as text for Decimal columns only; for all other number columns a text stays refused. Her note: needing this may mean the type was chosen wrongly, and it is unlikely to happen; so keep the change small.
**N7 Dummy data, real files that do not hold the same ids:** Your answer (Eve, 2026-12-20): a. The dummy files keep the difference between the real files (as built); gaps between files are what a recipe must be tested with. This reads D-1159 as not meaning "every file gets all ids".
**N8 Dummy data, fewer ids and more lines in the same run:** Your answer (Eve, 2026-12-20): a. Keep the refusal, with its one line that says what to change; the app does not invent extra ids.
**N10 One exception to 284.9.4: the automatic copy of every export into the exports folder of the app (D-1095, D-1100):** Your answer (Eve, 2026-12-20): a. If the name already exists the app never overwrites: it adds `_2` to the copy. This is the only exception to "say that the name exists and write nothing"; the rule stays for everything the user names. She asked for the use case; it is rare (the name holds the second of the export).

### 287. Request: a complete recheck of the documentation when the refactoring is finished (Eve, 2026-12-20; not a question)

Eve's request: when the refactoring is finished, the documentation is rechecked completely, so that it is in sync with what the app does. Old functioning is removed from it. It joins the earlier points on documentation: the risks page, the page `data_lifecycle_theater.qmd` and the page `development_rules.qmd` (284.4), the new architecture document (284.9.12), and the rule that the documentation always reflects what the app does. The release documentation keeps what it has (284.4.1).

### 288. Task for after the development phase: the goal and context of every rule and of every workspace (Eve, 2026-12-20; her suggestion, asked for my opinion)

Eve's wish: when the development phase is finished, the goal and the context are added to ALL rules, and the goal and context of each workspace are added to the workspace. A rule can serve several contexts. She thinks a full review of why each rule exists will show what is coherent and what is not, may reveal more general rules, and may show better ways to refactor the app. Not started; the rule of 286 N2 (every NEW rule text carries its purpose) holds from now on.

Her additions (2026-12-20): (1) a rule with no recorded purpose is marked "?why": the mark is the honest state, because no rule exists without a purpose; a good way to handle the mark is needed. (2) Clarifying the purposes may itself be a goal of the refactoring. (3) The job is big, so it needs a system that works step by step, is verified by several agents, and uses agents with enough capacity (the second-model check of N3 applies). (4) A workspace has its own goal and its own context, written in the workspace's own definition, not tied to the rules; it may not exist yet. READING, flagged: "workspace" means each user space (HOME, BLUEPRINT, TEST_LAB, GALLERY), whose definition is its design page in `.claude/design/spaces/`.

### 289. The first working TEST_LAB screen: Eve's remarks on the look (2026-12-20; `tmpAI/reports/testlab_first_screen_for_eve.md`)

**289.1 Layout (her suggestion, not yet a decision).** The steps are different tools; it is good that they have an order, because the order helps to choose the order of use, and it is good that one run goes through all the steps. She suggests that the choice of the steps and of the earlier tools (a separate run of one tool) goes into the LEFT panel, which keeps the central screen cleaner, and that the right panel holds the decisions. What is still listed in the right panel (the old tools) is then chosen in the left panel. Her clarification (2026-12-20): the six steps are the steps of the tool "Prepare and check files" (checked by me: not the batch tool, which is a separate entry); the five tools of the earlier screen still exist (D-1187 keeps every function; each is replaced by a successor inside TEST_LAB and the old code is removed after the successors' tests pass), and each tool must be usable individually depending on the use case. Her layout: the LEFT panel is an accordion menu with one section per tool (Prepare and check files with its six steps, Dummy data, Anonymise, Recipe ids, later Stack batches, and the earlier tools while they exist); the centre shows only the tool opened; the RIGHT panel holds the decisions.
Questions 1 to 5 of the coordinator's page:
- 289.2 (look question 1) Write step while items are open: Your answer (Eve, 2026-12-20): a. The step can be opened; the button is off and the text says why.
- 289.3 (look question 2) The three-column layout at her window size: settled by 289.1 (steps move to the left panel); she judges it on the second slice.
- 289.4 (look question 3) The right panel lists the old tools: settled by 289.1 (they move to the left accordion; the right panel holds the decisions).
- 289.5 (look question 4) Wording of the group sentences and of "Apply to every item of this kind": Your answer (Eve, 2026-12-20): a. Keep the wording for now. Her reason: "Apply to every item of this kind" depends on the context, and she cannot judge now how the grouping of items by kind is done; she judges it on the second slice.
- 289.6 (look question 5) The scratch folder of the screen lives in the system temp (a RAM disk on this machine): Your answer (Eve, 2026-12-20): a. Move it to a folder on disk, under the app's own folder in the user folder, so that large files do not fill the RAM disk. READING, flagged: the exact folder is the coordinator's to choose and to check against the path-length budget (D-1165) and the rule that agents never write in the user directory.

**290 (small choices of the night, item 8) The switch "Condition on rows | Drop columns" above the data:** Your answer (Eve, 2026-12-21): a. Remove the switch. Both Try buttons are always there (D-1490); one trial at a time still holds; D-0992 is retired with it. READING, flagged: the help text `app/src/help/home.md` lines 28 and 48 still tell the user to choose "Drop columns" in the bar and must be rewritten with the change.

**291 (small choices of the night, item 1) A step comment, a label or a description rebuilds stored tables:** Your answer (Eve, 2026-12-21): a. Leave it as it is. Her reason: a production recipe is made once and rarely edited, so the rebuild is acceptable. READING, flagged: `recipe_format_spec.md` 7.5 says a note must not rebuild a table; with a the text must say what is true (a comment, label or description of a step or table does rebuild), and the task COMMENT-KEY-ENTERS-THE-TABLE-KEY is closed as not done by decision.

**292 (small choices of the night, item 2) A filter that no longer fits after a data reload:** Your answer (Eve, 2026-12-21): a. Remove it with one notice that names it. Her correction: a change at a table also changes the plots downstream in the graph, so "a filter never changes a plot" (D-0327) is no longer true for a trial; it never changes a stored table or the export. READING, flagged: the notice must say that the plots built from that table go back to the recipe's version; the coordinator checks the built text, and D-0327 is already narrowed by D-1618.

**293 (small choices of the night, item 3) The app refuses to start when the audit is on and HOME has no audit panel:** Your answer (Eve, 2026-12-21): a hidden panel (`visible: false`) counts as no panel: yes. The rule sentence (cascade 6c) is NOT yet approved: she asked that the decisions be reformulated correctly first; the exact words, with problem, context and purpose, come to her for a yes.

**294 (small choices of the night, item 4) A filter while an audit step is being tried:** Your answer (Eve, 2026-12-21): a. The check that removes stale exploration filters waits while a trial is open and runs when it ends. Her reason (READING, flagged): the result she adds to the audit must be the one she looked at.

**295 Idea for the refactoring: running a workflow before the recipe is shown (Eve, 2026-12-21; NOT decided, a possibility to study):** some users seem to want to run a workflow first (for example by a script) and refresh the data, if needed, before they look at a recipe. Two ways to study: (1) a workflow launch button in the lab (a user's own action, in a user space); (2) a launch written in the recipe (a script that starts the workflow and refreshes the data). READING, flagged, for the study: a recipe is method only and travels (workspace_standard.md, relative path authority), and a recipe from somebody else must not run code on the machine of the user; so (2) conflicts with that rule and needs the security viewpoint (`panel-security`) before anything is built; (1) keeps the user in control. What the study should also ask the users: which workflows, how long they run, and whether the data refresh is only a re-read of files.

**295, her follow-up (2026-12-21):** the script would be validated separately, not inside the recipe; a study is wanted. Her picture: a button that launches a workflow that is defined somewhere else, set up for one machine. It is only an idea; some pilot users may need it; she may discard it afterwards. She names the real question: app identity and what her users want, before any build. READING, flagged: this answers the conflict I raised only in part (a script validated elsewhere and launched by a button keeps the recipe method-only), so the study still asks panel-security what the button may start and who may define it.

**296 (small choices of the night, item 5) One file judged "wrong file" for any fault:** Your answer (Eve, 2026-12-21): a. Narrow "wrong file" to the faults of the file (format, missing column, a value that does not fit the declared type); a fault of the machine is told as such, with a suggestion.

**297 (small choices of the night, item 6) Renaming and deleting a place in BLUEPRINT:** Your answer (Eve, 2026-12-21): the user must be able to rename and delete in BLUEPRINT, because BLUEPRINT is where a recipe is made; (a) and (b) become a WARNING with a confirmation, not a refusal. The question names every reader, the steps lost and Undo, and says in plain words that HOME will not open the recipe until it is fixed; the checker shows the problem on the readers; the recipe builder corrects it. (c) keep: deleting the last place of a tier removes the empty tier key. (d) keep: the file keeps its old name and the result line says so. (e) take the shorter question as the warning text. Her reason: a BLUEPRINT that cannot do this becomes like HOME. Matches `BLUEPRINT.md` lines 41 and 57 (ask first and name every reader; BLUEPRINT adds no rule of its own); the built refusals went beyond the design.

**298 (small choices of the night, item 7, widened by her remark) A data copy of a session is removed or changed outside the app:** Your answer (Eve, 2026-12-21): b. That session stops: HOME says that the data of the session was removed or changed outside the app; the session accepts no new audit step and no export; the app and the other sessions go on. Her reasoning: the files are copied into the session, so a missing or changed copy is tampering with the session, and the audit must not rest on it. This replaces the question of two lines in Alerts (the stop message is the one line) and changes D-0968 and D-0764 (a plain error where the table is read). READING, flagged: (1) a copy is hashed once at upload and not checked at every read (`session_register.md` line 69), so a CHANGED copy needs a check before each audit step and each export; the coordinator studies the cost and the exact moments; (2) what a stopped session still lets the user do (look, Restore refused as today, export of what was audited before) is for the coordinator to propose.

**299 (small choices from the builds, point 1) The demo figure "Virulence Variants":** Your answer (Eve, 2026-12-21): the figure is replaced by a heatmap of the frequency of each virulence gene per sequence type (ST). Rows: the STs. Columns: the virulence genes. Colour: the share (%) of ALL the samples of that ST that carry the gene. The number of samples is shown: "n=x" in the row label and the count in each tile, so a reader sees how representative a share is. A gene not found in an ST has no colour (like "no hit"). The resistance status leaves this figure. Her goal: to see whether the ST clusters always, or very often, carry the same virulence genes. Model: the plot "resistance by serovar" of her renewal recipes (the same idea for resistance genes). Why: the old figure (since 2026-04-10) coloured virulence-gene tiles by the ResFinder result of the sample, so words and picture disagreed and the title \"Virulence & MLST Typing\" was never shown; the facet by ST, written then, gave 16 panels too small to read (issues #65, #67). READING, flagged: (1) the table has one row per sample, virulence gene and resistance-gene hit, so the count must be of DIFFERENT samples, never of rows (issue #67); (2) the denominator must be all the samples of the ST; the join keeps only samples with a listed virulence gene, so the coordinator checks that no sample of an ST is missing from the table, otherwise the shares are too high; (3) the demo has 19 STs and 42 samples, so several STs have one or two samples: the n=x label is what makes this honest.

**300 (small choices from the builds, point 2) A saved session holds a drop that a plot now needs (Restore):** Your answer (Eve, 2026-12-21): does not apply. The case exists only for sessions saved before the stricter rule of the app, or written by hand; all old sessions are removed and the app is not in production. No choice between a and b. READING, flagged: the code that splits such a step off on Restore (`split_key_drops`, later-use rule, `app/tests/test_restore_later_use_drop.py`) then serves only old sessions, so it is a shim for the rule \"no half fixes and no shims\"; the coordinator checks whether any other way reaches it (for example a session whose recipe copy changes because the user takes a new version of the template) and proposes to keep or remove it.

**301 (small choices from the builds, point 4) `labels` (display names of columns):** Your answer (Eve, 2026-12-21): a source table shows the original column names, so it takes no `labels`; `labels` belong to the app and apply in every tier of a joined table (T1, T2, T3), not to a source table. READING, flagged: this is option b (as built: only a joined table accepts `labels`; the recipe format text is corrected: `recipe_format_spec.md` 7.6 says DEC23 puts it \"on the collection, which includes a schema plotted directly\"). What is left for the coordinator to check: the check refuses `labels` on a named T2 or T3 (code J07, a PROPOSAL of the names study), while her principle says the display names hold in all tiers of the table; where the display names are shown in the app today; then propose the exact words for the format text.

**302 (small choices from the builds, point 5a) The guide of a recipe in Audit mode, narrow right panel:** Your answer (Eve, 2026-12-21): keep both the guide and the audit panel visible, and make the guide an accordion panel in the right panel, so that every user expands or collapses it as needed. In addition: the pop-up (\"Open larger\") becomes a movable window that does not block the page, so that a user with a wide screen reads the guide beside the data while working, and a user with a small screen can still use the accordion. Her reason: it depends on what the user has at hand; the two together serve everybody. READING, flagged: today the pop-up is a standard Shiny modal (`recipe_guide_handlers.py:111`), fixed and blocking, and the app forbids external scripts (ADR-071), so the movable window needs its own small script, vendored if a library is used (ADR-071 point 5); it needs a study of small screens, keyboard use and tests first (the coordinator proposes how).

**303 (small choices from the builds, point 5b) The guide in the export report:** Your answer (Eve, 2026-12-21): the guide is not printed in the report; it is appended to the bundle as a file, and the report names it (\"recipe_guide\"). READING, flagged: I read \"recipe_guide\" as the name under which the report and the bundle show it; the file beside the recipe stays `<recipe id>_readme.md` (D-1634); the coordinator checks what the file is called in the bundle today and asks her only if it differs from this reading.

**304 (small choices from the builds, point 5c) The author corrects the guide and the recipe stays the same:** Your answer (Eve, 2026-12-21): neither a silent guide nor a new notice of its own. The recipe version and the version the guide was written for must match, and keeping them matched is the responsibility of the recipe maker: when the guide is corrected the maker changes the version (and the first line of the guide). Purpose: a reader trusts a guide only when it describes the recipe as it is; the version is the one signal that tells a user that both changed together. READING, flagged: this makes the notice of a version difference (N1.2) do the work, so the coordinator checks that a change of `info.version` alone (no step changed) is told to a session that holds an older copy (the notice of a changed template; D-0979 says a comment-only edit does not count: does a version change count?). If it is not told, that is the gap to close, and the rule sentence of the guide (`recipe_guide_build.md` section 6) says it in these words.

**305 (small choices from the builds, point 6) Restore of a session of another recipe:** Your answer (Eve, 2026-12-21): c. Restore opens ANY session on its own copy, also when its recipe is in the list and another recipe is open: the recipe selector moves to the session's recipe, as it already does for a recipe that is not in the list (D-1252). Her reason: everything is contained in the session (register, copy of the recipe, data copies); the recipes in the list are templates; this lets people who do not have the recipe verify results, and the same holds for the import of a reproducibility bundle. This replaces the first half of D-0317 (the refusal \"belongs to another recipe, open it first\"; the second half was already replaced by D-0712). The button stays on. READING, flagged: the checks that decide whether a session may run stay (version of the app, polars and plotnine, the copy of the recipe passes the recipe check, the data copies are there); a trial open in the current recipe asks first whether to leave it (the existing question); the coordinator removes the refusal code (`session_recipe_refusal`) and its tests and updates `session_register.md` line 227.

**306 (small choices from the builds, point 7) The label of a session:** Your answer (Eve, 2026-12-21): b, as recommended. With one main file, or a label that fits, the label stays \"recipe name: file name (date)\"; when two or more files make it long it becomes \"recipe name, date, N files\" with the list of files in the tooltip, so that the date is always visible. Words PROVISIONAL. READING, flagged: the rule for when the short form applies (more than one file AND over the length limit, or more than one file always) is the coordinator's to state in the code comment and the design; I understood her \"b\" as the recommended form (only when the label is long).

**307 (small choices from the builds, point 8) The shown item jumps to the place of a step made for one plot:** Your answer (Eve, 2026-12-21): a. Keep the jump and add one line: \"now showing the place of this plot\" (words PROVISIONAL). Her reason (READING, flagged): a jump with no word looks like an error and changes what the user sees without a word.

**308 (small choices from the builds, point 9, Exploration) "Table to view" when the carried choice is T3 and the table picked has no such place:** Your answer (Eve, 2026-12-23): accepted the proposal. The carried "T3" goes to the table's own named T3 if it has exactly one; otherwise to its named T2 if it has exactly one; otherwise to T1. The control always shows which place is chosen. A missing place is simply not listed (no greyed buttons). Her reason (READING, flagged): the user keeps the nearest level below that exists and always sees which one it is.

**309 (small choices from the builds, point 10, Exploration and Audit) Long names in the Compare titles and the table list:** Your answer (Eve, 2026-12-23): a. A long name is cut after two lines with "..."; the full name shows on hover. Her reason (READING, flagged): titles stay tidy and nothing is lost.

**310 (small choices from the builds, point 11, Exploration and Audit) Decision numbers (D-....) in what a user reads:** Your answer (Eve, 2026-12-23): a. Remove them from every message and page a user reads (51 strings in 18 code files, and the 15 documentation pages that cite them). They stay in code comments and in the "Where:" lines. Her reason (READING, flagged): a user cannot look a number up; plain words were asked for.

**311 (small choices from the builds, point 12, no mode; also the coordinator question about retiring old code) Retire two pieces of dead code:** Your answer (Eve, 2026-12-23): a. Retire the script `assets/scripts/debug_bootstrap_viz_yamls.py` and the function `compose_candidate_plan_book` now. Keep `engine_keys_migration` (old recipes and three user messages need it) and look at it again at the next release. Her reason (READING, flagged): nothing in the app uses the first two; the third still helps users.

**312 (small choices from the builds, point 13, Exploration and Audit) "template" and "recipe":** Your answer (Eve, 2026-12-23), in her words reformulated: the recipe TEMPLATE is what the user chooses from the list when creating a new session. The RECIPE is what is used inside a session (the session's own copy). Where a text could be unclear about which of the two it means, the coordinator and the agents must say it precisely (name which one, or say "the template in the list" or "this session's recipe"). READING, flagged: this is the reverse of my first suggestion (recipe for what the user opens, template for the kept copy); it matches earlier decisions (the list of recipes are templates; a session works on its own copy; D-1034, D-0954). The coordinator checks every user message and page that uses either word, and the notice "template changed" keeps the word template for the list version.

**313 (small choices from the builds, point 14, Audit) The report names a place the way HOME does:** Your answer (Eve, 2026-12-23): a. The export report writes "T2: <label>" like HOME, not "Place c_t2 (tier 2)" (`app/modules/audit_places.py:229`). Her reason (READING, flagged): one name for one place.

**314 (small choices from the builds, point 15, Audit) The notice of a changed template:** Your answer (Eve, 2026-12-23): a. Show the words of what differs; put the internal key in a fold the user can open (`app/modules/template_notice.py:176-192`). Her reason (READING, flagged): clean for users, the recipe maker can still find the key. This ends the list of 15 small choices (points 1 to 15 answered: 299 to 314).

**315 (Restore and a half-written trial, Audit; the coordinator's question 1 after items 305 and 306) A trial that is written at some places and pending at others, when the user presses Restore:** Your answer (Eve, 2026-12-23): b. Before a Restore, when a trial is partly written, ask the same question as at a new Try or at Discard ("N places have no step. Leave them out?"), so the user can cancel the Restore and finish the trial. The question appears only in that half-written state. Her reason (READING, flagged): a Restore replaces the steps on the screen, and pending places must not be lost without a choice.

**316 (session label, changes the date in 306, Exploration and Audit) The date in a session label is the day the session was made:** Your answer (Eve, 2026-12-23): a. The date in the label is the day the session was made, not the date of a data file. This replaces the file date in "recipe name: file name (date)" and in the long form "recipe name, date, N files" (item 306), and the question about the newest file date disappears. The file dates, names and hashes stay in the register, the session card and the tooltip; Restore still names a changed file with its date (D-0744). Her reason (READING, flagged): the hash and the session copy already identify the files; the date in the label is only for the eye, and the day of making is always right and differs between sessions. Not decided: her idea of a recipe date in `info` (a date key on the template, shown on the card); I recommended only an optional `info.date` on the card if she wants it, and she has not answered. The threshold for the long form (80 characters, PROVISIONAL) is still open.

**317 (session label, replaces the label of 306 and the file part of 316, Exploration and Audit) The label holds the recipe name and the day the session was made, no file names; the app keeps labels unique:** Your answer (Eve, 2026-12-23): b. The default label is "recipe name (session date)". File names are NOT in the label: a recipe template asks for data with a standard scheme, so the file name carries no information; the files, their dates and hashes stay on the session card and in the tooltip. The long form "recipe name, date, N files" and its threshold (80 characters, `LABEL_LONG_FORM_CHARS`) are removed. When two sessions would get the same label, the app makes them different. READING, flagged: how (a number such as " (2)", or the time of day) was not chosen by her; the coordinator proposes the simplest and tells her in a sentence. The user can still edit the label. Her reason: the recipe template defines which data it needs, so what the files are called does not help the user.

**318 (columns: `labels`, the field `ui_label`, and the tracking of created columns; follows 301; all modes) A study first, nothing built yet:** Your answer (Eve, 2026-12-23): a study. The use of column names and explanations must be identified before anything is built. Facts given to her (verified): the app reads `ui_label` for recipes, groups, plots, tables and named places, but no code reads the `labels` of a joined table or the `ui_label` of a field in `input_fields`; a created column has no format of its own: it comes from a step (one column per `polars_with_columns` step), the last `polars_select` publishes the columns, and no column-by-column origin exists (the column check R10 is not decided). Her view so far: an explanation of a SOURCE column could be a plus, but the recipe maker cannot be forced to write it; it must stay optional and light (READING, flagged: nothing required, no check that refuses a recipe for lacking it). Options she heard and has NOT chosen: show the real name with the explanation on hover (E); show a display name with the real name on hover (A); remove `labels` (D); leave the key doing nothing (C); a description key in `input_fields` and `labels` for created columns. Item 301 stays as decided in principle (labels belong to the app, all tiers of a joined table), but its build (labels read on screen) waits for the study.

**319 (demo recipe, table `ST22_Anchor`, closes or keeps issue #67; the coordinator's question after the heatmap) One row per sample x virulence gene x resistance hit: NOT decided, a study first:** Her idea (Eve, 2026-12-23): instead of splitting the table, add a grouping that counts the hits per sample in an extra column, then ungroup for the heatmap if needed; she finds this more normal. She asks the data science viewpoint to find what is usually done for this kind of data. READING, flagged (mine, to be checked by the study): a per-sample count column keeps the rows (still one per hit), so a row count stays wrong unless the user reads the count column; splitting into a virulence table and a resistance table gives one row per sample and gene. Options still open: (a) keep per hit and say so; (b) split in two; (c) one row per sample; (d) her idea, a per-sample count column (a grouped count kept on every row). Nothing is built before her choice.

**320 (the virulence heatmap of the demo, Exploration and Audit; follows 299) The column "(no listed gene)" for a sample with none of the 11 genes:** Your answer (Eve, 2026-12-23): a. Keep the column; the data science viewpoint verifies it (that the percentage per sequence type counts every sample of the ST, that the column is told honestly, and that it fits her rule of 299 that a gene not found has no colour). Her reason (READING, flagged): the share stays honest because every sample of the ST is in the denominator. The demo data never produces such a sample today.

**321 (recipe guide, part 2 of 302; Audit) The movable "Open larger" window is our own small script, with keyboard use:** Your answer (Eve, 2026-12-23): first b (a library), then changed to a after seeing that a library saves only about 40 lines of dragging, adds a dependency, a licence and updates to keep, and leaves the keyboard work to us. Final: a, our own small script (about 100 to 150 lines) on the browser's own `dialog` element opened without blocking the page, drag by the title bar, and the keyboard included (Escape closes, focus goes in and returns, the window is reachable with Tab). No library, nothing to vendor. Narrow screens (under about 900 px) keep the folding panel; the accordion part of 302 is already built. About one builder day with browser tests.

**322 (the line "incomplete removal" beside the sample counts; D-1650; Audit) What the line checks:** Your answer (Eve, 2026-12-23): c, both, as two separate sentences: (a) the same condition still matches rows at another place of the lineage that has the column and was not chosen; (b) look-alike ids remain after the removal (for example " S2" or "s2" after "S2"). Both only inform and block nothing. Her note: the data that reaches the app should already be verified and clean, produced by a pipeline, so look-alike ids should not normally exist. READING, flagged: sentence (b) is a safety net for data that is not clean, so its words say what the data holds and never blame the user; the coordinator words it that way and says it in the rule text with its purpose (the problem: an unclean id keeps a sample in a figure after its removal; the context: data from a pipeline should be clean, but the app does not assume it; what it protects: the figure).

**323 (D-0820, how the trial detects an earlier step that computed a value over rows; Audit) Keep reading the formula text, and a note for the refactor on warnings:** Your answer (Eve, 2026-12-23): a. Keep the reading of the formula text with its limit written down in `current_limits.md` (option c, reading the formula with Polars itself, stays a later possibility). Her note for the refactor (a task, not a decision of a rule): the app pushes control and warnings onto the user; it is normal that a change upstream changes things downstream; the refactor must review which warnings and information the app gives and ask whether it needs to capture everything. READING, flagged: the review covers every warning and information line of the app (the trial sentences, the audit lines, the notices of the panels), each with its purpose; nothing is removed before she decides case by case, and D-0149 (no warning without a reason) is the starting rule. NOT answered yet: whether `top_k` and `bottom_k` join the list of D-0821.

**324 (D-0821, the steps that keep only some rows; Audit) `top_k` and `bottom_k` join the list:** Your answer (Eve, 2026-12-23): a. `top_k` and `bottom_k` join the list of D-0821 (`head`, `sample`, `unique`, `tail`, `slice`, `limit`, `gather_every`): they bring no other row in. Her note for the refactor (a task, not a rule): these actions are more data wrangling than audit and are probably not what our purpose needs; at the refactor, review what to do with them (keep them as recipe steps in T1 and T2 only, allow them in the audit, hide them from the audit, or retire some). READING, flagged: nothing is changed now; the coordinator lists them with where each is used (recipes, tests, the audit) so she can decide.

**325 (a joined table as the ingredient of another join; the map of BLUEPRINT; follows D-0344) A study first, D-0344 stays in force meanwhile:** Her words reformulated (Eve, 2026-12-23): what must be refused is a join step inside a join step (a nested join). A table that is the RESULT of a join (A+B) joined with C should perhaps be possible, but only if the ingredient is a complete tier. She asks for a study. Facts given to her (verified in `recipe_format_spec.md` and D-0344): A+B joined with C is already possible as ONE joined table listing A, B and C with two join steps; what is refused (code F05) is a joined table that names another joined table as ingredient; the cost of the rule is that the same A+B join step is written again in each joined table that needs it. READING, flagged (mine): "a complete tier" means the finished tier of the other joined table (its tier 1 result), never a named place in the middle of it. The study must say: what a complete tier is here; what lineage, audit places, the map, sessions and the export would do with a chain of joins; the red places of the audit (a join the app does not follow); and whether a real recipe needs it. Until then: the rule F05 and HOME stay as they are, and the map question (refuse, mark "!", or keep drawing the chain) is parked; the task GRAPH-REFUSES-JOIN-OF-JOINS waits for the study.

**326 (rule sentence S3, a lesson for developers about reading several controls at once after a Restore; Audit) Not added:** Your answer (Eve, 2026-12-23): no. The bug (the old mode written back over the new one after a Restore, so the panel with the audit steps stayed empty) is fixed and has a test that fails if it comes back (`app/tests/test_mode_control_stale_input.py`); she asks whether a rule is needed when the problem is solved and the lesson is learned. READING, flagged: the sentence S3 is not written into `ui_implementation_contract.md`; the coordinator uses the same test for the other rule sentences (S4, S5, S7, N3, 6c, guide version): a sentence is added only when it prevents a mistake that a test does not already prevent. The coordinator removes S3 from the open list.

**327 (rule sentence S4, one line in the map of the files, `rules_app_structure.md` section 2; all modes) The line for `page_connection.py` is added:** Your answer (Eve, 2026-12-23): a. Add the line: "`page_connection.py`: keeps the page of the user connected while the app works for a long time (opening a large recipe). Without it the web server closes the page after 20 seconds without an answer, and the user sees a grey page that never comes back. (No Shiny.)" Her reason (READING, flagged): it labels a file whose use is invisible, so it is not removed by mistake.

**328 (rule sentence S5, the examples in the documentation, `rules_documentation_aesthetics.md` after the line on appendix examples; all modes) Yes, in a shorter text:** Your answer (Eve, 2026-12-23): yes, simplified, with "when possible". The text: "Purpose: an example in the documentation must work in the app. Context: the app changes, and an example typed on a page does not. Rule: when possible, take examples from real tested files, shown with an include. A few typed lines are allowed to explain one point. A test checks each example against the app and fails when the app refuses it: correct the page, never silence the test." The details (the marks for blocks that are not recipes, no mark added only to make the test pass) go into the comment of the test `app/tests/test_docs_examples.py`. The sentence is added when that test is in dev (it is on the branch of the new recipe format). Section 1 of the same file already says that documentation and code are kept in sync. Her reason (READING, flagged): the text must be as simple and understandable as possible.

**329 (rule sentence S7, three older sentences about random layers, `rules_viz_factory.md` section 8; Exploration and Audit) Yes:** Your answer (Eve, 2026-12-23): yes to the three corrections, so that the rule agrees with D-1603 (an exact random layer has its seed written in the recipe; a `modif_` component has its own default seed). The three new texts are those of `tmpAI/reports/rule_sentences_S3_S5_rewritten.md`, section S7. The app already does this; only the rule text was wrong.

**330 (the sentence N3, the second-model check, `.claude/workflows/agent_dispatch_howto.md` section on reviews; D-1572; for agents) Yes, with the kind of document named:** Your answer (Eve, 2026-12-23): yes, but say precisely which documents: the ADR log and the build rules (the rule files, the design pages, the ledger), NOT the user documentation. The text: "Purpose: a document that replaces decisions or rules is what everybody works from afterwards, so a sentence in it that is wrong or that nobody decided becomes the rule without Eve seeing it. Which documents: the decision records and build rules (the ADR log, the rule files, the design pages and the ledger), not the user documentation. Rule: before Eve sees such a document, an agent on a different model than the writer checks every sentence against the code and the decision ledger, and adds a list of what it could not confirm. Eve gets the document together with that list."

**331 (rule 6c, the audit needs the audit panel, `rules_app_features_flags.md` after rule 6; follows 293; Audit) Yes, in the shorter text; and the templates of the flag files carry comments that say what each flag requires:** Your answer (Eve, 2026-12-23): yes to the shorter text: "6c. FATAL: the audit needs the audit panel of HOME. Purpose: every change of a result is recorded with its reason, so a user who can try an audit step must be able to add it. Context: the reason and the button "Add to audit pipeline" are in the audit panel of the right panel. Rule: if `t3_sandbox_enabled` and `interactivity_enabled` are both on, and the right panel of HOME has no `audit_stack` slot, is set to `visible: false`, or the file has no `workspaces` block, the app refuses to start and the error names the flag and what is missing. A panel that is only folded is not refused. The flags are those of the file together with the deployment's `app_features_override`." Her request: the templates for the flag rules (the app features files and the deployment templates) get a comment next to each flag, for example "# if on, then xx is required on", so that the person who writes a file can check it. READING, flagged: the comments say what each cascade rule of `rules_app_features_flags.md` requires (rules 1 to 8) in the words of the rule; they must not drift from the validator, so the coordinator derives them from one source or adds a test that the comments name every requirement of `AppFeaturesValidator`; the files concerned are `config/app_features/*.yaml` and `config/deployment/templates/`.

**332 (rule sentence on the version of a recipe and of its guide, section 6 of the guide rule and `rules_data_analysis_recipe_structure.md`; follows 304; Audit and Exploration) Yes:** Your answer (Eve, 2026-12-23): yes. The text: "The version of the recipe (`info.version`) and the version named in the first line of its guide must match. When you correct the guide, raise the version and update that line; when you change the version, update that line too. Purpose: a reader trusts a guide only when it describes the recipe as it is. The app only compares the two and says when they differ; it never writes either (D-1663)." This closes the open rule sentences: S3 not added (326), S4 (327), S5 (328), S7 (329), N3 (330), 6c (331), the guide version (332).

**333 (TEST_LAB, the central panel when "Prepare and check files" is chosen; PROVISIONAL words, the screen is hers to see) The central panel says what the tool does:** Your answer (Eve, 2026-12-23): a. The text below replaces the sentence "Add your files. Nothing is written until every item is decided, and your files are never changed." at the top of the central panel, and keeps the closing promise. Text: "Prepare and check files. Check that your data files are clean and ready to use in HOME. Add one or more files, the metadata file too: it is often where the problems are. The app looks at the ids and fields of all the files together, shows each problem as an item, and you decide what to do with it. (1) Check ids and fields: do the sample ids match across the files? Are the fields the recipe expects there? (2) Decide each problem: for example "S2" and " S2" with a space; your decisions are written in a copy of the file. (3) Similar spellings: "S2" and "s2" may be the same id; the app only suggests, and you decide. (4) Convert the format: files such as .csv, .xlsx or .xls become the tab-separated UTF-8 file that HOME reads. (5) Check that HOME accepts the copies: they go through HOME's own Data Import check. Your files are never changed. Nothing is written until every item is decided." She asked that the remarks on pilot users and on pipelines are NOT said on the screen. Her reason (READING, flagged): the user must know what the tool is doing; the metadata file is often where the problems are; the data should be clean, and the option to check it is good for the user.

**334 (TEST_LAB, what she saw trying the example files; PROVISIONAL words) Show what was detected, say it may be wrong, a clear sentence for a table with no id column, space in the record, and a folder layout for the written files:** Her feedback (Eve, 2026-12-23), as requests: (1) "Use the proposal" is a good idea, but the screen never says what the proposal is. For a text file (for example `amr.csv`, which uses a semicolon) the screen must show, before she chooses, the DETECTED encoding and the DETECTED separator, and say that the detection might be wrong; "Use the proposal" then means "use what was detected", and she can change it. The same for `lookup.tsv`, whose original format was unclear. (2) A sentence for a table that has no id column: "This table has no id column (for example a look-up table)." (3) In the record of changes, a blank line between the decisions, with the log number, to be easier to read. (4) A clear explanation of what each written thing is: the new data (the corrected copies) and the record of the changes. Her idea (not decided): write the new data in one folder and the record of changes in another, with a `readme.md` that says what is what, so that she can select only the data for upload afterwards and knows the content of each file. Checked by me (verified in `app/testlab/model.py:386-388`, branch `task/testlab-screen-fix`): the button already uses the detected encoding AND the detected separator; the screen shows them only after the choice, not before. Not checked: what the screen writes today in its folders and where. The coordinator reports that, with options for the folders, before building (4).

**335 (TEST_LAB, the left panel; PROVISIONAL) The Alerts accordion comes first under the workspace chooser, and the format texts must say what is detected and what is proposed:** Her feedback (Eve, 2026-12-23): (1) the Alerts accordion has been moved down in TEST_LAB; it must stay the first accordion under the workspace chooser, as in the other workspaces; this is only an order matter. (2) Her point on item 334, made clearer: she does not say the detection is wrong; the screen does not make clear WHAT is detected and WHAT is proposed and why; it is a matter of how the text is conveyed to the user. The request in 334 stays as written. (3) She has not yet started on the six questions of the TEST_LAB page; none is answered (question 1 is not answered).

**336 (TEST_LAB, "Save my choices so far" and the reuse of a saved record; PROVISIONAL) The reuse is built before the screen is merged:** Your answer (Eve, 2026-12-23): a. Her question was what the purpose of saving before finishing is, and whether the record can be reimported. Facts (verified in `.claude/design/spaces/TEST_LAB.md` line 249 and 180 and `app/testlab/screen.py` line 15, branch `task/testlab-screen-fix`): the button downloads `decisions.yaml`, the decision record without a copy of the files, so that an interrupted run can go on later; the tool keeps nothing when the page is closed; the design describes the reuse (text 16: "Reuse its N choices? They apply only to the exact values they name. [Reuse] [Start fresh]") but this screen does not draw it. Decided: build the reuse (add the record again, say which files are unchanged and which changed, apply a choice only to the exact values it names, ask only the new items) before the TEST_LAB screen is merged.

**337 (TEST_LAB, lab sessions; REOPENS the stateless toolbox of ADR-084 section 1, D-1179, D-1180; changes 336) A study of lab sessions first; the reuse of 336 waits:** Your answer (Eve, 2026-12-23): a. Her idea: lab sessions, to continue ongoing work in an easy way, as better for the user than a record file. The study decides between: the record file and its reuse (as decided in 336), lab sessions that keep the files, decisions and record like a HOME session, or both. The study must also ask whether a lab session and a HOME session are the same kind of thing (HOME already has a register, a copy of the data and the rules for a changed or deleted copy, items 298 and 305), what a lab session stores and for how long, and what it costs in storage, rules and tests. The build of the reuse of 336 is on hold until she has the study. The TEST_LAB merge waits for her look at the screen as before. Flagged: this reopens a decided principle (stateless toolbox); it is reopened on merit, at her request.

**338 (TEST_LAB, question 1 of the page: an id that loses its question; PROVISIONAL) A decision is propagated and the check runs again:** Her answer (Eve, 2026-12-23): when `S008` becomes `S001`, the app needs a propagation and a verification: the change goes either to one file or to every file, and it can change the following questions, so a NEW LOOP of questions must run after it. She asks for solutions. Facts (verified in `.claude/design/spaces/TEST_LAB.md` section 6.1 and 6.2, not run): the id columns of all files form ONE set, "Use `<value>` for all" changes every place where that value occurs in an id column of every file, "Type a value" changes only that member; the re-check after decisions runs before Write and only for repeats made by the decision (a new item); the page says one decision already turned 16 open items into 10. READING, flagged (mine): this makes question 1 option (a): the app keeps asking about `s008`, and the check runs again on the copy after every decision, not only before Write. The coordinator brings solutions: (1) the scope of a decision is said plainly on screen before it is taken ("in all files, 3 places" or "only here"); (2) after each decision the whole check runs again on the corrected copy; an id that has lost its partner (here `s008`, with no `S008` left in the metadata) becomes an item; (3) the new items are shown as new, with the decision that made them; (4) Undo goes back to the earlier items. Questions 2 to 6 of the page are not yet answered.

**339 (TEST_LAB, question 2 of the page: writing when the similar-spellings check was not made; PROVISIONAL words) The check is never skipped: above the cap the tool stops, and nothing can be written:** Her answer (Eve, 2026-12-23): b. Below the cap (`SIMILAR_CAP` = 2,000,000 candidate pairs, `libs/utils/src/utils/value_variants.py:77`; only ids missing from at least one file are compared with the ids of the other files) everything is checked. Above it the tool STOPS with one plain message (what is counted, that the files may not belong together or use different ids, and that the user must check the files) and nothing can be written or exported until the user adds other files. This replaces "skipped and say so" of the design (`TEST_LAB.md`, the sentence `similar_not_looked`). Her reason (READING, flagged): a skipped check is no check; so many disagreements are not spelling mistakes, they are a sign that the files are wrong. The coordinator tells her whether a faster comparison could raise the cap.

**340 (TEST_LAB, ids that carry a shared ending or beginning such as `.fasta`; PARTLY REOPENS D-1175, which retired the step that changes all ids of a column at once; PROVISIONAL words) A pattern removal is proposed before the check:** Her answer (Eve, 2026-12-23): a. Her case: ids written as `<sample_id>.fasta` in one file and `<sample_id>` in another cause very many disagreements (and would reach the cap of 339). Decided: when the tool sees that many ids of one file share the same ending or beginning that the other files do not have, it PROPOSES to remove it, shows how many ids change with three examples, and records it as ONE decision with its pattern (Undo works as for the others); the check then runs on the changed copy. Facts (verified in `data_matching.md` lines 44 and 62): the kind `AFFIX` (one id inside another, for example `S001` and `S001_R1`) exists as a weak look-alike, and the bulk "Apply to every item of this kind" is PROVISIONAL (not run by me on `AFFIX`). The pattern is detected, never applied without her click; the original file is never changed. Flagged: it reopens D-1175 in a small way, on merit, for a shared ending or beginning only.

**341 (TEST_LAB, question 3 of the page: a typed id that already belongs to another sample; PROVISIONAL words) The app asks, and tells whether the rows are equal:** Her answer (Eve, 2026-12-23): a, with two conditions. (1) The question "Make them one sample" or "Go back" must INFORM whether the rows of the two samples would be equal: in each file, are the rows identical, or do they differ, and in which columns; if they differ, the merge can introduce false data when the correction is not done correctly (two rows for one id, with values that disagree). (2) If she accepts the merge, the whole process is re-evaluated exactly as in 338 (every decision runs the check again on the corrected copy), so that no question is missed. READING, flagged (mine, the coordinator verifies): the message names the two ids and the files, lists for each file the rows of both samples with "identical" or "different in: <columns>", and says that after the merge a file may hold two rows with one id; how a repeated id is treated (the metadata refuses a repeated id) is checked in the code and said on the screen.

**342 (TEST_LAB, question 4 of the page: very large files; PROVISIONAL) The total size is shown and a warning comes above a limit; the limit is set after measuring:** Her answer (Eve, 2026-12-23): a. Show the total size of the added files; above a size, warn that this can be slow or use much memory; the user decides whether to go on; nothing is refused. She asked for the possible consequences; they are listed in the chat as NOT measured: memory (the whole file is read; the machine can run out of memory), time (the page looks frozen), a shared server (one large file slows everyone, the reason for a fixed maximum a deployment could set later), disk (copies and the record double the space). READING, flagged: the warning limit is not chosen; the coordinator measures the tool on made-up files of about 100 MB, 500 MB and 1 GB (memory and time) and proposes a number, which she confirms.

**343 (TEST_LAB, the Dummy data tool, the banner at the top of the central panel; PROVISIONAL) The grey text goes on a new line:** Her feedback (Eve, 2026-12-23): on the Dummy data tool, the grey text of the central top banner is put on a new line; otherwise the banner is fine. Question 5 of the page (her layout and its two details) is NOT answered by this; I ask it again.

**344 (TEST_LAB, the Dummy data panel holds a new tool and the older generator for one file; D-1187 kept the older tools until their successors are tested) The old generator is removed once the new tool is tested and misses nothing:** Her answer (Eve, 2026-12-23): remove the old tool, but first find out whether it adds any function or feature that the new tool lacks; test the new tool properly, then remove the dead old tool. Facts (verified in `app/testlab/words.py:589-595`, `app/handlers/test_lab_handlers.py:594-648`, branch `task/testlab-screen-fix`): the panel "Dummy data" holds both; the linked columns ("Columns that belong together") are NOT removed and are in the new tool. NOT compared yet: the features of the old generator (for example the named error scenarios and the deliberate errors of `TEST_LAB.md` section 12) against the new tool; the coordinator lists them. Rule for the result: a feature of the old tool that the new one lacks is brought to her one by one (keep, move into the new tool, or drop), never dropped silently.

**345 (TEST_LAB, question 5 of the page: her layout; PROVISIONAL) The layout is right for "Prepare and check files"; the right panel of every tool lists the choices the user made:** Her answer (Eve, 2026-12-23): for "Prepare and check files" the layout is good and the list of settled items on the right is enough. For the other tools she says the sentence "This tool has no decisions." is wrong: a tool has decisions, which are the CHOICES the user had to make (for Dummy data: the columns that go together, the number of rows, the seed, whether the real id map is given). She will check the other tools to say if more must be specified. READING, flagged: the right panel of every tool lists the choices the user made in that tool, in plain words, and the sentence "This tool has no decisions." goes; a panel with no choice yet says "No choice made yet." (words PROVISIONAL). The layout (tools on the left, the open tool in the centre, decisions on the right) counts as decided for her, now that she has seen it (item 289.3).

**346 (TEST_LAB, question 6 of the page: the wording of "Apply to every item of this kind"; PROVISIONAL) The wording is good for now:** Her answer (Eve, 2026-12-23): yes, the wording is good, at least for now; with use and other people using it, it may be revised. This closes the six questions of the TEST_LAB page: 1 (338), 2 (339), 3 (341), 4 (342), 5 (345), 6 (346). TEST_LAB can merge after the open build requests of 334, 335, 338 to 345 are done and she has seen them (item 336 and the reuse wait for the study of lab sessions, 337).

**347 (TEST_LAB, the earlier tools; PROVISIONAL; follows D-1187, D-1175, D-1163) Scaffolding is removed from the lab; Excel tabs are chosen in Prepare and check files; Anonymise stays with two folders; the batch tool is planned:** Her answers (Eve, 2026-12-23) after looking at the lab: (1) the grey text goes on the next line in the first banner of the central panel, for ALL tools (as in 343). (2) Data analysis recipe Scaffolding: it moved into BLUEPRINT, so it is removed from the lab (TL10). READING, flagged: she asked whether the old tool writes the new recipe format and adds anything BLUEPRINT cannot do; not compared; the coordinator checks before removing, and brings any missing feature one by one. (3) File reformatting: she asked whether it can take every tab of an Excel file to make the datasets, because one workbook often holds most of the source tables of a recipe, some tabs unused. Fact (read in `app/testlab/model.py:394-402`, not run on a real workbook): "Prepare and check files" lists the sheets of a workbook, the user ticks the tabs to take, each becomes its own table (`<book>_<sheet>.tsv`) and all take part in the same check; so the separate reformatting tool adds nothing and is removed at TL10 after the coordinator tests a made-up workbook with several tabs and makes the choice of tabs clear on the screen. (4) Anonymise stays; she accepts the proposal: the anonymised files go in one folder (to share) and the mapping and the record of the run in another (to keep private), with a `readme.md` saying what is what, and a plain note, before and after the run: "Do not send the mapping file. Keep it safely." (5) The batch tool "Stack batches" is planned and decided (D-1211, D-1253 to D-1256, D-1549 to D-1551, D-1554, D-1555): the code is built (`libs/test_lab/src/test_lab/batches.py`, TB1 and TB2 done), the name patterns (TB1b) are built on a branch with three review fixes open, the screen (TB3) is NOT built and waits for the TEST_LAB screen. Not answered: the removal of "ID Reconciliation" (the set check replaces it; the coordinator checks first); she wants to look at the lab again before more questions.

**348 (BLUEPRINT, the top banner of the central panel; and a reported fault with files made in the lab; PROVISIONAL) The grey text goes on a new line in BLUEPRINT too; the file the lab wrote is UTF-8, so which file BLUEPRINT could not read is asked:** Her feedback (Eve, 2026-12-23): (1) the same rule of the new line in the top central banner for BLUEPRINT: the grey text on a new line (so now HOME, GALLERY, BLUEPRINT and every TEST_LAB tool share the two-line banner; the coordinator checks all). (2) She tried BLUEPRINT with the files she made in the lab test; it could not read `amr.csv` because she had chosen the Windows encoding in the lab; she says the lab must output what the app can read, and calls it a bug. Facts checked by me (read, from the zip `testlab_copies (1).zip` in her Downloads folder and the lab's own work folder, not changed): the lab wrote `amr.tsv` as UTF-8, tab-separated, LF (`file` says "UTF-8 text"; "Tromsø" is stored as the two bytes C3 B8); the original `amr.csv` (Windows-1252, semicolon) is her INPUT, not the output. So the lab output looks right; the file BLUEPRINT could not read may be the original `amr.csv`. NOT yet answered: which file she gave to BLUEPRINT. If it was the original, the fault is on BLUEPRINT's side: it must say in plain words that the file is not UTF-8 and point to the lab (as HOME already does). If it was `amr.tsv` from the lab, it is a real bug and the coordinator reproduces it.

**349 (BLUEPRINT, "New recipe from data files": a refused file and a new upload; a reported fault, not a decision; PROVISIONAL) Uploading new files after a refused one did not replace the earlier state:** Her report (Eve, 2026-12-23): she first uploaded the wrong file (the original `amr.csv`, which BLUEPRINT refuses), then uploaded the new files from the lab, and the new files "did not take"; after a page refresh it worked. So the lab output is not the cause (item 348: the three lab files are read by BLUEPRINT's own reader). Likely cause (READING, flagged; not reproduced; the code of `UploadedFiles` in `app/blueprint/new_recipe_flow.py` says a file of the same name replaces the earlier one): the state of the screen after a refused file (the refusal line, the file list, the read of the tables) is not cleared by the next upload. The coordinator reproduces it in a browser (upload a refused file, then the right files, without a refresh) and fixes it with a test.

**350 (BLUEPRINT, "New recipe from data files": step by step; CHANGES the scaffold design BP-S12d, D-1163, D-1181; PROVISIONAL words) The recipe is made step by step: the first screen holds the tables only, a popup previews the data, the joins come later:** Her answer (Eve, 2026-12-23): yes to all three points. (1) The first screen asks only, for each file: the table id, the id column (or "no id column"), and the kind of table (data, metadata or look-up, D-1404); nothing about joins. (2) A popup previews each table before the choice: the first rows of the file as read (20 rows proposed, PROVISIONAL), with the proposed type of each column. (3) The recipe is created with the tables only; the joins are added later in the open recipe with "New join" (exists, `screen.py:1300`), the map and the checks helping. Her reason: making a recipe must be possible step by step; everything at once is too much for the recipe maker, and the step by step way also lets the AI helper (BLUEPRINT's Claude helper tab) help at each step. READING, flagged: a recipe with a metadata table and no join yet shows its problem in BLUEPRINT until the join is added (HOME's gate refuses it, S11; BLUEPRINT may hold it while it is built), and the screen says in one plain line that the join is the next step; a recipe of source tables alone is valid; the join code of `scaffold.py` stays and is used by "New join".

**351 (session data copy changed outside the app; item 298, D-1689; the build of the check is OUT OF SCOPE) The user does not change the files of a session:** Her answer (Eve, 2026-12-23): the copy of a data file in a session is not something the user edits. The data is imported INTO the session; if the user wants new data, it is imported into the session through the app, which means a new session. A note already says that the user must not read or change the session folder directly, and the session folder is not read at a sync. So the stop check, its four choices (what a stopped session shows, a copy changed back, the session zip, an upload changed while it waits) and the three message drafts are not built. READING, flagged: this sets aside the build asked by item 298 and D-1689 (the stop of a session whose copy was removed or changed); she decides that outside changes to the session folder are not a case the app supports. The coordinator checks two things before closing it: (1) where the note is written and whether it is in the user documentation and the session design page (`session_register.md`); (2) the finding that HOME's sync makes a new session on a changed copy and that the new session reads from the old session's folder (`home_theater.py:2527, 2566`, `session_manager.py:695-715`): her words say a session folder must not be part of the sync, so the coordinator reports what the sync reads today and proposes what is left to do, for her yes. The wrong advice "upload the same file again" is also reported (same pages).

**352 (the line of the app's responsibility; a PRINCIPLE for every user space; decided with 351; PROVISIONAL words) What the app is responsible for, and what it is not:** Her answer (Eve, 2026-12-23): yes, this is the line. The app cannot prevent every bad thing when a user really wants it to happen, so the line is written down. One test: **can a user cause this by doing the normal steps in the app?** If yes, it is ours. If it needs work outside the app on the app's own files, it is not ours, and no new guard is built for it. IN our responsibility: the app's own bugs; everything that enters the app (uploads, imports, bundles and zips from others: checked, and a refusal says plainly why); mistakes a normal user can make in the app (we inform and verify, and never choose for the user); what the app writes (results and the audit record honest and reproducible). NOT our responsibility: a user who edits, deletes or replaces files in the app's own folders (sessions, stored tables) outside the app; the machine (disk faults, sync or backup tools, antivirus); a user who really wants a bad result. What is already built is NOT removed now: whether an existing guard against outside tampering is still needed is judged at the app refactoring, case by case, with this test, unless one is found unnecessary before. Until then no new guard of this kind is added. READING, flagged: this is the reason for 351; it is a rule for agents (purpose, context, rule), so a rule sentence goes where the rules of the project are written, after her yes to the exact words; the coordinator also lists the guards that exist today against outside changes (for example the checks of D-0968, D-0764, D-1296 and the hash chain of the audit log) as input to the refactor review, and removes none.

**353 (K2, Restore, Audit; changes the question of removing the key-drop split; PROVISIONAL words) An audit step is accepted only if it can be restored; a round-trip test; a list of what an audit step accepts and refuses:** Her answer (Eve, 2026-12-23): the app must be homogeneous; a session that cannot be restored to continue the work has no point. So any audit step that would break Restore is not accepted at "Add to audit pipeline"; Restore never has to refuse a step the app accepted. She agrees to: (1) the Restore check (`split_key_drops` and the rest) is NOT removed now; it stays as the safety net under 352 and is judged at the refactor; options A and B are not taken now; (2) a round-trip test: for each kind of audit step, add it, save, restore, and get the same table and the same plots; a step that fails the test is refused at Add; (3) the coordinator checks whether such a test exists and which kinds of step it covers. She adds: it must be clarified what an audit step can accept and what it must refuse, with a test for it. READING, flagged: (a) the coordinator writes ONE list in plain words (a table: kind of step, what is accepted, what is refused, why, the decision, the test, whether the round trip is tested), from the code and the ledger, and shows it to her before building; (b) the round-trip rule goes into the design page of the audit and `home_guardrails.md` after her yes; (c) the Restore tolerance of item 315 (the question "N places have no step. Leave them out?") then marks an app fault, not a normal case; the question stays as built until the refactor; (d) the wording of D-0297 and D-0358 is not changed now.

**354 (K3, demo recipe, Exploration and Audit; a sample with no listed virulence gene must not disappear) Fix the table ST22_Anchor now:** Her answer (Eve, 2026-12-23): option A, fix it now and do not wait for 319. A sample with none of the listed virulence genes stays in the table with an empty gene name (a 0 in the plot "virulence genes per sample"); only the listed genes are counted, as before (D-0905). Condition of the recommendation she accepted: on the demo data the table and the plot are identical before and after, and a test with a sample that has no listed gene shows it with 0. READING, flagged: a plain change of the inner join to a left join is not enough, because that join also removes the genes that are not on the list (642 of the 984 gene hits of the demo data). The table AR1_MLST_Serotype_Virulence has the same kind of join and is not decided here. Question 319 (the shape of the table) stays open.

**355 (follows 320; virulence heatmap of the demo, Exploration and Audit; PROVISIONAL words) The words of the column "(no listed gene)":** Her answer (Eve, 2026-12-23): option A, change the words. The column is named "none of the 11 genes"; the subtitle gets one more line: "\"none of the 11 genes\" is not a gene: no listed gene was found, or the sample has no VirulenceFinder result." READING, flagged: the two cases (no listed gene found, no VirulenceFinder result) stay together in one column; telling them apart is not built (the demo data never produces the column). The texts that name the column (the recipe guide, comments) change with it.

**356 (follows 333; TEST_LAB, the explanation at the top of "Prepare and check files"; PROVISIONAL words) The text follows the order of the menu:** Her answer (Eve, 2026-12-23): option A, the steps are correct; the automatic check for a common pattern when many ids differ must be added in the correct place. The two opening sentences and the closing promise of 333 stay. The steps: (1) Files: add them and check how each is read. Files such as .csv, .xlsx or .xls become the tab-separated UTF-8 file that HOME reads. If many ids of one file share an ending or beginning that the other files do not have (for example ".fasta"), the app proposes to remove it before the files are checked; nothing changes unless you click. (2) Automatic: the app removes spaces at the ends of cells and empty lines, and lists what it did. (3) Inside values: invisible or unusual characters; you accept the fix or keep them. (4) Decide each problem: for example "S2" and "s2" may be the same id; the app only suggests, and you decide. (5) Check that HOME accepts the copies (not in this version yet). (6) Write: your decisions go into a copy of your files, with a record of the changes. READING, flagged (mine): the common-pattern check is the one of item 340, already built on the TEST_LAB branch (shared ending or beginning after a character that is not a letter or digit, at least half of the ids of the table), shown in step 1 before "Check the files"; so it is told in step 1. No other kind of pattern is detected. The sentence "Are the fields the recipe expects there?" is left out because that check is not built.

**357 (follows 356 and 340; TEST_LAB; a wish for the design, the form is NOT decided; PARTLY REOPENS D-1175) Find more common patterns in ids, and let the user choose which parts to keep:** Her answer (Eve, 2026-12-23): the check of 340 is what she meant, and it would be good if it found all common patterns, so that what the id really is can be kept; perhaps by showing the parts of an id as separate blocks, where the user says which blocks to keep (for example a date can be part of the sample name). READING, flagged (mine): today only a shared ending or beginning after a separator is found. Not decided: the screen, which patterns, and what happens when removing a block makes two ids equal (today such a proposal is not made). Older code that looks for patterns exists (libs/id_reconciliation, libs/utils id_patterns) and is compared first. Nothing is built before she has seen a page.

**358 (follows 357; TEST_LAB) When to work out more id patterns:** Her answer (Eve, 2026-12-23): keep the check as it is for now; finding more patterns is possibly for the refactor, NOT decided, and would be a study first. Nothing is built.

**359 (answers 319; demo recipe, Exploration and Audit; closes the shape question of issue #67) Genes by sequence type, virulence and resistance apart:** Her answer (Eve, 2026-12-23): option A; it is a demo recipe, so it needs to be correct. The table ST22_Anchor keeps virulence only (ResFinder is taken out of it), and a heatmap of resistance genes by sequence type is added, the same kind as the virulence heatmap (share of ALL samples of the ST, the number of samples in the tile, n per ST; D-1691). READING, flagged (mine): (a) the list of virulence and resistance genes per sample (combinations in one sample) is not built; (b) "correct" means the new figure is checked against the raw result files; a sample with no ResFinder row is looked at first (a review of 2026-11-11 found 4 such samples and, for 3 of them, resistance genes listed in the summary table), because "none found" and "not in the table" are not the same; what was found is shown to her before the figure is merged. Item 354 (a sample with no listed virulence gene stays) still applies.

**360 (follows 344, features 1 and 2 of the comparison; TEST_LAB, Dummy data; REOPENS D-1187 for this function and drops the way to start "from a line of column names" of TEST_LAB.md section 8) Dummy data without any file:** Her answer (Eve, 2026-12-23): option B, drop it. Her reason: dummy files are for testing a recipe, and that is done by making them from the data that will be used. Neither making data from a list of column names nor setting a number of rows without a file is moved into the new tool. READING, flagged (mine): the way to start "from a recipe" (also in section 8, not built) is not decided by this answer.

**361 (follows 344, feature 3 of the comparison; TEST_LAB, Dummy data; REOPENS D-1187 for this function and the "Deliberate errors" of TEST_LAB.md section 8, and narrows D-1159) Errors added on purpose are not a feature of the lab:** Her answer (Eve, 2026-12-23): adding deliberate errors serves to test the app; such tests of the app should exist, but they do not belong in the lab. So neither the six kinds of the old generator, nor the list of kinds in the design, nor the list of planted errors (errors.tsv) is built in TEST_LAB; the app is tested for bad data by its own tests. READING, flagged (mine): (a) this also settles feature 4 (the demo/stress-test switch) and feature 10 (the old command line options), which only serve errors or data without a file (360): dropped; feature 11 (the cap on rows without a file) has no object left; (b) before the old generator is removed, the coordinator checks which kinds of bad data the app tests already cover and adds the missing ones.

**362 (follows 344, feature 5 of the comparison; TEST_LAB, Dummy data; REOPENS D-1187 for this function) Invented true/false columns:** Her answer (Eve, 2026-12-23): option B, drop it. An invented true/false column is not made as true/false in the new tool (it is made as text such as `<column>_001`, so a recipe that expects true/false refuses that dummy file; the default, picking real values of the file, keeps true/false).

**363 (follows 344 and 360 to 362; TEST_LAB; NOT decided, her leaning) The whole Dummy data tool will likely be dropped:** Her remark (Eve, 2026-12-23): she thinks the whole tool Dummy data will likely be dropped, because those tests are for the maker of the app and of the recipes, not for the user. Feature 6 (reading the settings back) and the features 7 to 9 are not decided and are not asked while this is open.

**364 (answers 344 and closes 363; TEST_LAB, Dummy data; PARTLY REOPENS D-1187) Keep the new tool, drop the old generator:** Her answer (Eve, 2026-12-23): users did not see the tool yet because it was not finished, but it will be on for users; the new tool is kept and the old one dropped, because a user might want to test a recipe with dummy data (she agrees it is at the limit of what a user needs). READING, flagged (mine): features 6 (reading dummy_data.yaml back), 7 (editable settings), 8 (preview of 10 rows) and 9 (cleaning of column names) are not moved before the old generator goes; the conditions of 344 stay (the new tool is tested properly first, including that one file gives the same fake ids with linked columns) and of 361 (the app tests cover the bad data); the new words of the rule text about the header of generated files come to her. In which app setups users get TEST_LAB is not decided here.

**365 (follows 364; TEST_LAB) The lab can be switched on by the configuration files:** Her answer (Eve, 2026-12-23): the lab will need to be turned on for users, so it must be possible to turn it on by the configuration files; which profiles get it is decided later.

**366 (follows 322, part 1; Audit; PROVISIONAL words) Which places the "incomplete removal" note names:** Her answer (Eve, 2026-12-23): option A, only the places that feed a plot the step does not change, with the limit clearly stated. READING, flagged (mine): the limit is said on screen with the note, proposed words "Only places that feed a plot this step does not change are named. Other tables may still hold it, and they are exported as they are.", and written in the limits page; she reads the words on screen before the merge.

**367 (follows 322, part 2; Audit) The note shows the full list on request:** Her answer (Eve, 2026-12-23): option C. The note on the step card names three places and the count, as built, and the full list of places can be opened. It does not point to "remove from all the data", which has no screen.

**368 (follows 367; Audit; PROVISIONAL words) The note says where to act:** Her answer (Eve, 2026-12-23): yes. The note of an incomplete removal adds: "To remove it there too, choose those places in Path of the data and try the same condition."

**369 (follows 331; the two rule sentences about the flag comments) Add the rule sentence, and the tool row:** Her answer (Eve, 2026-12-23): add the rule (why the comments exist, and that flag_comments.py --apply is run after a change of a flag rule); it says at least what the test does. READING, flagged (mine): the text is sentence (A) as the builder wrote it, in rules_app_features_flags.md: "The comment beside each flag in the app features files and the deployment template says what that flag requires of other flags. The problem it solves: a person who writes a file could not see the rules without reading this document, and a hand-written comment would drift from the code. The comments are generated from the tables of AppFeaturesValidator, which the validator and the Bootloader also use to enforce the rules, so they cannot say something the app does not enforce; after a change of a rule run assets/scripts/flag_comments.py --apply, and a test fails until the files equal the generated lines." The tool row (B) in rules_toolchain.md is added too, because every new tool is listed there.

**370 (follows 369) The rule names its test:** Her answer (Eve, 2026-12-23): yes; it is good to know which test ensures that the rule is applied, and why. The rule sentence about the flag comments also names the test: app/tests/test_flag_comments.py.

**371 (K9; follows 303 and 284.6.0; REOPENS the file name of D-1634, closes the open point of D-1694) The guide is named <recipe id>_guide.md:** Her answer (Eve, 2026-12-23): rename, and call the guide <recipe id>_guide.md, also beside the recipe templates, which is more homogeneous than a different name in the export. So the guide is <recipe id>_guide.md beside the template, in the session and in the export bundle. It is not named recipe_guide.md. READING, flagged (mine): a Gallery example keeps example_meta.md as its guide (D-1662); old `_readme.md` guides are renamed, not read as a second name.

**372 (K10 part 1; follows 317; Exploration and Audit; PROVISIONAL words) A session label typed by the user that another session already has:** Her answer (Eve, 2026-12-23): option B. The app adds " (2)" (the next free number) and says so: "Name saved as 'My run (2)': another session has this name." Labels stay unique, typed ones too.

**373 (K10 part 2; no mode) The unused "reuse" option of the plan composer:** Her answer (Eve, 2026-12-23): option A, remove it with its 5 tests, after the builder confirms that no app code calls it.

**374 (K11; follows 313; Audit) Every message names a place the way HOME does:** Her answer (Eve, 2026-12-23): option A. The trial panel, the refusal of an audit step, the Restore notice, the new-session question and any other message use "T2: <label>", not "Table X (tier 1)" or "Place X (tier 2)".

**375 (K12; all modes) The size limit of a shown guide:** Her answer (Eve, 2026-12-23): option A, keep 200 kB, with a message when a guide is too long (the built message: "The guide <name> is longer than 200 kB, so it is not shown.").

**376 (follows 375; all modes) The size limit of a guide can be set in the configuration:** Her answer (Eve, 2026-12-23): there should be a configuration option to raise or lower the limit, for flexibility with the use case. READING, flagged (mine): it is a setting of the deployment file (the key name is chosen by the builder, PROVISIONAL); without it the limit is 200 kB; a value that is not a positive number is refused at start in plain words; the message when a guide is too long names the limit in force.

**377 (K12, first guide rule sentence) Keeping a recipe guide up to date:** Her answer (Eve, 2026-12-23): yes, add it. Words: "Why: people read the guide to understand the figures, so a guide that describes old steps misleads them. Rule: when you change what a step does, read the recipe's guide (<recipe id>_guide.md) and correct it. When info.version changes, change the version on the guide's first line. A reason the recipe does not give is written 'no justification given'. Example: you change a filter from identity above 90 to above 95, so the guide must say 95." It goes in rules_data_analysis_recipe_structure.md, with the pointer to the form of the guide (.claude/design/spaces/HOME.md section 3) and the sentence that the recipe never names the guide, as the builder proposed.

**378 (K12, guide rule sentences 2 to 4; follows 377) Accepted:** Her answer (Eve, 2026-12-23): yes to all three: (2) the map of the files (rules_app_structure.md) names recipe_guide_handlers.py and recipe_guide_view.py and what each does; (3) the style rules say the guide uses only existing colours and sizes; (4) the Gallery rules say that example_meta.md is the guide of the example. These notes are for whoever changes the code, not for users.

**379 (answers 337; TEST_LAB; REOPENS ADR-084 section 1, the TEST_LAB rule 6 "no kept state", D-1179 and D-1180; lifts the hold of 336; PROVISIONAL words) Lab sessions:** Her answer (Eve, 2026-12-23): yes, lab sessions, so that work is resumed without adding files and choices again. (1) All lab tools get sessions, in their own folder, separate from HOME sessions. (2) A session keeps copies of the input files and the record of choices, and is saved by itself after each decision; the screen says so. (3) The user can export the record alone and add it back (336), export a whole session, import it and delete it. (4) The same principles as HOME (my reading, she sent it as written): an import is checked and refused with a plain reason; a session of another app version is refused; delete asks first and says what goes; a notice when sessions take much space. (5) Anonymise sessions keep the key; her point: the sessions are private to the user, and what a user shares is the user's choice. Exporting one says: "This archive contains your original data and the key that reverses the anonymisation. Do not send it to anyone who should only get the anonymised files." (6) Deployment: the app's folder (sessions, uploads, audit) belongs to one user and is never shared. PROTECTING IT IS THE RESPONSIBILITY OF THE SYSTEM THE APP IS DEPLOYED IN, chosen by whoever deploys it, not of the app, and this must be said clearly. If a private folder cannot be given, those functions must be off. It is written in current_limits.md and the deployment template; what the existing switches really stop is checked and reported (Audit mode needs sessions, D-0018). The app still changes no permissions. (7) A short design page is shown to her before building; "Prepare and check files" is built first, Stack batches when its screen is built (my reading, she sent it as written).

**380 (follows 355; virulence heatmap of the demo) The column for samples with none of the listed genes:** Her answer (Eve, 2026-12-23): it is named "None of the 11 preselected genes" (the genes are the selection of the lookup table) and it stands on the right of the genes, not between them. READING, flagged (mine): the subtitle line uses the same name; the order is made without a hand-written list of gene names in the plot (a gene added to the lookup table must not disappear from the figure); if that needs a new feature, it comes back to her.

**381 (follows 354; demo recipe) The table AR1_MLST_Serotype_Virulence keeps every sample too:** Her answer (Eve, 2026-12-23): option A, the same fix as 354: a sample with none of the listed virulence genes stays, with an empty gene name; only listed genes are counted.

**382 (demo recipe; follows 359) The demo data files are made again so that the tables agree:** Her answer (Eve, 2026-12-23): option B, make new demo files. READING, flagged (mine): the new files are invented data (no real data), made by a script with a fixed seed, in which one sample says the same in every table (sequence type, genes, predicted resistance), and keeping the odd cases the app must show (a sample missing from a table, a sample with no listed gene); the plan is shown to her before the files are replaced; the demo figures and the expected numbers of the tests are updated. She chose B and not C: no sentence about random data is added meanwhile.

**383 (follows 359; demo resistance heatmap) qacE and sitABCD:** Her answer (Eve, 2026-12-23): option A, keep all the genes: they are found with ResFinder, so they go with the resistance results; and each should have its category if it can. READING, flagged (mine): the figure is titled "Genes reported by ResFinder by sequence type"; the category of each gene is taken from the recipe's lookup table of categories (which holds "Biocides / Disinfectants" and "Oxidative Stress Agents / Biocides"), by the predicted phenotype, never typed into the plot; it depends on the new demo data (382), because the phenotypes of the present files are random. How the category is shown is asked next.

**384 (follows 383; demo resistance heatmap) How the category is shown:** Her answer (Eve, 2026-12-23): option A, one panel per category, with the category as the heading of the group of genes (short forms where the names are long; a gene with two categories appears in both panels, and the figure says so).

**385 (TEST_LAB, after her look at the lab; follows 347 and 356) The lab is fine, with three changes; an intermediate merge is allowed:** Her answer (Eve, 2026-12-23): the lab is fine. (1) Recipe Scaffolding is removed from the lab, as decided before (347). (2) The top banner of the central panel: "TEST LAB" in blue stays, with nothing to its right; "Prepare and check files" is merged with the grey line under it. (3) After Undo the screen does not take her back to the step where a choice is needed; she had reached the export step and had to find her way back. Not critical, but unclear: at least the help says it. (4) The rest waits until the lab is finished as she asked and tested again, by the automatic tests and in the browser. (5) The coordinator may make an intermediate commit or merge to dev if it helps, so that work does not wait too long; it then says in the commit what is done. READING, flagged (mine): for (4), the further lab items and the later builds wait; an intermediate merge needs the usual review and tests and also names what is NOT done and the known faults; for (3), help text is the minimum, and saying after Undo which step needs a choice is better if it is small; ID Reconciliation is still open (347).

**386 (follows 385 and 347; TEST_LAB and all open work) ID Reconciliation, and closing open work:** Her words reformulated (Eve, 2026-12-23): she thinks ID Reconciliation was already studied or decided; the coordinator finishes as much as possible so that the work can be closed soon. READING, flagged (mine), checked in the records: it is decided (D-1175, D-1187; TEST_LAB.md section 12; data_matching.md section 8): the functions of libs/id_reconciliation have named successors in TEST_LAB and the old tool and library are removed after the successors' tests pass (TL10), nothing dropped; so no new question to her unless a function turns out to have no built successor.

**387 (tonight only; an exception to D-0935) Two heavy test runs at the same time:** Her answer (Eve, 2026-12-23): yes, the coordinator may try; it depends on the load: it monitors the load and, if it gets too high, stops the run that is too much; the point is to avoid a crash of the computer or of the kernel. She does not need the laptop for anything else than this work today. StarUML is closed. When the coordinator needs her (for example to open StarUML again) and she is not at the computer, it sends her a ping.

**388 (Exploration and Audit page, Q1; BLUEPRINT) The Claude helper waits for the click:** Her answer (Eve, 2026-12-23): option A. The helper never changes a recipe without the user's Apply: it shows its proposal with the difference, and the user applies or discards it. This is her decision, no longer only the text of an old ADR.

**389 (Exploration and Audit page, Q2; BLUEPRINT) A language model on the user's own computer:** Her answer (Eve, 2026-12-23): option B. It stays a written wish (a helper that runs locally, for closed networks), not planned; the two settings that do nothing (`endpoint`, `gallery_awareness`) are removed from the features files until it is built.

**390 (Exploration and Audit page, Q3; BLUEPRINT) The report of the helper conversation, and BLUEPRINT sessions:** Her answer (Eve, 2026-12-23): option B, the report is decided together with the study of the helper's memory, and it belongs to a BLUEPRINT session: when working on one recipe, BLUEPRINT needs its own session memory so that unfinished work can be resumed, with the same general principles (own place, export, delete, import). READING, flagged (mine), checked in the code of dev and not run: BLUEPRINT already has sessions (D-1144): their own folder, every change saved at once, undo, delete on screen, export on screen (data optional). Missing on screen: the IMPORT of an exported BLUEPRINT session (the library has it, no button calls it); the helper conversation is not kept in the session (that is the study). Added by her the same day: the conversation is kept within the session, so it can help write the guide and justify the comments on the recipe; when the session is gone, the conversation is gone too. Note (mine): D-1392 already decided that the conversation (without data rows) is saved with the BLUEPRINT session; the study is about how. Her "import" in the general principles is taken as wanting the missing "Import session" button (READING, flagged).

**391 (BLUEPRINT) What the two exports hold:** Her answer (Eve, 2026-12-23): option B, the session export always holds the whole conversation; what matters must also be written into the recipe. The conversation is a temporary record, kept until the work is finished. Exporting and importing a session is kept separate from exporting the finished product: recipe template, recipe guide and demo data with its yaml, usable in HOME, where the demo data becomes the default data. READING, flagged (mine, code read, not run): "Export for HOME" already writes that finished product (recipe, included files, guide, data yaml with copies of the data files); missing: the conversation in the session and its export, and the Import session button.

**392 (BLUEPRINT) Choosing the demo data at Export for HOME:** Her answer (Eve, 2026-12-23): option A, the user chooses at export: keep the files of the session, pick other files (for example dummy data) or export with no data; the screen lists the files that will be copied.

**393 (Exploration and Audit page, Q4; BLUEPRINT) What BLUEPRINT will not do:** Her answer (Eve, 2026-12-23): option A, all confirmed: no two people in one draft at the same time, no own history of versions, no changing of old recipes when an action is renamed, no statistics of every column, no other libraries than HOME uses.

**394 (Exploration and Audit page, Q5; BLUEPRINT) The four small wishes:** Her answer (Eve, 2026-12-23): (1) focus on one lineage (hide what is neither before nor after the clicked table) is a TASK, because it helps to build even complex recipes step by step; independent branches means without counting the link the shared metadata makes. (2) a picture of each choice (shape, palette) is kept as a wish: a visual help to choose would be nice. (3) completion while typing a formula: a task if not too difficult, otherwise it falls to the AI helper (READING, flagged: she accepted column names only). (4) the number of matching ids while designing a join: a task.

**395 (Exploration and Audit page, Q6; HOME and BLUEPRINT) Say what a session export holds:** Her answer (Eve, 2026-12-23): option A, "Export session (.zip)" says beside its button that the data files go into the zip; with it, BLUEPRINT's "Export session" says that the conversation is included.

**396 (Exploration and Audit page, B1) One source of truth:** Her answer (Eve, 2026-12-23): there is only one source of truth: the old design is retired and agents are sent to the new design; the chain of changes is kept complete, because a missing link causes problems (it explains why agents were sometimes hard to make understand). The exact line for CLAUDE.md is being reworded and is not yet accepted.

**397 (Exploration and Audit page, B1 and part C) Consolidate under spaces; retired is removed:** Her answer (Eve, 2026-12-23): option A, the new page is the only one for Exploration and Audit (the overlapping parts leave HOME.md, detail only there is moved across first). What is retired is removed from git with a commit message, not kept as a file. Everything is consolidated under `.claude/design/spaces/`; HOME may have a home_exploration and a home_audit page. READING, flagged (mine): this extends D-1573 (replaced decisions leave, the commit message names them) to old design pages and replaces the archive of D-0769 for them. Where pages shared by several spaces go is being asked.

**398 (Design pages) Where shared pages go:** Her answer (Eve, 2026-12-23): option A, pages that belong to several user spaces go to `.claude/design/spaces/shared/`, one page per topic. HOME has `home_exploration.md`, `home_audit.md` and `HOME.md` for the rest.

**399 (Exploration and Audit page, B1; hygiene of the repository) The line and its urgency:** Her answer (Eve, 2026-12-23): yes to the CLAUDE.md line: "The design pages are in `.claude/design/spaces/`, one page per topic. For Exploration and Audit read `home_exploration.md` and `home_audit.md` first. If another page or the code says otherwise, stop and report it." (added with the move). And: the final design is to be clean, with no contradictions; agents are sent to find out what is what; this hygiene task of the repository is to be done as soon as possible.

**400 (Exploration and Audit page, B2; who keeps the chain) :** Her answer (Eve, 2026-12-23): OK to B2 (the four places that name ADR-099 as source name "Eve, 2026-11-12"; the rules keep every word). And: the coordinator finds the best timing for the hygiene; the coordinator is responsible for keeping the chain of changes, so that there is one source of truth about the decisions when builders build and when questions are reviewed; this also finds contradictions better; without it errors come in that cost time and money.

**401 (Exploration and Audit page, B3; priority) :** Her answer (Eve, 2026-12-23): yes to B3 ("A control that is shown does something, or says why it cannot."); tests of this are wished, because without control of what the app does it cannot be checked that it does what it should. And: priority is hygiene and closing tasks; nothing new is started before everything is cleaned and done correctly; she is to be pinged when her answers are needed.

**402 (Hygiene work) Overview of tested controls:** Her answer (Eve, 2026-12-23): yes, the overview is needed and is part of the hygiene work: each control of the app is listed with the test that proves its effect, so the gaps show.

**403 (Exploration and Audit page, B4) Values never pasted into formulas:** Her answer (Eve, 2026-12-23): yes to the reworded line for rules_data_engine.md: "When the app builds a step from a value that you chose or typed, it stores it as a typed value of a named action, never pasted into a formula. A formula that you write as a formula is checked as formula text."

**404 (Exploration and Audit page, part C; contradictions) :** Her answer (Eve, 2026-12-23): option A, the page home_redesign_intent_and_consequences.md is removed after a check; the intent is kept in the HOME pages, knowing that many revisions may have modified part of it. Contradictions are first inspected through their history (when the decisions were made and whether they were reviewed since); only those that still look contradictory come to her.

**405 (Exploration and Audit page; page names and next steps) :** Her answer (Eve, 2026-12-23): the split into home_exploration and home_audit was an example; what matters is that the pages are kept in the design folder under spaces/, with meaningful names for the pointers. She reads the contradictions later. The coordinator continues to fix as much as it can by itself. READING, flagged (mine): the draft page is not reviewed now; the file names in the accepted CLAUDE.md line (399) follow the names chosen.

**406 (Running the work) Heavy runs and advice:** Her answer (Eve, 2026-12-23): heavy runs may start now too, as long as the computer does not crash. The coordinator also remembers to ask the data scientist and the other agents for advice. She looks at the figure of 380 to say whether it is ok (not yet answered).

**407 (follows 380, 299; virulence heatmap of the demo) Look of the figure:** Her answer (Eve, 2026-12-23): (1) "Non Determined" goes at the bottom of the sequence types, set apart from the rest. (2) The number in each tile is a percentage, so the figure is read correctly; "n=x" stays with the sequence type. (3) The number of genes in the column name is counted from the list; if that cannot be done, a wording without a number is used (the typed number would only hold while the lookup table stays the same). READING, flagged (mine): (2) changes the count-in-tile part of 299 (the APP figure "resistance by serovar" also shows counts in the tiles, with colour as percentage); the resistance heatmap of 359 follows the same form; the figure is not yet approved, a new picture is shown.

**408 (follows 407; virulence heatmap) Final look:** Her answer (Eve, 2026-12-23): the counts in the tiles stay as they are; only "Non Determined" moves to the bottom, then the figure is good. READING, flagged (mine): the column name keeps "11" for now (accepted while the lookup table stays the same; this replaces point 3 of 407); point 2 of 407 is withdrawn, 299 holds.

**409 (HOME and recipes) Date forms:** Her answer (Eve, 2026-12-23): yes, the format is required on every date, date-time and time column and the recipe is refused without it; the format is written in our recipes where needed, after finding the correct one from the data (European order is usual, the American one unlikely, but it is verified).

**410 (BLUEPRINT and HOME) A join that multiplies lines:** Her answer (Eve, 2026-12-23): the app cannot judge whether the join is right, that depends on the recipe (the data may belong in wide form), it is the recipe maker's matter; option D: a line with the numbers at the join in BLUEPRINT only, nothing in HOME, no statement added to recipes.

**411 (the repository; old working files and what belongs in git) :** Her answer (Eve, 2026-12-23): the old working files can be removed from git now, but are kept in git on her own computer (a separate repository is fine) so they can be searched; she may delete the public repository later, when the app is good enough, and keep only what should be kept. It must be decided what is kept only locally and what goes into git; the ADRs and the design pages of the spaces, which are the truth, are in git for now; this links to the earlier preparation of a different repository for the refactor. Whether the history is rewritten now is being asked. Then (same day): option A, the public history stays until the new repository; a private full copy is made on her computer first and the old files are checked for passwords and keys now. She can also remove the institute's repository later; for now the history is also a documentation of the work, which is more than the app itself. Correction by her (same day): no private copy now, it is only of use if the history stops being pushed; keep it as it is, and only verify that no important password leaked.

**412 (HOME Audit; follows 322, 366) When the incomplete-removal note goes away:** Her answer (Eve, 2026-12-23): option c, the note never just disappears: it stays while a figure holds matching rows and ends as a short line saying what was checked and what cannot be checked; it informs and blocks nothing. With it, the rule to keep: an observation removed by its id is removed as early as possible (the lowest level possible), so that the removal carries forward; the use case is a poor sample that stays in the quality control and is removed from the results. It must be clear to the user that a removal at the wrong place can be hard to check; the lineage and the steps that come after are what shows it. READING, flagged (mine): the note and the guide say "remove as early as possible"; the user still chooses the place.

**413 (TEST_LAB) How similar two spellings must be:** Her answer (Eve, 2026-12-23): option B, the new tool gets the slider and its value is recorded with the choices. Added by her: the slider needs a decent default. READING, flagged (mine): she means this slider; the value is being asked.

**414 (records, at the usage limit):** Her answers (Eve, 2026-12-23): the slider of 413 starts at 0.7; the old task "check a recipe when you choose it" (CHECK-ON-SELECT) is closed. The coordinator ensures no work is lost when the usage limit is reached; she uses the free reset when work is blocked and asks for a resume by hand.

**415 (repository hygiene) A hygiene skill for the current app:** Her answer (Eve, 2026-12-23): yes; the coordinator uses the draft hygiene skill and the research of the refactoring folder as a model and adapts them to the needs of this app; the original in the refactoring folder is not modified.

**416 (release tests) The password of the Windows test machine is in the repository:** Found by her (Eve, 2026-12-23). Her instruction: a new sandbox is made whose password is hidden and kept on her computer, and it is said that a fix for this was applied. Added by her: the commits say that the old test machine is gone; this kind of leak is to be prevented, even if the risk is low.

**417 (HOME; follows 409) Numbers changed when the file is read:** Her answer (Eve, 2026-12-23): option a, a Decimal column must state the number of decimals in the recipe, and a value that does not fit is refused with its column and value.

**418 (BLUEPRINT and recipes; follows 409) A date converted inside a formula or a type step:** Her answer (Eve, 2026-12-23): option a, the same rule everywhere, refused without a stated format.

**419 (follows 409, 417, 418; BLUEPRINT and HOME) Where the reading rules are enforced:** Her instruction (Eve, 2026-12-23): these rules are enforced in BLUEPRINT, and the check of a recipe before it is used in HOME enforces them too.

**420 (recipes; ResFinder lines with NaN, the coordinator's question) :** Her answer (Eve, 2026-12-23): ResFinder never writes NaN; because its results are not complete for all the ids of the data, a processing step adds the missing ids to the ResFinder results and says how to fill the fields. So the solution is in how the recipe is used: it adds the missing results so that all ids are in all results. READING, flagged (mine): such lines are added lines ("ran, no hit" or what the recipe says), not lost values; whether the step she means is the app's completion of the ids or a step before the app is to be confirmed.

**421 (recipes; tie between two equally good hits) :** Her answer (Eve, 2026-12-23): (1) yes, PlasmidFinder follows the same tie rule as ResFinder. (2) Hits are compared on identity and overlap; a missing accession number would be strange, since a hit is a comparison with an existing allele that should have one. READING, flagged (mine): a hit without an accession is not expected; the accession step of the tie rule (D-0111, her decision of 16 November) stays; whether such a hit should also be reported is being asked.

**422 (recipes; a hit without an accession) :** Her answer (Eve, 2026-12-23): option A, left as built (it loses a tie); the recipe guide says that an empty accession is not expected. No warning.

**423 (running the work) Quota until Saturday:** Her instruction (Eve, 2026-12-23): the limit was reached and reset; about double the usual use is available and the next reset is Saturday at 15:00; the quota is to be used as fully as possible until then, to finish as much as possible of the app.

**424 (running the work) Tonight without questions:** Her instruction (Eve, 2026-12-23): the coordinator works on what needs no answer from her; where that is not enough, it does the repository hygiene. She reviews the waiting questions on the morning of 2026-12-24.

**425 (HOME and BLUEPRINT; recipe advice, removal note, lineage mark; typed in the coordinator chat) :** Her answers (Eve, 2026-12-23): (a) the advice about a recipe is shown in BLUEPRINT and not in HOME; (b) the general advice to remove ids as early as possible in an audit goes into the help of HOME, as good practice; (c) the author of a recipe acts on an advice, or explains it in the guide of the recipe; (d) the note about the removed sample could be better; (e) the mark "shown" on the lineage map does not say clearly which table it belongs to. (d) and (e) are not closed: she has not yet judged the corrected pictures. Also: two long test runs at the same time are allowed until Saturday 2026-12-26 15:00, monitored; she says when she needs the computer.

**426 (recipes; theme "void", the coordinator's question 12a) :** Her answer (Eve, 2026-12-24): option A, the plot is drawn as the recipe says (no axis numbers added). Condition: recipes of ours that use this theme are to be corrected. Checked: no recipe file, Gallery example or configuration of the repository uses it, so nothing to correct.

**427 (HOME, Audit mode; lineage map and the note after removing samples) :** Her answer (Eve, 2026-12-24): option B. The map is good as it is (the "shown" mark is clear): merge. The note is then improved. READING, flagged: the part to improve is "Not checked", which should name the figures that were not checked and say why.

**428 (recipes and plots; a weight that a trend line ignores, the coordinator's question 13) :** Her answer (Eve, 2026-12-24): option A, with the small fix for `lm`, and re-evaluate at a new release of the plot library. READING, flagged: a weighted `lm` without a formula is made to use the weight (the library has a one-letter fault); wherever a weight would still be ignored (other methods, and "auto") the recipe is refused and the message says why and what to write; no upgrade now; at the next release this is checked again (a test that says when it changes). Facts read in the source: the fault is in 0.15.4 and in 0.15.9, fixed in the unreleased development code; `loess` uses the weight.

**429 (plots; large data that stops the app, the coordinator's question 29) :** Her answer (Eve, 2026-12-24): option A (refuse above a limit). The limit for large data can be adjusted in the configuration settings of the app, because it depends on the computer. READING, flagged: it belongs in the deployment file (a property of the machine). Default value (her answer, same day): 50 000 rows in one group. READING, flagged: calculating in blocks is kept as a later task of low priority.

**430 (demo recipe; new demo data, item 382, choice 1 of 3: the sample ids) :** Her answer (Eve, 2026-12-24): option A, new invented sample ids. Whether today's ids are real internal numbers was not answered.

**431 (demo recipe; new demo data, choice 2 of 3: the reference entries) :** Her answer (Eve, 2026-12-24): option A, real public reference entries (sequence types with their alleles, gene names and accessions, plasmid names), listed with source, date and licence; the licences are read before publication. Sequence type 22 appears in the data.

**432 (demo recipe; resistance heatmap, items 383 and 384, choice 3 of 3) :** Her answer (Eve, 2026-12-24): option B. Genes whose drugs are only in the second phenotype column (qacE, sitABCD) get their category from it for the heatmap only; the multi-resistance count stays as today. The two-category gene case is tested on a small made table, not shown in the demo (the guide says so).

**433 (BLUEPRINT; sessions, page 1 of the plan) :** Her answer (Eve, 2026-12-24): yes, the plan is good (after asking whether an existing session can be continued: it can, with Open). READING, flagged: building starts after closing and hygiene (401). The three choices of the page are asked separately.

**434 (BLUEPRINT; what the Claude helper is sent, long conversations, choice 1 of the sessions plan) :** Her answer (Eve, 2026-12-24): not decided; a study first. Goal: the helper makes, or helps make, recipes with good data science, efficiently and with as few tokens as possible; context is kept; work can take more than one day and needs rounds of refining and testing. First list all the constraints, then study how to reach the goal within them: subscription or API key; the rules and agent instructions; what is stored in the session; work that is not done at once; the caching of context.

**435 (BLUEPRINT; a readable report of the conversation, choice 2 of the sessions plan) :** Her answer (Eve, 2026-12-24): option A only: the session export also holds the full conversation (not a summary) as a readable page; no separate save button.

**436 (BLUEPRINT; removing one message of the conversation, choice 3 of the sessions plan) :** Her answer (Eve, 2026-12-24): option B: one message at a time can be removed; its place says that a message was removed and when. The screen says that this takes back neither what was already sent to Claude nor copies already exported. This refines items on the export holding the whole conversation. CHANGED the same day: see 437.

**437 (BLUEPRINT; removing one message of the conversation, changes 436) :** Her answer (Eve, 2026-12-24): option A, not B: no message is removed; the conversation goes only with the session. She may revise this later.

**438 (BLUEPRINT; a session whose change history was cut off, the coordinator's question 3d) :** Her answer (Eve, 2026-12-24): option A: it opens read-only, says that the last change may be incomplete, and offers to save it as a new session.

**439 (BLUEPRINT; a data file name the import cannot take, the coordinator's question 3e) :** Her answer (Eve, 2026-12-24): option A: the session export refuses and names the file; nothing is renamed.

**440 (BLUEPRINT and HOME; rows a plot does not draw, the coordinator's question 4 point 1) :** Her answer (Eve, 2026-12-24): yes. The app never decides what an empty value means: the recipe maker does. BLUEPRINT shows under the plot preview the line and "Show these rows", and the maker changes the recipe (null_values, fill, drop, na_rm); no audit step in BLUEPRINT (added to the places decided on 18 December). HOME in Audit mode: the line, "Show these rows" and the removal button, a step only with a reason, written with a new filter condition "has a value". Export report and Gallery: the sentence only.

**441 (reading data; what an empty cell means) :** Her answer (Eve, 2026-12-24): option B: an empty cell means "no value" only if the recipe says so ("" in null_values); with an empty list it stays an empty text. READING, flagged: our recipes get "" added so that no result changes, and a recipe without it gets a visible warning when its data has empty cells.

**442 (BLUEPRINT; the Claude helper: constraints and requirements, item 434) :** Her answer (Eve, 2026-12-24): the model can be chosen and changed. A user logs in with their own Claude plan through the command line, only if Anthropic allows it, or brings their own API key; her plan and her key are never shared with the app's other users, and this must be clear. A deployment can switch the helper off (also the way for computers without internet). Dummy data is offered and encouraged for what is sent. The faults found must be fixed. Not answered: which of the other lines marked as her decisions the study may reopen.

**443 (BLUEPRINT; whose plan and key the Claude helper uses, and the model) :** Her answer (Eve, 2026-12-24): the model is chosen in the app. Each user uses their own plan and brings their own API key. A deployment never gives a key that is shared by all: that is a no. This changes the earlier design in which a deployment can provide its own key.

**444 (BLUEPRINT; the helper study, step 2) :** Her instruction (Eve, 2026-12-24): start the study. It includes what needs to be sent with each question; perhaps the whole recipe is needed, but that has to be established, not assumed.

**445 (plots; values the axis has no place for, the coordinator's question 4 point 2) :** Her answer (Eve, 2026-12-24): no false plot is drawn. A plot with such values (0 on a log axis, infinite values) is refused. BLUEPRINT: the message names the column, the number of rows and the fixes in the recipe (another axis such as symlog or sqrt; a filter step; a step that replaces the value). HOME: refused the same way, with "Show these rows" and the removal button, so an audit step with a reason lets the plot be drawn.

**446 (plots; bars lost by axis limits and hidden by a zoom, the coordinator's question 4 point 3) :** Her answer (Eve, 2026-12-24): option B: a plot that loses a bar to the axis limits is refused; and as good practice the axes are drawn from the data, because fixed axes lead to these problems. READING, flagged: a zoom gets a sentence; no removal button for this case; fixed numeric axis limits get an advice in BLUEPRINT and a line in the guidance for recipe makers (not refused as long as nothing is lost). Checked: no shipped recipe or Gallery example fixes numeric axis limits (one sets the order of categories).

**447 (HOME, Audit mode; the Restore guarantee, item 353) :** Her answer (Eve, 2026-12-24): option A: the rule (an audit step is accepted only if a saved session brings it back) is written in the design page and the guardrail page. It is retested for each app version, and the guarantee is noted as holding per app version.

**448 (HOME; saved sessions after an update of the app or its libraries) :** Her answer (Eve, 2026-12-24): option A for now (an older session is refused and the version that made it is kept available). Converter scripts may be needed later, so that work can be run again on a new app. For now only one version is shipped.

**449 (recipes; two plot settings that contradict each other, the coordinator's question 12b) :** Her answer (Eve, 2026-12-24): option A: the recipe is refused and both are named. READING, flagged (part of the question put to her): themes are the exception, the last theme wins with an advice; a recipe of ours that would be refused is corrected first. CHANGED the same day: see 453.

**450 (recipes; a default figure title and a plot that writes only its x title, the coordinator's question 12c) :** Her answer (Eve, 2026-12-24): the recipe maker is responsible; the app follows what the plot library does by default. READING, flagged, from a check: plotnine keeps the title when a later labels setting writes only x, so both are kept (option A).

**451 (recipes; how close recipes stay to the libraries, asked with the coordinator's question 12d) :** Her answer (Eve, 2026-12-24): a recipe is a small language for writing the code that a Shiny app would need with polars and plotnine in Python; the logic of those libraries is not changed, and a good recipe can be written without asking an administrator to reinstall the app for each small change. READING, flagged, not yet confirmed: the library's own settings behave exactly as in the library; a shortcut of the app is at most a plain shortcut and its help says what it does.

**452 (recipes; the app's own "Legend title" shortcut, the coordinator's question 12d) :** Her answer (Eve, 2026-12-24): option A, the shortcut is removed; a recipe uses the library's own settings. Her principle, confirmed with it: the recipe templates follow the logic of the engines that are implemented (polars, plotnine).

**453 (recipes; contradicting plot settings, changes 449) :** Her answer (Eve, 2026-12-24): option B with a warning: the app follows the library, the later setting wins, and a warning says so. READING, flagged: the warning is shown where the recipe is written (BLUEPRINT), naming both settings; HOME shows no recipe advice (425).

**454 (recipes; a legend setting for something the plot does not show, the coordinator's question 12e) :** Her answer (Eve, 2026-12-24): option B: a warning (in BLUEPRINT), the plot is drawn.

**455 (recipes; rare plot settings with free text, the coordinator's question 12f) :** Her answer (Eve, 2026-12-24): add the package so that adjust_text can be used. The point on qhull_options (its library is already installed) is asked again.

**456 (recipes and release; the package for adjust_text, and qhull_options) :** Her answer (Eve, 2026-12-24): the package is declared in the toml files so that it is required and not missed when a new release is built. qhull_options is checked, and the check is a test.

**457 (demo data; are today's demo files real data) :** Her answer (Eve, 2026-12-24): the data are fake, made as dummy data from real data. The run names kept in them are real, and that does not matter. Nothing is removed from the git history for this; the files are replaced in the normal order.

**458 (demo figure, virulence genes by sequence type; one column or two for no genes and no result) :** Her answer (Eve, 2026-12-24): one column, "None of the 11 genes". A sample with no result of the tool also has none of the 11 genes. Reading, flagged: this holds for a sample the tool ran on and reported nothing for; the subtitle keeps saying that such samples are counted in the column. She confirms (Eve, 2026-12-24) that the samples were run through the tool.

**459 (demo data; the grouping of the genes) :** Her answer (Eve, 2026-12-24): B, the serotype is linked to the sequence type, and the rest stays. For the grouping of genes, the gene list with categories that the demo data folder already holds can be used as the example. She says she is not a microbiologist. Reading, flagged: the list is `Virulence_genes_APEC`; it puts iutA, iucC, ompT, hlyF and iroN on the ColV plasmid, which the new data already follow, and it also marks cvaC as on a plasmid.

**460 (demo figures; do the new figures look right) :** Her answer (Eve, 2026-12-24), changes wanted: (1) multi-resistance by source and by country: more vertical space between the lines of text under the x axis; (2) heatmaps: the grid lines frame the cells instead of running through the middle of each gene; (3) virulence genes per sample: a fill colour, for example by gene, so that the figure is more informative and less dull; (4) plasmids by country: one panel with the bars filled by country, so that countries can be compared. For (4) she chooses (Eve, 2026-12-24): the percentage of the samples of each country, with the number of samples of each country given, in the legend or where it is possible.

**461 (demo data; names from two databases with no licence found) :** Her answer (Eve, 2026-12-24): A, only the names and the GenBank numbers are used, both databases are cited, and the demo data go on. The demo data are there to show what the app can do.

**462 (recipes; the app's legend shortcuts, changes 452) :** Her answer (Eve, 2026-12-24): the app's own wrappers stay, and any that was removed and should not have been is restored; they must follow the logic of polars and plotnine. Reading, flagged: `step_guide_title` is kept (452 is no longer applied), the shortcuts keep the kind of legend that plotnine would draw, so a colour bar stays a colour bar; `step_guide_label`, which has never worked, is left as it is until she says. She confirms (Eve, 2026-12-24): the shortcuts are convenient ways to do in one step what plotnine or polars would do; A, keep and fix; `step_guide_label`, which never worked, goes (part of A).

**463 (new behaviours already on dev that had not been confirmed) :** Her answer (Eve, 2026-12-24): accepted: a refused restore leaves the screen as it was; a late plot button does nothing and says so; "+ Add" may ask to press again instead of adding a wrong value; the delete of a session that cannot be done whole deletes nothing and says why; Anonymise refuses when the chosen columns cannot be read; the recipe check refuses unknown legend types and settings that change the plotting library; values out of range are refused and named, finer times are cut in the plot with a note. Not accepted: a metadata update whose ids cannot be checked is let in with a warning; the app must be able to check the ids. Open, she asked for more detail: the upload folder that is a link, the export list of details not recorded, the saved values in BLUEPRINT forms.

**464 (the points of 463 she asked about) :** Her answer (Eve, 2026-12-24): ids: ok, the recipe check refuses a recipe whose metadata does not name its id column; some data files have no ids by design, the metadata does, and that stays allowed. Upload folder that is a link: if the link can be followed, the data go through it; if not, the user is told. Export details that cannot be recorded: this should not happen. BLUEPRINT forms: the form should offer what is needed to write a recipe. Open: what the export does when a detail cannot be recorded.

**465 (export; a detail that cannot be recorded) :** Her answer (Eve, 2026-12-24): the app is installed from a release; our responsibility is that a release holds the elements the app needs; the app must run without the git history; tampering with data or removing components the app needs cannot be prevented and is not our concern. Reading, flagged: nothing new is refused at export, the list of what could not be recorded stays as a safety net, the release is tested to hold the version details, and a missing git history alone is not reported as a failure.

**466 (Data Import; data upload without metadata upload) :** Her answer (Eve, 2026-12-24): whoever may upload data may also upload metadata; the app refuses to start a setup that allows the first and not the second, and names both settings. Metadata upload without data upload stays allowed.

**467 (data files with very old line endings) :** Her answer (Eve, 2026-12-24): no check is built; it is written as a known limit. Nobody is expected to use the old format. An empty table can be a real result and stays accepted.

**468 (data files with very old line endings, changes 467) :** Her answer (Eve, 2026-12-24): A, the app refuses such a file and says why and how to convert it. It replaces 467: it is not only a known limit.

**469 (TEST_LAB, Dummy data and Anonymise; download after a change) :** Her answer (Eve, 2026-12-24): B, after a setting or a file is changed the download is closed, with a line that says something was changed and to run it again.

**470 (TEST_LAB, older text encodings) :** Her answer (Eve, 2026-12-24): A, the choice of encoding stays in "Prepare and check files" only, and it must be ensured that what the conversion writes is usable by the app.

**471 (TEST_LAB; a fault she saw in a first trial) :** Report (Eve, 2026-12-24): after uploading a file again, the screen still used the old files; after a page refresh and a new start it worked. Not reproduced yet.

**472 (plots; points made invisible by the recipe) :** Her answer (Eve, 2026-12-24): A, a point that the recipe makes invisible because it has no value in the colour column is counted as not drawn, with that reason.

**473 (TEST_LAB; ids that differ only in their numbers) :** Her answer (Eve, 2026-12-24): B, such ids are not offered as the same id at all: the format is often alike while the numbers usually mean different samples. For the id warning of HOME she chooses (Eve, 2026-12-24) the same: A, HOME no longer suggests them either. To be checked: HOME still reports an id that has no match.

**474 (TEST_LAB switched on without its right panel) :** Her answer (Eve, 2026-12-24): B, the right panel comes with TEST_LAB. She asks whether the choice of having no right panel still has a purpose in the app as it is now. She adds (Eve, 2026-12-24): the setting files and everything that follows from the choice are changed with it, so that the chain of consequences holds; the panels depend on the workspace.

**475 (TEST_LAB; guessing a search pattern from example ids) :** Her answer (Eve, 2026-12-24): B, it is built into the new tool; it is not dropped with the old one. She adds (Eve, 2026-12-24): it gets a screen of its own in TEST_LAB.

**476 (TEST_LAB rule sentences) :** Her answer (Eve, 2026-12-24): the rules of the removed tools go, and the proposed new sentences are ok, except the one about record files: she first asks what it is for and what it adds. For the sentence on record files she chooses (Eve, 2026-12-24): A, it is kept as one line.

**477 (plots; memory limit for very large raster plots and the other large-plot guards) :** Her answer (Eve, 2026-12-24): she cannot judge the number; use a value that works on a standard computer. Reading, flagged: 10 million cells for a raster plot (about 0.9 GB as measured by the coordinator) is kept, and it can be changed in the settings in the same way as the limit of 429.

**478 (outdated rule texts) :** Her answer (Eve, 2026-12-24): a rule that describes what no longer exists is removed, or rewritten where part of it still applies; the agents check it themselves and bring her only what is ambiguous. Checked the same day: the two proposed pages of HOME rule texts only follow what is built or decided, nothing ambiguous found.

**479 (the workflow and tools the coordinator uses) :** Her answer (Eve, 2026-12-24): yes to the one line of CLAUDE.md (done the same day). She asks that the workflow and tools the coordinator uses also get a hygiene look, so that nothing outdated stays in them.

**480 (hygiene workflow; what it covers) :** Her answer (Eve, 2026-12-24): the hygiene workflow itself covers everything Claude leverages: the instructions, the agents, and the rest of what the coordinator and the agents use, because all of it has to stay in line.

**481 (2026-12-24) Cleaning old studies and design pages.** Decided: part of the hygiene work of the coordinator. The repository is to hold only what is still current, what is planned to be built, and possible future features. For old studies and design pages, check what was built and what was discarded. Feature ideas and feasibility research stay.

READING, flagged: what is still valid moves into its space page first; the rest is removed in one commit that names it (kept in git history), and the mentions of it are fixed. The list of what stays and what goes is shown before anything is removed.

**482 (2026-12-24) The same cleaning is a standing step.** Decided: the check of old studies and design pages (built, discarded, still planned or a possible future feature) is part of the hygiene workflow itself, not only a single pass.

**483 (2026-12-24) The new demo figures (460).** Her answer: B. The new figures replace the old ones after the two odd legend lines are removed ("(not found)" in the resistance heatmap, "(none of the listed genes)" in the virulence genes per sample), if the recipe can do that. The figures are otherwise good.

**484 (2026-12-24) Fixed axis limits that change calculated numbers (coordinator 40).** Her answer: A, refuse the figure, with the reason and what to do. And a good practice note for recipe makers: let the axes fit the data automatically instead of fixing them.

READING, flagged: an axis without limits already fits all the data, so the note says: write no limits on an axis; fix them only when the range itself has a meaning (a percentage from 0 to 100, a correlation from -1 to 1). The note goes where recipe makers read it (documentation, the refusal message, BLUEPRINT advice).

**485 (2026-12-24) Shapes cut by limits and stacked bars on a log axis (coordinator 41), and the guidance.** Her answer: A, refuse them. For 40: the instructions of the Claude helper in BLUEPRINT also say that axes follow the data by default, unless the user specifically asks otherwise. For 40 and 41: BLUEPRINT helps the recipe maker think about this, the helper instructions say it, and it is written in the good practice notes.

READING, flagged: a user who asks for fixed limits gets them only while no data is cut from the calculation or the shape; otherwise the refusal of 40 and 41 applies.

**486 (2026-12-24) The white cell in the legend of the resistance heatmap (coordinator 45).** Her answer: A, keep the legend line with clearer words, for example "gene not found in the sample".

**487 (2026-12-24) Out-of-date instructions (coordinator 42).** Her answer: yes as the coordinator wrote it, with: the old BLUEPRINT page is removed and archived, but the complete and correct design of the current BLUEPRINT must be there first; `tree.txt` belongs to an old rule that is no longer used; `-review` points to the current start page.

**488 (2026-12-24) Tracking the chain of consequences (requested study).** Outdated ways of working are to be reviewed too. The dependency graph and the dependency blocks at the start of files may not be used today; if so they may be removed, with the rules that ask for them. A better way is needed to help the coordinator see what a change affects. She asks how this is usually done (good practice).

**489 (2026-12-24) How to track the chain of consequences (488).** Her answer: A. The coordinator tries, on a few real past changes, whether a dependency graph computed from the code plus a short hand-written list of the links code cannot show (places that must behave the same, a document that describes a file, names looked up as text) finds the consequences. If it does, the dependency blocks, the index and the rules that ask for them are removed.

**490 (2026-12-24) The guard of the coordinator (coordinator 43).** Her answer: A, close the holes, allow notes to the scratch and memory folders, one test per case.

**491 (2026-12-24) Tools on GitHub, and good practice tools for maintaining the app.** Decided and done today, on the fork: Dependabot security updates and CodeQL code scanning are turned on. Later, when needed: regular version updates of packages (when a new release is prepared, so the retest covers them) and the tests run on GitHub (her own learning task, CI-01 and CI-02). Request: find good practice tools that make building, reviewing, correcting and maintaining the app easier, and make them available.

**492 (2026-12-24) Counting multi-resistant samples in the demo (coordinator 46).** Her answer: A, follow the standard the recipe names: sulfonamides and trimethoprim are one category. The text under the figure says it is a prediction from genes, adapted from a standard made for measured resistance. The coordinator checks the penicillin and cephalosporin categories against the standard and reports before changing them.

**493 (2026-12-24) Dead lines in the settings files (coordinator 44).** Her answer: A, remove them. Nothing is added or changed otherwise.

**494 (2026-12-24) The note about removed samples (coordinator 37).** Her answer: D, names are kept for one group only ("may still be counted in N figures"); the other groups show their numbers, and every name stays under "All places". She proposes that the right panel be built like the left one, with foldable sections, so that long notes have room; the form is being settled with her.

**495 (2026-12-24) The right panel of HOME in Audit mode.** Her answer: A, the whole right panel is built as foldable sections, like the left one (step being added, removed samples, my audit steps, recipe steps). A folded section with a warning keeps the warning colour and the number in its heading; it opens by itself when a step changes it, then stays as the user leaves it. A separate design job: it does not hold back the current merge, and she sees a picture before it is merged.

**496 (2026-12-24) The format of the metadata (from coordinator 38).** Decided: the recipe defines the column that links the data and the metadata, so a metadata file that does not follow the format the recipe asks for is refused. The guide of each recipe explains the format of its metadata. (The case of a file with the right format whose values match nothing is being asked.)

**497 (2026-12-24) Metadata whose values match nothing (coordinator 38).** Her answer: C. Where the data files have no id column, an uploaded metadata file is compared on the linking column: when no value matches, the file is refused; when some match, the app says how many; the user decides. This applies the rule of the id check to that column.

**498 (2026-12-24) The Claude helper in BLUEPRINT: what it sees (helper study, question 1).** Her goal: the helper helps build working recipes step by step ("process the data this way, draw this as x and y"). Her answer: B in the form proposed for that goal: the whole recipe, a one-page sheet (goal, choices, reasons), the list of allowed steps and plot types, and the app's test results after every Apply (errors, columns and types; row counts depend on helper question 2). The list and the test results are built first. Claude sees no data values.

**499 (2026-12-24) Combined resistance in the demo count (coordinator 47, part 1).** Her answer: B, the sulfonamide and trimethoprim category counts only when the sample has genes against both drugs. The rule is written in the recipe guide and under the figure. It is written so that it is clear how the count is calculated, step by step.

**500 (2026-12-24) Streptomycin and spectinomycin in the demo count (coordinator 47, part 2).** Her answer: A, they count as aminoglycosides. The guide of the recipe states all of question 47 clearly: a sample is multi-resistant when its genes predict resistance in 3 or more categories; sulfonamides and trimethoprim are one category, counted only with genes against both; the standard named is Magiorakos and others (2012), and the guide says what is adapted: resistance is predicted from genes and not measured, and streptomycin and spectinomycin are counted although the standard does not list them.

**501 (2026-12-24) Row and column counts sent to the Claude helper (helper study, question 2).** Her answer: B, the app asks once per session, showing exactly what would be sent. READING, flagged (part of the suggestion she took): a deployment can turn the sending off in its settings.

**502 (2026-12-24) Text proposed by the Claude helper (helper study, question 3).** Her answer: A, the helper proposes lines for the sheet, which the user accepts one by one, and drafts text for the guide that the user pastes in themselves. The app writes nothing into the guide.

**503 (2026-12-24) A person's own Claude plan (helper study, question 4).** Her answer: A. Use of a Claude plan is disabled on an app shared by several people, unless there is an agreement from Anthropic; it is allowed on a person's own computer. This is stated to users and deployers. We do not ask Anthropic or approve such a use: whoever wants to deploy it that way asks Anthropic. The terms are checked, and checked again regularly.

Terms read on 2026-12-24 (https://code.claude.com/docs/en/legal-and-compliance, no date on the page): the Claude Code program is used unmodified; each user signs in with their own plan; a developer may not offer the claude.ai login in their own app or route requests through plan sign-ins for users; offering Claude Code inside a product asks for agreement to the Commercial Terms unless agreed otherwise. The page does not say whether an app that starts the program on the user's own computer counts as such a product.

**504 (2026-12-24) What the app provides for Claude.** Decided: the app provides a connector to Claude, not Claude Code. It does not provide the Claude command line program. A user installs that program themselves, or gives an API key. Nobody else may ever use her own Claude program or plan through the app. This is stated clearly to users and deployers.

**505 (2026-12-24) Each user brings their own.** Her answer: A, the app starts the `claude` program the user installed themselves, on their own computer; others never use her program or plan. And always: each user comes with their own command line program or their own API key, no exception; the app only provides the means to connect.

READING, flagged (she is told): coordinator 49 follows from 505. Nothing is built for a shared app with an agreement, because all its users would share one sign-in; the guide says the case is not supported.

**506 (2026-12-24) The app enforces the rule for the Claude plan (504).** Her answer: A, the plan route works only when the setting says one user, the app is open to this computer only and the visitor is on this computer; otherwise it is off with one line that says why, and an own API key still works. A security check makes sure it cannot be turned the wrong way. Her aim: to respect Anthropic's terms and to avoid problems for users.

**507 (2026-12-24) Old studies list, the five questions at the end of `tmpAI/reports/old_studies_481.md` (coordinator 48).** Her answers: (1) the working records that open tasks name stay until those tasks are done; then a new hygiene turn makes sure everything still current is clear and documented, and the outdated is removed. (2) The whole picture and lineage scope studies are removed. (3) The built reports of the final reports folder may go, if we have no more use for them. (4) The idea of a separate list of excluded samples is dropped. (5) The list of future features may be added to the future page she keeps.

**508 (2026-12-24) The list of old studies and pages is accepted as written (coordinator 48), and a thorough cleaning is ordered.** Her words as decided: the uncertain points of the report are verified now; we need to know, for the studies, what has been implemented and what has not; the coordinator may run several hygiene tasks to clean this. READING, flagged: before any removal, each study gets a short status per finding (built and checked in the code, planned in a named task, dropped by a decision, or none of these), folders judged only by name are read, and what is none of these comes to her as one list.

**509 (2026-12-24) Helper study, question 5, the first test with real Claude calls.** B: the first step is tested now; the step-by-step building of a recipe is tested later.

**510 (2026-12-24) What the first test of the helper covers (item 509 made precise).** A: the whole first measurement, about 42 calls under 10 dollars (10 calls on the cache, then 32 calls on 8 recipe questions). The two later comparisons wait.

**511 (2026-12-24) What a change affects (coordinator 51).** B with a check: the dependency blocks, their index and generator go; the one line that names the rule or design page stays. These lines are checked for correctness, and this is part of the hygiene work. It must be recorded when the check was done, so that only what needs it is checked again. READING, flagged (the form of the record): one commit id of the last check, kept by the hygiene work; the next run checks only the lines of code files changed since then, and of files whose named page changed; a test fails when a named page does not exist.

**512 (2026-12-24) Coordinator 53.** Part 1: a security correction found by the review of 506; her answer: A; details in tmpAI/reports/helper_local_only_506.md. Part 2: A, in a container the route through the installed Claude program is always off and the app says to use an own API key; this may be revised later.

**513 (2026-12-24) Demo resistance figures and count (coordinator 52).** Her decisions: genes for disinfectants and biocides are probably better on a separate plot, so that the resistance plot holds only resistance to antimicrobials; the data are whole genome sequences only, susceptibility cannot be tested, so the multi-resistance count must be stated and defined as what is done from genome data, not as for measured resistance (another standard may apply). The guide, the recipe and the notes on the figures are reviewed with a data science agent, then the question comes back to her. The look of the figures is good.

**514 (2026-12-24) Resistance heatmap (coordinator 54).** Part 1: A, with her words for the white cells: no hit above the applied thresholds, so that it is clear there can be hits below them. READING, flagged: the text under the figure also says that a cell is white when a step removed the hit. Part 2: A, a new recipe step that completes the combinations of sample and gene and keeps all columns.

**515 (2026-12-24) Ids that differ only in their numbers (coordinator 55; reopens 473 in a limited form).** A: such a pair is offered, as a guess, only when neither id has a match and they differ by one digit or by two swapped digits; HOME's id warning follows the same rule. The limits are stated on the screen: a wrong number that is another real id cannot be detected, nothing is changed unless the user accepts it, and the check of the ids stays the user's responsibility. In the example of the approved text only the words saying that S001 is in every file are changed, since such an id has a match; the example says instead which file lacks it.

**516 (2026-12-24) The older task list.** It is checked: each open task is marked done, replaced or obsolete where that is so, and what is no longer current is then removed. Part of the hygiene work.

**517 (2026-12-24) Ids that differ only in their numbers, addition to 515.** The check for a typing error in the numbers can be turned off by the user in TEST_LAB. READING, flagged: it is on at the start, and HOME's id warning is not given a switch.

**518 (2026-12-24) Resistance figures and count (coordinator 52).** A: the count is named predicted multidrug resistance (from genes) with the new text under the figures; the disinfectant genes get their own plot and the lookup table says which genes are antimicrobial or biocide; the guide says that the count is not comparable with EFSA figures and that without streptomycin and spectinomycin it is 1 of 42 instead of 5; the small faults in titles and texts are corrected. Then the demo figures may be merged.

**519 (2026-12-24) Speed of tests and work.** Her order: find a way to make the tests and the work go faster without losing quality of testing. She adds that there may be some unnecessary work at the start. READING, flagged: she means that the beginning of a task may hold work that is not needed, and it is looked at too.

**520 (2026-12-24) Wrong file encoding in TEST_LAB (coordinator 56).** B: the first lines of each file are shown as read before the download, and a file read with no rows gets a warning.

**521 (2026-12-24) Priority of the cleaning.** If cleaning can make the work faster, it gets a higher priority. READING, flagged: the cleaning that speeds up comes first (slow and unneeded tests, the old task list, the rules and instructions the agents read at the start); the rest of the cleaning keeps its place.

**522 (2026-12-24) Shorter testing before a merge.** B then A: from now the merges are smaller, with the changes of the page files (JavaScript and style sheet) gathered in one of them; then the script that chooses the browser tests is taught to choose for those files too, with the whole list run after the merge. Before that is used it is checked against recent merges: it must have chosen every test that found a fault.

**523 (2026-12-24) When the whole list of browser tests runs (coordinator 59).** Her answer: A, the whole list runs after the merge; and the coordinator chooses the best way to fit it in, also during the day, with no need to wait for the night. It may run several tests at once as long as the computer's resources are watched closely to avoid crashes; she closes the programs that are not needed. READING, flagged: the other parts of A stay as described (before a merge: all tests without a browser, the basic set and the browser files changed or added; `dev` is pushed and a release made only when the whole list is green; a failure stops new merges); tests still go through the memory-limited runner.

**524 (2026-12-24) Which rules agents read at their start (coordinator 60).** Her answer: D. Descriptions move out of the rule files (part of the clean-up); only clearly separate areas are loaded by file path, after a test that it works for agents in a worktree; one builder is measured before and after, and nothing goes further without her yes. The rules stay in force. A description that moves must stay matched with its rule, so it can be found again. READING, flagged: the way to match them is that the rule file keeps its section number with a one-line pointer to the design page, the design page names the rule file and section, numbers are never renumbered or reused, and the hygiene check looks at both directions.

**525 (2026-12-24) Coordinator 57.** Q57 answered: C, A.

**526 (2026-12-24) Before the next release.** Her order: a thorough security check is done before a new release is made, so that the app can be as closed off from the network as possible. READING, flagged: "airgap" means that the app, as far as it can, opens no connection out and accepts none from elsewhere than the user's own computer; what stays connected (for example the Claude helper, when switched on) is listed for her.

**527 (2026-12-25) Recipe contact, and the cgMLST example data.** No issue form for recipe problems is made: the shipped recipes are only examples, and recipes are written independently of the app. New invented example data is made for the cgMLST recipe: one dataset of 50 samples.

**528 (2026-12-25) Demo recipe, the base of the plasmid and multidrug figures (coordinator 81).** Her answer: A, these tables start from the table with one line per tested sample, so that n does not fall when hits are removed. This is explained, also in the recipe guide. READING, flagged: the explanation covers where to remove hits (removing them at a later, joined table still lowers n), that the list of samples is taken as the samples tested for plasmids and resistance, and what "no plasmid hit" can mean. A warning in the app is not decided.

**529 (2026-12-25) The old before-and-after comparison (coordinator 58), and a limit to state.** Her answer: A, applied to cgMLST as well: the comparison ends for the recipes whose data change and stays for the others. She adds that it is a limit to make clear: a person who modifies a recipe must understand it for it to give correct results; the percentage in item 528 is a good example. READING, flagged: this goes into the known limits and into the advice for recipe makers.

**530 (2026-12-25) The new demo opens more slowly (coordinator 76).** Her answer: A, accepted as it is. Drawing figures in the background is not ordered; it stays on the list of things to consider later.

**531 (2026-12-25) Rounding in figure labels (coordinator 77).** Her answer: one decimal (12.5 %), and the rounding is decided in the recipe, otherwise it is a hidden choice. Then A: the recipe writes both the number of decimals and the rule for an exact half (away from zero). READING, flagged: the confidence interval numbers of the same labels also get one decimal; a sentence in the advice for recipe makers says to write both.

**532 (2026-12-25) The grey column of the two heatmaps (coordinator 80).** Her answer: A, no frames in that column.

**533 (2026-12-25) Figure captions and remarks outside the picture (her idea).** Her decision: the figure stays clean, ready for publication. The remarks are shown with the figure in the app, visibly, and written under the same figure in the exported report. Each exported figure also gets a small text file with them beside it. A user who copies a picture alone, for example into an e-mail, is responsible for copying the text; the app is responsible for keeping it close to the figure and visible. READING, flagged: "clean" removes the explanatory remarks from the picture, not its title, axis names and legend; "visible" means shown without unfolding; it applies to every recipe; it is built as a task of its own after the demo merge.

**534 (2026-12-25) The Claude helper in BLUEPRINT and rows of data (coordinator 83).** Her answer: B, she goes back to the earlier decision: rows may be sent when the user is asked and says yes; the responsibility is then the user's. A warning in red is added under the question, in the sense of "do not send confidential data". This changes the point of item 498 that Claude sees no data values: it sees none without the user's yes. READING, flagged: the button stays, the exact rows are shown before the yes (as built), and the screen and the documentation no longer promise that rows are never sent.

**535 (2026-12-25) The Claude helper, a sheet line and the recipe that no longer agree (coordinator 84, point 1).** Her answer: neither of the two proposals (send it marked, or hold it back). The note and the recipe belong to one chain of consequences: when one changes, the other has to change. Claude must keep them consistent: it asks what to do, or it makes the changes that belong to the chain. Marking a line as out of date is not enough. READING, flagged: Claude's changes are shown as a proposal and nothing changes without Apply, the sheet lines included; it holds in both directions; after a change made by hand in the forms, Claude raises it at the next question.

**536 (2026-12-25) Chains of consequences in a recipe.** Her order: a short design is made. It is as automatic as possible and has a way to add what was missed before. She expects Claude, with its reasoning, to find associations and chains of consequences itself. The starting points discussed: values written once in the recipe and reused (also in the texts under figures), links computed by the app, links declared by a person, checks that the two agree; Claude proposes the changes and nothing changes without Apply.

**537 (2026-12-25) The Claude helper and the recipe guide (coordinator 84, point 2).** Her answer: B, the guide is sent with a question when the user ticks a box; after a change of the recipe the app reminds the user that the guide may need checking.

**538 (2026-12-25) The Claude helper and the length of the conversation (coordinator 84, point 3).** Her answer: C, the last exchanges are sent, and before an exchange drops out Claude proposes a sheet line for any choice in it that is not there yet. She compares it with the compaction of context in Claude Code. READING, flagged: the number of exchanges starts at 6 and is changed after the first measurements; the full conversation stays saved in the session.

**539 (2026-12-25) The Claude helper, the test after Apply (coordinator 84, point 4).** Her answer: A, the test starts by itself in the background, with a Stop button.

**540 (2026-12-25) The Claude helper and the full error message (coordinator 84, point 5).** Her answer: B, the app sends a short sentence, and a button "send this message" shows the full text first, with the red warning, and sends it only after a yes.

**541 (2026-12-25) The Claude helper and the names it sends (coordinator 84, point 6).** Her answer: C, the list of names is shown at the first question of a session and again when there are new names; the screen for a new recipe says that the table name comes from the file name. READING, flagged: C includes the addition proposed with it: every name not shown before is shown, also a column created by a step of the recipe, not only a table added from a file.

**542 (2026-12-25) The Claude helper, when the model choice is added (coordinator 84, point 7).** Her answer: B, the choice of the model in the app is built now with the rest of the helper. It states plainly that larger models cost more.

**543 (2026-12-25) Figure remarks, where the recipe writer puts them (coordinator 88, choice 1).** Her answer: A, a new key `remarks` on the figure, a list of short sentences.

**544 (2026-12-25) Figure remarks, texts that explain colours (coordinator 88, choice 2).** Her answer: A, the colours get a legend inside the picture. She sees the figures afterwards.

**545 (2026-12-25) Figure remarks, numbers in them (coordinator 88, choice 3).** Her answer: C. For now a remark holds only sentences that stay true, the app adds the lines about audit steps and warnings, and counts stay calculated on the figure; numbers filled in by the app are taken into the design of values written once (item 536). An advice in BLUEPRINT for a number in a remark is not decided.

**546 (2026-12-25) Figure remarks, a caption field as well (coordinator 88, choice 4).** Her answer: besides `remarks`, a figure also has a caption field in the recipe, so that a caption is ready and is exported with the figure, and can be reused by users as a template. Both are allowed, and BLUEPRINT advises. READING, flagged: the caption is the text for a publication, the remarks say how to read the figure; both stand outside the picture, under it in HOME and in the report and in the file beside the exported picture. Whether the old in-picture caption setting stays allowed with an advice is to be confirmed.

**547 (2026-12-25) Figure captions, the in-picture caption of the plot library (coordinator 88, choice 4, confirmed).** Her answer: A. The new caption field is `figure_caption` and stands outside the picture; the plot library's own `caption` setting, which draws inside the picture, stays allowed and BLUEPRINT advises to use `figure_caption`. The name of the remarks key is being settled.

**548 (2026-12-25) Figure remarks, the name of the key.** Her answer: `figure_remarks`, beside `figure_caption` (changes the name `remarks` of item 543).

**549 (2026-12-25) Figure remarks, the text file beside an exported picture (coordinator 88, choice 5).** Her answer: A, the file holds each audit step that changes the figure with its reason and what it removed. The app is responsible for providing the information; the user is responsible for what is sent on.

**550 (2026-12-25) Figure remarks, the sentence about rows that are not drawn (coordinator 88, choice 6).** Her answer: the app adds the sentence itself with the other remarks, with the current number, without any change of the recipe; in the Gallery it stands under the picture and its number is kept in the record the preview script already writes (no new file). Changes item 262 point 4 for the Gallery (sentence inside the picture).

**551 (2026-12-25) The growing number of files.** A clean-up of the large base of files is needed and is part of the hygiene tasks.

**552 (2026-12-25) Chains of consequences, a limit written once (coordinator 91, choice 1).** Her answer: not now; the values written once in a recipe (named values, per recipe) are a later task, and the coordinator finds the best moment for it.

**553 (2026-12-25) Chains of consequences, column names inside formulas (coordinator 91, choice 2).** Her answer: A, the "used in" list of BLUEPRINT also reads the names inside formulas and marks them. HOME stays as decided in item 284.7.

**554 (2026-12-25) Chains of consequences, a connection the app missed (coordinator 91, choice 3).** Her answer: A, it is written on the sheet, not in the recipe. The app checks, when a recipe is made, whether connections are possible within it, without anything having to be written in the recipe.

**555 (2026-12-25) Accepting a proposal with linked changes (coordinator 91, choice 4).** Her answer: B, the recipe steps are accepted together with one tick, and each text and each sheet line with its own. READING, flagged: with the addition proposed with it, that the app says what no longer agrees when a linked item is unticked.

**556 (2026-12-25) The Claude model preselected in the helper (coordinator 91, choice 5).** Her answer: B, the middle model (Sonnet). She judges from experience that it has been good enough for building recipes step by step, and that this experience can be used.

**557 (2026-12-25) Legend names given as a plain list (coordinator 65, choice 1).** Her answer: A, refused; the recipe says which name belongs to which value. A figure must not show something wrong.

**558 (2026-12-25) Values that silently become empty (coordinator 65, choice 2).** Her answer: C, a recipe may not ask a type change to go on past a bad value; messy files are then not loaded, as the data are expected to come clean from pipelines. BLUEPRINT tells the person who makes the recipe. READING, flagged: the recipe can still handle known values by saying so (values declared as empty, or a step that rewrites them before the change of type); the same applies to any other step that would empty values without saying.

**559 (2026-12-25) A colour that is asked for and does not appear, for example number codes on bars (coordinator 65, choice 3).** Her answer: C, refused, but it has to be verified that the app can detect it reliably; she expects that it will likely fall back to A, where BLUEPRINT only advises.

**560 (2026-12-25) Error bar of a group with one value (coordinator 65, choice 4).** Her answer: A, drawn as today with a line under the figure that says so; and for such figures it is recommended to show n. READING, flagged: the recommendation is an advice to the recipe maker (BLUEPRINT and the good practice notes) to show the number of values per group, and the line of the app names the group.

**561 (2026-12-25) The contact of a recipe and the Claude helper (coordinator 65, choice 5).** Her answer: B, the contact is not sent; it is filled in by hand through the other parts of BLUEPRINT. READING, flagged: a proposal of Claude keeps the contact as it is, and the screen says that it is not sent.

**562 (2026-12-25) The limits of a recipe.** Her remark on these questions: when a recipe is made, the limits of what it can be used for have to be thought about, and they are stated in the guide of the recipe. READING, flagged: this is part of the advice to recipe makers, and the shipped recipe guides follow it.

**563 (2026-12-25) Stacked bars on a square root axis (coordinator 66, choice 1).** Her answer: A, refused, as for the logarithm.

**564 (2026-12-25) Good practice when a recipe template is built.** Her remark: not every possible problem can be blocked by the app, so these kinds of problems have to be thought about when recipe templates are built; it is part of good data science practice.

**565 (2026-12-25) The band of a trend line past fixed limits (coordinator 66, choice 2).** Her answer: A, refused, with what to do.

**566 (2026-12-25) A trend over only part of the data.** Her answer: A, a later task, not for this release: a trend drawn over a range chosen in the recipe, all points kept. Her point: a recipe must be able to do what is correct; how it is used is up to the recipe maker. READING, flagged: the range is shown with the figure, so that it is not a hidden choice.

**567 (2026-12-25) A category left out by limits (coordinator 66, choice 3).** Her answer: A, refused, naming the missing category, together with a rule of good practice: the list of categories is not fixed unless it is needed, so that tables and figures adapt to data that are not in the examples. Her point: such good practices are followed when recipes are built, and the Claude helper takes them into account too.

**568 (2026-12-25) Sums past a limit by rounding only (coordinator 66, choice 4).** Her answer: B, a difference of the size of computer rounding counts as on the limit and the figure is drawn. READING, flagged: a real excess (for example 100.1) stays refused, and the size treated as rounding is written in the documentation.

**569 (2026-12-25) Error bars past fixed limits (coordinator 66, choice 5).** Her point: the plot recipe has to allow for error bars that can go past 100 %, so the change belongs in the recipe. READING, flagged: this is choice A, error bars count as cut shapes and the figure is refused.

**570 (2026-12-25) Largest data file (coordinator 94, part 1).** Her answer: A, 200 MB per file, as a setting that can be changed in the configuration, like the limits that already exist there. READING, flagged: it sits in the deployment file, next to the limits of the session import.

**571 (2026-12-25) A step that makes far too many rows (coordinator 94, part 2).** Her answer: A, refused above 10 million rows, naming the two tables and the key; adjustable in the configuration.

**572 (2026-12-25) A curved trend line on very many points (coordinator 94, part 3).** Her answer: A, refused above 10 000 points in one group, saying what works instead; adjustable in the configuration.

**573 (2026-12-25) A zoom that shows the wrong part of an axis (coordinator 69, part 1).** Her answer: A, refused, saying what works instead. She asked that the limits be verified and added to the known limits.

**574 (2026-12-25) A reversed axis with one free end (coordinator 69, part 2).** Her answer: A for now: the app keeps the normal meaning. She sees it as a pitfall of plotnine that belongs to recipe building in BLUEPRINT. READING, flagged: BLUEPRINT and the good-practice page tell the recipe maker about it.

**575 (2026-12-25) Weights that a part of a figure ignores (coordinator 82).** Her answer: what the libraries cannot do in a scientifically correct way is either done correctly or not allowed. READING, flagged: this is choice A for now, a weight is refused for the summary point, the cumulative curve, the Q-Q comparison and the ellipse, with a message that says what works.

**576 (2026-12-25) Search for settings that are silently ignored.** Her answer: A, one systematic check of every part of a figure, each case then done correctly or refused. No release is planned yet: the app is to be fixed as much as possible before the next release is planned.

**577 (2026-12-25) The audit log cannot be written (coordinator 85).** Her answer: C, no line in the log, no step. The app says it is waiting for the log and offers to try again or cancel; the step is added only when its line is written. This changes the built rule that the audit log never stops a step. READING, flagged: one user waiting does not stop the app for the others.

**578 (2026-12-25) Where her own steps stand in the foldable right panel (coordinator 86, part 1).** Her answer: one section per tier, and inside it two parts that can be folded, the recipe steps and the audit steps. She found the drawn version of the one-section-per-tier choice untidy.

**579 (2026-12-25) What the recipe steps say in the right panel (coordinator 86).** After a trial and the views of a user and a data scientist, her answer: A. Steps are grouped under headings and short sentences written by the recipe maker, with the rows before and after counted by the app; the formula is behind a fold. READINGS, flagged (put to her with the choice): a step without a sentence shows an automatic line; the Claude helper drafts the texts and tells when a step changed; names and notes such as "provisional" are not shown.

**580 (2026-12-25) What an audit step is meant for, and filters after the recipe has chosen.** Her answer: A now, the app explains at the moment of adding the step that it acts on the result of the recipe. Her statement of the intended use: the audit steps serve mostly to remove bad samples early in the lineage, and to adapt a figure in the last table before it (for example leaving out groups with too few observations, to be stated in an article). Changing thresholds by audit steps is generally not wanted, because the criteria rest on science; other uses stay allowed but are not encouraged, at the own risk of the user, since a recipe that is not understood can give wrong results; what is done must be reported. READING, flagged: thresholds that are adjustable in the audit are not planned.

**581 (2026-12-25) The right panel when it opens (coordinator 86, part 2).** Her answer: A, everything folded, the headings give the numbers and keep the warnings.

**582 (2026-12-25) What comes first after a step is added (coordinator 86, part 3).** Her answer: B, the new step first, then the note on the removed samples.

**583 (2026-12-25) How long the folds of the right panel are remembered (coordinator 86, part 4).** Her answer: A, until the page is closed, not saved in the session.

**584 (2026-12-25) The heading of the samples section (coordinator 86, part 5).** Her answer: A, both numbers: in how many figures the removed samples still are, and in how many of them they may still be counted.

**585 (2026-12-25) The guard of the coordinator, and saving quota (coordinator 78).** Her answer: B, the holes are closed and no new permission for notes is added (this changes her answer to question 43 on that point). Her point: the aim of the guard is not to block the coordinator but to avoid wasting quota. She also agreed to a usage check that the coordinator and she can read, and to being told when a good moment has come to stop and start a new coordinator session.

**586 (2026-12-25) The archive of old wording, `.claude/outdated/` (coordinator 92, part 1).** Her answer: A, delete it, as decided before; git history is the only archive from now on. The deletion is a commit of its own that says what it removes, so that she knows where to search when an old decision is needed. [Reading of the questions session, flagged: the few files a test reads are kept, or the test is changed in the same commit, as the option said; this replaces D-0769 also for rule files.]

**587 (2026-12-25) The old reports of the automatic checks (coordinator 92, part 2).** Her answer: keep the principle, remove the reports. The checks were part of the hygiene of the work: finding where the work has moved away from the rules, and where code and documents no longer agree. What each check wanted to detect is noted in the hygiene workflow, and then all the old reports are deleted, since much has changed since 17 November. [Reading of the questions session, flagged: the check scripts stay; the note is written before or in the same change as the deletion; the deletion is a commit of its own, as in item 586; the line of the task list that names two reports is updated with it.]

**588 (2026-12-25) The saved reference results (coordinator 92, part 3).** Her answer: B, study them now, since the recipes have changed much. Preferably two different models do it, so that no needed check is removed. A commit is made before anything is removed, so that what is missing can be found again. The study needs a good method, so that nothing still needed is removed. The coordinator chooses the time: as soon as possible, when it cannot disturb the work going on. [Reading of the questions session, flagged, proposed method: the two study separately; a file or check is removed only when both say so and it is shown that another test still fails when the behaviour it guards is broken on purpose; when in doubt it stays; the removal is a commit of its own whose message names what went and the last commit that still holds it.]

**589 (2026-12-25) Rules so the files do not pile up again (coordinator 92, part 4). Question 92 is complete.** Her answer: A. What a study was used for is brought into the design: choices were made on it, so what stays must be checked to be complete and correct, and only then is the study removed. An agent report stays in the scratch folder; a stored report or reference file has an owner and an end, and a check keeps only one report. [Reading of the questions session, flagged: the removal commit names what went; this replaces D-0419 and D-0421 where they keep a study because a decision rests on it; 'one report' means on her computer, none in git, as in item 587; she accepted this reading the same day.]

**590 (2026-12-25) The building blocks that build a release on GitHub (coordinator 79, part 1).** Her answer: A, each is named by its exact content (commit number) instead of a version label, and rights a workflow file does not need are removed. To be done before the next release.

**591 (2026-12-25) Which `main` holds what (coordinator 79, part 2).** Her answer: her fork's `main` follows `dev`, so that the GitHub checks read current code without stopping development; releases are on the `main` of the institute's repository: when a release is ready on her `main`, it is pushed there. Commit messages are kept correct, so that the commit of each release can be found and its code taken again if deploying from the institute's repository gives a problem. [Reading of the questions session, flagged, proposed with the question: before `dev` first goes into her `main`, the README links point to the institute's documentation site, her fork stops publishing documentation on each push, and the README says where releases are; each release also gets a git tag, so that it is found without reading messages; library updates proposed against her `main` are taken into `dev` first; the release build on the institute's repository is tested before the first release.]

**592 (2026-12-25) Code that nothing uses (coordinator 79, part 3). Question 79 is complete.** Her answer: remove it once, after the current fixes are done and before preparing a release. [Reading of the questions session, flagged: each removal is checked, since some names only look unused; the removal is a commit of its own.]

**593 (2026-12-25) Import bundle where there is no Session panel (coordinator 89, part 1).** Her answer: A, the import is switched off in the simple exploration setup (`pipeline-exploration-simple`), as in the demo setups. [Reading of the questions session, flagged: the session zip import of that setup is switched off too, its control being on the missing panel; the tables that list the flags are updated.]

**594 (2026-12-25) The button that starts a new session where data cannot be uploaded (coordinator 89, part 2). Question 89 is complete.** Her answer: C, the button stays where the recipe has example data and is hidden where there are none, with words that fit. A user who may upload metadata must be able to do it, also in a new session. Her point to check: when the example data are updated, a new session then starts from them. [Checked by the questions session in the design, not run: yes, a session keeps its own copy of the files, and a new session takes the example files as they are then.]

**595 (2026-12-25) A session made on older example data.** Her answer: A, the session list marks it, as it already marks a session made on an older version of the recipe.

**596 (2026-12-25) Half isolates on a count axis of the cgMLST figure (coordinator 90).** Her answer: A, whole numbers on that axis, written in the recipe. [Reading of the questions session, flagged, proposed with the question: it must work for any number of isolates, and the guidance for recipe makers and for the Claude helper says that count axes use whole numbers.]

**597 (2026-12-25) What the Claude helper sends when a message names a step (coordinator 87, part 1).** Her answer: A, the full description of that step from the app is sent too, at most 8 of them, besides the list of all steps and plot parts.

**598 (2026-12-25) Folder paths in what is sent to the Claude helper (coordinator 87, part 2). Question 87 is complete.** Her answer: C, a full path that the user wrote is sent as written, and when the text to be sent holds one, the app warns and names it before sending.

**599 (2026-12-25) A sample with no gene, in the step that completes the combinations (coordinator 61, part 1).** Her answer: A, an empty value is not a gene: the sample gets a line for every real gene and there is no empty column. The difference from the R function is expected, since the engine is Polars.

**600 (2026-12-25) A very large result of the step that completes the combinations (coordinator 61, part 2).** Her answer: C, refused above a limit. [Reading of the questions session, flagged, proposed with the question: the same limit and setting as item 571 (10 million rows, adjustable in the configuration), with a message naming the columns combined and the number of lines.]

**601 (2026-12-25) An explanation for a column that comes from a data file (question 318, part 1).** Her answer: A, an optional explanation on the field, shown when pointing at the column; never required. [Reading of the questions session, flagged: it is a new optional `description` line on a source field, reachable by keyboard too.]

**602 (2026-12-25) A column that the recipe creates (question 318, part 2).** Her answer: B, pointing at it says where it was made, worked out from the steps, and an optional written explanation of what it means. [Reading of the questions session, flagged: nothing is required; the recipe guidance says to check the written explanation whenever the step changes.]

**603 (2026-12-25) A shorter display name for a column (question 318, part 3).** Her answer: B, no display names: the two unused keys (`ui_label` on a source field, `labels` of a joined table) are removed and the documentation corrected. Short column names are good practice in recipes. Her concern: how columns with unusual names are shown. [Checked by the questions session in the code, not run: a source field has its own short name and `original_name`, the exact header of the file, so an unusual header is read under the short name. Flagged: columns whose names come from data values, as after a pivot, keep those names.]

**604 (2026-12-25) The header from the data file (question 318, follow-up). Question 318 is complete.** Her answer: A, pointing at a column also shows the header as the file writes it, when it differs from the column's name.

**605 (2026-12-25) A joined table as the ingredient of another join (question 325).** Her answer: A, the rule stays: a joined table reads source tables only, and the join step is written again in each table that needs it.

**606 (2026-12-25) The BLUEPRINT map when a recipe chains joins (question 325, follow-up). Question 325 is complete.** Her answer: A, the whole map is shown and the table is marked with "!". This is to be fixed.

**607 (2026-12-25) A trial where agents load fewer rules (coordinator 71).** Her answer: yes to the trial; what is done afterwards is decided from its results. She needs the full picture, not only the saving per agent: the cost of the whole task at the end, with the review, the time and the coordinator's cost, which may go up. [Reading of the questions session, flagged, proposed with the question: real tasks from the list; a short core file read by all, and a fixed table that says which rule files each type of task reads; she sees the exact lines and the table before anything is switched on; the setting covers the whole project, so it is on only while the trial tasks run.]

**608 (2026-12-25) Tests before and after a merge (question 71, last part). Question 71 is complete.** Her answer: A, what is done and intended: before a merge, all tests without a browser, the basic browser set and the browser files the change adds or edits; after the merge, the whole browser list, when the coordinator chooses; nothing is pushed or released until that list is green. The two rule lines that still said otherwise are corrected. Her question: whether these instructions need two places.

**609 (2026-12-25) Removing lines after the step that completes the combinations (coordinator 61, part 3). A study, part 3 stays open.** Her answer: study it. Her view: what is removed should be removed completely, without leaving gaps, and applying the steps again gives the same result. [Reading of the questions session, flagged: two demands, that a removal leaves no spot in a figure that can be read as something else, and that removing and applying the audit steps again is reproducible. For the study: a spot filled again after a removal must not say "not found" for something the user removed. Figures are never wrong (item 575).]




## Counts

Open now (2026-12-18, after questions 263 to 265 were added): 250 to 256, 258 to 265, and 257.17, 257.18, 257.20. Questions 257.19 and 257.21 are covered by your answers 257.11 and 257.8 (D-1468, D-1461, D-1458).

Answered since (D-1444 to D-1450): 249.16 to 249.20 and 257.1; the rest of 257 (257.2 on) is open. 2026-12-18, latest: open questions 13 (250 to 262; 258 to 262 were asked the same day: 258 the lost column pick, 259 the five HOME and audit points, 260 the four tasks covered by decisions, 261 the two parts of the export report). Before that: 2026-12-18, latest: open questions 8 (250 to 257; 257 is the `from:` design study with 15 points and flags (a) to (e)). Before that: 2026-12-18, latest: open questions 7 (250 to 256, asked by the coordinator from held points: 250 the New join form, 251 the open plot with a picked table, 252 a double click outside the lineage, 253 the slow test, 254 a BLUEPRINT comment edge, 255 the second line of the data-changed notice, 256 a data file that ends with two blank lines). Answers of 2026-12-18 to 248 and 249.1 to 249.15 are in the file and in the ledger lines D-1424 to D-1443; 249.16 to 249.20 and 257.1 are answered (D-1444 to D-1450); 249.21 to 249.52 and 257.2 on are not answered. Before that: 2026-12-17, latest: open questions 2 (248, where a recipe writes the tier 3 steps of a table no plot reads, D-1410; 248.0 answered, D-1417 to D-1419; the study now recommends option E; 248.1 to 248.6 open; RECIPE-TABLES-NO-PLOT no longer waits for a 248 question; 249, task-cleaning 2026-12-17: 50 points, 249.1 to 249.52 with 249.29 and 249.34 dropped as answered by the ledger, D-0946 and D-1140; open). Answered and recorded: 245 to 247 (D-1408 to D-1416, D-1420). Before that: 2026-12-17, latest: open questions 2 (247, points b, c and e of the Tables list, D-1397 and D-1398; 248, where a recipe writes the tier 3 steps of a table no plot reads, D-1410, six sub-questions; RECIPE-TABLES-NO-PLOT waits for 248.4). Answered in the file, not yet in the ledger lines of this count: 245 and 246, and 247 point a. Before that: 2026-12-17, latest before: open questions 3 (245, a recipe with tables and no plot, D-1401: three details; 246, a click on a BLUEPRINT problem from HOME, D-1407; 247, the Tables list in HOME, D-1397 and D-1398). Before that: 2026-12-17, same day: open questions 1 (245, a recipe with tables and no plot, D-1401: three details). Before that: open questions 0. Answered and recorded: 240 to 244 (D-1397 to D-1407). Before that: open questions 5 (240, Exploration reaching a table no plot reads; 241, the kinds of table the BLUEPRINT add-table button adds; 242, whether an information line counts as a problem on the BLUEPRINT map and tree; 243, the function get_plot_ids_in_group retired with the old BLUEPRINT code; 244, going from a BLUEPRINT problem to the place that fixes it). Before that: open questions 4 (240, 241, 242, 243). Answered and recorded: 239 (D-1394 to D-1396). Before that: 2026-12-17, earlier: open questions 3 (239, 240, 241). Before that: 2026-12-17, later: open questions 1 (239, the BLUEPRINT map in the centre). Before that:
2026-12-17: open questions 0. Answered and recorded: 234 to 238 (D-1372 to D-1393). Before that:
2026-12-16, latest: open questions 5 (234, the Windows release long paths; 235, tier 2 on a table no plot reads; 236, adding a table to an open recipe in BLUEPRINT; 237, the dated export name too long; 238, the BLUEPRINT map and the Claude helper). Before that:
2026-12-16, night (later): open questions 4 (234, 235, 236, 237; none blocks tonight's builds). Before that:
2026-12-16, night: open questions 2 (234 Windows long paths, 235 tables no plot reads; neither blocks tonight's builds). Before that:
2026-12-16, night (last): open questions 0. Answered and recorded: 233 (D-1368). Before that:
2026-12-16, night (latest): open questions 1 (233, the way to the new BLUEPRINT screen; the build waits for it only at its last step). Before that:
2026-12-16, night (later): open questions 0. Answered and recorded: 231 (D-1360), 232 (D-1361). Before that:
2026-12-16, night: open questions 2 (231, 232; not urgent). Before that:
2026-12-16, evening: open questions 1 (231, asked 2026-12-16, the release with the packed library; not urgent). Before that:
2026-12-16, latest: open questions 0. Answered and recorded: 230 (D-1356 to D-1359). Before that:
2026-12-16, later: open questions 1 (230, asked 2026-12-16, the route for dummy data). Before that:
2026-12-16: open questions 0. Answered and recorded on 2026-12-16: 196 (D-1345 to D-1349) and 229 (D-1350, D-1351). Before that:
2026-12-15, latest, with 229: open questions 2 (196, waits for Eve; 229, asked 2026-12-15, the Windows release long paths). Before that:
2026-12-15, latest: open questions 1 (196, asked 2026-12-12; the names study is done and the question now holds five numbered points with recommendations; it waits for Eve). Earlier on 2026-12-15: open questions 1 (196, rewritten with the first test results). Answered and recorded on 2026-12-15: 225 to 228 (ledger D-1338 to D-1342). Earlier state:
2026-12-14, earlier: open questions 5 (196; 225; 226; 227; 228, asked 2026-12-14, the import switches). Earlier state, 2026-12-14: open questions 4 (196; 225; 226; 227, asked 2026-12-14, the name of the import control). Earlier state, 2026-12-14, later: open questions 3 (196; 225; 226, asked 2026-12-14, a duplicate session at save). Earlier on 2026-12-14, in the evening: open questions 2 (196, asked 2026-12-12, waits for the hyphen test of channel M761; 225, asked 2026-12-14, the samples removed after a metadata update). Earlier on 2026-12-14, after the answers: open questions 1 (196, asked 2026-12-12; it waits for the hyphen test of channel M761). Answered on 2026-12-14: 220 to 224 (ledger D-1332 to D-1337). Earlier, 2026-12-13, open questions were 6 (196, asked 2026-12-12; it waits for the hyphen test of channel M761; 220, asked 2026-12-13, the figshare labels and the ANT(3'') step; 221, asked 2026-12-14, the import switch; 222, asked 2026-12-14, the samples removed in the report; 223, asked 2026-12-14, the fingerprints of the output files at import; 224, asked 2026-12-14, saving the session at a Reshuffle). Answered and recorded on 2026-12-13: 192 to 195 and 197 to 210 (ledger D-1290 to D-1310); 211 to 214 (ledger D-1311 to D-1314); 215 to 219 (ledger D-1315 to D-1331, D-1330 for 218; 216 with C9 changed by D-1325). Answered earlier: 161 (with 162 and 179) on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).

**610 (2026-12-25) Question 67, warnings about names in a legend.** Her answer: B. HOME warns only for a near-miss (for example a difference of capital letter or an extra space); the full comparison of the names goes to the recipe maker in BLUEPRINT. Her aim: fewer false warnings in HOME, because they scare users (READING, flagged: she wrote "share", read as "scare").

**611 (2026-12-25) Question 93, one small group in a figure of many.** Her answer: A, as built (the figure is refused). The app does not make the choice for the recipe maker: if a recipe needs a minimum or a maximum number of observations to work, that must be stated, which is what the recipe guide is for. She also has in mind the figure remarks and caption decided before (items 543 to 550) for saying it. Follow-up, where the limit is written: A, as text only for now; a checked setting in the recipe (B) possibly later. READING, flagged: text only means the recipe guide and, where useful, `figure_remarks`.

**612 (2026-12-25) Question 93, what a refused figure shows.** Her answer: A. When a figure is refused, the message is shown together with the figure's remarks.

**613 (2026-12-25) Question 75, the heading when the source file is shown.** Her answer: A. The heading is "As received (source file)", and the older word "Source" still used in other places on the screen is replaced by "As received", as item D-1282 of the ledger says. READING, flagged: this includes the "Source table:" list, the view label and the choice in "Table to view"; the user guide follows.

**614 (2026-12-25) The list of shortened decisions (item 284.9.10).** Her answer: B. The list is checked again against the decisions made since it was written, so that it is current, and she then reviews it in short batches. Nothing is shortened before her yes.

**615 (2026-12-25) Question 81, a warning when a removal also lowers n.** Her answer: B. When a step is tried, the app says which samples will no longer be counted in which figures; it blocks nothing. The warnings are also registered in the log. She confirmed: the log meant is the audit log of the session.

**616 (2026-12-25) Question K5, three features of the old dummy data tool.** Her answer: A, closed: changing saved settings, the 10-row preview and tidying column names are not built.

**617 (2026-12-25) Shortened decisions, batch 1 (D-0004, D-0358, D-0253, D-0034, D-0327).** Her answer: yes to all five, in the texts as checked again on 2026-12-25 (D-0004, D-0358 and D-0253 with the newer changes). Her remark on random layers: a test that compares results fixes the seed, there is no other way to compare.

**618 (2026-12-25) One way to add an audit step (D-0663, shortened decisions batch 2, line 5).** Her answer: no shortcuts. A removal, also from the button beside the rows a figure does not draw, is first tried, then given a reason, and the user completes it, so that a reason is always recorded. READING, flagged: such a button only opens a Try with those rows filled in; nothing is added without the reason and Add. The shortened line says: there is one single way to add an audit step (Try, the reason, Add), and every button that removes something starts there.

**619 (2026-12-25) Shortened decisions, batch 2 (D-0573, D-0602, D-0501).** Her answer: yes to these three, in the texts as checked again on 2026-12-25 (D-0501 with item 615). D-0663 is item 618. D-0574 is not yet approved: when the confirmation is asked is being clarified.

**620 (2026-12-25) Added lines, when "I have read this" is asked (D-0574).** Her answer: A, once per data batch. Her addition: good practice is that the user is encouraged to fix the files. READING, flagged: the message about added lines says what to correct in the source files; the shortened D-0574 line says once per data batch, and that the button still does not block.

**621 (2026-12-25) Shortened decisions, batch 3 (D-0088, D-0315, D-0437).** Her answer: yes to these three, in the texts as checked again on 2026-12-25. D-0744 stays whole. D-0701 (going back) is being made clearer.

**622 (2026-12-25) Shortened decisions, D-0701 (going back).** Her answer: yes. The line reads "To return to earlier data and its results, choose the earlier session, of any recipe", which is clear enough. Her remark: each question needs its context.

**623 (2026-12-25) Shortened decisions, batch 4 (D-0064, D-1225, D-1156, D-1119, D-1157).** Her answer: yes to all five, in the texts as checked again on 2026-12-25.

**624 (2026-12-25) Shortened decisions, batch 5 (D-0997, D-0943, D-1133, D-1352, D-0903).** Her answer: yes to all. On D-1133 she adds: at the end of building a recipe, the test that it works in HOME must use HOME's rules, so most likely HOME's code. READING, flagged: the same code, not a copy; BLUEPRINT still only reports while the recipe is being built; "works in HOME" includes drawing its figures as HOME does when it opens a recipe. D-0997: TEST_LAB and BLUEPRINT sessions count toward the 10 GB.

**625 (2026-12-25) Heavy tasks on her computer (D-0935).** Her answer: yes, but the limits are rules of thumb. The coordinator is responsible for making the best use of the computer and judges from its load whether more can run or not. She says when she needs the computer. READING, flagged: the numbers (load, one heavy run at a time) are guidance for the coordinator; the test runner's memory protection and its one-heavy-run lock stay as they are unless she asks for a change.

**626 (2026-12-25) Shortened decisions, batch 6 (D-1260, D-0934).** Her answer: D-1260 yes. D-0934: the rule about looking up replaced decisions belonged to a clean-up step, and the rule that Gallery pictures change one at a time belonged to one rework task; both can be dropped. CLAUDE.md pointing to the page about HOME stays. The UML diagrams need updating (already ordered on 2026-12-02 and in the task list). D-0935 is item 625. D-0036 stays whole. All six batches have now been put to her.

**627 (2026-12-25) The order of the clean-up.** Her answer: the proposed order looks fine: finish the current merges; the decision ledger; the rules in one change with the removal of the archive; the design pages, then the old studies; the full hygiene; the trial with fewer rules; the study of the reference results; before a release, unused code, the UML and a last check.

**628 (2026-12-25) Figures that can say something false after a removal (study 609).** Her answer: the science cannot be wrong. The recipes must be fixed so that they cannot say something false, and solutions must be found. The cases where it goes wrong are to be used as a lesson: concrete examples for recipe makers, on how to think and on what the recipe guide must tell users.

**629 (2026-12-25) Question 97, when the new demo is merged.** Her answer: B. The new demo waits until the fault is fixed. No demo release is planned now; it just needs to be fixed. (Corrected the same day: a first record said A, a misreading of her message.)

**630 (2026-12-25) Question 98 part 1, removed results in figures.** Her answer: the neutral wording (for example "no reported result" in place of "no hit"), with the audit steps, the original results and the exported tables to explain why something is missing; and yes, the app warns when a calculated value did not follow a removal. She adds: the recipe guide is not optional any more. It says how to use the recipe correctly and what not to do to avoid wrong results. Recipes can be tested for the uses that would show a wrong result, and those go into the guide as "do not do". The user is then informed, and it is the user's responsibility. READING, flagged: no special mark in the cell (option D, not A); the figure carries a line saying audit steps changed it.

**631 (2026-12-25) Is a recipe guide required.** Her answer: A. As decided before (D-1656): HOME says when the guide is missing and still opens the recipe, and every shipped recipe has one; but the importance of having a guide is to be made stronger. READING, flagged: stronger in the words HOME shows, in the documentation for recipe makers and in BLUEPRINT, with a "do not do" section among the guide's headings. Question 98 part 2 (bars, shares, lines), following item 630: words and warnings under the figure, the figure is not refused.

**632 (2026-12-25) Question 98 part 3, why a result is removed.** Her answer: the app cannot know the reason. The user decides what to remove, where, and what is correct; the app can only show the effects that can go wrong. Her use case: what can be known from the data is that a sample is of bad quality, and then the sample is not to be included in the results. READING, flagged: A, the app does not ask whether a hit is false or not usable; where a single result is removed it says that the sample then counts as not having it; a bad sample is removed as a whole sample, and the recipe guide says so.

**633 (2026-12-25) Question 95, the button "Start a new session".** Her answer: the user must be able to choose between a new session and an earlier one. READING, flagged: A, the button starts an empty new session on the same data, the earlier ones stay in the list and can be chosen there; the list tells them apart by date and number of audit steps.

**634 (2026-12-25) Question 96, the recipe guide in BLUEPRINT.** Her answer: A, a read-only tab that shows the guide at the sentence. She was unsure how recipe and guide are associated (answered: by the file name, with the headings and version line already decided).

**635 (2026-12-25) Question 100, texts of the recipe steps (579).** Her answers: 100.1 A, the heading and its sentence are written on the first step of each group; 100.2 B, rows and samples are counted beside each group; 100.3 B, changing only a heading or a sentence causes no rebuild, but a rebuild is needed before exporting.

**636 (2026-12-25) A guide updated after a session was made (follows 634).** Her answer: B. An older session keeps its own guide and shows a notice that the recipe has a newer guide, with a way to read it.

**637 (2026-12-25) Question 99, the look of the right panel.** Her answer: the first picture (v1_270) is better: look A, each tier one box with recipe steps and audit steps inside. She asked how the recipe steps become informative for the user (answered: headings and sentences of items 579 and 635; a link to the guide is being asked).

**638 (2026-12-25) A link to the recipe guide from the right panel.** Her answer: A. She recalls that it was already decided that the recipe guide can be opened from everywhere in the app, with the link at the top. READING, flagged: the records hold the HOME button "?Recipe" at the top of the left Info panel in both modes (D-1658) and, from today, the guide tab in BLUEPRINT (item 634); "from everywhere" is added now: wherever a recipe is in use, its guide can be opened from the top, and the right panel also has the link above the recipe steps.

**639 (2026-12-25) Buttons to the recipe and to its guide (changes D-1658).** Her answer: both are needed, a link to the recipe and a link to the recipe guide ("?Recipe guide"), so that both can be opened; side by side on a line of their own, and from everywhere. READING, flagged: "?Recipe" opens the recipe itself to read, "?Recipe guide" opens the guide; the same line in every part of the app where a recipe is in use.

**640 (2026-12-25) For the refactoring: who is responsible for what (her note; a study, nothing decided).** Her note: extract and refine the responsibilities of the app, the recipe maker and the user. Recipe maker: tests if, when and which operations would lead to scientifically wrong results. App: does what the recipe instructs. User: follows the guidelines and does not do operations that the recipe prohibits or that are poor practice and not recommended. Then find out where warnings and safeguards should be applied. Open question: should a recipe carry a list of authorised or not authorised operations?

Moved: this note is kept in the planning repository of the renewal (`VIZAPP_RENEWAL/WORKBENCH`, `GOALS_AND_CONSTRAINTS.md` section 2c). It is followed there, not here.

**641 (2026-12-25) Pushing `dev` before the full browser list.** Her answer: push `dev` now and do not wait for the full browser check; the commits are the same before and after it, and the push is a backup. READING, flagged: this changes only the push of `dev` in D-1938; a release, and anything going to `main`, still waits for a green list, and a failure still stops new merges until it is corrected.

**642 (2026-12-26) The corrected demo (question 109).** Her answer: merge it, with one clarification first: the guide must say clearly that its counts (sample lines, number of hits and the like) come from the demo data. The recipe is a template for other data, so the numbers change with new data; the guide may use the demo data to explain how the recipe works. The rest stays as it is for now. She reviews the guide before the next deployment; it may be too long. READING, flagged: the clarification covers every number in the guide, and the length is part of that review.

**643 (2026-12-26) The word for what is counted in the right panel.** Her answer: A, the panel and the notes about removed ones use the word the recipe gives (section `entity`), and "entities" when the recipe gives none. READING, flagged: the same holds wherever the app says "sample" for this, and a shipped recipe whose things are samples gets the section.

**644 (2026-12-26) Line 64 of CLAUDE.md, the archive of old wording (question 114).** Her answer: A, yes to the new line as written, and it is reviewed again when the cleaning steps are done. The line is edited once the folder is gone from `dev`.

**645 (2026-12-26) Where the explanation of a column made by a step is written (question 105, part 1).** Her answer: A, on the step that makes it.

**646 (2026-12-26) The texts written in the two removed name keys (question 105, follows 603).** Her answer: A, remove the keys, but first move the informative texts into the new explanations.

**647 (2026-12-26) Sessions saved earlier (question 105, part 2).** Her answer: old sessions do not matter, the app is still in development: they are just removed, and what must work is that the new recipes can be uploaded and new sessions made. READING, flagged: no exception for the two keys inside old sessions (option B); old-format sessions are removed under the standing permit (D-1499).

**648 (2026-12-26) The new right panel of the Audit mode (question 110).** Her answer: A, merge it with the three corrections: the first box is named like the others ("T1: <table>"); the separate top box of row conditions goes and its warning stands at the tier of the step; the old words about T3 adjustments become "No audit step yet".

**649 (2026-12-26) When only an explanation or a step heading changes (question 105, part 3; also 635).** Her answer: A, nothing is calculated again at once and the new sentence is shown as soon as the recipe is loaded. Before an export a rebuild is needed, and the user then has time to verify again. READING, flagged: after that rebuild the export does not run straight on; the app says what changed, the user looks, and then starts the export. This replaces the coordinator's reading of 635 that the app rebuilds inside the export with only a short message.

**650 (2026-12-26) Names of the samples a removal takes away (question 113, part 1).** Her answer: the names appear in the audit steps (so that they can be verified), in the report and in the audit log, but not in the figure, so that the figure can be exported ready for publication. READING, flagged: A with the names added to the report; the exported picture holds none of these lines (as item 533); the line under the figure on screen gives numbers only; in the report the names stand with the audit steps; the exported files keep them.

**651 (2026-12-26) A hint when removed lines had no value in the column (question 113, part 2).** Her answer: A, while trying, the app says how many removed lines had no value and how to keep them.

**652 (2026-12-26) Samples that stay but lose some lines (question 113, part 3).** Her answer: A, one line with their number each time.

**653 (2026-12-26) The word for what is counted, again (follows 643).** Her reminder: the app's word for what is counted must be general, for all kinds of data. READING, flagged: every text the app itself writes uses the recipe's `entity` word or "entities", never "sample", also in the new removal notes (650 to 652), the audit log and the report; a test watches it.

**654 (2026-12-26) The entity word in the recipe guide (follows 643 and 653).** Her remark: what the entities are can be said in the recipe guide, for example "entities = samples". READING, flagged: the guide says it in a line; the word the app itself writes still comes from the recipe's `entity` section (643), since the app does not read the word from the guide.

**655 (2026-12-26) Long titles and captions that are cut (question 103).** Her answer: A, the app breaks a title, subtitle or caption that is too long into more lines, for every recipe.

**656 (2026-12-26) The figshare figure that counts each test several times (question 104).** Her answer: B, each test is counted once. She adds that this means the figure or the recipe is still not correct: the data science viewpoint helps, and a solution is proposed for a figure that stays correct. READING, flagged: correct also after any removal, not only as first opened; the proposal comes to her before anything is built.

**657 (2026-12-26) Figures that take minutes at their size limit (question 106, part 1).** Her answer: A for now, so that the effects are seen and can be acted on. She asks for a sign of progress while a large figure is drawn (the opening of HOME has a progress bar), with words such as that large data can take time, so that the user sees the app is still working. READING, flagged: one drawing cannot give a true percentage, so it is a moving sign, a sentence and the time passed; it is checked that it keeps moving while the app is busy; the limits are looked at again later.

**658 (2026-12-26) Large files in TEST_LAB (question 106, part 2).** Her answer: A, a data file above the limit is refused everywhere, TEST_LAB too; the warning about the total of many files stays.

**659 (2026-12-26) The limit of lines of a step (question 106, addition).** Her answer: A, keep it, and make sure it is clear and written as a known limit; it is revised if more is really needed. READING, flagged: written in the current limits page and the deployment guide with how to raise it, and said in the refusal; the same limit for parquet files.

**660 (2026-12-26) Steps that change a column without a word (question 111).** Her answer: A, both cases are refused, and it is important that BLUEPRINT explains it and lets the recipe maker change it there. READING, flagged: BLUEPRINT names the step, says in plain words what is wrong and what to write, and the step can be corrected in BLUEPRINT.

**661 (2026-12-26) How rules and decisions are kept (clean-up of the decision records).** Her wish: only the current rules and decisions in the live work, clear and maintained; history recoverable when needed but never read by the agents as part of current work; rules and their decisions understandable by a person. She agrees to three layers: (1) rules, each with the problem it prevents and its decision number, no history; (2) the decisions in force, one plain sentence each; (3) history (replaced decisions, her words, sources, old ADR text), read only on a question about the past. Her addition on layer 2: decisions that apply everywhere are kept apart from those of one topic, so that the big picture is seen first, then the details. Still open: where the history lives.

**662 (2026-12-26) Where the history of rules and decisions lives (follows 661).** Her answer: in git history and also in one file, which agents are refused to read unless she authorizes it. READING, flagged: one history file, or folder, in the repository; the tool settings ask her before an agent reads it; before it is relied on, it is tested that reading and searching are really stopped, and what is not stopped is written down; the exact settings lines come to her for a yes.

**663 (2026-12-26) A sample of the new form of the decision records (follows 661, 662).** Her answer: yes, one topic is prepared in the new form first, with the general decisions above it, so that she sees that she understands it before everything is converted.

**664 (2026-12-26) Testing the block of the history file (question 118).** Her answer: A, small separate test sessions of Claude Code may be started, in an empty folder with invented text.

**665 (2026-12-26) The same session open in two tabs (question 119).** Her answer: A, the second tab does not save over a newer state: it says so, offers to load the newest state, and keeps the condition and reason just written on the screen.

**666 (2026-12-26) Open questions that follow from earlier answers (101, 102 parts 1 and 3, 108).** Her answer: confirmed; she tests when the app is done. 101: the trial with fewer rules only after the rules are cleaned, then measured (627). 102.1: a column tied to a look that no part of the figure can show is refused (575, 576). 102.3: a weight in a density, violin or box figure is refused for now (575); a correct calculation later if needed. 108: default plot settings and a plot's own settings are added together, as built (453). 107 and 115 are asked again in more detail.

**667 (2026-12-26) The recipe buttons and the comments (question 107).** Her answer: a session must keep the recipe's comments and they must be visible: the comments are important. Buttons: HOME yes; BLUEPRINT yes if they can be tied to what is being built, as a preview of the overview (they are meant first for HOME, to understand what the recipe does and to place correct audit steps); GALLERY and TEST_LAB do not need them. READING, flagged: the comment lines of the recipe files are kept too, not only the `comment` and `why` entries; the numbers and checks of the recipe stay as they are.

**668 (2026-12-26) Previews and the check of a recipe in BLUEPRINT (question 115).** Her answer: BLUEPRINT needs a preview of figures and tables, since a recipe cannot be built without seeing what it does; it must be possible to test that HOME can read it; and at the end a complete run shows that everything works. READING, flagged: the complete run uses HOME's own code and builds every table and draws every figure, before the export; it names what fails and does not forbid the export.

**669 (2026-12-26) No export of a recipe that fails in HOME (follows 668).** Her answer: there is no need to export a recipe that fails in HOME, since it will not work there. The test is there so that the exported recipe works in HOME; if it does not, the maker fixes the recipe and therefore must be told why and where it fails. The coordinator's list of previews and checks covers what she means. READING, flagged: this replaces "names what fails and still lets you export" of 668: any table or figure that fails in the complete run stops the export, with the place and the reason; building and saving in BLUEPRINT are never stopped; how HOME treats a recipe it already has is not changed.

**670 (2026-12-26) Example data for every table (follows 669).** Her answer: B, no export until every table has at least example data. Example data is needed anyway: the recipe is tested to see where unusual audit steps can give wrong science, so that a good guide can be written. This becomes part of the procedure for writing a recipe's guide, so that the user is told the limits of the recipe. READING, flagged: the procedure (try removals and odd conditions on the example data, check the figures, write what goes wrong under "Do not do") is written where recipe makers find it (follows 630).

**671 (2026-12-26) The figshare figures show shares; a template and a testing procedure for recipe guides (question 120, part 1; follows 670).** Her answer: B, shares with the number behind them; the recipe gets its guide, with its limits and "do not do". She asks for a template of a recipe guide (what must be in it and what not: the goal of the recipe, its description, the example data, do and do not) and a procedure to test a recipe so that a good guide can be written: making data, trying what a user can do wrong in the audit that would break the science, then filling the template. A small study of what belongs in it, from the data science and from the user's point of view. READING, flagged: the study comes to her before anything becomes a rule; it starts from the guides and the guide format that exist.

**672 (2026-12-26) Plasmid replicons in the figshare figures (question 120, part 2; changes D-1327).** Her answer: A, they leave the figures of resistance families and classes; they may need their own processing and figure, since a replicon means something, for example how easily resistance genes on it can move between bacteria. She asks to check how this is usually done. READING, flagged: a literature check comes to her before a replicon figure is built, including what replicon data can and cannot show.

**673 (2026-12-26) The two kinds of test result (question 120, part 3).** Her answer: A, two panels, never added together. What the code "iq" means was not answered. READING, flagged: the figure keeps "cut-off coded iq" until it is confirmed from a source.

**674 (2026-12-26) "Not interpretable" results (question 120, part 4), and what the figshare recipe is for.** Her answer: A, they stay visible. She does not know what "iq" means: the figshare data are only an example she took to test whether the app can use a large dataset.

**675 (2026-12-26) A list of colours that names a category not in the data (question 102, part 2).** Her answer: B, the figure is drawn and the note names the category; the app cannot refuse. Her addition: colours should not be fixed by category name in a recipe (good practice), unless the recipe is meant to single out particular categories of the results. READING, flagged: written in the good-practice page for recipe makers and in the guide template; nothing is refused.

**676 (2026-12-26) Palettes and colours (question 102, part 4).** Her answer: BLUEPRINT offers the palettes as a list. A fallback has to be evaluated, together with a good practice for recipe makers: a maker who expects more categories chooses a palette with enough colours, and recipes take their colours automatically from the categories found, not fixed by name ("blue = pig" fails when there is no pig). READING, flagged: the fallback for too few colours is evaluated and proposed to her; until then the figure stays as built (grey with a warning).

**677 (2026-12-26) Colours tied to category names (question 102, part 4).** Her answer, an addition to 676: a colour is tied to a category name only when that has a defined purpose and is absolutely necessary. The rest of item 676 as understood is confirmed.

**678 (2026-12-26) The guide in BLUEPRINT goes out of date (question 112).** Her answer: A, a button "Read the guide again". A good way of working with the guide is still needed; how the guide will work is not settled and is hard to judge without trying it herself. READING, flagged: the button is built; the way of working with the guide is provisional until she has tried it in the app.

**679 (2026-12-26) Where "Start a new session" stands (question 116).** Her answer: A, the button is also in the Session panel while a session is open.

**680 (2026-12-26) A figure whose table has no row (question 117).** Her answer: A, the sentence that there is nothing to draw stands at every figure with no row, the empty axes stay. READING, flagged: whether an exported figure carries the sentence too was not answered; asked separately.

**681 (2026-12-26) The exported figure with no row (question 117, second part).** Her answer: yes, the exported figure and the report carry the sentence too. READING, flagged: with the step that removed every row, where an audit step did it.

**682 (2026-12-26) A figure for plasmid replicons (question 121, part 1).** Her answer: B, no figure of their own; the replicons stay in the gene table, visible and exported.

**683 (2026-12-26) The results marked "iq" in the figshare figure (question 121, part 2).** Her answer: B, the figure shows only the results with a clinical cut-off; the "iq" results stay in the table, and the guide says why. It replaces the two panels of item 673. READING, flagged: the figure itself says that it shows only the results with a clinical cut-off, and the export keeps all results.

**684 (2026-12-26) Cleaning the task list.** Her order: the coordinator cleans the tasks that are outdated, duplicates, already done, or changed by later decisions. The rest is reviewed again after the current builds, to see whether it is still needed: the number still current or unsure seems large, and she suspects that more are changed, because much has changed and much is built or being built. READING, flagged: a changed task is rewritten to what was decided later, not dropped, while work remains in it.

**685 (2026-12-26) How many agents at once (question 126).** Her answer: no fixed limit. The coordinator adjusts the number to the load and the resources of the computer, which must not crash; it knows best what works. Earlier numbers came from measurements or rules of thumb. READING, flagged: the fixed numbers are no longer a rule; the line of CLAUDE.md changes only after her yes on its wording.

**686 (2026-12-26) The screen "Find a search pattern" (question 129).** Her answer: A, it is merged, and the original and new ids are kept in a separate file. It would be good that the user can work in several steps and not only one, if possible. Also from her answer before: ids link to work outside the app, so the choice stays with the user and the app only proposes; a pattern is sometimes removed and sometimes kept; more than one example may be needed, depending on how alike the ids are. READING, flagged: the screen offers a file with the original and new ids; several steps and a remove mode come later as a design she sees before it is built. Whether the proposed recipe step also keeps the original id in its table is asked separately.

**687 (2026-12-26) The search pattern screen and recipe steps.** Her answer: TEST_LAB does not change a recipe; recipes assume ids that are correct and can be combined. Ids are corrected for a dataset when they are messy and not standard, as TEST_LAB did before; a trivial case such as removing ".fasta" is the only exception thought of. This confirms D-1175. READING, flagged: the screen offers no recipe step; its pattern corrects ids in copies of the files, with the table of original and new ids. The recipe step in the built screen came from a provisional reading under D-1889 and goes against D-1175.

**688 (2026-12-26) A saved id rule.** Her answer: 1, a rule for correcting ids can be saved and used again on new files in TEST_LAB; saving is optional, and it is kept reusable in case it is needed and wanted. TEST_LAB must still produce the cleaned datasets. Using a saved rule automatically when data are loaded in HOME is an idea to look at later, not decided. READING, flagged: the screen is merged only when its pattern corrects the ids in copies of the files; the saved rule comes as a later step, and it stops and says so when an id does not match or two ids would become the same.

**689 (2026-12-26) More categories than the palette has colours (question 127, part 1).** Her answer: A, the figure is drawn with grey and the sentence beside it names the grey categories. Remarks and captions exist now; as long as the text goes with the report, a user who passes on only the picture is not the app's responsibility.

**690 (2026-12-26) The same category changes colour (question 127, part 2).** Her answer: B, the audited figure keeps the colours of the original; it also asks less of the recipe maker. READING, flagged: the app does it itself for every category still there, no name is written in the recipe, and the legend shows only the categories present. This adds to D-1304: the recipe still chooses the palette.

**691 (2026-12-26) The guard of the coordinator (question 128).** Her answer: C, the guard stays as it is and where the coordinator's usage goes is measured first. The purpose of the guard: the coordinator should not do what a lower agent would do with equal quality at lower cost; it is not to block the coordinator as such (the earlier problem was a Fable coordinator doing the work itself). The coordinator has done a great job since these rules, and Opus has worked well so far; she will use Fable when that level of detail is needed again. Reading long reports can be needed to send the right agents to the right tasks, so it depends on the case. READING, flagged: the patch of version B is not applied; this replaces item 585 (B) until the measurement is seen.

**692 (2026-12-26) Where "Do not do" stands in a recipe guide (question 122, part 1).** Her answer: A, right after the question the recipe answers.

**693 (2026-12-26) The length of a recipe guide (question 122, part 2).** Her answer: a guide has two layers. 1. A quick guide of at most 600 words, with "Do not do", that points to the details for whoever wonders. 2. The details, the scientific part. READING, flagged: the quick guide keeps the order of item 692 (the question, then "Do not do"), and the details have no word limit.

**694 (2026-12-26) What was tried, and the quick guide (question 122, part 3).** Her answer: what was tried goes in the details, if necessary. The quick guide holds do and do not do for the cases of use the recipe was meant for (for example removing samples, simple uses), warns that other use can go wrong, and refers to the details if there are any. The short guide should be enough for the user: who does something the quick guide does not mention, with no details given, may get misleading results and must verify them.

**695 (2026-12-26) When the app refuses (question 124, part 2).** Her answer: A, with "what it can see". There are two different kinds of wrong. The app must prevent doing something wrong against what the recipe says it does. It cannot prevent what is wrong in the science: that is the user's responsibility. READING, flagged, the new sentence: "A risky choice needs your written reason. The app refuses what is broken, and what it can see would make a figure or table differ from what the recipe says. Whether the science is right is the user's responsibility." It replaces the old sentence of D-0015.

**696 (2026-12-26) A recipe exported from BLUEPRINT without its data (question 124, part 3).** Her answer: A, both decisions hold: the recipe must have been run completely with example data, and the maker may leave the data out of the exported folder; the guide then says so.

**697 (2026-12-26) The line "upload the recipe again" in the export (question 124, part 4).** Her answer: A, the line goes. A user needs a setup that can import a bundle, and nothing prevents installing the app on their own computer. READING, flagged: no replacement line is added; the recipe stays in the export.

**698 (2026-12-26) A check at import (question 124, part 5).** Her answer: A with the sentence: "Import refuses what is broken or would differ from the recipe; anything else it finds is only shown, and no confirmation is asked." The old decision D-1272 goes to the history.

**699 (2026-12-26) Large figures (question 125).** Her answer: A, the sign while a figure is drawn is enough for now; a large figure can take minutes and others wait.

**700 (2026-12-26) Where the history of decisions is kept (question 123).** Her answer: A, a git branch of its own, "rules-history", and the branch is protected so that it is not deleted when merged branches are cleaned up. READING, flagged: A includes the line in .claude/settings.json that makes Claude ask before a git command that names the branch; it is added only when the branch is created, with her yes on the line then.

**701 (2026-12-27) Example names in tests (coordinator question 156).** Her answer: use names such as Ola Nordmann or Jane Doe. READING, flagged: example people in tests and documents have obviously invented names like these; the example name the question was about is replaced, also in the commits that are not public yet, before merge 15 is pushed.

**702 (2026-12-31) The guide of the figshare recipe and a filter on one kind of test result (coordinator question 207).** Her answer: A, the guide moves this use from "Do" to "Do not do", with the reason. The app cannot prevent every wrong use; the guide says what not to do. READING, flagged: also the two rows under "Do not do" that send the user to the same filter for a kind of result are corrected, and the guide says that removing any kind of result changes what every share means; keeping one antibiotic stays under "Do"; the recipe itself is not changed.

**703 (2026-12-31) Two places where the demo recipe's guide says samples are kept when they are lost (coordinator question 209).** Her answer: A, correct the guide. She adds what a guide is for: it tells how to use the recipe, where filters and changes can be made without giving a wrong result, and what gives a wrong result is under "Do not do"; for example, a sample of poor quality may have to be removed, so the user must know the right place and be able to judge whether the result is right or wrong. READING, flagged: this holds for every recipe guide; a use written under "Do" has been run and gives a right figure, and the guide says how the user can see that it did (for example which sample counts change and which stay); the recipe is not changed.

**704 (2026-12-31) A range written the wrong way round in a recipe (coordinator question 191).** Her answer: A, the recipe check refuses a recipe whose step has a range with the larger value first, and names the step. READING, flagged: the refusal holds for numbers, dates and times alike; nothing is turned round in a recipe.

**705 (2026-12-31) The same reversed range typed in HOME (coordinator question 190).** Her answer: B, it stays as built, with no extra line. Her general rule with it: the app must do what is asked and warns where it can about an error or poor practice, but it cannot warn about every odd thing a user or a recipe maker may do; they are responsible for checking their own work. READING, flagged: the rule guides which warnings are worth building; it does not change the refusal of 704 (an error in a recipe is named) and does not allow a result to differ without any trace (the audit step records the range that was used).

**705, addition (2026-12-31).** Her remark: too much code is written to stop users and recipe makers from doing foolish things; all these preventions are reviewed at the app refactoring (noted in the renewal notes). The app does what is asked; warnings only where they cost little. The recipe guides state the user's responsibilities and which steps or unauthorised uses make a recipe's result wrong. READING, flagged: nothing existing is removed now; the guide part holds for the current guides too (follows 703).

**706 (2026-12-31) Very large whole numbers give a wrong result without a message (coordinator question 212).** Her answer: A, study first how the app could stop such a step, then she decides what to do from the results of the study. READING, flagged: nothing is built before that decision; the study says how much code and how much waiting a check costs, for formulas and for sums.

**707 (2026-12-31) Results and metadata uploaded together with no id in common (coordinator question 183, part 1).** Her answer: B, the upload is refused, with a line saying that no id agrees. READING, flagged: the same rule as for metadata uploaded alone (497); it applies only when not one id agrees.

**708 (2026-12-31) Results and metadata uploaded together where only some ids agree (coordinator question 183, part 2).** Her answer: B, a simple warning at the upload, before anything is built, that shows how many ids do not match and encourages the user to reconcile them, by hand or in TEST_LAB. READING, flagged: the user goes on or stops; it reuses the check behind the red block that HOME already shows when a recipe opens; both directions are counted (only in the metadata, only in the results); TEST_LAB is named only where the setup offers it.

**709 (2026-12-31) A stray quote mark that joins lines into one cell (coordinator question 188, part 1).** Her answer: A, a file with a cell that runs over several lines is refused. Knowing that her users may write many comments, she wants them told why it is refused and asked to fix the file. READING, flagged: at the upload and when a recipe opens; the message names the line and the quote mark and says how to fix it; this holds also for a comment that really has two lines.

**710 (2026-12-31) A column name written twice in one data file (coordinator question 188, part 2).** Her answer: C, any file with a repeated column name is refused: such a file is not correct. READING, flagged: data tables and metadata alike, at the upload and when a recipe opens; the message names the repeated column and asks the user to fix the file.

**711 (2026-12-31) The header line repeated in the middle of a data file (coordinator question 188, part 3).** Her answer: A, the file is refused and the line is named. Her remark with it: there is again a question of responsibility, whether the app should prevent everything that can go wrong. READING, flagged: the remark does not change this answer; it is a question for the next parts of 188 and for the refactoring (noted in the renewal notes).

**712 (2026-12-31) Impossible values such as -999 or a percentage of 250 (coordinator question 188, part 4).** Her answer: C, nothing in the app now; the guide for recipe makers says to think of such codes. Later there may be help of this kind for the recipe maker, in TEST_LAB or BLUEPRINT (not decided). Her reason: the app is for reusing a recipe on data produced the same way, for example by a pipeline, so little variation in format is expected, and the recipe maker has to think about how the results are written.

**713 (2026-12-31) The word nan in a column of decimal numbers (coordinator question 188, part 5).** Her answer: A, the app says which rows were not drawn and why, in the remarks beside the figure, not inside the figure. READING, flagged: the same place as the sentence about rows that are not drawn (550); the exported picture stays clean (650); it is first checked whether the existing sentence already covers this case, so that little or no code is added.

**714 (2026-12-31) The number of steps when labels move apart (coordinator question 171, part 1).** Her answer: C, no limit and no warning; it is written as a known limit.

**715 (2026-12-31) Many labels in a figure whose labels move apart (coordinator question 171, part 2).** Her answer: D, no limit; the recipe guide says what can happen with much data or many labels. Her general rule with it: a recipe and its guide have an intended use, and it must be clear. Small and large data are different problems that the recipe maker accounts for: the figures are designed to stay readable at the intended size, or the guide states where the recipe will likely not work. The app cannot account for every particular case of a figure. READING, flagged: written in the template and procedure for recipe guides and in the known limits; nothing is built in the app.

**716 (2026-12-31) Label positions in the exported picture (coordinator question 171, part 3).** Her answer: A, the labels are placed the same way at every resolution. With it: the intended use of a recipe, the size of the data included, must be clear for this version of the app too (follows 715). She also asks whether the app should show a preview of a figure as it will be exported; asked separately.

**717 (2026-12-31) A preview of a figure as it will be exported (her own question, follows 716).** Her answer: B, study it first (what it costs, where the button goes, whether BLUEPRINT needs it too), then decide. READING, flagged: nothing is built before that decision.

**718 (2026-12-31) The version of the label package in the export (coordinator question 171, part 4).** Her answer: A, its version is written in the export, as for the other plot packages.

**719 (2026-12-31) A .tsv file without tabs in BLUEPRINT (coordinator question 195).** Her answer: C, BLUEPRINT refuses it, as HOME does; only tabs separate columns. READING, flagged: refused only when the read gives one column and its name holds commas or semicolons; a file with really one column is accepted. This changes, for this one case, the earlier answer that the content is not checked (284.3).

**720 (2026-12-31) A polygon with a corner that has no value (coordinator question 202).** Her answer: A, the figure is refused and the rows are named, as for the other false shapes (D-1859). READING, flagged: also when a corner cannot be placed (0 on a log axis), and the button that prepares a step removing those rows is not offered for polygons.

**721 (2026-12-31) What na_rm: true keeps silent (coordinator question 201).** Her answer: A, it silences only missing values and rows outside the limits; everything else is reported. With it: good practice is that the recipe guide states why missing values are left out. READING, flagged: written in the template and good practice for recipe guides; the app does not check that the reason is there.

**722 (2026-12-31) A figure coloured by a column that is completely empty (coordinator question 213).** Her answer: A, the remarks say that the column used for the colour has no value in any row. She adds that this is also a case for the recipe maker to think of and report in the guide, according to the intended use of the recipe.

**723 (2026-12-31) Anonymise and a real id that stands elsewhere in the file (coordinator question 197).** Her answer: A, no search; a clear statement that the user has to verify every anonymised file before sharing it, and a known limit saying that when other columns, such as notes or comments, hold ids, the anonymisation cannot be taken to be complete. The user can take such columns out. READING, flagged: the sentence on the screen and in the readme of the zip is made firmer and names the way to remove a column (mark it as personal); nothing else is built.

**724 (2026-12-31) The number of rows a step removes, on its card (coordinator question 214).** Her answer: A, one short line on the card of the step with the number of rows removed. READING, flagged: the count inside the exported picture of the older decision D-0026 stays replaced by the later answers that keep the picture clean (533, 650); this was told to her with the question.

**725 (2026-12-31) The warning about ids that are not in the metadata, in BLUEPRINT (coordinator question 215).** Her answer: A, BLUEPRINT's Validate shows the same sentence when the example data holds such ids. It only informs.

**726 (2026-12-31) The wait after Continue on example data (coordinator question 203).** Her answer: A, the app shows at once that it is opening and takes the question away; if the data are then refused, the line gives way to the refusal.

**727 (2026-12-31) The order of the boxes in the audit panel (coordinator question 210).** Her answer: A, the box of a table joined in from the side stands before the first table that reads it, with a line that says where it goes. She adds that the long blue heading of the panel is unclear; asked separately.

**728 (2026-12-31) The heading of the audit panel (her own question, follows 727).** Her answer: A, two short lines: "Steps that lead to what is shown", then the name of the table shown; the internal name of the collection goes. READING, flagged: words as proposed; the counts on each box stay.

**729 (2026-12-31) The heading of the filter panel (her own question, follows 728).** Her answer: B, the heading says "Applies to: <place>", and in Audit mode it adds that this is not the table shown when the chosen places differ from it. She asks for a good process for the audit, so that steps and filters are not added in the wrong place: a review from the user's point of view of how it works, so that it is clear on what and where a filter or step is added; if this is confusing there will be problems. READING, flagged: the review only recommends; she decides what changes.

**730 (2026-12-31) Where the new step goes while it is tried (coordinator question 211, the second idea).** Her answer: A, the title of the box says that the new step goes there. She adds that it must be clear anyway where and on what a step applies, and that the user must be able to view the tables and figures it applies to: manual verification of what happens is very important. READING, flagged: added to the user-viewpoint review of the audit workflow (729).

**731 (2026-12-31) Telling recipe steps from your own in the audit panel (coordinator question 211, the first idea).** Her answer: A, a narrow bar on the left of each step: one colour for the recipe, one for the user's audit steps; the colours already in use.

**732 (2026-12-31) Less text in the box about removed samples (coordinator question 211, the third idea).** Her answer: E, one line per figure, with the figure name as a link to the figure, how many samples are no longer counted and how many have lines removed, and the ids behind a fold; the sentence about removed lines said once. Her aim: users want a simple, effective and not confusing way to check that the change is at the correct place; the other text is there if they need to check something. She also wants the view of a user on this before it is settled, and sees a picture before it is merged. READING, flagged: the yellow warning box below is not decided here.

**733 (2026-12-31) The warning box about removed rows still counted (from the user-viewpoint review of 732).** Her answer: A, and follow the recommendations of that review: the warning stands on the figure's own line in the one table, and the figures the app cannot judge become one folded line. READING, flagged: the review's other recommendations are taken too: a line that says in words what was kept and what was removed; the box heading says the count before and after and how many figures to check; column words 'Samples gone' and 'Samples with fewer lines'; 'where to remove them too' folded; while a step is tried the count stands first, so that it is seen in a small window. The words must be true for every kind of condition, which has not been checked. She sees a picture before it is merged.

**734 (2026-12-31) 'Show' or 'Try' on a figure that is folded (coordinator question 204).** Her answer: A, both open the figure. READING, flagged: the same for the figure links of the box about removed samples (732, 733).

**735 (2026-12-31) The file of colour palettes is missing (coordinator question 200).** Her answer: A, keep as it is: the warning at start, and the warning of the plot itself under each figure affected.

**Note (2026-12-31) Old tasks.** She asks that the old lines of the task file are sorted by an agent and reviewed, and that no old task is built before it has been reviewed. The sorting only recommends; she reviews it.

**736 (2026-12-31) Short paths written in the deployment file (coordinator questions 198 and 199).** Her answer: A, no code change; the documentation says to write full paths for the style sheet, logo, tab icon and pipeline data file. READING, flagged: question 199 is thereby closed with 'keep as it is'.

**737 (2026-12-31) The script that picks browser tests (coordinator question 206).** Her answer: B, stop here until the release: the basic set before a merge and the whole list after it, as now.

**738 (2026-12-31) The five questions and the BLUEPRINT helper (coordinator question 208).** Her answer: A, the helper asks them. It also says clearly to the user what was done and what was not done, and recommends testing the recipe.

**Note (2026-12-31) The complete sort of the task file.** She asks for a complete sort: done lines are removed; the unsure ones are found out; old tasks and many of those that can wait are probably outdated because there are better solutions now; contradictions between old tasks, new tasks and how the app works now must be found, so that what is outdated is identified. READING, flagged: a line counts as done only with proof; outdated and replaced lines are shown to her before they are removed. Question 739 (what belongs to the release) is not answered yet.

**739 (2026-12-31) What belongs to the next release.** Her answer: A. Different engines and the splitting and simplifying of the code belong to the app refactoring. The next release is BLUEPRINT, TEST_LAB and some improvements of HOME and the audit, with security, a clean repository and documentation. READING, flagged: this replaces in part the decision of 2 December (six things before a first release).

**Note (2026-12-31) Scope and order of the release.** BLUEPRINT saved sessions and the recipe helper are in this version, since they are planned to help build recipes. Install and release wait until she judges the app good enough. Security is fixed as soon as possible. A clean repository and documentation as much as possible, following the development of the app.

**740 (2026-12-31) What the app and the delivered recipes promise (her rule).** The recipes delivered as demonstration must do what they say. The app does what the recipe says. When the user changes data (audit), the guides state where a recipe then gives a false result, under 'Do not do' and in the limits, clearly. A fault caused by the user's own removal goes in the guide as 'Do not do'. When something is wrong, either the recipe is wrong and is corrected, or a step of the user causes it and it is added to the guide. READINGS, flagged: (a) no new on-screen or export warning is built for removals that do not reach every figure (the open question on HOME's line under the figure is closed by the guide); warnings already built stay; (b) where the app itself changes a value without the recipe asking for it (a very small number read as 0, a file with mixed line endings read wrongly) it is an app fault and is corrected by refusing with a message.

**741 (2026-12-31) 'Do not do' of the guide at the moment of a change (her own question).** Her answer: B for now: while a step is tried, the app shows the 'Do not do' section of the recipe's guide, folded; a recipe without a guide says so. A way for the app to recognise the step is for the app refactoring, after a study.

**742 (2026-12-31) The small helper table joined onto the results (coordinator question 178).** Her answer: B, the recipe is corrected (the joins with such a list state that each key appears once) and the guide states what an empty list gives. No new app warning and no new word in the recipe format. READING, flagged: applies to the delivered recipes that have such a list.

**743 (2026-12-31) Own data first, own metadata later (coordinator question 174.2).** Her answer (none of the offered options): a user who uploads own data should upload own metadata; the example stays an example and is not used when a user analyses own data. READING, flagged: the app never shows a result made of the user's data together with the example metadata; the metadata of the user is asked for before there is a figure. Whether the same holds for the other example data tables is asked next.

**744 (2026-12-31) Example data tables beside own data.** Her answer: A, everything a user analyses must be their own. A user may find the example files, for example the lookup tables, and use them, but must upload them, so that they know they chose the right one. Trying other data with different metadata makes no sense. READING, flagged: with own data there is a figure only when every table and the metadata of the recipe were uploaded by the user; no table is filled from the example without their action; the untouched example on its own stays as today.

**745 (2026-12-31) Audit log and a step that was not saved (coordinator question 177).** Her answer: C, and the switch-off case goes in the known limits. When the save of the session fails, the step is not added and the log says it was not added (a new line, no old line is changed). The case where the app stops between the log line and the save is not built; it is written as a known limit.

**746 (2026-12-31) Settings in TEST_LAB when a new file is uploaded (coordinator question 182.1).** Her answer: D, now. Every new upload in Dummy data and Anonymise starts with empty settings; to reuse settings the user uploads the settings file saved from an earlier run (dummy_data.yaml, or the Anonymise file). No TEST_LAB session. READING, flagged: in this release; the screen says which choices of the file do not fit the new data; the id map is not part of the settings file and is added by the user each time.

**747 (2027-01-01) Run while a new file is uploading (coordinator question 182.2).** Her answer: B. In TEST_LAB, Dummy data and Anonymise, Run cannot be pressed during an upload, and a line says why.

**748 (2027-01-01) Data uploaded after metadata with no matching id (coordinator question 170.1).** Her answer: B, the data are refused, with a line saying that no id agrees: the same rule as for metadata alone and for a joint upload (707). When only some ids match, the warning stands.

**749 (2027-01-01) NaN in a ResFinder hit (coordinator question 169).** Her answer: a NaN means there is no hit. READING, flagged: the recipe stays as built (such a value does not count as a hit and the sample stays visible); the demo guide says in one sentence that NaN means no hit. This agrees with item 420.

**750 (2027-01-01) Colours close to the grey of a missing value (coordinator question 180).** Her answer: B. The colour close to the grey is changed in the app's own two palettes and in the demo figure of plasmid counts by country; for the other palettes the user documentation says it. No warning beside figures is built.

**751 (2027-01-01) Cells that mean no value (coordinator question 173.1).** Her answer: the recipe chooses per source file what such cells mean, and the guide must record how missing values are handled. READING, flagged: every delivered recipe's guide says, for each file, which texts count as no value (blank cells, two quote marks, cells of only spaces included); no warning and no new code.

**752 (2027-01-01) Blank group names and the exported report (coordinator question 173.2).** Her answer: B. The report gets no new warning; a recipe that keeps empty cells as empty text says in its guide that a blank group means an empty cell. Her reason: it is a matter of the recipe, not of the app.

**753 (2027-01-01) Error lines after a change of recipe (coordinator question 161).** Her answer: D, her own proposal: the error lines and alerts are cleared when the recipe is changed. READING, flagged (the condition she accepted with it): a fault that still applies is raised again when the user returns to that recipe, and a test checks it; the export report holds only the open recipe's lines.

**754 (2027-01-01) Advice on lost decimals when a column may be a year (coordinator question 168.1).** Her answer: B, the advice in BLUEPRINT also appears for the pair whole number then text, and says that it is fine for years.

**755 (2027-01-01) Counting the values changed by such a step (coordinator question 168.2).** Her answer: A, no count; the advice in BLUEPRINT is enough.

**756 (2027-01-01) A recipe that loses a fixed row order (coordinator question 168.3).** Her answer: C. The guide for recipe makers says to sort again before any step that picks by position; no advice in BLUEPRINT and no other code.

**757 (2027-01-01) The name of the log of repeated lines (coordinator question 168.4).** Her answer: B, a clearer name. READING, flagged: for example data_warnings.yaml; older exports keep the old name.

**758 (2027-01-01) Removing one isolate in the cgMLST recipe (coordinator question 176).** Her answer: D. The demo recipe keeps the two steps and its guide explains them, as an example of such a case. Her remark: real data would come with the allele typing results, from which a list of isolates can be made, so a real recipe would not have the problem. READING, flagged: nothing is built now; that a real recipe with an isolate table still needs the app to follow a table joined twice was told to her.

**759 (2027-01-01) Names of removed samples per figure in the report (coordinator question 172.1).** Her answer: A, the report keeps the names for each step only; removals that make a sample leave a figure in a way that can mislead belong in the guide of the recipe as Do not do.

**760 (2027-01-01) A long list of removed names in the right panel (coordinator question 172.2).** Her answer: A, every name is shown, in a list that can be folded (it already opens on a click). She does not expect long lists in her use. With it, an important point for the refactoring: the purpose of the guide, of the app and of each recipe has to be made clear, and the "Do not do" entries adjusted to it (noted in the renewal goals).

**761 (2027-01-01) A figure with many rows at a fixed height (coordinator question 163.1).** Her answer: A, the app makes a figure taller when it has many rows, up to a limit. The size of an exported figure stays the one chosen at export.

**762 (2027-01-01) The demo figure of predicted MDR by country in a narrow window (coordinator question 163.2).** Her answer: A, the legend goes under the figure and the text under the bars is a little smaller. Only the demo recipe changes.

**763 (2027-01-01) The legend that repeats the axis in the cgMLST demo (coordinator question 160).** Her answer: B, the legend is removed, and everything a reader needs is given in the caption, or in a remark when necessary. READING, flagged: figure "isolates per category of missing alleles" only; the other two legends stay; the caption and remarks are checked to say what the colours and the empty "missing" place mean.

**764 (2027-01-01) The message when the app cannot write (coordinator question 162).** Her answer: B, the full address of the folder, as now. Her reason: a user can free space or pass it to the administrator. With it: every such message states the cause (no space, no permission), which is checked.

**765 (2027-01-01) The original figure in an export (coordinator question 164).** Her answer: discard it; the old decision is no longer current. This replaces D-0147 as far as the export is concerned: the export does not show the original figure beside the changed one. READING, flagged: Compare in the app stays, and the export keeps what it holds today.

**766 (2027-01-01) Original tables and figures in an export (changes 765).** Her own proposal: the export always holds the audited tables and figures; the original ones are optional, off by default, and built in this release. They go into separate original and audited folders, so that there is no confusion about which is which. This replaces 765. READING, flagged: with no audit step the result is written as today; the session folder of the export (input data, recipe, steps) is always there.


**767 (2027-01-01) Setups without the Session panel after a change of recipe (coordinator question 165).** Her answer: B. In those setups a new session starts by itself and the old one is deleted. The known limits say clearly that such a setup must not share its folders with a setup that can audit, because audit steps there would be deleted. The delivered examples use separate folders, so that both can be worked with; if that is not possible, a solution is to be found.

**768 (2027-01-01) Guard for the deletion of old sessions (refines 767).** Her answer: yes. A setup without the Session panel deletes only sessions that hold no audit steps.

**769 (2027-01-01) A join of every line with every line (coordinator question 166).** Her answer: B, it is allowed, with a warning and no size limit, because systems differ in memory. READING, flagged: BLUEPRINT shows how many lines became how many; the known limits say that a very large cross join can use all the memory.

**770 (2027-01-01) The page when the connection to the app is lost (coordinator question 175).** Her answer: A, the grey page says that the connection is lost, to load the page again and check whether the last action was done.

**771 (2027-01-01) Copying something that changed in another window (coordinator question 189).** Her answer: B, BLUEPRINT refuses, as a Save does, and the user presses again when the page shows the new state.

**772 (2027-01-01) When the full test of the reused plan runs (coordinator question 184).** Her answer: A, and with it her yes to the sentence in the rule file rules_verification_testing.md section 8, as written in question 184: the full reuse proof runs with every full browser run and before a merge that changes the files which keep or use the plan.

**773 (2027-01-01) Naming the value that holds the chosen recipe template (coordinator question 186).** Her answer: A with the corrected sentence, her yes for rules_app_structure.md section 3: `chosen_recipe` is the id of the recipe template chosen in the view, not its content; the content is the session's copy, read through `active_cfg`; written only by `open_recipe_handlers`; a handler reads this value and never asks the selector itself. Her direction with it: it must be clear everywhere what is a template and that what runs is in the session; old wording and code that confuse the two are corrected.

**774 (2027-01-01) Whole numbers that turn wrong without a message (coordinator question 241).** Her answer: E, BLUEPRINT gives the recipe maker a note when a formula subtracts or multiplies counts and shows what to write; the guide says it too; nothing is refused and no type is changed. Her reason: a user can only add audit steps such as filters, so this is a matter of a wrong recipe, not of the app.

**775 (2027-01-01) How a user gets the example files (coordinator question 243).** Her answer: nothing is built; in such a case the files are provided to the user. READING, flagged: no download button; the example files are given to users outside the app (with the release or by whoever runs the setup), and the guide or documentation says where they come from.

**776 (2027-01-01) Only the metadata is replaced (coordinator question 244).** Her answer: with example data, trying other metadata makes no sense; with data from a pipeline, which is not example data, the user can upload updated metadata. A user who has uploaded own data must be able to update the metadata and to upload again and replace selected files of the analysis. READING, flagged: example data with only metadata uploaded gives no figure; no special mode for developers (proposed by the review session, not confirmed by her), who can upload the example files together with the changed metadata.

**777 (2027-01-01) Replacing a look-up table (follows 776).** Her answer: B, a new look-up table updates the session as new metadata does, and the audit steps are applied again. Her statement of the use: the metadata is what changes; data produced by a pipeline is not expected to change; look-up tables maybe. This changes the earlier rule that other data is another session (D-0711, D-0712) for look-up tables only. READING, flagged: as for metadata, a step that cannot run is set aside and shown, and the result says what was replaced. Whether this is built in this release: asked, open.

**778 (2027-01-01) Replacing a look-up table (replaces 777).** Her answer, changed: A. A new look-up table starts a new session, as today, without the earlier audit steps, and the known limits say so. Her reason: a changed look-up table can change which audit steps are needed.

**779 (2027-01-01) Data and metadata linked on the id and a second column (coordinator question 257).** Her answer: A, all the linking columns are compared at upload with the same rule as for ids: when nothing matches the file is refused; when some lines do not match the app says how many and the user decides.

**780 (2027-01-01) Where a non-developer stops in BLUEPRINT (coordinator question 245).** Her answer: all the small and medium ones are built (the step list, colours of groups, the empty new step, the first layer of a new plot, the box of outdated texts: 1, 2, 4, 5, 6), and a study is made for the two large ones (3, choosing and renaming columns; 7, ready forms for computed columns) to find good solutions. Her direction: BLUEPRINT will mostly be used by data scientists, but solutions as simple as possible are required. READING, flagged: study first for 3 and 7, then she decides what is built.

**781 (2027-01-01) Exact words in the figshare recipe (coordinator question 228).** Her answer: A, the guide says that the words must be written as in the example; no list of allowed words and no look-up table of spellings. Her reason: the results are expected from a pipeline, so the way they are reported should be standard.

782. Coordinator question 242 (an audit step is removed but the session cannot be saved): A. The step stays, a message says why, and the log says "not removed", the same rule as for adding a step (answer 745).

783. Coordinator question 229 (a polygon with a corner that has no value, when the recipe says to leave out missing values without a message): A, the figure is refused all the same.

784. Coordinator question 230 (a Claude helper talk that came with an imported draft): A, it is shown, marked as from the imported file, and not sent to Claude. Her reason: a draft is probably handed over to get a second opinion, so a helper that starts fresh is good.

785. Coordinator question 236 (a line break inside a cell, in TEST_LAB): B, TEST_LAB no longer offers to keep it. A line break in the middle of a cell, with any spaces around it, becomes exactly one space. Line breaks and spaces at the ends of a cell are already removed automatically.

786. Coordinator question 237 (ids that do not match when results and metadata are uploaded together): B, the question gives the three numbers and also names the first few ids of each side.

787. Coordinator question 234 (seeing a figure as it will be exported): A, a button "Preview export" beside each figure. She also wants more: to adjust the shape of the figure in the preview and, when it looks right, choose that format for the export of that figure, so that the exported figure is as seen. She knows it is more to build. How the size is chosen is still to be settled.

788. Follow-up to 787 (how the size of one figure is chosen in the export preview): A, she types the width and height (with ready choices), not dragging. READING, flagged (proposed with it, not contradicted): the size is saved with the session and listed in the export, figures not changed keep the common size, and a Reset returns a figure to the common size.

789. Study of how audit steps are created from the map in HOME (her request; it also covers coordinator questions 181.1 and 181.2, which were held for it). Her answer: build solution 1 for the next release, steadying the present panel: tick or untick single original tables and a "Clear all"; the map never moves or redraws on a click; focus as in BLUEPRINT, saying what is hidden; one list of all audit steps with a jump to each; the places named as still holding removed rows can be clicked. No separate "remove everywhere" screen is added. Solution 3 (an overview of the whole map beside the part worked on) is a study for the refactoring.

790. The four redrawn Gallery pictures: yes, with one change to the bubble picture. Its size legend must not show a dot for 0.0, which is not a value of the data (the smallest is 0.26).

791. The pictures of the audit panel table: B, the warning under a figure becomes one short line, and a click opens the full sentence (no hover). With that change the pictures are accepted for merging.

792. Moved labels on a figure: yes to the new Gallery picture, and yes to installing the package adjustText 1.4.0 in the project's Python environment. It is declared in the toml files. A dense figure where labels cannot be placed well is a known limit of this kind of figure (the same in R): it is noted, for example in the guide.

793. Coordinator question 239 (the Claude helper: an earlier answer, which may repeat values of rows you agreed to send once, is sent again with later questions): A, it stays, and one line beside the Yes says so.

794. Coordinator question 260.1 (choosing columns in BLUEPRINT): A, one "Columns" table for each data table, with a tick for each column to keep. A column without a tick is never read from the file, as recipes work today; there is no point in reading data that is not used.

795. Coordinator question 260.2 (renaming a column that steps or figures already use): B, renaming is always allowed; before saving, the app shows where the column is used, also the places it cannot follow. With it: the errors of the engine must be caught and shown to the user.

796. Coordinator question 251.1 and 251.2 (ready forms for new columns in BLUEPRINT): yes, built on the structure of the actions: one new modif_ step for "one of two values by a condition", with its form, and a better form for the existing group step. The recipe stays Polars. The description of a modif_ or step_ action says what is fixed and cannot be changed from the recipe.

797. Coordinator question 251.3 (an empty cell in the new condition form): A, the user must choose between the two, nothing is chosen before.

798. Coordinator question 251.4 (a failed calculation, NaN, in the condition form): B, it stays a number, as in the filter today, with its count shown and a step to make it empty. The recipe must state what "no value" means, so that the same result can be reproduced.

799. Coordinator question 251.5 (using the new steps in the demo recipe): A, the demo's conditions are rewritten with the new steps once these are built, only where every table stays exactly the same. The recipe gets a new version and its guide's first line with it.

800. Her request, not a coordinator question: at the end there is again a test in the browser in which the demo recipes, 1_test_data_ST22_dummy and the cgMLST recipe, are built through BLUEPRINT.

801. Coordinator question 258 (where BLUEPRINT shows possible connections inside a recipe): C, after something is changed, a reminder to check lists the other places that held the same value, instead of a list beside "Used in".

802. Coordinator question 253 (old view name in a code example of .claude/rules/rules_app_features_flags.md): yes, "My adjustments" becomes "T3".

803. Coordinator question 216 (what the box says while an audit step is tried): A, it says in words whether the rows are kept or removed, with the same words as on the card of an added step.

804. Coordinator question 217 (what is said while a step is tried about places it does not change): neither option, simpler. The trial names everything built from the place of the change, following the lineage: the tables and the figures that are affected. With it one neutral reminder (that other lineages are not changed); no computed list or warning about what still counts the removed rows at that moment.

805. Coordinator question 218 (values counted before the place of an audit step are not calculated again): B, no new line in the app. It is a limit of the recipe and belongs under "Do not do" in its guide; the app cannot plan for those.

806. Coordinator question 219 (seeing the rows a tried step removes): A, a switch in the data preview shows them, view only.

807. Her direction for the guidelines on recipe guides (important): the guide explains the problems of the recipe and what the user is allowed to change in an audit. "Do not do" can be very simple, for example: do nothing other than removing a sample at the original T1, if you need to. The recipe maker must test, while making the recipe, where a change by a user could lead to a wrong result, because the app cannot prevent these errors. This must be stated absolutely clearly.

808. Coordinator question 220 (a "Check before you add" list in the trial box): B, no extra list; the box stays simple.

809. Coordinator question 221 (order of the documentation book): A, by reader: use the app, write a recipe, install and run, develop, with a "start here" page first.

810. Coordinator question 222 (developer pages in the documentation shipped with the app): A, they are kept, as the last part of the book.

811. Coordinator question 223 (where users read the limits of the app): A, one page, placed early, before the four parts, in clearly marked sections; developers read it and the user part too. The opening of the documentation, which she approved:

> **Before you start**
>
> **What the app can do.** It turns your tables into figures and reports by following a recipe, the same way every time. You can explore the data, change results through audit steps with a reason, and export what you saw.
>
> **What the app cannot do.** It cannot know whether a recipe suits your question, or whether a change you make is scientifically right. Its known limits are listed below.
>
> **Why the recipe matters.** A recipe is an analysis made for one purpose and one kind of data. The order of its steps matters.
> - Do not use a recipe for a different purpose.
> - Read its guide, and follow **Do not do**.
>
> **The app does what the recipe and your audit steps say.** An audit step at the wrong place can give wrong results **without any error message**. Check where your step applies and what it affects before you add it.

812. Coordinator question 224 (the old studies and design pages): A, an agent does it group by group and shows her the list keep, move, remove before each removal.

813. Coordinator question 225 (building the package for a server when files are not committed): A, the script stops and asks to commit first.

814. Coordinator question 226 (the Gallery step chart, where lines hide each other): B, one panel for each antibiotic class. Her reason: a breakpoint is specific to the antibiotic anyway.

815. Coordinator question 227 (four Gallery examples with rounded MIC values): B, the exact values 0.125 and 0.0625. READING, flagged (proposed with it): the guide says that real laboratory files often hold the rounded values, which have to be corrected in the recipe before a calculation on the log2 scale.

816. Coordinator question 231 (the talk with the Claude helper cannot be saved): A, the question is not sent and the app says why.

817. Coordinator question 232 (the Claude helper is off but the draft holds an earlier talk): B, the talk is shown, only asking is off.

818. Coordinator question 233 (folder paths taken out of the saved helper talk): B, everything from the path to the end of that line is removed, with a hint to write a path on a line of its own.

819. Coordinator question 235 (a preview of the exported figure in BLUEPRINT): B, BLUEPRINT gets the preview too, after HOME, and the size chosen there is saved in the recipe as that figure's starting size for export; the user can still change it.

820. Coordinator question 238 (two exports of the same figure give files that differ): B, the files stay as they are and the export guide says that two exports differ even when the pictures match; in addition, each figure file also carries the session id, so that a figure taken out of its bundle can be traced to its session.

821. Coordinator question 240 (do the TEST_LAB sessions still come): yes, TEST_LAB gets sessions, in this release, so that a large piece of work can be continued. New files mean a new session; the settings are kept inside their session and are not carried over to another session. This corrects the reading of item 746 that TEST_LAB has no session. Still open: whether a user may load a saved settings file by hand into a new session.

822. Follow-up to item 821 (may a saved settings file be loaded into a new TEST_LAB session): A, yes, but only when the user loads it by hand; the screen says which choices do not fit the new files. Nothing is carried over on its own.

823. Coordinator question 246 (TEST_LAB Dummy data, the id column): A, Run asks for each file either an id column or an explicit choice of no id column, the same as Anonymise.

824. Coordinator question 250 (an unquoted NO for Norway is read as false): A, the recipe is also refused in the four places that were silent, when the column holds text, with the message to put 'NO' in quotes; the user must fix the recipe.

825. Coordinator question 254 (0 or 1 written for yes/no in a figure setting): A, refused with the message to write true or false, with her condition: only true/false settings refuse 0 and 1, never a place where a number is a real value (data, filter values, axis limits).

826. Coordinator question 255 (the same question about ids without metadata at every upload): A, ask again only when the list of those ids changes, even by one id, and show which ids are new; the first answer holds for the same ids and the log keeps it.
