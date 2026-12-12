# Checklist: `tmpAI/reports/design_inventory_B_bp_gallery_testlab.md`, the Gallery section (lines 145-221 of the main checkout)

**Complete: yes.** Method: the section G1 to G6 was read in full. GL = `.claude/design/spaces/GALLERY.md`. The inventory is the starting list of the consolidation; where it disagrees with the files, the files win.

| Part | Element | Disposition and state |
|---|---|---|
| G1 | the table of Gallery documents (old page, rules file, cheatsheet, ADRs, docs, scripts, tests) | each source has a checklist in this folder (GL section 16) |
| G1 | "no Gallery study exists on dev" | wrong: the studies are under `.claude/design/studies/scratch_records_2026-11/panel/gallery_study|gallery_taxonomy|gallery_verify|gallery_check` and `studies/status_2026-11/QUESTIONS_GALLERY_2026-11-26.md`; checklists `studies_gallery_*.md` |
| G2 | 13 topics (purpose, constraints, browse, search, info, contribution, taxonomy, names, picture key, check at start, examples content, deployment, frame) | all are sections of GL (1 to 9) |
| G3 | proposed structure of the new page | followed in outline; GL has 17 sections like the TEST_LAB page |
| G4 | decisions list (D-0008, D-0034 ... D-1014) | GL section 11 (checked one by one against the ledger; D-0830 and D-0831 timing replaced by D-0895) |
| G5 | 11 open points (search scope, contribution, index format, sample data, axes timing, chart type, tag counting, name fields, info fields, cheatsheet generation, picture redraw) | each answered or placed: search and contribution: GL section 12 and 8; index format and sample data: answered (GL section 2); axes timing: replaced by D-0895 (GL section 15); chart type and tag counting: GL section 12; name fields: GL section 4 (D-0405, D-0407 to D-0410); info fields: decided (D-0937); cheatsheet generation and picture redraw: GL section 12 |
| G6 | conflicts between rules and code (first layer, `label`, "exactly three") | GL section 14 |

Counts: 6 rows, all with a disposition.
