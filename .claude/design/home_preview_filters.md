# HOME: Exploration (preview filters and column choices)

> **HISTORICAL, see `.claude/design/home_audit_what_is_true_now.md` (2026-11-26).** This is a dated record. Where it speaks of plots as the scope of a step ("This plot only / All plots / All plots except", per-plot stacks, a propagation dialog), of "My view", of "the plot's table" or "plot data", or of an audit that is written only at T3, the page "what is true now" and the ledger lines D-0662 to D-0667 win; nothing below is edited.

**Status:** 2026-11-11, agreed with Eve (history of the comments: git commit 5b59a4a), checked again in the full
consistency review. Companion: `home_audit_steps.md`. Decision record: ADR-099. Since 2026-11-20 (slice B) most of this page is built; each mark says which. Marks: **[built]** = in the app today, **[to build]** = decided,
not built.

## 1. The rule, in one sentence

**Exploration only helps you look at the data you are looking at right now. A preview filter or column choice is
never saved, never exported and never changes a plot. To change what a plot shows, use audit mode
(`home_audit_steps.md`).**

> **DECIDED (Eve, 2026-11-12): "Result" is what the plot reads, its own table: T3 when the recipe defines one for it, otherwise T3 = T2 (equivalent). The data shown in Exploration must be that table; the three stages are shown as they exist. To recheck in the code when the screen is rewritten.**
>
> **Why (the note to recheck):** "Result (T2)" may in fact be **T3** for a plot, because the recipe can give a plot its own data steps (a plot-level filter in its spec, plot-specific formatting). The engine applies the plot's `filters:` when it draws (VizFactory), while the data preview shows the table T2, so the table and the plot can differ for such a plot (reasoned, not tested; no shipped plot uses `filters:`). Exploration may need the three stages T1, T2, T3 (one more choice) and the data shown must be what the plot reads. To be rechecked when the Exploration screen is rewritten.

## 2. Where it lives [built 2026-11-20, slice B]

