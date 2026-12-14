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

### 220. Figshare recipe: where the two labels sit, and the ANT(3'') step

**Part 1: where the two labels sit.** You decided (D-1327) that the labels of the gene family table are made in the plot's own tier 2. A plot has no tier 2 of its own: check J14 of the recipe check refuses it. Tier 2 belongs to the joined table the plot reads. The labels are now in the tier 2 of the joined table `figshare_triple_join` (`testing/recipes/figshare_integration/wrangling/figshare_triple_join_tier2.yaml`). All three figshare plots read that table.
What changes: only plot B (`plot_b_genotype_bar`, fill = gene family) changes. Its 63283 empty rows become 63017 "plasmid replicon" and 266 "family not stated". Plots A and C draw the same pictures; their tier 2 table now differs from tier 1 (one column is filled).
The label is chosen by whether the gene has an identifier (`gene_identifier`), not by `gene_type`. Of the 14 genes with no family, one is a plasmid gene with no identifier, which `gene_type` would have called a replicon.
Options:
- (A) Keep it so: one place for the labels. Pro: no duplicated join, plots A and C unchanged as figures. Con: plots A and C have a tier 2 table that differs from tier 1 (not visible in their pictures).
- (B) A second joined table only for plot B, carrying the labels. Pro: plots A and C keep tier 2 equal to tier 1. Con: the join is repeated and has to be kept in step with the first one.
Recommendation: (A). One place is easier to keep right, and the pictures of A and C do not change.

**Part 2: the ANT(3'') step.** You asked (D-1328) for a cleaning step that removes a hidden tab in the ANT(3'') column. The app already removes it when it reads the file: the recipe's schema has `strip: true`, and `libs/ingestion` (`declared.py:116-117`) strips the spaces and tabs before it checks nulls and types. After reading, all 590 rows hold one value, ANT(3''). A step would do nothing, and it also broke a test of the uncertain-drop engine (a place the walk cannot follow).
Options:
- (A) No step. A short note in the recipe's description says that reading removes the leading spaces and tabs. Pro: no dead step, the test stays. Con: the reader must read the note.
- (B) Add the step anyway and adapt that test. Pro: the recipe shows the cleaning. Con: a step that does nothing, and a test changed to fit it.
Recommendation: (A).

What changes for a user with A and A: plot B shows the two labels; nothing else visible changes.

### 221. The import switch: one setting, where it sits, and its values

You decided (D-1322) that import and export are each switched on per setup: off means no import buttons, and the app refuses an import on the server side too. Today no setting turns import off. The bundle import (Export panel) shows whenever export is on. The session zip import (Session panel) shows whenever sessions are on. Neither handler checks a setting on the server side (read in the code, not run: `app/handlers/export_handlers.py:760, 825, 1027`; `app/handlers/session_handlers.py:200, 238, 428`). The ledger (D-1322, D-0030) does not say what the setting is called, what it covers or its values. Report: `.claude/worktrees/import-switch/tmpAI/reports/import_switch.md`.

**Part 1: what the setting covers.**
- (a) One setting `import_enabled` for the bundle import and the session zip import. Data Import (uploading new data files and metadata) keeps its own settings, because it is part of the analysis, not the import of a finished result.
- (b) One setting for every import, Data Import included.
- (c) One setting per kind of import.
Recommendation: (a). It is what D-1322 describes (a server that shows results and accepts no result from outside), with one setting to read.

**Part 2: where it sits.** No parent setting, so a server can export without import, and the other way round. A button still needs its panel: the bundle import shows when export AND import are on; the session zip import shows when sessions AND import are on. The deployment file may switch it off for a server (`app_features_override`), as for the other settings.
Recommendation: as written.

**Part 3: its value in the 8 app features files.**
- (A) Keep what each setup can do today: on in static, simple, advanced, standalone, developer and qa; off in demo-vetinst and web-demo. Nothing changes for a user until a deployment switches it off.
- (B) On only where sessions are on (advanced, standalone, developer, qa). Static and simple lose the bundle import they have today.
Recommendation: (A): no setup loses a function silently; a server that wants no import switches it off in its deployment file. Not verified: what a bundle import does today in a setup without sessions (static, simple).

The refusal line when an import arrives while the setting is off: "Import is switched off in this setup." (PROVISIONAL words).

