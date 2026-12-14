Replaced on 2026-12-14 by D-1292, D-1311, D-1315 and ADR-108 (live file: `.claude/design/export_specification.md`): the export holds the session and writes no audited recipe file (ADR-108, D-1292, D-1311; built ES-2 to ES-6).

Old wording (as it stood before 2026-12-14):

3. The same data and the same recipe give the same bundle content: random layers are seeded; every seed that is used is written in the recipe or the audit recipe (D-0056, ADR-090).

4. Nothing changes a result silently. A step that cannot be written, or a change of recipe or data since the view was built, stops that part with a plain note; the export never carries on in silence (section 9).

| **Publication part** | What lets a reader check the result: plots, tables, steps, report, records. |

| **Reproducibility part** | What lets a person re-run it: the recipe the figures ran on and the data files. |

| **Audit recipe** | A copy of the session's flat recipe with every audit step written as a plain step at its place, the reason in its comment, named `<id>_audit` (D-0102, D-0324, D-0977). |

## 4. Original recipe, audit recipe, reproducibility part

**Audit recipe (D-0102, D-0120, D-0324, D-0354 in part, D-0977 in part, D-1268, D-1280; this page, old rule 10; built, in a folder that D-1268 changes):**

- **One file (D-1268).** The audit recipe is ONE file: the recipe with the audit steps written in it, in the final audited part (`final_audited/`, D-0492). There is no second file with the same steps. **Built differs:** today the code writes two files with the same steps, `audit_recipe/<id>_audit.yaml` and `data_analysis_recipes_reproducibility/<id>.yaml` (task EXPORT-REPRODUCIBILITY-TWO-PARTS). D-1268 replaces in part D-0977 (the audit recipe written to its own folder `audit_recipe/`). Not decided by D-1268: the folder names, which part opens at import, and how a bundle in the old layout is read.

- With committed audit steps and an export made in Audit mode, the bundle holds `audit_recipe/<original id>_audit.yaml`: a copy of the session's flat recipe (flattened once when the session was made; the export does not flatten again, D-0977) with each step written as a plain step at the end of the tier of its place, its reason, audit id and day in its own `comment`. The `id` equals the file name; `info` says it is the audit of the original, with the date (`info.audit_of`: `original_recipe` and `original_content`, D-0328, D-0339).

- It is a recipe of format 1 like any other; the key `info.audit_of` is legal only in an audit recipe (D-0354 in part). The keys `audit_steps` and `audit_comment` no longer exist: the audit recipe has one form (D-1280, below).

