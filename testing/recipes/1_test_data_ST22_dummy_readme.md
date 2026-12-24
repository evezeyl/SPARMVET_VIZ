Written for recipe version: 1.14

This guide describes the recipe as its author wrote it. It does not describe the steps you add in Audit mode. You choose those steps, and you are responsible for them.

## 1. The question this recipe answers

The recipe takes the results of a genome analysis of *E. coli* samples, one set of result files for all samples, and answers four questions:

- Is the sequencing and the assembly of each sample good enough to use?
- Which samples carry genes that predict resistance, and how many samples are multi-resistant, by country and by source?
- Which plasmid types and which selected virulence genes are found, and in how many samples?
- Which sequence types are there, and in which years?

It is a demonstration recipe: its data are made up to show what the app can do, and what its figures show are not findings. The group "QA Canaries" holds test figures for the people who build the app. Do not use them for science.

## 2. The data it expects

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
| AMR drug categories | a list: the antimicrobial category of each drug. It is an example list; for real use, bring your own in the same format |

A sample that is missing in one of the result files is not lost: the app adds a line for it, and the column `<table>_not_in_original_data` is true on that line.

**What `no hit` means (ResFinder and PlasmidFinder).** The status `no hit` is shown for two different cases, and the figures show both in the same way:

- **(a) The sample has no line in the file.** The recipe reads this as "the tool ran and found nothing" (for PlasmidFinder: "no plasmid hit"). The app cannot check that the tool really ran on this sample: confirm it with the person who ran the tool.
- **(b) The sample has hits, but none is above 90 identity and above 80 overlap.** Its hits are removed and it keeps one line with the status `no hit`.

The column `ResFinder_not_in_original_data` (`PlasmidFinder_not_in_original_data` for plasmids), at ResFinder (T1) and PlasmidFinder (T1), tells them apart: true for (a), false for (b).

## 3. The steps and places, and what happens there

A **place** is a table of the map "Path of the data" where you can look at the data and, in Audit mode, add a filter. T1 is a cleaned or joined table, T2 is shared by some figures, T3 belongs to one figure or a few. A filter changes the place where you put it and everything built from it, and nothing before it.

### Resistance genes

1. **ResFinder (T1).** Weak hits are removed: a hit stays when its identity is above 90 **and** its overlap is above 80. A line whose identity or overlap is empty, or is `NaN` ("not a number"), does not pass either, so it is never the best hit. ResFinder and PlasmidFinder never write `NaN`, and a sample without a hit has no line in their files. A processing step may add the samples that have no result, with empty or `NaN` fields: such a sample is `no hit`, as when the app adds the line. A line that names a gene or plasmid but has no identity or overlap is not expected: it does not count as a hit; look at it. The shipped example data has no `NaN`. *Reason for 90 and 80: no justification given* (the recipe says only that Eve chose them on 2026-11-29).
2. The best hit of each gene in each sample is kept: the highest identity, then the highest overlap, then the lowest accession (compared as text), then the first row of the file. A hit without an accession (empty, only spaces, or `-`) is not expected; it loses a tie against a hit that has one. Such an accession is shown as empty in ResFinder (T1) and the tables built from it; the Source table and your file keep what was written. A sample with no hit left (case (b) above) keeps one line with the status `no hit`. On that line the gene, the identity and the overlap are empty. A sample that is absent from the file (case (a)) also has the status `no hit`, and its marker column is true.
3. **ResFinder with metadata (T1).** Each hit gets the source, year and country of its sample, and the antimicrobial category of its drug. A predicted phenotype `unknown[...]` is not a drug and is never counted.
4. `categories_per_sample` is the number of different categories counted in the sample, and `multiresistant` is Yes from **3 categories** (Magiorakos et al. 2012, doi 10.1111/j.1469-0691.2011.03570.x). The whole rule is in "When is a sample multi-resistant?" below.
5. **Samples, one row per sample, with the multi-resistance flag (gene columns show the first hit only) (T2).** One row for each sample. Do not filter on a gene here: only the first hit of each sample is left.
6. **Samples per country and multi-resistance status, with 95% interval (T3)** and **Samples per source and multi-resistance status, with 95% interval (T3)**. The samples are counted, and each share gets a 95% interval (Wilson method; Wilson 1927, z = 1.96). *Reason for this interval: no justification given.* A sample with no country, or no source, is shown as its own group, `no country` or `no source`. There is no `sample_id` any more, so a sample cannot be removed here.

