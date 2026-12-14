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

### 196. A hyphen in a table id: the default marker uses an underscore (OPEN)

The default marker column is `<table id>_not_in_original_data`. A table id with a hyphen gave a marker that the check refused (E06: a column name has letters, digits and underscores). Now the app writes the hyphen of the table id as `_` in the default marker only.
Options:
- (a) As built: the marker has `_` where the id has `-`.
- (b) Allow a hyphen in the marker pattern (a column name with a hyphen is awkward in expressions).
- (c) Refuse a hyphen in a table id.
What changes for a user: (a) the column is named `my_table_not_in_original_data` for the table `my-table`; (b) the column keeps the hyphen; (c) such a table id is refused (D-1286 allows a hyphen).
Recommendation: (a).
Your answer: open until a small study and test show whether it affects how the app works. If it does not affect functionality there is no need to enforce the rule, though a certain level of homogeneity is good.

### 225. The "samples removed" number of an audit step after a metadata update (OPEN)

What you see today (built on the branch `task/es5-report`, not merged yet): the audit table of the export (README, report, `audit_steps.yaml`) shows for each step "rows removed" and "samples removed" (D-1335).
After a metadata update the app measures each step again, but only the rows. It does not record which samples were removed. So "rows removed" is current, and "samples removed" is the count from before the update. The table carries the note: "counted before the metadata update, the rows were measured again after it and the samples were not". No number is invented.
Where it is in the code: the new measure is `app/modules/metadata_update.py` lines 173 to 198 (`reapply`). The log record `steps_reapplied` holds rows, state and reason only (`app/modules/audit_log_use.py` lines 114 to 123).
Options:
- (A) Keep it as now: the old count plus the note. Pro: nothing more to build; it is honest. Con: the two numbers of one row describe different data, and a reader may miss it.
- (B) The new measure also records the distinct sample ids removed, so both numbers are current. Pro: one data state per row; the report is exact. Con: a small build (the new measure, its log record, one test), about 1 to 2 hours; the audit log grows a little.
- (C) After a metadata update, show no samples count, only a line that it must be counted again. Pro: no stale number. Con: it loses information.
Recommendation: (B). The report should describe one state of the data, and the build is small.
Until you answer, the export keeps (A) with the note, which is truthful (PROVISIONAL).
Your answer: B. After a metadata update the audit steps count as applied anew: rows removed and samples removed are both recounted. What matters is the change that the audit steps make compared with what the original recipe would give, not the difference from the previous upload.

### 226. When a session becomes the same as another one by a save (OPEN)

What you decided (D-1325): a session is a duplicate when it has the same recipe, the same main data and the same audit steps. A duplicate is refused. When the steps differ, the user can keep both.
What is built (branch `task/session-duplicate`, not merged yet): the import refuses a duplicate (built with the one reader, ES-3). Two sessions with the same recipe and data but different steps are both kept. A fresh load with them opens no session and shows the list (PROVISIONAL, our reading of D-1325; the app never opens a session by itself, D-1057, D-1058). The session list shows when each session was last changed. "By" says "not recorded", because the app has no user identity today (the MULTI-USER-STUDY covers it).
The open point: a save goes into the session that is open. Nothing checks whether a save makes its steps equal to the steps of another session with the same recipe and data. Example: the user removes the one step that made the two sessions different.
Options:
- (A) No check at save. The two sessions stay, both in the list. Pro: a save never fails; nothing is lost. Con: two equal sessions can exist, which D-1325 calls a duplicate.
- (B) At save, if the steps become equal to another session's, the save still happens and a line says "this session is now the same as session X; you may delete one". Pro: it informs and never loses work. Con: two equal sessions can still exist until the user acts.
- (C) Refuse the save. Pro: no duplicate can exist. Con: the last change of the user is not saved and may be lost when the app closes; it is surprising.
Recommendation: (B). It tells the user and never loses work.
Until you answer, (A): nothing is checked at save (PROVISIONAL).
Your answer: A, and copies are allowed: no check at save. The aim is to avoid importing unnecessary duplicates (import still refuses them). If two identical sessions happen otherwise, they can stay: both are listed and the user picks which to continue, with no request to delete one. The app must say that they are identical.

*Note (not a question):* Restore does not judge the recipe of a session's copy (it checks the copy's bytes and the save's hash). A copy that holds the removed `audit_steps` key is refused by the gate when HOME opens it and by the engine at a build, with a plain line that names the new form; so it is not silent and it changes no result. The user may first see "restored" and then the refusal. (Follow D-1296: a session file whose audit steps do not match their hash, or that has no hash, is refused at restore.)

### 227. The name of the control that imports an export (OPEN)

