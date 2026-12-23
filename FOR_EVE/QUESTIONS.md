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
