Written for recipe version: 1.29

This guide describes the recipe as its author wrote it. It does not describe the steps you add in Audit mode. You choose those steps, and you are responsible for them.

**Demonstration, made-up data (42 samples): not findings. Counts here change with your data.**

## The question this recipe answers

- In how many *E. coli* samples is each resistance, disinfectant and selected virulence gene, and plasmid type, reported?
- How many samples are **predicted** multidrug-resistant, by country and source? That is: genes for 3 or more antimicrobial categories (sulfonamides and trimethoprim count as one, only together; identity above 90, overlap above 80).
- Which sequence types and years? How good are reads and assemblies?

**Not for:** saying that a sample is resistant (no susceptibility test), that a gene is absent (`no reported result` is not absence) or that a sample is good enough (no quality limit). A sample with no line in a result file counts as tested with nothing found, also if the tool was never run on it. Ask who ran the tools.

## Do not do

Audit mode steps, run on demo data: choose the table on "Path of the data", add a filter. T1 is a file or joined table, T2 a table shared by figures. "The box" is the checkbox "Keep the rows with no value in this column".

| Do not | What goes wrong | Do this instead |
|---|---|---|
| Remove a bad sample at one table only, such as ResFinder (T1) | other figures and n keep it | remove it in all ten file tables |
| At a joined table, such as PlasmidFinder with metadata (T1), condition on a gene, plasmid, drug, category, identity or overlap with the box unticked | samples left without a hit drop from n. In the demo data, `plasmid_name` equals `IncX1` there shows 100 % for France (n 1), not 25 % (n 4). At a file table n stays, but the ResFinder heatmaps lose rows | tick the box |
| At ResFinder with metadata (T1), filter on the column `status` (for example only `Detected`) | samples without a hit disappear, even with the box ticked | filter on a column of the hit, box ticked |
| At "Samples, one row per sample, with predicted MDR" (T2), filter on a gene, drug or category | it shows one hit per sample: whole samples go by it, the multidrug result is not recalculated | filter at ResFinder (T1) |

## Do

| To | Do this |
|---|---|
| remove a sample (bad quality) | `sample_id` not equal to it in each of the ten file tables (T1): ResFinder, PlasmidFinder, VirulenceFinder, MLST, Summary, Summary quality, Quality metrics, FastP, Quast, Bracken |
| remove a gene or plasmid type | "not equal" at ResFinder (T1) or PlasmidFinder (T1) |
| keep only one or two genes or plasmid types | "equals" or "any of" at the same tables; tick the box, it starts unticked |
| use a stricter identity | "greater or equal" at the same tables; tick the box |
| keep one country | "equals" at ResFinder with metadata (T1) (multidrug figures), at PlasmidFinder with metadata (T1) (plasmid figure) |

**Warning.** Other uses than the ones listed here can give a figure that says something false. Check such a use yourself before you rely on the figure.

## What each figure counts

| Figure | Counted |
|---|---|
| Predicted MDR (two) | MDR samples, of all in the country or source |
| Plasmid Prevalence | samples per plasmid type, of all in the country (not adding to 100 %) |
| By sequence type (two) | samples per gene, of all of that type |
| Heatmaps, Virulence Bar | genes reported per sample |
| MLST Bar, Year Distribution | samples, 2023 to 2025 only |
| QC, assembly, phenotype figures | measures per sample |
| QA Canaries | app tests, not science |

## Where to read more

"Details", below.

## Details

### The data it expects

**Entities = samples:** the things this recipe counts are samples. One set of result files covers all samples. The limits and lists of the recipe itself (90, 80, 3 categories, the 11 genes, the years 2023 to 2025) do not come from the data.

Every table of samples has the column `sample_id`. It links the tables. The two lists (APEC STEC virulence genes, AMR drug categories) have none: they are look-up tables, not samples.

| Table | What one row of the file is |
|---|---|
| metadata | one sample: `source`, `year`, `country` |
| FastP, Quast, Bracken, Quality metrics | one sample: quality of the reads, quality of the assembly, main taxon |
| MLST | one sample: the sequence type |
| Summary | one sample: the summary of the analysis |
| ResFinder | one resistance gene hit: `gene`, `predicted_phenotype`, `identity`, `overlap`, `accession` (the database entry of the reference gene). Identity and overlap are percentages that say how well the hit matches the reference gene |
| PlasmidFinder | one plasmid hit: `plasmid_name`, `identity`, `overlap` |
| VirulenceFinder | one virulence gene of a sample, as text (`gene: protein`), and the serotype of the sample |
| APEC STEC virulence genes | a list: the 11 virulence genes the recipe looks at |
| AMR drug categories | a list: for each drug or compound, its category and whether it is an antimicrobial or a biocide (column `Kind`). It is an example list; for real use, bring your own in the same format |

