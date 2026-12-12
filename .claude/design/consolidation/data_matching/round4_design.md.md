# Checklist: `.claude/design/studies/testlab_2026-12/round4/design.md` (matching parts)

**Complete for its matching part: yes.** Method: the whole file (816 lines) read; the sections 4, 5, 6, 10 and 11 are dispositioned element by element, the others by section. The rows that went to the TEST_LAB document are closed: each names the section of `.claude/design/spaces/TEST_LAB.md` that carries it (task CONSOL-TEST-LAB, D-1258); the full checklist of this file for the TEST_LAB page is `consolidation/test_lab/round4_design.md.md`. The study stays as study evidence until its push is verified (D-1255).

| Line(s) | Element | Disposition |
|---|---|---|
| 188 | Section 4 title: reading files, formats and encoding | data_matching.md section 6 |
| 190-191 | 4.1 text inputs: `.tsv`, `.txt`, `.csv`, separator named, quote as HOME's reader | data_matching.md section 6 (input formats); the file-preparation step is carried in TEST_LAB.md sections 5 and 6 |
| 192 | 4.1 `.xlsx`/`.xlsm` by openpyxl, one sheet per table, empty sheet said (fixes F7) | data_matching.md section 6 (input formats); the sheet choice screen is carried in TEST_LAB.md sections 4 and 5 |
| 193 | 4.1 `.xls` by fastexcel (D-1189 d), what an `.xls` cannot give, declared in pyproject (Q4) | data_matching.md section 6; the dependency and the whole-number items are carried in TEST_LAB.md sections 5 and 6 (D-1195) |
| 194 | 4.1 Parquet is not an input of the conversion (D-0602) | data_matching.md section 6 |
| 197-199 | 4.2 the user names the encoding; the proposal from `utils.text_encoding`; BOM, UTF-8, first bad byte with line, Windows-1252 reading; Latin-1 against Windows-1252 differ at 80-9F | data_matching.md section 6 |
| 200-202 | 4.2 strict decode; mixed encodings refused; every output UTF-8; the Unicode study | data_matching.md section 6 |
| 205-207 | 4.3 Excel cells to text rule (D-1189 b, c): whole numbers, dates YYYY-MM-DD, shown against stored, more than 15 digits, change table | data_matching.md section 6 (the cell rule) and section 10; the tool's change table is carried in TEST_LAB.md section 6 |
| 209-213 | 4.4 line numbers; quoted line breaks; Excel row; test against HOME's read | data_matching.md section 6 (input formats, last paragraph) |
| 215-216 | Section 5 title and source list | data_matching.md section 3 |
| 217-238 | 5.1 the table of what is automatic and what the user decides (decode, BOM, CRLF/CR, trim, header trim, inside spaces, empty rows, 5.8 kinds, Unicode form, capitals and other kinds, similar spellings, line break in a cell, repeated metadata id, decimal comma, Excel items, text decoded twice, header against `original_name`, information-only items) | data_matching.md section 3.1 (every row; the row 'empty rows' and 'decimal comma' there are listed with their sources; their screens are carried in TEST_LAB.md sections 4 and 6) |
| 240-244 | 5.2 items and groups: group against finding of one; groups never merge | data_matching.md section 2 and 3.1 |
| 246-258 | 5.2 the kinds table with examples and strengths; `\u00d8`/`\u00f8` grouping; D-1201 | data_matching.md section 2 (kinds with examples) |
| 259-261 | 5.2 which values are compared; suggestions order; bulk; order of items; re-check after decisions | data_matching.md section 2 (which values) and 3.3; suggestion order, bulk, re-check and item order are carried in TEST_LAB.md section 6 |
| 263-276 | 5.3 decisions table and the decision log, Undo | data_matching.md section 3.3 (short); the screen is carried in TEST_LAB.md sections 4 and 6 |
| 278 | 5.4 when the copy is written (D-1179, D-1189 e) | data_matching.md section 3 (corrected copy) and 3.3 |
| 282-295 | 5.5 what is written: the copy, `changes.tsv`, `id_changes.tsv`, `decisions.yaml`, `report.txt`, `<recipe id>.data.yaml` on request (D-1189 f) | data_matching.md section 3.3 (names and purpose); the columns of each file are carried in TEST_LAB.md section 6 |
| 297-303 | 5.6 revert and replay (D-1180), SHA-256 matching, one run expected, same files same bytes, versions recorded | data_matching.md section 3 (D-1180 sentence) and 3.3; the screen is carried in TEST_LAB.md sections 4 and 6 |
| 305-311 | 5.7 headers (D-1189 a), decimal comma, repeats, Excel input, a group across files | data_matching.md section 3.1 (header, decimal comma, repeats) and 3.5 |
| 313-327 | 5.8 kinds of unusual spaces and invisible characters, the fix, the untick rule for ZWNJ/ZWJ | data_matching.md section 3.2 (the list, PROVISIONAL) |
| 329-334 | 5.9 similar spellings (D-1187, D-1193): compared ids, measure, token-sorted key, always listed, pair rules | data_matching.md section 3.4 |
| 336-340 | 5.10 id column and join key (D-1181) | data_matching.md section 3.5; `original_name` and `is_entity_id` belong to recipe_format_spec.md |
| 342-358 | 6.1 `utils.value_variants`: constants, `Member`, `Group`, functions, the key of the strongest kind, NFKC never | data_matching.md section 2 (public pieces); `RULES_VERSION = 1` in the design is stale (code 3) |
| 360-367 | 6.2 HOME's look-alike warning: how `build_report` and `report_lines` are to be extended, pointer by the app layer, frame-hash test, D-1205 one line per kind, measured on shipped recipes | data_matching.md section 2.1 (PROVISIONAL design) and Built differs |
| 369-375 | 6.3 HOME refuses non-UTF-8 and names the encoding; TL3 steps | data_matching.md section 6 |
| 377-395 | Section 7 usable in HOME (D-1162), no second rule | data_matching.md section 7 |
| 396-425 | Sections 8 and 9: dummy data, anonymise | carried in TEST_LAB.md sections 8 and 9; D-1159, D-1194, D-1202 named in data_matching.md section 3 |
| 426-429 | Section 10 intro: what D-1175 and D-1187 decide | data_matching.md section 8 |
| 430-436 | 10.1 retired by D-1175 (dummy-data command line, Excel extractor, the step that changes all ids) | data_matching.md section 8 (successor table) |
| 438-449 | 10.2 replaced inside TEST_LAB (exact match, patterns, overlap summary, many-to-many, match table, reformatter, AquaSynthesizer, scenarios) | data_matching.md section 8 (successor table for the matching ones); reformatter, AquaSynthesizer and scenarios are carried in TEST_LAB.md section 12 (what is retired and what replaces it) |
| 451-460 | 10.3 kept in a safe form (fuzzy, dummy columns from names, anonymiser hash, de-anonymising, recipe-id check, library as a whole) | data_matching.md section 8 (fuzzy, hash, de-anonymising, recipe-id check, library); dummy columns from names is carried in TEST_LAB.md section 8 (form PROVISIONAL, open point 1 of section 19); `utils.recipe_ids` belongs to recipe_format_spec.md |
| 462-472 | 10.4 moved to BLUEPRINT (scaffolder, bootstrapper) and the old screen | belongs to the BLUEPRINT document (D-1163); the old screen and TL9 are carried in TEST_LAB.md sections 4 and 12; data_matching.md section 8 names the move |
| 472 | Tombstones and records (TL-D): ADR-084 sections 2, 5, 6; `rules_test_lab.md`; docs pages | data_matching.md Built differs and Proposed ledger marks (citations repointed, D-1259) |
| 474-479 | 11 hand-over to HOME and BLUEPRINT; no Claude helper in TEST_LAB (D-1189 g) | data_matching.md section 3.6 |
| 481-493 | 11.1 the type suggestion rule (D-1188) | data_matching.md section 3.6 (says it is BLUEPRINT's); the exact rule belongs to the BLUEPRINT document |
| 34-54, 55-119 | Sections 1 and 2: functions, layers, import rules | TEST_LAB.md sections 1 to 3 |
| 120-187 | Section 3 screen and words | TEST_LAB.md section 4 |
| 11-33 | Section 0 flags F1 to F16 | data_matching.md section 3 (F1: id fixes in copies, not recipe steps) and section 8; the rest is carried in TEST_LAB.md sections 2, 12 and 17 |
| 495-816 | Sections 12 to 17: gating, tests, slices, plan, questions, stack batches | TEST_LAB.md sections 10 and 14 to 16; data_matching.md Built differs names TL2, TL7, TL9, TL10 |
