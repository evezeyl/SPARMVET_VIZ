# Gallery Asset Standards (rules_gallery_standards.md)

**Authority:** Enforced on all static gallery assets in `assets/gallery_data/`.

## 1. The Scientific Triplet (Mandatory Files)

Every gallery bundle directory MUST contain exactly:

- **`data_analysis_recipe.yaml`**: The executable logic: a standard recipe of format 1, checked in the `gallery` profile (D-0039, DEC47; D-0251).
- **`example_data.tsv`**: A representative dataset (tab-separated).
- **`example_meta.md`**: High-density scientific guidance and author metadata.
- **`preview_plot.png`**: The rendered evidence of the visualization.

`example_meta.md` is the guide of the example: HOME and BLUEPRINT show it where a recipe shows its guide (D-1662).

A fifth file, `preview_plot.picture_key.json`, is written by the script that draws the picture (never by hand): the key of the recipe, the data and the plotnine version the picture was drawn from (ledger `D-0400`). A sixth file, `preview_thumb.png`, is written by the same script (every one of the 34 bundles holds it).

The invented data of a Gallery example is made by `assets/scripts/gallery_synthetic_data.py` (fixed seeds, for the 10 examples it lists with `--list`; `app/tests/test_gallery_synthetic_data.py` checks it), and the `example_meta.md` of such an example names the script in its "About the data" section.

## 2. Taxonomy Requirements (6-Axis, ADR-063)

The plot entry of the example holds a `taxonomy` mapping with five axes; the sixth, `geom`, is derived from the first `geom_*` or `stat_*` layer and is not typed (D-0034, D-0039, DEC47; built in all bundles, e.g. `assets/gallery_data/bar_simple/data_analysis_recipe.yaml`). The name of the example is the `ui_label` of the plot entry; the keys of `info` are listed below (§2-info):

```yaml
info:
  ui_label: Example Name
  submission_date: 'YYYY-MM-DD'
analysis_groups:
  example:
    ui_label: Example
    plots:
      example_plot:
        ui_label: Example Name
        taxonomy:
          family: Distribution             # 📊  see §2a
          pattern: 1 Numeric, 1 Categorical  # 🔢  see §2b
          difficulty: Intermediate         # 📈  Simple | Intermediate | Advanced
          show: distribution               # 🎯  see §2c
          sample_size: medium+             # 📏  see §2d
        # ⚙️ geom: derived from the first geom_* / stat_* layer
```

**Canonical reference:** `assets/gallery_data/TAXONOMY_CHEATSHEET.md` — single source of truth for all allowed values and icon assignments. Do NOT invent new values; add them to the cheatsheet first if needed.

### §2a — 📊 Family (Purpose)
`Comparison` · `Correlation` · `Distribution` · `Evolution` · `Part-to-Whole` · `Ranking`

### §2b — 🔢 Data Pattern
`2 Categorical` · `1 Numeric` · `1 Numeric, 1 Categorical` · `1 Numeric, 2 Categorical` · `1 Numeric, 2 Categorical (Faceted)` · `2 Numeric` · `2 Numeric, 1 Categorical` · `2 Numeric, 1 Categorical (Faceted)` · `3 Numeric (Matrix)` · `1 Year, 1 Numeric` · `1 Year, 1 Numeric, 1 Categorical`

### §2c — 🎯 What it Shows
`change` · `comparison` · `distribution` · `frequency` · `normality` · `proportion` · `ranking` · `relationship` · `trend` · `uncertainty`

### §2d — 📏 Sample Size
`any` · `individual points` · `medium+` · `large`

### §2-info — the `info` block of an example (D-0902, D-0917, D-0937; PROVISIONAL words)

Every example carries, in the `info` of its recipe, five required keys; the `gallery` profile refuses an example that lacks one, with one message (code GP08) per key:

| Key | Meaning |
|---|---|
| `ui_label` | the name |
| `description` | a short description |
| `contact` | who to contact when something is wrong; for now the repository's issues, `https://github.com/evezeyl/SPARMVET_VIZ/issues` (how to contribute: `CONTRIBUTING.md`) |
| `submission_date` | the day the example was submitted |
| `source_url` | PROVISIONAL (Eve confirms the reading): the page the METHOD of the example came from, the link of its "Inspiration & Resources". The data are invented (see "About the data" of `example_meta.md`), so this is not a data source. The Gallery shows it as "Method source" |

Design (where the Info panel shows these keys; an edit of `info` changes the key of the picture, D-0989): `.claude/design/spaces/GALLERY.md` sections 4.2 and 7.


### §2e — ⚙️ Primary Geom
The exact plotnine function name (lowercase, underscore). Must be the first `geom_*` or `stat_*` layer in the example. See `TAXONOMY_CHEATSHEET.md` for the full allowed list.

## 3. example_meta.md Standard Format (ADR-061, ADR-063)

All `example_meta.md` files follow a 3-tier structure:

```markdown
## [Example Name]

> 📊 Family · 🔢 Data Pattern · 📈 Difficulty · ⚙️ geom_name · 🎯 show_value · 📏 sample_size_value

### Section Heading
…
```

- `##` = example name (h2) — NOT `# Steps Metadata: …`
- `>` blockquote = 6-field taxonomy tag strip on the line immediately after the h2
- `###` = content section headings (Suitability, Data Schema, Transformation Logic, etc.)
- Icon assignments MUST match the cheatsheet exactly: `📊 🔢 📈 ⚙️ 🎯 📏`

## 4. VizFactory Layer Format

Examples use the VizFactory data analysis recipe format. **Do NOT use `geom:` as a layer key** — use `name:`. Mapping belongs at the global `mapping:` key under the plot, not per-layer.

Correct:
```yaml
analysis_groups:
  example:
    ui_label: Example
    plots:
      my_plot:
        ui_label: My plot      # the plot entry holds the content directly: there is no `spec:` key
        mapping:
          x: column_a
          y: column_b
        layers:
          - name: plotnine_geom_point
```

Wrong (both errors):
<!-- example: refused PS04 -->
```yaml
analysis_groups:
  example:
    ui_label: Example
    plots:
      my_plot:
        ui_label: My plot
        layers:
          - geom: plotnine_geom_point   # ← wrong key
            mapping: {x: column_a}  # ← mapping belongs at plot level
```

## 5. The Pivot-Index Integrity Gate

- `gallery_index.json` is the sole source of truth for the UI.
- Direct editing of the index is FORBIDDEN.
- Regenerate via `assets/scripts/refresh_gallery.py` (or `gallery_manager.rebuild_index()`).
- Any bundle missing a required taxonomy field will be excluded from the index.

## 6. Preview PNG Generation

- `preview_plot.png` (and its thumbnail `preview_thumb.png`) is drawn by `assets/scripts/gallery_previews.py`, by the app's own path: the recipe is loaded by `ConfigManager`, its table is built by `DataOrchestrator`, the plot is rendered by the plot engine the recipe names, exactly as HOME draws a plot; every picture has one standard size, 960 x 600 pixels.
- Run it after adding or updating any example (from the project root; `--help` explains every option):
  ```bash
  PYTHONPATH=. ./.venv/bin/python assets/scripts/gallery_previews.py [--only name ...] [--apply] [--changed]
  ```
Design (what the script does without and with `--apply` and `--changed`): `.claude/design/spaces/GALLERY.md` section 7.

- Do NOT commit a bundle without a valid `preview_plot.png`.
Design (the key of the picture, D-0400): `.claude/design/spaces/GALLERY.md` section 7. `preview_plot.picture_key.json` is written by the script and is never edited by hand.

