Replaced on 2026-12-14 by D-1292, D-1311, D-1315 and ADR-108 (live file: `.claude/design/export_specification.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

- A snapshot of `uv.lock` in the Reproducibility part,

- `AR` the hash of the generated audit recipe file. An import verifies each part and `A`, `Rec` and `AR`, each leg match, mismatch or not checked, never blocking.

- `user_verified`, `verified_at`), `plot_seeds`

- the plot, the bundle and the exported recipe, one function (D-0096).

- - **The last hash** of the log
