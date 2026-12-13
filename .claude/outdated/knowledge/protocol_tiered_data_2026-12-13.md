# Replaced on 2026-12-13 (DOC-FIXES-2026-12-12, item a): a filter in tier 2 is allowed (D-0818, D-0022, D-0535, D-0541). The live file is `.claude/knowledge/protocol_tiered_data.md`.

Old wording of section "Tier 2" (line 15):

- **Tier 2 (The View)** represents the transient, ultra-fast queries run against the Parquet anchor using Predicate Pushdown and Lazy evaluation. This tier can hold data transformations necessary for the visualization (eg. long format transformation for the plot, aggregation, etc.) but NOT filtering or selection of data (Ensure that this is specified in the documentation. Reason being that raw data actually viewed are from the data tier 1, and that tier 2 is to allow fast plotting). Implement a defensive programming approach to ensure that the data tier 2 operations follow those requirements.
