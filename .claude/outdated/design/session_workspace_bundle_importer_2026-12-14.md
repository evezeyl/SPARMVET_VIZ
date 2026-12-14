Replaced 2026-12-14 (ES-3 review): `app/modules/bundle_importer.py` and the bundle import legs were removed; every import (the session zip and the export bundle) is read by `app/modules/session_import.py` (`import_zip`, one reader, ES-3, D-1317). Live file: `.claude/design/session_workspace.md`.

Old wording:

- `app/modules/bundle_importer.py`: no size limit at all today (READ: no `limit`, `max_` or `MB` in the file); D-0971 names the bundle zip too.

; `app/modules/bundle_importer.py:349`.

The bundle import (`bundle_importer.py`) gets the same two limits, read from the same deployment keys (BUILT: the existing `session_import` block is read for bundle zips too, so no key is renamed; the export warns above the zip limit, D-1004).
