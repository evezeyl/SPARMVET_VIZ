# Checklist: `.claude/design/decisions_2026-11-14/rule_file_proposals/rules_gallery_standards.md.proposal.md` (70 lines)

**Complete: yes.** Method: read in full. It is a proposal of 2026-11-14 for edits of the rules file, "PROPOSAL for Eve's double confirmation; no rule file was edited". GL = `.claude/design/spaces/GALLERY.md`. Where the live rules file already shows the change, it is said.

| Proposal point | Element | Disposition and state |
|---|---|---|
| 1 | heading and intro of section 2: five axes on the plot entry; `info` with `label`; the example with `spec:` | taxonomy: GL section 3 (as decided, DEC47). The example uses `label` and `spec:`: superseded (the names pass D-0407 to D-0410; no `spec:` key, D-0252, DEC51). The live rules file still has the old intro (GL section 14 row 11) |
| 2 | the canonical reference: the terms live in `recipe_spec.yaml`; whether the cheatsheet is generated is "not settled" | decided later: D-0399 (generated from the spec); not built (GL section 3, 14) |
| 3 | 2e primary geom: not typed, the first layer | the first layer is built (`taxonomy.py:32`); D-0398 (21 Nov, later) makes it all layers: GL section 14 row 1 |
| 4 | section 3: the tag strip generated from `taxonomy`; do not edit by hand; "which tool generates the strip was not found" | answered: `with_tag_strip` in `taxonomy.py`, called by `submit_example` (`gallery_manager.py:257`); the strip is stored in the files and equals the taxonomy by test (`test_gallery_examples_are_recipes.py:67`): GL section 2.2 |
| 5 | section 1: "exactly" four files; add `preview_thumb.png` | the live file lists six files and keeps the word "exactly": GL section 14 row 11 |
| 6 | section 6: `generate_previews.py` does not exist; the script is `assets/scripts/gallery_previews.py`, `--force` does not exist | the live rules file already has the right script and flags (section 6 of the file); GL section 7. The user-book page and the README still carry the old path: GL section 14 row 12 |
| 7 | section 5 index: no change; an optional addition that a failing example is "never listed nor opened" | GL section 2.3 (D-0834) |
| Not settled 1 to 3 | cheatsheet generation; which tool writes the strip; the section 3 content headings not compared with the shipped metas | 1: D-0399; 2: answered (point 4); 3: the shipped metas follow the headings Suitability, Data Schema (Tier 1), Transformation Logic (Tier 2), Interpretations, About the data, Inspiration & Resources (read in `bar_simple`), GL section 2.2 |

Counts: 8 rows, all with a disposition. The proposal itself is history (its mark is in the list of the rule-file tasks); the live rules file is the source.
