# Sessions

One document about sessions, for HOME and BLUEPRINT (D-1025, D-1255 to D-1258). It replaces the earlier text of this file in place (D-0605). The old text is in git; the slices S1 to S12 and W1 to W8 that built sessions are listed in section 16. The checklists that show where each source went are in `.claude/design/consolidation/sessions/`.

## 0. Purpose, words, tags

**Purpose.** Say, in one place, what a session is, what it holds, what the app does with it, and what the user may expect. HOME's own screen (the buttons and lines HOME draws) is not here; section 18 only points to it.

**Words.**

| Word | Meaning |
|---|---|
| Session | A register file plus a sandbox folder, for one template content, one set of main data and one set of audit steps (D-1034, D-1062, D-1325). |
| Template | A recipe as the deployment lists it. A session runs its own copy of it (D-0954). |
| Main data | Every table of the recipe except the metadata. |
| Metadata | The one part of a session that has versions (D-0713, D-0717). |
| Audit | The audit steps a user added with a reason, stored in the session (D-0718). |
| Save | One file of audit steps, written when a step is added or removed (D-0302, D-0680). |
| App folder | `SPARMVET-VIZ_APP/` inside the user's data place (section 2). |

**Tags.** DECIDED: a ledger line taken by Eve, cited by its D-number. PROVISIONAL: the sources mark names, numbers, limits or words as provisional; Eve may change them. "Built" or "not built" is written only where a source states it. "Built state not checked" means no source checked the code. A later ledger line that replaces or refines an earlier one wins. Eve's words are not quoted.

## 1. What a session is

1. A session is a **register** and a **sandbox**. The register is the file `session.json`. The sandbox is the folder that holds the register, the saves of the audit steps, a copy of the template and a copy of every data file the session was given (D-1034, D-0716).
2. The folder has a **stable id** that never changes and is not made from content: `s_<YYYYmmddTHHMMSS>_<6 hex>`. It is also a Shiny input id part, so it holds only letters, digits and underscore (D-0716; the form is PROVISIONAL).
3. The identity of a session is one template **content**, one set of main data and one set of audit steps (D-1325, 2026-12-13, refines D-1062, which changes D-0999). Two sessions with the same content and data but other audit steps are two sessions; the same steps as well make an identical session: the import refuses it, a save never checks (D-1339). A comment-only edit of the template does not change the content, so it finds the same session. A changed template on the same data is a new session and the old one stays.

   **A new session on the same content and data (item 633, decided; built 2026-12-26).** "Start a new session" always makes an empty session, also when one of the same content and data exists; the earlier ones stay. So content and data do not name ONE session: the view holds the id of the session it is on (`DataOrchestrator.use_session`, `session_of`), and every look-up by content and data is given it (`find_session(..., prefer=)`). While a new session is asked for, no earlier one is found (`want_new_session`, `only_prefer`, `ensure_register(new=True)`); the wish lasts until the new session holds every table of the recipe, another template is chosen or a session is restored. With several sessions and no id (files uploaded, nothing chosen) none is opened: the list is shown again with "Start a new session" (`session_choice.several_hold_the_data`; the showing of the list here is PROVISIONAL). The list also holds the sessions on other data, so those on the loaded data are marked ("Made on the data now loaded."), and the line of an upload says that none is made (words PROVISIONAL). The note "Restored session: N audit steps are applied" is forgotten when the view moves to another session. The stored tables are shared (keyed by content); the audit steps never are. The import of a zip or bundle still refuses a duplicate (D-1325); two sessions with no step are duplicates by that rule.
4. Other main data is another session. The earlier session and its audits are not touched, and steps are never carried to other data (D-0711, D-0712; one main dataset per register, M727; built in S1).
5. The metadata is the only part with versions inside a session. A new metadata file is an update of the same session (D-0713 to D-0715, section 6). A data table that reads the metadata file counts as metadata (D-1018).
6. One audit is shown on screen. It is stored as a list of any length, so more can be added later without a format change (D-0718, D-0944).
7. The user knows a session by its **label**, never by a hash (section 9).
8. What does not change: the stored Parquet tables stay a shared cache keyed by content (ADR-089, ADR-101; D-1034). Exploration filters are never saved (D-0327).

## 2. The app folder and the session folder

### 2.1 The app folder

The app writes everything it writes in the user's place inside one folder, `SPARMVET-VIZ_APP/`, with a README. Nothing else is written in the user's directory (decision of 2026-11-28, M729; D-0739, D-0740). The name is decided; the layout is PROVISIONAL.

| Folder | Holds | Notes |
|---|---|---|
| `sessions/` | one folder per session, `index.json` | section 2.2, section 11 |
| `tables/` | stored Parquet tables | rebuilt by key when missing (ADR-089) |
| `audit_tables/`, `audit_trial/` | tables of the audit copy; trial folders | derived by key; trial is scratch |
| `logs/id_logs/`, `logs/audit_logs/` | one id log and one audit log per session | section 12 (D-0748, D-0894) |
| `blueprint_drafts/` | the user's unsaved BLUEPRINT drafts (only with ghost save on) | still made at start (`app_root.py`); BLUEPRINT's own document owns what goes in it |
| `imports/` (no longer made) | bundles imported before 2026-12-06 | new bundle imports write none (D-1053); the folder and the `imports_dir` reading were removed (BUNDLE-IMPORT-GAPS), so an `imports/` folder of an earlier version is not read, not moved and not deleted |
| `blueprint/sessions/` | BLUEPRINT sessions | section 14 (D-1144) |
| `recipes/` | the user's own recipes | decided, designed elsewhere (section 17); made and empty |
| `session_intake/` | copies of a view that has no session yet | scratch (section 2.3) |
| `exports/` | exports | inside the user data folder (D-1100) |

The folder is **built at start**. The app creates only what is missing and never overwrites or deletes. It reports plainly what it created and what it found, and it refuses to start with one plain line when something is in the way (a file where a folder is expected) (D-0739, D-0740; built in S2; test runs the build twice).

The `cache` location key and the `raw_data` key are removed (D-0731, D-1102). A deployment file that still lists one is refused at start with the replacement named.

### 2.2 The session folder

| Path inside `sessions/<session id>/` | What | Source |
|---|---|---|
| `session.json` | the register (section 3) | D-0716 |
| `audits/<audit id>/audit_<time>.json` | the saves of the audit steps | D-0302, D-0680, D-0823 |
| `<template id>.yaml` | the session's copy of its template, ONE flat file (the record and the file that runs) | D-0975, D-1034 |
| `<template id>_guide.md` | the guide of the template as it was when the copy was made, byte for byte; only when the template had one (section 4.2) | D-1634 |
| `data/<12 hex><suffix>` | a copy of every data file the session was given | D-1034, D-1115 |

Rules for the copies:

