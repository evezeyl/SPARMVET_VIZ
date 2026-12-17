# Exploration reaches any table: small design (EXPLORATION-ANY-TABLE-DESIGN, D-1378)

Status: PROPOSAL for Eve, 2026-12-17, written by builder-opus. Nothing here is built. Tags: **DECIDED** (ledger number, taken by EVE), **CONFIRM** (my reading of a decision, or a default she should check), **OPEN** (her choice).
Evidence labels: code lines were **read** on `dev` at `166ca32f`; nothing was run.

## 0. What is decided

- **DECIDED D-1378:** in Exploration, "Table to view" can reach any table, also one that no plot reads. A small design comes first.
- **DECIDED D-0457:** a table that no plot reads is exported and must be viewable in the data preview. The line itself leaves open "how the user reaches such a table in HOME (the preview follows the plot today)".
- **DECIDED D-1365, D-1379:** every table can be viewed as a result; every leaf of the recipe (a table or a plot) is a result; tier 2 runs on any table; the metadata's tier-2 steps are built and exported (the metadata is still not an audit place, D-0632).
- **DECIDED D-0327, D-0311:** exploration filters are a sandbox. They never change a plot, a stored table or the export. They are cleared when the viewed table changes.
- **DECIDED D-0310, D-0365, D-0851:** the choice is Source, T1, T2, T3, and it starts on T3. It sits below the plots, just above the data preview, in Exploration only (D-0652 direction, PROVISIONAL as a whole).
- **DECIDED D-0842:** a source file can be seen read-only.
- **DECIDED D-0001:** plots never show T1.

## 1. Today, and what is missing

| # | What the user sees today | Evidence (read) |
|---|---|---|
| 1 | "Table to view" offers four choices. Each is explained as "the table the open plot reads": T1 "the table the open plot reads, after the tier-1 steps" | `app/handlers/home_theater.py:1812-1864`, tooltip `:1839` |
| 2 | Source opens a second list that holds only the source tables that feed the open plot | `home_theater.py:2038-2058`, `_source_tables_of` `:421-427`, `utils/recipe_graph.py:517-527` |
| 3 | T1, T2 and T3 read the `target_dataset` of the open plot's spec. With no plot tab open, they use the first plot of the recipe | `_resolve_active_lf` `home_theater.py:828-875`; `_resolve_active_spec` `:309-331` |
| 4 | The pure reader models Exploration in the same way: the table is `graph.plot_target(plot)` | `app/modules/audit_place_view.py:207-220`, `table_for` `:260-262` |
| 5 | The view key (which clears filters) holds the table the open plot reads | `_current_view_key` `home_theater.py:503-531` |
| 6 | Audit mode can already show any table place. It goes through "Path of the data" and the one reader, `audit_place_view.viewed` plus `table_for` with `Readers` (`tier1`, `tier2` for any table id) | `audit_place_view.py:221-240`; `_audit_readers` `home_theater.py:720-745` |
| 7 | "Path of the data" is drawn in Audit mode only | `app/handlers/lineage_handlers.py:89-92` |
| 8 | The metadata is not a node of the lineage, so Audit mode cannot show it either | `libs/utils/src/utils/lineage_data.py:8-9` |
| 9 | The export already writes the tables that no plot reads (D-0457, D-1365) | `app/handlers/export_handlers.py:109-125` |
| 10 | HOME.md says "How Exploration reaches them is not decided" | `.claude/design/spaces/HOME.md:227`, `:571` |

**What is missing.** In Exploration, a table that no plot reads cannot be reached. The same holds for any table other than the one the open plot reads (an ingredient of a join, the metadata), and for a source table that does not feed the open plot. The engine reads exist (row 6). Only the choice is tied to the open plot.

## 2. What changes: three options

### Option A: a "Table" list in the strip, next to the tier choice (recommended)

