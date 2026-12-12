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
- `wrangling/`: Defines all Transformation (`tier1`, `tier2`) operations for individual data sources, one file per tier; a tier file holds `steps` (and an optional `data_engine`) and is included as `tier1: !include <file>` (D-0250).
- `join/`: Defines the join steps (the `steps` of a tier, included as `tier1: !include <file>`) for joining multiple ingredients into a collection. One file per join block (e.g., `AMR_Profile_Joint.yaml`). Top-level data analysis recipe key: `joins:`.
- `plots/`: Contains the plot entries of `analysis_groups` that are written in their own file. Each file contains the whole plot entry (there is no `spec:` key; D-0237, D-0252).

There is no `output_fields/` folder: `output_fields` and `final_contract` are removed (D-0034; section 5).

## 3. Structural Authority Reference

The file `testing/recipes/1_test_data_ST22_dummy.yaml` serves as the official structural standard.

- Any adaptations made to the `1_test_data_ST22_dummy.yaml` template logic or subdirectory groupings MUST be immediately reflected back into this rulebook to remain the authoritative requirement for the entire system.

## 4. Documentation & Appendix Mandate

- **User Documentation Sync**: Any changes made to the structure of data analysis recipes MUST be immediately reflected in the appropriate library READMEs and user-facing `.qmd` documentation files.
- **Standalone Appendix Registry**: The YAML data analysis recipe structure must be physically maintained as a standalone reference file located at `docs/appendix/data_analysis_recipe_structure.yaml`. If any changes are implemented regarding how data analysis recipes are used, grouped, or structured, this appendix file must be updated to serve as the external user-facing source of truth.

## 5. The published columns (the last `polars_select`)
- **The Protocol**: `final_contract` and the schema's `output_fields` are removed (D-0034, DEC23; built: the checker refuses both with the replacement named). The published columns of a collection are the last step of its tier 1, a plain `polars_select` (or `polars_drop`), so every column change is a visible step and the column order is the order of the list. Display names of computed columns go in a `labels: {column: text}` mapping on the collection.
- **The Effect**: A column that the last `polars_select` does not name is not in the table.
- **Developer Rule**: Always check the last `polars_select` of the tier if a newly created column is missing from the output TSV/Parquet.

## 6. Biological Typing & Discrete Plotting
- **The Protocol**: To ensure Plotnine correctly renders discrete scales (e.g., for Year, Sequence Type), columns MUST be cast to appropriate types in the assembly steps.
- **The Rule**: Numeric values used as categories (integer years) MUST be cast to `int` or `string` in the Tier 2 assembly to prevent continuous-scale stretching in visualizations.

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

```yaml
# ALL OF THESE ARE FORBIDDEN:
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
`DataAssembler` (`data_assembler.py:249-252`) recovers from unquoted `on:` via key-chain fallback:

```python
join_key = (step.get("on") or          # correct (quoted 'on' → string key)
            step.get("left_on") or
            step.get("on_column") or
            step.get(True))             # fallback: unquoted 'on' → boolean True key
