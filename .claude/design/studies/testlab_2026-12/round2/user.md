# TEST_LAB round 2, viewpoint: novice user (a scientist with files from colleagues)

(Saved by the coordinator from the agent's final message; the panel-user agent has no Write tool. Source: `01_function_inventory.md`, cited INV:line. Nothing run. "cited" = from the inventory, "reasoned" = own judgement.)

## Flags first
1. **I cannot reach TEST_LAB at all.** It is mounted only in the developer and qa deployments (INV:15, INV:193; D-0884, D-1098). Every tool below is invisible to me in the release. Eve should say who the TEST_LAB user is before slices are cut. Not a reopening of the decision; the consequence is just not stated anywhere.
2. **Silent changes I would not see:**
   - the id tool pairs unrelated samples (`S011` with `S001` at 0.75) and applies one step to the whole column (INV:145, INV:196);
   - the `duplicate_ids` option rewrites every id, so the file no longer matches the other files (INV:125);
   - the reformatter turns an empty line into a row with no usable id and reports no counts (INV:166);
   - the scaffold writes inner joins, which drop samples, where HOME uses left joins (INV:84);
   - the anonymiser gives `S1` and `S1 ` two different codes (INV:167).

## The tools I would actually use, in order
| Step | Tool | Keep / modify | What it must tell me when I choose |
|---|---|---|---|
| 1 | Reformatter | modify: encoding option, counts (D-0707) | "Your file is Windows-1252 (guessed). Convert to UTF-8? 3 characters will change: é on lines 4, 9, 22." After: "2 empty lines kept as rows with no sample id (lines 40, 41). 0 lines removed." |
| 2 | Check a set of files (new, replaces the pairwise id tool on screen) | add (G1, G2, G3) | Information only; see below |
| 3 | Check a file against a recipe | add (G6), using HOME's own Data Import messages | "metadata.tsv would be refused by HOME: column `Year` holds `2023.0`, and the recipe expects a whole number (line 12)." |
| 4 | Anonymiser, several files with one mapping | modify (`anonymise_batch` on screen; trim first, or report `S1 ` vs `S1`) | "The mapping file is the key back to the real ids. Keep it apart from the data you share." |
| 5 | Test data from a recipe | modify (G8) | "Seed 42. 30 samples, the same 30 in all 3 files. Planted errors: listed in errors.tsv." |
| - | Template, meaning a recipe | move to BLUEPRINT (the scaffold does not load: INV:25) | - |

**I would never find or understand:** the Excel extractor (two mechanisms for one job, INV:22; retire it in favour of the reformatter); the bootstrapper; named scenarios; the id transformation YAML (nothing in HOME reads it, INV:24); every `assets/scripts/*` script (no screen, no shell, INV:35-47): developer tools, label them so or move them out of TEST_LAB.

## The set check (D-1147): what it reports
One report per set; it never changes my files. Sentences:
- "3 files, column `sample_id`. 27 samples in metadata.tsv, 22 in amr.tsv, 15 in mlst.tsv. 12 are in all three."
- "In amr.tsv but not in metadata.tsv: S-009, s010. They look like S009 and S010 in metadata.tsv (only the case and a dash differ). HOME will treat them as different samples and add empty lines for them."
- "Written two ways: `S009 ` has a space at the end (line 9). HOME removes that space only if your recipe says `strip: true`."
- "Repeated in metadata.tsv: S011 (lines 11, 12). HOME will refuse this file."
- "Ids that look like numbers: `001`, `3`. Keep them as text or `001` and `1` become the same sample."
- "Field `country`: Norway (14), norway (3), NO (2). These are three different values in the filters and plots."

Next step: I correct the source files myself, then run the check again. If a "fix" is offered, it writes a new file plus a change list (old value, new value, line) and shows the step before I save. Never pair ids automatically by similarity: a suggested pair is a question with Yes / No per pair, never a default.

## Dummy data
- One sample pool, a share per file that I choose, the seed shown and written into the output folder, an `errors.tsv` listing each planted error (file, line, what).
- Realistic planted errors: case or dash variants; a trailing space; `2023.0`; a decimal comma; a short row; a repeated metadata id; a Latin-1 file.
- AquaSynthesizer kept but fixed (no shared pool today, ids named after the column, INV:113). `generate_demo_data.py` kept as the demo set (one id set, INV:37). `gallery_synthetic_data.py` belongs to Gallery, not TEST_LAB.

## Order of work
1. Bug fixes, each its own slice: the global id step and the fuzzy default [sonnet/medium]; the reformatter's Latin-1 crash [sonnet/low]; the anonymiser trim and a missing id [sonnet/low]; the `duplicate_ids` rewrite [sonnet/low].
2. The set check [opus/high]; can run beside the BLUEPRINT build (shares no code with the recipe writer).
3. The file-against-recipe check [sonnet/medium].
4. Test data with a shared pool [sonnet/medium].
5. The scaffold goes into BLUEPRINT's plan.
6. A left-panel guide as numbered steps, replacing "instructions coming soon" (INV:31).

## Questions for Eve (most blocking first)
1. Is TEST_LAB meant for scientists in the release, or only for developers? Recommend: the set check and the reformatter reachable for the scientist.
2. Is the set check information only, or may it write a corrected copy with a change list? Recommend: information only at first.
3. Retire the pairwise reconciliation screen once the set check exists? Recommend yes.
4. Scaffold moves into BLUEPRINT and leaves TEST_LAB? Recommend yes.
5. Field homogeneity (G3) in the same report as the id check? Recommend yes: one report, one place.
