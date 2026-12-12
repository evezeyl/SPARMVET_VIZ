# Checklist: .claude/design/reproducible_export_design.md (read in full; HISTORICAL discussion 2026-11-09, the ADR-097 working history)

**Complete: yes.** The page is a dated record; it is not changed.

| Element of the source | Where it went |
|---|---|
| Section 1a: provenance fields already built (`data_source_paths`, `decision_hashes`, recipe hash, data batch hash, `git_commit`, `release_version`, `software_versions`) | section 6 (provenance set) |
| Section 1b: the Methods sentence for each audit step, "Rows were filtered where ... ; reason" | section 11 |
| Section 1c, 4A: the seed; `random_state` in the aesthetic override; seed bookkeeping; non-blocking warning for `random: random` | replaced by D-0056 (a fixed seed written in the recipe or audit recipe; `random` is refused): section 1 rule 3 and section 6 (seeds) |
| Section 1d, 4D: T3 is session-only; the translator from T3 steps to recipe actions; T2 absent; mapping; provenance marker `_t3_origin` | section 4 (the audit recipe replaces the translator and the fork; D-0324; a step is baked at its place) |
| Section 1e, 4F: Plot Style panel unmounted; the reshuffle control | not about the format: HOME document (the panel is removed, D-0665; Reshuffle is offered in Audit mode, D-0341) |
| Section 1f, 4E: Import is not a TEST_LAB tool; lives where Export lives | section 13 |
| Section 1g, 4B: export scope; Mode 2 forces global | replaced by D-0292 (no scope): section 2 |
| Section 2: the modes table (Publication vs Reproducibility: for whom, scope, T3 content, recipe copy, data); the combined single zip | section 6 (paragraph "The modes are complements"), section 2 |
| Section 3, 4C: sensitive data is a documentation matter; one non-blocking notice; user guide recommends anonymising first and keeping the key outside the app | section 4 (and D-0301) |
| Section 4B open questions: Mode 2 copies the data or references it; Mode 1 keeps a recipe reference | section 4 and D-1267, D-1268 (the data is carried, decided D-0013; the original recipe always, one audit recipe file in `final_audited/`) |
| Section 4E: verification part of import; legs; per leg result | section 13 |
| Section 4G: session labels | not about export: sessions document |
| Section 5: issue structure #44 to #50 | not about the format: records |
| Section 6a: option A (per-plot tier 3) vs B (fork); how the fork is keyed; per-plot order | replaced: no fork (D-0324); steps are baked at their place: section 4 |
| Section 6b: Import is file-based only; writes a new recipe file and session; verification never blocks; the engine leg branches (container: image, tag, digest; source: `git_commit` + `uv.lock` + Python version); release pinning premature | section 13, section 6 (engine leg) |
| Section 6c: seed bookkeeping must not write state inside a render (R1) | not about export: HOME / reactive rules (`ui_implementation_contract.md` section 14) |
| Section 6d: the fourth leg, the audit steps hash; also at session reopen; hashing does not freeze the steps (a snapshot, recomputed at each save or export) | section 6 (run-file table, engine leg paragraph); the Restore check: sessions document |
| Section 6e: Import is distinct from the session zip | section 13 and the sessions document |
| Section 6f: RO-Crate vocabulary; `uv.lock` snapshot and container later; three checked as not applicable | section 6 (engine leg paragraph; the "not applicable" checks are findings, not rules: dropped) |
