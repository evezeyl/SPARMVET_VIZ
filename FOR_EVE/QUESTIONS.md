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

### 234. Windows long paths: five choices of the study (OPEN, not urgent)

Study: `.claude/design/studies/windows_long_paths_2026-12/STUDY.md` (its 10-line summary first). Windows allows about 259 characters per path: your unzip folder + the zip name (36 characters) + the longest path inside the release. Measured on a real Windows: everything works up to an 84-character folder; with one more the app stops at start with a plain sentence. The uv way has no check yet. Recommendation of the study, in layers: a complete check (also the uv way) against a stated promise, a shorter zip name (+20 characters of room), zip pure-Python libraries as a rule, uv's environment in a short folder of your user account, one Windows test with the long-path setting on, no installer now.
1. The promise: how long a folder may the user choose? Today 86 by construction; 106 or more with a shorter zip name.
2. The version and commit in the zip name: keep, or move them into `VERSION.txt` and the release page?
3. The Claude helper library in the release: keep it zipped (D-1350), or leave it out until D-1166 needs it?
4. uv's environment in a short per-user folder: yes or no?
5. Installer or first-start unpack: not now, or study one further (it reopens D-1066 and D-1069)?

Your answer:

### 235. Tier 2 on a table no plot reads: two points left open by the build (OPEN, not urgent)

Built on a branch (D-1365; not merged yet): the checks that refused tier 2 on a table no plot reads (S07, J14) are removed; such a table's tier 2 is built, is a place of the lineage map and of the audit, and the export writes its `T2_data.tsv`. Report: `tmpAI/reports/tier2_any_table_2026-12-16.md`.
1. In Exploration, "Table to view" (Source, T1, T2, T3) offers only the table of the open plot. A table no plot reads is reached only in Audit mode, through the lineage panel ("Path of the data"). Options: (a) keep it so; (b) let Exploration reach any table too (a design change of HOME, D-0457). Recommendation: none yet; (b) needs a small design first.
2. A source table whose tier 2 has steps but that only a join reads (the join reads its tier 1, so the tier 2 goes nowhere else): is that tier 2 a result too? As built: yes, it is a place and it is exported. Options: (a) yes, as built; (b) no, refuse such steps. Recommendation: (a), it follows "every table can be viewed as a result".
3. The metadata table: its tier 2 was refused before; now, if a recipe gives the metadata tier-2 steps, they are built at opening and exported (the metadata is still not an audit place, D-0632). Options: (a) yes, as built; (b) refuse tier-2 steps on the metadata. Recommendation: none yet.
4. A tier 2 on a table that a join reads: the join still reads its tier 1 (D-1365), so the tier-2 steps do not reach the joined table. As built, no message says so. Options: (a) an information line ("This step changes table A's own result. Joins that use table A read its T1, so they will not see it.", the words you accepted for BLUEPRINT, D-1367) shown in HOME's check too; (b) no message. Recommendation: (a), inform, never choose.

Your answer:

### 236. New BLUEPRINT screen: adding a table to a recipe that is already open (OPEN)

The new screen (being finished tonight) starts a recipe from your data files and lets you add a join, a plot or a group from a place ("Branch from here"). Adding one more TABLE to an open recipe (a new data file later) is in no slice of the design and has no service yet. Today it is only possible by starting a new recipe from all the files, or in the Recipe text tab (when editing the text is allowed).
- (a) Add it now as a small slice after the screen: "Add a table from a data file" on the open recipe, with the same column-type check as a new recipe (it reuses the built pieces: the read of the file, the type proposal, the copy of the data file).
- (b) Later, with the map and the helper (BP-S19, BP-S20).
- (c) Not needed: you start again from all the files.
Recommendation: (a), because building a recipe step by step usually brings new tables.

Your answer:

### 237. Export for HOME refuses the demo recipe: its dated name is too long for Windows (OPEN)

