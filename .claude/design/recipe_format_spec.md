# Recipe format specification (format version 1)

**What this is.** The one design document for what a data analysis recipe FILE is and holds: its keys and structure, its ids and file names, the example-data file next to a template, the recipe checks and their codes, the recipe writer, and templates as recipes. It was rewritten in place on 2026-12-12 (task CONSOL-RECIPE-FORMAT; ledger D-0605, D-1255 to D-1260: one source of truth per topic, history in git). The text before this rewrite is in git (the last commit before it is `c0d361c7`).
**Not here** (each has, or will have, its own document): how tiers are built, cached and keyed, the completion of the ids as a process and the opening of a recipe (data engine document, planned task CONSOL-DATA-ENGINE); the plot cascade and drawing (plot engine document, planned task CONSOL-PLOT-ENGINE); look-alikes and encodings (data matching document, planned task CONSOL-DATA-MATCHING); sessions (`.claude/design/session_register.md`); export and the audit recipe as written by the export (`.claude/design/export_specification.md`); how HOME and the Gallery behave on screen (`spaces/HOME.md`, `spaces/GALLERY.md`); what BLUEPRINT does with this format (`spaces/BLUEPRINT.md`).
**The code files that carry the same facts as data:** `libs/utils/src/utils/recipe_spec.yaml` (the keys of every element, what is required, the kind and help line of each key, the Gallery vocabulary, the table of renamed keys, the format number) and `libs/utils/src/utils/recipe_check.py` (the checks). The tables of keys below say what the keys mean and why; the exact lists are those files. A difference between this document and those files is a defect to report, not a choice for the reader.

**Tags.** **DECIDED**: a ledger line taken by Eve (`D-nnnn`, `.claude/knowledge/decision_ledger.md`); only such lines are rules here. **PROVISIONAL**: the words or the form are an agent's, not yet seen by Eve (the sources say so). **Built** and **not built** are written only where a source gives evidence (`file:line`, read on `dev` at `c0d361c7`, 2026-12-12); otherwise the text says "built state not checked". A line that replaces or refines another one is followed; the replaced line is not a rule.
**The old labels `DEC01` to `DEC58`.** The earlier draft numbered the decisions of the format `DEC01` to `DEC58`. Code comments, rule files and other documents still cite them, so the map to the ledger is kept here:

| DEC | Ledger line(s) |
|---|---|
| DEC01 to DEC12 | D-0033 |
| DEC13 to DEC26 | D-0034 |
| DEC27 to DEC30 | D-0035 (DEC27 replaced in part by D-0057; DEC30 replaced by D-0967, D-0968, D-1022, D-1225) |
| DEC31 to DEC42 | D-0036 (DEC41 changed by Eve on 2026-11-14, see 7.5.1; D-0037 "where Polars can do it, the Polars action and nothing else"; D-0038 `derive_categories`, an agent line, PROVISIONAL, a consequence of D-0037 and not a decision of its own; D-1261 records the change of DEC41; D-1274 settles `column` for `modif_filter`) |
| DEC43 to DEC49 | D-0039 (DEC45, the ADR, is this document and D-1259) |
| DEC50 | D-0250, D-0237 |
| DEC51 | D-0237, D-0251, D-0252 |
| DEC52 | D-0253 (then D-0409, D-0468) |
| DEC53 | D-0219, D-0237, D-0238, D-0239, D-0247 |
| DEC54 | D-0240 |
| DEC55 | D-0220, D-0241, D-0242, D-0256, D-0258 |
| DEC56 | D-0248 |
| DEC57 | D-0236, D-0255 |
| DEC58 | D-0409, D-0410, D-0468, D-0469, D-0482, D-0484 |

**Words.** *Recipe* = a data analysis recipe, a YAML file in format 1. *Template* = a recipe in a recipe folder that HOME lists; it is method only and names no data file (D-0967). *Schema* = one input table (`data_schemas`, `additional_datasets_schemas`, `metadata_schema`). *Collection* = a source table (a schema) or a joined table (a join): the two that hold tiers. *Place* = what `from:` can name: a table, a joined table, a named T2 or a named T3; all have ids in one name space per recipe (D-1463). *Tier 1/2/3* = the levels of the steps of a table: tier 1 is the table's own steps; tier 2 and tier 3 hold named places (a named T2, a named T3), each with its id, written inside its table (D-1452). A plot holds no steps: it reads one place with `from:` and only draws (D-1425, D-1426). *Entity* = what one row of the main tables is about (for example a sample). *Example-data file* = `<template id>.data.yaml`, the list of data files a template can be tried on (section 17). *Audit recipe* = the copy of a recipe that holds audit steps (3 and 7.9).
**Rule of the format** (Eve, 2026-11-13, D-0033): the recipe describes the science; it must be correctly designed and correctly applied; what the recipe specifies must be done; libraries that depend on it must be science compliant.

## 1. How it works, on one page

- **One format, one checker, one place for the rules** (D-0033). Every recipe (pipelines, templates, retest scenarios, transformer test recipes, Gallery examples, recipes written by the app) is a YAML file in format version 1, checked by the same function, `check_recipe` in `libs/utils` (built: `recipe_check.py`). HOME's gate, BLUEPRINT's Validate, the importer, the scripts and the tests all call it through one adapter (section 14).
- **Unknown keys fail. Nothing old is tolerated** (D-0033, DEC02). A key that nothing executes or displays does not exist (D-0220). An old name is refused at once and the message names the new one (section 12). A recipe in another format version is refused and the message names the migration tool.
- **A wrong form is refused with the correction.** The message says where, what is wrong, and shows the corrected text (DEC08).
- **The form of a container follows what depends on it** (section 5): named things are dictionaries, ordered operations are lists, and the two named things whose order is meaning (`analysis_groups`, `plots`) are ordered dictionaries with safeguards.
- **Every place says what it reads with `from:`** (D-1424, D-1425). A source table writes `source:` and no `from:` (D-1453, D-1515). A joined table writes `from: [A, B]`, the first is the base (D-1454). A named T2 writes `from: <its table>` (D-1515), a named T3 `from: <a named T2 of its table>` (D-1470), a plot `from: <a table, a named T2 or a named T3>`. The recipe is a directed graph of places with no cycle (D-1469, D-1473; F04).
- **Every choice is written in the recipe** (D-0035, D-0036). An action has no hidden default: a parameter that changes the result is required, or its default is the Polars default. The type of every column, how missing values are read, how a filter treats them, how a sort or a join orders rows: all are in the recipe.
- **The names of the actions say what they are** (D-0036). `polars_<name>` is a Polars call, tested against the direct call; `modif_<name>` is a Polars idea with a documented change; `step_<name>` is several calls. The plot components follow the same logic with `plotnine_`, `modif_`, `step_` (D-0091, D-0210).
- **The engines are written, and the code uses them** (D-0219, DEC53). The top of the recipe gives the default engines; a tier 1, a named place or a plot entry may name its own; every registered action and plot component carries the engine it belongs to; a step under another engine's block, or an engine the app has no library for, is refused.
- **Operations come from the registries.** A step is a registered action with the parameters its schema declares; a layer is a registered plot component with the arguments its schema or the wrapped plotnine function declares (section 8).
- **A Gallery example is a standard recipe** with a required `taxonomy`, checked in a `gallery` profile (section 9).
- **A recipe holds no data path** (D-0967): the file of each table comes into a session by an upload, the example-data file or a pipeline's file (section 17).
- **Writing a description is a rule**, not a habit (section 13). Data-science errors of a recipe are fixed, not documented (D-0033, DEC10; section 20).

The example shows the form. The action names and parameters are illustrative; the registry fixes them (section 7.5.1).

```yaml
id: my_recipe                          # equals the file name
spec_version: 1
data_engine: python-polars             # the default engine of every tier of the recipe (a tier or a named place may name its own, below)
plot_engine: python-plotnine           # the default engine of every plot (a plot entry may name its own)
info:
  ui_label: My recipe
  description: >-
    What the recipe answers, for which population, from which data.
entity: {noun: sample, plural: samples, population: Anchor}      # optional
data_schemas:
  Anchor:                              # a source table: it writes source:, never from:
    ui_label: Anchor table
    description: >-
      One row per sample (42 rows) ...
    source: {type: local_tsv}          # how the file is read; the file is named in the example-data file (D-0967, D-1022)
    null_values: ["", "NA"]            # required: which texts mean a missing value (7.3)
    strip: true                        # required: strip whitespace before reading
    completion:                        # required on a table that declares an is_entity_id (E04)
      marker: Anchor_not_in_original_data
      meaning: >-
        A line added because this sample has no line in this table; every value but the id is missing.
    input_fields:
      sample_id: {type: String, is_entity_id: true}
      reads: {type: Int64}
      country: {type: String}
    tier1:                             # a tier is its own key of the table: no wrangling container
      data_engine: python-polars       # optional, first key; without it the recipe's data_engine applies
      steps:
        - {action: modif_filter, column: reads, op: ge, value: 1000, na: remove, comment: too few reads to trust}
  Quality:
    ui_label: Quality table
    description: >-
      One row per sample (42 rows) ...
    source: {type: local_tsv}
    null_values: [""]
    strip: true
    completion:
      marker: Quality_not_in_original_data
      meaning: >-
        A line added because this sample has no quality result.
    input_fields: {sample_id: {type: String, is_entity_id: true}}
    tier1: {steps: []}
joins:
  Combined:                            # a joined table: from: lists the tables it reads, the first is the base
    ui_label: Combined table
    from: [Anchor, Quality]
    tier1:
      steps:
        - {action: polars_join, right_ingredient: Quality, 'on': [sample_id], how: left, maintain_order: left_right}
        - {action: polars_select, exprs: [sample_id, reads, country]}   # the published columns, in this order
    tier2:                             # the named places of tier 2, each with its id; each reads the tier 1 of this table
      reads_per_country:
        ui_label: Reads per country
        why: Two plots of the recipe compare countries.          # optional, one line; the lineage shows it
        from: Combined                 # a named T2 names the table it is written in
        steps:
          - {action: polars_group_by, by: [country], maintain_order: true, named_aggs: {total_reads: "pl.col('reads').sum()"}}
    tier3:                             # the named places of tier 3; each reads a named T2 of this table
      reads_per_country_sorted:
        ui_label: Reads per country, most reads first
        from: reads_per_country
        steps:
          - {action: polars_sort, by: [total_reads], descending: [true], maintain_order: true}
analysis_groups:
  overview:
    ui_label: Overview                 # the short name of the tab (required)
    plots:
      reads_per_sample:                # a plot entry holds its content directly: there is no spec key
        plot_engine: python-plotnine   # optional, first key; without it the recipe's plot_engine applies
        ui_label: Reads per sample     # the short name of the sub-tab (required)
        description: Number of reads of each sample.
        from: Combined                 # what the plot draws: a table, a named T2 or a named T3
        mapping: {x: sample_id, y: reads}
        layers:
          - {name: plotnine_geom_col}
          - {name: plotnine_labs, params: {title: Reads per sample}}   # the text of the figure is written only in a labs layer
      country_reads:                   # a plot only draws: its data steps are in the named place it reads
        ui_label: Reads per country
        description: Total number of reads of each country, most reads first.
        from: reads_per_country_sorted
        mapping: {x: country, y: total_reads}
        layers:
          - {name: plotnine_geom_col}
      # or the WHOLE entry in its own file (the file holds the entry's own keys, no wrapper key):
      #   reads_per_sample: !include my_recipe/plots/reads_per_sample.yaml
```

## 2. What is decided

### 2.1 Decided

Each line: the decision, why in a few words, and the ledger line(s) (`.claude/knowledge/decision_ledger.md`). The labels `DEC01` to `DEC58` are those of the earlier draft (map in the opening).

**Scope, principles, checker**

| # | Decision | Why | Ledger |
|---|---|---|---|
| DEC01 | **Scope:** every recipe, in the app and in the tests (transformer fixtures and recipes inside automatic tests included): everything that describes a read of data or a plot | one format everywhere | D-0033 |
| DEC02 | **Unknown keys fail; no backward-compatible default.** The old-key table (`legacy_keys.py`) only names the replacement in the message; old names are refused at once | recipes are checked first (Blueprint), so nothing needs tolerating; a tolerated error hides a wrong result | D-0033 |
| DEC03 | **One checker `check_recipe` in `libs/utils`** for every user of recipes (HOME, Blueprint, importer, gallery, scripts, tests) | one rule set; the layer rules allow it (section 14) | D-0033 |
| DEC04 | **`spec_version`**, an integer, is required in every recipe and in every recipe a tool writes (4.1) | the checker refuses another format and says to write the recipe in the current form (PROVISIONAL words; no script is named, a release holds none) | D-0033 |
| DEC05 | **`data_engine` (`python-polars`) and `plot_engine` (`python-plotnine`) are required at the top of the recipe, and they are the defaults of the whole recipe.** The list of engine names is open (DEC53): a new engine name ships with an app release; an app without its library refuses the value with "no library for this engine in this app" and lists the engines of the app. Today the two values built are `python-polars` and `python-plotnine` | the engines are part of what a recipe means; amended 2026-11-17 (D-0219, D-0239) | D-0033, D-0219, D-0239 |
| DEC06 | **`description` on every element**; where missing it is an advice with the rules of section 13; `label` is the short name (`ui_label` on a group and on a plot entry, DEC52) | the reader who must choose where to filter did not build the recipe | D-0033 |
| DEC07 | **Comments are possible and specified** (6.2): `#` comments are free and kept by every tool; a `comment` key on `info`, a schema, a join, a group, a plot, a step and a layer; the plural `comments` is refused | the why of a choice must survive; one spelling | D-0033 |
| DEC08 | **Containers follow ADR-041** and the form follows what depends on it (section 5); a wrong form is refused with a message that shows the corrected text | one rule, and the fix is in the message | D-0033 |
| DEC09 | **The registries are fixed** (widgets for lists and dictionaries, corrected declarations) and **plot arguments are checked** | plot instructions are part of the recipe (issue #87) | D-0033 |
| DEC10 | **Errors of a recipe from a data-science point of view are fixed**, not documented (section 20) | the RULE | D-0033 |
| DEC11 | The worked example is `1_test_data_ST22_dummy` | the most advanced, the default of Eve's tests | D-0033 |
| DEC12 | **The two legacy recipes are removed**: `config/data_analysis_recipes/VIGAS-P/` and `Virulence_genes_APEC_data_analysis_recipe.yaml` in `testing/data/1_test_data_ST22_dummy/Virulence_genes_APEC/` (removed in `4a93f9dd`). `Virulence_genes_APEC_input_fields.yaml` is not legacy (the Abromics pipeline includes it) | no code reads them | D-0033 |

**Elements of the recipe**

| # | Decision | Why | Ledger |
|---|---|---|---|
| DEC13 | `is_primary_key` becomes `is_entity_key`; renamed `is_entity_id` on 2026-11-23 (D-0562, D-0567) | a generic word: the format knows no field-specific term | D-0034, D-0562, D-0567 |
| DEC14 | **The column-name aliases are removed** (`column`, `source`, `source_column`, `target_column` for `columns`, and the other spellings of section 12) | aliases are legacy terms; choose once and apply in the libraries too | D-0034 |
| DEC15 | **One name per role for the parameters of `modif_` and `step_` actions and for the audit** (H1): input columns are `columns` (a list), outputs `new_column` or `new_columns`, one `separator`. In a `polars_` action the Polars parameter names win (DEC32). **`modif_filter` takes one column, `column` (D-1274, 2026-12-12; replaces in part D-0034 H1); the rule holds for every other action. `step_top_n_other` also takes `column` as built; that D-1274 covers it is not stated (medium confidence, task DOC-FIXES-2026-12-12 point l)** | one vocabulary the audit and the forms can rely on | D-0034 |
| DEC16 | **Every table applies its own tier-2 list** (engine fix, issue #77; changed 2026-12-16, D-1365): a table no plot reads is a result and is viewed at its tier 2; the earlier rule that refused `tier2` on a table no plot reads (S07, J14) is removed | every table can be viewed as a result, with no extra declaration | D-0034, D-1365 |
| DEC17 | **Tier 3 is in the recipe, inside its table** (changed by D-1426 and D-1452: a plot holds no steps). `tier3:` of a table or a joined table holds named T3s, each a mapping with `ui_label`, `from:` (a named T2 of the same table), an optional `data_engine` and `steps`; any registered action; the audit writes filters and drops at a place (D-1456). Built: the engine reads them (`DataOrchestrator.materialize_tier3`, `materialize_plot_table`). `filters`, `tier3` and `steps` on a plot entry are refused (P06, F06) | the plot must equal its table; fail instead of warn | D-0034, D-0343, D-0063, D-1426, D-1452 |
| DEC18 | **Profiles `run`, `build`, `gallery`, `audit`**; the audit marker `id: audit_<8 hex>_<k>` (an `id` on a step is an error, except the audit id in an audit recipe, ST08; an audit id outside the profile `audit` is AU05); tier-3 steps are data steps on the plot entry's table. The audit steps are plain steps at their place, each with its audit id and its reason in `comment` (D-1280, 2026-12-12; it replaces the two-list form `audit_steps` / `audit_comment` of D-0329 and D-0332); the audit recipe is a recipe of format 1 (D-0354 in part). **An audit recipe is a recipe of profile `audit` only (D-1290; it replaces the agent's choice of question 198):** the recipes folder (`run`) and BLUEPRINT (`build`) refuse a recipe that holds an audit id or `info.audit_of` (AU05). **Built (task AUDIT-ONE-FORM, 2026-12-12):** the checker, the audit copy and `recipe_spec.yaml` have the one form; AU01 to AU04 are removed; the removed keys are refused with one plain line (section 7.9) | `run` and `build` differ only in what an empty placeholder may be | D-0034, D-0322, D-1280 (replaces D-0329 and D-0332), D-0354 in part |
| DEC19 | **J08 is an error with a guidance message:** a non-key column present in both tables of a join (silently renamed `name_right` by Polars) refuses the recipe; the message names both tables and the column and says how to rename or drop one | a silent rename gives a wrong column | D-0034, D-0183 |
| DEC20 | **The schema-level `info` block, `category` and `sub_category` are dropped**; the recipe-level `info` stays free-form (project, contact, any key) and is shown by HOME | nothing displays them | D-0034 |
| DEC21 | **Plot-spec metadata:** the gallery classification is the `taxonomy` key on the plot entry (gallery), not part of a pipeline plot spec; `description` is on the plot entry; a note goes in `comment` | "do not confound" gallery and pipeline | D-0034 |
| DEC22 | **NOT a rule: replaced.** The default of a plot axis and legend title from the field `label` does not stand: the text of a figure is written only in the `labs` layer (D-0253). The `ui_label` of a field for table views (D-0360) is removed: a field has no display name (item 646) | the figure text has one place | D-0034, D-0360, D-0253 |
| DEC23 | **`final_contract` and the schema `output_fields` are removed.** The published columns of a collection are the last step of its tier 1, a plain `polars_select` (or `polars_drop`), so every column change is a visible step and the column order is the order of the list. A column has one name, the one its step gives it: there are no display names (the `labels` mapping and the field `ui_label` are removed, item 646); what a column means is the `description` of a field or the `column_descriptions` of the step that makes it. ADR-013/014 are superseded | "not transparent"; one mechanism; the hashes of the tables do not change; closes #86 by removal | D-0034 |
| DEC24 | **Strict import:** only the `input_fields` that are written are read; a declared column missing from the file fails; `original_name` matches exactly; the import reports "N file columns are not declared and were not imported". Built (commit `9bfdaf4c`) | `input_fields` becomes the typed list of what the app reads | D-0034 |
| DEC25 | **`original_name`** stays on input fields (the exact header in the file); it has no meaning elsewhere | the ingestor renames to the slug, recipes use plain names | D-0034 |
| DEC26 | **The id-first rule is a recommendation to the recipe maker**, done by steps in the recipe. Nothing in code enforces or verifies it; the recipe must work without assuming the id is the first column. Ingestion imposes no declared column order; a recipe that needs an order writes a step. The audit's own refusal to drop a key (old UI contract 12g.3, now `spaces/HOME.md` sections 8, 11, 13) is a rule of the audit and stays | no hidden rule inside an action | D-0034 |

**Types, missing values, paths**

| # | Decision | Why | Ledger |
|---|---|---|---|
| DEC27 | **`type` is required on every field and is any Polars dtype a text file can hold** (7.4). The declared dtype goes to the CSV reader; the reader fails strictly and names the value. `categorical` is refused with three suggestions (check FD02) and the migration leaves it for a person to choose (D-0057); `Categorical` stays a type for those who want it (both `Categorical` and `String` are valid Polars type names; the lower-case word `categorical` is not a type name of the format; D-0057); the levels of an `Enum` are the key `categories` (Polars name); the unused `@category` column selection is removed | one vocabulary (Polars); `categorical` was a tweak (String at ingestion, Categorical in the validator); a later cast from text does not work for `Boolean`, `Datetime`, `Time`, `Decimal` | D-0035, D-0057 |
| DEC28 | **Missing values have no default.** `null_values` (a list of texts, `[]` allowed) and `strip` (true or false) are always stated in the recipe. Ingestion reads text, applies them, then casts. The documentation warns recipe makers (null, NaN, the text `NA`; Polars has null and NaN, no NA). Placement: one setting per data schema, with an optional override per field, to limit friction (Eve, 2026-11-13). | the right answer depends on the data; today's hidden sanitiser turns `NA` (Namibia) into a missing value | D-0035 |
| DEC29 | **A filter always states its missing-value rule:** `na` is a parameter of `modif_filter` and is required, because it follows from DEC33 (no hidden choice); Eve accepted `modif_filter` with `na` | a default silently changes which rows a figure counts | D-0035 |
| DEC30 | **Paths: replaced.** A recipe names no data file; the `data_lookup` setting is removed; the file of a table is named in the example-data file (D-0967, D-0968, D-1022) and the path rules are those of section 17 (D-1225). Built in slice W5 | how data reaches a deployment is the deployment's business | D-0035, D-0967, D-0968, D-1022, D-1225 |

Decision 2026-11-15 (Eve), CATEGORICAL-MIGRATION-1 (ledger D-0057): the shipped recipes declare `String` where the category is nominal (a different level order on a plot is accepted when the counts per category are equal); a category whose order has a meaning is `Enum` with the order written in `categories` (figshare `test_result`: `[S, I, R, NI]`); the wrong-type `value` of the stress recipe is `Float64`; one `Categorical` field (figshare `breakpoint`) stays as the documented example. The three date fields wait for Eve's answer. The standard itself keeps both types.

**Names and actions** (7.5.1)

| # | Decision | Why | Ledger |
|---|---|---|---|
| DEC31 | **Prefixes:** `polars_<name>` for a Polars call, `modif_<name>` for a Polars idea with a documented change, `step_<name>` for several calls; no unprefixed action name remains. A registry field `polars: exact / wrapper / modified / composite` plus `wraps` says the same in data and Blueprint shows it | "an action that is not Polars must be seen by its name" | D-0036 |
| DEC32 | **A `polars_` action behaves exactly as Polars:** the Polars name, all Polars parameters with the Polars names and defaults; a test compares it with the direct Polars call. A special need is a separate `modif_` action, or better, is written in the recipe | we must KNOW that it works | D-0036, D-0037 |
| DEC33 | **No hidden choice anywhere:** a parameter that changes the result is required, or its default is the Polars default; for `modif_` and `step_` a default is allowed only when the parameter is "off when absent" | transparency; the registry test makes it executable | D-0036 |
| DEC34 | **Determinism is a required parameter, not an action default** (`maintain_order`, `keep`, `seed`, `n` or `fraction`, `how`): the recipe states the order rule, the action is exactly Polars. ADR-090 gets a wording change | the deliberate defaults were bad choices | D-0036 |
| DEC35 | **One name per action:** no alias, no second action for one Polars method (`unique` absorbs `drop_duplicates` and `unique_rows`; `rename` absorbs `rename_columns`; `join` absorbs `join_filter`); a Polars name that meant something else here is renamed | one way to say one thing | D-0036 |
| DEC36 | **Actions that do several Polars calls may stay** when simple, unambiguous, documented and every behaviour switch is an option; they are `step_`. No action returns the frame unchanged on a missing parameter or column: it fails and names the step | clear and no silent no-op | D-0036, D-0037 |
| DEC37 | **`polars_select` and `polars_drop` replace `keep_columns` and `drop_columns`:** plain and strict, column names only (a computed column is a `polars_with_columns` step first); no key protection, a missing column fails | the old ones added hidden rules (keys first, missing column ignored) | D-0036 |
| DEC38 | **`polars_with_columns` takes a mapping `column: formula`; `mutate` and `add_constant` are removed** (`add_constant` is `pl.lit(...)`). All formulas of one step see the table as it was before the step, as in Polars | the Polars form; fewer special actions | D-0036 |
| DEC39 | **`modif_filter`** (`column`, `op`, `value`, `na`) replaces the five `filter_*` actions and `is_in`, `not_in` (which filter rows, unlike Polars): one vocabulary with the audit rows and VizFactory `filters`. Its behaviour is verified first (task MODIF-FILTER-VERIFY-1). `polars_filter` (a formula predicate) can exist beside it and waits until a recipe needs it | the audit writes `modif_filter` now | D-0036 |
| DEC40 | **`percentile` is removed** (it was rank divided by the row count; 0 shipped steps). `polars_rank` and `polars_quantile` come with the deferred gaps | the name was misleading | D-0036 |
| DEC41 | **Polars methods:** the first draft deferred the methods without an action; Eve changed this on 2026-11-14 (start now, ledger note of D-0036). The registry has about 68 actions, among them `polars_head`, `polars_tail`, `polars_slice`, `polars_top_k`, `polars_rank`, `polars_quantile`, `polars_join_asof`, `polars_rolling`, `polars_fill_nan`, `polars_drop_nans` (the list of 2026-11-20 is in `rules_agent_role_bioscientist.md` section 8); the current registry is the code (`@register_action`) | the app keeps working; adding one needs its equality test | D-0036 |
| DEC42 | **`scan_parquet` and `sink_parquet` are engine functions, not recipe actions** | the engine calls them with cache paths; a recipe writing to any path is a security risk | D-0036 |

**Process**

| # | Decision | Why | Ledger |
|---|---|---|---|
| DEC43 | **Migration: one tool, two runs** (done): `assets/scripts/migrate_recipe_format.py`, a dry run by default, `--apply` to write, text-level so every comment is kept; run A result-identical, run B structure; a golden baseline was taken first and every difference was listed and shown to Eve | a mistake must be found in the run that made it; no silent change | D-0039 |
| DEC44 | **Security:** a bad recipe must not be able to run code or read or write where it should not (section 15) | Eve asked for a verified security check | D-0039 |
| DEC45 | **ADR-100 "Recipe format version 1"** is replaced as the record of the format by THIS document; the ADR log is not a second source (D-1259) | one source of truth per topic | D-0039 |

**A cast never loses information silently** (DEC49, D-0039): `polars_cast` keeps its name and is exactly Polars except that a float to integer cast that would drop decimals FAILS and names the value (a silent truncation of `2022.5` to `2022` is a result changed silently); there is no `modif_cast`. Truncation is written in the recipe as its own step (`polars_round` with `decimals: 0`, then the cast). Implemented and tested by the HOME session.

**Amendment of format 1, 2026-11-17** (decisions of Eve; the ledger lines are in the last column; format 1 was amended before its first release, no format 2, D-0236)

| # | Decision | Why | Ledger |
|---|---|---|---|
| DEC50 | **A tier is written as its own key of its table** (`tier1:`, `tier2:`, `tier3:` in a table and in a joined table): `tier1` holds the optional `data_engine:` (first key), then `steps:` with the list; `tier2` and `tier3` hold named places, each with its own `data_engine` and `steps` (D-1452). No outer container: `wrangling:` (table), `steps:` (join) and `steps: {tier3: ...}` (plot entry) are removed. `tier1` is required in a table and in a join. `!include` stays optional (`tier1: !include f.yaml`, the file holds `data_engine` and `steps`; `tier2: {<name>: !include f.yaml}`, the file holds the whole named place) | one way to write a tier everywhere; an included file can say which engine it is for | D-0250, D-0237, D-1452 |
| DEC51 | **A plot entry has no `spec:` key.** Its content (`from`, `mapping`, `layers`, `theme`, `palette`, ...) is written in the entry itself, or the WHOLE entry is in an included file (label, description, taxonomy, content, optional engine line); the include sits at the entry level (`p: !include plots/p.yaml`). The 34 gallery bundles take the same shape in the same pass | cleaner; one reader; one checker | D-0237, D-0251, D-0252 |
| DEC52 | **Names.** The app-side name `label` of a group and of a plot entry becomes `ui_label` (the short name: HOME tab, gallery and Blueprint lists); a new key `ui_title` held the longer name used by the report (REMOVED 2026-11-23, DEC58). The text of the figure (axis names, legend names, figure title) is written only in the `plotnine_labs` layer; `title:` is removed from the plot content. Keys are lowercase snake_case. The `label` of `info`, of a table, of a join and of an input field was left for the owner (DEC58 renames them) | `labs` stays plotnine and the others stay UI; the title of the UI does not leak into the plot | D-0253, D-0409, D-0468 |
| DEC53 | **The engines are used.** The top gives the defaults; a tier 1 or a named place (`data_engine`) or a plot entry (`plot_engine`) may override; without a key the recipe's value applies; the code chooses the engine named (D-0219). Every registry entry (every registered action and plot component) carries a field `engine`; the checker refuses a step or a layer written in a block of another engine (EN02, EN03). The names are an open list (DEC05). Each library has one small entry file that names its engine and exposes `ENTRY` (`engine_python_polars.py`, `engine_python_plotnine.py`; the file name is `engine_` plus the engine value with `-` turned into `_`); the libraries do not import each other, `app/` joins them. A named T2 and a named T3 get the key too; a value the app has no library for is refused with "no library for this engine in this app" | the engine keys are used, not placeholders | D-0219, D-0237, D-0238, D-0239, D-0247 |
| DEC54 | **Cache keys.** The plot engine enters no table key. The tier-2 engine is an argument of the tier-2 key, and each tier's engine is in its own key; the keys of earlier stages do not change. The cache version goes from 4 to 5, so every stored table is rebuilt once (the results do not change) | a changed engine must not serve a table of another engine; a changed plot engine does not change a table | D-0240 |
| DEC55 | **Dead keys are removed.** A recipe key that does nothing is removed from the structure (D-0220). The four `plot_defaults` keys `default_font_family`, `facet_panel_spacing`, `legend_position` and `optimisation` are removed; the checker refuses each with a tombstone text (PD02); the font, the legend position and the panel spacing are set through a theme layer; the automatic axis-text adjustment has no switch of its own (an `element_text` layer overrides it for an axis). Themes are code (D-0256: a named theme is a registered component, no theme folder, no theme file). A recipe or a plot that names no theme gets plotnine's own default (plotnine's `theme_gray`): the built-in bw theme injection is removed, and the migration wrote the bw theme (today `modif_theme_bw`) once in the `plot_defaults` of every shipped recipe and gallery bundle that had a plot with no complete theme of its own (35 files, listed by the tool), so the pictures stay the same (D-0258) | a key that does nothing is dead code; nothing changes silently | D-0220, D-0241, D-0242, D-0256, D-0258 |
| DEC56 | **The export record** `effective_run.yaml` holds the engine per table tier and per plot, the library versions of the engines used, and the theme as applied per plot (component names and values) | in a Publication export the recipe is not in the bundle, so this record is the only place the engine is written | D-0248 |
| DEC57 | **Format 1 was amended before its first release, on 2026-11-17, by decision of Eve; there is no format 2.** Every place of the format is changed in the same pass (spec, checker and messages, renamed-keys refusal, the rewrite tool, the shipped recipes, templates, gallery bundles, tests, docs, rules) and one migration run rewrote every recipe and bundle (`assets/scripts/migrate_recipe_engine_keys.py`) | "we are still in development so no problem - ensure all changes are propagated" (D-0236) | D-0236, D-0255 |
| DEC58 | **One name key, `ui_label`, everywhere (the names pass, built 2026-11-23).** `ui_label` is the name of the recipe (`info.ui_label`, optional, an advice when missing: the file name is shown), of a table, a join, a group and a plot entry (D-0410, D-0468; an input field and the columns of a join have no display name, item 646). `ui_title` is removed from groups and plot entries: the export report uses the same `ui_label` as HOME and is built by group (the group `ui_label` a `##` heading, the plot `ui_label` a `###`), and nothing invents a name (no `description` as a tab, no plot id in title case; D-0409, D-0484). The old `info.label`, `info.name`, `info.display_name`, `info.ui_title` and the old `label` and `ui_title` of the other elements are refused with the new name. `info.subtitle` stays a free key of `info`, which the HOME banner does not read (D-0482). The format number stays 1 (D-0469) | one word for one thing; what the user saw in HOME is what the export shows | D-0409, D-0410, D-0468, D-0469, D-0482, D-0484 |