```
 Table to view:  ( ) Source  (o) T1  ( ) T2  ( ) T3
 Table:          [ Follow the open plot (AMR profile joint)      v ]
                 [ AMR profile joint      - read by: Heatmap, Bars ]
                 [ ResFinder              - read by a join only    ]
                 [ QC summary             - no plot reads it       ]
                 [ Metadata               - metadata               ]
```
- Source, T1 and T2 apply to the table chosen in the list. T3 has no list. It is always "Result data (T3) of the open plot", because T3 exists only for plots (`audit_place_view.py:156`, place ids `T3:<plot>`).
- The first entry, "Follow the open plot (<name>)", is the default. It keeps today's behaviour: a change of plot tab changes the table. When the user picks a named table, that table stays shown across plot tabs until the user changes the pick (CONFIRM, see choice 2).
- For Source, the list names every source file of the recipe ("as received"), not only those that feed the plot.
- **Pros:** a small change in a place the user already knows. It works with no plot open, and so would work for a recipe of tables only. The metadata can be listed. Nothing new happens in Audit mode. It reuses `table_for`'s Exploration branch, which only needs `viewed` to take a chosen table instead of `plot_target`.
- **Cons:** a second way to name a table, beside the lineage of Audit mode. The list can be long in a big recipe. The user must understand that T3 belongs to the plot and not to the table.

### Option B: "Path of the data" in Exploration too, read-only ("Show" only)

```
 [Path of the data v]  list + map, as in Audit mode, but no "Chosen places", no step bar
   QC summary: Table, T2  [no plot]   [Show]
 Table to view strip is replaced by the item shown.
```
- **Pros:** one way to reach a table in both modes. The user sees where the table sits in the lineage. It reuses the panel and `audit_place_view`.
- **Cons:** it changes D-0652's direction (the lineage serves Audit mode, and "Table to view" serves Exploration). It changes D-0310 for Exploration, because the strip goes or is doubled. It brings a heavy panel into the light mode. The metadata is still not in the lineage (row 8). Staging and Show rules (D-0655) would have to be told apart between the modes. More work in reactive code (`lineage_handlers.py`, R4 rules).

### Option C: extra plot tabs for tables ("Tables" group)

```
 [ QC | AMR | Tables* ]   * a tab made by the app: one sub-tab per result table that no plot reads
```
- **Pros:** close to her earlier idea of a "text plot" (D-0485, D-0515). A result table sits beside the results that are plots.
- **Cons:** it breaks the rule that tabs come only from `analysis_groups`, with no fallback tabs (`ui_implementation_contract.md:22`, ADR-003/004). It reaches only the leaves, not the ingredients or the metadata. D-1365 asks for no extra declaration, so the app would have to invent the tab. **Not recommended.**

## 3. What it touches

- **D-0457: kept, and its open point is filled.** It decided "viewable in the data preview" and "exported". It left "how the user reaches such a table" open. With option A the answer is: the Table list in Exploration (D-1378), and "Path of the data" in Audit mode (built). No part of D-0457 is reversed. The scribe would mark HOME.md:227 and :571 as filled.
- **D-0310 (DECIDED):** the four choices are kept. Only what T1, T2 and Source point at changes: the chosen table instead of the plot's table. The tooltips change (PROVISIONAL words).
- **Export: nothing changes (DECIDED D-0327).** Exploration is never exported, and the tables that no plot reads are already exported (row 9). One record line changes (CONFIRM): the README's "Screen view" (`_screen_view_text`, `home_theater.py:539-550`, written at `export_handlers.py:2357`) adds the table name for T1 and T2 in Exploration, as it already does for Source. The bundle files do not change.
- **Audit mode: unchanged.** The item shown already reaches any table place through the lineage (D-0655). The Table list is not drawn in Audit mode (D-0652). Gap (OPEN, choice 4): the metadata cannot be shown in Audit mode.
- **Filters (DECIDED D-0311, D-0505, D-0506):** the view key gets the chosen table in place of the plot's table, so choosing another table clears the filters with the existing notice. With "Follow the open plot", today's rule holds (two plots on one table keep the filter).
- **Session register: nothing changes.** The data choice is not saved in a session (no `data_view` or `source_table` in `app/modules/session_*.py`; read by search). It is kept across a visit to another user space (D-0938). The new pick joins `data_view` and `source_table` there: a reactive value in `server.py:149-150`, plus the redraw list `app/modules/home_return.py`.
- **What HOME redraws:** the strip (the list is its own output, read isolated, rule R4, as `source_table_ui` is), the preview, its badge and title, the column chooser and the filter form. The plots area does not change: an Exploration plot never follows the table (DECIDED D-0327, D-0019).

