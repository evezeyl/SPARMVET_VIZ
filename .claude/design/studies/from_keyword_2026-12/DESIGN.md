# Study: the `from:` keyword, named tiers and plots that only draw (2026-12-18)

Status: DESIGN STUDY for Eve. Nothing here is built. Nothing here changes a decision: every point that
reconsiders an earlier line is tagged CONFIRM, every point that is not decided is tagged OPEN.
Task: FROM-KEYWORD-FORMAT (design step). Author: a builder agent (Opus). Base: `dev` 50778632, ledger
lines read on `dev` 8cc74053.

Tags used in this file:

- **DECIDED (D-nnnn)**: a ledger line of Eve, DECIDED. The study only shows how to build it.
- **CONFIRM**: the design needs an earlier decision to change (named), or picks one reading of a decision
  that can be read two ways. Eve says yes or no.
- **OPEN**: no decision exists. Options, pros, cons, evidence and a recommendation are given.
- **PROVISIONAL**: a word, a name or a message text the study proposes; changed freely later.

This study replaces the earlier study `.claude/design/studies/t3_without_plot_2026-12/DESIGN.md`
(options E, F, B of question 248). That study's facts (the readers that take `T3:` to mean a plot, the
stored names, the one-table branch) are reused here and cited by file:line.

---

## 0. The short list for Eve (OPEN and CONFIRM questions only)

Each question has a recommendation; the detail is in the section named.