What you see today (text in the branch `task/es7-docs`, not merged yet): in the Export panel the file control that brings an export back into the app is labelled "Reproducibility bundle (.zip)" (`app/handlers/export_handlers.py` line 821). Above it is the heading "Import a bundle". The Export button is labelled "Export Bundle" (line 885). In Session Management the session zip control has no label of its own; its note says "Import a .zip session" (`app/handlers/session_handlers.py` lines 239 to 243).
Since ADR-108 an export holds a session, and the import opens it as a session (the one reader, ES-3). The old word "reproducibility bundle" names the old export. The open point C12 of `export_specification.md` says the label is "a code word that D-1315 retires".
Checked: D-1315 (one export, no tick boxes, can be imported again), D-1316 (the second selection export, not reimportable), ADR-108, and the ledger as a whole: no decision names this control. So this is your choice.
Options:
- (A) "Import an export (.zip)". Pro: clear for a user who is not a developer; it matches the word "Export" of the Export panel. Con: it does not say that the result is a session.
- (B) "Open an export as a session (.zip)". Pro: it says what happens, and it matches the word "session" of Session Management. Con: longer; "open" is not exact, because the app stores the session and does not open it (you press Restore, D-1057).
- (C) Keep "Reproducibility bundle (.zip)". Pro: no change. Con: the word names the old export; the Export button and the session import use other words.
Recommendation: (A), with the note under it saying that the export becomes a session in Session Management. It uses the same word as the Export panel and the note says what happens.
Until you answer, the label stays as it is (PROVISIONAL).
Your answer: open.

### 228. The import switches: where they live, and what each one controls (OPEN)

What you decided: D-1334 says there are two switches, "bundle import" and "session zip import", one per kind of import. D-1317 says there is one reader for every import. D-1322 is the export side.
What is built (branch `task/import-switch2`, under review): the two switches. Off: the import control is not shown, and the app refuses an import that reaches it anyway. pipeline-static, web-demo and demo-vetinst have both off. Every other setup has both on. A switch that is not written counts as on.

Part A. Where the switch lives.
D-1334 says "the deployment configuration of each setup". But the setups you named (static, web-demo, demo-vetinst, developer) are app features files. Built: two app features flags. A deployment can still lock them with its `app_features_override`.
Options:
- (A1) Keep it so. Pro: the values follow the setups you named; a deployment can still force them off. Con: two places can set them.
- (A2) A new key in the deployment file only. Pro: one place. Con: the demo setups share deployments, so the values per setup you named cannot all be written.
Recommendation: (A1).
Until you answer, (A1) (PROVISIONAL).
Your answer A: open.

Part B. What each switch controls.
D-1317 chose on purpose that each import button accepts either zip, because we do not know which kind a person will give to a colleague. So today each switch controls its button, not the kind of file. Example: bundle import off, session zip import on. An export zip can still come in through the session button. Since ADR-108 both kinds are read by the same reader and both become a session, so after import they are the same thing.
D-1334 asks for one setting per kind of import. The two decisions pull in different directions: D-1317 wants either zip on each button; D-1334 wants each switch to control its own kind.
Options:
- (B1) Keep it so, and say it in the setup guide: the switches turn the buttons off, not a kind of file. Pro: keeps the reason of D-1317; simple. Con: "bundle import off" does not fully stop bundles.
- (B2) Each button accepts only its own kind and refuses the other with a plain line. Pro: each switch does what its name says. Con: it reverses the reason of D-1317: a person who gets the wrong kind from a colleague must find the other button, and where that button is off they cannot import at all; it is a small build.
- (B3) One switch for all imports. Pro: no confusion; matches that both kinds become a session. Con: it replaces the two switches of D-1334.
Recommendation: (B1). Reason: it keeps the reason of D-1317, and since both kinds become the same session, stopping one kind but not the other protects little; if a setup must stop all imports, both switches are turned off.
Until you answer, (B1), written in `current_limits.md` (PROVISIONAL).
Your answer B: open.

## Counts

2026-12-14, latest: open questions 5 (196; 225; 226; 227; 228, asked 2026-12-14, the import switches). Earlier state, 2026-12-14: open questions 4 (196; 225; 226; 227, asked 2026-12-14, the name of the import control). Earlier state, 2026-12-14, later: open questions 3 (196; 225; 226, asked 2026-12-14, a duplicate session at save). Earlier on 2026-12-14, in the evening: open questions 2 (196, asked 2026-12-12, waits for the hyphen test of channel M761; 225, asked 2026-12-14, the samples removed after a metadata update). Earlier on 2026-12-14, after the answers: open questions 1 (196, asked 2026-12-12; it waits for the hyphen test of channel M761). Answered on 2026-12-14: 220 to 224 (ledger D-1332 to D-1337). Earlier, 2026-12-13, open questions were 6 (196, asked 2026-12-12; it waits for the hyphen test of channel M761; 220, asked 2026-12-13, the figshare labels and the ANT(3'') step; 221, asked 2026-12-14, the import switch; 222, asked 2026-12-14, the samples removed in the report; 223, asked 2026-12-14, the fingerprints of the output files at import; 224, asked 2026-12-14, saving the session at a Reshuffle). Answered and recorded on 2026-12-13: 192 to 195 and 197 to 210 (ledger D-1290 to D-1310); 211 to 214 (ledger D-1311 to D-1314); 215 to 219 (ledger D-1315 to D-1331, D-1330 for 218; 216 with C9 changed by D-1325). Answered earlier: 161 (with 162 and 179) on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