- A copy is made at upload, hashed once, and not checked at every read. A Restore checks the copies once (D-0744; D-1036 point 5 repeats it).
- The register names a copy by a path **relative to the session folder** (`copy_path`). A moved folder, or one unpacked from a zip on another machine, is the same session (D-1036 point 2; PROVISIONAL, D-1036 is an agent line; agent-only reading that follows from D-1034 and D-0981, section "Agent readings that need no decision").
- The copy name is the first 12 hex characters of the content hash, so paths stay under the Windows limit. The full hash is in the register. Two different files that start alike get a longer name (D-1115).
- The same file used by two sessions is kept once in each. There is no shared store, no reference count and no index of copies. A file read by two tables of one session is copied once (D-1036 point 3; PROVISIONAL, agent line).
- The user's own files are never replaced or deleted, and no permission is changed (D-0720, D-0729, D-0744 in part).
- A copy deleted or changed outside the app makes Restore refuse plainly, naming the file and its date (D-0744, D-0724). A view that reads a copy deleted by hand gets a plain error where the table is read, and the copy is never replaced by another file (D-0968, D-0764).
- **The user does not edit the session folder** (D-1745, 2026-12-23; it replaces the stop of a session of D-1689, which is not built): new data is imported through the app, which makes a new session; outside changes to the folder are not a case the app supports, and no new guard is built for them (the principle of D-1746). As read in the code (not run): HOME's sync (`home_theater._sync_session_provenance`) reads and hashes the files the view reads, the session's own copies among them, so a copy changed outside the app gives another data hash and `SessionManager.ensure_register` makes a new session that takes its copy from the old session's folder. What is left to do about that waits for Eve.
- An upload is read at once only by the browser page that made it (the per-session mapping lives in that page). A reload or another tab loads nothing by itself (D-1057); the data comes back by restoring or continuing its session. An upload made in a page that is closed before its session was made (the register could not be written) is lost (current limits).
- When the user folder cannot be written, the view still runs a flat copy of the template from a folder of the process, but no session is saved and the copy is kept nowhere (D-0581). A session cannot be saved then and the app says so.
- With ghost save off (the `qa` setup) nothing is saved at all: no session file at Add or at removal of a step (current limits).
- Two browser tabs on one recipe and one set of data share one audit folder (`audit_tables`); the trial folders are one per page. Not decided; one tab per recipe is the advice (`current_limits.md`).

### 2.3 The intake folder (PROVISIONAL, no decision names it)

Before a session exists, its copies wait in `session_intake/p<pid>-<start>-<token>/`, one folder per browser page. An upload is kept there at Apply (all or none), and so is the fresh flat copy of a template chosen on data that has no session yet. HOME's sync then makes the register, copies the intake files into the session folder, and removes the intake copies. The register is written last, so a failure leaves no folder.

The intake is scratch. It is removed when the page ends. At app start only folders whose owner process is gone are removed. When the app cannot tell whether the owner runs (access denied on Windows, hidden `/proc`, another container on the same folder), the folder is kept, so it can stay until removed by hand. The name is short because of the Windows path budget (D-1115).

## 3. The register

### 3.1 Fields

The register is JSON, format number **11** (`SESSION_FORMAT_VERSION`, `app/modules/session_register.py:40`). Field names and the form of the id are PROVISIONAL.