```

`ConfigManager` uses `yaml.SafeLoader` with **no custom resolver** for the boolean trap — prevention is not handled at load time. The fallback in the assembler catches the most common failure mode, but:
- `parse_join_step` in `join_designer.py` (Blueprint save path) applies the same guard: `step.get("on", step.get(True))`.
- The **serialization path** (writing a dict back to YAML via `yaml.dump`) will emit `'on': value` correctly only if the key is already the string `"on"` — `yaml.dump` does NOT automatically quote YAML reserved words when the key comes from a Python string. Safe as long as `build_join_step` is used (it emits the string key `"on"`).
- **Risk for the join Save path** (`_serialise_component_for_save`, not yet implemented): the serializer MUST explicitly quote the `on` key in the output YAML (e.g., via a custom representer or manual string quoting). Failure to do so will produce a data analysis recipe that reloads with `True` as the key; the assembler fallback will recover, but the data analysis recipe will be non-human-readable and flagged as malformed.

**Rule:** Always quote in data analysis recipe YAML (`'on': sample_id`). The fallback is a safety net, not the intended path.

---

## 8. `analysis_groups` Structure (Data analysis recipe-Driven Home Theater)

> **REMOVED (LEGACY-FLAT-PLOTS-1, Phase 34, 2026-05-22):** Root-level `plots:` is now a `ConfigurationError`.
> ConfigManager raises a fatal error if a data analysis recipe contains `plots:` at the root. Declare all plots inside `analysis_groups:` exclusively.
> Migration: move all plot specs from root `plots:` into an `analysis_groups:` block.
> **Tombstone expires:** Phase 36 (delete this block after two phases)

The `analysis_groups` top-level key defines the groups and plots rendered in the Home Theater (Phase 21-B). **This is the ONLY authoring format for plots.**

```yaml
analysis_groups:
  <group_id>:                         # Snake_case, no spaces
    ui_label: "Human-readable group name"
    plots:
      <plot_id>:                      # Snake_case; unique within this recipe (D-0771: two recipes may use the same ids)
        ui_label: "Human-readable plot name"
        # the plot content is written here (target_dataset, mapping, layers, ...), or the WHOLE entry is in a file:
      <other_plot_id>: !include <basename>/<subdir>/<other_plot_id>.yaml
```

**Rules:**
- `plot_id` must be snake_case (ASCII identifier — letters, digits, underscore) and **unique within its recipe** (P07). Two recipes may use the same plot ids, and a plot may be reused between recipes; each plot is read from its own recipe and its own table (D-0771, D-1168; D-0534 is replaced). The stored files carry the recipe id, so they never mix (`rules_data_engine.md` section 1, built). There is no check across the recipes of a folder: the set check X5 (`check_recipe_set`) is removed (built 2026-12-11, task PLOT-ID-RULE-CONFLICT); the Gallery keeps two examples with the same plot id. HOME registers one plot output per plot id, and each output draws the plot of the recipe open now (`app/handlers/home_theater.py`, `_make_group_plot_handler`: `active_cfg()` is read when it draws; read in the code, not run in a browser). Tests: `app/tests/test_stored_files_per_recipe.py` (the stored and audit tables, HOME's audited plot table), `app/tests/test_same_plot_id_two_recipes.py` (the export). A known gap: the Reshuffle seed pin of a plot is kept in the view by plot id across a change of recipe (`.claude/design/current_limits.md`).
- The same `plot_id` written in two groups of ONE recipe is refused by the recipe check, code P07 (built 2026-11-22; wording PROVISIONAL): one plain line names the id and both groups. `info.audit_of` (the id of the original, written by the app in the audit recipe of an export; value checked by I04; a Gallery example may not carry it, GP07) changes no check of plot ids: the audit recipe keeps the plot ids of its original, which is no clash (D-0771).
- `group_id` (the dict key) is auto-sanitised to a Shiny-safe internal ID via `_safe_id()`. **Spaces, emoji, and punctuation are allowed** — they're stripped from the internal ID but preserved verbatim in the visible label. (Updates ADR-036: previously hardcoded sanitisation; now general regex sanitisation.)
- Each plot entry written as `!include` points to a file in `plots/` subdirectory.
- The included plot file holds the whole plot entry (`ui_label`, `target_dataset`, `mapping`, `layers`, ...) and no wrapper key; there is no `spec:` key (D-0237, D-0252; built: `spec` is refused, P01).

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

> **DEPRECATED (ADR-083, 2026-05-20):** `factory_id` shorthand (e.g. `factory_id: bar_logic`) is removed.
> Use explicit `geom_*` layers in `layers:` and all aesthetics under `mapping:` (see canonical format below).
> Engine raises `PipelineError` when `factory_id` is present. Migration: `assets/scripts/migrate_plot_specs.py --apply`.
> **Removal task:** BP-PLOT-LEGACY-REMOVE-1

Plot specs use a grammar-of-graphics format (ADR-083): explicit `geom_*` layers in `layers:`, all aesthetics in a `mapping:` block.

```yaml
ui_label: "Plot name"            # Required — the short name of the tab
target_dataset: <join_id>        # Must match a joins key
mapping:
  x: <column>                    # Aesthetic mapping — column must exist in target_dataset
  fill: <column>                 # Optional
  facet_by: <column>             # Optional — triggers facet_wrap(~<column>)
