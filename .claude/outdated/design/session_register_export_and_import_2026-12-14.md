Replaced on 2026-12-14 by D-1292, D-1315, D-1317 and ADR-108 (live file: `.claude/design/session_register.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

- data_kept, imported, bundle_imported, template_kept

- `flat_recipe.py` writes every flat recipe: the session's copy, the export's audit recipe and the recipe of the reproducibility part.

- The zip IS the session folder (D-0981, D-1023, D-1034). It carries the register, all saves, the session's copy of its template, its data copies and a copy of the id log, `<session id>/<session id>.id_log.yaml` (D-0983). The id log in the app folder stays its place.

- The import of a bundle (still live until the export is the session, D-1292) runs the same check on the bundle's recipe after the engine could load it, before the session is made.

- The bundle's `effective_run.yaml` carries a block `session` (session id, audit id, metadata version, events so far, the versions). The bundle's file records and layout are the export document's concern.

- The import event holds no `legs` field and no event `bundle_imported` is written (`EVENT_BUNDLE_IMPORTED` stays defined in `session_register.py`).

- | Bundle as a session | `session_import.py` (one reader for the session zip and the export bundle), `export_handlers.py` |

- | (D-1053) | bundle as a session | built 2026-12-06 |

- the export writing `<id>_audit.data.yaml` (D-1051; demo timing lifted, D-1293; it belongs to the export document);

- `app/tests/test_session_import_one_reader.py`, `test_bundle_import_session_browser.py`
