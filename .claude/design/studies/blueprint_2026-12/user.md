# Panel round 1: user who is not a developer (Opus), 2026-12-10

Flag first (from the scout page, not re-run): Save overwrites in place and drops comments (B15, scout:192; blueprint_handlers.py ~1188), against D-0847; BLUEPRINT preview reads HOME's table when HOME has another recipe open (B6, scout:183); scaffold fills sample_id as join key silently and casts numeric-looking ids (test_lab_handlers.py:423-425; scout:209); Validate runs HOME's run profile (blueprint_handlers.py:2863), so a correct draft fails (scout:156). Option A carries these over.

1. Recommendation: C first, grown into B; the first step must already contain B's map. D alone gives no preview (fails D-1105); B without C leaves nothing usable for long.

2.
| Option | What the user understands | What stays hidden | Risk |
|---|---|---|---|
| A | known screen | overwrite, wrong preview, unreachable undo (scout:158, 200) | high |
| B | HOME's map and words ("Built from here: 2 other tables and 3 plots", lineage_view.py:277-288) | nothing major | low, but late |
| C | form, check, preview | what a step reaches, unless the map is shown; YAML is foreign | medium; low with the map |
| D | checker messages | everything until the recipe runs | high for a first-time user |

TEST_LAB: scaffold into BLUEPRINT as "Start from my data files"; the key is asked, never guessed; the other five tools deferred (silent defects, scout:211-212).

Screen words: after save "Saved as a new file <name>_2026-12-10.yaml. The recipe HOME uses is not changed."; after check "2 errors: HOME will refuse this recipe. 3 warnings: HOME will open it, and the report will list them." (D-0059, D-0079); on preview "Preview from the example data <id>.data.yaml: 20 of 412 rows."; on a join "Only samples found in both tables are kept: 12 of 40 samples of table A are dropped."; key "Which column holds the sample id? The app does not choose it for you."; Claude "Claude will send the recipe text through the API, using your key. Changes are shown to you before they are applied." (assumed). Jargon to replace: T1/T2/T3 (lineage_view.py:299 "(T2)"), place, profile, entity key, spec_version.

First recipe in C: New recipe (name, description); upload data files; say which column is the sample id; map on the left, each file a table; click a table, a form adds a step, preview updates in the centre; "built from here" names what the step reaches; add a plot, picture in the centre; check line always shows errors/warnings counts, visible Undo; Save always writes a new dated file; YAML text and Claude panel open from the centre, foldable.

3. OPEN for Eve: does Claude see column names only or data rows too; may a recipe with errors be saved (O4); where BLUEPRINT's recipes are kept (O11); the words that encourage declaring the sample key (O5).
Not checked: app not run, no tests; Save/preview/undo behaviour from the scout and 2026-11-21 reviews.
