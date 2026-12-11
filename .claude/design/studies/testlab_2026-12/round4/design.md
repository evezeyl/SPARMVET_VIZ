# TEST_LAB: design (study round 4, revision 3, 2026-12-10)

Author: panel architect and developer, Checker persona (Opus). A proposal on the points no decision covers; the decided points are marked with their ledger lines. Written on the model of the BLUEPRINT design (`tmpAI/panel/blueprint_testlab_study/round2/design.md`, revision 6) and fitted to its build plan (section 12 there).
Revision 3 folds in Eve's answers D-1184 to D-1192 (items 128 to 136 of `FOR_EVE/QUESTIONS.md`); it replaces revision 2 (commit 4a090ae9). Section 16 holds the questions that are open now.
Tags: **DECIDED (D-number)** = a ledger line taken by Eve; **CONFIRM** = an ADR, a rule or a record with no ledger line, or a reading Eve should confirm; **PROVISIONAL** = my proposal on a point no decision covers (she reads it; nothing is built on it as if decided); **OPEN** = a question for Eve (section 16).
Evidence labels: **verified** (read at file:line, or run), **reasoned**, **assumed**. Scratch scripts and outputs (run with `./.venv/bin/python`, not repository code): `tmpAI/panel/testlab_study/scratch/round4/` (`trim_rule.py`, `encodings.py`, `excel_read.py`, `clean_proto.py`, `home_lookalike_shipped.py`, `dummy_proto.py`, `field_suggest_probe.py`, each with a `.out`; `rev2/header_cases.py`); revision 3 adds `tmpAI/testlab_rev3/` (`make_xlsx.py`, `read_xls.py`, `read_xls_text.py`, `read_xls.out`, `read_xls_text.out`, and the `.xls` they read, made from the `.xlsx` with LibreOffice 26.2, `/opt/libreoffice26.2/program/soffice --headless --convert-to xls`). No repository file but this one was changed. `tmp.md` and `USER_DIRECTORY/` were not read.
Governing lines read in the ledger: D-1147, D-1156 to D-1166, D-1175 to D-1192, D-1133 to D-1137, D-1142, D-1148, D-0707, D-0923, D-0951, D-0996 (through D-1161), D-0593 to D-0597, D-0225, D-0968, D-0970, D-1022, D-0205 (through D-1159). Rules: `rules_runtime_environment.md` section 4 (Clear Lines), `rules_test_lab.md`, ADR-084, ADR-071, ADR-093, ADR-045, ADR-099 point 16.

---

## 0. Flags first: what reconsiders a decided point, and verified findings

| # | Finding | Evidence | Touches |
|---|---|---|---|
| F1 | ADR-084 section 6 ("ID cleaning steps baked into `tier1:`") is replaced: an id is corrected in a copy of the FILE, never as a recipe step. HOME completes the ids at the read, before tier 1, so a renamed id written as a tier-1 step leaves the sample twice (`S009` twice, one row empty). | verified by run (round 2, `scratch/round2/architect/tier1_after_completion.py`) | **DECIDED D-1175**; ADR-084 section 6 and `developer_workflow.md:136-142` to be marked superseded (CONFIRM: record work, TL-D) |
| F2 | ADR-084 section 5 (one key, two files, pairwise) is replaced by a check over a SET of files. What stays of section 5: one id column per file; composite keys stay BLUEPRINT's. Every function of `libs/id_reconciliation` is kept, each replaced inside TEST_LAB by a named successor (10.2, 10.3); the old modules, and the library when empty, are removed after the successors' tests pass. ADR-084 section 2 (its own library) is then superseded. | `core.py` takes two lists (`reconcile(ref_ids, target_ids)`, `core.py:37`) | **DECIDED D-1147, D-1160, D-1175, D-1187**; ADR-084 sections 2 and 5 superseded (CONFIRM: record work, TL-D) |
| F3 | ADR-084 section 1 (stateless toolbox) is KEPT: the decisions of a run live in the browser session while the run lasts and are written into a decision record the user downloads; a later run reuses them only when the user gives that record back and says yes. Nothing is kept by the app between runs. | ADR-084 note "Recipe reuse caching: none ... User loads a saved recipe manually" (`architecture_decisions.md:4088`) | ADR-084 section 1 kept; D-1179, D-1180 |
| F4 | Fuzzy (edit-distance) matching paired unrelated samples: `S011` with `S001` at 0.75, above the 0.7 the old screen pre-accepts (`test_lab_handlers.py:267`); the standard library's `difflib` gives the same 0.75. It is kept (D-1187) in a safe form (5.9): a suggestion only, never preselected, never in bulk, never applied without the user, with this risk shown. Whether it runs only on request or always: OPEN Q1. | verified by run (inventory 3.2; `difflib.SequenceMatcher` run 2026-12-10) | **DECIDED D-1187**; **OPEN Q1** |
| F5 | Characters inside a value that look like a space or are invisible (no-break and other Unicode spaces, zero-width space, a byte-order mark inside a value, soft hyphen, word joiner) are never removed silently: each kind is shown with its count, offered already ticked, can be unticked, and everything done is in the change table. At the ends of a cell they go with the trim. HOME's strip does not remove the invisible ones (`trim_rule.out`). | verified (`trim_rule.out`) | **DECIDED D-1186, D-1192, D-1176** (D-0707 and D-1161 reconsidered in part by D-1186) |
| F6 | Python's `str.strip()` and HOME's `strip` (Polars `str.strip_chars()`, `declared.py:117`) differ: Python also removes U+001C to U+001F. TEST_LAB trims with the same Polars call (25 code points, listed in `trim_rule.out`), so "a space at the end" means the same in TEST_LAB and HOME. | verified by run over every code point (`trim_rule.py`) | D-1176; one authoritative way |
| F7 | The current Excel conversion changes values silently and stops on an empty sheet: 1 in a number column is written `1.0`; an id shown `001` (stored 1, format `000`) is written `1`; an 18-digit number is written `123456789012345696`; one empty sheet makes the whole workbook fail (`NoDataError`, `reformatter.py:69` reads all sheets at once). | verified by run (`excel_read.out`, `excel_reformatter.out`) | bug (D-1147: bugs are fixed); principle 2 |
| F8 | HOME on `dev` (branch `task/id-encoding-fixes` merged, a23b0281 and 489fe664): a UTF-16 or Windows-1252 file is refused before the column check, naming the encoding and a byte position; `duplicate_ids` gives file lines. Still missing: the LINE of the first bad byte; `Å1` with a separate accent mark (NFD) and `Å1` (NFC) are two ids and the repeat check says nothing; a file decoded twice (`TromsÃ¸`) is read silently. The detector lives in `ingestor.py` (`_utf16_guess` `:130`, `check_text_encoding` `:140`); TL3 moves it to `utils.text_encoding` so TEST_LAB uses the same one (6.2). | verified: `git merge-base --is-ancestor b1036c2a dev`; read `ingestor.py:130-262`; `encodings.out` | **DECIDED D-1190, D-1164, D-1178** |
| F9 | Old `.xls` files can be converted with a library already in the venv: `fastexcel` 0.20.1 (the calamine reader; polars `read_excel(engine="calamine")` uses it) reads an `.xls` made by LibreOffice: sheet names with `ø`, `æ ø å` in values, dates, an empty sheet (per sheet, `raise_if_empty=False`). It does NOT give Excel's display formats: a number stored 1 and shown `001` is read `1`, with nothing that says it was shown otherwise; an 18-digit number comes as `123456789012345696` (Excel stores 15 digits, as for `.xlsx`). `xlrd` is not installed; `openpyxl` does not read `.xls`. `libs/test_lab/pyproject.toml` does not declare `fastexcel` (it is declared by `libs/ingestion/pyproject.toml:12` and the root `pyproject.toml:16`). | verified by run (`tmpAI/testlab_rev3/read_xls.out`, `read_xls_text.out`); read `pyproject.toml` files | **DECIDED D-1189 (d)**; the lost display format: **OPEN Q3**; the packaging line: **OPEN Q4** |
| F10 | D-1163 moves the scaffold to BLUEPRINT with four defects that BLUEPRINT's slice S11c would copy "equal before and after": a numeric-looking id column (`001`) is suggested `Int64`; a text value after row 100 crashes the suggestion (`pl.read_csv(n_rows=100)`, `bootstrapper.py:79`); a column named `id`, `sample_id` or `isolate_id` is marked `is_entity_id` by its name (`bootstrapper.py:19, 89`); the join key is `sample_id` when left empty (`scaffolder.py:39`, `test_lab_handlers.py:341, 423, 425`). All four are fixed in the move (11.1). | verified by run (`field_suggest_probe.out`) and read | **DECIDED D-1188, D-1181, D-1163**; bug (D-1147); changes the proof of BP-S11c |
| F11 | TEST_LAB's screen is placed by HOME's page router (`home_theater.py:1528-1531`, `dynamic_tabs`) and its sidebar texts are written in HOME's file (`home_theater.py:2790-2800`, `:3096-3161`). The design keeps the router (it places every user space) and moves the texts to TEST_LAB's own package. | verified (read) | D-1136 by analogy (CONFIRM) |
| F12 | A suggestion "use the metadata's form" picked `S010<U+200B>`, carrying the invisible character into every file; `Å7` (NFD) and `Å7` (NFC) look identical in a table. So a suggested value is always a cleaned form, and every value is shown with its invisible characters spelled (`S010<U+200B>`, `A<U+030A>7`). | verified by run (`clean_proto.out`) | D-1160, D-1177; principle 2 |
| F13 | After empty lines are dropped (D-0707), HOME's repeat check on the copy reports copy lines (152, 153) for rows that are lines 153, 154 of the original. The change table keeps both numbers. | verified by run (`clean_proto.out`) | D-0707 |
| F14 | The anonymiser's hash mode is not anonymous for structured ids: the code is the first 8 hex characters of SHA-256 of the id alone, with no secret (`anonymiser.py:40, 47-48`), so anyone with a list of candidate ids (`S0001` to `S9999`) recomputes it; 8 hex characters (32 bits) can also give two ids the same code. Its custom mode accepts `{original}` in the format (`anonymiser.py:52-54`), which writes the real id into the "anonymised" one. | reasoned from the code (read, not run) | **DECIDED D-1187** (kept safely); the hash form: **OPEN Q2** |
| F15 | `app/tests/test_id_cleaning_steps_reach_a_recipe.py` asserts the behaviour D-1175 retires (id steps written into a recipe through the scaffold). It is removed with the code. | verified (read, lines 1-12) | D-1175; principle 5 |
| F16 | Every header the trim or an invisible-character fix would change is shown at the trim step, header by header, with "keep as in the file"; two headers equal after the trim are an item. Reason (measured on `dev`): `country<U+200B>`, or a byte-order mark at the start of the second header, makes HOME refuse with "Column(s) ['country'] declared ... not found"; `country` and `country␠` side by side: HOME reads `country` and leaves `country␠` out without a refusal. | verified by run (`rev2/header_cases.out`) | **DECIDED D-1189 (a)** |

---

## 1. What TEST_LAB is for, and each function (DECIDED D-1147, D-1162, D-1175, D-1187)

TEST_LAB helps a person prepare data for HOME: check the ids of a set of files, correct them in copies, convert files to the right format, check that HOME can use them, and make dummy data for testing and for AI without real data (D-1162). HOME's own checks stay as a second check (D-1162). Every function is kept, grouped so that it is usable (D-1187); code that did a job twice goes (D-1175).

