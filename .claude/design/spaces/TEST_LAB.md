# TEST_LAB

The one design document of the user space TEST_LAB (D-1257, D-1260). It replaces the page of 2026-05-05 and takes in the study `.claude/design/studies/testlab_2026-12/round4/design.md` (revision 3), the review `lab_revision/`, ADR-084 and the TEST_LAB parts of the rules, the contract and the user book. One checklist for each source is in `.claude/design/consolidation/test_lab/` (D-1258). The state of the code is read on `dev` at commit bbcb634e (2026-12-12); the records (ledger, tasks) at 3f36aa7d, which holds D-1283 to D-1287.

**How to read it.** The sections 1 to 14 say what TEST_LAB is and how each tool works; every point carries its ledger number. Section 15 lists the tests, section 16 the build slices with their state, section 17 what Eve decided, section 18 what is planned or waiting, section 19 what is open for her, section 20 where the code differs from this page (file and line), sections 21 and 22 the marks proposed for the ledger and the sources taken in. The section "Stack batches" (10) is kept whole as it was merged on 2026-12-12.

| Topic | Where it is described |
|---|---|
| Matching rules: look-alike kinds, `value_variants`, set-check rules, trimming, characters inside a value, encodings, the check of one file (`file_check`), id patterns, the successor table of `libs/id_reconciliation`, Nordic letters, Excel damage | `.claude/design/data_matching.md` |
| Completion of the ids at the read | `.claude/design/data_engine.md` |
| The TEST_LAB switch and the deployments | `.claude/design/app_features_scoping_guide.md` section 7 |
| Recipe format and the example-data file | `.claude/design/recipe_format_spec.md` |
| HOME's side: Data Import, the look-alike warning, the id warning, a file that is not UTF-8 | `.claude/design/spaces/HOME.md` |
| "New recipe from data files" (the scaffold, D-1163, D-1181) | `.claude/design/spaces/BLUEPRINT.md` |

## 0. Words and tags

- **DECIDED (D-number)**: a ledger line taken by Eve with status DECIDED. A line named in the "Superseded lines" part of the ledger is never cited as current.
- **PROVISIONAL**: a point that no decision covers, kept as the sources keep it; nothing is built on it as if decided.
- **CONFIRM**: a record or a reading that has no ledger line.
- **Built** always carries file and line; "not built" means the file is absent on `dev`.
- A **set check** is the check of the ids and fields over 1 to N files. An **item** is one point the user decides. A **group** is two or more values that become equal when one named kind of difference is ignored. The **copy** is a corrected file, written beside the original; the original is never written.
- **PROPOSAL**: a point inside a section that no decision covers, written as the builder's proposal for Eve to read (used in section 10); it has the weight of PROVISIONAL.
- The words on the screen (section 4.3): texts 1 to 18 were read and approved by Eve on 2026-12-12 (TL-W parts 1 to 3, D-1289). The screen sketch of section 4.1 and the kinds of `data_matching.md` section 3.2 still wait for her reading.

## 1. What TEST_LAB is for, and each function (DECIDED D-1147, D-1158, D-1162, D-1175, D-1187)

TEST_LAB is a set of tools that help a person prepare data for HOME: check the ids of a set of files, correct them in copies, convert files to the format HOME reads, check that HOME can use them, and make dummy data for testing and for working with an AI without real data (D-1147, D-1162). It is for scientists and developers in the release, gated in the deployment (D-1158). HOME's own checks stay as a second check (D-1162). Every function is kept, grouped so that it is usable (D-1187); the code that did a job twice goes (D-1175).

| Group on screen | Function | Design | Section |
|---|---|---|---|
| Prepare and check files | Set check of ids and fields | one check over 1 to N files (D-1147, D-1160) | 6 |
| Prepare and check files | Cleaning assistant | items, decisions, copies, change table, id change table, decision record (D-1160, D-1161, D-1175, D-1179, D-1180, D-1186, D-1192) | 6 |
| Prepare and check files | Similar spellings | a suggestion only, always listed, never applied without the user (D-1187, D-1193) | 6.7 |
| Prepare and check files | Format conversion | `.tsv`, `.txt`, `.csv`, `.xlsx`, `.xlsm`, `.xls` to a UTF-8 tab-separated copy; the user names the encoding (D-1162, D-1164, D-1189) | 5 |
| Prepare and check files | Usable in HOME | HOME's own Data Import check on the copies (D-1162) | 7 |
| Dummy data | Dummy data from a recipe, from files or from a header line | one generator, one id set for the run (an id that a real file does not have stays absent from its dummy file, D-1671), errors with an answer key, no column role guessed from a name (D-1159, D-1162, D-1181, D-1187); the seed shown and saved is the design's rule (PROVISIONAL) | 8 |
| Anonymise | Replace ids before sharing, and put them back | kept and fixed; pseudonymisation said plainly (D-1175, D-1187, D-1194, D-1202) | 9 |
| Stack batches | Combine the results of several batch runs | order E (D-1211, D-1254) | 10 |
| Recipe ids | Two recipes with one id | the same check as the script, one function (D-0923, D-1187) | 11 |
| (moved out) | Scaffold: a recipe from data files | moves to BLUEPRINT, one scaffolder (D-1163, D-1181, D-1188) | 13 |

The order of the user's work (PROVISIONAL, follows D-1162): files in, encoding and format named; automatic cleaning, counted; characters inside values, offered ticked; the items decided; the check against a recipe of this app (optional); the copies written. Then, if needed, anonymise the copies or make dummy data. Dummy data, Anonymise, Stack batches and Recipe ids are also entries of their own.

## 2. State, records and the rules that hold in every tool

- **Stateless toolbox (ADR-084 section 1, kept; DECIDED D-1179, D-1180, D-1220, D-1253 add records).** A tool runs to completion and hands back downloadable files. The app keeps nothing between runs. The decisions of a run live in the browser session while the run lasts and are written into a decision record the user downloads; a later run reuses a record only when the user gives it back and says yes. There is no ghost save, no session and no audit log of the app in TEST_LAB; the log of a tool is a file the tool writes.
- **Nothing leaves the server.** The tools read and write on the server; the user downloads the result. Raw data is never sent to an external service.
- **The user's originals are never written.** Every output is a new file: UTF-8, LF line ends, no byte-order mark, tab-separated (D-1164).
- **The firewall of the records (ADR-084 section 4, kept).** A file a TEST_LAB tool writes for its own reuse (`decisions.yaml`, `dummy_data.yaml`) is NOT a data analysis recipe: its first line says so (`# NOT a data analysis recipe. ...`, built `libs/test_lab/src/test_lab/assistant.py:70`), its root key is not `id:` or `data_schemas:`, and the data engine never loads it. No tool calls `ConfigManager.load()` on such a file.
- **No column name is assumed anywhere (D-1181).** No `sample_id`, no key guessed from a name; the id column is named by the user or proposed from a chosen recipe's `is_entity_id` columns (by their `original_name`).
- **No cleaning in HOME (D-0593 to D-0596).** TEST_LAB is the place where cleaning is done, always in a copy and always listed.
- **One way for each thing (section 3.3)**, so that HOME and TEST_LAB cannot disagree.
- **Positive inclusion (ADR-071).** The screen and the code exist only with `test_lab_enabled` (section 14).
- **No Claude helper in TEST_LAB (D-1189 (g)):** the helper is BLUEPRINT's only for now, gated, off by default; dummy data is the way to work with an AI without real data.

## 3. The core without Shiny

### 3.1 Layers (PROVISIONAL, inside Clear Lines and D-1136, D-1137)

```
libs/utils (Tier 1, pure: standard library, polars, pyyaml)
  value_variants   groups of values that differ only by a named kind; the words; values with invisibles spelled   (HOME and TEST_LAB; built)
  text_encoding    the one detector of the encoding of a text file; the first bad byte with its line   (built, TL3)
  id_completion    CHANGED in TL2: build_report also reports the look-alike groups (HOME's warning, D-1178 as replaced in part by D-1287; built)
  recipe_ids       MOVED in TL12 from assets/scripts/check_recipe_ids.py   (not built)
  field_suggest    type suggestion (BLUEPRINT BP-S11c; built)
  example_data, path_length, recipe_loader   (exist; reused)
libs/test_lab (Tier 2: utils only of the repository's libraries)
  reading          text, .xlsx and .xls read as text cells with the original line of each row; the automatic tier with counts   (built, TL4)
  cleaning         the findings of the set check: items, groups, kinds inside values, similar spellings   (built, TL5a)
  assistant        the decisions, the Undo log, the one pass that writes the copies, the record, reuse   (built, TL5b; the design called it part of `cleaning`)
  change_tables    the columns of changes.tsv and id_changes.tsv   (built)
  anonymiser       pseudonymisation codes, the mapping, putting the ids back   (built, TL8)
  dummy            replaces aqua_synthesizer   (core and command built, 2026-12-16; the entry from a recipe, the deliberate errors and the TL9 screen not built, TL7)
  batches          the stack tool, headless   (step A built, TB1; step B built, TB2, 2026-12-12; in dev by the merge of `task/combined-6`)
app/shared (Tier 3, D-1137)
  file_check       HOME's Data Import check of one file for one or more tables, without session code   (built, TL6)
app/testlab (Tier 3, Shiny)   imports libs and app.shared only   (built in part, TL9a, 2026-12-20: the entry "Prepare and check files" without step 5; the other entries not built)
  built as `screen.py` (the Shiny module `testlab_ui` and `testlab_server`, drawing and routing clicks only), `model.py` (`PrepareModel`, the headless run state, the zip and the record; no Shiny), `words.py` (the approved texts and the item sentences), `settings.py` (`TestLabSettings`: only the scratch folder today)
  planned as the design said: handlers.py (wiring), services.py (pure: run state, usable-in-HOME check, the zip), words.py (the texts of the screen and of its two side panels); `model.py` plays the part of services.py for the first entry
app/src/server.py   builds TestLabSettings (the recipes this app offers, the flag, the path budget) and hands it to app/testlab; HOME's router places the screen
```

### 3.2 Where each piece lives, checked against Clear Lines (`rules_runtime_environment.md` section 4)

| Piece | Place | Imports | Legal |
|---|---|---|---|
| `value_variants`, `text_encoding`, `recipe_ids` | `libs/utils` | `unicodedata`, `re`, `codecs`, `pathlib`, `yaml` | yes (Tier 1) |
| `reading`, `cleaning`, `assistant`, `change_tables`, `dummy`, `anonymiser`, `batches` | `libs/test_lab` | utils, polars, openpyxl, fastexcel (declared, `libs/test_lab/pyproject.toml:12-15`, D-1196), pyyaml, `difflib`, `hmac`, `secrets` | yes (Tier 2) |
| `file_check` | `app/shared` | ingestion (`ingest_file`), utils | yes (Tier 3, D-1137) |
| screen, services, words | `app/testlab` | libs, `app.shared`, shiny | yes |

Why the shared function is in utils and the cleaning in `test_lab`: HOME needs only the groups and the words (pure text work). The cleaning reads files, decides and writes: TEST_LAB's own work. HOME never imports `test_lab` (D-0595, D-0596). Similar spellings are TEST_LAB's only, so they live in `test_lab.cleaning` with `difflib` (standard library); `rapidfuzz` leaves with `id_reconciliation`.

Why `file_check` is extracted and not written again: HOME's Data Import already defines "this file can be the data of this table" (the format by name, one full read with HOME's own code, the repeated-id refusal of the metadata, the same check for every table that reads the file). A TEST_LAB copy would be a second rule that can disagree. The session rules stay HOME's (identical metadata, D-1020; the metadata update, S7, D-0985; the count of files per Apply). Built: `app/shared/file_check.py:132` (`check_file`), called by `app/modules/data_import_check.py:48`.

### 3.3 Import rules (PROVISIONAL; built as the boundary test, `app/tests/test_import_boundary.py`)

1. `app/testlab/**` and `libs/test_lab/**` import nothing from `app.modules`, `app.handlers`, `app.src` (they get the settings as a value).
2. `libs/test_lab/**` imports only `utils` of the repository's libraries. The named exception of `rules_runtime_environment.md` section 4 (`id_reconciliation`, `ingestion`) stays written and is not used; `transformer`, `viz_factory`, `blueprint_arch`, `connector` stay forbidden.
3. HOME's files import nothing of `test_lab` or `app.testlab`; the composition root (`server.py`) may import `app.testlab`.
4. With the flag off, neither `test_lab` nor `app.testlab` is in `sys.modules` after a start (ADR-071).

### 3.4 One way for each thing (PROVISIONAL)

| Thing | The one way | What is retired |
|---|---|---|
| decide that two values are the same written differently | `utils.value_variants` | the pattern code of `id_reconciliation` |
| propose similar spellings | `utils.value_variants` (D-1287 adds the kind to the shared function; built today in `test_lab.cleaning`, `difflib`) | `fuzzy_match_batch`, `rapidfuzz` |
| trim a cell | Polars `str.strip_chars()`, the call of HOME's strip (25 code points; Python `strip` also removes U+001C to U+001F) | Python `strip` |
| read a user's file into text cells | `test_lab.reading` (openpyxl for `.xlsx`, fastexcel for `.xls`, one cell-to-text rule) | `reformatter.py`, `extractor.py`, `pl.read_csv(n_rows=100)` in three places |
| write a TSV | the one writer of `test_lab.assistant` (UTF-8, LF, no BOM) | `write_csv` in `reformatter.py`, `aqua_synthesizer.py` |
| say whether HOME can use a file | `app.shared.file_check` | none existed |
| say which encoding a text file is in | `utils.text_encoding` | the detection in `ingestor.py` |
| check two recipes with one id | `utils.recipe_ids` | the body of `check_recipe_ids.py` (the script keeps its command line) |
| write an example-data file | `utils.example_data.example_data_text` | the scaffold's own |
| make dummy data | `test_lab.dummy` | the AquaSynthesizer class and its command line |
| start a recipe from files | BLUEPRINT (D-1163) | `scaffolder.py`, `bootstrapper.py`, two scripts |

### 3.5 The library, the class and the names (ADR-068, ADR-056, ADR-052-6; carried here because the ADR log is removed, D-1259)

- **The library is `libs/test_lab/`**, an editable package of its own (ADR-068, 2026-05-05; installed with `scripts/install_libs.sh`, `rules_toolchain.md`). It absorbed the four modules of the former `libs/generator_utils` (`aqua_synthesizer`, `bootstrapper`, `extractor`, `reconciler`); `generator_utils` is gone. Each of the four is covered in section 12: `aqua_synthesizer` is replaced by `dummy` (12.2), `bootstrapper` moves to BLUEPRINT (12.4), `extractor` retires (12.1), and the logic of `reconciler` lives in `libs/id_reconciliation`, which retires (12.3; `data_matching.md` section 8). The Shiny class `DevStudio` was renamed `TestLabStudio` (`app/modules/test_lab_studio.py`); it retires with TL9 (12.4).
- **The name.** The user space is called **Test Lab** in everything the user sees (ADR-056 decision 2). "Developer Studio" and "Dev Studio" are retired names and appear nowhere on the screen.
- **The banner.** Its heading band is the `.view-title-banner` pattern: two lines, the first bold, the second muted (ADR-056 decision 1; `rules_css_style_spec.md` section 9c). Title and subtitle of the new screen: "TEST LAB" and "Prepare files for HOME" (section 4.1, PROVISIONAL). The words of the old banner ("Test Lab: Synthetic Engine", "Generate mock datasets to verify pipeline robustness across any schema") describe the old tool and are replaced in TL9.
- **The nav pill and the right panel.** The pill "Test Lab" (ADR-052-6; the flag was `developer_mode_enabled`, now `test_lab_enabled`) exists only with the flag (section 14). The right panel of ADR-056 decision 4 ("structure deferred") was the descriptions of the five old tools (`test_lab_right_info`); since TL9b it holds the decisions of the open tool (`test_lab_decisions`, `config/ui/sidebars/testlab_standard_right.yaml`, section 16.4).

## 4. The screen

### 4.1 Layout (PROVISIONAL; the sketch is read by Eve in TL-W, except its second line, which carries the approved text 4)

```
+---------------------------------------------------------------------------------------------------+
| TEST LAB   Prepare files for HOME   [Prepare and check files] [Dummy data] [Anonymise] [Recipe ids]|
| 3 files read. Cleaned automatically: 14 spaces at the ends of cells, 1 invisible marker at the    |
| start of the file, 3 empty lines. Inside values: 2 kinds offered (ticked). 4 items to decide.     |
| Nothing is written until every item is decided.                                                    |
+---------------------+---------------------------------------------------+-------------------------+
| < LEFT (foldable)   | CENTRE                                            | RIGHT (foldable) >      |
| 1 Files             | Item 3 of 6: only capitals differ (ids)           | Your decisions (2)      |
| 2 Automatic (counts)|  S010           metadata.tsv line 157             |  1 Use S1 for all  Undo |
| 3 Inside values     |  s010           amr.csv line 153                  |  2 Keep separate   Undo |
| 4 Items (4 open)    |  [Use S010 for all] [Keep separate] [Type a value]| Check against a recipe  |
| 5 Check for HOME    |  Apply to every item of this kind (3) ...         | [Save my choices so far]|
| 6 Write             |  [Look for similar spellings]                     |                         |
+---------------------+---------------------------------------------------+-------------------------+
```

Left: the steps of the work (each opens its part in the centre). Centre: the item being decided, with its files and lines. Right: the decisions made (each with Undo), the check against a recipe, "Save my choices so far". The same three-panel frame as HOME and BLUEPRINT. The entry "Stack batches" (section 10) comes after "Prepare and check files" in the top bar.

### 4.2 The steps, and what is shown at each choice

1. **Files.** The user adds files (`.tsv`, `.txt`, `.csv`, `.xlsx`, `.xlsm`, `.xls`). For each file the screen shows a proposal the user accepts with a click or changes: the **encoding** of a text file (named by the user; a detected value is only proposed; lines with letters outside A to Z are shown in the named encoding before anything is read in full), the **separator** (tab, comma or semicolon, proposed from the first lines) or the **sheet** of a workbook, the **id column** (nothing is assumed, D-1181; with a recipe chosen in step 5 its `is_entity_id` columns are proposed by their `original_name`) or "this file has no id column" (a look-up table), and optionally which file is the **metadata** (with a recipe chosen, its `metadata_schema` is proposed). Nothing is read in full until every file has its encoding and format named.
2. **Automatic cleaning (counts, nothing to decide).** What is done by itself is listed in `data_matching.md` section 3.1. Each count opens its list (file, line, column, before and after with invisibles spelled).
3. **Characters inside values (offered ticked, D-1186, D-1192).** One panel lists each kind found, with its count and its cells, every kind ticked; one click accepts all, any kind can be unticked first; an unticked kind stays as written and its values come back as items in step 4 when they make a look-alike. The kinds are in `data_matching.md` section 3.2.
4. **Items to decide** (section 6). One item at a time, strongest first, with the counter "4 of 6 decided"; the values with invisibles spelled, each with its file and lines; the kind in plain words; what HOME would do; the buttons. Below the item: "Apply to every item of this kind (3)", with the list of what it covers.
5. **Check for HOME** (optional, section 7).
6. **Write**, enabled only when nothing is open (D-1179). The words (PROVISIONAL): "Write the corrected copies: 2 files, a change table (31 changes), an id change table (2 ids), the decision record. Your files are not changed." The names of the written files and their lengths are shown, checked with the path budget (`utils.path_length`, D-1165).

