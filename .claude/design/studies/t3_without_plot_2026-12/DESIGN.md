# Where a recipe writes a T3: a shared, named T3 that plots choose (study, revised 2026-12-17)

Tasks T3-WITHOUT-PLOT-DESIGN (D-1410) and T3-SHARED-STUDY-REVISE (D-1417 to D-1420). A design study: nothing is built. Written by a builder agent; every choice marked MINE is a PROPOSAL, Eve decides. This version replaces the first one (options A to D, commit 24e34e48), which was written before her answer 248.0.
Tags: **DECIDED** (a ledger line taken by Eve), **CONFIRM** (my reading of a decision, to confirm), **OPEN**, **MINE** (my proposal).

## 0. Flags first

1. **No option below changes a shipped result silently.** Verified (scratch `tmpAI/t3_shared_study/plots_with_tier3.py`, over `testing/recipes`, `config/data_analysis_recipes`, `assets/gallery_data`, `assets/template_data_analysis_recipes`): 67 plots, 7 with tier-3 steps, and no two plots of one table have equal tier-3 steps (the two multi-resistance plots differ by their group column). So nothing has to move to a shared T3; options E and F only ADD keys. A later rewrite that MOVES steps of several plots into one shared T3 must prove the tables identical first (the order of work of D-1302).
2. **A step at a shared T3 changes every plot that reads it**, a recipe step as well as an audit step. That is the purpose (D-1419). It must be shown: the reach of the place (D-0346) and the affected plots of an audit (D-0023), as for a T1 or T2 place today. Without that, one audit step would change several figures without the user seeing which.
3. **Decisions reconsidered.** D-0539 and D-0063 are already changed by D-1419. Option E also reconsiders DEC17 (a `tier3` is written only in a plot entry; on a table it is refused today, `recipe_spec.yaml:159-161`) and D-0115 (each plot has its own T3: under E a plot that reads a named T3 shares it, and its own steps stay its own). Option F reconsiders D-0344 (a join takes only source tables) if `from:` may start from a joined table. Option B reconsiders the literal words of D-1409 and D-1420 (it puts a table into `analysis_groups`).
4. **Option C is excluded by D-1419**: it removed a plot's own steps, and D-1419 says a plot is its own place with its own steps. **Option A is part of E** (A was one unnamed `tier3` on a table, which cannot hold a long and a wide T3). **Option D** (the last steps of a table go in its tier 2) stays possible as written today, but it does not give T2 into several T3 (D-1418).
5. **Records that now say the old thing (rule H, reported, not fixed here):** "steps shared by several plots belong in tier 1 or 2" in `libs/utils/src/utils/recipe_spec.yaml:132` (the help text BLUEPRINT's form shows), `.claude/design/spaces/BLUEPRINT.md:369` and `:905`, `docs/workflows/blueprint_architect.qmd:37`. True as built, against the model of D-1419.

## 1. The model (DECIDED) and what is built

The model of D-1417 to D-1420 is written in `data_engine.md` section 4.1 and `recipe_format_spec.md` section 7.7. In short: the tiers are a convention against repeated steps and computation; the lineage may branch at every tier; a T3 that several plots need is a named branch and each plot names what it reads (a T2 or a T3); a T3 exists only when steps are written there; tables and plots are places, chosen independently; a plot is its own place (its own steps, mapping, layers).

| Part | Built today | Evidence |
|---|---|---|
| A plot's own steps | yes, the plot's `tier3`; node `T3:<plot>`, parent `T2:<target>` | `recipe_graph.py:676-681` |
| T1 into several T2 | only from a SOURCE table, as a join with one ingredient (section 5) | `1_test_data_ST22_dummy.yaml:327-339` |
| T2 into several T3; a T3 read by several plots | no; only by repeating the steps in each plot | `recipe_spec.yaml:159-161` |
| A T3 of a table that no plot reads | no; its last steps can go in its tier 2 (D-1365) | D-1410 open |

## 2. The options, on one example

The example (invented): the table `ResFinder_with_metadata`. Two plots need the counts per country and status in LONG form (a bar plot, and a dot plot that also keeps the countries with at least 5 samples); a heat map needs them in WIDE form (one column per status); a fourth plot reads the table as it is. And a table `qc_counts` that no plot reads, whose result keeps the modules with at least 5 isolates.

**E. Named T3 on the table; a plot names what it reads (MINE, new).**
```yaml
joins:
  ResFinder_with_metadata:
    ...                                   # ingredients, tier1, tier2 as today
    tier3:                                # NEW on a table: its named T3, each a tier (data_engine, steps)
      per_country_long: {ui_label: Samples per country and status (long), steps: [polars_group_by ...]}
      per_country_wide: {ui_label: Samples per country, one column per status (wide), steps: [polars_pivot ...]}
data_schemas:
  qc_counts: {..., tier3: {modules_min5: {ui_label: Modules with at least 5 isolates, steps: [modif_filter ...]}}}
analysis_groups:
  amr:
    plots:
      share_bar:  {target_dataset: ResFinder_with_metadata, reads: per_country_long, mapping: ..., layers: ...}
      share_dots: {target_dataset: ResFinder_with_metadata, reads: per_country_long, tier3: {steps: [modif_filter n >= 5]}, ...}
      status_heat: {target_dataset: ResFinder_with_metadata, reads: per_country_wide, ...}
      by_gene:    {target_dataset: ResFinder_with_metadata, ...}      # no `reads`: the end of the table, as today
```
Rules (MINE): a named T3 reads the end of its table (its T2, or its T1 with no tier 2 steps), never another T3; its name has the form of a plot id (P03) and is unique within its table; a named T3 with no steps is refused (CONFIRM: my reading of D-1419 "a T3 exists only when steps are written there"); `reads` names a T3 of the plot's `target_dataset`; a plot's own `tier3` runs after what it reads. A named T3 that no plot reads is a result table of its own (D-1410); a recipe with tables and no plot keeps `analysis_groups` out (D-1409 holds as written).

**F. A derived table with `from:` (form 3, D-1302, O13).** The long form is a table of its own, `amr_per_country_long: {from: ResFinder_with_metadata, tier1: {steps: [polars_group_by ...]}}`, and the plots name it in `target_dataset`. Not designed yet: where `from:` sits, whether it reads the T2 or the T1 of its source, its tiers (D-1302 order of work: complete examples first, then a trial rewrite).

**B (revised). A table result entry in a group** (`tables:` beside `plots:`, with a private `tier3`; first version section 2). It gives one table its own last steps; it does not let several plots share a T3.

## 3. What each option means

| | E: named T3 on the table | F: derived table with `from:` | B: table entry in a group |
|---|---|---|---|
| What is written | `tier3: {<name>: tier}` on a table or join; `reads: <name>` on a plot | a new table with `from:` and its own tiers; plots target it | `tables:` in a group, each with `target_dataset` and `tier3` |
| Shipped recipes | unchanged: no plot has `reads`, no table has `tier3` (verified, flag 1); a plot without `reads` reads as today | unchanged | unchanged |
| HOME places, lineage | new place `T3:<table>.<name>` between `T2:<table>` and the plots that read it; plot place `T3:<plot>` unchanged. A dot cannot occur in a table or plot id (`portable_names.py:3`), so the two never clash. The Tables list (D-1397) needs a T3 choice when a table has two named T3 (question 4) | the long form is shown as T1 of a new table, not as a T3: the user sees "T1" where she wrote "T3 long" | the entry is a place `T3:<entry>`, like a plot; no sharing |
| Audit at T3 | an audit step may be written at a named T3; it reaches every plot that reads it (flag 2); `audit_copy._holders` (`audit_copy.py:128-139`) adds these holders | audit places are `T1:`/`T2:` of the derived table: works with today's code | as a plot |
| Stored names, keys | new name `<recipe>@<table>__T3.<name>.parquet`; key = T2 key + a new part `b3` (its steps) + its audit part; a plot that reads it: that key + `s3` + `a3`. A plot without `reads` keeps exactly today's key (`plot_tier3_key`, `table_keys.py:351-362`), so no stored table of a shipped recipe is rebuilt | T1 key of the derived table must chain the key of its source's end (new) | today's `__T3_<entry>` form |
| Export, audit recipe | a new file per named T3, `<table>/T3.<name>_data.tsv` (MINE; written always, like D-1269 for plots, question 6); `T3_data_<plot>.tsv` per plot unchanged; the audit copy writes at the end of the named T3's `steps` | a new table folder with T1/T2 files | `T3_data_<entry>.tsv` |
| Checker | `tier3` allowed on schema and join as a mapping of named tiers; new codes: name form and unique, empty T3 refused, `reads` names a T3 of the target; join actions refused there (ST05 already) | `from:` rules: one source, no cycle, what it reads; D-0344 revisited for joined sources | new group key, P07 widened, T09 rewritten |
| BLUEPRINT | new action "New T3" at the end of a table (today `offers_at` offers no T3 at a T2 end, `recipe_branch.py:124-157`); "Reads" field in the plot form; tree and map nodes; "copy steps" exists | new action "New table from the end of this table" | a table entry form |
| Effort, risk (information only) | medium to large: every reader that takes `T3:` to mean "a plot" must be found (`audit_place_view.py:156, 201`, `lineage_data.py:51`, `opening_build.py:86-90`, `orchestrator.py:800`, `tables_list.py`, `export_handlers.py:1305, 2088, 2286`); low risk of a silent change (flag 1) | large, and the design of `from:` comes first | medium; does not meet D-1419 |

## 4. Recommendation (MINE) and counter-arguments

**Option E**, with `reads` optional (absent = the end of the table, as today), a named T3 that reads only the end of its table and feeds only plots or stands as a table result, and the plot's own `tier3` kept. Keep `from:` (D-1302) for what it was decided for: a table that CONTINUES from a joined table, with tiers of its own and joins. The line between them (MINE): a named T3 is the last format before the plots and is never joined or continued; a derived table is a table.

Why: E is her own model in her own words, "T3 long" and "T3 wide" read by plots that name them (D-1418, D-1419). It defines T3 like tiers 1 and 2, on the table, before the results, the same for a table and for a plot (her request D-0516). It answers D-1410 (a table with no plot writes its T3 on the table) without touching `analysis_groups`, so D-1409 holds as written. No shipped recipe and no stored key changes.

Counter-arguments:
- **Two ways to share a table** once `from:` is built: a named T3 and a derived table can both carry "counts in long form". The checker can hold the line above only for what it can see (a named T3 has no join and no further T3); the choice between them stays the recipe maker's.
- **One key, two shapes**: `tier3` is a mapping of named tiers on a table and a single tier on a plot (question 3).
- **F covers more**: it would also give "T1 into several T2" for a joined table, which E does not.
- **The sweep of `T3:`**: many readers assume that a T3 place is a plot; missing one would show a wrong table, so the build needs a complete list first.

## 5. Can BLUEPRINT make a one-table branch today? Yes, from a source table.

A one-table branch is a join with one ingredient, the table itself, whose tier 1 continues from that table's T1 (as `QA_L50_integer` and `QA_ST_with_NA`). Read: `offers_at` offers "New join" at the T1 end of a source table (`recipe_branch.py:124-143`); the form's "Join with these tables" may be left empty (`screen.py:1152`), and the screen hands `others=[]` (`screen.py:1186`); `new_join` takes `others=()` by default (`recipe_branch.py:218`); the checker asks for at least one ingredient (J04, `recipe_check.py:928`). Ran (scratch `tmpAI/t3_shared_study/one_table_branch.py`, on a copy of the demo): `new_join(raw, "T1:Quast", "Quast_branch", [])` writes `ingredients: [{dataset_id: Quast}]`; a step added to its tier 1 is kept; the check adds only the advice J03 (no description); the lineage draws `T1:Quast -> T1:Quast_branch`.

What is missing, in plain words:
- The words: the button is "New join" and the note says "write the steps that join Quast". Nothing tells the user that "New join" with no other table is the way to branch a table into a second T2.
- From a JOINED table it is refused ("A join joins tables, not another join", `recipe_branch.py:143`), as D-0344 says; only `from:` would lift it.
- From a T2 end there is no branch to a T3 (`recipe_branch.py:141`, and the format has no named T3).
- No test applies a one-table `new_join` and checks the result; `test_recipe_branch.py:312-324` calls it with `[]` only to test the id.

## 6. Open questions for Eve (replacing 248.1 to 248.6)

1. Which form for a shared T3: E (named T3 on the table, each plot names what it reads), F (a derived table with `from:`) or B (a table entry in a group, no sharing)? **Recommendation: E**, with `from:` kept for tables that continue from a joined table.
2. If E: may a plot leave out what it reads, meaning the end of its table as today, or must every plot name it (one line in each of 67 plots, results identical)? **Recommendation: may leave it out**; HOME and BLUEPRINT always show what a plot reads.
3. If E: the names. `tier3` on the table for the named T3 and `tier3` on the plot for its own steps, and `reads` for what a plot reads (my proposal); or another key for one of them (renaming the plot key touches 7 shipped plots, results identical)? **Recommendation: keep `tier3` on both, add `reads`**; HOME's words tell them apart ("T3 long of table X", "steps of plot Y").
4. If E: in HOME, a table picked in the Tables list that has two named T3: what does "Table to view: T3" show? **Recommendation: T3 lists the table's named T3, one choice each; with one it is shown directly.**
5. "T1 into several T2" (D-1418): is the one-table join (built, BLUEPRINT can write it) the form for a source table, and `from:` (D-1302) the form for a joined table, or do T2 get named branches like T3? **Recommendation: no named T2 now**; tell the one-table branch in BLUEPRINT's words.
6. If E: is the file of a named T3 always in the export, like the file of every plot (D-1269)? **Recommendation: yes.**

Under E the former questions 248.2 to 248.6 (all about B) dissolve, and recipes with tables and no plot (RECIPE-TABLES-NO-PLOT) no longer wait on the reading of D-1409.

## 7. Not verified

Read and run on dev `9effdc18`. The effort row is reasoned, not measured. The list of readers that assume "`T3:` is a plot" is a first list from a search, not complete. Whether a named T3 could reuse `materialize_tier3` as it is was not tried.
