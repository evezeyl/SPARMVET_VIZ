# Checklist: `.claude/design/spaces/HOME.md` (the version before the rewrite)

**Complete: yes.** Method: the whole old file (133 lines, `git show fdc03fb0:.claude/design/spaces/HOME.md`) read line by line. The file was rewritten in place (D-0605); the old text stays in git history. Section numbers below are those of the new HOME.md.

| Old line(s) | Element | Disposition |
|---|---|---|
| 1-7 | Title, type, status, last updated | replaced by the new header and the "Sources consolidated" table of HOME.md |
| 9 | "Where the detail is" reading order (reading guide, preview filters, audit steps, ADR-098/099, evidence, diagrams) | HOME.md header (shared documents) and "Sources consolidated"; the historical pages have their own checklists |
| 13-21 | Purpose and space identity | HOME.md section 1 |
| 25-33 | The words (entity, key, attribute, stages, lineage; every table has three stages, an empty one equals the one before) | HOME.md section 0; tier rules belong to data engine document |
| 37-39 | Exploration: Table to view, Source list, filters cleared at a change of view, several filters combine, Result immutable, notice | HOME.md sections 4, 5, 6, 7 |
| 39 | "Missing values are a visible, selectable value" | replaced by ADR-103 and D-0042, D-0043 (the `na` tick); HOME.md section 6 |
| 41 | Audit mode: needs the sandbox flag plus export, Compare, sessions; replaced "My view"; pop-up and tick lines removed | HOME.md sections 4, 8, 11, 22 (D-0018, D-0665, D-0675) |
| 45-47 | Audit point 1: two kinds of step, one reason, hashtag convention | HOME.md sections 8, 12 (D-0026, D-0782) |
| 48 | Audit point 2: one mechanism, ticks by default | replaced by D-0675, D-0662 (places chosen in the lineage); HOME.md sections 9, 11 |
| 49 | Audit point 3: steps in a copy of the recipe, at any stage | HOME.md section 8 (D-0102, D-0535, D-0553) |
| 50 | Audit point 4: information before Apply (lineage back and forth, affected plots, rows and entities, preview, read-only node pop-up) | HOME.md sections 9, 11 (trial); node pop-up D-0027: HOME.md section 25 "Decided, not built"; Apply replaced by D-0672, D-0782 |
| 51 | Audit point 5: attrition table, step-by-step counts | HOME.md section 25 "Decided, not built" (D-0026); the table in the bundle belongs to export format (export_specification.md) |
| 52 | Audit point 6: three levels of message; `na` required, follows Polars | HOME.md sections 6, 20 (D-0026, D-0149, ADR-103) |
| 53 | Audit point 7: original plots stay as evidence; affected plot = its T3 differs | HOME.md sections 5, 14, 25 (D-0023); the original plot in the bundle belongs to export format (export_specification.md) |
| 57-58 | Export bundle content | belongs to export format (export_specification.md); HOME.md section 18 keeps what HOME shows |
| 59 | Import gated, authorised person, recipe must be valid, other app version refused | HOME.md section 25 (D-0030, D-0064); the import checks belong to export format (export_specification.md) and sessions (session_register.md, W8) |
| 60 | Sessions: references, restore, other recipe refused | belongs to sessions (session_register.md); HOME.md section 17 |
| 61 | Hashes: labelled parts per node | belongs to data engine document; the export legs: export format (export_specification.md) |
| 66-79 | User functionalities table (select, navigate, inspect, preview filters, audit, information, export/import, session, load data, palette) | HOME.md sections 3, 5, 6, 7, 8 to 18, 25 |
| 79 | Palette override deferred | HOME.md section 25 |
| 83-87 | Non-goals (no recipe building, copy only; no test data, no gallery; no raw code) | HOME.md section 1 "What HOME does not do" |
| 91-92 | Recipe-driven; structural changes go to BLUEPRINT | HOME.md section 1 |
| 93 | Original data and recipe never change; same in, same out; what you see is exported | HOME.md section 1 (ADR-090, D-0005) |
| 94 | Engines are declared (`data_engine`, `plot_engine`) | belongs to data engine document and plot engine document; the recipe keys: `recipe_format_spec.md` |
| 95 | Fail instead of warn; recipe with a bug not listed; a data problem told as a file | HOME.md section 3 (ADR-107, D-0760 to D-0768) |
| 96 | Data-agnostic: no field-specific word in code or fixed text (W7) | HOME.md section 0 (entity row) |
| 97 | Positive inclusion | HOME.md section 2 (ADR-071) |
| 98 | Gating and the configuration stage (`CONFIG-REVIEW-1`, the pipeline configurations) | HOME.md section 22; the flag matrix belongs to app features document (`rules_app_features_flags.md` today) |
| 99 | Palette deferred; labels adapt to plot size | HOME.md section 25; the axis-text adjustment belongs to plot engine document |
| 104-113 | Code modules table | HOME.md section 24 (updated to the built modules); the "target" audit modules (step compiler, guard-rail registry, attrition, event log, node renderer): dropped as a list, because the event log is built (`audit_log.py`), the step compiler belongs to data engine document, attrition and node pop-up are in HOME.md section 25 |
| 117-120 | Current state; recipes and tests to rebuild | dropped: a dated status line; the built state is stated per paragraph in HOME.md |
| 124 | Open: right panel kept for the audit steps (node, field, operator, value, reason, initials, date, status, bin) | HOME.md section 13 (D-0779, D-0780, D-0782) |
| 125 | Open: which node to look at; Source list | HOME.md sections 4, 5 (D-0310); in Audit mode replaced by the item shown (D-0652 to D-0655), HOME.md section 10 |
| 126 | The audit copy cannot change the original's steps | HOME.md section 8 (D-0102) |
| 127 | Import third class: a bundle whose files differ from its hashes needs an acknowledgment | belongs to export format (export_specification.md) |
| 128 | Filter on any content type: built | HOME.md section 6 |
| 129 | Auto-label algorithm needs a spec | HOME.md section 25 |
| 130 | Preview rows 100 and "show all"; plot panel collapse | HOME.md sections 2, 7 |
| 131 | Navigation between recipes when the selector is hidden | HOME.md section 25 |
