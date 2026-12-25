# Data analysis recipe Data Contract — Structure, Inheritance & Resolution Rules

**Authority:** ADR-004, ADR-024, ADR-041  
**Last updated:** 2026-05-04 (data analysis recipe modularisation sprint)  
**Status:** Partly historical. The rules on `output_fields` / `final_contract` inheritance are HISTORICAL; the sections on the navigator, the `ctx_map` and the field resolution in `server.py` are HISTORICAL too (removed with the old BLUEPRINT screen, BP-S21)

> **HISTORICAL (superseded by data analysis recipe format 1, DEC23, 2026-11-13; this note 2026-11-18):** `output_fields` and `final_contract` are not keys of a data analysis recipe any more: the published columns of a join are its last `tier1` step (`polars_select` or `polars_drop`), and what a table publishes is its `input_fields` after its steps. Sections 1 (the second to fourth bullets), 4.1 and 4.2 (`output_fields` lines), 5.1, 5.2 and 5.4 (the inheritance protocol), 8.2 to 8.4 and 9 (the `output_fields` lines) describe the earlier format and are kept to explain why Blueprint resolves fields the way it does; they are not instructions. The navigator that resolved fields (`data_analysis_recipe_navigator.py`: sibling map, `ctx_map`, `resolve_fields_for_schema`) was removed with the old BLUEPRINT screen (BP-S21); the sections that name it, `_build_sibling_map`, `_do_load_component` or `server.py` describe removed code and are not instructions.
>
> **Also changed on 2026-11-17 (engine keys, D-0250, D-0252, D-0253):** a tier is its own key (`tier1`, `tier2`; there is no `wrangling` or join `steps` container) and a plot entry holds its content directly (there is no `spec:` and no `pre_plot_wrangling`); the sections below that name those keys were rewritten.
>
> **Changed with the `from:` form (2026-12-19; D-1424 to D-1426, D-1452, D-1454, D-1515):** a joined table lists what it reads in `from: [A, B]` (in place of `ingredients:`; the first is the base); `tier2:` and `tier3:` of a table hold named places, each with its `from:`; a plot reads one place with `from:` (in place of `target_dataset`) and holds no steps. The format reference is `.claude/design/recipe_format_spec.md`; the engine side is `.claude/design/data_engine.md`.

---

## 1. Why This Document Exists

The Blueprint Architect must display — for any component a user clicks — what data **enters** that component (Upstream Contract) and what data **leaves** it (Downstream Contract). The rules governing that are non-obvious because:

- Fields can be declared inline OR in separate `!include` files
- `output_fields` is often **omitted** (inheritance applies)
- Assemblies often have no `output_fields` at all (the output IS the union of ingredients)
- Plots never declare output_fields (they are terminal)
- `final_contract` is an alias for `output_fields` on assemblies
- Empty `wrangling: []` means identity (fields pass through unchanged)

Without a clear resolution protocol, the app resolves to empty and the user sees nothing.

---

## 2. Data analysis recipe Top-Level Sections

```yaml
id: <data_analysis_recipe_id>
(no top-level type: key; see info:)

data_schemas:        # Raw source datasets (Tier 0)
  <schema_id>: ...

additional_datasets_schemas:  # Extra reference datasets (also Tier 0)
  <schema_id>: ...

metadata_schema:     # Singleton metadata source (Tier 0, special)
  ...

joins:  # Joined tables: from: [<schema_id>, ...], tier1, and their named places under tier2 / tier3
  <assembly_id>: ...

analysis_groups:     # Grouped plots: each reads one place with from: and only draws
  <group_name>:
    plots:
      <plot_id>: ...
```

`ConfigManager` flattens `analysis_groups.*.plots` into a top-level `plots` dict so `VizFactory.render(df, cfg.raw_config, plot_id)` works without knowing the group.

---

## 3. Schema Node Types and Their Roles

