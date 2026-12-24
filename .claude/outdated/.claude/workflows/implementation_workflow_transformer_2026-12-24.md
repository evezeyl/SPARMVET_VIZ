> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/workflows/implementation_workflow_transformer.md`. Below is the old wording of the sections that changed; it is not a rule.

## 1. Specification & Registry

wwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwwww

- **Source Selection**: Map the requirement to a Polars function (e.g., `unpivot`, `sink_parquet`).
- **Registry Heart**: Register the action using `@register_action("name")` in the appropriate subdirectory:
  - `reshaping/`: Structural changes (unpivot, explode, unnest).
  - `cleaning/`: Atomic expressions (coalesce, cast, regex_extract).
  - `persistence/`: Disk materialization (sink_parquet, scan_parquet).
  - `performance/`: Aggregations (group_by, agg).

## 3. The 1:1:1 Naming Law (Evidence Loop)

Every transformation component MUST consist of a triplet in `libs/transformer/tests/data/`:

1. **Data (`{action}_test.tsv`)**: The raw data (Tab-Separated).
2. **Data analysis recipe (`{action}_test.yaml`)**: The data analysis recipe defining the `input_fields` and the `tier1` (and `tier2`) steps (there is no `output_fields`).
3. **Artifact Generation**: Run the **Universal Wrangler Runner** (for Layer 1) or **Assembly Debugger** (for Layer 2):

    ```bash
    ./.venv/bin/python libs/transformer/tests/debug_wrangler.py --data libs/transformer/tests/data/{action}_test.tsv --data-analysis-recipe libs/transformer/tests/data/{action}_test.yaml --output tmp/transformer/{action}_debug_view.tsv
    ```

## 4. Documentation & Persistence

- **README Update**: Add the action to the "Key Components" list in `libs/transformer/README.md`.
- **User Documentation**: Append the component to `docs/workflows/transformer_integrity.qmd` (the former `transformer_implementation.qmd` does not exist).
- **Checkpoint Logic**: If implementing a Persistence action (Tier 1 Anchor), ensure it triggers the **Short-Circuit Rule** to bypass redundant Layer 1/2 processing.
