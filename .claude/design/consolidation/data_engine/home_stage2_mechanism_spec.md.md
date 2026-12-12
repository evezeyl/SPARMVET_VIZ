# Checklist: `.claude/design/home_stage2_mechanism_spec.md (178 lines, HISTORICAL)`

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes**

Historical (banner says so). The audit scope, the screens, the counts and the guard rails belong to HOME; the engine parts are below.

| Element of the source (lines) | Where it went |
|---|---|
| 1-12 title, banner, status, tags, words | History: dropped |
| 13-24 original recipe and audit recipe (confirmed 2026-11-15, eight points) | DE section 10.1 (the audit only adds steps, the original is never edited, removal from the copy only, export is the audit recipe); the screen side: HOME |
| 26-92 part A for Eve: what is built (A2), what your decisions changed (A3), questions (A4), what waits (A5) | History: dropped (superseded by the ledger and HOME) |
| 96-103 section 0 boundaries: who owns what | Superseded by the consolidation documents (this page and the named ones) |
| 105-119 section 1 components: `utils.recipe_graph`, `utils.node_keys`, `recipe_check`, `audit_compiler`, `audit_copy`, `audit_counts`, `audit_guard_rails`, `audit_events`, `node_view`, `audit_view`, `orchestrator.py` and `table_keys.py` | Graph and keys: DE sections 7 and 13 (built: `recipe_graph.py`, `table_keys.py`; the module `utils.node_keys` is not a file: the keys are in `table_keys.py`); audit copy: DE 10.1; planned and not built (`audit_compiler`, `audit_counts`, `audit_guard_rails`, `audit_events`, `node_view`) belong to HOME |
| 121-127 section 2 data structures: node id, user step, audit copy, insertion, series key, event | Series key: DE 7.1. Insertion rule (end of the list; T1 after the table's `polars_select`; `modif_filter`, `polars_drop`): DE 10.1. Node id, user step, event: belong to HOME and session_register (the node id `T1:<table>` is HOME's place id) |
| 129-136 section 3 algorithms: candidate nodes, compile, trial = apply, step-by-step counts, checks after apply, re-base, view | Trial: DE 10.3. Candidate nodes, counts, checks, view: belong to HOME. Re-base: [MINE], superseded by D-0721, D-0947, D-0954, D-0958 (the session keeps its copy): dropped |
| 138-139 section 4 export and import legs | Belongs to `export_specification.md` |
| 141-166 section 5 build plan P0 to P12 | History of a build order: dropped; the engine packages P3 (graph) and P4 (keys) are built (DE sections 7 and 8) |
| 168-178 section 6 risks: marker `audit_<8 hex>_<k>`, `spec_version`, T3 container, 35 call sites, precise keys must never miss an input (property test), gate runs once, filter condition wrapped in three places, T1 audit step after `polars_select` | Marker and the T1 insertion rule: DE 10.1; the property test gate: DE 7.1 invariants; the rest: HOME / history |