- It names no data file (W5, D-0967). To run it alone a person writes `<id>_audit.data.yaml` (a copy of the original's example-data file with `recipe_id` changed). **Decided (D-1051; its demo timing is lifted, D-1293; its content may change with the audit-recipe decision of 2026-12-13):** the export writes that listing itself (paths inside the bundle when the data is carried). Not built.

- Running it alone gives the audited tables at every tier and the audited plot tables (tested: `test_audit_recipe_runs_alone`). The plot seeds of the export are written into it.

- The recipe is checked again at export before it is written; a step that fails is named and refused and this part stops with `audit_recipe/ERROR.txt` while the rest of the bundle is complete (D-0784, D-0088; this page, old rule 10; whether the re-check branch is merged: built state not checked).

- The room for the audit suffix in the name budget is in D-1126 (recipe document).

- **Tampering (D-0331):** a hand-edited audit recipe is detected at reopening by the hash of the audit recipe and refused; an instruction not to edit it by hand is written in the file and the documentation (DECIDED, not built).

- **Where the hash travels (D-0333):** an audit record with the hash of the audit recipe is written beside it in every audit bundle and in the run file; the README says in one sentence which file is the audit recipe, which the baseline, and that the record shows the recipe was not changed outside the app. Not built (current limits: no hash of the audit recipe in the run file).

**The explore-only case (D-0187, D-0188, D-0192, D-0190):** the app distinguishes the user who only explored from the user who added audit steps. Explore only: no audit recipe and no audit-steps file are made (an audit-steps file would only say "no modification"); the bundle holds the original tables, plots and records. With audit steps: both modes use the audit recipe and the data, hashed. D-0192 (2026-11-16): the recipe is in the zip for exploration only and, when the user audited, "added anyway" through the audit recipe; the recipe goes to the Reproducibility mode and is removed from the Publication mode; the audit-steps file, separate from the recipe, stays in the Publication mode. The export is always of the dataset the user actually worked with (D-0191). **D-1267 (2026-12-12) replaces in part D-0192:** the export ALWAYS contains the original recipe; when both parts are exported it is written only in the reproducibility part, not twice (it refines D-0389 and D-0490). The recipe is therefore also in a Publication-only export.

**The audit recipe reads as a sentence, not a hash (D-0328, D-0339):** the audit recipe carries, under `info.audit_of`, the original's name and a fingerprint of what the original does; the same plus the byte-exact hash is in the record beside it. The user reads a sentence: "a copy of the original as it was when the audit started; since then the original has not changed / has changed in what it does / has changed only in comments", never a hash. It is not a top-level key. Built state of the sentence: not checked.

**One form of the audit recipe (D-1280, 2026-12-12; replaces D-0332 and D-0329, in part D-0541 and D-0354):** the audit recipe has ONE form, the same in the copy HOME runs and in the exported audit recipe: the audit steps are plain steps at their place, each with the reason in `comment` and the audit id. The two-list form (`audit_steps` beside `steps`, with `audit_comment`) and its checks AU01 to AU04 go away. What the user sees does not change: the right panel still shows the recipe steps and the audit steps apart, per tier, told apart by the audit id. **Built (task AUDIT-ONE-FORM, 2026-12-12):** the checker, the audit copy (`audit_copy.py`, `recipe_tiers.py`) and the recipe spec have the one form; AU01 to AU04 are removed; the export writes the audit copy of HOME as one file (`audit_places.py` `audit_recipe_of`: each step with its audit id `audit_<8 hex>_<k>`, the same ids as HOME shows, and as its `comment` "<reason>; Note at this place: <note>; <day>" (D-1291, D-1312: the note part is left out when the place has no note, the day is the local day of "User verified" (for example 2026-12-13; the full moment stays in `audit_steps.yaml`), and is left out for a step that has none or an invalid moment; the same comment in HOME's copy; nothing reads it back into its parts); the mark "User verified" and the node records stay in `audit_steps.yaml`, and the recipe runs without that file; the comment of the tier links each audit id to its node of `audit_steps.yaml`). **PROVISIONAL (agent choices, not stated by D-1280; questions 198 to 201):** (a) which recipe counts as an audit recipe for the checker (`info.audit_of`); (b) the content of the exported `comment` (decided by D-1291: reason, note, date); (c) the reproducibility part of the export (`bake_place_steps`, written under the ORIGINAL id) carries the same steps WITHOUT audit ids, because a recipe that is not an audit recipe may hold none (ST08) and `info.audit_of` may not equal its own id (I04); this is the bridge until D-1268 (one audited file, task EXPORT-REPRODUCIBILITY-TWO-PARTS) is built; (d) an audit step written before one of the recipe's own steps (only in a hand-made file) runs in the order written and its key keeps the position. The right panel tells the recipe's own steps from the audit steps by the audit id (`audit_tiers.recipe_lines`, `file_audit_lines`).

**"N of M places user verified" (D-0670; the audit steps of this page, section 7):** for a step that carries the mark, README and report say in one plain sentence "N of M places user verified" and which places were not marked (`audit_add.verification_sentences`); a step of the old way carries no mark and no sentence. The audit recipe does NOT carry the mark (it is not a recipe matter).

**Original recipe (baseline) (D-0324, D-0389, D-0490, D-0492, D-1267):** decided to be in the export, with one line saying why ("to redo the analysis the recipe must be uploaded again"). It is always in the export (D-1267); the bundle holds it once, in the session part (D-1315). NOT built: the bundle does not hold the original recipe beside the audit recipe (current limits).

**Session part of every bundle (D-1315, D-1292; replaces the Reproducibility part of D-0013, D-0490, D-0492; old wording in the outdated file):** the bundle holds the session folder as it is, the data files included, and the results beside it (D-1292 layout). No recipe listing in the report (D-1320): the report's audit table gives what, where, why, the number of samples removed (to be checked in code), the plots by name and the date.
