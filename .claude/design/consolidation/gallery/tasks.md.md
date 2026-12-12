# Checklist: the Gallery task lines of `.claude/tasks/tasks.md` (and the archive)

**Complete: yes.** Method: every line that names a GALLERY task was found by search (lines 8, 370, 429-436, 704, 745, 782-785, 805, 858, 886, 918, 1060-1075, 1275, 1283, 1321-1323, 1441) and read; the archive lines (`tasks_archive_2026_12.md` 74-75, 108, 124-125, 179) were read. GL = `.claude/design/spaces/GALLERY.md`. State is the box as written; the right column says how it reads against the ledger.

| Line | Task | Reading and disposition |
|---|---|---|
| 429 | MAP-A-GALLERY-1: a Gallery bundle for the choropleth | PLANNED, waits for the map work: GL section 12 |
| 432-433 | GALLERY-MAP, GALLERY-FLOW (deferred) | PLANNED, deferred: GL section 12 |
| 434 | RESEARCH-HELP-1: keyword search (`keywords` in the recipe, into the index, text search; AND of tokens) | PLANNED, after the recipe specification gives `keywords` its place; D-0796: not for the demo: GL section 12 |
| 704 | GALLERY-INDEX-FILE-TEST-1: verify that the index file is rewritten (or not) when the folder is read-only; a test (D-0834) | PLANNED, ACTIVE: GL section 12 |
| 745 | ENGINE-REFACTOR-GALLERY-ENGINE-PLAN-1 | PLANNED after the demo (engine work): GL section 12 |
| 782-785 | the GALLERY-TEXT-REVIEW, AXES-STUDY-1, CHART-TYPE-1, VISUALS-AXES-LABELS-1 block and the item list | the block says "IN REVIEW, not merged"; merged in 707a564a (archive 74-75, 108); stale text: GL section 14 |
| 805 | GALLERY-TEXTS-SHOW-EVE: Eve reads the changed texts, later, in her own time (D-1174) | waits for Eve: GL section 12 |
| 918 | GALLERY-LEFTOVERS-1: (a) `rules_css_style_spec.md` lists `#btn_autofill_meta`; (b) `rules_app_structure.md:50` lists `exporter.py`; (c) the GitHub address constant in `home_theater.py`, not from the deployment; (d) unused imports | waits for Eve (the rule files); (c) verified now: the constant is at `home_theater.py:116` (the task says :68): GL section 12 and 14 |
| 1060 | GALLERY-STUDY (D-0388): (a) map, (b) UML, (c) logic reviewed, (d) recipe rules the Gallery lacks, (e) ADRs 061, 063 reviewed | parts a, c, d done (the studies); part b (UML) and the name question: line 1283; GL section 12; line 1060 still open |
| 1061 | GALLERY-NAMES-HEADINGS (D-0397) | DECIDED D-0397; built by the review (merged 707a564a): the names take the words of the headings (GL section 4); the box is open: a records mismatch |
| 1062 | GALLERY-CHART-TYPE-AXIS (D-0398) | DECIDED, NOT built (`recipe_spec.yaml:342` has five axes; no `chart_type` in any file); the archive marks GALLERY-CHART-TYPE-1 done (74-75) although no axis exists: GL section 12 and 14 |
| 1063 | GALLERY-TAXONOMY-ONE-SOURCE (D-0399): the spec holds words and meanings, the cheatsheet and the documentation page are generated, a test fails if they differ | DECIDED, NOT built: GL section 12 |
| 1064 | GALLERY-PICTURE-REDRAW-AUTOMATION (D-0400): a test or step finds a stale key and draws into a staging folder; unchanged pictures applied, a changed one seen by a person | PLANNED: GL section 12 |
| 1065 | GALLERY-VERIFY-ALL-34 (D-0401): all 34 verified critically; wave 2 waits for her reading of `TABLE_FOR_THE_OWNER.md` | pass 1 done (review merged); D-0732 and D-0900 apply; the second verification of what is not corrected: PLANNED: GL section 6 and 12 |
| 1068 | GALLERY-TAG-CHECKS (D-0402, D-0403): three typed tags checked, advice not error, a table of all advice for her | DECIDED, NOT built; the counting rules are to be PROPOSED to her first: GL section 12 (waits for the proposal and her reading) |
| 1069 | GALLERY-FILTER-TERM-MEANINGS (D-0404): meaning on hover or click of a small mark, from the spec | DECIDED, NOT built (no mark in `gallery_viewer.py`): GL section 12 |
| 1072 | GALLERY-TAXONOMY-REVIEW: the panels review the axes; wave 2 waits for her reading of the taxonomy table | the review was done (`studies_gallery_taxonomy.md`); D-0892 (later) gives the choice of the axes to the panels; the box is stale: GL section 12 and 15 |
| 1073-1075 | NAME-FIELDS-PURPOSE-TABLE (D-0405) | DECIDED D-0405; the names pass changed the keys (D-0407, D-0409, D-0410): GL section 4; the "wave 2" wait is stale |
| 1275 | GALLERY-CONTENT-CORRECTIONS (three examples wrong) | done in the review (merged 707a564a): history; GL section 6 |
| 1283 | GALLERY-STUDY-PART-B-E (UML part b needs StarUML) | PLANNED (the UML): GL section 12 |
| 1321-1323 | "the 13 examples with two names wait for GALLERY-STUDY" | superseded by D-0397, D-0407 to D-0410: GL section 4 |
| 1441 | CONSOL-GALLERY (this task) | this page |
| archive 74-75, 108, 124-125, 179 | AXES-STUDY-1, CHART-TYPE-1, TEXT-REVIEW done 707a564a; others | read; the archive "DONE" of the first two does not match the code: GL section 14 |

Counts: 22 rows, all with a disposition.
