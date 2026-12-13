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

**Checked 2026-12-13:** Eve answered the questions 192 to 195 and 197 to 210 on 2026-12-13 and said she was done; they are recorded in the ledger lines D-1290 to D-1310 and removed from this file: 198 (D-1290), 199 (D-1291), 200 (D-1292 and, for her note that the demo is done, D-1293), 201 (D-1294), 202 (D-1295, and D-1296 for her note on tampering), 203 (D-1297), 204 and 205 (D-1298), 206 (D-1299), 207 (D-1300 and D-1301), 208 (D-1302), 209 (D-1303, with the preference in D-1301), 210 (D-1304), 192 (D-1305), 193 (D-1306 and D-1307), 194 (D-1308), 195 (D-1309), 197 (D-1310). The marks of what they replace are in the "Superseded lines" section of the ledger. Question 196 stays open (below; also in the ledger list "Asked, not decided"). 211 (D-1311), 212 (D-1312), 213 (D-1313) and 214 (D-1314) were answered the same day and are removed. New open items 215 and 216 (the export as a session) are below.

## Open questions

### 196. A hyphen in a table id: the default marker uses an underscore (OPEN)

The default marker column is `<table id>_not_in_original_data`. A table id with a hyphen gave a marker that the check refused (E06: a column name has letters, digits and underscores). Now the app writes the hyphen of the table id as `_` in the default marker only.
Options:
- (a) As built: the marker has `_` where the id has `-`.
- (b) Allow a hyphen in the marker pattern (a column name with a hyphen is awkward in expressions).
- (c) Refuse a hyphen in a table id.
What changes for a user: (a) the column is named `my_table_not_in_original_data` for the table `my-table`; (b) the column keeps the hyphen; (c) such a table id is refused (D-1286 allows a hyphen).
Recommendation: (a).
Your answer: open until a small study and test show whether it affects how the app works. If it does not affect functionality there is no need to enforce the rule, though a certain level of homogeneity is good.

*Note (not a question):* Restore does not judge the recipe of a session's copy (it checks the copy's bytes and the save's hash). A copy that holds the removed `audit_steps` key is refused by the gate when HOME opens it and by the engine at a build, with a plain line that names the new form; so it is not silent and it changes no result. The user may first see "restored" and then the refusal. (Follow D-1296: a session file whose audit steps do not match their hash, or that has no hash, is refused at restore.)

### 215. Export as a session: the open choices O1 to O4, O6 and O7