### When is a sample multi-resistant?

1. **A sample is multi-resistant when its genes predict resistance in 3 or more antimicrobial categories.** A category counts once, however many genes or drugs of it the sample has. Only hits that passed the limits of ResFinder (T1) count.
2. **Which gene gives which category.** ResFinder gives each hit a predicted drug (the column `Predicted Phenotype`). The category of the drug is in the table **AMR drug categories** of the recipe (file `config/references/amr_phenotypes/test_amr_categories_phenotype.tsv`). A predicted phenotype `unknown[...]` is not a drug and counts for nothing. A drug that is not in the table counts for nothing, and the line says so (`category_note`). In the demo data:

| Genes | Predicted drug | Category counted |
|---|---|---|
| `aac(3)-VIa` | gentamicin | Aminoglycosides |
| `aadA5` | spectinomycin | Aminoglycosides |
| `ant(3'')-Ia`, `aph(3'')-Ib`, `aph(6)-Id` | streptomycin | Aminoglycosides |
| `blaTEM-1B`, `blaTEM-1C` | amoxicillin | Beta-lactams (Penicillins & 1st Gen Cephalosporins) |
| `tet(A)` | doxycycline | Tetracyclines |
| `sul1`, `sul2` | sulfamethoxazole | Folate pathway inhibitors, only with rule 3 |
| `dfrA17` | trimethoprim | Folate pathway inhibitors, only with rule 3 |
| `qacE`, `sitABCD` | `unknown[...]` | none |

3. **Sulfonamides and trimethoprim are one category, `Folate pathway inhibitors`, and it counts only when the sample has genes against both.** A sulfonamide gene alone, or a trimethoprim gene alone, counts for no category. The two genes can be on different lines. No gene of the demo data predicts both drugs; if your table of categories gives one drug the category `Folate pathway inhibitors` (the combination), a hit of that drug counts as both. In the table ResFinder with metadata (T1) you can see this step by step: `sulfonamide_in_sample`, `trimethoprim_in_sample`, `counted_category`, then `categories_per_sample`.
4. **The standard** is Magiorakos et al. 2012 (doi 10.1111/j.1469-0691.2011.03570.x): multidrug-resistant means not susceptible to at least one agent in three or more categories.
5. **What is adapted.** The standard is made for resistance **measured** in the laboratory, on isolates tested against all or nearly all drugs of each category. Here resistance is **predicted from genes**: genes predict resistance, they do not prove it. Streptomycin and spectinomycin are counted (as aminoglycosides) although the standard does not list them. The table of categories also keeps penicillins and first-generation cephalosporins in one category, where the standard has two; in the demo data this changes no count.
6. **A worked example.** Sample `60582851` has `aadA5` (spectinomycin), `dfrA17` (trimethoprim), `sul1` (sulfamethoxazole), `tet(A)` (doxycycline) and `qacE` (`unknown`). Counted: Aminoglycosides, Folate pathway inhibitors (it has both `sul1` and `dfrA17`), Tetracyclines. `qacE` counts for nothing. That is 3 categories: **multi-resistant**. Sample `76742796` has `blaTEM-1B`, `aph(3'')-Ib`, `aph(6)-Id` and `sul2`. Counted: Beta-lactams and Aminoglycosides; `sul2` counts for nothing, because there is no trimethoprim gene. That is 2 categories: **not** multi-resistant.

The heatmap of resistance genes takes another way: ResFinder (T1), then **Resistance gene hits with the gene count of their sample, most genes first (T2)**, then **Gene hits, an empty gene shown as "no hit" (for the heatmap) (T3)**. It does not pass through the table with the metadata, so it has no country, no source and no year to filter on.

### Plasmids

**PlasmidFinder (T1)** has the same two limits, identity above 90 and overlap above 80 (*no justification given*), and keeps the best hit of each plasmid type in each sample (highest identity, then highest overlap, then lowest accession compared as text, then the first row of the file). **PlasmidFinder with metadata (T1)** adds source, year and country. **Samples with each plasmid type, one row per country and plasmid type (T2)** counts the samples; there is no `sample_id` any more. A sample with no plasmid hit is shown as its own bar, `no plasmid hit`, and a sample with no country as its own panel, `no country`.