A sample that is missing in one of the result files is not lost: the app adds a line for it, and the column `<table>_not_in_original_data` is true on that line.

**Sample lines (ResFinder and PlasmidFinder).** In ResFinder (T1) and PlasmidFinder (T1) every sample has, besides one line for each hit that passes the limits, exactly one line that is not a hit: its status is `sample line` and the columns that describe a hit are empty: gene or plasmid, predicted drug, category, identity, overlap, accession (every name is under "Where to remove hits so that n stays" below). It keeps the sample in the tables when you remove a hit. So ResFinder (T1) of the demo data has 113 lines (71 hits and 42 sample lines) and PlasmidFinder (T1) has 164 (122 hits and 42 sample lines). A sample line is not a result: do not count it as a hit.

**What `no reported result` means.** A cell, a column or a bar that says `no reported result`, `no AMR gene reported`, `no disinfectant gene reported` or `no plasmid reported` holds no reported hit for that sample. It does **not** say that the gene was looked for and is absent. The figures show these cases in the same way:

- **(a) The sample has no line in the file.** The recipe reads this as "the tool ran and reported nothing". The app cannot check that the tool really ran on this sample: confirm it with the person who ran the tool.
- **(b) The sample has hits, but none is above 90 identity and above 80 overlap.**
- **(c) Your steps removed the hit.**

In ResFinder (T1) and PlasmidFinder (T1) the column `ResFinder_not_in_original_data` (`PlasmidFinder_not_in_original_data`) of the sample line is true for (a) and false for (b).

**Which samples are counted in the multidrug and plasmid figures.** n is the number of samples in the list of samples: the MLST table, which holds one line for every sample that the metadata or any result file names (the app adds the lines that are missing there, column `MLST_not_in_original_data`). This list is taken as the list of the samples that were **tested** for resistance and for plasmids. The result files have no column that says that a tool ran on a sample: if a sample was not tested, it is counted all the same, as **not** predicted multidrug-resistant or with `no plasmid reported`. Check this with the person who ran the tools. A line of ResFinder or PlasmidFinder without a sample name belongs to no sample and is not in these two tables.

**Where to remove hits so that n stays.** A condition on a column that describes a gene, a plasmid or a drug also takes away the lines that stand for the samples without any, so at a joined table n becomes smaller (and a heatmap loses their rows), unless the box "Keep the rows with no value in this column" is ticked. These columns are `gene`, `gene_kind`, `predicted_phenotype`, `cge_predicted_phenotype`, `amr_category`, `drug_kind`, `category_note`, `countable`, `counted_category`, `identity`, `overlap`, `accession`, `plasmid_name` and `Selected_Virulence_Genes`. For `status` the box does not help: a sample line says `sample line` there, which is a value, so a condition that keeps only some values ("equals", "any of") removes the sample lines, ticked or not. The box starts ticked for "not equal" and "none of". It starts **unticked** for every other condition, "equals" and "any of" included (keep only a gene, a drug or a category), and the conditions on a number. Tick it, or the sample lines are removed, and a sample with no line left is gone, also from n. To keep every sample in n, remove hits at the table they come from, **ResFinder (T1)** or **PlasmidFinder (T1)**. At a joined table (ResFinder with metadata (T1), PlasmidFinder with metadata (T1), Samples, their sequence type and ResFinder genes (T1)) a sample stays in n as long as its sample line stays. The MLST (T1) table is the list itself: a sample you remove there is gone from n of both figures.

### Your metadata

The metadata is your own table about the samples: one tab-separated text file (`.tsv`, saved as UTF-8). The first line holds the column names, spelled exactly as below (capitals count), in any order. Other columns may be there; they are not read.

| Column, as in the file | Type | Must the column be there | May a cell be empty | What it is |
|---|---|---|---|---|
| `sample_id` | text | yes | yes: the file is accepted, but that line belongs to no sample | the sample; it links the metadata to the result files |
| `Source` | text | yes | yes | Biological Source. Any text: the recipe sets no list |
| `Year` | number | yes | yes | Collection Year. Write a whole year, such as 2024 |
| `Country` | text | yes | yes | Origin Country. Any text: the recipe sets no list |

