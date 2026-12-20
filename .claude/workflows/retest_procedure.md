# Retest procedure

**Purpose.** Check, by hand and by script, that the stored tiers, the cache keys, the export and the load gate behave as specified, using small recipes with known numbers (deployment `retest`). It is the manual counterpart of the automated suites and the place where a person looks at the screen and at the files.
**When to run it.** After any change to the orchestrator, the cache keys, the tier stores, the export, the load gate or the recipe loader, and before a release. **Scripted counterpart:** `assets/scripts/retest_walkthrough.py` runs RT-01 to RT-07, RT-30 and RT-31 (its RT-30 and RT-31 checks still expect the gate of before ADR-107, the two recipes listed as unavailable and a restart; they must be updated with the code, 2026-11-29) in a real browser (about 4 minutes) and puts the edited files back; the numbers of the recipes are pinned by `app/tests/test_retest_data_analysis_recipes.py`. If a number is different for you, that is a finding.
**Markers.** `[ ]` not tested, `[x]` pass, `[!]` fail, `[~]` polish, `[?]` decision. On a failure add one line starting with `>` with what you saw against what was expected.
**Screen words.** The steps below use the words of the HOME of the `from:` format: the header strip "Table to view" with the choices Source, T1, `T2: <ui_label>`, `T3: <ui_label>` (and the mode Exploration or Audit); the badge next to the table ("Viewing: T2: Samples whose value passes the limit", "T3 = T1", "T3 = T2: ..."); the right panel "Pipeline Audit". A plot reads a place (`from:`) and holds no steps of its own (D-1425, D-1426). The numbers and the files are fixed by `app/tests/test_retest_data_analysis_recipes.py`; the words are PROVISIONAL and are read from the screen when the procedure is run (the scripted counterpart `retest_walkthrough.py` has to be run in a browser once after this rewrite: its selectors were not run here).
Chrome: developer console, Network tab, "Disable cache" on.

---

## 0. Launch

**A. Your normal data analysis recipe** (the export and the plots of the real dummy data analysis recipe):

```
PYTHONPATH=. SPARMVET_APP_FEATURES=config/app_features/developer.yaml ./.venv/bin/shiny run app/src/main.py --reload --port 8000
```

**B. The retest set** (small data analysis recipes with known numbers; its own cache, `tmp/RETEST/`, apart from your
normal `tmp/UI_TEST/`):

```
PYTHONPATH=. SPARMVET_DEPLOYMENT=testing/deployments/retest.yaml SPARMVET_APP_FEATURES=config/app_features/qa.yaml ./.venv/bin/shiny run app/src/main.py --port 8000
```

The qa app features has every feature on (filters, audit, export). The retest set has four data analysis recipes.
In the left panel "Data analysis recipe Choice" the selector offers the empty choice and the four recipes. Two of
them have a data problem on purpose: when you choose `retest_broken_header` or `retest_bad_select_column`, HOME names
the data file it refuses and draws nothing (section 4).

**After you edit a config or data file you do NOT restart the server: save the file and reload the page (F5).**
(The app compares the files with what it loaded, ADR-089.) Restart only if you changed Python code.

Start clean when you want: `rm -rf tmp/RETEST` (deletes only the retest cache).

### Files you will edit

| File | Used in |
|---|---|
| `testing/recipes/retest/retest_tier2.yaml` (places marked `EDIT HERE`) | RT-04, RT-05, RT-07 |
| `testing/data/retest/samples.tsv` | RT-06, RT-07 |
| `testing/recipes/retest/retest_top_n_other.yaml` | RT-21 |
| `testing/recipes/retest/retest_broken_header.yaml` | RT-30 |
| `testing/recipes/retest/retest_bad_select_column.yaml` | RT-31 |

Undo any edit with `git checkout -- <file>`.

### Look at the stored files

```
ls -l --time-style=full-iso tmp/RETEST/user/anchors/
```

Tier 1 is `<join>.parquet`, Tier 2 is `<join>__T2.parquet`. A changed modification time means the file was rewritten.

---

## 1. Tier 2 stored as a parquet with a chained key — data analysis recipe `retest_tier2`

The data: 12 samples (`s01`..`s12`), columns `group` (A, B, C), `value`, `year`. The join **Result** (`from: [Samples]`) holds the named T2 `samples_above_value_limit` (`from: Result`, one step: keep `value >= 10`).
The plot `value_by_group` reads that named T2 (`from: samples_above_value_limit`). The join **All_samples** has no T2 and no T3; the plot `samples_per_year` reads it (`from: All_samples`).
Stored files are named `<recipe id>@<table>.parquet` (T1) and `<recipe id>@<table>__T2_<named T2 id>.parquet`; a place with no steps stores nothing and equals the place before it.

