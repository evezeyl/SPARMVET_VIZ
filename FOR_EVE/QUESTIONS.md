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

### 196. Hyphens and spaces in names: the test results (OPEN: study running)

The test was run on 2026-12-15 (headless, Linux, real build, export and report render). Report: `tmpAI/reports/hyphen_space_names_2026-12-15.md`. Not run: Windows, the browser screens, import of a bundle or session, the lineage panel, the Gallery, other characters.

| Name kind | Today | Test result | Recommendation |
|---|---|---|---|
| Column names | No rule | Works everywhere tested | Keep free; document that a column with a space or hyphen must be quoted in a formula |
| Group id | Free text (D-1305) | Works | Keep |
| Table, join, recipe id with a hyphen | Allowed | Works | Keep |
| Same with a space | Refused (N01, D-1306) | Works when the check is skipped; but the default marker breaks, `a b` and `a_b` would get the same folder, the export would name one thing two ways, Windows forbids a trailing space | Keep refused |
| Plot id | Refused with hyphen and space (P03) | Works when the check is skipped; no ledger line gives a reason, only the snake_case text of D-0771 | Allow a hyphen, keep a space refused, so plot ids follow the same rule as table ids |
| Marker column | Refused with hyphen and space (E06), also by the reading of the data | Refused as built | Keep |
| Hyphen in a table id, default marker writes `_` (the original point) | As built | Works | Keep; add a test for two tables `a-b` and `a_b`, which get the same default marker |

What the refusals protect: portability and homogeneity of file names, not function. The engine worked in every case tested.

Options:
- (A) Recommended: keep everything as built, plus allow a hyphen in plot ids, plus one documentation sentence, plus two tests (a hyphen plot id through build and export; the `a-b` / `a_b` pair). The sentence: "Use letters, digits and underscores in every name you write; a hyphen is also accepted in table, join and recipe ids; a name with spaces or hyphens goes in ui_label, and a column with such a name must be quoted in a formula."
- (B) Keep everything as built; only the documentation sentence and the `a-b` / `a_b` test.
- (C) Also allow spaces in ids. This reopens D-1286 and D-1306 and needs the marker fix, one naming form in the export, a collision check, and a Windows run first.

Silent risk to know: a column with a space or hyphen must be quoted in a formula, and nothing warns the user.

Your answer: none of A, B or C as written; a principle. Allow a name wherever it causes no problem. Forbid only what would make the app not work as it should: the rule is to avoid problems on different operating systems, Linux included. Where quotes are required (for example a column with a space or hyphen in a formula), document it for the user. So the allow and forbid list must be built from how each name would make the app not work, not from habit.
Further answer: file names are problematic, so the working rule is option 2 (a problem is also what breaks normal use of the exported files on the command line). The coordinator does the correct testing, so that we know where each kind of name is safe and where it is not, including running the app in a Windows sandbox. The final allow and forbid list comes back to her as a question with the evidence. Until then a hyphen in a plot id is allowed (no problem found; it matches D-1286).
Recorded: D-1343, D-1344. The study (task NAMES-STUDY) builds the table; the allow and forbid list comes back here as a new question with the evidence.

*Note (not a question):* Restore does not judge the recipe of a session's copy (it checks the copy's bytes and the save's hash). A copy that holds the removed `audit_steps` key is refused by the gate when HOME opens it and by the engine at a build, with a plain line that names the new form; so it is not silent and it changes no result. The user may first see "restored" and then the refusal. (Follow D-1296: a session file whose audit steps do not match their hash, or that has no hash, is refused at restore.)

## Counts

2026-12-15, latest: open questions 1 (196, asked 2026-12-12; rewritten 2026-12-15 with the test results and a recommendation; it waits for Eve). Answered and recorded on 2026-12-15: 225 to 228 (ledger D-1338 to D-1342). Earlier state:
2026-12-14, earlier: open questions 5 (196; 225; 226; 227; 228, asked 2026-12-14, the import switches). Earlier state, 2026-12-14: open questions 4 (196; 225; 226; 227, asked 2026-12-14, the name of the import control). Earlier state, 2026-12-14, later: open questions 3 (196; 225; 226, asked 2026-12-14, a duplicate session at save). Earlier on 2026-12-14, in the evening: open questions 2 (196, asked 2026-12-12, waits for the hyphen test of channel M761; 225, asked 2026-12-14, the samples removed after a metadata update). Earlier on 2026-12-14, after the answers: open questions 1 (196, asked 2026-12-12; it waits for the hyphen test of channel M761). Answered on 2026-12-14: 220 to 224 (ledger D-1332 to D-1337). Earlier, 2026-12-13, open questions were 6 (196, asked 2026-12-12; it waits for the hyphen test of channel M761; 220, asked 2026-12-13, the figshare labels and the ANT(3'') step; 221, asked 2026-12-14, the import switch; 222, asked 2026-12-14, the samples removed in the report; 223, asked 2026-12-14, the fingerprints of the output files at import; 224, asked 2026-12-14, saving the session at a Reshuffle). Answered and recorded on 2026-12-13: 192 to 195 and 197 to 210 (ledger D-1290 to D-1310); 211 to 214 (ledger D-1311 to D-1314); 215 to 219 (ledger D-1315 to D-1331, D-1330 for 218; 216 with C9 changed by D-1325). Answered earlier: 161 (with 162 and 179) on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
