Written for recipe version: 0.9

This guide describes the recipe as its author wrote it. It does not describe the steps you add in Audit mode. You choose those steps, and you are responsible for them.

## The question this recipe answers

How many alleles are missing in each isolate, and how far apart are the two isolates of each pair (hamming distance)?

**It is not for:** deciding that two isolates belong to one outbreak. The limits of the categories and colours are the recipe maker's choice, not a standard. A distance counts only the genes (loci) that could be read in both isolates, so a pair with many missing alleles can look closer than it is. No test is made. The test data is invented: the numbers below (50 isolates, 1 225 pairs) are not findings.

## Do not do

These are Audit mode steps, run on the test data: choose the table on "Path of the data" and add a filter there. T1 is a file or joined table, T2 a table shared by figures.

| Do not | What goes wrong | Do this instead |
|---|---|---|
| Remove an isolate by `isolate1` only, at Hamming distances (T1) | it stays in the pairs where it is `isolate2` (for one test isolate: 25 pairs), and in both typing figures (50 isolates) | write the condition for `isolate1` and for `isolate2` |
| Choose pairs by hamming distance at Hamming distances (T1) | the typing figures lose isolates without a word: hamming 7 or less leaves 33 of 50 | choose pairs at "Isolate pairs" (T2) |
| Remove isolates at "Isolates, one row per isolate" (T2) and read the distances as if they were gone | the distance figure still has all 1 225 pairs | remove the isolate as under "Do" |
| Choose isolates by `missing_alleles_isolate1` only, at Hamming distances (T1) | with 20 or less: 540 of 1 225 pairs are left, but all 50 isolates are still in the typing figures | at the same table, add the condition for `missing_alleles_isolate2` too (with 20 or less: 21 isolates, 210 pairs) |
| At "Isolates per category of missing alleles" (T3), remove categories with few isolates and read the empty place as if there were no isolate | the isolate is there, its bar is not | read each bar with its count |

## Do

| To | Do this |
|---|---|
| remove an isolate | at Hamming distances (T1), add `isolate1` not equal to it **and** `isolate2` not equal to it (49 isolates, 1 176 pairs are left) |
| choose pairs by distance | filter `hamming` at "Isolate pairs, one row per unordered pair" (T2): 7 or less leaves 28 pairs, and the figures about isolates keep all 50 |

**Warning.** Other uses than the ones listed here can give a figure that says something false. Check such a use yourself before you rely on the figure.

## What each figure counts

| Figure | What is counted, out of what |
|---|---|
| Isolates with missing alleles | isolates in each category of missing alleles, out of the isolates that are in at least one pair |
| Percent of alleles typed per isolate | one bar for each isolate that is in at least one pair: typed alleles as a percent of the scheme |
| Hamming distances | pairs of isolates at each distance and number of missing alleles; pairs share isolates, so they are not independent |

## Where to read more

Under "Details" below: the two files, and the steps of each place.

## Details

### The data it expects

Two tab-separated files.

- **Hamming distances:** one line per pair of isolates, with `isolate1`, `isolate2`, `hamming`, the compared, typed and missing alleles of the pair, and the typed and missing alleles of each of the two isolates. `hamming` counts the differing alleles over the loci called in both isolates; a locus that is missing in either isolate is ignored.
- **Additional information:** one line for the whole dataset, with Species, Schema and Schema origin.

The test data of this recipe is invented and is not real samples.

### The steps and places, and what happens there

- **Hamming distances (T1):** a line in which either isolate name is empty is removed.
- **Pairs with the additional information (T1):** the line of the additional information is put on every pair.
- **Isolate pairs, one row per unordered pair (T2):** one row per pair.
- **Isolates, one row per isolate with typed and missing alleles (T2):** each isolate once, taken from both isolate columns of the pairs. An isolate is in this table only when it is in at least one pair.
- **T3:** the numbers of pairs per hamming distance, of isolates per category of missing alleles, and the percent of the scheme typed per isolate.

### What each figure shows and does not show

A figure's caption and remarks stand with the figure in the app, under it in the report and in the notes file beside an exported picture; a picture copied alone does not hold them. The legend inside each picture says which group each colour stands for.

- **Isolates with missing alleles** and **Percent of alleles typed per isolate** count the isolates that are in at least one pair of the table.
- In **Isolates with missing alleles**, the last place, "missing" (grey), holds the isolates with no count of missing alleles: it is not known how many are missing, which is not the same as none.
- **Hamming distances** shows one point for each value of (missing alleles of the pair, hamming), sized by the number of pairs. Pairs share isolates, so they are not independent; no test is made. A pair with an isolate that lost many alleles shows a lower distance partly because fewer loci are compared.

### Why some colours are tied to a category

Three figures give a class a fixed colour: the categories of missing alleles (green, light green, orange, red, and grey for "missing"), the percent typed (green, orange, red) and the pairs of the distance figure (red for a close pair, blue for the others). A colour is tied to a category only where it has a meaning: green reads as good, red as poor, grey as not known, and red in the distance figure draws the eye to close pairs. The classes are made by this recipe from limits on a number, so no new name can appear. If you change a limit in the recipe, change the name of its group with it, in the step and in the list of colours of the figure: a group that the list does not name is drawn in grey, and the app says so. Where a colour has no meaning, leave the choice to the plot.

### What was tried

On the invented test data, each use under "Do" and "Do not do" was run in Audit mode and the isolates and pairs of the three figures were counted.
