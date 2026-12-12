# Checklist: pages of `docs/` that describe HOME

**Complete: no (the six main pages and the glossary pages were read in the lines named; the other pages only by grep).** Method: read `user_guide/audit_pipeline.qmd` (all lines), `system_transparency.qmd` (all), `reproducible_plots.qmd` (all), `workflows/dashboard_app.qmd` (all), `appendix/data_lifecycle_theater.qmd` (all), `user_guide/glossary_and_feedback.qmd` (all), `workflows/ui_app_features.qmd` (the HOME lines found by grep, 35-152 and 374-390), `appendix/FAQ.qmd` (59-90), `appendix/Terminology.qmd` (grep), `user_guide/understanding_your_export.qmd` (grep); then `grep -rn` over `docs/**/*.qmd` for the retired words (sandbox, Yellow node, Apply gate, Send to Audit, plot_scope, preset, aesthetic override, Plot Style). The docs pages STAY (D-1260: the user book follows the design documents). This lists each HOME statement and whether it agrees with `.claude/design/spaces/HOME.md`; a stale statement is a FINDING (page:line, what is stale, which D-number or HOME.md section says otherwise). The session lines of these pages are in `.claude/design/consolidation/sessions/docs_pages.md` and are not repeated, except that `audit_pipeline.qmd` 223 and 225 and `workflows/user_preferences.qmd` 29 are stale there. Only DECIDED lines taken by EVE count; where the code differs from HOME.md this is said.

## A. Statements that agree with HOME.md

| Page and lines | What it says | Disposition |
|---|---|---|
| `user_guide/audit_pipeline.qmd` 5-17 | Mode (Exploration, Audit); "Table to view" in Exploration only; one plot in Audit mode; the right panel follows the item shown | HOME.md section 4, 5, 10, 13 |
| `audit_pipeline.qmd` 25-34 | The audit copy; the original is never touched; steps only added, with a reason | HOME.md section 1, 8 (D-0102, D-0143) |
| `audit_pipeline.qmd` 46-57, 63-83 (one way: Show, stage, Try, reason, Confirm and add) | The one way to create a step | HOME.md section 11, 12 |
| `audit_pipeline.qmd` 59-61, 89-124 | Place as scope; one place on a path; what cannot be chosen; the legend of the map; the tag of a joined table; "built from" | HOME.md section 8, 9 |
| `audit_pipeline.qmd` 128-134 | Table files and audit recipe of an export made in Audit mode | `export_specification.md` (export document); HOME.md section 18 only points to it |
| `audit_pipeline.qmd` 135-153 | How to write a reason | HOME.md section 12 (D-0026: hashtags are a suggested convention) |
| `audit_pipeline.qmd` 155-186 | Join key: drop refused where a later join needs it; filter on a key allowed with a warning | HOME.md section 11 (D-0358, D-0371, D-0861) |
| `user_guide/system_transparency.qmd` 51-91 | Tabs from the recipe; the two tables of modes; "Table to view"; folds kept; the Filters panel | HOME.md section 4, 5, 6, 7 |
| `workflows/ui_app_features.qmd` 109-145 | Group B: mode switch, "Table to view", Compare, the flags and their fatal pairs | HOME.md section 22 (D-0018) |
| `user_guide/reproducible_plots.qmd` 1-81 | The seed, the order of rows, what the export records | plot engine document; HOME.md section 14 mentions the seed pin |
| `appendix/FAQ.qmd` 63, 85, 87 | Exploration filters change only the table viewed; audit steps are always exported; export refused when files changed | HOME.md section 5, 18 |
| `appendix/data_lifecycle_theater.qmd` 6-8, 25, 60, 77, 84-86 | Banner and current-flow box | HOME.md section 10 to 12 |

## B. Stale statements (findings)

