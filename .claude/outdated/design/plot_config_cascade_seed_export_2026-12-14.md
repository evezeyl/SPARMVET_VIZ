Replaced on 2026-12-14 by D-1292, D-1311, D-1315 and ADR-108 (live file: `.claude/design/plot_config_cascade.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

- the export writes the seeds that were used into the exported recipe (`export_specification.md`).

- Flags the study found, read again at `app/modules/plot_seeds.py:156-189` (`bake_plot_seeds`; not run): the export writes the chosen seed into the author's layer of the exported recipe, which conflicts with "the audit copy minus its additions equals the original" (D-0040, D-0332 replaced by D-1280); a reshuffle leaves no reason and no date; an audit pin can beat a seed the author wrote (D-0052).
