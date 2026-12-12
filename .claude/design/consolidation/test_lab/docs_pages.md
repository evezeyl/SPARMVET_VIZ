# Checklist: the user book pages `docs/workflows/test_lab_sdk.qmd` (65 lines) and `docs/appendix/test_lab_rationale.qmd` (51 lines)

**Complete: yes.** Method: both pages read in full, every numbered statement. They are the user book: the design statements are copied to the design page; the how-to stays "user book, follows the design" (D-1260) and is rewritten in slice TL-D after the design is built. Nothing is edited here. `data_matching/docs_pages.md.md` dispositions the matching part. TL = `.claude/design/spaces/TEST_LAB.md`.

| Page and lines | Element | Disposition |
|---|---|---|
| `test_lab_rationale.qmd` 1-16 | the workbench analogy; no action-picker, no stacked pipeline, no state between tools; contrast with BLUEPRINT; Test Lab never authors `tier1`/`tier2` | design statement carried: TL section 2 (stateless, copies); "never authors tier1/tier2" is true of the new design (ids are corrected in copies, D-1175), false of the old scaffold (TL section 12.4); user book: follows the design |
| `test_lab_rationale.qmd` 18-24 | purpose: the blockers before a recipe can be written | where it went: TL section 1; user book |
| `test_lab_rationale.qmd` 26-28 | tool 1, AquaSynthesizer (a real TSV to a structurally identical synthetic one) | replaced: dummy data from a recipe, files or a header line (TL section 8) |
| `test_lab_rationale.qmd` 29-34 | tool 2, Bootstrapper/Scaffolder | replaced: moved to BLUEPRINT (D-1163, TL section 13) |
| `test_lab_rationale.qmd` 35-38 | tool 3, ID reconciliation of one key column between two files, reusable id-transformation YAML | replaced by D-1147, D-1175 (TL section 6) |
| `test_lab_rationale.qmd` 39-41 | tool 4, anonymiser (sequential, hash or custom; mapping alongside) | where it went: TL section 9; "not reversed by a reader who only has the anonymised file" holds for the keyed hash (D-1194) |
| `test_lab_rationale.qmd` 42-43 | tool 5, reformatter and extractor | where it went: TL section 5; the extractor retired (D-1175) |
| `test_lab_rationale.qmd` 45-48 | gated by `test_lab_enabled`, developer and qa only; nothing persists; no Gallery handoff (ADR-093) | gate replaced by D-1158, D-1185 (TL section 14); nothing persists: TL section 2; ADR-093: TL section 13 |
| `test_lab_rationale.qmd` 50-51 | the bridge between raw files and a source BLUEPRINT can build from | where it went: TL section 13 |
| `test_lab_sdk.qmd` 1-4 | the SDK (`libs/test_lab`, formerly `generator_utils`, ADR-084), headless, wired into the Test Lab screen | the origin is ADR-068 (TL section 22); the headless rule: TL section 3.3 |
| `test_lab_sdk.qmd` 6-17 | the A to B to C automation path and its diagram | replaced by TL sections 3.1 and 4.2 |
| `test_lab_sdk.qmd` 19-22 | Stage A, extraction (`XlsxExtractor`) | retired by D-1175; successor `test_lab.reading` (TL section 5) |
| `test_lab_sdk.qmd` 24-27 | Stage B, bootstrapping (`DataAnalysisRecipeBootstrapper`), the law of the basename anchor | moved to BLUEPRINT (D-1163); the basename rule belongs to the recipe-format document |
| `test_lab_sdk.qmd` 29-32 | Stage C, AquaSynthesizer, the PK anchor pool | replaced by D-1159 (the same set of ids in every file; TL section 8) |
| `test_lab_sdk.qmd` 34-44 | Stage D, ID reconciliation: match types and certainty (exact 1.0, pattern 0.95, fuzzy 0.0 to 0.99, unmatched 0.0), the boundary guard in `suggest_regex`, the overlap summary, the cleaning steps for a recipe | replaced by D-1147, D-1175, D-1187, D-1193 (TL section 6; the successor table in `data_matching.md` section 8) |
| `test_lab_sdk.qmd` 46-60 | the GUI integration (shipped): `test_lab_handlers.py` 990 lines wires the classes; `scaffold_from_uploads` | replaced: the old screen retires (TL section 12.4); the headless rule stays (TL section 3.3) |
| `test_lab_sdk.qmd` 62-65 | operational standards: basename consistency; a synthetic "Fake Dataset" to verify the pipeline | basename: recipe-format document; the synthetic check: TL section 8 |
