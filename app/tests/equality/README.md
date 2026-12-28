# Equality check: the engine against a hand-written reading (EQUALITY-CHECK-1, PROVISIONAL)

Aim (Eve, 2026-11-15): "we want the results to be correct". Each table the engine builds from the demo recipe
`1_test_data_ST22_dummy` (the hit tables ResFinder and PlasmidFinder, the metadata, the drug-category reference table, their two joins
and the three plots that count samples) is compared with the same table written directly in plain Polars and plotnine, on clean and
on deliberately dirty data. Built on a recommendation (tests only, changes no result, reversible).
Re-pointed on 2026-11-29 (RECIPES-CONSOLIDATE-ST22): the check was written for the recipe `2_test_data_ST22_dummy`, which was dropped when its steps were
folded into the demo recipe; the hand-written side, the staged data and the scenarios were rewritten for the new tables (the multi-resistance flag is now "at least 3
antimicrobial categories", the plots count samples). The independence rule below could not be kept in full by the one who re-pointed it (he had read the engine and the
new recipe fragments): a reviewer who has not should read the meaning of every step of `reference_1_test_data_ST22_dummy.py` again.

## The independence rule (the whole point)

The expected side, `reference_2_test_data_ST22_dummy.py`, is written BY HAND from the MEANING of the recipe, in plain
Polars (`import polars as pl`) and plotnine; it imports nothing from `libs/` or `app/`. Its author did NOT read the
engine's implementation: not `libs/transformer/src/transformer/` (actions, assembler), not
`app/modules/orchestrator.py`, not `libs/viz_factory/src/`. Allowed and used: the recipe files, the recipe format spec
(`.claude/design/recipe_format_spec.md`), the user documentation of the actions (`docs/appendix/transformer_actions.qmd`),
the Polars and plotnine documentation, the data files. The engine is only RUN, as a black box, the way
`assets/scripts/golden_baseline.py` runs it (`engine_black_box.py`). A difference between the two sides is a finding
(`FINDINGS.md`), never a reason to adjust the hand-written side to the engine. If you change the reference file, say
which sentence of the recipe or the docs you followed.

## Files

| File | What it is |
|---|---|
| `reference_1_test_data_ST22_dummy.py` | the hand-written tables and plots (one comment per step, quoting the recipe) |
| `make_dirty_data.py` | writes `data/` and `recipes/` (argparse, fixed seed, reproducible); the shipped files are only read |
| `data/dirty`, `data/emptied` | synthetic edits of the shipped data (declared columns only); `EDITS.md` in each |
| `recipes/` | the part of the shipped demo recipe that the check covers, as one file with the fragments written in, reading those files (the shipped recipe is not changed) |
| `engine_black_box.py`, `scenarios.py`, `checks.py` | run the engine, the scenarios, the comparisons |
| `test_recipe_equals_hand_written.py` | the comparisons that agree today |
| `test_findings_open.py`, `open_findings.py`, `conftest.py` | the comparisons that differ today (failing on purpose, not collected by default) |
| `FINDINGS.md` | each difference and each misleading-but-equal fact |

## Scenarios

`clean` (shipped recipe, shipped data), `dirty` (missing values in a filtered, a grouping and a key column, NaN, repeated
and missing keys, one-sided samples, values at, just below and just above each threshold, stray spaces and case, a
sample removed by the filter, a sample with three antimicrobial categories, one with two categories and two `unknown[...]` values, one with a drug that is not
in the reference table, a missing phenotype), `emptied` (the plasmid filter removes every row), `dirty_no_null_text` (the dirty data with the recipe's own `null_values: []`).
The dirty recipe states `null_values: [""]` (otherwise an empty number cell cannot be read).
A scenario `fractional_year` (a Year of 2023.5, refused by both sides) belonged to the Year cast of the dropped recipe 2; the demo recipe does not cast the Year in these tables, so it was removed.

## What is compared

Per scenario: tier 1 and tier 2 of the three data schemas, the reference table and the two joins (same columns, dtypes, rows, row order, with
`polars.testing.assert_frame_equal`); the table each of the 3 plots reads (its own tier 3: the counts of samples with k of n and the Wilson interval, as the engine's
`materialize_tier3` gives it); the same table as the pandas frame plotnine gets; the built plot (labels, layer frames, panels) against a plain plotnine call written by hand,
once on the hand-written table and once (`plot_isolated`) on the engine's own plot data, so that a table difference does not hide a drawing difference.
Only ResFinder has a tier 2 (sorted by the number of genes of the sample); the tier 2 of every other table is its tier 1.

## Tables with no stated row order (compared as a sorted set, and also in file order)

`metadata_schema`: the recipe never says what order a data file's rows come out in; the `order` case checks that it is the file's order (it is today). Also unstated:
where a missing value goes in `polars_sort` (the plain-Polars default, first, is what both sides do). ResFinder and PlasmidFinder state their order (best hit
first, `maintain_order: true`), ResFinder's tier 2 sorts again, the joins keep the order of their first table: all compared row by row.

## Run

    PYTHONPATH=$PWD:$(ls -d $PWD/libs/*/src | tr '\n' ':') ./.venv/bin/python -m pytest app/tests/equality -q
    # the open findings (they fail today, on purpose):
    PYTHONPATH=... ./.venv/bin/python -m pytest app/tests/equality/test_findings_open.py -q
    # reproduce the data (same seed, same bytes):
    ./.venv/bin/python app/tests/equality/make_dirty_data.py

A pytest marker was not used: the project has no pytest configuration or registered markers, so the findings are in a
separate file that a directory run does not collect (`conftest.py`); naming the file runs it.
