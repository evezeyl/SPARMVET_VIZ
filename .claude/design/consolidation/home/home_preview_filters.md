# Checklist: `.claude/design/home_preview_filters.md`

**Complete: yes.** Method: the whole file (118 lines) read line by line. The page is a dated record (its own banner, line 3, calls it historical). Its built rules are in HOME.md sections 4 to 7; nobody changed the page.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-7 | Title, historical banner, status, marks | dropped: a dated status block |
| 9-13 | The rule: exploration only helps to look; never saved, exported or changing a plot | HOME.md sections 1, 5 (D-0327) |
| 15-17 | "Result" is what the plot reads: T3, else T2 | HOME.md section 0 (D-0646, D-0662) |
| 21-23 | Header strip becomes Exploration: "Table to view: Source / T1 / T2 / T3"; Source list | HOME.md sections 4, 5 (D-0310) |
| 24 | My view and Compare leave the strip | replaced by D-0179 (My view gone); Compare: HOME.md section 14 |
| 25-26 | Exploration and audit are exclusive; the mode switch only with the sandbox flag; as built a row of the strip | HOME.md section 4 (the mode row, D-0652, D-0852: since slice 1 it is a row beside the recipe title) |
| 27 | The Filters panel header names what it acts on | HOME.md section 25 "Decided, not built" (no such header in the code) |
| 28-31 | One form, two tools; only the widgets are shared | HOME.md section 6 (D-0893) |
| 28 | "There is no Send to Audit here" | HOME.md section 11 (Send to Audit removed, D-0672) |
| 37-41 | What a preview does (row filter, column selector, plot not changed, files never written, never exported) | HOME.md sections 5, 7 |
| 45-48 | Add, Apply, Trash, Reset | HOME.md section 6 |
| 49-51 | A change of view or recipe clears, with a message | HOME.md section 5 (D-0311, D-0772) |
| 52 | Never saved, never exported | HOME.md section 5 |
| 53-56 | Point 8: a mode switch keeps the lists (historical) | replaced by D-0361 (a mode switch clears); HOME.md section 5 |
| 58-62 | Why clear on a view change | HOME.md section 5 (the table of changes); the WHY sentence for the help belongs to the user documentation |
| 66-67 | Scope: one list per view and dataset; built as one list whose rows carry the key of their view | HOME.md sections 5, 10 (D-0505, D-0506: the filter belongs to the table) |
| 68-69 | Columns offered are those of the current stage; the safety skip | HOME.md section 5 (D-0175, D-0196) |
| 73-75 | Operators, one vocabulary (`OP_WORDS`) | HOME.md section 6 |
| 76-77 | Missing values: "NA (missing)" replaced by the `na` tick | HOME.md section 6 (ADR-103, D-0042, D-0043) |
| 81 | Badge "Viewing: T1/T2/T3" and "N preview filter(s) on, not saved" | HOME.md sections 7, 25 (`view_badge.py:147`) |
| 82 | The row count line is the user's check | HOME.md section 7 (D-0488; the grid's own line is off, replaced by the badge's row sentence) |
| 83 | Export and session in Exploration only (P4a) | HOME.md section 18; the bundle belongs to export format (export_specification.md) |
| 84-86 | Notice in the Filters panel, two texts by configuration | HOME.md section 5 (as built one text, "Exploration: filters change this table only, never a plot. Nothing here is exported."); the second text ("To change a plot, use Audit mode.") is not found as built: listed in the report, not decided again here |
| 88-95 | Help text to write (why filters clear; what a filter applies to) | belongs to the user documentation (`docs/`); not a HOME screen element |
| 97-103 | Edge cases, each needs a test | dropped from HOME.md: test requirements; they stay in `rules_verification_testing.md` section 9 and the test files |
| 105-111 | What changes from the app of that day | dropped: done (each point is built, HOME.md sections 4, 5) |
| 113-118 | Tests: data oracle, screenshots, byte-identical plot, mutation check | dropped from HOME.md: test method (`rules_verification_testing.md`) |
