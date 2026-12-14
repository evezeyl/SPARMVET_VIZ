Replaced 2026-12-14 (ES-3 review): `app/modules/bundle_importer.py` and the bundle import legs were removed; every import (the session zip and the export bundle) is read by `app/modules/session_import.py` (`import_zip`, one reader, ES-3, D-1317). Live file: `.claude/design/home_guardrails.md`.

Old wording:

| A bundle audit checksum under the old structure being compared | The leg says it cannot be compared; the other legs are checked | `app/modules/bundle_importer.py` (`steps_detail`) | `test_bundle_importer.py` | ADR-097 | built |

`app/modules/session_manager.py` (`import_session_zip`), `app/modules/bundle_importer.py` (`import_bundle`)