**Years:** only 2023 to 2025 are shown in the MLST Bar and the Year Distribution. A sample with no year, or with another year, is not in these two figures; it stays in the other figures.

There must be no empty line at the end of the file.

- **The link:** write each `sample_id` exactly as the result files write it (capitals and leading zeros count; spaces at the start and end are removed).
- **One line per sample.**
- **Empty cell:** it means "no value". Leave it empty; do not write `NA` or `-`. In `Source` and `Country` those are read as names, and in `Year` they are refused.
- **What no value does:** the sample stays. In the multidrug and plasmid figures it is in the group `no source` or `no country`.

**The app refuses the file** when a column above is missing or spelled differently; a `Year` is not a number (`2024,0` is not); a `sample_id` is there twice; a line has too few or too many fields; it is not a `.tsv` file; or it is exactly the file already in use. When you replace only the metadata, it also refuses a `sample_id` that is not among the samples of your analysis.

**The app accepts it and warns** when you replace only the metadata and some samples are not described: the metadata is then not complete, and the app adds a line for each of them. It does not ask you to confirm the ids.

**Check the ids.** When you upload the metadata together with new result files, the app asks nothing about the ids. It accepts a `sample_id` that no result file has (that sample is counted in n of the multidrug and plasmid figures), a sample of your result files with no metadata line, and a line with an empty `sample_id`.

1. Before the upload: check that the ids in the metadata are those of your result files.
2. After the upload: open "Show the log of the ids" in the red block above the tabs. The block gives counts for each table; the ids are in the log. A line with an empty `sample_id` is counted as a line with no usable id. The block can be there after a correct upload too, for example when a result file has no line for a sample.
3. If the metadata holds a wrong id: a corrected metadata file uploaded alone is refused, because it lacks the wrong id. Open the app again, choose this recipe, press "Start a new session with data I choose" when HOME lists your sessions, and upload all files together.

Example of three lines (invented values), with a tab between the columns:

```text
sample_id	Source	Year	Country
sample_A	Layer	2024	Norway
sample_B	Broiler	2023	Germany
sample_C	Parent		France
```

### The steps and places, and what happens there

A **place** is a table of the map "Path of the data" where you can look at the data and, in Audit mode, add a filter. T1 is a cleaned or joined table, T2 is shared by some figures, T3 belongs to one figure or a few. A filter changes the place where you put it and everything built from it, and nothing before it.

#### Resistance genes

