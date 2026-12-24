> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/workflows/viz_factory_implementation.md`. Below is the old wording of the sections that changed; it is not a rule.

## 1. Specification & Contract

- **Source Material**: Search `EVE_WORK/reference/plotnine_api_context.md` for the component signature and available parameters.
- **Contract Definition**: Define the `mapping` and `params` dictionary schema for the data analysis recipe.

## 3. The Artist Law Triplet (Evidence Loop)

No component is complete without an automated triplet test in `libs/viz_factory/tests/test_data/`:

1. **Data (`{component}_test.tsv`)**: Create a minimal TSV file with synthetic data suited for the component.
2. **Data analysis recipe (`{component}_test.yaml`)**: Define a data analysis recipe that MUST strictly follow the standards dictated in `[rules_data_analysis_recipe_structure.md](../rules/rules_data_analysis_recipe_structure.md)` and that additionally:
    - Points to the TSV via a `data_path` key.
    - Defines the aesthetic `mapping`.
    - Includes the new component in the `layers` list.
3. **Artifact Generation**: Run the **Unified Test Runner** from the project root:

    ```bash
    ./.venv/bin/python libs/viz_factory/tests/debug_runner.py libs/viz_factory/tests/test_data/{component}_test.yaml
    ```

4. **Verification**: Confirm the high-resolution plot is materialized at `tmp/viz_factory/USER_debug_{component}.png`.
