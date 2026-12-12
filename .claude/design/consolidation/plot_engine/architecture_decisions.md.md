# Checklist: `.claude/knowledge/architecture_decisions.md` (plot, viz, palette, theme, cascade and seed entries)

Task CONSOL-PLOT-ENGINE (2026-12-12). Target document: `.claude/design/plot_config_cascade.md` ("PE"). The ADR log is a record and is not rewritten (`rules_legacy_management.md` 2b); entries stay and are marked `Superseded by` when a decision replaces them. The file has about 5,400 lines; only the entries below were read for this task.

**Complete: yes (the entries named).** A search of `architecture_decisions.md` for `plot`, `viz`, `palette`, `theme`, `cascade`, `seed` found the entries below; entries whose plot part is only a mention (ADR-024, ADR-049, ADR-075, ADR-097) are listed with what was taken.

| Entry (line) | Plot-engine element | Where it went |
|---|---|---|
| ADR-008 (79) plotnine primary | The engine is plotnine | PE 2.1 |
| ADR-019 (206) decorator-based plot component registry | `@register_plot_component` | PE 2.2 |
| ADR-020 (216) data-agnostic plotting manifest | Data-agnostic plot entries | PE 3.3 and `recipe_format_spec.md` 7.7 |
| ADR-024 (257) tiered wrangling; "Tier 3 predicate pushdown interface" | The pushdown as the Tier 3 interface is STALE (D-0327, P06) | PE 7.2, Built differs 6; the library path is agent-only residue (PE "Open for Eve" point 4, settled in policy) |
| ADR-034 (454) aesthetic error handling | The pre-check of a mapped column with the closest columns, fail fast, and the one error form | PE 7.3 (first paragraph and the rest) |
| ADR-035 (467) Gallery taxonomy | Not parity: the citation in `rules_viz_factory.md` is wrong | Built differs 11 |
| ADR-036 (481) id sanitation | Not plotnine parity: wrong citation | Built differs 11 |
| ADR-049 (1257) per-plot T3 audit scoping | Where `aesthetic_override` lived | PE 3.4 (authoring removed by D-0665; scope is now the place, `home_audit_*` pages) |
| ADR-059 (1828) `breaks_integer` | An option of the `scale_x/y_continuous` modified components (`scales/core.py`) | PE 2.2 (a `modified` component; the option list is the component's `ui_schema`) |
| ADR-075 (2719) component `ui_schema`, `description`, `yaml_example` | The schema fields | PE 2.2 |
| ADR-079 (3459) runtime error discipline | Where unknown-key warnings and plot warnings flow | PE 7.3 |
| ADR-081 (3730-3812) palette registry and injection | Registry, injection, guards. The text says `scale_*_viridis_d`: the code uses cmap | PE 5.2; Built differs 7 |
| ADR-083 (3949-4020) canonical plot model | normalise/serialise | PE 3.3 |
| ADR-090 (4360-4415) reproducibility, seed | Seeds, order, null refused | PE 4. Its older "null = new each render" is replaced by D-0056 |
| ADR-097 (4822) reproducible export | The export writes the seeds | PE 4.2 and `export_specification.md` |
| ADR-104 (5330-5356) no silent error; the recipe is the scientific document | One error form; a fixed seed holds | PE 1, 4.1, 7.3 |
| ADR-106 (5380-5406) the visualisation library follows the recipe standard, V1 to V10 | V1 field, V3 exact parameters, V5, V7, V8 built; V1-B names; V9 parity; V10 old test recipes not built | PE 2.2 to 2.4, 7.3, 8; the status "BUILT: V5 only" is stale: Built differs 9 |

Proposed ledger marks and ADR notes are in the report (`tmpAI/reports/consol_plot_engine_builder.md`).
