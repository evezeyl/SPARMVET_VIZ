Written for recipe version: 1.4

This guide describes the recipe as its author wrote it. It does not describe the steps you add in Audit mode. You choose those steps, and you are responsible for them.

## The question this recipe answers

In *E. coli* from animals: for each antibiotic with a clinical cut-off, what share of the tests gave each result? In each host animal, what share of the tested samples has a reported gene of each family and class? A large example to try the app, not a study of resistance.

**Before you conclude anything:**

- **The antibiotic bars compare different animals.** A bar holds only the hosts with a clinical result for that antibiotic: ceftiofur is cattle only, doxycycline and minocycline horse only, ampicillin cat, cattle, dog and horse. **Swine has no clinical result:** none of its 102 samples is in this figure.
- **Four rows are near 100 % in every host:** MFS and MULTI-DRUG, mostly `mdf(A)` (in 976 of the 980 samples); ampC and beta-lactam, which include `blaEC` (in 709 of the 980 samples) and its variants. The file lists these genes as chromosomal. Such a row is not by itself a sign of acquired resistance.
- An empty tile means "no reported result", not "absent".

## Do not do

These are Audit mode steps: choose the table on "Path of the data", then add a filter.

| Do not | What goes wrong | Do this |
|---|---|---|
| Remove a sample at one table only (one file table or one joined table) | the other figures still count it | remove it at both file tables |
| Filter test results (a kind of result, or an antibiotic) at "fg phenotypes (T1)" | the gene figures change too: their n counts only samples that keep a test | filter at "tests, one line per test (T1)" |
| Filter by host at one joined table only | the other figures keep that host | put the same filter on both joined tables |
| Remove genes by a condition on "reported genes, one line per gene line of a sample (T1)" | a sample left with no line leaves n, and the shares change | remove genes at "fg genotypes (T1)" |
| Remove one kind of result from the table of counted tests (T2) | n beside the antibiotic still includes it | filter at "tests, one line per test (T1)" |
| Remove small counts from a counted gene table (T2), then read an empty tile as "none" | the tile is empty because you removed it | leave the counts, and read the numbers in the tile |

## Do

| To | Do this |
|---|---|
| remove a sample | `sample_id` not equal to it at "fg phenotypes (T1)" **and** at "fg genotypes (T1)" |
| remove a gene | `gene` not equal to it at "fg genotypes (T1)" |
| remove a host | `host_animal_common` not equal to it at "tests, one line per test (T1)" **and** at "reported genes, one line per gene line of a sample (T1)" |
| keep one antibiotic or one kind of result in the antibiotic figure | `mic_id` or `test_result` at "tests, one line per test (T1)" |

**Warning.** Other uses than the ones listed here can give a figure that says something false. Check such a use yourself before you rely on the figure.

## What each figure counts

| Figure | Counted |
|---|---|
| Test results per antibiotic | tests with each result (S, I, R, NI: not interpretable), out of the tests of that antibiotic with a clinical cut-off |
| By gene family, by class (two) | samples with a reported gene, out of the tested samples of the host |

## Where to read more

"Details", below: which hosts are in each bar, the data, the steps and what was tried.

## Details

### Which hosts are in each antibiotic bar

| Hosts | Antibiotics |
|---|---|
| cat, cattle, dog, horse | ampicillin |
| cat, chicken, dog, horse, turkey | enrofloxacin |
| cat, dog | amoxicillin_clavulanic_acid, cefovecin, marbofloxacin, orbifloxacin, pradofloxacin |
| cattle | ceftiofur |
| dog | cefpodoxime, ceftazidime, cephalexin, piperacillin_tazobactam |
| dog, horse | amikacin, cefazolin, gentamicin |
| horse | doxycycline, minocycline |

### The data it expects

**Entities = samples.** Three files, linked by `sample_id`: antibiotic tests (one line per sample and antibiotic), genes found (one line per gene of a sample) and metadata (one line per sample, with the host). The host is taken from the metadata, also where the gene file says otherwise.

- A sample with no line in the gene file counts as a sample with no reported gene. The app cannot know whether it was searched.
- A sample with no line in the test file is in no figure, also when it has genes.
- A test that is written twice (for example again in a later batch) is counted twice. The recipe does not remove it.

The example data are those of Chung et al. 2023 (doi 10.6084/m9.figshare.21737288.v1). The numbers in this guide are from these data and change with other data.

### Your metadata

The metadata is your own table about the samples: one tab-separated text file (`.tsv`, saved as UTF-8). The first line holds the column names, spelled exactly as below (capitals count), in any order. Other columns may be there; they are not read.

