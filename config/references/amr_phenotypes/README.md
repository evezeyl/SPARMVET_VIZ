# AMR Phenotypes Context

This directory contains external reference databases used to map raw genome/phenotype identifiers to broader dashboard categories.

## `test_amr_categories_phenotype.tsv`
**Context Definition:**
- **Purpose:** Maps a predicted antimicrobial (a drug) to the antimicrobial category it belongs to (e.g. `Aminoglycosides`). The demo recipe `1_test_data_ST22_dummy` joins it to the ResFinder hits to count, per sample, how many distinct categories have a predicted resistance (the multi-resistance flag, see below).
- **This is an example table.** It lists the 19 drugs and the 7 category names that the demo data needs and that were already written here. It is not a complete drug list and not a clinical reference. For real use, people provide their own lookup table in the same format (one drug per row, one category per drug), written for their organism and their definition.
- **Source / Origin:** CGE / ResFinder standard output guidelines (rows written 2026-03-08); the two rows added on 2026-11-29 are listed below.
- **Update Frequency:** As needed when new resistance phenotypes are discovered.

**Wrangling Instructions:**
`derive_categories` is removed (recipe format 1). A lookup is a `polars_join` with this table as an ingredient of the join; the worked example is the join `ResFinder_with_metadata` of `testing/recipes/1_test_data_ST22_dummy.yaml` (and its fragment `wrangling/ResFinder_Metadata_wrangling.yaml`). Use the following exact column names from the `.tsv` file (in `original_name` of the ingredient's `input_fields`):

- **Join key (the right side of the join):** `Predicted Phenotype` (a drug name). The match is made on the lower case of the name with leading and trailing spaces removed, so `Ampicillin` here matches `ampicillin` in the ResFinder file.
  - *Data Formatting Rule:* The reference dataset must be in a pure **1-to-1 mapping format**. Do not use comma-separated lists in your join keys. Each phenotype term must have its own dedicated row, and each drug has one category (a drug listed twice would multiply the hits of a sample at the join).
- **Column to take over:** `AMR Category (Class)` (the category of the drug).
- `Typical Resistance Genes` is information for the reader; the recipe does not read it.

## The multi-resistance rule of the demo recipe

A sample is multi-resistant when its hits predict resistance in **at least 3 antimicrobial categories** (Magiorakos et al. 2012, *Clin Microbiol Infect* 18:268-281, doi:10.1111/j.1469-0691.2011.03570.x; the definition of multidrug-resistant, MDR: non-susceptible to at least one agent in three or more antimicrobial categories). Rules of this recipe:

- Only a **detected** hit counts (status `Detected`; a sample with no hit is not multi-resistant).
- A predicted phenotype written `unknown[...]` (for example `unknown[qacE_1_X68232]`, `unknown[sitABCD_1_AY598030]`) is a **non-detection** of an antibiotic: ResFinder found the marker but no drug is predicted. It is never counted as a drug or a category.
- Biocide and other non-antibiotic markers (qacE, sitABCD) are **not antimicrobial categories**. In the demo data they reach the recipe only as `unknown[...]` values, which are non-detections (previous point), so they are never counted. The biocide rows of this table (`Biocides / Disinfectants ...`, `Oxidative Stress Agents / Biocides`) come from the CGE table of drug names (they match the column `CGE Predicted Phenotype`, not the column `Predicted Phenotype` that the recipe reads); the recipe does not exclude a category by its name. A table for real use should hold antimicrobial categories only, or the recipe maker adds a step that leaves the biocide categories out.
- A hit whose drug is not in this table has no category. It is **not hidden**: the join table has the column `hits_without_category` (per sample) and the column `category_note` (per hit: `non-detection`, `not in the reference table`, or empty when the hit has a category). A drug missing from the table can hide a resistance, so these numbers are shown with the figure.
- Genotype predicts and does not prove resistance; a phenotypic test is the reference (Magiorakos defines the categories on susceptibility tests).

**Sulfonamides and trimethoprim (Eve, 2026-12-24):** the table keeps `Sulfonamides` and `Trimethoprim (Diaminopyrimidines)` as two categories of drugs; the demo recipe counts them as ONE category, `Folate pathway inhibitors`, and only for a sample with genes against both (steps of `wrangling/ResFinder_Metadata_wrangling.yaml`; the whole rule is in the guide of the recipe). **Other differences to Magiorakos:** streptomycin and spectinomycin are counted; penicillins and 1st generation cephalosporins are one category here, two in the standard. With the demo data 5 of 42 samples are multi-resistant (checked 2026-12-24).

## Rows added on 2026-11-29 (source of each)

| Drug | Category | Source |
|---|---|---|
| Kanamycin | Aminoglycosides | ResFinder database, `phenotypes.txt` (class of the aminoglycoside resistance genes lists kanamycin); CARD drug class "aminoglycoside antibiotic"; Magiorakos 2012 category "Aminoglycosides" |
| Sulfisoxazole | Sulfonamides | ResFinder database, `phenotypes.txt` (class "Sulphonamide" lists sulfisoxazole for the sul genes); CARD drug class "sulfonamide antibiotic"; Magiorakos 2012 (sulfonamides belong to "Folate pathway inhibitors", see above) |

The 17 earlier rows keep their original source (CGE / ResFinder output guidelines). The drugs of the column `Predicted Phenotype` of the demo data: trimethoprim, doxycycline, sulfamethoxazole, gentamicin, spectinomycin, amoxicillin, streptomycin; each has a row in this table (checked 2026-12-24).
