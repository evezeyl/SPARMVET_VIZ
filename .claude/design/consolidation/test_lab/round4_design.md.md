# Checklist: `.claude/design/studies/testlab_2026-12/round4/design.md` (revision 3, 816 lines), whole file

**Complete: yes.** Method: the whole file read, every section and every flag row dispositioned. The matching parts were dispositioned in `consolidation/data_matching/round4_design.md.md`; the rows that file left OPEN ("belongs to the TEST_LAB document") are closed here with the section of the new page (TL = `.claude/design/spaces/TEST_LAB.md`). The study stays until the cleanup of finished studies (D-1255, D-1256); its push to the fork is not checked here. Stale lines found: section 0 F4, F9, F14 say OPEN for Q1, Q3, Q4 and Q2 which D-1193 to D-1196 answered; section 6.1 says `RULES_VERSION = 1` (code: 3); section 3.1 names the module `cleaning` for the decisions (built: `assistant`).

| Line(s) | Element | Disposition |
|---|---|---|
| 1-9 | Title, tags, evidence labels, scratch scripts, governing lines read | where it went: TL section 0 (tags); the scratch scripts are `tmpAI` (not carried) |
| 15 | F1: ADR-084 section 6 replaced; id corrected in a copy | where it went: TL sections 12.1 and 22; D-1175 |
| 16 | F2: ADR-084 sections 5 and 2 replaced; every function kept with a successor | where it went: TL sections 6, 12; D-1147, D-1160, D-1175, D-1187 |
| 17 | F3: stateless kept; decision record the user holds | where it went: TL section 2; D-1179, D-1180 |
| 18 | F4: fuzzy pairs unrelated samples (`S011`/`S001` 0.75); a suggestion only; Q1 open | where it went: TL section 6.7; closed by D-1193 (always listed); the OPEN mark in the study is stale |
| 19 | F5: characters inside a value never removed silently; offered ticked | data_matching.md section 3.2; TL section 4.2 step 3; D-1186, D-1192 |
| 20 | F6: Python strip against HOME's strip (25 code points) | data_matching.md section 4; TL section 3.4 |
| 21 | F7: the old Excel conversion changes values silently and stops on an empty sheet | where it went: TL section 5 (the rule; the old behaviour named as a bug); D-1147 |
| 22 | F8: HOME's detector, the line of the first bad byte, NFD, text decoded twice | data_matching.md section 6; TL section 3.1 (`text_encoding`), slice TL3 done |
| 23 | F9: `.xls` through fastexcel; display format lost; Q3, Q4 | where it went: TL section 5; D-1189 (d), D-1195, D-1196 (Q3, Q4 closed) |
| 24 | F10: four defects of the scaffold that BLUEPRINT's S11c would copy | belongs to the BLUEPRINT document (D-1163, D-1181, D-1188); TL sections 13 and 20 (Built differs 7) |
| 25 | F11: TEST_LAB's screen placed by HOME's router; texts in HOME's file | where it went: TL sections 3.1 and 12.4 |
| 26 | F12: a suggested value must be a cleaned form; invisibles spelled | data_matching.md section 3; TL section 6.1 |
| 27 | F13: line numbers after dropped empty lines | where it went: TL section 5 (line numbers); the change table keeps both numbers (section 6.4) |
| 28 | F14: the anonymiser's hash is not anonymous; `{original}` in a custom format; Q2 | where it went: TL section 9; D-1194 (Q2 closed) |
| 29 | F15: `test_id_cleaning_steps_reach_a_recipe.py` asserts what D-1175 retires | where it went: TL section 12.1 |
| 30 | F16: headers shown at the trim step | where it went: TL section 6.6; D-1189 (a) |
| 34-49 | Section 1 table of functions (groups, today, design, tags) and the order of work | where it went: TL section 1 |
| 55-77 | 2.1 layers | where it went: TL section 3.1, with the built state of each module |
| 79-91 | 2.2 where each piece lives, Clear Lines, why `file_check` is extracted | where it went: TL section 3.2 |
| 93-100 | 2.3 import rules | where it went: TL section 3.3 (built as the boundary test, TL0) |
| 102-116 | 2.4 one way for each thing | where it went: TL section 3.4 |
| 120-145 | 3.1 layout sketch | where it went: TL section 4.1 (PROVISIONAL, TL-W) |
| 147-159 | 3.2 the steps | where it went: TL section 4.2 |
| 161-184 | 3.3 words at the key moments | where it went: TL section 4.3; texts 1 to 11 approved by Eve on 2026-12-12 (TL-W parts 1 and 2), the others PROVISIONAL |
| 188-211 | Section 4 reading files and encodings | data_matching.md section 6 (rules); TL section 5 (the tool: separators incl. comma and semicolon, sheets, the `.xls` items, line numbers) |
| 215-238 | 5.1 table of what is automatic | data_matching.md section 3.1 |
| 240-261 | 5.2 items, groups, kinds, suggestions, bulk, order, re-check | data_matching.md section 2 (kinds); TL section 6.1 (suggestions, bulk, order, re-check) |
| 263-276 | 5.3 decisions | where it went: TL section 6.2 |
| 278-280 | 5.4 when the copy is written | where it went: TL section 6.3 |
| 282-295 | 5.5 what is written (copy, `changes.tsv`, `id_changes.tsv`, `decisions.yaml`, `report.txt`, `<recipe id>.data.yaml`) | where it went: TL section 6.4 |
| 297-303 | 5.6 revert and replay | where it went: TL section 6.5 |
| 305-311 | 5.7 headers, decimal commas, repeats, Excel, groups across files | where it went: TL section 6.6 (identical whole rows listed with their lines: 6.6); data_matching.md section 3.1 |
| 313-327 | 5.8 kinds inside a value | data_matching.md section 3.2 |
| 329-334 | 5.9 similar spellings | data_matching.md section 3.4; TL section 6.7 |
| 336-340 | 5.10 id column and join key | data_matching.md section 3.5; TL sections 2 and 4.2 |
| 342-375 | Section 6 `value_variants`, HOME's warning, HOME and a non-UTF-8 file | data_matching.md sections 2, 2.1, 6; the `RULES_VERSION` line is stale (TL section 20, Built differs 3) |
| 377-392 | Section 7 usable in HOME | data_matching.md section 7; TL section 7 (the TEST_LAB step) |
| 396-408 | Section 8 dummy data (three entries, name-guessed columns, the user's choices, errors, written files, checks) | where it went: TL section 8; the form for name-guessed columns: TL section 8 (PROVISIONAL; the seed and the pool are the design's, not D-1159) and TL section 19 |
| 412-422 | Section 9 anonymise | where it went: TL section 9 |
| 426-436 | 10.1 retired by D-1175 | where it went: TL section 12.1 |
| 438-449 | 10.2 replaced inside TEST_LAB | data_matching.md section 8 (matching ones); TL section 12.2 (the rest) |
| 451-460 | 10.3 kept in a safe form | where it went: TL section 12.3 |
| 462-470 | 10.4 moved to BLUEPRINT, the old screen, tombstones and records | where it went: TL section 12.4; the scaffold itself belongs to the BLUEPRINT document |
| 474-479 | Section 11 hand-over; no Claude helper | data_matching.md section 3.6; TL sections 2 and 13 |
| 481-491 | 11.1 the type suggestion rule | belongs to the BLUEPRINT document; copied in TL section 13 until `spaces/BLUEPRINT.md` holds it (it does not today) |
| 495-499 | Section 12 gating | where it went: TL section 14 |
| 503-548 | Section 13 tests that can fail, fixtures, what the tests do not catch | where it went: TL section 15 (the table copied, F-numbers dropped) |
| 552-580 | Section 14 slices (TL0 to TL-D, BP-S12d) and "before the build" | where it went: TL section 16 (state of each slice) and 16.1 (tests that can fail, proof that HOME is unchanged, size, model, After of each slice not built; the notes "before the build") |
| 584-608 | Section 15 build plan B, points of no return | where it went: TL section 16.2 (the 12-step table, what slips in BLUEPRINT, if TL5a is late, the points of no return) |
| 612-624 | Section 16 questions Q1 to Q4 answered; CONFIRM list; what the design cannot show | where it went: TL section 17 (answers), TL section 19 (the CONFIRM list: agent design, PROVISIONAL, or TL-W), TL section 16 (cannot show) |
| 628-632 | Section 17 stack batches, moved | where it went: TL section 10 |
