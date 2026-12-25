---
trigger: always_on
deps:
  provides: [rule:3tier_lifecycle, rule:wrangling_block_structure, rule:decorator_standards, rule:polars_parity]
  documents: [libs/transformer/src/transformer/data_wrangler.py, libs/transformer/src/transformer/data_assembler.py, libs/transformer/src/transformer/actions/, libs/transformer/src/transformer/engine_python_polars.py, libs/utils/src/utils/table_keys.py, app/shared/engines.py, app/shared/build.py]
  consumed_by: [.claude/rules/rules_agent_role_bioscientist.md, .claude/knowledge/dependency_index.md]
---

# Data Engine & Transformation Protocols (rules_data_engine.md)

**Authority:** Defines the 3-Tier Tree Lifecycle and Wrangling contracts (Replaces tiered_data and wrangling legacy docs).

## 1. The 3-Tier Tree Data Lifecycle

Design (the read of the files, the completion of the ids, Tier 1 as the Trunk, Tier 2 as the Branch, Tier 3 as the Leaf and its reader, stored tables and their names, the cache keys, where the build lives, the trial of an audit step, the opening of a recipe): `.claude/design/data_engine.md` sections 2 to 4 and 6 to 11. The rules for agents that the old section held stay here:

- **Instruction:** To minimize recalculation, always suggest a wrangling sequence that prioritizes shared transformations as early as possible (Tier 1) based on the common data source ID/Path.
- **The Bifurcation Point Rule:** If logic is shared globally by a data source, it lives in the Trunk (Tier 1). If it strictly serves a defined functional plotting group or a unique set of visuals, it branches here into Tier 2.
- **Stored names:** Every writer and reader asks the helper; no other code spells the name (`app.shared.build.tier1_path_for`, `tier2_path_for`, `tier3_path_for`).
- **Cache key:** Never reuse an anchor by file name alone.
- **The shared build:** no HOME module defines the functions of `app/shared/build.py` again or calls `draw_checked`, `first_failing_step` or `table_failure_error` itself (`app/tests/test_shared_build_parts.py`).


## 2. Wrangling Decorator Standards (The Law of Decorators)

- **Homogeneity:** All wrangling actions MUST use `@register_action("name")`.
- **Signature:** Actions accept exactly two arguments: `(lf: pl.LazyFrame, spec: Dict[str, Any])`.
- **Atomicity:** Actions must be independent, extracting parameters entirely from `spec`.
- **Determinism (ADR-090):** the same input gives the same rows in the same order. An action that can reorder rows (grouping, deduplication, joins, sorting, sampling) states its order rule in its description and has a test of that rule (`libs/transformer/tests/test_deterministic_order.py`). Polars promises no row order unless asked: use `maintain_order`, `keep="first"`, `maintain_order="left_right"` for joins, and a fixed default `seed` for anything random.
- **1:1:1 Naming Law:** Logic: `@register_action("name")` -> Data analysis recipe: `name_data_analysis_recipe.yaml` -> Data: `name_test.tsv`.
- **Documentation Standard (ADR-075 §1/§4):** All actions MUST carry `description` and `yaml_example` in their `ui_schema`. `description` is one developer-oriented sentence (when to use this, vs. alternatives). `yaml_example` is a minimal correct YAML snippet for copy-paste into a data analysis recipe `tier1:`/`tier2:` block. For 1:1 Polars wrappers, `wraps` MUST also be populated (points to the Polars `LazyFrame`/`Expr` method — `importlib`-resolved at runtime by the help panel). See ADR-075 §4 for the full resolution fallback chain.
- **Chosen or typed values:** When the app builds a step from a value that you chose or typed, it stores it as a typed value of a named action, never pasted into a formula. A formula that you write as a formula is checked as formula text. Problem: text that a user typed can run as code when it is put inside a formula. It protects: the app and the result. (D-0023, D-1802)

## 3. The Tiered Data Analysis Recipe Mandate (ADR-024)

To ensure consistency across the 3-Tier Lifecycle, the tiers of every table and join in YAML data analysis recipes MUST be written as keys of their own (`tier1`, `tier2`, `tier3`). `tier1` is a mapping with an optional `data_engine` (first key) and `steps`; `tier2` and `tier3` hold named places (D-0250, D-1452; built). A plot holds no steps (check F06).

### Structure Requirement

