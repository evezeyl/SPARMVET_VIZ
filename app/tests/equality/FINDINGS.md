# Findings of the equality check (EQUALITY-CHECK-1, PROVISIONAL, 2026-11-15; re-pointed 2026-11-29)

What was compared: every table of the demo recipe `1_test_data_ST22_dummy` that the check covers (ResFinder, PlasmidFinder, the metadata, the drug-category
reference table, the joins ResFinder_with_metadata and PlasmidFinder_with_metadata, and the table and picture of the three plots that count samples) as the engine
builds it, against the same table written by hand in plain Polars and plotnine from the meaning of the recipe (`reference_1_test_data_ST22_dummy.py`), on the shipped clean data
and on deliberately dirty copies (`data/dirty/EDITS.md` lists every edit). Nothing in the engine, the shipped recipe or the shipped data was changed. A difference is kept as a
failing test in `test_findings_open.py` (not collected by default; `README.md` says how to run it).

The first version (2026-11-15) compared the recipe `2_test_data_ST22_dummy`. That recipe was dropped on 2026-11-29 and its steps folded into the demo recipe; the findings
F1 (a missing phenotype counted as a class; corrected in 2026-11-16, the formula itself replaced on 2026-11-29 by "at least 3 antimicrobial categories") and the facts that were
specific to recipe 2 (an inner join that dropped rows silently; the shipped joins start from the data table and join the metadata with a left join, which keeps every row of the data table: join rule J16, D-0586, D-0633; bars that counted hits; a Year cast that refused 2023.5) are no longer true of the shipped tables and are not repeated;
the old text is in the git history of this file.

Result in one line (2026-11-29): on the clean data and on the two dirty scenarios all 78 comparisons are equal; the dirty recipe with the recipe's own `null_values: []` still
gives 5 differences (F2).

## Differences (engine and hand-written side give different results)

### F2. `null_values: []` does not make an empty cell a text; the engine reads it as missing
- **Recipe says** (spec 7.3, DEC28): `null_values` lists the texts that mean missing, `[]` is allowed and then no text is missing; ingestion "reads text, applies them, then casts" and
  "the reader fails strictly and names the value". The shipped recipe states `null_values: []`.
- **Engine gives** (shipped recipe's rule, dirty data staged as `..._dirty_no_null_text`): the tables are built. An empty `Year`, `%Identity`, `%Overlap` cell becomes a missing number.
- **Hand side gives:** the reading is refused for the three data files (`conversion from str to f64 failed ... [""]`), and for a text column an empty cell would stay `""`.
- **Cases:** `dirty_no_null_text-refused-` metadata_schema, ResFinder, PlasmidFinder, ResFinder_with_metadata, PlasmidFinder_with_metadata (`open_findings.py`).
- **Reading:** either the engine does not apply `null_values` as specified (the reader's own "empty field is null" survives), or the spec means "an empty field is always missing" and the spec text
  is ambiguous. On the shipped data no cell is empty, so the shipped recipe never meets it. A scientist who writes `[]` believes nothing is missing.

## Not differences, but a scientist would be misled (engine and hand side agree)

- **A repeated key on the metadata side multiplies rows.** Dirty data: sample `36428015` has two metadata rows (Parent/Norway and Layer/Germany): its hits appear twice, in two countries. No warning; the
  join is a left join with no `validate`. In the figures that count samples the sample is counted once, in the country of its first line (the choice of the hand side and of the plot's `polars_unique`).
- **A NaN passes the `>` thresholds.** A NaN identity or overlap is a number in Polars and the greatest one, so `NaN > 90` is true and the line is kept as a hit (checked on both sides).
- **Text is not cleaned beyond `strip`.** `norway` and `Norway` are two groups; the text `NA` stays a country; a Source of only spaces becomes the empty text `""`. The drug name is the exception: it is
  made lower case and stripped to find its category (`Kanamycin` and ` kanamycin ` are one drug).
- **A hit with no category is told, not hidden** (new, 2026-11-29): a drug that is not in the reference table or an empty phenotype on a detected hit gives `category_note = "not in the reference table"` and counts in
  `hits_without_category`; it is not a category, so a sample can look less resistant than it is when the table lacks a drug. The figures do not show these counts; the join table does.
- **A sample with no country (source) in the metadata is a group of its own** (new, 2026-11-29): the plots fill the missing value with `no country` (`no source`) before counting, so the sample stays visible; the metadata is not changed.
- **Order.** The recipe states no row order for the metadata, and no rule where missing values go in `polars_sort`. Both are equal to the plain-Polars defaults today (file order; missing first). Listed in `README.md`.
- **The multi-resistance flag is computed on the lines that survived the thresholds and the join** (the step order): a drug of a hit that fails the thresholds is not counted.

## Choices made on the hand-written side where the recipe is silent

A missing phenotype is not a category; an empty cell is a text, not a missing value, unless `null_values` says so (F2); ascending sort, missing first; where the app puts the lines it adds (after the
table's own lines, ascending by id); the first line of a sample with a repeated metadata key decides its group in the figures; Polars rounds half away from zero (the figures' labels). A reading of Eve's that
differs turns a finding into an agreement or the other way round.