Source: `.claude/design/studies/export_as_session_2026-12/DESIGN.md` section 8; the panel `tmpAI/panel/export_as_session/` (all three viewpoints agree with each recommendation).
Ledger checked: D-1292, D-1311 (O5 settled as (a)), D-1290, D-1296, D-0298, D-0679.
Plain context: the export and the session become one format (D-1292). These are the remaining choices on how that format is built. Each has a recommendation; the main alternative is named.
Options:
- O1, the two ticks (Publication, Reproducibility): recommended (b), the session folder is always in the zip, its data copies only with the Reproducibility tick. Alternative (a): every export holds the whole session, data included, and the Reproducibility tick goes.
- O2, one reader and the place of the Import button: recommended (a), one layout and one Import button in Session Management; the Import in the Export panel goes. Alternative (b): two shapes, so session zips made before the change still import.
- O3, the audit log of an imported session: recommended (a), the log is carried and continued, with one new record kind "imported". This needs her yes on that kind (the list of kinds is closed, D-0679). Alternative (b): carried for reading only, a new log starts. (c) as today, the history of the steps is lost at import.
- O4, the audited tables at T1 and T2 (`T1_data_audited.tsv`, `T2_data_audited.tsv`, D-0619): recommended (a), keep them. Alternative (b): drop them; a reader without the app then sees only the plot tables.
- O6, the "Recipe as run" listing in the report: recommended (a), yes, in the technical part, with the comment of each step. Alternative (b): no; the steps table is enough.
- O7, an export when there is no saved session (ghost save off): recommended (a), no session part, and the README and one notice say so plainly. Alternative (b): build a session folder from the view at export time; (c) refuse the export.
What changes for a user: the layout of the zip, the Import button and what the report says; no result changes.
Recommendation: all as recommended. You can answer "all as recommended" or name the ones you want otherwise.
Your answer:
- O1: (a), one bundle export, no tick boxes: it always holds everything (plots, report, tables, the audit steps when there are any, the original recipe and data), full reproducibility, reimportable with no extra step or check in the UI. Replaces D-0298.
- Also wanted (later, when the app is revised; now is fine too if it can be done): a second, separate selection export, where tables and figures are chosen one by one (for example with a selector), in an accordion. For plots and report one must be able to select format, quality and file type, as before. The selection export is not the reimportable one.
- Selection export after an audit: audited files are renamed `_audited`, and a short list of the audit steps and reasons goes with them. Same content as in the bundle, avoiding duplicates.
- O2: one layout and one reader, four buttons kept (export and import for the bundle, export and import for the session); each import button accepts either zip. We do not know which kind a person will give to a colleague.
- O3: (a), the audit log is carried and continued at import, with one new log record kind "imported" (approved).
- O4: (a), keep the audited tables. They are more important than the original tables, because they are what makes this analysis specific.
- O6: no "Recipe as run" listing and no full recipe in the report: the recipe (with the audit steps) is the proof; the report is the reminder of what was changed and why, to help write an article or a report to a stakeholder. The audit table lists what was modified, where, why (the comment says what and why), samples removed (a number), the plots affected by name, and the date. Whether the count of removed samples can be produced is to be checked in the code.
- O7: (b), every bundle holds the session part, built at export if no session was saved, so it can be imported wherever import is allowed (for example on a user's own installation).
- Import and export are each switched on per setup. A server may let people export and inspect results without allowing any import (security, external people); off means no import buttons and the app refuses an import on the server side too. Found: today no setting turns the bundle import off (read in the code, not run), against D-0030.
- A session built only for an export is built in a temporary place and then removed. Where sessions are switched on, the session is saved as today.
- The app must not remove anything automatically on a user's own machine. Old sessions filling the disk of a server: still open, proposed to be part of the many-users study (M759).

### 216. Export as a session: 14 points that follow from the decisions (C1 to C14)

Source: the same file, section 9 (C2 as updated by D-1311 and D-1313).
Ledger checked: D-1292, D-1311, D-1313, D-1290, D-1296, D-1298.
Plain context: these follow from the decisions of 2026-12-13. Nothing here is built yet. One line each:
- C1: the session folder goes into the zip unchanged (saves, copy, data copies, register), under `session/<id>/`; nothing inside is written at export.
- C2: no audited recipe file exists anywhere; the comments of a recipe are understandable without `audit_steps.yaml`; Restore and Import also run the recipe check with profile `audit` on the session's copy and refuse a copy that fails it.
- C3: the lines of the old export design get the mark "replaced in part by D-1292" (after your yes).
- C4: the key check stays; the export also refuses, and exports nothing, when the newest save's steps differ from the steps the view shows.
- C5: the task about a recipe switch for the audit recipe is closed as dissolved (D-1292, D-1295).
- C6: the import reads only the session part; it is all or nothing; the results are not read.
- C7: the Reshuffle pins travel in the saves, the recipe's own seeds in the copy; the code that bakes seeds into a recipe goes.
- C8: an export whose session folder does not match its own `effective_run.yaml` is refused at import.
- C9: importing your own export into the app that made it is refused, as a session zip already is (D-0743).
- C10: an old bundle is recognised and refused with one line; it is not read.
- C11: a new decision record (ADR) supersedes ADR-097 on the reproducibility add-on and the bundle import, and ADR-099 point 8 on the forked recipe; the UML model is checked.
- C12: the field `audits[].audit_of` (a session id) and the recipe key `info.audit_of` share a word with two meanings; the name is left for the naming study.
- C13: the steps hash shows a hand or accidental edit; it cannot stop someone who recomputes it. The documentation says so.
- C14: the hash of a generated audit recipe has no object any more; the recipe hash for the build stays.
What changes for a user: the zip is one layout; a hand-edited or old file is refused with a plain line; the documentation says that the files of a session or an export are not to be edited by hand.
Recommendation: confirm all. You can answer "confirmed" or name the points you object to.
Your answer:
- C1, C2, C7, C14: confirmed, with this: the audit steps go with the export and MUST be read and applied again at import whenever they exist (the saved audit files of the session), else the changes to the data set are not reproducible. They have a fingerprint. The readable list `audit_steps.yaml` and the other output files (tables, plots, report) get fingerprints too.
- C4, C6, C8, C10, C13: confirmed.
- C9: not as written. The audit steps are compared too: same recipe, same main data AND same audit steps is a duplicate and is refused; if the audit steps differ, the user can keep both. The session list must show who last changed each and when (proposed with the option she chose). Changes D-0743, and allows two sessions for one recipe and data (D-1062).
- C3, C5, C11, C12: confirmed. For C11: StarUML was not open before; it is opened now, so the UML check can be tried (a running session may need a restart to reach it).

### 217. Missing values in a plot: how the order is fixed, and the words of the figshare recipe

Source: `tmpAI/reports/plot_missing_values_builder.md`, `tmpAI/panel/plot_missing_values/architect.md`, `tmpAI/panel/plot_missing_values/scientist.md`; branch `task/plot-missing-values` (179070b1), parked until her answer.
Ledger checked: D-1299, D-1284, D-0004, D-0458. None of them answers how the order is fixed (D-1299 says the recipe names its missing values; D-0004 says the same data and recipe give the same picture).
Plain context: plotnine itself, not our code (plotnine 0.15.4 `_utils/__init__.py:357-360`, the same in the latest 0.15.9), orders the groups of a text column with a missing value by a random hash, so the grey missing segment moves in about 1 run of 6.

Choice 1, how to fix it:
- (a) a patch: our code replaces that one private plotnine function at start (built); the bug is reported to plotnine; a task removes the patch when plotnine fixes it; a test fails when plotnine's code changes, so an upgrade forces a review. Pro: the same picture in every process (13 processes tested; without the patch 7 differ), one place, covers layers and facets. Con: it is a shim on a private function of a pinned library.
- (b) our code makes the column an ordered category before plotnine. Checked by running it: the missing group then goes to the TOP of the stack, against D-1299 ("missing last"). Rejected by the architect.
- (c) report upstream only: fixes nothing now.
Recommendation: (a) with the upstream report, the removal task and the guard test.

Choice 2, the figshare recipe names its missing values (D-1299):
- A: one word "not stated" for all. Rejected by the scientist: the 3371 empty cells are plasmid replicons (about 31% of the bars); a replicon has no resistance-gene family, so "not stated" hides what they are.
- B: two words, "plasmid replicon (no family)" for the 3371 empty cells (they have a gene identifier) and "family not stated" for the 14 real genes with an unknown family (`NA`, no gene identifier). The step goes in the plot's own tier 2 (a tier 1 step would change the column for every plot of the joined table). The order of the levels is declared: the families, then the two words last.
Recommendation: B, in tier 2.

Smaller points, recommended: accept as they are (stable; written in `current_limits.md`):
- with an ordered category declared by the recipe, plotnine puts the missing values at the top (moving them needs a second patch);
- a column that is entirely missing shows no legend and one dark grey bar;
- `limits` change the legend but not the stack order, so D-1284's wording is half true for stacked bars.
What changes for a user: the same recipe gives the same picture in every run; the figshare bars carry two plain words instead of an empty label.
Recommendation summary: 1a, 2B, smaller points accepted.
Your answer:
- Choice 1: (a). The fallback when a recipe says nothing about missing values is the one asked for in 206.
- Also when a recipe sets a category order and says nothing about missing values: missing goes LAST, not on top (a second fix is needed). A column that is entirely missing has no order problem.
- Choice 2: (B), two labels, in the plot's own tier 2: `plasmid replicon` for the 3371 empty cells (as neutral as possible, a plasmid is not a resistance gene) and `family not stated` for the 14 `NA`.
- For now NO list of the families in this recipe: the two labels sit in their alphabetical place, not after the families. Write this as a known limitation. It is only a recipe to show that a lot of data can be opened.
- A cleaning step is needed in the figshare recipe: `ANT(3'')` is in the data twice, 336 rows written normally and 254 with a hidden tab in front.
- Order that has a meaning is set on the column as an ordered category (Enum); the plot scale setting does not reorder a stack. Keep that and document it.

### 218. What the hash of the audit steps covers (save, export, import)

Source: `tmpAI/reports/one_steps_hash_builder.md`; task ES-0b ONE-STEPS-HASH.
Ledger checked: D-1296, D-0341, D-1298, D-1304, ADR-097. None of them says what the hash covers (D-1296 refuses a session file whose audit steps do not match their hash; D-0341 says how a Reshuffle is written down is not decided; D-1298 says old export bundles are not read).
Plain context: the app computes the hash of a session's audit steps in three places, and they disagree. Save (`app/modules/session_manager.py:720`) hashes the steps plus the Reshuffle seed pins as stored. Export (`app/handlers/export_handlers.py:307`) also adds the seeds derived from the pins, so it counts a pin twice. A third definition (`session_manager.py:1151`) is used only by a test. D-1296 refuses a session file whose steps do not match their hash, so one definition is needed. Today Restore only warns on a mismatch; refusing is the task AUDIT-STEPS-HASH-REFUSAL.
Options:
- A. The save definition: the audit steps plus the Reshuffle seed pins, as stored in the session file. Pro: old sessions stay valid (their stored hash does not change). A changed seed pin is detected. It can be recomputed from the session file alone, which Restore and Import need. Con: the export's hash value changes; old export bundles are not read anyway (D-1298).
- B. The audit steps only. Con: every stored session hash differs, so Restore would refuse all old sessions (D-1296 has no exception). A changed seed pin would go undetected.
- C. The export definition (with the derived seeds). Con: it cannot be recomputed from the session file alone (it needs the recipe), it refuses old sessions, and it counts a pin twice.
What changes for a user: with A, nothing visible; with B or C, sessions saved before the change can no longer be restored.
Recommendation: A. The export-as-session design assumes it too.
Your answer: A.

### 219. The check of retired words fails on dev: is the bare word "recipe" retired?

Source: `tmpAI/reports/old_words_scout.md`; the check is `assets/scripts/audit_old_words.py --check`; the rule that needs it before a merge is `.claude/rules/rules_toolchain.md:24`.
Ledger checked: ADR-091 (`.claude/knowledge/architecture_decisions.md:4449`, `:4452`, `:4463`, `:4504-4513`), D-0069 (`.claude/knowledge/decision_ledger.md:98`). Later decisions (for example D-1311) and the app use the bare word "recipe" as the short form.
Plain context: the check looks for old words that were retired from our names. On dev it fails with about 37,000 hits. 32,866 of them are the bare word "recipe". The rest: "profile" 965, "project" 772, "manifest" 884, "persona" 567, "connector" 32, "app features template" 24. The script counts the bare word "recipe" as retired (`audit_old_words.py:30-31`, pattern at `:35`). ADR-091 says the bare word is free once the Gallery bundle takes the full name (`:4449`), but it rejects "recipe" alone as the name of the concept (`:4463`). Some other words keep their meaning there: "project" for the repository, IRIDA project, pyproject; "profile" as in AMR profile (`:4504-4513`). No test runs the check on the repository (`app/tests/test_audit_old_words.py` tests the logic on small sample files only), and no CI runs it, so it drifted unseen.
Options:
- A (recommended): "recipe" alone is the accepted short form of "data analysis recipe". Take it off the list. Give "project" and "profile" the meanings that ADR-091 allows. Fix the real old words that remain ("persona", "manifest" and the others the check still finds). Make the check part of the test suite, so it cannot drift again. Pro: it matches how the app and the decisions write today, and the check becomes useful. Con: none for the science; the list of retired words becomes shorter.
- B: "recipe" alone stays retired. About 33,000 places are rewritten to "data analysis recipe", in the decisions, the app's words and the tests. Pro: one long name everywhere. Con: a very large change; long words on the screen; it goes against the words of later decisions.
- C: retire the check. Pro: no work. Con: old words such as "persona" and "manifest" may come back unseen. ADR-091 point 8 (`:4452`) asked to keep the check.
Recommendation: A. The decisions written since November use the bare word as the short form, and a check that can never pass protects nothing.
What changes for a user: with A, nothing visible in the app; the retired-word list and the check change, and the old words that remain are fixed.
Your answer: A. But say in the abbreviations that "recipe" is short for "data analysis recipe", so that people do not get confused. It might be rewritten later.

## Counts

2026-12-13, after the answers: open questions 6 (196, asked 2026-12-12; 215, 216, 217, 218 and 219, asked 2026-12-13). Answered and recorded on 2026-12-13: 192 to 195 and 197 to 210 (ledger D-1290 to D-1310); 211 to 214 (ledger D-1311 to D-1314). Answered earlier: 161 (with 162 and 179) on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
