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

### 240. Exploration: reaching a table that no plot reads (D-1378)

Asked 2026-12-17. Design: `.claude/design/studies/exploration_any_table_2026-12/DESIGN.md`.

Today "Table to view" (Source, T1, T2, T3) shows only the tables of the open plot. The engine can already read any table. Only the choice is tied to the plot.

1. **How does the user reach a table that no plot reads?**
   - (a) A "Table" list in the strip next to Source, T1, T2, T3. It holds every table of the recipe and says who reads it: "read by: <plot>", "read by a join only", "no plot reads it", or "metadata". T3 stays the result of the open plot.
   - (b) "Path of the data" also in Exploration, with "Show" only. This goes against the direction of D-0652, and the metadata is not in the lineage.
   - (c) Extra tabs made by the app. This breaks the rule that tabs come only from the recipe's groups.
   - Recommendation: (a).

2. **Does a table she picks by name change when she opens another plot tab?**
   - (a) A first entry "Follow the open plot" (today's behaviour) is the default. A table she picks by name stays across tabs.
   - Recommendation: (a) as described.

3. **Is the metadata in the list?**
   - (a) Yes. Viewing is not an audit (D-0632), and its tier 2 is exported (D-1379).
   - (b) No.
   - Recommendation: (a).

4. **The metadata in Audit mode.** The metadata cannot be shown in Audit mode.
   - (a) Leave it so for now, and ask again with the lineage review.
   - (b) Allow it now.
   - Recommendation: (a).

5. **A recipe with tables only and no plot.** Such a recipe is still refused (check T09).
   - (a) Keep it refused. Ask again later as a separate question.
   - (b) Allow it now.
   - Recommendation: (a). Option (a) of question 1 works either way.

6. **The export README.** Should the README of the export name the table viewed on its "Screen view" line?
   - (a) Yes. It is a record line only and changes no result.
   - (b) No.
   - Recommendation: (a).

Your answer: ______

### 241. BLUEPRINT: what kind of table can "Add a table from a data file" add? (D-1381)

Asked 2026-12-17. The new button on an open recipe (built, in review) adds a data table only. A recipe can also have an additional (look-up) table and one metadata table. The design does not say which kinds the button offers.

- (a) Data table only (as built). Look-up and metadata tables are still made with a new recipe or the Recipe text.
- (b) Data table or look-up table, chosen in the box.
- (c) All three. The metadata is refused when the recipe already has one, and the rules S10 and S11 apply (the metadata needs at least one other table and must be joined).

Recommendation: (b) now, and (c) later. A look-up table is common (for example a table of gene names). The metadata has more rules, so it is safer to add it later, after you try it.

Your answer: ______

### 242. BLUEPRINT: should an information line count as a problem on the map and in the tree? (D-1380)

Asked 2026-12-17. The new information line (D-1380) says: "This step changes table A's own result. Joins that use table A read its T1, so they will not see it." It is an advice. It refuses nothing.

In BLUEPRINT, the tree and the map count every message of the check at its place, the advices too (as built, BP-S19). So the demo recipe will show a "!" and a count of 1 at the tier 2 of ResFinder. This can read as a fault, although it is only information.

- (a) Keep it as built. Every message counts, and the "!" means "something to read here".
- (b) Count only errors in the tree and on the map. Advices are still listed in the Problems tab and in the Alerts panel.
- (c) A separate mark for advices (for example "i" instead of "!").

Recommendation: (c). The place stays visible, and it does not look like an error. (b) is simpler, but then an advice is easy to miss.

For now the build counts it as built (a); this question can change it later.

Your answer: ______

### 243. A small function retired with the old BLUEPRINT code (ADR-074)

Asked 2026-12-17. When the old BLUEPRINT code was removed (D-1140, merged), the function `get_plot_ids_in_group` went with it. It listed the plot ids of an analysis group.

The deployment guide described it as a function an operator could call. No code of the app called it, only its tests. No decision named it.

- (a) Retire it, mark ADR-074 superseded on that point, and keep the deployment guide without it (as merged now).
- (b) Bring it back in `libs/utils/src/utils/recipe_structure.py` (where the other two kept functions moved), with its test and the guide's line.

Recommendation: (a). It has no user and no caller, and the recipe structure functions already give the same information.

Your answer: ______

### 244. BLUEPRINT: going from a problem to the place that fixes it (D-1394)

Asked 2026-12-17. With the Problems tab removed (your answer to 239, D-1394), its "Open" button is gone too. That button took you from a problem straight to the form of the place that fixes it.

Problems are now shown only in the Alerts panel on the left. You can still find the place in the tree (which shows a count) or on the map (which shows a "!").

- (a) Keep it so. Find the place by its count in the tree or its "!" on the map.
- (b) A click on a BLUEPRINT line in the Alerts panel opens the place that fixes it.
- (c) A click on a "!" on the map opens the place (today a click on a dot already selects it, so this may already be nearly enough).

Recommendation: (b). The Alerts line says what is wrong, and one click there takes you to the right form, as the old button did.

Your answer: ______

## Counts

2026-12-17, latest: open questions 5 (240, Exploration reaching a table no plot reads; 241, the kinds of table the BLUEPRINT add-table button adds; 242, whether an information line counts as a problem on the BLUEPRINT map and tree; 243, the function get_plot_ids_in_group retired with the old BLUEPRINT code; 244, going from a BLUEPRINT problem to the place that fixes it). Before that: open questions 4 (240, 241, 242, 243). Answered and recorded: 239 (D-1394 to D-1396). Before that: 2026-12-17, earlier: open questions 3 (239, 240, 241). Before that: 2026-12-17, later: open questions 1 (239, the BLUEPRINT map in the centre). Before that:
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