| Page:line | What is stale | What says otherwise |
|---|---|---|
| `user_guide/audit_pipeline.qmd:51`, `:65` (the sentence "a drop only on the Result data of a plot"), `:85-87` ("Dropping columns": "With the Result data (T3) of a plot shown") | A column drop is tried only at a plot's Result data | HOME.md section 11 "A drop at every tier" (D-0878, built 2026-11-30): a drop is tried at T1, T2 or T3. Also the contract section 2 |
| `audit_pipeline.qmd:68` | "A small panel under the Filters buttons says, for each place, how many rows ..." | HOME.md section 11: the answer is the fold-out of the step bar above the data preview (D-0663, D-0893); the trial panel under the Filters buttons is gone |
| `audit_pipeline.qmd:196` | "SPARMVET's automatic conversion of primary-key filters to exclusions only triggers when you explicitly target the key column" | The same page (:169, :175) and the contract 12g.3 say the opposite: no silent conversion, the operator is the truth |
| `audit_pipeline.qmd:277` | "Set-membership comparisons cast both sides to string" | HOME.md section 6 "Values keep their type" (ADR-104 point 7, D-0863): values are compared typed; only Categorical and Datetime compare as text |
| `audit_pipeline.qmd:264` | "If the user enters lo > hi, SPARMVET auto-swaps them" | The contract section 8 says: put in order without a word, as built, not decided. HOME.md section 6 does not say it. Unverified, not clearly stale |
| `audit_pipeline.qmd:223`, `:225` | Sessions: see the sessions checklist | sessions checklist (stale there) |
| `user_guide/system_transparency.qmd:44` | "SPARMVET checks every data analysis recipe once at startup ... a column that doesn't match its declared contract ... is excluded from the selector" | HOME.md section 3 (D-0760, D-0763, D-0768, ADR-107): only the structure is checked at start; the data is checked when the user chooses; a template is never removed because of its data |
| `system_transparency.qmd:134-139` and `:55` of `dashboard_app.qmd` | "Violet nodes: T2 steps; Yellow nodes: your personal T3 additions" | HOME.md section 13 (D-0779): one accordion per tier; the recipe's steps and the audit steps (another colour) are listed under each tier; audit steps are written at any tier, not only T3 |
| `system_transparency.qmd:143` | "At the bottom of the right sidebar ... the Alerts accordion" | HOME.md section 2 and 20 (Alerts are in the left panel; contract section 11d, issue #33, 2026-11-08) |
| `system_transparency.qmd:37` | "tweaking a plot color in the T3 sandbox" | HOME.md section 14 "Removed: the Plot Style panel" (D-0665) |
| `system_transparency.qmd:9`, `:37` (also `:127`) | "T3 sandbox" for the audit; the export fields "Your name" and a preset | HOME.md section 1 (the audit is not a sandbox); the export field is labelled "Bundle label / name" (`app/handlers/export_handlers.py:862`). The preset radio exists in the code (`:867-872`), so the preset line is not stale against the code |
| `workflows/dashboard_app.qmd:45`, `:55`, `:99-101` | Yellow "T3 Sandbox (user)" and "Tier 3 Nodes (User): Light Yellow" | HOME.md section 13 (D-0779); see the line above |
| `dashboard_app.qmd:98` | "Sidebars use `#f8f9fa`" | `rules_css_style_spec.md` section 1a: sidebars use `#c0c0c0` (the page itself says `#c0c0c0` at :53 and :55) |
| `workflows/ui_app_features.qmd:53` | Row "T3 sandbox (wrangling)" | HOME.md section 1 and 22: the audit adds filters and drops, never wrangling; the flag is `t3_sandbox_enabled` (name only) |
| `ui_app_features.qmd:65`, `:71` | "T2 blueprint (Violet) and the user's T3 additions (Yellow)" | HOME.md section 13 (D-0779) |
| `ui_app_features.qmd:380` | "add your own processing steps in T3 ... export individual graphs" | HOME.md section 1, 18: the audit adds filters and drops; no scope choice, every export holds all plots (D-0292) |
| `ui_app_features.qmd:386` | "Gallery for browsing and cloning examples ... the full action registry in the audit panel" | HOME.md section 1 and 8: no cloning (ADR-093; `rules_ui_dashboard.md` section 5); the audit offers only filters, drops, removals by key (D-0322) |
| `user_guide/reproducible_plots.qmd:83` | Reshuffle button shown on plots with no seed written; "also when the audit trail is switched off in your app features" | HOME.md section 14 (D-0341): Reshuffle is offered only in Audit mode, so only with the audit on |
| `user_guide/glossary_and_feedback.qmd:16` | Tier 3: "scoped strictly to five node types ... aesthetic overrides, and a YAML escape hatch" | HOME.md section 8 (three kinds of step; D-0665 removed aesthetic overrides; the YAML step type was removed) |
| `glossary_and_feedback.qmd:14-15` | Tier 1 only converts to Parquet; Tier 2 combines Anchor and Ingredients | `rules_data_engine.md` section 1 and the page's own line 30: the join is made in tier 1 (data engine document) |
| `glossary_and_feedback.qmd:19-21` | "Terms of the audit redesign (planned, not built yet)" | HOME.md section 8 to 12: Audit mode is built; only the attrition table (:32) is not built (see MISSING in the report: D-0026) |
| `appendix/Terminology.qmd:17`, `:19` | Leaf (Tier 3) as the view of filters and audit steps; "Audit steps: the Tier 3 decisions" | HOME.md section 8: steps are written at a place at T1, T2 or T3 (D-0535, D-0541) |
| `appendix/FAQ.qmd:77` | Table "Affects plots? Filter panel: Yes" | HOME.md section 5 (D-0327): an exploration filter never changes a plot. Most serious of the list: it says the opposite of the central rule |
| `appendix/FAQ.qmd:67` | "Filters ... are applied at render time via Polars predicate pushdown" | HOME.md section 5: an exploration filter reaches no plot and no stored table; it changes the table viewed only (`rules_viz_factory.md` section 4) |
| `user_guide/understanding_your_export.qmd:84`, `:147` | "your full T3 audit trail"; "every audited T3 step" | HOME.md section 8: audit steps are written at any tier |
| `workflows/blueprint_architect.qmd:133` | "mirrors HOME's T3 Apply gate" | HOME.md section 11, 12 (D-0672): HOME has no Apply gate; a step is added with "Confirm and add" |
| `blueprint_architect.qmd:150` | Audit nodes include "aesthetic overrides" | HOME.md section 14 (D-0665) |
| `foundations/data_tiering_adr.qmd:38` | Audit trail "pre-populated with a copy of Tier 2's audit trail (Violet nodes); user decisions as Yellow nodes (... aesthetic overrides)" | HOME.md section 13 and 14 (D-0779, D-0665) |
| `deployment/deployment_guide.qmd:239`, `:240` | "No T3 sandbox" / "Full T3 sandbox" | HOME.md section 22 (names only: "the audit") |
| `appendix/data_lifecycle_theater.qmd:12-79` | The earlier "Tier 3, Active Pane, Comparison Theater" design | The page is `draft: true` with a banner and a task DOC-TIER-PROSE-REFRESH-1; not published. Decide: refresh or archive |

## C. Where HOME.md and the code differ (not a docs finding)

| Place | Finding |
|---|---|
| HOME.md section 18 "Two ticks, Publication and Reproducibility (D-0298), built" | The code has ONE checkbox, "Also include a reproducibility/reimport bundle" (`app/handlers/export_handlers.py:801-805`), a "Quality" radio (Web / Presentation, Publication) at `:867-872` and the plot and report format radios. D-0298 (two ticks and one button) is decided; the docs pages (`understanding_your_export.qmd:145`, `system_transparency.qmd:127`, `FAQ.qmd:83`) describe what is built. "Built differs"; HOME.md section 18 needs that tag |

## D. Not found in the docs

| Missing statement | Source |
|---|---|
| The missing-values tick (`na` keep or remove) and the empty-text sentence in the filter text | HOME.md section 6 (D-0042, D-0043, D-0865): the operators appendix of `audit_pipeline.qmd` (241-298) lists only number and category columns; the date, time, duration and true/false operators are absent |
| The draft text "the node you tick expresses the intent" (D-0199, D-0200) | `studies/scratch_records_2026-11/panel/audit_docs/intent_text_draft.md`: HOME.md section 8 says the help says it; no docs page has the sentence |