### Virulence genes

**VirulenceFinder (T1)** splits each entry into the gene and the protein. **ST22 Anchor (T1)** joins the quality of the reads, the metadata, the resistance hits, the sequence type and the virulence genes, and keeps **only the genes of the list of 11**. *Reason for this list: no justification given.* A sample with none of these genes stays in this table, with an empty gene name and a count of 0. One sample has many rows here: one for each pair of a virulence gene and a resistance gene. **Gene hits per sample, most virulence genes first (T2)** adds the number of different virulence genes. **Virulence genes per sample, one row per sample and listed gene (T3)** counts each gene once and draws one block per gene. A sample without a VirulenceFinder result is counted as a sample with none of the listed genes.

**Samples, their sequence type and virulence genes (T1)** is a table of its own for the figure of the same name. It starts from the MLST table (one line for each sample), so **every sample stays**, also a sample with none of the 11 genes. A gene that is not on the list of 11 is an empty row. **Share of the samples of each sequence type that carry each virulence gene (T2)** counts, for each sequence type, the **different samples** (never the rows) that carry each gene, against **all** the samples of that sequence type, and gives the share in per cent. A sample with none of the 11 genes, also a sample with no VirulenceFinder result, is counted under the name `None of the 11 preselected genes`, so it is not lost. That name is not a gene, and the figure draws its column to the right of the genes. A sample whose sequence type is unknown is counted under `Non Determined` (see MLST).

### Resistance genes by sequence type

**Samples, their sequence type and ResFinder genes (T1)** starts from the MLST table, so every sample stays, also one with no hit. It has one row for each sample, gene and antimicrobial category. The category is that of the predicted drug. For a gene whose predicted phenotype is `unknown[...]` it is taken from the drugs of the second phenotype column of ResFinder; only this figure does that, the count of multi-resistance does not change. **Share of the samples of each sequence type that carry each ResFinder gene, per category (T2)** counts the different samples that carry each gene against all the samples of the type. A gene whose drugs belong to two categories is shown in both panels; the demo data hold no such gene.

### Sequence types and years

**MLST (T1)** writes `Non Determined` for a sequence type that is unknown or empty. **MLST with metadata (T1)** adds source, year and country. **Samples of 2023 to 2025 with their era (Early / Recent) (T2)** removes every sample outside the years **2023 to 2025** and every sample without a year. *Reason for these years: no justification given.* It also adds `era`: Early before 2024, Recent from 2024 (*no justification given*; no figure uses it).

### Quality

**QC Reads Anchor (T1)** puts the quality of the reads, the quality of the assembly, the main taxon and the metadata on one row per sample. **Quast with metadata (T1)** holds three measures of the assembly (`n50`, `total_length`, `largest_contig`), one row for each sample and measure. **No sample is removed for bad quality anywhere in this recipe.**

**Summary phenotype length fragmentation (T1)** counts the resistance phenotypes of each sample: `Susceptible` counts 0, a value that starts with `unknown` is not counted, every other phenotype counts 1 (*no justification given*).

### Where to put your own filter

| You want to | Put the filter at | Know that |
|---|---|---|
| keep some countries, sources or years in both multi-resistance figures | ResFinder with metadata (T1), or the one-row-per-sample table (T2) | the number of samples goes down with it, and the intervals get wider |
| the same for the plasmid figure | PlasmidFinder with metadata (T1) | after this place there is no source and no year any more |
| the same for Virulence Bar | ST22 Anchor (T1) | |
| the same for Virulence genes by sequence type | Samples, their sequence type and virulence genes (T1) | a sample you remove there is removed from its sequence type, so n and the shares change |
| the same for ResFinder genes by sequence type | Samples, their sequence type and ResFinder genes (T1) | the same: n and the shares change |
| the same for the sequence type and year figures | MLST with metadata (T1) | the years before 2023 are removed later in any case |
| use a stricter identity or overlap | ResFinder (T1) or PlasmidFinder (T1) | you can be stricter, but not milder: the weaker hits are gone. A sample whose hits you remove **disappears**; it does not become `no hit`. The samples with `no hit` have an empty identity: keep the empty values, or they disappear too |
| keep or remove samples by the quality of the reads or of the assembly | QC Reads Anchor (T1) for the read figure, Quast with metadata (T1) for the two assembly figures | no sample is removed for quality anywhere in this recipe: this is your choice, and the figures show the samples that are left |
| remove one sample everywhere | each table where the sample is | the figures start from different tables, so one filter does not reach them all. Look at the map to see which figures are built from a place |

