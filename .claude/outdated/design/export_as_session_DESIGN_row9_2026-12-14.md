Replaced 2026-12-14 (ES-3 review): row 9 of section 3 of `.claude/design/studies/export_as_session_2026-12/DESIGN.md` now names the fields compared (`session.recipe_sha256`, `session.main_data_hash`, `audit_steps_sha256`; D-1324 names none), see `app/modules/session_import.py` `_run_mismatch_refusal`.

Old wording:

| 9 | When the zip is an export (it holds `effective_run.yaml`): the session folder is the one the results were made from: recipe copy hash, data batch hash and the newest save's steps hash equal the run record | "The session in this zip is not the one its results were made from (<which: recipe, data, audit steps> differs from effective_run.yaml). Nothing was written." | new (CONFIRM C8) |
