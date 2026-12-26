Written for recipe version: 0.4

This guide describes the recipe as its author wrote it. It does not describe the steps you add in Audit mode. You choose those steps, and you are responsible for them.

## The question this recipe answers

How many alleles are missing in each isolate, and how far apart are the two isolates of each pair (hamming distance)? The limits of the categories and colours are the recipe maker's choice, not a standard.

## The data it expects

Two tab-separated files.

- **Hamming distances:** one line per pair of isolates, with `isolate1`, `isolate2`, `hamming`, the compared, typed and missing alleles of the pair, and the typed and missing alleles of each of the two isolates. `hamming` counts the differing alleles over the loci called in both isolates; a locus that is missing in either isolate is ignored.
- **Additional information:** one line for the whole dataset, with Species, Schema and Schema origin.

The test data of this recipe is invented and is not real samples.

## The steps and places, and what happens there

- **Hamming distances (T1):** a line with no isolate id is removed.
- **Pairs with the additional information (T1):** the line of the additional information is put on every pair.
- **Isolate pairs, one row per unordered pair (T2):** one row per pair.
- **Isolates, one row per isolate with typed and missing alleles (T2):** each isolate once, taken from both isolate columns of the pairs. An isolate is in this table only when it is in at least one pair.
- **T3:** the numbers of pairs per hamming distance, of isolates per category of missing alleles, and the percent of the scheme typed per isolate.

## What each figure shows and does not show

- **Isolates with missing alleles** and **Percent of alleles typed per isolate** count the isolates that are in at least one pair of the table.\n- In **Isolates with missing alleles**, the last place, "missing" (grey), holds the isolates with no count of missing alleles: it is not known how many are missing, which is not the same as none.\n\n## Why some colours are tied to a category\n\nThree figures give a class a fixed colour: the categories of missing alleles (green, light green, orange, red, and grey for "missing"), the percent typed (green, orange, red) and the pairs of the distance figure (red for a close pair, blue for the others). A colour is tied to a category only where it has a meaning: green reads as good, red as poor, grey as not known, and red in the distance figure draws the eye to close pairs. The classes are made by this recipe from limits on a number, so no new name can appear. If you change a limit or a name in the recipe, change its colour with it: a class that no rule names takes the colour of the last rule. Where a colour has no meaning, leave the choice to the plot.
- **Hamming distances** shows one point for each value of (missing alleles of the pair, hamming), sized by the number of pairs. Pairs share isolates, so they are not independent; no test is made. A pair with an isolate that lost many alleles shows a lower distance partly because fewer loci are compared.

## Do not do

The numbers come from the invented test data of this recipe: 50 isolates, 1 225 pairs.

| Do not | What goes wrong | Do this |
|---|---|---|
| Remove an isolate by `isolate1` only | it stays in the pairs where it is `isolate2` (in one example 25 pairs), and in both typing figures (50 isolates) | write the condition for `isolate1` and for `isolate2` (49 isolates, 1 176 pairs) |
| Choose pairs by distance or missing alleles at a T1 table | the typing figures lose isolates without a word: hamming 7 or less leaves 33 of 50 | choose pairs at "Isolate pairs" (T2): 28 pairs, and the typing figures keep 50 isolates |
| Remove isolates at "Isolates" (T2 or T3) and read the distances as if they were gone | the distance figure still has all 1 225 pairs | remove the isolate at the Hamming distances table, in both columns |
| Choose isolates by `missing_alleles_isolate1` only | with 20 or less: 540 of 1 225 pairs are left, but all 50 isolates are still in the typing figures | write the condition for `missing_alleles_isolate1` and for `missing_alleles_isolate2` |
| Remove categories with few isolates and read the empty place as if there were no isolate | the isolate is there, its bar is not | read each bar with its count |
