# TEST_LAB study, round 1: scientist and data scientist viewpoint

Runs: `tmpAI/panel/testlab_study/scratch/sci/t1_recon.py`, `t2.py`, `t3.py`, `t4.py` (./.venv/bin/python, 2026-12-10). Labels: verified (run or read), reasoned.

## 3. Flagged first: silent changes of a result (all verified by run unless stated)

F1. **The ID step written is not the match shown.** Reconciliation matches per ID, but `generate_transformation` writes ONE global step (`core.py:163-174`). Run t4: ref `EC_01, EC_02, EC_03` vs target `EC_01, EC-02, EC-03`: table shows 3 matches; the step `_`->`-` turns `EC_01` into `EC-01`, which no longer joins: a sample vanishes. Ref `001,002,010,123` vs `1,2,10,123`: step `^.{2}` gives `1,2,0,3`: `010` and `123` are lost or mis-joined. The strict-xfail tests (B10, `test_suggested_steps.py:87,96`) know it; the UI does not.
F2. **Fuzzy pairs distinct isolates by default.** t1: `Ecoli_2023_001`->`Ecoli_2023_010` (0.93), `S10`->`S100` (0.86); default threshold 0.7 (`test_lab_handlers.py:274, 296`), no per-pair accept. They go into `fuzzy_recode_map` of the download (`core.py:186-189`) but the scaffold never applies it (grep: no `fuzzy` in `recipe_steps.py`, `test_lab_studio.py`): the YAML and the recipe disagree, silently.
F3. "A written reason is required" for many-to-many (`handler:224`), but the download proceeds without it (`handler:304-309`).
F4. Null IDs and duplicates dropped with no count (`handler:54`, `core.py:133-142`).
F5. Anonymiser: `S1` and `S1 ` become two anonymous samples (t2), so the split can never be seen after; sequential mapping depends on row order (t2: same IDs, two files, swapped codes); custom pattern `{original}` leaks the ID (t2); a missing ID crashes with `KeyError: None`; hash unsalted, 8 hex (`anonymiser.py:40-49`): public accessions are reversible by dictionary (reasoned).
F6. Reformatter: an empty line becomes an all-null row, NBSP kept, no counts (t2); D-0707 not built (B7).
F7. Scaffold: `001` -> Int64 (verified, B2); MLST `st` -> Int64 (a label typed as a number); CSV read as TSV -> one column `sample_id,st` (B4 verified); late `>32` crashes (B3 verified); upload temp path -> absolute (`bootstrapper.py:104-111`, verified `/tmp/...`).
F8. Synthetic: no seed in the UI, two runs differ (t3); `st` drawn uniform 11..131 (non-existent STs), gene names -> `value_A/B/C`, MIC uniform integers not dilutions, censored `>32` crashes; all columns independent. It tests types, not science.

## 1. Recommendation

**B, with the data tools made correct first.** Order: (1) reconciliation writes per-ID steps verified on the data (apply the written steps to the real IDs, show before/after counts per table, refuse when a shown match is lost); fuzzy pairs only when accepted one by one; (2) D-0707 cleaning with counts; anonymiser fixes; (3) the scaffold moves to BLUEPRINT as the one scaffolder through `recipe_factory` and the checker. Every output file ships with a sidecar report (inputs and checksums, parameters, seed, counts before/after, tool version). Placement is Eve's call; correctness of F1-F2 is not optional under any option.

## 2. Table

| Option | Pro | Con | Evidence |
|---|---|---|---|
| A | Fixes F7 fast | Keeps a second scaffolder against D-1135; F1-F8 only if listed | B13, B15 (verified read) |
| B | One scaffolder checked by the checker; data tools focused, file hand-over | Changes ADR-084/rule 4 (CONFIRM, not DECIDED) | `round2/design.md:597`; O3 |
| C | Unblocks recipe makers | Defers F1, F2, F5: wrong joins stay reachable in the developer deployment | t1, t4 (verified run) |
| D | No new work | F1-F8 stay live where `test_lab_enabled: true` (`developer.yaml:16`); D-0707 and D-0923 stay unbuilt | verified read |

Tests that can fail: t4 cases as acceptance tests (sample count unchanged after steps); a seed test; anonymise twice in swapped order gives same codes.

## 4. OPEN for Eve

1. Reconciliation step: global or per-ID recode? Rec: per-ID, verified on the data.
2. Fuzzy matches: offered pair by pair, or not at all? Rec: pair by pair, never by threshold.
3. Anonymiser: sequential by sorted ID, salted hash, mapping in a separate download? Rec: yes to all three.
4. Synthetic: tell the user it tests types only, or model real columns (ST as label, MIC dilutions, censored values)? Rec: label it now, seed shown and saved.
5. Scaffold IDs: always String for the entity id and for label-like columns (ST)? Rec: entity id String (D-0225); other types shown for the user to choose.
