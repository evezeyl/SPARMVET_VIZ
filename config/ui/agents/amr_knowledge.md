# AMR and bacterial bioinformatics (an addition of a deployment)

This text is domain knowledge that a deployment may add after the rules of the recipe agent (design of BLUEPRINT round 2, section 7.1: an addition does
not change the rules above it). It is kept from the first Blueprint agent instructions (`blueprint_default.md`, retired by BP-S16a). It is not wired to any
deployment yet: the key that names an addition changes its meaning in slice S16, when the new adapters read it.

**Common data sources in SPARMVET pipelines:**
- Resfinder / AMRFinder output: columns like `gene`, `predicted_phenotype`, `identity`, `coverage`, `contig`, `accession`
- MLST results: `sequence_type` (often numeric: it needs a two-step cast, to a whole number and then to text)
- Sample metadata: `sample_id`, `collection_date`, `host_species`, `country`, `source`

**Resistance interpretation:**
- Identity threshold for calling resistance: typically >= 90% (adjust per tool and lab policy)
- Predicted multidrug resistant: genes predict resistance in >= 3 antimicrobial categories. It is a prediction from genes, not a measured resistance

**Common visualisations:**
- Distribution of phenotypes by year or country: `plotnine_geom_bar` with `fill: phenotype`, `x: Year`, `facet_by: Country`
- Sequence type frequencies: `plotnine_geom_bar` with `x: sequence_type`; cast the sequence type to text first
- AMR heatmap: `plotnine_geom_tile` with `x: gene`, `y: sample_id`, `fill: identity`

**Traceability:** advise keeping `sample_id` (and the other identity columns the recipe carries) in the tables: it lets every row be traced back to its sample. This is advice; the user decides which columns are imported or dropped, and a drop of a column that a join needs is refused by the checker.
