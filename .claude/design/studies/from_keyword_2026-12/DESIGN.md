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
257.11 and 257.8 (D-1468). Still OPEN: 257.17, 257.18, 257.20, and three points found while correcting
(section 0, "New points"). Every choice of the study that is not her word is marked PROPOSAL.

This study replaces the earlier study `.claude/design/studies/t3_without_plot_2026-12/DESIGN.md`
(options E, F, B of question 248). That study's facts (the readers that take `T3:` to mean a plot, the
stored names, the one-table branch) are reused here and cited by file:line.

---

## 0. The short list for Eve (what is answered and what is still open)

Numbers 1 to 15 are the points of the study and are the same as the sub-questions 257.1 to 257.15 of
`FOR_EVE/QUESTIONS.md`; 16 to 21 are 257.16 to 257.21. DECIDED means a ledger line of Eve (the number is
given). Only the OPEN lines wait for her.

| # | Point | State | Ledger |
|---|---|---|---|
| 1 (257.1) | Where steps go when a table has only some tiers | DECIDED: option a with the sharing rule (section 5) | D-1450 |
| 2 (257.2) | A named place without `ui_label` | DECIDED: an error, as for a group and a plot (section 6, F07) | D-1451 |
| 3 (257.3) | Where named T2s and T3s are written | DECIDED: inside their table, under `tier2:` and `tier3:` (section 2) | D-1452 |
| 4 (257.4) | A source table writes `from:`? | DECIDED: no, it keeps `source:` (section 3.1) | D-1453 |
| 5 (257.5) | A joined table | DECIDED: `from: [A, B]` replaces `ingredients:`, the first name is the base (section 3.2) | D-1454 |
| 6 (257.6) | A named T2 writes `from:`? | DECIDED: no. `from:` only where a place could read something else: a joined table, a named T3, a plot (section 3.3) | D-1455 (and D-1457, an order: think before asking a question whose only answer is fixed) |
| 7 (257.7) | An audit step for one plot | DECIDED: option b with her rule: a step always lives at a place, never on a plot (sections 8.2, 9.3) | D-1456 |
| 8 (257.8) | The export file of a plot's data | DECIDED: one file per NON-EMPTY named place, `<table>/T3_<name>.tsv` and `<table>/T2_<name>.tsv`, the README says which place each plot reads (section 8.1) | D-1458 |
| 9 (257.9) | An old session or bundle | DECIDED: refuse with one plain line (section 8.4) | D-1459 |
| 10 (257.10) | Relative data paths | DECIDED: in the same change if possible (section 8.3) | D-1460 |
| 11 (257.11) | The name in HOME's data choice | DECIDED: tier plus `ui_label`, `T2: <ui_label>`, `T3: <ui_label>`, the id on hover (section 9.1) | D-1461 |
| 12 (257.12) | Joins that repeat each other | DECIDED: merge where possible, not forced; fine in the demo apps (section 11.3) | D-1462, D-1464 |
| 13 (257.13) | Name space of the ids | DECIDED: one name space per recipe for tables, joined tables, named T2s and named T3s; plot ids separate (section 3.6) | D-1463 |
| 14 (257.14) | Names of the new places | DECIDED: the data scientist agent (`panel-scientist`) proposes the names and `ui_label`s of the demo places, Eve fixes them afterwards (section 11) | D-1465 |
| 15 (257.15) | Two plots read one named T3 | DECIDED: no change, a named T3 may be read by several plots (section 3.4) | D-1466, D-1419 kept |
| 16 (257.16) | Shared step when the table already has a named T2 | DECIDED: one named T3 after the named T2, read by both plots, no repeat, no T4 (section 5.5 i). A flag of the relay stays PROPOSAL: if each plot also needs its own further steps, those are repeated and listed (section 5.5 i) | D-1467 |
| 17 (257.17) | The ST22 plots `multi_resistance_by_country` and `multi_resistance_by_source` | OPEN (section 5.5 ii) | - |
| 18 (257.18) | A named T3 that reads the T1 directly | OPEN (section 5.5 iv) | - |
| 19 (257.19) | `T2: <name>` in HOME's data choice | covered by 257.11, no question left (section 9.1) | D-1468, D-1461 |
| 20 (257.20) | The stored label changes from `s3` to `s2`, with one rebuild | OPEN, CONFIRM (section 7.5) | - |
| 21 (257.21) | A data file per named T2 in the export | covered by 257.8, no question left (section 8.1) | D-1468, D-1458 |

**Points that remain OPEN** (Eve decides; the study decides none of them): 17, 18, 20, and the New points.

**New points found while correcting the study (OPEN, not yet numbered in `FOR_EVE/QUESTIONS.md`):**

- **N1. An audit step "for this plot only" on a plot that reads a named T3** (section 8.2, 9.3). D-1456 says the
  audit creates the empty place before the plot, reading the place the plot read. A plot that reads a named T3
  has no tier after it (no T4, D-1428). Options: (a) the audit offers no private place there: the user adds the
  step at the named T3, which changes every plot that reads it, and the screen lists those plots (D-1456
  already says that); (b) a T4 made by the audit only (contradicts D-1428 and is not decided); (c) the audit
  inserts the private place BEFORE the named T3 when only that plot reads it (changes what is shown there,
  not recommended). PROPOSAL: (a). She decides.
- **N2. What the check does with a `from:` where none belongs** (a source table or a named T2 that writes one,
  section 6, F10). D-1453 and D-1455 say these places write none. PROPOSAL: refused with one plain line, so
  there is one way to write a recipe (no shim); the alternative is to accept a `from:` equal to the table
  itself. She decides.
- **N3. The other export names** (section 8.1): `T1_data.tsv`, `T1_data_audited.tsv`, `T2_data_audited.tsv`,
  the `_ERROR.txt` files of places. D-1458 does not say whether they are renamed the same way; the survey
  `tmpAI/reports/export_names_survey.md` lists the options (rename all, rename only the place files, keep
  all) and the audited names are PROVISIONAL since D-0619. A question first; until she answers, the study
  keeps today's names for everything D-1458 does not name.

Contradictions found with the records (also in the report):

- D-1424 and D-1443 first named "D-1445" for the fallback rule; there is no such line. Fixed by the
  coordinator on `dev` (8cc74053): the rule is closed by D-1450.
- D-1424 says "every place" writes `from:`; D-1453 (source table) and D-1455 (named T2) narrow it. The
  narrowing is stated in D-1453 and in the ledger line of D-1455, so there is no contradiction left.
- D-0373 (agents do not change the demo recipe, Eve reviews it) against D-1426 (recipes, templates,
  Gallery and the demo are rewritten). D-1426 is later and explicit; the build plan rewrites the demo
  recipes with a tool and stops for Eve's review before the merge (section 12, slice S4).
- D-1302 asked for "a trial rewrite of one recipe that proves identical results, then decide". The build
  plan keeps this order: slice S4 starts with cgmlst_hamming alone and its golden values.

---

## 1. What is decided (the baseline)

