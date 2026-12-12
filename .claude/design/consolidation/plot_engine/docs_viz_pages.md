# Checklist: `docs/` pages on plots and the visualisation factory

Task CONSOL-PLOT-ENGINE (2026-12-12). Target document: `.claude/design/plot_config_cascade.md` ("PE"). The pages are NOT edited: the user book follows later (D-1260). This list says what each page holds, where it is covered in PE, and what is stale, so that the book task can correct it.

**Complete: yes (four pages read in full; `docs/user_guide/viz_gallery.qmd`, 72 lines, not read: it belongs to the GALLERY document).**

| Page (lines) | Element | Where it is in PE, or what is stale |
|---|---|---|
| `docs/workflows/visualisation_factory.qmd` (200) | The factory in the flow: component registry, the recipe plot entry, tier 3 pushdown, the Aesthetic gate, "Tier 3 Annotation Gate" modal and Apply gating | PE 2, 3, 7.2, 7.3. STALE: cites ADR-036 as the "Artist Parity Mandate" (ADR-106 V9, Built differs 11); the theme list names `theme_publication` (registered as an own component; the page's list is not verified); two sections are numbered 6; the pushdown list omits `between`; the Annotation modal and the Apply gate no longer exist (D-0672, FLOW-3) |
| `docs/appendix/viz_factory_rationale.qmd` (158) | Why the factory is built this way, historical deviations, `coord_polar` deferred note, a HISTORICAL gallery block | History, not a rule: stays in the book. The `coord_polar` note: not verified against the registry |
| `docs/appendix/viz_factory_components.qmd` (532) | The component gallery with examples (sections 0 to 7) | The component catalogue and `yaml_example`s: PE 2.2 points to the registry (the page should be generated from it). STALE: it presents `scale_fill_viridis_d` as a plotnine scale; the registry has only the cmap forms (Built differs 7); a name list that shows no prefix is current, because the rename is not built (Built differs 1) |
| `docs/user_guide/reproducible_plots.qmd` (85) | The seed, the order of rows, what the export records; the Reshuffle text | PE 4; Reshuffle: `spaces/HOME.md`. The text "HOME draws a new seed per session" must not appear (D-0056): not verified in this page |
| `docs/foundations/reproducibility_same_input_same_output.qmd` (lines 19, 41, 77; read by the HOME checklist) | The seed rule; the Reshuffle pin stored in `t3_plot_overrides` and exported as `random_seed` | PE 4; `home/docs_pages.md` row 112 |
