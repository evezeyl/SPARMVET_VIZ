Replaced 2026-12-14 (ES-3 review): `bundle_importer.py` was removed; every import is read by `app/modules/session_import.py` (one reader, ES-3). Live file: `.claude/design/home_guardrail_gaps.md`.

Old wording:

a bundle import writes its own recipe and data and never touches the view (READ `bundle_importer.py`, "Never touches live app state")
