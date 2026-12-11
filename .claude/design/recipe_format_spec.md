# Recipe format specification (format version 1)

**Written for:** Eve, to review. Once confirmed it is the base of the checker, the tests, the rule file and the user documentation.
**Status:** DRAFT, cleaned on 2026-11-13 (task SPEC-CLEAN-1). Nothing is built from it yet except the registry fixes of issue #87 and the strict import. It holds what is decided and why. The discussion that led here is in git (the last commit before the clean-up is `a392b549`), in the issues (#73 and its children), in `.claude/design/outdated/` (the earlier drafts) and in `.claude/design/home_evidence/actions_and_polars_2026-11-13.md` (the evidence, cited here by section number).
**Tags.** **DECIDED**: Eve decided it (date), or an ADR does. **RECOMMENDED**: the two sessions agree, Eve has not answered. **OPEN**: a question, with its recommendation if there is one. **CODE**: a fact read or run in the code (file:line). A tag in brackets after a heading applies to the whole section.
**Old labels.** The labels `O1` to `O33` and `N1` to `N14` of the earlier drafts are kept in the column *Ref*, because issues, tasks and the evidence file use them; a bare number there is a row of the earlier decisions table. Decisions are `DEC01` to `DEC57`, recommendations `R1` to `R11`, open questions `Q2` to `Q5` (`Q1` was answered, DEC49); the registry gaps of section 8 are `RG1` to `RG6`; the gallery design points are `D1` to `D7`.
**Terms.** *Recipe* = a data analysis recipe, a YAML file. *Schema* = a data schema (one input table). *Collection* = a join, or a schema that is plotted directly. *Tier 1/2/3* = the steps that build, reshape and finally audit a table.
**Amendment of format 1 (2026-11-17).** Format 1 was amended before its first release, on 2026-11-17, by decision of Eve (D-0236: "Format 1 is amended before its first release; no format 2"). The amendment is in section 2.1 (DEC50 to DEC57): a tier is its own key with an optional `data_engine` and `steps`; a plot entry holds its content directly with no `spec:`; the app-side name is `ui_label` (and, since the names pass of 2026-11-23, the only one: `ui_title` is removed); the engines are used and may be named per tier and per plot; four dead `plot_defaults` keys are removed. Every place of this file that showed the earlier shape was changed in the same pass; where it names a place by its earlier name, the text says so. The status line above dates from 2026-11-13: since then the checker, the loader, the rewrite tools and this amendment have been built.
**RULE** (Eve, 2026-11-13): the recipe describes the science (data science); it must be correctly designed and correctly applied. What the recipe specifies must be done. Libraries that depend on it must be science compliant.

## 1. How it works, on one page

- **One format, one checker, one place for the rules.** Every recipe (pipelines, templates, retest scenarios, transformer test recipes, gallery examples, recipes written by the app) is a YAML file in format version 1, checked by the same function, `check_recipe`, in `libs/utils`. HOME's load gate, Blueprint's Validate, the importer, the scripts and the tests all call it through one adapter (section 14).
- **Unknown keys fail. Nothing old is tolerated.** A key that nothing executes or displays does not exist. An old name is refused at once and the message names the new one. A recipe in another format version is refused and the message names the migration tool.
- **A wrong form is refused with the correction.** The message says where, what is wrong, and shows the corrected text.
- **The form of a container follows what depends on it** (section 5): named things are dictionaries, ordered operations are lists, and the two named things whose order is meaning (`analysis_groups`, `plots`) are ordered dictionaries with safeguards.
- **Every choice is written in the recipe.** An action has no hidden default: a parameter that changes the result is required, or its default is the Polars default. The type of every column, how missing values are read, how a filter treats them, how a sort or a join orders rows: all are in the recipe (section 7.5.1).
- **The names of the actions say what they are.** `polars_<name>` is a Polars call, tested against the direct call; `modif_<name>` is a Polars idea with a documented change; `step_<name>` is several calls.
- **The engines are written, and the code uses them** (DEC53). The top of the recipe gives the default engines; a tier or a plot entry may name its own; every registered action and plot component carries the engine it belongs to; a step under another engine's block, or an engine the app has no library for, is refused.
- **Operations come from the registries.** A step is a registered action with the parameters its schema declares; a layer is a registered plot component with the arguments its schema or the wrapped plotnine function declares (section 8).
- **A gallery example is a standard recipe** with a required `taxonomy`, checked in a `gallery` profile (section 9).
- **Writing a description is a rule**, not a habit (section 13). Data-science errors are fixed, not documented (section 18).

The example shows the form. The action names and parameters are illustrative; the registry fixes them (section 7.5.1).

```yaml
id: my_recipe                          # equals the file name
spec_version: 1
data_engine: python-polars             # the default engine of every tier of the recipe (a tier may name its own, below)
plot_engine: python-plotnine           # the default engine of every plot (a plot entry may name its own)
info:
  ui_label: My recipe
  description: >-
    What the recipe answers, for which population, from which data.
entity: {noun: sample, plural: samples, population: Anchor}      # optional
data_schemas:
  Anchor:
    ui_label: Anchor table
    description: >-
      One row per sample (42 rows) ...
    source: {type: local_tsv}          # how the file is read; the file is named in the example-data file (W5, D-0967)
    null_values: ["", "NA"]            # required: which texts mean a missing value (7.3)
    strip: true                        # required: strip whitespace before reading
    input_fields:
      sample_id: {type: String, is_entity_id: true}
      reads: {type: Int64}
    tier1:                             # a tier is its own key of the table: no wrangling container
      data_engine: python-polars       # optional, first key; without it the recipe's data_engine applies
      steps:
        - {action: modif_filter, column: reads, op: ge, value: 1000, na: remove, comment: too few reads to trust}
    tier2: {steps: []}                 # optional; or `tier2: !include Anchor_tier2.yaml` (the file holds data_engine and steps)
  Quality:
    ui_label: Quality table
    description: >-
      One row per sample (42 rows) ...
    source: {type: local_tsv}
    null_values: []
    strip: true
    input_fields: {sample_id: {type: String, is_entity_id: true}}
    tier1: {steps: []}
joins:
  Combined:
    ui_label: Combined table
    ingredients: [{dataset_id: Anchor}, {dataset_id: Quality}]
    tier1:                             # the tiers of a join are written the same way: no steps container
      steps:
        - {action: polars_join, right_ingredient: Quality, 'on': sample_id, how: left, maintain_order: left_right}
        - {action: polars_select, exprs: [sample_id, reads]}   # the published columns, in this order
    labels: {reads: Number of reads}   # display names of columns, shown in the audit dialog
analysis_groups:
  overview:
    ui_label: Overview                 # the short name of the tab (required)
    plots:
      reads_per_sample:                # a plot entry holds its content directly: there is no spec key
        plot_engine: python-plotnine   # optional, first key; without it the recipe's plot_engine applies
        ui_label: Reads per sample     # the short name of the sub-tab (required)
        description: Number of reads of each sample.
        target_dataset: Combined
        mapping: {x: sample_id, y: reads}
        layers:
          - {name: geom_col}
          - {name: labs, params: {title: Reads per sample}}   # the text of the figure is written only in a labs layer
        tier3:                         # optional: steps applied to this plot's table; the key of the tier, then data_engine and steps
          steps: []
      # or the WHOLE entry in its own file (the file holds the entry's own keys, no wrapper key):
      #   reads_per_sample: !include my_recipe/plots/reads_per_sample.yaml
```

## 2. What is decided, what is recommended, what is open

### 2.1 Decided

Each line: the decision, why in a few words, who and when. *Ref* is the label of the earlier drafts.

**Scope, principles, checker**

