# TEST_LAB: design (study round 4, 2026-12-10)

Author: panel architect and developer, Checker persona (Opus). A proposal: nothing on this page is decided by it. Written on the model of the BLUEPRINT design (`tmpAI/panel/blueprint_testlab_study/round2/design.md`, revision 6), and fitted to its build plan (section 12 there).
Revision 2 (2026-12-10), after the independent Sonnet review (`round4/review_sonnet.md`, verdict "sound with changes"): no second encoding detector, branch `task/id-encoding-fixes` (commit b1036c2a) is built on (F9, 4.2, 6.2, TL3); the retirements kept to D-1175's three pieces, every other old function replaced inside with a named successor or asked (section 10, F2, F18, new F19 on headers); TL5 split into TL5a and TL5b, TL7 at step 7, at most two Sonnet slices at once, the BLUEPRINT slip stated exactly (sections 14, 15); F17 as Eve's hand task with its line; an independent applier and the header, CR, UTF-16 and detector cases in the tests (section 13); section 16 is the review's seven questions, blocking first. Revision 1 (2026-12-10): first version.
Tags: **DECIDED (D-number)** = a ledger line taken by Eve; D-1175 to D-1181 are taken from the coordinator's brief (authoritative until the ledger lines appear) and from her answers under items 114 to 119 and the Q-028 note in `FOR_EVE/QUESTIONS.md` (read on 2026-12-10); **CONFIRM** = an ADR, a rule or a record with no ledger line, or a reading Eve should confirm; **MINE** = my proposal; **OPEN** = a question for Eve (section 16).
Evidence labels: **verified** (read at file:line, or run), **reasoned**, **assumed**. Scratch scripts and their outputs (run with `./.venv/bin/python`, not repository code): `tmpAI/panel/testlab_study/scratch/round4/` (`trim_rule.py`, `encodings.py`, `excel_read.py`, `clean_proto.py`, `home_lookalike_shipped.py`, `dummy_proto.py`, `field_suggest_probe.py`, each with a `.out`). Revision 2 adds `scratch/round4/rev2/header_cases.py` (`.out`: HOME's read on `dev` of an invisible character in a header, two headers equal after a trim, a CR inside a quoted cell) and reads the branch with `git show b1036c2a` (read, not checked out, not run). Earlier runs cited from `round2/` and `round3/` of this study. No repository file was changed. `tmp.md` and `USER_DIRECTORY/` were not read.
Governing lines read in the ledger: D-1147, D-1156 to D-1166, D-1133 to D-1137, D-1142, D-1143, D-1148, D-1163, D-0707, D-0951, D-0996 (through D-1161's relation field), D-0593 to D-0597, D-0225, D-0923, D-0968, D-0970, D-1022, D-0205 (through D-1159). Rules: `rules_runtime_environment.md` section 4 (Clear Lines), `rules_test_lab.md`, ADR-084, ADR-071, ADR-093, ADR-045, ADR-099 point 16.

---

## 0. Flags first: what reconsiders or touches a decided point, and verified findings

| # | Finding | Evidence | Touches |
|---|---|---|---|
| F1 | ADR-084 section 6 ("ID cleaning steps baked into `tier1:`") is replaced: an id is corrected in a copy of the FILE, never as a recipe step. HOME completes the ids at the read, before tier 1, so a renamed id written as a tier-1 step leaves the sample twice (`S009` twice, one row empty). | verified by run (round 2, `scratch/round2/architect/tier1_after_completion.py`; confirmed by `round2/review_sonnet.md`) | **DECIDED D-1175**; reconsiders ADR-084 section 6 and `developer_workflow.md:136-142` (CONFIRM: ADR text, no ledger line) |
| F2 | ADR-084 section 5 (one key, two files, pairwise) is replaced by a check over a SET of files. What stays of section 5: one id column per file; composite keys stay BLUEPRINT's. D-1175 retires ONE piece of `libs/id_reconciliation` (the step that changes all ids of a column); its other functions (exact match, pattern suggestions, the overlap summary, many-to-many, the match table) are replaced inside TEST_LAB, each with a named successor (10.2), and fuzzy matching is dropped only if Eve says so (10.3). Removing the library itself, and with it ADR-084 section 2 (its own library), goes beyond D-1175. | `core.py` takes two lists (`reconcile(ref_ids, target_ids)`, verified by the inventory run); functions listed by grep (`core.py:37, 83, 91, 120, 146, 210, 220, 231`, `matcher.py:17, 29`) | **DECIDED D-1147, D-1160, D-1175** (the set; the one step); ADR-084 section 5 (CONFIRM); the library's removal and ADR-084 section 2: **OPEN Q4** |
| F3 | ADR-084 section 1 (stateless toolbox) is KEPT, and this is how D-1179 and D-1180 fit it: the decisions of a run live in the browser session while the run lasts and are written into a decision record the user downloads; a later run reuses them only when the user uploads that record and says yes. Nothing is kept by the app between runs. | reasoned; ADR-084 implementation note "Recipe reuse caching: none ... User loads a saved recipe manually" (`architecture_decisions.md:4088`) | ADR-084 section 1 kept; D-1179, D-1180 |
| F4 | One capability of the old id tool is NOT carried over: fuzzy (edit-distance) matching. It paired unrelated samples (`S011` with `S001` at 0.75, the cutoff the screen pre-accepts at 0.7, `test_lab_handlers.py:267`). Typing the right value by hand covers what the rules miss. | verified by run (inventory 3.2; `round3/data_matching_study.md` option C) | D-1175 ("every function kept"): **OPEN Q4** |
| F5 | D-0707 says the LAB conversion converts "non-breaking and odd spaces" automatically and trims "where the recipe maker asks". D-1176 (trim the ends of every cell) replaces the second part. D-1177 ("the user chooses in case of problem") reads against the first part for spaces INSIDE a value: here they are a group the user decides, with one click per kind. At the ENDS of a cell they are removed by the trim. | ledger D-0707; her answer under item 116 | **D-0707 reconsidered in part: OPEN Q3** |
| F6 | D-1161 says leading and trailing spaces "and such characters are cleaned"; D-1177 (later) says the user chooses. Invisible format characters (zero-width space U+200B, a byte-order mark inside a value, soft hyphen) are NOT removed by HOME's strip (verified: `trim_rule.out`), so they are not part of the automatic trim. The design makes them a decided group (one click per kind). | verified (`trim_rule.out`); her answers under items 108 and 116 | D-1161 against D-1177: **OPEN Q3** |
| F7 | Python's `str.strip()` and HOME's `strip` (Polars `str.strip_chars()`, `declared.py:117`) differ: Python also removes U+001C to U+001F. A trim written in Python would be a second rule. The design trims with the same Polars call (25 code points, listed in `trim_rule.out`), so "a space at the end" means the same in TEST_LAB and HOME. | verified by run over every code point (`trim_rule.py`) | D-1176; "one authoritative way" |
| F8 | The current Excel conversion changes values silently and stops on an empty sheet: a cell holding 1 in a number column is written `1.0`; an id shown `001` (stored 1, format `000`) is written `1`; an 18-digit number is written `123456789012345696` (Excel's float); one empty sheet makes the whole workbook fail (`NoDataError`, `reformatter.py:69` reads all sheets at once). | verified by run (`excel_read.out`, `excel_reformatter.out`) | bug (D-1147: bugs are fixed); principle 2 |
| F9 | HOME's read on `dev`: a Latin-1 or Windows-1252 file with `æ ø å` is refused with "invalid utf-8 sequence" and a tip about tabs and quotes, without a line; a UTF-16 file is refused with "Column(s) ... not found" (misleading); `Å1` written with a separate accent mark (NFD) and `Å1` (NFC) are two ids and the repeat check says nothing; a file decoded twice (`TromsÃ¸`) is read silently. UTF-8 with BOM, with CRLF, with `æ ø å` reads correctly. **Branch `task/id-encoding-fixes` (commit b1036c2a; under review, not merged into `dev`, checked with `git merge-base`; report `tmpAI/reports/id-encoding-fixes_builder.md`) already fixes the first two:** one detector in `ingestor.py` (`_utf16_guess`, `check_text_encoding`, called by `ingest` on the first 64 KB, by `ingest_file` and `validate_read` on the whole file) refuses UTF-16 and Windows-1252 before the column check, naming the encoding and a byte position (not a line), and `duplicate_ids` gives file lines. The design builds NO second detector: TL3 moves this one to `utils.text_encoding` after the merge and adds what is missing (6.2). D-1177 says HOME "warns": HOME keeps REFUSING such a file (it reads UTF-8 only); the refusal names the encoding. | verified by run on `dev` (`encodings.out`); the branch read in its diff (`git show b1036c2a`), not run by me | D-1177 (read as "HOME refuses and says why": **OPEN Q7**), D-1178; tasks UTF16-REFUSAL-MESSAGE-1 and ID-DUPLICATE-LINE-NUMBERS-1 (done on the branch), ID-LOOKALIKE-WARN-1 |
| F10 | D-1163 moves the scaffold to BLUEPRINT, and with it four defects that BLUEPRINT's slice S11c would copy "equal before and after": a numeric-looking id column (`001`) is suggested `Int64` (read as 1, leading zeros lost); a text value after row 100 crashes the suggestion (`pl.read_csv(n_rows=100)` still raises); a column named `id`, `sample_id` or `isolate_id` is marked `is_entity_id` by its name (`bootstrapper.py:19, 89`); the join key is `sample_id` when left empty (`scaffolder.py:39`, `test_lab_handlers.py:341, 423, 425`). | verified by run (`field_suggest_probe.out`) and read | **D-1163, D-1181, D-0225**; changes the proof of BLUEPRINT's S11c: **OPEN Q5** |
| F11 | TEST_LAB's screen is placed by HOME's page router (`home_theater.py:1528-1531`, `dynamic_tabs`) and its sidebar texts are written in HOME's file (`home_theater.py:2790-2800` "instructions coming soon", `:3096-3161` the five old tool descriptions). The same pattern as BLUEPRINT's F5. The design keeps the router (it places every user space) and moves the texts to TEST_LAB's own package. | verified (read) | D-1136 by analogy (CONFIRM: no decision says TEST_LAB may not import HOME; the design applies the same rule) |
| F12 | Found by the prototype: a suggestion "use the metadata's form" picked `S010<U+200B>`, carrying the invisible character into every file. And `Å7` (NFD) to `Å7` (NFC) looks identical in a table. So a suggested value is always a cleaned form, and every value is shown with its invisible characters spelled (`S010<U+200B>`, `A<U+030A>7`). | verified by run (`clean_proto.out`, "id map" line) | D-1160, D-1177; principle 2 |
| F13 | After empty lines are dropped (D-0707), HOME's repeat check on the copy reports copy lines (152, 153) for rows that are lines 153, 154 of the original. The change table keeps both numbers. Separately, on `dev` `duplicate_ids` reports row numbers, not file lines, after a quoted line break (task ID-DUPLICATE-LINE-NUMBERS-1; fixed on branch b1036c2a, F9). | verified by run (`clean_proto.out`; round 3 review) | D-0707; bug |
| F14 | The anonymiser's hash mode is not anonymous for structured ids: the code is the first 8 hex characters of SHA-256 of the id alone, with no secret (`anonymiser.py:40, 47-48`), so anyone with a list of candidate ids (`S0001` to `S9999`) recomputes it. | reasoned from the code (not run) | D-0632; **OPEN Q4** |
| F15 | `app/tests/test_id_cleaning_steps_reach_a_recipe.py` asserts the behaviour D-1175 retires (id steps written into a recipe through the scaffold). It is removed with the code, not kept passing. | verified (read, lines 1-12) | D-1175; principle 5 |
| F16 | The riskiest TEST_LAB slice (the one that writes changed data) needs the one Opus lane, which BLUEPRINT holds until step 8 of its plan. Where it goes decides when TEST_LAB's first version reaches the app (D-1166). | BLUEPRINT design section 12 (read) | D-1166: **OPEN Q1** |
| F17 | `libs/test_lab/pyproject.toml` does not declare `utils`, which TEST_LAB already imports (`bootstrapper.py:14-16`) and every new TEST_LAB module needs. **Eve's hand task** (packaging files are hers; task TESTLAB-PYPROJECT-UTILS `[user]`): add the line `    "utils",` inside `dependencies = [ ... ]` (lines 9-14), after `"pyyaml>=6.0.0",` (line 13); the same form as in the seven libraries that declare it (for example `libs/ingestion/pyproject.toml:13`). It blocks TL4, TL5a, TL5b, TL7 and TL8 (each imports `utils` from `test_lab`); it blocks nothing of BLUEPRINT. Asked now (Q2) so that it is in before step 4. | verified (read `pyproject.toml:9-14`; grep `"utils` over `libs/*/pyproject.toml`: 7 libraries) | Clear Lines (explicit dependency rule); **Eve's hand task, OPEN Q2** |
| F18 | D-0923 decides "a check script refuses two recipes with the same id ... The same check later from TEST_LAB and at save in BLUEPRINT": a decided TEST_LAB check. After D-1163 TEST_LAB writes no recipe, so the design does not build it in TEST_LAB; the recipe-id check stays with the check script (RECIPE-ID-CHECK-SCRIPT-1) and BLUEPRINT's save and export (D-1142). Dropping a decided check is Eve's call (revision 1 had it as a CONFIRM). | ledger D-0923 (`decision_ledger.md:1078`, read); reasoned | **D-0923 reconsidered in part: OPEN Q4** |
| F19 | D-1176 trims every CELL; trimming the HEADERS too is MINE and goes beyond it. HOME matches headers exactly. Measured on `dev` (`rev2/header_cases.out`): a zero-width space at the end of a header (`country<U+200B>`) or a byte-order mark at the start of the second header makes HOME refuse with "Column(s) ['country'] declared ... not found" while the file seems to hold it; `country` and `country␠` side by side: HOME reads the exact `country` and leaves `country␠` out as an undeclared column, without a refusal (the Data Import verdict was not measured). So every header the trim or an invisible-character decision would change is shown at the trim step, whether or not a recipe is chosen (5.7); two headers equal after the trim are an item (type a new name). | verified by run (`header_cases.out`) | D-1176 extended: **OPEN Q6** |

---

## 1. What TEST_LAB is for, and each function (DECIDED D-1147, D-1162, D-1175; as built today and the design)

TEST_LAB helps a person prepare data for HOME: check the ids of a set of files, correct them in copies, convert files to the right format, check that HOME can use them, and make dummy data for testing and for AI without real data (D-1162). HOME's own checks stay as a second check (D-1162). Every function stays in TEST_LAB (D-1175); the code that did a job twice goes.

| Function | For the user | Today (as built) | The design | Tag |
|---|---|---|---|---|
| Set check of ids and fields | Are the ids written the same way in every file, does each file hold the same ids, are the fields homogeneous (D-1147) | none; a pairwise id tool for two files (`libs/id_reconciliation`, screen `test_lab_handlers.py:58-315`) | the set check over 1 to N files, ids and fields (section 5) | DECIDED D-1147, D-1160 |
| Cleaning assistant (the id-correction assistant of D-1175) | Correct what the set check finds, in copies; suggestions accepted by a click or a value typed | none; the pairwise tool writes one global step per column (`core.py:163-175`) | groups, decisions, copies, change table, id change table, decision record (section 5) | DECIDED D-1160, D-1161, D-1175, D-1179, D-1180 |
| Format conversion | Excel and CSV to TSV, UTF-8 | `reformatter.py` (no encoding choice, values changed, F8) and `extractor.py` (no caller) | one reader and one writer, the encoding named by the user (section 4) | DECIDED D-1162, D-1164 |
| Usable in HOME | Will HOME read these files for this recipe, and what will it say | none (HOME's Data Import does it at upload) | HOME's own Data Import check and id report, run on the copies (section 7) | DECIDED D-1162 |
| Dummy data | Test data with the same ids in every file; data to give an AI | `aqua_synthesizer.py` (CLI resamples ids and ignores its error options; global seed; ids named after the column) | a generator driven by a recipe or by the user's columns; one id set; seed shown and saved; error options with an answer key (section 8) | DECIDED D-1159, D-1162 |
| Anonymiser | Replace ids before sharing | `anonymiser.py` (one file on screen, missing id crashes, row-order dependent) | kept, fixed, runs on the prepared copies of a set (section 9) | DECIDED D-1175 (kept); fixes MINE; hash mode OPEN Q4 |
| Scaffold (a recipe from data files) | Start a recipe from TSV files | `scaffolder.py`, `bootstrapper.py`, two scripts (output does not load, F10) | moves to BLUEPRINT, one scaffolder (section 11) | DECIDED D-1163, D-1181 |

The order of the user's work (MINE, follows D-1162): (1) files in, encoding and format named; (2) automatic cleaning, counted; (3) decide the groups; (4) check against a recipe of this app (optional); (5) write the copies; then, if needed, anonymise the copies or make dummy data. Dummy data is also its own entry (no files of the user needed).

---

## 2. The core without Shiny

### 2.1 Layers (MINE, inside Clear Lines and D-1136/D-1137)

```
libs/utils (Tier 1, pure: standard library, polars, pyyaml)
  value_variants   NEW  the shared function: groups of values that differ only by a named kind; the words; values shown with invisibles spelled  (HOME and TEST_LAB)
  text_encoding    MOVED (TL3, the detector of branch b1036c2a, from ingestor.py)  is this text UTF-8; UTF-16 and Windows-1252 guesses; byte-order marks; the first byte that does not decode, with its byte and line; how a line reads in a named encoding  (one detector: HOME and TEST_LAB)
  id_completion    CHANGED  build_report also reports the look-alike groups (HOME's warning, D-1178); duplicate_ids reports file lines (done on branch b1036c2a)
  field_suggest    (BLUEPRINT S11c; amended, F10)  type suggestion from all rows read as text
  example_data, path_length, recipe_loader   (exist; reused)
libs/test_lab (Tier 2: utils only; the named exception for ingestion is not used)
  reading          NEW  TSV, CSV, XLSX read as text cells with the original line of each row; the encoding the user names; Excel display formats; the automatic tier with counts
  cleaning         NEW  findings and groups over a set, decisions, revert, apply, the copy, the change table, the id change table, the decision record, replay
  dummy            NEW  replaces aqua_synthesizer (CLI removed)
  anonymiser       CHANGED
app/shared (Tier 3, DECIDED D-1137; created by BLUEPRINT S7)
  file_check       NEW (extracted)  HOME's Data Import check of one file for one or more tables, without session code; HOME calls it, TEST_LAB calls it
app/testlab (Tier 3, Shiny)   imports libs and app.shared only
  handlers.py (wiring), services.py (pure: the run state, the usable-in-HOME check, the zip), words.py (the texts of the screen and of its two side panels)
app/src/server.py   builds TestLabSettings (the recipes this app offers, the flag, the path budget) and hands it to app/testlab; HOME's router places the screen
```

### 2.2 Where each piece lives, checked against Clear Lines (`rules_runtime_environment.md` section 4)

| Piece | Place | Imports | Legal? |
|---|---|---|---|
| `value_variants`, `text_encoding` | `libs/utils` | `unicodedata`, `re`, `codecs` (standard library) | yes (Tier 1) |
| look-alike groups in `IdReport` | `libs/utils/id_completion.py` | `value_variants` | yes |
| `reading`, `cleaning`, `dummy`, `anonymiser` | `libs/test_lab` | utils, polars, openpyxl, pyyaml; `utils` declared (F17) | yes (Tier 2) |
| `file_check` | `app/shared` | ingestion (`ingest_file`), utils | yes (Tier 3, D-1137) |
| screen, services, words | `app/testlab` | libs, `app.shared`, shiny | yes |

**Why the shared function is in utils and the cleaning in test_lab** (MINE): HOME needs only the groups and the words, which are pure text work (no Polars, no files). The cleaning reads files, decides, and writes: TEST_LAB's own work. HOME never imports `test_lab` (D-0595, D-0596: no cleaning in HOME).

**Why `file_check` is extracted rather than written again** (MINE): HOME's Data Import already defines "this file can be the data of this table": the format by suffix (`_format_refusal`, `data_import_check.py:130`), one full read with HOME's own code (`ingest_file`, `ingestor.py:130`, which also checks row widths at `:203`), the repeated-id refusal of the metadata (`_repeated_metadata_ids`), and the same check for every table reading the same file. These are the session-free part of `_check_one` (`data_import_check.py:279-335`). Writing a TEST_LAB copy of them would be a second rule that can disagree. The session parts stay HOME's: the identical-metadata refusal (D-1020), the metadata-update rule (S7, D-0985), the count of files per Apply.

### 2.3 The import rules (MINE; one more rule in BLUEPRINT's boundary test, BLUEPRINT design 1.6)

1. `app/testlab/**` and `libs/test_lab/**` import nothing from `app.modules`, `app.handlers`, `app.src` (they get the settings as a value).
2. `libs/test_lab/**` imports only `utils` of the repository's libraries (the named exception for `ingestion` stays in the rule but is not used; `transformer`, `viz_factory`, `blueprint_arch`, `connector` stay forbidden).
3. HOME's files import nothing of `test_lab` or `app.testlab`; the composition root (`server.py`) may import `app.testlab`.
4. With the flag off, neither `test_lab` nor `app.testlab` is in `sys.modules` after a start (ADR-071, positive inclusion).

Today's exceptions, removed by TL10: `test_lab_handlers.py:29` imports `app.modules.error_notice` (moves to utils in BLUEPRINT S7); `server.py:28` imports `app.modules.test_lab_studio`.

### 2.4 One way for each thing (MINE; the "one authoritative way" checks)

| Thing | The one way | What is retired |
|---|---|---|
| decide that two values are the same written differently | `utils.value_variants` | the pattern code of `id_reconciliation` (replaced, function kept, 10.2); fuzzy only as Q4 decides (10.3) |
| trim a cell | Polars `str.strip_chars()`, the call of HOME's strip | Python `strip` (F7) |
| read a user's file into text cells | `test_lab.reading` | `reformatter.py`, `extractor.py`, `pl.read_csv(n_rows=100)` in three places |
| write a TSV | `test_lab.cleaning.write_copy` (UTF-8, LF, no BOM) | `write_csv` in `reformatter.py:84, 119`, `aqua_synthesizer.py` |
| say whether HOME can use a file | `app.shared.file_check` (HOME's own) | none existed |
| say which encoding a text file is in | `utils.text_encoding` (the branch's detector, moved, not copied) | `_utf16_guess` and the detection in `check_text_encoding` leave `ingestor.py` (ingestion keeps its exception text) |
| write an example-data file | `utils.example_data.example_data_text` (exists) | the scaffold's own (`bootstrapper.py:223-224`) |
| make dummy data | `test_lab.dummy` | the AquaSynthesizer class and CLI |
| start a recipe from files | BLUEPRINT (D-1163) | `scaffolder.py`, `bootstrapper.py`, two scripts |

---

## 3. The screen: what the user sees at each choice (MINE; words to be read by Eve, slice TL-W)

### 3.1 Layout

```
+---------------------------------------------------------------------------------------------------+
| TEST LAB   Prepare files for HOME        [Prepare and check files] [Dummy data] [Anonymise]        |
| 3 files read. Cleaned automatically: 14 end spaces, 1 byte-order mark, 157 Windows line ends,     |
| 3 empty lines. 4 groups to decide (2 decided). Nothing is written until every group is decided.    |
+---------------------+---------------------------------------------------+-------------------------+
| < LEFT (foldable)   | CENTRE                                            | RIGHT (foldable) >      |
| 1 Files             | Group 3 of 6: only capitals differ (ids)          | Your decisions (2)      |
|   meta.tsv  UTF-8   |  S010           metadata.tsv line 157             |  1 Use S1 for all  Undo |
|   amr.csv   Windows-|  s010           amr.csv line 153                  |  2 Keep separate   Undo |
|     1252 (named)    |  HOME treats these as two samples and adds an     |                         |
|   id column: sample |  empty line for each.                             | Check against a recipe  |
| 2 Automatic (counts)|  [Use S010 for all] [Keep separate] [Type a value]|  [ST22_dummy v]         |
| 3 Groups (4 open)   |                                                   |  HOME reads meta.tsv:   |
| 4 Check for HOME    |  Apply to every group of this kind (3) ...        |  yes. amr.csv: ...      |
| 5 Write             |                                                   | [Save my choices so far]|
+---------------------+---------------------------------------------------+-------------------------+
```

Left: the steps of the work (each opens its part in the centre); centre: the item being decided, with its files and lines; right: the decisions made (each with Undo), the check against a recipe, and "Save my choices so far". The same three-panel frame as HOME and BLUEPRINT (D-1105's suggestion for BLUEPRINT; MINE here).

### 3.2 The steps, and what is shown at each choice

1. **Files.** The user adds files (`.tsv`, `.txt`, `.csv`, `.xlsx`). For each file the screen asks, and shows a proposal the user accepts with a click or changes:
   - the **encoding** (D-1164: named by the user; a detected value only proposed): "Encoding of amr.csv: [UTF-8] [Windows-1252] [Latin-1] [UTF-16] [other...]. Proposal: not UTF-8 (line 2 has the byte F8). Read as Windows-1252, line 2 is: `Ø2;Tromsø`." The preview lines with letters outside A to Z are shown in the named encoding before anything is read in full;
   - the **separator** of a text file (tab, comma, semicolon; proposed from the first lines), or the **sheet** of a workbook;
   - the **id column** of the file (D-1181: nothing is assumed; when a recipe is chosen in step 4, its `is_entity_id` columns are proposed by their `original_name`), or "this file has no id column" (a look-up table);
   - optionally, which file is the **metadata** (one line per sample): "Which file describes each sample once? [none]". When a recipe is chosen, its `metadata_schema` is proposed.
   Nothing is read in full until every file has its encoding and format named.
2. **Automatic cleaning (counts, nothing to decide).** "Cleaned automatically in 3 files: 14 end spaces in 9 cells, 1 byte-order mark (meta.tsv), 157 Windows line ends (meta.tsv), 3 empty lines removed (meta.tsv lines 40, 41, 102). Nothing else was changed." Each count opens its list (file, line, column, before and after with invisibles spelled). The exact list of what is automatic is in 5.1.
3. **Groups and findings to decide** (the assistant, section 5). One item at a time, strongest first; the counter "4 of 6 decided". For each: the values with invisibles spelled, each with its file and lines; the kind in plain words; what HOME would do; the buttons. Below the item: "Apply to every group of this kind (3): [use the suggestions] [keep all separate]", with the list of what that covers.
4. **Check for HOME** (optional, section 7): "Check against a recipe of this app: [choose]". The user assigns each file to the table(s) it is for (never by name, D-0968). The screen shows HOME's own answers for the copies as they would be written.
5. **Write.** Enabled only when nothing is open. "Write the corrected copies: 2 files, a change table (31 changes), an id change table (2 ids), the decision record. Your files are not changed." The names of the written files and their lengths are shown, checked with the path budget (`utils.path_length`, D-1165).

### 3.3 The words at the key moments (MINE, plain; Eve reads them in TL-W)

| Moment | Words |
|---|---|
| Encoding proposal | "amr.csv is not UTF-8: line 2 has the byte F8. In Windows-1252 that line reads `Ø2;Tromsø`. Name the encoding of this file. TEST_LAB writes every file as UTF-8." |
| Named encoding fails | "amr.csv cannot be read as UTF-8: line 2, byte 17 (F8). Nothing was read. Name another encoding." |
| Latin-1 named, Windows bytes present | "In Latin-1, the bytes 93 and 94 on line 12 are control characters; in Windows-1252 they are the quotes “ ”. Check which encoding the file uses." |
| Automatic counts | "Cleaned automatically: 14 end spaces, 1 byte-order mark, 157 Windows line ends, 3 empty lines removed. Nothing else changed." |
| Capitals | "Only capitals differ: `S010` (metadata.tsv line 157), `s010` (amr.csv line 153). HOME treats them as two samples. [Use S010 for all] [Keep separate] [Type a value]" |
| Invisible character | "`S010<U+200B>` (metadata.tsv line 157) holds a zero-width space, an invisible character. It looks like `S010` but is another id for HOME. [Remove it] [Leave as written]" |
| Unicode form | "`Å7` in metadata.tsv line 158 is written with a separate accent mark (`A<U+030A>7`); `Å7` in amr.csv line 154 is one letter. They look the same and are two ids for HOME. [Use the one-letter form for all] [Keep separate]" |
| Weak group | "Possibly the same sample, written with and without a separator: `S-009` (metadata.tsv line 155), `S009` (amr.csv line 152). This kind can also join different samples (`S1-2` and `S12`): check before you choose. [Use S009 for all] [Use S-009 for all] [Keep separate]" |
| Repeat created by the trim | "After the end spaces were removed, `S1` appears twice in metadata.tsv (lines 153, 154; identical rows). HOME refuses a metadata file with a repeated id. [Keep line 153 only] [Keep both]" |
| Excel damage | "`2-Sep` (mlst.xlsx line 5) looks like a name that Excel turned into a date. It cannot be recovered here. [Type the right value] [Leave as written]" |
| Excel shown and stored | "Column `sample` of results.xlsx: 40 cells are shown as `001` and stored as the number 1. [Write as shown: 001] [Write as stored: 1]" |
| Decimal comma | "Column `mic` of amr.csv: 112 values use a decimal comma (`0,5`). [Write 0.5 (a dot)] [Leave as written]. HOME reads a number with a dot only." |
| Write refused | "Not written: 2 groups are still open (group 4, group 6). Decide them, or save your choices so far." |
| Reuse | "You gave a decision record of 2026-12-08 for 3 files. 2 are the same files (same content); amr.csv changed. Reuse its 14 choices? They apply only to the exact values they name; 2 new groups will be asked. [Reuse] [Start fresh]" |
| HOME check | "HOME reads meta.tsv for the table metadata_schema: yes, 155 rows. HOME would refuse amr.csv for the table ResFinder: <HOME's own message>." |
| Written | "Written: meta.tsv, amr.tsv, changes.tsv, id_changes.tsv, decisions.yaml. Your original files are not changed. Upload the copies in HOME's Data Import, or start a recipe from them in BLUEPRINT." |

Jargon kept out: "group", "kind", "level" appear only as "these values", "only capitals differ", "possibly the same sample"; "NFC/NFD" is shown as "one letter / a separate accent mark".

---

## 4. Reading files: formats and encoding (DECIDED D-1162, D-1164, D-1177)

### 4.1 Inputs (MINE inside D-1162)

- **Text**: `.tsv`, `.txt`, `.csv`, with the separator named (tab, comma, semicolon). A quote opens a quoted cell, as HOME's reader and its row-width check read it (`ingestor.py:172-173`, `csv.reader(..., quotechar='"')`).
- **Excel**: `.xlsx` and `.xlsm`, read with openpyxl (already a dependency of `test_lab`), one sheet chosen per table; an empty sheet is said ("Sheet `tom` is empty") and does not stop the others (fixes F8). An old `.xls` is refused in plain words: "Save it as .xlsx in Excel, then add it again" (openpyxl does not read `.xls`; CONFIRM, section 16).
- **Parquet**: not an input of the conversion (HOME reads Parquet as it is, D-0602).

### 4.2 The encoding (DECIDED D-1164; HOME part D-1177)

- The user names it per text file. The proposal comes from `utils.text_encoding`, which is the detector of branch `task/id-encoding-fixes` moved out of `ingestor.py` (TL3), not a second one: HOME's refusal and TEST_LAB's proposal call the same function, so they cannot disagree on what a file is (detector-agreement test, section 13). Extended in the move (standard library only, no new dependency, MINE): a byte-order mark names UTF-8, UTF-16 or UTF-32; else the whole file is tried as UTF-8; if it fails, the first byte that does not decode is named with its line, and the lines holding bytes above 7F are shown as they read in Windows-1252 (the usual Windows export) so the user sees the letters. Latin-1 and Windows-1252 read `æ ø å` identically (verified, `encodings.out`); they differ only at bytes 80 to 9F, which the screen points out when Latin-1 is named and such bytes are present.
- The decode is strict: a byte that does not decode in the named encoding stops the read of that file, with its line and byte; nothing is replaced by a substitute character.
- A file mixing two encodings cannot be read with one name: it is refused with the first bad byte ("correct it at the source").
- Every output is UTF-8 (D-1164).

### 4.3 Excel cells to text (MINE; CONFIRM the rules in section 16)

The stored value is written by a fixed rule: a whole number as digits (`2023`, never `2023.0`); another number in its shortest form (`0.5`); a date as `YYYY-MM-DD` (a date-time keeps its time unless it is midnight); `TRUE` and `FALSE` as written by Excel; text as written. Where the shown value differs from the stored value (a number format such as `000`, verified on `A2`, `excel_read.out`), the column becomes a finding the user decides (5.2). A number with more than 15 significant digits is a finding that cannot be repaired ("Excel kept only 15 digits"). Every value written differently from its cell is in the change table.

### 4.4 Line numbers

Each row keeps the line of the file where it starts (a quoted line break makes a row span two lines; verified, `clean_proto.out`: `S010` reported on line 157 after a two-line row). For Excel, the line is the sheet row. These numbers are the ones every message, the change table and the id change table use. The cells are read with the same quote rules as HOME's reader; a test compares, on every fixture, TEST_LAB's cells with HOME's own read of the same TSV (section 13).

---

## 5. The set check and the cleaning assistant (DECIDED D-1160, D-1161, D-1175 to D-1181)

### 5.1 What is automatic and what the user decides

| What | Automatic or decided | Source |
|---|---|---|
| Decode with the named encoding; write UTF-8 | automatic once named | D-1164 |
| A byte-order mark at the start of a file | removed, counted | D-0707 |
| Windows (CRLF) and old Mac (CR) line ends between rows | changed to LF, counted | D-0707, D-1161 ("windows line endings") |
| Spaces at the start and end of every cell: the 25 characters HOME's strip removes (space, tab, no-break space, the Unicode spaces) | removed, each cell in the change table | D-1176 |
| The same at the ends of a HEADER, and invisible characters in a header | shown at the trim step, header by header, "keep as in the file" possible (5.7) | MINE beyond D-1176 (F19, OPEN Q6) |
| Spaces inside a value | never changed automatically | D-1176 |
| A row whose every cell is empty after the trim | removed, its line listed | D-0707 |
| Another Unicode form (`Å` as one letter or as `A` plus an accent mark) | decided | D-1177 |
| Invisible format characters inside a value (zero-width space, a byte-order mark inside a value, soft hyphen, word joiner) | decided | D-1177 reading (F6, OPEN Q3) |
| No-break and other Unicode spaces inside a value | decided | D-1177 reading (F5, OPEN Q3) |
| Capitals, dash look-alikes, separator kind, separator missing, leading zeros, one id inside another | decided | D-1160 |
| A line break inside a cell | decided (suggestion: a space) | D-1160 |
| A repeated id in the metadata | decided (keep one row, or keep all and HOME refuses) | D-1160; HOME's rule D-0775 |
| Decimal comma in a column | decided per column | D-1160 (study's missing point) |
| Excel: shown and stored differ in a column; damage (names turned into dates, scientific notation, more than 15 digits) | decided (damage: type the right value or leave it) | D-1160, F8 |
| Text decoded twice (`TromsÃ¸`) | decided per column (suggestion `Tromsø`) | D-1160 |
| A header that differs from the chosen recipe's `original_name` | decided (5.7) | study's missing point |
| Repeats in a data table, missing-value words found (`N/A`, `na`, `-`), distinct values of a column with few values, ids missing from a file (both directions), counts per file | information only, nothing to decide | D-1160 ("the set check informs") |

### 5.2 Findings and groups

A **group** is two or more distinct values that become equal when a named kind of difference is ignored; a **finding of one** is a single value with a problem (an invisible character with no look-alike in the set, a value in the other Unicode form, Excel damage, a line break in a cell). Both are items to decide. Groups never merge anything by themselves.

The kinds, strongest first (`utils.value_variants`; levels as in the round-3 prototype, re-run in `clean_proto.out`):

| Kind | Strength | Example | Note |
|---|---|---|---|
| invisible or Unicode form | strong | `S010<U+200B>` / `S010`; `A<U+030A>7` / `Å7`; `S1<NBSP>` / `S1` when HOME's strip is off | HOME warns on it (D-1178) |
| capitals | strong | `S010` / `s010` | HOME warns on it (D-1178); compared with Unicode case folding (`Ø` and `ø`, `Æ` and `æ` fold together, verified) |
| dash look-alike | medium | `S–009` / `S-009` | |
| separator kind | medium | `S_009` / `S-009` / `S.009` | |
| separator missing | weak | `S-009` / `S009` | also joins `S1-2` and `S12` (verified) |
| leading zeros | weak | `S001` / `S01` / `S1` | also joins different samples when both exist |
| one id inside another | weak | `S001` / `S001_R1` | MINE (pipelines add suffixes); uses `utils.id_patterns` |

- **Which values**: the id columns of all files form one set (a group may span the metadata and a data table, each member with its files and lines). Every other column is grouped within its own column of its own file: a choice for `NO` in `country` never reaches `NO` in another column (round 3).
- **Suggestions** (D-1160: accepted by a click): the cleaned forms of the members (one-letter Unicode form, no invisible characters, inner Unicode spaces as plain spaces), ordered: the form found in the metadata when a metadata file is named, then the most frequent, then by sort order. Never a value holding an invisible character (F12). Nothing is preselected; "Keep separate" and "Type a value" are always offered.
- **Bulk**: "Apply to every group of this kind" (suggestions or keep separate), shown with the list it covers and recorded as one decision naming the groups (MINE: a file with 500 cells holding a no-break space must not need 500 clicks).
- **Order of the items**: strong, medium, weak, then findings of one, then per-column decisions.
- **Re-check after decisions**: the copy that would be written is checked again before Write: a repeat created by the trim or by a "use" decision (`S1` and `S1␠` become `S1` twice, verified) becomes a new item (5.1, repeated id); new groups cannot appear from a "use" decision (all members become one value), which a test checks.

### 5.3 Decisions

| Decision | Effect on the copy |
|---|---|
| Use `<value>` for all | every member, in every file and line where it occurs in an id column (or in its own column for a field group), becomes `<value>` |
| Keep separate | nothing changes; the group is decided |
| Type a value (per member) | that member becomes the typed value |
| Remove the invisible character / use the one-letter form / a space for the line break | the member becomes its cleaned form |
| Keep line N only (repeated metadata id) | the other rows of that id are removed (each in the change table as a removed row) |
| Per column: decimal comma, shown or stored, text decoded twice | every concerned cell of that column changes |
| Leave as written | nothing changes; decided |

Each decision is an entry of the decision log: what was decided, the exact member values (escaped), the files and lines, the time; an Undo adds an entry "reverted" and reopens the item. The copy depends only on the final decisions, the inputs and the versions of the rules (5.6).

### 5.4 When the copy is written (DECIDED D-1179)

Only when every item is decided; "Keep separate" and "Leave as written" count as decisions. Until then, Write says what is open (3.3). Field groups count too (MINE, CONFIRM in section 16: otherwise a variant left in a field is a silent choice).

### 5.5 What is written (DECIDED D-1179 for the id change table and the record; the form MINE)

One folder (downloaded as one zip):

| File | Content |
|---|---|
| `<name>.tsv` per input table (a sheet: `<book>_<sheet>.tsv`) | the corrected copy: UTF-8, LF, no byte-order mark, tab-separated, a quote only around a cell holding a tab, a quote or a line break |
| `changes.tsv` | every changed cell and every removed row: file, line in the file, line in the copy, column, before, after, before and after with invisibles spelled, the rule, automatic or the user's, the decision number |
| `id_changes.tsv` | one row per changed id per file: file, column, `id_before`, `id_after`, both spelled, lines. A join on `id_after` gives back `id_before`: the rematch between corrected and uncorrected data that D-1179 asks for. `id_before` holds the exact text (so a join works); the spelled column is for reading |
| `decisions.yaml` | the decision record: first line `# NOT a data analysis recipe. Decisions of the TEST_LAB set check; read by TEST_LAB only.` (the firewall of ADR-084 section 4); the tool version, the version of the rules of `value_variants`, the Unicode version (16.0.0 today, verified); each input: name, SHA-256, encoding named, separator or sheet, id column, role; the automatic counts; the decision log |
| `report.txt` | the report as the screen showed it |

The user's original files are never written; the app keeps nothing after the browser session (ADR-084 section 1). The change table and the copy come from one pass; a test applies `changes.tsv` to the decoded originals and must obtain the copy byte for byte (section 13), so the two cannot disagree. The id change table is derived from `changes.tsv` (the rows of id columns), not built separately.

### 5.6 Revert and replay (DECIDED D-1180)

- **Before writing**: every decision has Undo (5.3).
- **After writing**: the user starts again with the same files and the record, changes one decision, and writes a new copy; the new record names the copy it replaces (its SHA-256).
- **Reuse** is asked, never automatic (D-1180: "I would ask if it wants to reuse the choices"): when a record is given, each input is matched by SHA-256; for a file that is the same, its decisions apply; for a changed file, a decision applies only when every value it names is still there and the group has no new member; the others are asked again, showing the earlier choice. The screen says which files changed.
- **One run is expected** (D-1180): the open count is always visible; "Save my choices so far" downloads the record without a copy, so an interrupted run can continue later.
- **Same files, same choices, same bytes**: verified by the prototype, also with the files given in the other order (`clean_proto.out`, "replay identical ... True"). A change of the rules' version or of the Unicode version is recorded and said ("the record used the rules of Unicode 16.0.0; this app uses 17.0.0: the groups may differ").

### 5.7 The study's missing points (round 3 review)

- **A header edit breaks `original_name`**: HOME matches headers exactly (`ingestor.py`, DEC24). Trimming headers is MINE beyond D-1176 (F19, OPEN Q6). It helps in the usual case (`sample_id␠` refused by HOME today, round 3; `country<U+200B>` refused, `header_cases.out`), and it is SHOWN at the trim step for every header it would change, whether or not a recipe is chosen: "Header 3 is `country␠` (a space at the end); the copy would name it `country`. [Trim it] [Keep it as in the file]"; an invisible character is spelled the same way. When a recipe is chosen in step 4 and its `original_name` holds the untrimmed header, the conflict is an item: "The recipe reads the header `sample_id␠` (with a space); the copy's header is `sample_id`. [Keep the header as in the file] [Keep the trimmed header and correct the recipe in BLUEPRINT]". A header is never changed in case or spelling by TEST_LAB. Two headers equal after the trim are an item (type a new name).
- **A decimal-comma conversion changes values**: decided per column, never automatic; offered only when the column's values that are not missing words all have the form `digits,digits`; `1.024` (a thousands dot or a decimal) is listed and never converted (verified silent in HOME, round 3).
- **Repeats in data tables**: information (a long table has several rows per id); identical whole rows are listed with their lines. In the metadata they are items, since HOME refuses them (D-0775).
- **Excel input**: 4.1 and 4.3.
- **A group spanning the metadata and a data table**: one group over the id columns of all files; each member with its files and lines; "use" rewrites it in every file; the id change table has one row per file.

### 5.8 The id column and the join key (DECIDED D-1181)

Data agnostic: no column name is assumed anywhere in TEST_LAB. The id column of each file is named by the user or proposed from the chosen recipe's `is_entity_id` columns (their `original_name`). Without a recipe, the screen may say which columns have the most values in common across the files (information, not preselected; MINE). The join key of a new recipe is BLUEPRINT's question (section 11).

---
## 6. The shared function and HOME's warning (DECIDED D-1161, D-1178; the form MINE)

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

The key of the strongest kind is: the one-letter Unicode form (NFC), format characters removed (Unicode category Cf), Unicode spaces as a plain space, ends trimmed with HOME's strip set. NFKC is never used (it changes `²` to `2` and full-width digits; round 3, X7). Pure standard library; no Polars, no file.

### 6.2 HOME's warning (D-1178: HOME expects clean pipeline data, warns on capitals and invisible look-alikes, points to TEST_LAB, never changes an id)

- `utils.id_completion.build_report` (`id_completion.py:363`) groups the ids each participant table holds as read (`TableIds.ids`, after the recipe's strip) with `variant_groups(..., HOME_KINDS)`, over all participant tables; `IdReport` gains `lookalikes`; `report_lines` (`:395`) adds one line per group with `group_sentence` and the sentence "HOME never changes an id: these are different samples for HOME. Correct the files"; `as_dict` adds `lookalike_ids` only when there is a group, so the id log of a recipe without look-alikes is unchanged.
- Within one table it also catches what the repeat check misses: `S1` and `S1<U+200B>` in the metadata are two ids, no repeat (verified, round 3 and `encodings.out` for NFD `Å1`).
- The pointer to TEST_LAB is added by HOME's app layer (`app/modules/id_warning.py`), only when the deployment offers TEST_LAB: "Test Lab's set check lists these and writes corrected copies." Without TEST_LAB: "Correct them at the source." (utils does not know the flags.)
- HOME's tables are unchanged by the warning: nothing is added to the frames or to their keys (a test compares the frame hashes with and without).
- **Measured on the shipped recipes** (`home_lookalike_shipped.out`): the 4 recipes with example data (`1_test_data_ST22_dummy`, 13 participant tables, 42 ids; `3_test_no_joins`; `figshare_integration`, 980 ids; `stress_test_master`, 10,000 ids) have 0 groups of the two strong kinds. So the warning adds nothing to HOME's output on the shipped data; it shows only on data with look-alikes (fixtures).
- **Not-UTF-8 words (D-1177; tasks UTF16-REFUSAL-MESSAGE-1 and ID-DUPLICATE-LINE-NUMBERS-1, both done on branch `task/id-encoding-fixes`, b1036c2a, not merged)**: the branch refuses a UTF-16 or Windows-1252 file before the column check with one sentence ("The file 'X' (table 'T') is not UTF-8 text; it looks like UTF-16 (Excel's "Unicode text")."; for Windows-1252 with a byte position) and the tip "Save the file as UTF-8 text (tab-separated) and upload it again; the app does not convert files." (marked PROVISIONAL in its report). HOME keeps REFUSING: it reads UTF-8 only; D-1177's "warns" is read as "refuses and names the encoding" (OPEN Q7). After the merge, TL3 (1) moves `_utf16_guess` and the detection of `check_text_encoding` to `utils.text_encoding` (utils returns a finding; ingestion keeps raising its `IngestionError` with its words), so HOME and TEST_LAB use one detector; (2) adds the line of the first bad byte beside the byte position; (3) for Windows-1252 shows how that line reads (`Tromsø`); (4) where the deployment offers TEST_LAB, Data Import's app layer (`data_import_check.py`, never ingestion or utils, which do not know the flags) adds "Test Lab converts it to UTF-8", since "the app does not convert files" is then untrue. Files HOME reads today read the same; the words of refused files gain the line, on purpose.

---

## 7. "Usable in HOME": HOME's own checks, no second rule (DECIDED D-1162)

**Which recipe:** one of the recipes this app offers (the list HOME shows; handed to `app/testlab` by `server.py` in `TestLabSettings`; each passed HOME's gate at start, D-0009). TEST_LAB reads it with `utils.recipe_loader.load_recipe` and never touches HOME's sessions or folders. A recipe being written is checked in BLUEPRINT ("What HOME would say", BLUEPRINT design section 5), not here (MINE: one place for drafts).

**Which file for which table:** the user assigns each copy to one or more tables (D-0968: never by name); the tables whose `original_name` headers all appear in a file are offered first (information, not preselected).

**What runs, all HOME's own code:**
1. per file and every table it is assigned to: `app.shared.file_check.check_file(path, shown_name, {table: schema, ...})`, the session-free part of HOME's Data Import check (2.2): format by suffix, `ingest_file` (exact headers, declared types, strip, missing-value words, every row, row widths), the repeated-id refusal of the metadata;
2. over the set: the id report HOME will give (`id_completion.participants`, `read_ids`, `build_report`, `report_lines`), with the look-alike lines of 6.2: "HOME will add 3 lines to the table MLST for ids it lacks: S010, ...";
3. shown with HOME's words, per table: "HOME reads meta.tsv for metadata_schema: yes, 155 rows" or HOME's refusal as HOME words it.

**Not checked by TEST_LAB (said on screen):** the rules that depend on a HOME session (a metadata update must keep the session's ids, D-0985; an identical metadata upload, D-1020). "When you upload into an existing HOME session, HOME also checks that the new metadata keeps the session's ids."

**One rule, by construction:** HOME's `_check_one` calls `app.shared.file_check.check_file` (an identity test: the function object HOME's Data Import uses is the one TEST_LAB uses). A differential test runs both routes on the same fixtures (good file, wrong header, `2023.0` in an Int64 column, short row, repeated metadata id, UTF-16, Latin-1) and requires the same verdict and words. HOME still checks again at upload (D-1162: a double check).

**The check runs on the copies as they would be written** (before Write, so a problem can still be decided), and on request on the original files ("What HOME would say about your original files").

---

## 8. Dummy data (DECIDED D-1159, D-1162)

**From what:** (a) a recipe of this app: its tables, `input_fields` (headers from `original_name`, declared types, Enum categories, date `format`), `is_entity_id`, the metadata table, `null_values`; or (b) the user's files: their columns, with types suggested by `utils.field_suggest` (BLUEPRINT S11c, amended F10) and confirmed by the user, as in BLUEPRINT. No column name is assumed (D-1181). A recipe still being written in BLUEPRINT is not offered (MINE: BLUEPRINT's own example data serves its preview); if dummy data for a draft is needed, a later slice can accept BLUEPRINT's export folder.

**The user chooses:** the number of ids (asked, for example 50 or 100, D-1159); the pool they are picked from (equal to the number: no random pick; larger: a random pick, the SAME subset in every file, D-1159); rows per id for each data table (a range); rows of a table without ids; the form of the ids (a prefix and digits, an example shown; always text, D-0225); the seed (asked; a random proposal shown, D-1159 "seed shown and saved"); the values: invented from the declared type (the default), or taken from the user's file only by an explicit option with the words "These values come from your file. Do not use this option to make data for an AI or for anyone who must not see your data."

**Deliberate errors** (off by default; D-1159: ids differ only when asked), each chosen per file and column with a count: capitals variant of an id, separator variant, end space, zero-width space, the other Unicode form (`Å`), leading zeros lost, an id missing from one file, an id only in one file, a repeated id in the metadata, a short row, a decimal comma, `2023.0` in a whole-number column, a name turned into a date (`2-Sep`), a missing-value word variant (`N/A`), the file written in Windows-1252 or UTF-16, Windows line ends, a byte-order mark.

**Written:** `data/<table>.tsv` (UTF-8, LF, the recipe's headers; or the encoding of an encoding error), `<recipe id>.data.yaml` with paths `data/<table>.tsv` (`utils.example_data.example_data_text`; paths from the recipe's folder, D-1148, D-1156), `dummy_data.yaml` (the record: seed, choices, recipe SHA-256, tool version; first line `# NOT a data analysis recipe. ...`, ADR-084 section 4; it can be given back to make the same data again, the named scenario of ADR-084 section 1), `errors.tsv` (the answer key: file, line, column, kind, value written) when errors were asked. The random numbers come from a generator made from the seed (`random.Random(seed)`), never from the global state (today `np.random.seed` at `aqua_synthesizer.py:86-87`).

**Checked by HOME's own functions** (prototype `dummy_proto.out`, verified): with no error, the same seed gives the same bytes, and HOME's id report (`build_report`) says the files hold the same ids (`differs` False); with one planted capitals error it says they differ and names the id. TL7's tests add: every planted error of an id kind is found by TEST_LAB's own set check (the two tools check each other).

---

## 9. Anonymiser (DECIDED D-1175: kept; the changes MINE except the bug fixes, D-1147 "bug fixes must be fixed")

- Runs on the prepared copies of a set, with one mapping for all files (`anonymise_batch`, `anonymiser.py:145`, today library only), so joins keep working after anonymising.
- Codes are given in the sorted order of the distinct ids, so the order of the rows no longer changes the codes (today sequential by first appearance).
- A missing id is refused with its file and line (today a `KeyError`, round 2).
- `S1` and `S1␠` no longer get two codes: the copies are trimmed (D-1176).
- The mapping file is a separate download with the words "This file links the codes back to the real ids. Keep it apart from the data you share."
- `build_deanon_steps` (writes a recipe step with the old action name `join`, inventory) is retired: TEST_LAB writes no recipe content (D-1175, D-1163); putting the ids back is a join of the mapping, said in the help.
- The hash mode: OPEN Q4 (F14).

---

## 10. What is retired, and what replaces it (DECIDED D-1175 for three pieces, D-1163 for the scaffold; everything else OPEN Q4; tombstones per `rules_legacy_management.md`)

D-1175 retires three pieces of duplicate code and says "every function stays included in TEST_LAB". Revision 2 keeps to that: only the three pieces are retired by the decision (10.1); every other function of the old code is REPLACED inside TEST_LAB, each with a named successor, and the old module is removed only when its successor's tests are green (10.2); what has no successor is Eve's question (10.3). The scaffold goes to BLUEPRINT by D-1163 (10.4).

### 10.1 Retired by D-1175 (DECIDED)

| Piece named in D-1175 | Code | Successor | Condition |
|---|---|---|---|
| the command line of the dummy-data tool | `aqua_synthesizer.py` `main` (`:365`) and its helpers `clean_header`, `generate_fake_column`, `introduce_missing_values` (used only by `main`, verified `:453-456`) | `test_lab.dummy`, callable from a script | TL7 green |
| the Excel extractor | `extractor.py` (XlsxExtractor, 74 lines) and `tests/test_extractor.py` (79); no caller in `app/` (grep) | `test_lab.reading` (Excel) | TL4 green |
| the step that changes all ids of a column at once | `generate_transformation` (`core.py:146-197`), `apply_recode_step` (`:231`), `recipe_steps` (`recipe_steps.py:100`, the mirror of two step languages), `IdTransformation` with `save_transformation`/`load_transformation` (`id_transformation.py:14, 28`); `app/tests/test_id_cleaning_steps_reach_a_recipe.py` (asserts this behaviour, F15) | ids corrected in the copy (5.3); what changed is `id_changes.tsv`, why is `decisions.yaml` | TL5b green |

### 10.2 Replaced inside TEST_LAB, function kept (MINE; Eve confirms in Q4)

| Function today | Code | Successor | Old code removed when |
|---|---|---|---|
| exact match of two id lists | `exact_match` (`matcher.py:17`), `reconcile` (`core.py:37`), `match_pair` (`:120`) | the set check of `test_lab.cleaning` over all files at once (5.2: each id present in all files, or in which not) | TL5a green |
| pattern suggestions | `suggest_patterns` (`core.py:83`), the `pattern_detector.py` shim | the named kinds of `utils.value_variants` (dash, separator kind, separator missing, leading zeros, affix) | TL5a green |
| the overlap summary (counts, percent, top suggestions) | `precheck_compatibility` (`core.py:91`; called at `test_lab_handlers.py:147`) | the counts line of step 2 (3.2): ids in all files, ids in some, groups found | TL9 in place |
| many-to-many detection | `detect_many_to_many` (`core.py:210`; called at `test_lab_handlers.py:216, 303`) | a group lists all its members in every file; nothing is paired one to one, so a one-to-several case is one group the user decides, never resolved silently | TL5a green |
| the match table | `format_match_table` (`core.py:220`) | the findings table of the screen and `report.txt` | TL5b green |
| Excel and CSV to TSV, a folder at once | `DataReformatter.convert_xlsx`, `convert_csv`, `convert_folder` (`reformatter.py:43, 88, 123`) and `tests/test_reformatter.py` (176 + 225 lines) | `test_lab.reading` and the one writer; several files added at once in step 1; fixes F8 | TL5b green |
| dummy data from a file or a configuration, with errors | the AquaSynthesizer class: `propose_config`, `_infer_from_tsv`, `generate`, `_apply_error_injection` (`aqua_synthesizer.py:50-305`) and `tests/test_synthesizer.py` (204) | `test_lab.dummy` (section 8: from a recipe or from files; errors with an answer key) | TL7 green |
| named scenarios kept in a folder | `save_config`, `load_config`, `list_scenarios` (`:107-134`) | `dummy_data.yaml`, a file the user holds and gives back (ADR-084 section 1: nothing kept by the app between runs) | TL7 green |
| the library as a whole | `libs/id_reconciliation` (its tests 709 lines; `rapidfuzz`, `libs/id_reconciliation/pyproject.toml:12`) | empty once 10.1 and the rows above are done; removed with them, and ADR-084 section 2 superseded | TL10, if Q4 agrees |

### 10.3 Dropped without a successor: Eve decides each (OPEN Q4)

| What | Why the design drops it | If kept, the form proposed |
|---|---|---|
| fuzzy (edit-distance) matching: `fuzzy_match_batch` (`matcher.py:29`), `rapidfuzz` | it paired unrelated samples, `S011` with `S001` at 0.75 (F4) | the weakest kind, shown only on a click, never pre-accepted |
| dummy columns guessed from their names | `_infer_from_names` (`aqua_synthesizer.py:176`) marks names such as `id_...` as keys and invents `value_A`/`value_B`/`value_C`: a column name assumed (D-1181) | none proposed: it contradicts D-1181 |
| the anonymiser's hash mode | not anonymous for structured ids (F14) | with a secret kept only in the mapping file |
| `build_deanon_steps` (anonymiser) | writes a recipe step with the old action name `join`; TEST_LAB writes no recipe (D-1163) | a text in the help the user copies |
| D-0923's recipe-id check "from TEST_LAB" | TEST_LAB writes no recipe after D-1163 (F18); the check script and BLUEPRINT's save and export keep it | a check over the recipes this app offers, in step 4 |

### 10.4 Moved to BLUEPRINT (DECIDED D-1163), and the old screen

| Retired | Lines (wc) | Replaced by | Condition |
|---|---|---|---|
| `scaffolder.py`, `bootstrapper.py`, `app/modules/test_lab_studio.py` `scaffold_from_uploads`, `assets/scripts/create_data_analysis_recipe.py` (imports `app.modules`, B14), `assets/scripts/SF_create_data_analysis_recipe.py`, their tests | 225 + 226 + 48 + scripts | BLUEPRINT "New recipe from data files" (BP-S12d, section 11) | D-1163; the consumer tests `test_writers_emit_format_one.py`, `test_scripts_need_the_app_path.py`, `test_names_pass.py` name the scripts (verified by grep): adapted in the same slice |
| `app/handlers/test_lab_handlers.py`, `app/modules/test_lab_studio.py` (shell) | 1,008 + 131 | `app/testlab/` | TL9 in place |
| HOME's texts about TEST_LAB: the empty-state hint "Test Lab to bootstrap one from a file" (`home_theater.py:1365-1366`), the Info text (`:2790-2800`), the right-panel descriptions of the five old tools (`:3096-3161`) | small | the hint points to BLUEPRINT for a recipe from files; the panel texts come from `app/testlab/words.py` | TL9, TL10; the smoke test `test_test_lab_right_sidebar_shows_the_tool_descriptions` follows the new texts |

**Tombstones:** one line per removed module in the module index or `current_limits.md` (what it was, the decision, the replacement). **Records** (slice TL-D): ADR-084 sections 5 and 6 marked superseded (section 2 too if Q4 agrees), sections 1, 3, 4 kept, with a new ADR for the TEST_LAB rebuild; `rules_test_lab.md` sections 2, 4, 5 rewritten (section 4b's bugs no longer exist, scout C4); `.claude/design/spaces/TEST_LAB.md` (status "Code exists", 2026-05-05, scout C5); `developer_workflow.md` sections 5 and 7 (bake in, scaffold hand-over); `current_limits.md` (UTF-16 words and look-alikes when built; what TEST_LAB cannot do: synonyms, `.xls`, mixed encodings); `docs/workflows/test_lab_sdk.qmd` and `docs/appendix/test_lab_rationale.qmd`; the UML of TEST_LAB.

---

## 11. Hand-over to HOME and to BLUEPRINT (files only: ADR-093, `developer_workflow.md` section 7; D-1134 for BLUEPRINT)

- **To HOME, a scientist:** the corrected copies are uploaded in HOME's Data Import, which checks them again (D-1162: the double check). `changes.tsv`, `id_changes.tsv` and `decisions.yaml` stay with the user's records (they say what was changed and why; `id_changes.tsv` rematches results to the uncorrected ids).
- **To HOME, a developer making a template:** on request, TEST_LAB writes `<recipe id>.data.yaml` beside the copies with paths `data/<file>.tsv` (the example-data file of D-1022, paths from the recipe's folder, D-1148, D-1156); the user places the folder next to the recipe. Dummy data always writes it (section 8). MINE: on request only for corrected copies, OPEN Q6.
- **To BLUEPRINT (D-1163):** "New recipe from data files" is BLUEPRINT's: the user gives the corrected TSVs to BLUEPRINT; BLUEPRINT asks the id column of each table and the join key (D-1181, never `sample_id` assumed), proposes the types from all rows read as text (F10: `String` for a column whose values keep leading zeros, no 100-row limit), writes through `recipe_factory` (D-1135), and its build profile accepts a recipe with no plot yet (BLUEPRINT design section 5), so today's B1 (`analysis_groups: {}` refused) does not arise; HOME's gate is met at BLUEPRINT's export (D-1142), which also carries the recipe-id check (F18). BLUEPRINT does not read `decisions.yaml` (no coupling between the spaces). This is a BLUEPRINT slice (BP-S12d, section 14).

---

## 12. Gating (DECIDED D-1158; the keys CONFIRM)

- `features.test_lab_enabled` stays the one switch (ADR-071 positive inclusion; validator `app_features_validator.py:20`). Off: no Test Lab tab, no TEST_LAB sidebar, `test_lab` and `app.testlab` never imported (test), HOME's warning says "correct them at the source".
- Today it is on only in `developer.yaml:16` and `qa.yaml:30` (verified). D-1158 makes TEST_LAB a tool for scientists in the release, gated per deployment: which deployment files turn it on is OPEN Q2.
- One flag for all TEST_LAB tools (MINE). If Eve wants the dummy data or the anonymiser for developers only, a second key is one validator rule (OPEN Q2).

---
## 13. Tests that can fail (each one: break the code once and see it fail; principle 5)

**Real-data fixtures** (built by the tests from text, as the prototypes did; no file of `USER_DIRECTORY`): ids `001` to `150` (numeric-looking, more than 100 rows, a text value after row 100); `æ ø å Æ Ø Å` in ids and values in UTF-8, in Windows-1252 and Latin-1, `Å` in both Unicode forms; a UTF-16 file with and without byte-order mark; CRLF and CR-only line ends; a UTF-8 byte-order mark; a zero-width space inside and at the end of an id; a no-break space at the end and inside; a quoted line break; an empty line and a tab-only line; `S1` and `S1␠` in the metadata; `S-009`/`S009`, `S1-2`/`S12`, `S01`/`S001`/`S1`; `2-Sep`, `1.23457E+11`, `0,5`, `1.024`, `2023.0`; an Excel workbook with an empty sheet, an id stored 1 shown `001`, a date, an 18-digit number, a sheet name with `ø`.

| Test | What it checks | Fails when |
|---|---|---|
| trim equals HOME's strip | for every code point, TEST_LAB's trim and `declared.py`'s strip give the same text | a Python strip is used, or Polars changes its set (`trim_rule.py`) |
| no silent change, by an independent applier | a second applier, written in the test file from the format of `changes.tsv` only (about 30 lines; it does not import `test_lab.cleaning`), applies each row (file, original line, column, before, after; dropped lines) to the strictly decoded original and writes UTF-8 with LF; its result must equal TEST_LAB's copy byte for byte; and HOME's `ingest_file` of the copy gives the same cells | a change is made outside the one pass, not logged, or logged with a wrong line or column (the writer's own log cannot catch its own wrong rule: revision 1's test could pass by construction, review section 4) |
| replay | the same inputs and decisions give the same bytes of every output, whatever the order of the files | an order or a time leaks into the copy (verified on the prototype) |
| no copy while open | Write is refused while one item is open; allowed when the rest are "keep separate" | D-1179 broken |
| never merges | `variant_groups` returns groups only; no value of the input changes; the same groups for the input reversed | a level merges or depends on order |
| weak never strong | `S1-2`/`S12` and `S01`/`S001` appear only in weak groups | a key is too loose |
| NFKC never | `²` and full-width digits are not grouped with `2` | NFKC used |
| suggestions are clean | no suggested value holds a format character or a non-NFC form (F12) | the metadata's raw form is suggested |
| field choice stays in its column | a "use" on `country` changes no other column | the scope leaks |
| repeat created by the trim | `S1`/`S1␠` in the metadata becomes an item with lines 153, 154 of the original | the re-check is skipped, or copy lines are shown |
| line numbers | a quoted line break and a dropped empty line keep the original numbers in `changes.tsv` and in every message | row numbers are used |
| numeric-looking ids | `001` to `150` stay text in the copy; HOME's read of the copy gives `001` | a type is inferred anywhere |
| encodings | Windows-1252 and Latin-1 `æøå` convert; UTF-16 with and without BOM convert; a wrong name is refused with line and byte; Latin-1 named on a file with bytes 93/94 gives the warning | a substitute character is written, or the decode is lenient |
| HOME reads every copy | `ingest_file` of each copy as String columns gives exactly TEST_LAB's cells (quotes, tabs, line breaks inside cells) | the writer and HOME's reader disagree |
| Excel | the empty sheet does not stop the others; `001` shown/stored is an item; the 18-digit number is an item; `2023` is written `2023` | today's `reformatter.py` behaviour (F8) |
| reuse | a record on unchanged files applies all decisions after "Reuse"; on a changed file only decisions whose values all remain; nothing applies before "Reuse" | reuse is silent, or applies to new values |
| revert | Undo reopens the item; the copy after Undo and a new decision equals a fresh run with that decision | the log and the state disagree |
| HOME warning | a fixture with `S010`/`s010` and `S1`/`S1<U+200B>` gives the look-alike lines; HOME's frame hashes are equal with and without; the shipped recipes give no new line and an unchanged id log | the warning touches data, or is missing |
| HOME words for not-UTF-8 | the branch's tests kept (`test_ingest_file.py`, `test_data_import_check.py`): UTF-16 gives the encoding words, not "not found"; a UTF-8 file with a missing column keeps the column words; after TL3 a Windows-1252 file names its byte AND its line | the order of the checks is wrong, or the line is missing |
| detector agreement | on every encoding fixture (UTF-8 with and without BOM, UTF-16 with and without BOM, Windows-1252, Latin-1, mojibake), the verdict of `utils.text_encoding` equals what HOME's ingestion does (`ingest_file` and `validate_read`: read, or refused with that encoding named), and TEST_LAB's proposal names the same encoding; a grep test finds `_utf16_guess` and byte-order-mark byte strings only in `utils/text_encoding.py` | a second detector appears, or ingestion stops calling the moved one |
| Latin-1 or Windows-1252: the preview | a file with bytes 80 to 9F (`80`, `93`, `94`) named Latin-1: the preview shows that line in both readings (`€ “ ”` against control characters) and the warning; a file without such bytes: no warning | the only guard between the two names is missing (they read `æ ø å` identically) |
| an invisible character in a header | `country<U+200B>` and a byte-order mark at the start of the second header: shown spelled at the trim step as a header item; after the decision HOME's read of the copy finds `country` (on `dev` HOME refuses with "not found", `header_cases.out`) | a header is changed silently, or not shown |
| two headers equal after the trim | `country` and `country␠`: an item (type a new name); Write refused while it is open; no copy holds two equal headers (on `dev` HOME reads `country` and leaves `country␠` out without a refusal, `header_cases.out`) | the trim creates a repeated header |
| a CR inside a quoted cell | `"Nor<CR>way"`: one cell on its line, not a new row; a finding the user decides (suggestion: a space); the lines of later rows unchanged; HOME's read of the copy gives the same cell (on `dev` HOME keeps `Nor<CR>way` as the value, `header_cases.out`) | a CR inside quotes is taken as a line end, or the lines shift |
| UTF-16 with a quoted line break | a UTF-16 file with a quoted two-line cell converts to one row; later rows keep the original lines | lines are counted on bytes, not on the decoded text |
| one Data Import rule | `data_import_check` uses `app.shared.file_check.check_file` (identity); same verdict and words on the fixtures by both routes | a copy of the rule appears |
| dummy data | same seed, same bytes; no error: HOME's `build_report` says the ids are equal (`dummy_proto.out`); each planted id error is found by the set check; `errors.tsv` lists exactly what was planted | resampling, a global seed, or a silent error option (today's CLI) |
| no column name assumed | no Python code file of `test_lab` or `app.testlab` holds the text `sample_id` (a grep test over code only: `words.py`, the help and the tests are not scanned, since a sentence may name an example); the id column comes only from the user or the recipe | D-1181 |
| gating | flag off: neither `test_lab` nor `app.testlab` in `sys.modules` after a headless start; no tab | ADR-071 |
| boundary | the rules of 2.3, each shown failing on a planted file | an import of HOME's code |

**Without a browser:** everything above. **With a browser** (TL9, a few): add files, name an encoding, decide a group, Undo, Write; the check against a recipe.
**What these tests do not catch:** that the one detector is right for an encoding outside the fixtures (Mac Roman, UTF-16 without a mark and without ASCII text): the agreement test proves one detector, not a correct one; synonyms (`NO`, `Norway`, `Norge`): not detectable by rules, only listed with counts; a wrong decision by the user; Excel damage already in the source; an encoding named wrongly that still decodes (Windows-1252 for a Latin-1 file differs only at 80 to 9F; the preview is the only guard; the independent applier decodes with the same name, so it does not catch it either); whether the words are clear (TL-W); speed on very large files (to measure in TL4 on `stress_test_master`'s 10,000-id data; proposed budget MINE: 10 s for 100,000 rows of 30 columns); HOME's session rules, which TEST_LAB does not run (section 7).

---

## 14. Slices

Order rule (as BLUEPRINT): the shared pieces and HOME's small changes first, each with its proof; the risky logic (the cleaning core) before the screen; the screen after Eve has read the words; the retirements and records last. Every slice updates `@deps` and runs `build_dep_graph.py`. Size: S under 150 lines changed, M 150 to 500, L over 500 (reasoned). "Proof that HOME is unchanged" as in BLUEPRINT's plan: for a slice that touches HOME or shared code, the golden baseline (`assets/scripts/golden_baseline.py --check app/tests/golden/baseline.json`), the full headless suite, the browser tests `select_browser_tests.py` selects plus the smoke set (D-0798), and the records named in the slice made before and compared after.

| # | Slice | Tests that can fail | Proof that HOME is unchanged | Size | Model | After | Tag |
|---|---|---|---|---|---|---|---|
| TL0 | Boundary rules of 2.3 added to BLUEPRINT's boundary test file | each rule fails on a planted tree; the old imports of 2.3 listed in the allow-list with TL10 as remover | test file only; HOME suite green | S | [sonnet/low] | BP-S1 | MINE |
| TL1 | `utils.value_variants` (6.1) | never merges; order; weak never strong; NFKC never; clean suggestions; spelled forms | new module no HOME file imports yet; HOME suite green | M | [sonnet/high] | - | D-1161 (form MINE) |
| TL2 | HOME's look-alike warning (6.2): `build_report`, `report_lines`, `as_dict`, `id_warning` pointer | the HOME-warning test of section 13 | changes HOME's id warning on purpose: golden baseline; the id log of every shipped recipe byte-equal before and after (0 groups measured, `home_lookalike_shipped.out`); HOME's id tests; frame hashes equal; selected browser tests of the id warning | S-M | [sonnet/medium] | TL1 | DECIDED D-1178 |
| TL3 | After branch `task/id-encoding-fixes` (b1036c2a) is merged: move its detector (`_utf16_guess`, the detection in `check_text_encoding`) from `ingestor.py` to `utils.text_encoding`, the one detector; ingestion calls it and keeps its exception words; add the line of the first bad byte, the Windows-1252 reading of that line, TEST_LAB's proposal (byte-order marks, the whole-file UTF-8 try), and Data Import's pointer to TEST_LAB when the deployment offers it (6.2) | detector agreement; the Latin-1 preview; the line named on a Windows-1252 fixture (fails first, then passes); the branch's tests unchanged and green (`test_ingest_file.py`, `test_data_import_check.py`, `test_metadata_duplicate_ids.py`, `test_duplicate_ids.py`) | moves HOME code: the verdict on every shipped data file and every encoding fixture equal before and after (refusal words differ only by the added line and, where TEST_LAB is offered, the pointer); golden baseline (its failures section); Data Import tests; selected browser tests of Data Import | S-M | [sonnet/high] | the branch merged | DECIDED D-1177, D-1164; bug |
| TL4 | `test_lab.reading`: text and Excel to text cells with original lines, the named encoding (strict; proposal from `utils.text_encoding`), Excel shown/stored and damage findings, the automatic tier with counts, header items | the encodings, Excel, line-number, numeric-id, trim, header, quoted-CR and UTF-16 line-break tests; HOME's read of the cells agrees; speed measured | TEST_LAB only; TL0 boundary test | M-L | [sonnet/high] | TL1, TL3, F17 (Eve's line) | DECIDED D-1164, D-1176; form MINE; headers OPEN Q6 |
| TL5a | `test_lab.cleaning`, the findings (pure, nothing written): the set check over the cells of TL4 (present in all files or not), groups with `utils.value_variants`, suggestions (always cleaned), field groups, header items, the re-check after the trim | never merges (on cells); suggestions clean; repeat created by the trim (with original lines); field scope; a group spanning the metadata and a data table; two headers equal after the trim | TEST_LAB only; TL0 boundary test | M | [sonnet/high] | TL4 | DECIDED D-1160, D-1161, D-1175, D-1177 |
| TL5b | `test_lab.cleaning`, decisions and writing: decisions and bulk per kind (each bulk lists what it covers), the Undo log, the open count, the one pass that writes the copies and `changes.tsv`, `id_changes.tsv`, `decisions.yaml`, `report.txt`; reuse of a record (SHA-256, asked first) | no silent change (independent applier); replay; no copy while open; reuse; revert; HOME reads every copy | TEST_LAB only; TL0 boundary test | M-L | [opus/high] | TL5a | DECIDED D-1175, D-1179, D-1180 |
| TL6 | `app/shared/file_check.py` extracted from `data_import_check._check_one` (2.2); HOME calls it | identity test; the differential test of section 7 | HOME's Data Import changes structure, not behaviour: `test_data_import_check.py` and `test_session_sandbox.py` unchanged and green; golden baseline; selected browser tests of Data Import | M | [sonnet/high] | BP-S7, TL3 (both touch `data_import_check.py`) | DECIDED D-1162, D-1137 |
| TL7 | `test_lab.dummy` (section 8) replacing the AquaSynthesizer class and CLI (10.1, 10.2), and its panel in `app/testlab` | the dummy-data tests; the cross-check: every planted id error is found by TL5a's set check | TEST_LAB only; `generate_demo_data.py` and its test untouched (the demo set is not TEST_LAB's); gating test | M-L | [sonnet/high] | TL1, TL5a, TL9, F17 | DECIDED D-1159, D-1175 |
| TL8 | Anonymiser changes (section 9); the hash mode and `build_deanon_steps` as Q4 decides | missing id refused with line; codes independent of row order; one mapping over files | TEST_LAB only | S | [sonnet/low] | TL4 | DECIDED D-1175; bug fixes D-1147 |
| TL-W | Eve reads the words of 3.3 and the screen sketch of 3.1 | her corrections written into 3.3 | no code | - | Eve (not an agent seat) | TL5a | process (as BLUEPRINT S17) |
| TL9 | `app/testlab/`: services (run state, usable-in-HOME check of section 7, the zip), handlers, words; `TestLabSettings` from `server.py`; HOME's router places it as today; the two sidebar texts come from `app/testlab/words.py`; the dummy-data panel comes with TL7 | a few browser tests (3.2 journey); gating test; boundary test | `server.py` and `home_theater.py` change: HOME suite, golden baseline, selected browser tests plus the smoke set; the right-sidebar smoke test follows the new texts | M-L | [sonnet/medium] | TL0, TL5b, TL6, TL8, TL-W, BP-S7 | MINE (screen) |
| BP-S12d | BLUEPRINT "New recipe from data files" (D-1163, D-1181): a headless draft action on `recipe_factory` and `utils.field_suggest` (amended: String for leading zeros, all rows as text, no names assumed, the key asked); BLUEPRINT S18 shows its button | a numeric-looking id column is proposed String; a text after row 100 is read; no `sample_id` in the code (grep test over code); the new draft passes BLUEPRINT's build profile and, with a plot added, HOME's gate | BLUEPRINT only (BP-S1 boundary test) | M | [sonnet/high] | BP-S11c, BP-S12 | DECIDED D-1163, D-1181 |
| TL10 | Retire per section 10: 10.1 (DECIDED); 10.2 once each successor's tests are green; 10.3 only as Q4 decides; 10.4 (scaffold code and scripts with their consumer tests, old handlers and shell, HOME's empty-state hint); tombstones | the allow-list of TL0 is empty; a grep test finds none of the retired names in `app/` and `libs/`; HOME suite | HOME suite, golden baseline, selected browser tests; `test_empty_data_analysis_recipe_startup` follows the new hint | M | [sonnet/medium] | TL7, TL9, BP-S12d, Q4 | DECIDED D-1175 (three pieces), D-1163; the rest OPEN Q4 |
| TL-G | Gating per Eve's answer (Q2): the deployment files that turn TEST_LAB on | every deployment file validates; flag-off test | app features are HOME's too: every deployment starts as before (headless start test); `test_demo_deployment_file.py`, `test_demo_without_blueprint.py` | S | [sonnet/low] | TL9, Q2 | DECIDED D-1158 |
| TL-D | Records (section 10): ADR (TEST_LAB rebuild; ADR-084 sections 5 and 6 superseded, section 2 as Q4 decides), `rules_test_lab.md`, `spaces/TEST_LAB.md`, `developer_workflow.md`, `current_limits.md`, user documentation, UML through the StarUML tool then `audit_uml_model.py --project-root .`, `@deps` | `audit_uml_model.py`, `audit_docs_sync.py` pass; a grep for the retired names in `.claude/design` and `docs` finds only tombstones | records only | M | [sonnet/medium] | TL10 | process (UML and ADR Sync Law) |

**Two things before the build, outside the slices:**
- **Eve's hand task (F17, Q2), before step 4:** in `libs/test_lab/pyproject.toml`, inside `dependencies = [ ... ]`, after `"pyyaml>=6.0.0",` (line 13), add the line `    "utils",`. It blocks TL4, TL5a, TL5b, TL7 and TL8.
- **The branch, before step 3:** Eve's review and the merge (or the drop) of `task/id-encoding-fixes`. TL3 builds on it; and the branch changes `orchestrator.py` (the repeat check's lines) and `data_import_check._check_one`, which BP-S8a and TL6 restructure: merged after those moves it conflicts with moved code (reasoned from its diff). This holds in every plan, and for BLUEPRINT alone too.

**Amendment to BLUEPRINT's S11c (F10, OPEN Q5):** its proof "the suggestions of `utils.field_suggest` equal TEST_LAB's before the move" becomes "equal, except the listed changes: String for a column whose text keeps leading zeros, all rows read as text, no column marked as id by its name". Copying the defects and fixing them later would be a half fix.

---

## 15. Build plan: TEST_LAB inside BLUEPRINT's plan (MINE; OPEN Q1)

Rules of BLUEPRINT's plan kept (its section 12): one Opus slice at a time; at most two Sonnet slices AT ONCE beside it, each in its own worktree on separate files; each merge runs the proof of its column. Below, each step has two seats; "then" in a seat is a slice that starts when the one before it in that seat is merged. Eve's readings (TL-W, BP-S17) are not agent seats. BLUEPRINT's slices keep their content and their order; the TL slices take free seats. Before step 3: the branch merged; before step 4: Eve's line in `pyproject.toml` (section 14).

**Plan B (recommended): TL5b in the Opus lane right after BP-S8b; its pure half TL5a built beside, earlier; TL7 at step 7.**

| Step | Opus slice (one at a time) | Seat 1 (Sonnet) | Seat 2 (Sonnet) | Gate before the next step |
|---|---|---|---|---|
| 1 | BP-S10 text edits | BP-S1, then BP-S3 | BP-S2, then BP-S4 | as BLUEPRINT |
| 2 | BP-S7 `app/shared` | BP-S5, then BP-S21a | BP-S6 | as BLUEPRINT |
| 3 | BP-S8a `read_table` | BP-S9, then **TL0** | **TL1**, then **TL3** | as BLUEPRINT; TL1 tests; TL3's HOME proof (verdicts equal); TL3 and BP-S8a on separate files (`ingestor.py`, `data_import_check.py`, `utils` against the orchestrator and `app/shared`; reasoned from BLUEPRINT's S8a) |
| 4 | BP-S8b | BP-D1 (starts when S9 is in) | **TL4**, then **TL5a** | as BLUEPRINT; TL4 and TL5a tests; speed measured |
| 5 | **TL5b decisions and writer** [opus/high] | **TL2**, then **TL8** | **TL6** | TL5b's tests (independent applier first); HOME proofs of TL2 and TL6 |
| 6 | BP-S11 | BP-S8c, then BP-D1 finished | BP-S11c (amended, Q5) | as BLUEPRINT's step 5; Eve reads the words (TL-W) during this step |
| 7 | BP-S12 | BP-S11b, then BP-S16a | **TL9** screen, then **TL7** | as BLUEPRINT; TL9 browser tests, HOME suite and smoke set (`server.py` changed): **first version of TEST_LAB in the app** (behind its flag; on for scientists after TL-G); TL7 cross-check |
| 8 | BP-S13 | BP-S12a, then BP-S14 | BP-S12c, then **TL-G** | as BLUEPRINT |
| 9 | BP-S16 | BP-S15a, then **BP-S12d** | BP-S15 | as BLUEPRINT; BP-S12d tests |
| 10 | (no Opus slice) | BP-S16b | BP-S16c; BP-S17 (Eve) | as BLUEPRINT |
| 11 | (no Opus slice) | BP-S18, then BP-S19 | BP-S20 (after S18), then **TL10** | as BLUEPRINT; TL0 allow-list empty |
| 12 | (no Opus slice) | BP-S21, then BP-D2 | **TL-D** | audits of UML and documents pass |

**Exactly what slips in BLUEPRINT under plan B:** its Opus chain from S11 on, one step: S11 from step 5 to 6, S12 from 6 to 7, S13 from 7 to 8, S16 from 8 to 9; with them the Sonnet slices of those steps (S8c, S11c, D1 finished; S11b, S16a; S12a, S12c, S14; S15a, S15). Its steps without an Opus slice move from 9, 10, 11 to 10, 11, 12: S16b, S16c and S17 to step 10, **S18 (its first screen) from step 10 to step 11**, S19 and S20 to 11, S21 and D2 from 11 to 12. Steps 1 to 4 do not move: the TL slices there take only free seats. Added to BLUEPRINT: BP-S12d (D-1163) in step 9 after S15a, and the S11c amendment (Q5). Seat counts were checked row by row: no step has more than two Sonnet slices at once.
**If TL5a is late** (the review's risk: a slip idles the Opus lane): the Opus lane takes BP-S11 at step 5 and TL5b at step 6, so it never waits; TEST_LAB's first version then comes one step later (step 8) and BLUEPRINT slips not at all until TL5b takes its seat (reasoned).

**Plan A: TL5b at the first free Opus seat (step 9 of BLUEPRINT's plan).** BLUEPRINT is not delayed; TL0, TL1, TL3, TL4, TL5a, TL2, TL6, TL8 take free seats of steps 3 to 7; TL9 at step 10 beside BLUEPRINT's screen; TEST_LAB's first version at about step 10 or 11.
**Plan C: TL5b as [sonnet/high] beside BP-S11 (step 5 of BLUEPRINT's plan).** BLUEPRINT's Opus chain is not delayed, but its step 5 then has three Sonnet slices for two seats (S8c, S11c, TL5b; D1 after), so that step gets longer; the writer is built by the smaller model, guarded by the independent applier written first.
Information (not the argument, principle 10): BLUEPRINT's first screen (S18) comes at step 10 in plans A and C, step 11 in plan B; TEST_LAB's first version at about step 10 or 11 in plan A, step 7 in plan B (8 if TL5a is late), step 6 or 7 in plan C.

**Points of no return and what checks them:** TL3 moves HOME's encoding detector (verdict identity on every shipped data file and fixture; the branch's tests; can be reverted alone); TL2 changes what HOME says about ids (the shipped-recipe records and the golden baseline); TL6 moves HOME's Data Import rule (identity and differential tests, Data Import tests unchanged); TL9 changes `server.py` and HOME's router file (HOME suite, smoke set); TL10 deletes the old TEST_LAB, the scaffold and, if Q4 agrees, `id_reconciliation` (empty allow-list, grep tests; done after the new screen and BLUEPRINT's new-recipe action are in). For the user, the point of no return is Write: nothing is written while an item is open, the copy is re-checked with HOME's own read, and the originals are never written.

---

## 16. Questions for Eve (OPEN): blocking first; each names the decided point it reconsiders

**Q1. Build order (blocks the plan; D-1166; F16; section 15).** Where the slice that writes changed data (TL5b) is built. (B) in the strongest model's lane after BLUEPRINT's S8b, with its pure half (TL5a) built beside it earlier: TEST_LAB's first version at step 7; BLUEPRINT's later work and its first screen (S18) one step later (step 11 instead of 10). (A) at the first free seat of that lane: BLUEPRINT not delayed; TEST_LAB's screen at about step 10 or 11. (C) TL5b by the smaller model beside BLUEPRINT: BLUEPRINT's strongest-model work not delayed but one of its steps longer; the writer built by the smaller model. In every plan: the branch `task/id-encoding-fixes` is reviewed and merged (or dropped) before step 3. Recommendation: (B), as revised; it follows your priority that both reach the app soon (D-1166) and keeps the strongest model on the code that changes data.

**Q2. Gating, and your line in the packaging file (blocks TL4 and every TEST_LAB library slice; D-1158; F17).** (i) Which deployment files turn TEST_LAB on (today `developer.yaml:16` and `qa.yaml:30`), and is one switch enough for all its tools? Recommendation: one switch; on in the deployment files of the release you give to scientists; off in `web-demo` and the pipeline deployments. (ii) Your hand task, now: in `libs/test_lab/pyproject.toml`, after `"pyyaml>=6.0.0",`, add `    "utils",` (TEST_LAB already imports `utils` without declaring it). Without it, TL4, TL5a, TL5b, TL7 and TL8 cannot start.

**Q3. Characters inside a value: no-break and other Unicode spaces, zero-width space, a byte-order mark inside a value, soft hyphen (reconsiders D-0707 in part and reads D-1161 against D-1177; F5, F6).** (a) You decide each kind with one click, and the count is shown; nothing is removed inside a value automatically. (b) Removed or converted automatically and counted (D-0707 "odd spaces", D-1161 "such characters are cleaned"). At the ends of a cell both are removed by the trim (D-1176). Recommendation: (a), the later and stricter decision (D-1177); one click covers each kind.

**Q4. What is retired beyond D-1175's three pieces (reconsiders the scope of D-1175 "every function kept", ADR-084 section 2, D-0923 in part, D-0632; F2, F4, F14, F18; section 10).** (i) Replaced inside TEST_LAB, function kept, each with its successor named in 10.2: exact match, pattern suggestions, the overlap summary, many-to-many, the match table, the reformatter, the AquaSynthesizer class, scenarios as a file you hold; the old modules, and the `id_reconciliation` library when empty, removed after their successors' tests pass. Recommendation: yes. (ii) Dropped without a successor, each yours to keep (10.3 gives the form if kept): fuzzy matching (it paired `S011` with `S001`); dummy columns guessed from their names (contradicts D-1181); the anonymiser's hash mode (not anonymous for structured ids); `build_deanon_steps` (writes a recipe step); D-0923's recipe-id check from TEST_LAB (TEST_LAB writes no recipe; the check script and BLUEPRINT keep it). Recommendation: drop each.

**Q5. The type suggestion fixed when it moves to BLUEPRINT (changes the proof of BLUEPRINT's S11c; D-1163, D-1181; F10).** Fix it in the move: String for a column whose values keep leading zeros (`001`); all rows read as text; no column marked as an id by its name; the join key asked. Otherwise S11c copies four known defects "equal before and after". Recommendation: yes; copying known defects would be a half fix.

**Q6. Conversion and writing defaults (MINE; headers beyond D-1176; F19; 4.1, 4.3, 5.4, 5.7, 11).** Each can be answered alone: (a) headers: the trim and invisible characters of a header are shown at the trim step, header by header, with "keep as in the file"; two headers equal after the trim are an item; (b) Excel dates written `YYYY-MM-DD` without asking (listed in the change table); (c) a column shown differently from what it stores is your choice per column; (d) an old `.xls` is refused with "save it as .xlsx"; (e) groups in fields (not only ids) are decided before the copy is written, "keep all as written" being one click per kind; (f) the example-data file is written for corrected copies only when asked, always for dummy data; (g) no Claude in the first version (it would send data values; dummy data is the way to work with an AI). Recommendation: yes to each.

**Q7. HOME and a file that is not UTF-8 (reads D-1177 "HOME warns"; F9; 6.2).** HOME keeps refusing such a file (it reads UTF-8 only) and names the encoding, with the branch's words plus the line; Data Import adds "Test Lab converts it to UTF-8" only where the deployment offers TEST_LAB, since "the app does not convert files" is then untrue. The alternative, HOME reading it after a warning, would be a conversion inside HOME (no cleaning in HOME, D-0595, D-0596). Recommendation: yes.

**CONFIRM (no question needed unless you disagree):** F3 (ADR-084 section 1 kept: the decision record is a file you hold); the folder name `app/testlab/`; the weak kind "one id inside another" (`S001`/`S001_R1`); two conveniences added by the design: "Save my choices so far" and a bulk decision per kind (always listing what it covers).

What this design cannot show: whether the screen is easy to use (TL-W and after TL9); how often real files hold synonyms that no rule finds; the speed on very large files (measured in TL4); whether the branch's detector is right on encodings outside the fixtures.
