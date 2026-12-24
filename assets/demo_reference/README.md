# Reference entries of the invented demo data

The demo data is invented (`assets/scripts/generate_demo_data.py`). The entries here are public reference
names the generator builds with. All were read on 2026-12-24. No sample, and no combination of values, is real.

## resistance_genes.tsv

A selection of allele entries of two databases of the Center for Genomic Epidemiology (CGE), DTU, both under
the Apache License 2.0 (copy: `LICENSE` of this repository).

| Database | Version | Commit | Files read |
|---|---|---|---|
| https://bitbucket.org/genomicepidemiology/resfinder_db | 2.7.0 | `eb6c21ae` (2026-11-11) | `phenotypes.txt`, the `.fsa` files (lengths only) |
| https://bitbucket.org/genomicepidemiology/disinfinder_db | 2.0.1 | `09fc831a` (2023-05-31) | `phenotypes.txt`, `disinfectants.fsa` (lengths only) |

Both README files say: "Licensed under the Apache License, Version 2.0".

Changes made to the entries: a selection; only class, phenotype and notes kept; repeated spaces in a phenotype
text reduced to one; the template length counted from the sequence file (no sequence is copied). The generator
writes one drug of the phenotype list, in lower case, into the column "Predicted Phenotype".

Cite: Bortolaia et al. 2020, https://doi.org/10.1093/jac/dkaa345 ; Zankari et al. 2012,
https://doi.org/10.1093/jac/dks261 .

## sequence_types.tsv

Profiles of PubMLST scheme 1 (`pubmlst_escherichia_seqdef`, "MLST (Achtman)"), read without login, all entered
on 2020-09-02. PubMLST synchronises the alleles and scheme definitions of this organism from EnteroBase.

PubMLST terms (https://pubmlst.org/terms-conditions): "All data submitted on or before 31 December 2024 may
continue to be downloaded, used, and redistributed without restriction, subject only to proper scientific
citation and acknowledgement."

This publication made use of the PubMLST website (https://pubmlst.org/) sited at the University of Oxford. The
development of that website was funded by the Wellcome Trust. Cite: Jolley et al. 2018, Wellcome Open Res,
https://doi.org/10.12688/wellcomeopenres.14826.1 .

## plasmid_replicons.tsv (written by hand)

Nothing is copied from the PlasmidFinder database: no licence for it was found. The names are those the shipped
demo file held. Each accession number was looked up in GenBank (NCBI nuccore, read on 2026-12-24); the columns
`source_link` and `record_says` give the record and what in it connects the number to the name. A number means
"a public record that carries this name", not "the reference sequence of the replicon". The weaker links are
said as such in `record_says` (Col(MG828), IncFIB(pLF82-PhagePlasmid), IncFIC(FII), IncFII(pHN7A8),
IncI1-I(Alpha)). Two names of the earlier demo file, IncFII(29) and IncFII(pEH01), are left out: no record
was found for them. The lengths are invented numbers. NCBI places no restriction of its own
on accession numbers (https://www.ncbi.nlm.nih.gov/home/about/policies/).

## serotypes.tsv (written by hand)

One O:H serotype per sequence type, so that samples of one type carry one serotype in the demo (459). Where
`status` is `published`, one article (`doi`, `pmid`) reports that combination; `sentence` quotes the words, or
gives the table row. One report does not say that it is the usual serotype of the type, and several rest on a
single isolate. Where `status` is `invented` (sequence type 22 and the unknown type `-`), no publication was
found or the type is unknown: the serotype is made up. Nothing is taken from EnteroBase.

## virulence_genes.tsv (written by hand)

Nothing is copied from the VirulenceFinder database: no licence for it was found. The gene names are those the
shipped demo file held; `our_text` is our own short description, one per gene, and is not the database text.
The recipe matches on the gene name only. `on_recipe_list` marks the 11 genes of the recipe's own list.

## Checking

`assets/scripts/pin_demo_reference.py` compares the first two tables with a fresh download (online).
