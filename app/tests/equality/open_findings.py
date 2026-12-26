"""The comparisons that differ today (see FINDINGS.md). A case listed here runs in `test_findings_open.py`, not in
`test_recipe_equals_hand_written.py`. Remove a case from this set the day the difference is resolved.

F1 (a missing phenotype was counted as a resistance class) was corrected in the shipped recipe on 2026-11-16 and left this list; the formula it was about was replaced on 2026-11-29
(at least 3 antimicrobial categories, the recipe 2 steps were folded into the demo recipe).
F2: `null_values: []` does not make an empty cell a text: the engine reads it as missing.
"""
OPEN_FINDINGS: set[str] = {
    # F2
    "dirty_no_null_text-refused-metadata_schema",
    "dirty_no_null_text-refused-ResFinder",
    "dirty_no_null_text-refused-PlasmidFinder",
    "dirty_no_null_text-refused-ResFinder_genes",
    "dirty_no_null_text-refused-ResFinder_with_metadata",
    "dirty_no_null_text-refused-PlasmidFinder_with_metadata",
}