1. **ResFinder (T1).** Weak hits are removed: a hit stays when its identity is above 90 **and** its overlap is above 80. (The defaults of the ResFinder program are lower: identity 80 % and coverage 60 %, `threshold` 0.80 and `min_cov` 0.60 in its README, https://bitbucket.org/genomicepidemiology/resfinder.) A line whose identity or overlap is empty, or is `NaN` ("not a number"), does not pass either, so it is never the best hit. ResFinder and PlasmidFinder never write `NaN`, and a sample without a hit has no line in their files. A processing step may add the samples that have no result, with empty or `NaN` fields: such a sample has no reported result, as when the app adds the line. A line that names a gene or plasmid but has no identity or overlap is not expected: it does not count as a hit; look at it. The shipped example data has no `NaN`. *Reason for 90 and 80: no justification given* (the recipe says only that Eve chose them on 2026-11-29).
2. The best hit of each gene in each sample is kept: the highest identity, then the highest overlap, then the lowest accession (compared as text), then the first row of the file. A hit without an accession (empty, only spaces, or `-`) is not expected; it loses a tie against a hit that has one. Such an accession is shown as empty in ResFinder (T1) and the tables built from it; the Source table and your file keep what was written. Then every sample gets its sample line (see "Sample lines" above).
3. **ResFinder with metadata (T1).** It starts from the list of samples (MLST); each sample gets its lines from ResFinder (T1), the sample line included. Each line gets the source, year and country of its sample, and the category of the drug of its hit. A predicted phenotype `unknown[...]` is not a drug and is never counted, and a biocide is never counted.
4. In the table of one row per sample (step 5), `categories_per_sample` is the number of different antimicrobial categories counted in the sample, and `predicted_mdr` (**Predicted MDR**) is Yes from **3 categories** (rule adapted from Magiorakos et al. 2012, doi 10.1111/j.1469-0691.2011.03570.x). The whole rule is in "When is a sample predicted multidrug-resistant?" below.
5. **Samples, one row per sample, with predicted MDR (gene columns show the first hit only) (T2).** The number of categories and `predicted_mdr` are worked out here, from the hits that are left after your steps before this table. One row for each sample. Do not filter on a gene, a drug or a category here: only the first hit of each sample is left.
6. **Samples per country and predicted MDR, with 95% interval (T3)** and **Samples per source and predicted MDR, with 95% interval (T3)**. The samples are counted, and each share gets a 95% interval (Wilson method; Wilson 1927, z = 1.96). *Reason for this interval: no justification given.* Every percentage this recipe computes is rounded to one decimal, an exact half away from zero (6.25 gives 6.3). A sample with no country, or no source, is shown as its own group, `no country` or `no source`. There is no `sample_id` any more, so a sample cannot be removed here.

#### When is a sample predicted multidrug-resistant?

> A sample is **predicted multidrug-resistant (genotype)** when the acquired resistance genes found in its genome (ResFinder, identity above 90, overlap above 80) predict resistance to at least one drug in **3 or more antimicrobial categories**. This is a prediction made from genes. No susceptibility test was done, so it is not "multidrug-resistant" in the sense of Magiorakos et al. 2012, whose definition rests on measured non-susceptibility. Sulfonamides and trimethoprim are one category, counted only when genes against both are found. Streptomycin and spectinomycin count as aminoglycosides. Only acquired genes are searched (no point mutations, e.g. quinolone resistance), so a missing category can be a gene not looked for: the count is a minimum for the genes that are searched, and a gene present is not proof of resistance.

1. A category counts once, however many genes or drugs of it the sample has. Only hits that passed the limits of ResFinder (T1) count.
2. **Which gene gives which category.** ResFinder gives each hit a predicted drug (the column `Predicted Phenotype`). The category of the drug, and whether it is an antimicrobial or a biocide, are in the table **AMR drug categories** of the recipe (file `config/references/amr_phenotypes/test_amr_categories_phenotype.tsv`). A predicted phenotype `unknown[...]` is not a drug and counts for nothing. A drug that is not in the table counts for nothing, and the line says so (`category_note`). A cell that names several drugs, separated by a comma with or without a space ("drug a, drug b"), is read drug by drug: each category counts once, the table keeps one line per hit, and `category_note` names a drug that is not in the table. Only a comma separates: a text with ";" or "/" between names is not split, counts for no category, and `category_note` shows it whole (the demo data have no cell with several drugs). In the demo data:

| Genes | Predicted drug | Category counted |
|---|---|---|
| `aac(3)-VIa` | gentamicin | Aminoglycosides |
| `aadA5` | spectinomycin | Aminoglycosides |
| `ant(3'')-Ia`, `aph(3'')-Ib`, `aph(6)-Id` | streptomycin | Aminoglycosides |
| `blaTEM-1B`, `blaTEM-1C` | amoxicillin | Beta-lactams (Penicillins & 1st Gen Cephalosporins) |
| `tet(A)` | doxycycline | Tetracyclines |
| `sul1`, `sul2` | sulfamethoxazole | Folate pathway inhibitors, only with rule 3 |
| `dfrA17` | trimethoprim | Folate pathway inhibitors, only with rule 3 |
| `qacE`, `sitABCD` (disinfectant genes) | `unknown[...]` | none |

3. **Sulfonamides and trimethoprim are one category, `Folate pathway inhibitors`, and it counts only when the sample has genes against both.** A sulfonamide gene alone, or a trimethoprim gene alone, counts for no category. The two genes can be on different lines. No gene of the demo data predicts both drugs; if your table of categories gives one drug the category `Folate pathway inhibitors` (the combination), a hit of that drug counts as both. In the table of one row per sample (T2) you can see this: `sulfonamide_in_sample`, `trimethoprim_in_sample`, `counted_category`, then `categories_per_sample` (the values of the other columns are those of the first line of the sample).
4. **The standard** the rule is adapted from is Magiorakos et al. 2012 (doi 10.1111/j.1469-0691.2011.03570.x): an isolate is multidrug-resistant when it is measured as not susceptible to at least one agent in three or more categories. The count of this recipe is not that: it is a prediction made from genes.
5. **What is adapted and what the count cannot say.** The standard is made for resistance **measured** in the laboratory, on isolates tested against all or nearly all drugs of each category. Here resistance is **predicted from genes**. A gene present does not prove resistance, and a gene absent does not mean that the sample is susceptible: point mutations are not searched. Streptomycin and spectinomycin are counted (as aminoglycosides) although the standard does not list them: without these two drugs the count of the demo data is 1 of 42 samples instead of 5. The table of categories also keeps penicillins and first-generation cephalosporins in one category, where the standard has two; in the demo data this changes no count.
6. **Not comparable with EFSA figures.** The reports of EFSA and ECDC count sulfonamides and trimethoprim as two classes (doi 10.2903/j.efsa.2024.8583, human *Salmonella*). Do not compare the numbers of this recipe with theirs.
7. **A worked example** (samples of the demo data). Sample `60582851` has `aadA5` (spectinomycin), `dfrA17` (trimethoprim), `sul1` (sulfamethoxazole), `tet(A)` (doxycycline) and `qacE` (a disinfectant gene). Counted: Aminoglycosides, Folate pathway inhibitors (it has both `sul1` and `dfrA17`), Tetracyclines. `qacE` counts for nothing. That is 3 categories: **predicted multidrug-resistant**. Sample `76742796` has `blaTEM-1B`, `aph(3'')-Ib`, `aph(6)-Id` and `sul2`. Counted: Beta-lactams and Aminoglycosides; `sul2` counts for nothing, because there is no trimethoprim gene. That is 2 categories: **not** predicted multidrug-resistant.

#### Antimicrobial resistance genes and disinfectant genes

Some genes that ResFinder reports are not against antimicrobials: they give tolerance to disinfectants or stress (in the demo data `qacE` and `sitABCD`, found by DisinFinder). The table **AMR drug categories** says which drugs and compounds are biocides. The joined table **ResFinder genes and their kind (T1)** marks each hit: antimicrobial, biocide, both, or `not in the drug table` (none of its drugs is in the table: the gene stays with the resistance genes, and the heatmap says so when the file gives a predicted phenotype for it). For a predicted phenotype `unknown[...]` the compounds of the second phenotype column are used to say the kind. A biocide gene is **not** in the AMR Heatmap, not in the figure by sequence type and not in the number of genes per sample; a gene that is both stays in them. It has its own heatmap. A sample that has only disinfectant genes stays in every figure and every total.

The two heatmaps take another way than the multidrug figures: ResFinder (T1), then **ResFinder genes and their kind (T1)**, then **Antimicrobial resistance gene hits with the gene count of their sample, most genes first (T2)** or **Disinfectant and stress-tolerance gene hits (DisinFinder) (T2)**, then **Antimicrobial resistance genes, one cell per sample and gene (for the heatmap) (T3)** or **Disinfectant and stress-tolerance genes, one cell per sample and gene (for the heatmap) (T3)**.

#### Plasmids

**PlasmidFinder (T1)** has the same two limits, identity above 90 and overlap above 80 (*no justification given*), and keeps the best hit of each plasmid type in each sample (highest identity, then highest overlap, then lowest accession compared as text, then the first row of the file). **PlasmidFinder with metadata (T1)** starts from the list of samples (MLST), adds the plasmid hits of each sample and its source, year and country. **Samples with each plasmid type, one row per country and plasmid type (T2)** counts the samples; there is no `sample_id` any more. A sample with no reported plasmid is shown as its own bar, `no plasmid reported`, and a sample with no country as its own panel, `no country`.

#### Virulence genes

**VirulenceFinder (T1)** splits each entry into the gene and the protein. **ST22 Anchor (T1)** joins the quality of the reads, the metadata, the sequence type and the virulence genes, and keeps **only the genes of the list of 11**. *Reason for this list: no justification given.* A sample with none of these genes stays in this table, with an empty gene name; its count, added at the next table (T2), is 0. A sample has one row here for each listed gene reported in it (more than one if a gene has two hits). The resistance genes are not in this table. **Virulence genes per sample, most genes first (T2)** adds the number of different virulence genes. **Listed virulence genes, one row per sample and gene (T3)** counts each gene once and draws one block per gene. A sample without a VirulenceFinder result is counted as a sample with no reported result for the listed genes.

**Samples, their sequence type and virulence genes (T1)** is a table of its own for the figure of the same name. It starts from the MLST table (one line for each sample), so **every sample stays**, also a sample with none of the 11 genes. A gene that is not on the list of 11 is an empty row. **Share of the samples of each sequence type with each reported virulence gene (T2)** counts, for each sequence type, the **different samples** (never the rows) that have each gene reported, against **all** the samples of that sequence type, and gives the share in per cent. A sample with none of the 11 genes, also a sample with no VirulenceFinder result, is counted under the name `None of the 11 preselected genes reported`, so it is not lost. That name is not a gene, and the figure draws its column to the right of the genes. A sample whose sequence type is unknown is counted under `Non Determined` (see MLST).

#### Resistance genes by sequence type

**Samples, their sequence type and ResFinder genes (T1)** starts from the MLST table, so every sample stays, also one with no reported hit. It has one row for each sample, gene and antimicrobial category. The category is that of the predicted drug. For a gene whose predicted phenotype is `unknown[...]` it is taken from the drugs of the second phenotype column of ResFinder; this does not change the count of predicted multidrug resistance. Disinfectant genes (biocides) are left out of this figure. **Share of the samples of each sequence type with each reported ResFinder gene, per category (T2)** counts the different samples that have each gene reported against all the samples of the type. A gene whose drugs belong to two categories is shown in both panels; the demo data hold no such gene.

#### Sequence types and years

**MLST (T1)** writes `Non Determined` for a sequence type that is unknown or empty. It is also the list of samples of the multidrug and plasmid figures: a sample you remove here is gone from them too. **MLST with metadata (T1)** adds source, year and country. **Samples of 2023 to 2025 with their era (Early / Recent) (T2)** removes every sample outside the years **2023 to 2025** and every sample without a year. *Reason for these years: no justification given.* It also adds `era`: Early before 2024, Recent from 2024 (*no justification given*; no figure uses it).

#### Quality

**QC Reads Anchor (T1)** puts the quality of the reads, the quality of the assembly, the main taxon and the metadata on one row per sample. **Quast with metadata (T1)** holds three measures of the assembly (`n50`, `total_length`, `largest_contig`), one row for each sample and measure. **No sample is removed for bad quality anywhere in this recipe.**

**Summary phenotype length fragmentation (T1)** counts the resistance phenotypes of each sample: `Susceptible` counts 0, a value that is empty or starts with `unknown` is not counted, every other phenotype counts 1 (*no justification given*); a sample with no value has no count (not 0). The phenotypes are those of the pipeline summary: **no identity or overlap limit is used here**, so the count can include drugs from hits that the ResFinder tables leave out. A sample with only `unknown` values has the count 0.

#### Where to put your own filter

| You want to | Put the filter at | Know that |
|---|---|---|
| keep some countries, sources or years in both multidrug figures (predicted MDR) | ResFinder with metadata (T1), or the one-row-per-sample table (T2) | the number of samples goes down with it, and the intervals get wider |
| the same for the plasmid figure | PlasmidFinder with metadata (T1) | after this place there is no source and no year any more |
| the same for Virulence Bar | ST22 Anchor (T1) | |
| the same for Virulence genes by sequence type | Samples, their sequence type and virulence genes (T1) | a sample you remove there is removed from its sequence type, so n and the shares change |
| the same for ResFinder genes by sequence type | Samples, their sequence type and ResFinder genes (T1) | the same: n and the shares change |
| the same for the sequence type and year figures | MLST with metadata (T1) | the years before 2023 are removed later in any case |
| use a stricter identity or overlap | ResFinder (T1) or PlasmidFinder (T1) | you can be stricter, but not milder: the weaker hits are gone. A sample whose hits you remove there stays in every figure, as `no reported result`. The sample lines have an empty identity: tick "Keep the rows with no value in this column", or the samples with no reported hit leave the heatmaps |
| keep or remove samples by the quality of the reads or of the assembly | QC Reads Anchor (T1) for the read figure, Quast with metadata (T1) for the two assembly figures | no sample is removed for quality anywhere in this recipe: this is your choice, and the figures show the samples that are left |
| remove one sample everywhere | each table where the sample is | the figures start from different tables, so one filter does not reach them all. Look at the map to see which figures are built from a place |

If you remove a gene or a drug at ResFinder with metadata (T1), the number of categories and `predicted_mdr` are worked out again from the hits that are left (they are made one table later). A sample stays in n as long as its sample line stays. At the one-row-per-sample table (T2) they are already worked out: a filter there removes whole samples.

A filter at **Antimicrobial resistance gene hits with the gene count of their sample, most genes first (ResFinder genes and their kind, T2)** changes only what is built from that table: the AMR Heatmap. The same holds for **Disinfectant and stress-tolerance gene hits (DisinFinder) (T2)** and the disinfectant heatmap. The other joined tables read ResFinder (T1), not these tables, so the two multidrug figures and the two quality-check figures that use the resistance hits do not see your filter (Virulence Bar uses no resistance data). To change them too, put the filter at ResFinder (T1). A hit that a filter removes before a heatmap leaves a white cell, `no reported result`: read the steps you added together with the figure.

**Lines that the recipe adds.** Some figures show every pair, also when there is nothing in it: the two heatmaps (every sample with every gene), the two figures by sequence type (every sequence type with every gene) and the plasmid figure (every country with every plasmid). A step of the recipe adds these lines in the table of the figure (T3), from the lines that are there at that moment. So the place where you add your own step that removes lines changes what the figure shows:

- **At T1** your step comes before anything is counted or added: a gene or plasmid with no line left has no column, and a sample stays as long as its sample line (ResFinder, PlasmidFinder) or one of its lines is left. In a heatmap a sample with no other gene of that figure is under the grey column. In the two figures by sequence type and in the plasmid figure a filter at **ResFinder (T1)**, **PlasmidFinder (T1)** or **VirulenceFinder (T1)** keeps every sample in n. At **Samples, their sequence type and virulence genes (T1)** a sample whose lines are all removed is gone, also from n.
- **At T2** a gene or plasmid with no line left has no column, a sample with no line left is gone from a heatmap, and n does not change in the figures by sequence type and the plasmid figure.
- **At T3** the removed lines are not added again: a sample whose only gene you remove stays in the heatmap with white cells only, without a grey cell, n does not change, and an empty place can stay in the figure.

Phenotype Genome Length Fragmentation cannot be filtered by country, source or year: it is built only from the two Summary tables (Summary and Summary quality), with no metadata joined. The two heatmaps can be filtered by country, source and year at **ResFinder genes and their kind (T1)**.

### What each figure shows and does not show

A figure's caption and remarks stand with the figure in the app, under it in the report and in the notes file beside an exported picture; a picture copied alone does not hold them. Some pictures also hold one short line: "One block per gene." (Virulence Bar), "Genes for 3+ antimicrobial categories; no susceptibility test" (Predicted MDR, both), "Selected genes only. Number in a tile: samples" (Virulence genes by sequence type), "Number in a tile: samples" (ResFinder genes by sequence type) and "Inflated on purpose (issue 68): ResFinder hits x virulence genes" (QA Fanout Rows Per Sample).

| Figure | Shows | Does not show |
|---|---|---|
| QC Reads Horizontal Barplot | the number of reads of each sample; the colour is the proportion of the main taxon | whether a sample is good enough: the recipe sets no limit |
| Assembly Quality Dotplot (drawn as boxplots), Miaou (drawn as violins) | how the three measures of the assembly spread over the samples (all samples, or by source) | which sample is the outlier |
| Predicted MDR by Country, by Source | the number of **samples** with and without predicted multidrug resistance (from genes), of all samples of the list of samples (see "Which samples are counted"), and the share with its interval | resistance measured in the laboratory. Genes predict resistance, they do not prove it. With few samples the interval is wide: do not rank the groups |
| Plasmid Prevalence by Country | for each country, the percentage of all its samples with each plasmid type (also the samples with no reported plasmid, shown as their own category); the legend holds n. No bar: no reported result | a total: a sample can have several types, so the bars of a country need not add up to 100 %. With few samples one sample is a large step: with 4 samples, one sample is 25 % (France in the demo data) |
| AMR Heatmap | which antimicrobial resistance gene is reported in which sample: one tile for each sample and gene, coloured by the predicted drug of the hit (each of the 14 antimicrobials of the drug table shipped with the recipe has its own colour when it is written in small letters, as the ResFinder file writes it; any other value, such as another drug, one you add to that table or several drugs in one cell, is navy blue, and two such values look the same); a white cell is `no reported result`; a reported gene with no predicted phenotype in the file says `gene reported, no phenotype given`; a sample with no reported antimicrobial resistance gene has a grey tile under `no AMR gene reported`; a sample that has such a gene has an empty place in that column, without a frame: an empty place there says nothing about the sample | the disinfectant genes (own figure), the weak hits that were removed, point mutations |
| Disinfectant genes heatmap | which disinfectant or stress-tolerance gene (DisinFinder) is reported in which sample; a white cell is `no reported result`; a sample with none reported has a grey tile under `no disinfectant gene reported`; a sample that has such a gene has an empty place in that column, without a frame | that the sample tolerates a disinfectant: a gene reported does not prove it |
| Virulence Bar | the genes of the list of 11 in each sample, one coloured block per gene | the other virulence genes. A sample with no reported gene of the 11 has a place on the axis and no block, also a sample without a VirulenceFinder result. not every reader can tell 11 colours apart |
| Virulence genes by sequence type | for each sequence type (rows) and each of the 11 virulence genes (columns), the share of the samples of that type with the gene reported (colour), and how many samples (number in the tile). The row name holds n, the number of samples of the type. It answers: does a sequence type always, or very often, carry the same virulence genes? | a gene reported in no sample of a type has **no tile**. A column `None of the 11 preselected genes reported`, when there is one, is not a gene: the sample has no reported result for a listed gene. In the demo data many types have only 1 or 2 samples: 100% of 1 sample says little, read the n. The resistance status of the samples is not in this figure. Samples without a known type are in the row `Non Determined`, drawn apart under the sequence types |
| ResFinder genes by sequence type | for each sequence type (rows) and gene (columns), one panel per antimicrobial category, the share of the samples of the type with the gene reported (colour) and how many samples (number) | resistance measured in the laboratory. A sample with no reported antimicrobial resistance gene is in the column `No AMR gene reported`, which is not a gene. Samples without a known type are in the row `Non Determined`, drawn apart under the sequence types. Disinfectant genes are not in this figure. Read the n |
| MLST Bar, Year Distribution | the number of samples of each sequence type, and of each year, by country | the samples outside 2023 to 2025 |
| Phenotype Genome Length Fragmentation | the resistance count of each sample against the length and the fragmentation of its genome, with a straight line | a cause. A sample with only `unknown` values has the count 0, like a susceptible one. The count uses no identity or overlap limit, unlike the ResFinder tables |

### What was tried, and more uses to avoid

On the demo data (42 samples) the uses under "Do" and "Do not do" were run in Audit mode and the figures compared with numbers worked out from the raw result files. The app lets you remove lines; it cannot know why you remove them, so it cannot stop the uses under "Do not do".

- **A sample removed at one table only.** Removed only at ResFinder (T1), it still counts in n and reads `no AMR gene reported`.

- **The box.** It starts ticked for "not equal" and "none of", and unticked for every other condition. Besides the plasmid example above: `predicted_phenotype` equals `doxycycline` at ResFinder with metadata (T1) shows n 4 for Germany and 5 for Norway and no France; true n is 10, 28 and 4. "identity greater or equal 95" at the joined tables leaves 24 of 42 samples in the multidrug figure and 37 in the plasmid figure. A heatmap built from the table loses their rows, also at ResFinder (T1).
- **`status`.** A sample line says `sample line` there; this is a value, so the box does not keep the line. `status` equals `Detected` at ResFinder with metadata (T1) shows n 7 for Germany, 18 for Norway and 1 for France; true n is 10, 28 and 4.
- **The first hit.** The columns are `gene`, `predicted_phenotype`, `cge_predicted_phenotype`, `amr_category`, `drug_kind`, `category_note`, `countable`, `counted_category`, `identity`, `overlap`, `accession` and `status`. Gene "not equal" `sul1` at that table gives Norway 2 of 26 predicted multidrug-resistant (n is 28) and Germany 2 of 10 (without `sul1` it is 1 of 10).

Also avoid. These are reasoned from the steps of the recipe; no run of them is kept with this guide.

| Do not | What goes wrong | Do this |
|---|---|---|
| Choose rows by the answer (`predicted_mdr`, `categories_per_sample`, `status`) and read the shares | only the rows with that answer are left, so a share is no longer a share of the samples (with `predicted_mdr` = Yes it reads 100 % Yes, with No 0 %) | do not read a share after such a condition |
| Remove small counts in a table of counts (`n_samples`, `samples_with_gene`) and read the empty places as "no reported result" | the empty places are the counts you removed | read the counts in the figure as they are |
| Remove a single hit because the sample is bad | the sample then counts as not having the gene | remove the whole sample |
| Use an audit condition as a new limit for all samples | the limit written with the figure (90 and 80) is then not the one used | change the limit in the recipe |
| Read an empty place in a heatmap after a removal at T3 as a gene that is absent | the place is empty because of your step | remove the hit at ResFinder (T1) |
| Compare the QA figures with their expected numbers after a step | the numbers are for the example data without a step | look at them before your first step |
