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

*248.0 answered (ledger D-1417 to D-1419); the study is being revised; 248.1 to 248.6 will be put back with only what is still open.*

Today tier 3 steps live only in a plot entry, so a table that no plot reads cannot have its own last steps. The study is `.claude/design/studies/t3_without_plot_2026-12/DESIGN.md` (on dev, commit 24e34e48). Four options:

- A) `tier3` on the table itself.
- B) a table result entry, `tables:` next to `plots:` in a group.
- C) tier 3 moved off the plot onto the table; plots only read it.
- D) no new key: the table's tier 2 is its last tier (correct today, because no other step reads the tier 2 of a table no plot reads).

Recommendation: B. Its counter-argument: D is simpler and enough today.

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

248.1 Which option: A, B, C or D?
   Your answer: ______

248.2 If B: the key. `tables:` beside `plots:` (the study's proposal), one `results:` mapping with a kind, or a plot entry without drawing keys?
   Your answer: ______

248.3 If B: may a table entry exist without tier 3 steps, only to show the table as a tab of a group, or only with steps (D-1410 "no empty entry")?
   Your answer: ______

248.4 If B: does D-1409 read as "a recipe with no results (no plot and no result table) leaves analysis_groups out"?
   Your answer: ______

248.5 If A or B: may a table that a plot reads also have its own result table (a summary beside its plot)? The study proposes yes under B.
   Your answer: ______

248.6 If B: in Exploration, a table picked in the Tables list that has two table entries: what does T3 show? The study proposes T2, with one sentence naming the entries, which are opened by their tab.
   Your answer: ______

Recipes with tables and no plot (RECIPE-TABLES-NO-PLOT) wait for 248.4, which says how D-1409 reads.

## Counts

2026-12-17, latest: open questions 1 (248, where a recipe writes the tier 3 steps of a table no plot reads, D-1410; 248.0 answered, D-1417 to D-1419; 248.1 to 248.6 are being revised; RECIPE-TABLES-NO-PLOT waits for 248.4). Answered and recorded: 245 to 247 (D-1408 to D-1416, D-1420). Before that: 2026-12-17, latest: open questions 2 (247, points b, c and e of the Tables list, D-1397 and D-1398; 248, where a recipe writes the tier 3 steps of a table no plot reads, D-1410, six sub-questions; RECIPE-TABLES-NO-PLOT waits for 248.4). Answered in the file, not yet in the ledger lines of this count: 245 and 246, and 247 point a. Before that: 2026-12-17, latest before: open questions 3 (245, a recipe with tables and no plot, D-1401: three details; 246, a click on a BLUEPRINT problem from HOME, D-1407; 247, the Tables list in HOME, D-1397 and D-1398). Before that: 2026-12-17, same day: open questions 1 (245, a recipe with tables and no plot, D-1401: three details). Before that: open questions 0. Answered and recorded: 240 to 244 (D-1397 to D-1407). Before that: open questions 5 (240, Exploration reaching a table no plot reads; 241, the kinds of table the BLUEPRINT add-table button adds; 242, whether an information line counts as a problem on the BLUEPRINT map and tree; 243, the function get_plot_ids_in_group retired with the old BLUEPRINT code; 244, going from a BLUEPRINT problem to the place that fixes it). Before that: open questions 4 (240, 241, 242, 243). Answered and recorded: 239 (D-1394 to D-1396). Before that: 2026-12-17, earlier: open questions 3 (239, 240, 241). Before that: 2026-12-17, later: open questions 1 (239, the BLUEPRINT map in the centre). Before that:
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
