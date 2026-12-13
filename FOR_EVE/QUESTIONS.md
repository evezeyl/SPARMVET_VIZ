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

## Counts

2026-12-13, after the answers: open questions 2 (196, asked 2026-12-12; it waits for the hyphen test of channel M761; 220, asked 2026-12-13, the figshare labels and the ANT(3'') step). Answered and recorded on 2026-12-13: 192 to 195 and 197 to 210 (ledger D-1290 to D-1310); 211 to 214 (ledger D-1311 to D-1314); 215 to 219 (ledger D-1315 to D-1331, D-1330 for 218; 216 with C9 changed by D-1325). Answered earlier: 161 (with 162 and 179) on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
