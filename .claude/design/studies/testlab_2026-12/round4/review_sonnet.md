# Review of the TEST_LAB design, round 4 (Sonnet, independent; D-1132)

**Verdict: sound with changes.** The behaviour follows the decisions and the evidence reproduces. Change before Eve reads it: a duplicate of an existing branch, a retirement list wider than D-1175, a seat count that breaks the build rules, and tests that can pass by construction.

## 1. Reruns (outputs in `scratch/round4/review/`; byte-equal to the author's)
- Strip: **CONFIRMED.** Polars strips 25 code points, Python 29 (extra U+001C to U+001F); U+200B, U+FEFF, U+00AD, U+2060 not stripped. `declared.py:117` is the Polars call.
- Excel: **CONFIRMED.** `pl.read_excel(sheet_id=0)` (`reformatter.py:69`) raises NoDataError on any workbook with an empty sheet (rerun, `review/rf.py`). A cell `1` in a column with 0.5 becomes `1.0`; `001` (format `000`) becomes `1`; 18 digits become `...696`.
- HOME refusals on `dev`: **CONFIRMED** (Latin-1/cp1252: "invalid utf-8 sequence", irrelevant tip; UTF-16: "Column(s) not found"). NFD vs NFC `Å1` as two ids, no repeat: **CONFIRMED**. UTF-8, BOM, CRLF `æøå` read fine.
- 0 look-alike groups on the 4 shipped recipes: **CONFIRMED.**
- Replay byte-identical and "nothing written while open": **PARTLY.** True, but it proves a deterministic prototype and the prototype's own `RuntimeError`, not a product rule.
- **Missed:** branch `task/id-encoding-fixes` (b1036c2a) already refuses UTF-16 and Windows-1252 before the column check and reports file lines for repeats, with its own detector in `ingestor.py` (`_utf16_guess`, `check_text_encoding`; names a byte position, not a line). TL1/TL3 would build a second detector. TL3 should become "merge that branch, move the detector into `utils.text_encoding`, add the line".

## 2. Decision compliance
Fits: D-1147, 1160, 1161, 1162, 1164, 1176, 1177, 1178, 1179, 1180, 1181; HOME never changes an id.
- **Wider than D-1175.** It retires three pieces (dummy command line, Excel extractor, all-ids-of-a-column step). Section 10 also deletes all of `libs/id_reconciliation` (exact match, many-to-many detection, patterns, rapidfuzz), the AquaSynthesizer class, the reformatter. Only fuzzy is flagged (Q2). Mark these "replaced, function kept", with a named successor per function.
- **Header trim** goes beyond D-1176 ("cells"); the clash with `original_name` appears only when a recipe is chosen. Show it at the trim.
- D-1177 says HOME "warns"; HOME refuses. State that the refusal stays.
- D-0923 (F18) drops a decided TEST_LAB check; it is a CONFIRM, it should be a question.
- Added by the design, disclosed, not decided: "Save my choices so far", bulk apply, weak kind "one id inside another". Acceptable; bulk always lists what it covers.
- ADR-084 sections 2, 5, 6 and D-0707 vs D-1177 are flagged correctly.

## 3. Architecture
- Clear Lines is respected: `utils` pure, `test_lab` imports utils only, `app/testlab` imports libs and `app/shared`. F17 is real (`libs/test_lab/pyproject.toml` lacks `utils`); it is Eve's hand task and blocks TL4/TL5, so ask it now.
- `test_lab.reading` re-implements HOME's quote/row-width read with `csv`; "one rule" rests on the differential test, which must gate every slice touching either side.
- `app/shared` does not exist yet; TL6/TL9 depend on BLUEPRINT S7 (Plan B respects this).
- **Plan B (TL5 after S8b).** Pro: TEST_LAB in the app at about step 7. Cons: BLUEPRINT's Opus chain and screen S18 move one step (10 to 11); **step 6 lists S8c, S11c, TL7 and TL-W beside S11, over the two-Sonnet limit**; TL5 is size L and needs TL4 and F17, so a slip idles the Opus lane. Fix: split TL5 into TL5a (findings, groups, suggestions; pure, Sonnet/high) and TL5b (decisions, one-pass writer, change tables, reuse; Opus), and move TL7 to step 7. Recommend B with those two changes.

## 4. Tests
Good: trim over every code point; fixtures cover `001`-`150`, `æøå`, UTF-16, CRLF, BOM, zero-width space.
- "No silent change" derives `changes.tsv` and the copy from one pass: self-consistent even with a wrong rule. Add an independently written applier plus HOME's read of the copy.
- Latin-1 vs cp1252 decode `æøå` identically; only the preview guards it. Test that the preview shows bytes 80 to 9F.
- Add: the branch's detector and `utils.text_encoding` agree; BOM or zero-width space in a header; two headers equal after trim; CR inside a quoted cell; UTF-16 with a quoted line break.
- The `sample_id` grep test must scan code, not the words file.

## 5. Questions: 11 merged into 7, blocking first
1. **Build order (Q5).** B, TL5 split, TL7 to step 7.
2. **Gating (Q6).** One switch; on in the scientists' release, off in `web-demo` and pipeline deployments. Eve writes the F17 pyproject line now.
3. **Inner and invisible characters (Q1, Q3).** Eve decides each kind with one click (D-1177), counted; none removed automatically inside a value.
4. **What is retired (Q2, Q7, D-1175 scope, F18).** Drop fuzzy matching and the hash mode; confirm `id_reconciliation`, the reformatter, the AquaSynthesizer class and D-0923's recipe-id check are replaced, each function with a named successor.
5. **Type suggestion fixed in the move (Q4).** Yes (String for leading zeros, all rows as text, no name-based id, key asked); this changes BLUEPRINT S11c's proof.
6. **Conversion and writing defaults (Q8, Q9, Q10, Q11).** Dates `YYYY-MM-DD`; shown vs stored per column; `.xls` refused; field groups decided before Write; example-data file only on request; no Claude in version one.
7. **HOME's not-UTF-8 text.** HOME keeps refusing and names the encoding (the branch's words); Data Import points to TEST_LAB only when the deployment offers it.
