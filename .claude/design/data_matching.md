# Data matching

Status: consolidated 2026-12-12 (task CONSOL-DATA-MATCHING; ledger D-1255 to D-1262). This is the ONE page of data matching: ids that look alike, trimming, text encodings, the check of one file as table data, id patterns, and the characters of Nordic names. It is shared by HOME, which warns, and TEST_LAB, which fixes. Where it differs from an older text, this page wins (D-1259).

How to read it. "Decided" means a ledger line taken by Eve (the D-number is given). "Built" and "not built" are stated only where I have file:line evidence from `dev` at b39ab226. PROVISIONAL is kept where the sources keep it. "Built differs" marks a place where the code is not what is decided. A question that no ledger line answers is under "Open for Eve" with its sources side by side (D-1262).

## Not in this page

| Topic | Where it is |
|---|---|
| The completion of the ids (the lines added for an id that a table lacks, the marker column, the three id checks, the id log) | `data_engine.md` section 3 |
| The id log and the audit log as session files | `session_register.md` |
| The recipe keys `strip`, `null_values`, `completion` as written in a recipe | `recipe_format_spec.md` |
| What HOME shows for ids (the red warning block, "I have read this", the export line) | `spaces/HOME.md` section 19 |
| TEST_LAB as the user sees it (panels, the Excel conversion tool, the anonymiser, dummy data, the batch stacking tool, the change table screens) | the TEST_LAB document (planned CONSOL-TEST-LAB; until then `spaces/TEST_LAB.md` and the round 4 design) |
| The Data Import panel (assigning files, the all-or-none Apply, the copies) | `spaces/HOME.md` and `session_register.md` |
| The scaffolder that writes a recipe from files | BLUEPRINT (D-1163) |

## 1. Purpose and rules that hold everywhere

The app reads files written by pipelines and by people. Two ids that a person reads as one sample can be two different strings (a capital, a space, an invisible character, a decomposed accent). The app never decides they are the same.

| Rule | Source |
|---|---|
| HOME expects clean data. It never changes an id and never cleans data. It warns and refuses a FILE that cannot be read | D-0593 to D-0597, D-0946, D-0951, D-0996, D-1178 |
| The only trimming in HOME is the recipe's own `strip`; the user's own typed filter values are trimmed (see 4) | D-0996, D-0952, D-0626 |
| TEST_LAB holds the full checks and writes corrected COPIES of files. The user's own files are never overwritten | D-0596, D-1161, D-1162, D-1175, D-1179 |
| Ids that look alike are never merged by the app. The user decides each group; "keep separate" is a decision | D-1161, D-1179, D-1239 |
| A strong kind is a probable same id ("same"); a weak kind is "possible, check" and carries its risk in words | D-1161, D-1254 |
| One detector and one look-alike function serve HOME and TEST_LAB; there is no second definition | D-1161, D-1162, D-1190 |
| All TEST_LAB output is UTF-8 | D-1164 |

Words. An **id** is the value of an entity id column. A **look-alike group** is two or more distinct strings that a rule reads as one. A **kind** is the rule that made a group (capitals, invisible, and so on). A **set check** is the comparison of the id sets of several files.

## 2. Ids that look alike: the function

One function does the grouping, `utils.value_variants` (`libs/utils/src/utils/value_variants.py`, 281 lines; D-1161). It is pure and has no Shiny and no file access. It returns groups; it never merges them and never writes.

| Kind | Strength | What it finds | Source |
|---|---|---|---|
| `INVISIBLE_OR_FORM` | strong | an invisible character, a byte-order mark, a non-breaking or other odd space, or Unicode forms of one text (decomposed against composed accents) | D-1161, D-1201 |
| `CAPITALS` | strong | the same letters with other capitals | D-1161, D-1201 |
| `DASH`, `SEPARATOR_KIND` | medium | another dash, another separator character | D-1161 |
| `SEPARATOR_MISSING`, `LEADING_ZEROS`, `AFFIX` | weak | a missing separator, leading zeros, a prefix or suffix | D-1161, D-1254 |

How it works, as built (`value_variants.py`): strongest kind first (`:42` `RULES_VERSION = 3`); capitals are compared after NFC normalisation with `lower()`, not `casefold` (D-1201); NFKC is never used; a group is never merged; `variant_groups`, `cleaned`, `spelled` and `group_sentence` are the public pieces; each weak kind has a risk sentence ("check before you choose") (D-1254); `STRIP_SET` is the 25 code points that Polars `str.strip_chars()` removes, so that "what HOME's strip removes" and "what TEST_LAB trims" are one definition.