| Line | What it says | What the design must do |
|---|---|---|
| D-1424 | Every place says what it reads with a required `from:`; `from:` replaces `target_dataset` and `reads`; each place has a readable name and an optional "why" line shown in the lineage. NARROWED by D-1453 (a source table keeps `source:`) and D-1455 (a named T2 writes none) | sections 2, 3, 9.2 |
| D-1425 | A plot always has `from:` | section 3.5 |
| D-1426 | A plot holds no data steps, only drawing; recipes, templates, Gallery and demo rewritten | sections 3.5, 11 |
| D-1427 | HOME's data choice says "T3: <name>"; names reviewed later. RECONCILED by D-1461 (tier plus `ui_label`, T2 too) and D-1465 (the data scientist agent proposes the demo names) | section 9.1 |
| D-1428 | No T4; a step needed by several readers moves to the lowest tier that serves them all; every kept repeat is listed with its reason | sections 5, 11.2 |
| D-1429 | Option B: several named T2s per table (each from T1), named T3s (from a T2, or from T1 when no T2); all named; HOME shows `ui_label` wherever a place is picked; a missing `ui_label` is an error (D-1451) | sections 2, 6, 9 |
| D-1430 | Every named T3 file is exported, named from its id; the `ui_label` is in the readable text. REFINED by D-1458 (no `_data` in the name, non-empty places only, T2 too) | section 8.1 |
| D-1432 | No tier columns on the map | section 9.2 |
| D-1437 | Relative data paths are CONSIDERED for the same change. NARROWED by D-1460: in the same change if possible | section 8.3 |
| D-1441 | figshare row order re-checked after the rewrite | section 7.4 |
| D-1442 | `current_limits.md` re-evaluated after | section 12 |
| D-1443 | Propagate everywhere; fast retest then full suite and browser list; old sessions REMOVED; how an old session or bundle is treated: refused with one plain line (D-1459); the fallback rule is closed by D-1450 | sections 5, 8.4, 12, 13 |
| D-1450 (257.1) | Option a with the sharing rule: steps unique to one plot go in the tier empty before the plot (named T2 when the table has only T1, named T3 when it has a T2); shared steps go in the lowest tier that serves all, written once; the order is steps, more steps, plot (last, only draws); the last table before a plot shows the data the plot uses. It closes the OPEN point of D-1443 | sections 5, 7.5, 9.1, 10, 11, 12 |
| D-1451 to D-1458 | Named place without `ui_label` is an error; named places inside their table; a source table writes no `from:`; a joined table writes `from: [A, B]`; a named T2 writes no `from:`; the audit step rule; one export file per non-empty named place | sections 2, 3, 6, 8, 9 |
| D-1459, D-1460 | Old sessions and bundles refused with one plain line; relative data paths in the same change | sections 8.3, 8.4 |
| D-1461 to D-1468 | HOME's choice shows tier plus `ui_label`; merge of repeated steps where possible and not forced, fine in the demo apps; one name space per recipe; the data scientist agent proposes the demo names; a named T3 may be read by several plots (D-1419 kept); a shared step goes into one named T3 after the named T2; 257.19 and 257.21 are covered | sections 3, 5, 8, 9, 11 |
| D-1417 to D-1420 | What the tiers are for (T1 per table, T2 shared preparation, T3 the format of one plot; a tier exists only when steps are written) | sections 5, 6 (empty tier) |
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
  | `from` | named T3: yes. Named T2: NOT written (D-1455) | a named T3 reads a named T2 of the same table, or the table (= its T1) when the table has no named T2. A named T2 sits inside its table and can only read that table: it writes no `from:` |
  | `data_engine` | no | the engine of this tier; else the recipe's `data_engine` (D-0239) |
  | `steps` | yes, at least one (D-1419) | the ordered steps |

- A plot entry loses `target_dataset` and `tier3`, and gains `from:` (a table, a named T2 or a named T3).
- Included files (`rules_data_analysis_recipe_structure.md` section 2, `wrangling/`): today a tier file holds
  `steps` and is written `tier2: !include <file>` (e.g. ST22 `ResFinder_wrangling_tier2.yaml`). After: the
  file holds the WHOLE named entry (`ui_label`, `why`, `from` for a named T3 only, `data_engine`, `steps`) and is written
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

