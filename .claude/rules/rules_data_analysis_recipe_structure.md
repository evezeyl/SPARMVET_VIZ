---
trigger: always_on
deps:
  provides: [rule:canonical_steps_syntax, rule:directory_taxonomy, rule:analysis_groups_structure, rule:final_contract]
  documents: [libs/transformer/src/transformer/data_assembler.py, app/handlers/home_theater.py, libs/utils/src/utils/recipe_spec.yaml, libs/utils/src/utils/recipe_check.py]
  consumed_by: [.claude/rules/rules_agent_role_bioscientist.md, docs/appendix/data_analysis_recipe_structure.yaml, .claude/knowledge/dependency_index.md]
---

# Data analysis recipe Structural Standard (rules_data_analysis_recipe_structure.md)

**Authority:** Defines the structural organization and explicit layout requirements for all data and plotting data analysis recipes.

## 1. Basename Mirroring Mandate (Keyword & Complexity Trigger)

To maintain modularity and prevent YAML bloat, **high-complexity data analysis recipes** (e.g., Master Pipelines) MUST separate their logical components into individual YAML snippet files via the `!include` constructor.

- **The Rule**: A main data analysis recipe file (e.g., `main.yaml`) MUST organize its `!include` components within a directory matching its exact basename (e.g., a `main/` directory located at same level as `main.yaml`).
- **Complexity Trigger**: For small or "Single-Task" data analysis recipes, inline logic is permitted to avoid overhead. However, any data analysis recipe exceeding ~150 lines or involving more than 3 data sources MUST transition to the Mirrored Directory standard.

## 2. Directory Taxonomy (Keyword-Driven Organization)

When decomposition is triggered, components must be strictly categorized into subdirectories based on their logical keywords. Specifically:

- `input_fields/`: Defines raw incoming schemas.
- `wrangling/`: Defines all Transformation (`tier1`, `tier2`) operations for individual data sources, a `tier1` file holds `steps` (and an optional `data_engine`) and is included as `tier1: !include <file>`; a file of tier 2 or 3 holds one whole named place (`ui_label`, `from`, `steps`) and is included as `tier2: {<id>: !include <file>}` (D-0250, D-1452).
- `assembly/`: Defines the join steps (the `steps` of a tier, included as `tier1: !include <file>`) for joining multiple ingredients into a collection. One file per join block, named `<join id>_assembly.yaml` (e.g., `AMR_Profile_Joint_assembly.yaml`). Top-level data analysis recipe key: `joins:`.
- `plots/`: Contains the plot entries of `analysis_groups` that are written in their own file. Each file contains the whole plot entry (there is no `spec:` key; D-0237, D-0252).

There is no `output_fields/` folder: `output_fields` and `final_contract` are removed (D-0034; section 5).

## 3. Structural Authority Reference

The file `testing/recipes/1_test_data_ST22_dummy.yaml` serves as the official structural standard.

- Any adaptations made to the `1_test_data_ST22_dummy.yaml` template logic or subdirectory groupings MUST be immediately reflected back into this rulebook to remain the authoritative requirement for the entire system.

## 4. Documentation & Appendix Mandate

- **User Documentation Sync**: Any changes made to the structure of data analysis recipes MUST be immediately reflected in the appropriate library READMEs and user-facing `.qmd` documentation files.
- **Standalone Appendix Registry**: The YAML data analysis recipe structure must be physically maintained as a standalone reference file located at `docs/appendix/data_analysis_recipe_structure.yaml`. If any changes are implemented regarding how data analysis recipes are used, grouped, or structured, this appendix file must be updated to serve as the external user-facing source of truth.

## 5. The published columns (the last `polars_select`)
- **The Protocol**: `final_contract` and the schema's `output_fields` are removed (D-0034, DEC23; built: the checker refuses both with the replacement named). The published columns of a collection are the last step of its tier 1, a plain `polars_select` (or `polars_drop`), so every column change is a visible step and the column order is the order of the list. A column has one name: give a made column its short name in the step that makes it, and when the name is not enough write an explanation in `column_descriptions: {column: sentence}` on that step (for a column of a file: `description` of its field). A joined table takes no `labels`.
- **The Effect**: A column that the last `polars_select` does not name is not in the table.
- **Developer Rule**: Always check the last `polars_select` of the tier if a newly created column is missing from the output TSV/Parquet.