HOME's share is `HOME_KINDS = (INVISIBLE_OR_FORM, CAPITALS)` (`value_variants.py:53`; D-1178): HOME warns of the strong kinds only. TEST_LAB shows every kind. The version number `RULES_VERSION` is written into what TEST_LAB records so that a change of rules is visible (D-1161).

### 2.1 HOME's warning

Decided: HOME warns, in the id warning of `spaces/HOME.md` section 19, with ONE line per kind of detection (D-1205). It points to TEST_LAB only where the deployment offers it; otherwise it says to correct the ids at the source. HOME warns and never changes (D-1178, D-0996). A warning blocks nothing (D-0581).

Built differs: NOT built. HOME's id check (`libs/utils/src/utils/id_completion.py`) does not import `value_variants` and groups no look-alikes. The task is ID-LOOKALIKE-WARN-1 (`.claude/tasks/tasks.md:119`; slice TL2). `current_limits.md` row 22 says it plainly: HOME neither warns nor refuses on look-alikes. HOME's repeated-id check of the metadata (D-0775, D-0828) sees only equal strings.

## 3. TEST_LAB: the set check and the cleaning

Built on `dev` (modules `libs/test_lab/src/test_lab/{cleaning,assistant,reading,change_tables,anonymiser}.py`; slices TL1 to TL8 in `tasks_archive_2026_12.md`). The user sees these in the TEST_LAB document; this page holds the matching rules.

| Rule | What it says | Source |
|---|---|---|
| Set check | Compares the id sets of the files and informs. A helper suggestion is accepted by one click. It replaces the pairwise engine as the scope of id work | D-1147, D-1160 |
| Dummy data | The same id set in every file of a dummy set | D-1159 |
| Join key | Data-agnostic: no name such as `sample_id` is assumed | D-1181 |
| Inside-value kinds | Kinds inside a value (invisible, odd spaces, forms) are ticked by default; the user can untick | D-1186, D-1192 |
| Similar spellings | Found with `difflib` at a ratio of 0.75 (`SIMILAR_THRESHOLD`), capped at 2,000,000 comparisons (`SIMILAR_CAP`); always listed, never merged | D-1187, D-1193 |
| Trim | Every cell end is trimmed | D-1176 |
| Corrected copy | Written only when every group is decided; "keep separate" counts as a decision | D-1179 |
| Id change table | Every change is listed in a table; replay asks first, a revert is possible, one run of a replay is expected | D-1180 |
| Type suggestion | Leading zeros are met with a text suggesting the string type | D-1188 |
| Weak kinds | "possible, check", with the risk sentence | D-1254 |
| Batch stacking | Look-alikes are listed, never merged; weak ones "possible, check"; the check after stacking is optional (order E) | D-1239, D-1247 replaced in part by D-1254, D-1228 |
| Anonymiser | Keyed hash of an id; personal columns can be merged | D-1194, D-1202 |
| Excel items | Shown-against-stored values, dates written YYYY-MM-DD, headers shown at the trim, `.xls` converted, example-data file on request | D-1189, D-1195 |

Id fixes are made in file COPIES and never as recipe steps. A tier-1 rename would leave the sample twice, because the completion of the ids runs before tier 1 (round 4 design, F1; D-1175 reconsiders the part of ADR-084 section 6 that baked id steps into tier 1).