theme: theme_light               # Optional — must be a registered theme component
layers:
  - name: geom_bar               # Primary geom — always first. See registered components.
    params: {}
  - name: position_dodge         # For side-by-side bars
    params: {}
  - name: labs
    params:
      title: "Plot Title"
      fill: "Legend Label"
      x: "X Axis Label"
```

Common primary geoms: `geom_bar`, `geom_col` (needs `y`), `geom_point`, `geom_tile`, `geom_boxplot`, `geom_violin`. See `libs/viz_factory/src/viz_factory/geoms/` for the full registered list.

**`position`, `labels`, and `color`/`fill` scales as flat keys are NOT supported.** They must appear as named layers. See registered components in `libs/viz_factory/src/viz_factory/`.

---

## 9. Authorized Data Types for `input_fields`

`type` is required on every field and is a Polars dtype that a text file can hold, written with its Polars name (`String`, `Categorical`, `Int64`, `Float64`, `Boolean`, ...); the declared dtype is given to the reader, which fails strictly and names the value (D-0035, D-0057; built, check FD02). `String` and `Categorical` are both valid types (D-0057). The old names `categorical`, `utf8`, `string`, `character`, `numeric`, `integer`, `int`, `i64`, `float` are refused with the replacement named; `categorical` always meant `String` ("this was String").

**Primary key rule:** the sample id is a string or a categorical, never a number: a number gives join and type problems (it loses leading zeros, and type-parity mismatches in `polars_join` steps). The checker refuses a number type on a field marked `is_entity_id` (code E03; D-0225).

---

## 10. `plot_defaults` Block (ADR-081, BP-COLOR-3, VIZFAC-PLOT-CASCADE-1)

The optional `plot_defaults:` top-level key in a data analysis recipe sets defaults applied to every plot in that data analysis recipe. Individual plot specs may override any key. `plot_defaults` participates as **L2** in the five-tier resolution cascade (L5 T3 override > L4 plot entry > L3 optimisation > L2 plot_defaults > L1 built-ins). Full cascade spec: [.claude/design/plot_config_cascade.md §7a](../design/plot_config_cascade.md).

### 10a. Allowed keys (authoritative — extend by ADR amendment only)

```yaml
plot_defaults:
  # Visual style
  palette:             nvi_official       # deployment palette name or matplotlib name (see §10b)
  theme:               theme_light        # registered theme component name (e.g. theme_bw)
  layers:              []                 # layers added to every plot (a theme layer sets font, legend position, panel spacing)
  random_state:        0                  # the one seed of the random layers of the recipe
