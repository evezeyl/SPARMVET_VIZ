# Checklist: `.claude/knowledge/protocol_tiered_data.md (30 lines)`

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes**

Short file, every line listed. It is a copy of ADR-024 with old wording; the live rule is DE section 4.

| Element of the source (lines) | Where it went |
|---|---|
| 1-4 title, target component, status "Implemented" | DE section 4 (ADR-024 is the origin); the header is dropped: a status line of an ADR copy |
| 6-8 context: 22-minute render, re-running the whole assembly | DE section 4 ("Why tiers") |
| 10-12 decision: a tiered lifecycle decouples the heavy assembly from exploration | DE section 4 |
| 14 Tier 1 (the Anchor): fully joined dataset, materialized to Parquet | DE sections 4 and 6 |
| 15 Tier 2 (the View): "transient, ultra-fast queries ... Predicate Pushdown and Lazy" and "NOT filtering or selection of data", defensive programming | "Transient" is replaced: tier 2 is stored by its key (D-0003, ADR-089 point 6), DE section 4. "No filtering or selection" conflicts with `rules_data_engine.md:30,65` and is stale: tier 2 may filter (D-0818, D-0022, D-0535, D-0541; DE O1, settled) |
| 17 split into `persistence/` and `performance/` subpackages of `transformer` | Dropped: not as built (`libs/transformer/src/transformer/` has `actions/`, `anchor.py`, `data_assembler.py`, `data_wrangler.py`, `engine_python_polars.py`, `registry.py`, no such subpackages) |
| 19 Tier 3 is the data viewed; a UI toggle to view T3 with or without Tier 2 steps; default T3 | Replaced by D-0024, D-0179, D-0310, D-0343 (T3 is the table the plot reads; the toggle is HOME's "Table to view"): DE section 4; the data choice: HOME |
| 21-25 consequences: memory safety, speed, complexity; `session_anchor.parquet`; Short-Circuit Rule | Memory and speed: DE section 4 ("Why tiers"). `session_anchor.parquet` is gone (no code uses it, grep of `libs app`); the Short-Circuit rule is the key check: DE sections 6 and 7 |
| 27-30 execution directives: refer to `rules_data_engine.md` | Dropped: a pointer to a rule file; replaced by DE |