| Column, as in the file | Type | Must the column be there | May a cell be empty | What it is |
|---|---|---|---|---|
| `sample_id` | text | yes | yes: the file is accepted, but that line belongs to no sample | the sample; it links the metadata to the test and gene files |
| `host_animal_species` | text | yes | yes | host species (the example data write the scientific name). In no figure |
| `host_animal_common` | text | yes | yes | host animal. The two figures "by host" group by it |
| `specimen_source_tissue` | text | yes | yes | where the specimen is from. In no figure |
| `final_diagnosis` | text | yes | yes | final diagnosis. In no figure |
| `animal_infection_site_uti` | text | yes | yes | infection site: urinary tract or not. In no figure |

The recipe sets no list of allowed values in any column.

There must be no empty line at the end of the file.

- **The link:** write each `sample_id` exactly as the test and gene files write it (capitals and leading zeros count; spaces at the start and end are removed).
- **One line per sample.**
- **Empty cell:** it means "no value". Leave it empty. In `final_diagnosis`, `NA` and `n/a` also mean no value; in every other column they are read as text.
- **What no value does:** the sample stays. With no host, it is in a group of its own, with no host name, in the two figures by host.

**The app refuses the file** when a column above is missing or spelled differently; a `sample_id` is there twice; a line has too few or too many fields; it is not a `.tsv` file; or it is exactly the file already in use. When you replace only the metadata, it also refuses a `sample_id` that is not among the samples of your analysis.

**The app accepts it and warns** when you replace only the metadata and some samples are not described: the metadata is then not complete, and the app adds a line for each of them. It does not ask you to confirm the ids.

**Check the ids.** When you upload the metadata together with new test and gene files, the app asks nothing about the ids. It accepts a `sample_id` that neither the test file nor the gene file has (lines are added for it, and it is not counted as tested), a sample of your test and gene files with no metadata line, and a line with an empty `sample_id`.

1. Before the upload: check that the ids in the metadata are those of your test and gene files.
2. After the upload: open "Show the log of the ids" in the red block above the tabs. The block gives counts for each table; the ids are in the log. A line with an empty `sample_id` is counted as a line with no usable id. The block can be there after a correct upload too, for example when a result file has no line for a sample.
3. If the metadata holds a wrong id: a corrected metadata file uploaded alone is refused, because it lacks the wrong id. Open the app again, choose this recipe, press "Start a new session with data I choose" when HOME lists your sessions, and upload all files together.

Example of three lines (invented values), with a tab between the columns:

```text
sample_id	host_animal_species	host_animal_common	specimen_source_tissue	final_diagnosis	animal_infection_site_uti
sample_A	Bos taurus	cattle	milk	mastitis	Not UTI/urine/urinary tract
sample_B	Canis familiaris	dog	urine	cystitis	UTI/urine/urinary tract
sample_C	Equus caballus	horse	lung		Not UTI/urine/urinary tract
```

### The steps and places, and what happens there

- Tests and genes are never joined to each other, so no test is counted once per gene.
- **Results marked "iq" are not drawn.** The data do not say what "iq" means or which cut-off gave these results, and the paper's supplement calls part of them not interpretable. They stay in the test tables and in the export. In the example data, 33 antibiotics have only "iq" results, and 105 of the 980 samples have no result with a clinical cut-off.
- "NI" (not interpretable) is the word of the article for a result that its test values do not settle (Chung et al. 2023, PLoS ONE, doi 10.1371/journal.pone.0290473, Methods).
- The results are laboratory tests, not predictions from genes.
- **Plasmid replicons are left out of the gene figures.** A replicon is part of what a plasmid uses to copy itself; finding one says that a plasmid of that group is probably there. It does not say which genes are on it or how easily they move, and none reported does not mean no plasmid. Replicons stay in the gene tables and in the export.
- A gene with no family or class in the file is shown as "family not stated" or "class not stated".
- The class names are those of the source file. "LEAF RUST" is one line, one dog sample, gene `rph`.
- The gene figures count tested samples (any test, "iq" included). A sample whose tests are all removed at "fg phenotypes (T1)" leaves these figures too.

### What each figure shows and does not show

A figure's caption and remarks stand with the figure in the app, under it in the report and in the notes file beside an exported picture; a picture copied alone does not hold them. The antibiotic picture also holds "NI = not interpretable".

| Figure | Read with care |
|---|---|
| Test results per antibiotic | NI is part of n. Doxycycline: 52 resistant is 35 % of all 148 tests, but 95 % of the 55 that can be read. Read n first: in the example data the smallest n is 23. Hosts differ from bar to bar |
| Samples with each gene family, by host | a reported gene does not prove resistance. The two numbers in a tile are the samples with the family and the tested samples of the host |
| Samples with a gene of each class, by host | the same, by class |

### What was tried

On the example data: removing a sample, a gene and a host (at the places named above, and at one table only), a result or an antibiotic at "fg phenotypes" and at the table of tests, a condition on the joined gene table, removing NI and removing small counts. Other steps were not tried.
