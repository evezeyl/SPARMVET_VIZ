# Checklist: `libs/viz_factory/README.md` (341 lines, 34 lines that start with ##)

Task CONSOL-PLOT-ENGINE (2026-12-12). Target document: `.claude/design/plot_config_cascade.md` ("PE"). Source left unchanged (D-1258). The README is the library page for a developer who installs the library alone; it stays, and a later task reduces its duplicated rules to a pointer to PE (Open for Eve is not needed: the rules live in PE, the README keeps the install, I/O, component catalogue and the `ui_schema` guide).

**Complete: yes.** `grep -c "^##"` = 34, all covered below.

| Element of the source (lines) | Where it went |
|---|---|
| 3-6 Purpose; 7-11 I/O (`pl.LazyFrame` and a recipe in, a `ggplot` out) | PE 1 and 9; stays in the README |
| 12-19 Tiered data consumption (T2 standard, T1 identity fallback, "interactive recalculation: filters re-process the Leaf") | The T1/T2/T3 flow: `data_engine.md` section 4. The last bullet is STALE: an exploration filter never reaches a plot (D-0327); the plot reads T3 only (D-0343). Dropped from PE, to be corrected in the README by the follow-up |
| 20-23 Architectural features: Visual Cookbook (ADR-033) | The educational split-pane documentation is the Gallery guidance (`example_meta.md`): GALLERY document (planned) |
| 24-50 Canonical plot format (ADR-083), the engine, the migration of `factory_id` | PE 2.1, 3.3. The migration sentence: dropped (the key raises; tombstone logic) |
| 51-66 Plot config resolver, the five-tier cascade | PE 3.1 |
| 67-77 Public functions | PE 3.1, 3.3, 4.2, 6.3 and the code map PE 9 |
| 78-83 The seed of the random layers (SEED-HOLDS-1, ADR-104) | PE 4 |
| 84-100 Palette injection (ADR-081) and the scale table | PE 5.2 (viridis row: cmap) |
| 101-108 Smart default hierarchy | PE 3.1 (one cascade) |
| 109-122 Tier 3 predicate pushdown (UI filters): the operator table; "an unknown operator is ignored"; "`filters` injected by `home_theater.py`"; "the two filter paths are not covered yet: wait for FILTER-UNIFY-1" | PE 7.2. The three claims are stale: Built differs 3, 6; the unknown-column path now raises the plain plot error (PLOT-TABLE-ORDER-1) |
| 123-144 Auto axis label adjustment (IU-7) tables | PE 6.1 (thresholds re-read from the code, `plot_config_resolver.py:468-556`) |
| 145-153 Default axis and legend titles (D-0892) | PE 6.3 |
| 154-160 Aesthetic validation gate (ADR-034) | PE 7.3 (the check that a mapped column exists and the one error form) |
| 161-176 One error form (VIZ-STANDARD-1, V6 and V7); how a failed plot and a warning reach the user | PE 7.3 |
| 177-180 Theme rule (D-0244) | PE 3.2 and 6.2 |
| 181-185 Documentation | Stays; the docs pages: `docs_viz_pages.md` |
| 186-192 Library integrity status (191 components; the integrity suite cannot pass) | PE 8, Built differs 4; the 191 is verified by the run of 2026-12-12 |
| 193-208 Key components (Violet standard) | The Violet law is a documentation format of the docs: stays in the README and `rules_documentation_aesthetics.md` |
| 209-244 Tests: pytest contract check, the integrity suite, the single-component CLI render | PE 8 |
| 245-333 Component UI schema (ADR-075): fields, `exact_parameters` (ADR-106 V3), the category vocabulary, `allow_extra_params`, `viz_factory.arguments`, the catalogue accessor, tests | PE 2.2 (the fields and the `exact` read); the full schema guide stays in the README (developer reference, not a decision page) |