- **`tier1`**: Required (even if its `steps` are empty). Contains relational foundations (cleaning, joining, column renaming). This is the shared "Trunk" of the data tree. Its `steps` MUST be a Sequential List of actions.
- **`tier2`**: Optional. Named places, each `<id>: {ui_label, from, steps}` (`why`, `description` and `data_engine` are optional). `from:` names the table the place sits in. Contains plot-specific transformations (aggregations, reshaping to long format, specific subsetting). This is the "Branch". The `steps` MUST be a Sequential List of actions.
- **`tier3`**: Optional. Named places of the same form; `from:` names a named place of tier 2 of the same table.
- **`data_engine`**: Optional, a key of `tier1` or of a named place. The engine that runs its steps; without it the `data_engine` at the top of the data analysis recipe applies. The list of engine names is open: a new name ships with an app release, and an app without its library refuses the value with "no library for this engine in this app" (D-0239).

```yaml
tier1:
  steps: []                          # ordered actions
tier2:                               # optional
  reads_per_country:
    ui_label: Reads per country
    from: Combined                   # the table this place sits in
    steps:
      - {action: polars_group_by, by: [country], maintain_order: true, named_aggs: {total_reads: "pl.col('reads').sum()"}}
```

### Flat List Rejection (LEGACY-FLAT-WRANGLING-1, Phase 34)

The engine rejects a tier written as a flat list, and the old container `wrangling:`, with a `DataAnalysisRecipeError`. All data analysis recipes must use the tiered structure. If a legacy data analysis recipe is encountered with a flat list, migrate it before running.

## 4. The Data analysis recipe Data Contract (ADR-013 & Identity Logic)

YAML data analysis recipes MUST contain, for each schema:

1. `input_fields`: Raw incoming schema. MUST be a Rich Dictionary (`slug: {props}`).
2. `tier1` with its ordered `steps`, and optionally `tier2` and `tier3` with their named places (section 3).

`output_fields` and `final_contract` are removed: the published columns of a collection are the last step of its tier 1, a plain `polars_select` (or `polars_drop`), so every column change is a visible step (D-0034, DEC23; built: the checker refuses both keys with the replacement named). ADR-013/014 are superseded on this point.

- **Identity Transformations (ADR-014):**
  - If a specific tier is omitted or empty, the data passes through unchanged (Identity).

## 5. The Polars Parity Mandate (D-0036)

The earlier citation "ADR-035" was wrong: ADR-035 is the gallery taxonomy (ADR-106).

To ensure the SPARMVET pipeline remains a "State of the Art" analytical engine, the Transformer library MUST strive for **1:1 Functional Parity** with the Polars core library.

- **Parity Rule**: Every significant high-level transformation available in the `polars` API should have a corresponding `@register_action` decorator in the Transformer layer.
- **Names (D-0036, DEC31-42; built):** `polars_<name>` is exactly the Polars call (tested against the direct call); `modif_<name>` is a Polars idea with a documented change; `step_<name>` is several calls. No hidden choice: a parameter that changes the result is required, or its default is the Polars default. Old names without a prefix are refused with the new name.
- **Maintenance**: Upon major Polars releases, the agent MUST perform an inventory audit to identify and implement new functional gaps.
- **Goal**: Allow users to define any valid Polars transformation via declarative YAML without requiring custom Python code extensions.

## 6. Scientific Audit Protocol (Development Phase)
- **The Protocol**: During the development phase of a new lineage, all intermediate data tiers MUST be materialized for manual review.
- **The Rule**: Materialization outputs MUST include both Tier 1 (Atomic Wrangling results) and Tier 2 (Assembly/Aggregate results).
- **Tooling**: Use `debug_wrangler.py` for Tier 1 and `debug_assembler.py` for Tier 2 verification.

## 7. Precision Renaming & Column Retention
- **Retention Rule**: "Identity" columns (ID, gene, original metadata keys) MUST be retained throughout Tier 1 and Tier 2 wrangling to facilitate auditing. They should only be dropped by the last `polars_select` of the collection's tier 1 (there is no final contract any more, D-0034).
- **Naming Rule**: Favor biological and source precision. Use underscores and descriptive names to avoid collision or ambiguity (e.g., `predicted_phenotype` instead of generic `phenotype`).
- **Standard**: Renaming should be handled as early as possible (Tier 1) to establish a stable internal contract.
