# Checklist: `assets/gallery_data/TAXONOMY_CHEATSHEET.md` (125 lines)

**Complete: yes.** Method: read in full. GL = `.claude/design/spaces/GALLERY.md`; spec = `libs/utils/src/utils/recipe_spec.yaml` (axes at line 342, terms 344-359).

| Element | Disposition and state |
|---|---|
| Header: "the single source of truth for all allowed values" | superseded in intent by D-0399 (the spec holds the words and meanings, the cheatsheet is generated, a test fails if they differ). Built state: the cheatsheet is written by hand and no generator or test exists: GL section 3 and 14; task GALLERY-TAXONOMY-ONE-SOURCE (`tasks.md:1063`) |
| Axis 1 Family: Comparison, Correlation, Distribution, Evolution, Part-to-Whole, Ranking, with a meaning each | words: the spec (identical list, `recipe_spec.yaml:344`); meanings: GL section 3 points; the help on screen is D-0404 (not built) |
| Axis 2 Data Pattern: the table of eleven values with icons (`2 Categorical` is in the table, line 35; D-0903) | words: spec (`recipe_spec.yaml:346`); meanings are inputs of the spec text; the `3 Numeric (Matrix)` example "(var1, var2, value)" disagrees with the recipe of `heatmap_correlation` (columns typed String): kept in `studies_gallery_verify.md` conflicts 2; GL section 3 states the pattern is typed by the author and advised against the data (D-0402) |
| Axis 3 Difficulty: Simple / Intermediate / Advanced: "single geom, no wrangling", "multiple geoms", the rules | counting rule: D-0402 (three typed tags are checked); the exact rule is PROPOSED to Eve first and not decided: GL section 12 (waits). The old rule disagrees with examples (`tile_simple`, `line_simple`): `studies_gallery_verify.md` conflicts 3 |
| Axis 4 Show: change, comparison (added by D-0903; line 66), distribution, frequency, normality, proportion, ranking, relationship, trend, uncertainty | words: spec; GL section 3 |
| Axis 5 Sample size: any, individual points, medium+, large, with "n < about 200, n >= 50, n >= 500" style hints | words: spec; counting: D-0402, not decided (GL section 12) |
| Axis 6 Primary geom: the first geom or stat layer; the allowed list | built as first layer (`taxonomy.py:32`); D-0398 says all layers: GL section 14; the list of allowed plotnine names is not a typed vocabulary (the checker does not judge it: `studies_gallery_study.md` row 14) |
| Icons: 📊 🔢 📈 ⚙️ 🎯 📏 | the spec's `display` list (the icons are data, allowed: `rules_code_quality.md`); GL section 3 |
| Tag strip format `> 📊 ... · 📏 ...` | GL section 2 |

Counts: 9 rows, all with a disposition. The file stays where it is until D-0399 is built (GL section 12).
