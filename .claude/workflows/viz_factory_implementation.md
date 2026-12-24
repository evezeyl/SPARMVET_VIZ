---
description: Unified Workflow for Viz Factory Layer Implementation (Artist Pillar)
---

# 🎨 Viz Factory Implementation Workflow

This workflow defines the mandatory process for implementing new plotting components (geoms, scales, themes, etc.) in the **Artist Pillar**, ensuring adherence to the **Artist Law** and **Violet Law**.

## 1. Specification & Contract

- **Source Material**: the signature of the component in the installed plotnine (`help(plotnine.<name>)`).
- **Contract Definition**: Define the `mapping` and `params` dictionary schema for the data analysis recipe.

## 2. Implementation Phase

- **Logic**: Implement and register the component in the appropriate `libs/viz_factory/src/` subdirectory (e.g., `geoms/core.py`).
- **Registration**: Use the `@register_plot_component("name")` decorator.
- **Imports**: Ensure all necessary Plotnine classes are imported in the target file.

## 3. Tests (Evidence Loop)

The component's `yaml_example` is its recipe: `libs/viz_factory/tests/test_every_yaml_example_renders.py` renders and draws it. `test_registry_audit_vs_plotnine.py` and `test_component_plotnine_field.py` check it against plotnine. A behaviour of its own gets a test of its own that can fail. The names with `plotnine_`, `modif_`, `step_` are decided and not built (`rules_viz_factory.md` section 1a).

To look at a plot of a recipe: `libs/viz_factory/tests/debug_gallery.py` (`--help`).

## 4. Documentation & Task Closure

- **README Update**: Add the component to the "Key Components" list in `libs/viz_factory/README.md`.
- **User Documentation**: Append the component and its usage example (using `{{< include ... >}}`) to `docs/workflows/visualisation_factory.qmd`.
- **Task Closure**: Mark the component as completed in `.claude/tasks/tasks.md`.

## 5. Summary Presentation

- Present the generated PNG to the user.
- Provide the final documentation diff for verification.
- HALT: Only continue with next component after @verify
