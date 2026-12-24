---
description: Unified Workflow for Transformer Layer Implementation (Tier 1 & 2 Logic)
---

# ⚙️ Transformer Implementation Workflow

This workflow defines the mandatory process for implementing new transformation actions, persistence layers, and pre-aggregation logic in the **Transformer** library, ensuring adherence to **ADR-013 (Data Contract)**, **ADR-024 (Tiered Lifecycle)**, and **Violet Law**.

## 1. Specification & Registry

- **Source Selection**: Map the requirement to a Polars call. Reading and writing Parquet is done by the engine only, never by an action.
- **Name**: `polars_<name>` (exactly the Polars call), `modif_<name>` (a documented change) or `step_<name>` (several calls) (`rules_data_engine.md` section 5).
- **Registry Heart**: Register the action with `@register_action("name")` in the file of `libs/transformer/src/transformer/actions/` that holds its kind: `polars_calls.py`, `polars_rows.py`, `polars_aggregations.py`, `polars_time_joins.py`, `modified.py` or `composite.py`.

## 2. Implementation Phase

- **Logic**: Implement the action to accept `(lf: pl.LazyFrame, spec: Dict[str, Any])`.
- **Parameter Extraction**: Extract all parameters from the `spec` dictionary.
- **Component Referencing**: Use the **Violet Component** standard (`DataWrangler (data_wrangler.py)`, `DataAssembler (data_assembler.py)`) in documentation.

## 3. The 1:1:1 Naming Law (Evidence Loop)

Every action has its pair in `libs/transformer/tests/data/` (the automatic gate is `libs/transformer/tests/test_action_recipe_pairs.py`):

1. **Data** (`{action}_test.tsv`), tab-separated.
2. **Recipe** (`{action}_data_analysis_recipe.yaml`, with `input_fields` and the `tier1` or `tier2` steps) and its data listing (`{action}_data_analysis_recipe.data.yaml`).
3. **Evidence**, when it is to be looked at:

    ```bash
    ./.venv/bin/python libs/transformer/tests/debug_wrangler.py --data-analysis-recipe libs/transformer/tests/data/{action}_data_analysis_recipe.yaml --output tmp/transformer/{action}_debug_view.tsv
    ```

## 4. Documentation & Persistence

- **README Update**: Add the action to the "Key Components" list in `libs/transformer/README.md`.
- **User Documentation**: Append the component to `docs/workflows/transformer_integrity.qmd` (the former `transformer_implementation.qmd` does not exist).

## 5. Summary Presentation

- Print the first 10 rows and schema to the terminal using `df.glimpse()`.
- HALT: Only continue after user `@verify` of the materialized `tmp/` artifact.