| Section | Role token | TubeMap colour | Is terminal? |
|---|---|---|---|
| `data_schemas` | `wrangling` (primary, the tier files) + `input_fields` | blue (source) / amber (wrangle) | No |
| `additional_datasets_schemas` | same as data_schemas | grey | No |
| `metadata_schema` | same as data_schemas | orange | No |
| `joins` | `join` (its tier files) | purple | No |
| `analysis_groups.*.plots` | `plot_spec` (the whole plot entry, inline or in its own file) | green | Yes — no output |

The role `plot_wrangling` (the file named by `pre_plot_wrangling`) and the role `output_fields` do not exist any more: no data analysis recipe held either on 2026-11-17 and the plot checker refuses the key (P01).

---

## 4. The Fields Declaration Options (per schema node)

### 4.1 Inline (monolithic data analysis recipe)

All field declarations are embedded directly in the YAML (HISTORICAL example of the form before format 1: `path`, `wrangling`, `output_fields`, `categorical` and `is_primary_key` are refused today; the current form is `.claude/design/recipe_format_spec.md` section 1):

```yaml
data_schemas:
  MLST:
    source: { type: local_tsv, path: ... }
    input_fields:
      sample_id: { original_name: sample_id, type: categorical, is_primary_key: true }
      sequence_type: { original_name: Sequence Type, type: categorical }
    wrangling:
      tier1: []     # empty = identity, fields pass through
    output_fields:  # OPTIONAL — see inheritance rules below
      sample_id: {}
      sequence_type: {}
```

### 4.2 File-linked (modular `!include` data analysis recipe)

Fields live in separate YAML files, referenced via `!include` (HISTORICAL example: `wrangling` and `output_fields` are refused today; a tier 1 file is `tier1: !include <file>`, a named place `tier2: {<name>: !include <file>}`):

```yaml
data_schemas:
  VIGAS_VirulenceFinder:
    source: ...
    input_fields: !include 'VIGAS_VirulenceFinder/input_fields/VIGAS_VirulenceFinder_input_fields.yaml'
    wrangling: !include 'VIGAS_VirulenceFinder/wrangling/VIGAS_VirulenceFinder_wrangling.yaml'
    output_fields: !include 'VIGAS_VirulenceFinder/output_fields/VIGAS_VirulenceFinder_output_fields.yaml'
```

The `!include` paths are relative to the master data analysis recipe directory. `ConfigManager` resolves them via `yaml.SafeLoader` with a custom `!include` constructor.

### 4.3 Rich Dict format (ADR-041, enforced)

Each field slug maps to a metadata dict:

```yaml
sample_id:
  original_name: Sample_ID   # column name in source file
  type: String                # a Polars type name a text file can hold (String, Int64, Float64, Boolean, Date, Enum, ...)
  ui_label: Sample ID         # the name of the column shown in the app
  is_entity_id: true          # optional — marks the column that identifies the entity
```

**Shorthand (partial):** `sample_id: {}` means "inherit from input_fields or keep as-is, no override".  
**Legacy (refused):** `sample_id: categorical` (flat string) — refused by the checker (FD06), and `categorical` itself is refused (FD02) with three suggestions (`rules_data_analysis_recipe_structure.md` section 9).

---

## 5. Field Inheritance Rules — The Resolution Protocol

This is the core contract resolution algorithm, implemented as `_resolve_fields_for_schema()` in `server.py`.

### 5.1 For a `data_schema` or `additional_datasets_schema` node

Resolution priority (first non-empty result wins):

```
1. output_fields FILE  (role="output_fields" in ctx_map, file path in inc_map)
2. output_fields INLINE  (siblings["output_fields"] == {"inline": {...}})
3. input_fields FILE  (role="input_fields" in ctx_map)
4. input_fields INLINE  (siblings["input_fields"] == {"inline": {...}})
```

**Semantic meaning of each case:**

| Case | What it means |
|---|---|
| `output_fields` declared | Author explicitly named what columns survive after wrangling |
| `output_fields: {}` or `output_fields: []` | Empty — treat as "not declared", fall through to inheritance |
| `output_fields` absent | Same — fall through |
| `wrangling: []` or `wrangling: {tier1: []}` | Identity transform — output = input |
| Only `input_fields` present | Output is all of input (no wrangling, no narrowing) |