- [ ] **RT-01 Load.** Select `retest_tier2`. Tab "Value by group": box plot of the table the plot reads (`from: samples_above_value_limit`; the choice opens on the plot's own place, badge "T3 = T2: Samples whose value passes the limit").
  "Table to view" = T1 shows **12** rows, `T2: Samples whose value passes the limit` shows **8** (`s02 s03 s05 s06 s08 s09 s11 s12`).
  Tab "Samples per year" (reads `All_samples`): its tables show 12 rows and the badge says the place equals the one before it (**T3 = T1**).
  The right panel "Pipeline Audit" lists `[Tier 2] modif_filter` of the named T2.
- [ ] **RT-02 Files.** `ls tmp/RETEST/user/anchors/` shows `retest_tier2@Result.parquet`, `retest_tier2@Result__T2_samples_above_value_limit.parquet`, `retest_tier2@All_samples.parquet`
  and no T2 file for `All_samples` (no named T2, nothing stored).
- [ ] **RT-03 Reuse.** Note the time of `retest_tier2@Result__T2_samples_above_value_limit.parquet`. Switch "Table to view" T1, T2, T1, T2, and press F5.
  The time of the T2 file and of `retest_tier2@Result.parquet` does **not** change.
- [ ] **RT-04 Change a Tier 2 step only.** In `retest_tier2.yaml`, in the step of the named T2 `samples_above_value_limit` (`EDIT HERE (RT-04)`),
  change `value: 10` to `value: 20`, save, F5.
  The named T2 now shows **3** rows (`s05 s06 s09`). Its parquet file has a new time; `retest_tier2@Result.parquet` (T1) has the **old** time.
- [ ] **RT-05 Move a step from Tier 2 to Tier 1.** Restore `value: 10`. Then cut the step out of the named T2 and put it in the tier 1 list of the join (`EDIT HERE (RT-05)`):
  ```yaml
  Result:
    from: [Samples]
    tier1:
      steps:
        - action: modif_filter
          column: value
          op: ge
          value: 10
          na: remove
  ```
  The named T2 `samples_above_value_limit` then has no step, and a named place with no steps is **refused** (F08): the recipe is not opened and the message names the place. Remove the
  named T2 and let the plot read `Result` (`from: Result`); the walkthrough script writes this form (`with_step_moved_to_tier1`). Save, F5. T1 now shows **8** rows (the step is in Tier 1), the plot's badge says **T3 = T1**,
  and the T2 parquet file is **gone** (no false T2 data). `retest_tier2@Result.parquet` has a new time.
- [ ] **RT-06 Change the data.** Restore the data analysis recipe (`git checkout -- testing/recipes/retest/retest_tier2.yaml`).
  Add a line at the end of `samples.tsv` (tabs between the fields): `s13	A	40	2024`. Save, F5.
  T1 shows **13** rows, the named T2 **9**. Both parquet files have new times.
  Then `git checkout -- testing/data/retest/samples.tsv`.
- [ ] **RT-07 Export refused when files changed after the view was opened**.
  Open `retest_tier2` and **do not reload**. Edit `samples.tsv` as in RT-06 (or change `value: 10` in the step of the named T2 of the data analysis recipe) and save.
  Left panel Export, click "Export Bundle". Expected: a red notification "Export blocked: the data files (or the data analysis recipe)
  changed since this view was opened. Reload the page (F5)..." and the downloaded zip contains **only**
  `EXPORT_NOT_CREATED.txt`. Read it: it says what changed, what it means, what to do, and lists the keys.
  Then F5, export again: it works. Restore the file with `git checkout`.
  > Check that the text is understandable to you. This is the part that must be clear.

## 2. Export — data analysis recipe `retest_tier2`, original files

Left panel Export: bundle label `retest`, scope "Global", PNG, click "Export Bundle". Unzip it.

- [ ] **RT-10 Content.** `Result/plots/value_by_group.png`, `All_samples/plots/samples_per_year.png`,
  `Result/T1.tsv` (**12** rows), `Result/T2_samples_above_value_limit.tsv` (**8** rows), `All_samples/T1.tsv`
  (and **no** T2 file for `All_samples`: it has no named T2; one file per named place that has steps, `export_places.py`), `data_analysis_recipes/`, `lineage/`, `report.qmd`, `report.html`, `README.txt`. No `*_ERROR.txt`.
- [ ] **RT-11 Plot = screen.** The exported `value_by_group.png` is the same picture as the Result plot on screen
  (8 values, nothing below 10, groups A B C).
- [ ] **RT-12 Keys.** In `README.txt` (section Reproducibility): Data Analysis Recipe SHA256, Data batch hash, and per dataset
  `tier1_key=...` and the key of each place that has steps (the named T2). For `All_samples` the README says the place equals the one before it and gives no key of its own (read the line and report its words). The same lines are in the
  provenance table of `report.html`. The PNG carries them too (`exiftool` or `identify -verbose file.png | grep sparmvet`).
- [ ] **RT-13 Keys = stored files.** The keys in the README equal the ones inside the parquet files:
  ```
  PYTHONPATH=. ./.venv/bin/python -c "
  import pyarrow.parquet as pq
  for f in ['retest_tier2@Result','retest_tier2@Result__T2_samples_above_value_limit']:
      m = pq.read_metadata(f'tmp/RETEST/user/anchors/{f}.parquet').metadata
      print(f, {k.decode(): v.decode()[:16] for k, v in m.items() if k.startswith(b'sparmvet')})"
  ```
- [ ] **RT-14 Change one thing, export again.** (a) change `value: 10` in the step of the named T2: only the key of that place changes
  and the plot changes; (b) add a row to `samples.tsv`: Data batch hash, `tier1_key` and the key of the named T2 change; (c) change an
  included file or a Tier 1 part: Data analysis recipe SHA256 and the keys change. Nothing exported may show the state from before the change.
- [ ] **RT-15 Exploration is never exported.** Mode Exploration. Left panel Filters: column `value`, operator `<`, value `20`, "Add row", "Apply" (this is exploration: nothing is sent to audit; the panel and the Export panel say
  that only audit steps are exported). Export: the bundle is **identical to an export made without the filter**: same plots, no `FILTERS.txt`, no `*_audited.tsv` file.
  (Automated: `test_export_download.py::test_exploration_filters_are_never_exported`.)
- [ ] **RT-16 Audited step: plot and data.** Do RT-17 below, then open the audited file of the place the plot reads (`Result/T2_samples_above_value_limit_audited.tsv`, or `Result/PS_<id>_audited.tsv` when the step
  was made for one plot): **5** rows (`s02 s03 s08 s11 s12`: values below 20 inside the 8). The plot `samples_per_year` has no audited step: its table stays as it was and it has no audited file.
  There is no `T3_data_<plot>.tsv` any more: a plot reads a place and the place has the file (D-1516, D-1612).
- [ ] **RT-17 Audited steps are always exported** (only what is sent to audit is exported, and it is recorded).
  Mode Audit. In the step bar ("Create an audit step") build the condition `value < 20` at the place `T2: Samples whose value passes the limit`, "Try", write a reason ("Reason (required)"), "Add to audit pipeline".
  Export. Expected: the audited file of RT-16 (**5** rows), the audit steps file with your reason, the plot `value_by_group.png` drawn from the audited table (values below 20), the README section of the audit steps
  naming the step and the place, and the audit trail with your reason in `report.html`. No `FILTERS.txt`. Try a drop of `value` at `T1: Result` first: the app refuses it, because the later step and the plot read it (D-0782 b, D-0927).
- [ ] **RT-18 Pure Result app features.** Launch with `pipeline-static.yaml` instead (deployment B) and `SPARMVET_DATA_ANALYSIS_RECIPE=retest_tier2` (a static page must name its data analysis recipe): export still works
  and holds the Result.

## 3. `step_top_n_other` — data analysis recipe `retest_top_n_other`

Data: 21 rows, 18 samples, 8 variants `V1..V8` and 1 missing value. Sample `s07` has 4 rows of `V2`. The data analysis recipe keeps the
top **3** variants, counting the number of different samples (`count_distinct: sample_id`).

- [ ] **RT-20 Result.** Home shows the plot "Rows per grouped variant" (if the area is empty, report it: the plot must draw without a click). Bars: **Other 9, V1 6, V3 3, V4 2, nan 1**. The data preview has the new column `variant_top3`; the missing value
  stays empty (it is not "Other"); the bar `nan` is that one row. V4 is kept, V5 is not: tie of 2 samples, V4 wins alphabetically.
- [ ] **RT-21 Without `count_distinct`.** In `retest_top_n_other.yaml` delete the line `count_distinct: sample_id`, save, F5.
  Now the kept variants count **rows**: bars **V1 6, V2 4, V3 3, Other 7, nan 1**. (V2 is kept because it has 4 rows, although
  only one sample.) Restore the file.
- [ ] **RT-22 Action help.** In BLUEPRINT open the action picker and find `step_top_n_other`: description and YAML example are shown.

## 4. The recipe gate: a recipe with a bug is not listed; a wrong data FILE is refused when the recipe is chosen

The gate follows ADR-107 (2026-11-29; built on branch `task/d1-d2-checks-split`, words PROVISIONAL): the structure of every recipe is checked at start (a recipe with a bug is not in the selector and is listed beneath it with its reason and contact); the data of a recipe is checked when you choose it, and a problem of the data refuses the FILE, never the recipe: the recipe stays in the selector. There is no periodic check: after you fix a file, choose the empty choice "Choose a data analysis recipe" and then the recipe again (or reload the page, F5); no restart is needed.

- [ ] **RT-30 Renamed header.** Launch deployment B (section 0). `retest_broken_header` is in the selector. Choose it: the centre says *"The data analysis recipe 'retest_broken_header' is chosen, but its data is not usable yet, so nothing is shown."* and, under "Refused:", that the file `genes_renamed_header.tsv` (table `Genes`) is refused because the declared column `predicted_phenotype` is not found in it, with where to look. Nothing is drawn. In `retest_broken_header.data.yaml` (its example-data file: the recipe names no data file since W5) change the path to `genes.tsv`, choose the empty choice and the recipe again: its plot "Genes" appears.
- [ ] **RT-31 Select step with a misspelled column.** `retest_bad_select_column` is in the selector. Choose it: the same block says that the file `genes.tsv` (table `Genes`) is refused, with the engine's message *unable to find column "phenotype"* and the columns that exist. The file is right and the bug is in the recipe: the app cannot yet tell the two apart (ADR-107, open; D-0765), so check that the message says "If the file is right, the recipe may need a change". In the `polars_select` step of the file (`EDIT HERE`) change `phenotype` to `predicted_phenotype`, choose the empty choice and the recipe again: it opens. The same check runs on demand in BLUEPRINT with "Validate data analysis recipe" (advisory there: nothing is hidden).

## 5. Other checks with the normal recipe (deployment A)

- [ ] **RT-40 MLST.** Recipe `1_test_data_ST22_dummy`, plot `MLST_counts_bar`: many bars with real sequence types (19 kinds) and one bar **"Non Determined"** with 2 samples. No bar called "keep". Same in the facets of `integration_plot`.
- [ ] **RT-41 BLUEPRINT plot error banner.** In BLUEPRINT select a node of a plot that has no data yet: a yellow banner above the plot explains it ("No data loaded for ..."). Select a node with data: the plot shows and the banner is gone. (Not covered by an automated test.)

---

## 6. What the automated tests already cover (do not repeat by hand)

Commands: `rules_verification_testing.md` section 8 (headless baseline and browser gate).

| Covered | Test |
|---|---|
| Tier 2 stored, reused, recomputed, removed; corrupt file; categorical columns read back | `app/tests/test_tier2_store.py` |
| Chained keys and cache rebuild rules | `test_cache_chain.py`, `test_cache_keys.py` |
| Every shipped plot renders from the stored Tier 2 | `test_render_every_plot.py` |
| Export keys recorded; export refused after a change; My view build T3 > T2 > T1 | `test_export_provenance.py`, `test_export_view_consistency.py` |
| A real export download (keys in the README, no error files, refused after a data change, exploration never exported) | `test_export_download.py` |
| The retest recipes give the numbers of this procedure | `test_retest_data_analysis_recipes.py` |
| The gate leaves a recipe with a bug out of the list, with its reason; a data problem refuses the file, never the recipe (ADR-107) | `test_data_analysis_recipe_load_gate.py`, `test_gate_split_d1.py`, `test_retest_data_analysis_recipes.py` |
| No render writes a reactive value (ADR-045) | `test_render_purity.py` |

## 7. When a check fails

Write the id, what you saw and what was expected; open one issue per problem (`gh issue create -R evezeyl/SPARMVET_VIZ`, a draft first in `issue-drafts/`); when it is fixed, re-run the check and tick it. A change of the procedure goes in the same commit as the change of behaviour it follows.
