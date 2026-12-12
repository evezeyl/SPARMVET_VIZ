# Checklist: `.claude/design/plot_config_cascade.md` (old version, 350 lines, 13 sections)

Task CONSOL-PLOT-ENGINE (2026-12-12). Target document: `.claude/design/plot_config_cascade.md` itself, rewritten in place as "Plot engine" ("PE"). The old text is in git (`git show da29d18b:.claude/design/plot_config_cascade.md`). "spec" = `recipe_format_spec.md`.

**Complete: yes.** Every section of the old page is listed. Line ranges are those of the old file.

| Element of the source (old lines) | Where it went |
|---|---|
| 1-8 title, status, authority | PE title and status line |
| 9-16 section 0 TL;DR (five tiers, one resolver, layers append-then-dedupe, L3 visual only, L5 fixed schema) | PE 3.1, 3.2, 6.1, 3.4 |
| 17-28 section 1a "where merging happens today" (three scattered merge sites) | Dropped: describes the state of 2026-05-10 before the resolver; the resolver is built (PE 3.1) |
| 29-38 section 1b "T3 aesthetic_override state" (not wired) | Replaced by D-0665 and PE 3.4 (what remains of L5) |
| 39-51 section 1c "plot_defaults schema today" | Replaced: key list in spec 7.8; behaviour in PE 5.1 |
| 52-72 section 2 the cascade table L1-L5, note on the built-in theme; 66-68 the conflict rule (higher tier wins silently); 69-71 why optimisation is L3 (a computed default: fills what the entry did not say, never overrides it) | PE 3.1 (conflict rule) and 6.1 (first paragraph, why L3); the no-theme rule is D-0258 (PE 3.1, 6.2) |
| 73-116 section 3 the resolver, signature, `_BUILTIN_DEFAULTS`, provenance, pure function | PE 3.1 (current signature `resolve_plot_config(raw_spec, plot_defaults, df_collected, *, aesthetic_override=None)`, `plot_config_resolver.py:558`). The old pseudo-code is dropped: stale |
| 117-140 section 4 layers append-then-dedupe, the dedup table | PE 3.2 (rules re-read from `_layer_dedup_key`, `:128`; the partial theme and the facet settings are newer than this text) |
| 141-158 section 5a L3 scope locked | PE 6.1 |
| 160-163 section 5b current heuristic "`compute_optimisation_layer` lines 438 to 522" | PE 6.1 (the thresholds are listed from the code, `:468-556`) |
| 164-175 section 5c future heuristics (density jitter, facet spacing, legend ncol) | PE 6.1 last paragraph as "not built, not decided" |
| 176-181 section 5d two-pass render | PE 6.1 last paragraph |
| 182-218 section 6 L5 schema (`fill_color`, `fill_palette`, `color`, `alpha`, `shape`, `size`, `theme`; mutex; first-geom rule; HISTORICAL banner D-0665) | PE 3.4 (table of what the resolver still reads). `color`/`alpha`/`size`/`shape` are stored, never applied: Built differs 2; the feature is deferred (D-0120, D-0145, D-0665(a)) and the dead path is agent housekeeping (PE "Open for Eve" point 3). The `aesthetic_override` node YAML example: dropped (authoring removed, D-0665) |
| 219-246 section 7 `plot_defaults` schema, allowed keys, per-plot override | Allowed keys: spec 7.8 (PE points to it). Behaviour and the four removed keys: PE 5.1 (D-0220, D-0242). The "unknown key = warning" text is stale: PD01 is a checker error; the factory still warns (Built differs 5) |
| 247-286 section 8 render path pseudo-code | Dropped: stale; the real path is PE 3.1 and 7.3 |
| 287-296 section 9 backward compatibility (factory_id translation, flat aesthetic promotion moved into the resolver) | Replaced: both now raise `VisualizationError`; PE 3.3 |
| 297-311 section 10 implementation tasks (VIZFAC-RESOLVER-1, RENDER-WIRE-1, T3-OVERRIDE-1, T3-EXPORT-1, DEFAULTS-DOCS-1, BLUEPRINT-FORM-1) | Done: RESOLVER-1, RENDER-WIRE-1, DEFAULTS-DOCS-1. T3-OVERRIDE-1 and T3-EXPORT-1: made obsolete by D-0665 (authoring removed). BLUEPRINT-FORM-1: not built, D-0246 (PE 5.1) |
| 312-331 section 11 truth table | PE 3.2 last line and PE 8 (the test `test_plot_config_resolver.py` keeps the table) |
| 332-341 section 12 out of scope (two-pass, new heuristics, per-app-features defaults, theme inheritance, propagation across plots) | PE 6.1; per-app-features plot defaults and theme inheritance: dropped (never decided, no record); propagation across plots: removed by D-0665 |
| 342-350 section 13 references (ADR-024, ADR-049, ADR-079, rules pages, `design_t3_export_threading.md`) | PE "Sources consolidated"; `design_t3_export_threading.md` is the export's (see `consolidation/export/`) |