### 4.3 The words at the key moments (texts 1 to 18 approved, D-1289)

Texts 1 to 5 (encoding proposal, a named encoding that fails, Latin-1 against Windows-1252, the automatic counts, the characters inside values): **read and approved by Eve, 2026-12-12 (TL-W part 1)**. Texts 6 to 11 (only capitals, a letter stored two ways, a possible separator, a similar spelling, a repeat created by the trim, an Excel date): **read and approved by Eve, 2026-12-12 (TL-W part 2)**. The ledger line of all these approvals is D-1289 (section 21, mark 5). The byte details that stood in the first wording (the byte F8, the byte 17 of line 2, the bytes 93 and 94, the count of Windows line ends) are not in the text: they are behind a "details" link of each message. The Windows line ends are not listed for the user. Texts 12 to 18 were read and approved by Eve, 2026-12-12 (TL-W part 3, with the shortened words below; for text 14 a wording that says where the decimal comma comes from), D-1289.

| Moment | Words |
|---|---|
| 1. Encoding proposal (approved) | "amr.csv is not saved as UTF-8. Read as Windows-1252, line 2 says `Ø2;Tromsø`. Choose the encoding of this file (proposed: Windows-1252). TEST_LAB saves the copy as UTF-8; your file is not changed." |
| 2. Named encoding fails (approved) | "amr.csv cannot be read as UTF-8 (line 2). Nothing was read. Choose another encoding." |
| 3. Latin-1 named, Windows bytes present (approved) | "Line 12 reads differently in Latin-1 and in Windows-1252: in Windows-1252 it has quotation marks “ ”, in Latin-1 invisible control characters. Check which encoding the file uses." |
| 4. Automatic counts (approved) | "Cleaned automatically: 14 spaces at the ends of cells, 1 invisible marker at the start of the file, 3 empty lines. Nothing else changed." |
| 5. Inside values (approved) | "Found inside values, invisible or unusual characters you probably did not type: [x] 12 invisible spaces (9 cells): remove. [x] 3 non-breaking spaces (3 cells): make plain spaces. Untick to keep as written. [Accept the ticked fixes]" |
| 6. Only capitals differ (approved, part 2) | "Only capitals differ: `S010` (metadata.tsv, line 157) and `s010` (amr.csv, line 153). HOME treats them as two samples. [Use S010 for all] [Keep separate] [Type a value]" |
| 7. A letter stored two ways (approved, part 2) | "`Å7` in metadata.tsv (line 158) is stored as A plus a separate ring; `Å7` in amr.csv (line 154) is one letter. They look the same, but HOME sees two ids. [Use the one-letter form for all] [Keep separate]" |
| 8. A possible separator (approved, part 2) | "Possibly the same sample: `S-009` (metadata.tsv, line 155) and `S009` (amr.csv, line 152). Careful: this can also join different samples (`S1-2` and `S12`). [Use S009 for all] [Use S-009 for all] [Keep separate]" |
| 9. Similar spelling (approved, part 2) | "Similar spelling, a guess: `S011` (amr.csv, line 12, not in the metadata) and `S001` (in every file). They differ by one character and may be two different samples. [Use S001 for S011] [Not the same]" |
| 10. Repeat created by the trim (approved, part 2) | "After the end spaces were removed, `S1` appears twice in metadata.tsv (lines 153 and 154, identical rows). HOME refuses a metadata file with a repeated id. [Keep line 153 only] [Keep both]" |
| 11. Excel damage (approved, part 2) | "`2-Sep` (mlst.xlsx, line 5) looks like a name that Excel turned into a date. It cannot be recovered here. [Type the right value] [Leave as written]" |
| 12. Excel shown and stored (approved, part 3) | "Column `sample` in results.xlsx: 40 cells show `001` in Excel but hold the number 1. [Keep 001, as shown] [Keep the number 1]" |
| 13. .xls whole numbers (D-1195) (approved, part 3) | "Column `sample` in results.xls holds whole numbers. An old .xls file does not say how Excel showed them, so if Excel showed `001`, the zeros are lost. [Keep the number 1] [I will save it as .xlsx and add it again]" |
| 14. Decimal comma (approved, part 3) | "Column `mic` in amr.csv: 112 values use a comma as the decimal mark (`0,5`), as a computer with Norwegian settings writes them. HOME reads only a dot, on any computer. [Change to 0.5] [Leave as written]" |
| 15. Write refused (approved, part 3) | "Nothing written yet: items 4 and 6 are still open. Decide them, or save your choices so far." |
| 16. Reuse (approved, part 3) | "You added a decision record from 2026-12-08 for 3 files. Two files are unchanged; amr.csv has changed. Reuse its 14 choices? They apply only to the exact values they name. 2 new items will be asked. [Reuse] [Start fresh]" |
| 17. HOME check (approved, part 3) | "Checked with HOME's own reading: meta.tsv works as the metadata table (155 rows). amr.csv would be refused for ResFinder: <HOME's message>." (HOME shows the table's displayed name, not its id.) |
| 18. Written (approved, part 3) | "Written: meta.tsv and amr.tsv, plus the record of what changed (changes.tsv, id_changes.tsv, decisions.yaml). Your original files are not changed. Upload the copies in HOME (Data Import), or start a recipe from them in BLUEPRINT." |

Jargon kept out: "group", "kind" and "level" appear only as "these values", "only capitals differ", "possibly the same sample"; NFC and NFD are shown as "one letter" and "A plus a separate ring". The built decision choices per kind (the buttons of the table above) are `CHOICES` in `assistant.py:79-89`; TL-W reads the words, not the choices.

## 5. Reading files: formats, encoding and names (DECIDED D-1162, D-1164, D-1189; names: D-1279, D-1283, D-1285, D-1286)

The rules of the formats, the one detector `utils.text_encoding`, the strict decode, Mac Roman, the symbols through each conversion and the cell rule for Excel are in `data_matching.md` section 6; they are not written again here. This section holds what `reading` does with them (file and line) and the rules on names.

- **Text files.** `.tsv`, `.txt` and `.csv` are read with a separator the user names: tab, comma or semicolon (`libs/test_lab/src/test_lab/reading.py:60`, `SEPARATORS`). A CSV file is therefore read, with a comma or a semicolon; the output is always tab-separated. A quote opens a quoted cell as HOME's reader reads it (`reading.py:308`, `csv.reader(..., quotechar='"')`). HOME itself reads a file by the format of its table and refuses another format with a plain line (`app/shared/file_check.py:66`, `_format_refusal`).
- **Excel.** `.xlsx` and `.xlsm` are read by `read_workbook` (`reading.py:556`): one sheet chosen for each table, an empty sheet said and stopping nothing (the earlier reformatter stopped the whole workbook on one empty sheet: finding F7, which also wrote `1` as `1.0`, `001` as `1` and an 18-digit number wrongly; that conversion is a bug and is replaced). `.xls` is read per sheet with fastexcel (`libs/test_lab/pyproject.toml:14`) and converted, not refused (DECIDED D-1189 (d)); an `.xls` cannot give the display format of a cell, so each column of whole numbers that the recipe or the user marks as an id column is an item to answer before the copy is written ("write as stored" or "save it as .xlsx and add it again", D-1195; built as the item `XlsWholeNumbers` of `reading.py`, choice at `assistant.py:87`). An `.xls` that cannot be opened is refused with its reason. Parquet is not an input of the conversion (HOME reads Parquet as it is, D-0602).
- **The encoding.** The user names it for each text file; the proposal comes from `utils.text_encoding`, the detector HOME uses (built, TL3), and is never applied without the user's naming (DECIDED D-1164). Every output is UTF-8.
- **Line numbers.** Each row keeps the line of the file where it starts (a quoted line break makes a row span two lines); for Excel the line is the sheet row. These numbers are the ones every message, `changes.tsv` and `id_changes.tsv` use.
- **Names (DECIDED D-1279 as refined by D-1286; D-1283, D-1285).** Letters such as `æ`, `ø`, `å` are allowed everywhere (D-1279). For an id (recipe, table, plot and group id, which become file and folder names) the allowed characters are the portable set: Latin letters with accents (æ, ø, å, ä, ö, ü, é and the like), digits, `_` and `-` (D-1286); ids that differ only by capitals count as the same id; Windows reserved names and the characters forbidden on any system are refused; ids are compared after NFC and kept as written; the length of a name is checked against the Windows limit and the Linux limit of 255 bytes. Visible names, titles and data stay free for any language. Inside the app there is one encoding, UTF-8, in every file read and written; TEST_LAB is the only place that converts other encodings; HOME refuses a file that is not UTF-8 and points to TEST_LAB (D-1283, D-1190); the names the app makes use one Unicode form, NFC (D-1283); exported tables carry no byte-order mark (D-1285). For TEST_LAB this means: the file names it writes (`<book>_<sheet>.tsv`, for example a sheet `prøver`) are made in NFC and their length is checked with the path budget (`utils.path_length`, D-1165); whether a sheet name outside the portable set is kept in the file name is not named by D-1286 (it names ids): PROVISIONAL reading, it is kept, since it is a visible name. Not built: the writer makes the name from the name read plus `.tsv` (`assistant.py:991`, `:1038`) with no NFC step and no length check; the work is the task NORDIC-NAMES-END-TO-END (D-1279, D-1283 to D-1286).

## 6. The set check and the cleaning assistant (DECIDED D-1160, D-1161, D-1175 to D-1181, D-1186, D-1187, D-1189, D-1192, D-1193)

What is automatic, the kinds of look-alikes, the characters inside a value, the similar spellings and the id column are in `data_matching.md` sections 2, 3, 4 and 5. This section holds how the tool behaves.

### 6.1 Items and groups

A **group** is two or more distinct values that become equal when a named kind of difference is ignored; a **finding of one** is a single value with a problem (a value in the other Unicode form, Excel damage, a line break in a cell). Both are items. Groups never merge anything by themselves. Which values are compared: the id columns of all files form one set (a group may span the metadata and a data table, each member with its files and lines); every other column is grouped within its own column of its own file, so a choice for `NO` in `country` never reaches `NO` in another column.

- **Suggestions** (D-1160: accepted by a click): the cleaned forms of the members, ordered: the form found in the metadata when a metadata file is named, then the most frequent, then by sort order. Never a value holding an invisible character. Nothing is preselected; "Keep separate" and "Type a value" are always offered.
- **Bulk (PROVISIONAL):** "Apply to every item of this kind", shown with the list it covers and recorded as one decision that names the items. Not offered for similar spellings.
- **Order of the items:** strong, medium, weak, then findings of one, then per-column items, then similar spellings.
- **Re-check after decisions:** the copy that would be written is checked again before Write: a repeat created by the trim, by a fix of the inside-value kinds or by a "use" decision (`S1` and `S1␠` become `S1` twice) becomes a new item.

### 6.2 Decisions

| Decision | Effect on the copy |
|---|---|
| Use `<value>` for all | every member, in every file and line where it occurs in an id column (or in its own column for a field group), becomes `<value>` |
| Keep separate / Not the same | nothing changes; the item is decided |
| Type a value (per member) | that member becomes the typed value |
| Use the one-letter form / a space for the line break | the member becomes its cleaned form |
| Accept the ticked fixes | every cell holding a ticked kind changes; an unticked kind is recorded as "kept as written" |
| Keep line N only (repeated metadata id) | the other rows of that id are removed (each in the change table as a removed row) |
| Per column: decimal comma, shown or stored, text decoded twice, `.xls` whole numbers | every concerned cell of that column changes, or none |
| Leave as written | nothing changes; decided |

Each decision is an entry of the decision log: what was decided, the exact member values (escaped), the files and lines, the time. An Undo adds an entry "reverted" and reopens the item. The copy depends only on the final decisions, the inputs and the versions of the rules.

### 6.3 When the copy is written (DECIDED D-1179, D-1189 (e))

Only when every item is decided, items of fields included. "Keep separate", "Not the same" and "Leave as written" count as decisions. Until then Write says what is open.

### 6.4 What is written (DECIDED D-1179 for the id change table and the record; the form PROVISIONAL)

One folder, downloaded as one zip.

| File | Content |
|---|---|
| `<name>.tsv` for each input table (a sheet: `<book>_<sheet>.tsv`) | the corrected copy: UTF-8, LF, no byte-order mark, tab-separated, a quote only around a cell holding a tab, a quote or a line break |
| `changes.tsv` | every changed cell and every removed row: file, line in the file, line in the copy, column, before, after, both with invisibles spelled, the rule, automatic or the user's, the decision number (columns: `change_tables.py:20`, `CHANGE_COLUMNS`) |
| `id_changes.tsv` | one row for each changed id and file: file, column, `id_before`, `id_after`, both spelled, lines; a join on `id_after` gives back `id_before` (D-1179; columns: `change_tables.py:21`, `ID_CHANGE_COLUMNS`) |
| `decisions.yaml` | the decision record: first line `# NOT a data analysis recipe. Decisions of the TEST_LAB set check; read by TEST_LAB only.`; the tool version, the version of the rules of `value_variants`, the Unicode version; each input (name, SHA-256, encoding named, separator or sheet, id column, role); the automatic counts; the kinds accepted and unticked; the decision log |
| `report.txt` | the report as the screen showed it |
| `<recipe id>.data.yaml` | only when the user asks (D-1189 (f)), section 13 |

The change table and the copy come from one pass; the id change table is derived from `changes.tsv`. Built: `assistant.py:979` (`write`), the file names `RECORD_FILES` at `assistant.py:72`. A test applies `changes.tsv` to the decoded originals with an independent applier (`libs/test_lab/tests/independent_applier.py`) and must obtain the copy byte for byte.

### 6.5 Revert and replay (DECIDED D-1180, D-1220)

- Before writing, every decision has Undo; the fixes of the inside-value kinds too, for each kind (`assistant.py:650`, `undo`).
- After writing, the user starts again with the same files and the record, changes one decision and writes a new copy; the new record names the copy it replaces (its SHA-256).
- Reuse is asked, never automatic: each input is matched by SHA-256; for a file that is the same its decisions apply; for a changed file a decision applies only when every value it names is still there and the group has no new member; the others are asked again, showing the earlier choice (built: `assistant.py:1151`, `reuse_plan`; `:1209`, `reuse`).
- One run is expected: the open count is always visible; "Save my choices so far" downloads the record without a copy, so an interrupted run can continue later.
- The same files, the same choices and the same bytes also hold with the files in another order. A change of the version of the rules or of the Unicode version is recorded and said.

### 6.6 Headers, decimal commas, repeats, Excel (DECIDED D-1189 (a))

- **Headers.** HOME matches headers exactly. Every header the trim or an inside-value fix would change is shown at the trim step, header by header, with "keep as in the file"; two headers equal after the trim are an item (type a new name). When a recipe is chosen and its `original_name` holds the untrimmed header, the conflict is an item. A header is never changed in case or spelling.
- **A decimal-comma conversion changes values:** an item for each column, never automatic. When it is offered (the rule `digits,digits`; `1.024` is listed and never converted) is in `data_matching.md` section 3.5.
- **Repeats in data tables** are information (a long table has several rows for an id); identical whole rows are listed with their lines (design 5.7). In the metadata they are items, since HOME refuses them (D-0775).

### 6.7 Similar spellings (DECIDED D-1187: kept; D-1193: always listed; the form PROVISIONAL)

How the tool behaves: each pair shows its ratio as "a guess", is always listed with the other items and must be answered ("use" or "not the same") before the copies are written. It is never preselected, never in bulk and never applied without a click. A pair decided "not the same" is recorded and not offered again in a replay with the same files. If it works well, a move to "only on request" is possible later (D-1193). What is compared, the measure and the threshold 0.75 (`cleaning.py:88`, `SIMILAR_THRESHOLD`) are in `data_matching.md` section 3.4. D-1287 adds the similar-spelling kind (only for an id with no match in another table) to the shared function `utils.value_variants`, so that HOME and TEST_LAB find the same pairs; not built, today the measure is in `cleaning.py`.

### 6.8 The scope of one run (ADR-084 section 5, kept; DECIDED D-1147, D-1160, D-1163, D-1181)

TEST_LAB names one id column for each file (nothing is assumed, D-1181). Out of its scope, and BLUEPRINT's: composite join keys (`on: [col1, col2]`), the design of a join between the files (its kind: inner, left or outer) and the wrangling after a join (the Join Designer, ADR-082 Q5; D-1163: one scaffolder, with its join-key question, in BLUEPRINT). The set check compares all the files at once on their one id column each; the earlier rule "n-way matching runs pairwise in TEST_LAB and is combined in BLUEPRINT" is replaced by it (D-1147, D-1160). A file with two id columns (the pair table) is deferred (D-0702, D-1063; D-1169: an isolate table so that the pair table joins on `isolate1` and `isolate2`). Support for a composite key in the set check or on the screen is not added here: it goes in as an enhancement request. The same statement is in `data_matching.md` section 8, row "Scope of one run".

## 7. "Usable in HOME": HOME's own checks, no second rule (DECIDED D-1162)

The check of one file as the data of a table is HOME's own, shared (`data_matching.md` section 7; `app/shared/file_check.py:132`). In TEST_LAB it runs as the optional step 5:

- **Which recipe:** one of the recipes this app offers (handed to `app/testlab` by `server.py` in `TestLabSettings`; each passed HOME's gate at start). TEST_LAB reads it with `utils.recipe_loader` and never touches HOME's sessions or folders. A recipe being written is checked in BLUEPRINT, not here (PROVISIONAL).
- **Which file for which table:** the user assigns each copy to one or more tables, never by name (nothing is assigned silently); the tables whose `original_name` headers all appear in a file are offered first, as information.
- **What runs:** `check_file` for each file and each table it is assigned to; over the set, the id report HOME will give, with the look-alike lines (HOME's warning, TL2, built); HOME's words for each table ("HOME reads meta.tsv for metadata_schema: yes, 155 rows", or HOME's own refusal).
- **Not checked, and said on screen:** the rules that depend on a HOME session (a metadata update must keep the session's ids, D-0985; an identical metadata upload, D-1020).
- **HOME's warning and TEST_LAB (DECIDED D-1287; replaces in part D-1178, which warned only on capitals and invisible look-alikes).** HOME warns about every kind of look-alike or ambiguous id that the shared check finds and sends the user to TEST_LAB for the fix, so that the treatment is correct; HOME never changes an id (D-0996). The check is one function, `utils.value_variants` in `libs/utils`, used by HOME and by TEST_LAB, so that both find the same things. HOME shows one line for each kind (D-1205), grouped by strength: sure (invisible characters, a letter stored two ways, only capitals differ); likely (different dashes, different separators); possible, check (a separator missing, leading zeros, a prefix or a suffix); similar spelling, only for an id with no match in another table; a value that Excel turned into a date (possible, check). Each line ends with a pointer to TEST_LAB, shown only where the deployment offers TEST_LAB (D-1190; otherwise "Correct them at the source"; `data_matching.md` section 2.1). The similar-spelling kind and the Excel-date check are added to the shared function. The kinds and their rules: `data_matching.md` sections 2 and 3; the warning on HOME's screen: `spaces/HOME.md` (the id warning). Built (TL2, 2026-12-12): `HOME_KINDS` is every kind of the shared check (`libs/utils/src/utils/value_variants.py`); the similar-spelling kind (`similar_pairs`) and the Excel-date kind (`excel_date_groups`) are in it, and TEST_LAB's `test_lab.cleaning._similar` calls `similar_pairs`, so both find the same things; `id_completion.py` uses it; `data_matching.md` (section 2.1) and `spaces/HOME.md` (the id warning) carry the same account; the task is ID-LOOKALIKE-WARN-1 (`.claude/tasks/tasks.md:139`).
- **One rule by construction:** HOME's check calls the shared function; a differential test runs both routes on the same fixtures and requires the same verdict and words. HOME still checks again at upload (D-1162).
- The check runs on the copies as they would be written (before Write, so a problem can still be decided), and on request on the original files.

## 8. Dummy data (DECIDED D-1159, D-1162, D-1181, D-1187 for the points that name them; the rest is the design's, PROVISIONAL; BUILT IN PART 2026-12-16: the core and the command, see the first bullet; the rest not built, slice TL7)

- **Built now (DUMMY-DATA-SHARED-IDS, 2026-12-16; D-1352 to D-1355, question 230 route a2: the command first, then the current screen; PROVISIONAL readings marked).** `libs/test_lab/src/test_lab/dummy.py` (pure, `random.Random(seed)`, tests `libs/test_lab/tests/test_dummy.py`), the command `python -m test_lab.dummy` (`--help`), and the older Synthetic Data panel of `app/handlers/test_lab_handlers.py` (a new block above the older tool, which stays until TL10; browser test `app/tests/test_dummy_screen_browser.py`). It does: any number of files in one run; the id column chosen per file, optional, not guessed; one real id, one fake id (prefix and zero-padded digits, `ID0001`) in every file, repeats kept, no new repeats; MORE LINES than the input (fix 2026-12-16, Eve's decisions): ids that were unique stay unique (the extra lines get new fake ids of the same form, no real id behind them, the same in every file, written in the kept id map as rows with an empty real id so `--ids-from` skips them; the record names their count, first and last), a file with repeated ids gets `ceil(added lines * distinct ids / lines with an id)` new ids repeated about as in the file (counts drawn from the file's own counts, total set to the added lines), and every file with one line per id is extended automatically for the new ids (the plan, `--dry-run` and the screen, names the files); fewer ids than the files hold, or a file asked for fewer lines than it has (fix 2026-12-20, D-1159): ONE subset of ids is picked once per run with the seed (`--ids N`, argument `n_ids`; without it as many ids as fit the smallest file asked for fewer lines) and every file draws only from it, so every file holds the same ids; an id that a real file does not have stays absent from its dummy file and the plan says so; a file whose lines cannot hold every id of the subset once, with its lines that have an empty id (they take places), is refused in one line (fewer ids or more lines), no id is dropped silently (she keeps this refusal, D-1672: the app invents no extra ids); under a subset a file whose ids are each on one line gets one line for each id of the subset it has plus its lines with an empty id, so no new repeat is made (D-1353), and a number of lines asked for it that does not fit is refused in one line with the numbers and the way out, while a file that really repeats ids keeps its lines and the kind of repeats it had; the plan says per file how many lines it gets and why when this differs from the real file (without the seed the plan gives an upper bound for a file whose ids are not all in the other files); the refusal for fewer ids and more lines in one run names `--ids` when the number of ids was asked by it and gives a way out that works (all the ids, or no file for more lines than it has); the ORDER in which the files are given changes the bytes (the numbering of the fake ids and the pick of the subset follow it): same files, same order, same seed give the same bytes (also said in `--help`); the record holds `ids_asked` and `ids_used`; with more lines than ids and an id subset smaller than all ids the run is refused (PROVISIONAL); every other column picked with repetition from its DISTINCT values, each at least once (an empty cell is one of them, PROVISIONAL), a warning naming the column when fewer lines are made than there are distinct values; a column set to "invented" (whole numbers, decimals and ISO dates between the real minimum and maximum, otherwise `<header>_001`; the share of empty cells kept, PROVISIONAL); linked groups of columns picked from the real combinations (at least two columns; a column has one role; three group slots on the screen, PROVISIONAL); the plan listing every column, the columns that hold REAL values and the warnings, printed or shown before anything is written (`--dry-run` only lists); the line count of each input kept, or `--lines FILE N` (the screen: "Lines to make"); a record `dummy_data.yaml` (seed, files with the SHA-256 of input and output, choices, columns, warnings, no real value; first line `# NOT a data analysis recipe. ...`); the id map `dummy_id_map.tsv` (real id, fake id; it holds REAL ids, so it is a file of its own, written only when asked, PROVISIONAL), which a later run reads (`--ids-from`, D-1355) so a new file gets the same fake ids; same input and seed, same bytes (also the zip). NOT built (of this section): the entry from a recipe or a header line, the deliberate errors and `errors.tsv`, `<recipe id>.data.yaml`, `dummy_data.yaml` as an input that makes the same data again, the cross-check with the set check, the screen of TL9 (the screen has no field for the number of ids yet; it passes the lines per file, and fewer lines make the subset automatically), encodings other than UTF-8 on the screen (the command names the encoding with `--encoding`).

- **From what (three entries, one generator):** (a) a recipe of this app: its tables, `input_fields` (headers from `original_name`, declared types, Enum categories, date `format`), `is_entity_id`, the metadata table, `null_values`; (b) the user's files: their columns, with types suggested by `utils.field_suggest` and confirmed by the user; (c) a header line (column names only). A recipe still being written in BLUEPRINT is not offered (PROVISIONAL).
- **No column role from a name (D-1181; D-1187 keeps the function; the form PROVISIONAL).** The old code makes a name in `_PK_EXACT` (`id`, `pk`, `key`, `accession`, `barcode`, `sample`) or ending in `_id`, `_pk`, `_key`, `_code`, `_num`, `_no`, or starting with `id_`, the key (`aqua_synthesizer.py:18-29`: `_PK_SUFFIXES`, `_PK_EXACT`, `_is_pk_name`) and every other column `value_A`/`value_B`/`value_C`. In the new form every column of a header line starts as text with invented values; the user picks the id column (or "no id column") and may set the type of any column. The screen may show, as information only, "names that often hold ids", never preselected.
- **The user chooses:** the number of ids (for example 50 or 100, D-1159); the pool they are picked from (the same subset in every file, D-1159; that the pool equals the number or is larger, with a random pick, is the design's reading, PROVISIONAL); the rows for each id of each data table (a range); the rows of a table without ids; the form of the ids (a prefix and digits; always text, D-0225); the seed (PROVISIONAL, the design's rule for reproducibility in the spirit of ADR-090; no ledger line names a seed): asked, a random proposal shown, saved in `dummy_data.yaml`; the values: with a file given, picked from the file's own values by default (D-1352, 2026-12-16; this replaces the old default "invented from the declared type"); a single column can be set to "invented"; before generating, a list names the columns that will hold real values. Each column is picked on its own; the id column is chosen by the user and is optional, and the same synthetic ids serve the dummy metadata so the files can be joined; picking whole real lines is refused (D-1353, 2026-12-16). Columns that belong together (from the same real line) are a later option, not a precondition. The values picked from a real file are the user's own values: the words on the screen say so.
- **Deliberate errors** (off by default; ids differ between files only when asked, D-1159; the list of kinds is the design's, PROVISIONAL), each chosen per file and column with a count: capitals variant of an id, separator variant, end space, zero-width space, the other Unicode form, leading zeros lost, an id missing from one file, an id only in one file, a repeated id in the metadata, a short row, a decimal comma, `2023.0` in a whole-number column, a name turned into a date, a missing-value word variant, the file in Windows-1252 or UTF-16, Windows line ends, a byte-order mark.
- **Written:** `data/<table>.tsv` (UTF-8, LF, the recipe's headers, or the encoding of an encoding error); `<recipe id>.data.yaml` with paths `data/<table>.tsv`, always for dummy data (D-1189 (f); paths from the recipe's folder, D-1148, D-1156); `dummy_data.yaml`, the record (seed, choices, recipe SHA-256, tool version; first line `# NOT a data analysis recipe. ...`); `errors.tsv`, the answer key (file, line, column, kind, value written) when errors were asked. The random numbers come from a generator made from the seed (`random.Random(seed)`, PROVISIONAL), never the global state. Given back, `dummy_data.yaml` makes the same data again: this replaces the named scenarios kept in `libs/test_lab/scenarios/` (section 12.2).
- **Checked by HOME's own functions:** with no error the same seed gives the same bytes and HOME's id report says the files hold the same ids; with one planted capitals error it says they differ and names the id. TL7's tests add that every planted id error is found by TEST_LAB's own set check.
- **What the old tool did and the new one does not (reasons of the review of 2026-11-18, replaced by this design):** it resampled the ids so the files did not share them; set the seed of the whole process (`aqua_synthesizer.py:86-87`); did not list the planted errors; guessed types from 100 rows; read a comma file as tab; and ignored the duplicate-id option without a recognised key.

## 9. Anonymise (DECIDED D-1175, D-1187: kept; bug fixes D-1147; D-1194, D-1202, D-1212; built as a library, slice TL8)

- It runs on the prepared copies of a set, with one mapping for all files, so joins keep working after anonymising. Several files: the mapping keeps the personal columns of every file, joined on the id; the user chooses which columns are anonymised in which file; the originals are never changed and the anonymised files are saved separately (D-1202; built: `anonymiser.py:251`, `anonymise_batch`). Two files with different personal values for one id are refused before anything is written, naming the id, the column, the values and the files (D-1212; built: `PersonalValueConflict`, `anonymiser.py:93`). Later the user picks the value for each id on the TEST_LAB screen (D-1212; task TL-ANON-CONFLICT-PICK, waits for the screen).
- The screen and the files say **pseudonymisation**, never "anonymous": "The codes replace the ids; whoever has the mapping file can put the real ids back. The other columns are not changed: dates, places or rare values can still identify a sample." (built: `PSEUDONYMISATION_WORDS`, `anonymiser.py:64`).
- Codes are given in the sorted order of the distinct ids, so the order of the rows does not change them (built: `anonymiser.py:486`). A missing id is refused with its file and line (`MissingId`, `anonymiser.py:77`). `S1` and `S1␠` get one code, since the copies are trimmed (D-1176).
- **Hash mode, safe form (DECIDED D-1194):** the code is a keyed hash (HMAC-SHA-256) of the id with a secret made at random for the run (`secrets.token_hex`) and written only in the mapping file; the same codes come again only when the user gives that mapping file back. Codes use 12 hex characters and two ids with the same code stop the run with both named (built: `anonymiser.py:115-117`, `_HASH_LEN` at `:70`, `CodeCollision` at `:85`).
- **Custom format:** a format holding `{original}` is refused ("This format writes the real id into the code", built: `check_custom_format`, `anonymiser.py:121`); `{i}` stays.
- The mapping file is a separate download with the words "This file links the codes back to the real ids. Keep it apart from the data you share." Anonymisation is done before the data enters the app (D-0632); the access control of the earlier design (`mapping_access_level`) is not built and not decided (section 18).
- **Putting the real ids back (DECIDED D-1187 keeps the function; the form PROVISIONAL; built as `restore_ids`, `anonymiser.py:343`):** a file tool: the user gives anonymised files and the mapping file; TEST_LAB writes copies with the real ids, a change table and an id change table; a code not in the mapping is an item. It writes no recipe step: the old `build_deanon_steps` wrote a step with the retired action name `join`, and recipe text is written by one writer only (D-1135) in BLUEPRINT.
- **Written beside the anonymised files (built):** the personal columns the user names are removed from the anonymised files and kept, joined on the id, in the mapping file; `anonymisation_config.yaml` is an audit record of the run (date, id column, personal columns, pattern, files, the mapping file name, the words of pseudonymisation) that is NOT a recipe and holds no secret (`anonymiser.py:590`, `_write_config`). Running the set check first, so that the ids match across the files, is recommended: the same original id gets the same code in every file only when it is written the same way.

## 10. Stack batches: combine the results of several batch runs (DECIDED D-1211, D-1213 to D-1221, D-1223, D-1224, D-1227 to D-1248, D-1253, D-1254)

Moved here from section 17 of the study `.claude/design/studies/testlab_2026-12/round4/design.md` on 2026-12-12 (D-1255: a settled design lives in the live design files). Order E (D-1254) replaces the earlier order (clean each batch, then stack). D-1254 replaces D-1247 in part (cleaning before stacking) and D-1216 in part. Tags: DECIDED (D-number); PROPOSAL = the coordinator's proposal on a point no decision covers, read by Eve in slice TB-W; nothing is built on a PROPOSAL as if decided.

**Decided 2026-12-19 (Eve's words of "Stack batches", TB-W; D-1549 to D-1551):** (1) the user selects the files of a batch by a name pattern (for example `*_summary.tsv`) and can add other tables (for example `*_cgMLST.tsv`); not every file of a folder is taken. Replaces D-1230 in part: an output type is defined by a name pattern, not by the exact file name. (2) The message on a missing column names the batch (the folder) that lacks it. (3) Sentences 3 to 6 of the words are accepted; sentence 6 follows the order of work above. TB-W is answered.

**Decided 2026-12-19 (D-1554, D-1555; refine D-1549):** (a) when a pattern matches two or more files in one batch, the user picks ONE file for that batch; the screen names the files with their number of rows; nothing is stacked before the pick; the log holds the file taken and the file(s) left out; stacking both is not offered. (b) The files of a batch lie directly in the batch folder; subfolders are not searched.

**PROVISIONAL (shown to Eve 2026-12-19, no objection raised; NOT her decisions):** the beginning of the name that differs per batch is taken by the pattern; only `*` (any characters, never a `/`) and `?` (one character); capitals count on every system; an exact name still works; a click on a file name proposes a pattern, which is editable, and the screen shows the files it takes before anything happens; a file taken by two patterns is refused; the files no pattern took are listed; a batch with no matching file needs the user's tick (D-1218); the name of the combined table is prefilled (`summary`), editable, and refused when taken; the log holds the pattern, the exact file per batch, its size, its SHA-256, the files left out and the files not matched. Words of the screen (PROVISIONAL):
- Before the pattern: the names found per batch are listed; a click on a name proposes the shared tail (for example `*_summary.tsv`), editable. Words: "Click a file name to propose a pattern. `*` stands for any characters, for example the batch prefix. Edit the pattern if you wish."
- The grid: rows are batches, columns are patterns; a cell shows the file name, or "no file" or "2 files" in red; nothing goes on while a cell is red.
- No file: "No file in batch B2 matches `*_cgMLST.tsv`. [ ] Go on without it; the combined table will have no rows from B2."
- Two files: "In batch B2, 2 files match `*_summary.tsv`: A_summary.tsv (812 rows) and A_summary_old.tsv (790 rows). Choose one, or narrow the pattern. Nothing is chosen for you and nothing is stacked until you do."
- Files not taken: a collapsed list, "37 files were not taken by any pattern", with their names.
- The name of the combined table: prefilled from the pattern (`summary`), editable, refused when already taken.
- A missing column (decided, D-1550): "Batch B3 lacks the column `coverage`. Nothing was filled in. Nothing was written."

**Design for TB1b (PROVISIONAL, the coordinator's design; so that TB1b is built without guessing):**
- One pattern per output type; the same pattern is applied to every batch.
- The pick reaches the headless code as data: `stack` and `propose_types` take `picks`, a mapping (batch, type) to the file name. Two or more matches without a pick are refused, naming the batch, the pattern, every file and its number of rows; a pick of a file that does not match is refused; a pick where only one file matches is refused as not needed.
- Test: `*_summary.tsv` matches both `B2_summary.tsv` and `old_B2_summary.tsv` (the two-match case); without a pick it is refused; with a pick one is stacked and the log names the other as left out; no pick is needed when only one file matches; the log rebuilds the same combined file (same hash); two patterns on one file are refused; capitals count; an exact name still works.
- Log: for each type the pattern; for each batch one line with the file taken, its size in bytes and its SHA-256; then the files left out; then the files no pattern took.

**Built, TB1b (2026-12-19, branch `task/batch-name-pattern`, headless; the screen is TB3):** `test_lab.batches` takes `types` as a mapping (name of the combined file -> pattern) or a plain list of exact names, `picks` as a mapping (batch, type) -> file name, and `Batch.from_folder` lists the files directly in the batch folder in name order. As in the design above: one pattern per type; two or more matches without a pick are refused naming batch, pattern and every file with its rows; a pick of a file that does not match, a pick where one file matches, and a pick for an unknown batch or type are refused; a file found by two patterns is refused; a batch with no match needs the tick; the log (step A, `batch_stack_log.txt`) holds the pattern, per batch the file taken with size and SHA-256, the files left out and the files no pattern took, plus `@` lines that `read_stack_record` reads. PROVISIONAL choices of the build, none covered by a decision: hidden files (a name that starts with a dot) and subfolders are never taken and are listed as not taken; `[` and `]` are letters (no character classes); a path separator, a tab, a line break or an empty pattern is refused; a wildcard in a plain list of names is refused because the name of the combined file is the caller's (the design leaves the type name open, D-1549); the name of a combined file is the whole file name the caller gives; an Excel file in the batch is refused even when no pattern takes it (as in TB1); two types with the same pattern are refused as a file taken by two patterns. **Review fixes of TB1b (2026-12-19; the first three points PROVISIONAL, no decision covers them):** (1) the size and SHA-256 written in the log for a file taken are those of the bytes that were parsed (the file is read once; a file that changes after it was read does not change the log). (2) A symbolic link that matches a pattern is TAKEN like a file, because Nextflow delivers its results as links; it is marked "symbolic link" in the grid (`Cell.linked`) and in the log (`FileRef.link`, the `link` field of the `@taken` and `@left_out` lines); the bytes and the SHA-256 are those of the file it points to, and no path of the machine and no target is written in the log. A broken link that matches a pattern is refused with a line that names the file; a link no pattern takes is listed ("no pattern, symbolic link"; a broken one: "broken symbolic link, not taken"). A link to a folder is a folder (not searched). A hidden name (a dot first) is hidden before anything else: a broken link with a hidden name is listed as a hidden file and does not stop the run. The user is not asked whether a link may be followed: it is shown, so that the user sees where the files are links. (3) File names that look alike (a decomposed letter next to a one-letter one, a space at an end, an invisible character) are written out with `reading.spell` in the pick message, in the problems and in the log, so that the user can tell them apart and pick. NOT built: the screen (TB3), the grid, the proposal of a pattern by a click on a name, step B.

**Slices:** TB1b (headless change of `libs/test_lab/src/test_lab/batches.py` from exact names to patterns, BUILT, see above) `[sonnet/high]`; TB3 (the screen) waits for TB1b and TL9.

**The rule (D-1227): the tool stays simple.** It concatenates the files of the batches, adds a column that names the batch, and lets the user choose among the repeated ids. The tool does no cleaning and changes no id (D-1247, the part D-1254 keeps). Facts behind order E (study `tmpAI/study/batch_order/report.md`, one synthetic data set, 3 batches, 11 reruns; not real data): looking at all batches together decides the result; exact detection on each batch alone resolved only 5 to 6 of 11 reruns, order E 10 of 11.

### Order of work (D-1254, D-1224)

1. **Convert** Excel files to tab-separated text (TEST_LAB's conversion).
2. **Stack** (this tool, step A): concatenate the files of each output type, add the `batch` column, check columns, order and kinds. Nothing is cleaned and no id is repaired.
3. **After stacking, the user runs TEST_LAB's file check and the cleaning tool on the combined files** (D-1228, D-1254); the stacking tool does no cleaning itself. The user answers the items of the cleaning tool (look-alike groups, invisible characters); every id gets one written form in all batches. The column `batch` is not an id column: the cleaning tool copies it unchanged, so each row keeps its batch. The combined files have unique names (`amr.tsv`, `virulence.tsv`), so no renaming is needed.
4. **Choose the repeated ids** (this tool, step B) on the cleaned combined files: the user chooses, for each repeated id, the one batch that is kept.
5. **Write** the files and the log.

The order of work is written in the documentation and in the help text of TEST_LAB (D-1224). The file check and the cleaning tool run on the combined files (D-1228, D-1254); that is step 3. PROPOSAL, not decided: whether step B requires that this check was done before the ids are chosen (today it only reads the cleaned files it is given). `data_matching.md` section 3 (batch stacking row) carries the same wording.

### Inputs, step A

- **How the files are given (D-1223).** One folder per batch; the user selects all its files in the browser's file dialog. PROPOSAL (no decision covers the form): one `ui.input_file(multiple=True)` box per batch; Shiny has no folder input and no zip input. Excel files are refused: "Excel files are not read here. Convert them to tab-separated text first. Nothing was changed." Reading and encoding: the reading rules of TEST_LAB (strict read, one detector of the encoding).
- **The batch name (D-1229).** From the name of the batch's folder, at most 40 characters. PROPOSAL: unique, no tab or line break. The browser does not give the folder name; where the app cannot read it, the name box is pre-filled from what the file names of the batch share and the user corrects it (TO CONFIRM with Eve, as written in the ledger line).
- **Output types (D-1230 in part, D-1549, D-1223).** A type is defined by a name pattern (`*`, `?`), not by the exact file name: the user picks the pattern once per output type, the same for every batch (PROVISIONAL defaults in section 10); the part of the name that differs per batch is taken by the pattern. A pattern that matches two files in one batch needs a pick (D-1554). The tool proposes the type of each file and the user confirms it in a grid (PROPOSAL: row per batch, column per type; the grid is not decided). A file that matches no type is listed as "not used".
- **A batch without a file for a type (D-1218).** Allowed with the user's tick and a warning; PROPOSAL: an empty cell without the tick stops the run.
- **The id column (D-1231).** The user chooses the common id column (same name in every batch). No look-up tables here: files without an id column are named "not processed automatically" and are not stacked (to `current_limits.md`).
- **Metadata (D-1219, D-1236).** A metadata file per batch may be stacked as an option; the tool does not check it as HOME does. The user's own metadata is checked on its own (a guideline in the documentation).

### Step A: the stack and what stops it

Nothing is written when any of these fails; every problem is listed at once, with file and line:

1. **Same columns (D-1233)** and 2. **same order (D-1234)**: a difference gives the information and stops; nothing is filled.
3. **Same kind of values in a column (D-1217, D-1235)**: recognised automatically; a column of another kind in one batch stops, naming the batches and an example; nothing is converted.
4. **Empty rows (D-1237)**: removed with a warning; empty rows at the end of a file without one.
5. **The batch column (D-1216, replaced in part by D-1254):** step A adds it, named `batch`, on by default; if an input file already has a column of that name, step A stops. PROPOSAL (no decision covers it): step B requires the `batch` column in the files it receives (they come from step A through the cleaning tool).
6. **Output format (D-1235):** tab-separated text, no column types, the format of the input files; nothing is reformatted by step A (trimming of cell ends is done by the cleaning tool and recorded there).

A header name twice, a row of another width or an empty file is refused with file and line.

### Step B: the repeated ids and the choice

- **Input.** The cleaned combined files, one per output type, each with the `batch` column (PROPOSAL: the user downloads the output of step A, cleans it, and gives the cleaned files back; the app keeps nothing between runs, ADR-084 section 1). PROPOSAL (no decision covers it): step B stops with the information when `batch` is missing, when a batch name differs from the one of step A, or when an id column is missing.
- **A repeated id (D-1238):** an id that is in two or more batches, read from the `batch` column. An id repeated inside one batch (a long table) is not a repeat.
- **Look-alike ids (D-1239, D-1254):** ids that still look alike after the cleaning are listed, never merged and never acted on without the user. The kinds (strong "same", weak "possible, check") and the function `utils.value_variants` are defined in `.claude/design/data_matching.md` (sections 2 and 3.1); this tool only lists them and does not repeat the rules. A weak match can join different samples, as the planted S060 / S60 did. Cell ends are trimmed by the cleaning tool (D-1176), so spaces are no kind. PROPOSAL (reasoned, not measured): also list ids that hold a letter of another script than the other ids (the Cyrillic S is invisible to every existing check).
- **Rows with no id** (PROPOSAL): kept as they are, counted in the summary.
- **No keep-all (D-1215); one choice for all output types (D-1214).** PROPOSAL: step B lists ids that exist in one output type only, because a sample must not mix batches between types.
- **The choice.** For each repeated id the user sees its rows in each batch with the batch information (D-1241). Nothing is preselected and there is no "latest batch" suggestion (D-1241). One button "keep batch X for every repeated id" (D-1242), clicked by the user; PROPOSAL: it fills only the ids that are in batch X, the others stay open and are shown. No list of decisions with undo: the user changes a choice before writing (D-1243). The files can be written only when every repeated id has a choice (D-1240).
- **Summary before writing (D-1244):** per file, the rows dropped and the ids left with no rows; the same summary is in the log. What HOME does with an id that has no rows in a table (not stated again in this tool): a table that takes part in HOME's id completion gets one line for it, marked "missing in original table" (D-0584, D-0586; `.claude/design/data_engine.md`, id completion); a table that does not take part (a look-up, the cgMLST pair table, D-1063) gets none, the id is simply not there. PROPOSAL: the summary says so in these words.
- **The metadata never holds an id twice (D-0775, D-0828).** A metadata file with an id repeated inside one batch is refused as HOME refuses it (`data_engine.md`, `recipe_format_spec.md`: completion of the ids); after the choice each id has one row.
- **No notes, no initials, no ticked columns (D-1232).** The tool has none of them.

### What is written (PROVISIONAL form; content decided as marked)

One folder (PROPOSAL: one zip).

| File | Content | Decision |
|---|---|---|
| `<type>.tsv` per output type | the combined file in the format of the inputs, batches in the order given, without the rows not kept; the `batch` column | D-1235, D-1216 |
| `<type>_rows_not_kept.tsv` per output type | the rows not kept, with the `batch` column | D-1245, D-1253 |
| `batch_log.txt` (PROPOSAL: the name) | ONE log file per run: the record of the choices (id, batch kept), the summary per file, the rows dropped, the ids left with no rows, the warnings, the names of the rows-not-kept files | D-1244, D-1246, D-1253 |

PROPOSAL: step A also writes its own short log with its warnings (empty rows removed, missing files with their tick), because it is a run of its own. The record of the choices can be given back at a later run (D-1220); PROPOSAL: an earlier choice is offered only for an id whose batches and files are unchanged, and applies only after the user's click.

### The headless functions (D-1248)

A module `test_lab.batches` in `libs/test_lab`, no Shiny, no `ingestion`, no `id_reconciliation` (Clear Lines): propose the types from the file names, `stack` (step A, checks above), `repeated_ids` and the look-alike listing (step B; the look-alike kinds come from `utils.value_variants`, a Tier 1 import), apply the choices (refused while an id is open), write the files and the log. No clock and no random value inside; the same files and choices give the same bytes.

### Tests the build must have (each one: break the code once and see it fail)

| Test | What it checks | Fails when |
|---|---|---|
| columns and order stop | another column set or order stops with the list; nothing filled or written (D-1233, D-1234) | files are stacked by name or filled |
| kinds of values | another kind in one batch stops with batches and example; whole numbers and decimals with a point do not stop (D-1235, D-1217) | the stack goes on or converts |
| name pattern (D-1549, D-1554) | a pattern takes the files of its batch; two matches need a pick, logged; no match is listed; a file taken by two patterns is refused; capitals count; an exact name still works; the log rebuilds the same file (same hash) | a file is taken without the user seeing it, or two files stacked without a pick |
| Excel refused | a workbook is refused with the words above (D-1223) | it is read |
| missing file | an empty cell without the tick stops; with the tick, a warning (D-1218) | the type shrinks silently |
| empty rows | removed with a warning; at the end of a file without one (D-1237) | an empty row stays or goes silently |
| batch column | step A adds it; an existing `batch` column stops step A (D-1216); step B stops when it is missing (PROPOSAL) | a column is overwritten, or step B runs without it |
| order E end to end | stack, clean the combined files with the existing tool, choose: on a planted set (case, spaces, invisible character, separator, zeros, suffix) every rerun is found; an id written two ways before cleaning is one repeat after it (D-1254) | a variant stays hidden |
| repeated ids | an id in two or more batches is a repeat; an id repeated inside one batch (long table) is not (D-1238) | a long table is taken for a repeat |
| look-alikes | strong and weak kinds as in `data_matching.md`, listed "same" and "possible, check"; never merged, never acted on without the user; two different samples (S060 / S60) are not dropped by a click that did not name them (D-1239, D-1254) | ids are folded or a weak group is applied silently |
| the choice | nothing preselected, no keep-all; "keep batch X" fills only ids in batch X (PROPOSAL); no write while an id is open (D-1240); one choice for all types (D-1214, D-1215, D-1241, D-1242) | a default batch is chosen, or a sample mixes batches |
| summary, log, rows not kept | the summary per file (rows dropped, ids with no rows) is shown and in the one log; the rows not kept are in their own file; the log holds every choice and gives the same files when applied to the originals; reuse only for unchanged ids (D-1244, D-1245, D-1253, D-1220) | a dropped row is not recoverable, or the log cannot recompute |
| one id in three batches | the id shows three batches with their row counts; the choice keeps one and the other two go to the rows-not-kept file | an id of three batches is treated as a pair |
| an empty batch | a batch with a header only does not stop the run; a missing file needs the tick (D-1218) | an empty file and a missing file are silently the same |
| rows with no id | kept, counted, listed with file and line, in no choice (PROPOSAL) | they are dropped or chosen |
| header and width refusals | a header name twice, a short row, an empty file: each refused with file and line | a bad file is stacked or padded |
| reuse of a record | a record given back reuses a choice only for an id with the same batches and counts; a changed id reopens (D-1220) | an earlier choice is applied to a changed situation |
| round trip of the log | an independent applier written in the test file from the log format applies the log to the originals and gets each combined file byte for byte (D-1253) | the log is not enough to recompute |
| metadata id | a metadata file with an id repeated inside one batch is refused with its lines (D-0775) | it is written |
| no id column | a file with no id column is named and not stacked (D-1231) | it is stacked or ignored without a word |
| originals and determinism | inputs unchanged; same inputs, same bytes (D-1248) | a source is written or the order leaks |
| no Shiny, no ingestion | `test_lab.batches` imports none (the boundary test) | Clear Lines is broken |

### Where it sits in TEST_LAB

The entry "Stack batches" of the top bar comes after "Prepare and check files" (D-1247), next to "Dummy data", "Anonymise" and "Recipe ids"; same frame, gated with the other entries (D-1158, D-1185). PROPOSAL: one entry with two steps, "1. Stack" and "2. Choose repeated ids", the user going through "Prepare and check files" between them. Words (PROVISIONAL, read by Eve in TB-W): "Each folder is one batch. Select all the files of one folder for one batch." / "Batch 3 lacks the column `coverage`. Nothing was filled in. Nothing was written." / "You choose; nothing is chosen for you." / "Order of work: 1. convert Excel files to tab-separated text, 2. stack batches, 3. clean the combined files, 4. choose the repeated ids." Also PROVISIONAL, kept from the earlier design for TB-W: top line "3 batches, 2 output types, 17 repeated ids: 9 decided. Nothing is written until every repeated id is decided. Your files are not changed."; end message "Written: 2 combined files, 2 files of rows not kept, the choices, the log. Check the combined files with 'Prepare and check files' before HOME if you have not." (to be reworded to the order E wording above); look-alike sentence and kinds-of-values sentence: TB-W writes them again from `data_matching.md` and step A.

### Slices (build order TB1, TB2, TB-W, TB3, TB-D; task TL-BATCH-CONCAT-BUILD)

| # | Slice | What it builds | Tests that can fail | Model | After |
|---|---|---|---|---|---|
| TB1 | step A, headless (built for exact file names; TB1b changes it to patterns, D-1549) | `test_lab.batches`: propose types, `stack` with the checks above, the `batch` column, empty rows, step A's log | the tests: columns and order, kinds, exact file name (to become the pattern tests of TB1b), Excel refused, missing file, empty rows, batch column, no id column, originals and determinism, no Shiny | [sonnet/high] | TL4 (reading) |
| TB2 | step B, headless | the repeated ids on cleaned combined files, the look-alike listing (strong "same", weak "possible, check"), the choices, `apply`, the summary, `write`, the one log, the file of rows not kept, reuse of a record; the end-to-end order E test with the existing cleaning tool | repeated ids, look-alikes, the choice, summary/log/rows not kept, order E end to end | [sonnet/medium] | TB1, TL5b (writer) |
| TB-W | the words | Eve reads the words and the PROPOSAL points (batch name, folder boxes, hand-over of files between the steps, weak-kind wording, other-script listing, step A log) and confirms or corrects | her corrections written in | Eve | TB2 |
| TB3 | the screen | in `app/testlab` after "Prepare and check files": file boxes, grid to confirm, step A result, step B input, the choice, summary, Write; entry and help text | a few browser tests; the gating test | [sonnet/medium] | TB-W, TL9 |
| TB-D | records | this section kept current, `current_limits.md` (no look-up tables, D-1231), `@deps`, the documentation with the order of work (D-1224) and the guideline for the user's own metadata (D-1219) | the document audits | [sonnet/low] | TB3 |

**Choices of TB1 that Eve reads in TB-W (PROVISIONAL, no decision covers them; built in `libs/test_lab/src/test_lab/batches.py`):**

- Kinds of values (D-1217, D-1235): number (whole or decimal with a point, optional exponent), date (YYYY-MM-DD with an optional time) and text; an empty cell and the missing-value words of `test_lab.cleaning` count as no value; a column mixing kinds is text; the id column is not compared for kinds (an id is text everywhere, D-1181).
- The `batch` column is the last column.
- The step A log file is called `batch_stack_log.txt`.
- Every Excel file given to a run is refused, also one that is not a confirmed output type.
- A header with a stray space or an invisible character counts as another column name (step A trims nothing; messages spell the invisible characters).
- Output through `change_tables.tsv_bytes`: a cell that holds a quote or a tab is quoted again, which a valid tab-separated file needs and which leaves the value unchanged; an input in another encoding (the caller names it) is written as UTF-8 with LF. This follows D-1235 (the values are not reformatted) and D-1283 (UTF-8 inside the app; TEST_LAB converts other encodings and saves the copy as UTF-8, D-1289).
- A type ticked as missing in every batch is skipped: nothing is stacked for it and only the per-batch notes say so.
- Also: batch name unique, 1 to 40 characters, no tab or line break (D-1229); an empty row is one whose cells are all empty after the trim, which only decides and changes no cell.

**Choices of TB2 that Eve reads in TB-W (built 2026-12-12 in `libs/test_lab/src/test_lab/batches.py`, branch `task/tb2-repeated-ids`, not on dev).** The PROPOSAL points of this section are built as written: batch names of step A may be given and a different one stops; `batch` and the id column must be there; rows with no id are kept, counted, listed with file and line; ids that are in some output types only are listed; "keep batch X" fills only the ids that have rows in X; a metadata type with an id repeated inside one batch is refused; the summary words on "missing in original table"; the log name `batch_log.txt`; a record applies only to an id with the same batches and row counts, after the user's call. PROVISIONAL, no decision and no PROPOSAL covers them: the label "possible, check" is given to every kind that is not strong (dash, separator, weak kinds, similar spellings); the Excel-date kind is not listed; "keep batch X" does not overwrite a choice already made unless asked; a reuse applies to ids still open only; a row with no batch value stops step B; a record made with another id column applies no earlier choice (the user chooses by hand); "possible, check" is also shown on the medium ("Likely") kinds (dash, separator), with the utils sentence, which carries no risk text; reuse compares batches and row counts only, not row content; the Excel-date kind is not listed, which is a reduction against `data_matching.md` line 46 (a weak kind there); the `@` lines of the log are the machine part. NOT built: the other-script listing (the shared function has no such kind; a Cyrillic letter in an id stays invisible here); the check that step B requires "Prepare and check files" first (it reads the files it is given).

### What this design cannot show

How many repeated ids a real run has, whether the screen is easy to use (TB-W, after TB3), and the real output types of the pipeline (same names in every batch is assumed from D-1230). The order E numbers come from one synthetic data set and a simulated user.

## 11. Recipe ids: two recipes with one id (DECIDED D-0914, D-0923, D-1142, D-1187; not built in TEST_LAB, slice TL12)

The file name without `.yaml` is the recipe id (ADR-092) and stored tables, sessions and keys are named by it, so two recipes of one id would mix them. Today the check is the script `assets/scripts/check_recipe_ids.py` (lines 32-60 hold the logic). D-0923 says the same check is run later from TEST_LAB and at BLUEPRINT's save (D-1142). Design: the logic moves to `utils.recipe_ids` (the recipe files of a folder, the id of a file, the duplicate check); the script keeps its command line and calls it; TEST_LAB's entry "Recipe ids" runs it over the recipes this app offers plus recipe files the user adds and says "two recipes with the id X: <file>, <file>". A test requires the same verdict from the script and from the entry. The form of the entry is PROVISIONAL (D-1187 leaves it to the design).

## 12. What is retired, and what replaces it (DECIDED D-1175, D-1187, D-1163; tombstones per `rules_legacy_management.md`)

D-1175 retires three pieces of duplicate code; D-1187 keeps every function, each replaced inside TEST_LAB by a named successor, and the old modules are removed after the successors' tests pass. Nothing is dropped. The successor table of the functions of `libs/id_reconciliation` (exact match, patterns, the overlap summary, many-to-many, the match table, fuzzy matching, the library as a whole) is in `data_matching.md` section 8.

### 12.1 Retired by D-1175

| Piece | Code | Successor | Condition |
|---|---|---|---|
| the command line of the dummy-data tool | `aqua_synthesizer.py` `main` (`:365`) and its helpers (used only by `main`) | `test_lab.dummy`, callable from a script | TL7 green |
| the Excel extractor | `extractor.py` (74 lines) and `tests/test_extractor.py`; no caller in `app/` | `test_lab.reading` (Excel) | TL4 green (built) |
| the step that changes all ids of a column at once | `generate_transformation`, `apply_recode_step`, `recipe_steps` (`recipe_steps.py:100`), `IdTransformation`; `app/tests/test_id_cleaning_steps_reach_a_recipe.py`, which asserts the behaviour D-1175 retires | ids corrected in the copy; what changed is `id_changes.tsv`, why is `decisions.yaml` | TL5b green (built) |

### 12.2 Replaced inside TEST_LAB (DECIDED D-1187), the parts that are not matching

| Function today | Code | Successor | Old code removed when |
|---|---|---|---|
| Excel and CSV to TSV, a folder at once | `DataReformatter.convert_xlsx`, `convert_csv`, `convert_folder` (`reformatter.py:43, 88, 123`) and `tests/test_reformatter.py` | `test_lab.reading` and the one writer; several files added at once in step 1; `.xls` added (D-1189 (d)); the silent value changes of the old conversion are gone | TL10 (successor built, TL4, TL5b) |
| dummy data from a file or a configuration, with errors | the AquaSynthesizer class (`aqua_synthesizer.py:50-305`) and `tests/test_synthesizer.py` | `test_lab.dummy` (section 8) | TL7 green |
| named scenarios kept in a folder | `save_config`, `load_config`, `list_scenarios` (`aqua_synthesizer.py:107-134`); `libs/test_lab/scenarios/` | `dummy_data.yaml`, a file the user holds and gives back (ADR-084 section 1: a named file the user saves) | TL7 green |
| the table named after Shiny's upload number and other hidden choices of the old screen | the five panels of `app/handlers/test_lab_handlers.py` | `app/testlab/` | TL9 in place |

### 12.3 Kept in a safe form (DECIDED D-1187; each form PROVISIONAL unless a decision names it)

| Function | Code today | Successor and safe form | Removed when |
|---|---|---|---|
| fuzzy matching | `fuzzy_match_batch`, `rapidfuzz` | similar spellings (section 6.7; D-1193) | TL10 |
| dummy columns from a list of names | `_infer_from_names` (`aqua_synthesizer.py:176`), `_is_pk_name` (`:27`) with `_PK_SUFFIXES` and `_PK_EXACT` (`:18-29`) | entry (c) of section 8: no role from a name; the user picks the id column | TL7 green |
| the anonymiser's hash mode | the unkeyed `_make_hash_id` | keyed hash, secret in the mapping file, pseudonymisation (section 9; D-1194; built) | done |
| the de-anonymising step | `build_deanon_steps`, removed in TL8 (commit 005ce2ce; `libs/test_lab/tests/test_anonymiser.py:550` asserts it is gone) | the file tool "Put the real ids back" (section 9; built as `restore_ids`) | done |
| the recipe-id check from TEST_LAB | the script only | `utils.recipe_ids` and the entry "Recipe ids" (section 11) | nothing removed; TL12 |
| the library as a whole | `libs/id_reconciliation` (its tests 709 lines) | empty once the tables above are done; removed with them; ADR-084 section 2 is superseded | TL10 |

### 12.4 Moved to BLUEPRINT (DECIDED D-1163), and the old screen

| Retired | Replaced by | Condition |
|---|---|---|
| `scaffolder.py`, `bootstrapper.py`, `app/modules/test_lab_studio.py` `scaffold_from_uploads`, `assets/scripts/create_data_analysis_recipe.py`, `assets/scripts/SF_create_data_analysis_recipe.py`, their tests | BLUEPRINT "New recipe from data files" (BP-S12d, section 13) | the consumer tests `test_writers_emit_format_one.py`, `test_scripts_need_the_app_path.py`, `test_names_pass.py` name the scripts: adapted in the same slice |
| `app/handlers/test_lab_handlers.py` (1,008 lines), `app/modules/test_lab_studio.py` (131 lines) | `app/testlab/` | TL9 in place |
| the unused panel type `test_lab` of the sidebar registry (`app/modules/sidebar_registry.py:99-102`; no shipped sidebar file names it) | removed with the old screen | TL10 |
| HOME's texts about TEST_LAB: the empty-state hint, the Info text, the right-panel descriptions of the five old tools (`home_theater.py`, around the lines 1365, 2790 and 3096-3161 of the design's date) | the hint points to BLUEPRINT for a recipe from files; the panel texts come from `app/testlab/words.py` (not built) | TL9, TL10; the smoke test `test_test_lab_right_sidebar_shows_the_tool_descriptions` follows the new texts |

Tombstones: one line for each removed module in the module index or `current_limits.md` (what it was, the decision, the replacement). The records slice TL-D rewrites: a new ADR for the TEST_LAB rebuild with ADR-084 sections 2, 5 and 6 marked superseded and sections 1, 3 and 4 kept; `rules_test_lab.md` (task CONSOL-RULES-SPLIT); `developer_workflow.md` sections 5 and 7; `current_limits.md`; the user book pages `docs/workflows/test_lab_sdk.qmd` and `docs/appendix/test_lab_rationale.qmd` ("user book, follows the design", D-1260); the UML of TEST_LAB.

## 13. Hand-over to HOME and to BLUEPRINT (files only: ADR-093, `developer_workflow.md` section 7; D-1134 for BLUEPRINT)

- **To HOME, a scientist:** the corrected copies are uploaded in HOME's Data Import, which checks them again (D-1162). `changes.tsv`, `id_changes.tsv` and `decisions.yaml` stay with the user's records.
- **To HOME, a developer making a template:** on request, TEST_LAB writes `<recipe id>.data.yaml` beside the copies with paths `data/<file>.tsv` (D-1022, D-1148, D-1156 replaced in part by D-1225: a path may go up, be absolute or start with `~`; the file must end in an allowed folder, D-1596); on request only for corrected copies, always for dummy data (D-1189 (f)); the user places the folder next to the recipe.
- **To BLUEPRINT (D-1163):** "New recipe from data files" is BLUEPRINT's: the user gives the corrected TSVs to BLUEPRINT; BLUEPRINT asks the id column of each table and the join key (D-1181, never `sample_id` assumed), proposes the types by the rule below, writes through `recipe_factory` (D-1135), and its build profile accepts a recipe with no plot yet; HOME's gate is met at BLUEPRINT's export (D-1142). BLUEPRINT does not read `decisions.yaml`. This is slice BP-S12d (built headless, 2026-12-12).
- **The old tools never read a comma file as one column silently (TL-READ-DELIM-1; until TL10):** `bootstrapper.fields_of`, `scaffolder.field_slugs` and `AquaSynthesizer._infer_from_tsv` read a file with a tab; when that gives ONE column and the first line holds a comma or a semicolon outside quotes they raise `utils.read_note.SeparatorMisread` (a plain sentence naming the file, the separator used, the columns got and what to do), because they have no place to show a caution. A file with really one column still reads. The one rule and its words are `libs/utils/src/utils/read_note.py`; the new TEST_LAB reader (`reading.py`) lets the user NAME the separator and already records it in `Read.separator`, so it needs no guess; its screen (TL9, not built) has no such sentence yet: it is a point to add there (OPEN). Test: `libs/test_lab/tests/test_comma_file_refused.py`.
- **The old scaffold gets the new types silently (until TL10, D-1187):** `bootstrapper.py` and `scaffolder.py` now read the whole file as text with the new rule of `utils.field_suggest`: no `Categorical`, no `Datetime` or `Time`, a column with a `NaN` among numbers or with leading zeros is text, and `cardinality_threshold` is gone; the user is not told, and the old scaffold still marks ids by name.
- **Between spaces nothing moves inside the app** (ADR-093, `rules_ui_dashboard.md` section 5): the two spaces meet through files.
- **The rule of the type suggestion (DECIDED D-1188: text for leading zeros and similar cases, changeable by the recipe maker; the exact rule PROVISIONAL).** The rule is BLUEPRINT's; it is kept here until `spaces/BLUEPRINT.md` holds it. `utils.field_suggest` reads every row of the column as text (no 100-row limit). A value is missing when it is empty after HOME's strip or is a missing-value word of the table; missing values do not vote. Then, in this order: (1) `String` when any value would not be written back the same by a number type: a value matching `^[+-]?0[0-9]` (`001`, `007`, `-01`, `+05`; `0`, `0.5`, `-0.25` do not match), a value starting with `+`, or a run of digits longer than 15 characters; one such value makes the whole column `String` and the screen says why; (2) `Int64` when every value matches `^-?(0|[1-9][0-9]*)$` and fits; (3) `Float64` when every value matches `^-?(0|[1-9][0-9]*)(\.[0-9]+)?([eE][+-]?[0-9]+)?$`; (4) `Boolean` when every value is `true` or `false`; `Date` when every value is `YYYY-MM-DD` and a real date; (5) otherwise `String`. No column is marked `is_entity_id` by its name and no join key is assumed (D-1181). The amended proof of BP-S11c: the suggestions equal TEST_LAB's before the move, except these changes.

## 14. Gating (DECIDED D-1158, D-1185; the scoping guide holds the matrix)

- One switch for all TEST_LAB tools: `features.test_lab_enabled` (ADR-071 positive inclusion; validator `app/modules/app_features_validator.py:20`). Off: no Test Lab tab, no TEST_LAB sidebar, `test_lab` and `app.testlab` never imported (test), HOME's messages say "correct them at the source" and carry no TEST_LAB hint (D-1190).
- On in the release for scientists and developers, off in `web-demo` and in the pipeline deployments (DECIDED D-1185); which file has the flag on or off is the matrix of `app_features_scoping_guide.md` section 7. Built: the release file still has it off (`release/app_features_release.yaml:13`); `developer.yaml:16` and `qa.yaml:30` have it on. Her decision of 2026-11-12 on the sets is D-1288 (DECIDED): `pipeline-exploration-advanced` has the Audit mode and no Test Lab; `developer` has everything; `demo-vetinst` becomes `web-demo-vetinst`, a variant of `web-demo` with some CSS changes; `standalone`, `qa` and the other sets are test sets that the agents own, can remove and can make again (consistent with D-1185 and D-1158; refines D-0303). D-1288 does not say that the flag is off in the test sets. As built, the flag is off in `standalone.yaml:18` and `demo-vetinst.yaml:16`, and on in `qa.yaml:30` (the matrix of `app_features_scoping_guide.md` section 7 is the reference). CONFIG-REVIEW-1 reviews every set, and whether the rename of `pipeline-exploration-simple` that the same message asks for stands.
- The name, the banner and the nav pill: section 3.5 (ADR-056, ADR-052-6).
- Code never checks an app features name; it asks `bootloader.is_enabled("test_lab_enabled")` (`rules_app_features_flags.md`).
- No Claude helper key in TEST_LAB (D-1189 (g)).

## 15. Tests that can fail (each one: break the code once and see it fail)

**Real-data fixtures** (built by the tests from text, as the prototypes did; no file of `USER_DIRECTORY`): ids `001` to `150` (numeric-looking, more than 100 rows, a text value after row 100); `æ ø å Æ Ø Å` in ids and values in UTF-8, Windows-1252 and Latin-1, `Å` in both Unicode forms; a UTF-16 file with and without byte-order mark; CRLF and CR-only line ends; a UTF-8 byte-order mark; each kind inside a value (`data_matching.md` section 3.2) inside and at the end of an id; `S1` and `S1␠` in the metadata; `S-009`/`S009`, `S1-2`/`S12`, `S01`/`S001`/`S1`, `S011`/`S001`; `2-Sep`, `1.23457E+11`, `0,5`, `1.024`, `2023.0`; an Excel workbook with an empty sheet, an id stored 1 shown `001`, a date, an 18-digit number, a sheet name with `ø`. **The `.xls` fixture** cannot be made by the libraries in the venv (no `.xls` writer: `xlrd` and `xlwt` absent); it is a small committed binary of invented values made once with LibreOffice from an `.xlsx` the test file also builds (the recipe of `tmpAI/testlab_rev3/make_xlsx.py`), with a line in the test that says how (PROVISIONAL).

| Test | What it checks | Fails when |
|---|---|---|
| trim equals HOME's strip | for every code point, TEST_LAB's trim and `declared.py`'s strip give the same text | a Python strip is used, or Polars changes its set |
| no silent change, by an independent applier | a second applier, written in the test file from the format of `changes.tsv` only (it does not import `test_lab.cleaning`), applies each row to the strictly decoded original and writes UTF-8 with LF; its result equals TEST_LAB's copy byte for byte; HOME's `ingest_file` of the copy gives the same cells | a change is made outside the one pass, not logged, or logged with a wrong line or column |
| inside values, ticked | each kind inside a value (`data_matching.md` section 3.2) is listed with its count and ticked; "Accept" changes exactly the cells of ticked kinds; an unticked kind leaves its cells byte-equal and is recorded "kept as written"; nothing inside a value changes before the click; every change has a `changes.tsv` row naming the kind | a value changes silently, an untick is ignored, or a change is not recorded |
| U+200C/U+200D not ticked in their scripts | a value with letters of a joining script keeps U+200C unticked | the safe default is lost |
| replay | the same inputs and decisions give the same bytes of every output, whatever the order of the files | an order or a time leaks into the copy |
| no copy while open | Write is refused while one item (field items included) is open; allowed when the rest are "keep separate" | D-1179, D-1189 (e) broken |
| never merges | `variant_groups` returns groups only; no value changes; the same groups for the input reversed | a level merges or depends on order |
| weak never strong | `S1-2`/`S12` and `S01`/`S001` appear only in weak groups | a key is too loose |
| NFKC never | `²` and full-width digits are not grouped with `2` | NFKC used |
| suggestions are clean | no suggested value holds a format character or a non-NFC form | the metadata's raw form is suggested |
| similar spellings are suggestions | `S011`/`S001` is offered with the risk sentence, not preselected, absent from every bulk action; nothing changes without "Use"; an id present in every file is never offered; "Not the same" is not offered again on replay | a fuzzy pair is applied or preselected |
| field choice stays in its column | a "use" on `country` changes no other column | the scope leaks |
| repeat created by the trim | `S1`/`S1␠` in the metadata becomes an item with lines 153, 154 of the original | the re-check is skipped, or copy lines are shown |
| line numbers | a quoted line break and a dropped empty line keep the original numbers in `changes.tsv` and every message | row numbers are used |
| numeric-looking ids | `001` to `150` stay text in the copy; HOME's read of the copy gives `001` | a type is inferred anywhere |
| encodings | Windows-1252 and Latin-1 `æøå` convert; UTF-16 with and without BOM convert; a wrong name is refused with line and byte; Latin-1 named on a file with bytes 93/94 gives the warning | a substitute character is written, or the decode is lenient |
| HOME reads every copy | `ingest_file` of each copy as String columns gives exactly TEST_LAB's cells | the writer and HOME's reader disagree |
| Excel `.xlsx` | the empty sheet does not stop the others; `001` shown/stored is an item; the 18-digit number is an item; `2023` is written `2023`; a date is `YYYY-MM-DD` and in the change table | today's `reformatter.py` behaviour |
| Excel `.xls` | the fixture converts: sheet `prøver`, `Tromsø`, `Ålesund`, `Bodø` intact; the empty sheet `tom` is said and stops nothing; dates `YYYY-MM-DD`; each id or marked whole-number column is an item (D-1195); an unreadable `.xls` is refused with its reason | `.xls` refused, letters damaged, or the lost display format not said |
| reuse | a record on unchanged files applies all decisions after "Reuse"; on a changed file only decisions whose values all remain; nothing applies before "Reuse" | reuse is silent, or applies to new values |
| revert | Undo reopens the item (and a kind inside a value); the copy after Undo and a new decision equals a fresh run with that decision | the log and the state disagree |
| HOME warning | a fixture with `S010`/`s010` and `S1`/`S1<U+200B>` gives the look-alike lines (after D-1287, one line for each kind the shared check finds, each with the pointer to TEST_LAB); HOME's frame hashes are equal with and without; the shipped recipes give no new line and an unchanged id log | the warning touches data, or is missing |
| HOME words for not-UTF-8 | the merged tests kept (`test_ingest_file.py`, `test_data_import_check.py`); after TL3 a Windows-1252 file names its byte AND its line; with TEST_LAB on, Data Import adds "Test Lab converts it to UTF-8"; with it off, the words are as built | the order of the checks is wrong, the line is missing, or the hint appears without TEST_LAB |
| detector agreement | on every encoding fixture, the verdict of `utils.text_encoding` equals what HOME's ingestion does (`ingest_file`, `validate_read`), and TEST_LAB's proposal names the same encoding; a grep test finds `_utf16_guess` and byte-order-mark byte strings only in `utils/text_encoding.py` | a second detector appears, or ingestion stops calling the moved one |
| Latin-1 or Windows-1252: the preview | a file with bytes 80 to 9F named Latin-1: the preview shows that line in both readings and the warning; a file without such bytes: no warning | the only guard between the two names is missing |
| headers | `country<U+200B>` and a byte-order mark at the start of the second header are shown spelled at the trim step; after the decision HOME's read of the copy finds `country`; `country` and `country␠` are an item and no copy holds two equal headers | a header is changed silently, or a repeated header is written |
| a CR inside a quoted cell | `"Nor<CR>way"`: one cell, not a new row; an item (suggestion: a space); later lines unchanged | a CR inside quotes is taken as a line end |
| UTF-16 with a quoted line break | converts to one row; later rows keep the original lines | lines are counted on bytes |
| one Data Import rule | `data_import_check` uses `app.shared.file_check.check_file` (identity); same verdict and words on the fixtures by both routes | a copy of the rule appears |
| dummy data | same seed, same bytes (PROVISIONAL, section 8); given back, `dummy_data.yaml` makes the same bytes again (the round trip that `rules_test_lab.md` section 9 required of the named scenarios, which it replaces); no error: HOME's `build_report` says the ids are equal; each planted id error is found by the set check; `errors.tsv` lists exactly what was planted | resampling, a global seed, or a silent error option |
| dummy from a header line | from `isolate_id, country, year` nothing is marked as the id column until the user picks one; every column starts as text | a role is guessed from a name (D-1181) |
| anonymise | missing id refused with line; codes independent of row order; one mapping over files; a hash code cannot be recomputed without the mapping file and is equal with it; a code clash stops the run; a custom format with `{original}` is refused; "Put the real ids back" with the mapping gives the original files' ids byte for byte | today's behaviour, or a lossy round trip |
| recipe ids | `utils.recipe_ids` and the script give the same verdict on a folder with two recipes of one id; TEST_LAB's entry says the same | a second rule appears |
| type suggestion (BLUEPRINT slice BP-S12d) | `001`, `+47`, an 18-digit id give `String`; `0`, `0.5`, `-0.25`, `2023` give numbers; a text after row 100 is read; the recipe maker's change of type is kept | a leading-zero column becomes a number, or the 100-row limit returns |
| no column name assumed | no Python code file of `test_lab` or `app.testlab` holds the text `sample_id` (grep over code only) | D-1181 |
| gating | flag off: neither `test_lab` nor `app.testlab` in `sys.modules` after a headless start; no tab; the release file turns it on | ADR-071, D-1185 |
| boundary | the rules of section 3.3, each shown failing on a planted file | an import of HOME's code |

**Without a browser:** everything above but the screen. **With a browser** (TL9, a few): add files, name an encoding, accept the ticked fixes with one kind unticked, decide an item, Undo, Write; the check against a recipe.
**What these tests do not catch:** that the one detector is right for an encoding outside the fixtures (Mac Roman, UTF-16 without a mark and without ASCII text); synonyms (`NO`, `Norway`, `Norge`); a wrong decision by the user; Excel damage already in the source; how Excel showed the numbers of an `.xls`; an encoding named wrongly that still decodes (Windows-1252 for a Latin-1 file differs only at 80 to 9F; the preview is the only guard); whether the words are clear (TL-W); speed on very large files (measured in TL4 on `stress_test_master`'s 10,000-id data; budget PROVISIONAL: 10 s for 100,000 rows of 30 columns); HOME's session rules (section 7).
The tests of the stack tool are in its own section (10).

## 16. Slices, state and build plan (DECIDED D-1184: plan B)

Order rule (as BLUEPRINT's plan): the shared pieces and HOME's small changes first, each with its proof; the risky logic (the cleaning core) before the screen; the screen after Eve has read the words; the retirements and records last. Every slice updates `@deps` and runs `build_dep_graph.py`. For a slice that touches HOME or shared code the proof that HOME is unchanged is the golden baseline (`assets/scripts/golden_baseline.py --check app/tests/golden/baseline.json`), the full headless suite, the browser tests that `select_browser_tests.py` selects plus the smoke set (D-0798), and the records named in the slice made before and compared after. The state is read on `dev` at bbcb634e; the merge hashes are from `.claude/tasks/tasks_archive_2026_12.md`.

| # | Slice | What | State | Evidence |
|---|---|---|---|---|
| TL0 | Boundary rules T1 to T4 | the import rules of section 3.3 in the boundary test | done | merge 0cfc28c4; `app/tests/test_import_boundary.py:15-19, 65-77` (the five old imports are listed there, each removed by TL10) |
| TL1 | `utils.value_variants` | the shared function (data_matching.md section 2) | done | merge d57d552e; TL1b merge fe6fcd58; `libs/utils/src/utils/value_variants.py:42` (`RULES_VERSION = 3`) |
| TL2 | HOME's look-alike warning | `build_report`, `report_lines`, the pointer; widened by D-1287: every kind of the shared check, the similar-spelling and Excel-date kinds added to `value_variants` | done | `libs/utils/src/utils/id_completion.py` (`build_report`, `lookalike_lines`), `app/modules/id_warning.py`; task ID-LOOKALIKE-WARN-1 (D-1287, D-1205) |
| TL3 | `utils.text_encoding` | HOME's detector moved; the line of the first bad byte; the Data Import hint | done | merge 45e4b8f4; `libs/ingestion/src/ingestion/ingestor.py:13, 132`; hint `app/shared/file_check.py:47` |
| TL4 | `test_lab.reading` | text, `.xlsx`, `.xls` to cells; automatic tier; header items | done | merge 49373bcc; `libs/test_lab/src/test_lab/reading.py` |
| TL5a | the findings of the set check | items, groups, similar spellings | done | merge 45e27e4f; `cleaning.py:687` (`findings`) |
| TL5b | decisions and the writer | choices, Undo, the one pass, the record, reuse, the independent applier | done | merge d1cda648; `assistant.py` (the design called the module `cleaning`); `changes-tsv` merge 5241ea09 |
| TL6 | `app/shared/file_check.py` | HOME's per-file check extracted | done | merge d4d273ee; `file_check.py:132` |
| TL7 | `test_lab.dummy` and its panel | section 8 | core, command and the older panel patched (2026-12-16, DUMMY-DATA-SHARED-IDS); recipe entry, deliberate errors, `dummy_data.yaml` as input and the TL9 panel not built | `libs/test_lab/src/test_lab/dummy.py`, `libs/test_lab/tests/test_dummy.py`, `app/tests/test_dummy_screen_browser.py` |
| TL8 | Anonymise | section 9 | done as a library (not on the new screen) | merge 2906afc1; TL8b merge cadd7742; `anonymiser.py`; ANON-PERSONAL-COLUMNS merge 05e7d1be |
| TL-W | Eve reads the words | sections 4.3 and `data_matching.md` section 3.2 | texts of 4.3 approved (D-1289); the sketch of 4.1 and the kinds of `data_matching.md` 3.2 wait for Eve. Also covers fix 13 of `.claude/design/exploration/2026-11-18_test_lab_review.md` (the words of the right panel and the Info panel) | `.claude/logs/handoffs/handoff_active.md:32` |
| TL9 | `app/testlab/` | the screen, services, words, `TestLabSettings` | **TL9a built 2026-12-20 (branch `task/testlab-screen`, not on dev): the entry "Prepare and check files" from the files to the download (steps 1, 2, 3, 4 and 6; section 16.3).** Not built: step 5 (Check for HOME), the other entries (Dummy data, Anonymise, Recipe ids, Stack batches), similar-spelling search beyond what the set check lists, replay of a saved record, the removal of the old screen (TL10). Also covers fixes 8, 9, 10, 12 and 13 of `.claude/design/exploration/2026-11-18_test_lab_review.md` only in part (not checked in this slice) | `app/testlab/{screen,model,words,settings}.py`; tests `app/tests/test_testlab_model.py`, `test_testlab_words.py`, `test_testlab_screen_browser.py`; the old screen still stands (`app/handlers/test_lab_handlers.py`), a section of the menu of section 16.4 |
| TL12 | `utils.recipe_ids` and the entry | section 11 | not built | `libs/utils/src/utils/recipe_ids.py` absent |
| BP-S12d | BLUEPRINT "New recipe from data files" | section 13 and the rule of the type suggestion | built headless, 2026-12-12 (`app/blueprint/scaffold.py:181`, the type rule `libs/utils/src/utils/field_suggest.py:94`; the screen is BP-S18); the words and limits of the rule PROVISIONAL, for Eve | task BP-S12d (`.claude/tasks/tasks.md:78`, `[sonnet/high]`, after BP-S11c and BP-S12; D-1163, D-1181, D-1188); BLUEPRINT's document owns it |
| TL10 | Retire the old code | section 12 | not built. Also covers fixes 10, 11 and 14 of `.claude/design/exploration/2026-11-18_test_lab_review.md` (fix 14: removal of `extractor.py`, D-1175) | `libs/id_reconciliation/`, `reformatter.py`, `extractor.py`, the scaffold, the old handler all present; task TL10-ID-PATTERNS-RETIRE |
| TL-G | Gating | the release turns TEST_LAB on | not built | `release/app_features_release.yaml:13` is `test_lab_enabled: false` |
| TL-D | Records | section 12 last paragraph | not built | this page is the first step; the ADR, the rules and the user book follow |
| TB2 | the stack tool, step B (headless) | section 10 | built 2026-12-12 (branch `task/tb2-repeated-ids`, not on dev) | `libs/test_lab/src/test_lab/batches.py` (`read_combined`, `analyse`, `Choices`, `write_choices`, `choices_log_text`, `read_record`); `libs/test_lab/tests/test_batches_ids.py` |
| TB1 | the stack tool, step A (headless) | section 10 | built 2026-12-12 (branch `task/tb1-stack-batches`) | `libs/test_lab/src/test_lab/batches.py` (`propose_types`, `stack`, `log_text`, `write_stacked`); `libs/test_lab/tests/test_batches.py` |
| TB-W, TB3, TB-D | the stack tool: words, screen, documentation | section 10 | not built | TB2 (step B) is built, see the row above; tasks TB-W to TB-D open |

### 16.3 TL9a: the first working screen, what is built and what is not (2026-12-20; branch `task/testlab-screen`)

Eve's condition (2026-12-20, `FOR_EVE/QUESTIONS.md` item 284.8): one complete path first, she reads it, then the rest. Built: "Prepare and check files" from the files to the download, over the libraries `reading`, `cleaning`, `assistant` and `change_tables` with no rule of its own in the screen.

- **Where it is.** `app/testlab/screen.py` (module `testlab_ui("tl")`, `testlab_server("tl", TestLabSettings())`), `model.py`, `words.py`, `settings.py`. Mounted once by `app/src/ui.py` (`_testlab_screen`, a conditional panel on the navigation value "Test Lab", before HOME's output so that the earlier tools fall below it) and wired by `app/src/server.py`, both only with `test_lab_enabled` (ADR-071: no element and no handler with the flag off; `test_every_app_features_starts.py` asserts it for every shipped app features file; boundary rule T4). The only change to old code: `TestLabStudio.render_ui` (`app/modules/test_lab_studio.py`) now returns its banner and accordion inside a folded `details` "Earlier tools" (PROVISIONAL words); the five old tools, their handlers and the right panel are untouched until TL10. Flag values and the release file are unchanged.
- **The three panels.** Left: the steps, each a button (a step that needs the check is off before it); centre: the step; right: "Your decisions" with Undo for each and "Save my choices so far" (the library's `record_text`). The left and the right panel fold like HOME's and BLUEPRINT's.
- **The top of the central panel (item 333, Eve 2026-12-23, PROVISIONAL words, word for word in `words.TOOL_*`).** An explanation of what the tool does: the title, three sentences, five numbered steps (check ids and fields; decide each problem; similar spellings; convert the format; check that HOME accepts the copies) and the promise "Your files are never changed. Nothing is written until every item is decided." It replaces the sentence "Add your files. Nothing is written until every item is decided, and your files are never changed." (the top bar no longer has a second line before the files are read). Nothing is said on the screen about pilot users or pipelines. Test: `app/tests/test_testlab_screen_browser.py`.
- **Step 1 Files.** Add files (.tsv, .txt, .csv, .xlsx, .xlsm, .xls); for each text file the proposal of the encoding (approved texts 1 and 2) and a separator proposal, nothing applied until the user chooses ("Use the proposal" is one click); Excel: the sheets, all ticked (PROVISIONAL), the user may untick. Nothing is read until every file has its encoding and separator; all or nothing; the id column of each table is named by the user (or "This table has no id column (a look-up table)": nothing is assumed, D-1181); one table may be marked as the metadata. The name of a file is judged when it is added (corrected after the review, 2026-12-20): a name that cannot exist on Windows, a name that is too long, a name of the record (`changes.tsv`, `id_changes.tsv`, ...) and two names that are one under capitals or the Unicode form, or that would be written as one copy (`data.tsv` and `data.csv`), are refused at once, by the rules of `utils.portable_names`. Sheets of a workbook that would be written under one name are still refused at the read. After "Check the files" the files are locked; "Change the files" drops the decisions after a second click.
- **Step 2 Automatic.** Text 4 (with the count of Excel cells added when there are any, PROVISIONAL), each count opens its list (file, line, column, before, after).
- **Step 3 Inside values.** Text 5: the kinds offered ticked, a short list of the cells of each kind, "Accept the ticked fixes"; an accepted kind has Undo.
- **Step 4 Items.** One at a time with the files and lines (the sentence of the library for a group, the approved words for the single kinds, text 10, 12, 13, 14, 11), the buttons the library offers, "Type a value" where a typed value is possible, Previous and Next, and "Apply to every item of this kind" (PROVISIONAL wording, section 6.1) when two or more open items share a kind: it uses the first suggestion of each, and the screen lists what each item would get before the click. Undo is in the right panel; an undo that reverts a later decision says so.
- **Step 6 Write.** The step can be opened at any time after the check; with an item open it shows the approved text 15 and its button is off; when everything is decided the plan line gives the true counts (a trial pass), the button writes into the model's own folder, and "Download the corrected copies (.zip)" gives the copies, `changes.tsv`, `id_changes.tsv`, `report.txt` and `decisions.yaml` (same decisions and clock, same zip bytes). Text 18 is the one result line. The user's files are only ever read: the model copies the bytes it is given into its own scratch folder (`tempfile`, removed when the session ends).
- **PROVISIONAL words and forms chosen here (for Eve's reading):** the step names ("1 Files: convert the format", "2 Automatic", "3 Inside values", "4 Items: decide each problem", "6 Write"; step 5 is a muted line "5 Check that HOME accepts the copies: not in this version"; item 333 of FOR_EVE/QUESTIONS.md, 2026-12-23: the words of the menu are the words of the text at the top of the central panel; the text numbers its steps 1 to 5 in its own order, the menu keeps the order of the screen); "Earlier tools" and its note; "Prepare and check files" as the entry pill; the top bar's two lines (title, subtitle "Prepare files for HOME", entry, then a summary of what the check found); "Use the proposal", "Read the files", "Check the files", "Change the files", "Keep working"; "Next: ..." buttons; "Save my choices so far"; text 3 is shortened to "Windows-1252 has letters or symbols there (such as quotation marks)" because the first line that differs is not kept with its characters; the sentence of a column of mixed values ("TEST_LAB changes a column only when every value in it is a number with a decimal comma, so this column is left as written."); the decision lines of the right panel ("Use `S008` for `S008`, `s008`").
- **Not built in this slice:** step 5 and the check against a recipe (text 17); Dummy data, Anonymise, Recipe ids and Stack batches on the screen; "Look for similar spellings" as a separate action (similar pairs are items of the check, as D-1193 says); replay of a saved record (text 16); the check of the length of the names written (`utils.path_length`, D-1165) and the NFC step of section 5, which belong to NORDIC-NAMES-END-TO-END; a help text; the nav pill, the left and right panels of the frame for Test Lab are the old ones.
- **Found while building (for the coordinator):** (1) the group sentence of the shared library (`utils.value_variants.group_sentence`, also HOME's) differs a little from the approved texts 6 to 9 (it has no "HOME treats them as two samples" and writes "line N" without a comma); not changed here. (2) A column that holds plain whole numbers with no decimal comma is never offered for conversion (the rule is strict by design), so `1,0` and `2` in one column leaves it as written. (3) The pairs "similar spelling" of sequential ids (`S001` to `S010`) are many, because they are always listed (D-1193); a person with sequential ids has a long list. (4) Item numbers change when items are decided (a decision that settles several items removes them), so "item 4" is only valid at that moment, as the library does it.
- **Corrected after the review (branch `task/testlab-screen-fix`, 2026-12-20).** (1) A press of an item that is not open (a second click, an item decided, gone or renumbered), a second Undo and a second bulk press are ignored quietly (`StaleItem`), and every refusal of a library is one plain line (`LIBRARY_REFUSALS`), never the end of the session; a refused press does not draw the item again, so the typed text stays. (2) When the library says the similar spellings were not looked for (too many ids), the screen says it in step 4, in the top line, at Write, and in `decisions.yaml` and `report.txt` (comment lines at the end); it does not block Write (PROVISIONAL). (3) A typed value (and a suggestion) that is already the id of another sample says which id, in which files and that the samples become ONE, and is not made: a question with two controls of its own, "Make them one sample" and "Go back" (PROVISIONAL words), is shown below the item; while it is open the buttons of the item only close it, so a double click never confirms; the confirmation is marked in the record. One double click decides at most one item: the page sends only the first click of a double click on the deciding buttons (the click event's `detail`; Enter and Space still work) and the server ignores a press of an item that is not open. The library's suggestions are members of their own group, so only a typed value can meet another id in practice; the bulk press is checked the same way. (4) File names judged at step 1 (above). (5) `press_bulk` is tested. (6) The sentences are in `words.py`. The check of the ids as the copies would hold them reads `Run._state()` (the library has no public accessor): a small public one would remove that.
- **Tests.** `app/tests/test_testlab_fixes.py` (28, the corrections), `test_testlab_fix_browser.py` (3: a real double press, the question about an id, the name refusal, the skipped check), then `app/tests/test_testlab_model.py` (19: the files, the proposals, all or nothing, an Excel file, a wrong encoding, no id column, two files with one name, nothing to decide, Write refused while open, Undo, the written copy read again with a plain csv reader, byte-identical inputs, the same zip), `test_testlab_words.py` (12: the approved texts word for word), `test_testlab_screen_browser.py` (the whole path in a browser, with Undo and the download), and the flag test in `test_every_app_features_starts.py`. Each was broken once and failed (the refusal of Write removed; the Write button always on).

### 16.4 TL9b: the layout (2026-12-20; branch `task/testlab-screen-fix`; Eve's decisions and her answers 289.2 to 289.6; the words PROVISIONAL)

Built as Eve decided after she looked at the first screen. It replaces "The three panels" and the fold of "Earlier tools" of section 16.3.

- **Left panel: a menu, one section per tool** (an accordion drawn by `testlab_menu_ui`, the output `menu`). "Prepare and check files" opens to its five steps (the step list moved here from the centre, same states and locks); the other sections are the five tools that exist today, each named by Eve's name where it IS that tool: "ID Reconciliation", "Data analysis recipe Scaffolding", "Dummy data" (was "Synthetic Data"; it holds the older single-file generator too), "Anonymise" (was "Anonymisation"), "File Reformatting". No section for a tool that does not exist (Recipe ids, Stack batches). The alerts stay under the menu. The Info placeholder of the old left list is gone: it had no place among the tools.
- **Each tool is usable alone, in any order.** One tool is open; choosing another changes only what is shown (the tool is a state of the page, `input.tool`, and the others are hidden, never removed), so nothing in another tool is lost during the session.
- **Centre: only the open tool.** `testlab_ui` is the centre of Prepare; each earlier tool's own output sits in a conditional panel of the centre (`earlier_tools_ui`).
- **Right panel: only the decisions, with Undo and "Save my choices so far".** For a tool without decisions it says "This tool has no decisions." (one line; the alternative was to fold the panel: Eve decides, PROVISIONAL). The slot is the output `tl-right_view`, mounted by HOME's right-sidebar file by its page id (`home_theater.py`, `RIGHT_SLOT`), so that HOME imports nothing of TEST_LAB (rule T3).
- **The kind and the count (289.5).** The words "Apply to every item of this kind" stay; the line now says which kind and how many items share it ("Apply to every item of this kind: Only capitals differ (3 items, this one included)").
- **The working copies are on disk (289.6).** Not the system's temporary folder: `SPARMVET-VIZ_APP/testlab_work/<owner and token>/` (`app/modules/testlab_work.py`, the key `testlab_work` of `app_root.FOLDERS`, the location from the bootloader). Named like HOME's intake folder (the owner process and a random token), made by the model, removed when the browser session ends (`session.on_ended`), and swept at the start of the app by the bootloader with HOME's `clean_intake` (a folder whose owner process is gone). The path budget (D-1165): on Windows a file name longer than `testlab_work.name_budget()` characters is refused when it is added, with the words `name_too_long_for_path`; `app/tests/test_testlab_work.py` measures the longest path with the longest allowed name.
- **Round 4 (review corrections, 2026-12-20).** (1) *What a decision settles besides its own item is told.* The library re-checks the files after every decision, so a decision can settle other items or make one appear (the example: "`s008` becomes `S008`" turns 16 open items into 10: six similar-spelling guesses against `S008` go because `S008` is now in every file and the rule only lists ids missing from a file; the pair `S005`-`S008` appears; this is the library's rule working, checked with the example files, not a fault). After each decision the model says so in one line ("This also settled 6 other items and 1 new item appeared"), the right panel lists the items under that decision (folded when more than two), Undo brings them back, and the record written with the files holds the same as comment lines (`decisions.yaml`) and lines of `report.txt`. Settled items are found by comparing the open items before and after (`model._record_settled`); a reason is given for each. (2) *One source for the counts:* `PrepareModel.counts()` gives "10 items to decide. Decisions made: 1." (`words.counts_line`) to the top line, the item card and the right panel; the item is headed by its place among the open ones ("Open item 1 of 10: ..."), the decisions on the right are numbered 1, 2, 3 in force, without a gap (the log number stays what Undo takes). (3) The right panel is a white card with inner margin (palette 9a). (4) The entry line "Prepare and check files" in the bar is plain text, not a button look. (5) *The working folder is made when the first file is added;* when it cannot be made the file is refused in one plain sentence in TEST_LAB and HOME starts as before. (6) *The sweep* (`testlab_work.sweep`) removes only children of the form the app gives its folders whose owner process is gone; any other child (a file, a folder of another name) is left and one line in the start text names it. (7) A decision reads "`s008` becomes `S008`" (the value that changes, then what it becomes).
- **Item 334 and 335 (Eve 2026-12-23; the words PROVISIONAL, list in `tmpAI/reports/testlab_334_texts.md` of the build).** (1) Each text file shows, before the user chooses, three lines: "Detected: encoding X, separator Y. The detection may be wrong." (`words.detected_line`), why (the approved text 1 for the encoding and the count of separators in the first line, `words.separator_why`), and what the button chooses (`words.proposed_line`); the button is "Use what was detected". (2) A table with no id column: "This table has no id column (for example a look-up table)." (3) The record: `decisions.yaml` has a blank line between the decisions of its log, `report.txt` a blank line and "Log number N:" before each decision (the writer is `libs/test_lab/src/test_lab/assistant.py`). (4) Step 6 says what the new data are and what the record is (`words.WRITE_EXPLAIN`). The folders of the written files (the new data apart from the record, with a readme) are a question for Eve: options in the study of the build, nothing built. (5) The left panel: the Alerts are the first accordion under the chooser of the workspace, as in HOME, GALLERY and BLUEPRINT; the menu of tools comes after them (`app/src/ui.py`); one test of the rule for the four user spaces (`app/tests/test_left_panel_order.py`).
- **Still open with Eve, not built:** the size warning and caps (options B and C of the limits note), Write after a skipped check, the form of the question for an id that already exists (the provisional form stays).
- **Tests.** `test_testlab_layout.py` (headless: the ids, the sidebar files, the conditional panels, the old names gone, the kind and count), `test_testlab_work.py` (the copies on disk, gone at the end, two sessions apart, the sweep and the child it leaves, no folder before the first file, a read-only parent, the path budget), `test_testlab_cascade.py` (what a decision settles, Undo, the counts, the numbering), `test_testlab_layout_browser.py` (the full app: the menu, each tool alone, changing tool loses nothing, the whole path with decisions in the right panel), the smoke tests of the left and right panel in `test_shiny_smoke.py`, `test_every_app_features_starts.py` (the flag off: no element, no handler).

### 16.1 What each slice that is not built must prove (from design revision 3, section 14)

Size: S under 150 lines changed, M 150 to 500, L over 500 (reasoned). The models are the tags of the design. For a built slice the tests are in the files named in the table above and in section 15; the cell "After" says what must be merged first. "Proof that HOME is unchanged" is the proof of the order rule above.

| Slice | Tests that can fail | Proof that HOME is unchanged | Size | Model | After |
|---|---|---|---|---|---|
| TL2 | the HOME-warning test of section 15; after D-1287 one test for each kind HOME shows (PROVISIONAL; the widening is not sized) | golden baseline; the id log of every shipped recipe byte-equal before and after; HOME's id tests; frame hashes equal; the selected browser tests of the id warning | S-M (before D-1287; not re-sized) | [sonnet/high] (the task line, after D-1287; `[sonnet/medium]` before) | TL1 |
| TL7 (section 8) | the dummy-data tests (section 15); dummy from a header line; the cross-check with the set check of TL5a: every planted id error is found by it | TEST_LAB only; `assets/scripts/generate_demo_data.py` and its test untouched; the gating test | M-L | [sonnet/high] | TL1, TL5a, TL9 |
| TL-W | her corrections written into 4.3 and `data_matching.md` section 3.2 | no code | - | Eve | TL5a; texts 1 to 18 done on 2026-12-12 (D-1289); the sketch and the kinds wait for Eve |
| TL9 (section 4) | a few browser tests (the journey of 4.2: add files, name an encoding, accept the ticked fixes with one kind unticked, decide an item, Undo, Write; the check against a recipe); the gating test; the boundary test | `server.py` and `home_theater.py` change: the HOME suite, the golden baseline, the selected browser tests plus the smoke set; the right-sidebar smoke test follows the new texts | M-L | [sonnet/medium] | TL0, TL5b, TL6, TL8, TL-W, BP-S7; PROVISIONAL (screen) |
| TL12 (section 11) | the recipe-ids test; the script's own tests unchanged | `check_recipe_ids.py` output equal on the shipped folders | S | [sonnet/low] | TL9 |
| BP-S12d (section 13) | the type-suggestion test; no `sample_id` in the code; the new draft passes BLUEPRINT's build profile and, with a plot added, HOME's gate | BLUEPRINT only (the BP-S1 boundary test) | M | [sonnet/high] | BP-S11c, BP-S12 |
| (built: BP-S12d) | the tests are `app/tests/test_blueprint_scaffold.py` (the type examples `test_the_rules_examples_in_a_draft` :227, `test_no_column_name_is_written_in_the_new_code` :193, the build profile and HOME's gate with a plot) and `libs/utils/tests/test_field_suggest.py` | | | | |
| TL10 (section 12) | the allow-list of TL0 is empty; a grep test finds none of the retired names in `app/` and `libs/`; the HOME suite | the HOME suite, the golden baseline, the selected browser tests; `test_empty_data_analysis_recipe_startup` follows the new hint | M | [sonnet/medium] | TL7, TL8, TL9, TL12, BP-S12d |
| TL-G (section 14) | every deployment file validates; the flag-off test; the release starts with the Test Lab tab | every deployment starts as before (the headless start test); `test_demo_deployment_file.py`, `test_demo_without_blueprint.py` | S | [sonnet/low] | TL9 |
| TL-D (section 12, last paragraph) | `audit_uml_model.py` and `audit_docs_sync.py` pass; a grep for the retired names in `.claude/design` and `docs` finds only tombstones | records only | M | [sonnet/medium] | TL10; process (the UML and ADR Sync Law: the UML through the StarUML tool, then `audit_uml_model.py --project-root .`; `@deps`) |

The stack tool's slices TB1, TB2, TB-W, TB3, TB-D are in section 10 and add no row until Eve confirms them. Done before the build: `utils` declared in `libs/test_lab/pyproject.toml` (D-1182, merge 81ea6eec); the branch `task/id-encoding-fixes` merged (a23b0281, 489fe664); the line `"fastexcel>=0.11.0",` (D-1196, `libs/test_lab/pyproject.toml:14`); it blocked only the `.xls` part of TL4.

### 16.2 The build plan: TEST_LAB inside BLUEPRINT's plan (DECIDED D-1184: plan B)

Rules of BLUEPRINT's plan kept: one Opus slice at a time; at most two Sonnet slices beside it, each in its own worktree on separate files; each merge runs the proof of its column. Each step has two Sonnet seats; "then" in a seat is a slice that starts when the one before it in that seat is merged. Eve's readings (TL-W, BP-S17) are not agent seats. The step numbers below are the combined plan; the step numbers written in `tasks.md` (BP-S1 to BP-S21) are BLUEPRINT's own plan and from BP-S11 on are one less than here (D-1184: BLUEPRINT's later work one step later).

| Step | Opus slice (one at a time) | Seat 1 (Sonnet) | Seat 2 (Sonnet) | Gate before the next step |
|---|---|---|---|---|
| 1 | BP-S10 text edits | BP-S1, then BP-S3 | BP-S2, then BP-S4 | as BLUEPRINT |
| 2 | BP-S7 `app/shared` | BP-S5, then BP-S21a | BP-S6 | as BLUEPRINT |
| 3 | BP-S8a `read_table` | BP-S9, then TL0 | TL1, then TL3 | as BLUEPRINT; the TL1 tests; the HOME proof of TL3; TL3 and BP-S8a on separate files (`ingestor.py`, `data_import_check.py` and `utils` against the orchestrator and `app/shared`; reasoned) |
| 4 | BP-S8b | BP-D1 (starts when S9 is in) | TL4, then TL5a | as BLUEPRINT; the TL4 and TL5a tests; speed measured |
| 5 | TL5b decisions and writer [opus/high] | TL2, then TL8 | TL6 | the tests of TL5b (the independent applier first); the HOME proofs of TL2 and TL6 |
| 6 | BP-S11 | BP-S8c, then BP-D1 finished | BP-S11c (with the rule of section 13) | as BLUEPRINT; Eve reads the words (TL-W) during this step |
| 7 | BP-S12 | BP-S11b, then BP-S16a | TL9 screen, then TL7 | as BLUEPRINT; the TL9 browser tests, the HOME suite and the smoke set: the first version of TEST_LAB in the app (behind its flag; on in the release after TL-G); the TL7 cross-check |
| 8 | BP-S13 | BP-S12a, then BP-S14 | BP-S12c, then TL-G, then TL12 | as BLUEPRINT; the tests of TL-G and TL12 |
| 9 | BP-S16 | BP-S15a, then BP-S12d | BP-S15 | as BLUEPRINT; the BP-S12d tests |
| 10 | (no Opus slice) | BP-S16b | BP-S16c; BP-S17 (Eve) | as BLUEPRINT |
| 11 | (no Opus slice) | BP-S18, then BP-S19 | BP-S20 (after S18), then TL10 | as BLUEPRINT; the allow-list of TL0 empty |
| 12 | (no Opus slice) | BP-S21, then BP-D2 | TL-D | the audits of the UML and of the documents pass |

The stack tool's slices TB1, TB2, TB-W, TB3, TB-D fit steps 5 to 8 (TB1 and TB2 beside TL5b, TB-W with TL-W, TB3 after TL9, TB-D with TL-D) and take no seat of BLUEPRINT's chain (D-1254). **What slips in BLUEPRINT:** its Opus chain from S11 on, one step (S11 to step 6, S12 to 7, S13 to 8, S16 to 9), with the Sonnet slices of those steps; its steps without an Opus slice move from 9, 10, 11 to 10, 11, 12, so its first screen (BP-S18) comes at step 11 instead of 10; steps 1 to 4 do not move; added to BLUEPRINT: BP-S12d in step 9 and the amended proof of BP-S11c (the rule of section 13). No step has more than two Sonnet slices at once (checked row by row in the design). **If TL5a is late:** the Opus lane takes BLUEPRINT's S11 at step 5 and TL5b at step 6, so it never waits; TEST_LAB's first version then comes at step 8 (reasoned).

**Points of no return and what checks them:** TL3 moved HOME's detector (verdict identity on every shipped data file and fixture; can be reverted alone); TL2 changes what HOME says about ids (the shipped-recipe records, the golden baseline); TL6 moved HOME's Data Import rule (identity and differential tests); TL9 changes `server.py` and HOME's router file (the HOME suite, the smoke set); TL10 deletes the old TEST_LAB, the scaffold and `id_reconciliation` (the empty allow-list, the grep tests; after the new screen and BLUEPRINT's new-recipe action are in). For the user the point of no return is Write: nothing is written while an item is open, the copy is re-checked with HOME's own read, and the originals are never written.

What this design cannot show: whether the screen is easy to use (TL-W and after TL9); how often real files hold synonyms that no rule finds (`NO`, `Norway`, `Norge`); the speed on very large files (measured in TL4, budget PROVISIONAL: 10 s for 100,000 rows of 30 columns); whether the one detector is right on encodings outside the fixtures; how well symbols survive each conversion (`data_matching.md` section 9).

## 17. Settled by Eve

| # | Point | Decided in | Where it is here |
|---|---|---|---|
| 1 | TEST_LAB is for preparing data for HOME: verify ids, extract tables, convert Excel and CSV to TSV, check usability in HOME; dummy data is a helper; HOME's checks stay a second check | D-1147, D-1162 | 1 |
| 2 | TEST_LAB is for scientists and developers in the release, gated in the deployment; one switch; off in web-demo and in the pipeline deployments | D-1158, D-1185 (D-1158 replaces in part D-1098) | 14 |
| 3 | TEST_LAB goes ahead with BLUEPRINT; first version at step 7 of plan B | D-1166 (replaces in part D-1133, D-0896, D-1104 and the deferral of D-1098), D-1184 | 16 |
| 4 | The set check informs and corrects nothing in the files; a helper gives suggestions the user accepts or corrects | D-1160 | 6 |
| 5 | Ids are corrected in copies of the files, never as recipe steps; the three duplicate pieces retire; every function is kept with a named successor | D-1175, D-1187 | 12 |
| 6 | The user names the encoding; everything written is UTF-8; HOME refuses a file that is not UTF-8 and says where TEST_LAB converts it | D-1164, D-1190 | 5 |
| 7 | An old `.xls` is converted too; id columns and marked columns of whole numbers are items | D-1189 (d), D-1195 | 5 |
| 8 | Headers shown at the trim step; Excel dates `YYYY-MM-DD`; shown against stored decided per column; field groups decided before the copy; the example-data file only on request for corrected copies and always for dummy data | D-1189 (a) to (c), (e), (f) | 5, 6, 8, 13 |
| 9 | No Claude helper in TEST_LAB | D-1189 (g) | 2 |
| 10 | Every cell is trimmed with HOME's strip; unusual spaces and invisible characters are offered ticked, one click, each kind can be unticked | D-1176, D-1186, D-1192 | 4.2 |
| 11 | The corrected copy is written only when every item is decided; the change table and the id change table are written; decisions are recorded; replay asks; revert is possible | D-1179, D-1180 | 6 |
| 12 | Similar spellings are always listed as items to answer | D-1187, D-1193 | 6.7 |
| 13 | Dummy data: one subset of ids for the run, every file draws only from it, so a file keeps the gaps of its real file (an id absent from a real file stays absent, D-1671; D-1159 is not read as 'every file gets all ids'); no sample_id assumed; no column role from a name | D-1159, D-1181 | 8 |
| 14 | The scaffold moves to BLUEPRINT; a leading-zero column is suggested as text | D-1163, D-1188 | 13 |
| 15 | Anonymiser: keyed hash, labelled pseudonymisation; several files merge their personal columns per id; conflicting values are refused now and picked later | D-1194, D-1202, D-1212 | 9 |
| 16 | A packaging line for `fastexcel` was added once by an agent; `utils` declared for TEST_LAB | D-1196, D-1182 | 3.2 |
| 17 | Mac Roman is not supported; the Nordic letters are allowed everywhere; ids use the portable set; one UTF-8 inside the app, NFC for the names the app makes, no byte-order mark on exported tables | D-1199, D-1279, D-1283, D-1285, D-1286 | 5 |
| 18 | Stack batches: order E, one log for each run, rows not kept in their own file, look-alikes listed never merged | D-1211, D-1213 to D-1221, D-1223 to D-1254 | 10 |
| 19 | A finished study is deleted from the repository once its content is in the live files and its push is verified | D-1255, D-1256 | 22 |
| 20 | HOME warns about every kind of look-alike id that the one shared check finds and points to TEST_LAB for the fix; HOME changes no id | D-1287 (replaces in part D-1178) | 7 |

## 18. Planned or waiting

| # | Item | Waits for | Source |
|---|---|---|---|
| 1 | The texts 1 to 11 of section 4.3 are approved (2026-12-12). Still to read: the other texts of 4.3, the kinds of `data_matching.md` section 3.2 (the weak kind "one id inside another" among them), the wording of the bulk decision (the built `decide_kind`, `assistant.py:621`, lets "use the suggestions" apply to a weak kind too, with its list shown; the words should say it; never for similar spellings) and the screen sketch | Eve's reading in slice TL-W (the rest); TL9 and TL7 wait for it | `handoff_active.md:32`; round4 section 14 |
| 2 | TL2: HOME's look-alike warning, widened by D-1287 (one line for each kind; the similar-spelling and Excel-date kinds added to `value_variants`; the task line names the widening and the new effort `[sonnet/high]`, `.claude/tasks/tasks.md:139`) | done (TL2); the work on overlapping groups and BP-S8a were both built before it | task ID-LOOKALIKE-WARN-1; D-1287, D-1178, D-1205 |
| 3 | TL9, TL7, TL12, TL10, TL-G, TL-D | TL-W, then the order of section 16 | round4 sections 14, 15 |
| 4 | The hint "Test Lab converts it to UTF-8" is shown when `test_lab_enabled` is on (developer, qa) although the converter is not on the screen until TL9; TL9 must land before any release with the flag on | TL9 | task TL9-HINT-TRUE; `app/shared/file_check.py:47` |
| 5 | The stack tool, slices TB1, TB2, TB-W, TB3, TB-D; the TB1 choices listed under the slice table of section 10 and the PROPOSAL points of section 10 (batch name, folder boxes, hand-over of the files between the steps, weak-kind wording, other-script listing, step A log, whether step B requires the file check before) are read by Eve in TB-W | TL4 (done), TL5b (done), TL9 for the screen | task TL-BATCH-CONCAT-BUILD; D-1254 |
| 6 | The user picks the personal value for each id on the anonymiser screen | the anonymiser screen | D-1212; task TL-ANON-CONFLICT-PICK |
| 7 | Tests of the Nordic letters through HOME (reading, ids, filters, plots, export, session copies, Windows paths) | a builder; nine cases in `data_matching.md` section 9 | D-1177; task NORWEGIAN-CHARS-TEST-1; the end-to-end work on names (D-1279, D-1283 to D-1286): task NORDIC-NAMES-END-TO-END |
| 8 | The pattern module `libs/utils/src/utils/id_patterns.py` retires with TL10; no importer in `libs/blueprint_arch` or `app` was found on `dev` (the earlier rule that BLUEPRINT's Join Designer would use it did not happen) | TL10 | task TL10-ID-PATTERNS-RETIRE |
| 9 | Tables of the design page: update the module name `assistant`, `by=reader` and the `CHOICES` per kind | done by this page for the module name; the words of the choices wait for TL-W | task TL5B-DESIGN-NOTES |
| 10 | The access control of the anonymiser's mapping file (`mapping_access_level`, admin and researchers) was deferred in the design of 2026-05; no later decision and no task; anonymisation is done before the data enters the app (D-0632) | nothing scheduled | old `spaces/TEST_LAB.md` lines 46-56, 518-541 |
| 11 | Three ideas of the review of 2026-11 (extract a pilot recipe, a recipe for the output of one tool, combine recipes): no ledger line; they are named in the old text of the open task TESTLAB-REVIEW-1 (`.claude/tasks/tasks.md:891`, whose current line speaks of 15 fixes and 9 questions). Parked wishes of BLUEPRINT (recipe authoring is BLUEPRINT's: D-1163, D-0102, D-0306, D-1133): NOT DECIDED, no build path; the review's panel placed the first and third with BLUEPRINT and the second as templates; TEST_LAB at most reports what recipes share | nothing: parked | `lab_revision/05_three_ideas.md`, `GUIDE.md` decisions 10 to 12 |
| 12 | The user book pages `test_lab_sdk.qmd` and `test_lab_rationale.qmd` are rewritten after the design | TL-D | D-1260 |
| 14 | Code that may move to `libs/utils` to be reused (the type guess, the slug rule, the delimiter rule; lab_revision GUIDE 7.17): an open reuse review, not a retirement | task UTILS-REUSE-REVIEW-1 (`.claude/tasks/tasks.md:280`) | `lab_revision/GUIDE.md` 7.17 |
| 15 | BP-S12d (BLUEPRINT "New recipe from data files") | none: its task line exists (`.claude/tasks/tasks.md:78`, `[sonnet/high]`, open) and holds the type rule of section 13, the replacement of the name guess and the 100-row sample of `utils.field_suggest`, and "no `sample_id` in the code" | round 4 design section 14 |
| 13 | Findings of the review of 2026-11 that no design text answers in words: the id column of an anonymised file is renamed `anon_<column>` and the tool says so (`libs/test_lab/src/test_lab/anonymiser.py:226`); two sheet names that make one file name are not covered by the tests of section 15 | TL9, TL-W, TL4 tests | `lab_revision/GUIDE.md` section 5 items 4 and 33 |

## 19. Open for Eve

Added with the first screen (TL9a, 2026-12-20; the agent decided none of them, each changes what she sees or how she decides):

- **The look of the first screen** (her reading is the condition for building the rest, item 284.8): the three panels, the words of the steps, the "Earlier tools" fold, the order of the buttons. The questions are in `tmpAI/reports/testlab_first_screen_for_eve.md`.
- **Step 6 can be opened while items are open** (it then says what is open and its button is off). The alternative: the step stays off until every item is decided. The first shows the reason; the second shows less.
- **"Apply to every item of this kind"** uses the first suggestion of each item and lists them first; the wording and the rule are still open (section 6.1, PROVISIONAL).
- **The old right panel of the frame** still lists the five old tools next to the new screen, until TL10.
- **A check that was not made** (similar spellings, too many ids): it is said and Write stays open. Alternative: Write stays off until she has read it. (Corrected after the review; PROVISIONAL.)
- **A typed value that is the id of another sample:** the first press says it and the second counts. Alternative: refuse it, or type-the-id-again confirmation. (Corrected after the review; PROVISIONAL.)
- **Limits of the screen** (no cap on the size or number of files; copies in the system temporary folder): options in `tmpAI/reports/testlab_screen_fix.md`, nothing built.
- **The group sentences** of the shared library differ in small words from the approved texts 6 to 9 (section 16.3); change the library (and HOME with it) or the approved text?

Earlier:

Where the earlier open points stand (each is a design choice inside decisions of Eve, or goes to her reading in TL-W; none is an inconsistency between decisions):

- **The three forms D-1187 left to the design** (dummy columns made from a list of names, "Put the real ids back", the recipe-id check in TEST_LAB): agent design, PROVISIONAL, inside D-1187 (the functions stay), D-1181 (no role from a name), D-1175 (id fixes live in files, not in recipe steps) and D-0923 (the same check later from TEST_LAB). The forms are in sections 8, 9 and 11.
- **The folder name `app/testlab/`:** agent design, PROVISIONAL (it follows `app/blueprint/` and `app/shared/`, D-1136, D-1137; already in the boundary test).
- **"Save my choices so far":** agent design, PROVISIONAL; it writes no copy and changes no result (consistent with D-1179, D-1180, D-1220).
- **The type rule of section 13:** agent design, PROVISIONAL, inside D-1188 (her principle: leading zeros "and similar cases" as text; the recipe maker may change it); it is BLUEPRINT's.
- **The weak kind "one id inside another" (`S001` and `S001_R1`) and the wording of the bulk decision per kind** go to Eve in her TL-W reading (the matches are already listed as "possible, check" by D-1254, D-1161, D-1193; the bulk decision never covers similar spellings, D-1193).
- **The flag in `standalone` and `demo-vetinst`:** D-1288 makes `demo-vetinst` a `web-demo` variant (`web-demo-vetinst`) and makes `standalone`, `qa` and the other sets test sets owned by the agents; it does not say the flag is off. TEST_LAB is off in those two files today (`standalone.yaml:18`, `demo-vetinst.yaml:16`); CONFIG-REVIEW-1 reviews the sets.
- **The three ideas of the review:** parked BLUEPRINT wishes, NOT DECIDED, with no build path; the row stays in section 18 (point 11).

## 20. Built differs

| # | Where | Decided or documented | Built |
|---|---|---|---|
| 1 | The screen | one screen with the entries of section 4 (`app/testlab/`) | built in part (TL9a, section 16.3): the entry "Prepare and check files" without step 5. The old screen of five tools still stands, folded under it as "Earlier tools" (and its right panel still lists the five old tools): `app/handlers/test_lab_handlers.py:58` (ID reconciliation), `:319` (scaffold), `:540` (synthetic), `:689` (anonymiser), `:884` (reformatter); none of them uses `reading`, `cleaning` or `assistant`; `app/src/server.py:29, 127, 208-209` wires `TestLabStudio` |
| 2 | The module of the decisions | design 3.1 put them in `cleaning` | they are in `libs/test_lab/src/test_lab/assistant.py` (`Run` at `:469`, `write` at `:979`); `cleaning.py` holds the findings |
| 3 | The version of the rules of `value_variants` | the design said `RULES_VERSION = 1` | `libs/utils/src/utils/value_variants.py:42` is 3 (TL1b, D-1201) |
| 4 | The release | TEST_LAB on in the release (D-1185) | `release/app_features_release.yaml:13` is `test_lab_enabled: false`; developer and qa are on (`config/app_features/developer.yaml:16`, `qa.yaml:30`) |
| 5 | The Data Import hint | "Test Lab converts it to UTF-8" only where TEST_LAB is offered (D-1190) | it is shown with the flag on (`app/shared/file_check.py:47`), while the screen that offers the conversion (section 4) is not built: the new `reading` is wired to no screen |
| 6 | Boundary exception | `test_lab` imports only utils | `app/tests/test_import_boundary.py:53` still lists `id_reconciliation` and `ingestion` as the named exception; `libs/test_lab/src/test_lab/*.py` imports neither; `app/handlers/test_lab_handlers.py` imports `id_reconciliation` (lines 135, 174, 215, 280, 285, 439) |
| 7 | A column role from a name | no role from a name (D-1181) | built for the new scaffold (BP-S12d): `libs/utils/src/utils/field_suggest.py` marks no id by name and reads every row (`read_text_table` :77, `suggest_type` :94); the OLD scaffold keeps its own `ENTITY_ID_NAMES` (`libs/test_lab/src/test_lab/bootstrapper.py:22`, `fields_of` :67) and `join_key: str = "sample_id"` (`libs/test_lab/src/test_lab/scaffolder.py:40`) until TL10; `app/handlers/test_lab_handlers.py:341, 423, 425` still write `sample_id` |
| 8 | The seed of dummy data | a generator made from the seed | `libs/test_lab/src/test_lab/aqua_synthesizer.py:86-87` sets the global seed of the process |
| 9 | The anonymiser on the screen | the new anonymiser on the prepared copies | the old screen calls `Anonymiser` for one file (`app/handlers/test_lab_handlers.py:790`) |
| 10 | The reformatter | replaced by `reading` | `reformatter.py` stays and the old screen calls it (`app/handlers/test_lab_handlers.py:970`) |
| 11 | The records | ADR-084 sections 2 and 6 superseded (section 5 kept, 6.8); `rules_test_lab.md` sections 2, 4, 5 rewritten | `rules_test_lab.md` and ADR-084 still describe the pairwise engine, the scaffold in TEST_LAB and `sample_id`; the user book pages `test_lab_sdk.qmd` and `test_lab_rationale.qmd` still name the retired extractor, the scaffold and the "developer or qa only" gate |
| 12 | The contract | "Test Lab (developer app features only)" | the sentence in `ui_implementation_contract.md` section 10 contradicted D-1158; the contract was reduced to rules on 2026-12-12 (D-1260) and the sentence is gone |
| 13 | The code pointers to the study | `@deps` and docstrings name `.claude/design/studies/testlab_2026-12/round4/design.md` sections | 19 lines in `libs/` and `app/` name the study; they follow this page when the study is deleted (D-1255) |
| 14 | The handoff | TL2 waits for Eve | `.claude/logs/handoffs/handoff_active.md:32` lists TL2 under "item 144", which D-1205 answered |
| 15 | Old page text | six tools built and wired, 94 tests | replaced by this page |
| 16 | The names the writer makes | names in NFC, length checked (D-1283, D-1165) | `libs/test_lab/src/test_lab/assistant.py:991` and `:1038` make the name from the name read plus `.tsv`, with no NFC step and no length check |
| 17 | HOME's warning | every kind of the shared check, with the similar-spelling and Excel-date kinds in `value_variants` (D-1287) | built in TL2: `value_variants.py` (`HOME_KINDS`, `similar_pairs`, `excel_date_groups`), `id_completion.py`, `app/modules/id_warning.py` |
| 18 | A code comment | the rule that bulk is refused when two groups share a value is a design detail | fixed in TL2: `libs/test_lab/src/test_lab/assistant.py:34` and its closing paragraph call it a design detail; `:621` does not cite question 144 |

## 21. Proposed ledger marks (not made here)

NEW lines naming the old numbers; the ledger is edited by its owner only.

| # | Mark | Old numbers |
|---|---|---|
| 1 | The design of the TEST_LAB user space lives in `.claude/design/spaces/TEST_LAB.md`; the study round 4 is replaced by it | D-1147 to D-1196, D-1201, D-1202 cite the study as source |
| 2 | ADR-084 section 6 ("ID cleaning steps baked into `tier1:`") is replaced by D-1175; section 2 by D-1147, D-1160, D-1175, D-1187; section 5 (single key) is kept (6.8) and its n-way line replaced by the set check; sections 1, 3 and 4 stand | ADR-084 |
| 3 | The statement of D-0602 that the LAB "for now stays in developer" is reconsidered by D-1158 for TEST_LAB as a whole (the conversion of Excel stays TEST_LAB's, D-0602 and D-1162) | D-0602, D-1158 |
| 4 | The rule of `rules_test_lab.md` section 1 that only named files persist is read with D-1179, D-1180, D-1220 and D-1253: the decision record and the log of a run are files the user holds | D-1179, D-1180, D-1220, D-1253 |
| 5 | Eve read and approved the texts 1 to 18 of section 4.3 on 2026-12-12 (TL-W parts 1 to 3); ledger line D-1289 | the words of the TL-W task |
| 6 | ADR-068 (the library `libs/test_lab/`, the rename to `TestLabStudio`), ADR-056 decisions 1, 2 and 4 (the banner, the name "Test Lab", the right panel) and ADR-052-6 (the nav pill) are carried in sections 3.5 and 14; the ADR log may drop them with the rest of its TEST_LAB text (D-1259) | ADR-068, ADR-056, ADR-052 |

## 22. Sources consolidated

| Source | Checklist (`.claude/design/consolidation/test_lab/`) |
|---|---|
| `.claude/design/spaces/TEST_LAB.md` of 2026-05-05 (old text) | `TEST_LAB.md.md` |
| `.claude/design/studies/testlab_2026-12/round4/design.md` (revision 3) | `round4_design.md.md` |
| the other files of `studies/testlab_2026-12/` (00, 01, round 1 to 3, the briefs, README, the Unicode study, the data-matching study) | `studies_testlab_other.md` |
| `.claude/design/lab_revision/` and its `prior_work` | `lab_revision.md` |
| `.claude/design/exploration/2026-11-18_test_lab_review.md` | `exploration_2026-11-18_test_lab_review.md.md` |
| `.claude/rules/rules_test_lab.md` | `rules_test_lab.md.md` |
| ADR-084 and the other ADRs that name TEST_LAB (ADR-052, 056, 068, 073) | `architecture_decisions.md.md` |
| `.claude/design/developer_workflow.md`, `functionality_dependency_map.md` section 8, old `ui_implementation_contract.md` sections 10 and 11d (now `HOME.md` section 16 and `app_features_scoping_guide.md` sections 2 to 4) | `design_and_contract_pointers.md` |
| `docs/workflows/test_lab_sdk.qmd`, `docs/appendix/test_lab_rationale.qmd` (user book, follows the design, D-1260) | `docs_pages.md` |
| the inventory `tmpAI/reports/design_inventory_B_bp_gallery_testlab.md` (section TEST_LAB) | `design_inventory.md` |

The elements of `.claude/rules/rules_test_lab.md` (the file is edited by task CONSOL-RULES-SPLIT, not here): prohibition 1 (no Shiny in the libraries): design, copied to section 3.3 and "agent rule: stays"; 2 (the synthetic config is not a recipe): design, copied to section 2, "agent rule: stays"; 3 (no composite key from TEST_LAB): design, section 6.8 (the scope of one run) and section 13 (the scaffold left), "agent rule: stays" for the scope boundary; 4 (no analysis groups from the bootstrapper): design, section 12.4 (moved to BLUEPRINT); 5 (no peer import in `id_reconciliation`): goes with the library (section 12.3); 6 (no ghost state): design, section 2; 7 (no UI without the flag): design, section 14; 8 (no `sys.path`): agent rule, stays; section 1: design, section 2; section 2: design, sections 3.2 and 12.3 (the library retires); section 3 (firewall): design, section 2; section 4 (bootstrapper scope): design, section 12.4; section 5 (single key): design, section 6.8; section 6 (Two-Category Law): design, section 3.3; section 7 (gate): design, section 14; section 8 (file layout): design, section 3.1; sections 9 and 10 (debug protocol, audit greps): agent rule, stays (the greps to be updated when the library retires).

The points of ADR-084 (kept in the ADR log until it is removed, D-1259): 1 stateless toolbox, kept, section 2; 2 `libs/id_reconciliation` as a library, superseded by D-1175 and D-1187, section 12.3; 3 pattern helper in `libs/utils/src/utils/id_patterns.py`, superseded by `value_variants` (section 3.4); 4 the config is not a recipe, kept, section 2; 5 single-key boundary, kept in section 6.8 (its n-way line is replaced by the set check, D-1147, D-1160); 6 the scaffold with ID steps baked in, replaced by D-1175 and D-1163, sections 12.4 and 13; the "implementation decisions locked 2026-05-22": `rapidfuzz` token-set replaced by D-1187 and section 6.7, no reuse caching replaced by D-1180 and D-1220 (reuse asked on a given record), `reconciler.py` migration done. ADR-068 (the library `libs/test_lab`, the absorbed modules, the rename from `dev_studio`), ADR-056 (the banner, the name "Test Lab", the right panel) and ADR-052-6 (the nav pill) are carried in sections 3.5 and 14; ADR-073 (the sidebar slots) is HOME's and the registry's.

## 23. Not in this page

- Matching rules, look-alikes, trimming, encodings, the check of one file: `.claude/design/data_matching.md`.
- Completion of the ids: `.claude/design/data_engine.md`.
- The TEST_LAB switch and the deployments: `.claude/design/app_features_scoping_guide.md`.
- Recipe format: `.claude/design/recipe_format_spec.md`.
- HOME's side of every hand-over: `.claude/design/spaces/HOME.md`.
- BLUEPRINT's "New recipe from data files": `.claude/design/spaces/BLUEPRINT.md` (D-1163, D-1181).
- The how-to of the tools for a user: the user book (`docs/`), which follows this design.
