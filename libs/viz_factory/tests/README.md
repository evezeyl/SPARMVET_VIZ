# Viz Factory tests 🎨

This directory contains visual validation tests for the Electronic Artist Pillar (VizFactory).

## Tiered Data Integration (ADR-024)

The plot of a recipe follows the tiered data lifecycle. While VizFactory primarily focuses on Tier 3 (Plot Layers), the table a plot names in `from:` is built from the steps written in the tables of the data analysis recipe (a plot holds no steps):

```yaml
analysis_groups:
  example:
    ui_label: "Example"
    plots:
      example_plot:
        ui_label: "Example"
        from: table
        mapping: { x: "x", y: "y" }
        layers:
          - name: plotnine_geom_point
```

## The example of each component is its test

The hand-written test recipes, `debug_runner.py` and the integrity suite were removed (D-0051, ADR-106 V10). `test_every_yaml_example_renders.py` draws the `yaml_example` of every registered component and checks it, in a small generated recipe, with the recipe check. `debug_gallery.py` renders the plots of a recipe to PNG files. The `.tsv` files in `test_data/` stay (`libs/utils/tests/test_field_suggest.py` reads them).

## Pytest — fast component contract check

```bash
PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/ -v
```

Test modules:
- `test_deco2_components.py` — DECO-2 wrappers (38 cases)
- `test_component_schemas.py` — verifies all 7 `@register_plot_component(ui_schema=...)` entries in `COMPONENT_SCHEMAS`. Checks required fields (`label`, `category`, `context`, `params`, `wraps`, `allow_extra_params`), semantic category vocabulary, and that `params` cover the core plotnine constructor surface for each geom.
