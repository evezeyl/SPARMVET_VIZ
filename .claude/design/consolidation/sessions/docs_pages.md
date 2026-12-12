# Checklist: the pages of `docs/` that mention sessions

**Complete: yes for the pages and lines listed.** Docs pages are user and deployment guides and stay; this checklist says what each says about sessions and whether it is still true.

| Page and lines | What it says | Where it went or the finding |
|---|---|---|
| `docs/user_guide/audit_pipeline.qmd` 214 to 232 | saving and restoring | Sessions sections 7, 8. Line 223 STALE ("Export Active Session ... no data"): the zip is the folder with its data copies (D-0981, D-1034). Line 225 STALE (only copies "this session used" are removed): deleting a session deletes its folder (D-1034). |
| `docs/deployment/deployment_guide.qmd` 135, 255 to 259 | where sessions are saved; growth limits | sections 2.1, 11 |
| `docs/workflows/ui_app_features.qmd` 57, 83, 130, 380 | the session panel and its gate | HOME's document |
| `docs/user_guide/understanding_your_export.qmd` 160 to 167 | the session block of an export | section 10.3 |
| `docs/foundations/reproducibility_hash_schema.qmd` 135 to 139 | hashes in the record | sections 3.1, 7 |
| `docs/reference/environment_variables.qmd` 25, 26 | `SPARMVET_PIPELINE_DATA`, `SPARMVET_USER_DATA` | section 5.5 |
| `docs/troubleshooting/index.qmd` | session refusals | section 8 |
