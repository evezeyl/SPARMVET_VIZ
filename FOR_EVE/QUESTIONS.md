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

### 245. A recipe with tables and no plot (D-1401): three details before the build

You decided that a recipe with tables and no plot is allowed. A survey of the code found what refuses such a recipe today: the recipe check (T09), HOME's check, Restore and Import of a session, and BLUEPRINT's export for HOME. All of these change to accept it. Three details are not covered by your answer:

1. Gallery examples. A Gallery example is a picture of a plot, and the Gallery has its own rule that every example has exactly one group with one plot.
   - a: keep that rule: Gallery examples always have a plot. The new freedom is for recipes only.
   - b: allow Gallery examples without a plot too.
   - Recommendation: a. A Gallery example without a picture has nothing to show.
2. How a recipe says "no plots".
   - a: the `analysis_groups` key may be left out.
   - b: write `analysis_groups: {}` (empty).
   - c: both are accepted.
   - Recommendation: c. Leaving it out is the simplest for a tables-only recipe, and an empty mapping is what a recipe looks like after its last plot is deleted in BLUEPRINT.
3. An empty group (a group with no plot) in a recipe that has other groups with plots.
   - a: refuse it, with a plain line. A group exists to hold plots, and an empty tab in HOME would confuse.
   - b: allow it, and show an empty tab.
   - Recommendation: a.

The words HOME and the export show for a recipe without plots are PROVISIONAL; you correct them on the screen.

Your answer: ______

### 246. Clicking a BLUEPRINT problem from HOME's Alerts panel (D-1407): which way to go

Today a click on a BLUEPRINT line in HOME's Alerts panel opens its place only while BLUEPRINT is the open user space. The app has no way to switch the user space from a click. Building one would be a new link between user spaces, which earlier decisions avoid: user spaces stay independent.

1. Options:
   - a: Keep it as built. From HOME the BLUEPRINT lines are plain text, and the user opens BLUEPRINT first, then clicks the line. Pro: simple, spaces stay independent. Con: one extra click.
   - b: A click on a BLUEPRINT line in HOME opens BLUEPRINT at that place. Pro: direct. Con: a new link between user spaces; more code and tests.
   - c: Keep a), and add a short note on the line in HOME ("open BLUEPRINT to go to it"). Pro: the user knows what to do. Con: more words in the panel.
2. Recommendation: c. It keeps the spaces independent and tells the user the step.
3. Note: a reviewer is checking whether the app already has a way to switch user spaces. If it has one, this question may change.

Source: the BLUEPRINT problem-click work, D-1407.

Your answer: ______

### 247. The Tables list in HOME: four behaviours built by the nearest rule (D-1397, D-1398)

The Tables list in HOME's left panel lets the user pick any table, also one that no plot reads. Where the decisions did not say what happens, the nearest rule was built. Each point below needs your yes or a change.

a) A plot tab is open and the user picks a table that a plot reads.
   - What the user sees today: the open plot stays above, and the data of the picked table shows below. The plot then belongs to another table than the data below it, and no label says so. This could mislead.
   - Options: (i) show the plot that reads the picked table above it (if several plots read it, the first one); (ii) show the empty plot area "No plot shown for this table", as for a table no plot reads; (iii) keep it as built and add a label "The plot above shows <plot name>, not this table".
   - Recommendation: (ii). It is simple and never puts a plot next to data it does not come from. If you prefer (i), it is closer to "a plot tab shows its own table".

b) T3 is greyed for ANY picked table, not only for a table that no plot reads.
   - What the user sees today: T3 is the Result data of a plot. A table on its own has none, so the "Table to view" strip reads T3 as T2.
   - Recommendation: keep it as built.

c) In "Source", the app lists the source tables that feed the picked table (read-only).
   - Recommendation: keep it.

e) A click again on the tab of the plot that is already open does not end the pick, because the tab does not change. The user may expect it to go back to the plot's own table.
   - Options: (i) a click on the open tab ends the pick; (ii) a small "Back to the plot's table" link next to the list.
   - Recommendation: make the click on the open tab end the pick, which is easy to find. The link is the alternative if you want the step to be visible.

Source: the review of the Tables list, merge 25dbe30a (D-1397, D-1398). Two further points follow decisions and are not asked: Audit mode shows a note and nothing is saved or exported; the gate is interactivity_enabled.

Your answer: ______

## Counts

2026-12-17, latest: open questions 3 (245, a recipe with tables and no plot, D-1401: three details; 246, a click on a BLUEPRINT problem from HOME, D-1407; 247, the Tables list in HOME, D-1397 and D-1398). Before that: 2026-12-17, same day: open questions 1 (245, a recipe with tables and no plot, D-1401: three details). Before that: open questions 0. Answered and recorded: 240 to 244 (D-1397 to D-1407). Before that: open questions 5 (240, Exploration reaching a table no plot reads; 241, the kinds of table the BLUEPRINT add-table button adds; 242, whether an information line counts as a problem on the BLUEPRINT map and tree; 243, the function get_plot_ids_in_group retired with the old BLUEPRINT code; 244, going from a BLUEPRINT problem to the place that fixes it). Before that: open questions 4 (240, 241, 242, 243). Answered and recorded: 239 (D-1394 to D-1396). Before that: 2026-12-17, earlier: open questions 3 (239, 240, 241). Before that: 2026-12-17, later: open questions 1 (239, the BLUEPRINT map in the centre). Before that:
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