**Key insight:** An empty `output_fields: {}` or `output_fields: []` is NOT the contract — it is a placeholder. The actual contract is resolved by backtracking to `input_fields`.

### 5.2 For an `joins` node

Resolution priority:

```
1. final_contract FILE  (role="output_fields" in ctx_map — final_contract is aliased to output_fields)
2. final_contract or output_fields INLINE  (siblings["output_fields"] == {"inline": {...}})
3. Transparent merge — recursively resolve each ingredient's output fields and UNION them
```

**Semantic meaning:**

| Case | What it means |
|---|---|
| `final_contract` declared | Author explicitly named the curated output of the assembly (e.g. selecting only relevant columns from all ingredients) |
| `output_fields` declared | Same as final_contract |
| Neither declared | The assembly output is the UNION of all ingredient output fields. Columns from later ingredients shadow same-named columns from earlier ones. |

**Inheritance chain for a bare assembly:**

```
MLST_with_metadata (assembly, no output_fields)
  ├── MLST (no output_fields)  → inherits MLST.input_fields
  └── metadata_schema          → inherits metadata_schema.output_fields (or input_fields)
  
Result: UNION of {MLST.input_fields} ∪ {metadata_schema.output_fields}
```

### 5.3 For a `plot_spec` node

- **Upstream Contract** (what enters the plot): the columns of the place its `from:` names (a table, a named T2 or a named T3; D-1425).
- **Downstream Contract**: None. Plots are terminal — they produce a visual, not a data table, and hold no data steps (D-1426).
- `from` is a key of the plot entry itself (there is no `spec:` since 2026-11-17, D-0237); an entry in its own file holds the same keys:
  ```yaml
  mlst_bar:
    ui_label: MLST counts
    from: MLST_with_metadata
    mapping:
      x: sequence_type
    layers:
      - name: plotnine_geom_bar
        params: {}
  ```
  `utils.recipe_tiers.plot_from(entry)` reads it.

### 5.4 Inheritance summary table

| Scenario | Upstream shown | Downstream shown |
|---|---|---|
| `input_fields` only, no wrangling, no output_fields | "Raw source — no upstream" | `input_fields` (=output, identity) |
| `input_fields` + `wrangling` + no `output_fields` | `input_fields` | `input_fields` (assumed output = input) |
| `input_fields` + `wrangling` + `output_fields` | `input_fields` | `output_fields` |
| Assembly, no `output_fields` | Ingredient list (accordion) | Union of all ingredient outputs |
| Assembly + `final_contract` | Ingredient list | `final_contract` |
| Plot spec | the place its `from:` names (backtracked) | "Terminal — no output" |

---

## 6. The Two Data Analysis Recipe Styles: Inline vs. Modular

### 6.0 Choosing a style

| Data analysis recipe size / complexity | Recommended style |
|---|---|
| ≤ ~80 lines, ≤ 2 schemas, ≤ 3 plots | **Inline** — no `!include` needed; entire data analysis recipe is self-contained |
| > ~80 lines OR > 2 schemas OR > 3 plots | **Modular** — use `!include` to keep the master data analysis recipe readable at a glance |

Canonical examples:
- **Inline showcase:** `testing/recipes/3_test_no_joins.yaml` — 1 schema, no joins
- **Modular showcase:** `testing/recipes/1_test_data_ST22_dummy.yaml` (via `!include`; counts not re-read)

### 6.1 Inline (monolithic)

Everything in one YAML file. Typical for prototypes, small data analysis recipes, or auto-generated data analysis recipes.

```
config/data_analysis_recipes/templates/simple_template.yaml   (~80 lines, self-contained)
```

- ctx_map stores schema_ids as keys: `ctx_map["MLST"] = {role: "wrangling", siblings: ...}`
- `inc_map` is NOT populated for inline entries (no file paths to store)
- Mode B load path in `_do_load_component`

