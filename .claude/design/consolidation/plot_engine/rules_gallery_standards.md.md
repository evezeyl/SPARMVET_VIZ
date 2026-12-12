# Checklist: `.claude/rules/rules_gallery_standards.md`, section 6 (draw path only)

Task CONSOL-PLOT-ENGINE (2026-12-12). Target document: `.claude/design/plot_config_cascade.md` ("PE"). Source left unchanged (D-1258). The rest of the file (the triplet, taxonomy, `example_meta.md`, the index, the picture key) belongs to the GALLERY document (planned).

**Complete: yes (draw path).** Section 6 has 5 bullets.

| Element of the source | Where it went |
|---|---|
| 6: `preview_plot.png` and `preview_thumb.png` are drawn by `assets/scripts/gallery_previews.py` by the app's own path: the recipe is loaded by `ConfigManager`, the table by `DataOrchestrator`, the plot by the plot engine the recipe names, as HOME draws a plot | PE 2.1 and 7.4 (one draw path: the plot engine entry and the shared build). The script itself, its options, the 960 x 600 size: GALLERY document (planned) |
| `--apply`, `--changed`, `--out`: a picture whose content differs is written only with `--changed`, so a figure never changes without a person seeing it | GALLERY document (planned); D-0401, D-0732 stand |
| The picture key `preview_plot.picture_key.json` (recipe, data, plotnine version) and the Gallery notice | GALLERY document (planned); D-0400, D-0402. The plotnine version in the key is why the engine's version is recorded (PE 2.1) |
| "Do NOT commit a bundle without a valid `preview_plot.png`" | GALLERY document (planned) |
