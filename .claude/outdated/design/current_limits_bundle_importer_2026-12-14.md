Replaced 2026-12-14 (ES-3 review): `app/modules/bundle_importer.py` and the bundle import legs were removed; every import (the session zip and the export bundle) is read by `app/modules/session_import.py` (`import_zip`, one reader, ES-3, D-1317). Live file: `.claude/design/current_limits.md`.

Old wording:

| A bundle exported before FLOW-3 has the steps checksum under the old name (`t3_audit_steps_sha256`): the audit-steps leg of the import is not compared, and the leg says so. | One plain line on that leg; the other legs are checked as before. | Compare by hand, or export again. | None: the hash covers another structure. | READ `app/modules/bundle_importer.py` (`steps_detail`); test `test_bundle_importer.py`. |