### 6.2 Modular (`!include`)

Master YAML contains `!include 'subdir/file.yaml'` markers. Components live in their own files.

#### Directory layout convention

Fragment files live in a subdirectory named after the master data analysis recipe (without `.yaml`):

```
testing/recipes/
  1_test_data_ST22_dummy.yaml          ← master (290 lines)
  1_test_data_ST22_dummy/
    input_fields/
      Summary_input_fields.yaml
      MLST_input_fields.yaml
      ...
    wrangling/
      Summary_wrangling.yaml           ← a tier 1 file: `steps` (and an optional `data_engine`)
      ResFinder_wrangling_tier2.yaml   ← a named place: the whole place (`ui_label`, `from`, `steps`)
      ...
    plots/
      MLST_counts_bar.yaml             ← the whole plot entry
      miaou.yaml
      ...
    assembly/
      Summary_phenotype_length_fragmentation_assembly.yaml   ← the tier 1 file of a join (its `steps`)
```

#### Naming convention for fragment files

| Fragment role | Naming pattern | Example |
|---|---|---|
| `input_fields` | `{SchemaID}_input_fields.yaml` | `MLST_input_fields.yaml` |
| tier 1 of a schema (`tier1: !include ...`) | `{SchemaID}_wrangling.yaml` or `{SchemaID}_wrangling_tier1.yaml` | `MLST_wrangling.yaml` |
| a named place (`tier2: {<name>: !include ...}`) | a name of the author's choice; the file holds the whole place | `ResFinder_wrangling_tier2.yaml` |
| tier of a join (`tier1: !include ...`) | a name of the author's choice, in `assembly/` | `Summary_phenotype_length_fragmentation_assembly.yaml` |
| plot entry (`<plot_id>: !include ...`) | `{plot_id}.yaml` | `MLST_counts_bar.yaml` |

#### `!include` path resolution

Paths are **relative to the master data analysis recipe directory**. `ConfigManager` resolves them via a custom `!include` constructor on `yaml.SafeLoader`.

```yaml
# In 1_test_data_ST22_dummy.yaml (located in testing/recipes/)
input_fields: !include '1_test_data_ST22_dummy/input_fields/MLST_input_fields.yaml'
#                       ↑ relative to testing/recipes/
```

#### Auto-unnesting of wrapper keys

`ConfigManager` strips a redundant top-level wrapper key only for `input_fields` and `source` (a file whose only key is `output_fields`, `wrangling`, `steps` or `spec` is NOT unwrapped; the strict loader and the data analysis recipe check refuse any wrapper key, T13). **Flat fragments (no wrapper) are the rule** (ADR-041): a tier 1 file holds `steps` (and an optional `data_engine`), a named place file holds the whole place, a plot file holds the whole plot entry.

- ctx_map stores rel_paths as keys: `ctx_map["1_test_data_ST22_dummy/wrangling/amr_data.yaml"] = {...}`
- `inc_map` maps rel_path → absolute file path
- Mode A load path in `_do_load_component`

### 6.3 Hybrid (partial `!include` in otherwise inline data analysis recipe)

A data analysis recipe may mix inline sections and `!include` markers — for example, keeping `info:` and `source:` inline while externalising `input_fields` and the tier files. This is fully supported: `_build_sibling_map` registers the rel_path in ctx_map and inc_map for those specific slots, and inline siblings are stored as `{"inline": value}`.

---

## 7. The ctx_map Structure

Built by `_build_sibling_map(master_path)`. Maps navigable keys → component context:

```python
ctx_map[key] = {
    "role": "input_fields" | "wrangling" | "join" | "plot_spec",
    "tier": "tier1" | "tier2",  # only for a tier file ("wrangling" of a table, "join" of a join)
    "schema_id": str,         # The parent schema ID (e.g. "MLST")
    "schema_type": str,       # "data_schemas" | "joins" | "plots" | ...
    "siblings": {
        "input_fields": str | {"inline": dict} | None,
        "tier1": str | {"inline": dict} | None,
        "tier2": str | {"inline": dict} | None,
    },
    "ingredients": list[str],  # For assemblies: ordered schema_id list
    "group_id": str,           # For plots: parent analysis_group name
}
```

