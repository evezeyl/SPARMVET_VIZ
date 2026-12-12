# Checklist: `.claude/rules/rules_app_structure.md (262 lines), engine parts only`

Task CONSOL-DATA-ENGINE (2026-12-12). Target document: `.claude/design/data_engine.md` ("DE"). Source left unchanged (D-1258). "HOME" = `spaces/HOME.md`; "spec" = `recipe_format_spec.md`.

**Complete: yes (engine parts)**

The file is the structure of the `app/` package, not the data engine. Only the lines that name the build, the keys, the engine choice and the shared engine files carry engine facts; the rest stays in the rule file (app architecture) or belongs to HOME.

| Element of the source (lines) | Where it went |
|---|---|
| 1-33 header, the Two-Category Law (pure logic vs Shiny wiring) | Not engine: stays in this rule file (app architecture). DE section 8 repeats only the one engine line: `app/shared` imports no `app.modules` |
| 44-45 `orchestrator.py`: HOME's build (the session's files, keys and cache, audit copies, tier 3); runs the parts, the store and the explanations of `app/shared/build.py` | DE section 8 ("What stays HOME's") and section 13 |
| 59 `data_import_check.py`: a file is accepted iff the ingestion reads it; all or none | DE section 2 (full read) and section 8 (`file_check.py`); the Apply flow of Data Import: HOME |
| 46-58, 60-72 other `app/modules` entries (sidebar, session, export, view badge, audit_add, audit_log ...) | Not data engine: HOME, session or export documents |
| 73 `draft_reader.py` (BLUEPRINT draft tables for the shared data check) | BLUEPRINT; DE section 8 names the shared data check (`gate.py`) |
| 75-87 `app/shared/`: `catalogues.py`, `build.py` (read, parts, store, explanations, draw), `engines.py`, `gate.py`, `file_check.py`, `failure_kind.py`, `notices.py` | DE section 8 (the table of parts and "Also shared") |
| 111-130 section 3: `server.py` permitted content, reactive calcs | Not engine: stays (app architecture) |
| 180-215 section 6 ownership matrix, the rows "Tier 1, Tier 2 and Tier 3 parts", "When HOME builds or serves a stored table", "catalogues, engine choice, failure, notices, read and build of tier 1 and 2", "verdict on a recipe", "Whether a file can be the data of a table", "Which file a table is read from in HOME" | DE sections 8 and 13 (where it lives); the matrix itself stays here as the map of who edits which file |
| 217-255 section 8 Home Theater handler key reactive components | Belongs to HOME |
| 256-262 section 7 verification (behaviour-neutral refactor) | Dropped from the engine page: a record of the 2026-04-23 refactor |
