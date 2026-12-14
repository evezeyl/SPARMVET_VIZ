Replaced on 2026-12-14 by D-1292, D-1311 and ADR-108 (live file: `.claude/design/data_engine.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

- a hand-edited audit recipe is tampering and is detected at reopening by a hash of the audit recipe `AR`, which covers the exact bytes of its files and travels in the run file of the bundle with an audit record beside the recipe (D-0331, D-0333); not built (`export_specification.md`).

- the record hash `Rec` (the steps with their reasons, initials and dates, for tamper evidence; task HASH-REC-BUILD, with `AR`, inside the export design)

- | The form of the audit recipe an export writes |