**Key registration rules:**
- For file-linked slots: `key = rel_path` (e.g. `"MLST/wrangling/MLST_tier1.yaml"`)
- For inline schemas (no `!include`): `key = schema_id` (e.g. `"MLST"`)
- Both can coexist in the same data analysis recipe (hybrid style)
- Schema_id key is only registered if no rel_path was registered for that schema (avoids duplicates)

---

## 8. Known Edge Cases and Their Fixes

### 8.1 `from:` of a plot

Written in the plot entry (inline or in its own file), never under `spec:` (removed 2026-11-17). A plot entry without it is refused by the checker (F01); the old `target_dataset` is refused with the new form (F02).

### 8.2 Assembly with no `output_fields` returns empty

When neither `output_fields` nor `final_contract` is declared, `_resolve_fields_for_schema` must recurse into ingredients and merge their resolved fields. The recursion applies the same priority chain to each ingredient, ultimately hitting `input_fields` if no `output_fields` exists.

### 8.3 Empty `output_fields: []` or `output_fields: {}`

These are syntactically present but semantically absent. The resolution code must NOT return an empty dict/list as the contract. Fall through to the next resolution pass.

### 8.4 `final_contract` vs `output_fields` on assemblies

Both are valid. `_build_sibling_map` normalises them: `effective_out = out or con`. The role registered is always `"output_fields"` regardless of which key was used in YAML.

### 8.5 Inline plot `target_dataset` scan timing in Mode B (historical: the navigator is removed)

