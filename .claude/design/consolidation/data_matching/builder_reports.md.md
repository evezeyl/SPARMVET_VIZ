# Checklist: `tmpAI/reports/nordic_chars_builder.md` and `encoding_utf8_builder.md`

**Complete: yes.** Method: both reports read in full (main checkout, git-ignored scratch; not deleted). Their findings are in data_matching.md section 9 because a scratch report is not a permanent place (D-0419).

| Report | Element | Disposition |
|---|---|---|
| nordic_chars_builder.md | tests (26 pass, 2 expected failures before the fix), commit 2bbae0d3 | data_matching.md section 9 |
| nordic_chars_builder.md | defect: table id with Nordic letters and the ASCII marker (E06) | decided by D-1279 (letters allowed everywhere); data_matching.md section 9, Built differs, task NORDIC-NAMES-END-TO-END |
| nordic_chars_builder.md | defect: export bundle label collision | decided by D-1279; data_matching.md section 9, tasks NORDIC-NAMES-END-TO-END and TABLE-FOLDER-COLLISION-GUARD |
| nordic_chars_builder.md | three limit rows for `current_limits.md`; checks not run on Windows or macOS | data_matching.md section 9 |
| encoding_utf8_builder.md | 53 text reads and writes in 26 files now UTF-8 (commit d577959e), guard test | data_matching.md section 6 |
