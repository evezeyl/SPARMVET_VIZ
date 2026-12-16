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

### 231. The release with the Claude helper library packed as a zip: three small points (OPEN, not urgent)

Built as you decided (D-1350): the library ships as `anthropic.zip` and is loaded from it; real Linux and source builds hold it; 30 new tests. Not yet run on Windows or in the container: those runs wait until you have finished testing the app. Report: `tmpAI/reports/release_anthropic_zip_2026-12-16.md`.

1. A test rule (rule 6 of `app/tests/test_import_boundary.py`) now allows `release/isolation_report.py` to import the library, inside one function, only to check that it loads in the built release. Options: (a) accept; (b) refuse and check the load another way. Recommendation: (a).
2. The uv way now starts with two uv commands (`uv sync --no-install-package anthropic`, then `uv run --no-sync`), so that uv does not unpack the library on your computer. Nothing for you to do; say if you object.
3. The first use of the helper is about 3 seconds slower when the library is read from the zip. Options: (a) accept; (b) also ship the compiled files, which makes the release a bit bigger. Recommendation: (a), the helper is off in the release.

Older finding, separate: in the uv way 18 paths of the `statsmodels` test data are about 144 characters, over the 135 limit of the Windows zip; it is not fixed by this work and would matter only on Windows with a deep folder. A task will hold it unless you say otherwise.

Your answer:

### 232. Dummy data: choices the builder made that no decision covers (OPEN, not urgent)

Built and merged (D-1352 to D-1359): the command `python -m test_lab.dummy` and the new block of the Synthetic Data panel in TEST_LAB. Report: `tmpAI/reports/dummy_data_shared_ids_2026-12-16.md`. Each point below works now as described; say only where you want it different.

1. The list "real id -> fake id" holds your real ids, so it is a separate file, `dummy_id_map.tsv`, written only when you ask (`--keep-id-map`, or a tick box on the screen); the record file of a run (`dummy_data.yaml`) holds no real value. Consequence: to reuse the same fake ids later (`--ids-from`), you must ask for the list in the FIRST run. Options: (a) keep; (b) always write the list. Recommendation: (a).
2. A column where every line has its own value (free text, comments, names) is copied whole, lines shuffled: this follows from "every distinct value at least once" (D-1357), and the list of real columns shown before Generate says so. Real text then goes into the dummy file. Options: (a) keep, you set such a column to "invented" yourself; (b) such a column is invented by default. Recommendation: (b) is safer for files you share; (a) follows your decisions as written.
3. An "invented" column gets whole numbers, decimals or dates within the real smallest and largest value (so these two real values show), other columns `<column>_001`, `<column>_002`, ...; the share of empty cells is kept. Options: (a) keep; (b) another range. Recommendation: (a).
4. An empty cell counts as one value, so at least one empty cell stays. The file has as many lines as the original unless you set `--lines FILE N` (screen: "Lines to make"). Recommendation: keep.
5. Limits: a group of linked columns needs at least two columns, a column has one role (id, invented or one group), the screen offers 3 groups per file and reads UTF-8 only; output files are named `<name>_dummy` with the same separator.

Your answer:

*Note (not a question):* Restore does not judge the recipe of a session's copy (it checks the copy's bytes and the save's hash). A copy that holds the removed `audit_steps` key is refused by the gate when HOME opens it and by the engine at a build, with a plain line that names the new form; so it is not silent and it changes no result. The user may first see "restored" and then the refusal. (Follow D-1296: a session file whose audit steps do not match their hash, or that has no hash, is refused at restore.)

## Counts

2026-12-16, night: open questions 2 (231, 232; not urgent). Before that:
2026-12-16, evening: open questions 1 (231, asked 2026-12-16, the release with the packed library; not urgent). Before that:
2026-12-16, latest: open questions 0. Answered and recorded: 230 (D-1356 to D-1359). Before that:
2026-12-16, later: open questions 1 (230, asked 2026-12-16, the route for dummy data). Before that:
2026-12-16: open questions 0. Answered and recorded on 2026-12-16: 196 (D-1345 to D-1349) and 229 (D-1350, D-1351). Before that:
2026-12-15, latest, with 229: open questions 2 (196, waits for Eve; 229, asked 2026-12-15, the Windows release long paths). Before that:
2026-12-15, latest: open questions 1 (196, asked 2026-12-12; the names study is done and the question now holds five numbered points with recommendations; it waits for Eve). Earlier on 2026-12-15: open questions 1 (196, rewritten with the first test results). Answered and recorded on 2026-12-15: 225 to 228 (ledger D-1338 to D-1342). Earlier state:
2026-12-14, earlier: open questions 5 (196; 225; 226; 227; 228, asked 2026-12-14, the import switches). Earlier state, 2026-12-14: open questions 4 (196; 225; 226; 227, asked 2026-12-14, the name of the import control). Earlier state, 2026-12-14, later: open questions 3 (196; 225; 226, asked 2026-12-14, a duplicate session at save). Earlier on 2026-12-14, in the evening: open questions 2 (196, asked 2026-12-12, waits for the hyphen test of channel M761; 225, asked 2026-12-14, the samples removed after a metadata update). Earlier on 2026-12-14, after the answers: open questions 1 (196, asked 2026-12-12; it waits for the hyphen test of channel M761). Answered on 2026-12-14: 220 to 224 (ledger D-1332 to D-1337). Earlier, 2026-12-13, open questions were 6 (196, asked 2026-12-12; it waits for the hyphen test of channel M761; 220, asked 2026-12-13, the figshare labels and the ANT(3'') step; 221, asked 2026-12-14, the import switch; 222, asked 2026-12-14, the samples removed in the report; 223, asked 2026-12-14, the fingerprints of the output files at import; 224, asked 2026-12-14, saving the session at a Reshuffle). Answered and recorded on 2026-12-13: 192 to 195 and 197 to 210 (ledger D-1290 to D-1310); 211 to 214 (ledger D-1311 to D-1314); 215 to 219 (ledger D-1315 to D-1331, D-1330 for 218; 216 with C9 changed by D-1325). Answered earlier: 161 (with 162 and 179) on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
