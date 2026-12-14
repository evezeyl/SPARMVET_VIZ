Replaced on 2026-12-14 by D-1292, D-1311 and ADR-108 (live file: `.claude/design/recipe_format_spec.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

- written by the APP in the audit recipe of an export, never by hand

- | The audit recipe of an export is `<id>_audit` | its `id` equals its file name and differs from the original's (section 7.9); the export writes it from the session's flat copy of the recipe with the audit steps added, named with `_audit` | D-0977 |

- the same in the copy HOME runs and in the exported audit recipe: the audit steps

- plain steps with the reason in `comment` and the audit id, the same in HOME's copy and in the export;
