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

**Checked 2026-12-13:** Eve answered the questions 192 to 195 and 197 to 210 on 2026-12-13 and said she was done; they are recorded in the ledger lines D-1290 to D-1310 and removed from this file: 198 (D-1290), 199 (D-1291), 200 (D-1292 and, for her note that the demo is done, D-1293), 201 (D-1294), 202 (D-1295, and D-1296 for her note on tampering), 203 (D-1297), 204 and 205 (D-1298), 206 (D-1299), 207 (D-1300 and D-1301), 208 (D-1302), 209 (D-1303, with the preference in D-1301), 210 (D-1304), 192 (D-1305), 193 (D-1306 and D-1307), 194 (D-1308), 195 (D-1309), 197 (D-1310). The marks of what they replace are in the "Superseded lines" section of the ledger. Question 196 stays open (below; also in the ledger list "Asked, not decided").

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

### 211. The export as a session: keep a way to rerun the audited analysis without HOME? (OPEN)

Source: `.claude/design/studies/export_as_session_2026-12/DESIGN.md` section 6 (what is lost) and O5 in section 8; panel files `tmpAI/panel/export_as_session/{scientist,architect,user}.md`.
Ledger checked: D-1292, D-0622, D-1290.
Plain context: after D-1292 the export holds no audited recipe file, so the single file that can run the audited analysis by itself is lost. That ability is the second sentence of D-0622 ("the full audit recipe can be exported and run independently"), which D-1292 does not name. Even before this, a rerun always needed SPARMVET of the same version.
Options:
- A. Accept the loss: only the app's import and Restore rebuild the audited results. Scientist: moderate, not fatal. Architect: the old file only hid that the replay is app code.
- B. A command-line rebuild script reads the export zip or a session folder, reruns the import checks, builds the audited recipe in memory with the same code as HOME, and writes the audited tables and plots to a folder the user names. No recipe file is written. Scientist: enough if built before the export claims to be reproducible, if it reruns the import checks, and if it compares its result with the zip's tables. Architect: it still imports app code.
- C. B, plus the replay core moves into a library: the one steps hash, the reader of the session folder, and the build of the audited recipe. Architect: the smallest clean fix; Shiny is not needed, and it gives the one steps hash anyway (task ES-0b).

What changes for a user: (A) no separate rebuild; the audited results come only from the app. (B) and (C) a command that rebuilds the audited results from the export without the app screen; the recipe file itself is still not written.
Recommendation: C. After her answer, the 7 open choices O1 to O7 of the design (all three viewpoints agree with the design's recommendation on each; O3 needs her yes on a new audit log record kind "imported") and the 14 CONFIRM points C1 to C14 follow.
Your answer:

### 212. The date in an audit step's comment: the day only or the full time? (OPEN)

Ledger checked: D-1291 (the comment carries "<date>"; it does not say day or full moment).
Built on branch `task/audit-comment-form`: the comment ends with the full moment the step was verified, with its time zone, for example `2026-12-13T10:20:30+01:00`. A step with no stored moment gets no date part.
Options:
- (a) As built: the full moment.
- (b) The day only, for example `2026-12-13`.
What changes for a user: only the text of the comment in the recipe. The audit record (`audit_steps.yaml`) keeps the full moment either way.
Recommendation: (a): two steps made on one day stay in order and the comment matches the audit record.
Your answer:

### 213. Should a session's recipe copy be checked at Restore and Import? (OPEN)

Source: `tmpAI/reports/audit_ids_only_in_session_review.md` (finding).
Ledger checked: D-1296, D-1294, D-1290.
Plain context: Restore, Import and the working copy never run the recipe check on the session's copy. They only load it in the engine. The check profile `audit` is used only by tests. So the rule "an audit step may not stand before one of the recipe's own steps" (D-1294) is never applied to a session copy. A hand-changed copy is caught only by its hash (D-1296) or when the engine fails.
Options:
- (a) Restore and Import run the check with profile `audit` and refuse a copy that fails it, with the plain line.
- (b) As today: the hash and the engine only.
What changes for a user: (a) a broken or hand-changed copy is refused at Restore or Import with a clear reason; (b) it may load and fail later, or pass where the rule should refuse it.
Recommendation: (a).
Your answer:

### 214. Is the demo deployment for one user?

Ledger checked: D-1300, D-1157, D-1152 (D-1300 gives the default for a missing `users` line; it does not say who the demo deployment is for).
With D-1300 (built on branch `task/helper-off`), a deployment whose `users` line is missing counts as `many`. The Claude helper by the command line is then off, and the app says why. `testing/deployments/202612_demo_deployment.yaml` has no `users` line.
Options:
- (a) It is for one person: write `users: one`, and the helper stays available.
- (b) It is shared (a server): leave it as `many`, and the helper by the command line is off.
What changes for a user: (a) the helper by the command line works in the demo; (b) the demo says why the helper is off.
Recommendation: none; it depends on how the demo deployment is used.
Your answer:

## Counts

2026-12-13, after the answers: open questions 5 (196, asked 2026-12-12; 211 to 214, asked 2026-12-13). Answered and recorded on 2026-12-13: 192 to 195 and 197 to 210 (ledger D-1290 to D-1310). Answered earlier: 161 (with 162 and 179) on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