In Mode B, the analysis_groups scan must run **unconditionally** (not only when `target is None`), because `mlst_bar` might also be found in `joins` (it won't, but the scan must not be gated on `target`).

---

## 9. Data Flow Diagram

```
[Source TSV/CSV]
      │
      ▼
[data_schemas.X]
  input_fields  ──► describes columns as they arrive from the file
  tier1         ──► transforms (may change column names, types, count)
  tier2 / tier3 ──► named places, each from: the table (T2) or a named T2 of it (T3)
  output_fields ──► describes columns after wrangling
                    (OPTIONAL: if absent, inherit from input_fields)
      │
      │  (+ other ingredients)
      ▼
[joins.Y]
  from: [X, metadata_schema, ...]   ──► the tables it reads; the first is the base
  tier1 steps      ──► joins, aggregations across the tables of from:
  output_fields / final_contract
                ──► OPTIONAL: if absent, union of all ingredient output_fields
      │
      ▼
[analysis_groups.G.plots.P]
  from: Y (or a named T2 or named T3)  ──► the place this plot reads
  mapping.x / mapping.fill / ...  ──► column mapping (must exist in that place)
  layers[0].name: plotnine_geom_bar / plotnine_geom_point / ...  ──► primary geom (ADR-083)
  (no steps: a plot only draws, D-1426)
      │
      ▼
[VizFactory.render(df, data_analysis_recipe, plot_id)]
  reads data analysis recipe['plots'][plot_id]  ──► flattened by ConfigManager from analysis_groups
  validates column names against df.columns
  applies geom layers
      │
      ▼
[matplotlib figure]
```

---

## 10. Implementation Checklist for Blueprint Architect

When implementing any feature that reads or displays field contracts:

- [ ] Check BOTH `output_fields` and `final_contract` keys for assemblies
- [ ] Handle both inline (`{"inline": {...}}`) and file-linked (`str` rel_path) siblings
- [ ] Fall through to `input_fields` when `output_fields` is absent or empty
- [ ] For assembly with no output: recurse into ingredients (use `_resolve_fields_for_schema`)
- [ ] For what a plot reads: its `from:` (`utils.recipe_tiers.plot_from`; there is no `spec`)
- [ ] For materialization: read the place the plot's `from:` names (`DataOrchestrator.materialize_plot_table`), NOT `plot_id`
- [ ] For Mode A (file load): use `inc_map[rel_path]` to get absolute file path
- [ ] For Mode B (inline): read directly from `raw_config` sections
- [ ] An empty tier (`tier1: {steps: []}`) = identity, do not treat as error

---

## 11. Orchestrator Materialization — Resolution Paths

`DataOrchestrator.materialize_tier1(data_analysis_recipe_id, collection_id, output_path)` in `app/modules/orchestrator.py` resolves `collection_id` by these paths:

### Path A — Bare data_schema / additional_dataset / metadata_schema

When `collection_id` does NOT appear in `joins` but DOES exist as an ingredient (i.e. it was ingested and wrangled as a raw source), it is written directly to parquet without any assembly step.

**Use case:** A plot or a named place reads a raw `data_schemas` entry (e.g. the named places of `ResFinder`, read by `amr_heatmap`).

```python
if collection_spec is None and collection_id in ingredients:
    lf = ingredients[collection_id]
    lf.sink_parquet(output_path, compression="snappy")
    return pl.scan_parquet(output_path)
```

### Path B — Named assembly

`collection_id` found in `joins`. Uses the tables of its `from:` in the written order (`join_from`, `app/shared/build.py:350`), runs the steps of its tier 1, stores the table.

### Path C — Unknown id

`collection_id` is neither a join nor a data schema of the recipe: `materialize_tier1` raises `DataAnalysisRecipeError`, naming the id and the known ones. No other table is built in its place. Such an id means a `from:` that names a collection the recipe does not have (the checker refuses it first, F03).

---

## 12. DataAssembler Order-Dependency

`DataAssembler.assemble()` treats the first table it is given as the **base frame** for all joins. Order is therefore critical:

- The first table of `from:` becomes the left side of every join
- All other tables are joined onto it via the steps
- A column name in both tables that is not a join key is refused by the checker (J08, when the recipe graph is given), so no column is renamed silently

**Rule:** The `from:` list of a joined table names the base table first (D-1454). The build keeps the written order (`app/shared/build.py:350-357`):

```python
ingredient_ids = join_from(collection_spec)        # `from: [A, B]`, the first is the base (D-1454)
assembly_ingredients = {ds_id: ingredients[ds_id] for ds_id in ingredient_ids}
```

A name of `from:` that is not a data schema of the recipe raises the recipe error; nothing is dropped.

**Anti-pattern:** Passing all tables of the data analysis recipe in data analysis recipe iteration order to `DataAssembler`. The alphabetically-first or YAML-first schema becomes the base, which is almost certainly wrong.

---

## 13. Join key types

A join keeps the types the recipe declares; the orchestrator casts nothing. Differing key types fail: the checker reports J09 (types differ), J10 (key not declared on a side) and J11 (key lists of unequal length), and the build refuses them. A change of type is a `polars_cast` step written in the recipe; before a join it changes only the left table (ADR-102, which replaces the "Join key normalisation" of ADR-050).

---

## 14. Materialization Caching — The `if not exists` Anti-Pattern

**Anti-pattern (removed):**
```python
if not out_p.exists():
    orchestrator.materialize_tier1(...)
```

This optimization causes stale data bugs:
- If the data analysis recipe changed but the parquet still exists, the old data is served
- If a previous materialization used the wrong ingredients (orchestrator bug), the bad parquet persists forever
- Blueprint Architect switches `collection_id` frequently — the cached parquet may belong to a different assembly

**Correct approach:** Always call the orchestrator. `DataAssembler` internally uses an ADR-024 hash check on the logic stack and sinks to parquet only when the logic has changed. The check is fast (reads only the stored hash, not the full parquet). The file-existence check is therefore redundant and harmful.

**Cache invalidation when debugging:** Delete all `.parquet` files in `user_data/anchors/` to force full recompute.

```bash
find user_data/anchors/ -name "*.parquet" -delete
```
