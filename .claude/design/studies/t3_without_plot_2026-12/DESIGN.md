# Where a table with no plot writes its tier 3 steps (study, 2026-12-17)

Task T3-WITHOUT-PLOT-DESIGN, decision D-1410. A design study: nothing is built. Written by a builder agent; every choice here is a PROPOSAL, Eve decides.
Tags: **DECIDED** (a ledger line taken by Eve), **CONFIRM** (my reading of a decision, to confirm), **OPEN** (not decided), **MINE** (my proposal).

## 0. Flags first

1. **Option C changes a result if it is migrated wrongly.** It moves the tier 3 steps of the 7 shipped plots that have some (found by a search of the recipe folders: 4 plots of `1_test_data_ST22_dummy`, 3 of `cgmlst_hamming`) out of the plot entry. Their tables must be proven identical after the move. It also reconsiders D-0063, D-0343, D-0539, D-1269 and the plot place `T3:<plot>`.
2. **One variant is excluded because it changes plots silently:** a `tier3` on a table that every plot of that table then reads (variant A3). Adding such steps would change every plot built from the table, and T3 would hold steps used by several results, which D-0539 forbids.
3. **Option B reconsiders the literal words of two decisions:** D-1409 ("a recipe with no plots leaves analysis_groups out") and D-1365 ("a result with no extra declaration"). It also keeps tier 3 inside the result entry, which is reading 1 of D-0516, a question she left open. CONFIRM.
4. **Option D answers "where" with "in tier 2".** No tier 3 step is ever written for such a table. That may not be what D-1410 means.
5. **Two records disagree (rule H, reported, not fixed here):** `libs/utils/src/utils/recipe_spec.yaml:63` and `:98` (the help text of `tier2`, which BLUEPRINT's forms show) say tier 2 runs "only when a plot reads this table". D-1365 (built) says tier 2 runs on any table.

## 1. What is true today

| What | Where (file:line) | Tag |
|---|---|---|
| Tier 3 is written only in a plot entry: `tier3: {data_engine, steps}`. A table and a join hold `tier1` and `tier2` only; `tier3` on a table is an unknown key and is refused | `recipe_spec.yaml:53, 90, 116, 159-161`; spec 7.5, 7.7 (`recipe_format_spec.md:441, 530`) | DECIDED (DEC17, DEC50, D-0250) |
| T3 is "the data that goes to a plot, not the plot recipe"; steps shared by several plots go in tier 1 or 2; T3 holds nothing used by different results | spec 7.7 (`:536`) | DECIDED (D-0063, D-0539) |
| Each plot has its own T3, also when two plots read one table | `recipe_graph.py:680` (one node `T3:<plot>` per plot, parent `T2:<target>`) | DECIDED (D-0115) |
| An empty tier equals the one before: T3 = T2 = T1. Nothing extra is built or stored | `orchestrator.py:836-841` | DECIDED (D-0024, D-0343) |
| The one reader of a T3: `materialize_tier3(recipe, plot_id, ...)`; it takes a plot id | `orchestrator.py:800`; parts `build.py:351` (`tier3_parts`), `:367` (`tier3_frames`) | built |
| Stored name: `<recipe>@<target>__T3_<plot>.parquet` | `build.py:257` (`tier3_path_for`) | DECIDED (D-0771, D-0914) |
| Key: the tier 2 key plus `s3` (recipe steps) and `a3` (audit steps) | `table_keys.py:351` (`plot_tier3_key`) | DECIDED (D-0025) |
| Audit places: `T1:<table>`, `T2:<table>`, `T3:<plot>`. The audit copy finds tier 3 holders only in plot entries | `audit_place_view.py:156`; `audit_copy.py:128-139` | DECIDED (D-0662) |
| An empty tier is not a place, except a plot's T3, which is always a place (two plots may share one T2) | data engine, `data_engine.md:320` | DECIDED (D-0346) |
| Export: `<table>/T1_data.tsv` for every table, `T2_data.tsv` when it has tier 2 steps, `T3_data_<plot>.tsv` for every plot | `export_specification.md:59-62`; `export_handlers.py:119, 1305` | DECIDED (D-0457, D-1365, D-1269) |
| HOME greys T3 for a table picked in the Tables list | `app/modules/tables_list.py:33, 85-87` | built from D-1397; D-1410 changes it (task TABLES-LIST-FOLLOWUP) |
| A recipe with tables and no plot is allowed; HOME still refuses it (check T09) | `recipe_check.py:1277-1278` | DECIDED (D-1401), not built (RECIPE-TABLES-NO-PLOT) |
| A table with no plot has a T3, not greyed; with no T3 steps nothing is written | ledger D-1410 | DECIDED |
| Where its T3 steps are written | - | **OPEN** (this study) |

**A fact that matters for every option (verified in code).** A join reads the **tier 1** of its ingredients (`recipe_graph.py:675`, D-1365). So the T2 of a table is read only by the plots of that table. For a table that no plot reads, its T2 has **no other reader**: its tier 2 is already "the steps of this one result". In that case T2 and the wanted T3 are the same table.

## 2. The options, on one example

The example: a table `qc_counts` (isolate counts per quality module, the APP case of A47) that no plot reads, and a last step "keep the modules with at least 5 isolates" for this result only.

**A. `tier3` on the table itself.** `qc_counts: {..., tier1: {...}, tier2: {...}, tier3: {steps: [filter n >= 5]}}`. Sub-variants for a table that a plot also reads: A1 refuse `tier3` there (the checker names the fix: move the steps to tier 2 or to the plot's `tier3`); A2 allow it, plots ignore it; A3 plots read it (excluded, flag 2).

**B. A table result entry in a group** (D-0485: "a result entry with either a plot or a table"; D-1411: "a group that holds a T3 result table"). Beside `plots:`, a group gets `tables:` (MINE, name OPEN):
```yaml
analysis_groups:
  quality:
    ui_label: Quality
    tables:
      qc_counts_result: {ui_label: Isolates per module, target_dataset: qc_counts, tier3: {steps: [filter n >= 5]}}
```
The entry is the plot entry without its drawing part (no `mapping`, `layers`, `theme`). It works like a plot for everything below the drawing.

**C. Tier 3 off the plot, on the table; plots only read it.** One `tier3` per table; a plot has none. Two plots that need different last steps need two tables, made with `from:` (D-1302, decided to add, not designed). This is form 3 of the panel round of 2026-11-22 (`whole_picture_2026-11/sources/tables_as_results/TABLE_FOR_THE_OWNER_5.md`).

**D. No new key: the tier 2 of such a table is its last tier.** The step goes in `qc_counts.tier2`. HOME shows T3 = T2, not greyed (D-1410 met as a fall back). Nothing is added to the format.

## 3. What each option means

| | A (tier3 on the table, A1) | B (table entry in a group) | C (tier3 only on tables) | D (tier 2 is the last tier) |
|---|---|---|---|---|
| What the user writes | `tier3` next to `tier2` in the table | a `tables:` entry in a group, only when there are T3 steps (or a tab is wanted, question 3) | `tier3` in tables; plots lose `tier3`; derived tables with `from:` | nothing new: steps in `tier2` |
| HOME | "Table to view: T3" of the table shows its T3 | the table is a sub-tab of its group (the plot area says "the result is a table", the preview opens at its T3, D-0485, D-0487); the Tables list needs a rule when a table has several entries (question 6) | T3 of every table; plots show the T3 of their table | T3 shows T2 |
| Audit places | new place for a table's T3 (not `T3:<table>`: no check that a plot id differs from a table id was found, so the id could clash) | `T3:<entry id>`, the same as a plot (the entry id is unique among plots and tables of the recipe, P07 widened) | `T3:<table>` replaces `T3:<plot>` | T1, T2 only; a step "at T3" is written at T2, which has one reader (D-0346, CONFIRM) |
| Several readers of one table | a table T3 and plot T3s are two kinds of node; A1 forbids mixing | one more reader beside the plots: the same picture as today | readers share one T3: against D-0539 unless one table per plot | not covered: a table that a plot reads has no private result table |
| Export | new file `<table>/T3_data.tsv` | `<table>/T3_data_<entry>.tsv`, today's pattern | rename of every plot file | none new (T1, T2 files) |
| Audit recipe and copy | the copy can add `tier3` to a table (like plots, D-0346 exception) | the copy writes at the entry's `tier3`; with no entry, at T2 | rewritten | unchanged |
| Stored names and keys | new name `<recipe>@<table>__T3.parquet`, a new key function | unchanged form `__T3_<entry>`; `plot_tier3_key` read for any result entry | all T3 names change | none |
| Existing recipes | no change (the key is refused today) | no change | 7 shipped plots move (flag 1) | no change |
| Checker | `tier3` allowed on schema and join; new rule A1 | new group key, its element, P07 widened, a table entry with drawing keys refused (D-0487), T09 rewritten | many rules | none |
| Links | A49 yes; A47 no (a plot's T3 still has no name) | A49 and A47 (the entry has an id and a `ui_label`); compatible with `from:` (D-1302): form 4 of the panel = `from:` + a result's private `tier3` | the renewal-scale change of A49 | answers A49 by "not needed"; A47 not covered |
| Effort, risk (information only) | medium | medium, plus HOME tabs for a table | large | small (display only) |

## 4. Recommendation (MINE) and counter-arguments

**Option B**, with `tables:` beside `plots:` in a group, and the D-0346 collapse kept: a table with no entry and no T3 steps is audited at T2.

Why: it is what her own words describe (D-0485 "a result entry with either a plot or a table", D-1411 "a group that holds a T3 result table"). It keeps one meaning of T3 (the private last steps of ONE result, D-0539) for plots and tables alike. It reuses every T3 mechanism by entry id (place, stored name, key, export file), so no existing name changes. It gives A47's result table a name. It is the private-steps half of the panel's form 4, so it does not block `from:` (D-1302).

Counter-arguments:
- **D is enough today and is correct by construction** (the fact of section 1). B adds a second way to make a table a result: automatic (D-1365) and declared.
- **D-0516:** she asked for tier 3 to be defined like tiers 1 and 2, before the results. B keeps it inside the result (reading 1). A does what she asked there, for tables.
- **D-1409 and D-1410 wording:** under B a tables-only recipe with a T3 step has `analysis_groups`, and an entry with no steps may count as "an empty entry".
- **The renewal (A47, A49) may redo this** with `from:`; building B now may be built twice.

## 5. Questions for Eve

1. Which option: A, B, C or D?
2. If B: the key. `tables:` beside `plots:` (my proposal), one `results:` mapping with a kind, or a plot entry without drawing keys (the `show` idea she found weak, D-0487)?
3. If B: may a table entry exist without tier 3 steps, only to show the table as a tab of a group, or only with steps (D-1410 "no empty entry")?
4. If B: does D-1409 read as "a recipe with no results (no plot and no result table) leaves analysis_groups out"?
5. If A or B: may a table that a plot reads also have its own result table (the A47 summary beside its plot)? I propose yes under B.
6. If B: in Exploration, a table picked in the Tables list that has two table entries: what does T3 show? My proposal: T2, with one sentence naming the entries, which are opened by their tab (as D-1413 for plots).

## 6. Not verified

Nothing was run. The line numbers were read on dev `b807fe83`. Whether BLUEPRINT's forms show the stale `tier2` help text to the user was not checked. The effort column is reasoned, not measured.