## 6. Biological Typing & Discrete Plotting
- **The Protocol**: To ensure Plotnine correctly renders discrete scales (e.g., for Year, Sequence Type), columns MUST be cast to appropriate types in the assembly steps.
- **The Rule**: Numeric values used as categories (integer years) MUST be cast to `Int64` or `String` (the Polars names; `int` and `string` are refused) in the Tier 2 assembly to prevent continuous-scale stretching in visualizations.

---

## 7. Canonical steps syntax (STRICT — No Shorthand)

**ALL** wrangling and assembly steps MUST use the canonical `action:` key format, with the registered action names (`polars_<name>`, `modif_<name>`, `step_<name>`; D-0036). Shorthand formats (using the action name as the YAML key, e.g., `- join: {...}`, `- mutate: [...]`, `- sort: [...]`) are refused by the checker (ST01), and an old action name without its prefix is refused with the new name (ST02).

### ✅ Canonical (ONLY valid format)

```yaml
tier1:
  steps:
    - action: polars_with_columns
      named_exprs:
        predicted_phenotype_clean: pl.col('predicted_phenotype').str.strip_chars().str.to_lowercase()
    - action: polars_join
      right_ingredient: metadata_schema
      'on': [sample_id]
      how: left
      maintain_order: left_right
    - action: polars_cast
      columns: [Year]
      dtype: String
    - action: polars_sort
      by: [Year, Source, Country]
      maintain_order: true
```

### ❌ Forbidden shorthand (silently broken)

<!-- example: refused ST01 -->
```yaml
# ALL OF THESE ARE FORBIDDEN:
tier1:
  steps:
    - mutate:
        - col: "expr"        # WRONG — engine never sees 'action' key
    - join:
        dataset_id: foo      # WRONG — must be 'right_ingredient', not 'dataset_id'
        on: sample_id        # WRONG — 'on' is YAML boolean True, must be quoted 'on'
    - sort:
        - Year               # WRONG — shorthand, no 'action' key
```

### Key-specific rules

| Step list concept | Canonical key | FORBIDDEN alias |
|---|---|---|
| Join right-side dataset | `right_ingredient` | `dataset_id` |
| Join column (symmetric) | `'on'` (quoted!) | `on` (unquoted — YAML parses as boolean `True`) |
| Add or compute a column | `action: polars_with_columns`, `named_exprs: {column: expression}` | the old `action: mutate` (refused with the new name) |
| Cast a column type | `action: polars_cast`, `columns`, `dtype` | `action: polars_with_columns` with `pl.col().cast()` inline |

### YAML Boolean Trap

The key `on` is a **YAML reserved word** that is silently parsed as boolean `True`. **Always quote it**: `'on': sample_id`.

**Engine resilience (defensive fallback — not a license to omit quotes):**
`DataAssembler` (`data_assembler.py`, the join step) recovers from unquoted `on:` via key-chain fallback:

```python
join_key = (step.get("on") or          # correct (quoted 'on' → string key)
            step.get("left_on") or
            step.get("on_column") or
            step.get(True))             # fallback: unquoted 'on' → boolean True key
```

After the load, `_normalise_yaml_boolean_keys` (`libs/utils/src/utils/config_loader.py`) turns an unquoted `on:` (the key `True`) into `'on'` and prints a warning that names the recipe. The assembler fallback above stays as a second net, and the recipe check reads `step.get("on", step.get(True))` (`libs/utils/src/utils/join_keys.py`, `recipe_check.py`). The editor of recipe text (`utils.recipe_edit`) edits the text and keeps a quoted `'on'` as it is (`libs/utils/tests/test_recipe_edit.py`).

**Rule:** Always quote in data analysis recipe YAML (`'on': sample_id`). The fallback is a safety net, not the intended path.

---

## 8. `analysis_groups` Structure (Data analysis recipe-Driven Home Theater)

