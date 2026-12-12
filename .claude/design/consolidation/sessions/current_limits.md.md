# Checklist: `.claude/design/current_limits.md`

**Complete: yes.** Method: `grep -n -i "session|register|restore|sandbox|zip"` (36 hits). Every hit is accounted for. The page stays as the register of limits; the rows below show where the rule is in Sessions.

| Line | Row (short) | Disposition |
|---|---|---|
| 5 | last check dates | not about sessions |
| 18 | a pipeline's file that is the metadata's file: register and export show the metadata's path | section 5.4 and section 16 (build gap REGISTER-OWN-LISTED-PATH; D-1056 decided) |
| 32 | `.xls` line numbers (TEST_LAB) | not about sessions |
| 43 | cgMLST template with example data | section 5.2 (a template with no example-data file waits) and the data document |
| 45 | audit recipe of an export names no data file | export document; section 4 |
| 54 | metadata update keeps the id set; identical upload refused | section 6 |
| 55 | register before D-1018 | settled: deleted at W4a (D-1024); Sessions "Settled" table |
| 64 | heading "Upload and sessions" | structure |
| 68 | an upload is kept as a copy; read at once only by the page that uploaded it; a reload loads nothing; an upload lost if its page closes before its session exists | section 2.2 (now stated) |
| 69 | intake folder removed only when owner process gone | section 2.3 |
| 70 | one session per template content and main data; upload of other main data = another session | sections 1, 5.3 |
| 71 | a data file changed by hand opens another session; `found_on_disk` | section 3.1 (stated; built state after W5 not checked) |
| 72 | session folder copied or renamed by hand | section 3.3 (refuse, D-0742) |
| 73 | zip equal to a stored session refused | section 10.2 |
| 74 | zip carries the copies the session holds; a bundle's data NOT carried; "a session made before W4b ... refused" | section 10.1, 8. The bundle statement is STALE: D-1053 (section 10.4); "rewriting a bundle import into the session folder: not decided" is done |
| 75 | zip limits 500 MB / 2 GB; export warns | section 10.2 |
| 76 | the sessions folder belongs to the app (D-0742) | section 3.3 |
| 77 | growth warning only in the panel | section 11 |
| 78 | Restore reads the session's own data; a recipe imported from a bundle reads its files at their place | section 8. The "recipe snapshot S6" and "bundle at their place" parts are STALE (W2, D-1053) |
| 79 | example data asks Replace it or Continue; "a recipe imported from a bundle reads its files at their place, as before (W5)" | section 5.4. The bundle part STALE (D-1053) |
| 80 | pipeline data all or none; paths from the project root | section 5.5 |
| 81 | ghost save off (`qa`): nothing saved | section 2.2 (now stated) |
| 82 | other format numbers refused as a whole | section 3.2 |
| 83 | software versions refused at Restore, zip import, reopen | sections 8, 13 |
| 84 | missing data file at Restore; a view that reads a deleted copy gets a plain error | section 8, 2.2 |
| 87 | a session works on its OWN flat copy | section 4 |
| 88 | a copy that cannot be used runs nothing; more than one stored session of one data | sections 4, 9 |
| 89 | user folder not writable: copy in a process folder, no session saved (D-0581) | section 2.2 (now stated) |
| 90 | each session holds its OWN copy of every file; delete deletes the folder | sections 2.2, 11 |
| 91 | a session saved before W4a refused | section 3.2 |
| 101 | "who" is the initials typed once per session | section 3.1 |
| 103 | left sidebar without Filters | not about sessions |
| 113 | two tabs share one audit folder | section 2.2 (now stated; the audit folder `audit/` is decided and not built, task AUDIT-FOLDER-WARNING-AND-DOCS) |
| 125 | PDF/Word report browser | not about sessions |
| 134 | folders of before 2026-11-28 not read | section 17 |
| 135 | logs in the app folder; delete removes the id log | sections 11, 12 |
| 136 | uv way download sources | not about sessions |
| 154, 155, 159, 164, 165 | path length limits: `short_hash_length` 12, user data budget, unzip folder, copy names `data/<12 hex>` | section 2.2 (D-1115); the limits table is the deployment document's |
