# Checklist: ``docs/foundations/data_tiering_adr.qmd`, `reproducibility_hash_schema.qmd`, `reproducibility_same_input_same_output.qmd``

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes**

User-facing pages of the documentation site. They are not edited here (documents-only task on the design page); the stale statements are listed so that a documentation task can fix them from DE.

| Element of the source (lines) | Where it went |
|---|---|
| data_tiering_adr.qmd 1-9 title, picture (UML sequence) | Not engine: documentation page; stays |
| data_tiering_adr.qmd 10-18 the "Prepped Chef" analogy, the "Reverse Short-Circuit" rule | Concept kept in DE section 4 ("Why tiers") and section 7 (key check); the analogy stays in the page |
| data_tiering_adr.qmd 19-27 Tier 1: Anchor via `persistence/anchor.py` and `pl.sink_parquet()`, written to `tmp/session_anchor.parquet`, evaluated only at launch or when the data/YAML changes, path authority, short-circuit `materialize_tier1` against `tier1_key` | STALE: the anchor is `libs/transformer/src/transformer/anchor.py` (no `persistence/` folder), the file is `<recipe id>@<table>.parquet` in the tables folder (DE section 6), the key check is at every read (DE sections 6, 7). The page should be updated from DE |
| data_tiering_adr.qmd 28-34 Tier 2: `materialize_tier2()` runs `scan_parquet` on the anchor, stored `<name>__T2.parquet` only when `tier2` is non-empty, key reused | Matches DE sections 4 and 6 (written with the filename without the recipe id: STALE form) |
| data_tiering_adr.qmd 35-39 Tier 3: "dynamic view", "predicate pushdown unique to a panel", audit trail inheritance (Violet and Yellow nodes), performance | STALE: T3 is the table the plot reads (stored when the plot has own steps, D-0343), and exploration filters are not in the plot (D-0327): DE section 4. The audit nodes: HOME |
| reproducibility_hash_schema.qmd 1-27 title, status, context | DE section 7 (the amended model); the status text is history |
| reproducibility_hash_schema.qmd 28-45 stage keys `tier1_key`, `tier2_key`: what they hash, where they live, purpose, implementation, key property | DE section 7.1 (matches) |
| reproducibility_hash_schema.qmd 46-64 `data_analysis_recipe_sha256` (file set formula) | DE section 7.2 (`R`) and the verify bullet |
| reproducibility_hash_schema.qmd 65-85 `data_batch_hash` (formula) | DE section 7.2 (`D`) |
| reproducibility_hash_schema.qmd 86-120 cache chain, the picture, what goes into each key (table row for the key of the table a plot reads: "not stored: the table is built on demand ... provisional") | DE section 7.1. The "not stored, provisional" row is STALE: D-0343 and `orchestrator.py:839` store it when the plot has own tier 3 steps (DE Built differs table) |
| reproducibility_hash_schema.qmd 121-124 the fail-safe rule | DE section 7.1 (coarse part) |
| reproducibility_hash_schema.qmd 125-128 detecting changes in the running app (content digest) | DE section 7.1 (`files_signature`) |
| reproducibility_hash_schema.qmd 129-134 working in BLUEPRINT: develop in Tier 2, then move to Tier 1 | DE section 4 (Advice to a recipe maker) |
| reproducibility_hash_schema.qmd 135-142 the session and the hashes (a stable id, not a key) | `session_register.md`; DE section 7.2 (the session key is gone, D-0716) |
| reproducibility_hash_schema.qmd 143-154 where hashes appear in exports (table) | `export_specification.md` section 6 |
| reproducibility_hash_schema.qmd 155-195 how to verify independently (`sha256sum`, reading keys from the Parquet footer) | DE section 7.2 (Verify outside the app); the commands stay in the page |
| reproducibility_hash_schema.qmd 196-212 consequences, related | Not engine: stays |
| reproducibility_same_input_same_output.qmd 6-36 the rule, where results can change: row order (Polars), random scatter (jitter) | DE section 5.3 (row order); the jitter and the seed: plot engine |
| reproducibility_same_input_same_output.qmd 37-43 what the engine does | DE section 5.3 |
| reproducibility_same_input_same_output.qmd 44-74 how to control it: writing a recipe, a test, a new action or component, the trap of seed 0 | DE section 5.3 (the rules for a new action); the seed parts: plot engine |
| reproducibility_same_input_same_output.qmd 75-83 randomness on purpose, related | Plot engine; stays in the page |
