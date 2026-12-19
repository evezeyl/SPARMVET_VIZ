# Architecture Decision Record: Tiered Data Lifecycle (ADR-024)

**Target Component:** libs/transformer & app/server
**Status:** Implemented (Phases 3–4+; in production)

## Context & Problem

The pipeline was suffering from severe memory and processing bottlenecks (e.g., 22-minute render times) during visualization operations. This occurred because the system was attempting to rerun the entire multi-source assembly and wrangling pipeline (Layers 1 and 2) for every single UI interaction or visualization request.

## Decision

We implemented a **Tiered Data Lifecycle** to drastically decouple the heavy relational assembly phase from the lightweight UI exploration phase.

- **Tier 1 (The Anchor)** represents the heavy, one-time generation of the fully joined dataset, strictly materialized to disk via Parquet.
- **Tier 2 (The View)** represents the transient, ultra-fast queries run against the Parquet anchor using Predicate Pushdown and Lazy evaluation. This tier can hold data transformations necessary for the visualization (eg. long format transformation for the plot, aggregation, filtering, etc.). A filter in tier 2 is allowed (D-0818, D-0022).

Tier 3 is the table a plot reads: the plot entry's own `tier3` steps on top of its tier 2 table (`DataOrchestrator.materialize_tier3`, D-0343). The user chooses which table to view; there is no "My view" (D-0179).

## Consequences

- **Memory Safety**: We no longer overflow RAM on large datasets (e.g., 200k+ rows).
- **Speed**: UI interactions and VizFactory renderings shifted from minutes to milliseconds.
- **Complexity**: Developers must now manage disk state (the stored tables named by `app.shared.build.tier1_path_for`, `tier2_path_for`, `tier3_path_for`) and ensure the "Short-Circuit Rule" correctly detects when to skip Tier 1 rebuilds.

## Execution Directives

For the exact operational rules, workflow, and mandate enforcement associated with this ADR, agents MUST refer to the authoritative rulebook:
👉 `[rules_data_engine.md](../../.claude/rules/rules_data_engine.md)`
