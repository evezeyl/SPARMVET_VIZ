# Data sources

The data files in this repository and in the releases (zip files, container image), where they came from,
under which licence, and what was changed. Data that is not ours keeps its own licence; the Apache License 2.0 of
the software (LICENSE, NOTICE) does not cover it.

Last checked: 2026-12-07 (the licence statement of the figshare record, see below).

## 1. "figshare" example data (recipe `figshare_integration`)

Files in a release: `example_data/figshare/fg_phenotypes.tsv`, `fg_genotypes.tsv`, `fg_metadata.tsv`.
In the repository: `libs/transformer/tests/data/fg_*.tsv`, made from the original files kept in
`testing/data/figshare.21737288/csv/` (with a capture of the figshare page of 2026-03-29).

| | |
|---|---|
| Dataset | "Sample information for AMR analysis." |
| Author | Henri Chung (ORCID https://orcid.org/0000-0001-5357-2887) |
| Published by | figshare, 2023-02-17 (record created 2023-02-17, version 1) |
| Source | https://doi.org/10.6084/m9.figshare.21737288.v1 |
| Licence | Creative Commons Attribution 4.0 International (CC BY 4.0), https://creativecommons.org/licenses/by/4.0/ (legal code: https://creativecommons.org/licenses/by/4.0/legalcode) |
| Related article | Chung HC, Foxx CL, Hicks JA, Stuber TP, Friedberg I, Dorman KS, Harris B (2023). An accurate and interpretable model for antimicrobial resistance in pathogenic Escherichia coli from livestock and companion animal species. PLoS ONE 18(8): e0290473. https://doi.org/10.1371/journal.pone.0290473 |
| Funding named on the record | Hatch Project IOW03717 |

Citation (the one figshare gives): Chung, Henri (2023). Sample information for AMR analysis.. figshare. Dataset.
https://doi.org/10.6084/m9.figshare.21737288.v1

**Changes made by SPARMVET_VIZ** (the data in the release are not the original files, and the authors of the dataset
did not review or endorse this adaptation):

1. The three original CSV files (comma separated) were converted to tab separated files (`.tsv`) with Polars
   (`assets/scripts/figshare_triple_integration.py`, commit 4c4eaabc, 2026-03-29). Only the separator and the way a value
   is quoted changed. Checked on 2026-12-07 by reading both forms with a CSV parser: every cell of `fg_genotypes`,
   `fg_phenotypes` and `fg_metadata` is equal in the TSV and in the CSV (compared again on 2026-12-20 with Polars, all values read as text, the CSV of `testing/data/figshare.21737288/csv/` against the TSV of `libs/transformer/tests/data/`: same columns, same rows, same values; `fg_genotypes` 10839 rows, `fg_phenotypes` 18437 rows, `fg_metadata` 980 rows).
2. In `fg_metadata` (CSV and TSV) 20 carriage return bytes (ten CR CR LF sequences inside nine quoted values of the columns
   `specimen_source_tissue` and `final_diagnosis`) were removed on 2026-11-20 (commit 7946e5f2, ledger D-0364). The line
   break inside each value stays. This is why the MD5 of our `fg_metadata.csv` (16188041ce4d54447a58c53de9495218, 105,157 bytes)
   differs from the one of figshare (5b8d9ee7d8dd0c01b838379a3d5b0be4, 105,177 bytes: 20 bytes more).
3. `fg_genotypes.csv` and `fg_phenotypes.csv` in the repository are byte for byte the figshare files (MD5 3ab5f6e729b82ff1eaaf6e597707d3e1
   and 6547139a10e2fb66cf604a53c34bd561, equal to the MD5 the figshare record states).
4. No value, column, row or header was otherwise changed, added or removed (the numbers of rows are equal in the
   CSV and the TSV).

Licence check of 2026-12-07: the licence "CC BY 4.0" is stated by the figshare record in its OAI-PMH metadata
(`https://api.figshare.com/v2/oai`, formats `oai_dc` and `oai_datacite`) and by the DataCite record of the DOI
(`rightsIdentifier cc-by-4.0`). The figshare REST API (`/v2/articles/21737288`) returns an empty `license` field and the
page of figshare answers an automatic request with a challenge page, so the licence could not be read from the page itself;
the capture of the page made by the project on 2026-03-29 shows "CC BY 4.0". Open the DOI before you rely on the licence.

No warranty is given for the data (CC BY 4.0, section 5).

## 2. "ST22 dummy" example data (recipe `1_test_data_ST22_dummy`)

Files in a release: `example_data/1_test_data_ST22_dummy/`. A small dataset of 42 invented samples, made by the project with
`assets/scripts/generate_demo_data.py` from a fixed seed; no value of an earlier real or edited file is copied. The names of
genes and plasmids, their accessions, the sequence types and the serotypes come from public databases and publications, cited
with their licences in `assets/demo_reference/README.md`. The data shows what the app can do; it holds no findings. It is part
of the software and covered by the Apache License 2.0.

## 3. Gallery examples (`assets/gallery_data/`)

The 34 Gallery examples use data that the project invented (each `example_meta.md` says so in its "About the data" section;
ten of them are made by `assets/scripts/gallery_synthetic_data.py` with fixed seeds). The data is part of the software and
covered by the Apache License 2.0. The "Inspiration & Resources" links of an example point to pages that inspired the method;
nothing of those pages is copied.

## 4. The cgMLST recipe (`cgmlst_hamming`)

Ships without data (its data is not public). The recipe tells the user to upload their own two files in Data Import.

## 5. A dataset that may not be redistributed

None is shipped. If one is added, the release does not carry it: it says where and how to get it and where to put it so that
the recipe works (decision D-1090).
