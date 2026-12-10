# Panel round 1: scientist / data scientist (Opus), 2026-12-10

Flags first:
1. BLUEPRINT preview drops a failing step silently (verified by a run): WrangleStudio.apply_logic (app/modules/wrangle_studio.py:2325-2337) catches every exception, prints, skips unknown actions. Same steps through apply_logic and HOME's DataWrangler.run on a frame with NaN, null, ids with spaces and mixed case (scientist/preview_vs_build.py): a column typo or an old action name (`filter`) -> preview shows all 5 rows unfiltered, HOME refuses the recipe; valid steps -> both 3 rows. The recipe maker sees a table HOME never produces.
2. Validate counts a check that could not run as "no problems" (recipe_rule_problems = [], blueprint_handlers.py:2865; read, not run); stale docstring (says unknown actions skipped; engine now raises).
3. TEST_LAB scaffold declares sample id `001` as Int64 with is_entity_id: true (verified run, bootstrapper.py:55-56): leading zeros lost, join fails, against D-0225. Join key silently sample_id when empty (test_lab_handlers.py:423-425); a text value `novel` in an integer-looking column crashes the scaffold (verified).
4. NaN passes `ge 90` and is kept (verified; documented modified.py:52): a preview must show NaN/null counts before and after each step.
5. C's form plus YAML needs comments kept on save (D-0174); library choice OPEN (O10).

1. Recommendation: C, built from day one on HOME's executor and checker (check_recipe profile build), grown into B. Retire apply_logic, do not repair it (not A). One executor: preview equals HOME's build (reproducibility). TEST_LAB: defer the tools; fold the scaffold into C only after it shows each guessed type and key and the user confirms them.

2.
| Option | Pro | Con | Evidence |
|---|---|---|---|
| A | reuses ui_schema forms | keeps a second executor that differs from HOME; undo has no caller | wrangle_studio.py:2336 (run); blueprint_handlers.py:381, _undo never called (grep) |
| B | one graph, one checker, one executor | long before usable; lineage view is HOME-shaped | scout section 4 |
| C | usable early; recipe file is the single truth, undo is a file history | form+YAML editing needs a comment-keeping save (O10) | reasoned |
| D | no new code paths | no preview of rows | reasoned |

Tests that can fail: on messy fixtures, preview and HOME's build give the same rows or the same error; break the preview path once.

3. Claude panel: proposes, never writes itself; each proposal a diff the user can undo, checked by the same checker; API key from environment or deployment, never in a recipe or session; CLI tools restricted (B22).

4. OPEN for Eve: show rows and NaN/null counts before and after each preview step?; must every guessed type and key of the scaffold be confirmed one by one?; does the recipe record which edits came from Claude?; does a check that cannot run block Save?
