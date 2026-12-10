# TEST_LAB round 2: architect and developer (2026-12-10)

Runs (verified): `scratch/round2/architect/` (`set_check_proto.py`, `tier1_after_completion.py`, `cli_check.py`).

## 5. Flags first
1. **An id fix written as a tier-1 step doubles a sample** (run). HOME completes ids at the read, before tier 1 (`id_completion.py:6-7`, `orchestrator.py:518-641`). After completion, renaming `S-009` to `S009` leaves two `S009` rows, one empty. Reconsiders ADR-084 §6 and `developer_workflow.md:136-142` ("bake in"). Ids are fixed in the files.
2. D-1147 (a set of files) reconsiders ADR-084 §5 (pairwise).
3. Silent today: one global id step (`core.py:163-175`); guesses pre-accepted at 0.7 (`test_lab_handlers.py:267`); `keep="first"` (`core.py:258`); the legacy CLI ignores `--metadata_file`, `--duplicates` and `--mismatches`, has no seed and writes all-digit ids (run); global `np.random.seed` (`aqua_synthesizer.py:85-87`); `minimal_recipe(plots=None)` adds an unchosen plot (`recipe_factory.py:165`).
4. Two step languages kept by a "mirror" (`recipe_steps.py:21`): not one authoritative way.
5. CONFIRM: D-1147 "same set" vs D-0205 "random pick on the same set" (demo shares 0.55, 0.8).

## 1. Function set
| Function | Problem (req) | Verdict | Change / evidence |
|---|---|---|---|
| Id set check | ids differ, repeat, vary (R8-R10, G1, G2) | ADD | `utils.id_set_check` on HOME's `read_ids`, `build_report`, `duplicate_ids`, plus variants (`id_patterns`); run |
| Field check | `Norway`/`norway`, `2023.0` (G3, G5) | ADD | same module, counts per form |
| Id reconciliation, its YAML, `apply_recode_step`, shim | R10, G11 | MODIFY into suggestions; RETIRE the rest | flags 1, 3, 4 |
| Id fix writer | G11 | ADD, opt-in | section 2 |
| Reformatter | R1-R3, G4, G7 | MODIFY | encoding, D-0707 counts |
| XlsxExtractor | Excel | RETIRE | duplicates `convert_xlsx`, no caller |
| Scaffold, bootstrapper, two scripts | R4, R7, R11-R16, G9 | MODIFY: one core `utils.recipe_scaffold` on `recipe_factory`; RETIRE three | four type inferences, E03 |
| Pre-upload check | R4-R6, R14, G6 | ADD after S9 | `app/shared/gate.py` |
| Recipe id check | D-0923, G10 | MODIFY | core into utils |
| AquaSynthesizer class, scenarios | G8 | MODIFY | section 3 |
| AquaSynthesizer CLI, helpers | - | RETIRE | flag 3 |
| `generate_demo_data.py` | demo (D-0205) | KEEP | byte-reproducible |
| Gallery, import-test, debug scripts | development | KEEP, outside TEST_LAB | - |
| `move_data_paths.py` | done | RETIRE (CONFIRM) | - |
| `declare_missing_values.py` | R13 | KEEP | field check reuses it |
| Anonymiser | D-0632 | MODIFY | missing id named, trim, sorted, batch |
| Shell | - | MODIFY | journey order |
| `make_*_data.py` (absent) | - | records | LR04 |

## 2. Id checks on a set
The check reads each file as HOME does: the user states the id column, `strip` and the missing words, and the report repeats them. HOME's own words (run): "In mlst: 2 id(s) are not in the metadata: S-009, s010."; "`S003` on lines 4, 5 (rows differ in country, year)". New words: "Possibly the same id written differently: `S009 ` (metadata), `S-009` (mlst)"; "country: Norway 5, norway 1, `Norway ` 1"; "Nothing was changed."
A repeat in a data table is information; in the metadata HOME refuses it (said). Next the user fixes the source or accepts fixes id by id; the report (input sha256, reading, version) is saved. Accepted fixes give new files (never an overwrite) and a change list (file, line, before, after); the check then runs again with counts before and after.

## 3. Dummy data
One id pool per run. Every file holds the whole set unless a share or an error option is chosen, and the run lists it. Ids are text. A local generator with a required seed that is shown and saved. Errors are set per file and field: case, separator, trailing space, leading zero, repeated metadata id, orphan, short row, decimal comma, Latin-1.

## 4. Order
T1 failing tests [sonnet/medium]; T2 id tool (no global step, no pre-accept, both sides, repeats) [sonnet/high]; T3 synthesizer seed, CLI retired [sonnet/medium]; T4 anonymiser and reformatter crashes [sonnet/low]; then T5 scaffold core [sonnet/high]; T6 set and field check, words read by Eve [sonnet/high]; T7 D-0707 [sonnet/medium]; T8 recipe id [sonnet/low]; T9 fix writer, T10 generator pool [sonnet/high]; D: ADR-084, `rules_test_lab.md`, `engine_boundary.py:142-146`, UML [sonnet/medium].
T1-T4 use the free Sonnet seat at steps 3, 4, 6 of design.md section 12, T5-T10 steps 9-11. Only new utils modules; S1 covers TEST_LAB.

## 6. Questions (replace 91-96)
1. Ids fixed in the files, never as recipe steps? Rec: yes.
2. Report only, plus an opt-in corrected copy per accepted id? Rec: yes.
3. The same set in every file by default, shares only by choice? Rec: yes.
4. Scaffold fix delivered as one core, three retired? Rec: yes.
5. Join key and kind always asked (Q-028)? Rec: yes.
6. Demo script kept beside the library generator? Rec: yes (merging changes the golden baseline).
Not caught by tests: missed variants, word clarity, real encodings.
