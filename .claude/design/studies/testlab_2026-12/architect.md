# TEST_LAB adaptation: architect and developer viewpoint (round 1, 2026-12-10)

Runs, verified (`scratch/architect/run_scaffold.py`, `run2.py`):
- UI scaffold, ids `001`, 120 rows: E03 on both tables in `build`, plus T09 in `run`.
- A text value at row 116 crashes it (ComputeError).
- `<id>.data.yaml` lists `/tmp/...` paths, which the example-data reader refuses.
- With only the id type changed to String, the scaffold is clean in `build`.
- **The script `create_data_analysis_recipe.py` refuses the same data (E03, "Nothing was written").**
- The TEST_LAB tests pass (198 passed, 3 xfailed): no fixture has numeric ids or more than 100 rows, so the tests cannot catch this.

## Flags first
1. **Silent choices that change results:** join key `sample_id` (`scaffolder.py:39`, handler `:341`); `how: inner` for every non-metadata join (`scaffolder.py:192`). An inner join drops rows. Against rule G.
2. **Same data, different recipe:** four type inferences:
   - `bootstrapper.py:79` (100 rows);
   - `scaffolder.py:110` (100 rows, a copy);
   - the script (whole file, `:108`);
   - `SF_create_data_analysis_recipe.py:52` (10 rows).
   This breaks "one authoritative way".
3. **Order:** building now reconsiders D-1133 ("TEST_LAB after BLUEPRINT"), D-0896 and D-0637. Option B reconsiders ADR-084 §5-6, rules_test_lab prohibition 4 and design.md:597.
4. **Option A:** "pass the checker" in the `run` profile needs a plot (T09), and ADR-084 §6 forbids generating one. Only the `build` profile is consistent.

## Recommendation (MINE): C now with one core, then B
- **One scaffold core in `libs/utils`** (polars and pyyaml are allowed there). It builds through `recipe_factory.minimal_*` and reads the whole file. It picks the separator from the extension and refuses unknown ones.
- It writes id columns as String (D-0225). It returns notes: columns with leading zeros, Categorical guesses.
- The join key and the join kind are required arguments, with no default.
- The catalogue check stays in Tier 3. The catalogues need transformer and viz_factory (`data_analysis_recipe_validator.py:157-161`); after S7 they come from `app/shared/catalogues.py`.
- Thin callers: the script, the TEST_LAB panel, and later BLUEPRINT "New recipe from data files" (S12). No peer imports.
- The output is a `build`-valid draft, not yet ready for HOME.

| Option | Pro | Con | Evidence |
|---|---|---|---|
| A | Keeps the tools | Two scaffolders; profile contradiction | `scaffolder.py:224`; T09 |
| B | One UI scaffolder | Nothing until BLUEPRINT S12 | design.md:565 |
| C | Unblocks recipe makers soon | Reopens the order | runs above |
| D | No work | The script fails on `001` ids too; needs a shell | script rc 1 |

**Hand-over (MINE):**
- A folder `<id>/` holding `<id>.yaml`, the fragments, `data/` copies, and `<id>.data.yaml` with paths relative to that folder.
- The file's header says "project root", but BLUEPRINT reads relative to its session (design.md:315). Two bases for one file: CONFIRM.
- One package writer in utils, shared with BLUEPRINT S15. An existing target is refused (D-0495).
- The D-0923 id check (`assets/scripts/check_recipe_ids.py`) moves into utils.
- The S1 boundary test also covers the TEST_LAB code.

**Slices** (beside BLUEPRINT phase A; the Opus lane is busy with S10):
- T1: failing tests first (`001` ids, more than 100 rows, CSV, upload outside the project, real catalogues) [sonnet/medium].
- T2: the core and its notes [sonnet/high].
- T3: the package writer, agreed with S15 [sonnet/medium].
- T4: rewire the callers; retire `scaffolder.py`, `bootstrapper.py` and the SF_ script with tombstones [sonnet/medium, after S7].
- T5: the D-0923 core [sonnet/low].
- T6: D-0707 cleaning with counts [sonnet/medium].
- Deferred: the synthetic tool, the anonymiser (unsalted 8-hex hash, `anonymiser.py:40,48`), `XlsxExtractor` (no caller).

## OPEN for Eve
1. Build C now (reopens D-1133)? Recommend yes, T1-T6 only.
2. Does the scaffold move to BLUEPRINT at S12? Recommend yes, using the same core.
3. Before BLUEPRINT exists, a plot the user picks, or a `build`-only draft? Recommend a plot only when the user picks its column.
4. Join key and join kind always asked? Recommend yes.
5. Example-data base in a moved folder? Recommend the file's own folder.
