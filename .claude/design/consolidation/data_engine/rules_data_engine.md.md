# Checklist: `.claude/rules/rules_data_engine.md (108 lines)`

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes**

Every line range of the file is listed once (header, sections 1 to 7). The recipe-format parts were already taken by CONSOL-RECIPE-FORMAT (`consolidation/recipe_format/rules_data_engine.md.md`); the engine parts are all in DE.

| Element of the source (lines) | Where it went |
|---|---|
| 1-12 header, authority | DE intro (status line, rule of the page) |
| 13-16 section 1: the 3-tier lifecycle, 22-minute render bottleneck | DE section 4 ("Why tiers"). The 22-minute figure is kept as history in one clause |
| 17-19 Before Tier 1: the read of the files, the completion of the ids, no T0 (D-0572 to D-0599, D-0613) | DE sections 2 and 3 |
| 21-23 Tier 1 definition (Trunk, shared by all plots of a source) | DE section 4 |
| 24 Tier 1 persistence (older naming removed at start, in `tables` and `audit_tables`, and at the opening of a recipe): one Parquet per table, `<recipe id>@<table>.parquet`, the one folder, helper asks, older naming removed at start and opening, `@` refused, orphan tier 3 removed at opening (D-0771, D-0739) | DE section 6 (names, folders, clean-up table) |
| 25 Tier 1 cache key: footer key, series of labelled parts, version 6, never reuse an anchor by file name (ADR-089, ADR-101, D-0025, D-0240) | DE section 7.1 and section 6 (read back only on equal key) |
| 26 Instruction: shared transformations as early as possible in tier 1 | DE section 4 (Advice) |
| 28-30 Tier 2 definition ("e.g. all heatmaps using the same filtered subset") | DE section 4; tier 2 may filter: DE O1, settled (agent-only) |
| 31 Tier 2 persistence: one Parquet per join with non-empty tier2, `tier2_key`, `materialize_tier2` read back on a matching key, else recomputed from the valid Tier 1 (fork issue #10) | DE sections 4 and 6; "per join" is Built differs (per collection, DE Built differs table) |
| 32 Where the build lives: parts, store, explanations, draw in `app/shared/build.py`; HOME keeps files, keys, cache, audit copies; test `test_shared_build_parts.py` | DE section 8 (table of parts, "What stays HOME's") |
| 33 Bifurcation Point Rule | DE section 4 |
| 35-37 Tier 3 definition (T1 feeds T2 feeds T3 feeds the plot; D-0024, D-0179, D-0343) | DE section 4 |
| 38 Tier 3 execution: `materialize_tier3` the one reader; stored when own steps; audit-copy table stored nowhere (PROVISIONAL); parts `a1 a2 a3` in the keys | DE sections 4, 7.1, 10.2 |
| 38 (part) "Exploration filters never reach it (D-0327); in Audit mode the audit steps are applied on top of it; HOME reads the tables of that copy" | Belongs to HOME (what HOME shows and reads). The engine side of the copy tables: DE section 10.2 |
| 39 Handoff: only the leaf is collected before the plot engine | DE section 4 (Who reads tier 3) |
| 41 The trial of an audit step: audit copy plus tried step in `audit_trial/<token>`, one per session, never in the audit folder, placeholder reason, "the same" signature, apply moves tables by footer key, folders emptied at the listed moments, `clean_trials` at start | DE section 10.3 |
| 41 (part) HOME wiring: `PlaceTrial` per browser session, `trial_state`, `session.on_ended`, `trial_handlers._add`, key check in `AuditRun._stored_scan` (FLOW-1, FLOW-2), the test `test_audit_shared_folder.py` | Wiring belongs to HOME. The key check and the shared audit folder: DE section 10.2; the test is named in DE section 10.3 |
| 45 The opening of a recipe: what is built, proof draw, no refusal at opening (ADR-107), progress line, 1,000,000-row warning (D-0363), data not usable not opened, old wording archived | DE section 11 |
| 45 (part) HOME wiring of the opening: handlers, toast, notice `#home_opening_problems` (2026-12-05) | Belongs to HOME. DE section 11 names the handler file |
| 49-53 section 2: homogeneity, signature, atomicity | DE section 5.2 |
| 54 Determinism (ADR-090), `test_deterministic_order.py` | DE section 5.3 |
| 55 1:1:1 naming law | DE section 5.2 (1:1:1 row) |
| 56 Documentation standard (`description`, `yaml_example`, `wraps`) | DE section 5.2 |
| 58-77 section 3: tiers as keys, flat list rejection (ADR-024, D-0250) | Already in spec (7.5, consolidation/recipe_format); the engine facts (identity, `data_engine`) in DE sections 4 and 5.1 |
| 79-89 section 4: data contract, `input_fields`, identity transformations (ADR-013, ADR-014) | Recipe side: spec. The identity rule: DE section 4. `output_fields` removed: DE section 4 (published columns) |
| 91-98 section 5: Polars parity, names, maintenance, goal (D-0036) | DE section 5.2 (parity, names, inventory audit on a major release) |
| 100-103 section 6: scientific audit protocol, `debug_wrangler.py`, `debug_assembler.py` | DE section 12 |
| 105-108 section 7: retention rule, naming rule, rename early | Advice to the recipe maker: spec 13.1 (already there); the published-columns rule: DE section 4 |