```

**Removed keys (D-0220, D-0242, 2026-11-17):** `default_font_family`, `facet_panel_spacing`, `legend_position` and `optimisation` did nothing and are not keys of `plot_defaults`. Font, legend position and panel spacing are set through a theme layer in `layers:`; the automatic axis-text adjustment has no switch of its own: an `element_text` layer for an axis overrides it.

**Unknown keys fail:** a key not in the list above is refused by the checker (PD01), as every unknown key of the format is (D-0033, DEC02; built, `recipe_check.py`). Each of the four removed keys is refused with a tombstone text (PD02).

### 10b. `palette` key

- Value must be either a deployment palette name (defined in `config/palettes.yaml`) or a matplotlib palette name (`Blues`, `viridis`, `Set1`, etc.).
- VizFactory resolves the palette at render time via the cascade resolver.
- Resolution order: **plot-level `palette:` > `plot_defaults.palette` > none**.
- Scale injection is skipped when the plot mapping has no `fill` / `color` aesthetic, or when the data analysis recipe already declares a `scale_fill_*` / `scale_color_*` layer.

### 10c. `theme` key

- Value must be a registered theme component name. Examples: `theme_bw`, `theme_light`, `theme_minimal`, `theme_dashboard`.
- Per-plot `theme:` in the plot entry overrides this default (L4 wins over L2).
- With no theme in the data analysis recipe, a plot is drawn with plotnine's own default (`theme_gray`): the app injects no theme (D-0258; built, `plot_config_resolver.py:55`).

### Built-in palettes (always available, no `config/palettes.yaml` required)

| Name | Colors |
|---|---|
| `sparmvet_brand` | `#345beb`, `#10a395`, `#ffc107`, `#d62828`, `#6c757d`, `#6a4c93` |

Deployment palettes are defined in `config/palettes.yaml` and loaded by `bootloader.get_palettes()` at startup. See that file's header for the format. Agents MUST NOT assume a deployment palette name exists unless `config/palettes.yaml` has been inspected.

---

## 11. Data analysis recipe Load Errors (ADR-087; the HOME gate: ADR-107, which supersedes ADR-094 on it)

> **Implementation status (2026-11-29, ADR-107; built on branch `task/d1-d2-checks-split`, words PROVISIONAL):**
> HOME checks the STRUCTURE of every recipe at start and the DATA of a recipe when the user
> chooses it. A recipe with a bug is not in HOME's list; a problem of the data never removes a
> recipe from the list: the file is refused, not the recipe (D-0760, D-0763). `ConfigManager`
> itself is unchanged: it still calls `exit_if_errors` (`sys.exit`) on a broken recipe, and HOME
> never hands it one. BLUEPRINT's own recipe-load path is intentionally untouched: BLUEPRINT is
> meant to show you the error, not hide it (see section 11a). The old wording of this section:
> `.claude/outdated/rules/rules_data_analysis_recipe_structure_section11_2026-11-29.md` (archive, not a rule).

### 11a. HOME's recipe gate (ADR-107): the structure at start, the data when the recipe is chosen

HOME and BLUEPRINT need opposite failure behaviour: HOME runs an already-built recipe for a user
who may not be able to fix it; BLUEPRINT is where errors are the expected, normal state while
building one.

- **The structure, once at start.** `Bootloader` (module-level singleton, created once per app
  process) runs `validate_data_analysis_recipe()` (`app/shared/gate.py`, shared with BLUEPRINT since BP-S9: the recipe checker, then the engine's own load, then HOME's rule of the length of the stored names, which HOME hands in as `name_check`)
  on every recipe file found at start (`Bootloader._apply_gate`). A recipe with a bug (its
  structure check fails, an included file is missing, a YAML error) is not in
  `bootloader.available_data_analysis_recipes`: it can never be selected and never opens by
  default. It is recorded in `bootloader.rejected_data_analysis_recipes` with its problems and a
  resolved contact, and HOME shows it beneath the selector (D-0766). The set of recipe files is
  the one found at start: a new recipe file needs a restart.