**The `from:` change, 2026-12-18 and 2026-12-19** (decisions of Eve; format 1 again, no format 2, D-1525; one migration of every recipe, `assets/scripts/migrate_from_keyword.py`, D-1517; D-1524 requires that every recipe gives the same values, hashes, row order and pictures as before, checked by tests):

| What | Decision | Ledger |
|---|---|---|
| Every place says what it reads with `from:`; `from:` replaces `target_dataset`, `reads` and `ingredients` | a source table writes `source:` and no `from:` (a `from:` there is refused, F10); a joined table `from: [A, B]`, the first is the base; a named T2 `from: <its table>`; a named T3 `from: <a named T2 of its table>`; a plot `from:` a table, a named T2 or a named T3 | D-1424, D-1425, D-1453, D-1454, D-1515, D-1470 |
| A plot only draws | it holds mapping and layers, never steps; its data steps are in the named place it reads | D-1426 |
| Named T2 and named T3, inside their table | `tier2:` and `tier3:` of a table hold named places, each with an id, a `ui_label` (required), an optional `why`, `from:` and at least one step; a table may hold several of each; a named T3 needs a named T2 of its table; no T4 | D-1419, D-1428, D-1429, D-1451, D-1452, D-1470 |
| One name space | a table, a joined table, a named T2 and a named T3 have unique ids in one name space per recipe; plot ids keep their own | D-1463 |
| Where a step goes | a step for one plot goes in the place empty before it; a step several readers need goes once in the lowest place they all read; a kept repeat says why | D-1428, D-1450, D-1462, D-1467, D-1469, D-1615 |
| The place "steps for this plot" | written only by the audit, inside the table beside the named T3 it reads; never in a recipe a person writes | D-1514, D-1612 |
| The plot components carry a prefix | `plotnine_`, `modif_` or `step_`; an old name is refused and the message names the new one | D-1517, D-1602, D-1603 |
| Old export bundles and sessions | refused with one message; nothing is converted | D-1459, D-1616 |

**The gallery** (section 9, D-0039): **DEC47** examples are standard recipes in a `gallery` profile, `taxonomy` on the plot entry (required in the gallery, five axes, `geom` derived), the specification is also a data file so the gallery terms live in one place. **DEC48** the checker runs at index rebuild, at app start and in the tests; previews come by the app's path; the tag strip of `example_meta.md` is generated from `taxonomy`; the data contract of an example is generated and reviewed.

### 2.2 Principles (each follows from a decision above)

- **P1 Executed, displayed, or refused.** Every key either is executed by an engine, is displayed, or is refused with the reason.
- **P2 No compatibility defaults.** A wrong recipe is corrected, never tolerated (DEC02).
- **P3 One word for one thing.** `label` is the short name shown to the user; `description` is one or two sentences; steps and tiers are written the same way everywhere.
- **P4 Generic words.** The format and the checker know no field-specific word (entity, attribute, table; not sample, gene). Field words live in recipes and help.
- **P5 An error says where, what and the fix**, and shows the corrected text: `recipe : path : what is wrong. Fix: what to write.`
- **P6 Looking for a problem is separate from running.** The checker reads the recipe and the registries and never needs the data; the data check stays separate.
- **P7 A choice is written, not assumed.** Nothing the recipe does depends on a default that the reader cannot see (DEC33).

### 2.3 Recommendations of the earlier draft and where they stand

| # | Recommendation | State |
|---|---|---|
| R1 | order of the tier-3 change: `filters` of the plot entry refused once the engine reads tier 3 | done: the engine reads the named T3s, P06 refuses `filters` (`recipe_check.py`, `plot_content`); whether VizFactory's filters and the filter actions treat missing values alike (MISSING-VIZ-FILTERS-1) was not re-checked here |
| R2 | `modif_over` merges `count_by_group` and `window_agg` | not decided, an agent recommendation (section 21 O9) |
| R3 | conditional parameters: a `rules` list in `ui_schema` (`when`, `require`, `one_of`, `exclusive`, `together`) | not decided, an agent recommendation (section 21 O9); built state not checked |
| R4 | one constants module for action names in `libs/utils` | built: `utils/action_names.py` (rules_runtime_environment.md, engine marks); the test of stray names not re-checked |
| R5 | security design: formula check by `ast`, path-shape checks, `!include` confinement | built: section 15 (`formula_check.py`, PS06, T11) |
| R6 | `na` covers null only; NaN is handled by `polars_fill_nan` and `polars_drop_nans` | built as actions; the documentation of the difference is the user guide's |
| R7 | several-step actions minimised, each `step_` and examined one by one | partly decided: D-0037 (of the old several-step actions only `step_top_n_other` stays a `step_`); the rest of R7 is dissolved by D-0037 (section 21 O9). A second `step_` action, `step_complete`, was decided on 2026-12-24 (FOR_EVE/QUESTIONS.md item 514, part 2) |
| R8 | a reference to a table by id (`right_ingredient`) is not a behavioural difference, so `polars_join` stays `polars_` | applied |
| R9 | the checker's allow-lists are read from the installed Polars and pinned by a probe test | built state not checked |
| R10 | a column dry run (`columns_at_each_node`) as a later tool for X7 and J08 | an agent idea, not decided, not built (section 21 O9) |
| R11 | profiles `run` and `build` stay as they are | applied (section 3) |

The earlier open questions: `derive_categories` is settled by D-0037 (section 21); the dead submission code of the Gallery was removed on 2026-11-14 and `submit_example` kept (`tasks.md`; no ledger line); whether `NA` is a missing value in the test data is O10 (the one point still open, section 21); what BLUEPRINT must change is in `.claude/design/spaces/BLUEPRINT.md`.


## 3. Profiles, and what counts as a recipe

There is one format. A recipe is checked in a **profile**; profiles differ only in what an empty placeholder may be (R11):

| Profile | Used by | Rule |
|---|---|---|
| `run` | HOME's load gate; any program that draws plots | `analysis_groups` holds at least one group with at least one plot |
| `build` | Blueprint (building step by step); recipes that only build data (transformer tests, scripts) | `analysis_groups: {}` is an accepted placeholder (T09 is not applied). `tier2: {}` and `tier3: {}` (no named place) are valid in every profile. A named place with no steps is refused here too (F08), and so is the old single-tier form `tier2: {steps: []}` (F02) |
| `gallery` | gallery examples | the rules of section 9 on top of `run` |
| `audit` | the audit copy of a recipe | like `run`; steps with an `id` of the form `audit_<8 hex>_<k>` are accepted, and the key `info.audit_of` is allowed (section 7.9; D-0354 in part). The audit steps are plain steps in the `steps` of their place, each with the audit id and the reason in `comment` (D-1280, built). Only this profile accepts the place "steps for this plot" that the audit makes (id `audit_for_<plot id>`, D-1612; F12 judges its form, AU05 refuses it in every other profile; section 7.9). The removed two-list form (`audit_steps`, `audit_comment`) is refused with a plain line that names the new form. The profile `audit` is the one of a session (the working copy, a restore, an import); a recipe of profile `run` or `build` that holds an audit id or names an original in `info.audit_of` is refused (AU05, D-1290): the recipes folder holds templates only. Only a filter, a column drop or a removal by key is an audit step (D-0322): `add_step` refuses any other, and the checker (ST08) refuses a step that carries an audit id with another action, with no reason, or that drops a key column a later join reads (the rules of the removed AU02 to AU04). The audit recipe is a file in an audit folder inside the session's folder (D-0319, D-0340; `session_register.md`) |

HOME rejects, Blueprint reports and never blocks building.

| Kind | Files (the scan of 2026-11-13) | Profile | Notes |
|---|---|---|---|
| Pipeline recipes, templates, retest scenarios | 7 + 5 + 4 | `run` | the retest scenarios that are faulty on purpose keep their one fault and must be otherwise valid |
| Viz-factory test recipes | none: the 194 in `libs/viz_factory/tests/test_data` were removed (ADR-106 V10, D-0051; commit e330f03ce, 2026-12-20; the `yaml_example` of each component is its test); 1 in `libs/viz_gallery/tests/data` | `run` | the one that is left is in the old flat form (`wrangling:` at the top, an old `filter_eq` step): not checked in this pass whether it must become a standard recipe |
| Transformer test recipes | 68 in `libs/transformer/tests/data` | `build` | the flat form (`wrangling:` and `input_fields:` at the top) is refused: each becomes one schema with its `source` path. The runners already prefer a command-line data path to the recipe's (`rules_asset_scripts.md` 4) |
| Gallery bundles | 34 | `gallery` | section 9 |
| Recipes written by the app | Blueprint's new-recipe form and its "New recipe from data files", `create_data_analysis_recipe.py`, the export's forked recipe, the importer | their use | the checker runs on what they write; a test per writer; every writer emits `spec_version` |
| Recipes inside automatic tests | inline YAML strings in tests and fixtures | their purpose | one shared helper (`utils.recipe_factory`) writes a minimal valid recipe, so no test types the boilerplate |

The counts are those of 2026-11-13. The test `app/tests/test_every_recipe_follows_the_spec.py` walks the real recipe folders and the Gallery at run time and holds that every recipe passes the check, so the numbers are not a rule. Whether the 194 plot-component recipes and the 68 transformer recipes have all taken the standard shape was not re-checked here.

## 4. File level

| Key | Required | Value | Executed or shown by |
|---|---|---|---|
| `id` | yes | text equal to the file name without `.yaml` | selector, caches, sessions, export |
| `spec_version` | yes | an integer, `1` (4.1) | the checker; exports record it |
| `data_engine` | yes | `python-polars` (the only value built; the list of names is open, DEC53). The default engine of every tier of the recipe; a tier 1 or a named place may name its own | the code that runs the tiers (the orchestrator chooses the entry by this value); the checker; the tier keys; the export record |
| `plot_engine` | yes | `python-plotnine` (the only value built; open list). The default engine of every plot; a plot entry may name its own | the plot dispatcher; the checker; the export record |
| `info` | yes | mapping (7.1) | Info panel, title banner, load-gate contact |
| `entity` | no | mapping (7.2) | checker; counts, attrition and caption in audit mode |
| `data_schemas` | yes | mapping `schema id -> schema` (7.3), at least one | ingestion |
| `additional_datasets_schemas` | no | same shape, same id space | ingestion |
| `metadata_schema` | no | one schema; its id is the reserved word `metadata_schema` | ingestion, upload validation |
| `joins` | no | mapping `join id -> joined table` (7.6), the id in the same name space as the tables and the named places (D-1463) | assembler |
| `analysis_groups` | yes | mapping `group id -> group` (7.7) | HOME tabs |
| `plot_defaults` | no | mapping (7.8) | plot engine |

Refused at the top level, with the replacement named (section 12): `plots`, `wrangling`, `input_fields`, `output_fields`, `final_contract`, `name`, `pipeline_id`, `description`, `metadata`, `type`, `join_manifests`, and any other unknown key (with a did-you-mean by spelling). <!-- audit:allow-old-word -->

### 4.1 The format version

Every recipe declares `spec_version: 1`, the version of this specification it is written in. The first confirmed specification is format 1; the unversioned recipes of today are **format 0**. The key is not `info.version`, which stays the author's own version of the recipe's content.

**The number stays 1 (D-1525, which confirms D-0469); there is no format 2.** Format 1 was amended before its first release, by decision of Eve: on 2026-11-17 (D-0236; DEC50 to DEC58) and by the `from:` change of 2026-12-18 and 2026-12-19 (D-1424 to D-1426, D-1452, D-1517, section 2.1). A recipe written in an earlier shape carries `spec_version: 1` too: it is not told apart by the number but by its keys, and the checker refuses each old key with the new form (section 12; the refusal names no script, since a release holds none; the keys before `from:` are F02 and F06).

An audit recipe is a recipe of format 1: it declares `spec_version: 1` and the format number stays 1 (D-0354). The key `info.audit_of` is legal only in an audit recipe, which lives inside a session, and is refused in every other recipe (AU05, section 7.9; D-1290). The keys `audit_steps` and `audit_comment` are replaced by one form (D-1280, built): they are refused with a plain line that names the new form (section 7.9).

The app reads **one** version. A change of keys does not by itself change the number (D-1525: the format stays 1 while the app is in development; the old keys are refused one by one). The engine names are an open list (DEC05, DEC53): a new engine name ships with an app release and an app without its library refuses it with "no library for this engine in this app". A new term in an *open* vocabulary (the gallery terms) does not: it ships with an app release, and an app that does not know the term refuses the recipe with "unknown term". With "unknown keys fail" a new optional key also breaks an older checker, so there is no "compatible minor version", and one integer is enough.

| Check | Sev | Trigger | The message says |
|---|---|---|---|
| V01 | E | missing | this recipe is in the old format 0; write it in the current form: `spec_version` at the top, the steps of each table under `tier1: {steps: [...]}` |
| V02 | E | lower than the app reads | written for format N, the app reads M; write the recipe in the current form |
| V03 | E | higher | written for a newer format; update the app |
| V04 | E | not an integer (`"1"`, `1.0`, `true`) | write `spec_version: 1` |


**Where the number is recorded:** every recipe written by the app, the forked recipe of an export, `effective_run.yaml`; the importer's recipe leg says when the version differs.


**Migration tool:** `assets/scripts/migrate_recipe_format.py` (a dry run by default, `--apply` to write, safe to run twice, text-level so every comment is kept; D-0039 DEC43), `assets/scripts/migrate_recipe_engine_keys.py` (the amendment of 2026-11-17) and `assets/scripts/migrate_from_keyword.py` (the `from:` change and the new names of the plot components, one migration, D-1517: a dry run by default, `--apply` to write, a reviewed mapping file names the new places). Where the number is recorded: every recipe written by the app, the recipe of an export, `effective_run.yaml`.

## 5. The form of every container (ADR-041)

**What exists.** ADR-041 (ENFORCED 2026-04-20): keyed definitions are a dictionary (field definitions are `slug: {props}`, slugs unique), ordered logic is a list (the `steps` of a tier), fragments are flat (the value only, no repeated anchoring key).

**The rule: the form follows what depends on it** `[DECIDED, DEC08]`:

| Category | Form | What depends on it | Containers |
|---|---|---|---|
| 1. Named; the order means nothing for the data | **dictionary** | lookup by name; names are unique | `data_schemas`, `additional_datasets_schemas`, `joins`, `input_fields`, `source`, `mapping`, `plot_defaults`, `info`, `entity`, `taxonomy`, `labels`, `tier1` (`data_engine`, `steps`), `tier2` and `tier3` (named places by id), a named place, a plot entry |
| 2. Ordered; the items need no name | **list** | the order of operations, drawing or joining; YAML guarantees the order of a list | the `steps` of `tier1` and of each named place, the `from:` of a joined table (the first is the base), `layers`, a `multi` column-selector parameter, `null_values` |
| 3. Named, and the order is meaning | **ordered dictionary**: the order of the keys is documented as meaningful | `analysis_groups`: the tab order; `plots` of a group: the sub-tab order | those two |

Container by container:

| Container | Form | Refused |
|---|---|---|
| category 1 containers above | dictionary | a list (also a list of names, or of one-key dictionaries) |
| `analysis_groups`, `plots` of a group | ordered dictionary | the same |
| a field entry | dictionary `{type, label, ...}` | a bare string (`sample_id: categorical`, the old shorthand; none is left in the repository) |
| `tier1` of a table or a joined table (DEC50) | dictionary `{data_engine (optional), steps}` | a list, `[]`, an empty value, a tier key inside a tier, another key |
| `tier2`, `tier3` of a table or a joined table (D-1452) | dictionary `{<place id>: {ui_label, why (optional), from, data_engine (optional), steps}}` | the old single-tier form `{steps: [...]}` and a list (F02), `steps` or `data_engine` as a place id (F09), a place with no steps (F08) |
| `steps` of `tier1` or of a named place | list of step mappings (7.5) | a dictionary |
| the container `wrangling` of a table, `steps` of a join, `steps` of a plot entry, `spec` of a plot entry (before 2026-11-17) | none: removed | refused with the new form (section 12) |
| `from:` of a joined table | list of table ids, at least one (D-1454) | a text, an empty list, a name written twice (J04); the old `ingredients` (F02) |
| `from:` of a named place or a plot | one place id (text) | anything else (F03) |
| `layers` | list of `{name, params, comment}` | a dictionary |
| a column-selector parameter declared `multi` | list of names | a single value |
| an included fragment | the value itself | a wrapper key that repeats the include key |

**Category 3 needs safeguards** (verified). PyYAML keeps the order on load but sorts on dump by default; five dump sites in non-test code sort today (`exporter.py:56,86`, `wrangle_studio.py:1848,1864`, `blueprint_handlers.py:861`). The safeguards: (1) the loader keeps the file order and refuses a repeated key (T10): PyYAML silently keeps the last; (2) every writer passes `sort_keys=False`, guarded by a test that scans every `yaml.dump` and `safe_dump` of non-test code. The tab order enters no data key. (With `final_contract` removed, the column order is the order of a step list and no ordered dictionary feeds a data key.)

**What does not depend on order:** `input_fields` (the ingestor renames and casts, never selects by them), `joins`, `data_schemas`, `mapping`, `params`, `info`, `labels`.


### 5.1 The message carries the correction `[DECIDED, DEC08]`

Each container-form check generates the corrected text from what it found. The same adapter serves HOME's load gate, Blueprint's Validate, the import screen, the scripts and the tests, so they show the same message. Each check has a test that asserts the message **contains the corrected text**, so the suggestion cannot go stale. The migration tool applies the same corrections mechanically.

| Found | The message shows (generated) |
|---|---|
| `final_contract: ...` or `output_fields: ...` | removed: end the step list with `{action: polars_select, exprs: [sample_id, value_col]}` (the columns in this order) |
| `steps: [{action: polars_join, ...}]` (a flat list) or the container `steps: {tier1: [...]}` in a join | `tier1: {steps: [{action: polars_join, ...}]}` |
| `output_fields: []`, `wrangling: []` or the container `wrangling: {tier1: ...}` on a schema | `tier1: {steps: []}` |
| `tier1: [...]` (a tier written as a list) | `tier1: {steps: [...]}` |
| `spec: {...}` on a plot entry | the content written in the entry itself (no `spec` key) |
| `tier2: {steps: [...]}` (one list of steps, the form before named places) | `tier2: {<name>: {ui_label: ..., from: <this table>, steps: [...]}}` (F02) |
| `ingredients: [{dataset_id: A}, {dataset_id: B}]` on a joined table | `from: [A, B]`, the ids in the same order (F02) |
| `target_dataset: X` on a plot | `from: X` (F02) |
| `tier3` or `steps` on a plot | the steps moved into a named place of the table the plot reads (a named T3 when that table has a named T2, else a named T2), and `from:` set to it (F06) |
| a wrapper line `input_fields:` inside the included file | remove the line and its indentation; the file holds the fields themselves |
| `sample_id: categorical` | `sample_id: {type: String}` (and `categorical` itself is refused (FD02) with three suggestions (`rules_data_analysis_recipe_structure.md` section 9)) |
| a repeated key | names the key and both lines; remove or rename one |

### 5.2 Identical keys `[verified]`

A key must be unique **inside one mapping** (ADR-041). The same slug in different mappings is normal: `sample_id` is in the `input_fields` of every table and in every row of a long table. The real hazards are:

1. **A repeated key inside one mapping:** PyYAML keeps the last silently (T10). This holds at any depth, including a `mapping` parameter: `{a: x, a: y}` silently drops a rename.
2. **A column name in both tables of a join that is not a join key:** the engine calls `lf.join(...)` without a suffix (`joins.py:56-58`), so Polars renames the second column to `name_right` without a message; `QC_Reads_Anchor` has `total_reads_right` today. The join keys themselves are the key family and are fine. Check **J08** (DEC19); it needs the recipe graph. `QC_Reads_Anchor` will fail the checker until it is fixed in its migration.
3. **Steps** repeat actions (a table has three `join` steps), so ordered logic cannot be keyed by the action name; it stays a list and a step that needs a name carries an `id` (7.5).

