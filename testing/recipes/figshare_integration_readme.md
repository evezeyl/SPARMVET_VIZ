Written for recipe version: 1.1

This guide describes the recipe as its author wrote it. It does not describe the steps you add in Audit mode. You choose those steps, and you are responsible for them.

## The question this recipe answers

In *E. coli* from animals: for each antibiotic with a clinical cut-off, what share of the tests gave each result? In each host animal, what share of the tested samples has a reported gene of each family and class?

The data are a large example to try the app, not a study of resistance.

**Before you conclude anything:**

- The antibiotic figure does **not** show all tests. It shows only results with a clinical cut-off. An antibiotic or a sample can be missing from it and still have been tested.
- An empty tile means "no reported result", not "absent".
- A gene share near 100 % is not by itself a sign of acquired resistance.

## Do not do

| Do not | What goes wrong | Do this |
|---|---|---|
| Remove a sample at one joined table only | the other figures still count it | remove it at both file tables, "fg phenotypes" and "fg genotypes" |
| Filter by host at one joined table only | the other figures keep that host | put the same filter on both joined tables, "tests" and "reported genes" (the metadata table takes no steps) |
| Remove genes by a condition on the joined table "reported genes" | a sample left with no line leaves n, and the shares change | remove genes at "fg genotypes" |
| Remove one kind of result (for example NI) from the table of counted tests | n beside the antibiotic still includes it | remove it at "fg phenotypes" or at the table of tests |
| Remove small counts from a counted gene table, then read an empty tile as "none" | the tile is empty because you removed it | leave the counts, and read the number in the tile |

What was tried on the example data: removing a sample, a gene and a host (at the places named above, and at one joined table only), a condition on the joined gene table, removing NI and removing small counts. Other steps were not tried.

## The data it expects

**Entities = samples.** Three files, linked by `sample_id`: antibiotic tests (one line per sample and antibiotic), genes found (one line per gene of a sample) and metadata (one line per sample, with the host). The host is taken from the metadata, also where the gene file says otherwise.

- A sample with no line in the gene file counts as a sample with no reported gene. The app cannot know whether it was searched.
- A sample with no line in the test file is in no figure, also when it has genes.
- A test that is written twice (for example again in a later batch) is counted twice. The recipe does not remove it.

The example data are those of Chung et al. 2023 (doi 10.6084/m9.figshare.21737288.v1). The numbers in this guide are from these data and change with other data.

## The steps and places, and what happens there

- Tests and genes are never joined to each other, so no test is counted once per gene.
- **Results marked "iq" are not drawn.** The data do not say what "iq" means or which cut-off gave these results, and the paper's supplement calls part of them not interpretable. They stay in the test tables and in the export. In the example data, 33 antibiotics have only "iq" results, and 105 of the 980 samples have no result with a clinical cut-off.
- The results are laboratory tests, not predictions from genes.
- **Plasmid replicons are left out of the gene figures.** A replicon is part of what a plasmid uses to copy itself; finding one says that a plasmid of that group is probably there. It does not say which genes are on it or how easily they move, and none reported does not mean no plasmid. Replicons stay in the gene tables and in the export.
- A gene with no family or class in the file is shown as "family not stated" or "class not stated".
- The gene figures count tested samples (any test, "iq" included). If you remove all tests of a sample, it also leaves these figures.
- The figures are drawn from counted tables. To remove one sample, go to the test or gene table.

## What each figure shows and does not show

| Figure | What is counted, out of what | Read with care |
|---|---|---|
| Test results per antibiotic | tests with each result (S, I, R, NI: not interpretable), out of all tests of that antibiotic with a clinical cut-off (CLSI); n beside the name | NI is part of n. Doxycycline: 52 resistant is 35 % of all 148 tests, but 95 % of the 55 that can be read. Read n first: in the example data the smallest n is 23 |
| Samples with each gene family, by host | samples with at least one reported gene of the family, out of the tested samples of the host (the two numbers in the tile) | a reported gene does not prove resistance. The rows MFS (here mostly `mdf(A)`) and ampC (`blaEC`) are near 100 % |
| Samples with a gene of each class, by host | the same, by class | the same |