| Group on screen | Function | Today (as built) | The design | Tag |
|---|---|---|---|---|
| Prepare and check files | Set check of ids and fields | a pairwise id tool for two files (`libs/id_reconciliation`, screen `test_lab_handlers.py:58-315`) | the set check over 1 to N files, ids and fields (section 5) | DECIDED D-1147, D-1160 |
| Prepare and check files | Cleaning assistant | the pairwise tool writes one global step per column (`core.py:163-175`) | items, decisions, copies, change table, id change table, decision record (section 5) | DECIDED D-1160, D-1161, D-1175, D-1179, D-1180, D-1186, D-1192 |
| Prepare and check files | Similar spellings (fuzzy) | `fuzzy_match_batch` (`matcher.py:29`), pre-accepted at 0.7 | a suggestion only, never applied without the user (5.9) | DECIDED D-1187, D-1193 |
| Prepare and check files | Format conversion | `reformatter.py` (values changed, F7), `extractor.py` (no caller) | one reader per format family and one writer; the encoding named by the user; `.xls` too (section 4) | DECIDED D-1162, D-1164, D-1189 |
| Prepare and check files | Usable in HOME | none (HOME's Data Import does it at upload) | HOME's own Data Import check and id report, run on the copies (section 7) | DECIDED D-1162 |
| Dummy data | Dummy data from a recipe, from files, or from a header line | `aqua_synthesizer.py` (resamples ids, global seed, ids named after the column, key guessed from names) | one generator, one id set, seed shown and saved, errors with an answer key, no column role guessed from a name (section 8) | DECIDED D-1159, D-1162, D-1181, D-1187 |
| Anonymise | Replace ids before sharing, and put them back | `anonymiser.py` (one file on screen, missing id crashes, codes depend on row order, unkeyed hash, `build_deanon_steps` writes a recipe step) | kept, fixed, on the prepared copies of a set; pseudonymisation said plainly; putting the ids back is a file tool (section 9) | DECIDED D-1175, D-1187; hash form OPEN Q2 |
| Stack batches | Stack the result files of several batch runs; remove the rows of an id repeated because a poor sample was rerun | none | stack of the batches' tab-separated files, one batch kept per repeated id chosen by the user, a record (section 17) | DECIDED D-1211, D-1213 to D-1221, D-1223, D-1224 |
| Recipe ids | Two recipes with the same id | the script `assets/scripts/check_recipe_ids.py` only | the same check in TEST_LAB, one function shared with the script (10.3) | DECIDED D-0923, D-1187 |
| (moves out) | Scaffold: a recipe from data files | `scaffolder.py`, `bootstrapper.py`, two scripts (output does not load, F10) | moves to BLUEPRINT, one scaffolder (section 11) | DECIDED D-1163, D-1181, D-1188 |

The order of the user's work (PROVISIONAL, follows D-1162): (1) files in, encoding and format named; (2) automatic cleaning, counted; (3) characters inside values, offered ticked; (4) decide the items; (5) check against a recipe of this app (optional); (6) write the copies; then, if needed, anonymise the copies or make dummy data. Dummy data, Anonymise and Recipe ids are also entries of their own.

---

## 2. The core without Shiny

### 2.1 Layers (PROVISIONAL, inside Clear Lines and D-1136, D-1137)

```
libs/utils (Tier 1, pure: standard library, polars, pyyaml)
  value_variants   NEW  the shared function: groups of values that differ only by a named kind; the words; values shown with invisibles spelled  (HOME and TEST_LAB)
  text_encoding    MOVED (TL3, from ingestor.py)  is this text UTF-8; UTF-16 and Windows-1252 guesses; byte-order marks; the first byte that does not decode, with its byte and line; how a line reads in a named encoding  (one detector: HOME and TEST_LAB)
  id_completion    CHANGED  build_report also reports the look-alike groups (HOME's warning, D-1178)
  recipe_ids       MOVED (TL12, from assets/scripts/check_recipe_ids.py:32-60)  recipe files of a folder, the id of a file, the duplicate check  (the script and TEST_LAB)
  field_suggest    (BLUEPRINT S11c; with the rule of 11.1)  type suggestion from all rows read as text
  example_data, path_length, recipe_loader   (exist; reused)
libs/test_lab (Tier 2: utils only of the repository's libraries)
  reading          NEW  TSV, CSV, XLSX, XLS read as text cells with the original line of each row; the encoding the user names; Excel display formats (.xlsx); the automatic tier with counts
  cleaning         NEW  findings and items over a set, the characters-inside-values fixes, similar spellings, decisions, revert, apply, the copy, the change table, the id change table, the decision record, replay
  dummy            NEW  replaces aqua_synthesizer (CLI removed)
  anonymiser       CHANGED  pseudonymisation codes, the mapping, putting the ids back
app/shared (Tier 3, DECIDED D-1137; created by BLUEPRINT S7)
  file_check       NEW (extracted)  HOME's Data Import check of one file for one or more tables, without session code; HOME calls it, TEST_LAB calls it
app/testlab (Tier 3, Shiny)   imports libs and app.shared only
  handlers.py (wiring), services.py (pure: the run state, the usable-in-HOME check, the zip), words.py (the texts of the screen and of its two side panels)
app/src/server.py   builds TestLabSettings (the recipes this app offers, the flag, the path budget) and hands it to app/testlab; HOME's router places the screen
```

### 2.2 Where each piece lives, checked against Clear Lines (`rules_runtime_environment.md` section 4)

| Piece | Place | Imports | Legal? |
|---|---|---|---|
| `value_variants`, `text_encoding`, `recipe_ids` | `libs/utils` | `unicodedata`, `re`, `codecs`, `pathlib`, `yaml` | yes (Tier 1; pyyaml is declared by utils) |
| look-alike groups in `IdReport` | `libs/utils/src/utils/id_completion.py` | `value_variants` | yes |
| `reading`, `cleaning`, `dummy`, `anonymiser` | `libs/test_lab` | utils, polars, openpyxl, fastexcel (F9: declared, D-1196), pyyaml, `difflib`, `hmac`, `secrets` (standard library) | yes (Tier 2) |
| `file_check` | `app/shared` | ingestion (`ingest_file`), utils | yes (Tier 3, D-1137) |
| screen, services, words | `app/testlab` | libs, `app.shared`, shiny | yes |

**Why the shared function is in utils and the cleaning in test_lab:** HOME needs only the groups and the words, which are pure text work (no Polars, no files). The cleaning reads files, decides and writes: TEST_LAB's own work. HOME never imports `test_lab` (D-0595, D-0596: no cleaning in HOME). Similar spellings are TEST_LAB's only (HOME never warns on them), so they live in `test_lab.cleaning`, with `difflib` (standard library): `rapidfuzz` leaves with `id_reconciliation`, no new dependency.

**Why `file_check` is extracted rather than written again:** HOME's Data Import already defines "this file can be the data of this table": the format by suffix (`_format_refusal`, `data_import_check.py:130`), one full read with HOME's own code (`ingest_file`, `ingestor.py`, which also checks row widths and, since a23b0281, the encoding), the repeated-id refusal of the metadata (`_repeated_metadata_ids`), and the same check for every table reading the same file. These are the session-free part of `_check_one` (`data_import_check.py:279-335`). A TEST_LAB copy would be a second rule that can disagree. The session parts stay HOME's: the identical-metadata refusal (D-1020), the metadata-update rule (S7, D-0985), the count of files per Apply.

### 2.3 The import rules (PROVISIONAL; added to BLUEPRINT's boundary test, BLUEPRINT design 1.6)

1. `app/testlab/**` and `libs/test_lab/**` import nothing from `app.modules`, `app.handlers`, `app.src` (they get the settings as a value).
2. `libs/test_lab/**` imports only `utils` of the repository's libraries (the named exception for `ingestion` stays in the rule but is not used; `transformer`, `viz_factory`, `blueprint_arch`, `connector` stay forbidden).
3. HOME's files import nothing of `test_lab` or `app.testlab`; the composition root (`server.py`) may import `app.testlab`.
4. With the flag off, neither `test_lab` nor `app.testlab` is in `sys.modules` after a start (ADR-071, positive inclusion).

Today's exceptions, removed by TL10: `test_lab_handlers.py:29` imports `app.modules.error_notice` (moves to utils in BLUEPRINT S7); `server.py:28` imports `app.modules.test_lab_studio`.

### 2.4 One way for each thing (PROVISIONAL)

| Thing | The one way | What is retired |
|---|---|---|
| decide that two values are the same written differently | `utils.value_variants` | the pattern code of `id_reconciliation` (10.2) |
| propose similar spellings | `test_lab.cleaning.similar_spellings` (`difflib`) | `fuzzy_match_batch`, `rapidfuzz` (10.3) |
| trim a cell | Polars `str.strip_chars()`, the call of HOME's strip | Python `strip` (F6) |
| read a user's file into text cells | `test_lab.reading` (openpyxl for `.xlsx`, for its display formats; fastexcel for `.xls`; one cell-to-text rule for both, 4.3) | `reformatter.py`, `extractor.py`, `pl.read_csv(n_rows=100)` in three places |
| write a TSV | `test_lab.cleaning.write_copy` (UTF-8, LF, no BOM) | `write_csv` in `reformatter.py:84, 119`, `aqua_synthesizer.py` |
| say whether HOME can use a file | `app.shared.file_check` (HOME's own) | none existed |
| say which encoding a text file is in | `utils.text_encoding` (HOME's detector, moved, not copied) | `_utf16_guess` and the detection in `check_text_encoding` leave `ingestor.py` (ingestion keeps its exception words) |
| check two recipes with one id | `utils.recipe_ids` | the body of `check_recipe_ids.py` (the script keeps its command line and calls utils) |
| write an example-data file | `utils.example_data.example_data_text` (exists) | the scaffold's own (`bootstrapper.py:223-224`) |
| make dummy data | `test_lab.dummy` | the AquaSynthesizer class and CLI |
| start a recipe from files | BLUEPRINT (D-1163) | `scaffolder.py`, `bootstrapper.py`, two scripts |

---

## 3. The screen: what the user sees at each choice (PROVISIONAL; words read by Eve in slice TL-W)

### 3.1 Layout

```
+---------------------------------------------------------------------------------------------------+
| TEST LAB   Prepare files for HOME   [Prepare and check files] [Dummy data] [Anonymise] [Recipe ids]|
| 3 files read. Cleaned automatically: 14 end spaces, 1 byte-order mark, 157 Windows line ends,     |
| 3 empty lines. Inside values: 2 kinds offered (ticked). 4 items to decide (2 decided).            |
| Nothing is written until every item is decided.                                                    |
+---------------------+---------------------------------------------------+-------------------------+
| < LEFT (foldable)   | CENTRE                                            | RIGHT (foldable) >      |
| 1 Files             | Item 3 of 6: only capitals differ (ids)           | Your decisions (2)      |
|   meta.tsv  UTF-8   |  S010           metadata.tsv line 157             |  1 Use S1 for all  Undo |
|   amr.csv   Windows-|  s010           amr.csv line 153                  |  2 Keep separate   Undo |
|     1252 (named)    |  HOME treats these as two samples and adds an     |                         |
|   id column: sample |  empty line for each.                             | Check against a recipe  |
| 2 Automatic (counts)|  [Use S010 for all] [Keep separate] [Type a value]|  [ST22_dummy v]         |
| 3 Inside values     |                                                   |  HOME reads meta.tsv:   |
| 4 Items (4 open)    |  Apply to every item of this kind (3) ...         |  yes. amr.csv: ...      |
| 5 Check for HOME    |  [Look for similar spellings]                     | [Save my choices so far]|
| 6 Write             |                                                   |                         |
+---------------------+---------------------------------------------------+-------------------------+
```

Left: the steps of the work (each opens its part in the centre); centre: the item being decided, with its files and lines; right: the decisions made (each with Undo), the check against a recipe, and "Save my choices so far". The same three-panel frame as HOME and BLUEPRINT.

### 3.2 The steps, and what is shown at each choice

1. **Files.** The user adds files (`.tsv`, `.txt`, `.csv`, `.xlsx`, `.xlsm`, `.xls`). For each file the screen asks, and shows a proposal the user accepts with a click or changes:
   - the **encoding** of a text file (D-1164: named by the user; a detected value only proposed): "Encoding of amr.csv: [UTF-8] [Windows-1252] [Latin-1] [UTF-16] [other...]. Proposal: not UTF-8 (line 2 has the byte F8). Read as Windows-1252, line 2 is: `Ø2;Tromsø`." Lines with letters outside A to Z are shown in the named encoding before anything is read in full;
   - the **separator** of a text file (tab, comma, semicolon; proposed from the first lines), or the **sheet** of a workbook;
   - the **id column** of the file (D-1181: nothing is assumed; when a recipe is chosen in step 5, its `is_entity_id` columns are proposed by their `original_name`), or "this file has no id column" (a look-up table);
   - optionally, which file is the **metadata** (one line per sample). When a recipe is chosen, its `metadata_schema` is proposed.
   Nothing is read in full until every file has its encoding and format named.
2. **Automatic cleaning (counts, nothing to decide).** "Cleaned automatically in 3 files: 14 end spaces in 9 cells, 1 byte-order mark (meta.tsv), 157 Windows line ends (meta.tsv), 3 empty lines removed (meta.tsv lines 40, 41, 102). Nothing else was changed." Each count opens its list (file, line, column, before and after with invisibles spelled). The exact list is in 5.1.
3. **Characters inside values (offered ticked, D-1186, D-1192).** One panel lists each kind found, with its count and its cells, every kind ticked: "Found inside values: [x] 12 zero-width spaces in 9 cells: remove them. [x] 3 no-break spaces in 3 cells: change them to plain spaces. [Accept the ticked fixes]". One click accepts all; any kind can be unticked first; an unticked kind stays as written and its values come back as items in step 4 when they make a look-alike. The kinds are in 5.8.
4. **Items to decide** (the assistant, section 5). One item at a time, strongest first; the counter "4 of 6 decided". For each: the values with invisibles spelled, each with its file and lines; the kind in plain words; what HOME would do; the buttons. Below the item: "Apply to every item of this kind (3): [use the suggestions] [keep all separate]", with the list of what that covers. The button "Look for similar spellings" runs 5.9 (Q1).
5. **Check for HOME** (optional, section 7): "Check against a recipe of this app: [choose]". The user assigns each file to the table(s) it is for (never by name: nothing is assigned silently, principle 2; D-0968 is about the data-path fallback and is not cited for this). The screen shows HOME's own answers for the copies as they would be written.
6. **Write.** Enabled only when nothing is open (D-1179). "Write the corrected copies: 2 files, a change table (31 changes), an id change table (2 ids), the decision record. Your files are not changed." The names of the written files and their lengths are shown, checked with the path budget (`utils.path_length`, D-1165).

### 3.3 The words at the key moments (PROVISIONAL; Eve reads them in TL-W)

| Moment | Words |
|---|---|
| Encoding proposal | "amr.csv is not UTF-8: line 2 has the byte F8. In Windows-1252 that line reads `Ø2;Tromsø`. Name the encoding of this file. TEST_LAB writes every file as UTF-8." |
| Named encoding fails | "amr.csv cannot be read as UTF-8: line 2, byte 17 (F8). Nothing was read. Name another encoding." |
| Latin-1 named, Windows bytes present | "In Latin-1, the bytes 93 and 94 on line 12 are control characters; in Windows-1252 they are the quotes “ ”. Check which encoding the file uses." |
| Automatic counts | "Cleaned automatically: 14 end spaces, 1 byte-order mark, 157 Windows line ends, 3 empty lines removed. Nothing else changed." |
| Inside values | "Found inside values, invisible or unusual characters you probably did not type: [x] 12 zero-width spaces (9 cells): remove. [x] 3 no-break spaces (3 cells): plain space. Untick a kind to keep it as written. [Accept the ticked fixes]" |
| Capitals | "Only capitals differ: `S010` (metadata.tsv line 157), `s010` (amr.csv line 153). HOME treats them as two samples. [Use S010 for all] [Keep separate] [Type a value]" |
| Unicode form | "`Å7` in metadata.tsv line 158 is written with a separate accent mark (`A<U+030A>7`); `Å7` in amr.csv line 154 is one letter. They look the same and are two ids for HOME. [Use the one-letter form for all] [Keep separate]" |
| Weak group | "Possibly the same sample, written with and without a separator: `S-009` (metadata.tsv line 155), `S009` (amr.csv line 152). This kind can also join different samples (`S1-2` and `S12`): check before you choose. [Use S009 for all] [Use S-009 for all] [Keep separate]" |
| Similar spelling | "Similar spelling, a guess: `S011` (amr.csv line 12, not in the metadata) and `S001` (in every file). They differ by one character; they may be two different samples. [Use S001 for S011] [Not the same]" |
| Repeat created by the trim | "After the end spaces were removed, `S1` appears twice in metadata.tsv (lines 153, 154; identical rows). HOME refuses a metadata file with a repeated id. [Keep line 153 only] [Keep both]" |
| Excel damage | "`2-Sep` (mlst.xlsx line 5) looks like a name that Excel turned into a date. It cannot be recovered here. [Type the right value] [Leave as written]" |
| Excel shown and stored | "Column `sample` of results.xlsx: 40 cells are shown as `001` and stored as the number 1. [Write as shown: 001] [Write as stored: 1]" |
| .xls whole numbers (D-1195) | "Column `sample` of results.xls holds whole numbers. An .xls file does not tell how Excel showed them: if Excel showed `001`, the zeros are lost here. [Write as stored: 1] [I will save it as .xlsx and add it again]" |
| Decimal comma | "Column `mic` of amr.csv: 112 values use a decimal comma (`0,5`). [Write 0.5 (a dot)] [Leave as written]. HOME reads a number with a dot only." |
| Write refused | "Not written: 2 items are still open (item 4, item 6). Decide them, or save your choices so far." |
| Reuse | "You gave a decision record of 2026-12-08 for 3 files. 2 are the same files (same content); amr.csv changed. Reuse its 14 choices? They apply only to the exact values they name; 2 new items will be asked. [Reuse] [Start fresh]" |
| HOME check | "HOME reads meta.tsv for the table metadata_schema: yes, 155 rows. HOME would refuse amr.csv for the table ResFinder: <HOME's own message>." |
| Written | "Written: meta.tsv, amr.tsv, changes.tsv, id_changes.tsv, decisions.yaml. Your original files are not changed. Upload the copies in HOME's Data Import, or start a recipe from them in BLUEPRINT." |

Jargon kept out: "group", "kind", "level" appear only as "these values", "only capitals differ", "possibly the same sample"; "NFC/NFD" is shown as "one letter / a separate accent mark".

---

## 4. Reading files: formats and encoding (DECIDED D-1162, D-1164, D-1189)

### 4.1 Inputs

- **Text**: `.tsv`, `.txt`, `.csv`, with the separator named (tab, comma, semicolon). A quote opens a quoted cell, as HOME's reader and its row-width check read it (`ingestor.py`, `csv.reader(..., quotechar='"')`).
- **Excel `.xlsx` and `.xlsm`**: read with openpyxl (a dependency of `test_lab`), which gives each cell's stored value and its display format; one sheet chosen per table; an empty sheet is said ("Sheet `tom` is empty") and does not stop the others (fixes F7).
- **Excel `.xls` (DECIDED D-1189 (d): converted, not refused)**: read per sheet with fastexcel (`fastexcel.read_excel(path).load_sheet(name, dtypes="string")`), the calamine reader already in the venv (F9); an empty sheet is said and does not stop the others. What an `.xls` cannot give: the display format of a cell. Each column of whole numbers of an `.xls` is therefore told to the user (Q3 decides whether as information or as an item). Needs `fastexcel` declared in `libs/test_lab/pyproject.toml` (Q4). An `.xls` that fastexcel cannot open is refused with its reason and "save it as .xlsx in Excel, then add it again".
- **Parquet**: not an input of the conversion (HOME reads Parquet as it is, D-0602).

### 4.2 The encoding (DECIDED D-1164; HOME part D-1190)

- The user names it per text file. The proposal comes from `utils.text_encoding`, the detector HOME uses, moved out of `ingestor.py` (TL3), not a second one: HOME's refusal and TEST_LAB's proposal call the same function, so they cannot disagree on what a file is (detector-agreement test, section 13). Extended in the move (standard library only, PROVISIONAL): a byte-order mark names UTF-8, UTF-16 or UTF-32; else the whole file is tried as UTF-8; if it fails, the first byte that does not decode is named with its line, and the lines holding bytes above 7F are shown as they read in Windows-1252 (the usual Windows export) so the user sees the letters. Latin-1 and Windows-1252 read `æ ø å` identically (verified, `encodings.out`); they differ only at bytes 80 to 9F, which the screen points out when Latin-1 is named and such bytes are present.
- The decode is strict: a byte that does not decode in the named encoding stops the read of that file, with its line and byte; nothing is replaced by a substitute character.
- A file mixing two encodings cannot be read with one name: it is refused with the first bad byte ("correct it at the source").
- Every output is UTF-8 (D-1164).
- How well Norwegian and other non-ASCII symbols survive each conversion (Windows-1252, Latin-1, UTF-16, Excel) is the separate study UNICODE-NORDIC-STUDY (D-1190, `tasks.md`); its result becomes a row of `current_limits.md` and fixtures of section 13 where it finds a case.

### 4.3 Excel cells to text (DECIDED D-1189 (b), (c); the rule PROVISIONAL)

One rule for `.xlsx` and `.xls`: a whole number as digits (`2023`, never `2023.0`); another number in its shortest form (`0.5`); a date as `YYYY-MM-DD` (a date-time keeps its time unless it is midnight; listed in the change table, D-1189 (b)); `TRUE` and `FALSE` as Excel writes them; text as written. Where the shown value differs from the stored value (`.xlsx` only, for example a number format `000`, verified on `A2`, `excel_read.out`), the column is an item the user decides (D-1189 (c)). A number with more than 15 significant digits is an item that cannot be repaired ("Excel kept only 15 digits"). Every value written differently from its cell is in the change table.

### 4.4 Line numbers

Each row keeps the line of the file where it starts (a quoted line break makes a row span two lines; verified, `clean_proto.out`). For Excel, the line is the sheet row. These numbers are the ones every message, the change table and the id change table use. The cells are read with the same quote rules as HOME's reader; a test compares, on every fixture, TEST_LAB's cells with HOME's own read of the same TSV (section 13).

---

## 5. The set check and the cleaning assistant (DECIDED D-1160, D-1161, D-1175 to D-1181, D-1186, D-1187, D-1189, D-1192)

### 5.1 What is automatic and what the user decides

| What | Automatic or decided | Source |
|---|---|---|
| Decode with the named encoding; write UTF-8 | automatic once named | D-1164 |
| A byte-order mark at the start of a file | removed, counted | D-0707 |
| Windows (CRLF) and old Mac (CR) line ends between rows | changed to LF, counted | D-0707, D-1161 |
| Spaces at the start and end of every cell: the 25 characters HOME's strip removes | removed, each cell in the change table | D-1176 |
| The trim and invisible characters of a HEADER | shown at the trim step, header by header, "keep as in the file" possible (5.7) | D-1189 (a) |
| Spaces inside a value (plain spaces) | never changed | D-1176 |
| A row whose every cell is empty after the trim | removed, its line listed | D-0707 |
| Unusual spaces and invisible characters inside a value (5.8) | offered ticked, one click accepts all, each kind can be unticked; every change in the change table | D-1186, D-1192 |
| Another Unicode form (`Å` as one letter or as `A` plus an accent mark) | an item | D-1177 |
| Capitals, dash look-alikes, separator kind, separator missing, leading zeros, one id inside another | items | D-1160 |
| Similar spellings (5.9) | suggestions, always listed as items to answer (D-1193; a move to on request is possible later); never applied without the user | D-1187; D-1193 |
| A line break inside a cell | an item (suggestion: a space) | D-1160 |
| A repeated id in the metadata | an item (keep one row, or keep all and HOME refuses) | D-1160; HOME's rule D-0775 |
| Decimal comma in a column | an item per column | D-1160 |
| Excel: shown and stored differ in a column; damage (names turned into dates, scientific notation, more than 15 digits); `.xls` whole-number columns | items (damage: type the right value or leave it); `.xls`: Q3 | D-1160, D-1189 (c), F7, F9 |
| Text decoded twice (`TromsÃ¸`) | an item per column (suggestion `Tromsø`) | D-1160 |
| A header that differs from the chosen recipe's `original_name` | an item (5.7) | D-1189 (a) |
| Repeats in a data table, missing-value words found (`N/A`, `na`, `-`), distinct values of a column with few values, ids missing from a file (both directions), counts per file | information only | D-1160 |

### 5.2 Items and groups

A **group** is two or more distinct values that become equal when a named kind of difference is ignored; a **finding of one** is a single value with a problem (a value in the other Unicode form, Excel damage, a line break in a cell). Both are items to decide. Groups never merge anything by themselves.

The kinds, strongest first (`utils.value_variants`; levels as in the round-3 prototype, re-run in `clean_proto.out`):

| Kind | Strength | Example | Note |
|---|---|---|---|
| invisible or Unicode form | strong | `S010<U+200B>` / `S010` (when the fix of 5.8 was unticked); `A<U+030A>7` / `Å7` | HOME warns on it (D-1178) |
| capitals | strong | `S010` / `s010` | HOME warns on it (D-1178); lower case after NFC (not case folding: `ß`/`ss` and `ﬁ`/`fi` are not capitals, D-1201) (`Ø` and `ø`, `Æ` and `æ` are grouped together by `lower()`, verified) |
| dash look-alike | medium | `S–009` / `S-009` | |
| separator kind | medium | `S_009` / `S-009` / `S.009` | |
| separator missing | weak | `S-009` / `S009` | also joins `S1-2` and `S12` (verified) |
| leading zeros | weak | `S001` / `S01` / `S1` | also joins different samples when both exist |
| one id inside another | weak | `S001` / `S001_R1` | PROVISIONAL (pipelines add suffixes); standard library only (2.2) |
| similar spelling | a guess | `S011` / `S001` | TEST_LAB only, 5.9 |

- **Which values**: the id columns of all files form one set (a group may span the metadata and a data table, each member with its files and lines). Every other column is grouped within its own column of its own file: a choice for `NO` in `country` never reaches `NO` in another column.
- **Suggestions** (D-1160: accepted by a click): the cleaned forms of the members (one-letter Unicode form, no invisible characters, inner Unicode spaces as plain spaces), ordered: the form found in the metadata when a metadata file is named, then the most frequent, then by sort order. Never a value holding an invisible character (F12). Nothing is preselected; "Keep separate" and "Type a value" are always offered.
- **Bulk**: "Apply to every item of this kind" (suggestions or keep separate), shown with the list it covers and recorded as one decision naming the items (PROVISIONAL). Not offered for similar spellings.
- **Order of the items**: strong, medium, weak, then findings of one, then per-column items, then similar spellings.
- **Re-check after decisions**: the copy that would be written is checked again before Write: a repeat created by the trim, by a fix of 5.8 or by a "use" decision (`S1` and `S1␠` become `S1` twice, verified) becomes a new item; new groups cannot appear from a "use" decision (all members become one value), which a test checks.

### 5.3 Decisions

| Decision | Effect on the copy |
|---|---|
| Use `<value>` for all | every member, in every file and line where it occurs in an id column (or in its own column for a field group), becomes `<value>` |
| Keep separate / Not the same | nothing changes; the item is decided |
| Type a value (per member) | that member becomes the typed value |
| Use the one-letter form / a space for the line break | the member becomes its cleaned form |
| Accept the ticked fixes (5.8) | every cell holding a ticked kind changes; an unticked kind is recorded as "kept as written" |
| Keep line N only (repeated metadata id) | the other rows of that id are removed (each in the change table as a removed row) |
| Per column: decimal comma, shown or stored, text decoded twice, `.xls` whole numbers | every concerned cell of that column changes, or none |
| Leave as written | nothing changes; decided |

Each decision is an entry of the decision log: what was decided, the exact member values (escaped), the files and lines, the time; an Undo adds an entry "reverted" and reopens the item. The copy depends only on the final decisions, the inputs and the versions of the rules (5.6).

### 5.4 When the copy is written (DECIDED D-1179, D-1189 (e))

Only when every item is decided, items of fields included (D-1189 (e)); "Keep separate", "Not the same" and "Leave as written" count as decisions. Until then, Write says what is open (3.3).

### 5.5 What is written (DECIDED D-1179 for the id change table and the record; the form PROVISIONAL)

One folder (downloaded as one zip):

| File | Content |
|---|---|
| `<name>.tsv` per input table (a sheet: `<book>_<sheet>.tsv`) | the corrected copy: UTF-8, LF, no byte-order mark, tab-separated, a quote only around a cell holding a tab, a quote or a line break |
| `changes.tsv` | every changed cell and every removed row: file, line in the file, line in the copy, column, before, after, before and after with invisibles spelled, the rule (for 5.8 the kind: `zero-width space removed`, `no-break space to space`, ...), automatic or the user's, the decision number |
| `id_changes.tsv` | one row per changed id per file: file, column, `id_before`, `id_after`, both spelled, lines. A join on `id_after` gives back `id_before`: the rematch D-1179 asks for. `id_before` holds the exact text; the spelled column is for reading |
| `decisions.yaml` | the decision record: first line `# NOT a data analysis recipe. Decisions of the TEST_LAB set check; read by TEST_LAB only.` (the firewall of ADR-084 section 4); the tool version, the version of the rules of `value_variants`, the Unicode version (16.0.0 today, verified); each input: name, SHA-256, encoding named, separator or sheet, id column, role; the automatic counts; the kinds of 5.8 accepted and unticked; the decision log |
| `report.txt` | the report as the screen showed it |
| `<recipe id>.data.yaml` | only when the user asks (D-1189 (f)), section 11 |

The user's original files are never written; the app keeps nothing after the browser session (ADR-084 section 1). The change table and the copy come from one pass; a test applies `changes.tsv` to the decoded originals and must obtain the copy byte for byte (section 13). The id change table is derived from `changes.tsv` (the rows of id columns), not built separately.

### 5.6 Revert and replay (DECIDED D-1180)

- **Before writing**: every decision has Undo (5.3); the fixes of 5.8 too, per kind.
- **After writing**: the user starts again with the same files and the record, changes one decision, and writes a new copy; the new record names the copy it replaces (its SHA-256).
- **Reuse** is asked, never automatic: when a record is given, each input is matched by SHA-256; for a file that is the same, its decisions apply; for a changed file, a decision applies only when every value it names is still there and the group has no new member; the others are asked again, showing the earlier choice. The screen says which files changed.
- **One run is expected**: the open count is always visible; "Save my choices so far" downloads the record without a copy, so an interrupted run can continue later.
- **Same files, same choices, same bytes**: verified on the prototype, also with the files given in the other order (`clean_proto.out`). A change of the rules' version or of the Unicode version is recorded and said ("the record used the rules of Unicode 16.0.0; this app uses 17.0.0: the items may differ").

### 5.7 Headers, decimal commas, repeats, Excel, groups across files

- **Headers (D-1189 (a))**: HOME matches headers exactly (`ingestor.py`, DEC24). Every header the trim or a fix of 5.8 would change is shown at the trim step: "Header 3 is `country␠` (a space at the end); the copy would name it `country`. [Trim it] [Keep it as in the file]"; an invisible character is spelled the same way. When a recipe is chosen in step 5 and its `original_name` holds the untrimmed header, the conflict is an item: "The recipe reads the header `sample_id␠` (with a space); the copy's header is `sample_id`. [Keep the header as in the file] [Keep the trimmed header and correct the recipe in BLUEPRINT]". A header is never changed in case or spelling by TEST_LAB. Two headers equal after the trim are an item (type a new name).
- **A decimal-comma conversion changes values**: an item per column, never automatic; offered only when the column's values that are not missing words all have the form `digits,digits`; `1.024` (a thousands dot or a decimal) is listed and never converted.
- **Repeats in data tables**: information (a long table has several rows per id); identical whole rows are listed with their lines. In the metadata they are items, since HOME refuses them (D-0775).
- **Excel input**: 4.1 and 4.3.
- **A group spanning the metadata and a data table**: one group over the id columns of all files; each member with its files and lines; "use" rewrites it in every file; the id change table has one row per file.

### 5.8 Unusual spaces and invisible characters inside a value (DECIDED D-1186, D-1192; the list of kinds PROVISIONAL)

Found after the trim (D-1176), in every cell and header. Each kind found is listed with its count, ticked; the fix of a ticked kind is applied to every cell holding it when the user clicks "Accept the ticked fixes"; an unticked kind is kept as written and recorded so. Nothing inside a value changes before that click.

| Kind (shown name) | Characters | Fix when ticked |
|---|---|---|
| no-break spaces | U+00A0, U+202F, U+2007 | a plain space |
| other Unicode spaces | U+2000 to U+200A, U+205F, U+3000 | a plain space |
| zero-width spaces and joiners used as spaces | U+200B, U+2060 (word joiner), U+FEFF (byte-order mark inside a value) | removed |
| soft hyphens | U+00AD | removed |
| direction marks | U+200E, U+200F, U+202A to U+202E, U+2066 to U+2069 | removed |
| other invisible format characters | the rest of Unicode category Cf, named one by one (for example U+200C, U+200D) | removed; NOT ticked when the value also holds letters of a script that uses them (U+200C, U+200D join letters in some scripts and emoji) |
| control characters | U+0000 to U+001F except tab, line feed and carriage return; U+007F to U+009F | removed |

Inner plain spaces are never collapsed (D-1176). A line break or a carriage return inside a quoted cell is not here: it is an item (5.1). The Unicode form (NFD) is not here either: it is an item (D-1177). Tests check each kind, the untick, and the change table rows (section 13).

### 5.9 Similar spellings (DECIDED D-1187: kept; the form PROVISIONAL; always listed: D-1193; a move to on request is possible later)

- Compared: only ids that are missing from at least one file of the set, against the ids of the other files (an id present in every file is never offered as a misspelling). PROVISIONAL.
- Measure: `difflib.SequenceMatcher(...).ratio()` of the strict-kind keys (6.1), at 0.75 and above; the same ratio is also taken on a token-sorted key (split on whitespace, sort, join) and the best of the two counts, so that rearranged whitespace-separated tokens (`S 009` and `009 S`, which `difflib` alone scores 0.60 and the token-sorted key scores 1.0, checked by run 2026-12-10) are still found: the token-sorted key keeps what the old `rapidfuzz` `token_set_ratio` scorer gave (D-1187: no function is lost). Each pair shows its ratio as "a guess".
- Always listed with the other items (D-1193); each pair must be answered before the copies are written. If it works well, a move to "only on request" is possible later. Shown as a suggestion per pair: the two values with files, lines, and whether each is in every file; the sentence "They differ by one character; they may be two different samples" (the `S011`/`S001` case, F4). Buttons: "Use <value> for <value>" and "Not the same". Never preselected, never in bulk, never applied without a click.
- A pair decided "Not the same" is recorded and not offered again in a replay with the same files.

### 5.10 The id column and the join key (DECIDED D-1181)

Data agnostic: no column name is assumed anywhere in TEST_LAB. The id column of each file is named by the user or proposed from the chosen recipe's `is_entity_id` columns (their `original_name`). Without a recipe, the screen may say which columns have the most values in common across the files (information, not preselected; PROVISIONAL). The join key of a new recipe is BLUEPRINT's question (section 11).

---

## 6. The shared function and HOME's messages (DECIDED D-1161, D-1178, D-1190; the form PROVISIONAL)

### 6.1 `utils.value_variants`

```
RULES_VERSION = 1                              # recorded in every decision record, with unicodedata.unidata_version
KINDS = (invisible_or_form, capitals, dash, separator_kind, separator_missing, leading_zeros, affix)   # strength: strong, strong, medium, medium, weak, weak, weak
HOME_KINDS = (invisible_or_form, capitals)     # D-1178
@dataclass(frozen=True) Member(value: str, places: tuple[(file or table, line or None), ...])
@dataclass(frozen=True) Group(id: str, kind: str, strength: str, members: tuple[Member, ...])   # id: a hash of kind and member values (stable across runs)
def variant_groups(where: Mapping[str, Iterable[place]], kinds=KINDS) -> list[Group]   # sorted; the input order changes nothing; never merges
def spelled(value: str) -> str                 # S010<U+200B>, S1<NBSP>, A<U+030A>7
def group_sentence(group: Group, what: str) -> str   # the one text, used by HOME and TEST_LAB ("Only capitals differ: ...")
def cleaned(value: str) -> str                 # the suggested form: NFC, no format characters, inner Unicode spaces as plain spaces, trimmed; never NFKC
```

The key of the strongest kind is: the one-letter Unicode form (NFC), format characters (Unicode category Cf) and control characters (U+0000 to U+001F except tab, line feed and carriage return; U+007F to U+009F) removed, Unicode spaces as a plain space, ends trimmed with HOME's strip set. NFKC is never used (it changes `²` to `2` and full-width digits). Pure standard library; no Polars, no file.

### 6.2 HOME's look-alike warning (D-1178: HOME expects clean pipeline data, warns on capitals and invisible look-alikes, points to TEST_LAB, never changes an id)

- `utils.id_completion.build_report` (`id_completion.py:363`) groups the ids each participant table holds as read (`TableIds.ids`, after the recipe's strip) with `variant_groups(..., HOME_KINDS)`, over all participant tables; `IdReport` gains `lookalikes`; `report_lines` (`:395`) adds one line per group with `group_sentence` and the sentence "HOME never changes an id: these are different samples for HOME. Correct the files"; `as_dict` adds `lookalike_ids` only when there is a group, so the id log of a recipe without look-alikes is unchanged.
- Within one table it also catches what the repeat check misses: `S1` and `S1<U+200B>` in the metadata are two ids, no repeat.
- The pointer to TEST_LAB is added by HOME's app layer (`app/modules/id_warning.py`), only when the deployment offers TEST_LAB: "Test Lab's set check lists these and writes corrected copies." Without TEST_LAB: "Correct them at the source." (utils does not know the flags.)
- HOME's tables are unchanged by the warning: nothing is added to the frames or to their keys (a test compares the frame hashes with and without).
- **One line per kind of detection (DECIDED, D-1205, Eve 2026-12-11, option a):** HOME's warning shows one line per kind of detection (invisible character, capitals), even when one group holds the other, because one kind may mean the values are the same while the other does not. Built status: not checked.
- **Measured on the shipped recipes** (`home_lookalike_shipped.out`): the 4 recipes with example data have 0 groups of the two strong kinds. The warning shows only on data with look-alikes (fixtures).

### 6.3 HOME and a file that is not UTF-8 (DECIDED D-1190)

- HOME keeps REFUSING a file that is not UTF-8 and names the encoding (built: a23b0281, 489fe664; `ingestor.py:140-262`, sentence "The file 'X' (table 'T') is not UTF-8 text; it looks like UTF-16 ..."; `current_limits.md` row of 2026-12-10).
- TL3 (1) moves `_utf16_guess` and the detection of `check_text_encoding` to `utils.text_encoding` (utils returns a finding; ingestion keeps raising its `IngestionError` with its words), so HOME and TEST_LAB use one detector; (2) adds the LINE of the first bad byte beside the byte position; (3) for Windows-1252 shows how that line reads (`Tromsø`); (4) where the deployment offers TEST_LAB, Data Import's app layer (`data_import_check.py`, never ingestion or utils, which do not know the flags) adds "Test Lab converts it to UTF-8" (D-1190); without TEST_LAB the words stay as built. Files HOME reads today read the same; the words of refused files gain the line, on purpose.
- How well the symbols survive a conversion is studied apart (UNICODE-NORDIC-STUDY, 4.2).

---

## 7. "Usable in HOME": HOME's own checks, no second rule (DECIDED D-1162)

**Which recipe:** one of the recipes this app offers (the list HOME shows; handed to `app/testlab` by `server.py` in `TestLabSettings`; each passed HOME's gate at start, D-0009). TEST_LAB reads it with `utils.recipe_loader.load_recipe` and never touches HOME's sessions or folders. A recipe being written is checked in BLUEPRINT ("What HOME would say", BLUEPRINT design section 5), not here (PROVISIONAL: one place for drafts).

**Which file for which table:** the user assigns each copy to one or more tables (never by name: principle 2, nothing is assigned silently; D-0968 is about the data-path fallback); the tables whose `original_name` headers all appear in a file are offered first (information, not preselected).

**What runs, all HOME's own code:**
1. per file and every table it is assigned to: `app.shared.file_check.check_file(path, shown_name, {table: schema, ...})`, the session-free part of HOME's Data Import check (2.2): format by suffix, `ingest_file` (encoding, exact headers, declared types, strip, missing-value words, every row, row widths), the repeated-id refusal of the metadata;
2. over the set: the id report HOME will give (`id_completion.participants`, `read_ids`, `build_report`, `report_lines`), with the look-alike lines of 6.2: "HOME will add 3 lines to the table MLST for ids it lacks: S010, ...";
3. shown with HOME's words, per table: "HOME reads meta.tsv for metadata_schema: yes, 155 rows" or HOME's refusal as HOME words it.

**Not checked by TEST_LAB (said on screen):** the rules that depend on a HOME session (a metadata update must keep the session's ids, D-0985; an identical metadata upload, D-1020). "When you upload into an existing HOME session, HOME also checks that the new metadata keeps the session's ids."

**One rule, by construction:** HOME's `_check_one` calls `app.shared.file_check.check_file` (an identity test). A differential test runs both routes on the same fixtures (good file, wrong header, `2023.0` in an Int64 column, short row, repeated metadata id, UTF-16, Latin-1) and requires the same verdict and words. HOME still checks again at upload (D-1162: a double check).

**The check runs on the copies as they would be written** (before Write, so a problem can still be decided), and on request on the original files ("What HOME would say about your original files").

---

## 8. Dummy data (DECIDED D-1159, D-1162, D-1181, D-1187)

**From what (three entries, one generator):** (a) a recipe of this app: its tables, `input_fields` (headers from `original_name`, declared types, Enum categories, date `format`), `is_entity_id`, the metadata table, `null_values`; (b) the user's files: their columns, with types suggested by `utils.field_suggest` (the rule of 11.1) and confirmed by the user; (c) a header line (only column names, no data): the function of today's `_infer_from_names` (`aqua_synthesizer.py:176`), kept in the form below. A recipe still being written in BLUEPRINT is not offered (PROVISIONAL: BLUEPRINT's own example data serves its preview).

**The name-guessed columns, resolved against D-1181 (DECIDED D-1187 keeps the function; the form PROVISIONAL):** today a name in `_PK_EXACT` (`id`, `pk`, `key`, `accession`, `barcode`, `sample`) or ending in `_id`, `_key`, `_code`, `_num`, `_no` is made the key (`aqua_synthesizer.py:18-29`), and every other column gets `value_A`/`value_B`/`value_C`. In the new form nothing is decided from a name: every column of a header line starts as text with invented values; the user picks the id column (or "no id column") and may set the type of any column (the types of 8, the same list as BLUEPRINT's). The screen may show, as information only, "names that often hold ids: `isolate_id`, `accession`" next to the list, never preselected. So the function (dummy data from a list of column names) stays, and no role of a column is assumed (D-1181).

**The user chooses:** the number of ids (asked, for example 50 or 100, D-1159); the pool they are picked from (equal to the number: no random pick; larger: a random pick, the SAME subset in every file, D-1159); rows per id for each data table (a range); rows of a table without ids; the form of the ids (a prefix and digits, an example shown; always text, D-0225); the seed (asked; a random proposal shown, D-1159); the values: invented from the declared type (the default), or taken from the user's file only by an explicit option with the words "These values come from your file. Do not use this option to make data for an AI or for anyone who must not see your data."

**Deliberate errors** (off by default; D-1159: ids differ only when asked), each chosen per file and column with a count: capitals variant of an id, separator variant, end space, zero-width space, the other Unicode form (`Å`), leading zeros lost, an id missing from one file, an id only in one file, a repeated id in the metadata, a short row, a decimal comma, `2023.0` in a whole-number column, a name turned into a date (`2-Sep`), a missing-value word variant (`N/A`), the file written in Windows-1252 or UTF-16, Windows line ends, a byte-order mark.

**Written:** `data/<table>.tsv` (UTF-8, LF, the recipe's headers; or the encoding of an encoding error), `<recipe id>.data.yaml` with paths `data/<table>.tsv` (always for dummy data, D-1189 (f); `utils.example_data.example_data_text`; paths from the recipe's folder, D-1148, D-1156), `dummy_data.yaml` (the record: seed, choices, recipe SHA-256, tool version; first line `# NOT a data analysis recipe. ...`, ADR-084 section 4; given back, it makes the same data again: the named scenario of ADR-084 section 1), `errors.tsv` (the answer key: file, line, column, kind, value written) when errors were asked. The random numbers come from a generator made from the seed (`random.Random(seed)`), never from the global state (today `np.random.seed`, `aqua_synthesizer.py:86-87`).

**Checked by HOME's own functions** (prototype `dummy_proto.out`, verified): with no error, the same seed gives the same bytes, and HOME's id report says the files hold the same ids; with one planted capitals error it says they differ and names the id. TL7's tests add: every planted error of an id kind is found by TEST_LAB's own set check (the two tools check each other).

---

## 9. Anonymise (DECIDED D-1175, D-1187: kept; bug fixes D-1147; the rest PROVISIONAL)

- Runs on the prepared copies of a set, with one mapping for all files (`anonymise_batch`, `anonymiser.py:145`, today library only), so joins keep working after anonymising.
- The screen and the files say **pseudonymisation**, never "anonymous": "The codes replace the ids; whoever has the mapping file can put the real ids back. The other columns are not changed: dates, places or rare values can still identify a sample."
- Codes are given in the sorted order of the distinct ids, so the order of the rows no longer changes the codes (today sequential by first appearance).
- A missing id is refused with its file and line (today a `KeyError`).
- `S1` and `S1␠` no longer get two codes: the copies are trimmed (D-1176).
- **Hash mode, safe form (DECIDED D-1194):** the code is a keyed hash (HMAC-SHA-256) of the id with a secret made at random for the run (`secrets.token_hex`) and written only in the mapping file; the same codes come again only when the user gives that mapping file back. Codes use 12 hex characters, and two ids with the same code stop the run with both named (today 8 characters, no check). Without the secret, a list of candidate ids gives nothing (F14).
- **Custom format:** a format holding `{original}` is refused with "This format writes the real id into the code" (F14, `anonymiser.py:52-54`); `{i}` stays.
- The mapping file is a separate download with the words "This file links the codes back to the real ids. Keep it apart from the data you share."
- **Putting the real ids back (replaces `build_deanon_steps`, `anonymiser.py:229`, DECIDED D-1187 keeps the function; the form PROVISIONAL):** a file tool, "Put the real ids back": the user gives anonymised files (for example results computed by someone else) and the mapping file; TEST_LAB writes copies with the real ids, a change table and an id change table, as in 5.5; a code not in the mapping is an item ("this code is not in the mapping: leave it or type the id"). It writes no recipe step: `build_deanon_steps` wrote a step with the retired action name `join`, and recipe text is written by one writer only (D-1135) in BLUEPRINT (D-1163).

---

## 10. What is retired, and what replaces it (DECIDED D-1175, D-1187, D-1163; tombstones per `rules_legacy_management.md`)

D-1175 retires three pieces of duplicate code; D-1187 keeps every function, each replaced inside TEST_LAB by a named successor, the old modules removed after the successors' tests pass. Nothing is dropped.

### 10.1 Retired by D-1175

| Piece | Code | Successor | Condition |
|---|---|---|---|
| the command line of the dummy-data tool | `aqua_synthesizer.py` `main` (`:365`) and its helpers `clean_header`, `generate_fake_column`, `introduce_missing_values` (used only by `main`, `:453-456`) | `test_lab.dummy`, callable from a script | TL7 green |
| the Excel extractor | `extractor.py` (74 lines) and `tests/test_extractor.py` (79); no caller in `app/` | `test_lab.reading` (Excel) | TL4 green |
| the step that changes all ids of a column at once | `generate_transformation` (`core.py:146-197`), `apply_recode_step` (`:231`), `recipe_steps` (`recipe_steps.py:100`), `IdTransformation` with `save_transformation`/`load_transformation` (`id_transformation.py:14, 28`); `app/tests/test_id_cleaning_steps_reach_a_recipe.py` (F15) | ids corrected in the copy (5.3); what changed is `id_changes.tsv`, why is `decisions.yaml` | TL5b green |

### 10.2 Replaced inside TEST_LAB (DECIDED D-1187)

| Function today | Code | Successor | Old code removed when |
|---|---|---|---|
| exact match of two id lists | `exact_match` (`matcher.py:17`), `reconcile` (`core.py:37`), `match_pair` (`:120`) | the set check of `test_lab.cleaning` over all files at once (5.2) | TL5a green |
| pattern suggestions | `suggest_patterns` (`core.py:83`), the `pattern_detector.py` shim | the named kinds of `utils.value_variants` | TL5a green |
| the overlap summary | `precheck_compatibility` (`core.py:91`; `test_lab_handlers.py:147`) | the counts line of step 2 (3.2) | TL9 in place |
| many-to-many detection | `detect_many_to_many` (`core.py:210`; `test_lab_handlers.py:216, 303`) | a group lists all its members in every file; nothing is paired one to one | TL5a green |
| the match table | `format_match_table` (`core.py:220`) | the items table of the screen and `report.txt` | TL5b green |
| Excel and CSV to TSV, a folder at once | `DataReformatter.convert_xlsx`, `convert_csv`, `convert_folder` (`reformatter.py:43, 88, 123`) and `tests/test_reformatter.py` | `test_lab.reading` and the one writer; several files added at once in step 1; `.xls` added (D-1189 (d)); fixes F7 | TL5b green |
| dummy data from a file or a configuration, with errors | the AquaSynthesizer class: `propose_config`, `_infer_from_tsv`, `generate`, `_apply_error_injection` (`aqua_synthesizer.py:50-305`) and `tests/test_synthesizer.py` | `test_lab.dummy` (section 8) | TL7 green |
| named scenarios kept in a folder | `save_config`, `load_config`, `list_scenarios` (`:107-134`) | `dummy_data.yaml`, a file the user holds and gives back (ADR-084 section 1) | TL7 green |

### 10.3 Kept in a safe form (DECIDED D-1187; each form PROVISIONAL unless a question names it)

| Function | Code today | Successor and safe form | Removed when |
|---|---|---|---|
| fuzzy matching | `fuzzy_match_batch` (`matcher.py:29`), `rapidfuzz` (`libs/id_reconciliation/pyproject.toml:12`) | similar spellings (5.9): `difflib` on the key and on the token-sorted key, ids missing from a file only, a suggestion per pair, never preselected, never bulk, the risk sentence shown; on request or always: Q1 | TL5a green |
| dummy columns from a list of names | `_infer_from_names` (`aqua_synthesizer.py:176`), `_is_pk_name` (`:27`) | entry (c) of section 8: no role from a name; the user picks the id column | TL7 green |
| the anonymiser's hash mode | `_make_hash_id` (`anonymiser.py:47-48`) | keyed hash, secret in the mapping file, labelled pseudonymisation (section 9; D-1194) | TL8 green |
| the de-anonymising step | `build_deanon_steps` (`anonymiser.py:229`) | the file tool "Put the real ids back" (section 9) | TL8 green |
| the recipe-id check from TEST_LAB (D-0923: "the same check later from TEST_LAB") | `assets/scripts/check_recipe_ids.py:32-60` (script only) | `utils.recipe_ids` (moved, the script calls it); in TEST_LAB the entry "Recipe ids": over the recipes this app offers plus recipe files the user adds, "two recipes with the id X: <file>, <file>"; the same verdict as the script (a test) | nothing removed; TL12 green |
| the library as a whole | `libs/id_reconciliation` (its tests 709 lines) | empty once 10.1, 10.2 and this table are done; removed with them, ADR-084 section 2 superseded | TL10 |

### 10.4 Moved to BLUEPRINT (DECIDED D-1163), and the old screen

| Retired | Lines (wc) | Replaced by | Condition |
|---|---|---|---|
| `scaffolder.py`, `bootstrapper.py`, `app/modules/test_lab_studio.py` `scaffold_from_uploads`, `assets/scripts/create_data_analysis_recipe.py`, `assets/scripts/SF_create_data_analysis_recipe.py`, their tests | 225 + 226 + 48 + scripts | BLUEPRINT "New recipe from data files" (BP-S12d, section 11) | the consumer tests `test_writers_emit_format_one.py`, `test_scripts_need_the_app_path.py`, `test_names_pass.py` name the scripts: adapted in the same slice |
| `app/handlers/test_lab_handlers.py`, `app/modules/test_lab_studio.py` (shell) | 1,008 + 131 | `app/testlab/` | TL9 in place |
| HOME's texts about TEST_LAB: the empty-state hint (`home_theater.py:1365-1366`), the Info text (`:2790-2800`), the right-panel descriptions of the five old tools (`:3096-3161`) | small | the hint points to BLUEPRINT for a recipe from files; the panel texts come from `app/testlab/words.py` (planned: `app/testlab/` does not exist yet, TL9 creates it) | TL9, TL10; the smoke test `test_test_lab_right_sidebar_shows_the_tool_descriptions` follows the new texts |

**Tombstones:** one line per removed module in the module index or `current_limits.md` (what it was, the decision, the replacement). **Records** (slice TL-D): a new ADR for the TEST_LAB rebuild, ADR-084 sections 2, 5 and 6 marked superseded, sections 1, 3, 4 kept; `rules_test_lab.md` sections 2, 4, 5 rewritten; `.claude/design/spaces/TEST_LAB.md`; `developer_workflow.md` sections 5 and 7; `current_limits.md` (look-alikes when built; what TEST_LAB cannot do: synonyms, mixed encodings, the display formats of an `.xls`); `docs/workflows/test_lab_sdk.qmd` and `docs/appendix/test_lab_rationale.qmd`; the UML of TEST_LAB.

---

## 11. Hand-over to HOME and to BLUEPRINT (files only: ADR-093, `developer_workflow.md` section 7; D-1134 for BLUEPRINT)

- **To HOME, a scientist:** the corrected copies are uploaded in HOME's Data Import, which checks them again (D-1162). `changes.tsv`, `id_changes.tsv` and `decisions.yaml` stay with the user's records.
- **To HOME, a developer making a template:** on request, TEST_LAB writes `<recipe id>.data.yaml` beside the copies with paths `data/<file>.tsv` (D-1022, D-1148, D-1156; on request only for corrected copies, always for dummy data: D-1189 (f)); the user places the folder next to the recipe.
- **To BLUEPRINT (D-1163):** "New recipe from data files" is BLUEPRINT's: the user gives the corrected TSVs to BLUEPRINT; BLUEPRINT asks the id column of each table and the join key (D-1181, never `sample_id` assumed), proposes the types by the rule of 11.1, writes through `recipe_factory` (D-1135), and its build profile accepts a recipe with no plot yet (BLUEPRINT design section 5); HOME's gate is met at BLUEPRINT's export (D-1142). BLUEPRINT does not read `decisions.yaml`. This is BLUEPRINT slice BP-S12d (section 14).
- **No Claude helper in TEST_LAB** (D-1189 (g)): the helper is BLUEPRINT's only for now, gated, off by default. Dummy data is the way to work with an AI without real data.

### 11.1 The type suggestion (DECIDED D-1188: text for leading zeros and similar cases, changeable by the recipe maker; the exact rule PROVISIONAL)

`utils.field_suggest` reads every row of the column as text (no 100-row limit). A value is missing when it is empty after HOME's strip or is one of the table's missing-value words; missing values do not vote. Then, in this order:

1. **Text (`String`) when any value would not be written back the same by a number type.** Exactly: a value matching `^[+-]?0[0-9]` (a leading zero followed by a digit: `001`, `007`, `-01`, `+05`; `0`, `0.5` and `-0.25` do not match), or starting with `+`, or a run of digits longer than 15 characters (`123456789012345678`: beyond what a float keeps, and an id rather than a quantity). One such value makes the whole column `String`; the screen says why ("`001` keeps its leading zeros as text").
2. `Int64` when every value matches `^-?(0|[1-9][0-9]*)$` and fits in Int64.
3. `Float64` when every value matches `^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$`.
4. `Boolean` when every value is `true` or `false` (any capitals); `Date` when every value is `YYYY-MM-DD` and a real date.
5. Otherwise `String`.

The suggestion is a proposal: the recipe maker can change any type in BLUEPRINT's form before saving (D-1188), and the form says what the change does ("`001` will be read as 1"). No column is marked `is_entity_id` by its name, and no join key is assumed (D-1181). The amended proof of BP-S11c: "the suggestions of `utils.field_suggest` equal TEST_LAB's before the move, except the listed changes: rule 1, all rows read as text, no column marked as id by its name".

---

## 12. Gating (DECIDED D-1158, D-1185)

- One switch for all TEST_LAB tools: `features.test_lab_enabled` (D-1185; ADR-071 positive inclusion; validator `app_features_validator.py:20`). Off: no Test Lab tab, no TEST_LAB sidebar, `test_lab` and `app.testlab` never imported (test), HOME's messages say "correct them at the source" and carry no TEST_LAB hint.
- On (D-1185): the release for scientists, `release/app_features_release.yaml` (today `test_lab_enabled: false`, line 13), and `developer.yaml:16`, `qa.yaml:30` as today. Off: `web-demo.yaml` and the pipeline files (`pipeline-static.yaml`, `pipeline-exploration-simple.yaml`, `pipeline-exploration-advanced.yaml`). The other files (`standalone.yaml`, `demo-vetinst.yaml`) stay off as today (PROVISIONAL: no decision names them).
- No Claude helper key in TEST_LAB (D-1189 (g)).

---

## 13. Tests that can fail (each one: break the code once and see it fail; principle 5)

**Real-data fixtures** (built by the tests from text, as the prototypes did; no file of `USER_DIRECTORY`): ids `001` to `150` (numeric-looking, more than 100 rows, a text value after row 100); `æ ø å Æ Ø Å` in ids and values in UTF-8, Windows-1252 and Latin-1, `Å` in both Unicode forms; a UTF-16 file with and without byte-order mark; CRLF and CR-only line ends; a UTF-8 byte-order mark; each kind of 5.8 inside and at the end of an id; `S1` and `S1␠` in the metadata; `S-009`/`S009`, `S1-2`/`S12`, `S01`/`S001`/`S1`, `S011`/`S001`; `2-Sep`, `1.23457E+11`, `0,5`, `1.024`, `2023.0`; an Excel workbook with an empty sheet, an id stored 1 shown `001`, a date, an 18-digit number, a sheet name with `ø`. **The `.xls` fixture** cannot be made by the libraries in the venv (no `.xls` writer: `xlrd` and `xlwt` absent); it is a small committed binary of invented values made once with LibreOffice from an `.xlsx` the test file also builds (the recipe of `tmpAI/testlab_rev3/make_xlsx.py`), with a line in the test that says how (PROVISIONAL).

| Test | What it checks | Fails when |
|---|---|---|
| trim equals HOME's strip | for every code point, TEST_LAB's trim and `declared.py`'s strip give the same text | a Python strip is used, or Polars changes its set |
| no silent change, by an independent applier | a second applier, written in the test file from the format of `changes.tsv` only (it does not import `test_lab.cleaning`), applies each row to the strictly decoded original and writes UTF-8 with LF; its result equals TEST_LAB's copy byte for byte; HOME's `ingest_file` of the copy gives the same cells | a change is made outside the one pass, not logged, or logged with a wrong line or column |
| inside values, ticked | each kind of 5.8 is listed with its count and ticked; "Accept" changes exactly the cells of ticked kinds; an unticked kind leaves its cells byte-equal and is recorded "kept as written"; nothing inside a value changes before the click; every change has a `changes.tsv` row naming the kind | a value changes silently, an untick is ignored, or a change is not recorded |
| U+200C/U+200D not ticked in their scripts | a value with letters of a joining script keeps U+200C unticked | the safe default is lost |
| replay | the same inputs and decisions give the same bytes of every output, whatever the order of the files | an order or a time leaks into the copy |
| no copy while open | Write is refused while one item (field items included) is open; allowed when the rest are "keep separate" | D-1179, D-1189 (e) broken |
| never merges | `variant_groups` returns groups only; no value changes; the same groups for the input reversed | a level merges or depends on order |
| weak never strong | `S1-2`/`S12` and `S01`/`S001` appear only in weak groups | a key is too loose |
| NFKC never | `²` and full-width digits are not grouped with `2` | NFKC used |
| suggestions are clean | no suggested value holds a format character or a non-NFC form (F12) | the metadata's raw form is suggested |
| similar spellings are suggestions | `S011`/`S001` is offered with the risk sentence, not preselected, absent from every bulk action; nothing changes without "Use"; an id present in every file is never offered; "Not the same" is not offered again on replay | a fuzzy pair is applied or preselected |
| field choice stays in its column | a "use" on `country` changes no other column | the scope leaks |
| repeat created by the trim | `S1`/`S1␠` in the metadata becomes an item with lines 153, 154 of the original | the re-check is skipped, or copy lines are shown |
| line numbers | a quoted line break and a dropped empty line keep the original numbers in `changes.tsv` and every message | row numbers are used |
| numeric-looking ids | `001` to `150` stay text in the copy; HOME's read of the copy gives `001` | a type is inferred anywhere |
| encodings | Windows-1252 and Latin-1 `æøå` convert; UTF-16 with and without BOM convert; a wrong name is refused with line and byte; Latin-1 named on a file with bytes 93/94 gives the warning | a substitute character is written, or the decode is lenient |
| HOME reads every copy | `ingest_file` of each copy as String columns gives exactly TEST_LAB's cells | the writer and HOME's reader disagree |
| Excel `.xlsx` | the empty sheet does not stop the others; `001` shown/stored is an item; the 18-digit number is an item; `2023` is written `2023`; a date is `YYYY-MM-DD` and in the change table | today's `reformatter.py` behaviour (F7) |
| Excel `.xls` | the fixture converts: sheet `prøver`, `Tromsø`, `Ålesund`, `Bodø` intact; the empty sheet `tom` is said and stops nothing; dates `YYYY-MM-DD`; each whole-number column is told as Q3 decides; an unreadable `.xls` is refused with its reason | `.xls` refused, letters damaged, or the lost display format not said |
| reuse | a record on unchanged files applies all decisions after "Reuse"; on a changed file only decisions whose values all remain; nothing applies before "Reuse" | reuse is silent, or applies to new values |
| revert | Undo reopens the item (and a kind of 5.8); the copy after Undo and a new decision equals a fresh run with that decision | the log and the state disagree |
| HOME warning | a fixture with `S010`/`s010` and `S1`/`S1<U+200B>` gives the look-alike lines; HOME's frame hashes are equal with and without; the shipped recipes give no new line and an unchanged id log | the warning touches data, or is missing |
| HOME words for not-UTF-8 | the merged tests kept (`test_ingest_file.py`, `test_data_import_check.py`); after TL3 a Windows-1252 file names its byte AND its line; with TEST_LAB on, Data Import adds "Test Lab converts it to UTF-8"; with it off, the words are as built | the order of the checks is wrong, the line is missing, or the hint appears without TEST_LAB |
| detector agreement | on every encoding fixture, the verdict of `utils.text_encoding` equals what HOME's ingestion does (`ingest_file`, `validate_read`), and TEST_LAB's proposal names the same encoding; a grep test finds `_utf16_guess` and byte-order-mark byte strings only in `utils/text_encoding.py` | a second detector appears, or ingestion stops calling the moved one |
| Latin-1 or Windows-1252: the preview | a file with bytes 80 to 9F named Latin-1: the preview shows that line in both readings and the warning; a file without such bytes: no warning | the only guard between the two names is missing |
| headers | `country<U+200B>` and a byte-order mark at the start of the second header are shown spelled at the trim step; after the decision HOME's read of the copy finds `country`; `country` and `country␠` are an item and no copy holds two equal headers | a header is changed silently, or a repeated header is written |
| a CR inside a quoted cell | `"Nor<CR>way"`: one cell, not a new row; an item (suggestion: a space); later lines unchanged | a CR inside quotes is taken as a line end |
| UTF-16 with a quoted line break | converts to one row; later rows keep the original lines | lines are counted on bytes |
| one Data Import rule | `data_import_check` uses `app.shared.file_check.check_file` (identity); same verdict and words on the fixtures by both routes | a copy of the rule appears |
| dummy data | same seed, same bytes; no error: HOME's `build_report` says the ids are equal; each planted id error is found by the set check; `errors.tsv` lists exactly what was planted | resampling, a global seed, or a silent error option |
| dummy from a header line | from `isolate_id, country, year` nothing is marked as the id column until the user picks one; every column starts as text | a role is guessed from a name (D-1181) |
| anonymise | missing id refused with line; codes independent of row order; one mapping over files; a hash code cannot be recomputed without the mapping file and is equal with it; a code clash stops the run; a custom format with `{original}` is refused; "Put the real ids back" with the mapping gives the original files' ids byte for byte | today's behaviour (F14), or a lossy round trip |
| recipe ids | `utils.recipe_ids` and the script give the same verdict on a folder with two recipes of one id; TEST_LAB's entry says the same | a second rule appears |
| type suggestion (BP-S12d) | `001`, `+47`, an 18-digit id give `String`; `0`, `0.5`, `-0.25`, `2023` give numbers; a text after row 100 is read; the recipe maker's change of type is kept | a leading-zero column becomes a number, or the 100-row limit returns |
| no column name assumed | no Python code file of `test_lab` or `app.testlab` holds the text `sample_id` (grep over code only) | D-1181 |
| gating | flag off: neither `test_lab` nor `app.testlab` in `sys.modules` after a headless start; no tab; the release file turns it on | ADR-071, D-1185 |
| boundary | the rules of 2.3, each shown failing on a planted file | an import of HOME's code |

**Without a browser:** everything above but the screen. **With a browser** (TL9, a few): add files, name an encoding, accept the ticked fixes with one kind unticked, decide an item, Undo, Write; the check against a recipe.
**What these tests do not catch:** that the one detector is right for an encoding outside the fixtures (Mac Roman, UTF-16 without a mark and without ASCII text); synonyms (`NO`, `Norway`, `Norge`); a wrong decision by the user; Excel damage already in the source; how Excel showed the numbers of an `.xls`; an encoding named wrongly that still decodes (Windows-1252 for a Latin-1 file differs only at 80 to 9F; the preview is the only guard); whether the words are clear (TL-W); speed on very large files (measured in TL4 on `stress_test_master`'s 10,000-id data; budget PROVISIONAL: 10 s for 100,000 rows of 30 columns); HOME's session rules (section 7).

---

## 14. Slices

Order rule (as BLUEPRINT): the shared pieces and HOME's small changes first, each with its proof; the risky logic (the cleaning core) before the screen; the screen after Eve has read the words; the retirements and records last. Every slice updates `@deps` and runs `build_dep_graph.py`. Size: S under 150 lines changed, M 150 to 500, L over 500 (reasoned). "Proof that HOME is unchanged" as in BLUEPRINT's plan: for a slice that touches HOME or shared code, the golden baseline (`assets/scripts/golden_baseline.py --check app/tests/golden/baseline.json`), the full headless suite, the browser tests `select_browser_tests.py` selects plus the smoke set (D-0798), and the records named in the slice made before and compared after.

| # | Slice | Tests that can fail | Proof that HOME is unchanged | Size | Model | After | Tag |
|---|---|---|---|---|---|---|---|
| TL0 | Boundary rules of 2.3 added to BLUEPRINT's boundary test file | each rule fails on a planted tree; the old imports of 2.3 in the allow-list with TL10 as remover | test file only; HOME suite green | S | [sonnet/low] | BP-S1 | PROVISIONAL |
| TL1 | `utils.value_variants` (6.1) | never merges; order; weak never strong; NFKC never; clean suggestions; spelled forms | new module no HOME file imports yet | M | [sonnet/high] | - | D-1161 |
| TL2 | HOME's look-alike warning (6.2): `build_report`, `report_lines`, `as_dict`, `id_warning` pointer | the HOME-warning test | golden baseline; the id log of every shipped recipe byte-equal before and after; HOME's id tests; frame hashes equal; selected browser tests of the id warning | S-M | [sonnet/medium] | TL1 | D-1178 |
| TL3 | Move HOME's detector (`ingestor.py:130-167`) to `utils.text_encoding`; ingestion calls it and keeps its words; add the line of the first bad byte, the Windows-1252 reading of that line, TEST_LAB's proposal; Data Import's "Test Lab converts it to UTF-8" where TEST_LAB is offered (6.3) | detector agreement; the Latin-1 preview; the line named on a Windows-1252 fixture (fails first); the hint with the flag on and off; the merged tests unchanged and green | the verdict on every shipped data file and every encoding fixture equal before and after (words differ only by the added line and, with TEST_LAB on, the hint); golden baseline; Data Import tests; selected browser tests of Data Import | S-M | [sonnet/high] | - | D-1190, D-1164 |
| TL4 | `test_lab.reading`: text, `.xlsx` and `.xls` to text cells with original lines, the named encoding (strict; proposal from `utils.text_encoding`), Excel shown/stored and damage items, `.xls` whole-number columns (Q3), the automatic tier with counts, header items | the encodings, Excel, `.xls`, line-number, numeric-id, trim, header, quoted-CR and UTF-16 line-break tests; HOME's read of the cells agrees; speed measured | TEST_LAB only; TL0 boundary test | M-L | [sonnet/high] | TL1, TL3; `fastexcel` declared (Q4) for the `.xls` part | D-1164, D-1176, D-1189 |
| TL5a | `test_lab.cleaning`, the findings (pure, nothing written): the set check over the cells of TL4, the kinds of 5.8 with counts, groups with `utils.value_variants`, suggestions, similar spellings (5.9), field groups, header items, the re-check after the trim | never merges; suggestions clean; similar spellings are suggestions; repeat created by the trim; field scope; a group spanning the metadata and a data table; two headers equal after the trim | TEST_LAB only; TL0 boundary test | M | [sonnet/high] | TL4 | D-1160, D-1161, D-1175, D-1177, D-1186, D-1187 |
| TL5b | `test_lab.cleaning`, decisions and writing: "Accept the ticked fixes" with unticks, decisions and bulk per kind, the Undo log, the open count, the one pass that writes the copies and `changes.tsv`, `id_changes.tsv`, `decisions.yaml`, `report.txt`; reuse of a record | no silent change (independent applier, written first); inside values ticked; replay; no copy while open; reuse; revert; HOME reads every copy | TEST_LAB only; TL0 boundary test | M-L | [opus/high] | TL5a, BP-S8b | D-1175, D-1179, D-1180, D-1184, D-1192 |
| TL6 | `app/shared/file_check.py` extracted from `data_import_check._check_one` (2.2); HOME calls it | identity test; the differential test of section 7 | `test_data_import_check.py` and `test_session_sandbox.py` unchanged and green; golden baseline; selected browser tests of Data Import | M | [sonnet/high] | BP-S7, TL3 (both touch `data_import_check.py`) | D-1162, D-1137 |
| TL7 | `test_lab.dummy` (section 8, the three entries) replacing the AquaSynthesizer class and CLI, and its panel in `app/testlab` | the dummy-data tests; dummy from a header line; the cross-check with TL5a's set check | TEST_LAB only; `generate_demo_data.py` and its test untouched; gating test | M-L | [sonnet/high] | TL1, TL5a, TL9 | D-1159, D-1175, D-1181, D-1187 |
| TL8 | Anonymise (section 9): sorted codes, missing id, one mapping, pseudonymisation words, the keyed hash (D-1194), the custom-format refusal, "Put the real ids back" | the anonymise test | TEST_LAB only | M | [sonnet/medium] | TL4 | D-1175, D-1187; bugs D-1147 |
| TL-W | Eve reads the words of 3.3, the kinds of 5.8 and the screen sketch of 3.1 | her corrections written into 3.3 and 5.8 | no code | - | Eve | TL5a | process |
| TL9 | `app/testlab/`: services (run state, usable-in-HOME check of section 7, the zip), handlers, words; `TestLabSettings` from `server.py`; HOME's router places it; the two sidebar texts from `app/testlab/words.py` (new file in the new package) | a few browser tests (3.2 journey); gating test; boundary test | `server.py` and `home_theater.py` change: HOME suite, golden baseline, selected browser tests plus the smoke set; the right-sidebar smoke test follows the new texts | M-L | [sonnet/medium] | TL0, TL5b, TL6, TL8, TL-W, BP-S7 | PROVISIONAL (screen) |
| TL12 | `utils.recipe_ids` moved from `check_recipe_ids.py:32-60` (the script calls it); TEST_LAB's entry "Recipe ids" | the recipe-ids test; the script's own tests unchanged | `check_recipe_ids.py` output equal on the shipped folders | S | [sonnet/low] | TL9 | D-0923, D-1187 |
| BP-S12d | BLUEPRINT "New recipe from data files" (D-1163, D-1181): a headless draft action on `recipe_factory` and `utils.field_suggest` with the rule of 11.1; BLUEPRINT S18 shows its button | the type-suggestion test; no `sample_id` in the code; the new draft passes BLUEPRINT's build profile and, with a plot added, HOME's gate | BLUEPRINT only (BP-S1 boundary test) | M | [sonnet/high] | BP-S11c, BP-S12 | D-1163, D-1181, D-1188 |
| TL10 | Retire per section 10 (10.1, 10.2, 10.3, 10.4: scaffold code and scripts with their consumer tests, old handlers and shell, HOME's empty-state hint, `libs/id_reconciliation`); tombstones | the allow-list of TL0 is empty; a grep test finds none of the retired names in `app/` and `libs/`; HOME suite | HOME suite, golden baseline, selected browser tests; `test_empty_data_analysis_recipe_startup` follows the new hint | M | [sonnet/medium] | TL7, TL8, TL9, TL12, BP-S12d | D-1175, D-1187, D-1163 |
| TL-G | Gating (section 12): `release/app_features_release.yaml` turns TEST_LAB on | every deployment file validates; flag-off test; the release starts with the Test Lab tab | every deployment starts as before (headless start test); `test_demo_deployment_file.py`, `test_demo_without_blueprint.py` | S | [sonnet/low] | TL9 | D-1158, D-1185 |
| TL-D | Records (section 10): ADR, `rules_test_lab.md`, `spaces/TEST_LAB.md`, `developer_workflow.md`, `current_limits.md`, user documentation, UML through the StarUML tool then `audit_uml_model.py --project-root .`, `@deps` | `audit_uml_model.py`, `audit_docs_sync.py` pass; a grep for the retired names in `.claude/design` and `docs` finds only tombstones | records only | M | [sonnet/medium] | TL10 | process (UML and ADR Sync Law) |

The slices TB1, TB2, TB-W, TB3 and TB-D of section 17 (17.13) are listed there; they add no row to this table until Eve confirms them.

**Before the build, outside the slices:**
- **Done:** `utils` declared in `libs/test_lab/pyproject.toml` (D-1182, merge 81ea6eec); branch `task/id-encoding-fixes` merged (a23b0281, 489fe664).
- **Decided (D-1196):** `"fastexcel>=0.11.0",` added to `dependencies = [ ... ]` of `libs/test_lab/pyproject.toml` (after `"pyyaml>=6.0.0",`), the same form as `libs/ingestion/pyproject.toml:12`. It blocks only the `.xls` part of TL4.

---

## 15. Build plan: TEST_LAB inside BLUEPRINT's plan (DECIDED D-1184: plan B)

Rules of BLUEPRINT's plan kept (its section 12): one Opus slice at a time; at most two Sonnet slices at once beside it, each in its own worktree on separate files; each merge runs the proof of its column. Each step has two Sonnet seats; "then" in a seat is a slice that starts when the one before it in that seat is merged. Eve's readings (TL-W, BP-S17) are not agent seats. The step numbers below are the combined plan; the step numbers written in `tasks.md` (BP-S1 to BP-S21) are BLUEPRINT's own plan, and from BP-S11 on they are one less than here (D-1184: BLUEPRINT's later work one step later).

| Step | Opus slice (one at a time) | Seat 1 (Sonnet) | Seat 2 (Sonnet) | Gate before the next step |
|---|---|---|---|---|
| 1 | BP-S10 text edits | BP-S1, then BP-S3 | BP-S2, then BP-S4 | as BLUEPRINT |
| 2 | BP-S7 `app/shared` | BP-S5, then BP-S21a | BP-S6 | as BLUEPRINT |
| 3 | BP-S8a `read_table` | BP-S9, then **TL0** | **TL1**, then **TL3** | as BLUEPRINT; TL1 tests; TL3's HOME proof; TL3 and BP-S8a on separate files (`ingestor.py`, `data_import_check.py`, `utils` against the orchestrator and `app/shared`; reasoned) |
| 4 | BP-S8b | BP-D1 (starts when S9 is in) | **TL4**, then **TL5a** | as BLUEPRINT; TL4 and TL5a tests; speed measured |
| 5 | **TL5b decisions and writer** [opus/high] | **TL2**, then **TL8** | **TL6** | TL5b's tests (independent applier first); HOME proofs of TL2 and TL6 |
| 6 | BP-S11 | BP-S8c, then BP-D1 finished | BP-S11c (with 11.1) | as BLUEPRINT; Eve reads the words (TL-W) during this step |
| 7 | BP-S12 | BP-S11b, then BP-S16a | **TL9** screen, then **TL7** | as BLUEPRINT; TL9 browser tests, HOME suite and smoke set: **first version of TEST_LAB in the app** (behind its flag; on in the release after TL-G); TL7 cross-check |
| 8 | BP-S13 | BP-S12a, then BP-S14 | BP-S12c, then **TL-G**, then **TL12** | as BLUEPRINT; TL-G and TL12 tests |
| 9 | BP-S16 | BP-S15a, then **BP-S12d** | BP-S15 | as BLUEPRINT; BP-S12d tests |
| 10 | (no Opus slice) | BP-S16b | BP-S16c; BP-S17 (Eve) | as BLUEPRINT |
| 11 | (no Opus slice) | BP-S18, then BP-S19 | BP-S20 (after S18), then **TL10** | as BLUEPRINT; TL0 allow-list empty |
| 12 | (no Opus slice) | BP-S21, then BP-D2 | **TL-D** | audits of UML and documents pass |

**Stack batches (section 17):** slices TB1, TB2, TB-W, TB3, TB-D (17.13) fit steps 5 to 8 (TB1 and TB2 beside TL5b, TB-W with TL-W, TB3 after TL9, TB-D with TL-D) and take no seat of BLUEPRINT's chain; they are PROPOSAL until Eve confirms the order.
**The TEST_LAB slices on the steps:** TL0, TL1, TL3 step 3; TL4, TL5a step 4; TL5b (Opus), TL2, TL8, TL6 step 5; TL-W (Eve) step 6; TL9, TL7 step 7 (first version); TL-G, TL12 step 8; BP-S12d step 9; TL10 step 11; TL-D step 12.
**What slips in BLUEPRINT:** its Opus chain from S11 on, one step (S11 to step 6, S12 to 7, S13 to 8, S16 to 9), with the Sonnet slices of those steps; its steps without an Opus slice move from 9, 10, 11 to 10, 11, 12, so its first screen (BP-S18) comes at step 11 instead of 10. Steps 1 to 4 do not move. Added to BLUEPRINT: BP-S12d in step 9 and the amended proof of BP-S11c (11.1). No step has more than two Sonnet slices at once (checked row by row).
**If TL5a is late:** the Opus lane takes BP-S11 at step 5 and TL5b at step 6, so it never waits; TEST_LAB's first version then comes at step 8 (reasoned).

**Points of no return and what checks them:** TL3 moves HOME's encoding detector (verdict identity on every shipped data file and fixture; can be reverted alone); TL2 changes what HOME says about ids (shipped-recipe records, golden baseline); TL6 moves HOME's Data Import rule (identity and differential tests); TL9 changes `server.py` and HOME's router file (HOME suite, smoke set); TL10 deletes the old TEST_LAB, the scaffold and `id_reconciliation` (empty allow-list, grep tests; after the new screen and BLUEPRINT's new-recipe action are in). For the user, the point of no return is Write: nothing is written while an item is open, the copy is re-checked with HOME's own read, and the originals are never written.

---

## 16. Questions for Eve (Q1 to Q4 ANSWERED 2026-12-10, D-1193 to D-1196; each was answered with a letter)

**Q1 (ANSWERED (b), D-1193: always listed; a later move to (a) is possible). Similar spellings: shown always, or only when you ask?** (D-1187 keeps fuzzy matching; F4; 5.9.) The tool can propose that two ids are the same sample written slightly differently, for example `S011` and `S001`. Such guesses are often wrong: these two may be two real samples. (a) Only when you press "Look for similar spellings"; the pairs are suggestions, you take one with a click, and pairs you do not take block nothing. (b) Always listed with the other items; each pair must be answered ("use" or "not the same") before the copies can be written. Recommendation: (a). The guesses are often wrong, and with (b) every run would ask you about pairs that are clearly different samples; with (a) the tool still offers them, and nothing is ever changed without your click.

**Q2 (ANSWERED (a), D-1194). The hash codes of the anonymiser** (D-1187 keeps the hash mode; F14; section 9). Today a code is computed from the id alone, so anyone with a list of possible ids (`S0001` to `S9999`) can find which code is which sample. (a) A secret, made at random for each run and written only in the mapping file, goes into every code: without the mapping file nobody can find the ids. Plainly: the codes are the same across runs only if you keep the mapping file (it holds the secret) and give it back; without it every run gives different codes. (b) Keep today's codes (the same id always gives the same code, without any file), and say on screen: "Not anonymous: anyone with a list of possible ids can find the real ids." Recommendation: (a). The point of the tool is to share data without the ids; (b) does not protect structured ids such as `S0123`. Both are labelled pseudonymisation.

**Q3 (ANSWERED (a), D-1195). Old `.xls` files: what Excel showed is lost** (D-1189 (d); F9; 4.1). The libraries in the app read an `.xls`, letters `æ ø å` included, but they cannot see how Excel displayed a number. A sample number shown as `001` in Excel is read as `1`, and nothing in the file says that zeros were shown; a number of 18 digits or more also loses its last digits, because the old format stores numbers as floating-point values. (a) For each column of whole numbers in an `.xls` that the recipe or you mark as an id column (and any other column you mark; not every whole-number column, since counts and years are whole numbers too and would only add noise), one item you answer before the copies are written: "write as stored (1)" or "I will save it as .xlsx and add it again". (b) Convert as stored and show one line of information per such column; nothing to answer. Recommendation: (a). A lost leading zero changes an id silently (`001` becomes `1`, a different sample in HOME); one click per marked column makes you look at it.

**Q4 (ANSWERED (b), D-1196: an agent added the line this once). Your line in the packaging file for `.xls`** (F9; section 14). TEST_LAB needs the reader `fastexcel` declared in `libs/test_lab/pyproject.toml` (one line, `"fastexcel>=0.11.0",`, after `"pyyaml>=6.0.0",`); the app already has it, for HOME's ingestion. (a) You add the line yourself (packaging files are yours). (b) An agent adds it this once (D-1182 was a one-time exception for F17 only: `utils` in test_lab and `pyarrow` in utils; it does not cover this line). Recommendation: (a), since packaging files are your practice; it blocks only the `.xls` part of TL4 at step 4, so it is needed before then.

**CONFIRM (no question needed unless you disagree):** F3 (ADR-084 section 1 kept: the decision record is a file you hold); the folder name `app/testlab/`; the weak kind "one id inside another" (`S001`/`S001_R1`); two conveniences added by the design: "Save my choices so far" and a bulk decision per kind (always listing what it covers); the list of kinds of 5.8 (you read it in TL-W); the type rule of 11.1; `standalone.yaml` and `demo-vetinst.yaml` keeping TEST_LAB off (section 12).

What this design cannot show: whether the screen is easy to use (TL-W and after TL9); how often real files hold synonyms that no rule finds; the speed on very large files (measured in TL4); whether the one detector is right on encodings outside the fixtures; how well symbols survive each conversion (UNICODE-NORDIC-STUDY).

---

## 17. Stack batches: combine the results of several batch runs (DECIDED D-1211, D-1213 to D-1221, D-1223, D-1224; a point with no decision stays a PROPOSAL; added 2026-12-11, answers folded in 2026-12-11)

Eve answered B1 to B7 and the question of how the files are given on 2026-12-11 (D-1213 to D-1221, D-1223, D-1224; the answers are in the text below with their D-number; the old list of questions is 17.14, now answered lines). Sources read: ledger D-1211 (the tool is built in TEST_LAB as a preparation tool, option A of the panel), D-1213 to D-1221, D-1223, D-1224 (her answers), the panel on the input (`tmpAI/panel/batch_input/user.md` and `architect.md`), D-0415 and D-0416 (the case "resequenced sample"), D-0775 and D-0828 (the metadata holds each id once), D-0584 (why the ids are completed), D-1158 and D-1166 (TEST_LAB goes into the app, gated), D-1202 and D-1212 (several files, one mapping per id; a conflict is refused and named), the panel `tmpAI/panel/batch_concat/` (scientist, architect, user, `check.txt`) and the scout `tmpAI/reports/batch_concat_scout.md`. Tags are those of the top of this page. **DECIDED (D-number)** = her answer; **PROPOSAL** = a point no decision covers; each has a number P1 to P27, a short why and the alternative (17.12). Evidence: **verified** (read or run), **reasoned**.

### 17.0 Flags first

| # | Flag | Evidence |
|---|---|---|
| G1 | **The panel's main worry about option A is met by the record, not by a recipe step.** The scientist and the architect recommended C (the choice inside the recipe, so that lineage and export show it); Eve decided A (D-1211). The cost of A is real: HOME's lineage starts after the choice, and the export of a HOME analysis does not hold the choice. The design therefore makes the record (17.7) complete enough to stand in for it (the rows not kept are kept, every choice is listed with its counts), and says on the screen and in the README of the written folder: "The choice of the batch was made in TEST_LAB; keep this record with your results." This is a consequence Eve accepted by choosing A; it is said here so that nobody builds the record as an extra. | reasoned; panel scientist and architect |
| G2 | **A correction to the brief of this task and to the architect's point 2: an id that loses all its rows in a table does not always "vanish with no marker".** HOME completes the ids before any step: every table that takes part (a table of `data_schemas` that declares `is_entity_id`, and the metadata) gets one empty line, marked "missing in original table", for each id of the union that it lacks (`id_completion.py` docstring; D-0584, D-0586). So in a table that takes part the id comes back as an EMPTY MARKED LINE, which says "no result" although the sample had results in the batch that was not chosen. In a table that does not take part (a look-up, a table with two id columns such as the cgMLST pair table, D-1063) the id disappears without any line. Both cases are named to the user before Write (17.6), because in both the figures change and nothing in HOME says why. An id cannot lose all its rows in EVERY table: it is kept where the chosen batch holds it. | verified: `libs/utils/src/utils/id_completion.py` lines 1-25; D-0584 |
| G3 | **TEST_LAB is stateless and the original files are never written** (ADR-084 section 1 kept, F3; `spaces/TEST_LAB.md` "Key Design Constraints"). The decisions live in the browser session while the run lasts and in the record the user downloads. | verified |
| G4 | **The tool changes no id.** An id written `S1`, `s1`, `S1` plus a no-break space or `S1-2` is a different id here, as everywhere in TEST_LAB (D-1161; HOME never changes an id). The tool lists such pairs and points to "Prepare and check files" (17.5). Only the automatic trim of HOME's strip applies before ids are compared (F6), so "same id" means "the same id HOME would read". | verified: F6, D-0775 ("judged on the id as read") |
| G5 | **The metadata never holds an id twice** (D-0775, D-0828). A metadata type in this tool is therefore never "stacked with repeats": after the choice each id has one row, and a metadata file of a single batch with a repeated id is refused as HOME refuses it (17.3). | verified: ledger lines 921 and 977 |

### 17.1 What the tool does, in six sentences

The user gives the result files of several batch runs of the same pipeline (the batches come from the same run in the same way, so columns and kinds of values should agree, D-1213): for each batch, one file per output type (for example `resfinder`, `mlst`), as tab-separated text. The tool stacks the batches, type by type, and stops with a list when the structures or the kinds of values differ (D-1217). It lists every sample id that appears in more than one batch, with what each batch holds for it. The user chooses, for each repeated id, the one batch that is kept, in all output types at once (D-1213, D-1214); nothing is chosen for the user. This removal of the rows of an id repeated because a poor sample was sequenced again is the one job of the tool beyond stacking (D-1213). The tool writes one combined file per output type (the recipe keeps one file per table), the rows that were not kept, and a record of the choices. Nothing is kept by the app afterwards and the original files are never changed.

**Where it fits in the order of work (DECIDED D-1224 for steps 1 and 2; PROPOSAL P1 for step 3):** 1. convert to TSV (Excel files are converted first with TEST_LAB's conversion, 17.2), 2. stack batches, 3. if wanted, run "Prepare and check files" (the set check, section 5) on the combined files. The order is written in the documentation and in the help text of TEST_LAB (slice TB-D, 17.10; D-1224). The combined files are ordinary files, so spelling differences, decimal commas, invisible characters and the check against a recipe are the set check's work and are not done twice. *Why:* one rule for each thing (2.4). *Alternative:* the tool runs the cleaning assistant itself: rejected, it would be a second copy of section 5.

### 17.2 Inputs: batches, output types, the id column (DECIDED D-1223 for how the files are given)

**How the files are given (DECIDED D-1223).** The user keeps one folder per batch, as the pipeline writes them. For each batch the user selects ALL the files of that folder in the browser's file dialog (several files at once: `ui.input_file(multiple=True)`, one box per batch). The tool does **not** take a folder and does **not** take a zip: Shiny 1.6 has no folder input and no zip support (verified by the panel architect), and a zip would need unpacking on the server (path traversal, size, bombs). The browser sends the file names, not the name of the folder, so the tool cannot read the folder's name (reasoned). **A batch** is therefore a typed name plus the files selected for it, one file per output type; the formats and the encoding are those of section 4, read by `test_lab.reading` (text cells, the encoding named by the user, strict decode).

**Excel is not read here (DECIDED D-1223).** A file that is a workbook (`.xlsx`, `.xls`) is refused with the cell named and: "Excel files are not read here. Convert them to tab-separated text first with the conversion of 'Prepare and check files' (it writes UTF-8 tab-separated files), then come back. Nothing was changed." The conversion is the one of section 4 (reader per format, one writer, shown and stored values, D-1189), not the old `reformatter.py` (F7). *Why:* a workbook carries decisions (whole numbers, `.xls`, empty sheets, D-1195) that belong to the set check; one rule for each thing. The order is also the one of 17.1 (D-1224).

**The screen is a grid** (row per batch, column per output type), the cell holds the file's NAME, which the user can read and change; it is the screen where the user confirms what the tool proposed:

- **How a batch is named (PROPOSAL P2).** The user types the name; it is required, unique (after trim), at most 40 characters, with no tab and no line break. The box is filled with a proposal, the part that the names of the batch's files have in common (the folder's name is not known to the tool), and the user accepts or changes it. *Why:* the tool cannot know what a batch is called in the user's work. *Alternative:* a zip or a folder gives the name: not possible (D-1223).
- **Which file is which output type (DECIDED D-1223 that the tool checks a common pattern, proposes, and the user confirms; the detail of the rule PROPOSAL P3).** The tool checks that the batches share a common pattern of file names: each output type is found by the same file name in every batch. A file name has a "pattern" in two steps: (1) the exact same name in every batch (`resfinder.tsv`); (2) failing that, the same name after a part that is the same for all files of one batch and differs between batches is taken off (a run prefix such as `run42_`). The tool PROPOSES the type of each file from the pattern and the user confirms or changes each cell in the grid; **nothing is taken without that confirmation** (the user panel's recommendation; the reason is principle 2, nothing changes a result silently; D-0968 is about the data-path fallback and is not cited for this). The tool says "no common pattern found in the file names" when there is none, and the user assigns each file by hand. Pitfalls named on the screen: **two files of one batch that match one type** (`mlst.tsv` and `mlst_old.tsv`) are both shown, none is proposed and the cell is left open until the user picks one; a file that matches no type is listed as "not used" (it is never stacked); the **file name is shown in every cell**, so a file in the wrong cell is seen. An output type has a name typed by the user (the name of its combined file); it must not hold a path separator and is checked with the path budget of the written names (D-1165, `utils.path_length`), refused and never changed silently. *Alternative:* assignment by file name only, with no confirmation: rejected (the user panel: a misdetected type is invisible).
- **The id column (D-1181, DECIDED: nothing is assumed).** The user names the id column of each output type; it must have the same name in every batch of that type (it is a column of the stack, 17.3). A look-up type with no id column is allowed: it is stacked but takes no part in the choice (its rows are all kept, said on the screen; PROPOSAL P4). *Alternative:* a type without an id column is refused: simpler but then a pipeline with a look-up output cannot use the tool.
- **A batch with no file for a type (DECIDED D-1218).** A grid cell may stay empty only when the user ticks "this batch has no results of this type"; a **warning is shown** where the tick is set and in 17.6 ("batch 3 has no mlst: its samples have no mlst result"). An empty cell without the tick stops the run with the cell named. *Why:* a forgotten file would otherwise shrink the type silently, and every sample of that batch would be missing there.
- **Optional, typed by the user, shown at the choice and written to the record (PROPOSAL P6):** per batch a note ("pipeline version" or anything else, free text, never read for a rule); once per run the user's initials ("typed in the app, not checked", as HOME's audit log, D-0677); up to three columns the user ticks as "show this at the choice" (for example a coverage or a quality column of an output type). *Why:* the quality hint of the panel, with no column guessed from a name (D-1181 and principle 2). *Alternative:* a fixed list of names looked up in the headers: rejected, a guessed role.
- **Words on the screen for the input (PROVISIONAL; the user panel's, read by Eve in TB-W):** "Each folder is one batch. Select all the files of one folder for one batch. Check that every file sits in the right batch and the right output type before you continue." / "Batch 3 has no file for resfinder. Tick 'this batch has no results of this type', or add the file. Without the tick, nothing runs." / "Excel files are not read here. Convert them first, then come back. Nothing was changed." / "The original files are never changed."

### 17.3 The strict stack

For each output type, the tool compares the headers of the batch files (as read, after the automatic trim of F6, so that a trailing space in a header is not a difference but is counted and listed):

1. **Same column names in every batch (PROPOSAL P7).** A column that one batch lacks, or has in addition, stops the run for that type. The screen lists, for each batch, "lacks: x, y; has in addition: z", each with its file and header line, and the other types are still checked so that every problem is shown at once. **Nothing is filled with empty values and nothing is guessed** (the scientist's check: a library's "diagonal" concatenation fills with nulls, widens whole numbers to decimals and keeps `S1`, `s1` and `S3` with a leading space as three ids; `check.txt`). Two names that differ only by capitals or by an invisible character are two different names here, shown with the invisible characters spelled (`utils.value_variants`, F12) and pointed to the header items of the set check (F16).
2. **The same names in another order (PROPOSAL P8):** the files are stacked by name, in the column order of the first batch, and the screen says "batch 3: columns in another order, stacked by name". *Why:* the order carries no meaning and nothing is lost. *Alternative:* stop on a different order too: stricter, but a pipeline that writes columns in a hash order would stop the user for nothing.
3. **A header name twice in one file:** refused, as HOME refuses it (the ingestion's rule), with the file and the line.
4. **Rows whose width differs from the header** (the width problems `reading` already lists): refused with the file and line, nothing is padded.
5. **A file with no header line at all** (empty): refused, the file named. **A file with a header and no rows** is a batch with no rows for that type: allowed, said ("batch 3 has no rows of mlst"), its header must still match.
6. **Different kinds of values across batches stop the run (DECIDED D-1217; the exact kinds PROPOSAL P9).** The batches come from the same pipeline in the same way (D-1213), so a column that holds a different kind of value in one batch means the files given are wrong: an error of the user when giving them. The tool **says so and stops**; it does not convert and does not choose. The stack itself works on text cells (as `reading` and HOME's ingestion do: nothing is typed, `ingestor.py` reads with `infer_schema=False`); for the check each non-empty cell is read into one kind and the kinds of a column are compared per batch: *number written with a point* (whole numbers and decimals are one kind, so a column with only whole numbers in one batch and decimals in another does not stop), *number written with a decimal comma*, *date*, *true/false*, *text*. Empty cells and the missing-value words are not a kind (the tool does not know the recipe's words). A column of one batch with several kinds is a kind of its own: "mixed". The kinds are read with the same rule as `utils.field_suggest` (11.1), so there is one typing rule, not two. The screen lists, for each column that differs, the batches with their kind and one example value with its file and line each ("column `coverage`: batch 1 numbers, batch 3 numbers with a decimal comma (`12,5`, file `mlst.tsv` line 4). The files given are probably not from the same run. Nothing was written."); every column is checked, so that all differences are shown at once. *Why:* Eve's decision; the earlier proposal (tell only, leave it to the set check and to HOME's strict read) is replaced. *Open detail for Eve (not a question that blocks):* whether whole numbers and decimals are one kind as above, and whether a column that is mixed inside one batch also stops (proposed: yes, as "mixed").
7. **Metadata type (DECIDED D-1219 that a metadata file per batch may be stacked as an option; the checks PROPOSAL P10):** a type the user marks as "metadata" (one row per sample) is stacked with the same choices and checked as the metadata of HOME is: an id repeated INSIDE one batch's file is refused with the repeated ids and their lines (`utils.id_completion.duplicate_ids`, `duplicate_ids_refusal`; D-0775). *Why:* the combined metadata must not hold an id twice, and a repeat inside one batch cannot be solved by choosing a batch. After the choice (17.5) each id has at most one row. **The user's own metadata** (made by the user, not by the pipeline) **is checked on its own** with the checks of the set check; that is a guideline for the user, written in the documentation, **not a function of this tool** (D-1219). *Alternative:* no metadata type: rejected by D-1219.

Nothing is written when anything above fails.

### 17.4 Which ids are "the same", and which are repeated

- **Compared as HOME reads them (G4):** the id cell after the automatic trim, as text, exactly. No case folding, no removal of invisible characters, no Unicode folding. A row whose id cell is empty (or only spaces) has no id: it is **kept as it is**, counted and listed with file and line, and belongs to no choice (PROPOSAL P11; the same rule as D-0593 to D-0596: the app does not repair it). The words "NA" or "-" are ids here, because the tool does not know the recipe's missing-value words; HOME and the set check do.
- **A repeated id (PROPOSAL P12)** is an id that appears in two or more batches in ANY output type. An id repeated INSIDE one batch is not a repeat for this tool: a long table (one row per gene per sample) has many rows for an id by design; the tool shows "rows per batch" so that the user sees it.
- **Ids that differ only by spelling are not merged (P13).** The tool runs `utils.value_variants` over all ids of all files and lists the groups ("`S010` in batch 1 and `s010` in batch 3 look alike; HOME would treat them as two samples; nothing was merged. Use Prepare and check files on the combined files, or correct the ids in the source and stack again"). The list is information; it does not block Write (the user may know they are two samples). *Alternative:* offer to merge them here: rejected, the set check owns that decision (5.3) with its record and undo.
- **An id in three or more batches (PROPOSAL P14; no keep-all, DECIDED D-1215):** the choice is one batch out of all those that hold it; the screen lists every batch with its counts. The user cannot keep the rows of two of three, and there is no option to keep all batches for an id (DECIDED D-1215).

### 17.5 The choice: what the user sees, and what the screen does not do

One screen part, "Repeated ids" (the same three-panel frame as 3.1; the user decides, the app never decides, D-1213): left, the steps; centre, the id being decided; right, the decisions with Undo. **Every repeated id must be decided before Write is enabled** (the rule of D-1179 for the set check, applied here: PROPOSAL P15; an id left open would have its rows from every batch stay, which is the very thing the user came to remove). Counter always visible: "9 of 17 repeated ids decided."

At the moment of choice, for the id in the centre (PROPOSAL P16):

- a table: one row per batch that holds the id, one column per output type, each cell the **number of rows** of that batch in that type ("batch 2: resfinder 20, mlst 18; batch 4: resfinder 7, mlst 0 (no rows)");
- the batch note (pipeline version or other) of each batch, and **a sentence when the notes differ**: "These batches were made with different notes. The columns match, but the tool cannot see whether the columns mean the same." (the architect's point 3: same columns is not same meaning; the tool says what it cannot see);
- the ticked "show this" columns (17.2): for the id and batch, the lowest and highest value if every value is a number, else the first three different values as written; never a judgement ("better", "worse");
- **no batch is preselected**; one radio per batch that holds the id; the sentence of the consequence for the radio the user points at: "Keeping batch 4 removes 38 rows of batch 2 from the combined files (resfinder 20, mlst 18). It leaves resfinder with 7 rows for this id and mlst with none." (the user panel's sentence, with the numbers of the id);
- **"latest batch"** appears only as a labelled suggestion beside the batches, "Suggestion: the batch you listed last (batch 4). The tool does not know dates; this is only right if you listed the batches oldest first.", never selected, never applied without a click (PROPOSAL P17). *Alternative:* a date typed per batch and a computed "latest": more typing, and the date is a free text the tool cannot check.

**"Same choice for all" (PROPOSAL P18).** One button per batch, "Keep batch 4 for every undecided id that is in it (14 ids)". It is the user's own click and the screen shows before the click, as a list, what it covers and what it costs: the number of ids, the rows not kept per type, and the ids that would lose all their rows in a type (17.6, named). It applies only to the ids that appear in that batch; the others stay open. Each id decided by it is one decision in the log, marked "by the same-choice button", with its own Undo. *Why:* a run of 200 resequenced samples cannot be decided id by id; the panel user insists that the click be the user's and its consequence visible. *Alternative:* no bulk button: every id by hand, honest but unusable for large runs.

**One choice for all output types (DECIDED D-1214).** An id is decided once, for every output type. *Why:* a choice per type would let one sample be made of batch 2 in `resfinder` and batch 4 in `mlst`: two runs of the sample in one row of any join, and a result nobody can defend (the scientist's and the architect's point 1, the user panel's "ONE decision across all output types"). *Alternative:* a choice per type, shown in a table: more freedom, and the user can mix batches knowingly; not recommended.

**Looking back (PROPOSAL P20):** a list "Decided ids" (the right panel) shows, per id, the batch kept and the rows not kept, each with Undo, until Write; after Write the record (17.7) is the same list in a file. The panel user's "see afterwards which batch was kept per sample" is the column `batch` (P22) plus the record.

### 17.6 Before you write: what the choices cost, named, table by table

When every id is decided, the part "Before you write" shows (PROPOSAL P21, one list for all tables, never hidden behind a click):

1. per output type: rows read, rows kept, rows not kept, ids with rows, ids in the combined file;
2. **the ids that lose all their rows in a type** (the chosen batch has no row of it there, while another batch had): named, type by type, with the number of rows they lose. A long list is cut with "show all N", and the whole list is in the record;
3. what HOME will do about them, as G2 says and in the words of the check of ids: "In the tables of your recipe that declare an id, HOME adds one empty line, marked 'missing in original table', for each of these ids. That line says the table has no result for the sample; the sample did have results in the batch you did not keep." and, for a table that takes no part in HOME's completion: "In a table with no declared id HOME adds nothing: the id is simply not there." (when the user has chosen a recipe in the check against a recipe (section 7) the tool names which of its tables take part; without a recipe it says it cannot know);
4. the ids of the look-alike list (17.4, P13) and the rows with no id (P11), as one-line counts with the lists open; the batches without a file for a type (D-1218) with their warning; **the files per batch with their row counts** (so that a wrong file is seen before Write); a warning when two files of a batch could match one type (17.2); and the sentence "The batch kept for an id applies to all output types";
5. the button "Write the combined files" and, beside it, "Go back and change a choice". Write is enabled only when every id is decided (P15).

*Why this list and not a warning:* the user must be able to say yes knowing what the figures will lose (the software informs, the user chooses). *Alternative:* a single sentence with counts: shorter, but the ids that lose a table are exactly what the user needs to see.

### 17.7 What is written (PROPOSAL P22 to P24; the form is PROVISIONAL, the content is the proposal)

One folder, downloaded as one zip; the names come from the typed output-type names and are checked with the path budget.

| File | Content |
|---|---|
| `<type>.tsv` per output type | the combined file: UTF-8, LF, no byte-order mark, tab-separated, a quote only around a cell holding a tab, a quote or a line break (the writer of 5.5); the rows of all batches, **batches in the order the user listed them, rows in the order of their file** (never sorted: determinism), with the rows of the not-chosen batches of a repeated id left out; the columns of the first batch's file in its order; plus the batch column when on |
| `<type>_rows_not_kept.tsv` per output type | every row that was left out, with the same columns, the batch column and a column holding its line in its file; written even when empty (a header only) so that its absence is not a doubt (P23). This file is **a record, not data for HOME** |
| `batch_choices.tsv` | one row per repeated id and output type: the id, the batches that held it, the batch kept, rows kept and rows not kept in that type, decided by (own click, same-choice button, suggestion accepted: by click only), the decision number |
| `batch_record.yaml` | first line `# NOT a data analysis recipe. Record of the TEST_LAB batch stacking; read by TEST_LAB only.` (the firewall of ADR-084 section 4); the tool version and the version of the rules of `value_variants`; per input: batch name, output type, file name, SHA-256, encoding named, separator or sheet, id column, rows read; the batch notes and the initials, if typed; the options (batch column and its name); the counts of 17.6; the decision log with the time of each decision (the clock is an argument, so a test can fix it) |
| `report.txt` | the report as the screen showed it, and the sentence "The choice of the batch was made in TEST_LAB; keep this record with your results" (G1) |

- **The batch column (DECIDED D-1216: on by default, named `batch`; a collision stops the run; the rest PROPOSAL P22).** Each combined file gets a column that holds the batch name of the row, named `batch` (the user may untick it or, PROPOSAL, type another name). The name must **not collide** with any column of any file of any batch (compared as the stack compares names, exactly, and also case-insensitively as a warning); a collision stops the run with "the column `batch` already exists in resfinder (batch 2): choose another name for the new column" and the box for the name. The tool never renames silently and never overwrites. The user may untick it. *Why:* it shows afterwards which batch every sample comes from (provenance, and the way to see a batch effect); HOME accepts an undeclared extra column and does not read it (Data Import step 2). *Alternative:* no column, the record alone says: the files stay exactly as the pipeline wrote them, but a figure can no longer be coloured by batch.
- **The rows not kept are kept, in a file (P23).** *Why:* the choice must be reversible and checkable (G1); the user can stack again with another choice from the originals, but the audit of what was removed should not need the originals. *Alternative:* not written: smaller, but a removed row could not be shown.
- **The record is complete enough to recompute (P24):** from the originals and the record, a person (or the tool, 17.8) obtains the same combined files byte for byte. A test proves it with an independent applier written from the format of `batch_choices.tsv` only (as the test of `changes.tsv`, section 13).
- `<recipe id>.data.yaml` only on request, as in section 11 (D-1189 (f)); the tool does not know the recipe.
- The automatic cleaning of the set check (trim of cells, byte-order mark, line ends, empty lines before the header) is **not** applied to the cells of the combined files (PROPOSAL P25): the cells are written as read, except that the compared id is the trimmed one. *Why:* this tool changes nothing but which rows are kept; the set check is the one place that changes cells and records them. *Alternative:* apply the same automatic tier and write `changes.tsv`: one pass for both tools, a bigger tool; if Eve prefers it, the writer and change table of section 5.5 are reused as they are. Not asked as a question, because it is easy to change later.

### 17.8 Run again with a new batch (DECIDED D-1220: reuse of an earlier record is in the first version; the form PROPOSAL P26), and statelessness

- **Stateless (G3):** between runs the app keeps nothing. The run state lives in the browser session while the run lasts; "Save my choices so far" downloads the record without the combined files, so an interrupted run can continue (as 5.6).
- **Reuse is asked, never automatic.** When the user adds a new batch and gives the earlier `batch_record.yaml` back, each input file is matched by SHA-256. For an id whose batches, row counts and files are the same as in the record, the earlier choice is offered as "Use the earlier choice (batch 4)" and applies only after a click on "Use earlier choices for the N unchanged ids". An id whose situation changed (it is now also in the new batch, or a file changed) reopens, with the earlier choice shown as information. The screen says which files changed. *Why:* adding batch 5 is the usual case, and 200 decisions should not be made again; but a changed situation is a new decision. *Why it is in the first version (D-1220, her reason):* stacking exists so that one recipe can be used on many more records, which makes a study more interesting.
- **Same files, same choices, same bytes** whatever the order in which the files are given; the order of the batches is the order the user lists them, and the record holds it.

### 17.9 The headless library API (`libs/test_lab`, no Shiny; PROPOSAL P27)

A new module `test_lab.batches` in `libs/test_lab`. It may import `utils`, polars, `test_lab.reading` and `test_lab.change_tables` (for the writer of tab-separated bytes); it imports **no** `ingestion`, no `id_reconciliation` (retired by TL10) and no Shiny (the Clear Lines rule, `rules_runtime_environment.md` section 4, and the boundary rules of 2.3). Names are provisional; the shape is the proposal:

- `propose_types(batches) -> Proposal`: the common pattern of the file names (17.2), the proposed type of each file, the files that match two types or none; never assigns, the user's confirmed assignment is what `BatchSet` holds (D-1223).
- `Batch` (name, note, files by output type, the "has no results of this type" marks) and `BatchSet` (the batches in the user's order, the output types with their id columns, the optional metadata mark, the optional shown columns, the batch column setting).
- `stack(batch_set) -> Stacked`, pure: reads every file with `reading`, applies the checks of 17.3 (names, order, widths, kinds of values per column, D-1217) and returns either the stacked tables (rows with their batch and file line) or a `StackRefused` that holds the whole list of problems (never the first only).
- `repeated_ids(stacked) -> Repeats`: the repeated ids with, for each, the batches and the rows per batch and type, the look-alike groups (`utils.value_variants`), the rows with no id. Pure.
- `Decisions` (id to batch, with how it was made) and `apply(stacked, decisions) -> Combined`: refuses while an id is open (P15) and a decision for a batch that does not hold the id; returns the combined tables, the rows not kept, the consequences of 17.6 (including the ids that lose all rows in a type, named) and the record. No clock inside: the time of a decision is given by the caller.
- `write(combined, folder)` writes the files of 17.7 (the writer of tab-separated bytes of `change_tables`); `read_record(path)` and `reuse(record, stacked)` for 17.8.
- Everything is deterministic: no random value, no order from a dictionary of unsorted keys, no time.

The screen (`app/testlab`) wires this and adds nothing of its own to the rules (the services module of 2.1 holds the run state).

### 17.10 Where it sits in TEST_LAB, and the words

A fifth entry of the top bar, **"Stack batches"**, next to "Prepare and check files", "Dummy data", "Anonymise" and "Recipe ids" (PROPOSAL: it is not a step of the set check because its input is a grid of batches and its decision is one batch per id, not a value per item). Same three-panel frame as 3.1; the steps on the left: 1 Batches and files, 2 Stack check, 3 Repeated ids, 4 Before you write, 5 Write. Gated with the other TEST_LAB entries (D-1158, D-1185: one switch, `test_lab_enabled`). The words (PROVISIONAL; Eve reads them in TL-W together with 3.3):

- Top line: "3 batches, 2 output types, 17 repeated ids: 9 decided. Nothing is written until every repeated id is decided. Your files are not changed."
- Stack refused: "Batch 3 of `mlst` lacks the column `coverage` (batch 1 and 2 have it). Nothing was filled in. Nothing was written."
- Choice: the sentence of 17.5; the line "You choose; nothing is chosen for you."
- Look-alikes: the sentence of 17.4.
- Help text (D-1224; the same sentence is in the documentation, slice TB-D): "Order of work: 1. convert Excel files to tab-separated text (Prepare and check files). 2. Stack batches. 3. Check the combined files with Prepare and check files before HOME."
- Different kinds: the sentence of 17.3 point 6.
- End: "Written: 2 combined files, 2 files of rows not kept, the choices, the record. Check the combined files with 'Prepare and check files' before HOME if you have not."

### 17.11 Tests that can fail (each one: break the code once and see it fail)

| Test | What it checks | Fails when |
|---|---|---|
| kinds of values stop | a column that is numbers in batch 1 and numbers with a decimal comma (or text) in batch 3 stops with the list, the batches, the kind and an example with file and line; whole numbers and decimals with a point do not stop; empty cells are no kind; nothing written (D-1217) | the stack goes on, or converts, or shows only the first column |
| common pattern, confirmed | the same file names in every batch propose the types; a name that differs by a run prefix is proposed; two files of one batch that match one type: none proposed, cell open; a file matching no type is "not used"; the user's confirmation is required, no type is taken from a name alone; an Excel file is refused with the words of 17.2 | a type is assigned without confirmation, or a double match is resolved silently |
| strict stack refuses | a batch lacking a column, one with an extra column, one with a column name that differs by a capital or by a zero-width space: each stops with the whole list, nothing written; no cell is filled | a missing column is filled with empty values, or only the first problem is shown |
| order of columns | the same names in another order stack by name, in the first batch's order, and the cells land in the right columns (checked by value, not by position) | the columns are stacked by position |
| header and width problems | a header name twice, a short row, an empty file: each refused with file and line; a header-only file is a batch with no rows | a bad file is stacked or padded |
| one id in three batches | the id shows three batches with their row counts; the choice takes one batch of three and the other two leave their rows in the not-kept file | an id of three batches is treated as a pair |
| an empty batch | a batch with no rows in a type does not stop the run; the ids of the other batches stay; "this batch has no results of this type" is required for a missing file | an empty file or a missing file is silently the same |
| a missing file without the tick | an empty grid cell without the tick stops the run naming the cell | the type shrinks silently |
| one choice across types | the choice of an id applies to every type; no function takes a per-type choice | a sample is made of two batches |
| the vanishing id is named | an id whose chosen batch has no row in a type is listed type by type before Write (17.6), with the rows lost; an id that is in no row of a type in the chosen batch but in another is named in both a table that takes part and one that does not (G2) | the id disappears without being named |
| nothing preselected, no write while open | `apply` refuses while one repeated id is open; "latest" never fills a decision; "same choice for all" fills only ids that are in the batch, and each is a decision of its own with an Undo | a default batch is chosen, or an id not in the batch is decided |
| ids differing by spelling stay apart | `S010`, `s010` and `S010` with a no-break space stay three ids, are listed as a group, and are never merged or chosen together | an id is folded |
| rows with no id | kept, counted, listed with file and line, in no choice | they are dropped or chosen |
| metadata type | an id repeated inside one batch's metadata is refused with its lines (the words of D-0775); after the choice each id has one row | a metadata with a repeated id is written |
| batch column | a collision with a column of any batch stops the run and asks another name; the column holds the batch of each row; unticked: no column | the user's column is overwritten or renamed silently |
| round trip of the record | an independent applier (written in the test file from the format of `batch_choices.tsv` only) applies the record to the originals and obtains each combined file byte for byte; HOME's own check of the combined file (`app.shared.file_check`) gives the same verdict as for the file the pipeline wrote | the record is not enough to recompute |
| determinism | the same inputs and decisions give the same bytes, the files given in another order; the clock is fixed in the test | the order or the time leaks into a file |
| reuse | a record given back reuses the choice only for an id with the same batches and counts; a changed id reopens | an earlier choice is applied to a changed situation |
| a repeated id in the metadata type | the metadata per batch is stacked with the same choice (D-1219); the user's own metadata is not read by the tool | the tool reads the user's own metadata |
| originals unchanged | the SHA-256 of every input is the same after the run | a source file is written |
| no Shiny, no ingestion | `test_lab.batches` imports none (the boundary test of 2.3) | the Clear Lines rule is broken |

### 17.12 The proposals at a glance

Decided by Eve (2026-12-11): P1 steps 1 and 2 of the order (D-1224); P3 the check of a common pattern, proposal confirmed by the user, and the input as files of a folder selected together, no folder and no zip, Excel refused and converted first (D-1223); P5 a missing file needs a tick and a warning (D-1218); P9 different kinds of values stop the run (D-1217); P10 a metadata file per batch may be stacked, the user's own metadata is a guideline (D-1219); P14 no keep-all (D-1215); P19 one choice for all types (D-1214); P22 the batch column `batch`, on by default, collision stops (D-1216); P26 reuse of an earlier record, in the first version (D-1220). Still PROPOSAL (no decision covers them): P1 step 3 (the set check afterwards), P2 batch names typed by the user, P3 the rule of the pattern in detail, P4 a look-up type with no id is stacked and in no choice, P6 optional notes, initials and shown columns, no role guessed, P7 strict stack on column names, P8 another column order is stacked by name and said, P9 the exact kinds, P10 the checks of a metadata type, P11 rows with no id are kept and listed, P12 "repeated" means in two or more batches, P13 look-alike ids are listed and never merged, P15 Write only when every repeated id is decided, P16 what is shown at the choice, P17 "latest" only as a labelled suggestion, P18 a "same choice for all" button, the user's own click, consequences shown first, P20 the list of decisions with Undo, P21 the cost list before Write, P23 the rows not kept are written, P24 the record recomputes the files, P25 cells are not cleaned by this tool, P27 the headless API. Each has its why and the alternative above; 27 proposals, 10 of them decided in whole or in part.

### 17.13 Slices (PROPOSAL; they fit steps 5 to 8 of the plan in section 15 and take no seat of BLUEPRINT's chain)

| # | Slice | Tests that can fail | Size | Model | After |
|---|---|---|---|---|---|
| TB1 | `test_lab.batches`: `Batch`, `BatchSet`, `propose_types`, `stack` (with the kinds check, D-1217), `repeated_ids` with the checks of 17.3 and 17.4 | the tests of 17.11 on the stack, the kinds, the pattern and the repeated ids | M | [sonnet/high] | TL4 (reading), TL1 (`value_variants`) |
| TB2 | `Decisions`, `apply`, the consequences of 17.6, `write`, the record, `reuse` | the other tests of 17.11, the independent applier | M | [sonnet/high] | TB1, TL5b (writer) |
| TB-W | Eve reads the words of 17.5 to 17.10 | her corrections written into 17.5 to 17.10 | - | Eve | TB1 |
| TB3 | the screen in `app/testlab` (the file boxes of each batch, the grid with the proposal to confirm, the choice, the cost list, Write), the entry in the top bar, the help text with the order of work (D-1224) | a few browser tests (the journey of 17.1); the gating test | M | [sonnet/medium] | TB2, TL9 |
| TB-D | records: `spaces/TEST_LAB.md`, `current_limits.md`, `@deps`, documentation with the order of work "1. convert to TSV, 2. stack batches" (D-1224) and the guideline that the user's own metadata is checked on its own (D-1219); row 1 of the table of section 1 and the list of 10.2 | the document audits | S | [sonnet/low] | TB3 |

### 17.14 Questions for Eve (B1 to B7 and the input: ANSWERED 2026-12-11)

- **B1 ANSWERED yes, D-1214:** one choice per repeated id for all output types.
- **B2 ANSWERED no, D-1215:** no option to keep all batches for an id.
- **B3 ANSWERED yes, D-1216:** a column `batch`, on by default; a name collision stops the run.
- **B4 ANSWERED, D-1217:** different kinds of values across batches: the tool says so and stops (the files given are wrong). It replaces the earlier recommendation "information only".
- **B5 ANSWERED yes, D-1218:** a batch may lack a file for a type, with a tick and a warning.
- **B6 ANSWERED, D-1219:** a metadata file per batch may be stacked, as an option; the user's own metadata is checked on its own, a guideline and not a function.
- **B7 ANSWERED yes, D-1220:** reuse of an earlier record of choices in the first version.
- **The input ANSWERED, D-1221 (study) and D-1223:** one folder per batch, all its files selected together in the browser's file dialog, a common pattern of file names checked and proposed, the user confirms in the grid; no folder, no zip; Excel refused, converted first. **The order of work in the documentation and the help, D-1224.**
- **Detail that remains with Eve, not blocking (read in TB-W):** the exact kinds of P9 (are whole numbers and decimals with a point one kind) and the second step of the file-name pattern (a run prefix taken off, P3).

What this section cannot show: how many repeated ids a real run has (so whether the "same choice for all" button covers the usual case or the screen needs a better way to work through many ids), whether the screen is easy to use (TB-W and after TB3), and what the pipeline's real output types look like (one file per type and a metadata file per batch are assumed from the brief, not from a real run).
