# TEST_LAB round 2: scientist and data scientist

Runs: `tmpAI/panel/testlab_study/scratch/round2/sci/` (`d1.py`, `d2.py`, `aq_*`, `demo_default/`), 2026-12-10. Labels: verified (run or read), reasoned.

## 5. Flagged first

- **V1. The "resampling" comes from the AquaSynthesizer CLI** (verified, two runs). A key that is not listed is redrawn with replacement (`001,002,003` became `2,3,2`, `aqua_synthesizer.py:345`). The listed keys get random ids, so the files share 0 ids. There is no seed. The flags `--mismatches`, `--duplicates` and `--metadata_file` are parsed but never used (`:376-381`), so the planted errors are silently absent.
- **V2. `generate_demo_data.py`**: by default the files do not hold the same set (shares 0.55 and 0.8), and the planted messy values are on (5%). Result: blank `Gene`, the same gene twice for 3 samples; the seed is not saved. (Verified.)
- **V3. D-0951 is unbuilt in HOME**: there is no case-only id warning (`id_completion.py`, `id_log.py`; grep). The set check should be ONE `libs/utils` function, with the same words in both spaces.
- **V4. Invisible differences**: `strip` keeps the zero-width space `U+200B`. NFC and NFD forms print the same but are unequal. (Verified.)
- Still live from round 1: global id step, fuzzy 0.7, `001` as Int64, /tmp paths.

## 1. Function set

| Function | Problem (HOME req.) | Verdict | Change |
|---|---|---|---|
| Reformatter | R1-R3, G4, G7 | modify | D-0707 report with counts and lines; the user names the encoding |
| Excel extractor | R1 | retire | duplicates `convert_xlsx` |
| ID reconciliation, transformation YAML | R9-R10, G1, G2, G11 | modify into a set check | section 2; no global step, no threshold accept |
| Field homogeneity (new) | G3, G5, R13 | add | absorbs `declare_missing_values.py` |
| File-vs-recipe check (new) | R4-R6, G6 | add | reuses `data_import_check` |
| Scaffold, Bootstrapper, two script scaffolders | R7, R11-R16, G9 | move to BLUEPRINT | one scaffolder (D-1135) |
| AquaSynthesizer library, scenarios | G8 | modify | id pool, answer key, seed |
| AquaSynthesizer CLI | - | retire | V1 |
| Anonymiser | D-0632 | modify | codes by sorted id, salted hash, one batch mapping, refuse a missing id |
| id_patterns, shell | - | keep | suggestions only |
| generate_demo_data | demo | keep, fix | V2 |
| check_recipe_ids | G10, D-0923 | call from TEST_LAB | - |
| gallery, import fixtures, debug_bootstrap, move_data_paths | dev | outside TEST_LAB | - |
| D-0946 script, make_* | missing | replaced by the set check | - |

## 2. Id checks on a set of files: information only

Ids are read raw and as HOME reads them (the recipe's `strip`); each line names its reading:
- "3 files, 27 distinct ids. metadata 27 (30 rows; lines 4, 12, 20 have no id); MLST 15; ResFinder 22; in all three: 12. Missing from MLST: [...]." Both directions; ids and rows are counted apart.
- "Written differently (same after spaces, capitals or invisible characters are removed; NOT merged): `S002␠` (MLST line 3) / `S002`." Invisible characters are shown as `<NBSP>` and `<U+200B>`.
- "Possibly the same sample, check by hand: `S3`/`S003`, `S-005`/`S005`; `1.0E+03` looks like an Excel number." Never paired.
- "Repeated in one file: `S010` (MLST lines 11-12)." This is refused in the metadata (R8) and normal in ResFinder.

Fields: the report gives variant groups with counts, the missing-like words, and number fields that hold text (`2023.0`, `1,5`, `>32`). Synonyms (`NO`/`Norge`) are not detectable: distinct values are listed with counts.

Next step: the user fixes the source, or writes a per-id map (`file, old, new, reason`). If Eve allows writing, the map is applied to COPIES only. Sidecar: input sha256, map, counts before and after, version; the check reruns and the copies may differ only by the map.

## 3. Dummy data

One id pool, with every file holding every id (Q1). The seed is always shown and saved. Errors are off by default. Each run writes an answer key (file, line, cell, kind), so a recipe test is scored against known errors. Values: ST as a label, MIC on dilutions. The errors are realistic: case or space variants, `001`→`1`, a sample absent from one file, a repeated metadata id, `2023.0`, a decimal comma, a short row, Latin-1. Kept: generate_demo_data and the AquaSynthesizer library.

## 4. Order

0. Bugs [sonnet/medium]: retire the CLI, the global step and the fuzzy default; put the seed in the UI.
1. Shared set check [opus/high].
2. Fields [sonnet/medium].
3. D-0707 [sonnet/medium].
4. Dummy data [sonnet/medium].
5. Anonymiser [sonnet/medium].

Slices 0 and 2-5 do not touch BLUEPRINT's files, so they can run beside §12 (reasoned). Slice 1 touches `libs/utils`.

## 6. Questions for Eve

1. Same set: must every file hold every id, or may a file hold a subset of one pool (D-0205, D-0167)? Rec: all, with subsets as a named option.
2. May TEST_LAB write corrected copies from a per-id map? Rec: yes, copies plus a sidecar.
3. Should HOME's D-0951 warning share the set check? Rec: yes.
4. Retire the AquaSynthesizer CLI and the Excel extractor? Rec: yes.
5. Encoding: named by the user or detected? Rec: named by the user; a detected value is only a proposal.
