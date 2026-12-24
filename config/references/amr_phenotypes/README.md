# AMR Phenotypes Context

This directory contains external reference databases used to map raw genome/phenotype identifiers to broader dashboard categories.

## `test_amr_categories_phenotype.tsv`
**Context Definition:**
- **Purpose:** Maps a drug or compound to the category it belongs to (e.g. `Aminoglycosides`) and says whether it is an antimicrobial or a biocide (column `Kind`). The demo recipe `1_test_data_ST22_dummy` joins it to the ResFinder hits to keep the biocide genes out of the resistance figures and to count, per sample, how many distinct antimicrobial categories have a predicted resistance (predicted multidrug resistance, see below).
- **This is an example table.** It lists the 19 drugs and compounds and the 7 category names that the demo data needs and that were already written here. It is not a complete drug list and not a clinical reference. For real use, people provide their own lookup table in the same format (one drug per row, one category per drug), written for their organism and their definition.
- **Source / Origin:** the antimicrobial rows: CGE / ResFinder standard output guidelines (rows written 2026-03-08); the two rows added on 2026-11-29 are listed below. The biocide rows (`Kind` = biocide) come from the CGE **DisinFinder** database (disinfectant and biocide resistance genes, for example `qacE`, `sitABCD`), not from ResFinder's resistance classes.
- **Update Frequency:** As needed when new resistance phenotypes are discovered.

**Wrangling Instructions:**
`derive_categories` is removed (recipe format 1). A lookup is a `polars_join` with this table as an ingredient of the join; the worked example is the join `ResFinder_with_metadata` of `testing/recipes/1_test_data_ST22_dummy.yaml` (and its fragment `wrangling/ResFinder_Metadata_wrangling.yaml`). Use the following exact column names from the `.tsv` file (in `original_name` of the ingredient's `input_fields`):

- **Join key (the right side of the join):** `Predicted Phenotype` (a drug name). The match is made on the lower case of the name with leading and trailing spaces removed, so `Ampicillin` here matches `ampicillin` in the ResFinder file.
  - *Data Formatting Rule:* The reference dataset must be in a pure **1-to-1 mapping format**. Do not use comma-separated lists in your join keys. Each phenotype term must have its own dedicated row, and each drug has one category (a drug listed twice would multiply the hits of a sample at the join).
- **Columns to take over:** `AMR Category (Class)` (the category of the drug) and `Kind`.
- **`Kind`** is `antimicrobial` or `biocide`, written in lower case. A drug whose `Kind` is neither is told as such and is not treated as a biocide or counted.
- `Typical Resistance Genes` is information for the reader; the recipe does not read it.

## Predicted multidrug resistance: the rule of the demo recipe

A sample is predicted multidrug-resistant (from genes) when its hits predict resistance to at least one drug in **3 or more antimicrobial categories**. The rule is adapted from Magiorakos et al. 2012 (*Clin Microbiol Infect* 18:268-281, doi:10.1111/j.1469-0691.2011.03570.x), whose definition rests on measured non-susceptibility; no susceptibility test is done here. Rules of this recipe:

- Only a **detected** hit counts (status `Detected`; a sample with no hit is not predicted multidrug-resistant).
- Only a drug whose `Kind` is `antimicrobial` gives a category. A biocide drug is never counted.
- A hit whose `Predicted Phenotype` is not a drug of this table has no category (for example `unknown[qacE_1_X68232]`: ResFinder found the marker and predicts no drug). The drugs of such a hit are read from the second column (`CGE Predicted Phenotype`) to say whether its gene is an antimicrobial or a biocide gene (not to count it).
- A gene is a **biocide gene** when its drugs are biocides and none is an antimicrobial. A biocide gene is kept out of the resistance heatmap, the figure by sequence type and the number of resistance genes per sample, and has its own heatmap. A gene that is both is in both. A gene in neither class (its drugs are not in this table) stays in the resistance figures and is said to be not in the table: it is never dropped without a word.
- A hit whose drug is not in this table has no category. It is **not hidden**: the join table has the column `hits_without_category` (per sample) and the column `category_note` (per hit: `non-detection`, `biocide (not counted)`, `not in the reference table`, or empty when the hit has a category). A drug missing from the table can hide a resistance, so these numbers are shown with the figure.
- A gene predicts resistance, it does not prove it.

**Sulfonamides and trimethoprim:** the table keeps `Sulfonamides` and `Trimethoprim (Diaminopyrimidines)` as two categories of drugs; the demo recipe counts them as ONE category, `Folate pathway inhibitors`, and only for a sample with genes against both (steps of `wrangling/ResFinder_Metadata_wrangling.yaml`; the whole rule is in the guide of the recipe). **Other differences to Magiorakos:** streptomycin and spectinomycin are counted; penicillins and 1st generation cephalosporins are one category here, two in the standard. **Not comparable with EFSA figures**, which count sulfonamides and trimethoprim as two classes. With the demo data 5 of 42 samples are predicted multidrug-resistant; without streptomycin and spectinomycin it would be 1 of 42 (checked 2026-12-24).

## Rows added on 2026-11-29 (source of each)

| Drug | Category | Source |
|---|---|---|
| Kanamycin | Aminoglycosides | ResFinder database, `phenotypes.txt` (class of the aminoglycoside resistance genes lists kanamycin); CARD drug class "aminoglycoside antibiotic"; Magiorakos 2012 category "Aminoglycosides" |
| Sulfisoxazole | Sulfonamides | ResFinder database, `phenotypes.txt` (class "Sulphonamide" lists sulfisoxazole for the sul genes); CARD drug class "sulfonamide antibiotic"; Magiorakos 2012 (sulfonamides belong to "Folate pathway inhibitors", see above) |

The 17 earlier rows keep their original source: the antimicrobial drugs from the CGE / ResFinder output guidelines, the biocide compounds from the CGE DisinFinder database. The drugs of the column `Predicted Phenotype` of the demo data: trimethoprim, doxycycline, sulfamethoxazole, gentamicin, spectinomycin, amoxicillin, streptomycin; each has a row in this table (checked 2026-12-24).
