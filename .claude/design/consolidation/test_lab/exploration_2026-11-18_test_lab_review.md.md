# Checklist: `.claude/design/exploration/2026-11-18_test_lab_review.md` (200 lines)

**Complete: yes.** Method: the whole file read (sections 0 to 5, the 15 fixes of section 3 and the 9 questions of section 4 one by one). An exploration of 2026-11-18, nothing decided in it; the design of round 4 and the decisions D-1147 to D-1196 replaced it. TL = `.claude/design/spaces/TEST_LAB.md`.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-7 | Title, status, labels, what was run | dropped: process |
| 8-16 | Section 0 short answer: five tools on the screen, the scaffold is the worst, silent `sample_id`, key by name | replaced: the scaffold moves to BLUEPRINT (D-1163, D-1181); TL sections 12.4, 13 |
| 17-58 | Section 1 what each tool does (1.1 to 1.6) | replaced by TL sections 5 to 9 and 12 |
| 59-70 | 2.1 the scaffold writes a recipe that fails the checker; tables named "0", "1" | belongs to BLUEPRINT (D-1163); the old scaffold retires (TL section 12.4) |
| 71-78 | 2.2 the silent `sample_id` default | replaced by D-1181; TL section 20 (Built differs 7) |
| 79-84 | 2.3 a tab file read as comma and a CSV as tab without a word | replaced: the separator is named by the user (TL section 5; `reading.py:60`) |
| 85-95 | 2.4 synthetic data: what is made up is not said | replaced by TL section 8 (answer key, seed, record) |
| 96-104 | 2.5 anonymisation | replaced by TL section 9 |
| 105-113 | 2.6 the cleaning step can break ids that matched (verified by run) | replaced by D-1175 (no global step) |
| 114-122 | 2.7 file reformatting | replaced by TL section 5 |
| 123-128 | 2.8 what the panels say against what the tools do | replaced: the words come from `app/testlab/words.py` (TL9, TL section 4.3) |
| 129-141 | 2.9 differences between the rule file, the design file and the code | where it went: TL section 20 (Built differs 11 to 15) |
| 142-155 | 2.10, 2.11 will the recipes pass after the format change; other findings | belongs to BLUEPRINT (the writers) and gone with the old code |
| 156-176 | Section 3 the 15 fixes in order (scaffold names and path, the checker, delimiters, join key, entity key, one writer, safe cleaning step, synthetic data says what it did, anonymisation, reformatting, the quiet defaults, tests, words and records, the extractor, a design pass) | 1 to 6: BLUEPRINT (D-1163). 3: TL section 5. 4, 5: D-1181. 7: D-1175. 8: TL section 8. 9: TL section 9. 10: TL section 5. 11: TL section 2 (strict, nothing assigned silently). 12: TL section 15. 13: TL-D (TL section 20). 14: D-1175 retires the extractor. 15: the design pass is this page; its three ideas: TL section 18 point 11 |
| 178-191 | Section 4 the nine questions for Eve (where the data files live after scaffolding, key of the scaffold, a join, dates and text in synthetic data, how the cleaning step is written, hash, extractor, order, Info panel text) | 1 to 3: BLUEPRINT's (D-1163). 4: TL section 8. 5: replaced by D-1175. 6: D-1194. 7: D-1175. 8: replaced by D-1166. 9: TL section 4.3 (the words, TL-W) |
| 192-200 | Section 5 what could not be verified | dropped: the review's own limits |
