# Checklist: `.claude/design/home_audit_what_is_true_now.md`

**Complete: yes.** Method: the whole file (90 lines) read line by line. Every statement of the page is now in HOME.md (the page was the "read first" page for HOME; HOME.md replaces that role). The page itself is not changed or deleted; the rule that it "wins over any older text" (`CLAUDE.md` section 3.6) is for the coordinator to retire once HOME.md is merged (proposal in the report).

| Line(s) | Element | Disposition |
|---|---|---|
| 1-5 | Title, check date, how to read it | dropped: a dated status page; HOME.md states the built state per paragraph |
| 7-13 | The model in six sentences | HOME.md section 8 ("Audit mode: the model", the six sentences) and section 0 |
| 12 | Old rules retired (every reachable place ticked, D-0316, D-0359) | replaced by D-0675, D-0662; HOME.md sections 9, 11 |
| 15-22 | Words to use and retired words | HOME.md section 0 |
| 25 | Audit steps at any tier, audit copy, export of audited tables | HOME.md section 8; the export part belongs to export format (export_specification.md) |
| 26 | The lineage panel (list, map, pan and zoom, headings, names) | HOME.md section 9 |
| 27 | The right panel lists the steps under "My Adjustments" | HOME.md section 13 |
| 28 | Plain wording of a filter step (D-0811) | HOME.md section 6 |
| 29 | Recipe checks for the metadata | HOME.md section 8 (metadata not a place); the checks belong to `recipe_format_spec.md` |
| 30 | One test walks every recipe folder | dropped from HOME.md: a test fact; it stays in `rules_verification_testing.md` section 1 |
| 31 | Opening of a recipe, progress line, 1,000,000-row warning | HOME.md section 3 (D-0326, D-0334, D-0336, D-0363) |
| 32 | The one reader `audit_place_view.py` | HOME.md sections 10, 24 |
| 33 | One plot area in Audit mode (slice 3b, D-0657) | HOME.md section 10 |
| 34 | Try (FLOW-1) | HOME.md section 11 |
| 35 | Add to audit pipeline, "User verified" (FLOW-2) | replaced by D-0782 ("Confirm and add" per place); HOME.md section 12 |
| 36 | The old way is out (FLOW-3) | HOME.md section 11 |
| 37 | The audit entry one place at a time (D-0778 to D-0783, D-0790, D-0815, D-0817, D-0677) | HOME.md sections 12, 13 |
| 38 | The audit log | HOME.md section 15; the file belongs to sessions (session_register.md) and export format (export_specification.md) |
| 39 | The tag of a joined table | HOME.md section 9 (D-0948, D-0998) |
| 40 | The step bar | HOME.md section 11 |
| 41 | Stored table names `<recipe id>@<table>` (D-0771, D-0914) | belongs to data engine document (`rules_data_engine.md` section 1 today) |
| 42 | The range line (D-0915) | HOME.md section 6 |
| 43 | Lineage nodes and colours (D-0898, D-0899) | HOME.md section 9 (colours later refined by D-0916, D-0925, D-0926) |
| 44 | Audit steps set aside at a change of recipe | HOME.md section 8 (D-0814) |
| 45 | The UML model rules | HOME.md section 24 (UML link); the name rules stay in `uml_model_plan.md` |
| 47 | HOME comes back as it was | HOME.md section 21 |
| 49-55 | Removed: the old way (pop-up, four entries, Send to Audit, plot-scope names, staged cards and Apply) | HOME.md section 11 ("There is no pop-up of plot choices, no Send to Audit, no staged cards and no separate Apply", D-0672, D-0675) |
| 58 | The header direction (D-0652) | HOME.md section 4 |
| 59 | Showing: choose stages, Show shows | HOME.md section 10 |
| 60 | Try before applying; marks reset | HOME.md sections 11, 12 |
| 61 | One entry: the step bar (D-0663); the form stays in Filters | HOME.md sections 6, 11 (D-0893) |
| 62 | One reader | HOME.md section 10 |
| 63 | A trial is never saved or exported (a coordinator's rule from D-0302, D-0327) | HOME.md section 11 (D-0837 makes it Eve's decision) |
| 64 | Data with no plot stays reachable | HOME.md section 8 |
| 65 | SUPERSEDED: written at all places at Add (D-0669) | replaced by D-0782; HOME.md section 12 |
| 66 | The mark "User verified" (D-0670) | HOME.md section 12 (now recorded by "Confirm and add", D-0815) |
| 67 | Compare beside a trial (D-0671) | HOME.md section 14 |
| 68 | The separate Apply goes (D-0672) | HOME.md section 11 |
| 69 | Plot Style removed, stored names renamed (D-0665) | HOME.md section 14 (removed); the stored names belong to sessions (session_register.md) |
| 70-71 | The audit log decisions (D-0673, D-0677, D-0679) | HOME.md sections 12, 15 |
| 72 | Removing a step saves the session (D-0680) | HOME.md sections 12, 13 |
| 73 | A restored session runs on its kept copy (S6b) | belongs to sessions (session_register.md section 9); HOME.md section 17 |
| 74 | The log place (D-0685, D-0686, superseded by D-0894) | HOME.md section 15 (D-0894); the place belongs to sessions (session_register.md) |
| 77 | Open 1: audit log size warning (D-0689) | HOME.md section 15 (open; the PROVISIONAL limits as built) |
| 78 | Open 2: new names of the renamed stored names (D-0665) | belongs to sessions (session_register.md); FLOW-3 renamed them, PROVISIONAL |
| 79 | Open 3: a recipe of tables only | HOME.md section 25 |
| 80 | Open 4: recipe switch (D-0690) | HOME.md section 25 |
| 81 | Open 5: older open points (uploaded data, plot ids across copies, Gallery list) | uploaded data: HOME.md section 16 and sessions (session_register.md); plot ids: `recipe_format_spec.md` (D-0771, D-1168); Gallery list: dropped from HOME (GALLERY document) |
| 83-90 | Where things are (guardrails, behaviour page and mock, header design page, plan, log design, branches, held work) | guardrails and limits: HOME.md section 23; the log design page: HOME.md section 15; the rest dropped: working pages and a dated branch list, not design (the header design page is reported NOT FOUND in the page itself, line 86) |
