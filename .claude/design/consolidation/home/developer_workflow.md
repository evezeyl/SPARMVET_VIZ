# Checklist: `.claude/design/developer_workflow.md` (HOME parts)

**Complete: yes.** Method: the whole file (250 lines) read, section by section. The page is a cross-space reference (the producer journey across TEST_LAB, BLUEPRINT, GALLERY, HOME). HOME is only stage 4 (Run) and the destination of the handoffs. Rows that are about another space are "belongs to <that space> document". The file is a design record from 2026-05-22 (status "Design, LAB-WORKFLOW-1"); no line of it is cited by the ledger except through D-0008 (Gallery has no handoff). Nobody changed the page.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-8 | Title, type, status, companion specs | history: header |
| 10-30 | 1. Purpose and audience: the developer produces a pipeline; HOME users run it; identity of HOME ("HOME users produce science from a pipeline") and of BLUEPRINT | HOME.md section 1 (identity: a HOME user produces results from a pipeline); the producer side belongs to BLUEPRINT document |
| 24-27 | The spine: "BLUEPRINT builds the recipes HOME runs, TEST_LAB prepares the data HOME receives, GALLERY provides the inspiration" | HOME.md section 1 point 3 (D-0048) |
| 34-49 | 2. Every module stands alone; the workflow is a map, not a wizard; the Stateless Tool Principle | belongs to TEST_LAB document (`rules_test_lab.md` section 1); HOME.md has no such rule: HOME is not stateless (sessions) |
| 53-73 | 3. The end-to-end arc, four stages (Prepare, Scaffold, Build, Run) | stages 1 and 2 belong to TEST_LAB document; stage 3 to BLUEPRINT document; stage 4 is HOME |
| 75-95 | Stages 1 to 3 (tools, scaffolding, building) | belongs to TEST_LAB document and BLUEPRINT document |
| 97-100 | Stage 4: the finished recipe is selected in HOME and run for publication-ready, audit-tracked output | HOME.md section 1, section 3 (the template list), sections 8 to 13 |
| 104-118 | 4. Recommended orderings (reconcile before anonymise or scaffold; reformat first; synthesise to test) | belongs to TEST_LAB document |
| 122-142 | 5. How modules link: export and choose, no in-app "Send to"; one in-space convenience inside TEST_LAB | belongs to TEST_LAB document; no ledger line for the general rule |
| 146-153 | 6. Stateless and independent: the invariant | belongs to TEST_LAB document |
| 157-165 | 7. History of the handoff section (Gallery clone removed, ADR-093) | history: D-0008 |
| 167-176 | 7. Cross-space handoffs stay file-based, no exceptions; why (independent flags, positive inclusion) | MISSING in HOME.md as a stated rule (target section 1, "What HOME does not do", or section 22). Only the Gallery half is decided by a ledger line (D-0008); HOME.md section 22 states that a feature that is off is absent (ADR-071) but not the file-based handoff rule. Belongs to app features document in substance |
| 178-185 | The handoff table: TEST_LAB Scaffolding to BLUEPRINT, BLUEPRINT to HOME ("Save the recipe to disk; HOME's recipe selector picks it up"), Anonymiser to BLUEPRINT, GALLERY to anywhere (copy by hand) | BLUEPRINT to HOME: HOME.md section 3 (the list of templates; new template files need a restart, and BLUEPRINT and a change of space recheck changed files) and D-1025 (BLUEPRINT sessions; direction, not built: BLUEPRINT document); the others belong to TEST_LAB, BLUEPRINT and GALLERY documents |
| 189-224 | 8. The full map of optional flows (diagram) | belongs to BLUEPRINT document; HOME is the last box |
| 228-241 | 9. What this means for implementation: no in-app integration; the user-facing Quarto version (task LAB-WORKFLOW-QMD-1) | history: a task record; no HOME element |
| 245-250 | 10. Open question: an Anonymiser hint when several files are loaded | belongs to TEST_LAB document |