## 6. Fragments and comments

### 6.1 Fragments (`!include`)

- `key: !include 'path/to/file.yaml'` puts the content of the file exactly where the key is. The path is relative to the folder of the recipe `[CODE, config_loader.py:55; nested includes use the same folder]` and **must stay inside the project**: no absolute path, and the resolved path lies under the project root, the nearest ancestor of the recipe with a `pyproject.toml` (else the recipe's folder); a caller may name another root (`ConfigManager(..., include_root=...)`). The shipped Abromics recipe includes a fragment of `assets/ref_data/` from `config/`, so "inside the recipe's folder" would break it; section 15, check T11.
- **The fragment holds the value itself, with no wrapper key** `[DECIDED, ADR-041 point 3]`. A file whose only top-level key repeats the key it is included under is refused with "remove the wrapper line" (T13). The loader's earlier silent removal of a wrapper was a compatibility default that ADR-041 prohibits; built state: T13 in `recipe_loader.py`.
- **Where an include may sit** (DEC50, DEC51, D-1452): at `tier1` (`tier1: !include f.yaml`; the file holds the tier's own keys `data_engine` and `steps`), at a named place (`tier2: {<name>: !include f.yaml}`; the file holds the WHOLE place: `ui_label`, `why`, `from`, `data_engine`, `steps`; for example `hits_by_gene_count` of `testing/recipes/1_test_data_ST22_dummy.yaml`), at the plot entry (`p: !include plots/p.yaml`; the file holds the WHOLE entry: `ui_label`, `description`, `comment`, `taxonomy`, `from`, the plot content, and an optional first line `plot_engine`), in `input_fields`, `source` and the other values as before. A file that holds two tier keys under one tier key (the old fragment of the table, which started with `tier1:` and was included as `wrangling:`) is refused with a message that says to write each tier as a key of its own; no script is named (in a checkout of the repository, `assets/scripts/migrate_recipe_engine_keys.py` splits it into one file per tier).
- A missing file is an error naming the file (T02).
- **Basename mirroring and the folders of a large recipe** (the rule file `rules_data_analysis_recipe_structure.md` sections 1 to 3 and 8; no ledger line found, the rule is an older project rule). A recipe over about 150 lines, or with more than 3 data sources, puts its `!include` files in a folder with the exact basename of the recipe, next to it (`main.yaml` and `main/`). A small recipe may stay in one file. Inside the folder the files are sorted by keyword: `input_fields/` (the raw schemas), `wrangling/` (one file per tier 1 of a table, holding `steps` and an optional `data_engine`, included as `tier1: !include <file>`, and one file per named place, holding the whole place, included as `tier2: {<name>: !include <file>}`), `assembly/` (one file per join block), `plots/` (the whole plot entries of `analysis_groups`). There is no `output_fields/` folder. The structural reference recipe is `testing/recipes/1_test_data_ST22_dummy.yaml`; a change of its layout is reflected back into this rule. The standalone reference with one example per element is `docs/appendix/data_analysis_recipe_structure.yaml`.

### 6.2 Comments `[DECIDED, DEC07]`

| What | Form | Rule |
|---|---|---|
| A YAML comment | `# any text`, on its own line or after a value, in a recipe or fragment | **Free, anywhere, never refused.** It is not a key: the loader drops it, the checker never sees it. **Any tool that edits a recipe or a fragment keeps every comment** (a text-level edit or a round-trip library, never `yaml.dump`); a test per writer checks it. The ST22 recipe has 150 comment lines that explain defaults and why a column is kept |
| A `comment` key | `comment: text`, optional, on `info`, a schema, a join, a group, a plot entry, **every step and every layer** | The author's note of **intent: why, not what**. Read by people, never executed, never passed to an action or to the plot engine. It is not the `description`: the description says what the element is; `comment` says why. `CODE` for steps, layers, groups, plots (BP-COMMENTS-1, ADR-082 Q4, ADR-083) |

## 7. The elements

Columns: R required, o optional, a advice (never blocks).

### 7.1 `info` (the recipe's own card)

| Key | | Meaning |
|---|---|---|
| `ui_label` | a | the name of the recipe: the HOME banner and the lists show it; without it the file name is shown and the checker gives an advice (I01; D-0410, D-0470). Was `display_name`, then `label` |
| `description` | a | what the recipe answers, for which population, from which data (section 13) |
| `subtitle` | o | a free key like the others of `info`: the Info panel shows it, the HOME banner does not read it (D-0482) |
| `contact` | a | who to call when the recipe fails; the load gate shows it (ADR-094) |
| `source_url` | (gallery: R) | PROVISIONAL (D-0937): the page the method of a Gallery example came from (the link of its "Inspiration & Resources"); the Gallery shows it as "Method source". Eve confirms the reading. Free key elsewhere |
| `version` | o | text; the author's own version |
| `comment` | o | the author's note (6.2) |
| any other key | o | free-form, displayed in the Info panel, never executed. This is the only free-form block of the format |
| `audit_of` | (audit only) | the id of the original recipe, written by the APP in the audit recipe HOME builds in memory (no export writes it), never by hand (section 7.9). It is legal only in the profile `audit`, a session's: the recipes folder and BLUEPRINT refuse it (AU05, D-1290); the check judges the value (I04: text, the form of a recipe id, not the recipe's own id); the Gallery profile refuses the key (GP07). The audit recipe keeps the plot ids of its original, which is no clash: a plot id is unique per recipe (D-0771, D-1168; the set check X5 and its exemption of a named copy are removed, 2026-12-11) (D-0328, D-0339, D-0354; PROVISIONAL form) |

### 7.2 `entity` (optional)

`noun` (R, the unit in the singular), `plural` (R), `population` (R, the id of the table with one row per unit). Checks: the id exists and that table carries an entity key (7.4). Without `entity` the software says "entities" and never guesses from column names. `[DECIDED, 5a-17]` A word is shown as the recipe writes it: at the start of a title only a first word without a capital of its own gets one ("mRNA" stays); where the screen cuts a long word (the right panel, the trial panel, the line under a figure), the full words are on hover. A file (the report, the notes files, the audit log) gets the word in full, since its reader has no hover text.

### 7.3 Schema (`data_schemas.<id>`, `additional_datasets_schemas.<id>`, `metadata_schema`)

| Key | | Meaning |
|---|---|---|
| `ui_label` | R | the name of the table or the join (was `label`; D-0468) |
| `why` | o | one line: why this table exists; the lineage shows it (D-1424; the key name is PROVISIONAL) |
| `description` | a | the grain (what one row is), the entities, what the recipe already removed, how missing values are treated |
| `comment` | o | the author's note |
| `source` | R | `{type}`; `type` is `local_tsv` or `local_parquet` (D-1000: how the file is read stays in the recipe). A recipe names no data file (D-0967, slice W5): a `path` is refused (S05). The file of a table is named in the example-data file of the template (`<template id>.data.yaml`, D-1022) or comes into a session by an upload or a pipeline's file; nothing looks for a file by the table id or a path (D-0968) |
| `null_values` | R | list of texts that mean "missing" (`[]` allowed): read as text, these become null, then the dtype is applied (DEC28) |
| `strip` | R | `true` or `false`: strip whitespace of text before the null words are applied |
| `completion` | R where an entity id is declared | `{marker, meaning}` (D-0574, D-0586, D-0613 and the owner's words of 2026-11-24; PROVISIONAL form, built 2026-11-24): required on every table of `data_schemas` and on `metadata_schema` that declares an `is_entity_id`; refused on any other table (E07) and on a table of `additional_datasets_schemas`. `marker` is the name of the yes/no column the app adds (true on an added line); the written convention is `<table>_not_in_original_data` for every table, the metadata included (`metadata_schema_not_in_original_data`), and the check does not enforce the pattern. A marker that cannot be used (not a column name, already a field of the table, or the marker of an earlier table) is not refused: the app chooses a valid unique name the same way every time (the written name with each character a column name cannot hold written as `_`, an `m_` first when it starts with no letter, then `_2`, `_3` until free) and says so as the advice E06 (D-1347; the reading of the choice is PROVISIONAL). `meaning` is a FREE SENTENCE written by the recipe maker, specific to the table: what an added line means for THIS table; the check refuses a missing or blank sentence (E05) and does not judge the content. The app's own fixed words for an added line (log, export, warning) are `missing in original table`. See "Completion of the ids" below |
| `input_fields` | R | mapping `column slug -> field` (7.4); `{}` means no contract; **only the declared columns are read** (DEC24) |
| `tier1` | R | the first tier (7.5): a mapping with an optional `data_engine` (first key) and `steps` (the list); `[]` and a list are refused |
| `tier2` | o | the named places of tier 2 (7.5.2), by id: each reads the tier 1 of this table and is built whether a plot reads it or not (DEC16, D-1365); a joined table reads the tier 1 of its tables, never a named T2 |
| `tier3` | o | the named places of tier 3 (7.5.2), by id: each reads a named T2 of this table (D-1470) |

`metadata_schema` names its id column (`is_entity_id: true`, S13, D-1878).

The three sections share one id space; a repeated id is refused: S02 for two schemas (`recipe_check.py`, `schemas`), X1 for a table and a join (`recipe_check.py`, `joins`), N02 for a table or join and a named place (`recipe_check.py`, `clash`). The named places of a schema are built whether a plot reads them or not (DEC16, D-1365); a joined table reads the tier 1 of the tables of its `from:`, so a named T2 of such a table is that table's own result (S12 says so). The keys `fields` (alias of `input_fields`), `info:` and `output_fields` are refused, and so is the container `wrangling` (removed 2026-11-17, DEC50: write `tier1`, `tier2` and `tier3` directly in the schema), and so is `from:` (F10: a source table reads its file, D-1515).

**Missing values** (D-0035, DEC28). Polars has no `NA`: it has `null` (a missing value, any type) and `NaN` (a floating point value, larger than every number in comparisons, not null); R's `NA` is Polars `null`; the text `NA` in a file is a string. Polars' own reader turns an empty field into null by default; the ingestion switches that off, so that an empty cell, like a quoted `""`, is an empty text and is null only when the recipe names `""` (D-1855): the app never decides what empty means, and a result is not changed by a rule the recipe does not state. A column with empty cells whose list lacks `""` is named in a warning (HOME, BLUEPRINT; words PROVISIONAL). The recipe therefore says in each schema which texts mean "missing" (`null_values`, `[]` allowed) and whether text is stripped (`strip`); the reader reads text, applies them, then casts, and a field may override both. There is no hidden default list: a hidden list would turn identifiers and free text into missing values (`NA` is the ISO code of Namibia) and a later `!=` or `not in` filter would drop those rows. The migration wrote the 14 texts of the old hidden list into the `null_values` of each schema, so no table changed when the default was removed (the maker may shorten the list per schema or per field; D-0039 DEC43). The documentation warns the recipe maker (task DOC-MISSING-VALUES-1, with the Namibia example).

**A Parquet column that already has a type** (built; how it is compared is PROVISIONAL). There is no text to read. A text of `null_values` names the cells that hold the value it writes, compared in the column's own type (a date or time word is read with the field's `format`); a text that writes no value of that type (`NA` in a number column) names no cell and is no error. The declared type must be of the same kind (numbers for numbers; a column of numbers, dates, true/false values, lists or bytes declared `String` is refused: the app turns nothing into text), and a value it cannot keep is refused. One exception: a decimal number declared `Float32` (or `Float16`) is rounded to it, as in a text file, and a very small one becomes 0.

**Completion of the ids** (D-0572 to D-0599, D-0613; PROVISIONAL form, built 2026-11-24). The recipe holds only the `completion` block and the `is_entity_id` marks; the PROCESS (which tables take part, what an added line holds, the three checks of the ids, the log, the cache key) is in the data engine document (`rules_data_engine.md` "Before Tier 1" until it is rewritten; the code is `libs/utils/src/utils/id_completion.py`). What the recipe must state: every table of `data_schemas` and the metadata that declares an `is_entity_id` has `completion: {marker, meaning}`; `marker` is the name of the yes/no column the app adds (true on an added line), by convention `<table>_not_in_original_data`, the metadata included; `meaning` is one sentence of the recipe maker about what an added line means for the table (never judged, required, E05); the block is refused on a table that declares no entity id and on a table of `additional_datasets_schemas` (E07). The marker column is a normal column from tier 1 on: a `polars_select` that lists a fixed set of columns drops it unless it lists it. A metadata FILE does not repeat an entity id (a data-check refusal of the FILE, never of the recipe; D-0775, D-0828). A joined table that brings in the metadata names the data table first in its `from:` and joins the metadata with `polars_join`, `how: left`, in tier 1 (J16, D-0586, D-0633); the metadata is declared only when the recipe has another table of data (S10, D-0636, D-0637) and some joined table lists it (S11, D-0773, J17). The id log is one file per session, `<app folder>/SPARMVET-VIZ_APP/logs/id_logs/<session id>.id_log.yaml` (D-0748, D-0894, D-0725, D-0982, D-0983; section 21 Settled; the process is the task CONSOL-DATA-ENGINE).

### 7.4 Fields (`input_fields.<slug>`)

| Key | | Meaning |
|---|---|---|
| `type` | R | a Polars dtype name that a text file can hold (below) |
| `categories` | o | the levels of an `Enum`, in order (required for `Enum`; it also fixes the axis order of a plot, the legend and the order of the segments of a stack. An order with a meaning is set here, on the column (D-1329): a `scale_*_discrete` `limits` changes legend and colours but does not reorder a stack. Missing values of such a column come last, D-1326) |
| `scale` | R for `Decimal` | the digits kept after the point (item 417, Eve 2026-12-23; FD08). A value with more digits is refused by name when the file is read; nothing is rounded |
| `description` | O | what the column of the file means, for the reader; shown when pointing at the column (D-2016); part of no key of a stored table (FD09) |
| `precision` | o | for `Decimal`: the digits in all, 1 to 38 (38 when absent); a value that does not fit is refused |
| `format` | R for `Date`, `Datetime`, `Time` | how the text is written in the file, for example `%Y-%m-%d` or `%d/%m/%Y` (item 409, Eve 2026-12-23; FD07). Nothing is guessed: the reader refuses a date column without it. A format that can never give the year, month and day (a Time: the hour and minute) is refused. `%y` (two digits, read as 1970 to 2069) is allowed when written. Reading also refuses a date that `time_unit: ns` cannot hold (outside 1677 to 2262; it was read as another date) and a number too large for a Float column (`1e400`; `inf` written as text is read as before). Reading refuses a year before 1000 that the text does not write with four digits (`03/04/24` under `%Y` would be the year 24). |
| `time_unit`, `time_zone` | o | for `Datetime` |
| `original_name` | o | the column name in the file when it differs (exact match); shown in Blueprint |
| `is_entity_id` | o | `is_entity_id: true` marks the column that identifies the entity (on the demo, the sample). It is the column used to join a table with the metadata and to find the entity's rows, for example to remove an entity from the analysis. If its values are unique in the table, it is also the key of the table: one row per entity. If its values repeat, the table has several rows per entity (a long table, for example one row per sample and gene). The column then refers to the entity, and a row is identified by the entity id together with the other columns that distinguish the rows. (D-0562, D-0567; renamed from `is_entity_key` on 2026-11-23, refused with the new name) |
| `null_values`, `strip` | o | override of the schema's setting for this column |

**The type** (DEC27). The type is read from Polars, not from a list of ours: the allow-list is the set of Polars dtypes that the installed Polars can read from text with the CSV reader, produced by a probe test that tries every dtype on sample text (R9), so a Polars upgrade shows what changed. The declared dtype is given to the reader (`schema_overrides`), which fails strictly and names the value: a `String` `2022.0` into `Int64` fails ("could not parse `2022.0` as dtype `i64`"). A plain `cast` from text does **not** work for `Boolean`, `Datetime`, `Time`, `Duration`, `Decimal` (run on Polars 1.40.1), which is why the type is handed to the reader. `Enum` needs its levels, `Decimal` its precision. A `Categorical` key does not join with a `String` key: the join fails loudly (`SchemaError`, verified), never silently. A TSV column whose cells are all whole numbers is read as `Int64` by Polars on its own; the declared type makes that a choice written in the recipe. Old names (`numeric`, `utf8`, `integer`, `int`, `i64`, `float`, `string`, `character`, `categorical`) are refused with the replacement named; `categorical` is refused (FD02) with three suggestions (`rules_data_analysis_recipe_structure.md` section 9). Run A rewrites the shipped recipes (the tables do not change; ingestion made `categorical` a String). History that matters: four type lists disagreed (rule file, user docs, `ingestor.py:162-170`, `MetadataValidator.DTYPE_MAP`); `utf8`, `boolean` and `i64` were not cast by the ingestor; 4 fixtures declare `i64`.

### 7.5 Steps, tiers and step ids

- A **tier** is its own key of a schema or a joined table: `tier1`, `tier2`, `tier3`. `tier1` holds a mapping with an optional `data_engine` (first key; see DEC53) and `steps`, the list; an empty list means "equal to the previous node". `tier2` and `tier3` hold named places (7.5.2), each with its own `data_engine` and `steps`. A tier with no place equals the tier before it (T2 = T1, T3 = T2), so every table has a T1, a T2 and a T3 as data (D-1470, D-1492). `tier1` is required in a schema and in a join; a tier key inside another tier, a list in the place of the mapping and any other key are errors (S06, J07). A plot holds no tier (F06). The container `wrangling` of a schema, `steps` of a join and `steps: {tier3: [...]}` of a plot entry (before 2026-11-17) are refused with the new form (DEC50). `[DECIDED, 5a-15, amended D-0250, D-1452]`
- **The engine of a tier 1 or a named place** is its own `data_engine`, else the recipe's `data_engine`. The checker refuses a step that belongs to another engine than the block it is written in (EN02, DEC53). Today the only data engine built is `python-polars`.
- A **step** is a mapping with `action` (a registered name), exactly the parameters in that action's `ui_schema.params`, and optionally `comment`, and `id` when the app wrote it (below); neither is a parameter and neither is passed to the action. A missing required parameter, an unknown parameter and an unknown action are errors with a did-you-mean by spelling.
- **Renames and late names need no alias** (verified by running the real orchestrator, `test_column_names_through_the_steps.py` in `app/tests/`, since removed in `8f2dfe7d` when the app tests followed format 1): steps run in order and each sees the table the previous step left; a rename in a schema's tier 1 is seen by the join's steps and by its named places; a column that exists only after a join is seen by the next step and by the named places of the joined table. The only declarative rename is `original_name` on an input field.
- **No guessing between spellings of a parameter** (DEC14). Today the wrangler looks for "which columns does this step work on" in six spellings, expands `@category`, checks the columns exist and **writes the result back into the step as `columns`** (`data_wrangler.py:132-147`); a join's steps go through `DataAssembler`, which resolves none (`filter_gt column: score` there changes nothing). What goes is the guessing and `@category`; the presence check stays, reading **the parameters that the action's own schema declares as column selectors** (71 parameters in 59 of 65 actions). Both paths then **fail** on a missing parameter and name the right one (ST03). 14 steps in 10 recipe files rely on a wrong spelling today. One rule set for the checker and the engine: `utils.ui_schema.step_problems(action, spec, schema)`; the keys every step may carry are `action`, `id` (audit profile only) and `comment`.
- The join actions (`polars_join`, `polars_join_asof`, `modif_join_where`: `utils.action_names.TIER1_ONLY`) only in tier 1 (ST05). `how` is required (DEC34).
- `'on'` is quoted (and so is every YAML boolean word used as a key: `on`, `yes`, `no`, `true`, `false`, the list of `docs/appendix/data_analysis_recipe_structure.yaml`; the check T07 reads `on`). An unquoted `on:` becomes the boolean key `True`; today the loader repairs it with a printed warning (`config_loader.py:18-41`). It is an error (T07).
- Formulas (`polars_with_columns` values, plot function strings) may use only an allowed list of Polars operations (section 15).

**Step ids: written by the app, not by authors** `[DECIDED, DEC18]`. Steps stay lists. A step has no name in the author's recipe: nothing in a recipe refers to a step. The key exists for one reason: the audit mode inserts steps into the audit copy of a recipe and must be able to **mark** them, to **remove or undo exactly those**, and to open the right node popup. So a step the app inserts carries `id: audit_<unique suffix>`, and the invariant "the copy minus its marked steps equals the original" compares those ids.

```yaml
tier1:                                    # the tier 1 of the joined table Combined (section 1), in its audit copy
  steps:
    - action: polars_join                 # the author's step: no id
      right_ingredient: Quality
      'on': [sample_id]
      how: left
      maintain_order: left_right
      comment: reads quality and assembly quality side by side
    - {action: polars_select, exprs: [sample_id, reads, country]}
    - id: audit_7f3a9c1e_1                # inserted by the audit mode, with its reason
      action: modif_filter
      column: country
      op: eq
      value: Norway
      na: remove
      comment: only the Norwegian samples are studied; 2026-12-13
```

Rules: (1) `id` is accepted only as the audit id of an audit step in an audit recipe (profile `audit`, a session's; any other profile refuses it, AU05); it is text and unique in the recipe (ST08). (2) `id` is **not part of the hash** (a mark must not rebuild a table); the order is. The `comment` of an audit step is left out too. A note (`comment`) of an author's step or table and a display name (`ui_label`, `description`) of a table DO enter the key of the stored table and rebuild it (D-1683); the `ui_label` and `description` of a STEP do not (D-2050, D-2063, which narrow D-1683), because a production recipe is made once and rarely edited, so the extra rebuild is acceptable. **As built (2026-11-20):** the marked audit steps are taken out of the definition of a table and their operations enter the audit parts of the key without `id` and `comment` (`table_keys.py`); the `comment` key of an ordinary (author's) step enters the key of the stored table, as decided (D-1683; read: `table_keys.py:161` removes no `comment`). (3) The list is the order, so nothing depends on the order of a mapping. (4) Error messages name a step by its place ("step 3 of `tier1` of `QC_Reads_Anchor`, `polars_join`"), never by an id the author did not write. **Built (D-0321, D-1280; 2026-12-12):** the number at the end of an audit id counts the order in which the steps were created in that audit (D-0321); the audit step is a plain step at the end of the `steps` of its place (a tier 1 or a named place) and carries its reason in `comment` (D-1280; the second list `audit_steps` with `audit_comment` is gone); the audit step is told apart from the author's by its audit id, never by the list it is in; the key of a table reads the author's steps and the audit operations apart (`table_keys.py`; an audit step that stands before an author's step is refused, ST16, D-1294, so the key holds no position). The example above is the form of the audit copy (`libs/utils/src/utils/audit_copy.py`) and of the audit recipe of an export. Why not the action name as the key: a table repeats actions (11 of the 74 non-empty step lists repeat one; `QC_Reads_Anchor` has three joins). A dictionary of ids was rejected: silent duplicates, sorted hashes and sorting writers become real for every step, and 148+ steps would migrate.

**Heading and sentence of a group of steps** (item 579; words PROVISIONAL). A step may carry `ui_label` (a heading) and `description` (a sentence), written on the FIRST step of a group; the group runs to the next step with a `ui_label`, inside one step list (never across an include, a tier or a named place). Steps before the first heading are shown one by one. Both are text that is not empty (ST24); a `description` needs a `ui_label` (ST25); an audit step holds neither (ST08). The app shows them and writes no words of its own into them. They are not part of the key of a stored table: changing only them builds nothing again (D-2050, D-2063, which narrow D-1683). Before an export, when they changed since the last check, the app builds the tables again, stops, says the old and the new text, and exports at the next press (item 649).

**Explanations of columns** (D-2016, D-2017, D-2019, items 645, 649; words PROVISIONAL). A step may carry `column_descriptions: {<column it makes or changes>: <what it means>}` (ST26, ST27); an audit step holds none (ST08). A source column is explained by the `description` of its field. They are words for the reader: not part of the key of a stored table, told before an export and in the notice of a changed template like the headings. `utils.column_notes` gives the lines said of a column of each place (explanation, the file or the making step, the header in the file when it differs, "The name comes from the data"); no screen shows them yet.

### 7.5.1 Action names, defaults and the registry `[DECIDED, D-0036, D-0037, DEC31 to DEC42]`

Why: stay aligned with Polars so that a recipe reads like the Polars code and a reader can tell at once what is Polars and what is ours.

| Class | Name | Registry `polars` | Meaning |
|---|---|---|---|
| Polars call | `polars_<name>`, the method with its namespace written in the name (`polars_str_replace_all`, `polars_dt_truncate`, `polars_list_join`; the rule is `<namespace>_<method>`, because `str_replace_all` is not an identifier in Polars) | `exact`, `wrapper` | exactly the Polars call: all Polars parameters, Polars names and defaults. `wrapper` = applied through `with_columns` with an optional target column. The equality test (below) proves it |
| Modified | `modif_<name>` | `modified` | a Polars idea with another parameter or default, or an own vocabulary (`modif_filter`); the difference is in the description, no behaviour is hidden |
| Composite | `step_<name>` | `composite` | several Polars calls; simple, unambiguous, documented, every switch an option |

**Rules.** (1) The registry field and the prefix say the same thing; a registry test fails when they disagree (one source, one reading aid); `wraps` stays: it names the call for the equality test and the help panel. (2) **Equality test:** for each `polars_` action, call it with the Polars parameters on a probe frame and compare with the direct Polars call named by `wraps`; an action that fails cannot be `polars_`. (3) **No hidden choice (DEC33):** a registry test checks that for a `polars_` action every parameter of the wrapped call is exposed and its default equals the default in `inspect.signature` of the `wraps` target (or it is required); for `modif_` and `step_` a default is allowed only when the parameter is "off when absent"; every other behaviour parameter is required. Applied: `na` on every filter; `seed` and `n` or `fraction` on `polars_sample`; `decimals` on `polars_round`; `characters` on `polars_str_strip_chars` (null means the Polars default, whitespace: `step_problems` counts null as missing, so the parameter cannot be required; the migration writes the explicit characters, `' \t\n\r"'`, where the old `strip_whitespace` also stripped quotes); the regex of a pattern selection as the maker writes it (the anchors `^...$` are written, not added); the separator of a split; the cast of a division; the many-to-one of a value replacement as a visible choice. (4) **Parameter names:** in a `polars_` action the Polars names (`subset`, `by`, `on`, `exprs`); in `modif_` and `step_` actions and in the audit vocabulary the one name per role (DEC15); the did-you-mean knows both and the message says which name the action wants. (5) **Differences that existed only for determinism** (ADR-090: `sort` stable, `unique` keep first, `sample` seed 0 and fraction 0.1, `join` how `left` and order `left_right`) are required parameters (DEC34); run A writes today's value into every step. (6) **Old names:** `legacy_keys.py` gets one entry per old name (about 44) naming the new one; old names are refused, never mapped. (7) A reference to a table by id (`right_ingredient`) does not stop `polars_join` being `polars_` (R8). (8) A display `label` per action keeps the Blueprint list short.


**Where the old protection goes.** `keep_columns` and `drop_columns` protected the primary keys, `keep_columns` put them first and `drop_columns` ignored a missing column. None of that is in `polars_select` and `polars_drop` (DEC26, DEC37): the audit mode offers no drop of a key (old UI contract 12g.3, now `spaces/HOME.md` sections 8, 11, 13), and a recipe that drops a join key fails at the join with the engine's own error. Run B writes the explicit `polars_select` so the table stays identical and lists every `drop_columns` that named a missing column or a key: such a step never did what it said.

**Facts that justify the rules** (evidence): `is_in` and `not_in` filter rows where Polars returns a mask; `value_counts` returns a frame where Polars returns a struct column; `coalesce` overwrote its first column; `percentile` was `rank` divided by the row count; `rename` had two forms and a duplicate; `sort`, `sample`, `join`, `unique` had defaults that differ from Polars; `strip_whitespace` also stripped double quotes; `select_by_pattern` added the anchors.

### 7.5.2 Named places: named T2 and named T3 `[DECIDED, D-1419, D-1428, D-1429, D-1451, D-1452, D-1463, D-1470, D-1515]`

`tier2:` and `tier3:` of a schema or a joined table hold NAMED places, written inside their table (D-1452): a mapping of place id to place. A table may hold several named T2s and several named T3s (D-1429). Element `named_t2` and `named_t3` of `recipe_spec.yaml`:

| Key | | Meaning |
|---|---|---|
| `ui_label` | R | the readable name, shown wherever a place is picked (HOME shows `T2: <ui_label>` and `T3: <ui_label>`, D-1461); missing or blank: F07 (D-1451) |
| `why` | o | one line: why this place exists; the lineage shows it (D-1424; the key name is PROVISIONAL) |
| `description` | o | what one row of this place is |
| `from` | R | a named T2: the id of the table it is written in (it reads that table's tier 1, D-1515); a named T3: a named T2 of the same table (D-1470). Missing: F01; not a place of the recipe: F03; another kind: F05 |
| `data_engine` | o | the engine of this place; else the recipe's (DEC53) |
| `steps` | R | the steps, at least one (D-1419): a place with no steps is not written (F08); the tier then equals the one before it |

Rules. (1) A place id is an id of the one name space of the recipe: tables, joined tables, named T2s and named T3s together (D-1463; N01, N02); `steps` and `data_engine` are reserved words, never a place id (F09). (2) A named T3 exists only on a table that has a named T2: no level is skipped (D-1470, F05), and there is no T4 (D-1428). (3) A joined table reads the tier 1 of its tables, never a named place (D-0344, F05); a step at a named T2 of a source table does not reach a joined table that reads that table (S12 says so). (4) A place no plot reads is valid: it is a result, built and exported (D-1430, D-1503). (5) Two plots may read one named T3 (D-1419, D-1466). (6) No place reads itself (F04). (7) A place may be written in its own file: `tier2: {<name>: !include f.yaml}`, the file holds the whole place (6.1).

**Where a step goes** (authoring rules; the check cannot tell who a step is for, so none of these is a check). A step for one plot goes in the place that is empty before the plot: a named T2 when the table has only its tier 1, a named T3 when it has a named T2 (D-1450). A step several readers need goes, written once, in the lowest place they all read (D-1428, D-1467, D-1469). When plots share a step and each also needs steps of its own, each plot gets its own named T3, the shared steps are written again in each, and the place says why in `why` (D-1615; the ST22 places `multiresistant_per_country` and `multiresistant_per_source`). Rule of thumb for the recipe maker: when all plots descend from the same place and nothing else depends on it, the steps are done once at that place (D-1615). Two joined tables with the same first steps are merged where possible, never forced (D-1462).

**The place "steps for this plot"** (D-1514, D-1612). Only the audit writes it, in an audit recipe (profile `audit`): a place under `tier3:` of the table, beside the named T3 it reads, with its own id (`audit_for_<plot id>`, a number added when the id is taken; `utils.audit_place_id`; the spelling and the label "steps for this plot" are PROVISIONAL), a `ui_label`, a `from:` that names that named T3, and audit steps only. The plot's `from:` names it. The audit makes it only when the plot reads a named T3 that another plot also reads and the step is for this plot only; otherwise the step goes to the place the plot reads, or to the empty tier before it (D-1456; `utils.step_for_one_plot`). The check F12 accepts exactly that shape; in the profiles `run`, `build` and `gallery` the id is refused (AU05). A plot entry never holds steps, also in an audit recipe.

### 7.6 Joined table (`joins.<id>`), a collection built from source tables

| Key | | Meaning |
|---|---|---|
| `ui_label` | R | the name of the table or the join (was `label`; D-0468) |
| `description` | a | what one row is, which tables are combined and how, what is removed, what a missing value means here |
| `comment` | o | the author's note |
| `why` | o | one line: why this joined table exists; the lineage shows it (D-1424; the key name is PROVISIONAL) |
| `from` | R | list of source table ids, at least one; **the first is the base**, the others are joined onto it, so the order changes the rows (D-1454). Only source tables (D-0344): a joined table or a named place there is F05; a name written twice is J04; missing: F01; the old `ingredients` is F02 |
| `tier1` | R | the first tier (7.5, DEC50): `data_engine` (optional) and `steps`; the last step of `tier1` is the published columns (`polars_select` or `polars_drop`, DEC23) |
| `tier2`, `tier3` | o | the named places of the joined table (7.5.2); built whether a plot reads them or not (D-1365) |

`output_fields`, `final_contract`, `labels` or `info` on a join are refused (the message names `polars_select`, the step that names a column, and `description`), and so is the container `steps` (removed 2026-11-17: write `tier1`, `tier2` and `tier3` directly in the join). Each `right_ingredient` (the join step's own key, kept) is one of the tables of the join's `from:` (J05); `on`, or `left_on` with `right_on`, names the key (not both). The orchestrator's silent fallbacks go: an unknown collection falls back to the first join (`orchestrator.py:198-206`) and a join without tables uses all schemas (`orchestrator.py:224`; line numbers of 2026-11-13, not re-read).

### 7.7 Analysis group and plot entry

`analysis_groups.<group id>`:

| Key | | Meaning |
|---|---|---|
| `ui_label` | R | the name of the group: the tab in HOME and the `##` heading of the export report (was `label`; renamed 2026-11-17, DEC52) |
| `description` | a | the question the plots of the group answer |
| `comment` | o | the author's note |
| `plots` | R | mapping `plot id -> plot entry`; at least one in profile `run` |

The fallback "label, else description, else id" goes (removed 2026-11-23, D-0409): a group is named by its `ui_label` and nothing else. The order of the groups is the tab order `[DECIDED]`.

**The group id** (`analysis_groups.<group id>`; rule file `rules_data_analysis_recipe_structure.md` section 8). Letters (including æ, ø, å) are allowed in every id and name (D-1279, D-1286). The key is free text as the recipe writes it, DECIDED (D-1305, 2026-12-13, which replaces D-1286 for group ids only; table, join, plot and recipe ids are unchanged; every `ui_label` is free text too; the shipped recipes write `Quality Control`, `AMR Integration`, `Cat`): spaces, emoji and punctuation are allowed; the check N01 refuses only a character no file name may hold (`< > : " / \ | ? *` and control characters), a space or dot at the end, a name Windows reserves and a length over the limits, and N02 two group ids that differ only by capitals or by the Unicode form. HOME makes the id of every element of the page from the group and plot ids by `utils.portable_names.ascii_token` (`_bid`, `app/handlers/home_theater.py`): ASCII, one to one, no hyphen, an id of small ASCII letters is its own token; the user never sees it and the visible names keep their letters. The checker judges plot ids by P03 (snake_case with letters). The token form `X<HEX>X` is DECIDED (D-1310); the stop at start for two recipe files that are one id is PROVISIONAL (question 195). The two older texts that said a group id is snake_case (`rules_agent_role_bioscientist.md` 3-D and `docs/appendix/data_analysis_recipe_structure.yaml`) were corrected with D-1305.

`plots.<plot id>` (snake_case, unique per recipe: D-0771, D-1168; the same id may be used in two recipes, and plots may be reused between recipes, each read from the correct recipe and table; built 2026-12-11: no check across recipes, see X5 below); the order is the sub-tab order `[DECIDED]`. **The entry holds the content of the plot directly; there is no `spec:` key** (DEC51). The keys the checker accepts (`libs/utils/src/utils/recipe_spec.yaml`, element `plot`), in the order where they are present: `plot_engine` first, then `ui_label`, `description`, `figure_caption`, `figure_remarks`, `why`, `comment`, `taxonomy`, `from`, then the content:

| Key | | Meaning |
|---|---|---|
| `plot_engine` | o | the engine that draws this plot; without it the recipe's `plot_engine` applies. A value the app has no library for is refused with "no library for this engine in this app" (T06) |
| `ui_label` | R | the name of the plot: the tab in HOME and the `###` heading of the export report (was `label`; DEC52) |
| `description` | a | what it shows, what is counted, which subset it leaves out |
| `figure_caption` | o | one text, the caption for a publication (D-1961, D-1962). It stands outside the picture. Shown as text only, never as HTML or markdown |
| `figure_remarks` | o | a list of short sentences on how to read the figure (D-1958, D-1963), outside the picture, as text only. Only sentences that stay true (D-1960). Missing or empty list: no remarks |
| `comment` | o | the author's note |
| `why` | o | one line: why this plot exists; the lineage shows it (D-1424; the key name is PROVISIONAL) |
| `taxonomy` | o | classification for the Gallery (section 9); required in profile `gallery` |
| `from` | R | the one place the plot draws: a table (its tier 1), a joined table, a named T2 or a named T3 of any table of the recipe (D-1425); in an audit recipe also the place "steps for this plot" (7.5.2). Missing: F01; not a place of the recipe: F03 |
| `mapping` | R | aesthetic name to column name (PS03) |
| `layers` | R | list of `{name, params, comment}`, at least one geom or stat (PS03) |
| `theme`, `facet_by`, `palette`, `labels`, `guides`, `filters` | o | the other plot content (7.8) |
| `tier3`, `steps`, `filters` | refused | a plot holds no steps: it only draws (D-1426). `tier3` and `steps` are refused with F06, which names the place where the steps belong (a named T3 of the table the plot reads when that table has a named T2, else a named T2); `filters` with P06 |

Any other key is refused (P01). Refused with the new form: `spec` (the content is written in the entry), `target_dataset` and `reads` (write `from:`, F02), `tier3` and `steps` (F06), `title` (the figure title is written in a `plotnine_labs` layer; the report name is the `ui_label`, D-0253, D-0409), `label` (renamed `ui_label`), and the gallery keys `family`, `pattern`, `difficulty` (they are `taxonomy`). The whole entry may be in its own file, included at the entry (`p: !include plots/p.yaml`); the file holds the entry's own keys and no wrapper key (T13).

**Who reads what a plot draws** `[DECIDED, DEC17; D-0343, D-1425]`. The engine, not HOME, reads it: one node, `DataOrchestrator.materialize_plot_table` (`app/modules/orchestrator.py`), reads the place the plot's `from:` names (a table's tier 1, a named T2 or a named T3, each under its own stored key), so the plot, its table and the export read the same table and the plot equals its table; a plot stores no table of its own (D-1426). How a table is keyed and stored is in the data engine document (`data_engine.md`; D-0025, D-0343, D-1473). **Writer:** the audit adds steps at a place (with an audit `id` and a reason in `comment`), never on a plot (D-1456); the author's steps carry none (section 7.9). **`filters` of the plot entry** are refused (P06, built).

**What the tiers are for and how they branch** `[DECIDED, D-1417 to D-1420]` (the engine side: `data_engine.md` section 4.1). The tiers are a convention so that a recipe, which is a kind of code, does not repeat steps or computation: what is common to several results goes in the lowest tier possible, and the steps after it differ (D-1417). T3 is usually the format a plot needs, for example long or wide. The lineage may branch at every tier: T1 into several T2, T2 into several T3 (a "T3 long" and a "T3 wide"), a T3 into several plots (D-1418). A T3 that several plots need is a NAMED branch, and each plot says what it reads, a T2 or a T3; a plot that needs the wide form is not forced through the long one; a T3 exists only when steps are written there (D-1419, which changes D-0539 and D-0063). Tables and plots are chosen independently (D-1420): a table has a named T3 only when steps are written there, and a plot only draws (D-1426): its data steps are in the named place it reads, and the plot holds only its mapping and its layers.

What the format holds, by case (D-1419, D-1450, D-1470; the shipped recipe of each case is in `testing/recipes/`):

| Part | How it is written | Example |
|---|---|---|
| T1 into several T2 | several named T2s in one table, each `from: <the table>` (D-1429); also a joined table with one table in its `from:` (`QA_L50_integer`, `QA_ST_with_NA` of `1_test_data_ST22_dummy.yaml`) | `pairs` and `isolates` of `pairs_with_information`, `cgmlst_hamming.yaml` |
| T2 into several T3, a T3 read by several plots | several named T3s that read one named T2; two plots may write the same `from:` (D-1466) | `multiresistant_per_country` and `multiresistant_per_source` on `one_row_per_sample`, `1_test_data_ST22_dummy.yaml` |
| A plot that needs steps of its own | the steps in the place empty before it, a named T2 or a named T3 written for it (D-1450); the plot reads it | `hits_no_hit_labelled` of `ResFinder`, read by the heatmap |
| A table with no plot | its named places are results, built and exported (D-1410, D-1430, D-1503) | - |
| A joined table of a joined table | not built: a joined table reads source tables only (D-0344); the steps after a joined table go in its named places | - |

**Named places and BLUEPRINT** (D-0063, changed by D-1419 and D-1426). BLUEPRINT may author every named place, the named T3s included; it never writes steps on a plot (D-1426), and its check refuses a named T3 on a table with no named T2 like any other caller (F05, D-1470). Tier 3 is a data step, not the plot recipe (geoms, mapping, theme). Good practice: what several results need goes in the lowest place possible (D-1417, D-1428). The behaviour of the screens is in `spaces/BLUEPRINT.md`.


`info:` on a plot entry (a sentence, 25 times today) is refused: the message says `description`.

### 7.8 Plot specification, layers, `plot_defaults`

The **content of a plot** is written in the plot entry (before 2026-11-17 it was under `spec:`; DEC51). The keys the plot engine reads from the entry (`libs/utils/src/utils/recipe_spec.yaml`, element `plot`, `entry_keys` lists the ones that belong to the app and are not content, `from` among them): `mapping` (R), `layers` (R, at least one geom or stat), `theme`, `facet_by`, `palette`, `labels`, `guides`, `filters`. Everything else is an error (P01), with the replacement of section 12 where one exists (`facet_scales`, `labs`, `coordinate_flip` become layers, issue #66). **`title` is not a key of the plot** (D-0253): the text of the figure (the title, the axis names, the legend names) is written only in the `plotnine_labs` layer (`layers: [{name: plotnine_labs, params: {title: ...}}]`), and the name the report uses is the `ui_label` of the entry (`ui_title` is removed, D-0409). The gallery taxonomy keys `family`, `pattern`, `difficulty` are refused in the entry (DEC21: they are `taxonomy`); 16 of the 17 ST22 plots carried three of the axes only because they were copied from gallery examples on 2026-04-10, and no code reads them from a pipeline plot.

**The theme** (DEC55, D-0256, D-0258). A named theme is a registered plot component (code, a commit and a release; no theme folder, no theme file). A plot with no theme in the recipe is drawn with plotnine's own default (its `theme_gray`): the app injects no default theme. A recipe that wants another look writes `theme` in the plot entry, or once in `plot_defaults`, or a theme layer (the family `theme`: `plotnine_theme_*`, `modif_theme_*`, `step_theme_*`). A complete theme replaces a complete theme; a partial setting (`step_theme_custom`, `step_theme_legend_position`) is added. `effective_run.yaml` records the theme as applied per plot (DEC56).

`mapping`: keys are aesthetic names of the plot engine (`x`, `y`, `fill`, `color`, `group`, `facet_by`, ...); values are column names of the place the plot's `from:` names (the "column exists at that node" check needs the recipe graph, X7).

`layers`: list of `{name, params, comment}`; `name` is a registered component with its prefix, `plotnine_`, `modif_` or `step_` (D-1517; 263 components on 2026-12-20, each with a schema: 196 `plotnine_`, 46 `modif_`, 21 `step_`, counted from the registry); an old name without the prefix is refused with PS04, which names the new one (192 old names in the table of `viz_factory`); `params` are checked against **the component's schema plus the arguments of the wrapped plotnine function** `[DECIDED, DEC09]` (section 8).

Two forms existed for the same thing. `filters` in the entry is refused: a filter is a step of a named place that the plot reads (P06, built). `facet_by` stays allowed at the top of the entry and inside `mapping`; a top-level `facet_by` is to be refused later (DECIDED in the earlier draft; built state not checked), `mapping.facet_by` stays.

`plot_defaults` keys: `palette`, `theme`, `layers`, `random_state` (`libs/utils/src/utils/recipe_spec.yaml`, element `plot_defaults`; a new key needs a ledger line of Eve and a change of `recipe_spec.yaml`, D-1259, D-1260; section 21 Settled). **Removed 2026-11-17 (D-0220, D-0242): `default_font_family`, `facet_panel_spacing`, `legend_position`, `optimisation`.** They did nothing, and a key that does nothing is dead code; the checker refuses each with a tombstone text (PD02: the decision, the date, why, "Fix: remove the key", the rewrite tool, and when the tombstone expires). The font, the legend position and the panel spacing are set through a theme layer in `layers:`; the automatic adjustment of the axis text has no switch of its own: a `modif_element_text` layer for an axis overrides it. `height` and `show_legend` (2 templates) are errors (PD01). The rewrite tool removes the four keys and prints each with its old value and the recipe name (the font is not turned into a theme layer, D-0241).

**The values of `plot_defaults`** (rule files `rules_viz_factory.md` section 6 and `rules_data_analysis_recipe_structure.md` section 10, `plot_config_cascade.md` section 7; the rendering of the cascade and of a palette is the task CONSOL-PLOT-ENGINE).

| Key | Type | Meaning |
|---|---|---|
| `palette` | text | a deployment palette name (defined in `config/palettes.yaml`, loaded at start by the Bootloader; the format is in the header of that file), the built-in `sparmvet_brand`, a viridis name (`viridis`, `plasma`, `magma`, `inferno`, `cividis`) or another matplotlib name (`Blues`, `Set1`): the default for `fill` and `color` of every plot |
| `theme` | text | a registered theme component name (`modif_theme_bw`, `modif_theme_light`, `plotnine_theme_minimal`, `step_theme_dashboard`; the catalogue `themes` of the checker is every component of the family `theme`); without a theme in the recipe a plot is drawn with plotnine's own default (D-0258) |
| `layers` | list | layers added to every plot (a theme layer sets font, legend position, panel spacing) |
| `random_state` | whole number | the one seed of the random layers of the recipe (see the seed rule below) |

- **A plot entry accepts the keys that apply to one plot** (`palette`, `theme`); the order is plot-level `palette` > `plot_defaults.palette` > none (the matplotlib default); a plot-level `theme` wins over `plot_defaults.theme` (L4 over L2 of the cascade).
- **A palette name is resolved at drawing time**: a deployment palette gives a manual scale; a viridis name gives a viridis scale; any other text a ColorBrewer scale; a name unknown to all three gives a warning with the list of the deployment's palette names, never an error of the recipe.
- **Guards:** no scale is injected when the aesthetic (`fill`, `color`) is not in the plot's mapping, or when the recipe already declares a fill or colour scale layer (the family `scale`, aesthetic `fill` or `color`: `utils.component_names.scale_aesthetic`).
- The library never reads `config/palettes.yaml` itself (ADR-011): the registry is handed in.
- An unknown `plot_defaults` key is an error (PD01, D-0033; the older text of the cascade page that says "warning" is superseded); the four removed keys give PD02.

**The seed rule** (D-0056, D-0052; built, wording PROVISIONAL). `random_state` is a whole number, on a random layer and in `plot_defaults`. `null`, the word `random` and other text are refused: PS04 for a layer (`recipe_check.py`, `layers`), PD01 for `plot_defaults` (`recipe_check.py`, `plot_defaults`; `utils.random_layers.is_seed_value`), because the same recipe must give the same picture. A seed is accepted only on a random layer (SEED-HOLDS-1). An exact random layer (`plotnine_geom_jitter`, `plotnine_geom_sina`, `plotnine_stat_sina`; any `plotnine_<name>` placed with `position: jitter` or `jitterdodge`, written as a word or as `position_jitter`; `plotnine_stat_summary` that resamples, that is with no `fun_data` or `fun_data: mean_cl_boot`, and `plotnine_stat_summary_bin` with `fun_data: mean_cl_boot`) is refused when the recipe writes no seed for it (PS04 for the check, the same refusal in the draw; D-1603 and the decision of 2026-12-20; `utils.random_layers.needs_written_seed`). The seed is written in one of two ways: `random_state` on the layer, or once for the whole recipe in `plot_defaults: random_state` (the layer's own number wins; 0 is a seed; a wrong value in `plot_defaults` is told once, PD01, not for every layer). A summary without resampling (`mean_se`, ...) needs no seed. The modified component (`modif_geom_jitter`, ...) brings its own seed and is never refused. The default seed is 0 and every seed that is used is written in the recipe or the audit recipe (D-0056). A random layer that has no seed of its own uses the one seed of the whole recipe, written in the recipe (0 when none is written) and used in the export (D-1275, 2026-12-12; the key `plot_defaults.random_state` holds it, its NAME is an agent's choice, PROVISIONAL); the per-step seed field asked in the same turn stays open (D-0341, parked); a seed fixed in the recipe holds, the app does not overwrite it (D-0052). How a reshuffle is written as an audit step belongs to the plot engine and HOME documents.

### 7.9 Audit recipe keys (the copy of a recipe that holds audit steps)

An audit recipe is a recipe of format 1: it declares `spec_version: 1`, the format number stays 1 (D-0354). **One form (D-1280, 2026-12-12; built, task AUDIT-ONE-FORM):** the audit recipe has ONE form, the same wherever it exists (the copy HOME builds in memory; an export writes no audit recipe file, ES-6): the audit steps are plain steps at the end of the `steps` of their place (a tier 1 or a named place, never a plot: D-1456), each with the audit id and the reason in `comment`. A place the audit makes holds only audit steps: a named T2 or named T3 made for one plot, or the place "steps for this plot" (7.5.2; D-1456, D-1612); the plot's `from:` in the audit recipe names it. An audit recipe is a recipe of profile `audit` (a session's: the working copy, a restore, an import); only such a recipe may hold a step with an audit id or `info.audit_of`. The recipes folder (profile `run`) and BLUEPRINT (profile `build`) refuse both with AU05 (D-1290: the recipes folder holds templates only). The keys `audit_steps` (a second list in a tier) and `audit_comment` (on a step) are removed (D-0329, D-0332 replaced; D-0541 and D-0354 in part): a recipe that holds one is refused with one plain line that names the new form (ST03 for `audit_comment` on a step, and the tier-key check for `audit_steps`; the engine refuses `audit_steps` too, `DataWrangler.tier_steps`). How the audit recipe is made, saved, exported and reopened is in the HOME document, `.claude/design/session_register.md` and `.claude/design/export_specification.md`; this section is what the file may hold. The old wording of the two-list form is read with `git show 1582817ac:.claude/outdated/design/recipe_format_spec_two_list_audit_2026-12-12.md`.

| Key | Where | Meaning | Decision |
|---|---|---|---|
| `comment` of an audit step | each audit step | the reason of the audit step, written by the app as "<reason>; Note at this place: <note>; <day>" (the day only, for example 2026-12-13; no note part without a note; D-1291, D-1312): free text, required, not empty (the checker looks only at the reason being present, it never splits the text) (checked by `audit_copy.add_step`, `integrity_errors` and the checker, ST08); a step with an audit id and no reason is not written by the app and is refused in a file | D-1280 (replaces D-0329), D-1291 |

| `id` of the form `audit_<8 hex>_<k>` | each audit step | marks the step so that it can be found and removed; unique in the recipe (ST08); the key of a table does not contain `id` or a comment (7.5) | D-0329, D-0332 (the audit id stays), D-1280 |
| `info.audit_of` | `info` | the id of the original recipe; written by the app, never by hand; checked as text, the form of a recipe id, not the recipe's own id (I04); refused in a Gallery example (GP07) and, outside the profile `audit`, in the recipes folder and in BLUEPRINT (AU05, D-1290) | D-0328, D-0339, D-0354, D-1290 |
| a fingerprint of what the original does | under `info` | DECIDED: the audit recipe carries under `info` a key that names the original and a fingerprint of what the original does; the name of the key is not decided (`original_content` is the working name); built state not checked | D-0328, D-0339 |

What an audit step may be: a filter (`modif_filter`), a column drop (`polars_drop`), a removal of the rows with no value in one column (`polars_drop_nulls`, `polars_drop_nans`; `subset` names exactly that column; D-1854) or a removal by key; the allowed actions are kept in one place (`utils.action_names.AUDIT_ACTIONS`), so that the list can be widened later (D-0322). A column drop of a key a later join still uses is refused (the rule is `utils.key_drop`, D-0358, D-0371). The rules are applied where the app WRITES an audit step (`audit_copy.add_step`), where it judges an audit copy before it builds (`audit_copy.integrity_errors`, asked by the engine of every audit copy, `refuse_an_unsound_audit_form`) and by the checker on every step that carries an audit id in an audit recipe (ST08: the action in `AUDIT_ACTIONS`, the reason in `comment` not empty, and, when the engine's plan is known (profile `audit`, or a caller that passes `plans`; see the ST08 row), the key-drop rule as AU04 applied it, `utils.key_drop`; D-0358 "by place" is not built, so the behaviour is the one built today). The codes AU02 to AU04 are removed with the two-list form (D-1280); no rule is lost. A hand-edited audit recipe is refused at reopening by its hash (D-0331); built state of that last point not checked. Where the checker applies ST08: profile `audit`, and `run` or `build` with `info.audit_of` (section 3); the codes are in section 11.

**Settled and built (D-1280):** the contract (rule 10 of the export) and the export are right: each audit step is a PLAIN step at the end of its place with the audit id and the reason in `comment`. The two-list form is gone from the checker, the audit copy and `recipe_spec.yaml` (task AUDIT-ONE-FORM, 2026-12-12). The export writes the audit copy of HOME as one file. **PROVISIONAL (agent choice, question 199):** the `comment` of an exported step is the reason, followed by "; Note at this place: <note>" when the place has a note; the day only (D-1312, the local day of the verification) follows, and the full moment and the verification stay in `audit_steps.yaml` (a different thing: the audit record file of the export), and the place's comment links each audit id to its step of that file.

## 8. Operations and the registries `[verified 2026-11-13; counts of 2026-12-20 below]`

**The mechanism.** An operation exists because a Python function carries a decorator, run when its library is imported. `@register_action("name", ui_schema={...})` (`transformer/actions/base.py:22`) fills `AVAILABLE_WRANGLING_ACTIONS` and, with a schema, `ACTION_SCHEMAS`. `@register_plot_component("name", ui_schema={...})` (`viz_factory/registry.py:21`) fills `PLOT_COMPONENTS` and `COMPONENT_SCHEMAS`. A name registered twice overwrites the first. On 2026-12-20 (counted from the loaded registries): 68 actions and 263 plot components, each with a schema; every component name carries its prefix (`plotnine_`, `modif_`, `step_`; D-1517, `utils.component_names`), and `app/shared/catalogues.py` hands the checker the table of the 192 old names (`old_components`), so an old name is refused with the new one. The registry itself is the current list. A schema holds `label`, `category`, `context` (where the operation may appear: t1, t2, assembly, plot), `tags`, `params`, `description`, `yaml_example`, `wraps` (the Polars or plotnine function it wraps); from this specification also the registry field `polars` (7.5.1), and, since 2026-11-17, the registry field `engine` (DEC53): every registered action and plot component carries the engine it belongs to (`python-polars`, `python-plotnine`), set by the decorator, whose default is the engine of its library; a registration with an engine the app has no library for is refused. Each library has one entry file that names its engine and exposes `ENTRY` (`libs/transformer/src/transformer/engine_python_polars.py`, `libs/viz_factory/src/viz_factory/engine_python_plotnine.py`); `app/shared/engines.py` joins them and `app/shared/catalogues.py` hands the checker the two tables `action_engines` and `component_engines` (name to engine) in its catalogues. `server.py` already hands both schema dictionaries to `blueprint_arch.schema_registry.register` at startup (ADR-011 injection).

**What the checker reads:** the engine of each name (EN02, EN03), the name (ST02, PS04), the parameters declared (ST03), the required ones (ST04), `multi` (ST07), the shape of each value (ST10), and the place of a step: an action of tier 1 only (`utils.action_names.TIER1_ONLY`, the joins) outside tier 1 (ST05). The checker does not read the registry field `context` (verified 2026-12-10: 19 actions accepted in tier 1 have no `t1` there); the forms offer the actions of a place by the checker's own rule (`utils.recipe_check.actions_at`, D-1140; `context` is removed for actions with its old readers in BLUEPRINT slice S21). The core imports neither library (section 14): each caller exports its registry as plain data (name to `{params: {name: {widget, multi, required, options, help}}, allowed_extra_names}`) and passes it in; a parameter may carry an optional one-line `help`, shown by the forms (D-1140).

**Which form each parameter takes** (section 5 applied inside a step): a **list** where order or repetition is meaning or a set is meant (`columns`, `values`, `new_columns`, `rules`); a **dictionary** where each entry is a name with a value (`mapping`); a **scalar** otherwise. The registry must say which.

**Self-consistency tests** (built, they run on the registries; no recipe needed): AR2 the keys a function reads equal its schema; AR3 every `yaml_example` agrees with its schema in names and value shapes; AR4 every `wraps` resolves to an importable object; AR5 every component or action named by an example is registered; AR6 no name is registered twice; a layer argument that plotnine accepts passes and one it refuses fails; every enumerated geom and stat argument is accepted by plotnine; the schema parameters that plotnine refuses are a ratchet (#88). **Required by the names (DEC31 to DEC33, section 7.5.1):** the prefix equals the `polars` field; the equality test of every `polars_` action; no behaviour default other than the Polars default; no registered action name as a string outside the registry and the constants module.

The gaps of the registries found on 2026-11-13 (a widget for lists and dictionaries, keys the code read that the schema did not declare, engine-internal keys travelling inside a step, `scan_parquet` and `sink_parquet` as actions, `allow_extra_params` on every component) were handled by issues #76 to #88 and decisions DEC31 to DEC42; the built state of each was not re-checked here. The registries are the code, checked by the tests of section 19.

## 9. Gallery examples as recipes `[DECIDED, D-0039 (DEC47, DEC48), D-0252, D-0937]`

A Gallery example is a standard recipe of format 1, checked in the `gallery` profile. The examples live in `assets/gallery_data/<id>/`; what the Gallery user space does with them (browse, filter, show the picture) is in `.claude/design/spaces/GALLERY.md`. The rules of the files of a bundle are in `.claude/rules/rules_gallery_standards.md` (section 1 and 5 to 6; not consolidated here).

**Design** `[DECIDED, D-0039 DEC47]`:

- **An example is a standard recipe** (id, `spec_version`, engines, info, one schema, one group, one plot) checked in profile `gallery`: one format, one checker, one render path; an example is runnable and shows good practice.
- **`taxonomy` on the plot entry**, required in the gallery profile and optional in any other recipe, five typed axes: `family`, `pattern`, `difficulty`, `show`, `sample_size`; `geom` is **derived** from the first layer of the family `geom` or `stat` (its plotnine name, without the prefix: `taxonomy.first_geom`) and still offered as a filter. It replaces the `_meta` passthrough of ADR-083.
- **The specification is also a data file** (`libs/utils/src/utils/recipe_spec.yaml`): for each element the allowed keys and requiredness, the vocabularies (the engine names, the gallery terms with label, icon, order and a line of meaning), the table of renamed keys, the format version. The checker, the filter panels, the index order, the cheat sheet and the appendix tables read it or are generated from it; a new term in an open vocabulary does not change `spec_version` (D-0399: the cheat sheet is generated from it and a test fails if a generated file differs; which documentation form and generator is not decided). The Polars dtypes are read from Polars, not from this file.
- **The entry of an example is the whole plot entry** (D-0252): a plot in its own file holds `ui_label`, `description`, `taxonomy`, `from`, the plot content and the optional engine line. No new engine is added now; the gallery is planned so that adding one later is not blocked.
- **The same `check_recipe`** runs at the rebuild of the index, at app start (an example that fails is left out of the list with the reason shown, as HOME's gate) and in the tests; the previews come by the app's path; the tag strip of `example_meta.md` is built from `taxonomy`; the data contract of an example is generated and reviewed (D-0039 DEC48).

**The gallery profile checks:** exactly one group and one plot (GP01); `taxonomy` present with the five axes, each term in the vocabulary (GP02, GP03); `id` equals the folder name (GP04); the companion files exist (GP05: `example_data.tsv`, `example_meta.md`, `preview_plot.png`); no `info.audit_of` (GP07); `info` holds `ui_label`, `description`, `contact`, `submission_date` and `source_url`, each required, one message per missing key (GP08; D-0902, D-0917, D-0937; PROVISIONAL words; `source_url` is the page the METHOD came from, not a data source). The data of an example is its bundle's own `example_data.tsv`: the recipe names no data file (W5; GP06 is removed). `spec_version` is present like everywhere.

**Tags checked against the recipe and the data** (D-0402, D-0403, DECIDED; built state not checked): the data pattern against the mapped columns and their declared types, the sample size against the real number of rows (per group when grouped), the difficulty against the number of geom layers. A mismatch is an advice, never an error; whether an advice later becomes an error is not decided. Family, what it shows and the guidance text stay the author's judgement.

**A new axis "Chart type"** (D-0398, D-0399): a typed axis in plain words (for example violin plot, box plot, line chart), several values per example, written in the `taxonomy` mapping, its words and one-line explanations in `recipe_spec.yaml` with the other axes; the format version is unchanged. The Primary Geom filter lists all the geom and stat layers of an example, derived from the recipe. The axes decision and the building of the Chart type words follow (D-0830, D-0831; timing: D-0895); `recipe_spec.yaml` has the five axes today (read 2026-12-12, no Chart type axis yet).

**An example looks like this** (`bar_simple`, shortened from `assets/gallery_data/bar_simple/data_analysis_recipe.yaml`; checked in the profile `gallery` on 2026-12-20, no error; `geom` is not typed; the name is the `ui_label` of the plot entry; the plot reads the table with `from:`, and steps of its own would be a named T2 of the table):

```yaml
id: bar_simple
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
info:
  ui_label: Bar Simple
  description: >-
    Number of records per species, coloured by antimicrobial class: the basic bar chart.
  contact: https://github.com/evezeyl/SPARMVET_VIZ/issues
  submission_date: '2026-04-10'
  source_url: https://example.org/where-the-method-came-from   # the page of the METHOD, not of the data
data_schemas:
  example:
    ui_label: Example data
    description: >-
      One row per record (100 rows): a species, an antimicrobial class and a numeric value.
    source: {type: local_tsv}          # the data is the bundle's own example_data.tsv
    null_values: [""]
    strip: true
    input_fields:
      id: {type: String}
      species: {type: String}
      amr_class: {type: String, description: Antimicrobial class}
      value: {type: Float64}
    tier1: {steps: []}
plot_defaults:
  theme: modif_theme_bw                 # written by the migration: the pictures are the same as before (D-0258)
analysis_groups:
  example:
    ui_label: Example
    description: The one plot of this example.
    plots:
      bar_simple:
        ui_label: Bar Simple
        description: Bar count of records per species, filled by antimicrobial class.
        taxonomy: {family: Ranking, pattern: "1 Numeric, 1 Categorical", difficulty: Simple, show: ranking, sample_size: any}
        from: example
        mapping: {x: species, fill: amr_class}
        layers:
          - {name: plotnine_geom_bar, params: {}}
```

`source_url` above is a placeholder that shows the form only.


## 10. Rules that span elements

| # | Rule |
|---|---|
| X1 | ids are unique across `data_schemas`, `additional_datasets_schemas` and `metadata_schema`; a join id does not repeat a schema id (a `from:` must name one thing). The ids of the named places share the same name space (D-1463): a repeat is N02 |
| X2 | every `from:` names a place of the recipe (F03); every name in the `from:` of a joined table is a source table (F05); every `right_ingredient` is a table of its join's `from:` (J05) |
| X3 | `entity.population` exists and carries an entity key |
| X4 | REMOVED (D-1365): a table's tier 2 is built whether a plot reads it or not. The kinds that a `from:` may name are F05; no place reads itself (F04) |
| X5 | REMOVED 2026-12-11 (D-0771, D-1168; task PLOT-ID-RULE-CONFLICT): the set check `check_recipe_set` refused a plot id used in two recipes of a folder. A plot id is unique per recipe (P07); two recipes may use the same one, each plot read from its own recipe and table. The code X5 is not reused. That `id` equals the file name is T05. Tests of the removal: `app/tests/test_same_plot_id_two_recipes.py`, `app/tests/test_stored_files_per_recipe.py` |
| X6 | the key family: the entity-key columns of the schemas are linked by the join keys; the first version has one family (`home_audit_steps.md` 5a-13). Not a failure if absent |
| X7 | a step or a `labels` entry that names a column the node does not have is an error (a dry run on column names). Needs the recipe graph (HOME's `utils.recipe_graph`; the column dry run R10 is not decided, section 2.3) |


## 11. The check catalogue (one row = one test)

Severity: **E** error (HOME refuses; Blueprint reports and does not block building), **A** advice (shown in BLUEPRINT, not in HOME; never blocks). IDs are permanent; messages are generated from this table with the replacement table (section 12) and, for a wrong container form, the corrected text (5.1).

| ID | Sev | Trigger | Fix named in the message |
|---|---|---|---|
| T01 | E | file missing, not YAML (the line is named), not a mapping | |
| T02 | E | `!include` target missing | create the file or correct the path |
| T03 | E | unknown top-level key | replacement or did-you-mean |
| T04 | E | `id`, `data_engine`, `plot_engine`, `info`, `data_schemas`, `analysis_groups` missing | add it |
| T05 | E | `id` differs from the file name (both compared in NFC, D-1283) | |
| V01-V04 | E | `spec_version` missing, older, newer, not an integer (4.1) | write the recipe in the current form, or update the app |
| T06 | E | an engine value unknown to the app, at any level (the top of the recipe, the `data_engine` of a tier 1 or a named place, a plot entry's `plot_engine`), or a plot engine in the data slot (D-0239) | "no library for this engine in this app" and the engines of the app |
| EN02 | E | a step (or a layer) that belongs to another engine than the block it is written in: the registry field `engine` of the step against the block's engine (the `data_engine` of the tier 1 or named place, else the recipe's; for a layer the entry's `plot_engine`, else the recipe's); needs the engine tables in the catalogues (DEC53); PROVISIONAL: not said when the block's engine is no engine of the app at all (T06 says that once) | names the step, the block's engine and the step's engine; move it to a block of its engine or write the engine of the block |
| EN03 | E | the registry gives no engine for a registered name (a fault of the app, not of the recipe) | says so |
| T07 | E | unquoted `on` (a `True` key) anywhere | quote it |
| T08 | E | root `plots:` | move into a group |
| T09 | E | profile `run`: no group or no plot | add one |
| T10 | E | the same key twice in one mapping, at any depth (found by the loader) | remove one |
| T12 | E | a YAML shortcut in a recipe or in a file it includes: an anchor (`&name`), an alias (`*name`) or a merge key (`<<`); one message names the file and the line of the first one (found by the loader; PROVISIONAL words) | write the content out where the shortcut stands |
| T11 | E | an `!include` target that is an absolute path or resolves (symlinks followed) outside the project root, found by the loader | put the fragment inside the project |
| F01 | E | a plot, a joined table, a named T2 or a named T3 without `from:` (D-1424, D-1425, D-1515; `recipe_check.py`: `named_t2_from`, `named_t3_from`, `join_from`, `plot`); not told when an old `ingredients`, `target_dataset` or `reads` is there (F02 says it) | add `from:` (for a named T2: `from: <its table>`) |
| T13 | E | an included fragment whose only key repeats the key it is included under (found by the loader, `recipe_loader.py`; before 2026-12-20 this check carried the code F01, which now means only a missing `from:`) | remove the wrapper line |
| F02 | E | a key of the form before `from:`: `ingredients` or `reads` on a joined table, `target_dataset` or `reads` on a plot (`recipe_spec.yaml` `from_forms`); a `tier2` or `tier3` written as one list of steps or as a list (the form before named places, D-1452) | `from: [A, B]` (the ids in the same order), `from: <value>`; `tier2: {<name>: {ui_label: ..., from: <this table>, steps: [...]}}` |
| F03 | E | a `from:` (of a joined table, a named place or a plot) that is not text or names no place of the recipe | did-you-mean; a table, a named T2 or a named T3 |
| F04 | E | places that read each other in a circle through `from:` (D-1469, D-1473); one message per cycle | change one `from:` so that the places read in one direction |
| F05 | E | a `from:` that names a place of the wrong kind: a joined table that reads a joined table or a named place (D-0344); a named T2 that reads anything but its own table (D-1515); a named T3 that reads anything but a named T2 of its own table, or that sits on a table with no named T2 (D-1470) | the right `from:`; for a named T3 with no named T2: write the steps as a named T2 |
| F06 | E | a plot that holds `tier3` or `steps` (D-1426) | move the steps into a named T3 of its table (a named T2 when the table has none) and set `from:` to it |
| F07 | E | a named T2 or T3 without `ui_label`, or with a blank one (D-1451) | add the readable name |
| F08 | E | a named place with no `steps` or `steps: []` (D-1419) | remove it, or add its steps |
| F09 | E | `steps` or `data_engine` used as the id of a named place, or an id that ends with a word the export adds to the file of an audited table (`recipe_check.py`, `named_tier`) | choose another id |
| F10 | E | `from:` on a source table (D-1515) | remove it: a source table reads its file (`source:`) |
| F11 | - | not built (a name written twice in a joined table's `from:` is J04) | |
| F12 | E | the place "steps for this plot" in an audit recipe (D-1514, D-1612) whose shape is wrong: it does not read a named T3 of its own table, or reads another such place; no plot reads it; two plots read it; the named T3 it reads has only this plot as reader (then the step belongs in that T3); its id is not the one of its plot (`audit_for_<plot id>`, `utils.audit_place_id`); it holds a step that is not an audit step. In every other profile its id is AU05 | write the step through the audit, which makes the place |
| I01 | E / A | `info` not a mapping (E); `info.ui_label` missing (A: advice, the file name is shown; PROVISIONAL words, D-0470) | write `ui_label` |
| I02 | A | `info.description` or `info.contact` missing | write it (section 13) |
| I03 | E | `info.display_name`, `info.label`, `info.name`, `info.ui_title` | `ui_label` (a longer text goes in `description`) |
| I04 | E | `info.audit_of` is not text, is empty, is not the form of a recipe id, or is the recipe's own id (PROVISIONAL words) | remove it: the app writes it in an audit recipe |
| AU05 | E | profile `run` (the recipes folder) or `build` (BLUEPRINT): `info.audit_of` is present, or a step carries an audit id (`audit_<8 hex>_<k>`), or a named place has the id of an audit place (`audit_for_<plot id>`, D-1612); one row per place, the same plain line; the profile `audit` (a session) accepts both; the Gallery profile refuses `info.audit_of` with GP07 (D-1290; PROVISIONAL words; it replaces the use of ST08 for an audit id outside an audit recipe) | remove it: the app writes audit steps and info.audit_of, in the session, and you do not |
| E01 | E | unknown key in `entity`; `noun`/`plural`/`population` missing | |
| E02 | E | `population` unknown, or its table has no `is_entity_id` | |
| E03 | E | a field marked `is_entity_id` (the sample id) has a type other than `String` or `Categorical` (a number, `Date`, `Datetime`, `Time`, `Boolean`, `Enum`); D-0225, D-0067 | declare it as `String` (or `Categorical`): a number as an id loses leading zeros, makes 001, 1 and 1.0 one sample, and every other type gives join and type problems |
| E04 | E | a table of `data_schemas`, or the metadata, declares an `is_entity_id` and has no `completion` block (D-0574, D-0586, D-0613) | write `completion: {marker: <table>_not_in_original_data, meaning: <a sentence: what an added line means for this table>}` (for the metadata `metadata_schema_not_in_original_data`) |
| E05 | E | `completion` is not a mapping, has an unknown or a missing key, or a `meaning` that is missing, empty or only spaces (the content of the sentence is not judged) | the keys are `marker` and `meaning`; write one sentence about the table |
| E06 | A | the `marker` cannot be used: it is not a column name (a letter, the Nordic ones too, then letters, digits and underscores; `recipe_spec.yaml` `marker_pattern`), is already a field of the table, or is the marker of an earlier table (a join of tables that share a marker would hold two columns of one name; `a-b` and `a_b` have one default marker). Not a refusal (D-1347): the app uses a valid unique name chosen by `id_completion.resolve_markers` and the message names it (PROVISIONAL reading; a missing marker line is still E05); HOME shows no advice, so the log of the ids (HOME's warning box, `id_log.yaml`, the export) says both names and the reason (`id_completion.marker_line`) | optional: write a different marker yourself, for example `<table>_not_in_original_data` (a hyphen of the table id is written `_` in the default marker) |
| E07 | E | a `completion` block where nothing is completed: on a table that declares no `is_entity_id`, or on a table of `additional_datasets_schemas` | remove it, or declare the entity id |
| S01 | E | unknown key in a schema (`info`, `fields`, `id`, `output_fields`, ...) | replacement |
| S02 | E | repeated schema id; use of the reserved id | |
| S03 | E | schema without `ui_label` (the old `label` is told as renamed) | add it |
| S04 | A | schema without `description` | write it |
| S05 | E | `source` missing, type not `local_tsv`/`local_parquet`, or a `path` written (W5, D-0967: a recipe names no data file; the fix names the example-data file) | |
| S06 | E | a schema without `tier1`; a tier that is not a mapping, has no `steps`, has `steps` that is not a list, or holds a key other than `data_engine` and `steps` (a tier key inside a tier included); the old container `wrangling` (removed 2026-11-17) | `tier1: {steps: []}` |
| S07 | REMOVED 2026-12-16 (D-1365): it refused `tier2` on a schema no plot reads. Tier 2 runs on any table; a table at the end of a chain that no plot reads is a result, viewed at its tier 2 and written to the export. | |
| S08 | E | `input_fields` not a mapping | |
| S09 | E | `null_values` missing or not a list of texts, or `strip` missing or not a boolean (also as a field override) | the two keys and their forms; the documentation on missing values |
| S10 | E | a recipe declares `metadata_schema` and has no table under `data_schemas` (D-0636, D-0637; built 2026-11-25; a recipe with the metadata and only look-up tables of `additional_datasets_schemas` is refused too (D-0637); the wording is PROVISIONAL). The check cannot recognise an ordinary data table that is really the metadata: that half is a rule for the recipe maker | a recipe with a single table declares it under `data_schemas`; declare the metadata only when the recipe has another table of data |
| S11 | E | a recipe declares `metadata_schema` (and has a data table) and no joined table lists it in its `from:`: the metadata adds nothing to any table (D-0773; built 2026-12-01; the two other halves of the same decision are S10 and J17; the check is on the recipe as written, so BLUEPRINT may hold such a recipe while it is being built; the rule runs only with `home_gate=True` of `check_recipe`, which HOME's gate sets (`Bootloader._gate_one`), not the generic check, the writers or BLUEPRINT's Validate; the wording is PROVISIONAL) | join it onto a data table (data table first, a left join in tier 1), or remove it from the recipe |
| S13 | E | `metadata_schema` has `input_fields` and no field with `is_entity_id: true`, so that an uploaded metadata file cannot be checked (D-1878; data tables and look-up tables without an id column stay allowed; the wording is PROVISIONAL) | write `is_entity_id: true` on the column of the metadata that identifies the entity, with its completion block |
| S12 | A | a table has a named T2 with steps and a joined table lists it in its `from:` (D-1367, D-1380; built 2026-12-17; an information line, never a refusal; shown in BLUEPRINT (its Alerts lines and marks), not in HOME, and, from `recipe_tiers.tier2_unseen_words`, in BLUEPRINT's tier 2 form; one advice per table however many joins read it; PROVISIONAL words: "This step changes table A's own result. Joins that use table A read its T1, so they will not see it.") | write the step in tier 1 of the table if the joins should see it |
| FD01 | E | unknown field property | replacement |
| FD02 | E | `type` missing, or not a Polars dtype that a text file can hold; an old name (`numeric`, `utf8`, `integer`, `string`, ...) | the allowed dtypes; `categorical`: the suggestions `String` (no order), `Enum` with `categories` (an order), or `Categorical` (D-0057) |
| FD03 | E | `is_primary_key`; `is_entity_key` (renamed 2026-11-23, D-0562) | `is_entity_id` |
| FD04 | E | `source_name` | `original_name` |
| FD05 | E | `is_entity_id` not true/false; `categories` missing for `Enum` or not a list of text; `precision`, `scale`, `format`, `time_unit`, `time_zone` on a type that does not use them | |
| FD06 | E | a field entry is a bare string | `{type: String}` |
| FD07 | E | a `Date`, `Datetime` or `Time` field without `format`, or with one that is not a text, is empty, or can never give the date (a Time: the hour and minute), the message saying so when an hour has no minutes or a 12-hour hour no `%p`; item 409 (words PROVISIONAL) | names the table and column and gives two examples, for a Date `%Y-%m-%d` and `%d/%m/%Y` |
| FD08 | E | a `Decimal` field without `scale`, or with a `scale` or `precision` that cannot be used; item 417 (words PROVISIONAL) | names the table and column, for example `scale: 2` |
| FD09 | E | the `description` of an input field is not a text, or is empty (D-2016; words PROVISIONAL) | says to write what the column means or remove it |
| ST01 | E | step without `action` (shorthand), or not a mapping | |
| ST02 | E | unknown action; an old action name | did-you-mean; the new name from the old-name table |
| ST03 | E | parameter not in the action's schema (`id` and `comment` are allowed everywhere) | did-you-mean; `column`, `source`, `target_column`, `source_column` -> `columns` where that is the name |
| ST04 | E | required parameter missing (including every behaviour parameter without a Polars default: `na`, `how`, `maintain_order`, `seed`, ...) | the parameter and its allowed values |
| ST05 | E | a join action (`utils.action_names.TIER1_ONLY`: `polars_join`, `polars_join_asof`, `modif_join_where`) in a named T2 or T3 | move it to tier1 |
| ST06 | E | a formula uses an operation outside the allowed list (section 15), or turns a text into a date, date-time or time without a written format (item 418): `str.to_date`, `str.to_datetime`, `str.to_time`, `str.strptime` without a `format`, or a cast of a text to a date type | |
| ST07 | E | a parameter declared `multi` has a single value | write a list |
| ST08 | E | an `id` on a step, except the audit id (`audit_<8 hex>_<k>`) on a step of an audit recipe (profile `audit`; D-1280, D-1290): any other `id` (authors write none); an audit id used twice in the recipe; on a step with an audit id in an audit recipe: an action that is not in `AUDIT_ACTIONS` (D-0322), no reason in `comment`, a drop of a key column a later join reads (D-0358, D-0861; the rules of the removed AU02 to AU04; the key-drop part is judged in the profile `audit`, by the engine's plan when the caller passes it (`check_recipe(..., plans=)`; no app caller does) and else by the names the recipe declares, as AU04 did; an audit step reaches it in that profile only, D-1290). An audit id outside the profile `audit` is AU05, not ST08 | remove it (it is written by the app); names the place |
| ST09 | E | a reserved engine key (`__right_df__`, `__metadata__`, any `__name__`) in a step | remove it; the engine sets it |
| ST10 | E | the value of a parameter has the wrong shape for its declared widget (a list where a scalar is declared and the reverse; a repeated key in a `mapping`) | the declared form and the corrected text |
| ST11 | E | a conditional rule of the schema is broken (`when`, `require`, `one_of`, `exclusive`, `together`; R3 of section 2.3: no ledger line, built state not checked) | the rule in words |
| ST12 | E | a `modif_filter` value does not have the declared type of its column (a number for a number column, text for a text column, true or false for a true/false column; ADR-104 point 7, 2026-11-14). A `Decimal` column also takes a number written as text, one value or in a list, for example `value: "0.100000000000000001"`: a YAML number keeps about 16 digits and the text keeps every one (Eve, 2026-12-20, N6 = a; the text must be a plain number, the form's reading: spaces round it are trimmed and `1e3` is read; `abc`, `1,5` and an empty text are refused with a line that says what to write). Text on `Int*`, `Float*` and every other number column stays refused. Silent when the declarations cannot tell the type of the column (a step before may create, rename or cast it); dates are not judged | what the value is, what the column holds, and how to write it |
| ST13 | A | a position action (`polars_head`, `polars_tail`, `polars_slice`, `polars_limit`, `polars_gather_every`, `polars_with_row_index`) after a step that does not fix the row order (the last of `polars_sort`, `polars_unique`, `polars_group_by` before it has `maintain_order: false`, or `polars_join` has `maintain_order: none`); advice, not a refusal (DEC31, DEC32, ADR-090; Eve 2026-11-15, DECIDED 4). Silent when no such step comes before or the last one fixes the order. The ties of `polars_top_k` and `polars_bottom_k` have no advice yet (its wording waits for a test of what Polars does) | write `maintain_order: true` (`left_right` for a join) in that step, or a `polars_sort` step with `maintain_order: true` before this one |
| ST14 | A | every `polars_top_k` / `polars_bottom_k` step (advice, PROVISIONAL D42, Eve 2026-11-15; the checker cannot know whether ties exist): exactly k rows, which tied rows are kept is not fixed (do not rely on it), a NaN comes first in `top_k` and last in `bottom_k`, rows with no value fill the k rows | add a row number (`polars_with_row_index`) last in `by`; to keep every row tied with the k best use `polars_rank` (method `min`) and a filter |
| ST15 | A | a sum (`polars_sum`, `polars_cum_sum`, a `.sum()` of `pl.col('x')` in `polars_group_by`) on a column declared `Int32` or `UInt32` in the schema's own `input_fields` (advice, PROVISIONAL D43, Eve 2026-11-15; the total wraps around above about 2 thousand million with no error). Only where the declared type is known: the schema's own wrangling until a step that may change the columns; a `polars_cast` is followed. Not seen (said in the advice): a sum inside another formula (`polars_with_columns`), a join result, a type made 32-bit by an earlier step | write a `polars_cast` step to `Int64` for the column before the sum |
| ST16 | E | in an audit recipe, one of the recipe's own steps stands after an audit step in the same list (an audit step stands before an own step of its place, a tier 1 or a named place; D-1294, Eve 2026-12-13; the app appends an audit step at the end, so only a hand-made file holds one; `audit_copy.integrity_errors` refuses it too). **PROVISIONAL words** | move the audit step to the end of the steps of its place, or remove it; names the place and the step |
| ST17 | A | a formula of a step uses a column as exponent (`2 ** -pl.col('dCt')`, allowed since 2026-12-20, item 284.1) and that column is KNOWN to hold whole numbers (advice; an exponent column of whole numbers can give a result so large that it wraps around to a wrong number with no error, where decimal numbers give infinite). Known only as in ST15: the declared type in the schema's own `input_fields`, along the places of a chain; a `polars_cast` is followed; a column made by `polars_with_columns` is unknown; any other step that may change the columns ends the check. Silent when the type is not known (the build is then the judge) | write a `polars_cast` step to `Float64` for the column before the step |
| ST18 | E | a `polars_cast` step to `Date`, `Datetime` or `Time` of a column KNOWN to hold text (declared `String`, `Categorical` or `Enum`, followed through a `polars_cast`, a select, a drop, a rename, a fill of empty values and the joins of a joined table; a column pattern such as `^wo.*$` is resolved to the columns it takes): text is read as a date only with a written format (item 418; words PROVISIONAL). A formula that does the same is ST06. Where the column type is not known, the run refuses | names the step and the column and says to declare the column with its format, or to use `str.to_date` with `format` in `polars_with_columns` |
| ST19 | E | a `polars_cast` step to `Decimal`: the step has no place to write the number of decimals, and the app does not choose it (items 417, 418; words PROVISIONAL) | names the column; says to declare the column with `precision` and `scale`, or to write `pl.col('x').cast(pl.Decimal(10, 2))` in `polars_with_columns` |
| ST20 | E | a `polars_cast` step with `strict` other than true: a value that cannot be converted would become empty and nothing would say so (FOR_EVE item 558; words PROVISIONAL). `strict=False` of `cast`, `str.strptime`, `str.to_date`, `str.to_datetime`, `str.to_time`, `str.to_integer` or `str.decode` in a formula is ST06; the engine refuses both | says to leave `strict` out; a word that means empty goes in `null_values` of `input_fields`, another known value is rewritten in a step before |
| ST21 | E | a value argument of a step (`value`, `fill_value`, `pattern`, `characters`, `separator`, `by`, `other_label`) holds a formula written as text: the step would use the words (item 660; `utils.step_values`; also refused when the step runs; words PROVISIONAL) | says to write the value, or to use `polars_with_columns` with a formula |
| ST22 | E | `polars_fill_null`, `polars_fill_nan` or `polars_shift` writes a value of another type than the column (item 660): the column would get another type or its cells would stay empty. Checked where the type is known (`input_fields`, `polars_cast`), else when the step runs. The table of types is in `utils.step_values` (words PROVISIONAL) | says what to write for the type of the column |
| ST23 | A | the value of a `modif_filter` step reads as a formula: it is not calculated, the filter compares with these letters (item 660; a filter value is chosen by the user and never run, so it is not refused; words PROVISIONAL) | says to keep it if the cells hold these letters |
| ST24 | E | `ui_label` or `description` of a step is not text, or is empty (item 579; words PROVISIONAL) | says to write the text or remove the key |
| ST25 | E | a step has a `description` and no `ui_label` (a sentence stands under a heading; words PROVISIONAL) | says to add the heading or move the sentence |
| ST26 | E | `column_descriptions` of a step is not a mapping of a column to a text that is not empty (D-2017, item 645; words PROVISIONAL) | says the form to write |
| ST27 | A | `column_descriptions` names a column that its step neither makes nor changes; silent when the app cannot tell the columns of the step (words PROVISIONAL) | names the step and the column |
| ST28 | E | a `polars_cast` step whose `dtype` the step cannot give: a word that is no Polars dtype (`int`, `string`, a wrong word), or a type that needs more than its name (`Enum`, `Array`, `Struct`, `Object`, `Null`; `Decimal` is ST19). The action refuses it when the table is built. The check, the action and the types BLUEPRINT offers come from one function (`utils.polars_types.is_cast_type`), so `Utf8` or `Duration`, which a field of `input_fields` cannot declare, are accepted here (words PROVISIONAL) | for an old word the replacement or the suggestions of FD02; for `Enum` (and `categorical`) where `categories:` is written; else the list of types |
| ST29 | A | a column known to hold decimals (Float or Decimal) is cast to a whole-number type, by `polars_cast` or by `pl.col(...).cast(...)` in a formula: decimals are lost with no message (D-0376). Not warned: the cast is followed at once by a cast to text (the two-step cast of a year), a column of unknown type, a cast of a computed value in a formula | names the column; says when nothing is lost; says to check the values or keep the decimals (words PROVISIONAL) |
| ST30 | A | a quantile is asked for and no `interpolation` is written (D-0278, D-0279; words PROVISIONAL): a `polars_quantile` step, a `polars_describe` step that computes percentiles (`percentiles` left out or empty-written (null), or a list that is not empty), or a call `quantile`, `rolling_quantile`, `rolling_quantile_by` or `pl.quantile` in a formula. Polars then takes `nearest`. Not judged: the quantiles that a layer of a plot computes itself (no such setting) | says to write `interpolation: linear`, or `nearest` to keep the numbers |
| ST31 | E | a range whose first value is larger than the second (FOR_EVE item 704; words PROVISIONAL): a `modif_filter` step with `op: between`, or an `is_between` of a formula whose two ends are numbers, or dates and times written as such (`pl.date(...)`, `pl.datetime(...)`, `pl.time(...)`). In a step: numbers, dates, dates and times, times of day and durations alike; two equal values are a range. Nothing is turned round. Not judged: an end that is a column or a calculation; any text in a formula (a bare text in `is_between` is the name of a column, and a text in `pl.lit` is compared as text with a text column); and a date and time with an offset against one without | names the step and the two values; says to write the smaller value first |
| PS09 | A | a layer with `fun_data: mean_se`: plotnine computes the standard deviation dividing by n instead of n minus 1 (D-0278 point 2; words PROVISIONAL) | names the usual standard error computed in a step, and `mean_cl_normal` |
| J01 | E | unknown key in a join (`info`, `output_fields`, `final_contract`, ...) | replacement |
| J02 | E | join without `ui_label` (the old `label` is told as renamed) | |
| J03 | A | join without `description` | |
| D01 | A | a `description` (info, schema, join, group or plot) with more `(` than `)`: probably cut where an unquoted ` #` started a YAML comment (RECIPE-FIXES-1, 2026-11-16) | put the text in quotes |
| J04 | E | the `from:` of a joined table is not a list of text, is empty, or names a table twice (a missing `from:` is F01, an unknown name F03, a name of another kind F05) | |
| J05 | E | `right_ingredient` not a table of the join's `from:`; `on` and `left_on` both or neither; a `polars_join` with `how: cross`, said as what the app cannot do, with no word about keys (words PROVISIONAL; the build refuses it the same way) | list it in `from:`; join on a key instead |
| J07 | E | the same rules as S06 for a join (`tier1` required); the old container `steps` of a join (removed 2026-11-17) | `tier1: {steps: [...]}` |
| J08 | E | a column name in both tables of a join step, not a join key: the engine renames the second `name_right` silently (needs the recipe graph) | the message names both tables and the column; rename or drop one before the join (`polars_rename`, `polars_drop`) |
| J09 | E | the declared types of the two join keys differ (CHECKER-JOIN-KEYS-1, 2026-11-14; silent when the type of a key cannot be known from the declarations) | declare the same type for the key in both tables; a `polars_cast` before the join changes only the left table |
| J10 | E | a join key column is not declared in `input_fields` (CHECKER-JOIN-KEYS-1, 2026-11-14; silent when the type of a key cannot be known from the declarations) | write the key names as they are in each table: `on` for a name that is the same in both, `left_on` and `right_on` for names that differ |
| J11 | E | `left_on` and `right_on` have unequal length (CHECKER-JOIN-KEYS-1, 2026-11-14; silent when the type of a key cannot be known from the declarations) | write both with the same number of columns, paired by position |
| J12 | A | a join whose right table is the first table of the join or a table joined by an earlier step (a self-join in the wide sense of D-0183): every kind of join and every `how`, the same or other key columns, also the as-of join and the join on conditions (advice, never a refusal, D-0183; the code is `join_keys.self_join`, the docstring at `recipe_check.py:1015-1020`). With a unique key it adds no row and copies the columns again; with a repeated key it multiplies the rows | if this is not intended, remove the step; a self-join is usually written on two different columns (`left_on` and `right_on`) |
| J13 | A | a join key declared as a float type (advice, not a refusal: identifiers written differently, for example 001, 1 and 1.0, become the same number, and the join merges different samples without a message) | declare the key as a text type in `input_fields` (for example String or Categorical, as for other identifiers) |
| J14 | REMOVED 2026-12-16 (D-1365): it refused `tier2` of a join no plot reads; same change as S07. | |
| J16 | E | a join that brings in the metadata (`metadata_schema`) in another form than: the data table first (the metadata is not the first table of `from:` when a data table is joined) and `polars_join` with `how: left` in tier 1 (D-0586, D-0633; built 2026-11-25; the join of a look-up table and a table made from the metadata alone are not affected; the wording of the message is PROVISIONAL) | write the data table first and join the metadata onto it with `how: left` |
| J17 | E | a joined table lists the metadata (`metadata_schema`) in its `from:` and has no step in its tier 1 that joins it (D-0637; built 2026-11-25; the metadata that is the first table of `from:` is the base and needs no step, and a look-up listed and not joined is not this check's business; the wording of the message is PROVISIONAL). NOT decided: a metadata table declared in a recipe where no joined table lists it at all | join the metadata with `polars_join`, `how: left`, from the data table, or remove it from `from:` |
| G01 | E | group without `ui_label`; unknown key; the old `label` (told once as renamed `ui_label`) | |
| G02 | A | group without `description` | |
| P01 | E | plot entry without `ui_label`; unknown key (`info`, and the removed `spec`, `title`, `ui_title`, `label`, `family`, `pattern`, `difficulty`: each is told once with its new form; `target_dataset`, `reads`, `tier3` and `steps` are F02 and F06) | `description`; the content in the entry; `plotnine_labs`; `ui_label`; `ui_label`; `taxonomy` |
| P02 | A | plot without `description` | |
| P03 | E | plot id of the wrong form: it starts with a Latin letter and holds small Latin letters (accents allowed, the Nordic ones too, D-1279), digits, underscores and hyphens only (a hyphen is allowed, D-1344, interim until the names study; no space, no capital) (`utils.portable_names.is_snake`) | start with a lowercase letter, then use lowercase letters, digits, underscores and hyphens |
| N01 | E | an id (recipe, table, join, plot, group) is not text, is empty, holds a character outside the portable set (D-1286: Latin letters with accents, digits, `_`, `-`), starts with a hyphen (a recipe, table or join id; D-1346: a command-line tool reads it as an option; a digit first is allowed, so `1_test_data_ST22_dummy` is valid; words PROVISIONAL), a group id is free text apart from the characters no file name may hold, DECIDED, D-1305), is a name Windows reserves (CON, PRN, AUX, NUL, COM1 to COM9, LPT1 to LPT9), or is over 255 UTF-8 bytes or 255 UTF-16 units (PROVISIONAL, question 193: the refusal of a table, join or recipe id outside the set is an agent addition beyond D-1286; the group id: D-1305; words PROVISIONAL; a plot id of the wrong form is P03's) | rename it: the name of a thing in the data goes in `ui_label`, free text |
| N02 | E | two ids of one kind (the ids of tables, joined tables, named T2s and named T3s together, D-1463; group ids; plot ids) are the same id: they differ only by capitals or by the Unicode form (NFC) of a letter, which a file system that ignores capitals (Windows, macOS) or stores the other form (macOS) would put in one file (D-1286; PROVISIONAL, question 194; words PROVISIONAL); also two places with exactly the same id when one of them is a named T2, a named T3 or a place for one plot (D-1463, `recipe_check.py`, `clash`) | rename all but one of them |
| P04 | - | retired with the `from:` change: a plot holds no tier (F06) | |
| P05 | - | retired (the engine reads every named place) | |
| P06 | E | `filters` in a plot entry (built: `recipe_check.py:1594-1596`; D-0343, DEC17, D-1426) | write the filters as steps of a named place of the table the plot reads, and set `from:` to that place |
| P07 | E | the same plot id written in two groups of one recipe (one line per later entry, naming the id and both groups; built 2026-11-22, `recipe_check.py` `groups`; the wording is PROVISIONAL). Across recipes nothing is checked: two recipes may use the same id (D-0771, D-1168) | one id per plot |
| PS01 | - | retired 2026-11-17: an unknown key of the plot entry is P01 | |
| PS02 | - | retired with the `from:` change (`recipe_check.py:1575-1576`): what a plot reads is its `from:` (F01, F03) | |
| PS03 | E | `mapping` or `layers` missing; no layer of the family geom or stat | add a layer such as `{name: plotnine_geom_point}` |
| PS04 | E | layer without `name`; unknown component; an old component name without its prefix (the message names the new one, D-1517, D-1602); argument unknown to the component's schema **and** to the wrapped plotnine function; a `random_state` on a random layer that is not a whole number (null, the word `random`, other text: refused, D-0056); an exact random layer (jitter, sina, any `position: jitter` or `jitterdodge`, a resampled `stat_summary`) with no seed on the layer and none in `plot_defaults` (D-1603, 2026-12-20); a list of names for a legend or an axis (`labels` without `breaks` of the same length, FOR_EVE item 557); a zoom (`xlim`, `ylim`) of `plotnine_coord_trans` on a transformed axis, or one whose two numbers run against the direction of the axis (item 573) | did-you-mean; the new name; `random_state: <a number>` on the layer or once in `plot_defaults`, or the `modif_` component |
| PS05 | E | `theme` not a registered theme | |
| PS06 | E | a text of a layer that plotnine would evaluate as Python: the `formula` of a smoother (`plotnine_geom_smooth`, `plotnine_stat_smooth`, the quantile layers) outside the allowed grammar (`x`, `y`, numbers, the operators of a model formula, `I`, `C`, `bs`, `cr`, `cc`, `te`, `center`, `standardize`, `scale`, the math names of `MATH_FUNCTIONS`); a facet variable (`facets`, `rows`, `cols`, `mapping.facet_by`) that is not a plain column name; the function string of `modif_stat_function` outside its grammar (PLOT-TEXT-RUNS-CODE-1, section 15); a `format_string` that is not a number format (D-0280); a guide name that does not exist, in `plotnine_guides`, `modif_guides` or the `guides:` block of a plot. The plot factory applies the same check to every layer, with the columns of the data (a facet variable must then be a column) | the allowed form, named with the part that is refused |
| PS07 | A | numbers fix the x or y axis of a plot: `limits` of an x or y scale, `x` or `y` of `plotnine_lims`, `xlim` or `ylim` of a coord (a zoom). A list of categories or dates is not meant, nor are limits whose range has a meaning (0 to 1, 0 to 100, -1 to 1). One written end (`[0, null]`) is told and is no complaint: the other end follows the data, on every kind of axis (PROVISIONAL, FOR_EVE items 446 and 484). A zoom that would show a wrong part of the axis is an error (PS04), with no PS07 beside it. A limits scale of a reversed axis with one free end says that plotnine alone reads it the other way (item 574) | leave the limits out, so that the axis follows the data, unless the range itself has a meaning; say in the subtitle that a figure is a zoom |
| PS08 | A | bars, or a stack of bars or areas, on a y axis that does not keep lengths (a logarithm, a square root, `pseudo_log`, `symlog`, `reciprocal`, `exp`; written as a scale, as `trans` or in `plotnine_coord_trans`). A stack is recognised by its position (stack is the default of bars and areas) and a colour or group in the mapping; the app refuses to draw it when two pieces share a place. Bars side by side are drawn; on a log axis they start at 1 and not at 0 (PROVISIONAL, FOR_EVE item 485) | for a stack of bars: side by side (`position: dodge`; not with a logarithm in `plotnine_coord_trans`, where a bar has no place to start); for areas: a line for each group; points; a plain axis |
| PS10 | E | the plot maps `weight` and it has (itself or through `plot_defaults`) quantile lines, or a smooth layer with a method that ignores a weight: `glm`, `gls`, `rlm`, `lowess`, `mavg`, `gpr`, `auto`, or none written (D-1842; words PROVISIONAL). The draw refuses the same cases (`utils.smooth_weight`), and also what needs the data: `current_limits.md` | `method: lm` or `method: loess`, or take `weight` out of the plot's mapping |
| PS11 | A | two settings of one thing in a plot, or in `plot_defaults`, of which only one acts (scales, `lims`, coords, complete themes, facets, positions, guides, titles, one theme property, `facet_by` of the plot beside another one in the mapping, `palette` beside a colour scale, `color` beside `colour`, a fixed value over a mapped column). The advice names both and says which one acts, as in plotnine; never refused (words PROVISIONAL) | keep one of the two |
| PS12 | E | the plot maps `weight` and a layer would leave it out: a statistic that calculates without it (`summary`, `summary_bin`, `ecdf`, `qq`, `qq_line`, `ellipse`, `density_2d`, `sina`, `pointdensity`), a density, a violin or a box figure (their curve or quartiles do not follow the weight), or a layer that draws the rows as they are when no layer of the plot uses the weight. The draw refuses the same (`utils.weight_use`; trend and quantile lines: PS10) | take weight out, or calculate the weighted numbers in a step of the table |
| PS14 | A | an argument of a layer that takes a number holds text or true/false (the form of BLUEPRINT says the same under the box; words PROVISIONAL) | says to write the number without quotation marks |
| PS13 | A | a setting that does nothing: for a legend, panel or text the figure does not have, or a parameter that does nothing for its component, alone or without its partner (the table `_PARTNERS` of `utils/plot_settings.py`, one row per setting). Never refused; the figure is drawn (words PROVISIONAL) | take it out, or write what it works with |
| PS15 | E | the plot maps a column to a look that no layer of the plot (with `plot_defaults`) can show, or to a misspelled look; `group`, `weight`, `facet_by`, `color`, `fill`, and looks of a statistic or a position count as used. The draw refuses the same (`utils.plot_looks`; words PROVISIONAL) |
| PS16 | E | the plot writes a list of categories as the limits of x or y, and the column of that axis holds numbers (judged where the plot reads a source table; the draw judges every figure) |
| PS17 | A | `plotnine_labs`, `plotnine_ggtitle` or `modif_ggtitle`, in a plot or in `plot_defaults`, writes a `caption` or a `subtitle` inside the picture (D-1962; allowed; words PROVISIONAL) | `figure_caption` or `figure_remarks`, or explain it in the guide |
| PD01 | E | unknown `plot_defaults` key; a `plot_defaults.random_state` that is not a whole number (D-0056); told once, not again for each exact random layer | |
| PD02 | E | one of the four removed `plot_defaults` keys (`default_font_family`, `facet_panel_spacing`, `legend_position`, `optimisation`): a tombstone text with the decision, the date and why, "Fix: remove the key" and when the tombstone expires (D-0220, D-0242; `rules_legacy_management.md` 2c) | remove the key; set the font, the legend and the spacing through a theme layer |
| PA01 | E | the shape of a path in the example-data file of a template: empty or not text, a null character, or a web address (http, https, ftp, file:, or any `scheme://`; PROVISIONAL: the app does not download files). DECIDED (D-1225, 2026-12-11) and BUILT (BP-S15b): a path starts at the recipe's own folder (the folder of the example-data file, D-1148), may go up with `..`, may be absolute, or may start with `~` (the user's home folder; PROVISIONAL); there is NO check that the file stays inside a project or a folder (this removes the part of D-1156 built in BP-S15a). A pipeline's data file (W6, D-1148 does not name it) starts at the project root. Code: `utils.recipe_paths.shape_problems`, `utils.example_data.read_example_data`. Old wording: `git show 1582817ac:.claude/outdated/design/recipe_format_spec_PA01_PA02_2026-12-11.md`. | a path to a local file |
| PA02 | - | REMOVED (D-1225). The limit of D-1596 is not a recipe check: it is made by the reader of the list (`utils.data_folders`, `read_example_data(allowed=)`), which the app hands the allowed folders; a path that ends outside is refused for its table with one plain line (words PROVISIONAL) | |
| X1-X7 | E | the rules of section 10 | |
| CM01 | E | `comment` is not text | |
| GP01-GP05, GP07, GP08 | E | gallery profile rules (section 9); GP06 (the path of an example) is removed with the data path (W5) | |
| GP07 | E | a Gallery example carries `info.audit_of` (PROVISIONAL words) | remove it |
| GP08 | E | a Gallery example lacks one of `info.ui_label`, `description`, `contact`, `submission_date`, `source_url` (one message per key; PROVISIONAL words; D-0937) | write it |

The data check (a dataset that cannot be built, an `input_fields` entry with no column in the file) is **not** in this table: it needs the data and stays separate (`validate_data_analysis_recipe_data`).

**The reason of an audit step** is the step's `comment`, next to its audit id (D-1280; the separate key `audit_comment` of D-0329 is removed: a step that holds it is refused, ST03, with the new form named). An audit recipe carries under `info` a key that names its original (`audit_of`, I04) and a fingerprint of what the original does (D-0328, D-0339; the name of the fingerprint key is not decided). Section 7.9.

## 12. Renamed and removed: the replacement table

Refused at once; the message names the new form. Mechanism (the old-to-new table of keys and of action names lives in the code: `libs/utils/src/utils/legacy_keys.py` and `app/modules/renamed_keys.py` for configuration words): `utils/legacy_keys.py` (three dictionaries today, `legacy_keys.py:9-16`) grows to a table keyed by path and old key; the checker reads it only to write "use X". Nothing is converted silently `[DECIDED, DEC02]`. The old-to-new table of the action names is data of the migration tool and of `legacy_keys.py` (7.5.1).

| Where | Old | New |
|---|---|---|
| `info` | `display_name`, `label`, `name`, `ui_title` | `ui_label` |
| top level | (no `spec_version`: format 0) | `spec_version: 1` and the replacements of this table, by `migrate_recipe_format.py` |
| top level | `description` | `info.description` |
| top level | `name`, `pipeline_id` | `info.ui_label`, `id` |
| top level | `metadata` | `metadata_schema` |
| top level | `plots`, `wrangling`, `input_fields`, `output_fields` | inside a group / inside a schema (`wrangling` is not a key of a schema either since 2026-11-17: write `tier1` and `tier2`) |
| top level | `type`, `join_manifests` | removed / `joins` <!-- audit:allow-old-word --> |
| schema | `info` (with `category`, `sub_category`, `comment`) | removed: write `description` (what the table is) and `comment` (why) directly on the schema |
| schema | `fields` | `input_fields` |
| schema | `id` (inside the schema) | removed (the key is the id) |
| schema | `output_fields` | removed: the published columns are the last step of the collection's tier 1 |
| (no key) | the hidden sanitiser | `null_values` and `strip` on the schema (the migration wrote the 14 texts and `strip: true`) |
| field | `is_primary_key` | `is_entity_id` |
| field | `is_entity_key` | `is_entity_id` |
| field | `source_name` | `original_name` |
| field | `categorical` | refused (FD02) with three suggestions (`rules_data_analysis_recipe_structure.md` section 9): `String`, `Enum` or `Categorical` |
| field | `utf8`, `string`, `character` | `String` |
| field | `numeric`, `float` | `Float64` |
| field | `integer`, `int`, `i64` | `Int64` (a column whose cells are not whole numbers fails at the reader, naming the value; the migration reports it) |
| field | `date`, `bool`, `boolean` | `Date`, `Boolean` |
| field | `categories` as `@category` selection | removed (task REMOVE-CATEGORY-SELECT-1); `categories` is the level list of an `Enum` |
| step | `column`, `source`, `source_column`, `target_column` (where the schema says `columns`) | `columns` (or the Polars name in a `polars_` action); `modif_filter` takes `column` (D-1274); `step_top_n_other` takes `column` as built |
| step | any action name without a prefix | `polars_`, `modif_` or `step_` name (7.5.1) |
| step | `keep_columns`, `drop_columns` | `polars_select`, `polars_drop` (run B) |
| step | `mutate`, `add_constant` | `polars_with_columns` |
| step | `percentile` | removed |
| step | `how` on `join_filter` | `join_filter` is removed; `polars_join` with `how: semi` or `inner` |
| join | `info` (sentence) | `description` |
| join | `output_fields`, `final_contract` | the last step of `tier1.steps` |
| join | `recipe` | `tier1` (a mapping with `steps`) |
| join | ingredient as a bare id | refused like every `ingredients` (below) |
| plot entry | `info` (sentence) | `description` |
| plot entry | `description`, `info` inside a spec | on the plot entry |
| plot entry | `family`, `pattern`, `difficulty` | removed from the plot; the place is `taxonomy` on the plot entry |
| plot entry | `facet_scales`, `labs`, `coordinate_flip` | `plotnine_facet_wrap`/`plotnine_labs`/`plotnine_coord_flip` layers (issue #66) |
| `plot_defaults` | `height`, `show_legend` | removed |

**The amendment of 2026-11-17** (DEC50 to DEC57; each row is refused at once with the new form, and no script is named, since a release holds none; in a checkout of the repository `assets/scripts/migrate_recipe_engine_keys.py` rewrites a recipe or a folder, prints every change, keeps the comments and is safe to run twice):

| Where | Old | New |
|---|---|---|
| schema | `wrangling: {tier1: [...], tier2: [...]}` (also `wrangling: !include f`) | `tier1: {steps: [...]}` and `tier2: {steps: [...]}` directly in the schema (`tier1: !include f`, one file per tier) |
| join | `steps: {tier1: [...], tier2: [...]}` | `tier1: {steps: [...]}` and `tier2: {steps: [...]}` directly in the join |
| plot entry | `steps: {tier3: [...]}` | then `tier3: {steps: [...]}` in the plot entry; since the `from:` change a plot holds no steps (F06, below) |
| any tier | `tier1: [...]` (a list) | `tier1: {steps: [...]}` |
| plot entry | `spec: {...}` (also `spec: !include f`) | the content in the entry; `p: !include f` with the whole entry in the file |
| group, plot entry | `label`, `ui_title` | `ui_label` (the one name: tab, lists and report); `ui_title` is removed (D-0409) |
| schema, join | `label` | `ui_label` (D-0468) |
| input field | `label`, `ui_label` | removed (item 646): a field has no display name; rename the field key (the file header goes in `original_name`) or write `description` |
| join | `labels` | removed (item 646): give the column its short name in the step that makes it |
| plot entry | `title` (root of the plot content) | removed: the figure title is written in the `labs` layer; the report name is the `ui_label` |
| `plot_defaults` | `default_font_family`, `facet_panel_spacing`, `legend_position`, `optimisation` | removed (tombstone PD02); a theme layer sets font, legend and spacing |
| (no key) | the built-in bw theme of a plot with no theme | the bw theme written once in `plot_defaults` by the tool (today `theme: modif_theme_bw`), listed; without a theme the plot is drawn with plotnine's own default |

**The `from:` change of 2026-12-18 and 2026-12-19** (D-1424 to D-1426, D-1452, D-1517; each is refused at once with the new form, codes F02, F06 and PS04; the tool `assets/scripts/migrate_from_keyword.py` rewrote every shipped recipe, template and Gallery bundle in one migration, D-1517; D-1524 requires the same values, hashes, row order and pictures):

| Where | Old | New |
|---|---|---|
| join | `ingredients: [{dataset_id: A}, {dataset_id: B}]`, `reads` | `from: [A, B]`, the same order (F02) |
| plot entry | `target_dataset: X`, `reads: X` | `from: X` (F02) |
| plot entry | `tier3: {steps: [...]}`, `steps` | the steps in a named place of the table, and `from:` set to it (F06) |
| schema, join | `tier2: {steps: [...]}`, `tier3: {steps: [...]}` (one list of steps) | named places: `tier2: {<name>: {ui_label: ..., from: <table>, steps: [...]}}`, `tier3: {<name>: {ui_label: ..., from: <a named T2>, steps: [...]}}` (F02) |
| layer | a plot component name without its prefix (`geom_col`, `labs`, `theme_bw`, `element_text`, `step_coord_lims`, ...) | the name with its prefix (`plotnine_geom_col`, `plotnine_labs`, `modif_theme_bw`, `modif_element_text`, `plotnine_coord_cartesian`; PS04 names it from the table of old names of `viz_factory`; D-1517, D-1602) |
| export bundle, session | made before the change (session format 10) | refused with one message: the reason in one line and two "Suggestion:" lines; nothing is converted (D-1459, D-1616; built: `session_import.old_bundle_refusal` in `session_import.py`; `SESSION_FORMAT_VERSION = 11` in `session_register.py`) |

## 13. How to write a description

A description is for the person who must choose where to filter or remove data and who did not build the recipe (`home_audit_steps.md` 5a-16). One or two sentences, with the facts the reader needs and no more:

| Element | Say |
|---|---|
| Recipe | the question, the population (all units or a subset, and why), the data and its date |
| Schema | **the grain** ("one row is ..."), the unit and how many (rows and units), what the recipe already removed (with the threshold), how missing values are treated (which texts, `null_values`) |
| Join | the grain of the result, the tables and the join type, whether rows multiply (one-to-many), what is removed |
| Group | the question the plots of the group answer |
| Plot | what is drawn and what is counted ("n of N"), which subset it leaves out, how a missing value is drawn |

Three kinds of "nothing" are never mixed: **not detected** (analysed, no hit: a real zero), **not analysed** (missing), **undeterminable** (a category such as "unknown"). The description says which of them the table holds. Numbers (rows, units) come from the data, not from memory.

**Write a description as a folded block** (`description: >-` then the text on the next lines): a plain text that contains a colon followed by a space is a YAML error and the recipe does not load (found twice while drafting the ST22 recipe; the checker reports it as T01 with the line). Descriptions describe the table **as it is**; a known defect or a planned change is named with `REVISE` and the issue, never hidden.

### 13.1 Advice to the recipe maker: identity columns and names (`rules_data_engine.md` section 7)

Not checked by the checker; the recipe works without them, but the audit and the reader depend on them.

- **Retention.** The identity columns (the entity id, the gene, the original metadata keys) are retained through tier 1 and tier 2, so that every table can be audited; they are dropped only by the last `polars_select` of a collection's tier 1 (there is no final contract, DEC23). The id-first order is a recommendation, never enforced (DEC26).
- **Names.** Use biological and source precision, with underscores and descriptive names, to avoid collision and ambiguity (`predicted_phenotype`, not `phenotype`).
- **Renaming** is done as early as possible, in tier 1, so that the internal contract of names is stable.

## 14. Where the checker and the rules live (verified 2026-11-13; D-0033 DEC03)

**The design.**

- **Core** `utils.recipe_check.check_recipe(raw, profile, *, catalogs=None, graph=None) -> Result(problems, coverage)`. Pure. The rules are read from a packaged data file in `libs/utils` (D3). The catalogs (`actions`, `components`, `themes`, and the allowed argument names of each component) are **injected**; the recipe graph (`utils.recipe_graph`) is injected for the checks of columns per node; (W5: the checker judges no data path; PA01 and PA02 are applied by the reader of the example-data file.)
- **The description of the keys** (D-1140; BLUEPRINT slice S11): each element of the data file has a `keys:` block (the kind of each key, the named source of its allowed values, one help line), with the vocabularies `key_kinds`, `choice_sources` and `step_keys`. It describes the keys for the forms of BLUEPRINT (`utils.recipe_forms`) and adds no key and no requirement: the checker does not read it, and a test (`app/tests/test_recipe_forms_registries.py`) holds that every shipped and retest recipe gets the same check result with and without it, the condition of no `format_version` bump (D-1140 iii).
- **`coverage`** lists which groups of checks ran (`structure`, `actions`, `components`, `columns`). A consumer that must have everything asserts it (HOME's gate does, with a test), so nothing is skipped silently.
- **One Tier-3 adapter**, today's `app/modules/data_analysis_recipe_validator.py` reduced to: build the catalogs from `transformer` and `viz_factory`, call the core, add the data check. HOME's gate, Blueprint's Validate, the import screen, the export and the audit copy, the scripts and the tests all call it.
- **Tier-2 consumers** call the core with the catalogs they own (`transformer` tests with the action catalog, `viz_factory` with the components, `viz_gallery` and `blueprint_arch` through their caller; `blueprint_arch` already holds an injected catalogue in `schema_registry`).
- **The loader** (`ConfigManager`, in `utils`) runs the checks that need no catalog (coverage `structure`) and stops on errors.

**Does it respect the layer rules?** Yes (checked against each rule):

| Rule | Verdict |
|---|---|
| `rules_runtime_environment.md` 4, Tier 1: `libs/utils` has no import of another repository library and no Shiny; third-party packages are allowed when declared (polars, pyyaml; confirmed 2026-11-12) | respected: the core is Python and pyyaml; **verified by running** a prototype: after importing the core no peer library is loaded |
| Tier 2: a domain library imports `utils` only and declares it | respected: all six domain libraries declare `utils` |
| ADR-011 / `rules_viz_factory.md` 6a: a library does not read project files by path | respected: the specification file is the package's own resource (`importlib.resources`) |
| ADR-099 16(g): one rule set `check_recipe` and the recipe graph in `libs/utils` | decided; consistent |
| `rules_test_lab.md` 2c: a primitive needed by two domain libraries goes to `libs/utils` | the same reason (also the constants of the action names, R4) |
| ADR-094: HOME's gate lives in the app layer "on purpose" because only that layer may combine utils and transformer | stays true: the adapter combines them, only the rule set moves down; ADR-094 gets an "amended by" note |
| `rules_code_quality.md` 1: no emoji in docstrings, comments, raised messages | the gallery icons in the data file are allowed; messages name terms, never icons |
| `workspace_standard.md` 5-E: every new module and rule file carries a `@deps` block | to do with the module and the data file |

**Packaging condition** (verified by building two wheels of a copy of `utils`): the container installs the libraries **non-editable** (`assets/containers/Dockerfile:72-81`). Without `[tool.setuptools.package-data]` a YAML file inside `src/utils/` is silently **absent from the wheel**. No library ships a data file today, so `utils` is the first: declare `package-data` and add a test that builds the wheel and reads the file. (The Dockerfile also lists `libs/generator_utils`, a folder that no longer exists, and no `blueprint_arch`, `test_lab` or `id_reconciliation`; it is not ready and nothing is deployed: `DOCKER-RELEASE-1`.)


**One name:** the second argument of `check_recipe` is `profile` (`run`, `build`, `gallery`, `audit`), not `mode`.

## 15. Security: what a recipe may make the app run, read or write `[DECIDED, D-0039 DEC44]`

A bad recipe must not be able to run code, or read or write where it should not (D-0039 DEC44). What was checked on 2026-12-12 by reading the code (not attacked):

| Site | What a recipe could do | State, with the code |
|---|---|---|
| formulas: a text in `polars_with_columns` | run Python with `eval` | built: the text is checked by `utils.formula_check.evaluate_formula` before it runs (`libs/transformer/src/transformer/actions/polars_calls.py:32, 194`; `libs/id_reconciliation/src/id_reconciliation/core.py:7, 253-256`) and by the checker (ST06, `recipe_check.py:797-819`) |
| `modif_stat_function` with a function written as text | was evaluated as an expression | refused: `handle_stat_function` raises `CannotAct` for a text `fun` (`libs/viz_factory/src/viz_factory/geoms/core.py`; D-0273, D-0274) |
| plot texts evaluated by plotnine: the `formula` of `plotnine_geom_smooth`, `plotnine_stat_smooth` (and the quantile layers), and a facet variable (`facets`, `rows`, `cols`, `mapping.facet_by`) of `plotnine_facet_wrap`, `plotnine_facet_grid`, `step_facet_rows`, `step_facet_cols` | was evaluated as an expression | built: check PS06 in the checker and the same check on every layer in the plot factory (`libs/utils/src/utils/plot_text_check.py`; the grammar of a smoother formula is in `formula_check.py`) |
| `sink_parquet`, `scan_parquet` | write or read a Parquet file at any path | not recipe actions: engine functions only (`libs/transformer/src/transformer/anchor.py:4`; D-0036 DEC42) |
| a path of the example-data file | read any file the app can read | shape check PA01, and the file must end (after `..` and links) in the project folder, a folder of the deployment's `locations`, or the folder of the pipeline data file (D-1596; section 17) |
| `!include` | read any YAML or text file with `..` or an absolute path | confined to the project root in the loader (T11, `libs/utils/src/utils/config_loader.py:60-81`) |
| YAML | build objects | `yaml.SafeLoader` is used by the loader (`config_loader.py:89, 137`) |

Not checked in this pass, so not listed: the import of a bundle or session zip (zip-slip), the `report.qmd` of an export (labels from a recipe written into a Quarto file), the cost of regular expressions, the agent adapter. They belong to the HOME and export documents and to the attack tests.

**Formula check** (`libs/utils/src/utils/formula_check.py`, recipe session). Parse with `ast`. Allowed: `pl.<name>` where the name is on a SHORT explicit allow-list of module-level functions (`col`, `lit`, `when`, `all`, `any_horizontal`, ...), any `Expr` method or namespace method that is allowed by what it is, read from the installed Polars (`member_refusal`): an instance method that returns an expression and takes no function (a parameter annotated `Callable`: `Expr.map_batches`, `map_elements`, `pipe`, `rolling_map`, the function form of `list.to_struct`), no file, stream or bytes (a parameter annotated `Path`, `IO`, `bytes` and the like) and no parameter named like an outside resource (`lib`, `symbol`, `path`, `source` and the like). Refused by this rule: the class methods `Expr.deserialize` and `Expr.from_json` (they build an expression from a file or from serialised data, which Polars says can run arbitrary code), `Expr.register_plugin` (loads a native library), the namespace `meta` and anything starting with `_`. Refused by name (`REFUSED_BY_NAME`, a small reviewed set for members whose danger shows only in their effect): `Expr.inspect`, which prints the column with a text that can read outside the expression; decided by Eve on 2026-11-17 (D-0229: "we need the tidy and wrangling operations to compute results"; a formula computes a result, it does not debug or print). Refused by name among the data types (`REFUSED_DTYPES`): `pl.Object`, in every spelling (`pl.Object`, `pl.Object()`, inside `pl.List(...)`, `pl.Struct({...})`, as a keyword value); a dtype written as text is not read by Polars (tested). Reason: `str.json_decode(pl.Object)` passed the check and stopped the calculation with a Polars panic, and a table column does not hold Python objects. **PARKED, 2026-11-17 (D-0230):** Eve: "park it and refuse. With a note of possibility to re evaluate if request or necessity later on." Condition to re-evaluate: if a request or a necessity comes. Polars panics are not caught for now. **`pl.element()` and `pl.field(name)` are allowed (D-0231, Eve 2026-11-17: "sometimes we might have data stored with one column that might need transformation"; "if not feasible safely we will need to consider setting up for later for a solution").** Safety check, run 2026-11-17: `element()` takes no parameter and `field(name)` takes a field name (text or list of texts); neither takes a function, a file, bytes or a library path; both are `pl.col('')` and a field name inside `list.eval` / `struct.with_fields` (`pl.col('')` was already allowed and works there); the object they return is an `Expr`, and the argument of `list.eval`, `list.filter`, `cumulative_eval` and `struct.with_fields` is walked by the same check as any other expression, so every refused member (`deserialize`, `from_json`, `register_plugin`, `inspect`, `map_elements`, `map_batches`, `pipe`, `rolling_map`, `meta`) and `pl.Object` stay refused inside them (tests: `libs/utils/tests/test_formula_element_field.py`); outside a list or struct Polars gives a plain error, not a panic. Example: `pl.col('genes').str.split(',').list.eval(pl.element().str.strip_chars())`. The rule and the words list are a net with holes, not a proof, and the tests are the way a Polars upgrade shows what changed: a test walks every allowed member and fails when one has a class-method, static-method or non-expression form, a file, bytes or function parameter, or a word in its signature or documentation that points outside the expression (path, file, bytes, json, plugin, print and the like) that nobody has reviewed, and a second test walks `MODULE_FUNCTIONS` (a closed list kept by hand: an entry added without a review line fails). Constants, arithmetic, comparison and boolean operators, lists, tuples, dicts, subscripts. **The constant part that Python computes before Polars sees it is judged by what it makes, never computed when large** (2026-12-19, closes gaps in the limits that exist; no new limit of time or size, D-0064): an exponent is a literal number written out, from -100 to 100 (a negative power such as `10**-3` is allowed; PROVISIONAL), or one column written alone as `pl.col('name')` or `-pl.col('name')` (Eve 2026-12-20, item 284.1: the qPCR formula `2 ** -pl.col('dCt')`; computed per row by Polars; no calculation of columns, no list or several names, no pattern, no `pl.lit`; a column known to hold whole numbers gets the advice ST17); the limits on numbers written out are unchanged (D-0064); the `stat_function` string and the smoother formula keep the number-only rule, and a power of constants (no `pl`) is refused when its result would need more than `MAX_CONSTANT_BITS` (10 000 bits, about 3000 digits; PROVISIONAL) bits, however the base is built (a power, brackets, a sign, other operations); a side of `*` or `%` that holds no `pl` and is not plainly a number (a text or list written directly, made by adding, by a subscript, a method or a condition) is refused, so a text or list of constants is never repeated or formatted. Column arithmetic and large ordinary numbers (`10**30`, `2**100`) pass. Tests: `libs/utils/tests/test_formula_constant_limits.py`. Refused: any other bare name, `lambda`, comprehensions, a keyword call such as `eval` or `getattr`. The allow-list is at the module level because that is where file input and output live (`read_*`, `scan_*`, `write_*`, `sink_*`, `Config`); the module-level list is closed and kept by hand; the member rule is read from the installed Polars and pinned by the walk tests above (R9). `eval` also runs with `{"__builtins__": {}, "pl": pl}` (two layers). `stat_function` takes a Python lambda string (one shipped test): a separate grammar, a lambda of one argument whose body has only numbers, the argument, arithmetic (an exponent a constant up to 100) and an allow-list of math functions (`MATH_FUNCTIONS`: sin, cos, exp, log, sqrt, ...), or a bare math function name; the plot library supplies numpy for those names, with empty builtins. **Names per module (D-0232, Eve 2026-11-17: a name that passes the check must also work at drawing):** one table, read by the check and by the drawing (`PLOT_FUNCTION_MODULES`, `PLOT_FUNCTION_NAMES`, `PYTHON_MATH_FUNCTIONS` in `formula_check.py`; the drawing namespace `function_string_namespace` in `viz_factory/geoms/core.py` is built from it). Bare names (`sin`, `arcsin`, ...) and the prefixes `np.` and `numpy.` are numpy's (`MATH_FUNCTIONS`); `math.` is Python's own `math`, with its own names (`asin`, `acos`, `atan`, `fabs`; no `sign`; `floor` and `ceil` are there), one number at a time. A name the module of its prefix does not have is refused at the check with the function, the module and what exists ("math.arcsin does not exist: math has asin, not arcsin. Suggestion: write math.asin, or np.arcsin"); a function written without a call (`lambda x: sin`) or called with the wrong number of numbers (`sin(x, x)`; only `math.log` takes a second number, the base) is refused too. Before, `math.arcsin`, `math.abs`, `math.sign` and `numpy.arcsin` passed the check and stopped the drawing with `AttributeError` or `NameError`. The long prefix `numpy.` is defined in the drawing (builder's choice, same vocabulary as a smoother formula); the alternative (only `np` and `math`, `numpy.` refused with "write np") is open to Eve. In a smoother formula `math.` is numpy (`checked_plot.plot_environment`), so `math.arcsin(x)` works there and is refused in `stat_function` (reported to Eve, not changed). A refused string raises an error naming the fix; before, an unknown name (the documented example `fun: dnorm` among them) printed a warning and left the layer out silently. **Built in W3** (`libs/utils/src/utils/formula_check.py`); wired in ID reconciliation `mutate` (the old `col` name in scope is gone: only `pl`) and in `stat_function`; the transformer's `mutate` site (`polars_with_columns`) is wired in W6. **What Eve loses:** per-row Python functions. Tests: attack cases (`__import__`, `().__class__`, `lambda`, `getattr`, `pl.read_csv`, `pl.scan_parquet`) and a mutation check.

**Dates from text** (item 418, Eve 2026-12-23; same rule as FD07 for a declared column). A formula and a `polars_cast` step never guess how a date is written: the four parsers need a written `format` that can give the value, and a cast from text (`Date`, `Datetime`, `Time`, also inside a `List`, or through `replace_strict` with a date `return_dtype`) is refused. A cast from a date or a number is not text reading and is untouched. The recipe check refuses what the declared types show (ST06, ST18); the run refuses the rest, because it knows the real types, including a column it cannot type when the formula is evaluated without a schema. The rule holds in the steps of a table and of a join and in every named place; where no declared type tells, the data check of HOME and BLUEPRINT plans the joins and named places and says the refusal. Inside `list.eval`, `cumulative_eval` and `struct.with_fields` a cast is judged by the inner type. A format with `%Y` accepts a two-digit year: at the run, a year below 1000 that the text does not write with four digits is refused, in the words of a declared column (PROVISIONAL).

**Plot texts** (PLOT-TEXT-RUNS-CODE-1, the same decision as the formula check: a text of a recipe must not be able to run code; the text is read as syntax and is never run before it passes). plotnine evaluates three kinds of text that a layer can hold, and every other text of a layer was tried and is not evaluated. (1) The `formula` of a smoother is read by patsy as Python: it is allowed only as `x`, `y`, numbers, the operators of a model formula (`+ - * / : **`, comparison inside a call), the patsy functions `I`, `C`, `bs`, `cr`, `cc`, `te`, `center`, `standardize`, `scale`, and the names of `MATH_FUNCTIONS` (bare or as `np.name`, `numpy.name`, `math.name`; `pi` and `e`); a call has numbers and `True` or `False` as options; an exponent is a number up to 100; no text in quotes, no list, no subscript, no attribute other than the module name of a math function. (2) A facet variable that is not a column is evaluated by plotnine as an expression: the checker accepts only a plain column name (letters, digits, underscore, space, dot, dash), the plot factory accepts only an exact column of the data, after splitting `a ~ b` and `a + b` as plotnine does; a computed facet is made by a recipe step first. (3) The function string of `modif_stat_function` (already checked in the factory) is now checked in the checker too. The plot factory also gives plotnine a clean evaluation environment (numpy maths only), where before the formula could see the local names of `VizFactory.render`; because of that `np.log(x)` and `log(x)` in a smoother formula now work (before, they stopped with a name error). Refusals are check PS06 and read "what happened. Suggestion: ..." (a fix that starts with `Suggestion:` is shown without the `Fix:` label), naming the plot, the layer and the refused part. A facet is handed to plotnine as a list of exact column names, never as text (plotnine cut `~Collection year` at the space and drew the panels of `Collection`). **The export report** (`report.qmd`, a Quarto file that the app renders) is a fourth place where a text reached code: a plot title, a label, an audit reason or a parameter with a fenced or inline Python cell ran when Quarto could execute Python (proved with a marker, 2026-11-16). Every text of the report passes through `app/modules/qmd_text.py` (one line, escaped for Markdown, tables, shortcodes, HTML, front matter (a title is Markdown and, for a PDF, TeX) and Mermaid, and reading the same; a text that could be an inline expression is never a code span), a test reads the handler so that a new raw insertion fails in any form (f-string, `+`, `.format`, a variable), and `quarto render` has `--no-execute` (the report has no cell of its own except the Mermaid diagram, which Quarto draws itself). What a recipe loses: a facet written as an expression (`func(a+1)`), a smoother formula with a variable other than `x` and `y`, a category (`C(g)`) of another column (plotnine did not see it before either).

**Paths** (DEC30, replaced in part by D-0967, D-0968, D-1022; W5). A recipe names no data file. Shape rule on a path of the example-data file of a template: not empty, no web address (PA01); a path of the example-data file starts at the recipe's own folder, may go up (`..`), be absolute or start with `~`, and the file it names must end in an allowed folder: the project folder, a folder of the deployment's `locations`, or the folder of the pipeline data file (D-1148, D-1596; PA02 removed). "The project folder" is the folder of the app itself (the one that holds `app/` and `libs/`, or the release folder) and the deployment's `project_root`; the folder the app happens to be started from is not allowed. A caller may name more folders (the recipes folder of a view, a BLUEPRINT draft's own folder, the folder of an upload); a list never does. Sessions, imported bundles and BLUEPRINT sessions read their own copies. The refusal line names Data Import only when the app has it (`data_ingestion_enabled`). The file that is judged is the file that is opened. A Gallery example reads its bundle's own `example_data.tsv`. `scan_parquet` and `sink_parquet` are no longer recipe actions.

**Known limit, written down:** a formula that is allowed can still be slow or large; nothing stops heavy computation. **Open, not decided (2026-11-17):** (a) a formula can still raise a Polars `PanicException`, which is a `BaseException` and not an `Exception`; code that catches only `Exception` does not catch it. `pl.Object` is refused and parked (D-0230). Other panics are not caught and remain: found by a run on 2026-11-17, `str.json_decode(pl.Unknown)`, `str.json_decode(pl.Binary)` and `str.json_decode(pl.Array(pl.Unknown, 2))` still panic. Whether to refuse these types there too is asked of Eve, not decided. (b) `pl.field(1)`, `pl.field(pl.col('b'))` and `pl.field('a', 'b')` pass the check and then stop with a plain Python `TypeError` instead of the app's formula error. This is loud, not a safety matter; not decided. A recipe from outside is unverified until it passes the checker. A bundle is verified by hash against its own record; that proves it was not changed, not that it is safe.

## 16. Recipe ids and file names

| Rule | Detail | Decision |
|---|---|---|
| The `id` key equals the file name without `.yaml` | the id is the recipe's identity in the selector, the caches, the stored files, the sessions and the export; the check T05 refuses a difference; there is no top-level `type:` key | ADR-092 (moves here), D-0033 |
| Hyphens and underscores are both free in a file name | `my-recipe.yaml` and `my_recipe.yaml` are both allowed; no check may refuse either character; the dated form `<name>_<isodate>` needs both | D-0483 |
| An id or a table id that holds `@` is refused | the stored files are named `<recipe id>@<table>...`, so `@` would make the name ambiguous; the refusal is in plain words. The refusal is stated only in `rules_data_engine.md` ("Tier 1", PROVISIONAL); no ledger line says it; the stored-name form itself is D-0771 (CONSOL-DATA-ENGINE keeps the build side) | none (PROVISIONAL) |
| Letters are allowed in every id, name and file name (D-1279, D-1286, 2026-12-12) | recipe id, table id, plot id, group id, labels and every file and folder name the app writes may hold letters such as æ, ø, å. Built (task NORDIC-NAMES-END-TO-END, branch `task/nordic-names-e2e`): the id form rules (`utils/portable_names.py`, `recipe_check.py` P03, N01, N02), the completion marker pattern E06 (`recipe_spec.yaml` `marker_pattern`, `id_completion.py`), the export names (`app/modules/export_names.py`: letters kept, NFC, a guard so that two table folders never share a name), the browser ids (`_bid`) and the stored names (NFC). Not verified on a real Windows or macOS: the report of the task lists it | D-1279, D-1283, D-1286, refining D-1164, D-1177 |
| Plot ids are snake_case (a hyphen is allowed, D-1344) and unique inside one recipe | P03 (snake_case), P07 (a plot id written in two groups of one recipe); two recipes may use the same plot ids, and plots can be reused between recipes, each read from its own recipe and table. X5, the recipe-set check, is removed (section 10) | D-0771, D-1168 |
| No two recipes of the folders the app reads share an id | option a is built as a check script, `assets/scripts/check_recipe_ids.py` (refuses two recipes with the same id in the folders it is given); the same check later from TEST_LAB and at save in BLUEPRINT is planned. Option b (the app remembers the folder each id came from and refuses a repeat at start, switched by a key of the deployment file) is planned, not built, the key is not decided | D-0914, D-0923, D-0924 |
| Names must not be too long | every stored name of a recipe (recipe id, table ids, plot ids) must fit the path budget of the stored files (`utils.path_length.USER_DATA_RELATIVE_BUDGET`), measured as the id is: no room is counted for an `<id>_audit` name, because no file is written under it (D-1292, D-1348). HOME's gate refuses a recipe over the budget with a plain line (it is a structure problem: it depends on the text and the system only). Guidelines for names made in BLUEPRINT and elsewhere are DECIDED; whether BLUEPRINT enforces them is not checked | D-1115, D-1117, D-1126, D-1165 |
| The audit recipe is `<id>_audit` (the name only; no path room is counted for it, D-1348) | its `id` equals its file name and differs from the original's (section 7.9); HOME builds it in memory from the session's flat copy of the recipe with the audit steps added, named with `_audit`; no export writes it as a file (ES-6, D-1311) | D-0977 |
| A recipe exported from BLUEPRINT gets a dated name `<id>_YYYY-MM-DD` (the dated-name rule is DROPPED, D-1552, 2026-12-19; the form of the name is open) | BLUEPRINT exports only a recipe that passes the check (HOME would open it); it may write the example-data file `<id>.data.yaml` beside it | D-1142 |
| The example-data file is not a recipe | `<template id>.data.yaml` is paired with its template by the id it holds (`recipe_id`); every discovery of recipes leaves it out (`utils.example_data.is_example_data_file`) | D-1022, D-0967 |

## 17. The example-data file and the pipeline data file

A recipe names no data file (D-0967, built in slice W5): the file of each table comes into a session by an upload, by the example-data file of a template, or by a pipeline's data file. How the session copies and uses these files is in `.claude/design/session_register.md`; this section is the FORMAT of the two files.

**The example-data file** `<template id>.data.yaml` (D-1022; settles name and format; code: `libs/utils/src/utils/example_data.py`). It sits in the folder of the template. It is not a recipe: it is not checked by `check_recipe` and every discovery of recipes leaves it out.

```yaml
recipe_id: 1_test_data_ST22_dummy      # pairs the file with its template (not the file name alone, D-0967)
tables:
  Summary:
    path: ../data/1_test_data_ST22_dummy/test_data_Summary_20260307_105756.tsv
    comment: optional, where the file came from
```

| Key | Required | Meaning | Decision |
|---|---|---|---|
| `recipe_id` | yes | the id of the template the file belongs to | D-0967, D-1022 |
| `tables` | yes | mapping `table id -> entry` | D-1022 (the key names `tables`, `path`, `comment` are PROVISIONAL: the builder's, Eve has not seen them) |
| `tables.<id>.path` | yes | the data file of that table | D-1022 |
| `tables.<id>.comment` | no | where the file came from | D-1022 |

**Paths** (D-1148, D-1225, D-1226). A path starts at the recipe's own folder (the folder of the example-data file). It may go up with `..`, be absolute, or start with `~` (the user's home folder; PROVISIONAL). A web address is refused (PROVISIONAL: the app does not download files). The recipe check is only the shape (PA01: not empty, no null character, no web address). The file must also end, after `..` and links are followed, in an allowed folder: the project folder, a folder the deployment file already names (`locations`), or the folder that holds the pipeline data file (`pipeline_data` or `SPARMVET_PIPELINE_DATA`, named by the operator); `~` works only when the folder it leads to is allowed. A path that ends outside is refused for its table with one plain line that names it and a Suggestion line (words PROVISIONAL); a list or a recipe cannot widen the folders, only the deployment can (D-1596; no new key). The reader is `utils.data_folders` (`read_example_data(allowed=)`); the app builds the folders once, `Bootloader.allowed_data_folders`. A session, an imported bundle and a BLUEPRINT session read their own copies and still open. The ban on absolute paths in code stays (D-1226; the table of where each is allowed is in `rules/workspace_standard.md`, "Relative Path Authority"). A listed table the template does not have, a path that fails its check or a file that is not there is named and nothing is imported for that table (D-0764). BLUEPRINT may write the file with data copies beside the exported recipe (D-1142).

**The pipeline data file** (D-0974, D-0976, D-1007). A pipeline writes the same kind of file, so that the app imports what it lists without user interaction. The deployment names it in the setting `pipeline_data`; the environment variable `SPARMVET_PIPELINE_DATA` overrides the setting for one run (D-1007). Its relative paths start at the project root, the one place D-1148 does not name (D-1048: the deployment's `project_root`; without one the folder the app is started from). The details of the location are not decided (D-0976). What HOME does with it (copy into the session, all or none, no question) is in `session_register.md` section 9p; built state not checked here.

**What is gone** (D-0967, D-0968, W5): the `source.path` key (refused by S05), the `data_lookup` setting of the deployment (a deployment that still writes it does not start), any fallback that finds a file by the table id.

## 18. The recipe writer (how BLUEPRINT and the tools write a recipe)

- **One store: the text of the file** (D-1139). BLUEPRINT's save changes only the lines the user edited. Each edit is placed into the text at the positions PyYAML reports, the result is read back and compared with the intended recipe (same keys in the same order, same values of the same types); a failure is a refusal with its reason, never a silently different recipe. Every other line stays as it was, including the comments, which are pointers for the recipe maker (D-0174). No new YAML library (D-1139). Code: `libs/utils/src/utils/recipe_edit.py` (the edits), `recipe_factory.py` (the one writer of the text of a new block, D-1135, D-1155). A tool that writes a recipe never uses a dump that loses comments (section 6.2).
- **Forms come from the specification** (D-1135, D-1140). BLUEPRINT adds no rule of its own: its forms come from `recipe_spec.yaml` (the `keys:` block of each element: kind, source of the allowed values, one help line) and the registries (the `ui_schema` of an action and a plot component, with an optional `help` per parameter); the user can add every field the specification defines (the info card, the comment fields of every element and step). The checker alone judges where a step may go (the registry field `context` is removed for actions, D-1140; `utils.recipe_check.actions_at`). The `keys:` blocks add no key and no requirement and no `format_version` bump (D-1140).
- **Input fields** are pre-filled from the data; the user corrects a type and may delete the entry of a column that should not be imported (a table need not import all its columns; D-1153). A suggestion of a type is a suggestion; the type in the recipe is the user's (D-1188, TEST_LAB).
- **The test that protects the writer** (D-1139, D-1197): `libs/utils/tests/test_recipe_edit_property.py` runs edits over every shipped recipe and fragment and shows that nothing else changes. A fixed sample runs in every normal run; the full corpus (about 29,000 edits, about 2.5 minutes) runs with the full browser run and whenever `utils/recipe_edit.py`, `utils/recipe_factory.py`, `utils/recipe_spec*` or a recipe file changes (D-1197).
- **Undo** is a byte-exact journal of the texts before and after (`recipe_edit.Journal`); it stops when a file was changed outside the journal. Several edits can be one change (branch actions).
- **Every writer emits `spec_version: 1`** and the engine lines, and is tested to keep the comments of a fragment it edits (section 6.2, V01 to V04).
- **What BLUEPRINT edits** is its own copy: it never edits a session's copy of a template (D-0847, D-0848), and a recipe reaches HOME by the user's move (D-1134, D-1142). The behaviour of the screens is in `.claude/design/spaces/BLUEPRINT.md`.


## 19. Tests that follow from this document

- One small invalid recipe per row of section 11: HOME refuses it, Blueprint reports it, the message holds the fix. A shared helper builds a minimal valid recipe so each test changes one thing.
- One test per row of section 12: the old form is refused and the message names the new one.
- Every shipped recipe of every kind in section 3 passes `check_recipe` with zero errors and zero advice (the retest scenarios with exactly their one planned fault). It replaces the recipe-folder test, the template test and the hygiene test, which become views of the same check.
- Shape tests (`TEST-SHAPES-1`): the shipped recipes as fixtures for no join, no key, another key name, no population table, long format.
- **Registries (section 8):** AR2 to AR6, the plotnine argument test, and the three new ones: prefix equals the `polars` field; every `polars_` action equals the direct Polars call (probe frame); no behaviour default other than the Polars default; no registered action name as a string outside the registry and the constants module (R4).
- **Container forms (5):** one test per refused form (a list where a dictionary belongs and the reverse, a bare string field, a flat `steps`, a wrapper key); a duplicate key is found by the loader; a removed `final_contract` is refused with the `polars_select` correction; after migration the plots that used a contract still render.
- **Order and ids (5, 7.5):** groups and plots keep their tab order; the hash changes when the order of steps changes and does not change when an `id` or a `comment` changes; a repeated or non-text `id` is refused; an app-inserted step has an `audit_` id; the copy minus the marked steps equals the original; a scan test requires `sort_keys=False` for every `yaml.dump` and `safe_dump` of non-test code.
- **Messages with the correction (5.1):** for each container-form check the message contains the generated corrected text; HOME's gate, Blueprint's Validate and the import screen show the same message.
- **Types and missing values (7.3, 7.4):** a table of declared dtype to resulting dtype through the ingestor for every dtype of the allow-list (the probe test pinned to the installed Polars); `2022.0` into `Int64` fails and names the value; each refused old name gives its message; `null_values` and `strip` are applied before the cast, in the defined order; a missing `null_values` or `strip` or `type` is refused; the migration writes today's 14 texts and no table changes.
- **Format version:** one test per V01 to V04; every shipped recipe, template, gallery example, written recipe and forked recipe carries `spec_version: 1`; `effective_run.yaml` records it.
- **Engine keys (DEC50 to DEC57):** the old shapes are refused with the key, the new form and the tool (S06, J07, P01, G01, PD02); an unknown engine value is refused at every level with the decided words (T06); a step in a block of another engine is refused (EN02); every registered name has an engine (EN03); the code chooses the entry by the value (stand-in engines in the tests); the keys: a changed tier engine changes that tier's key and the keys after it, a changed plot engine changes no table key, the cache version is the constant `ENGINE_CACHE_VERSION` in `table_keys.py` (5 was the engine as an argument of the key); the export record holds the engines; each of these fails when the new behaviour is switched off (break-once).
- **The `from:` form (F01 to F12):** one refused recipe per code and per kind of place, the message holding the fix (`libs/utils/tests/test_recipe_check_from.py`); every shipped recipe and Gallery bundle passes; the place "steps for this plot" passes only in the profile `audit` and only in its one shape.
- **Comments:** a recipe with `#` comments passes untouched; every writer (Blueprint save, the migration) keeps the comments of a fragment it edits.
- **Security (section 15):** attack tests for the formula check at every site, `!include` outside the folder, a path outside the allowed roots, zip-slip and `report.qmd` (HOME session).
- **Gallery protection:** the committed `gallery_index.json` equals the index rebuilt from the bundles; a bundle written by `GalleryManager.submit_example` passes the checker; every bundle renders its preview through the app path; every taxonomy term is in the vocabulary; the tag strip of each `example_meta.md` equals `taxonomy`.

## 20. Errors of a recipe from a data-science point of view (not format errors)

The format makes a recipe readable and checkable; it does not make it right. Eve's rule: those errors are fixed, not documented.

| Recipe | Known errors | Status |
|---|---|---|
| `1_test_data_ST22_dummy` | R1 `ST22_Anchor` joins two long tables (617 rows for 42 samples, `virulence_count` wrong for 18); R2 samples with only unknown phenotypes scored 0 (4 of 42); R3 the MLST plot shows 33 of 42 samples without saying so; R4 `virulence_variants` (replaced on 2026-12-21 by `virulence_by_sequence_type`, D-1691; the row is the review as it was) unreadable (16 panels) and coloured by a constant of the resistance table | agreed 2026-11-12; issues #67, #69, #70; task `RECIPE-ST22-FIX-1`; done **before** the ST22 descriptions are finalised, so they describe the corrected tables |
| the other pipelines (Abromics, `demo_abromics`, `figshare_integration`, `stress_test_master`, `2_` and `3_` ST22) | not reviewed one by one: Abromics was scanned (its one row-multiplying join, MLST by VirulenceFinder, is one-to-many and expected) but its plots were not looked at | a data-scientist pass per recipe (grain, joins and row counts, missing values, every picture) as part of its migration, #78 |
| templates, retest, gallery, transformer test recipes | not reviewed | gallery: every preview is looked at when regenerated; test recipes: their tests have raw-file oracles |

What the checker can catch of these (structure only): an ignored key (#66), an unknown parameter, a join that multiplies rows (#68, an advice with rows before and after). It cannot decide that a score of 0 for "unknown" is wrong; that stays the data scientist's review. A new risk of the same kind, now visible: the text `NA` read as a missing value in an identifier column (7.3).

## 21. Open for Eve

One point is still open (O10, for the data owner). O13 ("form 3", derived tables with `from:`) is settled by the `from:` change (below). Three contradictions between this page and the code are listed at the end of this section; neither is decided here.

| # | What | The sources | Question |
|---|---|---|---|
| O10 | **Is `NA` a missing value in the shipped test data?** Measured 2026-11-13: 2856 of 176162 cells in 33 test files match one of the 14 texts, almost all `NA` in `metadata_isolation_method` of the VirulenceFinder files. Only the data owner knows. Not a matter of the format | the earlier draft (Q4) | Ask the data owner; it belongs in `FOR_EVE/QUESTIONS.md` |

### Settled by Eve, 2026-12-12 (FOR_EVE items 173 to 175, 179 and the id rules)

| # | What | Settled by |
|---|---|---|
| O1 (173) | `column` or `columns` for one input column | D-1274: `modif_filter` takes one column, `column` (her later answer of 2026-11-13, recorded late; replaces in part D-0034 H1). Every other action keeps the `columns` list. `step_top_n_other` takes `column` as built; whether D-1274 names it is not stated (task DOC-FIXES-2026-12-12 point l) |
| O2 (174) | `derive_categories` | settled by D-0037 (where Polars can do it, the Polars action and nothing else; the `step_` actions are `step_top_n_other` and, since 2026-12-24, `step_complete`, item 514) and D-0273 (no code run from recipe text); a lookup is a `polars_join`. D-0038 is an agent line and a consequence of D-0037, not a decision: no replacement, no new line. Removed from the code 2026-11-13 (commit d63d3f3d) |
| O4 (175) | The form of the audit recipe | D-1280: ONE form, plain steps with the reason in `comment` and the audit id, in HOME's copy (no export file); replaces D-0332 and D-0329, in part D-0541 and D-0354; confirms D-0780, D-0790, D-0977, D-1268. **Built** (task AUDIT-ONE-FORM, 2026-12-12): the two-list form and AU01 to AU04 are removed; the old wording is archived |
| O5 (176) | Tier 2 and filtering | agent-only, settled: tier 2 may filter. D-0818 (a step at the T2 of a join with no tier-2 steps creates its tier 2; her reason: filters may be needed in T2 that cannot be written in T1), D-0022, D-0535, D-0541 (audit steps at every tier). The checker restricts only the joins to tier 1 (ST05). The old texts (`protocol_tiered_data.md` line 15, `rules_data_engine.md` line 65) are to be corrected (task DOC-FIXES-2026-12-12 point a) |
| O9 (177) | R2, R3, R7, R10 of section 2.3 | agent-only. R7 is dissolved by D-0037 (one `step_` action remained; `step_complete` was added on 2026-12-24, item 514). R10 (a column dry run) has no record and is an agent idea, not hers. R2 and R3 are agent recommendations, not decided and not asked |
| O11 (179) and the id rules | The group id, and the ASCII id rules | D-1279 and D-1286: letters are allowed everywhere, ids are of the portable set. Built, task NORDIC-NAMES-END-TO-END. Decided (D-1305, 2026-12-13): a GROUP id is NOT of the portable set; it is free text except characters no file name can hold, so the shipped recipes are not renamed |
| O12 | Eve's change of DEC41 on 2026-11-14 | D-1261 holds it (recorded 2026-12-12, replaces in part D-0036 DEC41): the Polars methods that have no action yet start now, each as a `polars_` action |
| O13 | "Form 3": derived tables with `from:` in a block of their own (`derived_tables`) | settled by the `from:` change: every place writes `from:` (D-1424), and the derived places are named T2s and named T3s written INSIDE their table, not in a separate list (D-1452). `derived_tables` stays an unknown top-level key (T03). A joined table of a joined table stays not built (D-0344) |

### Other settled points (the document is already fixed here; the sources named still say the old thing)

| # | What | Settled by | Sources still stale |
|---|---|---|---|
| O3 | A new key of `plot_defaults` needs a ledger line of Eve and a change of `recipe_spec.yaml`; "extend by ADR amendment" has no home | follows from D-1259 and D-1260 (the ledger is the one source of decisions); a consequence of them, not their text. The rule that a new key needs a ledger line and a change of `recipe_spec.yaml` is the agents' consequence | `rules_data_analysis_recipe_structure.md:214`, `plot_config_cascade.md:223` |
| O6 | The id log is one file per session: `<app folder>/SPARMVET-VIZ_APP/logs/id_logs/<session id>.id_log.yaml` (`session_register.md` on dev) | D-0748, D-0894, D-0725, D-0982, D-0983 | `rules_data_analysis_recipe_structure.md` section 13 (`<recipe id>`), the old text of this document (`_id_logs`) |
| O8 | A self-join (every join of a table with itself or with a table joined before) is a warning, never an error | D-0183 (replaces in part D-0078); the J12 row is as wide as the code | the ADR-102 note (goes with the ADR log, D-1259) |

**Known gaps between what is decided and what is built** (not conflicts):

- `comment` of an author's step enters the key of the stored table, against the rule of 7.5 (task COMMENT-KEY-ENTERS-THE-TABLE-KEY; `table_keys.py:161`).
- A top-level `facet_by` in a plot entry stays allowed beside `mapping.facet_by`; its later refusal is not built (7.8; built state not checked).
- The verification of an audit recipe copy at reopening (fingerprint, hash, 7.9): built state not checked.
- The guidelines for the length of names in BLUEPRINT (section 16).
- The parameter names per role (DEC15): `modif_filter` takes `column` (D-1274); the other actions are as the registry has them.
- The audit recipe has one form (D-1280): built (task AUDIT-ONE-FORM, 2026-12-12); AU01 to AU04 are removed.
- Letters in ids and names (D-1279): the ASCII form rules are still in the code (task NORDIC-NAMES-END-TO-END).

**Contradictions between this page and the code, found 2026-12-20** (reported, not decided):

- `labels` on a schema or a joined table: the key is removed (items 646, 647): a column is shown by its name, with an explanation where the recipe writes one (`description`, `column_descriptions`).
- `recipe_spec.yaml` lines 3-4 still say that changing a key changes `format_version`; D-1525 says the sentence is wrong (the format stays 1), and lines 13-16 of the same file say the contradiction is reported, not decided. The sentence is a code comment (`recipe_spec.yaml`, header): task: correct it, D-1525 is DECIDED. This page follows D-1525.

## 22. Sources consolidated

The checklists are in `.claude/design/consolidation/recipe_format/`, one file per source: every recipe-format element of the source, one row each, with where it went here, or "replaced by D-xxxx", or "belongs to <document>", or "dropped: why". No source file was deleted or changed (D-1258). The ledger was not edited: the proposed "replaced by" marks are in the report of the task.

| Source | Checklist | Complete |
|---|---|---|
| `.claude/design/recipe_format_spec.md` (the text before this rewrite, in git at `c0d361c7`) | `recipe_format_spec.md.md` | yes |
| `.claude/design/recipe_format_work_order.md` | `recipe_format_work_order.md.md` | yes (history of the work) |
| `.claude/design/adr_100_recipe_format_1_draft.md` | `adr_100_recipe_format_1_draft.md.md` | yes |
| `.claude/rules/rules_data_analysis_recipe_structure.md` | `rules_data_analysis_recipe_structure.md.md` | complete for its format part |
| `.claude/rules/rules_data_engine.md` | `rules_data_engine.md.md` | complete for its format part |
| `.claude/rules/rules_agent_role_bioscientist.md` | `rules_agent_role_bioscientist.md.md` | complete for its format part |
| `.claude/rules/rules_gallery_standards.md` | `rules_gallery_standards.md.md` | complete for its format part |
| `.claude/rules/rules_viz_factory.md` | `rules_viz_factory.md.md` | complete for its format part |
| `.claude/design/plot_config_cascade.md` (section 7: `plot_defaults` schema, per-plot override) | `plot_config_cascade.md.md` | complete for its format part |
| `.claude/knowledge/protocol_tiered_data.md` | `protocol_tiered_data.md.md` | complete for its format part |
| `.claude/knowledge/data_analysis_recipe_data_contract_rules.md` | `data_analysis_recipe_data_contract_rules.md.md` | complete for its format part |
| `.claude/knowledge/project_conventions.md` | `project_conventions.md.md` | complete for its format part |
| `.claude/knowledge/architecture_decisions.md` (ADR-013, 014, 024, 041, 083, 092, 100, 102, 103, 104) | `architecture_decisions.md.md` | complete for its format part |
| `docs/appendix/data_analysis_recipe_structure.yaml` | `data_analysis_recipe_structure.yaml.md` | complete for its format part |
| `docs/appendix/Standards_yaml.qmd`, `docs/user_guide/blueprint_data_analysis_recipe_authoring.qmd`, `docs/user_guide/good_practice_recipes.qmd`, `docs/foundations/data_contracts_adr.qmd`, `docs/reference/wrangling_guide.qmd` | `docs_recipe_pages.md` | user documentation, not consolidated: it points here |
| `.claude/design/studies/blueprint_2026-12/round2/design.md` (sections 1.3, 2.2 to 2.5, 6.2, 6.3) | `blueprint_round2_design.md.md` | complete for its format part |
| `.claude/design/studies/testlab_2026-12/round4/design.md` (sections 10.3, 11, 11.1) | `testlab_round4_design.md.md` | complete for its format part |

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `rules_ui_dashboard.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- The Pipeline Builder Scope (rules line 70): `build_polars_pipeline`, `libs/utils/src/utils/t3_translator.py`

**From `rules_data_analysis_recipe_structure.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- sparmvet_brand | #345beb, #10a395, #ffc107, #d62828, #6c757d, #6a4c93 (rules line 246): `#6a4c93`
- itself is unchanged: it still calls exit_if_errors (sys.exit) on a bro (rules line 258): `sys.exit`
- process) runs validate_data_analysis_recipe() (app/shared/gate.py, sha (rules line 270): `name_check`, `validate_data_analysis_recipe()`
- bootloader.available_data_analysis_recipes: it can never be selected a (rules line 273): `bootloader.available_data_analysis_recipes`
- default. It is recorded in bootloader.rejected_data_analysis_recipes w (rules line 274): `bootloader.rejected_data_analysis_recipes`
- The data, when the user chooses the recipe, never by itself (rules line 277): `Bootloader.data_status(name)`
- BLUEPRINT: manual, advisory (rules line 314): `btn_bp_validate`
- Contact resolution, two tiers, no fabrication (rules line 317): `resolve_contact()`
- deployment's branding.contact (config/deployment/.../.yaml), else noth (rules line 319): `branding.contact`, `config/deployment/.../*.yaml`
- read_data_analysis_recipe_header(path) reads info.contact via a bare y (rules line 323): `read_data_analysis_recipe_header(path)`, `yaml.safe_load`
- No recipe open (issue #38, D2, D-0741) (rules line 326): `Bootloader.get_default_data_analysis_recipe()`
- bootloader.has_usable_data_analysis_recipe says whether any recipe pas (rules line 328): `bootloader.has_usable_data_analysis_recipe`
- validate_data_analysis_recipe() (caught internally — ConfigManager's o (rules line 342): `sys.exit`, `validate_data_analysis_recipe()`
