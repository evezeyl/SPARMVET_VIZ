Replaced 2026-12-14 (ES-3 review): `app/modules/bundle_importer.py` and the bundle import legs were removed; every import is read by `app/modules/session_import.py` (`import_zip`, one reader, ES-3, D-1317). Live file: `.claude/design/export_specification.md` section 13.

Old wording:

**What the import is (ADR-097 decisions 6 and 7; D-0013, D-0030, D-0435, D-1053; `bundle_importer.py` header, built).**
- Import is its own function, on only by the configuration and for an authorised person (D-0030; the gating flag: built state not checked). It is file-based: it never injects bundle content into a live object.
- **An imported bundle becomes its OWN SESSION** of the template it was made from (same id), made the way an upload makes one: the session folder holds the bundle's recipe as its flat copy and the bundle's data files as its own copies (source "bundle", event `bundle_imported`). Nothing is written into the templates folder and no other folder is made. The data is copied into the session folder like an upload (D-1053; session_register.md states it built 2026-12-06; `current_limits.md` row 74 is the older, stale line).
- The same bundle imported twice, or into the app that exported it with no audit step, finds the session that holds that recipe copy and those files: none is made, and the message says "This bundle is already a session here ... Find it in the Session Management panel."
- A zip without a session folder is refused in plain words (D-1315; every export holds one, D-1321 builds it temporarily when no session was saved).

**Refusals (the import stops):** not a bundle; the recipe is invalid (the same validation as HOME's gate: a recipe made by another version, an unknown key or action, a name over the path budget (the importer calls the name check), blocks the import with the reason and the replacement; HOME.md "Import"); old plot component names: the app converts nothing, tells the bundle was made by another version, gives the two ways (use the updated recipe and reproduce the audit filters in the app, or use the old app version named in the export) and where to find the contact (D-0207); a bundle made with another app, polars or plotnine version, as for a session zip (D-0961, W8; the commit is never compared); a zip over 500 MB or 2 GB unpacked (D-0972, D-0973; deployment settings `session_import.max_zip_mb`, `max_unpacked_mb`; key names PROVISIONAL).

**Verification only informs (D-0013, ADR-097 decision 7, D-1272).** No acknowledgment is asked (D-1272, 2026-12-12; it replaces in part D-1271, the acknowledgment class of 2026-11-13): the imported recipe and data are recalculated in the bundle's own session, so an acknowledgment adds nothing the import does not show; the import goes on, as built. Each leg is reported `match`, `mismatch` or `not_checked`:

| Leg | Meaning |
|---|---|
| **data** | Always checkable: the files carried in `data_reproducibility/` are hashed and compared with the hash the bundle recorded; a file the recipe does not name is listed, not hashed; a dataset the recipe names and the bundle lacks is listed as missing. |
| **engine** | This machine's installed versions and commit against what the bundle recorded. |
| **recipe** | Checked only when the template of the same name is in this app: flattened the way the session's copy was (comments, layout of includes and the id do not count) and compared with the copy the figures ran on; else `not_checked`, never a false mismatch. |
| **t3_steps** (the audit steps) | Recorded for a field-by-field comparison with another `effective_run.yaml`; not re-derivable from one bundle. A bundle with the old name `t3_audit_steps_sha256` is not compared, and the leg says so. The refusal of D-1296 (a hash that does not match, or none) is built for a session file at Restore and for a session zip; it is NOT built for a bundle, which does not carry the hashed content (the stored list and the seed pins), only the records of `audit_steps.yaml`. The files of an export are not to be edited by hand (README and the user book say so). |

The mark of the user after import: "Imported as a session of '<template>': see Session Management"; open it with Restore, or choose the template and Continue. If the app has no template of that name, the session still runs on its own copy.



| Import and the verification legs | `app/modules/bundle_importer.py` |

`test_bundle_importer.py`, `test_zip_limits.py`

| C10 | BUILT 2026-12-13 (field names PROVISIONAL): the result of the four import checks is recorded in the field `legs` of the `bundle_imported` event of the session, beside the toast and the report (D-0435 point 1). Only when the bundle names the session it came from | `app/modules/bundle_importer.py` (`_legs_record`); `session_register.md` section on the bundle as a session |
