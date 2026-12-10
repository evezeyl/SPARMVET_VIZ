# Review of the TEST_LAB panel (Sonnet, independent check, D-1132)

**Verdict: sound with changes.** The defects are real; the recommendation (fix data tools, one scaffold core, scaffold later in BLUEPRINT) is right in direction but its "C now" step is not covered by Eve's requests as recorded, and the hand-over base is not settled.

## 1. Defects (reran scratch/sci t1_recon, t4, t2, t3 and architect run_scaffold; copies under scratch/review/)
- Global id step breaks matches (EC_01 -> EC-01, no longer in target; "010" -> "0", "123" -> "3"): CONFIRMED. The ref `010` is listed as a *fuzzy* match yet the written step is the prefix removal.
- Fuzzy pairs at 0.7 (`Ecoli_2023_001`->`_010` 0.93, `S10`->`S100` 0.86) in `fuzzy_recode_map`: CONFIRMED. "Scaffold never applies it": read, not rerun (PARTLY).
- Anonymiser: `S1` and `S1 ` become two codes; codes depend on row order (S1/S2 swapped): CONFIRMED. Unsalted 8-hex hash: read only.
- Scaffold E03 on `001` (build, both tables) and T09 in `run`: CONFIRMED. The script refuses the same data (E03, "Nothing was written"): CONFIRMED.
- Crash on a late text value (`NA` at row 116, `>32` at row 151): CONFIRMED.
- /tmp paths in `<id>.data.yaml`: CONFIRMED (architect run; with project-local input the path is project-relative, so the defect is upload-specific).
- Inner join for non-metadata tables (scaffolder.py:192) and default key `sample_id` (:39): CONFIRMED by reading. "Silently drops rows" is reasoned, not run.
- CSV read as one column `sample_id_st` (type Categorical, name `sample_id,st`): CONFIRMED.
- Reformatter: empty line becomes a null row, NBSP kept: CONFIRMED.
- "Seed not in the UI", "ST drawn uniform": not rerun (reading only).

## 2. Decisions
- D-1133 ("TEST_LAB comes after BLUEPRINT") is EVE, DECIDED, confirms D-0847/D-0885. D-0896 (BLUEPRINT and LAB deferred) is EVE, DECIDED. D-0637 "Test Lab is left alone" is EVE DECIDED, not superseded (D-0773 replaces only its "NOT decided" part). D-0225 (id is String) and D-0707 (LAB cleaning with counts) and D-0923 (id check "later from TEST_LAB") are EVE DECIDED. D-1136 and D-1137 are EVE DECIDED. Citations are right.
- The architect is right: building T1-T6 now goes against D-1133/D-0896. Eve's 2026-12-10 request covers the *study* ("start in parallel the study"), not building. But D-0707, D-0225 and D-0923 are decided and unbuilt, so fixing wrong *output* (E03 on ids, crash) is arguably bug-fixing of existing code, not new scope. That is Eve's call. The ledger has no D-line for the parallel-study request itself.

## 3. Architect design
- Scaffold core in `libs/utils` on `recipe_factory`: holds. utils depends on polars and pyyaml only; recipe_factory imports only `utils.recipe_check`. The checker catalogues stay in Tier 3, correct.
- Base mismatch: CONFIRMED. `read_example_data` takes `base` (default ".", doc says project root, example_data.py:90-93); the BLUEPRINT design reads relative to the session folder (design.md section 6, `base=<session folder>`). The reader supports both; the generated header comment is the only wrong part. Writing a path *relative to the file's own folder* works for BLUEPRINT but not for HOME as it reads today: HOME needs project-root paths or a changed base. Not settled by the panel.
- A package writer "shared with S15" couples TEST_LAB work to a BLUEPRINT slice that is not built; the dependency is real.

## 4. Agreement, disagreement, missed
- Agree: C then B; one scaffolder; id as String; no silent join choices; label the scaffold output as a draft.
- Differ: scientist ranks the id/fuzzy reconciliation correctness first; architect defers the data tools and does the scaffold core first; user wants the join key/kind asked and plain sentences. Order of work is the real disagreement.
- Missed by all three: (a) the TEST_LAB panel is gated by `test_lab_enabled`, true only in developer/qa, so the blast radius of F1-F8 is small, which weighs on urgency; (b) the stale rule file `rules_test_lab.md` vs code (scout) needs an owner; (c) a test that real data (not only fixtures) is used, since 198 tests pass despite all defects; (d) the scientist's per-ID step and "refuse when a shown match is lost" are not costed.

## 5. Open questions for Eve (max 7, by blocking weight)
1. May the correctness fixes (E03 id type, crash on late text, /tmp paths) be done now as bug fixes while the rest waits for BLUEPRINT (D-1133)? Recommend yes, fixes only, behind one failing-test slice.
2. Reconciliation: per-ID recode verified on the data, never one global step? Recommend per-ID, refuse when a shown match is lost.
3. Fuzzy matches: pair by pair only, no threshold default? Recommend yes.
4. Does the scaffold move into BLUEPRINT (one scaffolder, retire script and the two others)? Recommend yes, same core in utils.
5. Join key and join kind always asked, never defaulted? Recommend yes, with the rows kept/removed count shown.
6. Example-data paths in a hand-over folder: relative to the file's own folder (reader `base` = that folder)? Recommend yes; HOME reads it with that base.
7. Anonymiser (sorted-ID sequential, salted hash, mapping as separate download) and synthetic data ("tests types only" label, seed shown): now or deferred? Recommend defer, label now.
