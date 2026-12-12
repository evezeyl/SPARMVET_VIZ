# Checklist: `.claude/design/studies/testlab_2026-12/unicode_nordic_study.md`

**Complete: yes.** Method: the whole file (49 lines) read; each finding row, the proposed rows and each test case dispositioned. The study stays as study evidence. Checks that need the TEST_LAB converter wait for TL9.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-4 | Title, run, method | data_matching.md section 6 (run 2026-12-10, `dev` 237816f9) |
| 7-8 | UTF-8, with or without a mark: all survive, NFC and NFD kept, mark stripped by Polars | data_matching.md section 6 (table) |
| 9-10 | UTF-16 with a mark; UTF-16 LE without a mark needs the zero-byte rule in the proposal | data_matching.md section 6 (table and detector paragraph) |
| 11 | Windows-1252: what survives; Greek letters and combining marks lost at the source | data_matching.md section 6 (table) |
| 12 | Latin-1 | data_matching.md section 6 (table) |
| 13 | Windows-1252 against Latin-1 differ at 80 to 9F | data_matching.md section 6 (table) |
| 14 | Bytes 81, 8D, 8F, 90, 9D refused | data_matching.md section 6 (table) |
| 15 | Mac Roman silently wrong | data_matching.md section 6 (table); D-1199 |
| 16-17 | `.xlsx`, `.xls` via calamine; `xlrd` not needed | data_matching.md section 6 (table); tool use is carried in TEST_LAB.md section 5 |
| 18-20 | Excel save formats (reasoned) | data_matching.md section 6 (table) |
| 22-24 | No conversion normalises; NFD survives | data_matching.md section 6; D-1177 |
| 25 | `charset_normalizer` unusable, do not add it | data_matching.md section 6 |
| 26 | Standard-library codecs suffice | data_matching.md section 6 |
| 27-28 | Caveat: real Excel bytes not tested | data_matching.md section 6 and section 9 |
| 29-38 | Five proposed rows for `current_limits.md` (Mac Roman, cp1252 against Latin-1, characters lost at the source, byte 81, NFD against NFC) | data_matching.md section 6 (named, not applied on `dev`); `current_limits.md` stays its own page |
| 15 and 43 | Source inconsistency: the findings table (line 15) says Mac Roman `æøå` read as Windows-1252 gives `¾¿Œ`; test case 4 (line 43) writes `¾¿å`. The bytes BE BF 8C give `¾¿Œ`, so the table is right | data_matching.md section 6 follows the table (`¾¿Œ`); the test case line is wrong in the source |
| 39-49 | Nine test cases of NORWEGIAN-CHARS-TEST-1 (conversion part) | data_matching.md section 6 (summarised); the tests wait for TL9 |
