# Checklist: `.claude/design/current_limits.md` (HOME rows)

**Complete: yes.** Method: the whole file (167 lines) read; every row accounted for by line number. The page STAYS as its own page (D-0696 family: HOME.md section 23 links it, naming the sections Data and ids, Recipes, Upload and sessions, Audit, Export). So a HOME row is "linked from HOME.md section 23 (stays, D-0696)". Rows about TEST_LAB, the release or the deployment belong to other documents. Nobody changed the page. The sections "Deployment and security" and "Length of names and folders" are not named in HOME.md section 23: reported as a small gap.

| Line(s) | Element | Disposition |
|---|---|---|
| 1-7 | Title, purpose, who keeps it, last check, evidence words | linked from HOME.md section 23 (stays, D-0696) |
| 13 | One id column per table; a pair table is not handled | linked from HOME.md section 23 (stays, D-0696); data engine document in substance (D-1063) |
| 14 | Ids checked only before tier 1 | linked from HOME.md section 23 (stays, D-0696); D-0702 |
| 15 | CR-only file reads as one line | linked from HOME.md section 23 (stays, D-0696) |
| 16 | A data file is read in full once; refusals named | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 and section 16 (D-0965) |
| 17 | A non-breaking space inside a value is not removed by `strip` | linked from HOME.md section 23 (stays, D-0696); see the stale list (row 22 covers the warning) |
| 18 | A pipeline's data file names the same file as the metadata (W6) | linked from HOME.md section 23 (stays, D-0696); sessions (session_register.md section 5.5) |
| 19 | Ids written two ways, or with no usable id, are listed and never repaired | linked from HOME.md section 23 (stays, D-0696); HOME.md section 19 |
| 20 | A table with zero rows is valid, with a warning (D-0745) | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 |
| 21 | A plot of more than 1,000,000 rows only warns | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 |
| 22 | Ids that look identical but differ are read as different samples | linked from HOME.md section 23 (stays, D-0696); TRUE as built: the look-alike warning is decided, not built (D-1161, D-1178, D-1205; task ID-LOOKALIKE-WARN-1); HOME.md section 19 |
| 23 | A file that is not UTF-8 is refused as a FILE, with the likely encoding named | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 (table of cases; D-1177, D-1190) |
| 24-35 | Values damaged by Excel; Mac Roman; Windows-1252 vs Latin-1; lost characters; undefined bytes; incomplete UTF-8 at the end; UTF-16 without BOM; `.xls` and `.xlsx` reading limits; speed of reading and of the findings | belongs to TEST_LAB document (its conversion and cleaning); the HOME refusal of a non-UTF-8 file is row 23 |
| 36-37 | The Anonymiser is a pseudonymiser; the cleaning assistant has no screen yet | belongs to TEST_LAB document |
| 43 | The cgMLST pair template and its invented example data | linked from HOME.md section 23 (stays, D-0696); belongs to recipe format and the release documents in substance |
| 44-45 | A recipe names no data file (W5); the audit recipe of an export names no data file | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 ("Example data"); export format (export_specification.md section 4) |
| 46 | The test recipes ship as examples; the user may delete them | linked from HOME.md section 23 (stays, D-0696); app features document (recipe folder, D-1170) |
| 47 | An empty text in the filter dialog is a text value | linked from HOME.md section 23 (stays, D-0696); HOME.md section 6 (D-0865) |
| 48-51 | A recipe with missing or wrong data is listed; no recipe chosen; a bug of the recipe is not always told from a problem of the file; a file with no rows is valid | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 |
| 52 | Metadata with no data table, or no join that lists it, is refused | linked from HOME.md section 23 (stays, D-0696); recipe format (S10, S11, J17) |
| 53 | A metadata file that repeats an entity id is refused | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 |
| 54-57 | The metadata update (S7): the set of ids, a session before D-1018, a step that cannot run, the time of the re-measure | linked from HOME.md section 23 (stays, D-0696); HOME.md section 16 |
| 58 | Two recipes may use the same plot id (D-0771) | linked from HOME.md section 23 (stays, D-0696); see the stale list |
| 59-60 | A join through a constant or repeated key; formulas run as code after a check | linked from HOME.md section 23 (stays, D-0696); data engine document (joins) and recipe format (formula check) |
| 62 | A plot title from the mapped column "built on branch task/gallery-review and NOT merged" | linked from HOME.md section 23 (stays, D-0696); plot engine document in substance; see the stale list |
| 68-69 | An upload is kept as a copy in the session's own folder; the intake folder is removed at start only when its owner process is gone | linked from HOME.md section 23 (stays, D-0696); sessions (session_register.md) |
| 70-71 | One session per template content and main data; a file changed by hand opens another session | linked from HOME.md section 23 (stays, D-0696); sessions; see the stale list |
| 72-77 | A session folder copied by hand is refused; import of a zip equal to a stored session is refused; the zip is the session folder; import size limits; the sessions folder belongs to the app; growth warning | linked from HOME.md section 23 (stays, D-0696); sessions (session_register.md); HOME.md section 17 |
| 78-80 | Restore reads the session's own data; the example-data question; a pipeline's data is handed in all or none | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 (example data, pipeline data); sessions |
| 81-84 | Ghost save off writes nothing; session formats other than 10 refused; a software version mismatch refuses a Restore; a missing data file refuses a Restore | linked from HOME.md section 23 (stays, D-0696); sessions |
| 85-86 | The upload field offers `.tsv`, `.csv`, Excel; a tab-separated table accepts only `.tsv`; upload works only where flags allow | linked from HOME.md section 23 (stays, D-0696); HOME.md section 16, section 22 |
| 87-93 | A session works on its own flat copy of its template; a copy that cannot be used runs nothing; the user folder cannot be written; each session holds its own copies; format 9 refused; a recipe waiting for an upload; stored tables are one file per recipe and table | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 ("The template copy line"); sessions; data engine document (stored tables) |
| 99 | The tag of a joined table shows the order and the kind of the joins, marks only a join the app does not follow | linked from HOME.md section 23 (stays, D-0696); HOME.md section 9 |
| 100 | A column drop is tried with the step bar's button, with the switch on "Drop columns" | linked from HOME.md section 23 (stays, D-0696); HOME.md section 11 |
| 101 | No user identity; initials not checked | linked from HOME.md section 23 (stays, D-0696); HOME.md section 12 |
| 102 | The form of a condition is in the Filters panel, not in the bar | linked from HOME.md section 23 (stays, D-0696); HOME.md section 11 (D-0893); STALE (see below) |
| 103 | A left sidebar without the `filters` panel: the bar is there but nothing builds a condition | linked from HOME.md section 23 (stays, D-0696) |
| 104 | When a trial is open and the kind switch moves, the fold-out keeps the old trial until the next Try | linked from HOME.md section 23 (stays, D-0696) |
| 105-106 | The demo recipes: duplicate rows lifted; a sample with no hit keeps one line "no hit" | linked from HOME.md section 23 (stays, D-0696); belongs to data engine document (demo data, `demo_deliberate_oddities.md`) |
| 107 | A "disable a step" control (Power icon) is not built | linked from HOME.md section 23 (stays, D-0696); HOME.md section 13 (a bin only) |
| 108 | Colour, shape and alpha cannot be changed in HOME | linked from HOME.md section 23 (stays, D-0696); HOME.md section 14 ("Removed") |
| 109 | A step for several plots is written at the table they share or at each plot's Result data; no "all plots" shortcut | linked from HOME.md section 23 (stays, D-0696); HOME.md section 8 point 5 |
| 110 | A trial of a drop is bound to the columns it was tried for | linked from HOME.md section 23 (stays, D-0696); HOME.md section 11 |
| 111 | The metadata table is not an audit place | linked from HOME.md section 23 (stays, D-0696); HOME.md section 8 |
| 112 | Text has only the list operators; true/false has equal and not equal; dates every comparison | linked from HOME.md section 23 (stays, D-0696); HOME.md section 6 (table of operators) |
| 113-114 | Two tabs share one audit folder; two processes empty each other's trial folders | linked from HOME.md section 23 (stays, D-0696); home_guardrails.md G8 |
| 115 | After a visit to another user space a typed value of the add-row form is lost | linked from HOME.md section 23 (stays, D-0696); STALE (see below) |
| 121 | The export takes 60 to 85 seconds with no progress line | linked from HOME.md section 23 (stays, D-0696); HOME.md section 18; export format |
| 122-124 | Export refused when a step cannot be written or the data changed; old checksum name; the baseline recipe and the hash of the audit recipe are not in the bundle | linked from HOME.md section 23 (stays, D-0696); export format (export_specification.md) |
| 125-126 | The report's Data Lineage diagram needs a headless browser; its cut into parts is an estimate | belongs to export format document |
| 127 | A recipe whose ids make a stored path longer than 120 characters is refused in HOME's gate | linked from HOME.md section 23 (stays, D-0696); HOME.md section 3 (D-1117, D-1120, D-1126) |
| 133-136 | A shared deployment and the logs; old folders not read; the logs are in the app folder; the uv way has one download source | belongs to app features document (deployment) and the release; not a HOME screen element |
| 137 | The Gallery has no handoff into HOME or BLUEPRINT | belongs to GALLERY document |
| 138-139 | No upload size limit; the Windows path limit points to the section below | linked from HOME.md section 23 (stays, D-0696) for the upload limit; the path limit: row 127 and the section below |
| 141-165 | Length of names and folders: the numbers, the rows per path kind | belongs to recipe format and the release documents (D-1115, D-1117); the numbers stay on this page; HOME.md names the gate only (section 3) |
| 167 | The keeping rule for an agent | not a limit; the rule is in agent_principles.md point 15 |

## Stale rows (findings, nothing changed)

| Line | Row | Why it is stale | Replaced by |
|---|---|---|---|
| 70 | "makes ANOTHER session by itself, without asking" | The row itself says the dialog is built (S8); a session is chosen from the list, never opened by itself | D-1057, D-1058, D-1062 |
| 102 | "The owner's choice among three options ... the owner's choice" | Decided: the form stays in the Filters panel; the form in the bar is not to be built | D-0893 |
| 115 | A typed value of the add-row form is lost after a visit to another user space | Kept now for a text box and a number box (D-0993, built); the other boxes (a list, the ends of "between", the date boxes) are D-1251, built on the branch `task/typed-value-all`, not merged | D-0993, D-1251 |
| 58 | "the rule is not yet adapted in code" | X5 and `check_recipe_set` removed 2026-12-11 (branch task/plot-id-per-recipe); D-1168 adds that plots can be reused between recipes | D-0771, D-1168 |
| 62 | A plot title from the mapped column "built on branch task/gallery-review and NOT merged to dev" | Not verified here; the state of the branch is not checked | none (not verified) |
| 5 | "Last check ... the other rows not re-checked" | The page itself says most rows were not re-checked since 2026-11-27 and 2026-12-06 | none |