## 4. Edge cases

- **A recipe of tables only (no plot):** refused before HOME today by check T09 (`libs/utils/src/utils/recipe_check.py:1267-1268`). The true-now page lists it as open point 3. D-1378 does not decide it (OPEN, choice 5). Option A needs no plot: with none, T3 is off with a plain sentence, and "Follow the open plot" is not offered.
- **The metadata:** the recipe graph has it as a table (`recipe_graph.py:517-521` names it among the source tables). D-1379 makes its tier 2 a result. D-0632 forbids only audit steps on it, so viewing it in Exploration contradicts nothing (CONFIRM, choice 3).
- **A table whose tier 2 only a join reads:** listed as "read by a join only". The info line of D-1380 (task TIER2-LEAF-RESULT-INFO) belongs to HOME's check, not to this list.
- **A table that cannot be built:** the preview shows the plain error in the table's place, never another tier in its stead (the rule of `_resolve_active_lf`, `home_theater.py:871-872`). The list still names the table.
- **A pinned table that disappears** (a recipe change, or a file that the session no longer holds): the pick falls back to "Follow the open plot", with a notice. The same rule as the source pick (`_effective_source_table` `:479-484`), but said in a notice.
- **T2 with no tier-2 steps:** equal to T1, and the badge says "T2 identical to T1" (built). D-0772 clears the filters.
- **T3 while a table that the open plot does not read is pinned:** T3 shows the open plot's Result data. The title names the plot, so the user is not misled (CONFIRM, choice 2).

## 5. Tests that would prove it (each must be able to fail)

1. Pure (`audit_place_view`): `viewed(EXPLORATION, "T1", table="qc_summary", ...)` names `qc_summary`, also when the open plot reads another table and when there is no plot. T3 still names the open plot. Break it by returning `plot_target` again: the test must fail.
2. Pure: the list of tables offered equals every table of the recipe graph (schemas, metadata, joins), each with its "read by" words. One recipe of the demo set plus one built for the test with an unread table and a tier 2 read only by a join.
3. View key: picking another table clears the exploration filters with the notice. "Follow the open plot" keeps the D-0505 rule.
4. Export: a bundle made while an unread table is viewed with a filter in Exploration holds no filter and the same data files as without the view (D-0327). Only the "Screen view" line differs.
5. Browser (qa): open `1_test_data_ST22_dummy`, choose T1, pick a table that no plot reads, and see its rows and title. Switch plot tab: the pick stays. Choose "Follow": the table follows the tab. Visit GALLERY and return: the pick is kept (D-0938).
6. Spec walk: in `app/tests/test_every_recipe_follows_the_spec.py`, every table of every shipped recipe can be read at T1 and T2 through the Exploration reader (one shared test, D-1014).

## 6. Open choices for Eve

1. **Which way?** A (Table list), B (lineage in Exploration) or C (tabs). **Recommendation: A.** Smallest change, decisions D-0652 and the tab rule kept, metadata reachable, works with no plot.
2. **Does a picked table follow the plot tab?** (a) The list has a "Follow the open plot" entry (default, today's behaviour), and a named pick stays across tabs. (b) The pick always resets on a tab change. (c) There is no "Follow" entry, and a pick always stays. **Recommendation: (a).** Nothing changes until the user picks, and a pick is not undone silently.
3. **The metadata in the list?** (a) Yes, labelled "metadata" (viewing is not an audit, D-0632). (b) No. **Recommendation: (a),** because D-1379 makes its tier 2 a result that is exported, and the user should be able to see what is exported.
4. **The metadata in Audit mode** (outside this design's scope, found here): no way to show it today. (a) Leave it so. (b) A grey, read-only node such as the source files (D-0842). **Recommendation: (a) now,** and ask again with the lineage review after the demo (D-0862).
5. **A recipe of tables only** (T09 refuses it): is it now allowed into HOME, given D-1365 and D-1379? **Recommendation:** a separate question. Option A works either way, so this design does not block on it.
6. **The "Screen view" line of the export README names the table** viewed in Exploration. **Recommendation: yes** (a record only; no result changes).

Words in this page that the screen would show ("Follow the open plot", "read by a join only", "no plot reads it") are PROVISIONAL.
