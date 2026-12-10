# Review of the TEST_LAB round 2 panel (Sonnet, 2026-12-10)

**Verdict: sound with changes.** The three answers agree on almost every function and their evidence holds. Three gaps: nobody asks who the TEST_LAB user is in the release, nobody checks D-0946 and D-0951 together, and the scientist's order skips the BLUEPRINT build plan. Reruns: `tmpAI/panel/testlab_study/scratch/round2/` (own scripts in `review/` unused; I reran theirs, plus grep).

## 1. Claims checked

| Claim | Result |
|---|---|
| CLI redraws a non-key column with replacement (`aqua_synthesizer.py:345`; run gave `2,3,2`) | CONFIRMED (code and their output) |
| CLI ignores `--mismatches`, `--duplicates`, `--metadata_file`; no seed | CONFIRMED: grep finds no `args.mismatches/duplicates/metadata_file/seed` use, only `args.missing_values` (also the library seeds globally, `:86`) |
| `generate_demo_data.py` defaults 0.55/0.8 shares, messy 0.05 | CONFIRMED (`:160-169`). PARTLY a defect: it draws from one id pool (consistent with D-0205 "random pick on the same set"); only D-1147 "same set unless error options" reads against it. Seed IS printed and the run is byte-reproducible (`:32`), so the scientist's "seed not saved" is weak. Rerun of `d1.py`: 3 sample x gene repeats, blank values present |
| D-0951 not built in HOME | CONFIRMED: no case-only warning in `id_completion.py`; grep for it finds nothing. HOME's duplicate check exists (`duplicate_ids`, `:434`) |
| Zero-width space survives strip; NFC/NFD unequal | CONFIRMED by `d2.py` (`S007​` kept; `Café1` forms unequal). NBSP is stripped (Python and Polars `strip_chars`); only `​` stays |
| Architect flag 1: id fix as tier-1 step doubles a sample | CONFIRMED (`tier1_after_completion.py`: `S009` twice, one empty row marked true). Precise scope: it fails when the fix is written in a data table whose variant was already completed; it is a consequence of D-0593 to D-0596 / completion at the read, not a reopening |
| `drop_duplicates` keeps the first row silently | CONFIRMED (`core.py:258`) |
| `minimal_recipe(plots=None)` adds a plot | CONFIRMED (`recipe_factory.py:165`) |

## 2. Decisions

- **D-1147 (EVE, DECIDED):** the frame for all three. "Same set unless error options" is a bug-fix line, so slice 0 may start. Order (1) review, (2) adjust, (3) re-ask 91-96 is respected by all three; the architect's slice list T1-T10 already runs ahead of step (1), which Eve asked first: present the function set before building.
- **D-0205, D-0167, D-0215 (EVE):** one id set across datasets, "random pick" for the demo. The demo shares are not a violation; they are the design. They conflict with D-1147 only for the dummy generator, so Q1 below is a real question, not a bug.
- **D-0946 (EVE, PROVISIONAL reading) + D-0996 (EVE):** "verify ids with the Test Lab id script, to be updated"; trimming is the recipe's `strip`. This is the decision that most supports the set check, and none of the three cites D-0996. D-0951: the app warns and never modifies. All three respect it.
- **D-0884, D-1098, D-0896, D-0942 (EVE):** TEST_LAB is not loaded at the demo or in the release (only HOME and GALLERY). Only the user answer notes it.
- **D-0707 (EVE):** cleaning with counts: the reformatter row. ADR-084 sections 5 (pairwise) and 6 (bake in): ADR text, not ledger lines; the architect's flags 1 and 2 revise them and say so: states a consequence, plus a real reconsideration of an ADR (CONFIRM).
- **Reconsiders a decision:** scientist question 2 and architect question 2 (write corrected copies) touch D-0951 "the app does not modify ids". Not a violation (TEST_LAB is not HOME), but it is the one point to ask. Retiring the CLI and Excel extractor reconsider no ledger line.

## 3. Agreement, disagreement, misses

All three: add one set check on files (ids plus fields), information only; retire the AquaSynthesizer CLI and the Excel extractor; scaffold and bootstrapper leave TEST_LAB; one id pool with a seed shown and saved; anonymiser fixes; reformatter with D-0707 counts and an encoding choice.

Disagree: (a) fix writer: scientist and architect add a per-id map writing copies, the user says information only first. (b) Demo script: architect keeps it as is, scientist keeps and fixes defaults, user keeps it as the demo set. (c) `move_data_paths.py`: architect retires. (d) Build home of the set check: architect `libs/utils.id_set_check` on HOME's functions; scientist agrees (shared with D-0951); the user does not say.

Missed: (1) who uses TEST_LAB in the release (only the user raised it; it decides whether any UI work is worth doing now). (2) D-0951 is built in HOME nowhere, so the shared check also fills a decided gap: should the first slice be HOME's warning? (3) Id fixes belong to the files (architect), but `strip` is the recipe's (D-0996); the set check must say what `strip` would cover. (4) Order against design.md section 12: only the architect aligns (T1-T4 with steps 3, 4, 6; T5-T10 with 9-11); S9 `gate.py` (step 3) is the base of the file-against-recipe check; a `libs/utils` slice runs beside S10/S7 without file overlap.

## 4. Merged function set

| Function | Decision | Agreed by | Evidence |
|---|---|---|---|
| Id/field set check (new, in utils, also feeds HOME D-0951) | ADD | sci, arch, user | D-1147, D-0951; `id_completion.py:434` |
| Id reconciliation pairwise, global step, 0.7 default | MODIFY to suggestions; retire global step | all | `core.py:163-175`, `:258` |
| Id fix writer (copies + change list) | ADD, opt-in | sci, arch; user wary | question 2 |
| Reformatter | MODIFY (encoding, D-0707 counts) | all | D-0707 |
| Excel extractor | RETIRE | all | duplicates `convert_xlsx` |
| Anonymiser | MODIFY (trim, missing id, batch) | all | user list |
| AquaSynthesizer library | MODIFY (pool, seed, answer key) | all | `:86`, `:345` |
| AquaSynthesizer CLI | RETIRE | all | confirmed above |
| `generate_demo_data.py` | KEEP (defaults per Q1) | all | `:32` |
| File-against-recipe check | ADD after S9 | sci, arch, user | `data_import_check` |
| Scaffold, bootstrapper, script scaffolders | MOVE to BLUEPRINT | all | D-1135 |
| Recipe id check | KEEP, core in utils | sci, arch | D-0923 |
| `move_data_paths`, gallery, debug scripts | outside TEST_LAB; retire done ones | arch, sci, user | scripts |

## 5. Questions for Eve (replace 91-96), most blocking first

1. Who uses TEST_LAB in the release (scientists or developers only)? Rec: scientists get the set check and the reformatter; this decides if screen work starts now.
2. Should every dummy file hold every id by default (D-1147), with subsets only by an option, or keep D-0205's random pick? Rec: all ids by default, subsets by named share.
3. Is the set check information only, or may it write corrected copies with a change list? Rec: information first; copies as a later opt-in (touches D-0951 in spirit).
4. Should HOME's D-0951 case warning use the same function as the set check? Rec: yes, one function, same words.
5. Retire the AquaSynthesizer CLI, the Excel extractor and the global id step? Rec: yes.
6. Does the scaffold move to BLUEPRINT and leave TEST_LAB (D-1135)? Rec: yes, one scaffolder.
7. Encoding named by the user, never guessed alone? Rec: named; a detected value is only a proposal.
