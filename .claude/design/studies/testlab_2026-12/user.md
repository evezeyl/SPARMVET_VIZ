# TEST_LAB panel, viewpoint: user (recipe maker, not a developer), round 1, 2026-12-10

(Written by the coordinator from the agent's final message: the panel-user agent has no Write tool. Nothing was run; read from the code.)

**Recommendation: C now, then B.** First fix what blocks me in the one scaffold screen I have. When BLUEPRINT's import exists, move "new recipe from my data files" into BLUEPRINT. Two scaffolders, or a scaffold that will not load, leave me unable to tell which one is right.

**What a novice user meets (verified by reading the code):**
1. **Join key is filled in for me.** The box already says `sample_id` (app/handlers/test_lab_handlers.py:341, 423-425). It is a free text box, not a list of my columns. No check that the column exists in each file was found (libs/test_lab/src/test_lab/scaffolder.py:190).
2. **Rows are removed without telling me.** Data tables are joined "inner" (scaffolder.py:192), so rows whose id is missing from one file disappear. Nothing says how many or which ones.
3. **The id overlap count is one-sided.** The pre-check line (handler:163-167) counts unmatched ids from the reference file only (libs/id_reconciliation/src/id_reconciliation/core.py:105). Ids found only in the target file never show. It divides unique ids by all rows (core.py:114), so duplicate ids lower the percentage and stay hidden.
4. **Guessed matches go in by default.** The certainty slider starts at 0.7 (handler:267), so similarity guesses enter the id transformation. The screen does not say how many.
5. **The next step is wrong.** The screen says "Download the ZIP and open in BLUEPRINT to continue" (handler:510-511). The ZIP does not load (B1, B2), and BLUEPRINT cannot open it today.
6. **Jargon on the screen:** "Scaffold", "Bake in", "Reference/Target", "metadata_schema stub", "snake_case", "Id transformation YAML", "exact/pattern/fuzzy".

**Sentences the screen must carry (examples):**
- Join key: "Which column holds the same sample id in every file? Pick one; nothing is chosen for you."
- Before the join: "Joining A and B on sample_id: 120 of 134 rows of A kept, 14 removed (list). Choose: keep only ids in both files, or keep all rows of A."
- Id type: "sample_id looks like numbers (001); it is kept as text so 001 stays 001."
- Id check: "134 ids in file 1, 129 in file 2: 120 in both, 14 only in file 1, 9 only in file 2, 3 repeated. 8 matches are guesses by similarity: check them."

**OPEN, for Eve:** the honest "what next" sentence for the ZIP while BLUEPRINT's import is not built.

**Not checked:** nothing run; test_lab_studio.py and scripts/create_data_analysis_recipe.py not read.