| Field | Meaning | Source |
|---|---|---|
| `schema_version` | format number, 11 | D-1024, D-0312, D-1459 |
| `session_id` | the stable id; also the folder name | D-0716 |
| `revision` | +1 at every write; a write on a stale revision is refused; writes are atomic | PROVISIONAL |
| `created_at`, `last_used` | times, local with the UTC offset | D-0928 |
| `label` | the user's link to the session (section 9) | D-0728 and register decision 10 |
| `data_analysis_recipe_id` | the template id | |
| `data_analysis_recipe_sha256` | the hash of the session's copy | D-0975 |
| `recipe_copy` | one record of the copy: `copy_path`, hashes, the day it was taken; `guide`: `{name, stored, sha256, reason}` of the guide beside it, or null when the template had none (section 4.2) | D-0975, D-1034, D-1634 |
| `main_data` | the one main dataset: `data_hash`, and per table the original name, date, size, sha256, `source`, `recorded_at`, `stored`, `copy_path` | D-0712, D-1034 |
| `metadata_versions[]`, `current_metadata_version` | one entry per metadata file; each records the tables that read it | D-0713, D-1018 |
| `audits[]`, `current_audit` | per audit: `id`, `name`, `audit_of`, `main_data_hash`, `metadata_version`, `started`, `who`, `closed`, `saves`, `set_aside` | D-0718, D-0944 |
| `versions` | app, polars, plotnine versions and the git commit | D-0956, D-0961 |
| `events[]` | append only | below |
| `metadata_versions[].table_files{table: {original_name, original_path, source}}` | (D-1056) For each table in `tables` (a table whose file has the bytes of the metadata's file, D-1018: one copy is kept) the name and the path its own file was listed under, so the session records each table's own listed path, not the metadata's. OPTIONAL: no format number change; a register without it reads those tables with the metadata's name and path (the old behaviour). The export (`read_from` copy of example data or pipeline data, with `original_path`) shows each table's own path. | PROVISIONAL (name) |

`source` of a file is `uploaded`, `example`, `pipeline`, `bundle` or recipe path in older registers. `date` is the file's modification day as found. A file record carries `original_path`: for an example or pipeline file, the path of the file from the project root when it lies inside it (BP-S15a, D-1148, D-1156, D-1225; for example `testing/data/x.tsv`, no leading `./`); for a file found at a place, the path read. An absolute path is never written (D-1460, `session_register.portable_path`): an example or pipeline file in an allowed folder outside the project has no `original_path` (its name and sha256 only), and an upload has none (the browser gives only the name). A session made before BP-S15a recorded the old form `./testing/data/x.tsv`; it stays as it is (nothing rewrites a register; a session is found by the hashes of its files, never by a path), so the field has one meaning in old and new records. `who` is "not recorded" until initials are typed once per session, "typed in the app, not checked" (D-0677, D-0727).

**Events.** created, audit_started, metadata_update, steps_reapplied, restore (restored or refused, with a plain detail), export (bundle name and hashes, written after the checks and before the bundle is handed over), data_kept, imported (the event of every import, a session zip or an export bundle), template_kept, found_on_disk (PROVISIONAL which events). The recipe-change event is gone (W2). A record that cannot be written is told in a notice and never stops a Restore or an export (S4).

**found_on_disk (S4).** When a NEW register is made, the files now at the recipe's place are compared with the earlier registers of the same recipe (the open one first, then the one used last). A file that differs and was not written by an upload is told once, by file name and date first and the short hash after, and the event `found_on_disk` goes into the NEW register, naming the earlier one. The earlier session is not touched (M722, M727; its `revision` and audits stay). The same data opened again says nothing. Only the first earlier session that differs is named. Built state after W5 is not checked: a recipe holds no data path since W5, so the file at "the recipe's place" no longer exists for a template read from a session; current limits still lists the row.

**Not in the register:** exploration filters (D-0327), a trial and a staged step (D-0302), the mode and the shown item, parquet paths.

### 3.2 Format history

| Format | Since | Change |
|---|---|---|
| 7 | S1 | the register |
| 8 | D-0823 | saves renamed `audit_<time>.json` |
| 9 | D-0978, W2 | one flat copy of the template (`recipe_copy`) |
| 10 | D-1024, W4a | sandbox folder with its copies; `copy_path` relative |
| 11 | D-1459, D-1460 | the `from:` form of the recipe; an audit step sits at a place (`T1:<table>`, `T2:<id>`, `T3:<id>`, and for one plot only the step carries `for_plot`); the seed pin of a plot is `plot_overrides`; no machine path is written. A session of format 10 is refused with one plain line |

An older file is refused as a whole, listed with a Delete button, and never converted. The user deletes it (D-0312, D-0962, D-0945). Sessions made before W4a were deleted by an agent at the merge (D-1024). A file with no format number or a higher one is refused the same way.

### 3.3 Concurrency and damage

- A stale write is retried up to three times; two processes writing in the same instant are not covered (PROVISIONAL).
- A damaged register of the open session raises and is told. It is never rewritten from nothing, and it is listed as unreadable in the panel.
- A register that cannot be written keeps the view on its session while data and recipe stay the same; the steps are not taken away because of a disk error. A session with no register (the user folder cannot be written) is identified by the recipe and the main data hash (S1).
- Add is not refused when the files on disk differ at the moment of Add (S1): the save goes to the session the view is on, and the sync, which runs at every change of the state, moves the view when the disk differs. A file replaced by hand while the screen shows the old tables is a new session at once; the screen keeps the old tables until F5 (the existing notice).
- The first sync of a page sets no steps aside (nothing to leave) (S1).
- A folder whose recorded id is not its folder name (copied or renamed by hand) is refused like an unreadable session and listed with Delete. Hand-touched folders are documented, not adopted (D-0742, D-0729).

## 4. The session's copy of its template

Decided in D-0954 (a session works on its own copy; the list serves as templates), D-0975 (one flat file, made once, with the export's one-file writer), D-0977, D-1002, D-0960, D-0958, D-1006. Built in W2 and moved into the session folder in W4a (D-1034).

- **One writer.** `flat_recipe.py` (`flat_recipe_of`, `recipe_text`, called by `recipe_copy.import_template`) writes the flat recipe: the session's copy. The export writes no recipe: it copies the session folder (ES-2, ES-6). A shipped recipe loaded again from its copy gives the same dictionary and the same table keys (checked, W2).
- **Made once.** The copy is made when the template is imported into the session. A new session on other data starts from the template as it is then (D-1006).
- **Every view runs the copy.** Plots, tables, the trial, the audit and the export read only the copy, whatever the template file is now. The template is never run in its place (D-0960).
- **Checked at every opening** (structure and data, D-1002). A copy that is gone, changed outside the app, or fails its checks runs nothing; HOME says why. A run on a session's own file never writes it.
- **No update act** (D-0958). A session is never moved to the new template. The audit recipe HOME builds is the copy plus the steps, in memory, named `<id>_audit` for the name budget; an export writes none (D-0977, D-1292).
- **BLUEPRINT edits templates, never a session's copy** (D-0847, D-0848).

### 4.1 A changed template: the notice (W7)

When the template flattened now has another content hash than the session's copy, HOME shows one notice, answered before anything is built or drawn from the changed template (D-0954, D-0979, D-1060). A comment-only edit does not count (D-0979).

| Choice | Effect | Source |
|---|---|---|
| Keep my copy | the session continues on its own copy; the register gets the event `template_kept`; the notice stays away until the template changes again | D-0954 |
| Start a new session on the new template | asks first (names the old session and its audit steps); the old session is KEPT unchanged; the template is run as it is now in a new session with no steps; no data is carried over; the user chooses data | D-1028 (delete part replaced), D-1061, D-1057, D-1058 |

The notice says which parts differ in plain words ("the data tables", "the joined tables"); the internal key of each part (`data_schemas`, `joins`) is in a closed fold of the notice, "Internal names", that the user can open (D-1705, item 314; the fold title is PROVISIONAL; `template_notice.internal_names`, `theme.css` section 46).

"Keep my copy" is recorded as ONE event; the notice is hidden while the key of the latest `template_kept` equals the template's content hash now, and a second edit brings it back (an edit back to earlier content too, unless that is the content kept last). Choosing it twice adds no second event. The click acts on the notice as drawn: if the template changed again since, nothing is recorded and the user is told, so a choice is never recorded against a template the user has not seen (PROVISIONAL). The "day" in the notice is the latest modification time of the files the template is made of (the file and every file it includes), as `YYYY-MM-DD` in local time; nothing in the app records when it saw the change (PROVISIONAL). A template that no longer passes its gate or cannot be read says so and offers only "Keep my copy" (recorded against a key made of its problem text and its file bytes). The app does not watch the file; the check runs when a template is chosen, after a return from another recipe, and when HOME is drawn again. Template versioning (`info.version` in the identity) is decided and not built (D-1029).

### 4.2 The guide of the template travels with the copy

Decided in D-1634 and D-1662; built 2026-12-20 (RECIPE-GUIDE-BUILD). What the user reads of it: `spaces/HOME.md` section 3, "The guide of the recipe".

- **Copied with the recipe.** When the copy of the template is made, its guide (`<template id>_guide.md`) is written beside it, byte for byte (`recipe_copy.keep`). A session zip and the session part of a bundle hold it because they hold the folder; an import and a Restore bring it back. A guide under the old name is told and not read (`spaces/HOME.md` section 3).
- **It changes no result**, so it is no part of the copy's hash, the recipe key or the match of two sessions, and it never stops anything. A guide that cannot be read or written is not kept, and `recipe_copy.guide.reason` in the register says why.
- **Which guide is shown** (`recipe_copy.guide_for`): the session's own. When the session holds none (it is older than the guides, or the template had none when the copy was made), the one beside the template now, with the sentence that it may describe another version (D-1662). When the file in the folder is not the one the register recorded, or is gone, the page says so.
- **Only the fixed name in the session's folder is read**, never a path written in the register; a link that leaves the folder is not followed.
- **A change of the guide alone** is not a change of the template: no notice of section 4.1, and the session keeps the guide it has.
- **The recipe has another guide now** (item 636, decided; built 2026-12-26; words PROVISIONAL). The CONTENT of the template's guide is compared with the session's (`recipe_copy.newer_guide`), never a date; a difference in line ends only is not another guide. The line does not replace the other lines under the button (notes about the guide, no guide): both are shown. The line under "?Recipe guide" says it and the page holds the other text in a fold, read by the same safe reader, with the recipe version it was written for when that is another one than the session runs; nothing is written and an export holds the session's own guide. The word is "newer" for a session made here and "different" for an imported one (the register has the event `imported`) or a guide changed in the session's folder. A session with no guide of its own already shows the current one, so only the line says it. A template that has no guide now gives no notice. When the notice of section 4.1 stands, it says the guide changed too and the line stays quiet: one notice. Tests: `app/tests/test_recipe_guide_newer.py`.

## 5. Data in a session

### 5.1 The recipe holds no data path (W5)

A recipe names no data file (D-0967). `source.type` stays and gives the format (D-1000). There is no hidden fallback on a path (D-0968). Whether two tables read the same file is decided by the content of the files, never a path (D-0969, D-1054: an exact hash). Every table has a file, and a header-only file is valid (D-0970). A table with no file waits and is named (D-0764). Where there are no sessions (a script, a test of the engine, BLUEPRINT's check, the Gallery) the example-data file is read (D-1052).

### 5.2 Choosing a template loads nothing (D-1057, D-1058)

Choosing a template never opens a session and loads no data. The sessions of the template are listed, each with "Continue this session", and one button for a new session: "Start a new session with data I choose" where data can be uploaded; "Start a new session" where it cannot and the template has example data; no button where there is neither (items 594, words PROVISIONAL). A session made from example data whose files differ, by content, from the files listed now is marked "Made with earlier example data" (item 595, words PROVISIONAL; `example_data_use.made_on_earlier_example`; an uploaded file is never compared). HOME never reopens a session by itself (D-0950; D-0735 and D-0723 are overtaken). See section 9. A template with no example-data file (the cgMLST pair template `cgmlst_hamming`) shows its tables waiting for their files until the user uploads or chooses data (D-0764; D-1057).

### 5.3 Uploads (Data Import)

- An accepted Apply copies every file into the intake folder (all or none), then into the session folder. The user's own file and the recipe's data file are never written (D-0720, D-0746).
- The check is the ingestion's own read of the whole file; the format comes from `source.type`; tables that read one file are told by content (D-0969, D-1000).
- Upload of other main data is a new session on the original recipe, with a dialog before Apply (S8; the dialog words are PROVISIONAL and no decision names a dialog). A metadata-only Apply is an update of the same session (section 6).
- After the copies are kept, the panel drops what the app kept for every table that now reads a copy (its stored anchor and cached table) and raises a refresh trigger, so that HOME reads the copy and its sync records the upload in the session (`stored`, `copy_path`, the uploaded name, event `data_kept`). The stored tables are keyed on content (ADR-089), so the same bytes give the same key wherever they are read from.
- A refused file shows its own reasons and writes nothing. HOME's rules on top of the shared file check are in HOME's document.

### 5.4 Example data (W4b)

A template may have an example-data file `<template id>.data.yaml`: `recipe_id` and per table a file path with an optional comment (D-1022). Its paths start at the recipe's own folder, may go up with `..`, be absolute or start with `~` (D-1148, D-1225). In HOME a template is read only from the session. Before the first run on the example data HOME asks "Replace it or continue" (D-0967, D-1022): "Continue" copies each listed file into the session (`source: example`, the listed path recorded); a listed file that is missing is named and nothing is imported for its table (D-0764). A listed path is recorded per table (D-1056, DECIDED option b); the recorded path is `original_path` (section 3.1). This holds too for a table that reads the metadata's file: the register keeps its own name and path (`metadata_versions[].table_files`); a register made before that key shows the metadata's path. After "Replace it", or after a partial upload, the example data is not offered again for the tables still without a file while the template stays chosen; another template chosen clears that (PROVISIONAL). The question is not asked while sessions of the template are listed (D-1058); a session found that read its files at their place (made before W4b) is not followed: "Continue" copies the same bytes in and the session records them as its own. A new page never reads a session's copies by itself. The question is asked when the user starts a new session (D-1058). A pipeline deployment and a bundle import are not offered example data.

### 5.5 Pipeline data (W6)

A pipeline writes one file of the same form as an example-data file, and the deployment names it in the setting `pipeline_data`. The variable `SPARMVET_PIPELINE_DATA` overrides it for one run (D-0974, D-0976, D-1007). In such a deployment HOME reads every recipe only from the session (D-0968). It asks no question (the builder's reading of D-0974, "without user interaction", PROVISIONAL). When HOME shows the recipe the file is for and the view holds no file of it, the listed files are copied into the session, **all or none** (D-1049). A session already made on exactly these files is followed and not duplicated; the file is read when HOME opens the recipe and is not watched, so a pipeline that writes it later needs a reload of the page. The setting together with `data_lookup` is refused at start (PROVISIONAL). If the file is not there, names another recipe, a listed file is missing, or a table has no file in it, nothing is imported and the theater says why. The export names such a table "delivered by the pipeline". The lookup by table name (`data_lookup`) is removed (D-0968). The base folder of a pipeline file's relative paths is the project root for the demo (D-1048: the deployment's `project_root`; without one the folder the app is started from); see "Other settled points" at the end of this page (it waits for the Galaxy study).

### 5.6 Bundle data

An imported bundle becomes its own session: see section 10.4.

## 6. The metadata inside a session

Decided in D-0713 to D-0715, D-0985 to D-0987, D-1017 to D-1021, with D-0763 (a wrong file is refused as a file) and D-0775, D-0828 (a metadata file does not repeat an entity id). Built in S7 and the second round.

- **The set of ids.** The set of a session is the ids of its main tables plus the ids of the metadata it reads now (as read) (D-0985). A new id refuses the file and names it (D-0986). An id that only the earlier metadata held, and the new file leaves out, refuses it too (PROVISIONAL reading). An id of the main data that the file does not describe is accepted, and the result says the metadata is **NOT complete** (D-0714). The rule applies to an update only. A recipe whose metadata marks no column as the id (`is_entity_id`) is refused (S13, D-1878), so no upload goes unchecked for that reason. Where no data table names an id column and no metadata is in use, there is no set of ids yet: the linking column is compared instead (D-1912, `spaces/HOME.md` section 16). Ids that cannot be read refuse the file. The first metadata of a session is checked the same way (D-1019).
- **A version.** The new file is a new version `m<n>` and the event `metadata_update` is written, with the session and its audit kept. A file of the same bytes as an earlier version makes that version current again (everything is re-run and recorded). An upload of the bytes the session reads now is refused and writes nothing (D-1020, D-1021).
- **Never silent** (D-1017): every change of the metadata writes the event with `why` and the tables rebuilt, HOME tells it in one plain line, and the audit log gets `metadata_changed`.
- **Steps are applied again** (D-0715, D-1019). Every committed step is tried again in the order added, with the engine of Try, on top of the steps before it that run. A step records its new rows, the rows before and the distinct sample ids that lost all their rows at its place (`remeasured`: `rows_before`, `rows_after`, `samples_removed`, `samples_note`; D-1338: the steps count as applied anew, both counts are measured on the data now read against what the original recipe gives at the place, never against the previous upload; a column drop has no samples), or it is **set aside** with the reason (red, never applied, tried again at the next update). The register event `steps_reapplied` and the audit-log record of the same name are written. Nothing blocks.
- **Shown in both places** (D-0987): the step card and the result block of Data Import (screen words are in HOME's document).
- **Export.** The export lists the steps set aside, counts their places as set aside in the coverage of a decision (a partial decision), and gives the rows measured again.
- **No "update to the current recipe"** (D-0958). A preview of the update like Try is later (D-0715).

## 7. The audit inside a session

- **Saves.** Only steps added with a reason are saved. A save is written at each Add and at each removal. There is no save on a panel switch (D-0302, D-0680, D-0817). A trial is never saved or recorded (D-0837, D-0327). A save is `audits/<audit id>/audit_<time>.json` (D-0823) with `session_id`, `audit_id`, the one flat list of steps (each with its place), the seed pins, the notification log, a hash of the steps, `main_data_hash`, the recipe hash, `metadata_version`, `metadata_sha256`, `versions` and the time.
- **Steps cannot mix across datasets** (D-0711, D-0712). Every write goes by the register id and audit id. No function turns a recipe hash and a data hash into a destination. When the data on disk change, the view is on another session and the steps of the earlier session are set aside under its id; they come back when the user returns to that session and recipe (D-0814).
- **A restore is always the user's act** (D-0950).
- **One audit on screen**, shown as "Audit of <label>" unless it has its own name (D-0728). Restore and Delete are per session (D-0944).
- **What a step looks like and how it is written** (the audit entry, places, reasons) is the audit design and HOME's document.
- **Audit folder inside the session** is decided (D-0319, D-0340, D-0422, D-0423) and NOT built: see "Built differs" in section 16 (task AUDIT-FOLDER-WARNING-AND-DOCS).

## 8. Restore and its refusals

Restore reads the register and its newest save. The user always presses Restore (D-0950). A refusal applies nothing and is recorded as the event `restore` with its plain reason. Every check below is made before anything of the view is switched, also for a session of another recipe, so a refused Restore leaves HOME as it was: the same recipe, mode, audit steps and table (RESTORE-REFUSAL-LEAVES-VIEW, as the imports of ADR-108; PROVISIONAL). One case is outside this: an error of the app in composing the plans of the session's recipe (`PlanComposerBug`), which can only be found once the recipe is open.

| Case | Result | Source |
|---|---|---|
| A session of another recipe (listed in the deployment or not, another recipe open or none) | NOT refused: the Restore runs the session on its own copy; the selector moves to the session's recipe (a listed recipe stays a template, the view runs the session's copy of it; an unlisted one is listed in this view only, D-1252). Everything is in the session; the recipes in the list are templates; people without the recipe can verify results. The same for the import of a bundle or a session zip: the import never looks at the list, and its Restore goes this way. A register that names no recipe is refused (it cannot be placed). Words PROVISIONAL | Eve 2026-12-21 (small choice 6); retires the first half of D-0317 (D-1696; the second half was replaced by D-0712); extends D-1252 |
| A session made on other main data (a warning that lets the user go on is not kept: D-0716; the hash the register recorded, recomputed from its recorded per-file hashes, against the data now on disk) | refused; the message names each table that differs, file name and date first, short hash after | D-0711, D-0712 (built in S1) |
| The newest save made with another app, polars or plotnine version, or no versions recorded | refused; the user deletes the session | D-0956, D-0961, D-0962, D-0963, D-1026 (built in W1) |
| The session's copy is gone, changed outside the app, not carried by a zip, or the newest save was not made on it | refused | D-0960, D-1032, D-0980 |
| The session's copy of its template fails the recipe check with the profile `audit` (a rule broken inside a copy whose recorded hashes still match: an audit step with no reason, a step that is not canonical, the removed `audit_steps` key; D-1294's order of the steps once its check is built) | refused with one plain line that names the first problem of the checker; nothing applied, the view and the saved state stay as they were; the event `restore` records it (PROVISIONAL words: "The session's copy of its template does not pass the recipe check, so the session was not restored and nothing was changed. First problem: ...") | D-1313 (refines D-1296, D-1294, D-1290); built, task SESSION-COPY-CHECK-AT-RESTORE-IMPORT |
| A data copy gone or changed outside the app | refused, naming the uploaded file and its date | D-0744 |
| A save with another main data hash or none | refused | D-0711 (S1 review) |
| A save whose audit steps (with the Reshuffle seed pins) do not match their recorded hash, or that has no hash (no exception for older files). The files of a session are not to be edited by hand. Also refused at the import of a session zip (every save of the zip), before anything is written | refused; plain line, nothing applied or written | D-1296, D-1330; built: `session_manager.steps_hash_refusal` |
| A session that holds no copy of its data (made before W4b, or seeded by a test) | refused with "its data could not be compared with the data now loaded"; nothing applied. "Made on other data" is told only for tables read at their usual place (a deployment with no sessions per table) | built W4b/W4a; state after W5 not checked |
| A different metadata file | allowed with a notice; steps applied again | D-0713, D-0715 |
| A session whose template is not in this deployment (imported) | (the same path as every session of another recipe since 2026-12-21, row "A session of another recipe") Restore runs on the session's own copy and says the template is not in this deployment (built 2026-12-12; the view lists the recipe as running only on the session's copy; not refused for the missing template, every other check still refuses; PROVISIONAL words) | D-1252 (refines D-1053, D-0954); task RESTORE-IMPORTED-OWN-COPY |

After a Restore the view is on the restored session, so the next save goes there. The view is switched to the session's data only when the Restore goes through. Versions are recorded in the register and in every save, and the git commit is recorded and never compared (D-0961). The refusal is one plain line that names both versions (`session_version_refusal`); the same version refusal holds when a zip is imported and when a stored session of another version would be reopened (W8).

## 9. The session list per template, the panel, the label

- **The list** (D-1057, D-1058). The sessions of the chosen template are listed, never opened by themselves. Each has "Continue this session" (its data, its own copy of the template, its audit); one button starts a new, empty session with data the user chooses (also the same data). A session made on an older template version says so. Sessions that cannot be opened (another version or an older format) are counted in one line and shown in the session panel. The choice to start a new session holds while the template stays chosen, and the data choice of one template is not kept when another is chosen (D-1059, PROVISIONAL). It also ends when the session the view is on is deleted, so the remaining sessions are listed again (D-1058; the agent's reading, PROVISIONAL). "The example data was copied into this session" is said only when HOME opens or makes a session for these files (`session_choice.opens_no_session`).
- **The panel** shows one card per session: the label, the data names and dates, the metadata version, the audit (steps and saves), last used, and the size (S3). A session is one line of the list and one card; per-audit actions are not built (D-0944).
- **The default label** (Eve 2026-12-23, D-1707, D-1708; it replaces the form of 2026-12-21; words PROVISIONAL) is built when the register is made, by ONE function (`session_register.default_label`): "recipe name (session date)". The date is the day the session was made (the first ten characters of `created_at`), never the date of a data file. No file name is in the label: a template asks for its data by a standard scheme, so the file name tells the user nothing. The files, each with its date, and their hashes stay in the register, on the session card (the Data line) and in the tooltip of the label (`label_tooltip`); a message about a changed file still names the file and its date first (decision 10, D-0728). The long form "recipe name, date, N files" and its threshold `LABEL_LONG_FORM_CHARS` are removed. The hard cap is `LABEL_MAX` = 120: a longer label is cut in the recipe name, never in its date or its number. The user edits it; an empty label stays empty. Saving a name says so in one line (PROVISIONAL).
- **Labels are made different** (D-1709, the coordinator's proposal, PROVISIONAL until Eve decides): when a new session would get a label that another session of the sessions folder already has (any recipe), it gets " (2)", " (3)" and so on, the first number that is free (`default_label(..., taken)`, the taken labels are `session_register.labels_under`, read once when the register is made). The label is STORED when the session is made, so an existing label never changes by itself: deleting a session renumbers nobody (the next new session may take the number it left free), and an old session keeps the label it was stored with. An IMPORT follows the same rule (a bundle or a session zip, and the copy kept beside an existing session): its own label text is kept unless it equals the label of a session already stored, then it gets " (2)", " (3)" (`session_register.unique_label`, the same numbering, applied in `session_import._make_label_unique` before the session is moved into place; the session an import replaces is not counted). A label the user TYPES that another session has (any recipe of the sessions folder; the scope is PROVISIONAL) gets " (2)" or the next free number, the box shows the stored name, and the app says "Name saved as 'My run (2)': another session has this name." (D-1764; `SessionManager.set_session_label`; words PROVISIONAL). Labels that are already equal are not renamed. Numbers freed by a deleted session can be taken again, so a label is not an identifier: the session id and the data hash are.
- **The same recipe on the same data finds the session the view is on**, or the only one there is. With several and none said (`DuplicateSessions`) the app opens none by itself and says to continue one from the list (D-0723, changed by D-1062, D-1339 and item 633).
- **Waiting for the choice of a session** (built; words PROVISIONAL). With several stored sessions on the data and none said, the recipe is in ONE state of the run: HOME asks the sessions once, and while the state lasts nothing is copied or opened and no output asks again (before, every output did, and the page stayed busy for minutes). The page says "Choose a session": "Several stored sessions hold this data. Continue one in the list, or start a new one. The app does not choose between them." It is not the heading of a recipe that cannot be used. When some of the sessions are identical the alert names them in one more sentence, and the session panel line says it in the same words (D-1339; `session_manager.identical_words`). The state ends by name: Continue or Restore, Start new, another choice of recipe, a new name of a session, a run forgotten (recheck), other files for the session, an import, a change of the recipe file on disk, a change of session, a click on a row that is gone. A session deleted or added in another window is not watched: a click on a row that is gone says so and the list is read again. No cover over the page. The list is shown the whole time it waits, also after "Start a new session" was used earlier for the template. With session management off there is no list: HOME says to ask the person who runs the app. While it lasts Data Import lists the loaded files by their names, or says "The data are loaded; choose a session to see the files." when no name is known. `app/modules/orchestrator.py` (`recipe_file`, `awaiting_choice`, `end_choice_wait`); `app/tests/test_session_choice_wait.py`.
- **Duplicate rule (D-1325, 2026-12-13; changes D-0743, refines D-1062):** a duplicate is the same recipe, the same main data AND the same audit steps; the IMPORT refuses it and names the stored session; since D-1339 (2026-12-15) there is no check at save and an identical session that arises otherwise STAYS (see below). Differing audit steps on the same recipe and data can be kept both. The session list shows who last changed a session and when. Old wording: `git show 1582817ac:.claude/outdated/design/session_duplicate_rule_2026-12-13.md`. **Built (SESSION-DUPLICATE-BY-AUDIT-STEPS):** the import compares the steps (`session_import._stored_duplicate`) and the session list carries the same checksum (`SessionManager.steps_hash_of_save`, the one function, `utils.table_keys.audit_steps_hash`); the list and the choice list say "Last changed <time>, by <who>" (`session_register.last_change`; `who` is the `who` of the newest event of the register, "not recorded" because the app has no user identity yet; words PROVISIONAL). **Several sessions on one recipe, content and data (D-1339, 2026-12-15; it changes D-1325 and D-0999 in part; words PROVISIONAL):** identical sessions (the same steps too) are treated like those with other steps: all are kept and listed, a fresh load opens none of them (D-1057, D-1058) and the line says to continue one from the list; nobody is asked to delete one. The app SAYS they are identical: the card of each says "Same as session <label> (id ...): same recipe, data and audit steps. You can continue either one." and the load line adds "Identical (same recipe, data and audit steps): ..." (`session_manager.identical_sessions`, `SessionManager._refuse_several`). A Restore of either opens that one and it stays the open one at the next sync (`find_session(..., prefer=<open session id>)`, called by `home_theater` before `ensure_register`). Tests: `app/tests/test_session_identical_keep_both.py`, `app/tests/test_several_sessions_notice_browser.py`.
- **Reopening notice** (S1, PROVISIONAL): a session found with saved steps says its steps are not applied until the user restores them.

## 10. Export and import

### 10.1 The session zip

The zip IS the session folder (D-0981, D-1023, D-1034). It carries the register, all saves, the session's copy of its template, its data copies and a copy of each of the two logs, `<session id>/<session id>.id_log.yaml` (D-0983) and `<session id>/<session id>.audit_log.jsonl` (D-1318). The logs in the app folder stay their place. The session zip and the session part of an export bundle are written by ONE writer, `app/modules/session_part.py` (`write_session_part`, through `SessionManager`): the files of the session folder byte for byte, then the two logs (ES-2, D-1317). The bundle's layout is `<bundle>/session/<session id>/`, the session zip's is `<session id>/`; the members are the same.

### 10.2 The import of a zip

The import checks, before anything is written, that every copy the register names is in the zip with its recorded content. A register that names a copy outside the folder is refused. The version refusal of section 8 applies. Limits: the zip size and the unpacked size (500 MB and 2 GB as decided, D-0971 to D-0973); the export warns, and never blocks, when the zip it made is over 500 MB (D-1004). A zip with the same recipe, the same main data AND the same audit steps as a stored session is refused with a plain line naming the stored session: use it, or delete it and import again (D-1325, which refines D-0743 and D-1062); a zip that differs in its audit steps is no duplicate and both can be kept. A zip of the same key but other data asks replace, keep both or cancel. Before anything is written the session's copy of its template in the zip is judged by the recipe check with the profile `audit`; a copy that fails refuses the whole zip with the same plain line as the Restore ("... so the session was not imported and nothing was changed"; D-1313; PROVISIONAL words). There is ONE reader for every import, a session zip or an export bundle (`session_import.py`, section 10.4); the check of the copy with the profile `audit` runs on the copy in the session part in both cases. The working copy that the app makes from a checked template at the start of an analysis is not checked again: the template passed the gate, and the app writes no audit step into it (D-1313 names Restore and Import). The event `imported` is written; an imported session restores with no upload (W4a).

### 10.3 The export bundle and the session

The bundle's `effective_run.yaml` carries a block `session` (session id, audit id, metadata version, events so far, the versions), a block `session_part` (the folder `session/<session id>` and whether it was built at export) and the `fingerprints` of every file (D-1324). When the session was built at export, `session_part` also holds `recipe_sha256` and `main_data_hash` of that session. The session part of a bundle is the session as it was SAVED: the export is refused when the newest save's audit steps differ from the steps the view shows (`session_part.steps_check`, C4); when no session was saved the part is built in a temporary place at export and removed afterwards (D-1321). The bundle's other file records and layout are the export document's concern (`export_specification.md`).

### 10.4 A bundle as a session (D-1053, built 2026-12-06)

An export bundle holds the session part (`session/<session id>/`), so importing it is importing a session: `app/modules/session_import.py` (`import_zip`) is the one reader for the session zip of the Session panel and the bundle of the Reproducibility bundle panel (ES-3, D-1317); each control hands it the file with the kind it accepts (`expect`): a zip of the other kind is refused with the panel and button to use, before anything is written (D-1342). The imported session is written into `SPARMVET-VIZ_APP/sessions/` all or nothing, with the event `imported`; for a bundle the event also holds `from_export` (the bundle folder name) and `export_run` (`effective_run_sha256`, `recipe_sha256`, `data_batch_hash`, `audit_steps_sha256` of the run record; field names PROVISIONAL). Nothing is written into the templates folder. The bundle checks (row 9: the session part is the one the results were made from; the output fingerprints of `effective_run.yaml`) refuse the import, they do not only inform. The import event holds no `legs` field and no event `bundle_imported` is written (the constant `EVENT_BUNDLE_IMPORTED` is removed). The audit log of the session is carried and continued with one record `imported` (section 12). The same recipe, data and audit steps already stored are refused as a duplicate (D-1325). The `imports` folder and the `imports_dir` reading of the orchestrator are removed: the bundle's data are the session's own copies (BUNDLE-IMPORT-GAPS, built 2026-12-12); data left in an `imports/` folder by earlier imports is not read.

## 11. Deletion, retention, growth, the index

- **Deletion.** "Delete All" does the same for every session. Deleting a session deletes its folder: register, saves, copy of the template and data copies. It also deletes its audit log and its id log. Exports made before keep their own copy (D-0683, D-0982, D-1034). The confirmation names how many data files and their size, and says the template file itself is not touched (D-1036 point 6; PROVISIONAL, agent line). No other session loses a file. A page that still shows the deleted session writes nothing for it (no save, no log line, no id log, no session zip) and says it was deleted; the Export bundle of its figures is still made, from a session built at export (D-1321). "Deleted" is said only when the sessions folder itself is there: when it cannot be reached the page says that, writes nothing, and a change that needs a log line waits with "Try again" (words PROVISIONAL). A view that read a deleted copy has no file for that table: the table waits and is named, with a notice (D-0968, D-0764); the recipe's own data is not read in its place. The delete asks for a confirmation (D-0378). When the deleted session is the one the view is on, its steps are cleared with it and one notice says so.
- **Growth warning.** One level only (D-1015, D-1172). The app warns when the app folder passes **10 GB** or there are more than **20 sessions**. Both limits are set in the deployment file block `session_growth:` (`folder_limit_gb`, `sessions_limit`; names PROVISIONAL); a wrong value or an unknown key stops the app at start. The folder is measured as it is on disk, duplicates included (D-1036 point 7; PROVISIONAL, agent line). It warns only: nothing is blocked or deleted (D-1648, D-0994, D-0997, D-1172). A sentence "N sessions not used for 6 months use Y" shows above 100 MB and never raises the warning. It is built in the session panel; the line at start and in the Export panel is not built.
- **No tag on an earlier session whose data was changed by hand** (D-0825, D-0826, D-1173). The user's own hand-made changes are the user's responsibility.
- **The index.** `sessions/index.json` holds a summary per session (revision, recipe id, main data hash, label, last used, metadata version, size) for the cards and the growth warning. It is never the truth: the registers are, and the lookup of a session by recipe and data reads the registers, not the index (D-0949). A missing, corrupt, not-a-mapping or other-format index is rebuilt from the registers; an entry is reused only when its revision matches the register's (built in S3). An index that cannot be written gives one plain line and the in-memory answer is still right.
- **The maintenance panel** (a sortable list, multi-select delete) is later (S11, D-0944).

## 12. The id log and the audit log per session

- **Id log** (D-0748, D-0582 to D-0585 for its content; built in S9). One file per session, `logs/id_logs/<session id>.id_log.yaml`. One entry per state of recipe and data (a new data file or metadata version is a new entry); the same state again adds nothing. The click "I have read this" is an entry of the same file and holds for that session only. The export reads the log of the session the view is on and adds the entry of the export. Older per-recipe logs are not read or deleted. Deleting a session deletes its id log (D-0982); the zip carries a copy (D-0983).
- **Audit log** (D-0679 to D-0689, D-0748, D-0894). One history file per session, `logs/audit_logs/<session id>.audit_log.jsonl`, a record for each event of a closed list, with a chain of hashes. Who is the initials typed once per session, not checked (D-0677). A log that cannot be written never stops a step. A size warning never cuts or blocks. **Carried and continued at import (ES-4, D-1318, built):** the session part of an export and the session zip hold a full copy of the log (`<session id>.audit_log.jsonl`); the import (`session_import.py`, row 13) checks its hash chain before any write (a broken chain refuses the whole import with one plain line), restores it in the app folder under the stored key and adds ONE record of the new kind `imported` (`from_session_id`, `from_export`, `export_run`, `carried_records`, `carried_last_hash`; PROVISIONAL names) whose chain links to the carried log. A zip with no log copy (an older session zip) is imported with no log made up. Deleting the session deletes the restored log.
- Both logs are in the app folder, not inside the session folder; the older text that placed the id log inside the session folder is replaced by D-0748 and D-0894.

## 13. Versions

The app records its version (read from `pyproject.toml`), the polars and plotnine versions and the git commit when the register is made and in every save. Only the first three are compared, and a mismatch or a missing record refuses the Restore, the zip import and the reopening of a stored session. The user deletes a refused session (D-0956, D-0961, D-0962, D-0963, D-1026; built in W1, W8).

## 14. BLUEPRINT sessions

BLUEPRINT uses the same verbs as HOME: new, rename, restore, export, import, delete (D-1025, D-1142). Its sessions live in `SPARMVET-VIZ_APP/blueprint/sessions/<id>/`, separate from HOME's recipe folder. The app refuses to start when the BLUEPRINT folder is inside HOME's recipe folder (D-1144; built, BP-S12c). BLUEPRINT's own code writes them. A session zip import goes to a new session with SHA-256 checks. D-1144 (DECIDED) says each change can be written at once and that the cost is to be evaluated. The round-2 design measured about 210 ms per write and proposes writing when a field is committed, not on every key; the cost was measured (about 170 to 210 ms per change, BP-S12) and meets D-1144; how the screen sends changes is a screen detail (agent-only, section "Agent readings that need no decision"). The edit journal, undo and text-edit details belong to the BLUEPRINT document. Development of BLUEPRINT is deferred (D-0896, D-1104).

## 15. Who writes what

| Concern | Module |
|---|---|
| The register, the lookup, the index | `session_register.py`; `SessionManager` (`session_manager.py`, its `root` and `folder_of`) |
| The copies and intake | `session_data.py` |
| The flat copy and the opener | `flat_recipe.py`, `recipe_copy.py` (`RecipeRun`, `CopyOpener`) |
| The app folder | `app_root.py`; the bootloader's `get_app_folder` |
| Growth limits | `session_growth.py` |
| Versions | `app_versions.py` |
| Metadata update and steps again | `metadata_update.py`, `metadata_update_handlers.py` |
| The session panel and the list | `session_handlers.py`, `session_list_handlers.py`, `session_choice.py` |
| Example and pipeline data | `example_data_use.py`, `pipeline_data.py`, `pipeline_data_handlers.py` |
| The id log, the audit log | `id_log.py`, `id_check_run.py`; `audit_log.py`, `audit_log_use.py` |
| The session part of a zip (one writer for the export bundle and the session zip), the steps check of an export | `session_part.py` (`write_session_part`, `steps_check`, `build_temporary_session`) |
| Import of a session zip or an export bundle as a session | `session_import.py` (one reader, all checks before any write; the audit log carried) |
| The Export panel and the bundle | `export_handlers.py` |

A reader never builds a session folder path itself: it asks `SessionManager.folder_of`, and the file a view runs comes from `DataOrchestrator.recipe_file` (`test_recipe_file_authority.py`). Every reader of the data asks `locate_dataset_file`. These module names are as the sources state them; their code was not read in this consolidation.

**A session open twice (item 665).** Problem: a second tab saved its older list over the first tab's step, without a word. It protects: no step is lost unseen. One `SessionManager` per page holds what that page loaded of each session: the current audit, its newest save and the metadata version (`session_register.change_token`; no clock, no new field in the register, so older sessions need nothing). The check and the write are one action under one operating system lock (`save_lock`, the file `sessions/.save.lock`); the writers `write_t3_ghost` and the metadata change of `ensure_register` raise `SessionChangedElsewhere` and write nothing. Before that, the bin, "Confirm and add", the Reshuffle pin and its removal, a metadata update and both exports ask (`app/modules/changed_elsewhere.py`) and offer "Load the newest state" (a Restore of the newest save with the metadata the session holds now; a step being tried is tried again). A name, an event and a record of use do not count as a change. A page that never loaded the saved steps of a session (opened later, or reloaded) does not save over them either: `not_loaded` counts the steps and pinned seeds of the newest save, the writer refuses, and the first change asks "Load the newest state" or "Start a new session" (exports and the opening ask nothing; a save holding only seed pins asks too). The newest save is the one the register names last, not the one with the latest file name. After the page's own "Replace" import the message names the replacement. The delete questions say when a session holds work this page does not know; delete itself is not refused. The lock file is opened for reading when another user's copy of it may not be written. A file system without locks: the save goes on after the check of the newest state, without waiting, and the person is told once. Not covered: a folder on a network drive shared by several computers, where the lock holds only if the file system passes locks on; a save by a second copy of the app between the question and the write of one long action (Confirm and add, a metadata update), where the step is in the view and the audit log but not saved and the warning says so.

## 16. Build state

| Slice | What | State |
|---|---|---|
| S1 | register core, link, steps cannot mix, label, who | built |
| S2 | app folder, build at start, `cache` key removed | built |
| S3 | index, cards, growth warning in the panel | built (start and Export lines not built) |
| S4 | records of the data, events | built |
| S5 | the store | built, replaced by W4a |
| S6, S6b | the recipe snapshot | built, replaced by W2 |
| S7 | metadata update | built |
| S8 | upload of other main data (dialog) | built, words PROVISIONAL |
| S9 | id log per session | built |
| S10 | export, import, bundle | built, zip then reworked by W4a |
| S11 | maintenance panel | later |
| S12 | removal of what the register replaced, records | not complete |
| W1 | app version, version refusal | built |
| W2 | flat copy of the template | built |
| W4a | sandbox folder | built |
| W4b | example data | built |
| W5 | no data path in a recipe | built |
| W6 | pipeline data | built |
| W7 | changed-template notice | built |
| W8 | version refusal at import and reopen | built |
| (D-1053) | bundle as a session | built 2026-12-06 |
| ES-1 | audit steps that do not match their checksum are refused at Restore and at the session zip import (D-1296) | built (merged 08fc04c5) |
| ES-2, ES-3 | one writer of the session part; every bundle holds `session/<id>/`; one reader for every import; the bundle importer removed (ADR-108, D-1315, D-1317, D-1321, D-1324) | built (merged 74733ffc) |
| ES-4 | the audit log carried and continued at import, event `imported` (D-1318) | built (merged 45f4430c) |
| ES-5 | README, report and `audit_steps.yaml` list what, where, why, rows and samples removed, plots and date per step (D-1320, D-1335) | built (merged 84f40111) |
| ES-6 | the audit recipe writer, the baked steps and seeds, the report template and the bundle importer tests removed | built (merged eed35ace) |

Not built, stated by the sources: the audit folder with a warning file inside the session (D-0319, D-0340, D-0422, D-0423; **Built differs**, task AUDIT-FOLDER-WARNING-AND-DOCS: the saves are in `audits/`, no `audit/` folder exists); the data growth lines at start and in Export; template versioning (D-1029); the export writing `<id>_audit.data.yaml` is closed: nothing to write, no audited recipe file exists (D-1051, D-1292, D-1311); the maintenance panel. D-1252 is decided and its build state was not checked.

## 17. Other things the app writes in its folder

Kept here until a deployment document exists. Recipes written by the app (a bundle import before 2026-12-06, a recipe upload, BLUEPRINT edits and "new recipe"; no audit recipe is written, ES-6) go into `recipes/` inside the app folder. The deployment's recipe folder is only read. The app reads recipes from two places (common and the user's own, marked); on a clash the user's own wins and is marked (register decision 13, relayed 2026-11-28; designed in task OWN-RECIPES-TWO-PLACES, not here). The unused `cache` key was removed (D-0731).

Facts listed in the S2 survey, not designed here: writes outside the user data folder exist (Data Import before W4a, the recipe upload, BLUEPRINT edits and its "new recipe" at a path relative to the working directory, the agent sessions under the project root, the Gallery index). They are open for the study of the deployment document and the BLUEPRINT document; the survey is `WHERE_THE_APP_WRITES.md` in the S2 records (git history). The folders a user's directory held before 2026-11-28 (`anchors/`, `_sessions/`, `audit_anchors/`, `_id_logs/`, `_imports/`, `_blueprint_drafts/`) are not read, moved or deleted (no migration).

## 18. What HOME shows (pointer)

HOME's screen is in the HOME document and in `home_audit_what_is_true_now.md`: the Session panel and cards, the list "Sessions of this template", the notice of a changed template, the notice of example data, the line "This session runs on its copy of the template", the Data Import result block, the id warning, and the result lines of the panels. This document does not copy their words.

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `ui_implementation_contract.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- Each session lives under {app folder}/sessions/{session_id}/ (session_ (rules line 192): `{app folder}/sessions/{session_id}/`
- T3 Ghost (audit_{timestamp}.json) — written on every Add to audit pipe (rules line 198): `audit_{timestamp}.json`
- Export Active Session (.zip) (rules line 204): `sessions/{session_id}/`
- All files or none (rules line 346): `SessionManager.ensure_register`, `data/<hash of its content><suffix>`, `data_import_check.same_file_tables`
- 7. After the copies are kept (as built; there is no "Recalculating..." (rules line 349): `data_refresh_trigger`
- "Continue" (rules line 354): `app/tests/test_example_data_session.py`, `example_data_notice_ui`
- All or none (PROVISIONAL) (rules line 356): `app/modules/pipeline_data.resolve_pipeline_data`, `example_data_use.copy_listed`
- The ids (rules line 358): `app/modules/metadata_update.check_id_set`, `data_import_result_ui`, `orchestrator.ids_as_read`, `task/session-s7`
- Optional fields of a node (FLOW-2, 2026-11-27; PROVISIONAL names) (rules line 542): `2026-12-01T09:57:10+01:00`, `libs/utils/src/utils/timestamps.py`
- stable id (rules line 562): `SessionManager.compute_session_key`, `recipe hash[:12] + ":" + data hash[:12]`, `{app folder}/sessions/<session_id>/session.json`
- The register holds (format number 10 since W4a, D-1024; 11 since the `from:` change: the sandbox fo (rules line 566): `audits/<audit id>/t3_<timestamp>.json`, `saved_at`
- Every file carries the format number and every reader compares it: a f (rules line 568): `SessionManager.root`
- HOME keeps home_state["session_id"]: the session the view is on. _sync (rules line 572): `SessionManager.ensure_register`, `audit_session_save.save_audit_session`, `home_state["session_id"]`
- The recipes HOME lists are templates. Choosing one lists its sessions (rules line 576): `recipe_copy.copy_path`
- When the template flattened now has another CONTENT hash than the sess (rules line 580): `#home_template_notice`, `app/tests/test_template_notice.py`, `app/tests/test_template_notice_browser.py`, `template_notice_ui`
- Refused, nothing applied (rules line 584): `scan_t3_ghosts`, `session_metadata_change`
- Session list view (rules line 590): `saved_at`
- Export session (rules line 599): `SPARMVET-VIZ_APP/sessions/{session_id}/`
- Nothing is written into the templates folder (rules line 601): `app/tests/test_session_import_one_reader.py`
- Delete session (rules line 602): `app/tests/test_delete_open_session_steps.py`, `session_handlers.view_after_delete`
- T3 ghost format stores audit_pipeline: [nodes] (written by audit_sessi (rules line 733): `__legacy__`, `audit_pipeline: [nodes]`, `audit_session_save.save_audit_session`

## Open for Eve

Nothing is open on this page (2026-12-12). The three questions that stood here (170, 171, 172) are agent-only or decided and not built; none needs a new decision of Eve (verification `tmpAI/reports/verify_questions_E.md`, sections 4 to 6). No new ledger line was made for them.

### Agent readings that need no decision, and one build difference

| Earlier item | Class | What it rests on |
|---|---|---|
| 170 The nine points of D-1036 | AGENT-ONLY. D-1036 stays a line taken by the agent, PROVISIONAL. Points 1 and 2 (the metadata versions and every register path live inside the session folder, relative to it) follow necessarily from D-1034 (the session folder holds its own copy of every data file) and from D-0981 and D-1023 (the session zip is the folder); no other reading is consistent with those lines. Built: `session_register.py:37, 188-191` (`copy_path`, `metadata_versions`). Point 5 repeats D-0744 and does not conflict with it, so the note in the ledger relation text of D-1036 that says it does is wrong; the correction is owed through task CONSOL-LEDGER-MARKS. | D-1034, D-0981, D-1023, D-0744 (the verification found that points 3 to 9 are backed by lines of hers: D-1054, D-1056, D-1020, D-1021, D-0744, D-1008, D-0994, D-0997, D-1024, D-1045; the words stay PROVISIONAL where section 10 and 11 say so) |
| 171 The `audit/` folder inside the session folder | BUILD DIFFERS (decided, not built). D-0319, D-0340, D-0422 and D-0423 decided an `audit/` folder inside the session folder, with a text file that says not to edit and a warning on screen, explained in the documentation and the help. Built today: the saves are in `audits/` (D-0823), the audit tables are in `audit_tables/` and `audit_trial/` in the app folder (D-1034 keeps the Parquet tables outside the session); no `audit/` folder exists. D-0975, D-0977 and D-1034 do not revoke it. D-0423 says the warning wording is shown to Eve first: keep that step. Task AUDIT-FOLDER-WARNING-AND-DOCS. | D-0319, D-0340, D-0422, D-0423, D-0823, D-1034 |
| 172 When BLUEPRINT writes a change | AGENT-ONLY. D-1144 says each change may be written at once and that the cost is to be evaluated; it was evaluated in the BLUEPRINT sessions slice (BP-S12, `draft_session.py`): one change written at once costs about 210 ms for a main-file edit and about 170 ms for a fragment; undo and redo survive reopening (refused after a hand edit). How the screen sends changes is a detail of the screen (BP-S18). The undo scope stays in the BLUEPRINT document. | D-1144, D-1166; `tmpAI/reports/bp-s12_builder.md` |

### Other settled points (what settles each)

| Earlier question | Settled by |
|---|---|
| Restore on other data: warn and go on, or refuse (D-0317 second half) | D-0716 (that option is not kept), with D-0711 and D-0712: refused. D-0317 is retired (first half replaced by D-1696, second half by D-0712). |
| Base folder of the pipeline data file's relative paths | D-1048 (the project root, for the demo; the Galaxy study later) and D-1225 (no change needed for the pipeline data file now). D-1148 and D-1225 give the base of the example-data file, a different file. Waits for the study. |
| A register made before D-1018 for the demo recipe; a step that cannot run on new values | Registers older than W4a are refused and deleted (D-1024, D-0962). A step that cannot run is set aside by design (D-0715). |
| The delete confirmation words, "the only copy" of a template or file | The question was about the shared store, replaced in full by D-1034. What is left (the words) is decided by her line D-1008 (2026-12-02) decides their content: the words name what goes and say that the template and the user's own files stay. |
| Per-table listed path of shared files | D-1056 decided option b; built (`metadata_versions[].table_files`, section 5.4). |

## Sources consolidated

Checklists, one for each source file, are in `.claude/design/consolidation/sessions/`:

- `session_register.md.md` (the earlier text of this file)
- `session_workspace.md.md`
- `ui_implementation_contract.md.md`
- `rules_ui_dashboard.md.md`
- `HOME.md.md`
- `home_audit_what_is_true_now.md.md`
- `current_limits.md.md`
- `home_guardrails.md.md`
- `design.md.md` (BLUEPRINT round 2, section 6)
- `OPTIONS.md.md` (the study sessions_bring_their_data)
- `architecture_decisions.md.md` (ADR-031, ADR-097, ADR-101)
- `docs_pages.md` (the pages of `docs/`)