After (the decided shape; the two joins merged as D-1462 and D-1464 allow in a demo app; names PROVISIONAL and proposed later by the data scientist agent, D-1465, section 11):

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
      isolate_typing:
        ui_label: Typing per isolate
        why: One row per isolate, for the quality plots.
        # no from: a named T2 reads its own table (D-1455)
        steps: [... the five steps of today's typing_qc tier 2 ...]
      pair_distances:
        ui_label: Distances per pair
        why: One row per pair, for the distance plot.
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

### 2.3 The alternative shape (not taken, D-1452)

Two top-level sections (for example `tier2_tables:` and `tier3_tables:`), each entry with `from:`. Pro:
a named place is found by one path, like a table. Con: the table and what is made from it are written
apart; the base of the check graph (`recipe_graph.py:640-690`) groups by table today; BLUEPRINT's tree
groups by table (BLUEPRINT.md section 3). Not taken: Eve chose the nested form (D-1452).

---

## 3. What `from:` may name, per place

Summary of the decided forms (D-1424 narrowed by D-1453 and D-1455):

| Place | Writes | Reads |
|---|---|---|
| Source table (`data_schemas`, `metadata_schema`, `additional_datasets_schemas`) | `source:`, no `from:` (D-1453) | its file |
| Joined table (`joins`) | `from: [A, B, ...]` in place of `ingredients:` (D-1454) | source tables |
| Named T2 (inside its table, `tier2:`) | no `from:` (D-1455) | its table's T1, by being written inside it |
| Named T3 (inside its table, `tier3:`) | `from:` | a named T2 of the same table, or the table (T1) when the table has no named T2 |
| Plot | `from:` (D-1425) | a table, a named T2 or a named T3 |

### 3.1 A source table (DECIDED, D-1453: no `from:`)

A table of `data_schemas`, `metadata_schema` or `additional_datasets_schemas` reads its file, and the
recipe names no file (D-0967; the file is in the example-data file `<recipe>.data.yaml` or the session).
It keeps its `source:` block and writes no `from:`: `source:` marks where the lineage starts, `from:` always
names another place of the recipe. Eve first asked whether to harmonize; the only possible value would have
been the fixed word `file`, which carries no information. D-1424 ("every place") is narrowed here by her
answer 257.4. A `from:` written on a source table is refused (F10, PROPOSAL, point N2 of section 0).

### 3.2 A joined table (DECIDED, D-1454: `from: [A, B, ...]`)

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

### 3.3 A named T2 (DECIDED, D-1455: no `from:`)

A named T2 is written inside its table, under `tier2:`, and writes no `from:`: it can only read that table,
and a place does not read itself. Eve called the question "must it write `from:`" badly formed; the
recommendation of the study ("required") is NOT taken. `from:` is written only where a place could read
something else: a joined table, a named T3, a plot. D-1429 ("several named T2s, each from T1") is kept: each
named T2 reads the T1 of the table it sits in, which is implied by where it is written. Several named T2s of
one table are allowed. The file of a named T2 that is `!include`d holds `ui_label`, `why`, `data_engine`
and `steps`, and no `from`. Where a recipe writes a `from:` on a named T2 the check refuses it (F10, PROPOSAL,
N2 of section 0).

### 3.4 A named T3

`from:` is required (D-1424, kept for this kind). It names a named T2 of the same table, or the table itself
(its T1) when the table has no named T2 (D-1429). Refused (F05): a named T2 or T3 of another table; the
table when it has named T2s (CONFIRM-light: D-1429 says "from T1 when no T2", the study reads it as a rule,
not a preference); another named T3 (no T4, D-1428). D-1450 puts a plot's own steps in a named T2 when the
table has only a T1, so the rule itself never produces a named T3 that reads T1; the form stays allowed by
D-1429 (a hand-written recipe, a table with several plots that share steps, see 5.5 iv, OPEN 257.18) and F05
keeps accepting it.

**Two plots may read the same named T3 (DECIDED, D-1466, D-1419 kept; D-1467 uses it).** The check does not
refuse a second plot on a named T3 (the extra refusal that the earlier text kept for the answer "no" is not
built). The
screen lists the plots that read a shared place before an edit (D-1456, section 9.3).

### 3.5 A plot (D-1425, D-1426)

`from:` names a table (its T1), a named T2 or a named T3 of any table of the recipe. A plot holds no
`tier3:` and no `steps:`; F06 refuses them and names the fix ("move these steps into a named place of
<table> and set `from:` to it").

A plot that reads a T1 or a T2 directly is allowed (today: `target_dataset` with no `tier3` reads the T2,
or the T1 when the table has no T2). CONFIRM: today a plot with no tier 3 reads its table's T2 when one
exists (`table_keys` T3 = T2key with no s3). After the change a plot says which one: the migration writes
`from: <the named T2>` where today's table had a T2, so no plot changes what it reads.

### 3.6 Ids (DECIDED, D-1463: one name space per recipe)

A table, a joined table, a named T2 and a named T3 have unique ids in ONE name space per recipe, so `from: <id>`
is never ambiguous and needs no table prefix; plot ids stay in their own name space (P07 unchanged, D-0771).
A named place id follows the portable form of table ids (D-1286, `utils/portable_names.py`) and is unique
among every table, join, named T2 and named T3 id of the recipe (N02 extended: equal after capitals and
Unicode form). The graph node `T2:<id>` or `T3:<id>` is then unique. A dot is not allowed in ids
(`portable_names.py:3`), which is why the old study's `T3:<table>.<name>` is dropped. A consequence for the
names: because the id is also the stored and exported name, a named id of 5 or more characters more than the
plot id it replaces can break the stored-name budget of the ST22 demo (7.6).

---

## 4. What a named place inherits (proposals, inside scope; OPEN only where named)

| Item | Rule proposed | Why |
|---|---|---|
| `input_fields` | none on a named place; its columns are what its steps make from what it reads | input_fields describe a file (D-0035); a T2 or T3 reads no file |
| `from` | a named T3 and a plot write it; a named T2 and a source table do not (D-1453, D-1455) | section 3 |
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
| A. The table has only a T1 and a plot needs its own steps | a named T2 from the table | that named T2 | ST22 `multi_resistance_by_country` on `ResFinder_with_metadata` |
| B. The table has a T1 and a T2 and a plot needs its own steps | a named T3 from that T2 (a named T3 may be read by several plots, D-1419, D-1466) | that named T3 | cgmlst `hamming_scatter` on `pairs`; ST22 `amr_heatmap` on `ResFinder` |
| C. The plot needs no steps of its own | none | the table's T1, or its (named) T2, as `from:` says | 77 plots of 50 recipes and the 34 Gallery plots (section 11.1) |
| D. Several plots of a table with only a T1 share steps at the start of their steps | the shared steps in one named T2 from the table; the rest of each plot in its own named T3 from that shared T2 (the tier empty before the plot is now T3) | the named T3 | none shipped in this form; ST22 country/source is the nearest case (5.5 ii) |
| E. Several plots of a table that has a T2 share steps | DECIDED (D-1467, D-1466): the shared steps go into ONE named T3 after the existing named T2, and both plots read it: no repeat, no T4. If each plot also needs its own further steps after the shared step, no place is left: PROPOSAL (a flag of the relay, not her words): those steps are repeated and listed with their reason, unless she decides otherwise (5.5 i) | the shared named T3 | none shipped (cgmlst: the two plots of `typing_qc` share no step) |
| F. Several plots of a table with only a T1 need DIFFERENT steps | one named T2 per plot, each from the table (several named T2s from one T1 are allowed, D-1429) | the plot's own named T2 | ST22 country and source; the private recipe's five plots on one table |

A plot never has steps; "its own steps" in the table means the named place written for it (D-1426).

### 5.3 What this does to the meaning of the tiers (told plainly, not hidden)

On 2026-12-17 Eve described T2 as the preparation shared by several readers and T3 as the format one plot
needs (D-1417, D-1418). Under option a a named T2 can hold the steps of a single plot (cases A and F): the
tier says "the next place after what the table has", not "shared". The user who reads HOME sees
"T2: <ui_label>" for data that only one plot uses (D-1461). The `ui_label` and the optional `why` line (D-1424) are how the recipe
maker says that; the lineage shows `why`. This is the cost of option a, and it was in the study before the
answer (the earlier text recommended b for this reason). It does not change any value (7.5).

### 5.4 Consequences checked on the shipped recipes (verified by reading the recipes and the golden files)

- The 8 shipped plots that hold a tier 3 today: 3 read a table with only a T1 and become named T2s; 5 read
  a table that has a T2 and become named T3s (section 11.1 lists them one by one). The relay said "3 of the
  8 plots become named T2s": verified, it is right.
- Of the 9 plots in the three equality copies (`app/tests/equality/recipes`): all 9 become named T2s (the
  copies hold the three ST22 plots of case A and F three times).
- Of the 9 plots of the private recipe: all 9 read tables with only a T1 (no `tier2` in the recipe) and become
  named T2s; none a named T3 (counts only, nothing of its content is in this file).
- D-1429 allows "a named T3 from T1 when no T2"; the rule never produces it, so after the migration no
  shipped recipe holds one.

### 5.5 What D-1450 left open (i is answered by D-1467; ii, iv and v are OPEN; recommendations are PROPOSAL, Eve decides)

i. **Shared steps when the table already has a T2 (case E): ANSWERED 2026-12-18, D-1467 (257.16).** Two plots
   can read the same named T3 (D-1419, D-1466). The shared step goes into ONE named T3 after the existing named
   T2, read by both plots: no repeat, no T4. The three options of the question (repeat in each plot's named T3;
   add the steps at the end of the existing named T2; allow a T4) are closed: the repeat is not the default
   any more, the T2 is not changed (so no other reader of that T2 sees a change), and there is no T4. What
   the answer does not say, and is flagged by the relay as not her words: **if each plot also needs its own
   further steps after the shared step**, no place is left (the named T3 is the last tier). PROPOSAL: those
   steps are repeated, each in a copy of the shared named T3 for that plot, and the repeat is listed with its
   reason (D-1428); she may decide otherwise. No shipped recipe is affected (verified: no recipe holds this
   shape).
ii. **ST22 `multi_resistance_by_country` and `multi_resistance_by_source`** (OPEN, question 257.17; both on
   `ResFinder_with_metadata`, verified in the recipes): they are the same 9 steps except the column named in
   step 1 (`polars_fill_null` on `country` or `source`) and the three places that name it later; step 2 is
   the same step in both (`polars_unique` on `sample_id`, `keep: first`, `maintain_order: true`). The rule
   asks for shared steps to be regrouped and written once; step 2 is shared but stands AFTER the step that
   differs. Moving it before step 1 is a change of step order. By reasoning (not yet run): `polars_fill_null`
   on one column changes no value of `sample_id`, and `polars_unique` with `keep: first` and
   `maintain_order: true` picks the same rows whether the null of `country` is filled before or after, so the
   result would be the same; this is `reasoned`, not `verified`. If Eve accepts the move, the result is one
   shared named T2 (the unique step, from `ResFinder_with_metadata`) and two named T3s (each fill, group and
   count steps) instead of two named T2s: the proof is the golden values of S0 (the sha256 of both plot
   tables must stay equal, 7.5). If she does not accept it, they stay two named T2s and the repeat is listed.
   OPEN, CONFIRM: the move reorders steps, which she must say yes to; nobody does it silently.
iii. **A named T3 on a table with several named T2s: which one it reads.** The author writes `from:` (a named
   T3 always does, D-1424; a named T2 never does, D-1455); the
   check (F05) only requires a named T2 of the same table. The BLUEPRINT offer follows the place where the
   user is (an offer at the end of a named T2 reads that T2). No open choice beyond this, listed so that it
   is seen.
iv. **A named T3 that reads T1 directly** (D-1429 allows it; OPEN, question 257.18). PROPOSAL (a): F05 keeps accepting it; BLUEPRINT
   offers a named T2, not a named T3, at the end of a T1 (section 10), so the form is only written by hand.
   OPEN: Eve may prefer that the check refuses it.
v. **The stored label (s3 to s2) and the one rebuild** (7.5): OPEN, CONFIRM (question 257.20), see there.
vi. **The sharing rule's "lowest tier" and the tier of a table that is read by a plot AND by other places**
   (for example a T2 that a plot reads directly): no change to those; this study adds no other rule.

## 6. The check (codes, messages; all wordings PROVISIONAL)

New codes in a new family `F` (for `from`), in the catalogue of `recipe_format_spec.md` section 11 and in
`libs/utils/src/utils/recipe_check.py`. Each message is one plain line that names the place.

| Code | Refuses | Message (PROVISIONAL) |
|---|---|---|
| F01 | a plot, a joined table or a named T3 without `from:` (a source table and a named T2 write none, D-1453, D-1455) | "<place> does not say what it reads: add `from:` (a table, a named T2 or a named T3)." |
| F02 | the old forms: `target_dataset`, `reads`, `ingredients`, a single-tier `tier2: {steps: ...}` | "`target_dataset` is now `from:`: write `from: <value>`." / "`tier2` now holds named places: write `tier2: {<name>: {ui_label: ..., steps: [...]}}` (a named T3 also writes `from:`)." |
| F03 | `from:` (of a joined table, a named T3 or a plot) names nothing in the recipe | "<place> reads `<name>`, which is not a table or a named place of this recipe." (with "did you mean", as ST02) |
| F04 | a cycle (not possible by the kind rules alone if F05 holds; kept as a guard of the graph) | "<a> reads <b>, which reads <a>." |
| F05 | a kind not allowed (section 3): a join from a non-source table; a named T3 from another table's place, from the table when it has named T2s, or from a named T3 (a named T2 has no `from:`, so no kind rule for it) | "<place> is a named T3 of <table>: it reads a named T2 of <table>, or <table> when <table> has no named T2." |
| F06 | a plot with `tier3:` or `steps:` | "Plot <id> holds data steps: move them into a named T3 of <table> and set `from:` to it. A plot only draws." |
| F07 | a named T2 or T3 without `ui_label` (an ERROR, D-1451, as for a group and a plot) | "<place> has no `ui_label`: add the readable name that HOME shows where a place is picked." (PROVISIONAL) |
| F08 | an empty named place (`steps: []`) | "<place> has no steps: a tier exists only when steps are written (D-1419). Remove it, or add its steps." (CONFIRM-light: D-1419 read as a refusal) |
| F09 | a named place whose name is `steps` or `data_engine` | "`steps` is a reserved word and cannot name a place." |
| F10 (PROPOSAL, N2 of section 0) | a `from:` on a source table or on a named T2 | "<place> reads its own table: remove `from:` (a source table keeps `source:`, a named T2 sits inside the table it reads)." |
| N02 (extended, D-1463) | two ids equal after capitals and Unicode form among tables, joins, named T2s and named T3s (one name space per recipe); a plot id may equal one of them | as today |
| P03-like | the form of a named place id | as table ids (D-1286) |
| ST05 (extended) | a join step in a named T2 or T3 | as today for tier 2 |

Removed or changed codes: `T09`, `P04`, `P06`, `PS02` (where they read `target_dataset`) read `from:`; the
code that says "a plot's tier 3 holds ..." goes. A table nobody reads (a named place no plot and no other
place reads) is NOT refused: it is a valid place to look at and to export (D-1430). An advice (A-code) may
say "no plot reads <place>" (PROVISIONAL, not proposed as a refusal).

No code asks for a second reader or refuses a shared place: two plots may read one named T3 (D-1466).

257.1: no code checks the placement rule of D-1450 (the check cannot know that steps are "unique to one
plot"); it is an authoring rule, kept by the migration tool (11.4), by BLUEPRINT's offers (section 10) and
by the review of a recipe. A recipe that puts a plot's own steps in a named T3 that reads a T1 passes F05
(5.5 iv).

The gate (`app/shared/gate.py`), BLUEPRINT's Validate and the Gallery profile all call the same checker,
so the codes apply in all three (no separate rule per user space).

---

## 7. Stored names, cache keys, and proof that no value changes

### 7.1 Graph nodes

| Today (`recipe_graph.py:640-690`) | After |
|---|---|
| `DS:<source>` | unchanged |
| `T1:<table>` | unchanged |
| `T2:<table>` (one per table) | `T2:<named T2 id>` (parent `T1:<table>`, given by where it is written, not by a `from:`, D-1455) |
| `T3:<plot id>` (parent `T2:<target>`) | `T3:<named T3 id>` (parent `T2:<id>` or `T1:<table>`, from its `from:`; several plots may be children of one `T3:` node, D-1466) |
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
budget of HOME (`app/modules/name_budget.py`) must count the new names (Windows path limits); what it must
learn is in 7.6.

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

### 7.5 Stored keys, file names and the S0 golden values under option a (257.1)

**What changes for a plot that moves from its own T3 to a named T2** (the 3 ST22 plots of case A, 3 times in
the equality copies, 9 times in the private recipe; verified in `libs/utils/src/utils/table_keys.py:323-348`):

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
extra rebuild. CONFIRM (5.5 v): the relay says she accepted "s3 to s2" and the rebuild by choosing a; the
ledger line D-1450 does not record those two points, so the study states them as a consequence for her to
confirm (OPEN, question 257.20; nothing is built on it before her answer). A stored table of the old label is never served under the new one (a key compared by text; no shim
that maps one on the other).

For the 5 plots that become named T3s the key does not change in form: the named T3 reads a named T2 whose
key is today's T2 key, and `s3` stays `s3`; only the file name changes (`__T3_<plot id>` to
`__T3_<named T3 id>`).

### 7.6 What the name budget must learn (scout report `tmpAI/reports/name_budget_from_names.md` in the main checkout; PROPOSAL for the build, reasoned from the report)

Today (verified by the report): the stored name is `<recipe id>@<table id>.parquet`, the T2 `...__T2.parquet`,
the T3 `<recipe>@<target>__T3_<plot id>.parquet` (`build.py:232-260`); the path budget is 120 characters after
the user data folder (`path_length.py:27`, the shipped longest is 116, so 4 characters of room, comment
`path_length.py:25-26`, test `test_runtime_paths.py:126`); the byte limit of a name is 255
(`portable_names.py:31`); `name_problem` (`name_budget.py:102-131`) checks the export names, then the stored
names, then the path budget, on every system (D-1120), in NFC, bytes and UTF-16 (D-1286).

What the check must learn once the names come from the places and not from the plots:

1. **The ids of named T2s and named T3s in the stored names** (`__T2_<id>`, `__T3_<id>`). `longest_paths` and
   `plot_stored_names` (`name_budget.py:52-84`) know only plot ids and the T2 with no id (`name_budget.py:63-65`
   calls `tier2_path_for` without an id). A named T2 adds `_` plus its id to a name that is `__T2` today.
2. **The new export members**: `<table>/T2_<id>.tsv`, `<table>/T3_<id>.tsv`, their audited and error forms
   (the names of those are N3 of section 0, OPEN), and the `plots/` names; `export_problem`
   (`name_budget.py:87-99`) and `plot_member_names` (`export_names.py:76-80`) know only plot ids. A `T3_<id>.tsv`
   with no `_data` is 5 characters shorter than today's `T3_data_<plot>.tsv` for the same id; this is good for
   Windows (Eve noted it with 257.9).
3. **A test at the exact limit** (D-1348): a named id at the length that makes the longest path 120 passes, one
   character more fails, in `app/tests/test_name_budget.py` and `app/tests/test_runtime_paths.py`.
4. **The risk for the ST22 demo (reasoned, not run):** the demo has 4 characters of room. If a named place id is
   5 or more characters longer than the plot id it replaces, the longest path becomes 121 or more and the
   recipe is refused at the first write (and by the gate on every system). The names proposed for the demo
   (D-1465) must be measured against this before they are fixed. Counted from the ids in the table of 11.1:
   the placeholder names are longer than the plot ids they replace by 7, 2, 17 and 8 characters (ST22 rows
   1, 3, 4 and 5; the report does not say which pair of the demo gives the 116, so which of them matters is
   not verified): each must be measured, not assumed.
5. **The one name space (D-1463)** means the id of a named place can also collide, after capitals and Unicode
   form, with a table or join id; N02 covers it, and the stored name `<recipe>@<table>__T2_<id>` is built from
   both, so the budget is measured per (table, place) pair, not per id.
6. The Gallery and the other shipped recipes stay under the limits if a named id is at most as long as the
   plot id it replaces (reasoned by the report; Gallery longest stored name 59 characters, path 83; longest
   export member 37 characters).

**The golden values of S0 (`app/tests/golden/baseline.json` and `from_s0_golden.json`; the test is
`app/tests/test_golden_s0.py`, the script `assets/scripts/golden_baseline.py`).** Both files record, per plot,
`plots` (columns, rows, sha256), `reads` (columns, rows, sha256, plus `place` and `table`), `t1` and `t2`.

| Group of values | Must stay equal | May change (a decision of Eve, said in the commit) |
|---|---|---|
| `plots.<plot>`: columns, rows, sha256 of every plot, shipped, equality copies, retest, fixtures | all of them, byte for byte (the figures must not change) | nothing |
| `reads.<plot>`: columns, rows, sha256 | all of them (the plot reads the same rows) | nothing |
| `reads.<plot>.place` and `.table` | for plots that read T1 or T2 today: the same place; the table name only where a recipe renames or merges a table (cgmlst, D-1462, D-1464) | the 3 ST22 plots of the shipped recipe (`multi_resistance_by_country`, `multi_resistance_by_source`, `plasmid_by_country`) and the same 3 in each of the 3 equality copies: `place` `"T3 own"` becomes `"T2"` (a named T2) and `table` becomes the name of the named T2; the 5 plots of case B keep `"T3 own"` (read as "own named T3") with the named T3 as table |
| `t1.<table>` | all of them (T1 is untouched) | nothing |
| `t2.<table>` | the T2 of every table that has one today (ResFinder, QA tables, MLST, ST22_Anchor, figshare, retest, cgmlst) | new keys are added for the named T2s: 3 in the shipped ST22 recipe, 9 in the equality copies (3 per copy); a merged join (D-1462, D-1464) changes the key of cgmlst `typing_qc` and `pairs` |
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

| Today (`export_specification.md`, `export_names.py`) | After |
|---|---|
| `<table>/T1_data.tsv`, `_audited` | unchanged until N3 is answered (see below) |
| `<table>/T2_data.tsv`, `_audited` | `<table>/T2_<named T2 id>.tsv` for each non-empty named T2 (DECIDED); the audited form: N3 |
| `T3_data_<plot>.tsv` for every plot (D-1269) | `<table>/T3_<named T3 id>.tsv` for each non-empty named T3 (DECIDED); a plot that reads a named T2 has its data in that T2 file, so no plot has a file of its own; the audited form: N3 |
| `<plot>.png/svg/pdf`, `_ERROR.txt` | unchanged |
| `T1_data_ERROR.txt`, `T2_data_ERROR.txt`, `T3_data_<plot>_ERROR.txt` | N3 (OPEN): the error file of a place needs a name, and D-1458 does not give it |
| README | a table "plot -> the place it reads and its file", and per place: id, `ui_label`, `why` (DECIDED for the first part; the second is PROPOSAL, from D-1430 "the `ui_label` is readable in the bundle") |

"Non-empty" in a recipe: the check refuses a named place with no steps (F08), so the case arises for a place
the audit creates and leaves without steps; the rule is the same there: no steps, no file (PROPOSAL for the
exact reading of "non-empty").
A table whose tier 1 only is written has only its T1 file.

**N3, OPEN: the other export names.** D-1458 says (in the ledger) that it is not decided whether the other
names (`T1_data...`, `T<n>_data_audited.tsv`, the `_ERROR.txt` files) are renamed the same way; Eve asked for a
question first. The survey `tmpAI/reports/export_names_survey.md` (main checkout) shows who reads the names
(the import reads none of them, so old and new bundles still import; 24 test files and the report and README
templates use them) and three options: rename all the same way; rename only the place files (what D-1458
already does, two schemes in one export); keep all. The audited names are PROVISIONAL since D-0619, so they are
the natural place to decide with the T1 and T2 names. Until she answers, the study writes the place files as
in the table and leaves the rest as today. A Windows note from Eve (257.9): the shorter names also help against
long names (7.6).

`export_names.TABLE_OF_PLOT_PREFIX` goes; a `place_file_name(kind, table, id)` replaces it. The file is
named from the id (portable on every system); the `ui_label` is in the README and the report (D-1430).

### 8.2 Report and audit recipe

- Report headings unchanged (a group is `##`, a plot `###`, from `ui_label`, D-0409). Under each plot one
  line "Data: <ui_label of the place> (`<file>`)". The steps of a named T3 are listed under that place, not
  under the plot.
- The audit recipe (`recipe_format_spec.md` 7.9) is written in the new form; `info.audit_of` unchanged.
- **The audit step rule (DECIDED, D-1456, answer 257.7, option b with her rule).** An audit step always lives
  at a PLACE, never on a plot, and is added AFTER the steps the place already holds. To leave a shared place
  unchanged, the user adds the step in an EMPTY place; the audit CREATES that place when it does not exist, only
  to hold the steps. For a plot, that place is the tier that is empty before the plot, reading the place the
  plot read, and the plot's `from:` in the audit recipe points to it. A step added at a shared place changes
  every plot that reads it, and the screen lists those plots. Steps on a plot itself (for example aesthetic
  changes) are NOT built and not part of this.
- What this means in the file (PROPOSAL, from D-1456 and the id rule D-1463): the audit-made place is a named
  T2 (the plot read a T1: written inside the table, no `from:`) or a named T3 (the plot read a named T2: with
  `from:` the named T2). Its id is made by the audit, PROVISIONAL `<plot id>_audit`, unique in the one name
  space of the recipe (a clash is made unique, never silent: the audit says the id it used); its `ui_label` is
  "<plot ui_label> (audit)" (a place without `ui_label` is an error, D-1451); it is written only in the audit
  recipe. The invariant test of the audit copy (`app/modules/audit_copy.py` and its tests) is extended: the
  audit recipe minus the audit-made places and the repointed `from:` equals the original.
- **A step at a place that several plots read** is allowed (a named T3 may be shared, D-1466): the user adds it
  after the steps already there and sees the list of plots that will change before the step is added
  (D-1456; flag (a) of question 257).
- **N1, OPEN:** a plot that reads a named T3 has no empty tier after it (no T4, D-1428), so the audit cannot
  create the private place of D-1456 there. Options and the proposal are in section 0 (N1). The study builds
  nothing for this case until she decides.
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
CONFIRM-light: dropping `original_path` removes the information "where the file was on my machine"; the
sha256 still proves which file it was (flag (c) of question 257). "If possible": the one thing that may keep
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
- The seed pin of Reshuffle (`t3_plot_overrides`, keyed by plot id, hashed in `audit_steps_hash`,
  `table_keys.py:112`) stays at the plot: a seed is drawing, and a plot only draws (D-1426). Proposed
  rename in format 11: `plot_overrides` (PROVISIONAL; 11 non-test files use the old name).
- Eve's sessions found by READING only (`USER_DIRECTORY/SPARMVET-VIZ_APP/sessions/`, nothing written):
  4 sessions, all format 10, all refused after the change (one of them is of her private recipe: count only).
  No BLUEPRINT sessions, no drafts, no exports or imports. The folder `tables/` holds 68 stored
  tables (17 of them `__T3_`); the cache version bump sweeps them at the next start.
  Her sessions are hers to delete (D-1443); no agent writes there.

---

## 9. HOME

### 9.1 Data choice (DECIDED, D-1461; 257.19 is covered, D-1468)

Today: Source, T1, T2, T3 ("the Result data", `home_theater.py:1980-2010`). After: Source, T1, one
"T2: <ui_label>" per named T2 of the table, one "T3: <ui_label>" per named T3, with the id on hover (D-1461:
tier plus `ui_label`; named T2s included; D-1427 and D-1429 are reconciled this way). With a plot open, only the
places on its path. D-1450: under option a the entries "T2: <ui_label>" are not only shared preparation: a
named T2 can hold the data of one plot, so the choice can show "T2: <ui_label>" for data that one plot uses.
D-1450 says the last table before a plot shows the data the plot uses: when a plot is open, HOME's data choice
starts on the place its `from:` names. Question 251 (a picked table that the open plot reads directly still
draws the plot) reads the same with `from:`: "reads directly" = the place its `from:` names.

### 9.2 Lineage list and map

Nodes labelled by `ui_label`, `why` as a second line or hover text; no tier columns (D-1432). The figure of
a plot is a circle attached to the place its `from:` names. The shown mark and the chosen places
(`rules_css_style_spec.md` 9g, 14) are unchanged. Several plot figures may hang on one named T3 (D-1466).

### 9.3 Audit places (D-1456)

Audit places stay `T1:`, `T2:`, `T3:` (`audit_place_view.py:156`), now with the named ids. A plot figure
`P:` is not a place for a step (a step never lives on a plot, D-1456). A trial "for this plot only" writes
into the place that the plot reads when one plot reads it, or into the audit-made place of 8.2 when several
read it and the user wants the others unchanged; when the user adds a step at a place that several plots read,
the screen lists those plots first. For a plot that reads a named T3 see N1 (section 0, OPEN).

---

## 10. BLUEPRINT, TEST_LAB, GALLERY

- **BLUEPRINT** (`app/blueprint/`, `libs/utils/src/utils/recipe_factory.py`, `recipe_edit.py`,
  `recipe_branch.py`, `recipe_forms.py`, `recipe_spec.yaml`):
  - Tree per table: Tier 1, then each named T2, then each named T3; "Add T2", "Add T3" at the table.
  - The form of a named T2 has no `from` field (D-1455); the form of a named T3 has one (a named T2 of the
    table, or the table); every named place form has a required `ui_label` (D-1451) and asks for an id that is
    unique in the recipe's one name space (D-1463).
  - The plot form has a `from:` choice (every table, named T2 and named T3, shown by `ui_label`); no tier 3
    node under a plot. A plot form shows, for a shared named T3, the other plots that read it.
  - Branch offers (D-1145, D-1149, at the end of a tier): end of T1 -> new named T2, new join, new plot;
    end of a T2 -> new named T3, new plot; end of a T3 -> new plot. 257.1 (D-1450): the offer follows the
    rule "the next available tier": at the end of a T1 BLUEPRINT offers a named T2 (the "new named T3 when no
    T2" offer of the earlier text goes; a named T3 from a T1 is only written by hand, 5.5 iv). When a table
    already has a named T2 the user is at the end of, the offer is a named T3 from that T2; when the user
    wants a second place that reads the T1, "new named T2" is offered again (several named T2s from one T1,
    D-1429). BLUEPRINT may also tell the user, before the plot is written, that a plot needs its own steps
    and that the next place is a named T2 or T3: information, not a choice made for the user. The one-table
    "New join" offer of today (BP-ONE-TABLE-BRANCH, BLUEPRINT.md:894; `recipe_branch.py:124-157`,
    `screen.py:1152,1186`) is replaced by "New T2"; a one-table join stays valid in a recipe.
  - Factory: `minimal_plot(target, ...)` (`recipe_factory.py:121`) takes `from_`; new
    `minimal_named_place(kind, from_, steps, ui_label)` (`from_` is empty for a named T2, D-1455);
    `minimal_join(ingredients, ...)` (line 102) writes `from:`.
  - `recipe_spec.yaml`: plot `entry_keys` (line 116) loses `tier3`, gains `from`; `tiers: {plot: [tier3]}`
    (line 158) goes; tier2 and tier3 of a table become mappings of named places; the help lines (line 108,
    132) are rewritten. The generated agent instructions (`config/ui/agents/recipe_agent.generated.md`)
    follow from the spec; `recipe_agent.md` is edited by hand. The generated text states: a source table keeps
    `source:`, a named T2 writes no `from:`, a joined table writes `from: [A, B]` (D-1453 to D-1455).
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

| Recipe | Plot id (file) | Reads today | Steps | Placeholder name of the new place (PROVISIONAL; named T2 or named T3; the data scientist agent proposes the real names and `ui_label`s later, D-1465, Eve fixes them) | the place's own `from:` (a named T2 writes none, D-1455); the plot then writes `from: <the place id>` |
|---|---|---|---|---|---|
| 1_test_data_ST22_dummy | multi_resistance_by_country (`multi_resistance_by_country.yaml`) | ResFinder_with_metadata (T1 only) | 9 | named T2 `samples_multiresistant_per_country` | none (reads its table's T1) |
| 1_test_data_ST22_dummy | multi_resistance_by_source (`multi_resistance_by_source.yaml`) | ResFinder_with_metadata (T1 only) | 9 | named T2 `samples_multiresistant_per_source` (but see 5.5 ii, OPEN 257.17) | none (reads its table's T1) |
| 1_test_data_ST22_dummy | plasmid_by_country (`plasmid_counts_by_country.yaml`) | PlasmidFinder_with_metadata (T1 only) | 6 | named T2 `plasmids_per_country` | none (reads its table's T1) |
| 1_test_data_ST22_dummy | amr_heatmap (`ResFinder_genes_heatmap.yaml`) | ResFinder (has a T2) | 1 (`polars_fill_null`) | named T3 `resfinder_hits_status_filled` | the named T2 of ResFinder |
| 1_test_data_ST22_dummy | virulence_bar (`VirulenceFinder_counts_bar.yaml`) | ST22_Anchor (has a T2) | 2 (`polars_group_by`, `polars_sort`) | named T3 `virulence_gene_counts` | the named T2 of ST22_Anchor |
| cgmlst_hamming | missing_alleles_categories | typing_qc (T2) | 3 | named T3 `isolates_per_missing_category` | `isolate_typing` |
| cgmlst_hamming | pct_typed | typing_qc (T2) | 2 | named T3 `isolate_percent_typed` | `isolate_typing` |
| cgmlst_hamming | hamming_scatter | pairs (T2) | 2 | named T3 `pairs_per_distance_and_missing` | `pair_distances` |

257.1 (D-1450), counts verified by reading the recipes (`tier2` present or absent on the read table) and the
golden files: **of the 8 shipped plots 3 become named T2s and 5 become named T3s** (table below). If Eve
accepts the move of 5.5 ii, the two multi-resistance plots become named T3s of one shared named T2 instead:
2 named T2s and 7 named T3s (9 places instead of 8).

| Recipe / set | Plots with their own steps today | Named T2 (table has only T1) | Named T3 (table has a T2) |
|---|---|---|---|
| `testing/recipes/1_test_data_ST22_dummy` | 5 | 3 (`multi_resistance_by_country`, `multi_resistance_by_source`, `plasmid_by_country`) | 2 (`amr_heatmap` on ResFinder, `virulence_bar` on ST22_Anchor) |
| `testing/recipes/cgmlst_hamming` | 3 | 0 | 3 (`missing_alleles_categories`, `pct_typed`, `hamming_scatter`) |
| Shipped recipes, total (the "8 tracked plots") | 8 | 3 | 5 |
| `app/tests/equality/recipes` (3 copies: `_dirty`, `_dirty_no_null_text`, `_emptied`) | 9 (3 each) | 9 | 0 |
| Private recipe (git-excluded, counts only) | 9 | 9 (5 on one table, 4 on four other tables) | 0 |
| `testing/recipes/retest`, `app/tests/fixtures`, the 34 Gallery bundles | 0 with a tier 3 | 0 | 0 |

The retest, fixtures and Gallery plots hold no tier 3 today and write `from:` only. A plot that shares one named T3 with another plot (D-1466, D-1467) is not in the shipped recipes. Each table that has a T2 today gets
ONE named T2 with the same steps (ST22: ResFinder, QA_aggregated_no_key, MLST_with_metadata, ST22_Anchor,
QA_AMR_per_sample, QA_fanout_exhibit, QA_population_zscore; cgmlst: typing_qc, pairs; figshare:
figshare_triple_join; retest_tier2: Result). Proposed id: the table id with `_prepared` (PROVISIONAL
placeholder; the names of the demo places come from the data scientist agent later, D-1465, and Eve fixes
them; a name says what the table contains and why it exists, and is measured against the stored-name budget,
7.6, before it is fixed).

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
  without reordering steps. 257.1: D-1450 asks for shared steps to be regrouped; the one step that could move
  (`polars_unique`, step 2) needs a reorder, which is a change of recipe order that Eve must accept (5.5 ii,
  OPEN, CONFIRM). Until she decides, kept repeated and listed here.
- **Private recipe, two of its message plots** (counts and action kinds only): all steps after the first are identical; the
  first step is a filter (`modif_filter`) with a different value in each, and it must come first (a later `step_top_n_other` does
  not commute with it). Kept repeated (a tree cannot join two branches back). A third message plot also starts with a filter but
  has no `step_top_n_other` step, so its steps differ from the other two from its second step on. Two further plots of the same
  table share no first step (checked). All five are named T2s from that one table, each from the same T1 (D-1429).
- No pair has a common first step, so D-1428 moves no step lower in the shipped recipes.
- D-1467 (a shared step goes into one named T3 after the named T2, read by both plots) applies to no shipped
  recipe (no table has a T2 and two plots that share a step), so it adds no repeat to list here. If a recipe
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
writes a named T2 with no `from:`, a named T3 with `from:`, a joined table with `from: [A, B]`, and a plot with
`from:`; it lists every repeat it finds (11.2, 11.3) and merges nothing the mapping file does not name. The
placeholder names come from the mapping file (D-1465).
Run once over `testing/recipes`, `assets/gallery_data`, `app/tests` recipes and fixtures,
`docs/appendix/data_analysis_recipe_structure.yaml`, `libs/utils/src/utils/recipe_spec.yaml` examples.

---

## 12. Build plan (slices in order; tags per CLAUDE.md section 2)

Before S1: the points of section 0 that are still OPEN (257.17, 257.18, 257.20, N1, N2, N3) wait for Eve; S1 to
S3 can start on the DECIDED points (every other point of the list is DECIDED, D-1450 to D-1468) and take the
OPEN ones as the proposals named there, which a later answer may change in a small edit. The table below is
corrected for D-1451 to D-1468.

| Slice | What | Tests | Tag | Parallel |
|---|---|---|---|---|
| S0 | Record the golden values of every shipped recipe and the Gallery pixels; the mapping file of 11.1 | golden baseline committed; a test that loads the mapping. 257.1: the golden files (`baseline.json`, `from_s0_golden.json`, test `test_golden_s0.py`) are DONE (commits 9dcad841, 23bc44b4); the mapping file (old plot id to new place id and kind, named T2 or named T3, per 11.1) is still to write | `[sonnet/medium]` | alone, first |
| S1 | `recipe_spec.yaml`, `recipe_check.py` (F01 to F09, F10 if N2 is taken, F02 refusals of the old form), `recipe_graph.py` (nodes of 7.1), `recipe_tiers.py`, `recipe_structure.py` | check tests per code (each refusal and each accepted case; a test that fails when a code is disabled). D-1450: no code for the placement rule (section 6); F05 accepts a named T3 from a named T2 or from the table (5.5 iv, OPEN); a test per case A to F of 5.2 that the check accepts a recipe written by the rule. D-1451: a named T2 or T3 without `ui_label` is refused (F07, an error). D-1452, D-1455: a named T2 written without `from:` is accepted, a flat list of named places is the old form; D-1453: a source table without `from:` is accepted. D-1454: a joined table with `from: [A, B]` accepted, with `ingredients:` refused (F02), J16 and J17 read the first name of `from:`. D-1463: a test that two ids equal across a table, a joined table, a named T2 and a named T3 are refused (N02), and that a plot id equal to one of them is accepted. D-1466: a test that two plots on one named T3 are accepted | `[opus/high]` | alone |
| S2 | Keys and stored names: `table_keys.py` (7.3, version 7), `app/shared/build.py` (`tier2_parts`, `tier3_parts`, paths), `orchestrator.py`, `name_budget.py` (what it must learn: 7.6: the named ids in `__T2_<id>` and `__T3_<id>`, the new export members, a test at the exact limit of 120, the ST22 demo with 4 characters of room) | key tests; budget tests (7.6: the longest path with a named T2 and a named T3 id at the limit passes, one character more fails; an id 5 characters longer than the plot id it replaces fails on the ST22 demo; the check runs on every system). D-1450 (replaces "named T3 from T1 key equals the old plot T3 key"): a named T2 written from a plot's old tier-3 steps has the key `T1key.s2<same hashes>` (the old plot T3 key with `s3` read as `s2`, 7.5); a named T3 from a named T2 keeps `s3`; adding a named place does not change the T1 key; rename changes the file name only; an old stored table of label `s3` is not served for the new `s2` key | `[sonnet/high]` | after S1 |
| S3 | Migration tool (11.4) and its tests; trial on cgmlst_hamming alone with the S0 comparison (D-1302 order) | values equal; a broken step fails the comparison. D-1462, D-1464: the tool lists repeats and merges only what the mapping names; a test that a repeat the mapping does not name stays two tables. D-1455: the tool writes no `from:` on a named T2. D-1450: the tool applies rule 5.1 (the read table has a `tier2`: named T3; else named T2; no steps: no new place) and does NOT apply 5.5 ii by itself (a reorder waits for Eve). cgmlst_hamming has only named T3s, so the trial does not exercise a named T2 from a plot: a second trial on one ST22 equality copy (3 named T2s) is added | `[sonnet/high]` | with S2 |
| S4 | Rewrite every shipped recipe, the equality copies, the Gallery (pictures, index), docs appendix; Eve reviews the demo recipes before the merge (D-0373, D-1426); the new place names come from the data scientist agent (D-1465) and are measured against the name budget (7.6) | golden comparison for all; Gallery pixels; figshare row order (D-1441). 257.1: the golden `reads.place` and `.table` of the 3 + 9 plots of case A are regenerated with the reason "257.1: plot steps now a named T2" in the commit, every sha256 stays equal (7.5); counts to check after the rewrite: 3 named T2 and 5 named T3 in the shipped recipes, 9 named T2s in the equality copies | `[sonnet/medium]` | after S2, S3 |
| S5 | HOME: data choice, lineage, audit places, `P:` figure node, readers of 7.1 | headless tests of the readers; browser tests selected. D-1461: the data choice holds "T2: <ui_label>" as well as "T3: <ui_label>", the id on hover (9.1); a plot that reads a named T2 starts on it; audit places `T2:<named id>` for steps at a named T2 of a plot; D-1456: a step at a place that several plots read lists those plots before it is added (a test with two plots on one named T3) | `[sonnet/high]` | with S6, S7 |
| S6 | Export, report, audit copy (D-1456), relative paths (D-1460), session format 11, seed pin rename, refusal of old sessions and bundles (D-1459) | export names, audit copy invariant, refusal line, an old-format fixture refused. D-1458: `<table>/T2_<id>.tsv` per non-empty named T2 and `<table>/T3_<id>.tsv` per non-empty named T3 (no `_data`), no file for a place with no steps (test of the empty case), the README lists per plot the place it reads and its file (8.1); the names that D-1458 does not give (N3) stay as today until she answers. D-1456: the audit step is always written at a place; a test that the audit copy creates the empty place (named T2 or named T3 by what the plot read, id unique in the one name space, `ui_label` set), repoints the plot's `from:`, and that the audit recipe minus the made places equals the original; N1 (a plot that reads a named T3) is not built until she decides. D-1460: a test that no written path is absolute (the sha256 and the name are kept) | `[sonnet/high]` | with S5, S7 |
| S7 | BLUEPRINT: spec-driven forms, factory, branch offers, tree, map, check paths | BLUEPRINT headless tests; browser tests selected. D-1450: the offers of section 10 (named T2 at the end of a T1, named T3 at the end of a named T2); a test that no "new named T3" is offered at the end of a T1 (5.5 iv, only if Eve confirms 257.18 a). D-1451, D-1455, D-1463: the forms ask for `ui_label` (error when missing), the named T2 form has no `from` field, the id is refused when it clashes in the one name space | `[sonnet/high]` | with S5, S6 |
| S8 | Propagation (section 13): rules, design, ADR, docs, READMEs, UML, agent instructions, templates, tasks, ledger marks; `audit_old_words.py` gets `target_dataset`, `ingredients`, plot `tier3` | `audit_old_words.py --check`, `check_doc_links.py`, `audit_uml_model.py`. 257.1: the placement rule (5.1, 5.2) goes into the recipe rules and the agent instructions (`recipe_agent.md`) so that an author, and the Claude helper, writes a plot's own steps in the next available tier; the meaning of the tiers in `rules_data_engine.md` section 1 and the notes of D-1417/D-1418 say that a named T2 may serve one plot (5.3); the rules of section 3 (which place writes `from:`) and the audit step rule (D-1456) go into the same files | `[sonnet/medium]` (UML `[sonnet/high]`) | after S5 to S7 |
| S9 | Fast retest (changed files), then the full headless suite and the whole browser list on `dev` (D-1443, D-1011); `current_limits.md` re-evaluated (D-1442) | full runs | reviewer | last |

At most 3 workers at once (S5, S6, S7 in parallel; S2 and S3 in parallel). Risks: the `T3:`-means-plot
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
| D-0063 | BLUEPRINT may author a plot's tier 3; steps shared by several plots belong in tier 1 or 2 | replaced: a plot holds no steps (D-1426); shared steps go to the lowest tier that serves all readers, a named T3 that several plots read when the table has a T2 (D-1450, D-1466, D-1467) |
| D-0343 | a plot with its own tier 3 is stored by its key; a plot without one reads its T2 and adds no file | replaced: a named place is stored by its key; a plot stores nothing and reads its `from:` |
| D-1269 | a `T3_data_<plot>.tsv` per plot | replaced by one file per non-empty named place, `<table>/T3_<id>.tsv` and `<table>/T2_<id>.tsv` (D-1430, D-1458) |
| D-1409 | a recipe with no plots leaves `analysis_groups` out | kept; a recipe with named places and no plot is valid |
| D-1410 | a table with no plot has a T3; where its T3 steps are written was open | answered: in a named T3 of the table |
| D-0346 | a step "for one plot only" on the plot's tier 3 | kept in meaning, built through the place the plot reads or the audit-made place (D-1456); N1 open for a plot that reads a named T3 |
| D-0115 | the first ingredient is the base | kept, read from the first name of `from:` (D-1454) |
| D-0516 | tier 3 described the same way for a table and a plot, before the results | realised by named T3s |
| D-0373 | agents do not change the demo recipe | overridden for this change by D-1426; Eve reviews before the merge |
| D-1417, D-1418 | T2 is preparation shared by several readers, T3 the format one plot needs | 257.1: D-1450 puts the steps of one plot in the next available tier, so a named T2 may serve one plot (5.3); CONFIRM that the description of the two tiers is reworded, not that she gave the first one up |
| D-1429 | several named T2s from T1; a named T3 from a named T2, or from T1 when there is no T2 | kept; its open point (advice or error) is answered by D-1451 (error); D-1450 never produces the named T3 from T1 (5.5 iv, OPEN 257.18) |
| D-1424 | every place writes `from:` | narrowed by D-1453 (a source table keeps `source:`) and D-1455 (a named T2 writes none) |
| D-1427 | HOME's choice says "T3: <name>" | reconciled by D-1461 (tier plus `ui_label`, T2 too) and refined by D-1465 (who proposes the names) |
| D-1430 | every named T3 file is exported, named from its id | refined by D-1458 (non-empty places, `T2_` too, no `_data`) |
| D-1437 | relative data paths to be considered | narrowed by D-1460 (in the same change if possible) |
| D-1443 | old sessions removed; how the app treats one is OPEN | the second half closed by D-1459 (refuse with one plain line) |
| D-1428 | no T4; repeats minimised | refined by D-1462 (merge where possible, not forced) and applied by D-1467 |
| D-1450 | where steps go when a table has only some tiers | extended by D-1467 for a table that already has a named T2 |

The scribe marks these lines when the build starts; a line that depends on an OPEN point (257.17, 257.18,
257.20, N1 to N3) is marked after her answer.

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

- (Update for 257.2 to 257.16) The study decides nothing of 257.17, 257.18 and 257.20, nor of N1 to N3 (section
  0): they are listed OPEN with the options and a PROPOSAL where one is given. Every choice that is not her word
  (the code F10, the id and `ui_label` of an audit-made place, the details of relative paths, the reading of
  "non-empty", the shape of a repeat when plots also have own steps after a shared one, the placeholder names)
  is marked PROPOSAL or PROVISIONAL. The step-order move of 5.5 ii was reasoned, not run. The name-budget
  figures of 7.6 are the scout's report (reasoned; the pair that gives the 116 of the ST22 demo is not
  verified) and the character counts of the placeholder names (counted from the ids of 11.1); nothing was run.
- (257.1 update) No code, recipe, golden file or rule outside this folder was changed. The private recipe was
  read for table names, whether its tables have a `tier2`, and the action names and the filter value of its
  message plots; nothing else of it is in this file.
- No code, no recipe, no rule or design file outside this folder was changed.
- The private recipe was read for counts and action names only; nothing of its content is in this file
  beyond its plot count and the shape of two repeats.
- The ledger lines of 13.1 were read in their summary column; their marking is for the scribe at build time.