- **The data, when the user chooses the recipe, never by itself.** `Bootloader.data_status(name)`
  runs the data check (`check_data_analysis_recipe_data` of `app/modules/home_data_check.py`, which makes HOME's reader of the tables and runs `check_data` of `app/shared/gate.py` with it) when the recipe is chosen; there is no
  check of the data at start and no periodic check (D-0768). The result is kept while the recipe
  files and the data files keep their size and modification time. A recipe is never removed from
  the list because of its data (D-0760).
  - **A missing file waits, and is named** (D-0764). HOME shows the recipe as chosen, names each
    missing file and its table, builds and reads nothing, and says to provide the file (upload it
    in Data Import, or put it where the recipe expects it) and to choose the recipe again.
  - **A wrong file is refused as a FILE** (D-0763): a file that is there and does not meet the
    recipe (an input column missing, a value that does not take its declared type, a step that
    cannot run on it) is named with its table, the engine's reason and pointers (check it against
    the columns and types the recipe declares; a file made by hand often has a misspelt header or
    a stray value; if the file is right, ask the contact). Missing or wrong is decided by whether
    the file the app reads for the table exists (`_file_problem_kind`), not by the type of the error.
  - **A table with no rows is valid**, with a plain warning beneath the selector (D-0745).
  - The checks of the ids never block (section 13).
- **Names too long for Windows are a structure problem (D-1117; built, words PROVISIONAL).** On every system (D-1120), the structure check refuses a recipe whose recipe id, table ids or plot ids would make a stored path longer than the budget of D-1115 (`utils.path_length.USER_DATA_RELATIVE_BUDGET`): the sentence names the stored name that is too long, its length and by how many characters it exceeds the budget. It is a structure problem and not an opening problem because it depends on the recipe's text and the system only, is the same at every opening and fails at the first write; a problem of the opening (a plot that does not draw) may be a problem of the data file and keeps the recipe in the list. Code `app/modules/name_budget.py`, called by `engine_load_problems`; test `app/tests/test_name_budget.py` (every shipped recipe and Gallery example passes). **Room for the audit suffix (D-1126, 2026-12-09):** the check accepts a recipe only when its stored names fit the budget with room for the audit suffix, so that the audit recipe the export writes (`<recipe id>_audit`) also fits and can be opened; an audit recipe itself is measured as it is. **Guidelines (D-1165, 2026-12-10, refines D-1115 and D-1117):** names made in BLUEPRINT and elsewhere must not be too long, and there are guidelines for them because of the Windows path-length problems met at deployment; the current limits in general are part of these guidelines. Whether the audit-suffix room is built is not checked here (the ledger line D-1126 describes the test `test_audit_recipe_runs_alone`); the guidelines for BLUEPRINT are DECIDED, not checked as built.
- **A plot that cannot be drawn at opening** keeps the recipe in the list (D-0766): the opening
  goes on with the other tables and plots, a notice names the plot and the reason and says it may
  be a problem of the data file, and the plot shows its own error in its place
  (`rules_data_engine.md`, "The opening of a recipe").
- **The empty choice is always offered.** The first entry of the selector is "Choose a data
  analysis recipe"; the user can go back to it from any recipe and choose another (D-0765). With
  the selector visible and no recipe named, HOME opens on it (D-0741).
- **The user chooses a recipe, then its data** (D-0762). When the recipe names its data and the
  files are there, it opens on that data ("for now because of development/demo needs"). HOME never
  opens a recipe by itself when its data appears.
- **A named default** (`default_data_analysis_recipe`, or `SPARMVET_DATA_ANALYSIS_RECIPE` for one
  run) **that has a bug**: selector visible: HOME opens on the empty choice and shows the error of
  the named recipe; no other recipe is opened for the user (D-0767). Selector hidden: the app does
  not start, and the message names the problems and the contact instead of suggesting a spelling
  fix. A name that matches no recipe file stops the app, as before.
- **Two recheck paths, both explicit** (`Bootloader.recheck_changed_data_analysis_recipes`, the
  STRUCTURE of the recipes whose files changed): after a save in BLUEPRINT, and when the user
  chooses a recipe or changes user space. A recipe a recheck finds broken leaves the list (shown
  beneath the selector); a repaired one comes back. The data is read again when the recipe is
  chosen.
- **BLUEPRINT: manual, advisory.** The "Validate" action (`btn_bp_validate`, BP-VALIDATE-1 /
  VALIDATE-UI-1) runs the structure check and the data check on demand. Nothing is excluded or
  blocked: BLUEPRINT's job is to help you see and fix the problem.
