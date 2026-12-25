> Replaced on 2026-12-24 in `.claude/rules/rules_agent_role_bioscientist.md`: these rules were written in a second place too (or disagreed with it). The live file points to the one place; nothing here is a rule.

---

1. **NEVER use shorthand YAML syntax for wrangling or assembly steps.** Every step MUST use the `action:` key with a registered action name (`polars_<name>`, `modif_<name>`, `step_<name>`; D-0036). Shorthand like `- join: {...}` or `- mutate: [...]` is refused by the checker (ST01), and an old name without its prefix is refused with the new name (ST02). See §7 of `rules_data_analysis_recipe_structure.md` for the full canonical format.

---

They must appear as named entries in the `layers:` list. See §8 of

---

`factory_id` is refused by the recipe check (P01, unknown key; D-1222).

Use grammar-of-graphics format (ADR-083): explicit `plotnine_geom_*` layer first, all aesthetics under `mapping:`.

```yaml
ui_label: "Multi-Resistance by Country"   # the short name of the tab (there is no `spec:` key, D-0237, D-0253)
from: AMR_Profile_Joint
mapping:
  x: Year
  fill: Multiresistant
  facet_by: Country
theme: modif_theme_light
layers:
  - name: plotnine_geom_bar
    params: {}
  - name: modif_position_dodge
    params: {}
  - name: plotnine_labs
    params:
      title: "Multi-Resistance by Country"
      fill: "Multiresistant"
      x: "Year"
```

**`position` and `labels` as flat keys are NOT supported.** They are written in `layers:`, as named layers or in the `params` of a geom. See registered components in `libs/viz_factory/src/viz_factory/`.

`from:` names a table, a joined table or a named place of the recipe (case-sensitive). A plot only draws: it holds no steps (F06).

---

```yaml
analysis_groups:
  AMR_Insight:
    ui_label: "AMR Profiling Insight"
    plots:
      multi_resistance_by_country: !include 1_test_data_ST22_dummy/plots/multi_resistance_by_country.yaml   # the file holds the whole plot entry
```

- `plot_id`: snake_case only, no spaces, no emoji. `group_id`: free text, except characters no file name can hold (D-1305; `rules_data_analysis_recipe_structure.md` section 8).
- `plot_id` must be **unique within its recipe** (D-0771, D-1168); two recipes may use the same plot ids (there is no check across recipes since 2026-12-11).