Root-level `plots:` is refused by the loader with an error that says to use `analysis_groups:`; declare all plots inside `analysis_groups:`.

The `analysis_groups` top-level key defines the groups and plots rendered in the Home Theater (Phase 21-B). **This is the ONLY authoring format for plots.**

```yaml
analysis_groups:
  quality:                            # the group id: free text (PROVISIONAL, see below)
    ui_label: "Human-readable group name"
    plots:
      reads_per_country:              # the plot id: snake_case with letters (the Nordic ones too), hyphen allowed (D-1344); unique within this recipe (D-0771)
        ui_label: "Human-readable plot name"
        # the plot content is written here (from, mapping, layers, ...), or the WHOLE entry is in a file:
      other_plot: !include my_recipe/plots/other_plot.yaml
```

**Rules:**
- `plot_id` must be snake_case (Latin letters with accents, the Nordic ones too, in small letters, digits, underscore, and hyphen; P03; D-1279, D-1286, D-1344: a hyphen is allowed in the interim, a space and a capital are refused, the first character is a letter) and **unique within its recipe** (P07). Two recipes may use the same plot ids, and a plot may be reused between recipes; each plot is read from its own recipe and its own table (D-0771, D-1168; D-0534 is replaced). The stored files carry the recipe id, so they never mix (`rules_data_engine.md` section 1, built). There is no check across the recipes of a folder: the set check X5 (`check_recipe_set`) is removed (built 2026-12-11, task PLOT-ID-RULE-CONFLICT); the Gallery keeps two examples with the same plot id. HOME registers one plot output per plot id, and each output draws the plot of the recipe open now (`app/handlers/home_theater.py`, `_make_group_plot_handler`: `active_cfg()` is read when it draws; read in the code, not run in a browser). Tests: `app/tests/test_stored_files_per_recipe.py` (the stored and audit tables, HOME's audited plot table), `app/tests/test_same_plot_id_two_recipes.py` (the export). The Reshuffle seed pins are set aside with the audit steps when the view moves to another recipe, main data or session, and are given back when it returns (`app/modules/steps_aside.py`).
- The same `plot_id` written in two groups of ONE recipe is refused by the recipe check, code P07 (built 2026-11-22; wording PROVISIONAL): one plain line names the id and both groups. `info.audit_of` (the id of the original, written by the app in the audit recipe of an export; value checked by I04; a Gallery example may not carry it, GP07) changes no check of plot ids: the audit recipe keeps the plot ids of its original, which is no clash (D-0771).
- `group_id` (the dict key) is free text, as the recipe writes it (D-1305, 2026-12-13: it replaces D-1286 for group ids only; table, join, plot and recipe ids stay of the portable set, and every `ui_label` is free text). Spaces, emoji and punctuation are allowed; only a character no file name may hold, a trailing space or dot, a Windows reserved name and a length over the limits are refused (N01), and two group ids that differ only by capitals or the Unicode form (N02). The id of every element of the page is made from it by `utils.portable_names.ascii_token` (`_bid` in `home_theater.py`: ASCII, one to one, the user never sees it); the visible label keeps every character. (Updates ADR-036.)
- Each plot entry written as `!include` points to a file in `plots/` subdirectory.
- The included plot file holds the whole plot entry (`ui_label`, `from`, `mapping`, `layers`, ...) and no wrapper key; there is no `spec:` key (D-0237, D-0252; built: `spec` is refused, P01).

### Visible labels (icons & emoji are encouraged)

The visible name of a group or a plot comes from ONE key, `ui_label` (D-0253, D-0409; required on a group and on a plot entry; the recipe check refuses a group or a plot without it). There is no fallback: the app invents no name (no `description`, no id in title case). The same `ui_label` is the tab in HOME, the list entry in the dialogs and the heading in the export report (a group is a `##` heading, a plot a `###`). The recipe's own name is `info.ui_label` (optional, with an advice when it is missing: the file name is shown then; D-0410, D-0470); the HOME banner shows it and reads nothing else of `info`.

All of them preserve any unicode, including emoji and CJK. Data Analysis Recipe authors can use any icons in `ui_label:` to make the UI friendly. Example:

```yaml
analysis_groups:
  Cat 🐱:                              # Internal id auto-sanitised to "cat"
    ui_label: "🐱 Cat"                 # ← Tab shows "🐱 Cat"
    description: The boss's favourites
    plots:
      miaou: !include cat/miaou.yaml   # plot_id stays snake_case (unique-id contract); the file holds the whole entry, e.g. ui_label: "Miaou 🐱" (Tab shows "Miaou 🐱")
```

Reserve `description:` for longer prose; use `ui_label:` for short emoji-rich tab text. The report uses the same `ui_label` as the tab (D-0409; `ui_title` is removed). The figure text (axis names, legend names, figure title) is written only in the `labs` layer (D-0253).

### Plot spec file structure (`plots/<plot_id>.yaml`)

`factory_id` is refused by the recipe check (P01, unknown key; D-1222).

Plot specs use a grammar-of-graphics format (ADR-083): explicit `geom_*` layers in `layers:`, all aesthetics in a `mapping:` block.

```yaml
ui_label: "Plot name"            # Required — the short name of the tab
from: AMR_Profile_Joint          # Required — a table, a joined table or a named place of the recipe
mapping:
  x: Year                        # Aesthetic mapping — a column of the table named by from:
  fill: Multiresistant           # Optional
  facet_by: Country              # Optional — triggers facet_wrap(~<column>)
theme: modif_theme_light         # Optional — must be a registered theme component
layers:
  - name: plotnine_geom_bar      # Primary geom — always first. See registered components.
    params: {}
  - name: modif_position_dodge   # For side-by-side bars
    params: {}
  - name: plotnine_labs
    params:
      title: "Plot Title"
      fill: "Legend Label"
      x: "X Axis Label"
```

Common primary geoms: `plotnine_geom_bar`, `plotnine_geom_col` (needs `y`), `plotnine_geom_point`, `plotnine_geom_tile`, `plotnine_geom_boxplot`, `plotnine_geom_violin`. See `libs/viz_factory/src/viz_factory/geoms/` for the full registered list.

**`position`, `labels`, and `color`/`fill` scales as flat keys are NOT supported.** They are written in `layers:`, as named layers or in the `params` of a geom. A plot only draws: it holds no steps (F06). See registered components in `libs/viz_factory/src/viz_factory/`.

---

## 9. Authorized Data Types for `input_fields`

`type` is required on every field and is a Polars dtype that a text file can hold, written with its Polars name (`String`, `Categorical`, `Int64`, `Float64`, `Boolean`, ...); the declared dtype is given to the reader, which fails strictly and names the value (D-0035, D-0057; built, check FD02). `String` and `Categorical` are both valid types (D-0057). The old names `categorical`, `utf8`, `string`, `character`, `numeric`, `integer`, `int`, `i64`, `float` are refused with the replacement named. For `categorical` the check gives three suggestions: `String` for a category with no order, `Enum` with `categories:` when the order has a meaning, and `Categorical`, also accepted (the levels then follow the order of the rows in the file). The migration tool does not choose for `categorical`: it leaves the word and says that a person must choose (D-0057).

**Empty cells (D-1855):** an empty cell means "no value" only when `null_values` names the empty text `""` (of the table, or of the field, whose list takes the place of the table's). Problem: the reader decided it on its own, and nothing in the recipe said so. It protects: the app never decides what empty means. The shipped recipes, the Gallery and the recipes the app writes name it.

**Dates and times:** every `Date`, `Datetime` and `Time` field states its `format` (for example `%Y-%m-%d`, `%d/%m/%Y`); nothing is guessed (item 409; check FD07).

**Decimals:** a `Decimal` field states `scale`, the digits kept after the point (check FD08). A value with more digits is refused by name when the file is read; the app rounds nothing (item 417).

**Primary key rule:** the sample id is a `String` or a `Categorical`, never another type: a number gives join and type problems (it loses leading zeros, and type-parity mismatches in `polars_join` steps), and a date, a Boolean or an `Enum` is not a name either. The checker refuses every other type on a field marked `is_entity_id` (code E03; D-0067, D-0225).

---

## 10. `plot_defaults` Block (ADR-081, BP-COLOR-3, VIZFAC-PLOT-CASCADE-1)

Design: the allowed keys, their values, the removed keys and the refusals PD01 and PD02: `.claude/design/recipe_format_spec.md` section 7.8; the palette, the theme, the cascade and the built-in palettes: `.claude/design/plot_config_cascade.md` sections 3, 5 and 6. The rule for agents that stays here:

Deployment palettes are defined in `config/palettes.yaml` and loaded by `bootloader.get_palettes()` at startup. See that file's header for the format. Agents MUST NOT assume a deployment palette name exists unless `config/palettes.yaml` has been inspected.

---

## 11. Data analysis recipe Load Errors (ADR-087; the HOME gate: ADR-107, which supersedes ADR-094 on it)

Design: HOME's recipe gate (the structure checked once at start, the data checked when the user chooses a recipe, a missing file waits and is named, a wrong file is refused as a FILE, an empty table is valid, names too long for Windows, a plot that cannot be drawn, the empty choice, a named default with a bug, the two recheck paths, BLUEPRINT's Validate, the contact, no recipe open): `.claude/design/spaces/HOME.md` section 3; the loader and the shared build: `.claude/design/data_engine.md` sections 8, 9 and 11; the check codes: `.claude/design/recipe_format_spec.md` sections 11 and 14. Rules for agents that stay here (section 11b):

- Command-line scripts and audits catch load problems directly, print the block and exit
  non-zero themselves — unchanged.
- To check a data analysis recipe without loading it into the app, use
  `validate_data_analysis_recipe()` (`app/shared/gate.py`; pass `name_check=name_problem` of `app/modules/name_budget.py` to judge the length of the stored names as HOME does: `app/tests/test_gate_equality.py` finds a caller in `app/` or `assets/` that forgets it).

Design (the data check `validate_data_analysis_recipe_data` and its tests, where a recipe fails, a dataset that cannot be loaded raises `IngestionError`): `.claude/design/data_engine.md` sections 8, 9 and 11.


## 12. The `id:` key equals the file name (ADR-092)

The file name without `.yaml` is the data analysis recipe id (selector, cache keys, sessions, export). The top-level `id:` key of the file marks the root of a data analysis recipe and is shown in the Pipeline Audit panel, so it MUST equal the file name. `validate_data_analysis_recipe()` reports a difference; `app/tests/test_data_analysis_recipe_validator.py` checks every shipped data analysis recipe and template. There is no top-level `type:` key (removed, issue evezeyl/SPARMVET_VIZ#29); describe the data analysis recipe under `info:`. The one key of `info` the app writes is `info.audit_of` (the id of the original, in an audit recipe; I04; `recipe_format_spec.md` section 7.1).

---

## 13. The completion of the ids and its `completion` block (D-0572 to D-0599, D-0613; built 2026-11-24, PROVISIONAL form)
Design: the completion of the ids, who takes part, the log, what is never done, the exception of a repeated metadata id: `.claude/design/data_engine.md` section 3; `.claude/design/data_matching.md` sections 1 and 7. The rules for recipe authors stay here:

- **The block (required, E04 to E07):** every table that takes part states `completion: {marker: <column name>, meaning: <a sentence>}` (D-0574, D-0586: "A : required meaning"; the owner's words of 2026-11-24: one marker pattern for every table, `<table>_not_in_original_data`, the metadata included; `meaning` is a free sentence of the recipe maker about the table, refused when missing or blank (E05) and never judged; the app's own words for an added line are `missing in original table`). The recipe never records how many lines were added. The marker is not a zero: a count, a sum or a stamp of the recipe sees an added line, so the recipe says what it means; the marker column is kept (D-0586), and a `polars_select` that lists a fixed set of columns drops it unless it lists it.
- **Recipes do not start from the metadata (D-0586, D-0633; built 2026-11-25, check J16, the message wording PROVISIONAL):** a joined table that brings in the metadata (`metadata_schema`) has the data table first (the first ingredient) and joins the metadata onto it with `polars_join`, `how: left`, in tier 1. The recipe check refuses (J16) a join whose first ingredient is the metadata while a data table is joined onto it, and a join step with the metadata that is not `polars_join` with `how: left` (an inner, full, right, semi, anti or cross join, no `how`, the as-of join, the join on conditions). Not affected: a look-up join (a table of `additional_datasets_schemas`) and a table made from the metadata alone or with a look-up only (no data table). A metadata join outside tier 1 is refused by ST05. The audit copy is a recipe and inherits the rule. The shipped recipes, the Gallery bundles and the templates pass it (`app/tests/test_metadata_join_rule.py`).

## 14. The metadata is declared only when the recipe has another table (D-0636; built 2026-11-25, PROVISIONAL wording)

A recipe cannot have a metadata table unless it has at least two tables. When a recipe has another table of data, its metadata is declared as the metadata (`metadata_schema`, the reserved id), and a join that brings it in starts from a data table with a left join in tier 1 (J16). The recipe check refuses `metadata_schema` declared when `data_schemas` is empty (code S10): a recipe with a single table declares it under `data_schemas`. A recipe with the metadata and only look-up tables (`additional_datasets_schemas`) is refused too (D-0637). The check cannot recognise an ordinary data table that is really the metadata: that half is a rule for the recipe maker (`figshare_integration` held its metadata as the data table `fg_metadata` until 2026-11-25). A joined table that lists the metadata among its ingredients but has no step in tier 1 that joins it is refused (code J17, D-0637; the message wording PROVISIONAL): join it with a left join from the data table, or remove it from the ingredients. A metadata table that is declared when no joined table lists it among its ingredients is refused too (code S11, D-0773, built 2026-12-01; it supersedes the "NOT decided" that stood here; the message wording PROVISIONAL): the metadata then adds nothing to any table. The check is on the recipe as written, so BLUEPRINT may hold such a recipe while it is being built; only HOME's gate applies S11 (`check_recipe(..., home_gate=True)`); the generic check, the Bootstrapper and BLUEPRINT's Validate do not. The metadata is not an audit place (D-0632): nothing is written there by an audit step or by "remove from all the data".

**The metadata names its id column** (D-1878; S13, the message wording PROVISIONAL). Problem: an uploaded metadata file could not be checked and was taken with a line saying so. A field of `metadata_schema` has `is_entity_id: true`. Data tables and look-up tables without an id column stay allowed; their linking column is compared with an uploaded metadata file (D-1912). It protects: metadata that cannot be matched as the recipe means it does not enter a result.

## 15. The version of the recipe and of its guide (Eve, 2026-12-23, item 332; D-1695, D-1663)

**Keeping a recipe guide up to date.** Why: people read the guide to understand the figures, so a guide that describes old steps misleads them. Rule: when you change what a step does, read the recipe's guide (`<recipe id>_guide.md`) and correct it. When `info.version` changes, change the version on the guide's first line. A reason the recipe does not give is written 'no justification given'. Example: you change a filter from identity above 90 to above 95, so the guide must say 95. The form of the guide: `.claude/design/spaces/HOME.md` section 3. The recipe never names the guide.

**Testing before "Do" and "Do not do" (D-2084, D-2085).** Why: a use that nobody ran can give a false figure, and a missing warning looks like safety. Rule: write under "Do" and "Do not do" only steps that were run, by the procedure in `docs/user_guide/good_practice_recipes.qmd` ("Test your recipe").

The version of the recipe (`info.version`) and the version named in the first line of its guide must match. When you correct the guide, raise the version and update that line; when you change the version, update that line too. Purpose: a reader trusts a guide only when it describes the recipe as it is. The app only compares the two and says when they differ; it never writes either (D-1663).

**Advices of the recipe check (Eve, 2026-12-23).** Purpose: a reader of a figure must not be surprised by something the recipe maker was told and the reader was not. Context: the recipe check gives advices (for example S12, J13); BLUEPRINT shows them, HOME shows none. Rule: correct what an advice names, or explain it in the guide of the recipe.
