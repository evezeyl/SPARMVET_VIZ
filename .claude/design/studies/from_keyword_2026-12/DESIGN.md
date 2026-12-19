# Study: the `from:` keyword, named tiers and plots that only draw (2026-12-18)

Status: DESIGN STUDY for Eve. Nothing here is built. Nothing here changes a decision: every point that
reconsiders an earlier line is tagged CONFIRM, every point that is not decided is tagged OPEN.
Task: FROM-KEYWORD-FORMAT (design step). Author: a builder agent (Opus). Base: `dev` 50778632, ledger
lines read on `dev` 8cc74053; updated on `dev` a57f927d (answers 257.17 to 257.21; ledger D-1469 to D-1479
read on `dev` da2e6a8e).

Tags used in this file:

- **DECIDED (D-nnnn)**: a ledger line of Eve, DECIDED. The study only shows how to build it.
- **CONFIRM**: the design needs an earlier decision to change (named), or picks one reading of a decision
  that can be read two ways. Eve says yes or no.
- **OPEN**: no decision exists. Options, pros, cons, evidence and a recommendation are given.
- **PROVISIONAL**: a word, a name or a message text the study proposes; changed freely later.

**Update 2026-12-18, answer 257.1 (D-1450).** Eve chose option a with the sharing rule. Section 5 is rewritten
for it, and every place that assumed option b (the counts, the migration table, stored keys, the data choice
of HOME, BLUEPRINT's branch offers, the build plan) is changed. Each such place says so ("257.1"). The points
that D-1450 does not answer stay OPEN (they are listed in section 5.5). The relay (channel block M-eve-257.1)
says she also accepted the change of the stored label (s3 to s2) and the rebuild by choosing a; the ledger line
D-1450 does not record that as her words, so section 7.5 states it as a consequence to confirm (CONFIRM), not
as decided.

**Update 2026-12-18, answers 257.2 to 257.16 (ledger D-1451 to D-1468, committed e39f09f2).** Eve answered
fifteen more points. What changes in this file: a named T2 writes NO `from:` (D-1455; `from:` is written only
where a place could read something else: a joined table, a named T3, a plot; a source table keeps `source:`,
D-1453); a joined table writes `from: [A, B]` in place of `ingredients:` (D-1454); a named T2 or T3 without
`ui_label` is an error (D-1451); named T2s and T3s are written inside their table (D-1452); the audit step
rule (D-1456); one export file per non-empty named place without `_data` in the name (D-1458); old sessions
and bundles refused with one plain line (D-1459); relative data paths in the same change (D-1460); HOME's
choice shows `T2: <ui_label>` and `T3: <ui_label>` (D-1461); one name space per recipe (D-1463); the merge of
repeated steps is fine and not forced (D-1462, D-1464); the demo place names are proposed by the data
scientist agent later (D-1465); two plots may read one named T3 (D-1466, D-1419 kept); a shared step goes
into one named T3 after the named T2, no repeat, no T4 (D-1467); points 257.19 and 257.21 are covered by
257.11 and 257.8 (D-1468). Still OPEN at that update: 257.17, 257.18, 257.20 (all answered since, see the next
update), and three points found while correcting (now questions 263 to 265). Every choice of the study that is not her word is marked PROPOSAL.

**Update 2026-12-18 (second round), the data-science review.** The review `tmpAI/panel/from_graph/scientist.md` of the main checkout (with its runs `scientist_commute.py` and `scientist_keys.py`) finds the directional reading sound and adds three pitfalls (P1 a row step after counts, OPEN for Eve; P2 the completion of the ids is a data edge; P3 a deduplicated place), two reader facts (joins read T1; the order of a join's `from:`), a required gate for the move of D-1469, and more key gaps for S2. Written in sections 0, A, 3.2, 6, 7.3, 7.4, 8.1, 8.2, 9.2, 9.3, 12 and 14. None contradicts a decision.
The same round follows Eve's answer 259.5a, `FOR_EVE/QUESTIONS.md` question 259; no ledger line yet: every table has T1, T2 and T3, then the plot; a tier
with no steps equals the one before it, so T3 always exists and is the data the plot uses; HOME's data choice
starts on T3, as built. The study is corrected where it said or implied otherwise (A.2, 5, 6 F08, 7.3, 9.1, S5).

**Update 2026-12-18, answers 257.17 to 257.21 and the flags (ledger D-1469 to D-1479, committed on `dev`
da2e6a8e; this file was branched from `dev` a57f927d).** Every point of question 257 is now answered. What
changes in this file: the GRAPH RULE (D-1469, answer 257.17): a change that must reach all descendants of a node
is added at the node, a change that must reach only some descendants is added at those descendants; so in ST22
the shared step moves into one shared named T2 and each multi-resistance plot gets its own place after it
(section A, 5.5 ii, 11). The LEVEL RULE (D-1470, answer 257.18): no named T3 on a table with no named T2; a tier
with no steps equals the tier before it; it replaces D-1429 on that one point (sections A, 3.4, 6 F05, 10). The
stored label `s3` becomes `s2` with one rebuild (D-1472, 257.20, confirmed), and a stored key is the hash of a
place and of its parents, so a change at a node changes only its descendants' keys (D-1473, her note to 257.20):
section 7.3 now states, per kind of place, what the key hashes, checked against `table_keys.py`, and names two
places where the code must change for the rule to hold (OPEN for S2). 257.19 and 257.21 are confirmed (D-1471,
D-1474). The flags are answered (D-1475 to D-1479). The three new points N1 to N3 are now questions 263, 264
and 265 of `FOR_EVE/QUESTIONS.md` (still OPEN). A new section A ("Directional logic in one page") comes first.

**Update 2026-12-18 (evening), answers 263, 264, 265, 249.42 and 249.44 (`FOR_EVE/QUESTIONS.md`, relayed in the
channel blocks M-eve-263, M-eve-264, M-eve-265, M-eve-249.42; this file branched from `dev` f56c7646; their ledger lines
are on `dev` since b51f0ddc: 263 = D-1514, 264 = D-1515, 265 = D-1516, 249.42 = D-1517, 249.44 = D-1518; the text
cites the question numbers, the baseline table of section 1 gives both).** What changes:
- **264** reverses 257.6 (D-1455): a named T2 WRITES `from: <its table>` (required; it names the T1 of that table and
  never another place); a `from:` on a source table is refused with one plain line. The model is "every node says its
  previous node". Sections 0, A, 2, 3, 4, 6 (F01, F05, F10), 7.1, 10, 11, 12 and 13.
- **263** answers N1: not the private copy (d). The AUDIT, and only the audit, may make a node "steps for this plot"
  between a shared named T3 and one plot, with `ui_label` and `from:`, shown in the lineage and exported like a named
  place; used only for "this plot only" when no empty tier is left. A narrow refinement of D-1426 and D-1428 for
  audit-made nodes. New section 3.7; sections 6 (F12), 7.1 to 7.3, 7.6, 8.1, 8.2, 9, 12 (S1 follow-up, S2, S5, S6), 13;
  its COST in plain words is in 3.7.
- **265**: every export file name loses `_data`, in the same change (section 8.1 lists today's names, read in the code,
  and the new ones).
- **249.42, 249.44**: the plot-component rename (prefixes `plotnine_`, `modif_`, `step_`) is built together with the
  `from:` change, in ONE migration of every recipe. New section 11.5 (the order and what is still open in the rename),
  a new slice SV and a picture baseline S0b in section 12.
- Decided by Eve on 2026-12-19: question 267 (a) to (e) (D-1519 to D-1525, section 0). Still OPEN, written as such and not decided here: the new points found
  while writing this update (section 0, list "New in this update").

This study replaces the earlier study `.claude/design/studies/t3_without_plot_2026-12/DESIGN.md`
(options E, F, B of question 248). That study's facts (the readers that take `T3:` to mean a plot, the
stored names, the one-table branch) are reused here and cited by file:line.

---

## A. Directional logic in one page

Every sentence names its ledger line; what is not her word is marked PROPOSAL.

**1. The graph.** A recipe is a directed graph of PLACES; an arrow goes from the place that is read to the place
that reads it; there is no cycle (D-1469, D-1473; check F04).

| Place | Level | Reads (its parent) | Written as |
|---|---|---|---|
| Source table | T1 | its data file, which the recipe does not name (D-0967) | `source:`, no `from:` (D-1453) |
| Joined table | T1 | the T1 of each source table of `from: [A, B]`; the first is the base (D-1454, D-0344) | `from: [A, B]` |
| Named T2 | T2 | the T1 of the table it is written in, and nothing else (D-1452; answer 264) | inside `tier2:` of its table, `from: <its table>` (required, 264; reverses D-1455 on this point) |
| Named T3 | T3 | one named T2 of the same table (D-1470) | inside `tier3:` of its table, `from: <named T2>` |
| Steps for this plot (made ONLY by the audit, answer 263) | after a named T3, before one plot | one named T3 that several plots read | `ui_label`, `from: <the shared named T3>`, audit steps only; never in a recipe a person writes (section 3.7) |
| Plot | leaf | one table, named T2 or named T3 (D-1425); in an audit recipe also a "steps for this plot" node (263) | `from:`; it only draws, it holds no step (D-1426) |

Three facts of reading that the table does not show at a glance (data-science review, verified in the code):
- **A join reads the T1 of its tables, never a named T2** (D-0344). A source table has two data sets a user can
  see: its named T2s (read by plots, for example `amr_heatmap`) and its T1 (read by every join, for example
  `ResFinder_with_metadata`). A step added at a table's named T2 never reaches a joined table that reads that
  table. The screen that lists the readers of a place must say it ("joins read T1, not this place"; 8.2, 9.3).
- **The order of a join's `from:` changes the rows**: the first is the base, the others are joined onto it, and
  the row order and the left join follow (D-1454, D-0115). A reorder must not be silent (PROPOSAL: a check or a
  screen line, section 3.2; `[A, A]` needs a rule, PROPOSAL: refused).
- **The completion of the ids is an edge between tables** (D-0613, `id_completion.py`). When tables take part in
  the completion, the ROWS of each (the added lines with the marker) depend on the ids of every other table that
  takes part. It is a data edge, not only a key edge, and `from:` does not show it. So "no place reads a sibling"
  holds for the arrows of `from:`, not for the completion: the lineage and the README of the export must show
  this edge (9.2, 8.1; the form of the line is PROPOSAL).

**2. The levels.** T1, T2, T3, and nothing beyond (no T4, D-1428) in a recipe a person writes. The one exception is
the node "steps for this plot" that only the audit makes (answer 263, section 3.7): it is not a fourth tier a recipe
can use, it exists only in an audit recipe. A level is never skipped: a named T3 exists
only on a table that has a named T2 (D-1470). Every table has T1, T2 and T3, then the plot; a level with no steps
is not WRITTEN (no named place, no stored file, no key of its own), but it exists as data: it equals the level
before it (T2 = T1, T3 = T2), so T3 always exists and is the data the plot uses (Eve's answer 259.5a, `FOR_EVE/QUESTIONS.md` question 259; no ledger line yet; D-1470,
D-1419). A table with no named T3 has a T3 equal to its T2, which equals its T1 when there is no named T2; a plot
whose `from:` names a named T2 (or a table) draws from a T3 equal to that place. In this study "a table with only
a T1" means a table whose only written steps are in T1: its T2 and T3 exist and equal its T1. A table may hold
several named T2s and several named T3s (D-1429).

**3. Where a step goes.**
- The graph rule (D-1469): a step that must reach every descendant of a place is added at that place; a step that
  must reach only some descendants is added at a place of those descendants only.
- A step for one plot only goes into the next empty level before the plot (D-1450). A step needed by several
  readers goes, written once, into the lowest place they all read (D-1428, D-1450, D-1467).
- A step is moved earlier only when the move gives the same values. A REQUIRED gate of the build (the
  coordinator's safety beside D-1469 and the data-science review, not her words; D-1476 already makes the per-plot
  comparison the guard of the migration): the sha256 of every plot table stays equal (S0 golden values), else the
  move is reverted and the repeat is kept and listed with its reason (D-1428). The move of ST22 is result-neutral
  (run, worked example below), but a move is not neutral in general: it fails, for example, when the filled column
  is in the `subset` of the unique step, or when `keep` or `maintain_order` differ. A repeat may also be voluntary
  (D-1462).
- Every new step, an audit step too, is added after the steps the place already holds (D-1456).
- **Pitfall P1 (OPEN for Eve; section 8.2).** At a place whose steps aggregate (group_by, a count, the Wilson
  interval, a label), an audit step runs on the aggregated table, after the counts. A row removal there leaves the
  counts, the interval and the label as they were: the figure then disagrees with its bars without saying so. Not
  new (today the tier 3 of a plot is also appended last), but the graph rule makes such a step look targeted.
- **Pitfall P2 (section A.1).** The completion of the ids links tables that `from:` does not link.
- **Pitfall P3.** A place that removes duplicate rows keeping the first (`samples_one_row`) holds one row per
  sample; a later filter on a hit-level column (a gene, a category) acts on an arbitrary first hit. The screen must
  say that the place is already deduplicated before a step is added there (8.2). Only a `polars_unique` AFTER the last join on the way to the place counts: a join builds new rows (review of S5, FROM-HOME-FIX).
- A step meant for one plot that reads a shared named T3, where no level is left below (answer 263): the audit offers
  the regular places first (the shared T3 itself when the change must reach all its plots); for "this plot only" it
  makes the node "steps for this plot" between the shared named T3 and that plot (section 3.7, 8.2).

**4. What a key hashes** (D-1473; detail and code lines in 7.3). The key of a place is the key of what it reads
plus its own part: T1 = engine + the definition of the table and of every table upstream + the content of the
data files it reads (+ its audit steps); named T2 = the T1 key + `s2` (its own steps and engine); named T3 = the
key of its named T2 + `s3`; a plot has no key. So a change at a place moves its own key and its descendants'
keys, and no sibling's. Exceptions, all on the side of an extra rebuild and never of a stale table: the global
parts (cache version, engine versions, the recipe's shared top-level parts) move every key; the completion of
the ids ties the tables that take part to each other (D-0613): their keys AND their rows, a data edge (A.1); the
coarse fallback (ADR-101 point 3). Several places of today's code must change for the rule to hold once named
places exist (7.3, OPEN for S2).

**5. What HOME shows.** The data choice: Source, T1, `T2: <ui_label>`, `T3: <ui_label>`, the id on hover (D-1461,
D-1471). With a plot open: the places on its path; the choice starts on T3, the data the plot uses (259.5a, as
built): the named T3 its `from:` names, or a T3 equal to the named T2 or table it names. The lineage
shows nodes by `ui_label` and `why`; a plot's figure hangs on its `from:` place (9.2). Before a step is added at
a place, the screen lists every plot that reads it (D-1456, D-1475), says when joins read the T1 and not this
place (A.1), and says what P1 and P3 need (PROPOSAL wording; P1 is DECIDED, D-1520 and D-1521). In an audit, a
plot that reads a shared named T3 and got its own steps shows the node "steps for this plot" on its path, between the
shared T3 and its figure (263; the words on HOME's data choice are PROPOSAL, 9.1).

**6. Worked example: ST22, the two multi-resistance plots** (verified in the recipe files; place names
PROVISIONAL, the real ones come from the data scientist agent, D-1465). Today both plots read the joined table
`ResFinder_with_metadata` (T1 only; it joins `ResFinder`, `metadata_schema`, `AMR_phenotype_reference`) and each
holds 9 steps. They differ only by the column they name (`country` or `source`). Step 1 is `polars_fill_null` on
that column; step 2 is `polars_unique` on `sample_id` (`keep: first`, `maintain_order: true`), the same in both.
After D-1469 step 2 is moved first, into one shared named T2, and each plot's 8 other steps go into a named T3
that reads it:

```yaml
joins:
  ResFinder_with_metadata:
    from: [ResFinder, metadata_schema, AMR_phenotype_reference]
    tier1: {steps: [...its 9 steps, unchanged...]}
    tier2:
      samples_one_row:                       # PROVISIONAL
        ui_label: One row per sample
        from: ResFinder_with_metadata          # answer 264: a named T2 names its table (its T1)
        why: Both multi-resistance plots count samples, not gene hits.
        steps: [{action: polars_unique, subset: [sample_id], keep: first, maintain_order: true}]
    tier3:
      multiresistant_per_country:            # PROVISIONAL
        ui_label: Multi-resistant samples per country
        from: samples_one_row
        steps: [polars_fill_null on country, polars_group_by, 5 x polars_with_columns, polars_sort]
      multiresistant_per_source:
        ui_label: Multi-resistant samples per source
        from: samples_one_row
        steps: [the same 8 steps on source]
# plots: multi_resistance_by_country: {from: multiresistant_per_country, ...}; multi_resistance_by_source: {from: multiresistant_per_source, ...}
```

The keys: T1 of `ResFinder_with_metadata` = `E.rC.dC` (the engines and definitions of the join and of the three
tables it joins, their data files); `samples_one_row` = `<that T1 key>.s2-<its 1 step and engine>`;
`multiresistant_per_country` = `<the samples_one_row key>.s3-<its 8 steps and engine>`, and the same for source.

| A change to ... | Keys that move | Keys that stay |
|---|---|---|
| the fill value in `multiresistant_per_country` | that T3 only | the shared T2, the other T3, every T1 |
| the step of `samples_one_row` | that T2 and both T3s | every T1, every other table |
| a step at T1 of `ResFinder` | `ResFinder` and its places, `ResFinder_with_metadata` and everything under it | `PlasmidFinder_with_metadata` and its places (they do not read `ResFinder`) |
| the named T2 of `ResFinder` (a sibling of the joined table: both read T1 of `ResFinder`) | that T2 and its T3 | the joined table and the multi-resistance places (a join reads T1, D-0344; `table_keys.py:206` leaves `tier2` out of the definition) |

Why the move keeps the values (reasoned as a proof, and run): `polars_fill_null` on `country` changes no
`sample_id` and no row position, and `polars_unique` with `keep: first` and `maintain_order: true` picks rows by
`sample_id` and position only, so both orders give the same rows with the same values. A scratch run of 2000
random frames with missing values in both columns (polars 1.40.1; `tmpAI/from_graph/commute.py` of the worktree,
not in git) found no difference. The data-science review ran the REAL 9 steps of both plots through the
transformer's actions, in the written order and with step 2 first, on 3 x 300 random frames per plot (1800 in
all; ids that differ by case or a trailing space, missing ids, empty and missing countries, NaN and missing
numbers, Categorical columns, all-missing columns, zero rows): no difference in values, types or row order, no
error (`tmpAI/panel/from_graph/scientist_commute.py` of the main checkout). The build still makes the S0
comparison (the REQUIRED gate above). Two things the user must be told, unchanged by the move: `keep: first`
assumes that the flag `multiresistant` is the same on every line of a sample (the comment of step 2 says so;
nothing checks it; otherwise the result depends on the row order of the join), and `samples_one_row` is
deduplicated (P3). An audit step
for the country plot only goes into `multiresistant_per_country` (one reader); a step for both plots goes into
`samples_one_row`, and the screen lists both plots first. With the country plot open, HOME offers Source, T1,
`T2: One row per sample` and `T3: Multi-resistant samples per country`, and starts on the T3.

**CONFIRM for Eve, one line: a word of D-1469.** The ledger line says "each plot keeps its own named T2 for its own steps".
A named T2 reads only the T1 of its table (D-1455; since answer 264 it says so with `from: <its table>`), and nothing is placed under a named T2 except a named T3
(D-1470). A plot-own named T2 beside the shared one would therefore read the T1, not the shared step, and the
shared T2 would have no reader. The only reading that keeps the shared step for both plots is the one above: a
named T3 per plot, reading the shared named T2. It is also the count her question gave for option b (2 named
T2s and 7 named T3s, `FOR_EVE/QUESTIONS.md` near line 402). The data-science review finds it the only reading
consistent with D-1455, D-1470 and that count. The study builds on that reading; she confirms it. Then HOME
labels the per-plot place "T3: Multi-resistant samples per country", which she may have expected as "T2": the
screen and the documentation say why (levels, D-1470).

---

## 0. The short list for Eve (what is answered and what is still open)

Numbers 1 to 15 are the points of the study and are the same as the sub-questions 257.1 to 257.15 of
`FOR_EVE/QUESTIONS.md`; 16 to 21 are 257.16 to 257.21. DECIDED means a ledger line of Eve (the number is
given). Every row is now DECIDED; what is still open for the design is listed under the table.

| # | Point | State | Ledger |
|---|---|---|---|
| 1 (257.1) | Where steps go when a table has only some tiers | DECIDED: option a with the sharing rule (section 5) | D-1450 |
| 2 (257.2) | A named place without `ui_label` | DECIDED: an error, as for a group and a plot (section 6, F07) | D-1451 |
| 3 (257.3) | Where named T2s and T3s are written | DECIDED: inside their table, under `tier2:` and `tier3:` (section 2) | D-1452 |
| 4 (257.4) | A source table writes `from:`? | DECIDED: no, it keeps `source:` (section 3.1) | D-1453 |
| 5 (257.5) | A joined table | DECIDED: `from: [A, B]` replaces `ingredients:`, the first name is the base (section 3.2) | D-1454 |
| 6 (257.6) | A named T2 writes `from:`? | REVERSED by answer 264: YES, `from: <its table>`, required; it names the T1 of the table it is written in and nothing else; "every node says its previous node" (section 3.3). The first answer (no `from:`) is replaced | D-1455 replaced on this point by D-1515 (264); D-1457 (an order) stands |
| 7 (257.7) | An audit step for one plot | DECIDED: option b with her rule: a step always lives at a place, never on a plot (sections 8.2, 9.3) | D-1456 |
| 8 (257.8) | The export file of a plot's data | DECIDED: one file per NON-EMPTY named place, `<table>/T3_<name>.tsv` and `<table>/T2_<name>.tsv`, the README says which place each plot reads (section 8.1); answer 265 extends it: EVERY export file name loses `_data`, in the same change | D-1458; D-1516 (265) |
| 9 (257.9) | An old session or bundle | DECIDED: refuse with one plain line (section 8.4) | D-1459 |
| 10 (257.10) | Relative data paths | DECIDED: in the same change if possible (section 8.3) | D-1460 |
| 11 (257.11) | The name in HOME's data choice | DECIDED: tier plus `ui_label`, `T2: <ui_label>`, `T3: <ui_label>`, the id on hover (section 9.1) | D-1461 |
| 12 (257.12) | Joins that repeat each other | DECIDED: merge where possible, not forced; fine in the demo apps (section 11.3) | D-1462, D-1464 |
| 13 (257.13) | Name space of the ids | DECIDED: one name space per recipe for tables, joined tables, named T2s and named T3s; plot ids separate (section 3.6) | D-1463 |
| 14 (257.14) | Names of the new places | DECIDED: the data scientist agent (`panel-scientist`) proposes the names and `ui_label`s of the demo places, Eve fixes them afterwards (section 11) | D-1465 |
| 15 (257.15) | Two plots read one named T3 | DECIDED: no change, a named T3 may be read by several plots (section 3.4) | D-1466, D-1419 kept |
| 16 (257.16) | Shared step when the table already has a named T2 | DECIDED: one named T3 after the named T2, read by both plots, no repeat, no T4 (section 5.5 i). A flag of the relay stays PROPOSAL: if each plot also needs its own further steps, those are repeated and listed (section 5.5 i) | D-1467 |
| 17 (257.17) | The ST22 plots `multi_resistance_by_country` and `multi_resistance_by_source` | DECIDED: option b, by the graph rule: a change for all descendants of a node goes at the node, a change for only some goes at those descendants; the shared step moves first into one shared named T2, each plot gets its own place after it (sections A, 5.5 ii). The sha256 check of both plot tables is a REQUIRED gate of the build (the coordinator's safety and the data-science review, not her words; D-1476 makes the per-plot comparison the guard). CONFIRM (one line for Eve): her words "its own named T2" are read as "a named T3 reading the shared named T2" (section A, end) | D-1469 |
| 18 (257.18) | A named T3 that reads the T1 directly | DECIDED: option b, the check refuses a named T3 on a table with no named T2; levels are never skipped; a tier with no steps equals the tier before it; it replaces D-1429 on that point (sections A, 3.4, 5.5 iv, 6 F05) | D-1470 |
| 19 (257.19) | `T2: <name>` in HOME's data choice | DECIDED, confirmed: `T2: <ui_label>` and `T3: <ui_label>`, the id on hover (section 9.1) | D-1471 (D-1468, D-1461) |
| 20 (257.20) | The stored label changes from `s3` to `s2`, with one rebuild | DECIDED, confirmed (section 7.5); her note: a stored key is the hash of a place and of its parents, so a change at a node changes the keys of its descendants only (section 7.3) | D-1472, D-1473 |
| 21 (257.21) | A data file per named T2 in the export | DECIDED, confirmed: one file per non-empty named place, `<table>/T2_<id>.tsv`, `<table>/T3_<id>.tsv` (section 8.1) | D-1474 (D-1468, D-1458) |

**Every point of question 257 is answered.** The flags of 257 are answered too: (a) a step at a node reaches its
descendants and the screen lists the readers (D-1475, by the graph rule); (b) the per-plot comparison guards a
plot that has no steps today and reads its table's T2 without saying so (D-1476, 7.4); (c) relative data paths
are accepted, they keep the sha256 of each file and drop its original folder path (D-1477, 8.3); (d) Eve deletes
her old saved sessions herself (D-1478, 8.4); (e) 257.1 and 257.4 are answered (D-1479).

**The three points found while correcting the study are answered (questions 263 to 265, 2026-12-18):**

- **263 (was N1): the audit step "for this plot only" on a plot that reads a shared named T3.** Not option (d): a
  private copy of the shared T3 is a half fix, the lineage would not be correct. Instead the AUDIT, and only the audit,
  may make a node "steps for this plot" between the shared named T3 and that plot, with a `ui_label` and a `from:`
  (the shared T3); the plot's `from:` then names it. It is shown in the lineage and exported like a named place. It is
  used as little as possible: the audit offers the regular places first (the empty tier before the plot; the place
  itself when the change must reach all its plots) and makes this node only for "this plot only" when no empty tier is
  left. A recipe's plots still only draw. It refines D-1426 (a plot only draws) and D-1428 (no T4) for audit-made nodes
  only. What it changes and its cost: section 3.7.
- **264 (was N2): `from:` on a source table or a named T2.** A named T2 writes `from: <its table>`, required (it
  names the T1 of that table and never another place); a source table keeps `source:` and a `from:` written there is
  refused with one plain line. This REVERSES 257.6 (D-1455); her reason: the model is clearer when every node says
  its previous node, and a recipe may hold several tables. Sections 3.1, 3.3, 6 (F01, F05, F10).
- **265 (was N3): the other export names.** Option a: every export file name is renamed the same way (no `_data`),
  in the same `from:` change; the exact form is settled by the builder with the tests; a bundle made before the
  change keeps its old names. Section 8.1 lists today's names and the new ones.
- **249.42 and 249.44: the plot-component rename** (`plotnine_`, `modif_`, `step_`) is built together with the
  `from:` change, in ONE migration of every recipe (one break, one script, one retest); the condition "before BLUEPRINT
  writes recipes" is dropped. Pictures stay identical (a test proves it); old names are refused with "did you mean".
  Section 11.5 and section 12 (S0b, SV, S3, S4, S8, S9).

**What is still OPEN for this design (Eve decides; the study decides none of them).**

Question 267 (asked by the coordinator; ANSWERED by Eve on 2026-12-19: DECIDED, ledger D-1519 to D-1525; the bullets
below keep the question and say what was decided):

- **267 (a) DECIDED (D-1519): the reading of D-1469.** "Each plot keeps its own named T2" read as ONE shared named T2
  (`samples_one_row`) and a named T3 per ST22 multi-resistance plot on it (section A, end).
- **267 (b) P1 DECIDED (D-1520, D-1521): the screen only informs, nothing is refused; users remove a sample id as early as possible, and a group is removed from a figure at the place before the plot.** (The options below are the question as it was asked, not open.) Question text: an audit row step at a place that aggregates (data-science review). D-1456 adds an audit step after
  the place's steps. At a place that counts (group_by, the Wilson interval, the label), a row removal leaves the counts,
  the interval and the label stale, and the figure disagrees with its bars without saying so. Options (the study
  decides none): (a) the screen says the step runs after the counts and that they are not computed again; (b) offer
  the place before the aggregation (for the ST22 pair: the shared `samples_one_row`, which reaches both plots, or a
  private place before the counts); (c) refuse a row step after an aggregation step at the same place; (d) a sample
  filter at that place fails loudly already (`sample_id` is gone after the group_by), so only removals on aggregated
  columns are silent: refuse those only. Section 8.2. Since 263, option (b) "a private place before the counts" can
  only be the regular empty tier: the node "steps for this plot" comes AFTER the shared T3, never before it.
- **267 (c) the cgmlst merge: DECIDED (D-1522), merge only when both tables and every plot built from them are totally identical (sha256, values, row order); otherwise keep two tables.** Question text (D-1462 was recorded from the relay's reading, flagged): the two joins `typing_qc` and
  `pairs` have the same tables and an identical tier 1; the study merges them into one joined table
  `pairs_with_information` (2.2, 11.3). Does she confirm the merge? (Her remark, context only and not a decision: the
  cgMLST was a special case because it had no id.)
- **267 (d) `retest_tier2`: DECIDED (D-1523): the two tables are kept; DECIDED (D-1524): after the whole migration every recipe gives the same results as before, checked by tests.** Question text: its two joins `Result` and `All_samples` have the same tables and an empty tier 1.
  Merge them, or keep two tables? The tool merges only what the mapping names (D-1462, D-1464), so today they stay two.
- **267 (e) the recipe format version: DECIDED (D-1525): it stays 1 (D-0469), and the header sentence of the specification is corrected.** Question text: it stays 1 (D-0469), but the header of the specification says that a change
  of keys changes the version, and the `from:` change (and now the plot-component rename) replaces keys. Keep 1 and
  correct the sentence of the header, or raise it to 2 (old recipes are refused anyway, by F02 and F06 and by the old
  component names)?

New in this update (found while writing 263, 264, 265 and 249.42 in; each is a choice the study does not make):

- **N4. Where the node "steps for this plot" is written** (263; section 3.7). Her words give it a `ui_label` and a
  `from:`, and say "a plot may hold its own steps". Two forms: (A) a place of its own in the one name space (an id),
  written inside the table that holds the shared named T3, under a key only the audit writes (PROVISIONAL
  `plot_steps:`), with `from: <the shared named T3>`; the plot's `from:` names its id. (B) inside the plot entry,
  under one key (PROVISIONAL `steps_for_this_plot:`) with `ui_label`, `from:` and `steps`; the plot's own `from:`
  stays the shared T3. Recommendation: (A). It keeps every place inside its table (D-1452), one arrow per node (the
  plot reads the node, the node reads the T3), and the plot entry without steps (F06 needs no exception). Against (A):
  her words "a plot may hold its own steps" read literally put the steps in the plot (B), and (B) needs no id. Eve
  decides.
- **N5. CONFIRM: the shape proposed in 5.5 i for a recipe a person writes.** The study proposed, when plots share a
  step in a named T3 and each also needs its own further steps, "a copy of the shared named T3 for each plot". Her
  answer to 263 calls a private copy of a shared place a half fix (the lineage is wrong). The study now proposes the
  other way, which keeps the lineage right: no shared named T3 for such plots; each plot's own named T3 holds the
  shared steps written again, and the repeat is listed with its reason (D-1428). The node of 263 stays audit-only. No
  shipped recipe has this shape (verified, 5.5 i).
- **N6. The rename: what is not decided yet** (section 11.5): (1) the list of components kept as `modif_` or `step_`
  (D-0211 removes the shortcuts that an exact plotnine component already does; D-0254 asks for as few `modif_` as
  possible; the review session's wording of D-0211 says the list is shown to her BEFORE any component is removed;
  CONFIRM: D-1517 "accepts" the impact list with its counts, 123 `plotnine_`, 46 `modif_`, 22 `step_`, which were
  made before D-0211 and D-0254; it is not said whether the 46 `modif_` are thereby kept or still go through the
  review of VIZ-OWN-22-1);
  (2) `guide_label` (always fails; question Q7 of the impact list joined the argument research and was never decided);
  (3) the parameters of a plot `step_` component (D-0266 decides the nested blocks for a Polars `step_`; it does not
  say whether plot `step_` components follow it); (4) the refusal of an old bundle: one plain line (D-1459) or the
  reason with the two "Suggestion:" lines of IMPORT-OLD-BUNDLE-MESSAGE-1, which she named again in 249.42 (reading:
  both, one refusal that gives the reason line and the two suggestions; CONFIRM). Named summaries for `fun_y` (Q9)
  and `stat_function` stay deferred (D-0276, D-0275): not part of the migration.
- **N7. CONFIRM: the audited file of a named T3** (265, section 8.1). Today T1 and T2 have an original file and,
  in Audit mode, an audited file beside it; the per-plot T3 file is ONE file that holds the audit steps. For named T3
  places the study proposes the same pair as T1 and T2 (`T3_<id>.tsv` and `T3_<id>_audited.tsv`), so that every
  place is written the same way. The other reading keeps one T3 file with the audit steps in it.
- **Question 250** (the New join form and the metadata) is answered (D-1480: the form says that the metadata is
  chosen in the `from:` list); S7 builds it.

Contradictions found with the records (also in the report):

- D-1424 and D-1443 first named "D-1445" for the fallback rule; there is no such line. Fixed by the
  coordinator on `dev` (8cc74053): the rule is closed by D-1450.
- D-1424 says "every place" writes `from:`; D-1453 (source table) narrows it. D-1455 (no `from:` on a named T2)
  is reversed by answer 264, so the only place without `from:` is the source table. The ledger line of 264 must say
  that it replaces D-1455 on this point: D-1515 says so ("replaces D-1455").
- D-1426 (a plot only draws) and D-1428 (no T4) against answer 263 (an audit-made node between a shared named T3 and
  one plot): her answer narrows both for audit-made nodes only; the ledger line must say "refines D-1426 and D-1428"
  (the coordinator's flag in the relay, not her words). A recipe a person writes is unchanged.
- D-1459 (an old bundle is refused with one plain line) and IMPORT-OLD-BUNDLE-MESSAGE-1 (a refused old bundle gives
  the reason and two "Suggestion:" lines), which Eve named again in 249.42: two texts for one refusal. Reported as
  CONFIRM (N6 (4)), not resolved silently.
- The rule file `rules_viz_factory.md` section 1a still says "Not decided yet: how arguments and nested objects are
  passed ... (D-0218)". D-0276, D-0277, D-0254 and D-0280 (2026-11-18) decided most of it after D-0218. The rule text
  is stale; S8 corrects it (section 11.5).
- The study's earlier text cited `app/modules/audit_copy.py`; that file does not exist. The audit copy is
  `libs/utils/src/utils/audit_copy.py` (the integrity check `integrity_errors`, lines 345-391) and its use by HOME is
  `app/modules/audit_places.py` (`audit_copy_for`, line 144). Corrected in 7.1 and 8.2.
- The study's count "77 plots of 50 recipes and the 34 Gallery plots" counted the Gallery twice. The S0 mapping review
  (`tmpAI/reports/from_s0_mapping_review.md` of the main checkout) counts 77 plots in 47 recipe files, the 34 Gallery
  plots included (28 in `testing/recipes`, 5 retest, 9 equality copies, 1 fixture, 34 Gallery). Corrected in 5.2 and 11.1.
- D-0373 (agents do not change the demo recipe, Eve reviews it) against D-1426 (recipes, templates,
  Gallery and the demo are rewritten). D-1426 is later and explicit; the build plan rewrites the demo
  recipes with a tool and stops for Eve's review before the merge (section 12, slice S4).
- D-1302 asked for "a trial rewrite of one recipe that proves identical results, then decide". The build
  plan keeps this order: slice S3 makes the trial on cgmlst_hamming alone with its golden values, before S4.
- D-1469 says "each plot keeps its own named T2 for its own steps"; D-1455 (a named T2 reads only its table's
  T1) and D-1470 (only a named T3 comes after a named T2) make that literal reading leave the shared step with
  no reader. The study reads it as a named T3 per plot (section A, end; CONFIRM for Eve in one line; the
  data-science review finds no other consistent reading). Reported, not resolved silently.
- D-1429 allowed a named T3 from the T1 when the table has no T2; D-1470 replaces that point and says so in its
  relation column, so no contradiction is left.
- Code against D-1473 (the key follows the graph): `table_definition_for_key` (`table_keys.py:195-211`) and the
  coarse material (`tier1_material`, `table_keys.py:166-174`, through `recipe_tiers.without_tier2`) leave out a
  table's `tier2` but keep everything else of its body. Once named T3s sit inside a table (`tier3:`, D-1452),
  a change of a named T3 would move the T1 key of its table and of every joined table that reads it: places
  that are not its descendants. Today no table holds a `tier3`, so nothing is wrong yet; S2 must leave `tier3`
  out in both places (section 7.3, OPEN for S2).

---

## 1. What is decided (the baseline)

| Line | What it says | What the design must do |
|---|---|---|
| D-1424 | Every place says what it reads with a required `from:`; `from:` replaces `target_dataset` and `reads`; each place has a readable name and an optional "why" line shown in the lineage. NARROWED by D-1453 (a source table keeps `source:`); the narrowing of D-1455 (a named T2 writes none) is REVERSED by answer 264 | sections 2, 3, 9.2 |
| D-1425 | A plot always has `from:` | section 3.5 |
| D-1426 | A plot holds no data steps, only drawing; recipes, templates, Gallery and demo rewritten. REFINED by answer 263 for audit-made nodes only (the node "steps for this plot") | sections 3.5, 3.7, 11 |
| D-1427 | HOME's data choice says "T3: <name>"; names reviewed later. RECONCILED by D-1461 (tier plus `ui_label`, T2 too) and D-1465 (the data scientist agent proposes the demo names) | section 9.1 |
| D-1428 | No T4; a step needed by several readers moves to the lowest tier that serves them all; every kept repeat is listed with its reason. REFINED by answer 263: the audit-made node after a shared named T3 is not a T4 a recipe can use | sections 3.7, 5, 11.2 |
| D-1429 | Option B: several named T2s per table (each from T1), named T3s (from a T2; "or from T1 when no T2" is REPLACED by D-1470); all named; HOME shows `ui_label` wherever a place is picked; a missing `ui_label` is an error (D-1451) | sections 2, 6, 9 |
| D-1430 | Every named T3 file is exported, named from its id; the `ui_label` is in the readable text. REFINED by D-1458 (no `_data` in the name, non-empty places only, T2 too) | section 8.1 |
| D-1432 | No tier columns on the map | section 9.2 |
| D-1437 | Relative data paths are CONSIDERED for the same change. NARROWED by D-1460: in the same change if possible | section 8.3 |
| D-1441 | figshare row order re-checked after the rewrite | section 7.4 |
| D-1442 | `current_limits.md` re-evaluated after | section 12 |
| D-1443 | Propagate everywhere; fast retest then full suite and browser list; old sessions REMOVED; how an old session or bundle is treated: refused with one plain line (D-1459); the fallback rule is closed by D-1450 | sections 5, 8.4, 12, 13 |
| D-1450 (257.1) | Option a with the sharing rule: steps unique to one plot go in the tier empty before the plot (named T2 when the table has only T1, named T3 when it has a T2); shared steps go in the lowest tier that serves all, written once; the order is steps, more steps, plot (last, only draws); the last table before a plot shows the data the plot uses. It closes the OPEN point of D-1443 | sections 5, 7.5, 9.1, 10, 11, 12 |
| D-1451 to D-1458 | Named place without `ui_label` is an error; named places inside their table; a source table writes no `from:`; a joined table writes `from: [A, B]`; a named T2 writes no `from:` (D-1455, REVERSED by answer 264); the audit step rule; one export file per non-empty named place | sections 2, 3, 6, 8, 9 |
| D-1459, D-1460 | Old sessions and bundles refused with one plain line; relative data paths in the same change | sections 8.3, 8.4 |
| D-1461 to D-1468 | HOME's choice shows tier plus `ui_label`; merge of repeated steps where possible and not forced, fine in the demo apps; one name space per recipe; the data scientist agent proposes the demo names; a named T3 may be read by several plots (D-1419 kept); a shared step goes into one named T3 after the named T2; 257.19 and 257.21 are covered | sections 3, 5, 8, 9, 11 |
| D-1469 (257.17) | The graph rule: a change that must reach all descendants of a node is added at the node; a change that must reach only some descendants is added at those descendants. In ST22 the shared step moves into one shared named T2 (the reading of "its own named T2" is CONFIRM for Eve in one line, section A) | sections A, 5, 8.2, 11 |
| D-1470 (257.18) | No named T3 on a table with no named T2; tiers are successive levels; a tier with no steps equals the tier before it; the refusal tells the maker to write the steps as a named T2. Replaces D-1429 on that one point | sections A, 3.4, 6 (F05), 10 |
| D-1471 to D-1474 | Confirmations: `T2:`/`T3: <ui_label>` with the id on hover; the stored label `s3` to `s2` with one rebuild; a stored key is the hash of a place and of its parents, a change at a node changes the keys of its descendants only; one export file per non-empty named place without `_data` | sections 7.3, 7.5, 8.1, 9.1 |
| D-1475 to D-1479 | The flags of 257: a step at a node reaches its descendants and the screen lists the readers; the per-plot comparison guards the plots with no steps; relative paths accepted; Eve deletes her old sessions; 257.1 and 257.4 answered | sections 0, 7.4, 8.3, 8.4, 9.3 |
| D-1417 to D-1420 | What the tiers are for (T1 per table, T2 shared preparation, T3 the format of one plot; a tier is written only when it has steps; as data every table has T1, T2 and T3, an empty tier equals the one before it, 259.5a) | sections A.2, 5, 6 (empty tier) |
| D-1514 (263) | The audit, and only the audit, may make a node "steps for this plot" between a shared named T3 and one plot (`ui_label`, `from:`), shown in the lineage and exported like a named place, only for "this plot only" when no empty tier is left; not a private copy | sections 0, 3.7, 6, 7, 8, 9, 12 |
| D-1515 (264) | A named T2 writes `from: <its table>` (required, the T1 of that table); a `from:` on a source table is refused with one plain line; replaces D-1455 on this point | sections 0, A, 2, 3, 6, 7.1, 10, 11, 12 |
| D-1516 (265; it says D-0619, the audited names, is "not decided as to the final form") | Every export file name loses `_data`, in the same change; the exact form is settled by the builder with the tests; old bundles keep their old names | sections 7.6, 8.1, 12 (S6) |
| D-1517, D-1518 (249.42, 249.44) | The plot-component rename (`plotnine_`, `modif_`, `step_`; the impact list `viz_rename_impact_2026-11-15.md`) is built with the `from:` change, in ONE migration of every recipe; the condition "before BLUEPRINT writes recipes" is dropped; pictures stay identical; old names refused with "did you mean" | sections 11.5, 12 |
| D-0091, D-0210 to D-0214, D-0254, D-0266, D-0276, D-0277, D-0280 | The rules of the plot-component rename and of the arguments a recipe passes (11.5) | section 11.5 |
| D-0250 | A tier is a key with an optional `data_engine` and `steps` | section 2 |
| D-0344 | A join reads only source tables | section 3.2 (unchanged) |

Earlier lines that the decision reconsiders (D-1424 names them): D-0539, D-0063, D-0343, D-1269, D-1409
(D-1410 where it applies). Section 13 lists what each becomes.

---

## 2. The YAML shape (DECIDED, D-1452: nested in the table)

### 2.1 The rule

- A table (an entry of `data_schemas`, `metadata_schema`, `additional_datasets_schemas` or `joins`) keeps
  its `tier1:` as today (`data_engine`, `steps`).
- `tier2:` and `tier3:` of a table become mappings of NAMED places, written inside their table (D-1452).
  Each name is an id; each entry holds:

  | Key | Required | Meaning |
  |---|---|---|
  | `ui_label` | yes; a place without it is refused with an error (D-1451) | the readable name, shown wherever the place is picked |
  | `why` | no (D-1424) | one line: why this place exists; shown in the lineage |
  | `from` | yes, for both (named T2: answer 264, which reverses D-1455; named T3: D-1424) | a named T2 writes `from: <its table>`, which names the T1 of the table it is written in and nothing else; a named T3 reads a named T2 of the same table (D-1470: there is no named T3 on a table with no named T2) |
  | `data_engine` | no | the engine of this tier; else the recipe's `data_engine` (D-0239) |
  | `steps` | yes, at least one (D-1419) | the ordered steps |

- A plot entry loses `target_dataset` and `tier3`, and gains `from:` (a table, a named T2 or a named T3).
- Included files (`rules_data_analysis_recipe_structure.md` section 2, `wrangling/`): today a tier file holds
  `steps` and is written `tier2: !include <file>` (e.g. ST22 `ResFinder_wrangling_tier2.yaml`). After: the
  file holds the WHOLE named entry (`ui_label`, `why`, `from`, `data_engine`, `steps`) and is written
  `tier2: {<name>: !include <file>}`, as a plot file holds the whole plot entry (D-0252). PROVISIONAL.
- `steps` and `data_engine` are reserved: they cannot be names of a named place. The old single-tier form
  (`tier2: {steps: [...]}`) is refused with the corrected text (check F02). A named place is never written
  outside its table (D-1452), so there is no flat list and no table prefix in `from:` (D-1463).

PROVISIONAL key name `why` (her words in D-1424: "an optional line saying why it exists"). `description`
stays as today (the longer text); `why` is the one line the lineage shows.

### 2.2 Before and after, on a real recipe (cgmlst_hamming, shortened)

Before (today, `testing/recipes/cgmlst_hamming.yaml:111-330`, steps shortened to their action names):

```yaml
joins:
  typing_qc:
    ui_label: Typing QC
    ingredients: [{dataset_id: hamming}, {dataset_id: additional_information}]
    tier1:
      steps:
        - {action: polars_join, right_ingredient: additional_information, 'on': [...], how: left, validate: m:1, maintain_order: left_right}
        - {action: polars_select, exprs: [...13 columns...]}
    tier2:
      steps:
        - {action: polars_with_columns, ...}   # concat_list
        - {action: polars_explode, ...}
        - {action: polars_select, ...}
        - {action: polars_unique, subset: [isolate], keep: first, maintain_order: true}
        - {action: polars_with_columns, ...}   # scheme_size
  pairs:
    ui_label: Pairs
    ingredients: [{dataset_id: hamming}, {dataset_id: additional_information}]
    tier1:
      steps: [... the SAME two steps as typing_qc ...]
    tier2:
      steps:
        - {action: polars_with_columns, ...}   # pair_id
        - {action: polars_unique, ...}
        - {action: polars_select, ...}

analysis_groups:
  typing_qc:
    ui_label: Typing QC
    plots:
      missing_alleles_categories:
        ui_label: Isolates with missing alleles
        target_dataset: typing_qc
        tier3:
          steps: [polars_with_columns, polars_group_by, polars_with_columns]
        mapping: {...}
        layers: [...]
      pct_typed:
        ui_label: ...
        target_dataset: typing_qc
        tier3:
          steps: [polars_with_columns, polars_with_columns]
        mapping: {...}
        layers: [...]
  pair_distances:
    ui_label: Hamming distances
    plots:
      hamming_scatter:
        ui_label: Hamming distances
        target_dataset: pairs
        tier3:
          steps: [polars_group_by, polars_with_columns]
        mapping: {...}
        layers: [...]
```

After (the decided shape; the two joins merged as D-1462 and D-1464 allow in a demo app, the merge is DECIDED by D-1522 (only when totally identical); names PROVISIONAL and proposed later by the data scientist agent, D-1465, section 11):

```yaml
joins:
  pairs_with_information:
    ui_label: Pairs with the additional information
    why: One row per pair of isolates, with what the additional file says about each isolate.
    from: [hamming, additional_information]          # D-1454: replaces ingredients; first = base
    tier1:
      steps:
        - {action: polars_join, right_ingredient: additional_information, 'on': [...], how: left, validate: m:1, maintain_order: left_right}
        - {action: polars_select, exprs: [...13 columns...]}
    tier2:
      isolates:
        ui_label: Typing per isolate
        why: One row per isolate, for the quality plots.
        from: pairs_with_information                # answer 264: a named T2 names its table (its T1)
        steps: [... the five steps of today's typing_qc tier 2 ...]
      pairs:
        ui_label: Distances per pair
        from: pairs_with_information
        why: One row per pair, for the distance plot.
        steps: [... the three steps of today's pairs tier 2 ...]
    tier3:
      isolates_per_missing_category:
        ui_label: Isolates per category of missing alleles
        from: isolates
        steps: [polars_with_columns, polars_group_by, polars_with_columns]
      isolate_percent_typed:
        ui_label: Percent of the scheme typed per isolate
        from: isolates
        steps: [polars_with_columns, polars_with_columns]
      pairs_per_distance_and_missing:
        ui_label: Pairs per distance and missing alleles
        from: pairs
        steps: [polars_group_by, polars_with_columns]

analysis_groups:
  typing_qc:
    ui_label: Typing QC
    plots:
      missing_alleles_categories:
        ui_label: Isolates with missing alleles
        from: isolates_per_missing_category
        mapping: {...}
        layers: [...]
      pct_typed:
        ui_label: ...
        from: isolate_percent_typed
        mapping: {...}
        layers: [...]
  pair_distances:
    ui_label: Hamming distances
    plots:
      hamming_scatter:
        ui_label: Hamming distances
        from: pairs_per_distance_and_missing
        mapping: {...}
        layers: [...]
```

What the "after" changes in the results: nothing. The tier 1 of the merged join is the tier 1 both joins
had; each named T2 holds the steps of the T2 it replaces; each named T3 holds the plot's old tier 3 steps
on the same input. Section 7 says how this is proven.

### 2.3 The alternative shape (not taken, D-1452)

Two top-level sections (for example `tier2_tables:` and `tier3_tables:`), each entry with `from:`. Pro:
a named place is found by one path, like a table. Con: the table and what is made from it are written
apart; the base of the check graph (`recipe_graph.py:640-690`) groups by table today; BLUEPRINT's tree
groups by table (BLUEPRINT.md section 3). Not taken: Eve chose the nested form (D-1452).

---

## 3. What `from:` may name, per place

Summary of the decided forms (D-1424 narrowed by D-1453; answer 264 replaces D-1455; answer 263 adds the audit-made node):

| Place | Writes | Reads |
|---|---|---|
| Source table (`data_schemas`, `metadata_schema`, `additional_datasets_schemas`) | `source:`, no `from:` (D-1453) | its file |
| Joined table (`joins`) | `from: [A, B, ...]` in place of `ingredients:` (D-1454) | source tables |
| Named T2 (inside its table, `tier2:`) | `from: <its table>`, required (answer 264) | its table's T1, and nothing else |
| Named T3 (inside its table, `tier3:`) | `from:` | a named T2 of the same table, never the T1 (D-1470) |
| Steps for this plot (only in an audit recipe, answer 263) | `from: <a shared named T3>` | the shared named T3 (section 3.7) |
| Plot | `from:` (D-1425) | a table, a named T2 or a named T3; in an audit recipe also a "steps for this plot" node |

### 3.1 A source table (DECIDED, D-1453: no `from:`)

A table of `data_schemas`, `metadata_schema` or `additional_datasets_schemas` reads its file, and the
recipe names no file (D-0967; the file is in the example-data file `<recipe>.data.yaml` or the session).
It keeps its `source:` block and writes no `from:`: `source:` marks where the lineage starts, `from:` always
names another place of the recipe. Eve first asked whether to harmonize; the only possible value would have
been the fixed word `file`, which carries no information. D-1424 ("every place") is narrowed here by her
answer 257.4. A `from:` written on a source table is refused with one plain line (F10, DECIDED by answer 264; the
words are PROVISIONAL). As built on the integration branch (S1, 92562361) such a `from:` is already refused, but by
the generic unknown-key check of the element ("from is not a key of this element", `recipe_check.py` `unknown_keys`),
not by its own line: the S1 follow-up adds F10.

### 3.2 A joined table (DECIDED, D-1454: `from: [A, B, ...]`)

- `from:` is a list of source table ids; the first is the table the others are joined onto (today's first
  ingredient, D-0115). It replaces `ingredients: [{dataset_id: ...}]`.
- The order is part of the meaning: another order gives other rows (the base, the row order, the left joins).
  PROPOSAL (data-science review): a change of the order is never silent. Either the check gives an advice when a
  recipe's `from:` order differs from the recipe it was copied from (BLUEPRINT knows the original), or the screen
  that edits the list says "the first table is the base; changing the order changes the rows". A name written
  twice (`[A, A]`) is refused: as built in S1 by the older code J04 (`recipe_check.py`, the docstring of the `from:` of
a joined table says F11 is not needed), so the proposal F11 is dropped. The graph keeps the written order (`recipe_graph.py` `parents`,
  lines 204-207) and the join identity uses it (lines 281-282): the migration must keep the order of
  `ingredients` exactly (7.3).
- A join still reads only source tables (D-0344, unchanged): a name of a joined table, a named T2 or a
  named T3 in that list is refused (check F05). A join of a joined table stays not built (D-1302 form 3
  "continue from a joined table" is covered when no new join is needed: a named T2 of the joined table).
- J16 (the metadata joined onto a data table, left join) and J17 read the first name of `from:` instead of
  the first ingredient. Question 250 is answered (D-1480): the New join form says that the metadata is chosen in
  the `from:` list (S7).
- A one-table join (today `QA_ST_with_NA`, `QA_L50_integer`, `stress_test_master` `Master_Collection`,
  `retest` `Result`, `All_samples`) stays valid as `from: [X]` with no join step. The migration does not
  change these (the QA ones are deliberate, `.claude/knowledge/demo_deliberate_oddities.md`). Whether `Result` and
  `All_samples` of `retest_tier2` are merged is DECIDED: kept as two tables (D-1523).

### 3.3 A named T2 (DECIDED by answer 264: `from: <its table>`, required; it reverses D-1455)

A named T2 is written inside its table, under `tier2:` (D-1452), and writes `from:` with the id of that table: it
names the T1 of the table it is written in, and nothing else (answer 264). Her reason: the model is clearer when
every node says its previous node (a source table says `source:`, every other place says `from:`), and a recipe may
hold several tables. This reverses her first answer 257.6 (D-1455: no `from:`). D-1429 ("several named T2s, each
from T1") is kept: each named T2 reads the T1 of the table it sits in, and now also says so. Several named T2s of one
table are allowed. The file of a named T2 that is `!include`d holds `ui_label`, `why`, `from`, `data_engine` and
`steps`.

What the check does (section 6; words PROVISIONAL):
- a named T2 without `from:` is refused (F01);
- a named T2 whose `from:` names anything other than its own table (another table, a joined table, a named place) is
  refused (F05): "<place> is a named T2 of <table>: it reads the tier 1 of <table>; write `from: <table>`";
- the `from:` of a named T2 adds no arrow the graph did not have (the parent is the T1 of its table, as before), and
  no key part (7.3).

Why it cannot be a free choice: a named T2 that read another table's T1 would be a join without a join step (a join
reads its tables through `from: [A, B]` and a join step, D-0344, D-1454), and one that read a named place of its own
table would be a third level under another name (D-1470). So the value is fixed by where the place is written; the
`from:` makes it visible and checkable. BLUEPRINT shows it filled in and not editable (section 10, PROPOSAL).

As built on the integration branch (S1, 92562361): the specification of `named_t2` has no `from` key (required
`ui_label`, `steps`; optional `why`, `description`, `data_engine`; `recipe_spec.yaml` lines 109-117 of that branch),
so a `from:` on a named T2 is refused there by the generic unknown-key check. The S1 follow-up makes `from` required
and adds the rule above (section 12). The S0 mapping file was already corrected for it (d3128480: "a named T2 must
write from: <table> (answer 264)").

### 3.4 A named T3

`from:` is required (D-1424, kept for this kind). It names a named T2 of the same table, and nothing else
(DECIDED, D-1470, answer 257.18: the tiers are successive levels of nodes, there is no third-level node without a
second-level node; a tier with no steps equals the tier before it, T2 = T1 and T3 = T2). Refused (F05): the
table itself (its T1), whether or not the table has named T2s; a named T2 or T3 of another table; another named
T3 (no T4, D-1428); a named T3 on a table that has no named T2 at all. The refusal tells the recipe maker to write
the steps as a named T2 of the table (inside `tier2:`, with `from: <the table>`, answer 264), which is where D-1450 puts the steps of
one plot on a table with only a T1. D-1470 replaces D-1429 on this one point ("a named T3 from the T1 when there is
no T2"); the rest of D-1429 stands.

**Two plots may read the same named T3 (DECIDED, D-1466, D-1419 kept; D-1467 uses it).** The check does not
refuse a second plot on a named T3 (the extra refusal that the earlier text kept for the answer "no" is not
built). The
screen lists the plots that read a shared place before an edit (D-1456, section 9.3).

### 3.5 A plot (D-1425, D-1426)

`from:` names a table (its T1), a named T2 or a named T3 of any table of the recipe. A plot holds no
`tier3:` and no `steps:`; F06 refuses them and names the fix ("move these steps into a named place of
<table> and set `from:` to it").

A plot that reads a T1 or a T2 directly is allowed (today: `target_dataset` with no `tier3` reads the T2,
or the T1 when the table has no T2). Today a plot with no tier 3 reads its table's T2 when one exists
(`table_keys` T3 = T2key with no s3). After the change a plot says which one: the migration writes
`from: <the named T2>` where today's table had a T2, so no plot changes what it reads, and the per-plot
comparison of 7.4 guards it (DECIDED as the guard, D-1476, flag (b) of question 257).

### 3.6 Ids (DECIDED, D-1463: one name space per recipe)

A table, a joined table, a named T2 and a named T3 have unique ids in ONE name space per recipe, so `from: <id>`
is never ambiguous and needs no table prefix; plot ids stay in their own name space (P07 unchanged, D-0771).
A named place id follows the portable form of table ids (D-1286, `utils/portable_names.py`) and is unique
among every table, join, named T2 and named T3 id of the recipe (N02 extended: equal after capitals and
Unicode form). The graph node `T2:<id>` or `T3:<id>` is then unique. A dot is not allowed in ids
(`portable_names.py:3`), which is why the old study's `T3:<table>.<name>` is dropped. A consequence for the
names: because the id is also the stored and exported name, a named id of 5 or more characters more than the
plot id it replaces can break the stored-name budget of the ST22 demo (7.6). The node "steps for this plot" of
answer 263 (3.7) takes an id in the same name space.

### 3.7 The node "steps for this plot", made only by the audit (DECIDED in principle by answer 263; its form is N4, OPEN)

**What is decided** (her answer 263, relayed in channel block M-eve-263 and in `FOR_EVE/QUESTIONS.md`; ledger D-1514, which adds her
words "we must try not to use it as much as possible": the audit offers the regular places first):

- Only the AUDIT makes it, and only in an audit recipe (the working copy of a session, a restore, an import: the
  profile `audit`, D-1290). A recipe of the recipes folder, of BLUEPRINT or of the Gallery never holds it; a recipe's
  plots still only draw (D-1426).
- It sits between a named T3 that several plots read and ONE plot. It holds the audit steps meant for that plot only.
  It has a `ui_label` and a `from:` (the shared named T3). The lineage stays correct: the node says where its data
  comes from, and the plot reads the node.
- It is used as little as possible ("we must try not to use it as much as possible", her words): the audit offers the
  regular places first: the empty tier before the plot (D-1456: a named T2 when the plot reads a T1, a named T3 when it
  reads a named T2), or the place itself when the change must reach all its plots (the screen lists them, D-1475). It
  makes this node only for "this plot only" when no empty tier is left, that is when the plot reads a named T3 that
  another plot also reads. A plot that is the only reader of its named T3 gets the step in that T3 (no node).
- It is shown in the lineage and exported like a named place. "The empty place the audit creates" of 257.7 (D-1456)
  includes this node.
- Not the private copy (option d of question 263): a copy of the shared T3 would make the plot look as if it did not
  read the shared T3, a half fix.

**What it changes** (the study's reasoning, checked in the code at the lines named; PROPOSAL where marked):

1. **The check** (section 6, F12, PROPOSAL code): in the profiles `run`, `build` and `gallery` the node is refused
   (as an audit step is today, AU05, `libs/utils/src/utils/recipe_check.py:64-65`); in the profile `audit` it is
   accepted only when its `from:` names a named T3 that at least one other plot also reads, exactly one plot's `from:`
   names the node, no place reads it, it holds at least one step and every step is an audit step (an audit id and a
   reason). A node whose `from:` is a T1 or a named T2 is refused: there the regular empty tier of D-1456 exists.
2. **The audit copy invariant** (`libs/utils/src/utils/audit_copy.py`, `integrity_errors`, lines 345-391: "the copy
   minus its audit steps equals the original", ADR-105 point 6). Today the copy may create a tier (a `tier2` of a table,
   a `tier3` of a plot) and an empty created tier counts as absent (`_without_empty_optional_tiers`, lines 278-284;
   `_REMOVABLE_TIERS`, line 68; module docstring, lines 33-37). After the `from:` change the audit creates PLACES and
   repoints a plot's `from:`, for D-1456 already (8.2) and now for this node too. PROPOSAL: the invariant becomes "the
   copy minus its audit steps, minus every place the original does not hold and that holds only audit steps, with the
   `from:` of every plot that reads such a place set back to that place's `from:`, equals the original". Tests that
   can fail: an own step put into the node; a node whose `from:` is not the plot's original `from:`; two plots that
   read the node; a node in a `run` recipe. The node goes when its last audit step is removed (D-0314), and the plot's
   `from:` goes back to the shared T3, as a created tier goes today (docstring lines 33-37).
3. **The graph and the lineage map.** A new node kind (PROVISIONAL prefix `PS:<id>`, "plot steps"): parent
   `T3:<shared id>`, child `P:<plot>`. Today every reader that looks for "the place a plot reads" tests the kind `T3`
   (`recipe_graph.py:239, 249-251, 469, 680`; the list of 7.1). The map has no tier columns (D-1432); its dots sit in
   level columns (`libs/utils/src/utils/lineage_layout.py:15`), so the node adds one level to the right of the shared
   T3 for that one plot.
4. **The stored key** (7.3): `<key of the shared named T3>.ap-<hash of its audit operations>-<engine>`, with its OWN
   label (PROVISIONAL `ap`), not `a3`. Reason: `a3` is the audit part of the named T3 itself (`audit_part`,
   `table_keys.py:245`), so a node holding the same operations as audit steps written into the shared T3 would get the
   same key text as the T3 with those steps, and a key compared by text (the export record, the session) could not
   tell "changed for every plot" from "this plot only". With its own label D-1473 holds: a change in the node moves
   only its key; a change in the shared T3 moves the T3 and the node.
5. **The stored name** (7.2): `<recipe>@<table>__PS_<id>.parquet` (PROVISIONAL); the name budget counts it (7.6).
6. **The export** (8.1): one file `<table>/PS_<id>.tsv` (PROVISIONAL, the scheme of answer 265: no `_data`); it holds
   only audit steps, so there is one file, never an original and an audited pair. The README says "made by the audit
   for plot <plot> only; reads <ui_label of the shared T3>"; the report puts its steps under that plot.
7. **HOME** (9): with that plot open the data choice also shows "Steps for this plot: <ui_label>" (PROVISIONAL words)
   and starts on it (D-1450 point 4: the last table before a plot shows the data the plot uses); an audit step "for
   this plot only" on such a plot is written into the node.
8. **The session** (format 11, 8.4): the place of an audit step can be `PS:<id>`; the id and the `ui_label` of the
   node are in the session's audit recipe.
9. **Id and label** (PROPOSAL): id `<plot id>_steps`, unique in the one name space of the recipe (a clash is made
   unique and the audit says which id it used); `ui_label` "Steps for <plot ui_label> only".
10. **The export's audit recipe** stays in the profile `audit`; copied into the recipes folder it is refused by AU05
    as any audit recipe is today, so the node never reaches a recipe a person maintains.

**The cost, in plain words** (Eve asked to be told; reasoned from the code above, not measured):

- **For the user:** one more node in the lineage and one more file in the export, only for a plot that received
  steps for itself while it shares its data with other plots. Nothing changes for any other plot or recipe.
- **For the build:** one more kind of place, made only by the audit, that every part reading places must know: the
  check (one code), the graph and the map, the keys and the stored names (one label, one name), the audit copy and
  its invariant, the export (one file kind, one README line), HOME's data choice and audit places, and the session
  format. These are the parts the `from:` change rewrites anyway (7.1 lists about 25 files that read `T3:`): the node
  adds one case to each, not new parts. It lands mostly in S5 and S6, with a small part in the S1 follow-up (F12) and
  S2 (key and name), plus one browser walk in S5 (an audit step for one plot of a shared T3). It does not change
  BLUEPRINT, the Gallery or the migration tool (they never meet the node).
- **What it keeps:** today's code already has a per-plot place for audit steps (`T3:<plot>`, `audit_copy.py:137-138`;
  `plot_tier3_key`, `table_keys.py:351-362`, part `a3`). Without 263 the `from:` change would delete that path
  everywhere; with 263 it stays for one case, under a new name. The private copy (d) would instead have needed
  copied steps, a repeat list and a lineage that hides the shared T3.
- **In the rules:** a narrow exception to D-1426 and D-1428, written in the recipe rules and the audit rules (S8) so
  that it is never used in a recipe; the screen and the documentation say why the node exists.

---

## 4. What a named place inherits (proposals, inside scope; OPEN only where named)

| Item | Rule proposed | Why |
|---|---|---|
| `input_fields` | none on a named place; its columns are what its steps make from what it reads | input_fields describe a file (D-0035); a T2 or T3 reads no file |
| `from` | a named T2 (`from: <its table>`, answer 264), a named T3 and a plot write it; a source table does not (D-1453) | section 3 |
| `labels` (display names of columns) | inherited from the table it reads; the place may add its own `labels` for columns it makes; its own entry wins for that column | today a plot's tier 3 uses the table's labels (`recipe_format_spec.md` 7.6); a T3 that makes a new column needs a place to name it |
| completion marker (`<table>_not_in_original_data`, D-0586) | an ordinary column that flows through the steps; no block on a named place | the completion is done when the source table is read (`app/shared/build.py` `read_table`) |
| entity id | carried by the step walk as today (`utils/step_effects.py`); no key on a named place | unchanged |
| `data_engine` | own, else the recipe's (D-0239) | unchanged rule, per tier |
| palettes, theme, `plot_defaults` | plots only | they are drawing (D-1426) |
| `description` | own, optional | as for tables |
| `why` | own, optional, one line | D-1424 |
| key of a stored table | the key of what it reads plus its own steps and engine (section 7) | as today for T2 and T3 |

---

## 5. Where the steps go when a table has only some tiers (257.1, D-1450: DECIDED, option a with the sharing rule)

"Only some tiers" means only some tiers WRITTEN (with steps). As data every table has T1, T2 and T3; an unwritten
tier equals the one before it (259.5a, section A.2).

### 5.1 The rule as decided (D-1450, her answer of 2026-12-18)

1. Steps that belong to ONE plot go in the tier that is empty before the plot: the next available one.
2. Steps shared by several plots go in the lowest tier that still lets all of them work, and are written
   once (D-1428); a repeated step stays only when no lower place serves every reader, and then it is listed
   for her with its reason (D-1428).
3. The order in the recipe is: steps, more steps, then the plot. The plot comes last and only draws (D-1426).
4. The last table before a plot shows the data the plot uses (HOME shows the table the plot's `from:` names,
   section 9.1).

D-1450 closes the OPEN point of D-1443 (the fallback rule of 248.4). Everything below that goes beyond these
four sentences is a consequence the study draws, tagged PROPOSAL, or a point D-1450 leaves open (5.5).

### 5.2 The cases

| Case | Where the steps go | What the plot reads | Example (shipped, verified) |
|---|---|---|---|
| A. The table has only a T1 and a plot needs its own steps | a named T2 from the table | that named T2 | ST22 `plasmid_by_country` on `PlasmidFinder_with_metadata` |
| B. The table has a T1 and a T2 and a plot needs its own steps | a named T3 from that T2 (a named T3 may be read by several plots, D-1419, D-1466) | that named T3 | cgmlst `hamming_scatter` on `pairs`; ST22 `amr_heatmap` on `ResFinder` |
| C. The plot needs no steps of its own | none | the table's T1, or its (named) T2, as `from:` says | 60 plots: 26 in recipe files and the 34 Gallery plots (of the 77 plots in 47 recipe files, section 11.1) |
| D. Several plots of a table with only a T1 share steps at the start of their steps | the shared steps in one named T2 from the table; the rest of each plot in its own named T3 from that shared T2 (the tier empty before the plot is now T3) | the named T3 | ST22 `multi_resistance_by_country` and `multi_resistance_by_source` on `ResFinder_with_metadata`, after the shared step is moved first (D-1469, 5.5 ii, section A) |
| E. Several plots of a table that has a T2 share steps | DECIDED (D-1467, D-1466): the shared steps go into ONE named T3 after the existing named T2, and both plots read it: no repeat, no T4. If each plot also needs its own further steps after the shared step, no place is left in a recipe a person writes (the node of 263 is audit-only): PROPOSAL, CONFIRM N5: no shared named T3 for such plots; each plot's own named T3 holds the shared steps written again, listed with their reason (5.5 i) | the shared named T3 | none shipped (cgmlst: the two plots of `typing_qc` share no step) |
| F. Several plots of a table with only a T1 need DIFFERENT steps | one named T2 per plot, each from the table (several named T2s from one T1 are allowed, D-1429) | the plot's own named T2 | the private recipe's five plots on one table (counts only; their shared steps come after a first step that differs and does not commute with them, 11.2) |

A plot never has steps; "its own steps" in the table means the named place written for it (D-1426).

### 5.3 What this does to the meaning of the tiers (told plainly, not hidden)

On 2026-12-17 Eve described T2 as the preparation shared by several readers and T3 as the format one plot
needs (D-1417, D-1418). Under option a a named T2 can hold the steps of a single plot (cases A and F): the
tier says "the next place after what the table has", not "shared". The user who reads HOME sees
"T2: <ui_label>" for data that only one plot uses (D-1461). The `ui_label` and the optional `why` line (D-1424) are how the recipe
maker says that; the lineage shows `why`. This is the cost of option a, and it was in the study before the
answer (the earlier text recommended b for this reason). It does not change any value (7.5).

### 5.4 Consequences checked on the shipped recipes (verified by reading the recipes and the golden files)

- The 8 shipped plots that hold a tier 3 today (verified again on `dev` a57f927d with a scratch count of the
  resolved recipes, `tmpAI/from_graph/count_places.py` of the worktree): 3 read a table with only a T1
  (`multi_resistance_by_country`, `multi_resistance_by_source`, `plasmid_by_country`), 5 read a table that has a
  T2 (`amr_heatmap`, `virulence_bar`, the 3 cgmlst plots). With the move of D-1469 (5.5 ii) their steps go into
  2 named T2s (the shared `polars_unique` of the two multi-resistance plots, and `plasmid_by_country`'s 6 steps)
  and 7 named T3s (the two multi-resistance plots' 8 steps each, on the shared T2, and the 5 of case B). Before
  D-1469 the count was 3 named T2s and 5 named T3s. The total of named places of the shipped recipes is in 11.1.
- Of the 9 plots in the three equality copies (`app/tests/equality/recipes`, the three ST22 plots three times;
  verified: in each copy step 1 is `polars_fill_null` on `country` or `source` and step 2 is the same
  `polars_unique`): the same move applies to each copy, so per copy 2 named T2s and 2 named T3s, in all 6 named
  T2s and 6 named T3s from plot steps (before D-1469: 9 named T2s).
- Of the 9 plots of the private recipe: all 9 read tables with only a T1 (no `tier2` in the recipe) and become
  named T2s; none a named T3 (counts only, nothing of its content is in this file). The graph rule moves no step
  there: the steps two of its plots share come after a first step that differs and does not commute with them
  (11.2), so no reorder gives the same values, and the repeat stays listed with its reason.
- A named T3 that reads the T1 is refused by the check (D-1470); the migration never writes one.

### 5.5 What D-1450 left open (all answered: i by D-1467, ii by D-1469, iv by D-1470, v by D-1472; what remains PROPOSAL is marked)

i. **Shared steps when the table already has a T2 (case E): ANSWERED 2026-12-18, D-1467 (257.16).** Two plots
   can read the same named T3 (D-1419, D-1466). The shared step goes into ONE named T3 after the existing named
   T2, read by both plots: no repeat, no T4. The three options of the question (repeat in each plot's named T3;
   add the steps at the end of the existing named T2; allow a T4) are closed: the repeat is not the default
   any more, the T2 is not changed (so no other reader of that T2 sees a change), and there is no T4. What
   the answer does not say, and is flagged by the relay as not her words: **if each plot also needs its own
   further steps after the shared step**, no place is left (the named T3 is the last tier). The earlier PROPOSAL
   here ("a copy of the shared named T3 for each plot") is the shape she called a half fix in her answer to 263 (a
   private copy of a shared place hides what the plot reads). The node of 263 does not apply: it is made only by the
   audit, never in a recipe a person writes. PROPOSAL now (CONFIRM N5 of section 0): such plots do not share a named
   T3; each plot's own named T3 holds the shared steps written again, then its own steps, and the repeat is listed
   with its reason (D-1428). The lineage stays right: no place claims a parent it does not read. No shipped recipe is
   affected (verified: no recipe holds this shape).
ii. **ST22 `multi_resistance_by_country` and `multi_resistance_by_source`: ANSWERED 2026-12-18, D-1469 (257.17,
   option b).** Facts (verified in the recipes): both read `ResFinder_with_metadata` (T1 only); they are the same
   9 steps except the column named in step 1 (`polars_fill_null` on `country` or `source`) and the places that name
   it later; step 2 is the same in both (`polars_unique` on `sample_id`, `keep: first`, `maintain_order: true`).
   Her rule decides it: the recipe is a directed graph of places; a change that must reach all descendants is added
   at the node, a change that must reach only some descendants is added at those descendants. So step 2 moves
   first, into ONE shared named T2 of `ResFinder_with_metadata`, and each plot's other 8 steps go into its own named
   T3 that reads it (section A, worked example; the reading of her words "its own named T2" is CONFIRM for Eve in one line,
   section A end). Evidence that the move keeps the values: a proof by reasoning (the fill changes no `sample_id`
   and no row position; the unique step picks rows by `sample_id` and position only) and a scratch run of 2000
   random frames with missing values that found no difference, and the data-science review's 1800 frames through
   the real actions (section A). The build check (REQUIRED gate, the coordinator's safety and the data-science
   review, not her words): the sha256 of both plot tables stays equal to the S0 golden values (7.4,
   7.5); if not, the move is reverted and the repeat is kept and listed with its reason (D-1428). The same move
   applies to the three equality copies (5.4).
iii. **A named T3 on a table with several named T2s: which one it reads.** The author writes `from:` (a named
   T3 always does, D-1424; a named T2 writes its own table, answer 264); the
   check (F05) only requires a named T2 of the same table. The BLUEPRINT offer follows the place where the
   user is (an offer at the end of a named T2 reads that T2). No open choice beyond this, listed so that it
   is seen.
iv. **A named T3 that reads T1 directly: ANSWERED 2026-12-18, D-1470 (257.18, option b).** The check refuses it
   (F05): the tiers are successive levels of nodes, a named T3 reads a named T2 and cannot skip a level; a tier
   with no steps equals the tier before it (T2 = T1, T3 = T2). The refusal tells the recipe maker to write the
   steps as a named T2. BLUEPRINT offers a named T2, never a named T3, at the end of a T1 (section 10). D-1470
   replaces D-1429 on this point.
v. **The stored label (s3 to s2) and the one rebuild: ANSWERED 2026-12-18, D-1472 (257.20, confirmed)**, with her
   note that a stored key is the hash of a place and of its parents (D-1473). See 7.3 and 7.5.
vi. **The sharing rule's "lowest tier" and the tier of a table that is read by a plot AND by other places**
   (for example a T2 that a plot reads directly): no change to those; this study adds no other rule.

## 6. The check (codes, messages; all wordings PROVISIONAL)

New codes in a new family `F` (for `from`), in the catalogue of `recipe_format_spec.md` section 11 and in
`libs/utils/src/utils/recipe_check.py`. Each message is one plain line that names the place.

| Code | Refuses | Message (PROVISIONAL) |
|---|---|---|
| F01 | a plot, a joined table, a named T2 (answer 264) or a named T3 without `from:` (only a source table writes none, D-1453) | "<place> does not say what it reads: add `from:` (a table, a named T2 or a named T3)." For a named T2: "<place> is a named T2 of <table>: add `from: <table>`." |
| F02 | the old forms: `target_dataset`, `reads`, `ingredients`, a single-tier `tier2: {steps: ...}` | "`target_dataset` is now `from:`: write `from: <value>`." / "`tier2` now holds named places: write `tier2: {<name>: {ui_label: ..., steps: [...]}}` (a named T3 also writes `from:`)." |
| F03 | `from:` (of a joined table, a named T3 or a plot) names nothing in the recipe | "<place> reads `<name>`, which is not a table or a named place of this recipe." (with "did you mean", as ST02) |
| F04 | a cycle (not possible by the kind rules alone if F05 holds; kept as a guard of the graph) | "<a> reads <b>, which reads <a>." |
| F05 | a kind not allowed (section 3): a join from a non-source table; a named T2 whose `from:` names anything but its own table (answer 264); a named T3 that reads anything but a named T2 of its own table: the table itself (its T1), another table's place, another named T3; a named T3 on a table that has no named T2 (D-1470) | "<place> is a named T3 of <table>: it reads a named T2 of <table>." For a named T2: "<place> is a named T2 of <table>: it reads the tier 1 of <table>; write `from: <table>`." When <table> has no named T2: "<place> is a third-level place, and <table> has no second level: write these steps as a named T2 of <table> (under `tier2:`, with `from: <table>`)." (D-1470: the refusal says how; wording PROVISIONAL) |
| F06 | a plot with `tier3:` or `steps:` | "Plot <id> holds data steps: move them into a named T3 of <table> and set `from:` to it. A plot only draws." |
| F07 | a named T2 or T3 without `ui_label` (an ERROR, D-1451, as for a group and a plot) | "<place> has no `ui_label`: add the readable name that HOME shows where a place is picked." (PROVISIONAL) |
| F08 | an empty named place (`steps: []`) | "<place> has no steps: a named place is written only with steps (D-1419); without steps the tier equals the one before it. Remove it, or add its steps." (CONFIRM-light: D-1419 read as a refusal; wording corrected for 259.5a: the tier itself always exists as data) |
| F09 | a named place whose name is `steps` or `data_engine` | "`steps` is a reserved word and cannot name a place." |
| F10 (DECIDED by answer 264) | a `from:` on a source table | "<table> is a source table: it reads its file (`source:`); remove `from:`." As built in S1 the key is refused by the generic unknown-key check (`recipe_check.py`, `unknown_keys`) with a message that does not say why; the S1 follow-up adds F10 so that the line says why |
| F11 (dropped) | a name written twice in a join's `from:` | not a new code: as built in S1, J04 already refuses a table named twice in a join's `from:` (`recipe_check.py` on `task/from-keyword`) |
| F12 (PROPOSAL, answer 263; form N4) | the node "steps for this plot" | refused in the profiles `run`, `build` and `gallery` (a person never writes it; same family as AU05, `recipe_check.py:64-65`): "<node> is made only by the audit, for one plot: write these steps in a named T3 of <table>." In the profile `audit` it is allowed only between a named T3 that two or more plots read and one of those plots, with `from:` that named T3 and a `ui_label`, and with no other plot reading it (section 3.7) |
| N02 (extended, D-1463) | two ids equal after capitals and Unicode form among tables, joins, named T2s and named T3s (one name space per recipe); a plot id may equal one of them | as today |
| P03-like | the form of a named place id | as table ids (D-1286) |
| ST05 (extended) | a join step in a named T2 or T3 | as today for tier 2 |

S1 follow-up (built on `task/from-keyword` before S3): the named T2 `from:` becomes required (F01) and checked
(F05), F10 gets its own line, F12 is added; the S1 branch spec (`recipe_spec.yaml`, `named_t2`, lines 109-117 on
`task/from-keyword`) gains a required `from` field.

Removed or changed codes: `T09`, `P04`, `P06`, `PS02` (where they read `target_dataset`) read `from:`; the
code that says "a plot's tier 3 holds ..." goes. A table nobody reads (a named place no plot and no other
place reads) is NOT refused: it is a valid place to look at and to export (D-1430). An advice (A-code) may
say "no plot reads <place>" (PROVISIONAL, not proposed as a refusal).

No code asks for a second reader or refuses a shared place: two plots may read one named T3 (D-1466).

257.1: no code checks the placement rule of D-1450 (the check cannot know that steps are "unique to one
plot"); it is an authoring rule, kept by the migration tool (11.4), by BLUEPRINT's offers (section 10) and
by the review of a recipe. A recipe that puts a plot's own steps in a named T3 on a table with no named T2 is
refused by F05 (D-1470), so the level rule IS checked even though the placement rule is not. Neither is the
graph rule of D-1469 a check: the check cannot know which readers a step is meant for; it is the authoring rule
of the migration (11.4), of BLUEPRINT (section 10) and of the audit (8.2).

The gate (`app/shared/gate.py`), BLUEPRINT's Validate and the Gallery profile all call the same checker,
so the codes apply in all three (no separate rule per user space).

---

## 7. Stored names, cache keys, and proof that no value changes

### 7.1 Graph nodes

| Today (`recipe_graph.py:640-690`) | After |
|---|---|
| `DS:<source>` | unchanged |
| `T1:<table>` | unchanged |
| `T2:<table>` (one per table) | `T2:<named T2 id>` (parent `T1:<table>`, from its `from:`, which can only name its own table, answer 264; it reverses D-1455) |
| `T3:<plot id>` (parent `T2:<target>`) | `T3:<named T3 id>` (parent `T2:<id>` of a named T2 of the same table, from its `from:`, never `T1:`, D-1470; several plots may be children of one `T3:` node, D-1466) |
| the plot is the `T3:` node | a figure node `P:<plot id>` (PROVISIONAL prefix), parent = the node of its `from:` |
| (none) | the audit-made node "steps for this plot" (answer 263): `PS:<id>` (PROVISIONAL prefix), parent `T3:<shared named T3 id>`, one child: the figure node of its plot; it exists only in an audit recipe (section 3.7) |

`T3:` stops meaning "a plot". The readers that assume it does must change (from the old study, verified):
`app/modules/audit_place_view.py:156,201`, `lineage_data.py:51`, `opening_build.py:86-90`,
`orchestrator.py:800`, `tables_list.py`, `export_handlers.py:644,1305,2088,2286`, `home_theater.py:708,724`,
`audit_trial.py:346`, `plan_composer.py:355`, `step_bar.py:33`, `orchestrator_helpers.py:53`,
`key_drop.py:177,181`, `libs/utils/src/utils/audit_copy.py:138` (`_holders`), `lineage_walk.py:597`, `lineage_layout.py:394`,
`recipe_graph.py:243,523-525,680-681`, `recipe_structure.py:64`, `app/blueprint/map_panel.py`,
`audit_stack.py`, `audit_shown.py`, `audit_run.py`, `audit_places.py`.

### 7.2 Stored file names (`app/shared/build.py`, about lines 235-261)

| Today | After (PROVISIONAL) |
|---|---|
| `<recipe>@<table>.parquet` (T1) | unchanged |
| `<recipe>@<table>__T2.parquet` | `<recipe>@<table>__T2_<named T2 id>.parquet` |
| `<recipe>@<target>__T3_<plot id>.parquet` | `<recipe>@<table>__T3_<named T3 id>.parquet` |
| (plots) | a plot stores no table |
| (none) | `<recipe>@<table>__PS_<node id>.parquet` (the node of answer 263, only in a session's audit copy; PROVISIONAL) |

`tier2_path_for` takes the name; `tier3_path_for` takes the named T3 id instead of the plot id. The name
budget of HOME (`app/modules/name_budget.py`) must count the new names (Windows path limits); what it must
learn is in 7.6.

### 7.3 Cache keys (`libs/utils/src/utils/table_keys.py`)

**The rule (DECIDED, D-1473, her note to 257.20):** a stored key is the hash of a place and of its parents, so a
change at a node changes the keys of its descendants only. Below: what each key hashes, read in
`libs/utils/src/utils/table_keys.py` on `dev` a57f927d (labelled **read**), and what must change for named places
(labelled **S2**, OPEN for the build). A key is a series of labelled parts joined by dots, never hashed again
(ADR-101 point 2; module docstring, lines 11-24).

| Place kind | Key | What its own part hashes (read) | What it takes from its parents |
|---|---|---|---|
| Table T1, source table | `E.rC.dC[.a1]` (`tier1_key`, lines 312-320) | `E`: the engine fingerprint (cache version, polars and transformer versions, lines 135-137) and the tier-1 engine of the table; `rC`: the recipe's shared top-level parts (everything that is not a table section and not downstream, for example its `id`; lines 271-272) and the table's own body minus `tier2`, minus the written tier-1 engine, minus audit steps (`table_definition_for_key`, lines 195-211), with its section path; `dC`: the content (sha256) of its data file; `a1`: the audit steps of its tier 1 (lines 236-242) | a source table reads a file only: no parent place |
| Joined table T1 | the same form | as above for its own body | `E`, `rC` and `a1` also hold the engine, the definition and the T1 audit steps of EVERY table upstream (`upstream` = the T1 ancestors, line 279; `definition`, lines 288-290; `engines`, line 291); `dC` holds the files of the source tables it reads (line 280). It does not hold their `tier2` (line 206), so a source table's named T2 never moves a join's key (a join reads the T1, D-0344) |
| Named T2 | `<T1 key of its table>.s2[.a2]` (`tier2_key`, lines 323-325; `collection_tier2_key`, lines 328-342) | `s2`: its own steps (comments included) and the engine that runs them; `a2`: its audit operations (without id and reason) and the engine | the whole T1 key of its table. Its `from:` (answer 264) adds no key part: it can only name its own table, which the T1 key already holds (PROPOSAL; S2 leaves the `from:` of a named T2 out of `s2`, so writing it moves no key beyond the one-time version bump) |
| Named T3 | `<key of its named T2>.s3[.a3]` (`tier3_key`, lines 345-348; today `plot_tier3_key`, lines 351-362, for a plot) | `s3`: its own steps and engine; `a3`: its audit operations and engine | the whole key of the named T2 its `from:` names (D-1470: always a named T2) |
| Steps for this plot (answer 263, audit only) | `<key of the shared named T3>.ap<hash>` (PROPOSAL, S2): one part with its own label, not `a3` (`audit_part`, line 245, labels the audit part of a place; a node is a place of its own, so its steps are its `s`-part and audit part in one: every step of the node is an audit step) | its audit operations and engine | the whole key of the shared named T3 its `from:` names |
| Plot | none | a picture is not stored; its seed pin is in the session hash (`audit_steps_hash`, line 112), not in a table key | - |

A level with no steps is no named place and has no key of its own, but it exists as data, equal to the level
before it (259.5a: T3 always exists): today `collection_tier2_key` returns the T1 key when
a table has no tier-2 step (lines 337-338), and `plot_tier3_key` the T2 key when a plot has no tier-3 step (lines
356-357): "T2 = T1, T3 = T2" of D-1470 is already how the keys work.

**Does a change at a node move exactly its descendants' keys?** Per kind of change (read, reasoned from the code;
not run):

- A step, the engine or an audit step of a named T3: only its own `s3`/`a3`, so only that T3 (it has no place
  descendant; the plots that read it are redrawn). Siblings (another named T3 of the same named T2) keep their key.
- A step of a named T2: its `s2`, so that T2 and every named T3 that reads it (their key starts with it). A sibling
  named T2 of the same table keeps its key: its `s2` hashes only its own steps. **S2:** today one tier-2 list per
  table (`tier2_parts`, `recipe_tiers.py:203-206`; the function `data_analysis_recipe_keys`, `table_keys.py:512`,
  keeps one `tier2_keys` entry per table, the entry at line 522); it must become one key per named T2, each from its own steps.
- A step of a T1, or the body of a table: its `rC`/`a1`, so the table, all its named places, every joined table
  that reads it (through `upstream`) and their places. Not the other source tables, not their places.
- A data file: its `dC`, so the tables that read it and everything below them.
- **Two places where the code does not yet follow the rule (S2, OPEN):** `table_definition_for_key` (lines
  195-211) leaves out only `tier2` of a table body, and the coarse material (`tier1_material`, lines 166-174,
  through `recipe_tiers.without_tier2`) does the same. Once named T3s are written inside their table under
  `tier3:` (D-1452), a change of a named T3 would enter the `rC` of its table and of every joined table that reads
  that table: the T1, every named T2 and every other named T3 of the table, and the joins, would get new keys,
  though they are not descendants of the T3. Today no table holds a `tier3`, so no key is wrong now. S2 leaves
  `tier3` out in both places (and the `ui_label`, `why` and `description` of named places go with the mappings),
  and a test shows that adding or changing a named T3 does not move its table's T1 key or a join's key. The
  data-science review ran it (`tmpAI/panel/from_graph/scientist_keys.py` of the main checkout):
  `table_definition_for_key` gives an equal result for a changed `tier2` and a different one for a changed
  `tier3`, so the gap is real.
- **More places that read the old form (S2, OPEN; found by the data-science review, read in the code):**
  - the plot keys are built from the plot's `target_dataset` and one `tier2_keys` entry per table
    (`table_keys.py:525-526`, in `data_analysis_recipe_keys`, line 512); with `from:` a plot's key must be the key
    of the place its `from:` names, and a plot has no key of its own;
  - `tier3_engine(raw, plot_id)` (`table_keys.py:190-192`) looks up the engine of a plot's tier 3; it must look up
    a named T3;
  - `recipe_graph.py` reads `ingredients` as the parent order (`parents`, lines 204-207) and as the identity of a
    join (`("join", ingredients, tier1)`, lines 281-282). `from:` must give the same order and the same identity,
    or every join key changes silently (the cache version 7 rebuilds once, but the equality of two joins, D-1462,
    must not change);
  - the session hash (`audit_steps_hash`, `table_keys.py:112`) and any session part that names `T3:<plot id>`
    (the place of an audit step, the seed pin): they move to the named place (session format 11, S6).
  Each needs a test that can fail (S2).

**Exceptions, told plainly (all give an extra rebuild, never a stale table):**

1. **Global parts.** The cache version and the engine versions (in `E` of every key) and the recipe's shared
   top-level parts (in `rC` of every table, for example the recipe `id`) move every key: they are above every
   place.
2. **The completion of the ids** (D-0613, `plan_material`, `id_completion.py:282-293`; lines 285-287 of
   `table_keys.py`): a table that reads a table taking part in the completion holds the data files and the id
   declarations (id column, type, `strip`, `null_values`, `source`, `completion` block; not the steps) of EVERY
   table that takes part. This is a real data dependency (the completion adds the ids of all of them) that `from:`
   does not show: a change of one participant's file or id declaration moves the keys of tables that read
   another participant. It is an edge of the DATA, not only of the keys: the added lines of a table (its rows)
   depend on the ids of every other table that takes part (data-science review). The lineage and the README of the
   export must show this edge (A.1, 8.1, 9.2; the form of the line is PROPOSAL; no new rule of the recipe).
3. **The coarse fallback** (ADR-101 point 3, lines 253-256, 268-269, 281-283): when the graph cannot be drawn, or
   a table reads no source table, its key holds the whole recipe minus the downstream parts and every data file,
   so any change moves it.
4. **Same content, same key.** The id and `ui_label` of a named place are not in its key (only steps and engine
   are). Two named places of one table with the same steps and engine have the same key; each is stored under its
   own file name (7.2), so nothing is served for the wrong place, and both hold the same rows. A rename changes
   the file name, not the key (the table is rebuilt once because its file is new, never served from another name).
5. A comment inside a step is in `s2`/`s3` and in `rC` (the steps are hashed as written, without the audit id),
   so a comment change rebuilds the place and its descendants: an extra rebuild, not a wrong value.

- The renames of the migration (`ingredients` to `from`, a merged join with a new id, a new `why`) change
  `rC` of the joined tables. **Proposal (PROVISIONAL, inside scope):** raise `ENGINE_CACHE_VERSION` from
  "6" to "7" (`table_keys.py:79`), so every stored table is rebuilt once with the existing notice
  (`STORED_TABLES_REBUILT_NOTICE`). No normalising shim that maps the new form onto the old key.
- **The plot-component rename (249.42, 249.44) moves no table key** (read): a plot entry is downstream, and `rC`
  holds no downstream part (lines 271-272), so renaming `geom_bar` to its prefixed name changes no stored table.
  It changes the picture key of every Gallery example (the recipe text changes). The session hash holds the seed
  pins by plot id (8.4), not component names, so it should not move (read, not run).

### 7.4 Proof that no result changes (tests that can fail)

- **Before any change (slice S0):** record the golden values of every shipped recipe with
  `assets/scripts/golden_baseline.py` (rows, columns and types, sha256 of every T1, T2 and plot table;
  `app/tests/golden/baseline.json`, test `app/tests/test_golden_baseline.py`). Add one mapping file
  (old plot id -> new place id) for the migrated recipes.
- **After the rewrite:** a test compares, for every plot, the sha256 of today's plot table with the sha256
  of the place its `from:` names, and every T1 and named T2 with today's T1 and T2. Equal or the test
  fails. This per-plot comparison is also the guard of a plot that has no steps today and reads its table's T2
  without saying so: its new `from:` must name that named T2, or its sha256 differs (DECIDED as the guard, D-1476,
  flag (b) of question 257). The equality harness `app/tests/equality/` runs the same on its three recipe copies.
- **Gallery pictures:** the 34 pictures are drawn again (`gallery_previews.py --changed`) and their decoded
  pixels compared with the committed ones (the picture key changes because the recipe text changes; the
  pixels must not).
- **Every other picture (NEW slice S0b, needed because of the rename, 249.42):** the S0 golden values hold the
  TABLES of the 43 non-Gallery plots and the pixels of the 34 Gallery pictures only
  (`tmpAI/reports/from_s0_golden_builder.md` of the main checkout); no picture of a non-Gallery plot is recorded,
  and the impact list's "step 0 picture baseline" (`viz_rename_impact_2026-11-15.md` section 6) was never built.
  A rename that writes other arguments, or an exact plotnine component that replaces a shortcut with other
  defaults (D-0211, D-0254), changes a picture without changing a table. S0b records, before S3, the decoded
  pixels of every shipped plot (testing/recipes, retest, equality copies, fixtures) and of the `yaml_example` of
  every registered component, drawn by the app's own path at the standard size (as `gallery_previews.py` does);
  after S4 a test compares them (equal or the test fails; break one argument on purpose, see it fail, restore).
- **figshare row order (D-1441):** a test of the row order of the figshare tables against the baseline
  (row by row, not only the sha of a sorted frame).
- **The move of D-1469 (REQUIRED gate):** the sha256 of both ST22 multi-resistance plot tables, and of the same
  plots in the equality copies, equal their S0 values after the shared step is moved; else the move is reverted
  and the repeat is listed with its reason (section A.3).
- **Can fail:** break one migrated step on purpose (drop one step) and see the comparison fail; restore. For the
  move: put the filled column into the `subset` of the unique step on purpose and see the comparison fail.

### 7.5 Stored keys, file names and the S0 golden values (257.1; s3 to s2 DECIDED, D-1472; the move of D-1469)

**What changes for a plot whose steps move from its own T3 to a named T2 with the same steps** (after D-1469 in
the shipped ST22 recipe only `plasmid_by_country`; the same plot in each of the 3 equality copies; the 9 plots of
the private recipe; verified in `libs/utils/src/utils/table_keys.py:323-348`):

| Item | Today (plot's own T3) | After (named T2) | Same value? |
|---|---|---|---|
| table the plot reads | the plot's T3 table | the named T2 of the table | yes |
| key | `T1key.s3<hash of the steps>.<hash of the engine>` (the table has no T2 steps, so the T2 key is the T1 key, `collection_tier2_key`) | `T1key.s2<same hash of the steps>.<same hash of the engine>` | the label `s3` becomes `s2`; the two hashes are the same (same steps, same engine) |
| stored file | `<recipe>@<table>__T3_<plot id>.parquet` | `<recipe>@<table>__T2_<named T2 id>.parquet` (7.2) | the new file holds the same rows |
| audit part | `a3` | `a2` | the audit steps of that place move with it (section 8.2) |
| export file | `T3_data_<plot>.tsv` | `<table>/T2_<named T2 id>.tsv` (section 8.1, D-1458) | same rows, new name |
| HOME data choice | "T3" (the Result data) | "T2: <ui_label>" (9.1, D-1461) | same rows |
| audit place | `T3:<plot id>` | `T2:<named T2 id>` | the audit place changes with it |

The ENGINE_CACHE_VERSION bump (7.3) already rebuilds every stored table once; so the label change adds no
extra rebuild. DECIDED (D-1472, answer 257.20): the stored label changes from `s3` to `s2`, with one rebuild. A
stored table of the old label is never served under the new one (a key compared by text; no shim that maps one
on the other).

**The two ST22 multi-resistance plots after the move of D-1469** (and the same two in each equality copy): their 9
steps are split into a shared named T2 (`polars_unique`, 1 step) and one named T3 per plot (8 steps). Their keys
are therefore NEW in their parts, not only in their label: the shared T2 key is `T1key.s2<hash of the 1 step>.
<engine>`, and each T3 key is `<that T2 key>.s3<hash of its 8 steps>.<engine>`; no hash of today's key is kept.
That is expected and costs nothing more (the cache version bump rebuilds every table once anyway). The VALUES must
not change: the sha256 of each plot table is compared with the S0 golden value (the REQUIRED gate of section A and 7.4);
a difference reverts the move, and the repeat is kept and listed (D-1428).

For the 5 plots of case B (named T3s on a table that already has a T2) the key does not change in form: the named T3 reads a named T2 whose
key is today's T2 key, and `s3` stays `s3`; only the file name changes (`__T3_<plot id>` to
`__T3_<named T3 id>`).

### 7.6 What the name budget must learn (scout report `tmpAI/reports/name_budget_from_names.md` in the main checkout; PROPOSAL for the build, reasoned from the report)

Today (verified by the report): the stored name is `<recipe id>@<table id>.parquet`, the T2 `...__T2.parquet`,
the T3 `<recipe>@<target>__T3_<plot id>.parquet` (`build.py`, about lines 235-261); the path budget is 120 characters after
the user data folder (`path_length.py:27`, the shipped longest is 116, so 4 characters of room, comment
`path_length.py:25-26`, test `test_runtime_paths.py:126`); the byte limit of a name is 255
(`portable_names.py:31`); `name_problem` (`name_budget.py:102-131`) checks the export names, then the stored
names, then the path budget, on every system (D-1120), in NFC, bytes and UTF-16 (D-1286).

What the check must learn once the names come from the places and not from the plots:

1. **The ids of named T2s and named T3s in the stored names** (`__T2_<id>`, `__T3_<id>`). `longest_paths` and
   `plot_stored_names` (`name_budget.py:52-84`) know only plot ids and the T2 with no id (`name_budget.py:63-65`
   calls `tier2_path_for` without an id). A named T2 adds `_` plus its id to a name that is `__T2` today.
2. **The new export members**: `<table>/T2_<id>.tsv`, `<table>/T3_<id>.tsv`, their audited and error forms
   (all without `_data`, answer 265; the list is in 8.1), the node file `<table>/PS_<id>.tsv` (answer 263), and the `plots/` names; `export_problem`
   (`name_budget.py:87-99`) and `plot_member_names` (`export_names.py:76-80`) know only plot ids. A `T3_<id>.tsv`
   with no `_data` is 5 characters shorter than today's `T3_data_<plot>.tsv` for the same id; this is good for
   Windows (Eve noted it with 257.9).
3. **A test at the exact limit** (D-1348): a named id at the length that makes the longest path 120 passes, one
   character more fails, in `app/tests/test_name_budget.py` and `app/tests/test_runtime_paths.py`. The test must count a named T2 in all three folders (`tables/`, `audit_tables/`, `audit_trial/<12>/`; point 4).
4. **The risk for the ST22 demo (reasoned, not run):** the demo has 4 characters of room. If a named place id is
   5 or more characters longer than the plot id it replaces, the longest path becomes 121 or more and the
   recipe is refused at the first write (and by the gate on every system). The names proposed for the demo
   (D-1465) must be measured against this before they are fixed. Counted from the placeholder ids of 11.1
   (after the move of D-1469): `plasmids_per_country`, `resfinder_hits_status_filled` and
   `virulence_gene_counts` are longer than the plot ids they replace by 2, 17 and 8 characters; the two
   multi-resistance named T3s are 1 character shorter than their plot ids, and the shared named T2
   `samples_one_row` is 12 characters shorter than the longer of the two (`__T2_` and `__T3_` have the same
   length, and the table part of the stored name is the same). The report does not say which pair of the demo
   gives the 116, so which of them matters is not verified: each must be measured, not assumed. **Correction (2026-12-19):** the statement that an id as long as the plot id it replaces is safe holds for a named T3 only. A named T2 is stored in three folders: `tables/`, `audit_tables/` and `audit_trial/<12>/` (the last is the longest, 21 characters deeper); a named T3 only in `tables/`. Measured by the data scientist agent (script `tmpAI/panel/scientist/measure_names.py`, page `PLACE_NAMES.md`): room for a T2 id in `1_test_data_ST22_dummy`: 15 characters in PlasmidFinder_with_metadata, 19 in ResFinder_with_metadata, 22 in QA_aggregated_no_key, 25 in QA_fanout_exhibit. If the D-1522 merge of `cgmlst_hamming` is reverted, the table id `pairs` and the T2 id `pairs` clash in the one name space (D-1463), so S4 then needs another T2 id.
5. **The one name space (D-1463)** means the id of a named place can also collide, after capitals and Unicode
   form, with a table or join id; N02 covers it, and the stored name `<recipe>@<table>__T2_<id>` is built from
   both, so the budget is measured per (table, place) pair, not per id.
6. The Gallery and the other shipped recipes stay under the limits if a named T3 id is at most as long as the
   plot id it replaces (reasoned by the report; Gallery longest stored name 59 characters, path 83; longest
   export member 37 characters).

**The golden values of S0 (`app/tests/golden/baseline.json` and `from_s0_golden.json`; the test is
`app/tests/test_golden_s0.py`, the script `assets/scripts/golden_baseline.py`).** Both files record, per plot,
`plots` (columns, rows, sha256), `reads` (columns, rows, sha256, plus `place` and `table`), `t1` and `t2`.

| Group of values | Must stay equal | May change (a decision of Eve, said in the commit) |
|---|---|---|
| `plots.<plot>`: columns, rows, sha256 of every plot, shipped, equality copies, retest, fixtures | all of them, byte for byte (the figures must not change) | nothing |
| `reads.<plot>`: columns, rows, sha256 | all of them (the plot reads the same rows) | nothing |
| `reads.<plot>.place` and `.table` | for plots that read T1 or T2 today: the same place; the table name only where a recipe renames or merges a table (cgmlst, D-1462, D-1464) | `plasmid_by_country` of the shipped ST22 recipe and of each of the 3 equality copies: `place` `"T3 own"` becomes `"T2"` (a named T2) and `table` becomes the name of the named T2. The two multi-resistance plots (shipped and in each copy, after the move of D-1469) and the 5 plots of case B keep `"T3 own"` (read as "own named T3") with their named T3 as table |
| `t1.<table>` | all of them (T1 is untouched) | nothing |
| `t2.<table>` | the T2 of every table that has one today (ResFinder, QA tables, MLST, ST22_Anchor, figshare, retest, cgmlst) | new entries are added for the named T2s made from plot steps: 2 in the shipped ST22 recipe (the shared multi-resistance T2 and the plasmid T2, D-1469), 6 in the equality copies (2 per copy); a merged join (D-1462, D-1464) changes the key of cgmlst `typing_qc` and `pairs` |
| `gallery.<plot>`: columns, rows, sha256, pixels | all of them | nothing (a Gallery plot reads the table it reads today; its recipe text changes, its picture key changes, its pixels do not) |

The mapping file of S0 (old plot id to new place id, section 12) is the key to this comparison: a new test
reads it and checks, for each plot, that the sha256 of the place its `from:` names equals the golden sha256 of
the plot table. Break one migrated step on purpose, see the test fail, restore it.

---

## 8. Export, report, audit recipe, paths, old bundles and sessions

### 8.1 Export files (DECIDED, D-1458; covers 257.21, D-1468)

D-1458 (answer 257.8): one file per NON-EMPTY named place (a place with no steps writes no file); the file name
has no `_data`, the tier says it is data; the README says which place each plot reads. It refines D-1430 and
replaces the per-plot file of D-1269. It covers named T2s as well (257.21 is covered, D-1468).

Answer 265 (2026-12-18): EVERY export file name loses `_data`, in the same change (one break, not two). Today's
names are read in the code (`app/handlers/export_handlers.py` and `app/modules/export_names.py` on `dev`); the new
names follow D-1458 and 265 (the principle is DECIDED; the exact spelling of each new name is PROPOSAL, settled by
the S6 builder with the tests).

| Today (read in the code) | After (answer 265; spelling PROPOSAL) |
|---|---|
| `<table>/T1_data.tsv` (`export_handlers.py:1503, 1581`) | `<table>/T1.tsv` |
| `<table>/T1_data_audited.tsv` (`{tier}_data_audited.tsv`, line 1365) | `<table>/T1_audited.tsv` |
| `<table>/T1_data_ERROR.txt` (lines 1507, 1609) | `<table>/T1_ERROR.txt` |
| `<table>/T1_data_audited_ERROR.txt` (line 1369) | `<table>/T1_audited_ERROR.txt` |
| `<table>/T2_data.tsv` (lines 1526, 1598) | `<table>/T2_<named T2 id>.tsv`, one per non-empty named T2 (D-1458) |
| `<table>/T2_data_audited.tsv` (line 1365) | `<table>/T2_<named T2 id>_audited.tsv` |
| `<table>/T2_data_ERROR.txt` (lines 115, 1531, 1604) | `<table>/T2_<named T2 id>_ERROR.txt` |
| `<table>/T2_data_audited_ERROR.txt` (line 1369) | `<table>/T2_<named T2 id>_audited_ERROR.txt` |
| `T3_data_<plot>.tsv`, one per plot (`export_names.py` `plot_table_member`; `export_handlers.py:1553, 2088, 2286`; D-1269) | `<table>/T3_<named T3 id>.tsv`, one per non-empty named T3 (D-1458); a plot that reads a named T2 or a table has its data in that file, so no plot has a file of its own |
| (no audited T3 file today) | `<table>/T3_<named T3 id>_audited.tsv` (CONFIRM N7: an audited named T3 gets the same pair as T1 and T2) |
| `T3_data_<plot>_ERROR.txt` (`plot_table_error_member`) | `<table>/T3_<named T3 id>_ERROR.txt` |
| (none) | `<table>/PS_<node id>.tsv` and `_ERROR.txt`: the node of answer 263 (one file; all its steps are audit steps, so there is no separate audited form) |
| `plots/<plot>.<ext>` (line 1428), `plots/<plot>_ERROR.txt` (line 1452) | unchanged (no `_data`) |
| `audit_steps_ERROR.txt` (line 1678), `id_log_ERROR.txt` (line 1860), `lineage/lineage_graph_ERROR.txt` (line 1844) | unchanged (no `_data`) |
| README | a table "plot -> the place it reads and its file", and per place: id, `ui_label`, `why` (DECIDED for the first part; the second is PROPOSAL, from D-1430 "the `ui_label` is readable in the bundle"); the tables that take part in the completion of the ids together, and that the added lines of each depend on the ids of the others (A.1; the edge must be shown, the form is PROPOSAL) |

"Non-empty" in a recipe: the check refuses a named place with no steps (F08), so the case arises for a place
the audit creates and leaves without steps; the rule is the same there: no steps, no file (PROPOSAL for the
exact reading of "non-empty").
A table whose tier 1 only is written has only its T1 file.

**What the rename of 265 touches (read; the survey `tmpAI/reports/export_names_survey.md` of the main checkout).**
The import reads none of these names (`session_import.py:4-5, 53-54`), so no reader of a bundle breaks; old
bundles keep their old names and are refused by the format line anyway (8.4). What changes with the names: the
report links (`export_handlers.py:2075-2088`, today "Raw data (T1)", "Result data (T2)" and the audited files),
the README text (lines 2409, 2444), the report's T3 text (line 2003), `export_specification.md` and about 24 test
files. The audited names were PROVISIONAL since D-0619, the T1 and T2 names since D-1269: 265 replaces both on
this point. The shorter names also help on Windows (Eve's note with 257.9; 7.6).

`export_names.TABLE_OF_PLOT_PREFIX` goes; a `place_file_name(kind, table, id)` replaces it. The file is
named from the id (portable on every system); the `ui_label` is in the README and the report (D-1430).

### 8.2 Report and audit recipe

- Report headings unchanged (a group is `##`, a plot `###`, from `ui_label`, D-0409). Under each plot one
  line "Data: <ui_label of the place> (`<file>`)". The steps of a named T3 are listed under that place, not
  under the plot.
- **Answer 261 (D-1503 to D-1507, on `dev`; not part of this brief, noted so S6 reads them):** every named T3 is a
  table result under `# Results`, next to the plot that reads it, and tables with no plot too; `# Technical` points
  to EVERY table (source, joined, named T2, named T3) by its file name in lineage order; the audit steps are the
  Methods in `# Results`; the report shows a plot's label with its file name; the `why` line of a place is shown
  under its plot. They refine the two bullets above (D-1447); the node of 263 is a table of `# Technical` too
  (PROPOSAL).
- The audit recipe (`recipe_format_spec.md` 7.9) is written in the new form; `info.audit_of` unchanged.
- **The audit step rule (DECIDED, D-1456, answer 257.7, option b with her rule).** An audit step always lives
  at a PLACE, never on a plot, and is added AFTER the steps the place already holds. To leave a shared place
  unchanged, the user adds the step in an EMPTY place; the audit CREATES that place when it does not exist, only
  to hold the steps. For a plot, that place is the tier that is empty before the plot, reading the place the
  plot read, and the plot's `from:` in the audit recipe points to it. A step added at a shared place changes
  every plot that reads it, and the screen lists those plots. Steps on a plot itself (for example aesthetic
  changes) are NOT built and not part of this.
- **The graph rule applied to the audit (DECIDED, D-1469, D-1475; her answer 257.17 asks for it to be written
  here).** The recipe is a directed graph of places. An audit step meant for ALL readers of a place goes at that
  place: it reaches every descendant, and the screen lists the plots among them before the step is added. An audit
  step meant for only SOME readers goes at a place of those readers only: the place the plot reads when that plot
  is its only reader, else the empty place that D-1456 makes for it (the next empty level before the plot). The
  audit never puts a step for some readers where it reaches the others, and never inserts a place above a shared
  place (that would change the other readers silently). This is D-1456 said in the words of the graph; it adds no
  new behaviour. Where no place of only those readers exists and the level rule allows none to be made (a plot that
  reads a shared named T3), answer 263 gives the node "steps for this plot" (below and section 3.7).
- What this means in the file (PROPOSAL, from D-1456 and the id rule D-1463): the audit-made place is a named
  T2 (the plot read a T1: written inside the table, with `from: <table>`, answer 264) or a named T3 (the plot read
  a named T2: with `from:` the named T2), or the node "steps for this plot" (the plot read a shared named T3:
  answer 263, section 3.7). Its id is made by the audit, PROVISIONAL `<plot id>_audit`, unique in the one name
  space of the recipe (a clash is made unique, never silent: the audit says the id it used); its `ui_label` is
  "<plot ui_label> (audit)" (a place without `ui_label` is an error, D-1451); it is written only in the audit
  recipe. The invariant of the audit copy (`libs/utils/src/utils/audit_copy.py`, `integrity_errors`, lines
  345-391; the copy is made by `app/modules/audit_places.py`, `audit_copy_for`, line 144) is extended: the audit
  recipe minus the audit steps, minus the audit-made places and nodes (each holds only audit steps), and with
  each repointed `from:` restored, equals the original (ADR-105 point 6, said in the words of the graph).
- **A step at a place that several plots read** is allowed (a named T3 may be shared, D-1466): the user adds it
  after the steps already there and sees the list of plots that will change before the step is added
  (D-1456; flag (a) of question 257).
- **What the reader list must also say (data-science review).** Joins read the T1 of a table, never its named
  T2 (D-0344): a step at a table's named T2 changes the plots that read that place and never a joined table that
  reads the table. The list of readers says "joins read T1, not this place" (PROPOSAL wording), so that a user who
  wants every table built from the table affected knows to add the step at T1.
- **Pitfall P1, OPEN for Eve (data-science review; not decided, the study decides nothing).** The step runs after
  the place's steps (D-1456). At a place that aggregates (for the ST22 pair the named T3s end with group_by, the
  Wilson interval, the label and a sort, `multi_resistance_by_country.yaml`, about lines 15-47), a row removal on an aggregated
  column (`multiresistant`, `n_samples`) leaves the counts, the interval and the bar label as they were computed
  before it: the figure disagrees with its bars without saying so. A filter on `sample_id` there fails loudly
  (the column is gone). The graph rule does not help: the only place that reaches one plot only is this tail.
  Options to show her: (a) the screen says "this step runs after the counts; the counts and labels are not
  computed again"; (b) offer the place before the aggregation (the shared named T2, which reaches every reader,
  or a private place before the counts); (c) refuse a row step after an aggregation step at the same place;
  (d) refuse only a row removal on a column that an aggregation made. Section 0 lists it.
- **Pitfall P3 (data-science review).** A place that keeps one row per sample by removing duplicates keeping
  the first (`samples_one_row`) holds an arbitrary first hit of each sample. A later filter on a hit-level column
  (a gene, a category) acts on that hit only. The screen says that the place is already deduplicated before a step
  is added there (PROPOSAL wording); the row counts before and after a step are shown (as the trial does today).
- **A plot that reads a SHARED named T3 (answer 263, DECIDED in principle):** a step "for this plot only" goes
  into the node "steps for this plot" that the audit makes between the shared named T3 and that plot (section
  3.7); the plot's `from:` in the audit recipe points to the node. The node is made only when no empty tier is left
  before the plot and the user chose "this plot only". A plot that is the ONLY reader of its named T3 needs no node:
  the step goes into that T3. Where the node is written in the file is N4 (OPEN). P1 (above) is decided (D-1520, D-1521).
- Because a plot that has its own steps now reads a named T2 or T3 written for it (case A, B, F of 5.2), a step
  the user adds at that place already changes only that plot while one plot reads it, and the screen says so;
  the audit-made place is needed only for a place that several plots read.

### 8.3 Relative data paths (DECIDED, D-1460: in the same change if possible)

D-1460 (answer 257.10): the data paths of the bundle and the session are changed in the same change as the
new format, if possible, so that one break replaces two; it narrows D-1437 ("consider"). The details below are
the study's proposal, because she gave no more.

Absolute machine paths written today:
`app/handlers/export_handlers.py:164` (`data_file_records`: `path`, `original_path`),
`export_handlers.py:279-286` (`data_source_paths`), `app/modules/session_data.py:168` (`path`),
`app/modules/session_register.py:154` (`original_path`). `copy_path` is already relative (D-1036).
Proposal (PROPOSAL): every path written in a bundle or a session is relative to the bundle or session folder;
the machine path of the user's original file is not written (the original name, its sha256 and the copy stay).
Dropping `original_path` removes the information "where the file was on my machine"; the sha256 still proves
which file it was: accepted by Eve (flag (c) of question 257, D-1477). "If possible": the one thing that may keep
it from the same change is the amount of work in S6; if so, the paths are a second change and the user is told
that two breaks follow.

### 8.4 Old sessions and bundles (DECIDED, D-1459: refuse with one plain line)

D-1459 (answer 257.9): an old session or an old export bundle that the app still finds is refused with one
plain line, "as already decided for now" (the sessions can be reproduced and the app is still in development;
she will look again later; D-1443 says old sessions are removed, her own are hers to delete).

- `SESSION_FORMAT_VERSION` 10 -> 11 (`session_register.py:40`). The session part of a bundle carries the
  same version, so an old bundle is refused by the same line. A bundle's recipe in the old form is also
  refused by the checker (F02), with the line of 8.4 first so the user sees one reason. The line (PROPOSAL):
  "saved by an older version of the app; it cannot be opened" (it exists today for format 10,
  `session_register.py` `session_format_problem`).
- A bundle whose recipe holds the old plot-component names (249.42) is refused by the same line: the format
  version says it before the checker's "did you mean". CONFIRM (N6 point 4): the task IMPORT-OLD-BUNDLE-MESSAGE-1
  (`tasks.md`) asks for a reason and two "Suggestion:" lines on an old bundle, while D-1459 says one plain line.
- The seed pin of Reshuffle (`t3_plot_overrides`, keyed by plot id, hashed in `audit_steps_hash`,
  `table_keys.py:112`) stays at the plot: a seed is drawing, and a plot only draws (D-1426). Proposed
  rename in format 11: `plot_overrides` (PROVISIONAL; 11 non-test files use the old name).
- Eve's sessions found by READING only (`USER_DIRECTORY/SPARMVET-VIZ_APP/sessions/`, nothing written):
  4 sessions, all format 10, all refused after the change (one of them is of her private recipe: count only).
  No BLUEPRINT sessions, no drafts, no exports or imports. The folder `tables/` holds 68 stored
  tables (17 of them `__T3_`); the cache version bump sweeps them at the next start.
  Eve deletes her old sessions herself (D-1478, flag (d) of question 257; D-1443); no agent writes there.

---

## 9. HOME

### 9.1 Data choice (DECIDED, D-1461; confirmed with 257.19, D-1471)

Today: Source, T1, T2, T3 ("the Result data", `home_theater.py:1980-2010`). After: Source, T1, one
"T2: <ui_label>" per named T2 of the table, one "T3: <ui_label>" per named T3, with the id on hover (D-1461:
tier plus `ui_label`; named T2s included; D-1427 and D-1429 are reconciled this way). With a plot open, only the
places on its path, the node "steps for this plot" of an audit included (answer 263: "Steps for this plot: <ui_label>",
and the start is on it when the open plot reads it, PROPOSAL). D-1450: under option a the entries "T2: <ui_label>" are not only shared preparation: a
named T2 can hold the data of one plot, so the choice can show "T2: <ui_label>" for data that one plot uses.
D-1450 says the last table before a plot shows the data the plot uses, and Eve's answer 259.5a keeps the start
as built: when a plot is open, HOME's data choice starts on T3. Every table has T1, T2 and T3, and T3 always
exists (an empty tier equals the one before it): when the plot's `from:` names a named T3, the start is that
"T3: <ui_label>"; when it names a named T2 or a table, the start is a T3 equal to that place (PROPOSAL wording,
with the existing badges of `app/modules/view_badge.py`, `T3=T2` and `T3=T2=T1`, lines 15-17, which then name
the place by its `ui_label`). This corrects the earlier text of this section, which made the start the place `from:` names. Point 5f of
question 259 (a static setup shows T3 where it showed T2; D-1420) reads the same way: T3 is always there. Question 251 (a picked table that the open plot reads directly still
draws the plot) reads the same with `from:`: "reads directly" = the place its `from:` names.

### 9.2 Lineage list and map

Nodes labelled by `ui_label`, `why` as a second line or hover text; no tier columns (D-1432). The figure of
a plot is a circle attached to the place its `from:` names. The shown mark and the chosen places
(`rules_css_style_spec.md` 9g, 14) are unchanged. Several plot figures may hang on one named T3 (D-1466). The
node "steps for this plot" of an audit (answer 263) is shown as a place between the shared named T3 and its one
plot, labelled by its `ui_label` (DECIDED that it is shown; the drawing is PROPOSAL; `lineage_layout.py:15` places
columns by level, so the node needs a column or an offset of its own: S5).
The completion of the ids is shown as an edge between the tables that take part (their rows depend on each
other's ids, D-0613; A.1): the edge must be shown, the form (a dashed line, a note on the nodes) is PROPOSAL.

### 9.3 Audit places (D-1456)

Audit places stay `T1:`, `T2:`, `T3:` (`audit_place_view.py:156`), now with the named ids. A plot figure
`P:` is not a place for a step (a step never lives on a plot, D-1456). A trial "for this plot only" writes
into the place that the plot reads when one plot reads it, or into the audit-made place of 8.2 when several
read it and the user wants the others unchanged; when the user adds a step at a place that several plots read,
the screen lists those plots first, says that joins read the T1 and not this place, says when the place is
already deduplicated (P3), and, for a place that aggregates, what P1 needs (decided, D-1520 and D-1521). For a plot
that reads a shared named T3, the step goes into the node "steps for this plot" (answer 263, section 3.7); the
node is an audit place `PS:<id>` (PROVISIONAL), listed like a named place.

---

## 10. BLUEPRINT, TEST_LAB, GALLERY

- **BLUEPRINT** (`app/blueprint/`, `libs/utils/src/utils/recipe_factory.py`, `recipe_edit.py`,
  `recipe_branch.py`, `recipe_forms.py`, `recipe_spec.yaml`):
  - Tree per table: Tier 1, then each named T2, then each named T3; "Add T2", "Add T3" at the table.
  - The form of a named T2 has a `from` field fixed to its own table (answer 264; shown filled and not editable,
    PROPOSAL); the form of a named T3 has one, listing only the named
    T2s of the table (D-1470); "Add T3" is offered only on a table that has a named T2; every named place form has a required `ui_label` (D-1451) and asks for an id that is
    unique in the recipe's one name space (D-1463).
  - The plot form has a `from:` choice (every table, named T2 and named T3, shown by `ui_label`); no tier 3
    node under a plot. A plot form shows, for a shared named T3, the other plots that read it. BLUEPRINT never
    offers the node "steps for this plot" (it is made only by the audit, answer 263; F12 refuses it in the
    `build` profile).
  - The component pickers and forms follow the registry, so the plot-component rename (249.42) reaches them
    through the registry, not by an edit of the screen (the impact list's Blueprint row, `app/handlers/blueprint_handlers.py`
    and `_THEME_CHOICES`, is stale: neither exists on `dev`).
  - Branch offers (D-1145, D-1149, at the end of a tier): end of T1 -> new named T2, new join, new plot;
    end of a T2 -> new named T3, new plot; end of a T3 -> new plot. 257.1 (D-1450): the offer follows the
    rule "the next available tier": at the end of a T1 BLUEPRINT offers a named T2, never a named T3 (a named T3
    on a table with no named T2 is refused by the check, D-1470; the offer and the form follow it). When a table
    already has a named T2 the user is at the end of, the offer is a named T3 from that T2; when the user
    wants a second place that reads the T1, "new named T2" is offered again (several named T2s from one T1,
    D-1429). BLUEPRINT may also tell the user, before the plot is written, that a plot needs its own steps
    and that the next place is a named T2 or T3: information, not a choice made for the user. The graph rule
    (D-1469) is shown the same way, as information: before a step is added at a place, the screen lists the
    places and plots below it that the step will reach. The one-table
    "New join" offer of today (BP-ONE-TABLE-BRANCH, BLUEPRINT.md:894; `recipe_branch.py:124-157`,
    `screen.py:1152,1186`) is replaced by "New T2"; a one-table join stays valid in a recipe.
  - Factory: `minimal_plot(target, ...)` (`recipe_factory.py:121`) takes `from_`; new
    `minimal_named_place(kind, from_, steps, ui_label)` (`from_` is the table for a named T2, answer 264);
    `minimal_join(ingredients, ...)` (line 102) writes `from:`.
  - `recipe_spec.yaml`: plot `entry_keys` (line 116) loses `tier3`, gains `from`; `tiers: {plot: [tier3]}`
    (line 158) goes; tier2 and tier3 of a table become mappings of named places; the help lines (line 108,
    132) are rewritten. The generated agent instructions (`config/ui/agents/recipe_agent.generated.md`)
    follow from the spec; `recipe_agent.md` is edited by hand. The generated text states: a source table keeps
    `source:`, a named T2 writes `from: <its table>` (answer 264), a joined table writes `from: [A, B]` (D-1453,
    D-1454), and the plot components carry their prefixed names (249.42).
  - `check_service.py` and `problem_form.py`: the path of a problem in a named place maps to its form node.
  - Question 250 (New join form and the metadata) concerns the `from:` list of a join form.
- **TEST_LAB**: the Bootstrapper writes `joins: {}` and no plots (`rules_test_lab.md` 4a); only an
  `ingredients` stub, if any, becomes `from:`. `test_lab.dummy` is not affected.
- **GALLERY**: 34 bundles, each one table, no tier 2, no tier 3, one `target_dataset` each: the rewrite is
  `target_dataset` -> `from`, and the components get their prefixed names in the same rewrite (249.42). The
  picture keys change (the recipe text changes): pictures drawn again and
  compared (7.4); `refresh_gallery.py` rebuilds the index; `libs/viz_gallery` `example_recipe.py` reads
  `from`. `libs/viz_factory` reads `target_dataset` in `parameters.py`, `plot_config_resolver.py`,
  `viz_factory.py`: `from` must be read as an entry key, never handed to plotnine as a parameter.

---

## 11. Migration of the recipes

### 11.1 Plots that hold a tier 3 today (8 shipped; the scout's "8" is right, the old study's "7" was a miscount)

Read on `dev` (`git grep "tier3:"`): ST22 (`testing/recipes/1_test_data_ST22_dummy/plots/`) 5 files,
cgmlst_hamming 3. The proposed ids and labels of all 20 places are in `PLACE_NAMES.md` in this folder; slice S4 uses them as PROVISIONAL until Eve has fixed them. (The cgmlst T2 ids `isolates` and `pairs` below are the ones D-1522 names; `pairs` is also the id of a group of that recipe, which is a different name space.)

| Recipe | Plot id (file) | Reads today | Steps | Placeholder name of the new place (PROVISIONAL; named T2 or named T3; the data scientist agent proposes the real names and `ui_label`s later, D-1465, Eve fixes them) | the place's own `from:` (a named T2 writes `from: <its table>`, answer 264); the plot then writes `from: <the place id>` |
|---|---|---|---|---|---|
| 1_test_data_ST22_dummy | multi_resistance_by_country (`multi_resistance_by_country.yaml`) | ResFinder_with_metadata (T1 only) | 9 | step 2 (`polars_unique`) into the SHARED named T2 `samples_one_row` (D-1469, 5.5 ii); the other 8 steps into named T3 `multiresistant_per_country` | `samples_one_row` (which writes `from: ResFinder_with_metadata`) |
| 1_test_data_ST22_dummy | multi_resistance_by_source (`multi_resistance_by_source.yaml`) | ResFinder_with_metadata (T1 only) | 9 | step 2 into the same shared named T2 `samples_one_row`; the other 8 steps into named T3 `multiresistant_per_source` | `samples_one_row` |
| 1_test_data_ST22_dummy | plasmid_by_country (`plasmid_counts_by_country.yaml`) | PlasmidFinder_with_metadata (T1 only) | 6 | named T2 `plasmids_per_country` | `PlasmidFinder_with_metadata` (its own table, answer 264) |
| 1_test_data_ST22_dummy | amr_heatmap (`ResFinder_genes_heatmap.yaml`) | ResFinder (has a T2) | 1 (`polars_fill_null`) | named T3 `resfinder_hits_status_filled` | the named T2 of ResFinder |
| 1_test_data_ST22_dummy | virulence_bar (`VirulenceFinder_counts_bar.yaml`) | ST22_Anchor (has a T2) | 2 (`polars_group_by`, `polars_sort`) | named T3 `virulence_gene_counts` | the named T2 of ST22_Anchor |
| cgmlst_hamming | missing_alleles_categories | typing_qc (T2) | 3 | named T3 `isolates_per_missing_category` | `isolates` |
| cgmlst_hamming | pct_typed | typing_qc (T2) | 2 | named T3 `isolate_percent_typed` | `isolates` |
| cgmlst_hamming | hamming_scatter | pairs (T2) | 2 | named T3 `pairs_per_distance_and_missing` | `pairs` |

257.1 (D-1450) and 257.17 (D-1469), counts verified on `dev` a57f927d by a scratch count of the resolved recipes
(`tier2` present or absent on the read table, the tier-3 steps of each plot; `tmpAI/from_graph/count_places.py`
of the worktree, not in git): **the steps of the 8 shipped plots go into 2 named T2s and 7 named T3s** (9 places
for 8 plots, because the two multi-resistance plots share one named T2). Before D-1469 it was 3 named T2s and 5
named T3s.

| Recipe / set | Plots with their own steps today | Named T2 (table has only T1) | Named T3 (table has a T2) |
|---|---|---|---|
| `testing/recipes/1_test_data_ST22_dummy` | 5 | 2 (the shared multi-resistance T2, read by 2 named T3s; `plasmid_by_country`) | 4 (the 2 multi-resistance T3s on the shared T2; `amr_heatmap` on ResFinder, `virulence_bar` on ST22_Anchor) |
| `testing/recipes/cgmlst_hamming` | 3 | 0 | 3 (`missing_alleles_categories`, `pct_typed`, `hamming_scatter`) |
| Shipped recipes, total (the "8 tracked plots") | 8 | 2 | 7 |
| `app/tests/equality/recipes` (3 copies: `_dirty`, `_dirty_no_null_text`, `_emptied`) | 9 (3 each) | 6 (2 per copy: the shared multi-resistance T2 and the plasmid T2) | 6 (2 per copy: the two multi-resistance T3s) |
| Private recipe (git-excluded, counts only) | 9 | 9 (5 on one table, 4 on four other tables) | 0 |
| `testing/recipes/retest`, `app/tests/fixtures`, the 34 Gallery bundles | 0 with a tier 3 | 0 | 0 |

The retest, fixtures and Gallery plots hold no tier 3 today and write `from:` only. A plot that shares one named T3 with another plot (D-1466, D-1467) is not in the shipped recipes. Each table that has a T2 today gets
ONE named T2 with the same steps (ST22: ResFinder, QA_aggregated_no_key, MLST_with_metadata, ST22_Anchor,
QA_AMR_per_sample, QA_fanout_exhibit, QA_population_zscore; cgmlst: typing_qc, pairs; figshare:
figshare_triple_join; retest_tier2: Result). The ids of the places are in `PLACE_NAMES.md` (same folder) and supersede the placeholders here. The shared T2 that keeps one row per sample (`samples_one_row`) takes the first gene hit of each sample, so its gene columns are those of one hit; whether its label says so waits for Eve (OPEN). Earlier proposed id: the table id with `_prepared` (PROVISIONAL
placeholder; the names of the demo places come from the data scientist agent later, D-1465, and Eve fixes
them; a name says what the table contains and why it exists, and is measured against the stored-name budget,
7.6, before it is fixed).

**All named places after the migration** (the places from plot steps above, plus ONE named T2 for every table that
has a T2 today; counted from the same scratch run):

| Recipe / set | Named T2s | Named T3s | Joins |
|---|---|---|---|
| ST22 (`1_test_data_ST22_dummy`) | 9 (7 from today's T2s, the shared multi-resistance T2, the plasmid T2) | 4 | unchanged |
| cgmlst_hamming | 2 (the T2s of today's `typing_qc` and `pairs`, now in one merged join, D-1462, D-1464) | 3 | 2 become 1 |
| figshare_integration | 1 | 0 | unchanged |
| retest (`retest_tier2`) | 1 | 0 | unchanged |
| the other shipped recipes (`3_test_no_joins`, `stress_test_master`, the other retest recipes) | 0 | 0 | unchanged |
| **Shipped recipes, total** | **13** | **7** | |
| Equality copies (3) | 9 (1 per copy from ResFinder's T2, plus 2 per copy from plot steps) | 6 | unchanged |
| Private recipe (counts only) | 9 | 0 | the tool merges nothing without her yes (11.3) |
| Fixtures, Gallery (34) | 0 | 0 | unchanged |

Without the move of D-1469 the shipped total would have been 14 named T2s and 5 named T3s.

Also: 9 copies in `app/tests/equality/recipes` (3 files x 3 plots) migrated by the same tool; Eve's private
recipe (git-excluded, named here only): 9 plots, all 9 with a tier 3, on 5 tables; the tool writes a
rewritten copy for her under `tmpAI/` only, nothing in git.

Every other plot (60 plots: 26 in recipe files and the 34 Gallery plots; of the 77 plots in 47 recipe files counted by
the S0 mapping review, `tmpAI/reports/from_s0_mapping_review.md` of the main checkout): `target_dataset: X` -> `from: X`
(or `from: <the named T2 of X>` when X has a T2 today, section 3.5).

### 11.2 Repeats kept (D-1428: each with its reason)

Checked by comparing the steps of every pair of named T3s of one table (comments removed):

- **ST22 `multiresistant_per_country` / `multiresistant_per_source`:** 3 of today's 9 steps are identical in both
  plots: step 2 (`polars_unique`) and steps 6 and 7 (the two `polars_with_columns` of the Wilson interval).
  Step 2 moves into the shared named T2 (D-1469; the move keeps the values, section A). Steps 6 and 7 stay
  repeated in each named T3, with this reason: they compute on `group_n` and `group_k`, which the step before
  them make per country or per source, so they cannot stand above the steps that differ (no place of both
  readers holds their input). Listed here for her (D-1428).
- **Private recipe, two of its plots** (counts and action kinds only): all steps after the first are identical; the
  first step is a filter (`modif_filter`) with a different value in each, and it must come first (a later `step_top_n_other` does
  not commute with it). Kept repeated (a tree cannot join two branches back; the graph rule moves a step up only
  when the move keeps the values). A third plot of that table also starts with a filter but
  has no `step_top_n_other` step, so its steps differ from the other two from its second step on. Two further plots of the same
  table share no first step (checked). All five are named T2s from that one table, each from the same T1 (D-1429).
- Apart from ST22 step 2, no pair of plots has a shared step that can move up with the same values, so D-1428 and
  D-1469 move no other step in the shipped recipes.
- D-1467 (a shared step goes into one named T3 after the named T2, read by both plots) applies to no shipped
  recipe (no table that has a T2 today has two plots that share a step; the ST22 pair reads a table with only a
  T1, so its shared step goes into a named T2, case D), so it adds no repeat to list here. If a recipe
  later needs it and its plots also have further steps of their own, the repeat is listed here with its
  reason (the flag of 5.5 i).

### 11.3 Joins that repeat each other (DECIDED, D-1462, D-1464: merge where possible, not forced)

D-1462 (answer 257.12): two joins with repeated first steps are merged if possible, but a repeat can be
voluntary for another reason, so a merge is not forced. D-1464 (her addition): the merge is fine in the demo
apps. The migration tool lists each repeat it finds and merges only where nothing says the repeat is wanted
(reading of the relay, flagged in the ledger as not her words: tell her each case first).

- cgmlst_hamming `typing_qc` and `pairs`: same `from` list and IDENTICAL tier 1 -> one join
  (`pairs_with_information`, PROVISIONAL) with two named T2s. The tier 1 is then computed once. Values
  identical (proof 7.4). The export folder names change (`typing_qc/`, `pairs/` -> one folder). This is a demo
  app, so the merge is covered by D-1464.
- Private recipe: two pairs of joins with the same `from` list sharing 10 of their tier 1 steps (the last
  5 or 1 steps differ: a pivot to wide, a select to long). Merged, the 10 steps would be the tier 1 and the
  rest two named T2s. Whether this recipe counts as one of "our demo apps" (D-1464) is not said; the study does
  not assume it: the tool does not merge it, lists the cases, and tells her each case before changing it.
- ST22 `Quast_with_metadata` and `QA_population_zscore` share only the metadata join: kept apart (a QA
  canary, `demo_deliberate_oddities.md`).

### 11.4 The migration tool

`assets/scripts/migrate_from_keyword.py` (PROVISIONAL name, argparse, `--help`, writes nothing without
`--apply`, `--report` to a new file under `tmpAI/`; same pattern as `move_data_paths.py`): a text edit that
keeps comments, applies 11.1 and 11.3 from a reviewed mapping file, and refuses a recipe it cannot place. It
writes a named T2 with `from: <its table>` (answer 264), a named T3 with `from:`, a joined table with
`from: [A, B]`, and a plot with `from:`; it lists every repeat it finds (11.2, 11.3) and merges nothing the mapping
file does not name. The placeholder names come from the mapping file (D-1465). In the same run it renames the plot
components (11.5): one script, one rewrite, one retest.
Run once over `testing/recipes`, `assets/gallery_data`, `app/tests` recipes and fixtures,
`docs/appendix/data_analysis_recipe_structure.yaml`, `libs/utils/src/utils/recipe_spec.yaml` examples, the
templates and the generated test recipes.

### 11.5 The one migration: `from:` and the plot-component rename (answers 249.42, 249.44)

Eve's answer: the rename of the plot components (prefixes `plotnine_`, `modif_`, `step_`; D-0091, D-0210 to
D-0214, D-0218, D-0254; tasks V1-B-RENAME, VIZ-PARITY-30-1, VIZ-OWN-22-1, TYPED-VALUE-FORM-1 in `tasks.md`; impact
list `.claude/design/viz_rename_impact_2026-11-15.md`) is done in the SAME migration as `from:`: one migration
script, one rewrite of every recipe, one retest, one break for the user. The pictures stay identical (a test
proves it), and an old name is refused with "did you mean" (D-0091). The order below is a PROPOSAL inside that
answer.

| Step | What | Depends on | Tag |
|---|---|---|---|
| S0 (DONE) | golden values of the tables (S0) and the mapping file (corrected for answer 264, d3128480) | - | done |
| S0b (NEW) | picture baseline: decoded pixels of every shipped plot (testing/recipes, retest, equality copies, fixtures), of every Gallery example, and of the `yaml_example` of every registered component, drawn by the app's own path at the standard size; a mutation check (change one default, see the test fail) (7.4) | S0 | `[sonnet/medium]` |
| S1 (DONE) + S1 follow-up | the check of `from:`; follow-up: the named T2 `from:` required (F01, F05), F10, F12 (section 6) | - | `[sonnet/medium]` |
| SV (NEW, the registry rename) | `libs/viz_factory`: the prefixed names in the decorators and `wraps`; the field exact, modified or own and the test that prefix and field agree (D-0092); the table `OLD_COMPONENT_NAMES` generated from the registry and a test that it covers every old name; the `startswith("geom_")`-like sites (impact list section 6.3) replaced by one function for the shape of a name; the exact neighbours, the full parity of 30 (D-0212, VIZ-PARITY-30-1) and both spellings (D-0213); the removal of the shortcuts an exact component already does (D-0211, VIZ-OWN-22-1), only after Eve has seen the list (N6 point 1); the typed value form `{name, params}` (D-0277, TYPED-VALUE-FORM-1); the checker and the build refuse an old name with "did you mean" and the new name. The viz tests are adapted in the same slice; the shipped recipes are strict xfail until S4 rewrites them | S0b; parallel with S2 | `[sonnet/high]` |
| S2 | keys and stored names (section 12) | S1 follow-up | `[sonnet/high]` |
| S3 | ONE migration script: `from:` (11.4) AND the component rename AND the explicit arguments that keep a picture where a shortcut or a `modif_` with other defaults is replaced (D-0211, D-0254: written as `plotnine_` with its arguments) AND the typed values; trial on cgmlst_hamming and one equality copy, compared with S0 (tables) and S0b (pictures) | S1 follow-up, SV, S2 | `[sonnet/high]` |
| S4 | ONE rewrite of every recipe (shipped, equality copies, Gallery, templates, docs appendix, test recipes); every table equal to S0 and every picture equal to S0b, or the commit does not go in | S3 | `[sonnet/medium]` |
| S5 to S7 | HOME, export and audit, BLUEPRINT (section 12) | S4 (S5 to S7 may start on S2) | as section 12 |
| S8 | propagation, including the rename (`rules_viz_factory.md` section 1a, which still says "not built yet"; the component pages of `docs/`; the agent instructions; the impact list's stale Blueprint row) | S5 to S7 | `[sonnet/medium]` |
| S9 | ONE retest: fast, then the full headless suite and the whole browser list on `dev`, the pictures included | S8 | reviewer |

All slices go onto the integration branch `task/from-keyword` (S1 is there now); `dev` gets ONE merge, so the user
sees one break. A picture that changes is never accepted silently: a switch of a component to the plotnine
default is a separate, visible change that Eve decides, not part of this migration.

**Slices that change because of the rename:** S3 (the script does both), S4 (the rewrite and the picture
comparison), S8 (the rename's propagation), S9 (the pictures in the retest). New: S0b and SV. Not touched: S1,
S2 (the rename moves no table key, 7.3), S5 (HOME reads the components through the registry), S6, S7 (the
BLUEPRINT pickers follow the registry, section 10).

**What in the rename is NOT decided (N6 of section 0, for Eve):** D-0218 left the passing of arguments and nested
objects open; it was settled later by D-0273, D-0276, D-0277, D-0254 and D-0280 (plain data and registry objects,
the typed value `{name, params}`, as few `modif_` as possible). What remains: (1) the list of components kept as
`modif_` or `step_` before the shortcuts are removed (D-0211 keeps "only functional modifications that are
important"; the review list of VIZ-OWN-22-1 is not decided; CONFIRM whether D-1517, which accepts the impact list
with 46 `modif_`, keeps them or leaves the review to do); (2) `guide_label` (Q7 of the impact list);
(3) the parameters of a plot `step_` (D-0266 is about the Polars `step_` only); (4) the old-bundle line
(D-1459 one line, or the reason and two "Suggestion:" lines of IMPORT-OLD-BUNDLE-MESSAGE-1): CONFIRM. Named
summaries (Q9) and `stat_function` (D-0275, D-1501) stay deferred. The numbers of the impact list (191 components:
123 `plotnine_`, 46 `modif_`, 22 `step_`; about 3,284 lines, D-1517) predate D-0211 and D-0254: SV regenerates them with
`PYTHONPATH=. ./.venv/bin/python assets/scripts/viz_rename_table.py report --root .` before it starts.

---

## 12. Build plan (slices in order; tags per CLAUDE.md section 2)

**S1 is built** (on `task/from-keyword`, 92562361, bbd085ee) and S0 is done with its mapping file (84cf40ab,
d3128480, a3b78c99). Answers 263, 264, 265, 249.42 and 249.44 (2026-12-18, evening) are in the table below: an S1
follow-up (named T2 `from:` required, F10, F12), two new slices (S0b, the picture baseline; SV, the registry rename)
and one migration for `from:` and the rename (11.5). What is still OPEN touches only small, named parts, which wait
for her answer and are NOT built before it. Question 267 is DECIDED (D-1519 to D-1525, section 0); N4 to N7 wait for her answer: N4 (where the node of 263 is
written: S6 builds the node after it), N5, N6 (the rename points: SV removes no shortcut before she has seen the
list), N7. Question 250 is answered (D-1480, S7).

| Slice | What | Tests | Tag | Parallel |
|---|---|---|---|---|
| S0 | Record the golden values of every shipped recipe and the Gallery pixels; the mapping file of 11.1 | golden baseline committed; a test that loads the mapping. 257.1: the golden files (`baseline.json`, `from_s0_golden.json`, test `test_golden_s0.py`) are DONE (commits 9dcad841, 23bc44b4); the mapping file (old plot id to new place id and kind, named T2 or named T3, per 11.1, with the move of D-1469: the two ST22 multi-resistance plots map to their named T3s on the shared named T2) is still to write; it can be written beside S1 | `[sonnet/medium]` | beside S1 |
| S0b (NEW, 249.42) | Picture baseline of every shipped plot, equality copy, fixture, Gallery example and component `yaml_example` (7.4, 11.5) | a test that compares decoded pixels; a mutation check (change one default, see it fail) | `[sonnet/medium]` | after S0, before S3 |
| S1 (BUILT) + follow-up | `recipe_spec.yaml`, `recipe_check.py` (F01 to F09; F02 refusals of the old form; follow-up: named T2 `from:` required and checked, F10, F12), `recipe_graph.py` (nodes of 7.1), `recipe_tiers.py`, `recipe_structure.py` | check tests per code (each refusal and each accepted case; a test that fails when a code is disabled). D-1450, D-1469: no code for the placement rule or the graph rule (section 6); a test per case A to F of 5.2 that the check accepts a recipe written by the rule. D-1470: F05 refuses a named T3 whose `from:` is the table, and a named T3 on a table with no named T2, with the message that says to write the steps as a named T2 (a test for each, and a test that fails when the refusal is disabled); F05 accepts a named T3 from a named T2 of its table. D-1451: a named T2 or T3 without `ui_label` is refused (F07, an error). D-1452 and answer 264: a named T2 written without `from:` is refused (F01) and one whose `from:` names another table or place is refused (F05) (follow-up; as built in S1 it was accepted), a flat list of named places is the old form; D-1453: a source table without `from:` is accepted. D-1454: a joined table with `from: [A, B]` accepted, with `ingredients:` refused (F02), J16 and J17 read the first name of `from:`. D-1463: a test that two ids equal across a table, a joined table, a named T2 and a named T3 are refused (N02), and that a plot id equal to one of them is accepted. D-1466: a test that two plots on one named T3 are accepted | `[opus/high]` (follow-up `[sonnet/medium]`) | alone; the follow-up before S3 |
| SV (NEW, 249.42) | The registry rename of the plot components (11.5): prefixed names, prefix equals field, `OLD_COMPONENT_NAMES`, one function for the shape of a name, exact neighbours, parity 30, both spellings, shortcut removal after Eve's list (N6), typed value form, "did you mean" in the checker and the build | prefix equals field for every component; the old-to-new table covers every old name; an old name refused with the new name; a mutation check (let `startswith("geom_")` come back, see the guard test fail); viz tests adapted; shipped recipes strict xfail until S4 | `[sonnet/high]` | after S0b, with S2 |
| S2 | Keys and stored names: `table_keys.py` (7.3, version 7), `app/shared/build.py` (`tier2_parts`, `tier3_parts`, paths), `orchestrator.py`, `name_budget.py` (what it must learn: 7.6: the named ids in `__T2_<id>` and `__T3_<id>`, the new export members, a test at the exact limit of 120, the ST22 demo with 4 characters of room) | key tests; budget tests (7.6: the longest path with a named T2 and a named T3 id at the limit passes, one character more fails; an id 5 characters longer than the plot id it replaces fails on the ST22 demo; the check runs on every system). D-1450 (replaces "named T3 from T1 key equals the old plot T3 key"): a named T2 written from a plot's old tier-3 steps has the key `T1key.s2<same hashes>` (the old plot T3 key with `s3` read as `s2`, 7.5); a named T3 from a named T2 keeps `s3`; adding a named place does not change the T1 key; rename changes the file name only; an old stored table of label `s3` is not served for the new `s2` key (D-1472). D-1473 (the key follows the graph, 7.3): one key per named T2 and per named T3, each from its own steps and the key of what it reads; `table_definition_for_key` and the coarse material leave out `tier3` (and the named places' `ui_label`, `why`, `description`); tests that a change of a named T3 moves only its key, a change of a named T2 moves it and its named T3s and not a sibling named T2, a change of a source table's named T2 does not move a joined table that reads that table, and a change at a T1 moves the table, its places and the joins that read it; each test fails when the code is broken on purpose | `[sonnet/high]` | after S1 |
| S3 | Migration tool (11.4) and its tests; trial on cgmlst_hamming alone with the S0 comparison (D-1302 order) | values equal; a broken step fails the comparison. D-1462, D-1464: the tool lists repeats and merges only what the mapping names; a test that a repeat the mapping does not name stays two tables. Answer 264: the tool writes `from: <its table>` on every named T2. 249.42: the same script renames the plot components and writes the arguments that keep each picture (D-0211, D-0254), and the trial compares the pictures with S0b. D-1450: the tool applies rule 5.1 (the read table has a `tier2`: named T3; else named T2; no steps: no new place). D-1469: the tool applies the move of 5.5 ii only from the mapping file (never a reorder it finds by itself), and the S0 comparison of both plot tables is part of the run: a different sha256 reverts the move and lists the repeat with its reason (REQUIRED gate, 7.4); the tool keeps the order of `ingredients` in `from:` exactly (3.2). cgmlst_hamming has only named T3s, so the trial does not exercise a named T2 from a plot or the move of D-1469: a second trial on one ST22 equality copy (2 named T2s, one of them shared, and 2 named T3s) is added | `[sonnet/high]` | with S2 |
| S4 | Rewrite every shipped recipe, the equality copies, the Gallery (pictures, index), docs appendix, templates, test recipes (`from:` and the component rename together, 11.5); every picture compared with S0b; Eve reviews the demo recipes before the merge (D-0373, D-1426); the new place names come from the data scientist agent (D-1465) and are measured against the name budget (7.6) | golden comparison for all; Gallery pixels; figshare row order (D-1441). 257.1: the golden `reads.place` and `.table` of the plots of case A are regenerated with the reason "257.1: plot steps now a named T2" in the commit, every sha256 stays equal (7.5); D-1469: the golden `reads.place` of `plasmid_by_country` (shipped and 3 copies) becomes `"T2"`; the two multi-resistance plots keep `"T3 own"` with their named T3 as table. Counts to check after the rewrite (11.1): places from plot steps 2 named T2s and 7 named T3s in the shipped recipes, 6 and 6 in the equality copies; all named places 13 named T2s and 7 named T3s in the shipped recipes, 9 and 6 in the equality copies | `[sonnet/medium]` | after S2, S3 |
| S5 | HOME: data choice, lineage, audit places, `P:` figure node, the node `PS:` of 263 in the data choice and the lineage (9.1, 9.2), readers of 7.1 | headless tests of the readers; browser tests selected. D-1461: the data choice holds "T2: <ui_label>" as well as "T3: <ui_label>", the id on hover (9.1); a plot starts on T3 (259.5a), equal to its named T2 when its `from:` names one; audit places `T2:<named id>` for steps at a named T2 of a plot; D-1456: a step at a place that several plots read lists those plots before it is added (a test with two plots on one named T3) | `[sonnet/high]` | with S6, S7 |
| S6 | Export, report, audit copy (D-1456), relative paths (D-1460), session format 11, seed pin rename, refusal of old sessions and bundles (D-1459) | export names, audit copy invariant, refusal line, an old-format fixture refused. D-1458: `<table>/T2_<id>.tsv` per non-empty named T2 and `<table>/T3_<id>.tsv` per non-empty named T3 (no `_data`), no file for a place with no steps (test of the empty case), the README lists per plot the place it reads and its file (8.1); answer 265: every other export name loses `_data` in the same change (the list of 8.1), with the report links, the README and the tests. D-1456: the audit step is always written at a place; a test that the audit copy creates the empty place (named T2 or named T3 by what the plot read, id unique in the one name space, `ui_label` set), repoints the plot's `from:`, and that the audit recipe minus the made places equals the original; D-1469: an audit step for all readers of a place goes at the place, for only some readers at a place of those readers (8.2), with a test that a step "for this plot only" on a plot that is the only reader of its place goes into that place, and on a plot that shares its place goes into the empty place D-1456 makes; answer 263: on a plot that reads a SHARED named T3 the step goes into the node "steps for this plot" (section 3.7; written where N4 says, after her answer), a test that the node is made only for "this plot only" with no empty tier left, that it is exported as `<table>/PS_<id>.tsv`, and that the invariant (the audit recipe minus audit steps, made places and nodes, with the `from:` restored, equals the original) fails when the node is left in. D-1460: a test that no written path is absolute (the sha256 and the name are kept) | `[sonnet/high]` | with S5, S7 |
| S7 | BLUEPRINT: spec-driven forms, factory, branch offers, tree, map, check paths | BLUEPRINT headless tests; browser tests selected. D-1450: the offers of section 10 (named T2 at the end of a T1, named T3 at the end of a named T2); a test that no "new named T3" is offered at the end of a T1 and that "Add T3" is not offered on a table with no named T2 (D-1470). D-1451, answer 264, D-1463: the forms ask for `ui_label` (error when missing), the named T2 form shows its `from` fixed to its table (not editable, PROPOSAL), the id is refused when it clashes in the one name space; BLUEPRINT never offers the node of 263 | `[sonnet/high]` | with S5, S6 |
| S8 | Propagation (section 13): rules, design, ADR, docs, READMEs, UML, agent instructions, templates, tasks, ledger marks; `audit_old_words.py` gets `target_dataset`, `ingredients`, plot `tier3` | `audit_old_words.py --check`, `check_doc_links.py`, `audit_uml_model.py`. 257.1: the placement rule (5.1, 5.2) goes into the recipe rules and the agent instructions (`recipe_agent.md`) so that an author, and the Claude helper, writes a plot's own steps in the next available tier; the meaning of the tiers in `rules_data_engine.md` section 1 and the notes of D-1417/D-1418 say that a named T2 may serve one plot (5.3); the rules of section 3 (which place writes `from:`), the level rule (D-1470), the graph rule (D-1469) and the audit step rule (D-1456) go into the same files; the key rule of D-1473 goes into `docs/foundations/reproducibility_hash_schema.qmd` and the docstring of `table_keys.py`; the node of 263 is written in the rules as the one narrow exception to D-1426 and D-1428 (made only by the audit); the rename propagates (`rules_viz_factory.md` section 1a, the component pages of `docs/`, the agent instructions) | `[sonnet/medium]` (UML `[sonnet/high]`) | after S5 to S7 |
| S9 | ONE retest for `from:` and the rename: fast retest (changed files), then the full headless suite and the whole browser list on `dev` (D-1443, D-1011), the S0 tables and S0b pictures; `current_limits.md` re-evaluated (D-1442) | full runs | reviewer | last |

At most 3 workers at once (S5, S6, S7 in parallel; SV and S2 in parallel; S3 after both). Risks: the `T3:`-means-plot
readers (7.1) are many and spread (a missed one shows a wrong table, not an error: the S5 headless tests
must cover each reader); the audit copy invariant (S6); the stored-name length budget on Windows (S2); the
Gallery pixel comparison may differ by font rendering on another machine (compare on the machine that drew
the committed pictures, or decoded pixels with zero tolerance on the same plotnine version).

---

## 13. Propagation list and ledger lines to mark

### 13.1 Ledger lines to mark at build time ("reconsidered by D-1424", "narrowed", "refined"; the scribe marks them, the study marks nothing)

| Line | Today | After (if the recommendations are taken) |
|---|---|---|
| D-0539 | the tiers hold shared steps; only tier 3 holds nothing used by different results | reconsidered by D-1419 and D-1424; D-1466 keeps D-1419: a named T3 that two plots read holds steps used by two results |
| D-0063 | BLUEPRINT may author a plot's tier 3; steps shared by several plots belong in tier 1 or 2 | replaced: a plot holds no steps (D-1426); shared steps go to the lowest tier that serves all readers, a named T3 that several plots read when the table has a T2, a shared named T2 when it has only a T1 (D-1450, D-1466, D-1467, D-1469) |
| D-0343 | a plot with its own tier 3 is stored by its key; a plot without one reads its T2 and adds no file | replaced: a named place is stored by its key; a plot stores nothing and reads its `from:` |
| D-1269 | a `T3_data_<plot>.tsv` per plot | replaced by one file per non-empty named place, `<table>/T3_<id>.tsv` and `<table>/T2_<id>.tsv` (D-1430, D-1458); the T1 and T2 names lose `_data` too (answer 265) |
| D-0619 | the audited file names `T<n>_data_audited.tsv` (PROVISIONAL) | the `_data` goes (D-1516, answer 265: `T1_audited.tsv`, `T2_<id>_audited.tsv`, 8.1); D-1516 says the final form is not decided, the builder settles it with the tests |
| D-1426, D-1428 | a plot only draws; no T4 | refined by answer 263: the audit, and only the audit, may make the node "steps for this plot" between a shared named T3 and one plot |
| D-1455 | a named T2 writes no `from:` | replaced by answer 264 (a named T2 writes `from: <its table>`, required) |
| D-0218 | the plot-component prefixes; argument passing to follow | the argument passing was settled by D-0273, D-0276, D-0277, D-0254, D-0280; the rename is built with `from:` (249.42, 249.44) |
| D-1459 | an old session or bundle refused with one plain line | CONFIRM against the task IMPORT-OLD-BUNDLE-MESSAGE-1 (a reason and two "Suggestion:" lines; N6 point 4) |
| D-1409 | a recipe with no plots leaves `analysis_groups` out | kept; a recipe with named places and no plot is valid |
| D-1410 | a table with no plot has a T3; where its T3 steps are written was open | answered: in a named T3 of the table |
| D-0346 | a step "for one plot only" on the plot's tier 3 | kept in meaning, built through the place the plot reads, the audit-made place (D-1456), or, for a plot that reads a shared named T3, the node "steps for this plot" (answer 263) |
| D-0115 | the first ingredient is the base | kept, read from the first name of `from:` (D-1454) |
| D-0516 | tier 3 described the same way for a table and a plot, before the results | realised by named T3s |
| D-0373 | agents do not change the demo recipe | overridden for this change by D-1426; Eve reviews before the merge |
| D-1417, D-1418 | T2 is preparation shared by several readers, T3 the format one plot needs | 257.1: D-1450 puts the steps of one plot in the next available tier, so a named T2 may serve one plot (5.3); D-1470 makes the tiers successive levels of nodes. CONFIRM that the description of the two tiers is reworded (levels of the graph), not that she gave the first one up |
| D-1429 | several named T2s from T1; a named T3 from a named T2, or from T1 when there is no T2 | kept, except the named T3 from T1, which D-1470 replaces (the check refuses it; D-1470 says so in its relation column); its open point (advice or error) is answered by D-1451 (error) |
| D-1424 | every place writes `from:` | narrowed by D-1453 (a source table keeps `source:`); the narrowing of D-1455 is reversed by answer 264 |
| D-1427 | HOME's choice says "T3: <name>" | reconciled by D-1461 (tier plus `ui_label`, T2 too) and refined by D-1465 (who proposes the names) |
| D-1430 | every named T3 file is exported, named from its id | refined by D-1458 (non-empty places, `T2_` too, no `_data`) |
| D-1437 | relative data paths to be considered | narrowed by D-1460 (in the same change if possible) |
| D-1443 | old sessions removed; how the app treats one is OPEN | the second half closed by D-1459 (refuse with one plain line) |
| D-1428 | no T4; repeats minimised | refined by D-1462 (merge where possible, not forced); applied by D-1467 and D-1469 (the graph rule) |
| D-1450 | where steps go when a table has only some tiers | extended by D-1467 for a table that already has a named T2, and by D-1469 (a step for all descendants at the node, for some at those descendants) |
| D-1456 | an audit step always lives at a place, never on a plot | said in the words of the graph by D-1469 and D-1475 (8.2); for a plot that reads a shared named T3 the place is the node of answer 263 |
| D-1443 | old sessions removed | Eve deletes her own (D-1478) |
| D-1460 | relative data paths in the same change | the loss of the original folder path is accepted (D-1477) |
| D-1427, D-1461 | HOME's choice | confirmed by D-1471 |
| D-1450 (stored label) | the relay's "s3 to s2" was not in the line | confirmed by D-1472; the key rule of D-1473 (a key is the hash of a place and its parents) applies |
| D-1458, D-1468 | export files of named places | confirmed by D-1474 |

The scribe marks these lines when the build starts; a line that depends on an OPEN point (N4 to N7; question 267 is decided, D-1519 to D-1525)
is marked after her answer. The lines of answers 263 to 265, 249.42 and 249.44 are written by the scribe from
D-1514 to D-1518 (on `dev` since b51f0ddc); the study cites the question numbers in the text.

### 13.2 Files to update (found by `git grep` for `target_dataset`, `ingredients`, `tier3`, "Result data")

- Rules: `rules_data_engine.md`, `rules_app_structure.md`, `rules_data_analysis_recipe_structure.md`
  (sections 2, 8 plot spec), `rules_agent_role_bioscientist.md` (3-C, 3-D, 6), `rules_css_style_spec.md`
  (9g words "figure").
- Knowledge: `architecture_decisions.md` (a new ADR for named places and `from:`; ADR-024 and ADR-074
  points marked), `project_conventions.md`, `data_analysis_recipe_data_contract_rules.md`, `changelog.md`
  (breaking change), `app_features_traceability_matrix.md`, `blueprint_architect_ux_spec.md`,
  `dependency_index.md` (generated).
- Design: `recipe_format_spec.md` (1, 7.3, 7.5 to 7.7, 7.9, 11), `data_engine.md`,
  `export_specification.md`, `spaces/HOME.md`, `spaces/BLUEPRINT.md` (3, line 369, 894, 905),
  `plot_authoring_model.md`, `engine_boundary_map.md`, `ui_panel_map_current.md`, `home_audit_steps.md`,
  `home_audit_what_is_true_now.md`, `current_limits.md`, `session_register.md`.
- Docs: 25 `docs/*.qmd` files (list by `git grep -l target_dataset docs`), `docs/workflows/blueprint_architect.qmd:37`,
  `docs/appendix/data_analysis_recipe_structure.yaml`.
- READMEs: `README.md`, `libs/transformer/README.md`, `libs/viz_factory/README.md`.
- Agent instructions: `config/ui/agents/recipe_agent.md`, `recipe_agent.generated.md` (regenerated).
- UML: `docs/UML/app.mdj` (10 hits), then `audit_uml_model.py`.
- Tasks: `tasks.md` entries for each slice (S0b and SV are new; V1-B-RENAME, VIZ-PARITY-30-1, VIZ-OWN-22-1,
  TYPED-VALUE-FORM-1 and VIZ-RENAME-BUILD-ORDER are folded into SV and S3); `FOR_EVE/QUESTIONS.md` for the short list.
- The rename (249.42): `rules_viz_factory.md` section 1a ("not built yet"), `rules_data_analysis_recipe_structure.md`
  section 8 examples, `rules_agent_role_bioscientist.md` 3-C, the component pages and the authoring guide of
  `docs/`, `viz_rename_impact_2026-11-15.md` (the Blueprint row is stale), the agent instructions.

---

## 14. What this study did not do

- (Update for 263, 264, 265, 249.42 and 249.44, 2026-12-18 evening) Nothing was run in this round: the code was read
  (`libs/utils/src/utils/audit_copy.py`, `table_keys.py`, `app/modules/export_names.py`,
  `app/handlers/export_handlers.py`, `lineage_layout.py`, `recipe_graph.py`, and `recipe_check.py` and
  `recipe_spec.yaml` of `task/from-keyword`), with the reports of S0, S1 and the export names survey and the impact
  list. The cost of the node of 263 (3.7) and the order of the one migration (11.5) are reasoned from that reading.
  Two errors of the study were corrected: the path `app/modules/audit_copy.py` (it is
  `libs/utils/src/utils/audit_copy.py`) and the count "77 plots of 50 recipes" (the Gallery was counted twice).
  Questions 267 (a) to (e) are DECIDED (D-1519 to D-1525); N4 to N7 are OPEN; the study decides none of them.
- (Update for 257.17 to 257.21) Every point of question 257 is now decided; the study decides nothing of questions
  263, 264 and 265 (N1 to N3 of section 0; all three answered since, see the first item) and gave no proposal for 263. Every choice that is not her word (the
  code F10, the id and `ui_label` of an audit-made place, the details of relative paths, the reading of
  "non-empty", the shape of a repeat when plots also have own steps after a shared one, the placeholder names, the
  the line on the completion of the ids in 7.3) is marked PROPOSAL or
  PROVISIONAL. The reading of "its own named T2" in D-1469 is marked CONFIRM for Eve in one line (section A).
- What was run (scratch, under `tmpAI/from_graph/` of the worktree, not in git): a count of tables with tier-2
  steps and plots with tier-3 steps per resolved recipe; a comparison of step 1 and step 2 of the two
  multi-resistance plots in the shipped recipe and the three equality copies; 2000 random frames that compare the
  two step orders of 5.5 ii (no difference). Not run: the S0 sha256 comparison of the reorder (a build check),
  the key functions on a recipe with named places (they do not exist yet). The key statements of 7.3 are read in
  `table_keys.py` and reasoned, not run. The name-budget figures of 7.6 are the scout's report (reasoned; the pair
  that gives the 116 of the ST22 demo is not verified) and character counts of the placeholder names.
- (Second round) The data-science review (`tmpAI/panel/from_graph/scientist.md` of the main checkout) is written in;
  its runs are its own (1800 frames through the real actions; the key definition with a changed `tier2` and
  `tier3`). P1 is OPEN for Eve with options; P2 and P3 are pitfalls the screen and the README must state (form
  PROPOSAL); F11 and the order line of 3.2 are PROPOSAL; the sha256 gate of the move is REQUIRED.
- No code, recipe, golden file, rule or design file outside this folder was changed.
- The private recipe was read, in earlier rounds, for counts, whether its tables have a `tier2`, action kinds and
  whether two filter values differ; nothing of its content is in this file beyond its plot and table counts and
  the shape of two repeats (action kinds only).
- The ledger lines of 13.1 were read in their summary column; their marking is for the scribe at build time.