- The header strip becomes **Exploration**: one selector of the open plot, built as **Table to view: Source | T1 | T2 | T3** (D-0310, 2026-11-20, adds Source; Source shows a source table as read from the file, chosen in a second list "Source table") (decided 2026-11-13, Eve; replaces "Raw (T1) | Result (T2)": "Raw" meant T1, the data after the recipe's first steps, not the original file; T3 is the Result, the data the plot reads; the original source files are the roots of the lineage and are shown in the node popup). The old "Plot to show"
  choice goes (the plot is always the recipe's Result plot) and so do the grey explanations under the
  selectors: more space.
- **My view and Compare leave the strip** and live in audit mode.
- Exploration and audit mode are **exclusive**: opening one minimises the other. The **mode switch**
  (Exploration | Audit mode) is shown only with the sandbox flag. As built it is the first row of the header strip ("Mode:"), not at the left of the group-tabs row.
- The left panel keeps the name **Filters**. Its header names what it acts on, for example "Filters: Raw table of
  MLST_with_metadata". There is no Send to Audit here. **Under the hood** the same filter form serves two
  tools: in Exploration its button is "Add to preview" (a lazy filter on the shown table, this file); in the Audit
  audit mode the same form creates an audit step (`home_audit_steps.md`, a recomputation through the lineage). Only the
  form widgets are shared. A short note in the code and in the docs states that the two behave differently.

## 3. What a preview does

| Item | Behaviour |
|---|---|
| Row filter | Hides rows in the **data table** of the stage you are on (Source, T1, T2 or T3). [built] |
| Column selector | Hides columns in the **data table** only. [built] |
| Plot | **Not changed.** Exploration has **one plot: the Result, immutable** (the recipe's plot), always shown whatever the Data selector says (T1, T2 or T3); the selector only changes the table. Decided 2026-11-12 (Eve), replacing "Raw has no plot (NA)"; confirmed D-0327 (2026-11-20). [built 2026-11-20] |
| Data files | Never written; the filter runs on a lazy copy at render time. [built] |
| Export | Never exported. [built] |

## 4. Life of a preview filter

1. **Add**: a row (column, operator, value) goes to the *staged* list. [built]
2. **Apply**: staged rows become the *applied* list, shown in the table. [built]
3. **Trash** on a row removes it from staged and applied at once. [built]
4. **Reset** clears both. [built]
5. **A change of Data view (T1, T2, T3) clears all preview filters and column choices**, with a message
   ("3 preview filters cleared, you changed view"). [built 2026-11-20: the data choice, the source table, the plot tab, the mode and the recipe each clear them with a notice; D-0311]
6. **A change of recipe** clears them. [built]
7. Never saved in sessions, never exported. [built]
> **HISTORICAL (superseded by ledger D-0361, 2026-11-20):** the exploration filters are cleared on a switch between Exploration and Audit mode; current rule: `.claude/design/spaces/HOME.md` sections 2 to 14 (old section 4).
8. Switching between Exploration and audit mode is **not** a view change: the lists are kept, and not applied while
   audit mode is on. [NOT as built: slice B clears the lists on a mode switch, with the notice (a provisional choice of the builder); this point and the code differ, reported for Eve]
   [as built, slice B clears them on a mode switch: PROVISIONAL, open for the owner]

**Why clear on a view change (state this reason in the code as a short `WHY` comment, in the help text and in
the ADR):** a preview filter is built against the columns, names and data types of ONE stage. T1 (Raw) and T2
(Result) differ (wide vs long, renamed columns, Year read as 2022.0 vs text "2022"). A filter carried across a
view change can match nothing, match the wrong rows or be skipped silently. Clearing keeps every preview filter
valid for the data it is applied to.

## 5. Scope

- A preview list belongs to **one view and one dataset** (the dataset of the plot; plots sharing it share the
  list). Each dataset keeps its own list while you stay in the same view. [built differently 2026-11-20: one list whose rows carry the key of the view they were built on; a row of another view is not applied (`t3_audit_engine.rows_built_on`); the list is emptied on a view change]
- The columns offered are those of the current stage, so a preview filter is always valid where it is applied.
  The safety skip ("a stage without the column skips the filter") stays but should never fire. [built]

## 6. Operators (one vocabulary everywhere) [built]

Categories: `= equals`, `≠ not equal`, `∈ any of`, `∉ none of`. Numbers: `= equals`, `≠ not equal`,
`> greater than`, `≥ greater or equal`, `< less than`, `≤ less or equal`, `↔ between`. One selected value reads
"column = value"; several read "any of". Source: `OP_WORDS` in `app/modules/t3_audit_engine.py`.
**SUPERSEDED (Eve, 2026-11-14): the tick `na: keep|remove` replaces "NA (missing)" as a selectable value; see `home_audit_steps.md` section 19.** **Missing values (decided 2026-11-12, Eve, P6; to build):** "NA (missing)" is a visible, selectable value in every value list of a preview filter, so the user decides whether to look at the rows with a missing value or not; the preview says how many rows have no value in the column. The same rule as in audit steps (`home_audit_steps.md` 19); nothing is dropped or kept silently.
**Missing values (decided 2026-11-14, Eve; BUILT, NA-RULE-63 part 2):** the tick "Keep the rows with no value in this column" REPLACES the earlier "NA (missing)" entry in the value lists (2026-11-12, withdrawn: it was never built). It is offered for every operator, preselected by operator (`!=` and none-of: keep; every other operator: remove) and the user can flip it. Under it the dialog says what the tick does for the operator chosen and gives the counts on the table the filter acts on, missing values and NaN apart (`utils.missing_values.dialog_missing_lines`). The choice is recorded on the row as `na` and read by the table, the plot and the results bundle. The text "NA" in a text column is a value, not a missing value. The same dialog and behaviour for audit steps (`home_audit_steps.md` 19).

## 7. Feedback to the user

- Badge on the table: "Viewing: T1 / T2 / T3" plus "N preview filter(s) on, not saved". [built]
- The row count line ("Viewing rows a through b of N") is the user's check that a filter worked. [built]
- **Export and session in Exploration only (decided 2026-11-12, Eve, P4a).** The configuration offers the same export as with audit (publication bundle, reproducibility add-on, Import, ADR-097) with the audit parts absent. Preview filters and hidden columns are never saved, so they cannot be exported: the export text says "The export contains the Result plots and their data. Filters you used to look at the data are not exported." A session holds only the recipe and data reference (the old sections 7.1 and 7.2 of the rules file are stale on this and on the recipe files in the standard bundle: to correct in stage 3).
- **Notice in the Filters panel (decided 2026-11-12, Eve; to build).** It never mentions a function that the configuration does not have.
  - Exploration only, no audit mode: "Filters here change the table you are looking at. They are not saved and never exported. The plot is the Result and does not change."
  - Exploration with audit mode available: the same text plus "To change a plot, use Audit mode."

## 8. Help text for the user (to write with the change)

Two short explanations must be in the "?" help, the user guide and the FAQ:
1. **Why filters clear when you switch Raw/Result:** the two views have different columns and data types, so a
   filter made on one could give wrong results on the other.
2. **What a filter applies to:** the data you are looking at (this view, this dataset); plots that share the
   dataset share the filter; other datasets have their own. Filters are for looking, not for changing results:
   use audit mode for that.

## 9. Edge cases (each needs a test)

zero rows left; all rows kept; all columns hidden; same row added twice; remove the first, the last, all rows;
remove one of several applied rows (the table must refresh at once); staged but not applied; Reset with
staged-only rows; filter on a column absent from the stage; value type differences (int vs float vs text);
between inclusive/exclusive; recipe switch with filters on; Home -> Gallery -> Home; plot tab on another
dataset (own list); very wide table; view change with filters on (cleared, message shown).

## 10. What changes from the app today

1. One global list -> one list per (view, dataset).
2. Preview no longer changes any plot.
3. My view and Compare move out of the strip into audit mode; the "Plot to show" choice goes; a mode switch is added.
4. Clear on view and recipe change, with a message and a `WHY` code comment.
5. Strip renamed Exploration; the Filters panel keeps its name and its header names the target view.

## 11. Tests (browser, data oracle, screenshots)

Each test compares the table (row count line and values) with the same filter applied directly with Polars on
the same stage, and saves a screenshot per step to `tmpAI/`. One test per edge case of section 9, plus: the plot
image on Result is byte-identical before and after Apply; nothing is written under the anchors folder; the
export contains no preview filter; mutation check of each rule (break it once, see it fail).
