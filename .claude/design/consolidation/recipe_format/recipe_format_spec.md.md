# Checklist: `.claude/design/recipe_format_spec.md` (text at commit `c0d361c7`, 960 lines)

Task CONSOL-RECIPE-FORMAT (2026-12-12). Target document: `.claude/design/recipe_format_spec.md` ("the spec"). Source left unchanged (D-1258).

**Complete: yes**

| Element of the source | Where it went |
|---|---|
| Title, purpose, "what this is", words, rule of the format (Eve 2026-11-13) | opening of the spec (purpose, "Not here", tags, DEC map, words, rule of the format D-0033) |
| Section 1: how it works on one page, the worked example | section 1 (the example now has the required `completion` block and no data path) |
| Section 2.1 DEC01 to DEC58, the notes on DEC27 and DEC49, the amendment of 2026-11-17, the gallery line | section 2.1 with a Ledger column instead of "Eve" and "Ref"; the "Ref" column of the earlier drafts dropped (history). Rows changed: DEC15 (D-1274 for `modif_filter`, section 21 O1), DEC17 and DEC18 (built state of P05, P06, AU01 to AU04), DEC22 (replaced by D-0360, D-0253), DEC30 (replaced by D-0967, D-0968, D-1022, D-1225), DEC41 (changed 2026-11-14), DEC43 and DEC45 (shortened; DEC45 replaced by D-1259) |
| DEC46 (notes: UTILS-REUSE-REVIEW-1, DOCKER-RELEASE-1) | dropped: not a decision of the format; the Docker and reuse notes belong to their own tasks |
| The first note of 2026-11-15 on DEC27 (replaced the same day by the decision CATEGORICAL-MIGRATION-1) | dropped: replaced the same day; the decision stays (D-0057) |
| Section 2.2 principles P1 to P7 | section 2.2, unchanged |
| Section 2.3 recommendations R1 to R11 | section 2.3 as a table with the state of each; R2, R3 not decided (agent recommendations), R7 dissolved by D-0037, R10 an agent idea: section 21 O9 (settled, agent-only) |
| Section 2.4 open questions Q2 to Q5 | Q2 = O2 (settled by D-0037); Q3 resolved on 2026-11-14 (noted in 2.3, no ledger line); Q4 = O10 (to go to FOR_EVE/QUESTIONS.md); Q5 (what BLUEPRINT must change) = belongs to `spaces/BLUEPRINT.md` |
| Section 3 profiles and kinds of recipe | section 3 (audit row updated to the built AU codes; counts dated) |
| Section 4 file level keys, 4.1 format version, V01 to V04 | section 4 and 4.1; the long migration paragraph (two runs) and "consequences to accept" dropped: history of a done migration (the tools are named) |
| Section 5 containers, 5.1 message with the correction, 5.2 identical keys | section 5, 5.1, 5.2; the scan of the repository on 2026-11-13 (17 list-form containers, 33 wrapped fragments) dropped: history of a measurement |
| Section 6.1 fragments, 6.2 comments | section 6.1 (plus basename mirroring from `rules_data_analysis_recipe_structure.md`) and 6.2 |
| Sections 7.1 to 7.8 elements | sections 7.1 to 7.8; 7.1 `audit_of` row shortened; 7.3 missing-values paragraph shortened (hidden sanitiser history dropped); the completion paragraph reduced to what the recipe states, the process to the data engine document (planned task CONSOL-DATA-ENGINE) |
| 7.5.1 "What happens to the 67 actions" | dropped: the migration estimate of 2026-11-13, history |
| 7.7 paragraph "Gallery" on `beeswarm_sina` and `filter_rows` | dropped: a task (GALLERY-RIGOR-1), not the format |
| 7.7 "Who reads tier3", "Note 2026-11-15 (Eve)" | shortened in 7.7; the storage and key of the T3 table belong to the data engine document (planned task CONSOL-DATA-ENGINE) |
| (new) audit recipe keys | section 7.9 (from section 3, 4.1, 7.1, the AU row and the note of 2026-11-20) |
| Section 8 registries, RG1 to RG6 table, self-consistency tests | section 8; the RG table dropped: gaps found on 2026-11-13, handled by issues #76 to #88 |
| Section 9 gallery: before the conversion, G1 to G9, the proof of concept, design D1 to D7, profile checks, example, risks, order | section 9 compressed to the design, the profile checks, the tag checks (D-0402, D-0403), the Chart type axis (D-0398, D-0399), the example; findings G1 to G9, the proof of concept, risks and order dropped: history of the conversion |
| Section 10 cross-element rules X1 to X7 | section 10 (X5 marked removed, D-0771 and D-1168, built 2026-12-11) |
| Section 11 check catalogue | section 11 ((AU) row replaced by AU01 to AU04; P06 built; the note of 2026-11-20 rewritten) |
| Section 12 renamed and removed | section 12 (one pointer to D-1274) |
| Section 13 how to write a description | section 13, unchanged |
| Section 14 where the checker lives; the table "how this file spreads"; callers list; prototype; things that may move; the name to align | section 14 without those four parts: they were plans of the first draft |
| Section 15 security | section 15, unchanged |
| Section 16 what the code accepts today | dropped: the work list of the migration (#76 to #78); each refusal is a row of section 11 and 12 and a test of section 19 |
| Section 17 tests | section 19 (golden baseline, migration tool and TEST-ADAPT-1 bullets dropped) |
| Section 18 data-science errors of recipes | section 20 |
| (carried in from other sources) | 7.7 group id rule (O11, settled by D-1279), 7.8 values of `plot_defaults` and the seed rule, 13.1 advice on identity columns and names |
| (new) | sections 16 (ids and file names), 17 (example-data and pipeline data file), 18 (recipe writer), 21 (open for Eve), 22 (sources) |
