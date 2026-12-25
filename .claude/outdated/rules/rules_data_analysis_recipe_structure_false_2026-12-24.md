> Replaced on 2026-12-24 in `.claude/rules/rules_data_analysis_recipe_structure.md` (D-1892): these sentences and examples did not agree with the code. The live file is right; nothing here is a rule.

---

one file per tier; a tier file holds `steps` (and an optional `data_engine`) and is included as `tier1: !include <file>` (D-0250).

---

MUST be cast to `int` or `string` in the Tier 2 assembly

---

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

---

```yaml
analysis_groups:
  <group_id>:                         # free text (PROVISIONAL, see below); letters allowed
    ui_label: "Human-readable group name"
    plots:
      <plot_id>:                      # snake_case with letters (the Nordic ones too), hyphen allowed (D-1344); unique within this recipe (D-0771: two recipes may use the same ids)
        ui_label: "Human-readable plot name"
        # the plot content is written here (target_dataset, mapping, layers, ...), or the WHOLE entry is in a file:
      <other_plot_id>: !include <basename>/<subdir>/<other_plot_id>.yaml
```

---

(`ui_label`, `target_dataset`, `mapping`, `layers`, ...) and no wrapper key

---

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

---

They must appear as named layers. See registered components
---

- `join/`: Defines the join steps (the `steps` of a tier, included as `tier1: !include <file>`) for joining multiple ingredients into a collection. One file per join block (e.g., `AMR_Profile_Joint.yaml`). Top-level data analysis recipe key: `joins:`.
