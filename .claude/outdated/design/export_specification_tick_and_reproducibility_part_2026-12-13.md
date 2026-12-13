Replaced by: D-1315 (2026-12-13, Eve: one bundle always holds everything, reimportable, no tick boxes; replaces D-0298) and D-1320 (2026-12-13: the report has no recipe listing). Live file: `.claude/design/export_specification.md` (sections 2, 4 and 8 rows "One tick or two"). Old wording kept for the record; not current.

Section 2, row "Parts" (old):
"| Parts | Two modes, **Publication** and **Reproducibility**, chosen by two ticks and ONE Export button; one or both on, at least one on; both on gives ONE zip with both parts (D-0298; replaces in part D-0295 and D-0013; D-0293 "no tick" was corrected by D-0295). | decided; the two-tick control: built state not checked (the user guide and the limits page still describe ONE tick "Also include a reproducibility/reimport bundle") |"

Section 2, row "Raw-data warning" (old, the tick it sat beside is removed by D-1315):
"One short line next to the Reproducibility tick: ..."

Section 4, "Original recipe (baseline)" (old closing sentence):
"It is always in the export (D-1267); when both parts are exported it is written once, in the reproducibility part."

Section 4, "Reproducibility part (D-0013, D-0490, D-0492)" (old, the two-part layout; the tick is removed by D-1315):
- "It carries the recipe and the actual data files (not only hashes). Built form: `data_analysis_recipes_reproducibility/<id>.yaml` (every audit step as a real recipe action, at its place; a step that cannot be written stops this part with `ERROR.txt`) and `data_reproducibility/`."
- "**Decided target layout (D-0490, D-0492; NOT built; the folder names are NOT decided):** a folder `reproducibility/` with a README that says plainly which part is which; `data/` stored ONCE; `original/` with the original recipe (no audit steps, the baseline); `final_audited/` with the audit recipe, the audit record and the audit log. A part alone, without `data/`, is not complete and the README says so. Each part holds its own recipe; the recipes point at the data by a relative path. Not decided: what happens if the data differs between the two parts; which part opens when such a bundle is imported; what happens to a bundle in today's layout."
- "**The fork is gone:** a plot's audit steps are no longer written into a copy of a join's tier 2 (D-0324 replaces it; ADR-097 point 4 is replaced; this page, old rule 8). A step that cannot be written as an action stops the part."
- "Sensitive data is a documentation matter, not enforced by code (ADR-097 point 8; D-0301)." (still in the live file)

Section 7/8 rule, "A bundle without a reproducibility part (no recipe, no data) is refused in plain words and says to export again with the Reproducibility tick." (old)

Table row "One tick or two" (old start): "| One tick or two | D-0298 (DECIDED, replaces in part D-0295 and D-0013): two ticks, Publication and Reproducibility."
