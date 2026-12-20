# Transformer Library Integrity Suite 🛡️

This directory contains standalone tests for investigating and verifying the logic of individual wrangling actions.

## Tiered Data Analysis Recipe Structure (ADR-024)

All data analysis recipes in this directory follow the **tiered structure**: a tier is its own key of the table (the key, an optional `data_engine`, then `steps`). When contributing new tests, write `tier1` and/or `tier2` that way (an outline; the real pairs in `data/` write every required key):

```yaml
data_schemas:
  test_dataset:
    ui_label: "Test dataset"
    source:
      type: local_tsv       # no path: the test file is listed in the example-data file (<recipe id>.data.yaml)
    null_values: []
    strip: false
    input_fields:
      old:
        type: String
        ui_label: old
    tier1:
      steps:
        - action: polars_rename
          mapping: { old: new }
    tier2:
      grouped:
        ui_label: "Grouped"
        from: test_dataset
        steps:
          - action: polars_group_by
            by: [new]
            maintain_order: true
            named_aggs:
              n: "pl.len()"
```

## Test Runners

- **debug_wrangler.py**: Dedicated runner for Layer 1 actions.
  - usage: `python debug_wrangler.py --data-analysis-recipe path/to/data_analysis_recipe.yaml --output <file or folder> --tier [tier1|tier2|all]`
- **test_action_recipe_pairs.py**: pytest check of the 1:1:1 pairs of every registered action (replaces the old integrity suite).

## Materialization Gate (@verify)

The `--output` argument in runners materializes the result into `tmp/`. Always verify the output data visually or via `glimpse()` before considering a task [DONE].

## Pytest — fast component contract check

```bash
PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/ -v
```

Test modules:
- `test_ui_schemas.py` — verifies the `@register_action(ui_schema=...)` entries in `ACTION_SCHEMAS`. Checks required fields, valid widget types, context tags, and that `params` keys match the actual `spec.get()` call signatures in each action function.
