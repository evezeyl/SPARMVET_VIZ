# Checklist: `.claude/rules/rules_viz_factory.md` (149 lines, 12 headings that start with ##)

Task CONSOL-PLOT-ENGINE (2026-12-12). Target document: `.claude/design/plot_config_cascade.md` ("PE"). Source left unchanged (D-1258). An earlier checklist of this file for HOME exists (`consolidation/home/rules_viz_factory.md`); this one is the plot-engine side.

**Complete: yes.** Counts: `grep -c "^##"` = 12 (sections 1, 1a, 2 to 8, 6a, 6b, 6c).

| Element of the source (lines) | Where it went |
|---|---|
| 1-4 authority line | PE title |
| 5-19 section 1 "Artist Parity Mandate (ADR-036)": 1:1 parity of geom, stat, scale, coord, theme with plotnine; the maintenance audit at upgrades; the 1:1:1 evidence before DONE | PE 2.4 and 8. The citation ADR-036 is wrong (ADR-036 is the id sanitation): Built differs 11. The "MUST have a registration for every object" is the old mandate; ADR-106 V9 replaced it (no MUST claim; what is missing is listed); D-0212 still says full parity: settled by D-0212 and D-0213 ("Settled by Eve" in PE; build order only) |
| 21-37 section 1a names (`plotnine_`, `modif_`, `step_`; the exact next to a modified one; full parity of the 30; both spellings; shortcut deleted; values stay plotnine's own; same logic as Polars; arguments not decided) | PE 2.3 and 2.4 with D-0091, D-0092, D-0207, D-0210 to D-0214, D-0218, D-0254, D-0277. The "Status: DECIDED, not built" line is kept as "decided, not built" (Built differs 1) |
| 38-43 section 2 Law of Aesthetics: agnostic mapping, no hardcoded aesthetic defaults; typo defence by `@register_plot_component` with closest match; prefixed names apply | PE 2.2 (closest-match error) and 2.3. "No hardcoded defaults unless required for stability": PE 3.1 (the sentence on Agnostic Mapping; L1 holds only `coord_cartesian`, `facet_null`; D-0258) |
| 44-51 section 3 1:1:1 evidence loop (YAML in `tests/test_data/`, TSV, rendered PNG by the integrity suite) | PE 8; the suite and its old recipes: Built differs 4 and "Settled by Eve" (D-0051) |
| 52-65 section 4 pushdown contract: operator list, `in`/`not_in` list, `between` `[lo,hi]` and `closed`, new operators need doc and code, `dtype` key stripped | PE 7.2. "HOME passes the filters" is dropped (D-0327; the pushdown is library only: Built differs 6). The `dtype` strip note: dropped as UI-layer text of the removed injection (HOME passes none) |
| 61-62 auto axis label rule (`compute_optimisation_layer` sets rotation and size; an `element_text` overrides it) | PE 6.1 with the thresholds |
| 63 default titles (built on branch task/gallery-review, not merged) | PE 6.3: built, D-0892 (`default_titles`, `plot_config_resolver.py:442`); the "not merged" line is stale |
| 66-70 section 5 theme sovereignty: `theme_dashboard` is the authority; Seaborn, 538, Tufte registered | PE 6.2 |
| 71-81 section 6 and 6a palette injection construction: `_BUILTIN_PALETTES`, registry injected by `bootloader.get_palettes()`, never reads `config/palettes.yaml` | PE 5.2 |
| 82-96 section 6b palette recipe keys, resolution order, the schema pointer, removed keys | PE 5.1 and 5.2; the key schema is spec 7.8 |
| 97-111 section 6c scale injection table and guards | PE 5.2 (the viridis row corrected from the code: cmap, not `viridis_d`) |
| 112-138 section 7 cascade (five tiers table, names in the cascade D-0218/D-0214, resolution rule, layers exception, L3 purely visual, L5 fixed schema, HISTORICAL D-0665 banner, unknown keys PD01/PD02, the engine D-0238 to D-0240, `_apply_palette` under the cascade, implementation tasks list) | PE 3.1 to 3.4, 2.1, 5.1. The task list: see `plot_config_cascade.md.md` (section 10 row) |
| 139-149 section 8 reproducibility and the seed (ADR-090): `DEFAULT_RANDOM_STATE = 0`, layer `random_state`, factory `random_state`, numpy generator not a bare number, seed is a number (PS04, PD01, `_refuse_unseeded_layer`, D-0056), a fixed seed holds (D-0052, `fixed_seed_of`), Reshuffle only in Audit mode (D-0341), a new random component is seeded and tested | PE 4.1 and 4.2. The Reshuffle button itself: `spaces/HOME.md` |