- **Contact resolution, two tiers, no fabrication.** `resolve_contact()`
  (`data_analysis_recipe_validator.py`): the recipe's own `info.contact` first, else the
  deployment's `branding.contact` (`config/deployment/.../*.yaml`), else nothing shown.
  `info.contact` is a recommended (not required) field in a recipe's `info:` block: the only way a
  HOME user can reach a real contact when BLUEPRINT is not part of that deployment
  (`blueprint_enabled: false`, e.g. `pipeline-static`, `pipeline-exploration-simple`).
  `read_data_analysis_recipe_header(path)` reads `info.contact` via a bare `yaml.safe_load` (no
  `ConfigManager`, no engine), so it survives a recipe broken badly enough to fail every other
  check. The same contact is shown with a missing or refused data file.
- **No recipe open (issue #38, D2, D-0741):** `Bootloader.get_default_data_analysis_recipe()`
  does not raise: it returns the recipe HOME opens with, or None when none is chosen.
  `bootloader.has_usable_data_analysis_recipe` says whether any recipe passed the structure check.
  `active_cfg()` (`app/src/server.py`) returns an empty stand-in when no recipe is open, and HOME
  shows a plain line instead of tabs: "No data analysis template is chosen yet. Choose one in the
  list \"Data analysis template\" on the left." when recipes exist, and "No data analysis recipes
  yet" (pointing at Blueprint/Test Lab, whichever this deployment enables) when none passed.
- **Pre-release testing is a separate, earlier line of defence**, not replaced by this gate. How
  a recipe is tested before production (edge cases) is a task to study (D-0761).
- **Open (for the owner, ADR-107):** a recipe bug and a file problem cannot yet be told apart in
  every case (D-0765): a step that cannot run on the data is told as a problem of the file.

### 11b. The underlying checks

- A problem in a data analysis recipe's own shape (missing `analysis_groups:`, missing
  `!include` file, bad step list shape) raises `DeploymentFailure` inside
  `validate_data_analysis_recipe()` (caught internally — `ConfigManager`'s own `sys.exit` on
  this path is intercepted and turned into a reported problem, never propagates).
- Command-line scripts and audits catch load problems directly, print the block and exit
  non-zero themselves — unchanged.
- To check a data analysis recipe without loading it into the app, use
  `validate_data_analysis_recipe()` (`app/shared/gate.py`; pass `name_check=name_problem` of `app/modules/name_budget.py` to judge the length of the stored names as HOME does: `app/tests/test_gate_equality.py` finds a caller in `app/` or `assets/` that forgets it).
- `validate_data_analysis_recipe_data(path, imports_dir)` (`app/modules/home_data_check.py`; the check itself is `check_data` of `app/shared/gate.py`) also reads the data
  files and reports a dataset that cannot be loaded (missing file, missing input column, a value
  that does not fit its type) and a wrangling step that cannot run on the declared types (issue #18).
  `output_fields` no longer exists (D-0034; section 5). HOME runs this check (as
  `check_data_analysis_recipe_data`, through `Bootloader.data_status`) when the user chooses a
  recipe, never at start; its problems are told as a missing or a refused FILE and never remove
  the recipe from the list (section 11a, ADR-107). BLUEPRINT's Validate runs the shared data check (`check_data`) on demand through `CheckService.data_check` (`app/blueprint/check_service.py`, reading the recipe's own example data), not through HOME's check (BP-S14, D-1136).
  `app/tests/test_data_analysis_recipe_data_check.py` runs it on every shipped data analysis
  recipe; `app/tests/test_data_analysis_recipe_load_gate.py` and `app/tests/test_gate_split_d1.py`
  run the gate.