Built differs: TL2 (HOME's warning), TL7 (`test_lab.dummy`), TL9 (the converter `app/testlab/`) and TL10 (retirements) are not built. The Data Import hint "Test Lab converts it to UTF-8" is shown when `test_lab_enabled` is on (`app/shared/file_check.py:47` `TEST_LAB_WAY_OUT`), but the converter does not exist yet, so the hint is untrue until TL9 (task TL9-HINT-TRUE). The release feature file keeps TEST_LAB off.

## 4. Trimming

| Where | What happens | Source |
|---|---|---|
| A recipe field with `strip: true` | The reader removes the spaces at both ends: the 25 code points of Polars `strip_chars()` (`libs/ingestion/src/ingestion/declared.py:117`). Nothing else is removed. A non-breaking space INSIDE a value stays | D-0952, D-0996; `current_limits.md` row 17 |
| What the user types in a filter | Leading and trailing spaces are removed before the value is stored or compared (`app/modules/t3_audit_engine.py:380` `trim_typed`); a value picked from the list is never trimmed | D-0626 |
| TEST_LAB | Trims every cell end, in the corrected copy only | D-1176 |
| HOME on an id | Never changes it. A space the recipe does not strip stays in the id | D-0996, D-1178 |

## 5. Characters inside a value

TEST_LAB lists the unusual characters inside values (zero-width characters, a byte-order mark, a non-breaking or other odd space, a decomposed accent) with their Unicode names, in the change table (round 4 design 5.8; D-1186, D-1192). The kinds are ticked by default; the user decides. HOME does not remove them: the recipe's `strip` does not see inside a value (`current_limits.md` rows 17 and 22).

## 6. Text encodings

| Point | What is decided | Source |
|---|---|---|
| UTF-8 is the encoding the app reads | HOME reads UTF-8 only. A file that is not UTF-8 is REFUSED, with the encoding named (not only warned) | D-1164, D-1177 replaced in its HOME part by D-1190 |
| Words of the refusal | A file that looks like UTF-16 is named so. Windows-1252 or Latin-1 text gives the byte position, the LINE of the first bad byte and how that line reads in Windows-1252 | D-1190, TL3 |
| The way out | "Save the file as UTF-8 text (tab-separated) and upload it again; the app does not convert files." Where the deployment offers TEST_LAB (`test_lab_enabled`) it adds that Test Lab converts it | D-1190, D-1185 |
| One detector | `utils.text_encoding` (`libs/utils/src/utils/text_encoding.py`: `detect`, `decode_failure`, `line_reading`, `preview`, `propose`). HOME's ingestion calls it (`libs/ingestion/src/ingestion/ingestor.py:132` `check_text_encoding`, raising `NotUtf8Error`); TEST_LAB calls it through `libs/test_lab/src/test_lab/reading.py` | D-1162, D-1190 |
| TEST_LAB | Detection only PROPOSES; the user names the encoding; the output is UTF-8 | D-1164 |
| Mac Roman | Not supported; a known limit | D-1199 |

Known limits of the detector, as built: Latin-1 and Windows-1252 differ only in the bytes 80 to 9F, so a text without them is read as Windows-1252; the bytes 81, 8D, 8F, 90 and 9D are refused in Windows-1252; UTF-16 without a mark and without ASCII is not recognised; an incomplete UTF-8 sequence at the end of the file is not seen by `detect`. A file with CR-only line endings is read as one line, without a message (`current_limits.md` row 15; Built differs from "no silent error").

Built: the HOME refusal and the shared detector (TL3, commit 45e4b8f4; tests `app/tests/test_data_import_not_utf8_hint.py`, `test_data_import_not_utf8_browser.py`). The app's own text reads (53 `open`/`read_text`/`write_text` calls in 26 files) are made `encoding="utf-8"` on branch `task/nordic-chars` (commit d577959e, task ENCODING-UTF8-READS; guard test `app/tests/test_text_io_has_encoding.py`); not merged on `dev` at the time of writing.

## 7. The check of one file as table data

`app/shared/file_check.py` (180 lines; TL6, D-1137, D-1162) holds `check_file`, `FileCheck`, `table_kind`, `reason` and `say`. It is the part of the Data Import check that depends on no session; HOME's Data Import (`app/modules/data_import_check.py:48,252`) and TEST_LAB call it.

| Check | Source |
|---|---|
| The format by name: `local_tsv` takes `.tsv`, `local_parquet` takes `.parquet` (a `.txt` is refused though its content could be read) | D-1000 |
| The WHOLE file is read once by the ingestion (`ingest_file`): a row too long or too short, a quote never closed, a byte that is not UTF-8, a value that does not fit its type | D-0035, D-0965, D-1190 |
| An entity id repeated in the metadata file is refused, with the ids and their file lines | D-0775, D-0828 |
| HOME's own session rules (identical metadata, files that share a file, the ids of a metadata update, the copy) stay HOME's, passed in as the hooks `before_read` and `after_read` | D-1137 |

Tests: `app/tests/test_file_check.py`. The refusal is of the FILE, never of the recipe (D-0763).

## 8. Id patterns and reconciliation primitives

| Piece | State | Source |
|---|---|---|
| `libs/utils/src/utils/id_patterns.py` (`detect_patterns`, `apply_pattern`, `suggest_regex`, `PatternSuggestion`) | Built. Imported only by `libs/id_reconciliation`; ADR-084 section 3 said BLUEPRINT's Join Designer would share it; no such importer exists | ADR-084; Built differs |
| `libs/id_reconciliation` (`core.py`, `matcher.py`, `pattern_detector.py` shim, `recipe_steps.py`, `id_transformation.py`) | Still present and used by `app/handlers/test_lab_handlers.py` and `app/modules/test_lab_studio.py`. Decided to retire: three duplicate pieces go (D-1175); every function is kept with a named successor and the old modules are removed after the successors' tests pass (D-1187; task TL10) | D-1175, D-1187 |
| `reformatter.py`, `extractor.py`, `aqua_synthesizer.py` of `libs/test_lab` | Still present; retired the same way (TL10) | D-1187 |
| The scaffolder | One scaffolder, in BLUEPRINT | D-1163 |
| Scope of one run | ADR-084 section 5 says one key column per file and that composite keys and joins stay BLUEPRINT's. The pairwise matching is replaced by the set check (D-1147, D-1160). No ledger line confirms the single-key part (see Open for Eve) | ADR-084; D-1147, D-1160 |
| Stateless toolbox | TEST_LAB keeps no state beyond a run; only named files the user saves persist | ADR-084 section 1 (kept) |

## 9. Nordic letters (Norwegian, Swedish, Danish, Finnish names)

Decided (D-1177): the app must handle names such as "Åse", "Ørsted", "Ærø" in data, ids and labels. HOME's part of how a non-UTF-8 file is met is replaced by D-1190 (section 6). In a UTF-8 file the letters are read as they are; a decomposed accent is a look-alike kind (section 2).

Tests, on branch `task/nordic-chars` (commit 2bbae0d3; not merged): `app/tests/test_nordic_chars.py`. 26 passed and 2 failed as expected before the encoding fix; after it 29 passed and 1 stays an expected failure, the table-id defect below (builder reports `tmpAI/reports/nordic_chars_builder.md`, `encoding_utf8_builder.md`). Three limit rows were added to `current_limits.md` on that branch. Not run: checks that need Windows or macOS (NTFS paths, upload names in decomposed form from macOS, real Excel Windows-1252 bytes).

Two defects are not decided (see Open for Eve): a table id with a Nordic letter passes the recipe check but its default marker `<id>_not_in_original_data` must be ASCII (check E06); the export bundle label is cut to `[A-Za-z0-9_-]` (`app/handlers/export_handlers.py:1141, 2759`), so "Åse" and "Øse" both become `_se` and collide.

## 10. Excel damage to ids

Excel turns some ids into dates or numbers (`2-Sep`, `1.23457E+11`, `44806`), cuts a number at 15 digits and drops leading zeros. HOME does not detect this (`current_limits.md` row 24). TEST_LAB's Excel items (D-1189, D-1195) show the shown value against the stored one and write dates as YYYY-MM-DD; the tool itself belongs to the TEST_LAB document. Built differs: the converter is not built (TL9).

## Open for Eve

| # | Question | Records, side by side | Agent reading |
|---|---|---|---|
| 1 | Table ids with Nordic letters: are table ids ASCII only, or is the marker made from a transliteration? | `FOR_EVE/QUESTIONS.md` question 161 (options a table ids ASCII, b ASCII marker from transliteration); no ledger line, task or answer decides (searched: ledger, tasks, handoffs, channel, QUESTIONS.md history) | Recommendation a |
| 2 | The export bundle label: keep the ASCII cut, transliterate, or keep the letters? | Question 162 (a keep, b transliterate, c keep letters); the rule is only in `ui_implementation_contract.md` section 7.2 and the code; D-0296 and D-1177 do not decide it | Recommendation b |
| 3 | ADR-084 section 5: one id column per file, composite keys stay BLUEPRINT's. Still decided? | ADR-084 text and ADR-082 Q5 only; D-1147 and D-1160 replace the pairwise matching with the set check but say nothing of keys | CONFIRM |
| 4 | Fate of `utils.id_patterns`: ADR-084 section 3 shares it with BLUEPRINT's Join Designer (not built); round 4 design 2.4 and 10.2 retire "the pattern code of id_reconciliation" | D-1187 names successors for functions but no line names `id_patterns.py` | CONFIRM: keep as the shared primitive, or retire |
| 5 | Does HOME's warning of "invisible look-alikes" (question 117, D-1178 option b) include a decomposed accent? | Question 117 names a zero-width space, a byte-order mark, a non-breaking space; the design (6.2) and task ID-LOOKALIKE-WARN-1 put NFD and NFC in `INVISIBLE_OR_FORM` | CONFIRM the agent reading |

MISSING LEDGER LINE: none found. D-1189 points a to g are recorded in the ledger by reference to question 133, whose text is only in the git history of `FOR_EVE/QUESTIONS.md`; that is a note, not a missing decision.

## Built differs

| Where | Decided or documented | Built |
|---|---|---|
| HOME's look-alike warning | D-1178, D-1205 | not built (`id_completion.py` does not use `value_variants`); task ID-LOOKALIKE-WARN-1 |
| Data Import hint "Test Lab converts it to UTF-8" | D-1190, D-1185 | shown when `test_lab_enabled`, but no converter (TL9; task TL9-HINT-TRUE) |
| Retired modules | D-1175, D-1187 | `libs/id_reconciliation`, `reformatter.py`, `extractor.py`, `aqua_synthesizer.py`, `utils.id_patterns` still present (TL10 not built); `libs/id_reconciliation` still in root `pyproject.toml:56` |
| `rules_test_lab.md`, ADR-084, `spaces/TEST_LAB.md`, docs pages `test_lab_rationale.qmd`, `test_lab_sdk.qmd`, `developer_workflow.qmd`, `debugging_pipelines.qmd`, `developer_how_to.qmd` | pairwise engine, id steps baked into tier 1 | stale: replaced by D-1147, D-1160, D-1175, D-1187; record work (task TL-D) |
| `utils.id_patterns` shared with BLUEPRINT | ADR-084 section 3, `rules_test_lab.md` 2c | no importer in `blueprint_arch` |
| Own text reads as UTF-8 | task ENCODING-UTF8-READS | built on `task/nordic-chars`, not on `dev` |
| CR-only line endings | no silent error (D-0050) | read as one line without a message (`current_limits.md` row 15) |

## Proposed ledger marks (not made here)

D-1177 "HOME warns" replaced in part by D-1190 (D-1190's relation already says it); D-0707 reconsidered in part by D-1186; D-1247 replaced in part by D-1254 (already marked); ADR-084 sections 2, 5 and 6 superseded in part by D-1147, D-1160, D-1175, D-1187 (record work).

## Sources consolidated

Each source has a checklist in `.claude/design/consolidation/data_matching/<source file name>.md`. A source is deleted only when its checklist says complete (D-1258); here no source is deleted.

| Source | Checklist |
|---|---|
| `studies/testlab_2026-12/round4/design.md` | `round4_design.md.md` |
| `studies/testlab_2026-12/round3/data_matching_study.md` | `data_matching_study.md.md` |
| `studies/testlab_2026-12/unicode_nordic_study.md` | `unicode_nordic_study.md.md` |
| `studies/testlab_2026-12/00_scout_decided_state.md`, `01_function_inventory.md` | `studies_scout_inventory.md.md` |
| `studies/testlab_2026-12/{architect,scientist,user,review_sonnet}.md`, `round2/*`, `round3/review_sonnet.md`, `round4/review_sonnet.md` | `studies_panels_and_reviews.md.md` |
| `spaces/TEST_LAB.md` | `TEST_LAB.md.md` |
| `.claude/rules/rules_test_lab.md` | `rules_test_lab.md.md` |
| `.claude/rules/rules_data_analysis_recipe_structure.md` | `rules_data_analysis_recipe_structure.md.md` |
| `.claude/rules/ui_implementation_contract.md` | `ui_implementation_contract.md.md` |
| `.claude/knowledge/architecture_decisions.md` (ADR-084) | `architecture_decisions.md.md` |
| `developer_workflow.md`, `current_limits.md` | `developer_workflow_and_current_limits.md.md` |
| `docs/` pages on the TEST_LAB id tools and encodings | `docs_pages.md.md` |
| `tmpAI/reports/nordic_chars_builder.md`, `encoding_utf8_builder.md` | `builder_reports.md.md` |
