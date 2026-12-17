Replaced on 2026-12-17 by D-1417 to D-1420 (live file: `.claude/design/data_engine.md` section 4.1 and 4.2): the purpose of the tiers, the lineage that may branch at every tier, a shared T3 as a named branch that plots choose, tables and plots as places. The table below described a T3 as private to one plot and tier 2 as logic for a group of plots. Old wording, an archive, not a rule.

Section 4 (old), as it stood before 2026-12-17:

| Tier | Name | What it is | Source |
|---|---|---|---|
| Tier 1 | Trunk | The relational anchor: cleaning, renaming, joining, one table per collection, shared by all plots that read it | ADR-024, D-0003 |
| Tier 2 | Branch | Logic shared by a functional group of plots; the table after the `tier2` steps of the collection | ADR-024, D-0003 |
| Tier 3 | Leaf, the Result data | The table a plot reads: its Tier 2 plus the plot's own `tier3` steps | D-0024, D-0179, D-0343 |

Why tiers: the relational assembly of several tables is heavy and is done once and stored; a plot reads a stored table, so a plot and a view need no new assembly (ADR-024; the old 22-minute render for more than 200,000 rows). T1 feeds T2 feeds T3 feeds the plot. The Bifurcation Point Rule: logic that all plots of a source share lives in tier 1; logic that serves only a plot group branches into tier 2 (ADR-024). The table a plot reads is T1, T2 or T3 depending on which tiers have steps (D-0179, D-0343).
