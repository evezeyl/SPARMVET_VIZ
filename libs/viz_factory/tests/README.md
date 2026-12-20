# Viz Factory Artist Integrity Suite 🎨

This directory contains visual validation tests for the Electronic Artist Pillar (VizFactory).

## Tiered Data Integration (ADR-024)

The test runner (`debug_runner.py`) has been synchronized to support the tiered data lifecycle. While VizFactory primarily focuses on Tier 3 (Plot Layers), the table a plot names in `from:` is built from the steps written in the tables of the data analysis recipe (a plot holds no steps):

```yaml
analysis_groups:
  example:
    ui_label: "Example"
    plots:
      example_plot:
        ui_label: "Example"
        from: geom_point_test
        mapping: { x: "x", y: "y" }
        layers:
          - name: plotnine_geom_point
```

## Test Runners

- **debug_runner.py**: Single-plot renderer. Generates comparison plots (Baseline vs. Applied) for geoms and positions.
  - usage: `python debug_runner.py path/to/data_analysis_recipe.yaml --output_dir tmp/viz/`
- **viz_factory_integrity_suite.py**: Batch processor that renders every registered plot component and generates an integrity report.

## Baseline Comparisons

For geoms and positions, the runner automatically generates a side-by-side comparison:

- **Left**: Default (Identity) state.
- **Right**: Applied data analysis recipe state.
Artifacts are saved as PNG files in `tmp/viz_factory/`.

## Pytest — fast component contract check

```bash
PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/ -v
```

Test modules:
- `test_deco2_components.py` — DECO-2 wrappers (38 cases)
- `test_component_schemas.py` — verifies all 7 `@register_plot_component(ui_schema=...)` entries in `COMPONENT_SCHEMAS`. Checks required fields (`label`, `category`, `context`, `params`, `wraps`, `allow_extra_params`), semantic category vocabulary, and that `params` cover the core plotnine constructor surface for each geom.
