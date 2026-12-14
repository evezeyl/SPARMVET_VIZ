Replaced on 2026-12-14 by D-1292, D-1311 and ADR-108 (live file: `.claude/design/session_workspace.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

- the audit recipe is the flat copy plus the audit steps, named `_audit`, and the export writes it without a second conversion (D-0954, D-0977).

- reusing the one-file writer of the export (`audit_places.audit_recipe_of`); the export does not flatten again: the audit recipe is a copy of the flat recipe plus the steps, named `_audit`.

- The export resolves the original and writes `audit_recipe/<id>_audited.yaml` (`audit_places.py:243-245`). | The audit recipe = the session's flat copy plus the steps, named `_audit`; no conversion at export (D-0977).

- - The flat writer: `app/modules/audit_places.py:243` `audit_recipe_of` (takes the resolved recipe `raw` and writes one file); the resolved recipe comes from `table_keys.load_data_analysis_recipe` (`dev` `table_keys.py:492`). The part that writes one file becomes the import of a template; the audit part becomes "copy of the flat recipe + steps" (D-0977), id `<id>_audit` instead of `<id>_audited` (`audit_places.py:245`).

- writes ONE flat recipe file with the writer the export uses today (`audit_places.audit_recipe_of`, its one-file part split out as the import function)

- (d) The export's audit recipe is byte-equal to the flat copy plus the step lines, named `<id>_audit` (D-1311, 2026-12-13: it need not run alone; an import applies the steps again;
