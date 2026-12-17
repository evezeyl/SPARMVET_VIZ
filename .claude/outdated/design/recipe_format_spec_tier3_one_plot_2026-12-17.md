Replaced on 2026-12-17 by D-1417 to D-1420 (live file: `.claude/design/recipe_format_spec.md` section 7.7): a T3 may be shared by several plots as a named branch; a plot is its own place; tables and plots are places. The old text said that steps shared by several plots belong in tier 1 or tier 2 and that tier 3 holds only what one plot needs (D-0063 as it read before D-1419). Old wording, an archive, not a rule.

Section 7.7 (old), as it stood before 2026-12-17:

| `tier3` | o | the steps applied to this plot's table after its tier 2, written like any tier (DEC50): `data_engine` (optional) and `steps`. Any registered action; the audit mode writes only filters and drops here. Omitted or empty means the plot reads its table as it is `[DECIDED, DEC17]` |

**Tier 3 of a plot entry and BLUEPRINT** (D-0063, 2026-11-15). BLUEPRINT may author the plot entry's tier 3. Tier 3 is the data step that goes to a plot (a per-plot data preparation), not the plot recipe (geoms, mapping, theme). Good practice: put steps shared by several plots in the lower tiers (1 or 2); tier 3 holds what only that plot needs. Earlier texts that say BLUEPRINT never authors tier 3 are superseded (ADR-082 section 4, `rules_ui_dashboard.md` section 7).