1. **Where steps go when a table has only some tiers (the fallback of 248.4)** (section 5).
   a. Your reading: the new steps go in the tier after the last tier the table has (T1 only: a new T2;
      T1 and T2: a new T3).
   b. The steps that prepare ONE plot always go in a named T3 (from T2, or from T1 when the table has no
      T2); a named T2 is only made when several readers share the steps.
   Recommended: b. It keeps the meaning of the tiers you gave on 2026-12-17 (T2 shared preparation,
   T3 the format one plot needs, D-1417, D-1418), it is the case D-1429 already allows ("T3 from T1 when
   no T2"), and the stored tables of today keep the same values AND the same kind of key.
2. **A named place without `ui_label`: an error or an advice?** (section 6, check F07).
   Recommended: an error, as for a group and a plot (D-0253): HOME shows the `ui_label` wherever a place
   is picked (D-1429) and the app invents no name.
3. **Where the named T2s and T3s are written in the YAML** (section 2).
   a. Inside their table, under `tier2:` and `tier3:` (one block per name).
   b. In two new top-level sections `derived_tables:` style (flat list, each with `from:`).
   Recommended: a. The table and everything made from it stay together, which is how the lineage reads.
4. **Does a source table write `from:`?** (section 3.1). D-1424 says "every place". A source table reads a
   file, and the recipe names no file (D-0967).
   a. No: its `source:` block is what it reads; the check does not ask for `from:` there.
   b. Yes: `from: file` (a fixed word).
   Recommended: a, because `from: file` carries no information. CONFIRM, because it reads D-1424 narrowly.
5. **A joined table: `from: [A, B]` instead of `ingredients:`?** (section 3.2).
   a. Yes: `from:` is a list, the first name is the table the others are joined onto.
   b. Keep `ingredients:` and add no `from:` to a joined table.
   Recommended: a (one word for "what this place reads" everywhere, as D-1424 asks). Your question 250
   (the New join form and the metadata) applies to the same form field.
6. **A named T2 must write `from: <its table>` even though it can only read its own table?** (section 3.3).
   Recommended: yes, required and checked: it is what D-1424 says and it makes the file readable alone.
7. **An audit step written at a plot** (section 9.3). Today a step "for one plot only" goes on the plot's
   own tier 3 (D-0346). A plot holds no data steps any more (D-1426).
   a. No audit place at a plot: the user writes the step at the T3 the plot reads (it then changes every
      plot that reads that T3).
   b. The audit copy adds its own named T3 for that plot, holding the audit steps, and points the plot's
      `from:` to it (in the audit recipe only).
   c. The audit recipe keeps steps on the plot.
   Recommended: b. It keeps D-0346 (a step for one plot only) and D-1426 (a plot only draws). Option a
   removes a capability; c breaks D-1426.
8. **The per-plot data file of the export** (section 8.1). D-1269 writes `T3_data_<plot>.tsv` for every
   plot. With named T3s the data of a plot is the file of the place it reads.
   a. One file per place (`<table>/T3_data_<name>.tsv`), and the README says which file each plot reads.
   b. Both: the place files and a copy per plot.
   Recommended: a (D-1430: "every named T3 file exported, named from the id"). CONFIRM: it replaces the
   per-plot file of D-1269.
9. **An old session or an old export bundle that the app still finds** (section 8.4). D-1443: old sessions
   are removed; how the app treats one it still finds is OPEN.
   a. Refuse it with one plain line ("saved by an older version of the app; it cannot be opened").
   b. Hide it silently. c. Delete it at start.
   Recommended: a (the line exists today for format 10, `session_register.py` `session_format_problem`).
   Your four sessions under USER_DIRECTORY are all format 10 and would be refused (section 8.4).
10. **Relative data paths in the same change?** (section 8.3; D-1437 says "consider").
    Recommended: yes, in the same change: the session format changes anyway, so one break instead of two.
11. **The name shown in HOME's data choice** (section 9.1). D-1427 says "T3: <name>"; D-1429 says the
    `ui_label` is shown wherever a place is picked. Recommended reading: "T3: <ui_label>", the id on hover.
    CONFIRM.
12. **Joins that today repeat each other** (section 11.3). cgmlst_hamming has two joins with the SAME
    tier 1 (`typing_qc`, `pairs`). Your private recipe has two pairs that share 10 of their tier 1 steps.
    a. Merge each pair into one joined table with two named T2s (one tier 1, computed once).
    b. Keep them separate (two tables, as today).
    Recommended: a for cgmlst_hamming (the tier 1 is identical, so no value changes); for your private
    recipe you decide (its two tables differ in their last 5 steps, which become the named T2s).
13. **The ids of named places: one name space per recipe?** (section 3.6). Recommended: yes, a named T2 or
    T3 id is unique among all table, join and named-place ids of the recipe, so `from: <id>` never needs a
    table prefix. (Plot ids stay their own name space, as today.)
14. **Names of the new places** (section 11): the migration proposes a name for every new named T2 and T3.
    D-1427 says the names are reviewed later: a list to read, not a choice to make now.

15. **May two plots read the same named T3?** (section 3.4). D-0539 says tier 3 holds nothing used by
    different results; D-1424 reconsiders D-0539.
    a. Yes: a named T3 is a table like any other; two plots that need the same prepared data read it.
    b. No: a named T3 serves one plot; shared steps must be a named T2.
    Recommended: a. It removes repeats without a T4, and the stored table is computed once. CONFIRM of
    D-0539 and D-0063.

Contradictions found with the records (also in the report):

- D-1424 and D-1443 first named "D-1445" for the fallback rule; there is no such line. Fixed by the
  coordinator on `dev` (8cc74053): the rule is OPEN in D-1443.
- D-0373 (agents do not change the demo recipe, Eve reviews it) against D-1426 (recipes, templates,
  Gallery and the demo are rewritten). D-1426 is later and explicit; the build plan rewrites the demo
  recipes with a tool and stops for Eve's review before the merge (section 12, slice S4).
- D-1302 asked for "a trial rewrite of one recipe that proves identical results, then decide". The build
  plan keeps this order: slice S4 starts with cgmlst_hamming alone and its golden values.

---

## 1. What is decided (the baseline)

| Line | What it says | What the design must do |
|---|---|---|
| D-1424 | Every place (table, named T2, named T3, plot) says what it reads with a required `from:`; `from:` replaces `target_dataset` and `reads`; each place has a readable name and an optional "why" line shown in the lineage | sections 2, 3, 9.2 |
| D-1425 | A plot always has `from:` | section 3.5 |
| D-1426 | A plot holds no data steps, only drawing; recipes, templates, Gallery and demo rewritten | sections 3.5, 11 |
| D-1427 | HOME's data choice says "T3: <name>"; names reviewed later | section 9.1 |
| D-1428 | No T4; a step needed by several readers moves to the lowest tier that serves them all; every kept repeat is listed with its reason | sections 5, 11.2 |
| D-1429 | Option B: several named T2s per table (each from T1), named T3s (from a T2, or from T1 when no T2); all named; HOME shows `ui_label` wherever a place is picked; missing `ui_label` advice or error is OPEN | sections 2, 6, 9 |
| D-1430 | Every named T3 file is exported, named from its id; the `ui_label` is in the readable text | section 8.1 |
| D-1432 | No tier columns on the map | section 9.2 |
| D-1437 | Relative data paths are CONSIDERED for the same change | section 8.3 (OPEN 10) |
| D-1441 | figshare row order re-checked after the rewrite | section 7.4 |
| D-1442 | `current_limits.md` re-evaluated after | section 12 |
| D-1443 | Propagate everywhere; fast retest then full suite and browser list; old sessions REMOVED; how an old session is treated is OPEN; the fallback rule is OPEN | sections 5, 8.4, 12, 13 |
| D-1417 to D-1420 | What the tiers are for (T1 per table, T2 shared preparation, T3 the format of one plot; a tier exists only when steps are written) | sections 5, 6 (empty tier) |
| D-0250 | A tier is a key with an optional `data_engine` and `steps` | section 2 |
| D-0344 | A join reads only source tables | section 3.2 (unchanged) |

Earlier lines that the decision reconsiders (D-1424 names them): D-0539, D-0063, D-0343, D-1269, D-1409
(D-1410 where it applies). Section 13 lists what each becomes.

---

## 2. The YAML shape (OPEN 3, recommendation: nested in the table)

### 2.1 The rule

- A table (an entry of `data_schemas`, `metadata_schema`, `additional_datasets_schemas` or `joins`) keeps
  its `tier1:` as today (`data_engine`, `steps`).
- `tier2:` and `tier3:` of a table become mappings of NAMED places. Each name is an id; each entry holds:

  | Key | Required | Meaning |
  |---|---|---|
  | `ui_label` | yes (OPEN 2: error or advice) | the readable name, shown wherever the place is picked |
  | `why` | no (D-1424) | one line: why this place exists; shown in the lineage |
  | `from` | yes (D-1424) | what it reads: for a named T2 its own table; for a named T3 a named T2 of the same table, or the table (= its T1) when the table has no named T2 |
  | `data_engine` | no | the engine of this tier; else the recipe's `data_engine` (D-0239) |
  | `steps` | yes, at least one (D-1419) | the ordered steps |

- A plot entry loses `target_dataset` and `tier3`, and gains `from:` (a table, a named T2 or a named T3).
- Included files (`rules_data_analysis_recipe_structure.md` section 2, `wrangling/`): today a tier file holds
  `steps` and is written `tier2: !include <file>` (e.g. ST22 `ResFinder_wrangling_tier2.yaml`). After: the
  file holds the WHOLE named entry (`ui_label`, `why`, `from`, `data_engine`, `steps`) and is written
  `tier2: {<name>: !include <file>}`, as a plot file holds the whole plot entry (D-0252). PROVISIONAL.
- `steps` and `data_engine` are reserved: they cannot be names of a named place. The old single-tier form
  (`tier2: {steps: [...]}`) is refused with the corrected text (check F02).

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

After (recommended shape; with OPEN 12 answered a, the two joins merged; names PROVISIONAL, section 11):

```yaml
joins:
  pairs_with_information:
    ui_label: Pairs with the additional information
    why: One row per pair of isolates, with what the additional file says about each isolate.
    from: [hamming, additional_information]          # OPEN 5: replaces ingredients; first = base
    tier1:
      steps:
        - {action: polars_join, right_ingredient: additional_information, 'on': [...], how: left, validate: m:1, maintain_order: left_right}
        - {action: polars_select, exprs: [...13 columns...]}
    tier2:
      isolate_typing:
        ui_label: Typing per isolate
        why: One row per isolate, for the quality plots.
        from: pairs_with_information
        steps: [... the five steps of today's typing_qc tier 2 ...]
      pair_distances:
        ui_label: Distances per pair
        why: One row per pair, for the distance plot.
        from: pairs_with_information
        steps: [... the three steps of today's pairs tier 2 ...]
    tier3:
      isolates_per_missing_category:
        ui_label: Isolates per category of missing alleles
        from: isolate_typing
        steps: [polars_with_columns, polars_group_by, polars_with_columns]
      isolate_percent_typed:
        ui_label: Percent of the scheme typed per isolate
        from: isolate_typing
        steps: [polars_with_columns, polars_with_columns]
      pairs_per_distance_and_missing:
        ui_label: Pairs per distance and missing alleles
        from: pair_distances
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

### 2.3 The alternative shape (OPEN 3, option b)

Two top-level sections (for example `tier2_tables:` and `tier3_tables:`), each entry with `from:`. Pro:
a named place is found by one path, like a table. Con: the table and what is made from it are written
apart; the base of the check graph (`recipe_graph.py:640-690`) groups by table today; BLUEPRINT's tree
groups by table (BLUEPRINT.md section 3). Not recommended.

---

## 3. What `from:` may name, per place

### 3.1 A source table (OPEN 4, recommendation a: no `from:`)

A table of `data_schemas`, `metadata_schema` or `additional_datasets_schemas` reads its file, and the
recipe names no file (D-0967; the file is in the example-data file `<recipe>.data.yaml` or the session).
`from:` would only say "a file". Recommended: no `from:` on a source table; the `source:` block is what it
reads. CONFIRM: D-1424 says "every place (a table, ...)"; the study reads "table" there as a joined table
and the derived places. If Eve wants it literal, the value is the fixed word `file` and the check refuses
anything else.

### 3.2 A joined table (OPEN 5, recommendation a: `from: [A, B, ...]`)

- `from:` is a list of source table ids; the first is the table the others are joined onto (today's first
  ingredient, D-0115). It replaces `ingredients: [{dataset_id: ...}]`.
- A join still reads only source tables (D-0344, unchanged): a name of a joined table, a named T2 or a
  named T3 in that list is refused (check F05). A join of a joined table stays not built (D-1302 form 3
  "continue from a joined table" is covered when no new join is needed: a named T2 of the joined table).
- J16 (the metadata joined onto a data table, left join) and J17 read the first name of `from:` instead of
  the first ingredient. Question 250 (the New join form tells that the metadata must be chosen) is about the
  same list: whatever Eve answers there applies to `from:`.
- A one-table join (today `QA_ST_with_NA`, `QA_L50_integer`, `stress_test_master` `Master_Collection`,
  `retest` `Result`, `All_samples`) stays valid as `from: [X]` with no join step. The migration does not
  change these (the QA ones are deliberate, `.claude/knowledge/demo_deliberate_oddities.md`).

### 3.3 A named T2 (OPEN 6, recommendation: required)

`from:` must be the id of the table it is written in (its T1). Any other value is refused (F05). D-1429:
"several named T2s, each from T1".

### 3.4 A named T3

`from:` is a named T2 of the same table, or the table itself (its T1) when the table has no named T2
(D-1429). Refused (F05): a named T2 or T3 of another table; the table when it has named T2s (CONFIRM-light:
D-1429 says "from T1 when no T2", the study reads it as a rule, not a preference); another named T3 (no T4,
D-1428).

Two plots may read the same named T3 under CONFIRM 15 a; under b the check refuses a second plot on a
named T3 (one more code, F10).

### 3.5 A plot (D-1425, D-1426)

`from:` names a table (its T1), a named T2 or a named T3 of any table of the recipe. A plot holds no
`tier3:` and no `steps:`; F06 refuses them and names the fix ("move these steps into a named T3 of
<table> and set `from:` to it").

A plot that reads a T1 or a T2 directly is allowed (today: `target_dataset` with no `tier3` reads the T2,
or the T1 when the table has no T2). CONFIRM: today a plot with no tier 3 reads its table's T2 when one
exists (`table_keys` T3 = T2key with no s3). After the change a plot says which one: the migration writes
`from: <the named T2>` where today's table had a T2, so no plot changes what it reads.

### 3.6 Ids (OPEN 13, recommendation: one name space)

A named T2 or T3 id follows the portable form of table ids (D-1286, `utils/portable_names.py`) and is
unique among every table, join, named T2 and named T3 id of the recipe (N02 extended). Plot ids stay a
separate name space (P07 unchanged). With one name space `from: <id>` is never ambiguous and the graph node
`T2:<id>` or `T3:<id>` is unique. A dot is not allowed in ids (`portable_names.py:3`), which is why the old
study's `T3:<table>.<name>` is dropped.

---

## 4. What a named place inherits (proposals, inside scope; OPEN only where named)

| Item | Rule proposed | Why |
|---|---|---|
| `input_fields` | none on a named place; its columns are what its steps make from what it reads | input_fields describe a file (D-0035); a T2 or T3 reads no file |
| `labels` (display names of columns) | inherited from the table it reads; the place may add its own `labels` for columns it makes; its own entry wins for that column | today a plot's tier 3 uses the table's labels (`recipe_format_spec.md` 7.6); a T3 that makes a new column needs a place to name it |
| completion marker (`<table>_not_in_original_data`, D-0586) | an ordinary column that flows through the steps; no block on a named place | the completion is done when the source table is read (`app/shared/build.py` `read_table`) |
| entity id | carried by the step walk as today (`utils/step_effects.py`); no key on a named place | unchanged |
| `data_engine` | own, else the recipe's (D-0239) | unchanged rule, per tier |
| palettes, theme, `plot_defaults` | plots only | they are drawing (D-1426) |
| `description` | own, optional | as for tables |
| `why` | own, optional, one line | D-1424 |
| key of a stored table | the key of what it reads plus its own steps and engine (section 7) | as today for T2 and T3 |

---

## 5. The fallback rule of 248.4 (OPEN 1)

The question: when steps that serve readers of a table must be written, which tier holds them?

**Option a (Eve's reading, M-eve-248.4-NOTES):** the tier after the last tier the table has. A table with
only T1: a new named T2. A table with T1 and T2: a new named T3.

Consequences, checked on the shipped recipes:

- Of the 8 shipped plots with a tier 3 today, 5 read a table WITH a T2 (cgmlst: 3; ST22 `amr_heatmap` on
  `ResFinder`, `virulence_bar` on `ST22_Anchor`): they become named T3s under both options. The other 3
  (ST22 `multi_resistance_by_country`, `multi_resistance_by_source` on `ResFinder_with_metadata`,
  `plasmid_by_country` on `PlasmidFinder_with_metadata`) read tables with only T1: under option a they
  become named T2s.
- HOME then shows "T2: ..." for data that prepares one plot; T3 would only exist on tables that already
  have a T2. D-1429's "T3 from T1 when no T2" would never be produced by the rule (only by hand).
- Stored keys: the table that was `T1key.s3<steps>` becomes `T1key.s2<steps>` (same steps, other label):
  same values, other key, one rebuild.

**Option b (recommended):** steps that prepare ONE plot are a named T3 (from the T2 when the table has
one, else from T1). Steps shared by SEVERAL readers move to the lowest tier that serves them all (D-1428):
a named T2 when they come first in each reader's steps, else they stay repeated and are listed (11.2).

- Keeps D-1417/D-1418 (T2 shared preparation, T3 the format of one plot) and uses D-1429 as written.
- Stored keys: a named T3 from T1 has the key `T1key.s3<steps>`, exactly today's key of the plot's tier 3
  table (T2key equals T1key when there is no T2, `table_keys.py`). Same value, same kind of key.

Both options give the same values. The choice is about what the tiers mean to a reader of HOME and of the
export. **Recommendation: b.**

---

## 6. The check (codes, messages; all wordings PROVISIONAL)

New codes in a new family `F` (for `from`), in the catalogue of `recipe_format_spec.md` section 11 and in
`libs/utils/src/utils/recipe_check.py`. Each message is one plain line that names the place.

| Code | Refuses | Message (PROVISIONAL) |
|---|---|---|
| F01 | a plot, a joined table, a named T2 or T3 without `from:` | "<place> does not say what it reads: add `from:` (a table, a named T2 or a named T3)." |
| F02 | the old forms: `target_dataset`, `reads`, `ingredients`, a single-tier `tier2: {steps: ...}` | "`target_dataset` is now `from:`: write `from: <value>`." / "`tier2` now holds named places: write `tier2: {<name>: {ui_label: ..., from: <table>, steps: [...]}}`." |
| F03 | `from:` names nothing in the recipe | "<place> reads `<name>`, which is not a table or a named place of this recipe." (with "did you mean", as ST02) |
| F04 | a cycle (not possible by the kind rules alone if F05 holds; kept as a guard of the graph) | "<a> reads <b>, which reads <a>." |
| F05 | a kind not allowed (section 3): a join from a non-source table; a named T2 from another table; a named T3 from another table's place, from the table when it has named T2s, or from a named T3 | "<place> is a named T3 of <table>: it reads a named T2 of <table>, or <table> when <table> has no named T2." |
| F06 | a plot with `tier3:` or `steps:` | "Plot <id> holds data steps: move them into a named T3 of <table> and set `from:` to it. A plot only draws." |
| F07 | a named place without `ui_label` | error or advice: OPEN 2 |
| F08 | an empty named place (`steps: []`) | "<place> has no steps: a tier exists only when steps are written (D-1419). Remove it, or add its steps." (CONFIRM-light: D-1419 read as a refusal) |
| F09 | a named place whose name is `steps` or `data_engine` | "`steps` is a reserved word and cannot name a place." |
| N02 (extended) | two ids equal after capitals and Unicode form among tables, joins and named places | as today |
| P03-like | the form of a named place id | as table ids (D-1286) |
| ST05 (extended) | a join step in a named T2 or T3 | as today for tier 2 |

Removed or changed codes: `T09`, `P04`, `P06`, `PS02` (where they read `target_dataset`) read `from:`; the
code that says "a plot's tier 3 holds ..." goes. A table nobody reads (a named place no plot and no other
place reads) is NOT refused: it is a valid place to look at and to export (D-1430). An advice (A-code) may
say "no plot reads <place>" (PROVISIONAL, not proposed as a refusal).

The gate (`app/shared/gate.py`), BLUEPRINT's Validate and the Gallery profile all call the same checker,
so the codes apply in all three (no separate rule per user space).

---

## 7. Stored names, cache keys, and proof that no value changes

### 7.1 Graph nodes

| Today (`recipe_graph.py:640-690`) | After |
|---|---|
| `DS:<source>` | unchanged |
| `T1:<table>` | unchanged |
| `T2:<table>` (one per table) | `T2:<named T2 id>` (parent `T1:<table>`) |
| `T3:<plot id>` (parent `T2:<target>`) | `T3:<named T3 id>` (parent `T2:<id>` or `T1:<table>`) |
| the plot is the `T3:` node | a figure node `P:<plot id>` (PROVISIONAL prefix), parent = the node of its `from:` |

`T3:` stops meaning "a plot". The readers that assume it does must change (from the old study, verified):
`app/modules/audit_place_view.py:156,201`, `lineage_data.py:51`, `opening_build.py:86-90`,
`orchestrator.py:800`, `tables_list.py`, `export_handlers.py:644,1305,2088,2286`, `home_theater.py:708,724`,
`audit_trial.py:346`, `plan_composer.py:355`, `step_bar.py:33`, `orchestrator_helpers.py:53`,
`key_drop.py:177,181`, `audit_copy.py:138`, `lineage_walk.py:597`, `lineage_layout.py:394`,
`recipe_graph.py:243,523-525,680-681`, `recipe_structure.py:64`, `app/blueprint/map_panel.py`,
`audit_stack.py`, `audit_shown.py`, `audit_run.py`, `audit_places.py`.

### 7.2 Stored file names (`app/shared/build.py:235-260`)

| Today | After (PROVISIONAL) |
|---|---|
| `<recipe>@<table>.parquet` (T1) | unchanged |
| `<recipe>@<table>__T2.parquet` | `<recipe>@<table>__T2_<named T2 id>.parquet` |
| `<recipe>@<target>__T3_<plot id>.parquet` | `<recipe>@<table>__T3_<named T3 id>.parquet` |
| (plots) | a plot stores no table |

`tier2_path_for` takes the name; `tier3_path_for` takes the named T3 id instead of the plot id. The name
budget of HOME (`app/modules/name_budget.py`) must count the new names (Windows path limits).

### 7.3 Cache keys (`libs/utils/src/utils/table_keys.py`)

- T1 key `E.rC.dC[.a1]`: `rC` comes from `table_definition_for_key` (line 195), which takes the table
  body without `tier2`. It must now also leave out the named `tier3` mapping, and leave out `ui_label`,
  `why` and `description` of named places; else every T1 key would change whenever a T2 or T3 is added.
- Named T2 key: `T1key.s2<steps>[.a2]`. Named T3 key: `<key of its from>.s3<steps>[.a3]`.
- The ids of named places are not in the keys; a rename changes the file name, not the key (the table is
  rebuilt once because its file is new, never served from another name).
- The renames of the migration (`ingredients` to `from`, a merged join with a new id, a new `why`) change
  `rC` of the joined tables. **Proposal (PROVISIONAL, inside scope):** raise `ENGINE_CACHE_VERSION` from
  "6" to "7" (`table_keys.py:79`), so every stored table is rebuilt once with the existing notice
  (`STORED_TABLES_REBUILT_NOTICE`). No normalising shim that maps the new form onto the old key.

### 7.4 Proof that no result changes (tests that can fail)

- **Before any change (slice S0):** record the golden values of every shipped recipe with
  `assets/scripts/golden_baseline.py` (rows, columns and types, sha256 of every T1, T2 and plot table;
  `app/tests/golden/baseline.json`, test `app/tests/test_golden_baseline.py`). Add one mapping file
  (old plot id -> new place id) for the migrated recipes.
- **After the rewrite:** a test compares, for every plot, the sha256 of today's plot table with the sha256
  of the place its `from:` names, and every T1 and named T2 with today's T1 and T2. Equal or the test
  fails. The equality harness `app/tests/equality/` runs the same on its three recipe copies.
- **Gallery pictures:** the 34 pictures are drawn again (`gallery_previews.py --changed`) and their decoded
  pixels compared with the committed ones (the picture key changes because the recipe text changes; the
  pixels must not).
- **figshare row order (D-1441):** a test of the row order of the figshare tables against the baseline
  (row by row, not only the sha of a sorted frame).
- **Can fail:** break one migrated step on purpose (drop one step) and see the comparison fail; restore.

---

## 8. Export, report, audit recipe, paths, old bundles and sessions

### 8.1 Export files (CONFIRM 8)

| Today (`export_specification.md`, `export_names.py`) | After (PROVISIONAL) |
|---|---|
| `<table>/T1_data.tsv`, `_audited` | unchanged |
| `<table>/T2_data.tsv`, `_audited` | `<table>/T2_data_<named T2 id>.tsv`, `_audited` |
| `T3_data_<plot>.tsv` for every plot (D-1269) | `<table>/T3_data_<named T3 id>.tsv`, `_audited`, for every named T3 (D-1430) |
| `<plot>.png/svg/pdf`, `_ERROR.txt` | unchanged |
| README | a table "plot -> the file of the place it reads", and per place: id, `ui_label`, `why` |

`export_names.TABLE_OF_PLOT_PREFIX` goes; a `place_file_name(kind, table, id)` replaces it. The file is
named from the id (portable on every system); the `ui_label` is in the README and the report (D-1430).

### 8.2 Report and audit recipe

- Report headings unchanged (a group is `##`, a plot `###`, from `ui_label`, D-0409). Under each plot one
  line "Data: <ui_label of the place> (`<file>`)". The steps of a named T3 are listed under that place, not
  under the plot.
- The audit recipe (`recipe_format_spec.md` 7.9) is written in the new form; `info.audit_of` unchanged.
  With OPEN 7 answered b, the audit copy adds, for a plot that carries audit steps "for this plot only", a
  named T3 made by the audit (id PROVISIONAL `<plot id>_audit`, `ui_label` "<plot ui_label> (audit)") from
  the place the plot read, and points that plot's `from:` to it. The invariant test of the audit copy
  (`app/modules/audit_copy.py` and its tests) is extended: the audit recipe minus the audit-made places and
  the repointed `from:` equals the original.

### 8.3 Relative data paths (OPEN 10)

Absolute machine paths written today:
`app/handlers/export_handlers.py:164` (`data_file_records`: `path`, `original_path`),
`export_handlers.py:279-286` (`data_source_paths`), `app/modules/session_data.py:168` (`path`),
`app/modules/session_register.py:154` (`original_path`). `copy_path` is already relative (D-1036).
Proposal: every path written in a bundle or a session is relative to the bundle or session folder; the
machine path of the user's original file is not written (the original name, its sha256 and the copy stay).
CONFIRM-light: dropping `original_path` removes the information "where the file was on my machine"; the
sha256 still proves which file it was.

### 8.4 Old sessions and bundles (OPEN 9)

- `SESSION_FORMAT_VERSION` 10 -> 11 (`session_register.py:40`). The session part of a bundle carries the
  same version, so an old bundle is refused by the same line. A bundle's recipe in the old form is also
  refused by the checker (F02), with the line of 8.4 first so the user sees one reason.
- The seed pin of Reshuffle (`t3_plot_overrides`, keyed by plot id, hashed in `audit_steps_hash`,
  `table_keys.py:112`) stays at the plot: a seed is drawing, and a plot only draws (D-1426). Proposed
  rename in format 11: `plot_overrides` (PROVISIONAL; 11 non-test files use the old name).
- Eve's sessions found by READING only (`USER_DIRECTORY/SPARMVET-VIZ_APP/sessions/`, nothing written):
  4 sessions, all format 10, all refused after the change: `s_20261207T111118_e0e894`
  (figshare_integration), `s_20261207T111346_19af24` (1_test_data_ST22_dummy, has audit steps),
  `s_20261207T112400_d3839a` (cgmlst_hamming, has audit steps), `s_20261217T181610_5b8178` (her private
  recipe). No BLUEPRINT sessions, no drafts, no exports or imports. The folder `tables/` holds 68 stored
  tables (17 of them `__T3_`); the cache version bump sweeps them at the next start.
  Her sessions are hers to delete (D-1443); no agent writes there.

---

## 9. HOME

### 9.1 Data choice (CONFIRM 11)

Today: Source, T1, T2, T3 ("the Result data", `home_theater.py:1980-2010`). After: Source, T1, one
"T2: <ui_label>" per named T2 of the table, one "T3: <ui_label>" per named T3 (id on hover). With a plot
open, only the places on its path. Question 251 (a picked table that the open plot reads directly still
draws the plot) reads the same with `from:`: "reads directly" = the place its `from:` names.

### 9.2 Lineage list and map

Nodes labelled by `ui_label`, `why` as a second line or hover text; no tier columns (D-1432). The figure of
a plot is a circle attached to the place its `from:` names. The shown mark and the chosen places
(`rules_css_style_spec.md` 9g, 14) are unchanged.

### 9.3 Audit places (OPEN 7)

Audit places stay `T1:`, `T2:`, `T3:` (`audit_place_view.py:156`), now with the named ids. A plot figure
`P:` is not a place for a step under option a; under option b the trial at a plot writes into the
audit-made T3 of 8.2 (the user sees "for this plot only", as today).

---

## 10. BLUEPRINT, TEST_LAB, GALLERY

- **BLUEPRINT** (`app/blueprint/`, `libs/utils/src/utils/recipe_factory.py`, `recipe_edit.py`,
  `recipe_branch.py`, `recipe_forms.py`, `recipe_spec.yaml`):
  - Tree per table: Tier 1, then each named T2, then each named T3; "Add T2", "Add T3" at the table.
  - The plot form has a `from:` choice (every table, named T2 and named T3, shown by `ui_label`); no tier 3
    node under a plot.
  - Branch offers (D-1145, D-1149, at the end of a tier): end of T1 -> new named T2, new named T3 (when no
    T2), new join, new plot; end of a T2 -> new named T3, new plot; end of a T3 -> new plot. The one-table
    "New join" offer of today (BP-ONE-TABLE-BRANCH, BLUEPRINT.md:894; `recipe_branch.py:124-157`,
    `screen.py:1152,1186`) is replaced by "New T2"; a one-table join stays valid in a recipe.
  - Factory: `minimal_plot(target, ...)` (`recipe_factory.py:121`) takes `from_`; new
    `minimal_named_place(kind, from_, steps, ui_label)`; `minimal_join(ingredients, ...)` (line 102)
    writes `from:`.
  - `recipe_spec.yaml`: plot `entry_keys` (line 116) loses `tier3`, gains `from`; `tiers: {plot: [tier3]}`
    (line 158) goes; tier2 and tier3 of a table become mappings of named places; the help lines (line 108,
    132) are rewritten. The generated agent instructions (`config/ui/agents/recipe_agent.generated.md`)
    follow from the spec; `recipe_agent.md` is edited by hand.
  - `check_service.py` and `problem_form.py`: the path of a problem in a named place maps to its form node.
  - Question 250 (New join form and the metadata) concerns the `from:` list of a join form.
- **TEST_LAB**: the Bootstrapper writes `joins: {}` and no plots (`rules_test_lab.md` 4a); only an
  `ingredients` stub, if any, becomes `from:`. `test_lab.dummy` is not affected.
- **GALLERY**: 34 bundles, each one table, no tier 2, no tier 3, one `target_dataset` each: the rewrite is
  `target_dataset` -> `from`. The picture keys change (the recipe text changes): pictures drawn again and
  compared (7.4); `refresh_gallery.py` rebuilds the index; `libs/viz_gallery` `example_recipe.py` reads
  `from`. `libs/viz_factory` reads `target_dataset` in `parameters.py`, `plot_config_resolver.py`,
  `viz_factory.py`: `from` must be read as an entry key, never handed to plotnine as a parameter.

---

## 11. Migration of the recipes

### 11.1 Plots that hold a tier 3 today (8 shipped; the scout's "8" is right, the old study's "7" was a miscount)

Read on `dev` (`git grep "tier3:"`): ST22 (`testing/recipes/1_test_data_ST22_dummy/plots/`) 5 files,
cgmlst_hamming 3.

| Recipe | Plot id (file) | Reads today | Steps | Proposed named T3 (PROVISIONAL) | from |
|---|---|---|---|---|---|
| 1_test_data_ST22_dummy | multi_resistance_by_country (`multi_resistance_by_country.yaml`) | ResFinder_with_metadata | 9 | `samples_multiresistant_per_country` | ResFinder_with_metadata (T1) |
| 1_test_data_ST22_dummy | multi_resistance_by_source (`multi_resistance_by_source.yaml`) | ResFinder_with_metadata | 9 | `samples_multiresistant_per_source` | ResFinder_with_metadata (T1) |
| 1_test_data_ST22_dummy | plasmid_by_country (`plasmid_counts_by_country.yaml`) | PlasmidFinder_with_metadata | 6 | `plasmids_per_country` | PlasmidFinder_with_metadata (T1) |
| 1_test_data_ST22_dummy | amr_heatmap (`ResFinder_genes_heatmap.yaml`) | ResFinder (has a T2) | 1 (`polars_fill_null`) | `resfinder_hits_status_filled` | the named T2 of ResFinder |
| 1_test_data_ST22_dummy | virulence_bar (`VirulenceFinder_counts_bar.yaml`) | ST22_Anchor (has a T2) | 2 (`polars_group_by`, `polars_sort`) | `virulence_gene_counts` | the named T2 of ST22_Anchor |
| cgmlst_hamming | missing_alleles_categories | typing_qc (T2) | 3 | `isolates_per_missing_category` | `isolate_typing` |
| cgmlst_hamming | pct_typed | typing_qc (T2) | 2 | `isolate_percent_typed` | `isolate_typing` |
| cgmlst_hamming | hamming_scatter | pairs (T2) | 2 | `pairs_per_distance_and_missing` | `pair_distances` |

(Under OPEN 1 option a, the first three would be named T2s instead.) Each table that has a T2 today gets
ONE named T2 with the same steps (ST22: ResFinder, QA_aggregated_no_key, MLST_with_metadata, ST22_Anchor,
QA_AMR_per_sample, QA_fanout_exhibit, QA_population_zscore; cgmlst: typing_qc, pairs; figshare:
figshare_triple_join; retest_tier2: Result). Proposed id: the table id with `_prepared` (PROVISIONAL; the
names are for Eve's review, D-1427).

Also: 9 copies in `app/tests/equality/recipes` (3 files x 3 plots) migrated by the same tool; Eve's private
recipe (git-excluded, named here only): 9 plots, all 9 with a tier 3, on 5 tables; the tool writes a
rewritten copy for her under `tmpAI/` only, nothing in git.

Every other plot (77 plots in 50 format-1 recipes; 34 Gallery plots): `target_dataset: X` -> `from: X`
(or `from: <the named T2 of X>` when X has a T2 today, section 3.5).

### 11.2 Repeats kept (D-1428: each with its reason)

Checked by comparing the steps of every pair of named T3s of one table (comments removed):

- **ST22 `samples_multiresistant_per_country` / `_per_source`:** 3 of 9 steps are identical (step 1
  `polars_unique`, steps 5, 6 `polars_with_columns`), but they are interleaved with steps that differ, and
  the first steps differ (the column filled). No common first steps: nothing can move to a shared T2
  without reordering steps, which could change the result. Kept repeated.
- **Private recipe, two message plots:** steps 1 to 8 identical, step 0 (a `modif_filter`) differs; the
  filter must come first (`step_top_n_other` after it does not commute with it). Kept repeated (a tree
  cannot join two branches back).
- No pair has a common first step, so D-1428 moves no step lower in the shipped recipes.

### 11.3 Joins that repeat each other (OPEN 12)

- cgmlst_hamming `typing_qc` and `pairs`: same `from` list and IDENTICAL tier 1 -> one join
  (`pairs_with_information`, PROVISIONAL) with two named T2s. The tier 1 is then computed once. Values
  identical (proof 7.4). The export folder names change (`typing_qc/`, `pairs/` -> one folder).
- Private recipe: two pairs of joins with the same `from` list sharing 10 of their tier 1 steps (the last
  5 or 1 steps differ: a pivot to wide, a select to long). Merged, the 10 steps are the tier 1 and the
  rest are two named T2s (her own example "wide / long"). She decides.
- ST22 `Quast_with_metadata` and `QA_population_zscore` share only the metadata join: kept apart (a QA
  canary, `demo_deliberate_oddities.md`).

### 11.4 The migration tool

`assets/scripts/migrate_from_keyword.py` (PROVISIONAL name, argparse, `--help`, writes nothing without
`--apply`, `--report` to a new file under `tmpAI/`; same pattern as `move_data_paths.py`): a text edit that
keeps comments, applies 11.1 and 11.3 from a reviewed mapping file, and refuses a recipe it cannot place.
Run once over `testing/recipes`, `assets/gallery_data`, `app/tests` recipes and fixtures,
`docs/appendix/data_analysis_recipe_structure.yaml`, `libs/utils/src/utils/recipe_spec.yaml` examples.

---

## 12. Build plan (slices in order; tags per CLAUDE.md section 2)

Before S1: Eve answers the short list (section 0). The answers change S1 to S4.

| Slice | What | Tests | Tag | Parallel |
|---|---|---|---|---|
| S0 | Record the golden values of every shipped recipe and the Gallery pixels; the mapping file of 11.1 | golden baseline committed; a test that loads the mapping | `[sonnet/medium]` | alone, first |
| S1 | `recipe_spec.yaml`, `recipe_check.py` (F01 to F09, F02 refusals of the old form), `recipe_graph.py` (nodes of 7.1), `recipe_tiers.py`, `recipe_structure.py` | check tests per code (each refusal and each accepted case; a test that fails when a code is disabled) | `[opus/high]` | alone |
| S2 | Keys and stored names: `table_keys.py` (7.3, version 7), `app/shared/build.py` (`tier2_parts`, `tier3_parts`, paths), `orchestrator.py`, `name_budget.py` | key tests: named T3 from T1 key equals the old plot T3 key; adding a named place does not change the T1 key; rename changes the file name only | `[sonnet/high]` | after S1 |
| S3 | Migration tool (11.4) and its tests; trial on cgmlst_hamming alone with the S0 comparison (D-1302 order) | values equal; a broken step fails the comparison | `[sonnet/high]` | with S2 |
| S4 | Rewrite every shipped recipe, the equality copies, the Gallery (pictures, index), docs appendix; Eve reviews the demo recipes before the merge (D-0373, D-1426) | golden comparison for all; Gallery pixels; figshare row order (D-1441) | `[sonnet/medium]` | after S2, S3 |
| S5 | HOME: data choice, lineage, audit places, `P:` figure node, readers of 7.1 | headless tests of the readers; browser tests selected | `[sonnet/high]` | with S6, S7 |
| S6 | Export, report, audit copy (OPEN 7 answer), relative paths (OPEN 10 answer), session format 11, seed pin rename, refusal of old sessions and bundles | export names, audit copy invariant, refusal line, an old-format fixture refused | `[sonnet/high]` | with S5, S7 |
| S7 | BLUEPRINT: spec-driven forms, factory, branch offers, tree, map, check paths | BLUEPRINT headless tests; browser tests selected | `[sonnet/high]` | with S5, S6 |
| S8 | Propagation (section 13): rules, design, ADR, docs, READMEs, UML, agent instructions, templates, tasks, ledger marks; `audit_old_words.py` gets `target_dataset`, `ingredients`, plot `tier3` | `audit_old_words.py --check`, `check_doc_links.py`, `audit_uml_model.py` | `[sonnet/medium]` (UML `[sonnet/high]`) | after S5 to S7 |
| S9 | Fast retest (changed files), then the full headless suite and the whole browser list on `dev` (D-1443, D-1011); `current_limits.md` re-evaluated (D-1442) | full runs | reviewer | last |

At most 3 workers at once (S5, S6, S7 in parallel; S2 and S3 in parallel). Risks: the `T3:`-means-plot
readers (7.1) are many and spread (a missed one shows a wrong table, not an error: the S5 headless tests
must cover each reader); the audit copy invariant (S6); the stored-name length budget on Windows (S2); the
Gallery pixel comparison may differ by font rendering on another machine (compare on the machine that drew
the committed pictures, or decoded pixels with zero tolerance on the same plotnine version).

---

## 13. Propagation list and ledger lines to mark

### 13.1 Ledger lines that become CONFIRM (to mark "reconsidered by D-1424", their design open)

| Line | Today | After (if the recommendations are taken) |
|---|---|---|
| D-0539 | the tiers hold shared steps; only tier 3 holds nothing used by different results | CONFIRM 15: a named T3 that two plots read holds steps used by two results |
| D-0063 | BLUEPRINT may author a plot's tier 3; steps shared by several plots belong in tier 1 or 2 | replaced: a plot holds no steps (D-1426); shared steps go to a named T2, or to a named T3 that several plots read (CONFIRM 15) |
| D-0343 | a plot with its own tier 3 is stored by its key; a plot without one reads its T2 and adds no file | replaced: a named place is stored by its key; a plot stores nothing and reads its `from:` |
| D-1269 | a `T3_data_<plot>.tsv` per plot | replaced by one file per named T3 (CONFIRM 8) |
| D-1409 | a recipe with no plots leaves `analysis_groups` out | kept; a recipe with named places and no plot is valid |
| D-1410 | a table with no plot has a T3; where its T3 steps are written was open | answered: in a named T3 of the table |
| D-0346 | a step "for one plot only" on the plot's tier 3 | kept in meaning, built through the audit-made T3 (OPEN 7 b) |
| D-0115 | the first ingredient is the base | kept, read from the first name of `from:` (OPEN 5) |
| D-0516 | tier 3 described the same way for a table and a plot, before the results | realised by named T3s |
| D-0373 | agents do not change the demo recipe | overridden for this change by D-1426; Eve reviews before the merge |

The scribe marks these lines after Eve's answers.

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
- Tasks: `tasks.md` entries for each slice; `FOR_EVE/QUESTIONS.md` for the short list.

---

## 14. What this study did not do

- No code, no recipe, no rule or design file outside this folder was changed.
- The private recipe was read for counts and action names only; nothing of its content is in this file
  beyond its plot count and the shape of two repeats.
- The ledger lines of 13.1 were read in their summary column; their marking is for the scribe after Eve's
  answers.