If you filter on a gene or a drug at ResFinder with metadata (T1), the number of categories and the flag `multiresistant` do not change: they were counted before your filter. To have them counted again, filter at ResFinder (T1).

There is another effect: the flag of the other samples does not change, but a sample whose **only** rows are the ones you filter away disappears from both multi-resistance figures, so the sizes of the groups and the intervals change.

A filter at **Resistance gene hits with the gene count of their sample, most genes first (ResFinder, T2)** changes only what is built from that table: the AMR Heatmap. The joined tables read ResFinder (T1), not this table, so the two multi-resistance figures, Virulence Bar and the two quality-check figures that use the resistance hits do not see your filter. To change them too, put the filter at ResFinder (T1).

Two figures cannot be filtered by country, source or year, because their tables hold none of them: the AMR Heatmap (said above) and Phenotype Genome Length Fragmentation, which is built only from the two Summary tables (Summary and Summary quality), with no metadata joined.

## 4. What each figure shows and does not show

| Figure | Shows | Does not show |
|---|---|---|
| QC Reads Horizontal Barplot | the number of reads of each sample; the colour is the proportion of the main taxon | whether a sample is good enough: the recipe sets no limit |
| Assembly Quality Dotplot (drawn as boxplots), Miaou (drawn as violins) | how the three measures of the assembly spread over the samples (all samples, or by source) | which sample is the outlier |
| Multi-Resistance by Country, by Source | the number of **samples** with and without multi-resistance, and the share with its interval | resistance measured in the laboratory. Genes predict resistance, they do not prove it. With few samples the interval is wide: do not rank the groups |
| Plasmid Prevalence by Country | for each country, the percentage of all its samples with each plasmid type (also the samples with no plasmid hit, shown as their own category); the legend holds n | a total: a sample can have several types, so the bars of a country do not add up to 100 %. With few samples one sample is a large step: with 4 samples, one sample is 25 % |
| AMR Heatmap | which resistance gene is found in which sample: one tile for each sample and gene, coloured by the predicted phenotype (the drug) of the hit; a gene a sample does not have is a white cell, `gene not found in the sample`; a gene that was found but has no predicted phenotype in the file says `gene found, no phenotype given`; a sample with no gene at all has a grey tile under `no hit` | the weak hits that were removed |
| Virulence Bar | the genes of the list of 11 in each sample, one coloured block per gene | the other virulence genes. A sample with none of the 11 has a place on the axis and no block; a sample without a VirulenceFinder result is counted as none. 11 colours cannot all be told apart reliably by every reader |
| Virulence genes by sequence type | for each sequence type (rows) and each of the 11 virulence genes (columns), the share of the samples of that type that carry the gene (colour), and how many samples (number in the tile). The row name holds n, the number of samples of the type. It answers: does a sequence type always, or very often, carry the same virulence genes? | a gene found in no sample of a type has **no tile**. A column `None of the 11 preselected genes`, when there is one, is not a gene: no listed gene was found, or the sample has no VirulenceFinder result. Many types have only 1 or 2 samples: 100% of 1 sample says little, read the n. The resistance status of the samples is not in this figure. Samples without a known type are in the row `Non Determined` |
| ResFinder genes by sequence type | for each sequence type (rows) and gene (columns), one panel per antimicrobial category, the share of the samples of the type that carry the gene (colour) and how many samples (number) | resistance measured in the laboratory. A sample without a hit is in the column `No gene reported`, which is not a gene. Read the n |
| MLST Bar, Year Distribution | the number of samples of each sequence type, and of each year, by country | the samples outside 2023 to 2025 |
| Phenotype Genome Length Fragmentation | the resistance count of each sample against the length and the fragmentation of its genome, with a straight line | a cause. A sample with only `unknown` values has the count 0, like a susceptible one |