What changes for a user with (a), as written, (A): nothing, until a setup switches import off; then the import buttons are gone and an import is refused.

### 222. The report's audit table: what "samples removed" counts

You decided (D-1320) that the report's audit table lists, for each audit step, the number of samples removed, and asked whether the code can produce it. It can (read in the code, not run; `tmpAI/reports/report_audit_samples_removed.md`). Where, why, the plots affected by name and the date are stored too. But "samples removed" can mean two numbers, and they differ when a sample has several rows (for example one row per gene at T1):
- rows removed: the rows of the table that the step took out (stored for every step, `audit_trial.py:100`);
- samples removed: the sample ids that lost ALL their rows at that place (computed today for a row condition only, and kept only in the audit log, `audit_run.py:205-219`). A step that drops columns removes no sample. A place with no sample id column cannot give this number; the table would say why.
Options:
- (A) Both columns, "rows removed" and "samples removed".
- (B) Only the samples removed.
- (C) Only the rows removed.
Recommendation: (A). A row condition at T1 can take some rows of a sample and keep others; with one number the reader cannot see that. Showing both tells what happened.

What changes for a user with (A): the report's audit table has two count columns instead of one.

### 223. Import: what happens when the fingerprint of an output file does not match

Every bundle gives a fingerprint to the audit steps, to the readable list `audit_steps.yaml`, and to the output files (tables, plots, report) (D-1324). You decided that audit steps that do not match their hash are refused (D-1296). No decision says what the import does when the fingerprint of `audit_steps.yaml` or of an output file does not match. The import reads only the session part (C6); the tables and plots are built again at Restore from it.
Options:
- (A) Refuse the whole import when any fingerprint does not match, with a plain line naming the file. Pro: the same rule as D-1296 (the files of an export are not edited by hand); an altered bundle is never taken in. Con: a bundle whose session part is intact is refused because, for example, someone opened and saved a plot picture.
- (B) Refuse when `audit_steps.yaml` does not match (it must say the same as the saves); for an output file, import and show a line naming the file that changed.
- (C) Check only the session part; the output fingerprints are for a reader who checks the bundle outside the app.
Recommendation: (A). It keeps one rule for every file of an export, and the line tells the user which file was changed.

What changes for a user with (A): a bundle with any changed file is refused, and the line names the file.

### 224. Export after a Reshuffle: save the session when a seed is pinned

The new export (ADR-108) refuses to write a bundle when what you see differs from the newest save of the session (point C4, confirmed in D-1324): the bundle must hold exactly what was saved. The hash of the saved steps includes the Reshuffle seed pins (D-1330). Today a Reshuffle pins a seed in the view but does not save the session (found while building, `app/handlers/home_theater.py` around lines 1162-1210). So after a Reshuffle, the export is refused until something else saves the session.
Options:
- (1) Save the session when a Reshuffle pins a seed. Pro: what you see is saved, the export works, the seed is in the bundle. Con: a Reshuffle becomes a saved change (it is already counted in the steps hash).
- (2) When the view differs from the newest save, build the bundle's session from the view. Con: this replaces C4, which you confirmed.
- (3) Leave it: after a Reshuffle the export is refused with a line saying to save first. Con: a step the user does not expect.
Recommendation: (1). It is being built that way, PROVISIONAL, until you answer. How a reshuffle is shown as a step in the audit list stays open (D-0341).

What changes for a user with (1): after a Reshuffle the export works, and the pinned seed travels in the bundle.

## Counts

2026-12-13, after the answers: open questions 6 (196, asked 2026-12-12; it waits for the hyphen test of channel M761; 220, asked 2026-12-13, the figshare labels and the ANT(3'') step; 221, asked 2026-12-14, the import switch; 222, asked 2026-12-14, the samples removed in the report; 223, asked 2026-12-14, the fingerprints of the output files at import; 224, asked 2026-12-14, saving the session at a Reshuffle). Answered and recorded on 2026-12-13: 192 to 195 and 197 to 210 (ledger D-1290 to D-1310); 211 to 214 (ledger D-1311 to D-1314); 215 to 219 (ledger D-1315 to D-1331, D-1330 for 218; 216 with C9 changed by D-1325). Answered earlier: 161 (with 162 and 179) on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