- **Where a recipe fails (DECIDED, not built; D-0338, D-0342):** one function turns the place of a problem (the table or join, the tier, the step) into the file and the line where it is written, also inside an included file, and every error that names a place uses it: the recipe check, the load gate, the build at opening, the writing of the audit file. Not decided (D-0342): the form of the sentence, whether the path of keys stays in the message, the guard when a file changed between the check and the message, and how a problem met only when the data is read names its place. The line shown when the check itself fails is kept as built, provisional (D-0338).
- A dataset that the requested collection needs and that cannot be loaded makes
  `materialize_tier1` raise `IngestionError` naming the dataset and the reason. Before issue #18
  it was dropped and the join steps that used it were skipped with a console line.

---

## 12. The `id:` key equals the file name (ADR-092)

The file name without `.yaml` is the data analysis recipe id (selector, cache keys, sessions, export). The top-level `id:` key of the file marks the root of a data analysis recipe and is shown in the Pipeline Audit panel, so it MUST equal the file name. `validate_data_analysis_recipe()` reports a difference; `app/tests/test_data_analysis_recipe_validator.py` checks every shipped data analysis recipe and template. There is no top-level `type:` key (removed, issue evezeyl/SPARMVET_VIZ#29); describe the data analysis recipe under `info:`. The one key of `info` the app writes is `info.audit_of` (the id of the original, in an audit recipe; I04; `recipe_format_spec.md` section 7.1).

---

## 13. The completion of the ids and its `completion` block (D-0572 to D-0599, D-0613; built 2026-11-24, PROVISIONAL form)

Before anything else the app makes the ids equal. When it reads the files of a recipe, before the steps of tier 1, every table that takes part gets a line for each entity id of the union that it lacks, and a yes/no marker column (true on an added line). Code: `libs/utils/src/utils/id_completion.py`; the reading is `app.shared.build.read_table` (HOME's `DataOrchestrator` hands it the file of each table, BP-S8a); the plan of every place, the data check and the build read the same function.

- **Who takes part:** the table `metadata_schema` and every table of `data_schemas` that declares an `is_entity_id` (the first one written); the cgMLST pair table (`cgmlst_hamming`) declares none on purpose, because an id key on a table with two id columns would give incorrect results (D-1063, confirms D-0702), so it takes no part. A table of `additional_datasets_schemas` (look-ups, databases: "not the ones concerning our results", D-0610) never takes part. The union is the set of the usable ids of these tables as read from their files (strip, missing-value words and declared type applied, no step). With no metadata the data tables complete each other.
- **The block (required, E04 to E07):** every table that takes part states `completion: {marker: <column name>, meaning: <a sentence>}` (D-0574, D-0586: "A : required meaning"; the owner's words of 2026-11-24: one marker pattern for every table, `<table>_not_in_original_data`, the metadata included; `meaning` is a free sentence of the recipe maker about the table, refused when missing or blank (E05) and never judged; the app's own words for an added line are `missing in original table`). The recipe never records how many lines were added. The marker is not a zero: a count, a sum or a stamp of the recipe sees an added line, so the recipe says what it means; the marker column is kept (D-0586), and a `polars_select` that lists a fixed set of columns drops it unless it lists it.
- **What is never done:** nothing is removed or changed in the data (D-0597); a line with no usable id (missing, empty, only spaces) stays, is not completed and is listed; the app does no data cleaning in HOME (D-0593 to D-0596): the meaning of "-" and the trimming are the recipe's (`null_values`, `strip`, a visible step); Data Import is unchanged. **The app never changes an id** (D-0946, D-0951, D-0996): ids may be trimmed of spaces at the left and right and nothing more, and that trim is the recipe's own `strip`; the app warns, also about ids that differ only by capitals or spaces. The user checks the consistency of the ids with the TEST_LAB id tools (D-0946); where a corrected copy of a file is made, TEST_LAB makes it (D-1176); HOME never changes an id (D-1178, D-0996).
- **The one exception: a metadata file does not repeat an entity id (D-0775, D-0828; built 2026-12-01, the words PROVISIONAL).** The data check (`check_data_analysis_recipe_data`, and the Data Import check) refuses the metadata FILE, never the recipe (D-0763; kind `wrong_file`), when an entity id appears on more than one line, judged on the id as read (strip, missing-value words, declared type; compared as text, as written; a missing or blank id is no id and is not a repeat). It names each repeated id with its lines in the file (the header is line 1), says whether the rows are identical (delete one) or in which columns they differ, and says that real repeats belong in a data table with its own id. The file is never changed; the user corrects it and uploads it again. Why: a left join of a metadata with a repeated id multiplies the rows of a data table (3 rows became 5). Code: `utils.id_completion.duplicate_ids`, `duplicate_ids_refusal`; tests: `app/tests/test_metadata_duplicate_ids.py`, `libs/utils/tests/test_duplicate_ids.py`.
- **Nothing blocks (D-0581).** The three checks (ids of a result table not in the metadata, ids of the metadata not in a result table, equality of all the sets after the completion) are warnings, written to the log of the ids (`<user_data>/SPARMVET-VIZ_APP/logs/id_logs/<recipe id>.id_log.yaml`, automatic, "automatic, no user") and to the `id_log.yaml` of every export. A static deployment needs a person who reads those logs (D-0585). A difference at check 3 is a bug of the app.
- **Recipes do not start from the metadata (D-0586, D-0633; built 2026-11-25, check J16, the message wording PROVISIONAL):** a joined table that brings in the metadata (`metadata_schema`) has the data table first (the first ingredient) and joins the metadata onto it with `polars_join`, `how: left`, in tier 1. The recipe check refuses (J16) a join whose first ingredient is the metadata while a data table is joined onto it, and a join step with the metadata that is not `polars_join` with `how: left` (an inner, full, right, semi, anti or cross join, no `how`, the as-of join, the join on conditions). Not affected: a look-up join (a table of `additional_datasets_schemas`) and a table made from the metadata alone or with a look-up only (no data table). A metadata join outside tier 1 is refused by ST05. The audit copy is a recipe and inherits the rule. The shipped recipes, the Gallery bundles and the templates pass it (`app/tests/test_metadata_join_rule.py`).
- **The cache key** of a table that reads a table that takes part holds the id declarations and the data files of ALL of them (`libs/utils/src/utils/table_keys.py`); the cache version did not change.

## 14. The metadata is declared only when the recipe has another table (D-0636; built 2026-11-25, PROVISIONAL wording)

A recipe cannot have a metadata table unless it has at least two tables. When a recipe has another table of data, its metadata is declared as the metadata (`metadata_schema`, the reserved id), and a join that brings it in starts from a data table with a left join in tier 1 (J16). The recipe check refuses `metadata_schema` declared when `data_schemas` is empty (code S10): a recipe with a single table declares it under `data_schemas`. A recipe with the metadata and only look-up tables (`additional_datasets_schemas`) is refused too (D-0637). The check cannot recognise an ordinary data table that is really the metadata: that half is a rule for the recipe maker (`figshare_integration` held its metadata as the data table `fg_metadata` until 2026-11-25). A joined table that lists the metadata among its ingredients but has no step in tier 1 that joins it is refused (code J17, D-0637; the message wording PROVISIONAL): join it with a left join from the data table, or remove it from the ingredients. A metadata table that is declared when no joined table lists it among its ingredients is refused too (code S11, D-0773, built 2026-12-01; it supersedes the "NOT decided" that stood here; the message wording PROVISIONAL): the metadata then adds nothing to any table. The check is on the recipe as written, so BLUEPRINT may hold such a recipe while it is being built; only HOME's gate applies S11 (`check_recipe(..., home_gate=True)`); the generic check, the Bootstrapper and BLUEPRINT's Validate do not. The metadata is not an audit place (D-0632): nothing is written there by an audit step or by "remove from all the data".
