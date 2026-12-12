# Checklist: `.claude/design/spaces/TEST_LAB.md` (the page of 2026-05-05, rewritten in place; 1087 lines before)

**Complete: yes.** Method: every heading of the old page read with its line range (`git show HEAD:.claude/design/spaces/TEST_LAB.md` gives the old text, kept in git; the page now holds the new design). The 112 lines of "Stack batches" (old lines 818-927) are carried whole, byte for byte, as section 10 of the new page (only the heading number is new). "TL" is `.claude/design/spaces/TEST_LAB.md`. Disposition words: where it went / replaced by D-xxxx / belongs to another document / dropped with the reason.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-11 | Title, type, status line ("six tools implemented and wired, 94 tests", "Whether each piece is built is not checked", the gating and the round 4 pointer) | replaced: the status line is stale; the state is read in TL section 16 and the differences in section 20 |
| 12-22 | Purpose and the three audiences (data stewards, developers and testers, recipe authors) | replaced by D-1147, D-1158, D-1162: TL section 1 (scientists and developers; recipe authors go to BLUEPRINT, D-1163) |
| 25-31 | Data reformatting table (XLSX to TSV, CSV to TSV, bulk) | where it went: TL section 5 (reading) and 12.2; the old behaviour (values changed silently) replaced by D-1189 |
| 33-45 | Scaffolding table, composite keys note, ZIP output format | belongs to the BLUEPRINT document (D-1163, D-1181): TL sections 12.4 and 13; the id steps "baked in" replaced by D-1175; the single-key note: composite keys stay BLUEPRINT's (TL section 13) |
| 46-57 | Anonymisation table (ID column, mapping TSV, de-anonymisation via BLUEPRINT, ID pattern, consistency across files) | where it went: TL section 9; de-anonymisation via a BLUEPRINT join replaced by D-1187 (the file tool "Put the real ids back"); patterns kept (sequential, custom), hash changed by D-1194 |
| 58-69 | Synthetic data table (from schema, from example, per-column distributions, errors, named scenarios) | where it went: TL section 8; "Demo" and "Stress test" modes and named scenarios in a folder replaced by D-1159, D-1187 (seed shown, `dummy_data.yaml` the user holds) |
| 70-84 | ID reconciliation functionality table and workflow modes (multi-file alignment, pairwise matching, patterns, recode, id transformation storage, progressive processing, many-to-many) | replaced by D-1147, D-1160, D-1175, D-1187: TL section 6 (the set check); the successor of each function is in `data_matching.md` section 8 |
| 85-94 | The plain statement of 2026-11-08 about ID matching ("not exact, instructions to correct, a manual step to confirm") | carried by the decisions that came after: the user confirms (D-1160), ids are corrected in a copy (D-1175); the wording is not copied |
| 95-107 | Purpose and scope of the engine (analyse formats, suggest an order, pairwise with a certainty per pair, verify below 100, generate an id transformation, flag many-to-many; scaffold calls it as step 1) | replaced by D-1147, D-1160, D-1175 (a set, not pairs; copies, not recipe steps); the scaffold no longer calls it (D-1163) |
| 108-150 | Workflow: pairwise matching example | replaced by TL sections 4 and 6 (the items of a set) |
| 151-165 | Decision 1: certainty scoring per pair (100/95/80/0, "no false positives") | replaced by D-1187, D-1193: similar spellings are guesses, always listed, never preselected (TL section 6.7); no certainty numbers on screen |
| 166-212 | Decision 2: id transformation format (declarative and audit) | replaced by D-1175, D-1179: `id_changes.tsv`, `changes.tsv`, `decisions.yaml` (TL section 6.4); `IdTransformation` retires (TL section 12.1) |
| 213-238 | Decision 3: side-by-side table | replaced by the items of the screen (TL section 4.2 step 4) |
| 239-248 | Decision 4: progressive matching in chunks | replaced: the set check reads the whole files once; the speed budget is PROVISIONAL (TL section 16, "cannot show") |
| 249-272 | Decision 5: many-to-many detection and suppression with a written reason | replaced by D-1187: a group lists all its members in every file, nothing is paired one to one (`data_matching.md` section 8); the design asks for no written reason (not decided either way) |
| 273-300 | Decision 6: recode workflow (clean, re-run) | replaced by D-1160 and TL section 6.1 (the re-check after decisions) |
| 301-325 | Decision 7: multi-file smart sequencing (pre-check order of file pairs) | replaced by D-1147 (the set check over all files at once) |
| 326-357 | Scaffolding workflow from ID reconciliation to boilerplate | belongs to the BLUEPRINT document (D-1163, D-1181); TL section 13 |
| 358-515 | Example boilerplate recipe with id transformations baked in (master YAML and fragments) | dropped: it is format 0 and breaks D-1175 (ids baked into tier1); the scaffold's recipe is BLUEPRINT's (D-1163); git history keeps it |
| 516-541 | Anonymisation decisions locked (reversible mapping TSV, access control deferred, sequence pattern, same code per id across files, D-1202 note) | where it went: TL section 9 (mapping, consistency, D-1202); access control: TL section 18 point 10 (not built, not decided) |
| 542-579 | Recommended workflow (visual) | where it went: TL section 9 (run the set check first; personal columns to the mapping); de-anonymising through BLUEPRINT replaced by D-1187 |
| 580-613 | Workflow steps detail | where it went: TL section 9 |
| 614-637 | Example anonymisation configuration (`mapping_access_level`) | replaced: the config is an audit record without access level (`anonymiser.py:590`); TL section 9 |
| 638-660 | Output files (anonymised files, mapping TSV with personal columns) | where it went: TL section 9 |
| 661-669 | Synthetic data purpose | where it went: TL section 8 |
| 670-675 | Two modes (Demo, Stress test) | replaced by D-1159: one generator, errors off by default (TL section 8) |
| 676-709 | Workflow: generate synthetic data | replaced by TL section 8 |
| 710-779 | Synthetic data config YAML (purpose, format, header comment, `error_injection`) | where it went: the firewall is kept (TL section 2); the record is `dummy_data.yaml` (TL section 8); the old key layout is dropped with the AquaSynthesizer class (TL section 12.2) |
| 780-817 | Named error scenarios (saved, reusable, in `libs/test_lab/scenarios/`) | replaced by D-1187: `dummy_data.yaml`, a file the user holds (TL section 12.2) |
| 818-927 | Stack batches (D-1211, D-1213 to D-1254) | where it went: TL section 10, unchanged |
| 930-938 | Non-goals (no main analysis, no recipe building beyond a scaffold, no id transformation curation, nothing stored) | where it went: TL sections 1, 2 and 13 (the scaffold left; nothing stored except the records the user holds) |
| 939-949 | Key design constraints (stateless, no data leaves the server, pattern helper shared with BLUEPRINT, positive inclusion, audit trail "to the session audit log") | where it went: TL section 2; the shared pattern helper replaced by `value_variants` (TL section 3.4); the "session audit log" dropped: TEST_LAB has no session (TL section 2) |
| 950-966 | Code modules and the HISTORICAL banner | replaced by TL section 3.1 |
| 967-977 | Current state (historical: stubs, not built) | dropped: history, wrong since 2026-11 |
| 978-994 | Open questions table ("all resolved 2026-05-22"): pattern helper placement, fuzzy algorithm (`rapidfuzz`), no reuse caching, `reconciler.py` fate, anonymisation fidelity, scenario storage, boilerplate scope, UI structure | replaced: the pattern helper by `value_variants`; `rapidfuzz` by `difflib` (D-1187); no reuse caching by D-1180, D-1220; `reconciler.py` migrated; fidelity: dummy data no longer resamples; scenarios in a user file; boilerplate scope: BLUEPRINT; UI structure: TL section 4 |
| 995-1087 | Build tasks Phase 34, 34-A to 34-H (id library, pattern helper, bootstrapper fixes, scaffold ZIP, synthetic upgrade, anonymisation tool, reformatting tools, UI) | dropped: history (the banner says none remains in `tasks.md`); replaced by the slices of TL section 16 |
