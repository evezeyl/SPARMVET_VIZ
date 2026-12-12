# Checklist: `.claude/rules/rules_data_analysis_recipe_structure.md`

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: complete for its format part**

**Stays in the source** until the target documents exist: section 11 and 11a (HOME's gate on screen: `spaces/HOME.md`), section 13 (the process of the completion of the ids: CONSOL-DATA-ENGINE), the palette resolution of section 10b and the theme default (CONSOL-PLOT-ENGINE). The format parts are in the spec.

| Element of the source | Where it went |
|---|---|
| 1 Basename mirroring, 2 directory taxonomy, 3 structural authority reference | spec 6.1 (last bullet) |
| 4 Documentation and appendix mandate | belongs to `rules_documentation_aesthetics.md` (docs sync) and the appendix file; the reference file is named in spec 6.1 |
| 5 The published columns: last `polars_select` | spec DEC23 (2.1) and 7.6 |
| 6 Biological typing and discrete plotting (cast numeric categories) | spec 7.4 (types) and the two-step cast in `rules_agent_role_bioscientist.md` (role rule); the plotting effect belongs to the plot engine document (planned task CONSOL-PLOT-ENGINE) |
| 7 Canonical steps syntax, YAML boolean trap `on` | spec 7.5 (action key, quoted `on`, T07), 7.6 (`right_ingredient`), 12 (forbidden shorthand) |
| 8 `analysis_groups` structure, plot ids, visible labels, `ui_label`, plot spec file structure | spec 7.7 (including the group id rule; O11 settled by D-1279), 7.8, 10 (X5, removed), 16 (plot ids); the "DEPRECATED factory_id" banner is stale (removed key, spec section 12) |
| 9 Authorized data types of `input_fields`, primary key rule (E03) | spec 7.4 and section 11 (E03) |
| 10 `plot_defaults` (allowed keys 10a, `palette` 10b, `theme` 10c, built-in palettes) | allowed keys, key types, palette value rules, resolution order, guards, theme default: spec 7.8 ("The values of `plot_defaults`"); "extend by ADR amendment" is settled by D-1259, D-1260 (spec section 21, Settled); the palette rendering belongs to CONSOL-PLOT-ENGINE |
| 11 Recipe load errors (ADR-087), 11a HOME gate (ADR-107), 11b checks | the gate on screen belongs to `spaces/HOME.md`; the check list of the gate: spec section 11 and 14; names too long (D-1117): spec section 16 |
| 12 The `id:` key equals the file name (ADR-092) | spec section 16 |
| 13 Completion of the ids (process, check codes, J16) | the `completion` block, J16, S10, S11 in spec 7.3; the process belongs to the data engine document (planned task CONSOL-DATA-ENGINE); the id-log path is settled (spec section 21, Settled O6) and this section's `<recipe id>` form is stale |
| 14 The metadata declared only with another table (S10, S11, J17) | spec 7.3 and section 11 |