| # | Decision | Why | Eve | Ref |
|---|---|---|---|---|
| DEC01 | **Scope:** every recipe, in the app and in the tests (transformer fixtures and recipes inside automatic tests included): everything that describes a read of data or a plot | one format everywhere | 2026-11-13 | 1 |
| DEC02 | **Unknown keys fail; no backward-compatible default.** The old-key table (`legacy_keys.py`) only names the replacement in the message; old names are refused at once | recipes are checked first (Blueprint), so nothing needs tolerating; a tolerated error hides a wrong result | 2026-11-13; ADR-099 16(a) | 2, 3 |
| DEC03 | **One checker `check_recipe` in `libs/utils`** for every user of recipes (HOME, Blueprint, importer, gallery, scripts, tests) | one rule set; the layer rules allow it (section 14) | ADR-099 16(g) | 12 |
| DEC04 | **`spec_version`**, an integer, is required in every recipe and in every recipe a tool writes (4.1) | the checker refuses another format and names the migration tool | 2026-11-13 | 11, 22 |
| DEC05 | **`data_engine` (`python-polars`) and `plot_engine` (`python-plotnine`) are required at the top of the recipe, and they are the defaults of the whole recipe.** The list of engine names is open (DEC53): a new engine name ships with an app release; an app without its library refuses the value with "no library for this engine in this app" and lists the engines of the app. Today the two values built are `python-polars` and `python-plotnine` | the engines are part of what a recipe means; amended 2026-11-17 (D-0219, D-0239) | 2026-11-13; 2026-11-17 | 7 |
| DEC06 | **`description` on every element**; where missing it is an advice with the rules of section 13; `label` is the short name (`ui_label` on a group and on a plot entry, DEC52) | the reader who must choose where to filter did not build the recipe | 2026-11-13 | 8 |
| DEC07 | **Comments are possible and specified** (6.2): `#` comments are free and kept by every tool; a `comment` key on `info`, a schema, a join, a group, a plot, a step and a layer; the plural `comments` is refused | the why of a choice must survive; one spelling | 2026-11-13 | 9, 27 |
| DEC08 | **Containers follow ADR-041** and the form follows what depends on it (section 5); a wrong form is refused with a message that shows the corrected text | one rule, and the fix is in the message | ADR-041; 2026-11-13 | 13, 14 |
| DEC09 | **The registries are fixed** (widgets for lists and dictionaries, corrected declarations) and **plot arguments are checked** | plot instructions are part of the recipe (issue #87) | 2026-11-13 | 16 |
| DEC10 | **Errors of a recipe from a data-science point of view are fixed**, not documented (section 18) | the RULE | 2026-11-11/12 | 17 |
| DEC11 | The worked example is `1_test_data_ST22_dummy` | the most advanced, the default of Eve's tests | 2026-11-13 | 18 |
| DEC12 | **The two legacy recipes are removed**: `config/data_analysis_recipes/VIGAS-P/` and `Virulence_genes_APEC_data_analysis_recipe.yaml` in `testing/data/1_test_data_ST22_dummy/Virulence_genes_APEC/` (removed in `4a93f9dd`). `Virulence_genes_APEC_input_fields.yaml` is not legacy (the Abromics pipeline includes it) | no code reads them | 2026-11-13 | 24 |

**Elements of the recipe**

| # | Decision | Why | Eve | Ref |
|---|---|---|---|---|
| DEC13 | `is_primary_key` becomes `is_entity_key`; renamed `is_entity_id` on 2026-11-23 (D-0562, D-0567) | a generic word: the format knows no field-specific term | 2026-11-13 | 4 |
| DEC14 | **The column-name aliases are removed** (`column`, `source`, `source_column`, `target_column` for `columns`, and the other spellings of section 12) | aliases are legacy terms; choose once and apply in the libraries too | 2026-11-13 | 25 |
| DEC15 | **One name per role for the parameters of `modif_` and `step_` actions and for the audit** (H1): input columns are `columns` (a list), outputs `new_column` or `new_columns`, one `separator`. In a `polars_` action the Polars parameter names win (DEC32) | one vocabulary the audit and the forms can rely on | 2026-11-13 | 21, 14 |
| DEC16 | **A schema plotted directly applies its own tier-2 list** (engine fix, issue #77); on a schema that is only an ingredient `tier2` is an error | a list that is never applied is a silent wrong result | 2026-11-12 | 6 |
| DEC17 | **The tier-3 container is in the recipe:** `tier3:` on the plot entry (a mapping with an optional `data_engine` and `steps`, DEC50; before 2026-11-17 it was `steps: {tier3: [...]}`), any registered action, the audit writes filters and drops. The engine must read it, because it is the data of the plot. Until it does, the checker refuses a non-empty list (P05). The order of the change is open (R1). **Status 2026-11-20: built** — the engine reads it (`DataOrchestrator.materialize_tier3`) and P05 is retired (`recipe_check.py:1064`) | the plot must equal its table; HOME rule 19 "fail instead of warn" | 2026-11-13 | 5, 9 |
| DEC18 | **Profiles `run`, `build`, `gallery`, `audit`**; the audit marker `id: audit_<8 hex>_<k>` (an `id` on a step is an error in `run` and `build`); tier-3 steps are data steps (filters, dropped columns) on the plot entry's table. **Later decisions (2026-11-20), not built on `dev`:** in an audit recipe the audit steps are in a second list `audit_steps` of each tier, after the author's `steps`, each with its id and its reason in `audit_comment`; `audit_steps` and `audit_comment` are allowed only in an audit recipe and refused in every other recipe; an audit recipe is a recipe of format 1, the number stays 1 (D-0329, D-0332, D-0354) | `run` and `build` differ only in what an empty placeholder may be | 2026-11-13 | 30, 17 |
| DEC19 | **J08 is an error with a guidance message:** a non-key column present in both tables of a join (silently renamed `name_right` by Polars) refuses the recipe; the message names both tables and the column and says how to rename or drop one | a silent rename gives a wrong column | 2026-11-13 | 23 |
| DEC20 | **The schema-level `info` block, `category` and `sub_category` are dropped**; the recipe-level `info` stays free-form (project, contact, any key) and is shown by HOME | nothing displays them | 2026-11-13 | 28 |
| DEC21 | **Plot-spec metadata:** the gallery classification is the `taxonomy` key on the plot entry (gallery), not part of a pipeline plot spec; `description` is on the plot entry; a note goes in `comment` | "do not confound" gallery and pipeline | 2026-11-13 | 26 |
| DEC22 | **Plot axis and legend titles default to the field `label`**, falling back to the column name (an explicit `labs` layer or override wins). HOME table headers keep the column name; the audit dialog shows "Label (name)". **Status 2026-11-20: not built** (no such default in `libs/viz_factory/src`); and D-0253 (2026-11-18) decides that the figure text (axis names, legend names, figure title) is written only in the `labs` layer, which this default would contradict: the pair is listed for Eve | readable plots without extra work | 2026-11-13 | 29 |
| DEC23 | **`final_contract` and the schema `output_fields` are removed.** The published columns of a collection are the last step of its tier 1, a plain `polars_select` (or `polars_drop`), so every column change is a visible step and the column order is the order of the list. Display names of computed columns go in a `labels: {column: text}` mapping on the collection (display only, in no data key; the dialog resolves a label as the collection's `labels`, then the input field's `label`, then nothing). ADR-013/014 are superseded | "not transparent"; one mechanism; the hashes of the tables do not change; closes #86 by removal | 2026-11-13 | 27, 7, 19 |
| DEC24 | **Strict import:** only the `input_fields` that are written are read; a declared column missing from the file fails; `original_name` matches exactly; the import reports "N file columns are not declared and were not imported". Built (commit `9bfdaf4c`) | `input_fields` becomes the typed list of what the app reads | 2026-11-13 | 22 |
| DEC25 | **`original_name`** stays on input fields (the exact header in the file); it has no meaning elsewhere | the ingestor renames to the slug, recipes use plain names | 2026-11-13 | 16 |
| DEC26 | **The id-first rule is a recommendation to the recipe maker**, done by steps in the recipe. Nothing in code enforces or verifies it; the recipe must work without assuming the id is the first column. Ingestion imposes no declared column order; a recipe that needs an order writes a step. The audit's own refusal to drop a key (UI contract 12g.3) is a rule of the audit and stays | no hidden rule inside an action | 2026-11-13 | 32 |

**Types, missing values, paths**

| # | Decision | Why | Eve | Ref |
|---|---|---|---|---|
| DEC27 | **`type` is required on every field and is any Polars dtype a text file can hold** (7.4). The declared dtype goes to the CSV reader; the reader fails strictly and names the value. `categorical` is refused with the message "this was String"; `Categorical` stays a type for those who want it; the levels of an `Enum` are the key `categories` (Polars name); the unused `@category` column selection is removed | one vocabulary (Polars); `categorical` was a tweak (String at ingestion, Categorical in the validator); a later cast from text does not work for `Boolean`, `Datetime`, `Time`, `Decimal` | 2026-11-13 | 24 | (see the note of 2026-11-15: the standard follows Polars; the capitalised `Categorical` and `String` are both valid types. The old lower-case word `categorical` is still not a type name of the format.)
| DEC28 | **Missing values have no default.** `null_values` (a list of texts, `[]` allowed) and `strip` (true or false) are always stated in the recipe. Ingestion reads text, applies them, then casts. The documentation warns recipe makers (null, NaN, the text `NA`; Polars has null and NaN, no NA). Placement: one setting per data schema, with an optional override per field, to limit friction (Eve, 2026-11-13). | the right answer depends on the data; today's hidden sanitiser turns `NA` (Namibia) into a missing value | 2026-11-13 | new |
| DEC29 | **A filter always states its missing-value rule:** `na` is a parameter of `modif_filter` and is required, because it follows from DEC33 (no hidden choice); Eve accepted `modif_filter` with `na` | a default silently changes which rows a figure counts | 2026-11-13 | 25 |
| DEC30 | **Paths: no engine change.** The deployment's `data_lookup` already has `data_analysis_recipe_paths` (the `source.path` of the recipe, the development fallback) and `by_dataset_id` (production: the file is found by dataset name in `raw_data`; the recipe's path is ignored). The path-shape rule (no absolute path, no `..`, no `~`, no URL) applies to a development path only. Optional later: move development paths out of the recipes. **Replaced by D-0967, D-0968 (2026-12-02; built in slice W5, 2026-12-04):** a recipe names no data file; `data_lookup` is removed; the path rules move to the example-data file (D-1022) | how data reaches a deployment is the deployment's business | 2026-11-13 | 31 |

Note 2026-11-15 (Eve): DEC27 was a refactoring choice for the shipped recipes, not a rule of the standard. The recipe standard follows Polars: both `Categorical` and `String` are usable and written as such; the type names are Polars' names. The shipped recipes change to `String` where the field is plain text and stay `Categorical` where the order of the categories or memory matters; the list is being prepared by the scientist viewpoint and nothing is migrated before Eve has seen it. (Replaced 2026-11-15, same day, by the decision below; the sentence above is kept as the earlier note.)

Decision 2026-11-15 (Eve), CATEGORICAL-MIGRATION-1: the shipped recipes declare `String` where the category is nominal (a different level order on a plot is accepted when the counts per category are equal); a category whose order has a meaning is `Enum` with the order written in `categories` (figshare `predicted_phenotype`: `[S, I, R, NI]`); the wrong-type `value` of the stress recipe is `Float64`; one `Categorical` field (figshare `breakpoint`) stays as the documented example. The three date fields wait for Eve's answer. The standard itself keeps both types.

**Names and actions** (7.5.1)

| # | Decision | Why | Eve | Ref |
|---|---|---|---|---|
| DEC31 | **Prefixes:** `polars_<name>` for a Polars call, `modif_<name>` for a Polars idea with a documented change, `step_<name>` for several calls; no unprefixed action name remains. A registry field `polars: exact / wrapper / modified / composite` plus `wraps` says the same in data and Blueprint shows it | "an action that is not Polars must be seen by its name" | 2026-11-13 | 7, 12 |
| DEC32 | **A `polars_` action behaves exactly as Polars:** the Polars name, all Polars parameters with the Polars names and defaults; a test compares it with the direct Polars call. A special need is a separate `modif_` action, or better, is written in the recipe | we must KNOW that it works | 2026-11-13 | 1, 9, 14 |
| DEC33 | **No hidden choice anywhere:** a parameter that changes the result is required, or its default is the Polars default; for `modif_` and `step_` a default is allowed only when the parameter is "off when absent" | transparency; the registry test makes it executable | 2026-11-13 | 13 |
| DEC34 | **Determinism is a required parameter, not an action default** (`maintain_order`, `keep`, `seed`, `n` or `fraction`, `how`): the recipe states the order rule, the action is exactly Polars. ADR-090 gets a wording change | the deliberate defaults were bad choices | 2026-11-13 | 10, 30 |
| DEC35 | **One name per action:** no alias, no second action for one Polars method (`unique` absorbs `drop_duplicates` and `unique_rows`; `rename` absorbs `rename_columns`; `join` absorbs `join_filter`); a Polars name that meant something else here is renamed | one way to say one thing | 2026-11-13 | 2, 3, 5, 6 |
| DEC36 | **Actions that do several Polars calls may stay** when simple, unambiguous, documented and every behaviour switch is an option; they are `step_`. No action returns the frame unchanged on a missing parameter or column: it fails and names the step | clear and no silent no-op | 2026-11-13 | 4 |
| DEC37 | **`polars_select` and `polars_drop` replace `keep_columns` and `drop_columns`:** plain and strict, column names only (a computed column is a `polars_with_columns` step first); no key protection, a missing column fails | the old ones added hidden rules (keys first, missing column ignored) | 2026-11-13 | 26 |
| DEC38 | **`polars_with_columns` takes a mapping `column: formula`; `mutate` and `add_constant` are removed** (`add_constant` is `pl.lit(...)`). All formulas of one step see the table as it was before the step, as in Polars | the Polars form; fewer special actions | 2026-11-13 | 11 |
| DEC39 | **`modif_filter`** (`column`, `op`, `value`, `na`) replaces the five `filter_*` actions and `is_in`, `not_in` (which filter rows, unlike Polars): one vocabulary with the audit rows and VizFactory `filters`. Its behaviour is verified first (task MODIF-FILTER-VERIFY-1). `polars_filter` (a formula predicate) can exist beside it and waits until a recipe needs it | the audit writes `modif_filter` now | 2026-11-13 | 11 |
| DEC40 | **`percentile` is removed** (it was rank divided by the row count; 0 shipped steps). `polars_rank` and `polars_quantile` come with the deferred gaps | the name was misleading | 2026-11-13 | new |
| DEC41 | **Polars methods without an action are deferred** (evidence section 19), unless they replace an existing action; `polars_fill_nan` and `polars_drop_nans` are added because NaN needs its own handling in the recipe | the app keeps working; adding one needs its equality test | 2026-11-13 | new |
| DEC42 | **`scan_parquet` and `sink_parquet` are engine functions, not recipe actions** | the engine calls them with cache paths; a recipe writing to any path is a security risk | 2026-11-13 | 11 |

**Process**

| # | Decision | Why | Eve | Ref |
|---|---|---|---|---|
| DEC43 | **Migration: one tool, two runs.** Run A: names and types, text level, result-identical (every default written into the steps, so no table changes). Run B: `final_contract`, `keep_columns`, `drop_columns` to `polars_select` and `polars_drop`, plus `labels`. A golden baseline (the content hash of every collection and plot data of every shipped recipe) is taken first; every difference is listed and shown to Eve. One `ENGINE_CACHE_VERSION` bump at the release | a mistake must be found in the run that made it; no silent change | 2026-11-13 | 28 |
| DEC44 | **Security:** a bad recipe must not be able to run code or read or write where it should not (section 15) | Eve asked for a verified security check | 2026-11-13 | 10, 29 |
| DEC45 | **ADR-100 "Recipe format version 1"** supersedes ADR-013/014, changes ADR-090's wording and records the format decisions; drafted after the names and the order of work are settled | the ADR log is in force | 2026-11-13 | 23 |
| DEC46 | **Notes, not decisions:** some library code may move to `libs/utils` when two libraries need it (`UTILS-REUSE-REVIEW-1`, nothing moved); the Dockerfile is not ready and nothing is deployed (`DOCKER-RELEASE-1`) | | 2026-11-13 | 19 |

**A cast never loses information silently** (DEC49, Eve 2026-11-13): `polars_cast` keeps its name and is exactly Polars except that a float to integer cast that would drop decimals FAILS and names the value (a silent truncation of `2022.5` to `2022` is a result changed silently); there is no `modif_cast`. Truncation is written in the recipe as its own step (`polars_round` with `decimals: 0`, then the cast). Implemented and tested by the HOME session.

**Amendment of format 1, 2026-11-17** (decisions of Eve; the ledger line is in the column *Eve*; format 1 was amended before its first release, no format 2, D-0236)

| # | Decision | Why | Eve | Ref |
|---|---|---|---|---|
| DEC50 | **A tier is written as its own key** (`tier1:`, `tier2:` in a table and in a join; `tier3:` in a plot entry): the key, then the optional `data_engine:` (first key), then `steps:` with the list. No outer container: `wrangling:` (table), `steps:` (join) and `steps: {tier3: ...}` (plot entry) are removed. `tier1` is required in a table and in a join. `!include` stays optional per tier (`tier1: !include f.yaml`, the file holds `data_engine` and `steps`), for tables, joins and plots alike | one way to write a tier everywhere; an included file can say which engine it is for | 2026-11-18; D-0250, D-0237 | new |
| DEC51 | **A plot entry has no `spec:` key.** Its content (`target_dataset`, `mapping`, `layers`, `theme`, `palette`, ...) is written in the entry itself, or the WHOLE entry is in an included file (label, description, taxonomy, content, optional engine line); the include sits at the entry level (`p: !include plots/p.yaml`). The 34 gallery bundles take the same shape in the same pass | cleaner; one reader; one checker | 2026-11-17/18; D-0237, D-0251, D-0252 | new |
| DEC52 | **Names.** The app-side name `label` of a group and of a plot entry becomes `ui_label` (the short name: HOME tab, gallery and Blueprint lists); a new key `ui_title` held the longer name used by the report (REMOVED 2026-11-23, DEC58). The text of the figure (axis names, legend names, figure title) is written only in the `labs` layer; `title:` is removed from the plot content. Keys are lowercase snake_case. The `label` of `info`, of a table, of a join and of an input field was left for the owner (DEC58 renames them) | `labs` stays plotnine and the others stay UI; the title of the UI does not leak into the plot | 2026-11-18; D-0253 | new |
| DEC53 | **The engines are used.** The top gives the defaults; a tier (`data_engine`), a plot entry (`plot_engine`) or a tier 3 may override; without a key the recipe's value applies; the code chooses the engine named (D-0219). Every registry entry (every registered action and plot component) carries a field `engine`; the checker refuses a step or a layer written in a block of another engine (EN02, EN03). The names are an open list (DEC05). Each library has one small entry file that names its engine and exposes `ENTRY` (`engine_python_polars.py`, `engine_python_plotnine.py`; the file name is `engine_` plus the engine value with `-` turned into `_`); the libraries do not import each other, `app/` joins them. Tier 3 gets the key too; a value the app has no library for is refused with "no library for this engine in this app" | the engine keys are used, not placeholders | 2026-11-17; D-0219, D-0237, D-0238, D-0239, D-0247 | new |
| DEC54 | **Cache keys.** The plot engine enters no table key. The tier-2 engine is an argument of the tier-2 key, and each tier's engine is in its own key; the keys of earlier stages do not change. The cache version goes from 4 to 5, so every stored table is rebuilt once (the results do not change) | a changed engine must not serve a table of another engine; a changed plot engine does not change a table | 2026-11-17; D-0240 | new |
| DEC55 | **Dead keys are removed.** A recipe key that does nothing is removed from the structure (D-0220). The four `plot_defaults` keys `default_font_family`, `facet_panel_spacing`, `legend_position` and `optimisation` are removed; the checker refuses each with a tombstone text (PD02); the font, the legend position and the panel spacing are set through a theme layer; the automatic axis-text adjustment has no switch of its own (an `element_text` layer overrides it for an axis). Themes are code (D-0256: a named theme is a registered component, no theme folder, no theme file). A recipe or a plot that names no theme gets plotnine's own default (`theme_gray`): the built-in `theme_bw` injection is removed, and the migration wrote `theme_bw` once in the `plot_defaults` of every shipped recipe and gallery bundle that had a plot with no complete theme of its own (35 files, listed by the tool), so the pictures stay the same (D-0258) | a key that does nothing is dead code; nothing changes silently | 2026-11-17/18; D-0220, D-0241, D-0242, D-0256, D-0258 | new |
| DEC56 | **The export record** `effective_run.yaml` holds the engine per table tier and per plot, the library versions of the engines used, and the theme as applied per plot (component names and values) | in a Publication export the recipe is not in the bundle, so this record is the only place the engine is written | 2026-11-17; D-0248 | new |
| DEC57 | **Format 1 was amended before its first release, on 2026-11-17, by decision of Eve; there is no format 2.** Every place of the format is changed in the same pass (spec, checker and messages, renamed-keys refusal, the rewrite tool, the shipped recipes, templates, gallery bundles, tests, docs, rules) and one migration run rewrote every recipe and bundle (`assets/scripts/migrate_recipe_engine_keys.py`) | "we are still in development so no problem - ensure all changes are propagated" (D-0236) | 2026-11-17/18; D-0236, D-0255 | new |
| DEC58 | **One name key, `ui_label`, everywhere (the names pass, built 2026-11-23).** `ui_label` is the name of the recipe (`info.ui_label`, optional, an advice when missing: the file name is shown), of a table, a join, an input field, a group and a plot entry (D-0410, D-0468). `ui_title` is removed from groups and plot entries: the export report uses the same `ui_label` as HOME and is built by group (the group `ui_label` a `##` heading, the plot `ui_label` a `###`), and nothing invents a name (no `description` as a tab, no plot id in title case; D-0409, D-0484). The old `info.label`, `info.name`, `info.display_name`, `info.ui_title` and the old `label` and `ui_title` of the other elements are refused with the new name. `info.subtitle` stays a free key of `info`, which the HOME banner does not read (D-0482). The format number stays 1 (D-0469) | one word for one thing; what the user saw in HOME is what the export shows | 2026-11-23; D-0409, D-0410, D-0468, D-0469, D-0482, D-0484 | new |

**The gallery** (section 9): **DEC47** examples are standard recipes in a `gallery` profile, `taxonomy` on the plot entry (required in the gallery, five axes, `geom` derived), the specification is also a data file so the gallery terms live in one place (D1 to D3; 2026-11-13, Ref 21). **DEC48** D4 to D7 as recommended: the checker runs at index rebuild, at app start and in the tests; previews come by the app's path; the tag strip of `example_meta.md` is generated from `taxonomy`; the data contract of an example is generated and reviewed (2026-11-13, Ref O1).

### 2.2 Principles (each follows from a decision above)

- **P1 Executed, displayed, or refused.** Every key either is executed by an engine, is displayed, or is refused with the reason.
- **P2 No compatibility defaults.** A wrong recipe is corrected, never tolerated (DEC02).
- **P3 One word for one thing.** `label` is the short name shown to the user; `description` is one or two sentences; steps and tiers are written the same way everywhere.
- **P4 Generic words.** The format and the checker know no field-specific word (entity, attribute, table; not sample, gene). Field words live in recipes and help.
- **P5 An error says where, what and the fix**, and shows the corrected text: `recipe : path : what is wrong. Fix: what to write.`
- **P6 Looking for a problem is separate from running.** The checker reads the recipe and the registries and never needs the data; the data check stays separate.
- **P7 A choice is written, not assumed.** Nothing the recipe does depends on a default that the reader cannot see (DEC33).

### 2.3 Recommended, awaiting Eve

| # | Recommendation | Why | Ref |
|---|---|---|---|
| R1 | **Order of the tier-3 change.** Keep `filters` of the plot entry allowed until the engine reads `tier3`; then a migration rewrites every filter row into a step of `tier3` and the checker refuses `filters` (P06). Before the migration, measure whether VizFactory's `filters` and the filter actions treat missing values alike (task MISSING-VIZ-FILTERS-1); list every table or figure that would change. Meanwhile HOME merges the author's filters with the exploration filters instead of overwriting them (`home_theater.py:498`) only if the reader is more than one package away | a figure must equal its table; nothing changes silently | 9 |
| R2 | **`modif_over`** merges `count_by_group` and `window_agg` (both `Expr.over`) | one action per Polars method; Eve has not yet decided the merges | N11 |
| R3 | **Conditional parameters:** `ui_schema` gets a `rules` list (`when`, `require`, `one_of`, `exclusive`) read by `step_problems` and the engine, so the shape of `value` can depend on `op` and `fill_null` can take `value` or `strategy`; the Blueprint form follows it | `modif_filter` needs it | N11 |
| R4 | **One constants module for action names in `libs/utils`** (Tier 1, so `test_lab` and `id_reconciliation` can read it), the consumers read names from it; a test fails when a registered action name appears as a string elsewhere (exempt: the registry, tests, `legacy_keys.py`, the migration tool) and when a constant has no registered action. Six places spell names today (audit translator, `data_wrangler.py`, `data_assembler.py`, Blueprint, Test Lab bootstrapper, ID reconciliation) | a rename must not leave a stale string | O33 |
| R5 | **Security design** (section 15): formula check by `ast` with an allow-list of `pl.<function>` read from the installed Polars; a separate grammar for `stat_function`; path-shape and containment checks; confinement of `!include` in the loader | Eve wants it verified | O29 |
| R6 | **`na` covers null only.** A NaN is a number larger than every number and is dropped by nothing; it is handled by `polars_fill_nan` and `polars_drop_nans` and named in the documentation | null and NaN are different things in Polars | O25 |
| R7 | **Several-step actions stay minimised, each is `step_` and each is recorded** (Eve 2026-11-13): each `step_` action is examined one by one (evidence sections 3, 10, 15); where single steps give the same table the action goes (`split_and_explode` is `str_split` plus `explode`), proved by a golden test; the others are read and documented | transparency without losing tools | 7.5.1 |
| R8 | **A reference to a table by id** (`join`'s `right_ingredient`) is not a behavioural difference, so `polars_join` is still `polars_` | else `polars_join` is impossible | N12 |
| R9 | **The checker's allow-lists are read from the installed Polars** (dtypes, formula functions) and pinned by a probe test, so a Polars upgrade shows what changed | no hand-kept list | 24, O29 |
| R10 | **A column dry run** (`columns_at_each_node`, the real actions on empty frames built from the declared types) in `libs/transformer`, injected into the checker, is a possible LATER tool for "a step names a column the node does not have" (X7, J08). Measured: 34 of 35 shipped nodes have the same columns, one the same set in another order. Not needed for the id rule, not decided, not built | exact, no second copy of what an action does to columns | O32 |
| R11 | **Profiles `run` and `build` stay as they are** | they differ only in what an empty placeholder may be | O17 |

### 2.4 Open

| # | Question | Recommendation | Ref |
|---|---|---|---|
| Q2 | **`derive_categories`** reads an external file and maps rows with a Python function; it is not Polars. What it does may be a `join` with a lookup table | read it, then decide (R7) | N4 |
| Q3 | **Gallery G6:** the dead submission code (`submission_modal_ui`, `autofill_meta_from_audit`, `btn_confirm_submission`): remove or keep on purpose | decided 2026-11-14: the dead code removed, `submit_example` kept (`tasks.md:200`) | O1 |
| Q4 | **Whether `NA` is a missing value or a value in the shipped test data.** Measured (evidence section 23, an upper bound): 2856 of 176162 cells in 33 test files match one of the 14 texts (`NA` 2630, `-` 156, empty 43, `None` 21, `N/A` 6), almost all `NA` in one column, `metadata_isolation_method` of the VirulenceFinder files. Only the data owner knows | ask the data owner; the baseline shows the effect once `null_values` is explicit | 24 |
| Q5 | **Blueprint** is not touched now; what it must change afterwards is a register (evidence section 5) that becomes tasks when each recipe change lands | last in the order of work | |

## 3. Profiles, and what counts as a recipe

There is one format. A recipe is checked in a **profile**; profiles differ only in what an empty placeholder may be (R11):

| Profile | Used by | Rule |
|---|---|---|
| `run` | HOME's load gate; any program that draws plots | `analysis_groups` holds at least one group with at least one plot |
| `build` | Blueprint (building step by step); recipes that only build data (transformer tests, scripts) | `analysis_groups: {}`, `tier2: {steps: []}`, `tier3: {steps: []}` are accepted placeholders |
| `gallery` | gallery examples | the rules of section 9 on top of `run` |
| `audit` | the audit copy of a recipe | like `run`; steps with an `id` of the form `audit_<8 hex>_<k>` are accepted. **DECIDED, not built (2026-11-20):** an audit recipe is a file in an audit folder inside the session's folder (D-0319, D-0340); each tier keeps the author's `steps` untouched and holds the audit steps in a second list `audit_steps`, each with its id and `audit_comment` (D-0329, D-0332); only a filter, a column drop or a removal by key is allowed (D-0322); `info.audit_of` names the original (`original_recipe`, `original_content`; D-0328, D-0339); a hand-edited audit recipe is refused at reopening by its hash (D-0331); an audit recipe is a recipe of format 1 (D-0354) |

HOME rejects, Blueprint reports and never blocks building.

| Kind | Files | Profile | Notes |
|---|---|---|---|
| Pipeline recipes, templates, retest scenarios | 7 + 5 + 4 | `run` | the retest scenarios that are faulty on purpose keep their one fault and must be otherwise valid |
| Viz-factory test recipes | 194 in `libs/viz_factory/tests/test_data` (one per plot component, the 1:1:1 evidence loop of `rules_viz_factory.md` 3) and 1 in `libs/viz_gallery/tests/data` | `run` | today in the plot engine's compact shape (`plots:` and `data_path:` at the top; 193 of 194): each becomes a standard recipe like a gallery example; one conversion tool serves them and the gallery bundles (#89) |
| Transformer test recipes | 68 in `libs/transformer/tests/data` | `build` | the flat form (`wrangling:` and `input_fields:` at the top) is refused: each becomes one schema with its `source` path. The runners already prefer a command-line data path to the recipe's (`rules_asset_scripts.md` 4) |
| Gallery bundles | 34 | `gallery` | section 9 |
| Recipes written by the app | Blueprint's new-recipe form, test-lab bootstrapper and scaffolder, `create_data_analysis_recipe.py`, the export's forked recipe, the importer | their use | the checker runs on what they write; a test per writer; every writer emits `spec_version` |
| Recipes inside automatic tests | inline YAML strings in tests and fixtures | their purpose | one shared helper (`utils.recipe_factory`) writes a minimal valid recipe, so no test types the boilerplate |

## 4. File level

| Key | Required | Value | Executed or shown by |
|---|---|---|---|
| `id` | yes | text equal to the file name without `.yaml` | selector, caches, sessions, export |
| `spec_version` | yes | an integer, `1` (4.1) | the checker; exports record it |
| `data_engine` | yes | `python-polars` (the only value built; the list of names is open, DEC53). The default engine of every tier of the recipe; a tier may name its own | the code that runs the tiers (the orchestrator chooses the entry by this value); the checker; the tier keys; the export record |
| `plot_engine` | yes | `python-plotnine` (the only value built; open list). The default engine of every plot; a plot entry may name its own | the plot dispatcher; the checker; the export record |
| `info` | yes | mapping (7.1) | Info panel, title banner, load-gate contact |
| `entity` | no | mapping (7.2) | checker; counts, attrition and caption in audit mode |
| `data_schemas` | yes | mapping `schema id -> schema` (7.3), at least one | ingestion |
| `additional_datasets_schemas` | no | same shape, same id space | ingestion |
| `metadata_schema` | no | one schema; its id is the reserved word `metadata_schema` | ingestion, upload validation |
| `joins` | no | mapping `join id -> join` (7.6) | assembler |
| `analysis_groups` | yes | mapping `group id -> group` (7.7) | HOME tabs |
| `plot_defaults` | no | mapping (7.8) | plot engine |

Refused at the top level, with the replacement named (section 12): `plots`, `wrangling`, `input_fields`, `output_fields`, `final_contract`, `name`, `pipeline_id`, `description`, `metadata`, `type`, `join_manifests`, and any other unknown key (with a did-you-mean by spelling).

### 4.1 The format version

Every recipe declares `spec_version: 1`, the version of this specification it is written in. The first confirmed specification is format 1; the unversioned recipes of today are **format 0**. The key is not `info.version`, which stays the author's own version of the recipe's content.

**Format 1 was amended before its first release, on 2026-11-17, by decision of Eve (D-0236); there is no format 2.** The amendment is DEC50 to DEC57. A recipe written in the shape before the amendment carries `spec_version: 1` too: it is not told apart by the number but by its keys, and the checker refuses each old key with the new form and the rewrite tool (`assets/scripts/migrate_recipe_engine_keys.py`, section 12).

An audit recipe is a recipe of format 1: it declares `spec_version: 1` and the format number stays 1 (D-0354). The keys `audit_steps`, `audit_comment` and `info.audit_of` are legal only in an audit recipe and refused in every other recipe; no shipped recipe changes. `info.audit_of` is built (section 7.1); DECIDED, not built: `audit_steps` and `audit_comment` are not read from a file yet (today the reason of an audit step is in the step's `comment`).

The app reads **one** version. Any change of *structure* changes the number: a key added, removed or renamed, a change of required-ness or meaning, a change of a closed vocabulary. The engine names are an open list (DEC05, DEC53): a new engine name ships with an app release and an app without its library refuses it with "no library for this engine in this app". A new term in an *open* vocabulary (the gallery terms) does not: it ships with an app release, and an app that does not know the term refuses the recipe with "unknown term". With "unknown keys fail" a new optional key also breaks an older checker, so there is no "compatible minor version", and one integer is enough.

| Check | Sev | Trigger | The message says |
|---|---|---|---|
| V01 | E | missing | this recipe is in the old format 0; run the migration tool |
| V02 | E | lower than the app reads | written for format N, the app reads M; migrate |
| V03 | E | higher | written for a newer format; update the app |
| V04 | E | not an integer (`"1"`, `1.0`, `true`) | write `spec_version: 1` |

**Migration tool:** `assets/scripts/migrate_recipe_format.py`, on the pattern of `migrate_config_vocabulary.py`: a dry run by default, `--apply` to write, safe to run twice. It edits the text, so every `#` comment is kept. **Two runs (DEC43).** *Run A* (names and types, result-identical): the replacement table of section 12, the action names, `categorical` to `String` and the other types, `spec_version` and the engine lines, unwrapped fragments, a `label` from the id; it writes into every step the default that the old action applied silently (`na: remove`, `maintain_order`, `keep`, `how`, a `seed`, the sanitiser's 14 texts as `null_values` and `strip: true`), so no table changes. *Run B* (structure): `final_contract`, `keep_columns` and `drop_columns` to `polars_select` and `polars_drop` (the keys that `keep_columns` put first are written into the list by its fixed rule, `list(dict.fromkeys(keys + columns))`, `core.py:343-352`; a key named in a `drop_columns` list is removed from the list, the action ignored it), and `labels`. It does **not** invent what is not mechanical: descriptions stay empty (an advice), `entity` is not added, science is not touched; it prints what a person must still do. The old-to-new action table is data of this tool (it also feeds `legacy_keys.py`), derived from evidence sections 15, 17 and 21.

**Where the number is recorded:** every recipe written by the app, the forked recipe of an export, `effective_run.yaml`; the importer's recipe leg says when the version differs.

**Consequences to accept.** (a) One more required key in every recipe (16 + 68 + 34 files, all writers, many tests); the tool does the mechanical part. (b) An export made under format 0 cannot be re-run until its recipe is migrated; the migrated recipe has another hash, so the importer reports a difference; the bundle still holds the original file. (c) A number can be wrong: the checker still reads the keys, so it shows as an unknown or missing key.

## 5. The form of every container (ADR-041)

**What exists.** ADR-041 (ENFORCED 2026-04-20): keyed definitions are a dictionary (field definitions are `slug: {props}`, slugs unique), ordered logic is a list (the `steps` of a tier), fragments are flat (the value only, no repeated anchoring key).

**The rule: the form follows what depends on it** `[DECIDED, DEC08]`:

| Category | Form | What depends on it | Containers |
|---|---|---|---|
| 1. Named; the order means nothing for the data | **dictionary** | lookup by name; names are unique | `data_schemas`, `additional_datasets_schemas`, `joins`, `input_fields`, `source`, `mapping`, `plot_defaults`, `info`, `entity`, `taxonomy`, `labels`, a tier (`data_engine`, `steps`), a plot entry |
| 2. Ordered; the items need no name | **list** | the order of operations, drawing or joining; YAML guarantees the order of a list | the `steps` of a tier (`tier1`, `tier2` of a table or a join, `tier3` of a plot entry), `ingredients` (the first is the base), `layers`, a `multi` column-selector parameter, `null_values` |
| 3. Named, and the order is meaning | **ordered dictionary**: the order of the keys is documented as meaningful | `analysis_groups`: the tab order; `plots` of a group: the sub-tab order | those two |

Container by container:

| Container | Form | Refused |
|---|---|---|
| category 1 containers above | dictionary | a list (also a list of names, or of one-key dictionaries) |
| `analysis_groups`, `plots` of a group | ordered dictionary | the same |
| a field entry | dictionary `{type, label, ...}` | a bare string (`sample_id: categorical`, the old shorthand; none is left in the repository) |
| `tier1`, `tier2` of a table or a join, `tier3` of a plot entry (DEC50) | dictionary `{data_engine (optional), steps}` | a list, `[]`, an empty value, a tier key inside a tier, another key |
| `steps` of a tier | list of step mappings (7.5) | a dictionary |
| the container `wrangling` of a table, `steps` of a join, `steps` of a plot entry, `spec` of a plot entry (before 2026-11-17) | none: removed | refused with the new form and the rewrite tool (section 12) |
| `ingredients` | list of `{dataset_id: ...}` | a dictionary, bare ids |
| `layers` | list of `{name, params, comment}` | a dictionary |
| a column-selector parameter declared `multi` | list of names | a single value |
| an included fragment | the value itself | a wrapper key that repeats the include key |

**Category 3 needs safeguards** (verified). PyYAML keeps the order on load but sorts on dump by default; five dump sites in non-test code sort today (`exporter.py:56,86`, `wrangle_studio.py:1848,1864`, `blueprint_handlers.py:861`). The safeguards: (1) the loader keeps the file order and refuses a repeated key (T10): PyYAML silently keeps the last; (2) every writer passes `sort_keys=False`, guarded by a test that scans every `yaml.dump` and `safe_dump` of non-test code. The tab order enters no data key. (With `final_contract` removed, the column order is the order of a step list and no ordered dictionary feeds a data key.)

**What does not depend on order:** `input_fields` (the ingestor renames and casts, never selects by them), `joins`, `data_schemas`, `mapping`, `params`, `info`, `labels`.

**What the repository contained on 2026-11-13** (scan `.claude/design/studies/scratch_records_2026-11/recipe_format/container_forms.py`, verified): all 307 input field entries are dictionaries; **17 containers are in list form** (7 empty `[]` written where `{}` or `{tier1: []}` belongs, 10 with content: 3 `final_contract` lists, 1 `output_fields` list, 1 flat `wrangling`, 5 flat join `steps` in fixtures); the engine skips a list-form `final_contract` silently (`orchestrator.py:59-62`), so three recipes' contracts are not applied today, and removing `final_contract` (DEC23) turns each into an explicit step whose effect on the plots is checked at migration (#78); **33 fragments carry the wrapper key** that ADR-041 prohibits (the loader removes it silently); two texts contradict ADR-041 (`rules_data_analysis_recipe_structure.md` section 8 "single `spec:` root key"; `data_analysis_recipe_data_contract_rules.md` 4.3 types), both go in the documentation sweep (#79).

### 5.1 The message carries the correction `[DECIDED, DEC08]`

Each container-form check generates the corrected text from what it found. The same adapter serves HOME's load gate, Blueprint's Validate, the import screen, the scripts and the tests, so they show the same message. Each check has a test that asserts the message **contains the corrected text**, so the suggestion cannot go stale. The migration tool applies the same corrections mechanically.

| Found | The message shows (generated) |
|---|---|
| `final_contract: ...` or `output_fields: ...` | removed: end the step list with `{action: polars_select, exprs: [sample_id, value_col]}` (the columns in this order); display names go in `labels` |
| `steps: [{action: polars_join, ...}]` (a flat list) or the container `steps: {tier1: [...]}` in a join | `tier1: {steps: [{action: polars_join, ...}]}` |
| `output_fields: []`, `wrangling: []` or the container `wrangling: {tier1: ...}` on a schema | `tier1: {steps: []}` |
| `tier1: [...]` (a tier written as a list) | `tier1: {steps: [...]}` |
| `spec: {...}` on a plot entry | the content written in the entry itself (no `spec` key) |
| a wrapper line `input_fields:` inside the included file | remove the line and its indentation; the file holds the fields themselves |
| `sample_id: categorical` | `sample_id: {type: String}` (and `categorical` itself: "this was String") |
| a repeated key | names the key and both lines; remove or rename one |

### 5.2 Identical keys `[verified]`

A key must be unique **inside one mapping** (ADR-041). The same slug in different mappings is normal: `sample_id` is in the `input_fields` of every table and in every row of a long table. The real hazards are:

1. **A repeated key inside one mapping:** PyYAML keeps the last silently (T10). This holds at any depth, including a `mapping` parameter: `{a: x, a: y}` silently drops a rename.
2. **A column name in both tables of a join that is not a join key:** the engine calls `lf.join(...)` without a suffix (`joins.py:56-58`), so Polars renames the second column to `name_right` without a message; `QC_Reads_Anchor` has `total_reads_right` today. The join keys themselves are the key family and are fine. Check **J08** (DEC19); it needs the recipe graph. `QC_Reads_Anchor` will fail the checker until it is fixed in its migration.
3. **Steps** repeat actions (a table has three `join` steps), so ordered logic cannot be keyed by the action name; it stays a list and a step that needs a name carries an `id` (7.5).

## 6. Fragments and comments

### 6.1 Fragments (`!include`)

- `key: !include 'path/to/file.yaml'` puts the content of the file exactly where the key is. The path is relative to the folder of the recipe `[CODE, config_loader.py:55; nested includes use the same folder]` and **must stay inside the project**: no absolute path, and the resolved path lies under the project root, the nearest ancestor of the recipe with a `pyproject.toml` (else the recipe's folder); a caller may name another root (`ConfigManager(..., include_root=...)`). The shipped Abromics recipe includes a fragment of `assets/ref_data/` from `config/`, so "inside the recipe's folder" would break it; section 15, check T11.
- **The fragment holds the value itself, with no wrapper key** `[DECIDED, ADR-041 point 3]`. A file whose only top-level key repeats the key it is included under is refused with "remove the wrapper line" (F01). Today the loader removes the wrapper silently (`config_loader.py:77-97`), a compatibility default ADR-041 prohibits. The ST22 recipe has 68 includes: 56 bare, 12 wrapped; over all recipes 33 are wrapped.
- **Where an include may sit** (DEC50, DEC51): per tier (`tier1: !include f.yaml`; the file holds the tier's own keys `data_engine` and `steps`), at the plot entry (`p: !include plots/p.yaml`; the file holds the WHOLE entry: `ui_label`, `description`, `comment`, `taxonomy`, the plot content, `tier3`, and an optional first line `plot_engine`), in `input_fields`, `source` and the other values as before. A file that holds two tier keys under one tier key (the old fragment of the table, which started with `tier1:` and was included as `wrangling:`) is refused with the rewrite tool named; the rewrite tool splits it into one file per tier.
- A missing file is an error naming the file (T02).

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
| `audit_of` | (audit only) | BUILT 2026-11-26 (PROVISIONAL form): the id of the original recipe, written by the APP in the audit recipe of an export (`audit_places.audit_recipe_of`), never by hand. The check cannot tell an audit recipe from another except by this key, so it checks the value (I04: text, the form of a recipe id, not the recipe's own id); the Gallery profile refuses the key (GP07: a Gallery example is never an audit recipe). The set check does NOT exempt a named copy today: D-0534 stands unchanged. `check_recipe_set(..., named_copies_are_copies=True)` groups a copy with its original, for the later switch of the recipe HOME reads (D-0690, parked); it is off by default and no caller turns it on, because nothing yet verifies a copy (a fingerprint of the original, the copy's plot ids a subset of the original's, the original in the set, no chains). DECIDED, not built: that verification, the fingerprint (`original_content`, D-0328, D-0339), the refusal of the key in every other profile (D-0354) |

### 7.2 `entity` (optional)

`noun` (R, the unit in the singular), `plural` (R), `population` (R, the id of the table with one row per unit). Checks: the id exists and that table carries an entity key (7.4). Without `entity` the software says "entities" and never guesses from column names. `[DECIDED, 5a-17]`

### 7.3 Schema (`data_schemas.<id>`, `additional_datasets_schemas.<id>`, `metadata_schema`)

| Key | | Meaning |
|---|---|---|
| `ui_label` | R | the name of the table or the join (was `label`; D-0468) |
| `description` | a | the grain (what one row is), the entities, what the recipe already removed, how missing values are treated |
| `comment` | o | the author's note |
| `source` | R | `{type}`; `type` is `local_tsv` or `local_parquet` (D-1000: how the file is read stays in the recipe). A recipe names no data file (D-0967, slice W5): a `path` is refused (S05). The file of a table is named in the example-data file of the template (`<template id>.data.yaml`, D-1022) or comes into a session by an upload or a pipeline's file; nothing looks for a file by the table id or a path (D-0968) |
| `null_values` | R | list of texts that mean "missing" (`[]` allowed): read as text, these become null, then the dtype is applied (DEC28) |
| `strip` | R | `true` or `false`: strip whitespace of text before the null words are applied |
| `completion` | R where an entity id is declared | `{marker, meaning}` (D-0574, D-0586, D-0613 and the owner's words of 2026-11-24; PROVISIONAL form, built 2026-11-24): required on every table of `data_schemas` and on `metadata_schema` that declares an `is_entity_id`; refused on any other table (E07) and on a table of `additional_datasets_schemas`. `marker` is the name of the yes/no column the app adds (true on an added line); the written convention is `<table>_not_in_original_data` for every table, the metadata included (`metadata_schema_not_in_original_data`), and the check does not enforce the pattern beyond a free column name that no other table uses. `meaning` is a FREE SENTENCE written by the recipe maker, specific to the table: what an added line means for THIS table; the check refuses a missing or blank sentence (E05) and does not judge the content. The app's own fixed words for an added line (log, export, warning) are `missing in original table`. See "Completion of the ids" below |
| `input_fields` | R | mapping `column slug -> field` (7.4); `{}` means no contract; **only the declared columns are read** (DEC24) |
| `tier1` | R | the first tier (7.5): a mapping with an optional `data_engine` (first key) and `steps` (the list); `[]` and a list are refused |
| `tier2` | o | the second tier, written the same way; applied only when the schema is plotted directly (DEC16) |

The three sections share one id space; a repeated id is an error (today the second silently replaces the first, `orchestrator.py:151-157`). `tier2` of a schema is applied **only when the schema is plotted directly** (DEC16). The keys `fields` (alias of `input_fields`), `info:` and `output_fields` are refused, and so is the container `wrangling` (removed 2026-11-17, DEC50: write `tier1` and `tier2` directly in the schema).

**Missing values** (DEC28). Polars has no `NA`: it has `null` (a missing value, any type) and `NaN` (a floating point value, larger than every number in comparisons, not null); R's `NA` is Polars `null`; the text `NA` in a file is a string. Polars' own reader turns only an empty field into null. Today's hidden sanitiser strips whitespace and turns 14 exact texts into null in every text column (`""`, `NA`, `N/A`, `None`, `null`, `NaN`, `-`, `na`, `n/a`, `none`, `nan`, `NULL`, `n.a.`, `N.A.`, `sanitizer.py`; evidence section 20). That list also hits identifiers and free text (`NA` is the ISO code of Namibia), and a later `!=` or `not in` filter then drops those rows: a hidden choice with a science risk. Run A writes the 14 into each schema's `null_values`, so no table changes; the maker can then shorten the list per schema or per field. Because the reader has no per-column list, the implementation reads text, applies the declared null texts, then casts. The documentation says this plainly (task DOC-MISSING-VALUES-1, with the Namibia example).

**Completion of the ids** (D-0572 to D-0599, D-0613; the code is `libs/utils/src/utils/id_completion.py`, the reading is `app.shared.build.read_table`, which HOME's `DataOrchestrator` calls with the file of each table). When the files of a recipe are read, before the steps of tier 1, every table that takes part gets a line for each entity id of the union that it lacks. The set of tables that take part is the metadata table and every table of `data_schemas` that declares an `is_entity_id`; the union is the set of the usable ids of these tables as read from their files. An added line holds the id, every other value missing, and `true` in the marker column (the own lines hold `false`). The added lines follow the own lines, in the order of the ids. Nothing is removed or changed; a line with no usable id (missing, empty or only spaces) stays where it is, is not completed and is not in the union. A table of `additional_datasets_schemas` never takes part. The marker is not a zero; the `meaning` sentence of the recipe maker says what the line means for the table, beside the app's own words `missing in original table`. With no metadata the data tables complete each other. The marker column is a normal column of the table from tier 1 on; a step that lists a fixed set of columns drops it unless it lists it. The Source view of HOME shows the file as read, without the added lines (PROVISIONAL). Three checks of the ids are warnings and never refuse a recipe: the ids of a result table that the metadata lacks, the ids of the metadata that a result table lacks, and, after the completion, the equality of all the sets (a difference is a bug of the app, D-0590). Their log is `<user_data>/_id_logs/<recipe id>.id_log.yaml`, written automatically, and `id_log.yaml` of every export. The cache key of a table that reads a table that takes part holds the id declarations and the data files of all of them.

### 7.4 Fields (`input_fields.<slug>`)

| Key | | Meaning |
|---|---|---|
| `type` | R | a Polars dtype name that a text file can hold (below) |
| `categories` | o | the levels of an `Enum`, in order (required for `Enum`; it also fixes the axis order of a plot) |
| `precision`, `scale` | o | for `Decimal` |
| `format` | o | the parse format for `Date`, `Datetime`, `Time` |
| `time_unit`, `time_zone` | o | for `Datetime` |
| `original_name` | o | the column name in the file when it differs (exact match); shown in Blueprint |
| `ui_label` | o | the name of the column shown to the user (default: the slug); was `label` (D-0468) |
| `is_entity_id` | o | `is_entity_id: true` marks the column that identifies the entity (on the demo, the sample). It is the column used to join a table with the metadata and to find the entity's rows, for example to remove an entity from the analysis. If its values are unique in the table, it is also the key of the table: one row per entity. If its values repeat, the table has several rows per entity (a long table, for example one row per sample and gene). The column then refers to the entity, and a row is identified by the entity id together with the other columns that distinguish the rows. (D-0562, D-0567; renamed from `is_entity_key` on 2026-11-23, refused with the new name) |
| `null_values`, `strip` | o | override of the schema's setting for this column |

**The type** (DEC27). The type is read from Polars, not from a list of ours: the allow-list is the set of Polars dtypes that the installed Polars can read from text with the CSV reader, produced by a probe test that tries every dtype on sample text (R9), so a Polars upgrade shows what changed. The declared dtype is given to the reader (`schema_overrides`), which fails strictly and names the value: a `String` `2022.0` into `Int64` fails ("could not parse `2022.0` as dtype `i64`"). A plain `cast` from text does **not** work for `Boolean`, `Datetime`, `Time`, `Duration`, `Decimal` (run on Polars 1.40.1), which is why the type is handed to the reader. `Enum` needs its levels, `Decimal` its precision. A `Categorical` key does not join with a `String` key: the join fails loudly (`SchemaError`, verified), never silently. A TSV column whose cells are all whole numbers is read as `Int64` by Polars on its own; the declared type makes that a choice written in the recipe. Old names (`numeric`, `utf8`, `integer`, `int`, `i64`, `float`, `string`, `character`, `categorical`) are refused with the replacement named; `categorical` always meant `String`, so its message is "this was String". Run A rewrites the shipped recipes (the tables do not change; ingestion made `categorical` a String). History that matters: four type lists disagreed (rule file, user docs, `ingestor.py:162-170`, `MetadataValidator.DTYPE_MAP`); `utf8`, `boolean` and `i64` were not cast by the ingestor; 4 fixtures declare `i64`.

### 7.5 Steps, tiers and step ids

- A **tier** is its own key: `tier1` and `tier2` in a schema and in a join, `tier3` in a plot entry (7.7). The key holds a mapping with an optional `data_engine` (first key; see DEC53) and `steps`, the list. All three tiers are written the same way; an empty list means "equal to the previous node". `tier1` is required in a schema and in a join; a tier key inside another tier, a list in the place of the mapping and any other key are errors (S06, J07, P04). The container `wrangling` of a schema, `steps` of a join and `steps: {tier3: [...]}` of a plot entry (before 2026-11-17) are refused with the new form (DEC50). `[DECIDED, 5a-15, amended D-0250]`
- **The engine of a tier** is its own `data_engine`, else the recipe's `data_engine`. The checker refuses a step that belongs to another engine than the block it is written in (EN02, DEC53). Today the only data engine built is `python-polars`.
- A **step** is a mapping with `action` (a registered name), exactly the parameters in that action's `ui_schema.params`, and optionally `comment`, and `id` when the app wrote it (below); neither is a parameter and neither is passed to the action. A missing required parameter, an unknown parameter and an unknown action are errors with a did-you-mean by spelling.
- **Renames and late names need no alias** (verified by running the real orchestrator, `test_column_names_through_the_steps.py` in `app/tests/`, since removed in `8f2dfe7d` when the app tests followed format 1): steps run in order and each sees the table the previous step left; a rename in a schema's tier 1 is seen by the join's steps and by tier 2; a column that exists only after a join is seen by the next step and by tier 2. The only declarative rename is `original_name` on an input field.
- **No guessing between spellings of a parameter** (DEC14). Today the wrangler looks for "which columns does this step work on" in six spellings, expands `@category`, checks the columns exist and **writes the result back into the step as `columns`** (`data_wrangler.py:132-147`); a join's steps go through `DataAssembler`, which resolves none (`filter_gt column: score` there changes nothing). What goes is the guessing and `@category`; the presence check stays, reading **the parameters that the action's own schema declares as column selectors** (71 parameters in 59 of 65 actions). Both paths then **fail** on a missing parameter and name the right one (ST03). 14 steps in 10 recipe files rely on a wrong spelling today. One rule set for the checker and the engine: `utils.ui_schema.step_problems(action, spec, schema)`; the keys every step may carry are `action`, `id` (audit profile only) and `comment`.
- `polars_join` only in tier1 (ST05). `how` is required (DEC34).
- `'on'` is quoted. An unquoted `on:` becomes the boolean key `True`; today the loader repairs it with a printed warning (`config_loader.py:18-41`). It is an error (T07).
- Formulas (`polars_with_columns` values, plot function strings) may use only an allowed list of Polars operations (section 15).

**Step ids: written by the app, not by authors** `[DECIDED, DEC18]`. Steps stay lists. A step has no name in the author's recipe: nothing in a recipe refers to a step. The key exists for one reason: the audit mode inserts steps into the audit copy of a recipe and must be able to **mark** them, to **remove or undo exactly those**, and to open the right node popup. So a step the app inserts carries `id: audit_<unique suffix>`, and the invariant "the copy minus its marked steps equals the original" compares those ids.

```yaml
tier1:
  steps:
    - action: polars_join                 # the author's step: no id
      right_ingredient: Quast
      'on': sample_id
      how: left
      maintain_order: left_right
      comment: reads quality and assembly quality side by side
    - id: audit_7f3a9c1e_1                # inserted by the audit mode
      action: modif_filter
      column: Country
      op: eq
      value: Norway
      na: remove
```

Rules: (1) `id` is accepted because the audit copy contains it; it is text and unique inside its list (ST08). (2) `id` and `comment` are **not part of the hash** (a mark or a note must not rebuild a table); the order is. **As built (2026-11-20):** the marked audit steps are taken out of the definition of a table and their operations enter the audit parts of the key without `id` and `comment` (`table_keys.py`); but the `comment` key of an ordinary (author's) step enters the key of the stored table, against this rule: task COMMENT-KEY-ENTERS-THE-TABLE-KEY (read: `table_keys.py:161` removes no `comment`). (3) The list is the order, so nothing depends on the order of a mapping. (4) Error messages name a step by its place ("step 3 of `tier1` of `QC_Reads_Anchor`, `polars_join`"), never by an id the author did not write. **DECIDED, not built (D-0321, D-0329, D-0332):** the number at the end of an audit id counts the order in which the steps were created in that audit (D-0321); in the audit recipe the example's audit step moves from the end of `steps` to a second list `audit_steps` of the tier and carries `audit_comment` (its reason); the rule that an audit step must be at the end of its list goes away. The example above is the form of `dev` today (slice A, the audit copy in memory, `libs/utils/src/utils/audit_copy.py`). Why not the action name as the key: a table repeats actions (11 of the 74 non-empty step lists repeat one; `QC_Reads_Anchor` has three joins). A dictionary of ids was rejected: silent duplicates, sorted hashes and sorting writers become real for every step, and 148+ steps would migrate.

### 7.5.1 Action names, defaults and the registry `[DECIDED, DEC31 to DEC42; evidence: home_evidence/actions_and_polars_2026-11-13.md sections 2, 3, 10, 15, 17, 19, 21]`

Why: stay aligned with Polars so that a recipe reads like the Polars code and a reader can tell at once what is Polars and what is ours.

| Class | Name | Registry `polars` | Meaning |
|---|---|---|---|
| Polars call | `polars_<name>`, the method with its namespace written in the name (`polars_str_replace_all`, `polars_dt_truncate`, `polars_list_join`; the rule is `<namespace>_<method>`, because `str_replace_all` is not an identifier in Polars) | `exact`, `wrapper` | exactly the Polars call: all Polars parameters, Polars names and defaults. `wrapper` = applied through `with_columns` with an optional target column. The equality test (below) proves it |
| Modified | `modif_<name>` | `modified` | a Polars idea with another parameter or default, or an own vocabulary (`modif_filter`); the difference is in the description, no behaviour is hidden |
| Composite | `step_<name>` | `composite` | several Polars calls; simple, unambiguous, documented, every switch an option |

**Rules.** (1) The registry field and the prefix say the same thing; a registry test fails when they disagree (one source, one reading aid); `wraps` stays: it names the call for the equality test and the help panel. (2) **Equality test:** for each `polars_` action, call it with the Polars parameters on a probe frame and compare with the direct Polars call named by `wraps`; an action that fails cannot be `polars_`. (3) **No hidden choice (DEC33):** a registry test checks that for a `polars_` action every parameter of the wrapped call is exposed and its default equals the default in `inspect.signature` of the `wraps` target (or it is required); for `modif_` and `step_` a default is allowed only when the parameter is "off when absent"; every other behaviour parameter is required. Applied: `na` on every filter; `seed` and `n` or `fraction` on `polars_sample`; `decimals` on `polars_round`; `characters` on `polars_str_strip_chars` (null means the Polars default, whitespace: `step_problems` counts null as missing, so the parameter cannot be required; the migration writes the explicit characters, `' \t\n\r"'`, where the old `strip_whitespace` also stripped quotes); the regex of a pattern selection as the maker writes it (the anchors `^...$` are written, not added); the separator of a split; the cast of a division; the many-to-one of a value replacement as a visible choice. (4) **Parameter names:** in a `polars_` action the Polars names (`subset`, `by`, `on`, `exprs`); in `modif_` and `step_` actions and in the audit vocabulary the one name per role (DEC15); the did-you-mean knows both and the message says which name the action wants. (5) **Differences that existed only for determinism** (ADR-090: `sort` stable, `unique` keep first, `sample` seed 0 and fraction 0.1, `join` how `left` and order `left_right`) are required parameters (DEC34); run A writes today's value into every step. (6) **Old names:** `legacy_keys.py` gets one entry per old name (about 44) naming the new one; old names are refused, never mapped. (7) A reference to a table by id (`right_ingredient`) does not stop `polars_join` being `polars_` (R8). (8) A display `label` per action keeps the Blueprint list short.

**What happens to the 67 actions** (an estimate from the bodies read, evidence section 15; each exact name still needs its equality test): about 21 keep their name with parameters completed or required (`drop_nulls`, `explode`, `unnest`, `unpivot`, `pivot`, `cast`, `shift`, `cum_sum`, `cum_count`, `interpolate`, `all_horizontal`, `any_horizontal`, `join`, `sort`, `sample`, `rename`, `coalesce`, `unique`, ...) and become `polars_<name>`; about 12 are renamed to a Polars name (`fill_nulls` and `fill_nulls_direction` to `polars_fill_null`, `round_numeric` to `polars_round`, `regex_replace` to `polars_str_replace_all`, `regex_extract` to `polars_str_extract`, `split_to_list` to `polars_str_split`, `date_truncate` to `polars_dt_truncate`, `describe_stats` to `polars_describe`, `horizontal_stats` to the four `polars_*_horizontal`, `keep_columns` to `polars_select`, `drop_columns` to `polars_drop`); about 16 old names become `modif_` and merge into 9 actions (`divide_columns`, `replace_values`, `select_by_pattern`, `strip_whitespace` have a hidden choice that becomes an option; `null_if`, `value_counts`; the filters merge into `modif_filter`); 12 are `step_` (`date_extract`, `derive_categories`, `recode_values`, `sanitize_column_names`, `split_and_explode`, `split_column`, `split_column_to_parts`, `summarize`, `to_struct`, `top_n_other`, `z_score`, `label_if`); 4 duplicates are removed (`unique_rows`, `rename_columns`, `join_filter`, `drop_duplicates` into `unique`); `mutate` and `add_constant` become `polars_with_columns`; `percentile` is removed; `sink_parquet` and `scan_parquet` leave the recipe vocabulary. The Polars methods that have no action (`head`, `tail`, `slice`, `top_k`, the table aggregations, `quantile`, `rank`, `join_asof`, `rolling`, ...) are deferred (DEC41, evidence section 19); `polars_filter` waits until a recipe needs a formula predicate.

**Where the old protection goes.** `keep_columns` and `drop_columns` protected the primary keys, `keep_columns` put them first and `drop_columns` ignored a missing column. None of that is in `polars_select` and `polars_drop` (DEC26, DEC37): the audit mode offers no drop of a key (UI contract 12g.3), and a recipe that drops a join key fails at the join with the engine's own error. Run B writes the explicit `polars_select` so the table stays identical and lists every `drop_columns` that named a missing column or a key: such a step never did what it said.

**Facts that justify the rules** (evidence): `is_in` and `not_in` filter rows where Polars returns a mask; `value_counts` returns a frame where Polars returns a struct column; `coalesce` overwrote its first column; `percentile` was `rank` divided by the row count; `rename` had two forms and a duplicate; `sort`, `sample`, `join`, `unique` had defaults that differ from Polars; `strip_whitespace` also stripped double quotes; `select_by_pattern` added the anchors.

### 7.6 Join (`joins.<id>`), a collection built from schemas

| Key | | Meaning |
|---|---|---|
| `ui_label` | R | the name of the table or the join (was `label`; D-0468) |
| `description` | a | what one row is, which tables are combined and how, what is removed, what a missing value means here |
| `comment` | o | the author's note |
| `ingredients` | R | list of `{dataset_id: <schema id>}`, at least one; **the first is the base**. A bare id (`- FastP`) is refused |
| `tier1` | R | the first tier (7.5, DEC50): `data_engine` (optional) and `steps`; the last step of `tier1` is the published columns (`polars_select` or `polars_drop`, DEC23) |
| `tier2` | o | the second tier, written the same way; applied when a plot reads the join (J14) |
| `labels` | o | mapping `column -> display text` (DEC23); also allowed on a schema that is plotted directly |

`output_fields`, `final_contract` or `info` on a join are refused (the message names `polars_select`, `labels` and `description`), and so is the container `steps` (removed 2026-11-17: write `tier1` and `tier2` directly in the join). Each `right_ingredient` is one of the join's `ingredients`; `on`, or `left_on` with `right_on`, names the key (not both). The orchestrator's silent fallbacks go: an unknown collection falls back to the first join (`orchestrator.py:198-206`) and a join without ingredients uses all schemas (`orchestrator.py:224`).

### 7.7 Analysis group and plot entry

`analysis_groups.<group id>`:

| Key | | Meaning |
|---|---|---|
| `ui_label` | R | the name of the group: the tab in HOME and the `##` heading of the export report (was `label`; renamed 2026-11-17, DEC52) |
| `description` | a | the question the plots of the group answer |
| `comment` | o | the author's note |
| `plots` | R | mapping `plot id -> plot entry`; at least one in profile `run` |

The fallback "label, else description, else id" goes (removed 2026-11-23, D-0409): a group is named by its `ui_label` and nothing else. The order of the groups is the tab order `[DECIDED]`.

`plots.<plot id>` (snake_case, unique per recipe: D-0771, D-1168; the same id may be used in two recipes, and plots may be reused between recipes, each read from the correct recipe and table; built state: see X5 below); the order is the sub-tab order `[DECIDED]`. **The entry holds the content of the plot directly; there is no `spec:` key** (DEC51). The keys the checker accepts (`libs/utils/src/utils/recipe_spec.yaml`, element `plot`), in the order where they are present: `plot_engine` first, then `ui_label`, `ui_title`, `description`, `comment`, `taxonomy`, then the content, then `tier3`:

| Key | | Meaning |
|---|---|---|
| `plot_engine` | o | the engine that draws this plot; without it the recipe's `plot_engine` applies. A value the app has no library for is refused with "no library for this engine in this app" (T06) |
| `ui_label` | R | the name of the plot: the tab in HOME and the `###` heading of the export report (was `label`; DEC52) |
| `description` | a | what it shows, what is counted, which subset it leaves out |
| `comment` | o | the author's note |
| `taxonomy` | o | classification for the Gallery (section 9); required in profile `gallery` |
| `target_dataset` | R | a join id or a schema id (PS02) |
| `mapping` | R | aesthetic name to column name (PS03) |
| `layers` | R | list of `{name, params, comment}`, at least one geom or stat (PS03) |
| `theme`, `facet_by`, `palette`, `labels`, `guides`, `filters` | o | the other plot content (7.8) |
| `tier3` | o | the steps applied to this plot's table after its tier 2, written like any tier (DEC50): `data_engine` (optional) and `steps`. Any registered action; the audit mode writes only filters and drops here. Omitted or empty means the plot reads its table as it is `[DECIDED, DEC17]` |

Any other key is refused (P01). Refused with the new form: `spec` (the content is written in the entry), `steps` (write `tier3` directly), `title` (the figure title is written in a `labs` layer; the report name is the `ui_label`, D-0253, D-0409), `label` (renamed `ui_label`), and the gallery keys `family`, `pattern`, `difficulty` (they are `taxonomy`). The whole entry may be in its own file, included at the entry (`p: !include plots/p.yaml`); the file holds the entry's own keys and no wrapper key (F01).

**Who reads `tier3`** `[DECIDED, DEC17; order R1]`. **Reader (built):** the engine, not HOME: `DataOrchestrator.materialize_tier3` (`app/modules/orchestrator.py`; the name is PROVISIONAL in its docstring). Its key is the T2 key's labelled parts plus the part of the tier-3 steps (`DataAnalysisRecipeKeys.plot_key_of`; D-0025, ADR-101); an empty list gives the T2 key, so nothing is stored twice (`home_audit_steps.md` point 15). The plot, the plot's T3 table and the export all read this one node, so the plot equals its table. Today the T3 table is not stored; storing it by key at the opening of the recipe is DECIDED, not built (D-0343). **Writer:** the audit adds steps (with `id` and a reason); the author's steps carry none. On `dev` the audit copy in memory appends them to the same list with the reason in `comment`; DECIDED, not built: a second list `audit_steps` with `audit_comment` (D-0329, D-0332). P05 is retired (`recipe_check.py:1064`). **`filters` of the plot entry:** the migration is R1 (check P06).

**Note 2026-11-15 (Eve), tier 3 of a plot entry.** Blueprint MAY author the plot entry's tier 3. Tier 3 is the data step that goes to a plot (a per-plot data preparation), NOT the plot recipe (geoms, mapping, theme). Good practice: put steps shared by several plots in the lower tiers (1 or 2); tier 3 holds what only that plot needs. Earlier texts that say Blueprint never authors tier 3 are superseded by this (see the note at ADR-100 in `.claude/knowledge/architecture_decisions.md`). Her words in channel M84, point 10e.

**Gallery.** An example's own steps are the plot's `tier3` (DEC47; before 2026-11-17 `steps: {tier3: [...]}`). Found by reading: the only bundle with a non-empty `tier3` (`beeswarm_sina`) uses `filter_rows`, an action that was never registered (invented on 2026-05-03; the intended meaning is a greater-than filter on `mic_value`), and `generate_previews.py` never applies `wrangling`, so the filter is silently ignored today and the preview shows unfiltered data. That bundle migrates after the reader exists; its preview picture then changes once and Eve is shown both pictures. Task GALLERY-RIGOR-1 adds a test and the fix.

`info:` on a plot entry (a sentence, 25 times today) is refused: the message says `description`.

### 7.8 Plot specification, layers, `plot_defaults`

The **content of a plot** is written in the plot entry (before 2026-11-17 it was under `spec:`; DEC51). The keys the plot engine reads from the entry (`libs/utils/src/utils/recipe_spec.yaml`, element `plot`, `entry_keys` lists the ones that belong to the app and are not content): `target_dataset` (R, a join id or a schema id), `mapping` (R), `layers` (R, at least one geom or stat), `theme`, `facet_by`, `palette`, `labels`, `guides`, `filters`. Everything else is an error (P01), with the replacement of section 12 where one exists (`facet_scales`, `labs`, `coordinate_flip` become layers, issue #66). **`title` is not a key of the plot** (D-0253): the text of the figure (the title, the axis names, the legend names) is written only in the `labs` layer (`layers: [{name: labs, params: {title: ...}}]`), and the name the report uses is `ui_title` of the entry. The gallery taxonomy keys `family`, `pattern`, `difficulty` are refused in the entry (DEC21: they are `taxonomy`); 16 of the 17 ST22 plots carried three of the axes only because they were copied from gallery examples on 2026-04-10, and no code reads them from a pipeline plot.

**The theme** (DEC55, D-0256, D-0258). A named theme is a registered plot component (code, a commit and a release; no theme folder, no theme file). A plot with no theme in the recipe is drawn with plotnine's own default (`theme_gray`): the app injects no default theme. A recipe that wants another look writes `theme` in the plot entry, or once in `plot_defaults`, or a `theme_*` layer. A complete theme replaces a complete theme; a partial setting (`theme_custom`, `theme_legend_position`) is added. `effective_run.yaml` records the theme as applied per plot (DEC56).

`mapping`: keys are aesthetic names of the plot engine (`x`, `y`, `fill`, `color`, `group`, `facet_by`, ...); values are column names of the target table (the "column exists at that node" check needs the recipe graph, X7).

`layers`: list of `{name, params, comment}`; `name` is a registered component (all 191 have a schema; none of the 167 layers in the repository has an unknown name); `params` are checked against **the component's schema plus the arguments of the wrapped plotnine function** `[DECIDED, DEC09]` (section 8).

Two forms exist for the same thing (`facet_by` at the top of the entry and inside `mapping`; `filters` in the entry and the tier-3 list); both are read today and both stay allowed until R1 decides the second; a top-level `facet_by` is refused later, `mapping.facet_by` stays.

`plot_defaults` keys: `palette`, `theme`, `layers`, `random_state` (`libs/utils/src/utils/recipe_spec.yaml`, element `plot_defaults`). **Removed 2026-11-17 (D-0220, D-0242): `default_font_family`, `facet_panel_spacing`, `legend_position`, `optimisation`.** They did nothing, and a key that does nothing is dead code; the checker refuses each with a tombstone text (PD02: the decision, the date, why, "Fix: remove the key", the rewrite tool, and when the tombstone expires). The font, the legend position and the panel spacing are set through a theme layer in `layers:`; the automatic adjustment of the axis text has no switch of its own: an `element_text` layer for an axis overrides it. `height` and `show_legend` (2 templates) are errors (PD01). The rewrite tool removes the four keys and prints each with its old value and the recipe name (the font is not turned into a theme layer, D-0241).

## 8. Operations and the registries `[verified 2026-11-13]`

**The mechanism.** An operation exists because a Python function carries a decorator, run when its library is imported. `@register_action("name", ui_schema={...})` (`transformer/actions/base.py:22`) fills `AVAILABLE_WRANGLING_ACTIONS` and, with a schema, `ACTION_SCHEMAS`. `@register_plot_component("name", ui_schema={...})` (`viz_factory/registry.py:21`) fills `PLOT_COMPONENTS` and `COMPONENT_SCHEMAS`. A name registered twice overwrites the first. Today: **67 actions (65 with a schema), 191 components (all with a schema)**. A schema holds `label`, `category`, `context` (where the operation may appear: t1, t2, assembly, plot), `tags`, `params`, `description`, `yaml_example`, `wraps` (the Polars or plotnine function it wraps); from this specification also the registry field `polars` (7.5.1), the conditional `rules` (R3) and, since 2026-11-17, the registry field `engine` (DEC53): every registered action and plot component carries the engine it belongs to (`python-polars`, `python-plotnine`), set by the decorator, whose default is the engine of its library; a registration with an engine the app has no library for is refused. Each library has one entry file that names its engine and exposes `ENTRY` (`libs/transformer/src/transformer/engine_python_polars.py`, `libs/viz_factory/src/viz_factory/engine_python_plotnine.py`); `app/shared/engines.py` joins them and `app/shared/catalogues.py` hands the checker the two tables `action_engines` and `component_engines` (name to engine) in its catalogues. `server.py` already hands both schema dictionaries to `blueprint_arch.schema_registry.register` at startup (ADR-011 injection).

**What the checker reads:** the engine of each name (EN02, EN03), the name (ST02, PS04), the parameters declared (ST03), the required ones (ST04), `multi` (ST07), the shape of each value (ST10), and the place of a step: an action of tier 1 only (`utils.action_names.TIER1_ONLY`, the joins) outside tier 1 (ST05). The checker does not read the registry field `context` (verified 2026-12-10: 19 actions accepted in tier 1 have no `t1` there); the forms offer the actions of a place by the checker's own rule (`utils.recipe_check.actions_at`, D-1140; `context` is removed for actions with its old readers in BLUEPRINT slice S21). The core imports neither library (section 14): each caller exports its registry as plain data (name to `{params: {name: {widget, multi, required, options, help}}, allowed_extra_names}`) and passes it in; a parameter may carry an optional one-line `help`, shown by the forms (D-1140).

**What the registries did not say, and the status** (scripts `registry_survey.py`, `registry_conformance.py`, `registry_examples.py` in `tmpAI/recipe_format/`). The part that does not depend on the migration or the checker is **built** (issue #87: RG1, RG5, the self-consistency tests); the dependent parts are in #76 (ST09, ST10, AR3 against the checker) and #78 (the alias reads, RG2). Asking plotnine about every schema parameter found 13 parameters in 7 components that plotnine refuses (#88).

| # | Gap | Consequence | Fix |
|---|---|---|---|
| RG1 | **No widget for a list or a dictionary.** Eight parameters are declared `string` while their example writes a list or a dictionary (`rename.mapping`, `rename_columns.mapping`, `recode_values.rules`, `replace_values.to_replace`, `is_in.values`, `not_in.values`, `split_column.new_columns`, `split_column_to_parts.new_columns`) | Blueprint shows a text box and keeps the typed text as a string; a checker cannot test the shape | **Built (#87):** widgets `list` and `mapping` in `utils.ui_schema.WIDGETS`; the eight corrected; the Blueprint form shows one line of YAML and saves a list or a mapping (`blueprint_arch.widget_text`). ST10 stays in #76 |
| RG2 | **The code reads keys the schema does not declare:** `rename.target_column`, `split_column.source`, `.target_column`, `.separator` | a recipe using an alias passes today and a schema-based checker refuses it | removed with the recipes that use them (#78); test AR2 is a ratchet that lists them |
| RG3 | **Engine-internal keys travel inside a step:** `__right_df__` (`data_assembler.py:207`), `__metadata__` (`data_wrangler.py:196`) | a recipe could carry them and reach the function | check ST09 (#76); the `__metadata__` key goes with the key protection (DEC26) |
| RG4 | `scan_parquet` and `sink_parquet` had no schema | | they leave the recipe vocabulary (DEC42); the 4 fixtures call the engine functions directly |
| RG5 | **All 191 components have `allow_extra_params: true`** and list only part of the arguments (802 parameters): deliberate, a component does `p + geom_x(**spec)` | "unknown parameter fails" cannot rest on the schema alone | **Built (#87):** `viz_factory.arguments`: for a geom or stat exactly what plotnine accepts (verified for all 63), for another plotnine class its signature with the schema, `None` for free-form components; `argument_catalog()` is plain data for the checker |
| RG6 | The wrangler's column resolution and ST03 must read the same declaration | two readings could disagree | one reading: the parameters with widget `column_selector` |

**Which form each parameter takes** (section 5 applied inside a step): a **list** where order or repetition is meaning or a set is meant (`columns`, `values`, `new_columns`, `rules`); a **dictionary** where each entry is a name with a value (`mapping`); a **scalar** otherwise. The registry must say which.

**Self-consistency tests** (built, they run on the registries; no recipe needed): AR2 the keys a function reads equal its schema; AR3 every `yaml_example` agrees with its schema in names and value shapes; AR4 every `wraps` resolves to an importable object; AR5 every component or action named by an example is registered; AR6 no name is registered twice; a layer argument that plotnine accepts passes and one it refuses fails; every enumerated geom and stat argument is accepted by plotnine; the schema parameters that plotnine refuses are a ratchet (#88). **To add (DEC31 to DEC33):** the prefix equals the `polars` field; the equality test of every `polars_` action; the no-default test; no registered action name as a string outside the registry and the constants module (R4).

## 9. Gallery examples `[DECIDED, DEC47 and DEC48]`

**Before the conversion** (verified 2026-11-13; the 34 bundles have been standard recipes in the amended format 1 since the migration of 2026-11-18; `gallery_manager.py`, `gallery_viewer.py`, `generate_previews.py`): a bundle in `assets/gallery_data/<id>/` holds `data_analysis_recipe.yaml` (its own compact shape: `info` with name, date and six taxonomy values; `data_path: example_data.tsv` relative to the bundle; one plot; `wrangling` with an optional `tier3`), `example_data.tsv`, `example_meta.md`, `preview_plot.png`, `preview_thumb.png`. `gallery_index.json` is rebuilt from the bundles. The viewer filters by six axes, shows Plot / Data / YAML tabs and the guidance text. Constraints that stay: a static reference (ADR-093: no run in the app, no handoff to HOME or Blueprint), offline use, mounted only if `gallery_enabled` (ADR-071), one plot per example, the folder name as the example's id, the six filter axes and icons, the index format the viewer reads.

**What is wrong, and each will be fixed** (plan in issue #82):

| # | Finding | Fixed by |
|---|---|---|
| G1 | the taxonomy terms are copied in five places and disagree (both fallback lists contain "Numeric-Numeric", which the cheat sheet does not allow, and lack 4 of 10 patterns) | the terms in the specification (one place); the UI reads them |
| G2 | previews do not come from the app's path: the script hands the bundle's own dict to the renderer, so an example the app could not load still gets a picture | previews by the app's path (DEC48) |
| G3 | the example file is never validated as a recipe; `data_path` is read by nobody | `check_recipe` in profile `gallery` at rebuild, at app start and in the tests (DEC48) |
| G4 | `dumbbell` declares `geom_segment` and draws `geom_line` and `geom_point` | `geom` derived from the first geom layer; the example is reviewed with Eve |
| G5 | 10 of 34 previews are 800x600, 24 are 960x600 | one standard size |
| G6 | dead submission code | Q3 |
| G7 | the tag strip of each `example_meta.md` repeats the taxonomy, unchecked | generated from `taxonomy` (DEC48) |
| G8 | the taxonomy travels by copy into 16 of 17 ST22 plot specs through the `_meta` passthrough of ADR-083 | removed in the ST22 migration |
| G9 | `beeswarm_sina` has an unregistered `filter_rows` that nothing applies (7.7) | GALLERY-RIGOR-1, after the tier-3 reader |

**Proof that it works** (`.claude/design/studies/scratch_records_2026-11/recipe_format/gallery_poc.py`, scratch): all 34 examples written as standard recipes build and render through the app's own path (ConfigManager, DataOrchestrator, VizFactory); 22 previews are pixel-identical, 10 differ only in size, 2 differ by jitter (0.9 % and 2.6 % of the pixels).

**Design** `[DECIDED, DEC47]`:

- **D1. An example is a standard recipe** (id, `spec_version`, engines, info, one schema, one group, one plot) checked in profile `gallery`. Pros: one format, one checker, one render path; an example is runnable; it shows good practice; the 34 examples become a regression suite for the plot path. Cons: the file is longer (35 to 60 lines against 25); 34 files to rewrite (scripted, reviewed); a deployment that moves the gallery folder can browse but not run the examples.
- **D2. `taxonomy` on the plot entry**, required in the gallery profile and optional in any other recipe, five declared axes: `family`, `pattern`, `difficulty`, `show`, `sample_size`; `geom` is **derived** from the first `geom_*` or `stat_*` layer and still offered as a filter. It replaces the `_meta` passthrough of ADR-083.
- **D3. The specification is also a data file** in `libs/utils` (with `check_recipe`): for each element its allowed keys and requiredness, the vocabularies (the engine names, **the gallery terms** with label, icon, order and a line of meaning), the table of renamed keys, the format version. The checker, the filter panels, the index order, the cheat sheet, the appendix tables and the migration tool read it or are generated from it. Cross-element rules and the registries stay in code. A new term in an open vocabulary does not change `spec_version`. The Polars dtypes are read from Polars, not from this file (R9). A packaging condition is in section 14.
- **The entry of a gallery example is the whole plot entry** (D-0252, 2026-11-18): a plot in its own file holds `ui_label`, `description`, `taxonomy`, the plot content and the optional engine line. No new engine is added now; the gallery is planned so that adding one later is not blocked (the plot engine of an example is the entry's `plot_engine`, else the top of the file; `gallery_examples.py` draws through the engine dispatcher of `app/shared/engines.py`, not through a direct import of the plot library).
- **D4 to D7** `[DECIDED as recommended]`: the same `check_recipe` at index rebuild, at app start (left out of the list with the reason shown, as HOME's gate) and in the tests; previews by the app's path in a Tier-3 script under `assets/scripts/`; the teaching text of `example_meta.md` is kept and the tag strip built from `taxonomy`; a data contract generated from the file and reviewed.

**The gallery profile checks:** exactly one group and one plot (GP01); `taxonomy` present with the five axes, each term in the vocabulary (GP02, GP03); `id` equals the folder name (GP04); `info` holds `ui_label`, `description`, `contact`, `submission_date` and `source_url`, each required (GP08, D-0937); the companion files exist (GP05); the data of an example is its bundle's own `example_data.tsv`, read by that rule (the recipe names no data file, W5; GP06 is removed); `spec_version` present like everywhere.

**An example looks like this** (`bar_simple`; `geom` is not typed; the old `data_path`, `name` and `wrangling.tier3` disappear: the path is in `source`, the name is `ui_label` of the plot entry, the example's own steps are the plot's `tier3`):

```yaml
id: bar_simple
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
info:
  ui_label: Bar Simple
  description: >-
    Number of records per species, coloured by antimicrobial class: the basic bar chart.
  submission_date: '2026-04-10'
data_schemas:
  example:
    ui_label: Example data
    description: >-
      One row per record (100 rows): a species, an antimicrobial class and a numeric value.
    source: {type: local_tsv}          # the data is the bundle's own example_data.tsv
    null_values: []
    strip: true
    input_fields:
      id: {type: String, label: Record}
      species: {type: String, label: Species}
      amr_class: {type: String, label: Antimicrobial class}
      value: {type: Float64, label: Value}
    tier1: {steps: []}
plot_defaults:
  theme: theme_bw                       # written by the migration: the pictures are the same as before (D-0258)
analysis_groups:
  example:
    ui_label: Example
    description: The one plot of this example.
    plots:
      bar_simple:
        ui_label: Bar Simple
        description: Bar count of records per species, filled by antimicrobial class.
        taxonomy: {family: Ranking, pattern: "1 Numeric, 1 Categorical", difficulty: Simple, show: ranking, sample_size: any}
        target_dataset: example
        mapping: {x: species, fill: amr_class}
        layers:
          - {name: geom_bar, params: {}}
```

**Risks:** Blueprint's save path must keep the plot entry's keys (`taxonomy`, `comment`, `tier3`; verified when the bundles were converted); the first preview regeneration changes 12 pictures in git (each is looked at); a generated data contract could change a picture if a type is guessed wrong (the proof-of-concept script is the guard); the Playwright gallery tests and four UML diagrams need an update; the schema language can grow (the guard: keys, requiredness, types, vocabularies, renames and the version only).

**Order** (scheduled later): the specification part and the `gallery` profile come with the checker; then the tests; then converting the 34 bundles; then `gallery_manager.py`, previews, viewer, the load gate, rules and records (`rules_gallery_standards.md` rewritten with Eve's double confirmation; a new ADR "Gallery examples are recipes" that amends ADR-037, 061, 063 and ADR-083's `_meta`).

## 10. Rules that span elements

| # | Rule |
|---|---|
| X1 | ids are unique across `data_schemas`, `additional_datasets_schemas` and `metadata_schema`; a join id does not repeat a schema id (a plot's `target_dataset` must name one thing) |
| X2 | `target_dataset` of a plot exists; every `dataset_id` of an ingredient exists; every `right_ingredient` is an ingredient of its join |
| X3 | `entity.population` exists and carries an entity key |
| X4 | a schema's `tier2` is applied only if the schema is a plot's target; otherwise an error |
| X5 | `id` equals the file name; plot ids are unique **across the recipes of a folder** (a project-level check, `check_recipe_set`; this is the OLD rule: a plot id is unique per recipe, D-0771 and D-1168, so X5's plot-id part is to be adapted; DECIDED, not built: the code still refuses a plot id used in two recipes of a folder, task PLOT-ID-RULE-CONFLICT in `tasks.md`); `info.audit_of` changes nothing in it today (the exemption of a named copy exists as an argument, off, for the later switch, D-0690) |
| X6 | the key family: the entity-key columns of the schemas are linked by the join keys; the first version has one family (`home_audit_steps.md` 5a-13). Not a failure if absent |
| X7 | a step or a `labels` entry that names a column the node does not have is an error (a dry run on column names). Needs the recipe graph (HOME's `utils.recipe_graph`; R10) |

## 11. The check catalogue (one row = one test)

Severity: **E** error (HOME refuses; Blueprint reports and does not block building), **A** advice (shown, never blocks). IDs are permanent; messages are generated from this table with the replacement table (section 12) and, for a wrong container form, the corrected text (5.1).

| ID | Sev | Trigger | Fix named in the message |
|---|---|---|---|
| T01 | E | file missing, not YAML (the line is named), not a mapping | |
| T02 | E | `!include` target missing | create the file or correct the path |
| T03 | E | unknown top-level key | replacement or did-you-mean |
| T04 | E | `id`, `data_engine`, `plot_engine`, `info`, `data_schemas`, `analysis_groups` missing | add it |
| T05 | E | `id` differs from the file name | |
| V01-V04 | E | `spec_version` missing, older, newer, not an integer (4.1) | the migration tool, or update the app |
| T06 | E | an engine value unknown to the app, at any level (the top of the recipe, a tier's `data_engine`, a plot entry's `plot_engine`, `tier3.data_engine`), or a plot engine in the data slot (D-0239) | "no library for this engine in this app" and the engines of the app |
| EN02 | E | a step (or a layer) that belongs to another engine than the block it is written in: the registry field `engine` of the step against the block's engine (the tier's `data_engine`, else the recipe's; for a layer the entry's `plot_engine`, else the recipe's); needs the engine tables in the catalogues (DEC53); PROVISIONAL: not said when the block's engine is no engine of the app at all (T06 says that once) | names the step, the block's engine and the step's engine; move it to a block of its engine or write the engine of the block |
| EN03 | E | the registry gives no engine for a registered name (a fault of the app, not of the recipe) | says so |
| T07 | E | unquoted `on` (a `True` key) anywhere | quote it |
| T08 | E | root `plots:` | move into a group |
| T09 | E | profile `run`: no group or no plot | add one |
| T10 | E | the same key twice in one mapping, at any depth (found by the loader) | remove one |
| T11 | E | an `!include` target that is an absolute path or resolves (symlinks followed) outside the project root, found by the loader | put the fragment inside the project |
| F01 | E | fragment wrapper repeats the include key | remove the wrapper line |
| F02 | E | fragment has the wrong type (a list for a mapping) | |
| I01 | E / A | `info` not a mapping (E); `info.ui_label` missing (A: advice, the file name is shown; PROVISIONAL words, D-0470) | write `ui_label` |
| I02 | A | `info.description` or `info.contact` missing | write it (section 13) |
| I03 | E | `info.display_name`, `info.label`, `info.name`, `info.ui_title` | `ui_label` (a longer text goes in `description`) |
| I04 | E | `info.audit_of` is not text, is empty, is not the form of a recipe id, or is the recipe's own id (PROVISIONAL words) | remove it: the app writes it in an audit recipe |
| E01 | E | unknown key in `entity`; `noun`/`plural`/`population` missing | |
| E02 | E | `population` unknown, or its table has no `is_entity_id` | |
| E03 | E | a field marked `is_entity_id` (the sample id) has a number type (an integer, a float or a decimal); D-0225, D-0067 | declare it as `String` (or `Categorical`): a number as an id loses leading zeros, makes 001, 1 and 1.0 one sample, and gives join and type problems |
| E04 | E | a table of `data_schemas`, or the metadata, declares an `is_entity_id` and has no `completion` block (D-0574, D-0586, D-0613) | write `completion: {marker: <table>_not_in_original_data, meaning: <a sentence: what an added line means for this table>}` (for the metadata `metadata_schema_not_in_original_data`) |
| E05 | E | `completion` is not a mapping, has an unknown or a missing key, or a `meaning` that is missing, empty or only spaces (the content of the sentence is not judged) | the keys are `marker` and `meaning`; write one sentence about the table |
| E06 | E | the `marker` is not a column name (letters, digits, underscores, starting with a letter), is already a field of the table, or is the marker of another table (a join of three tables that share a marker would hold two columns of one name) | write another name, for example `<table>_not_in_original_data` |
| E07 | E | a `completion` block where nothing is completed: on a table that declares no `is_entity_id`, or on a table of `additional_datasets_schemas` | remove it, or declare the entity id |
| S01 | E | unknown key in a schema (`info`, `fields`, `id`, `output_fields`, ...) | replacement |
| S02 | E | repeated schema id; use of the reserved id | |
| S03 | E | schema without `ui_label` (the old `label` is told as renamed) | add it |
| S04 | A | schema without `description` | write it |
| S05 | E | `source` missing, type not `local_tsv`/`local_parquet`, or a `path` written (W5, D-0967: a recipe names no data file; the fix names the example-data file) | |
| S06 | E | a schema without `tier1`; a tier that is not a mapping, has no `steps`, has `steps` that is not a list, or holds a key other than `data_engine` and `steps` (a tier key inside a tier included); the old container `wrangling` (removed 2026-11-17) | `tier1: {steps: []}`; the rewrite tool |
| S07 | E | `tier2` on a schema that is only an ingredient | move it to a join, or plot the schema |
| S08 | E | `input_fields` not a mapping | |
| S09 | E | `null_values` missing or not a list of texts, or `strip` missing or not a boolean (also as a field override) | the two keys and their forms; the documentation on missing values |
| S10 | E | a recipe declares `metadata_schema` and has no table under `data_schemas` (D-0636, D-0637; built 2026-11-25; a recipe with the metadata and only look-up tables of `additional_datasets_schemas` is refused too (D-0637); the wording is PROVISIONAL). The check cannot recognise an ordinary data table that is really the metadata: that half is a rule for the recipe maker | a recipe with a single table declares it under `data_schemas`; declare the metadata only when the recipe has another table of data |
| S11 | E | a recipe declares `metadata_schema` (and has a data table) and no joined table lists it among its `ingredients`: the metadata adds nothing to any table (D-0773; built 2026-12-01; the two other halves of the same decision are S10 and J17; the check is on the recipe as written, so BLUEPRINT may hold such a recipe while it is being built; the rule runs only with `home_gate=True` of `check_recipe`, which HOME's gate sets (`Bootloader._gate_one`), not the generic check, the writers or BLUEPRINT's Validate; the wording is PROVISIONAL) | join it onto a data table (data table first, a left join in tier 1), or remove it from the recipe |
| FD01 | E | unknown field property | replacement |
| FD02 | E | `type` missing, or not a Polars dtype that a text file can hold; an old name (`numeric`, `utf8`, `integer`, `string`, ...) | the allowed dtypes; `categorical`: "this was String" |
| FD03 | E | `is_primary_key`; `is_entity_key` (renamed 2026-11-23, D-0562) | `is_entity_id` |
| FD04 | E | `source_name` | `original_name` |
| FD05 | E | `is_entity_id` not true/false; `categories` missing for `Enum` or not a list of text; `precision`, `scale`, `format`, `time_unit`, `time_zone` on a type that does not use them | |
| FD06 | E | a field entry is a bare string | `{type: String}` |
| ST01 | E | step without `action` (shorthand), or not a mapping | |
| ST02 | E | unknown action; an old action name | did-you-mean; the new name from the old-name table |
| ST03 | E | parameter not in the action's schema (`id` and `comment` are allowed everywhere) | did-you-mean; `column`, `source`, `target_column`, `source_column` -> `columns` where that is the name |
| ST04 | E | required parameter missing (including every behaviour parameter without a Polars default: `na`, `how`, `maintain_order`, `seed`, ...) | the parameter and its allowed values |
| ST05 | E | `polars_join` in tier2 | |
| ST06 | E | a formula uses an operation outside the allowed list (section 15) | |
| ST07 | E | a parameter declared `multi` has a single value | write a list |
| ST08 | E | in profiles `run` and `build`: any `id` on a step (authors write none); in profile `audit`: an `id` that does not match `audit_<8 hex>_<k>`, or two steps with the same `id` | remove it (it is written by the app); names the place |
| (AU) | E | DECIDED, not built on `dev` (D-0322, D-0329, D-0332): `audit_steps` or `audit_comment` outside an audit recipe (refused in every other recipe, D-0354); an audit step that is not a filter, a column drop or a removal by key (the allowed list kept in one place); an audit step without an id, with an id used twice, or without a reason. Codes and texts not decided (on a branch: AU01 to AU03, PROVISIONAL) | |
| ST09 | E | a reserved engine key (`__right_df__`, `__metadata__`, any `__name__`) in a step | remove it; the engine sets it |
| ST10 | E | the value of a parameter has the wrong shape for its declared widget (a list where a scalar is declared and the reverse; a repeated key in a `mapping`) | the declared form and the corrected text |
| ST11 | E | a conditional rule of the schema is broken (`when`, `require`, `one_of`, `exclusive`; R3) | the rule in words |
| ST12 | E | a `modif_filter` value does not have the declared type of its column (a number for a number column, text for a text column, true or false for a true/false column; ADR-104 point 7, 2026-11-14). Silent when the declarations cannot tell the type of the column (a step before may create, rename or cast it); dates are not judged | what the value is, what the column holds, and how to write it |
| ST13 | A | a position action (`polars_head`, `polars_tail`, `polars_slice`, `polars_limit`, `polars_gather_every`, `polars_with_row_index`) after a step that does not fix the row order (the last of `polars_sort`, `polars_unique`, `polars_group_by` before it has `maintain_order: false`, or `polars_join` has `maintain_order: none`); advice, not a refusal (DEC31, DEC32, ADR-090; Eve 2026-11-15, DECIDED 4). Silent when no such step comes before or the last one fixes the order. The ties of `polars_top_k` and `polars_bottom_k` have no advice yet (its wording waits for a test of what Polars does) | write `maintain_order: true` (`left_right` for a join) in that step, or a `polars_sort` step with `maintain_order: true` before this one |
| ST14 | A | every `polars_top_k` / `polars_bottom_k` step (advice, PROVISIONAL D42, Eve 2026-11-15; the checker cannot know whether ties exist): exactly k rows, which tied rows are kept is not fixed (do not rely on it), a NaN comes first in `top_k` and last in `bottom_k`, rows with no value fill the k rows | add a row number (`polars_with_row_index`) last in `by`; to keep every row tied with the k best use `polars_rank` (method `min`) and a filter |
| ST15 | A | a sum (`polars_sum`, `polars_cum_sum`, a `.sum()` of `pl.col('x')` in `polars_group_by`) on a column declared `Int32` or `UInt32` in the schema's own `input_fields` (advice, PROVISIONAL D43, Eve 2026-11-15; the total wraps around above about 2 thousand million with no error). Only where the declared type is known: the schema's own wrangling until a step that may change the columns; a `polars_cast` is followed. Not seen (said in the advice): a sum inside another formula (`polars_with_columns`), a join result, a type made 32-bit by an earlier step | write a `polars_cast` step to `Int64` for the column before the sum |
| J01 | E | unknown key in a join (`info`, `output_fields`, `final_contract`, ...) | replacement |
| J02 | E | join without `ui_label` (the old `label` is told as renamed) | |
| J03 | A | join without `description` | |
| D01 | A | a `description` (info, schema, join, group or plot) with more `(` than `)`: probably cut where an unquoted ` #` started a YAML comment (RECIPE-FIXES-1, 2026-11-16) | put the text in quotes |
| J04 | E | `ingredients` missing, empty, not `{dataset_id}` items, unknown id, repeated id | |
| J05 | E | `right_ingredient` not in the join's ingredients; `on` and `left_on` both or neither | |
| J06 | E | `labels` not a mapping of text to text | |
| J07 | E | the same rules as S06 for a join (`tier1` required); the old container `steps` of a join (removed 2026-11-17) | `tier1: {steps: [...]}`; the rewrite tool |
| J08 | E | a column name in both ingredients of a join, not a join key: the engine renames the second `name_right` silently (needs the recipe graph) | the message names both tables and the column; rename or drop one before the join (`polars_rename`, `polars_drop`) |
| J09 | E | the declared types of the two join keys differ (CHECKER-JOIN-KEYS-1, 2026-11-14; silent when the type of a key cannot be known from the declarations) | declare the same type for the key in both tables; a `polars_cast` before the join changes only the left table |
| J10 | E | a join key column is not declared in `input_fields` (CHECKER-JOIN-KEYS-1, 2026-11-14; silent when the type of a key cannot be known from the declarations) | write the key names as they are in each table: `on` for a name that is the same in both, `left_on` and `right_on` for names that differ |
| J11 | E | `left_on` and `right_on` have unequal length (CHECKER-JOIN-KEYS-1, 2026-11-14; silent when the type of a key cannot be known from the declarations) | write both with the same number of columns, paired by position |
| J12 | A | a join of a table with itself on the same key on both sides (advice, not a refusal: with a unique key it adds no row and copies the columns again; with a repeated key it multiplies the rows) | if this is not intended, remove the step; a self-join is usually written on two different columns (`left_on` and `right_on`) |
| J13 | A | a join key declared as a float type (advice, not a refusal: identifiers written differently, for example 001, 1 and 1.0, become the same number, and the join merges different samples without a message) | declare the key as a text type in `input_fields` (for example String or Categorical, as for other identifiers) |
| J14 | E | `tier2` of a join that no plot reads (the steps would run nowhere; same rule as S07 for a schema; 2026-11-15, follow-up of RECIPE-DATASET-TIER2-1) | plot this join, or remove the steps |
| J16 | E | a join that brings in the metadata (`metadata_schema`) in another form than: the data table first (the metadata is not the first ingredient when a data table is joined) and `polars_join` with `how: left` in tier 1 (D-0586, D-0633; built 2026-11-25; the join of a look-up table and a table made from the metadata alone are not affected; the wording of the message is PROVISIONAL) | write the data table first and join the metadata onto it with `how: left` |
| J17 | E | a joined table lists the metadata (`metadata_schema`) among its `ingredients` and has no step in its tier 1 that joins it (D-0637; built 2026-11-25; the metadata that is the first ingredient is the base and needs no step, and a look-up listed and not joined is not this check's business; the wording of the message is PROVISIONAL). NOT decided: a metadata table declared in a recipe where no joined table lists it at all | join the metadata with `polars_join`, `how: left`, from the data table, or remove it from the ingredients |
| G01 | E | group without `ui_label`; unknown key; the old `label` (told once as renamed `ui_label`) | |
| G02 | A | group without `description` | |
| P01 | E | plot entry without `ui_label`; unknown key (`info`, and the removed `spec`, `title`, `ui_title`, `label`, `family`, `pattern`, `difficulty`: each is told once with its new form) | `description`; the content in the entry; `labs`; `ui_label`; `ui_label`; `taxonomy` |
| P02 | A | plot without `description` | |
| P03 | E | plot id not snake_case | |
| P04 | E | `tier3` of a plot entry written wrongly (the same rules as S06); the old container `steps` of a plot entry (removed 2026-11-17) | `tier3: {steps: [...]}`; the rewrite tool |
| P05 | E | `tier3.steps` is non-empty while the engine does not read it (one constant, switched with the reader; 7.7). **Retired** (built: the engine reads `tier3`, `recipe_check.py:1064`) | |
| P06 | E | `filters` in a plot entry, once the engine reads `tier3` (R1) | `tier3` |
| P07 | E | the same plot id written in two groups of one recipe (one line per later entry, naming the id and both groups; built 2026-11-22, `recipe_check.py` `groups`; the wording is PROVISIONAL). Across recipes: X5 | one id per plot |
| PS01 | - | retired 2026-11-17: an unknown key of the plot entry is P01 | |
| PS02 | E | `target_dataset` missing or unknown | |
| PS03 | E | `mapping` or `layers` missing; no geom/stat layer | |
| PS04 | E | layer without `name`; unknown component; argument unknown to the component's schema **and** to the wrapped plotnine function | did-you-mean |
| PS05 | E | `theme` not a registered theme | |
| PS06 | E | a text of a layer that plotnine would evaluate as Python: the `formula` of a smoother (`geom_smooth`, `stat_smooth`, the quantile layers) outside the allowed grammar (`x`, `y`, numbers, the operators of a model formula, `I`, `C`, `bs`, `cr`, `cc`, `te`, `center`, `standardize`, `scale`, the math names of `MATH_FUNCTIONS`); a facet variable (`facets`, `rows`, `cols`, `mapping.facet_by`) that is not a plain column name; the function string of `stat_function` outside its grammar (PLOT-TEXT-RUNS-CODE-1, section 15). The plot factory applies the same check to every layer, with the columns of the data (a facet variable must then be a column) | the allowed form, named with the part that is refused |
| PD01 | E | unknown `plot_defaults` key | |
| PD02 | E | one of the four removed `plot_defaults` keys (`default_font_family`, `facet_panel_spacing`, `legend_position`, `optimisation`): a tombstone text with the decision, the date and why, "Fix: remove the key", the rewrite tool and when the tombstone expires (D-0220, D-0242; `rules_legacy_management.md` 2c) | remove the key; set the font, the legend and the spacing through a theme layer |
| PA01 | E | a path in the example-data file of a template that is absolute, contains `~`, is a URL, or whose file lies outside the project (D-1022: the path checks moved to the example-data file, `utils.example_data`). DECIDED (D-1148, D-1156, 2026-12-10) and BUILT (BP-S15a, 2026-12-11; the words PROVISIONAL): a path starts at the recipe's own folder (the folder of the example-data file) and may go up to a parent folder inside the project, for example `../data/fastp.tsv`; a `..` is no longer refused for its shape, the file it resolves to (symbolic links followed) must lie inside the project: the folder that holds `pyproject.toml` above the file (else the file's own folder), or the folder the caller names (HOME: the folder the app runs from). A pipeline's data file (W6, D-1148 does not name it) starts at the project root. Code: `utils.recipe_paths` (`shape_problems`, `project_problems`), `utils.example_data.read_example_data`. | a path relative to the recipe's own folder, inside the project |
| PA02 | E | when the caller passes allowed roots: a path of the example-data file that resolves outside them (unchanged by D-1148) | |
| X1-X7 | E | the rules of section 10 | |
| CM01 | E | `comment` is not text | |
| GP01-GP05, GP07, GP08 | E | gallery profile rules (section 9); GP06 (the path of an example) is removed with the data path (W5) | |
| GP07 | E | a Gallery example carries `info.audit_of` (PROVISIONAL words) | remove it |
| GP08 | E | a Gallery example lacks one of `info.ui_label`, `description`, `contact`, `submission_date`, `source_url` (one message per key; PROVISIONAL words; D-0937) | write it |

The data check (a dataset that cannot be built, an `input_fields` entry with no column in the file) is **not** in this table: it needs the data and stays separate (`validate_data_analysis_recipe_data`).

**Decided 2026-11-20 (Eve, ledger D-0329; NOT built yet, the checker still refuses the key):** an audit step carries its reason in a third step key, `audit_comment` (free text), legal only on an audit step of an audit recipe; `comment` stays the author's note. Her words: "I think A2 its clearer, a separate key I think will be more reusable for the app". Decided the same day (D-0328): an audit recipe carries under `info:` a key that names its original and holds a fingerprint of what the original does; the key's name is not decided.

## 12. Renamed and removed: the replacement table

Refused at once; the message names the new form. Mechanism: `utils/legacy_keys.py` (three dictionaries today, `legacy_keys.py:9-16`) grows to a table keyed by path and old key; the checker reads it only to write "use X". Nothing is converted silently `[DECIDED, DEC02]`. The old-to-new table of the action names is data of the migration tool and of `legacy_keys.py` (7.5.1).

| Where | Old | New |
|---|---|---|
| `info` | `display_name`, `label`, `name`, `ui_title` | `ui_label` |
| top level | (no `spec_version`: format 0) | `spec_version: 1` and the replacements of this table, by `migrate_recipe_format.py` |
| top level | `description` | `info.description` |
| top level | `name`, `pipeline_id` | `info.ui_label`, `id` |
| top level | `metadata` | `metadata_schema` |
| top level | `plots`, `wrangling`, `input_fields`, `output_fields` | inside a group / inside a schema (`wrangling` is not a key of a schema either since 2026-11-17: write `tier1` and `tier2`) |
| top level | `type`, `join_manifests` | removed / `joins` |
| schema | `info` (with `category`, `sub_category`, `comment`) | removed: write `description` (what the table is) and `comment` (why) directly on the schema |
| schema | `fields` | `input_fields` |
| schema | `id` (inside the schema) | removed (the key is the id) |
| schema | `output_fields` | removed: the published columns are the last step of the collection's tier 1 |
| (no key) | the hidden sanitiser | `null_values` and `strip` on the schema (run A writes the 14 texts and `strip: true`) |
| field | `is_primary_key` | `is_entity_id` |
| field | `is_entity_key` | `is_entity_id` |
| field | `source_name` | `original_name` |
| field | `categorical` | `String` ("this was String"); `Categorical` stays a type for those who write it |
| field | `utf8`, `string`, `character` | `String` |
| field | `numeric`, `float` | `Float64` |
| field | `integer`, `int`, `i64` | `Int64` (a column whose cells are not whole numbers fails at the reader, naming the value; the migration reports it) |
| field | `date`, `bool`, `boolean` | `Date`, `Boolean` |
| field | `categories` as `@category` selection | removed (task REMOVE-CATEGORY-SELECT-1); `categories` is the level list of an `Enum` |
| step | `column`, `source`, `source_column`, `target_column` (where the schema says `columns`) | `columns` (or the Polars name in a `polars_` action) |
| step | any action name without a prefix | `polars_`, `modif_` or `step_` name (7.5.1) |
| step | `keep_columns`, `drop_columns` | `polars_select`, `polars_drop` (run B) |
| step | `mutate`, `add_constant` | `polars_with_columns` |
| step | `percentile` | removed |
| step | `how` on `join_filter` | `join_filter` is removed; `polars_join` with `how: semi` or `inner` |
| join | `info` (sentence) | `description` |
| join | `output_fields`, `final_contract` | the last step of `tier1.steps`; display names in `labels` |
| join | `recipe` | `tier1` (a mapping with `steps`) |
| join | ingredient as a bare id | `{dataset_id: id}` |
| plot entry | `info` (sentence) | `description` |
| plot entry | `description`, `info` inside a spec | on the plot entry |
| plot entry | `family`, `pattern`, `difficulty` | removed from the plot; the place is `taxonomy` on the plot entry |
| plot entry | `facet_scales`, `labs`, `coordinate_flip` | `facet_wrap`/`labs`/`coord_flip` layers (issue #66) |
| `plot_defaults` | `height`, `show_legend` | removed |

**The amendment of 2026-11-17** (DEC50 to DEC57; each row is refused at once with the new form and the tool `assets/scripts/migrate_recipe_engine_keys.py`, which rewrites a recipe or a folder, prints every change, keeps the comments and is safe to run twice):

| Where | Old | New |
|---|---|---|
| schema | `wrangling: {tier1: [...], tier2: [...]}` (also `wrangling: !include f`) | `tier1: {steps: [...]}` and `tier2: {steps: [...]}` directly in the schema (`tier1: !include f`, one file per tier) |
| join | `steps: {tier1: [...], tier2: [...]}` | `tier1: {steps: [...]}` and `tier2: {steps: [...]}` directly in the join |
| plot entry | `steps: {tier3: [...]}` | `tier3: {steps: [...]}` directly in the plot entry |
| any tier | `tier1: [...]` (a list) | `tier1: {steps: [...]}` |
| plot entry | `spec: {...}` (also `spec: !include f`) | the content in the entry; `p: !include f` with the whole entry in the file |
| group, plot entry | `label`, `ui_title` | `ui_label` (the one name: tab, lists and report); `ui_title` is removed (D-0409) |
| schema, join, input field | `label` | `ui_label` (D-0468) |
| plot entry | `title` (root of the plot content) | removed: the figure title is written in the `labs` layer; the report name is the `ui_label` |
| `plot_defaults` | `default_font_family`, `facet_panel_spacing`, `legend_position`, `optimisation` | removed (tombstone PD02); a theme layer sets font, legend and spacing |
| (no key) | the built-in `theme_bw` of a plot with no theme | `theme: theme_bw` written once in `plot_defaults` by the tool, listed; without a theme the plot is drawn with plotnine's own default |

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

## 14. Where the checker and the rules live (verified 2026-11-13)

**The design.**

- **Core** `utils.recipe_check.check_recipe(raw, profile, *, catalogs=None, graph=None) -> Result(problems, coverage)`. Pure. The rules are read from a packaged data file in `libs/utils` (D3). The catalogs (`actions`, `components`, `themes`, and the allowed argument names of each component) are **injected**; the recipe graph (`utils.recipe_graph`) is injected for the checks of columns per node; (W5: the checker judges no data path; PA01 and PA02 are applied by the reader of the example-data file.)
- **The description of the keys** (D-1140; BLUEPRINT slice S11): each element of the data file has a `keys:` block (the kind of each key, the named source of its allowed values, one help line), with the vocabularies `key_kinds`, `choice_sources` and `step_keys`. It describes the keys for the forms of BLUEPRINT (`utils.recipe_forms`) and adds no key and no requirement: the checker does not read it, and a test (`app/tests/test_recipe_forms_registries.py`) holds that every shipped and retest recipe gets the same check result with and without it, the condition of no `format_version` bump (D-1140 iii).
- **`coverage`** lists which groups of checks ran (`structure`, `actions`, `components`, `columns`). A consumer that must have everything asserts it (HOME's gate does, with a test), so nothing is skipped silently.
- **One Tier-3 adapter**, today's `app/modules/data_analysis_recipe_validator.py` reduced to: build the catalogs from `transformer` and `viz_factory`, call the core, add the data check. HOME's gate, Blueprint's Validate, the import screen, the export and the audit copy, the scripts and the tests all call it.
- **Tier-2 consumers** call the core with the catalogs they own (`transformer` tests with the action catalog, `viz_factory` with the components, `viz_gallery` and `blueprint_arch` through their caller; `blueprint_arch` already holds an injected catalogue in `schema_registry`).
- **The loader** (`ConfigManager`, in `utils`) runs the checks that need no catalog (coverage `structure`) and stops on errors.
- **Callers of validation or loading today:** HOME's gate `bootloader.py:364-367`; the importer `bundle_importer.py:251`; Blueprint's Validate `blueprint_handlers.py:2803,2850` and six more loads; `retest_walkthrough.py:181`; the transformer pipeline `pipeline.py:49`; the cache keys `table_keys.py:193`. New callers: the gallery, the audit copy, the forked recipe, the migration tool, the test-lab writers.
- **Verified by a prototype** on the ST22 recipe: with both catalogs the core finds the 3 step problems and the missing version and engine keys; with the action catalog only, the same; with no catalog the structure only, and the coverage says so.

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

**Things that may move to `utils`** (a note; nothing is moved; `UTILS-REUSE-REVIEW-1`): (1) the plot-spec key sets `_CANONICAL_SPEC_KEYS` and `_VALID_PLOT_DEFAULTS_KEYS` (`plot_config_resolver.py:64-74`), which are facts about the format; (2) reading a step container, written four times (before 2026-11-17; since then one reader of the written shape of a tier, `DataWrangler.tier_steps`, and `utils.recipe_tiers`) (`DataWrangler._resolve_tier`, `tier2_steps` in `table_keys.py:90`, `_step_blocks` of the validator, inline in the orchestrator); (3) the shape of a `ui_schema`, described by identical docstrings in two registries and read by `blueprint_arch.schema_registry` and `help_registry`; (4) two mechanisms for renamed keys (`utils/legacy_keys.py`, `app/modules/renamed_keys.py`, which also names a choice `manifest_paths` that does not exist: `DATA_LOOKUP_CHOICES` has two); (5) `extract_primary_keys` and the lineage helpers of `blueprint_arch` (to `utils.recipe_graph`, decided). What stays: the actions and components themselves and anything that needs Polars data or plotnine.

**One name to align with the HOME stage-2 draft:** it writes `check_recipe(raw, mode)` with `mode` = `run` or `build`; this file writes `profile`.

**How this file spreads once confirmed** (each rule gets one home):

| Part | Home | Why there |
|---|---|---|
| the normative rules in short | `.claude/rules/rules_data_analysis_recipe_structure.md` (changed only with Eve's double confirmation) | the agents' authority |
| the reference with one example per element | `docs/appendix/data_analysis_recipe_structure.yaml` and `Standards_yaml.qmd` | what a recipe maker reads |
| the checks as executable rules | `libs/utils` (`check_recipe`) and its tests, one test per row of section 11 | the code is the proof |
| how to write a description; missing values | the user guide and Blueprint's help | recipe makers |
| the text of the error messages | generated from the check table, not typed twice | no drift |

This file then becomes history (marked HISTORICAL, `rules_legacy_management.md`) and points to those homes.

## 15. Security: what a recipe may make the app run, read or write `[DECIDED, DEC44; design R5]`

Eve asked for a verified check that a bad recipe cannot do bad things. Inventory (evidence section 14, verified by reading, not yet attacked):

| Site | What a recipe can do today | Plan |
|---|---|---|
| formulas: `mutate`, the ID-reconciliation `mutate` (`id_reconciliation/core.py:239`), `stat_function` (`viz_factory/.../geoms/core.py:1335`, `eval(fun)` with no restriction) | run Python with `eval` (`__import__('os')` was run by a harmless probe); a recipe from outside runs code with the app's rights | formula check below, in the checker (ST06) **and** at the three sites |
| plot texts evaluated by plotnine (found 2026-11-16, PLOT-TEXT-RUNS-CODE-1): the `formula` of `geom_smooth`, `stat_smooth` (and the quantile layers), and a facet variable (`facets`, `rows`, `cols`, `mapping.facet_by`) of `facet_wrap`, `facet_grid`, `facet_rows`, `facet_cols` | run Python with the app's rights (a marker file was written from inside a formula and from inside a facet variable, through the plot factory); a recipe from outside could do it | **built:** check PS06 in the checker and the same check on every layer in the plot factory (`libs/utils/src/utils/plot_text_check.py`, grammar of a smoother formula in `formula_check.py`); the table of every site that was tried is in `decisions_2026-11-14/evidence/plot_text_code_execution_2026-11-16.md` |
| `sink_parquet` | write a Parquet file to any path | engine function, not a recipe action (DEC42) |
| `scan_parquet`, `derive_categories` `reference_file`, a path of the example-data file | read any path the user can read; the content then appears in tables and exports | path rules below |
| `!include` | `os.path.join(dirname(recipe), included_file)`: `../..` and an absolute path read any YAML or text file (`config_loader.py:56-58`) | confined to the project root in the loader (T11); built, W3 |
| bundle import (zip) | `bundle_importer.py` extracts files; zip-slip not yet checked | HOME session: verify |
| `report.qmd` of an export | labels and reasons from a recipe are written into a Quarto file the user renders; a code cell in a label could run | HOME session: verify |
| YAML | `SafeLoader` everywhere (no object construction); aliases can still expand (memory) | low; test |
| regex | Polars uses the Rust regex engine (no catastrophic backtracking) | believed safe; test |
| agent adapter (`subprocess` of the `claude` CLI) | recipe text reaches an LLM prompt in Blueprint (developer app features only) | out of scope; noted |

**Formula check** (`libs/utils/src/utils/formula_check.py`, recipe session). Parse with `ast`. Allowed: `pl.<name>` where the name is on a SHORT explicit allow-list of module-level functions (`col`, `lit`, `when`, `all`, `any_horizontal`, ...), any `Expr` method or namespace method that is allowed by what it is, read from the installed Polars (`member_refusal`): an instance method that returns an expression and takes no function (a parameter annotated `Callable`: `Expr.map_batches`, `map_elements`, `pipe`, `rolling_map`, the function form of `list.to_struct`), no file, stream or bytes (a parameter annotated `Path`, `IO`, `bytes` and the like) and no parameter named like an outside resource (`lib`, `symbol`, `path`, `source` and the like). Refused by this rule: the class methods `Expr.deserialize` and `Expr.from_json` (they build an expression from a file or from serialised data, which Polars says can run arbitrary code), `Expr.register_plugin` (loads a native library), the namespace `meta` and anything starting with `_`. Refused by name (`REFUSED_BY_NAME`, a small reviewed set for members whose danger shows only in their effect): `Expr.inspect`, which prints the column with a text that can read outside the expression; decided by Eve on 2026-11-17 (D-0229: "we need the tidy and wrangling operations to compute results"; a formula computes a result, it does not debug or print). Refused by name among the data types (`REFUSED_DTYPES`): `pl.Object`, in every spelling (`pl.Object`, `pl.Object()`, inside `pl.List(...)`, `pl.Struct({...})`, as a keyword value); a dtype written as text is not read by Polars (tested). Reason: `str.json_decode(pl.Object)` passed the check and stopped the calculation with a Polars panic, and a table column does not hold Python objects. **PARKED, 2026-11-17 (D-0230):** Eve: "park it and refuse. With a note of possibility to re evaluate if request or necessity later on." Condition to re-evaluate: if a request or a necessity comes. Polars panics are not caught for now. **`pl.element()` and `pl.field(name)` are allowed (D-0231, Eve 2026-11-17: "sometimes we might have data stored with one column that might need transformation"; "if not feasible safely we will need to consider setting up for later for a solution").** Safety check, run 2026-11-17: `element()` takes no parameter and `field(name)` takes a field name (text or list of texts); neither takes a function, a file, bytes or a library path; both are `pl.col('')` and a field name inside `list.eval` / `struct.with_fields` (`pl.col('')` was already allowed and works there); the object they return is an `Expr`, and the argument of `list.eval`, `list.filter`, `cumulative_eval` and `struct.with_fields` is walked by the same check as any other expression, so every refused member (`deserialize`, `from_json`, `register_plugin`, `inspect`, `map_elements`, `map_batches`, `pipe`, `rolling_map`, `meta`) and `pl.Object` stay refused inside them (tests: `libs/utils/tests/test_formula_element_field.py`); outside a list or struct Polars gives a plain error, not a panic. Example: `pl.col('genes').str.split(',').list.eval(pl.element().str.strip_chars())`. The rule and the words list are a net with holes, not a proof, and the tests are the way a Polars upgrade shows what changed: a test walks every allowed member and fails when one has a class-method, static-method or non-expression form, a file, bytes or function parameter, or a word in its signature or documentation that points outside the expression (path, file, bytes, json, plugin, print and the like) that nobody has reviewed, and a second test walks `MODULE_FUNCTIONS` (a closed list kept by hand: an entry added without a review line fails). Constants, arithmetic, comparison and boolean operators, lists, tuples, dicts, subscripts. Refused: any other bare name, `lambda`, comprehensions, a keyword call such as `eval` or `getattr`. The allow-list is at the module level because that is where file input and output live (`read_*`, `scan_*`, `write_*`, `sink_*`, `Config`); the module-level list is closed and kept by hand; the member rule is read from the installed Polars and pinned by the walk tests above (R9). `eval` also runs with `{"__builtins__": {}, "pl": pl}` (two layers). `stat_function` takes a Python lambda string (one shipped test): a separate grammar, a lambda of one argument whose body has only numbers, the argument, arithmetic (an exponent a constant up to 100) and an allow-list of math functions (`MATH_FUNCTIONS`: sin, cos, exp, log, sqrt, ...), or a bare math function name; the plot library supplies numpy for those names, with empty builtins. **Names per module (D-0232, Eve 2026-11-17: a name that passes the check must also work at drawing):** one table, read by the check and by the drawing (`PLOT_FUNCTION_MODULES`, `PLOT_FUNCTION_NAMES`, `PYTHON_MATH_FUNCTIONS` in `formula_check.py`; the drawing namespace `function_string_namespace` in `viz_factory/geoms/core.py` is built from it). Bare names (`sin`, `arcsin`, ...) and the prefixes `np.` and `numpy.` are numpy's (`MATH_FUNCTIONS`); `math.` is Python's own `math`, with its own names (`asin`, `acos`, `atan`, `fabs`; no `sign`; `floor` and `ceil` are there), one number at a time. A name the module of its prefix does not have is refused at the check with the function, the module and what exists ("math.arcsin does not exist: math has asin, not arcsin. Suggestion: write math.asin, or np.arcsin"); a function written without a call (`lambda x: sin`) or called with the wrong number of numbers (`sin(x, x)`; only `math.log` takes a second number, the base) is refused too. Before, `math.arcsin`, `math.abs`, `math.sign` and `numpy.arcsin` passed the check and stopped the drawing with `AttributeError` or `NameError`. The long prefix `numpy.` is defined in the drawing (builder's choice, same vocabulary as a smoother formula); the alternative (only `np` and `math`, `numpy.` refused with "write np") is open to Eve. In a smoother formula `math.` is numpy (`checked_plot.plot_environment`), so `math.arcsin(x)` works there and is refused in `stat_function` (reported to Eve, not changed). A refused string raises an error naming the fix; before, an unknown name (the documented example `fun: dnorm` among them) printed a warning and left the layer out silently. **Built in W3** (`libs/utils/src/utils/formula_check.py`); wired in ID reconciliation `mutate` (the old `col` name in scope is gone: only `pl`) and in `stat_function`; the transformer's `mutate` site (`polars_with_columns`) is wired in W6. **What Eve loses:** per-row Python functions. Tests: attack cases (`__import__`, `().__class__`, `lambda`, `getattr`, `pl.read_csv`, `pl.scan_parquet`) and a mutation check.

**Plot texts** (PLOT-TEXT-RUNS-CODE-1, found 2026-11-16 by a data scientist, same decision as the formula check: a text of a recipe must not be able to run code; the text is read as syntax and is never run before it passes). plotnine evaluates three kinds of text that a layer can hold, and every other text of a layer was tried and is not evaluated (evidence file above). (1) The `formula` of a smoother is read by patsy as Python: it is allowed only as `x`, `y`, numbers, the operators of a model formula (`+ - * / : **`, comparison inside a call), the patsy functions `I`, `C`, `bs`, `cr`, `cc`, `te`, `center`, `standardize`, `scale`, and the names of `MATH_FUNCTIONS` (bare or as `np.name`, `numpy.name`, `math.name`; `pi` and `e`); a call has numbers and `True` or `False` as options; an exponent is a number up to 100; no text in quotes, no list, no subscript, no attribute other than the module name of a math function. (2) A facet variable that is not a column is evaluated by plotnine as an expression: the checker accepts only a plain column name (letters, digits, underscore, space, dot, dash), the plot factory accepts only an exact column of the data, after splitting `a ~ b` and `a + b` as plotnine does; a computed facet is made by a recipe step first. (3) The function string of `stat_function` (already checked in the factory) is now checked in the checker too. The plot factory also gives plotnine a clean evaluation environment (numpy maths only), where before the formula could see the local names of `VizFactory.render`; because of that `np.log(x)` and `log(x)` in a smoother formula now work (before, they stopped with a name error). Refusals are check PS06 and read "what happened. Suggestion: ..." (a fix that starts with `Suggestion:` is shown without the `Fix:` label), naming the plot, the layer and the refused part. A facet is handed to plotnine as a list of exact column names, never as text (plotnine cut `~Collection year` at the space and drew the panels of `Collection`). **The export report** (`report.qmd`, a Quarto file that the app renders) is a fourth place where a text reached code: a plot title, a label, an audit reason or a parameter with a fenced or inline Python cell ran when Quarto could execute Python (proved with a marker, 2026-11-16). Every text of the report passes through `app/modules/qmd_text.py` (one line, escaped for Markdown, tables, shortcodes, HTML, front matter (a title is Markdown and, for a PDF, TeX) and Mermaid, and reading the same; a text that could be an inline expression is never a code span), a test reads the handler so that a new raw insertion fails in any form (f-string, `+`, `.format`, a variable), and `quarto render` has `--no-execute` (the report has no cell of its own except the Mermaid diagram, which Quarto draws itself). What a recipe loses: a facet written as an expression (`func(a+1)`), a smoother formula with a variable other than `x` and `y`, a category (`C(g)`) of another column (plotnine did not see it before either).

**Paths** (DEC30, replaced in part by D-0967, D-0968, D-1022; W5). A recipe names no data file. Shape rule on a path of the example-data file of a template and on `reference_file`: no absolute path, no `~`, no URL (PA01); a path of the example-data file starts at the recipe's own folder and may go up (`..`) as long as the file lies inside the project (PA01, D-1148, D-1156, built BP-S15a); when the reader is given allowed roots the resolved path must lie inside one (PA02). A Gallery example reads its bundle's own `example_data.tsv`. `reference_file` has one shipped use (`config/references/amr_phenotypes/...`, under no deployment location): it needs its own base, to be named. `scan_parquet` and `sink_parquet` are no longer recipe actions.

**Split of the work.** Recipe session: `formula_check.py`, the checker refusals, the `!include` confinement in `libs/utils/src/utils/config_loader.py` (the loader, not the checker, must refuse it: the include runs while the file is read). HOME session: attack tests, zip import, `report.qmd`.

**Known limit, written down:** a formula that is allowed can still be slow or large; nothing stops heavy computation. **Open, not decided (2026-11-17):** (a) a formula can still raise a Polars `PanicException`, which is a `BaseException` and not an `Exception`; code that catches only `Exception` does not catch it. `pl.Object` is refused and parked (D-0230). Other panics are not caught and remain: found by a run on 2026-11-17, `str.json_decode(pl.Unknown)`, `str.json_decode(pl.Binary)` and `str.json_decode(pl.Array(pl.Unknown, 2))` still panic. Whether to refuse these types there too is asked of Eve, not decided. (b) `pl.field(1)`, `pl.field(pl.col('b'))` and `pl.field('a', 'b')` pass the check and then stop with a plain Python `TypeError` instead of the app's formula error. This is loud, not a safety matter; not decided. A recipe from outside is unverified until it passes the checker. A bundle is verified by hash against its own record; that proves it was not changed, not that it is safe.

## 16. What the code accepts today and must stop accepting

All are compatibility defaults under P2. Each is removed by the issue named (#76 checker and loader, #77 and #86 engine fixes, #78 migration and writers); a test per line.

| Where | What it tolerates | Removed with |
|---|---|---|
| `config_loader.py:18-41,136` | unquoted `on:` repaired with a printed warning | #76 (T07) |
| `config_loader.py:77-97` | fragment wrapper key removed silently | #76 (F01) |
| `config_loader.py` (PyYAML `SafeLoader`) | a repeated key keeps the last silently | #76 (T10): a loader that raises on a duplicate key |
| `config_loader.py:56-58` | an `!include` outside the project | built in W3 (T11) |
| `config_loader.py:141-211` | judges content: structure, renamed keys, source; only part of the rules | #76 (moves to `check_recipe`) |
| `data_wrangler.py:60-61` | an empty `wrangling` of any shape means "no steps" | #76 (S06) |
| `data_wrangler.py:132-147` | six spellings of the column selector, guessed and written back into the step | #76 (ST03). 14 steps in 10 recipe files rely on it today. No ADR decided the aliases (ADR-034 is the diagnostic message) |
| `data_wrangler.py:193-196`, `cleaning/core.py:320,349` | the entity keys put first and protected by `keep_columns` and `drop_columns` | #78 (DEC26, DEC37) |
| `cleaning/core.py:126`, `reshaping/core.py:202,205` | `rename` reads `target_column`; `split_column` reads `source`, `target_column`, `separator` | #76, #78 (ST03; section 8 RG2) |
| `ingestion/sanitizer.py`, `ingestor.py:169-178` | a hidden strip and 14 null texts on every text column; types `categorical`/`string` cast to String, others not cast | #78 (DEC27, DEC28) |
| `ingestor.py:80-92,107` | fuzzy file search by dataset name; `fields` alias | #76 |
| `metadata_validator.py:21-37,118` | type aliases; `source_name` | #76 |
| `orchestrator.py:59-62` | `final_contract` as a list skipped; missing columns printed | removed with `final_contract` (DEC23) |
| `orchestrator.py:151-157` | a repeated schema id replaces the first | #76 (S02) |
| `orchestrator.py:173,214-216,198-206,224` | bare ingredient; first join as fallback; all schemas as ingredients | #76 (J04) |
| `table_keys.py:90`, `orchestrator.py` (Path A) | a schema's own tier-2 ignored | #77 |
| `home_theater.py:1119,903` | group label falls back to `description`; reads `info.display_name` | #78 |
| `blueprint_mapper.py:76-77` | node label from `display_name`, `sub_category`, or `description[:35]` | #78 |
| `plot_config_resolver.py:234-236` | non-canonical spec keys moved to `_meta` and kept | #76 (PS01); `_meta` is retired and replaced by declared keys (`comment`, `taxonomy`); ADR-083 sections 2 and 6 to amend |
| `bootstrapper.py:154`, `scaffolder.py:182`, `create_data_analysis_recipe.py:177`, `blueprint_handlers.py:2670` | write `display_name` / `name` | #78 |
| `app/modules/renamed_keys.py:20` | names a data-lookup choice `manifest_paths` that does not exist | with the next change of that file |

## 17. Tests that come out of this file (written first; they fail on today's code)

- One small invalid recipe per row of section 11: HOME refuses it, Blueprint reports it, the message holds the fix. A shared helper builds a minimal valid recipe so each test changes one thing.
- One test per row of section 12: the old form is refused and the message names the new one.
- One test per row of section 16: the tolerated form is now refused (mutation check: put the tolerance back and the test fails).
- Every shipped recipe of every kind in section 3 passes `check_recipe` with zero errors and zero advice (the retest scenarios with exactly their one planned fault). It replaces the recipe-folder test, the template test and the hygiene test, which become views of the same check.
- Shape tests (`TEST-SHAPES-1`): the shipped recipes as fixtures for no join, no key, another key name, no population table, long format.
- **Golden baseline (DEC43):** the content hash of every collection and every plot's data of every shipped recipe is recorded before any change; after each step every difference is listed. Run A must change none; run B changes only what is listed and shown to Eve.
- **Registries (section 8):** AR2 to AR6, the plotnine argument test, and the three new ones: prefix equals the `polars` field; every `polars_` action equals the direct Polars call (probe frame); no behaviour default other than the Polars default; no registered action name as a string outside the registry and the constants module (R4).
- **Container forms (5):** one test per refused form (a list where a dictionary belongs and the reverse, a bare string field, a flat `steps`, a wrapper key); a duplicate key is found by the loader; a removed `final_contract` is refused with the `polars_select` correction; after migration the plots that used a contract still render.
- **Order and ids (5, 7.5):** groups and plots keep their tab order; the hash changes when the order of steps changes and does not change when an `id` or a `comment` changes; a repeated or non-text `id` is refused; an app-inserted step has an `audit_` id; the copy minus the marked steps equals the original; a scan test requires `sort_keys=False` for every `yaml.dump` and `safe_dump` of non-test code.
- **Messages with the correction (5.1):** for each container-form check the message contains the generated corrected text; HOME's gate, Blueprint's Validate and the import screen show the same message.
- **Types and missing values (7.3, 7.4):** a table of declared dtype to resulting dtype through the ingestor for every dtype of the allow-list (the probe test pinned to the installed Polars); `2022.0` into `Int64` fails and names the value; each refused old name gives its message; `null_values` and `strip` are applied before the cast, in the defined order; a missing `null_values` or `strip` or `type` is refused; the migration writes today's 14 texts and no table changes.
- **Format version:** one test per V01 to V04; every shipped recipe, template, gallery example, written recipe and forked recipe carries `spec_version: 1`; `effective_run.yaml` records it.
- **Engine keys (DEC50 to DEC57):** the old shapes are refused with the key, the new form and the tool (S06, J07, P04, P01, G01, PD02); an unknown engine value is refused at every level with the decided words (T06); a step in a block of another engine is refused (EN02); every registered name has an engine (EN03); the code chooses the entry by the value (stand-in engines in the tests); the keys: a changed tier engine changes that tier's key and the keys after it, a changed plot engine changes no table key, the cache version is 5; the export record holds the engines; each of these fails when the new behaviour is switched off (break-once).
- **Migration tool:** a format-0 recipe (from the git history of the ST22 recipe) becomes a recipe that passes the checker with advices only; run A changes no table hash; running it twice changes nothing; every `#` comment is kept; the list of manual steps is printed.
- **Comments:** a recipe with `#` comments passes untouched; every writer (Blueprint save, bootstrapper, scaffolder, the migration) keeps the comments of a fragment it edits.
- **Security (section 15):** attack tests for the formula check at every site, `!include` outside the folder, a path outside the allowed roots, zip-slip and `report.qmd` (HOME session).
- **Gallery protection:** the committed `gallery_index.json` equals the index rebuilt from the bundles; a bundle written by `GalleryManager.submit_example` passes the checker; every bundle renders its preview through the app path; every taxonomy term is in the vocabulary; the tag strip of each `example_meta.md` equals `taxonomy`.
- The tests that encode superseded behaviour are listed first (`TEST-ADAPT-1`): `test_empty_wrangling_is_valid` (`wrangling: []`), `test_tiered_steps_is_valid` and the other tests with inline recipes (no engines), the template and folder tests, the tests of `keep_columns`, `drop_columns`, `final_contract` and the sanitiser.

## 18. Errors from a data-science point of view (not format errors)

The format makes a recipe readable and checkable; it does not make it right. Eve's rule: those errors are fixed, not documented.

| Recipe | Known errors | Status |
|---|---|---|
| `1_test_data_ST22_dummy` | R1 `ST22_Anchor` joins two long tables (617 rows for 42 samples, `virulence_count` wrong for 18); R2 samples with only unknown phenotypes scored 0 (4 of 42); R3 the MLST plot shows 33 of 42 samples without saying so; R4 `virulence_variants` unreadable (16 panels) and coloured by a constant of the resistance table | agreed 2026-11-12; issues #67, #69, #70; task `RECIPE-ST22-FIX-1`; done **before** the ST22 descriptions are finalised, so they describe the corrected tables |
| the other pipelines (Abromics, `demo_abromics`, `figshare_integration`, `stress_test_master`, `2_` and `3_` ST22) | not reviewed one by one: Abromics was scanned (its one row-multiplying join, MLST by VirulenceFinder, is one-to-many and expected) but its plots were not looked at | a data-scientist pass per recipe (grain, joins and row counts, missing values, every picture) as part of its migration, #78 |
| templates, retest, gallery, transformer test recipes | not reviewed | gallery: every preview is looked at when regenerated; test recipes: their tests have raw-file oracles |

What the checker can catch of these (structure only): an ignored key (#66), an unknown parameter, a join that multiplies rows (#68, an advice with rows before and after). It cannot decide that a score of 0 for "unknown" is wrong; that stays the data scientist's review. A new risk of the same kind, now visible: the text `NA` read as a missing value in an identifier column (7.3).
