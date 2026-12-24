> Replaced on 2026-12-24 (D-1892) by the live text of `.claude/workflows/retest_procedure.md`. Below is the old wording of the sections that changed; it is not a rule.

# Retest procedure

**Purpose.** Check, by hand and by script, that the stored tiers, the cache keys, the export and the load gate behave as specified, using small recipes with known numbers (deployment `retest`). It is the manual counterpart of the automated suites and the place where a person looks at the screen and at the files.
**When to run it.** After any change to the orchestrator, the cache keys, the tier stores, the export, the load gate or the recipe loader, and before a release. **Scripted counterpart:** `assets/scripts/retest_walkthrough.py` runs RT-01 to RT-07, RT-30 and RT-31 (its RT-30 and RT-31 checks still expect the gate of before ADR-107, the two recipes listed as unavailable and a restart; they must be updated with the code, 2026-11-29) in a real browser (about 4 minutes) and puts the edited files back; the numbers of the recipes are pinned by `app/tests/test_retest_data_analysis_recipes.py`. If a number is different for you, that is a finding.
**Markers.** `[ ]` not tested, `[x]` pass, `[!]` fail, `[~]` polish, `[?]` decision. On a failure add one line starting with `>` with what you saw against what was expected.
**Screen words.** The steps below use the words of the HOME of the `from:` format: the header strip "Table to view" with the choices Source, T1, `T2: <ui_label>`, `T3: <ui_label>` (and the mode Exploration or Audit); the badge next to the table ("Viewing: T2: Samples whose value passes the limit", "T3 = T1", "T3 = T2: ..."); the right panel "Pipeline Audit". A plot reads a place (`from:`) and holds no steps of its own (D-1425, D-1426). The numbers and the files are fixed by `app/tests/test_retest_data_analysis_recipes.py`; the words are PROVISIONAL and are read from the screen when the procedure is run (the scripted counterpart `retest_walkthrough.py` has to be run in a browser once after this rewrite: its selectors were not run here).
Chrome: developer console, Network tab, "Disable cache" on.

---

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

## 5. Other checks with the normal recipe (deployment A)

- [ ] **RT-40 MLST.** Recipe `1_test_data_ST22_dummy`, plot `MLST_counts_bar`: many bars with real sequence types (19 kinds) and one bar **"Non Determined"** with 2 samples. No bar called "keep". Same in the facets of `integration_plot`.
- [ ] **RT-41 BLUEPRINT plot error banner.** In BLUEPRINT select a node of a plot that has no data yet: a yellow banner above the plot explains it ("No data loaded for ..."). Select a node with data: the plot shows and the banner is gone. (Not covered by an automated test.)

---