Export for HOME names the exported recipe `<id>_YYYY-MM-DD` (D-1142). For the demo recipe `1_test_data_ST22_dummy` the dated name with its stored files becomes longer than the Windows name budget, so HOME's length rule refuses it and nothing is exported (a plain sentence says why). Shorter ids export.
- (a) Keep it so: a long id needs a shorter id before export (the message says so).
- (b) A shorter date form in the name (for example `<id>_YYMMDD`, 4 characters less).
- (c) The date not in the id but only in the folder name and the `info` of the recipe.
Recommendation: none yet; (c) needs a look at D-1142 and the session register, which use the date.

Your answer:

### 238. The BLUEPRINT map and the Claude helper: what the design does not say (OPEN)

The map panel is built, reviewed and merged into dev. The Claude helper tab is built, reviewed and being merged. Where the design is silent, I built a PROVISIONAL default. Changing any of them is small work. Nine points:

1. Alerts panel in BLUEPRINT. The old screen had one; the design of the new screen does not name it. Today problems show as "!" on the map and in the check.
- (a) None: the "!" on the map and the check are enough.
- (b) A section in the left panel.
- (c) A tab in the centre.
Recommendation: (a) for now; look again after the pilot.

2. The menu of a map node (what you can do from this place) is a bar under the map, not a popup on the dot.
- (a) Keep the bar. Pro: easier to reach with the keyboard; it does not cover the map.
- (b) A popup on the dot. Pro: next to what you clicked. Con: it covers the map.
Recommendation: (a).

3. The map is small, because BLUEPRINT's left panel is 240 px wide.
- (a) As built; the user drags the panel wider.
- (b) A wider default for BLUEPRINT's left panel.
- (c) The map in the centre as a tab.
No recommendation: you see it on the screen.

4. Where the map script lives. It is the file that draws HOME's "Path of the data" (`app/src/www/lineage_view.js`). BLUEPRINT now uses it too; HOME is unchanged.
- (a) Leave it where it is.
- (b) Move it to a shared folder.
Recommendation: (a); moving it changes nothing for the user.

5. Claude helper: the user's helper settings (on or off, and which way of reaching Claude) are kept in one file in BLUEPRINT's folder. That folder is shared by everyone who uses the same running app; there is no per-user store. The key is never written there.
- (a) As built, with the limit stated in the app's help.
- (b) A per-user store. It needs a login, so it comes later.
Recommendation: (a).

6. A suggestion of the helper that changes a file shared by several recipes is shown as "cannot be applied", with the reason. The design's choice "[Add to both] / [Give own copy]" is not offered there yet.
- (a) As built.
- (b) Offer the two buttons.
Recommendation: (b) later, after the pilot.

7. The helper gets the whole recipe text, not only the place chosen in the list. The tab says how much is sent. You already decided that the recipe is sent without asking (D-1143).
- (a) As built. Pro: better answers.
- (b) Send only the chosen place unless the user asks for more.
Recommendation: (a) for now.

8. When the helper is switched off for a run (the shared-login case of D-1300), the sentence that says why is in the Claude tab, because the helper moved to the centre (D-1364). One rule file and the design still say "right panel".
- (a) Fix those words to "the Claude tab".
- (b) Leave them.
Recommendation: (a).

9. The sentence shown before data rows are sent does not list the column names (they are already in the recipe text). Once you say Yes to sending rows, later questions in the same recipe send those rows again without asking.
- (a) As built, with the limit stated.
- (b) Ask again for every question.
Recommendation: (b); it is safer with real data.

Your answer:

*Note (not a question, from the coordinator; kept until the ledger carries it):* Restore does not judge the recipe of a session's copy (it checks the copy's bytes and the save's hash). A copy that holds the removed `audit_steps` key is refused by the gate when HOME opens it and by the engine at a build, with a plain line that names the new form; so it is not silent and it changes no result. The user may first see "restored" and then the refusal. (Follow D-1296: a session file whose audit steps do not match their hash, or that has no hash, is refused at restore.)

## Counts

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
