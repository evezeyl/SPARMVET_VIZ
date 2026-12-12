# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Before a question is put to her or called settled, the records are verified across all of them (rule D-1262, 2026-12-12). Conflicting records are shown side by side.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here. An answered item is removed from this file once the ledger has it.
- Sections with no open question are not listed.

**Checked 2026-12-12:** questions 162 to 191 were checked against all records on 2026-12-12. The ones that were revised, settled or need no decision were recorded and removed (see the ledger lines D-1267 to D-1282 and the marks in the "Superseded lines" section of the ledger). Question 161 (Nordic letters, with former 162 and 179) was answered on 2026-12-12 (option A, ledger D-1279) and removed. Question 175 (the form of the audit recipe) was answered on 2026-12-12 (option b, ledger D-1280) and removed. Question 187 (the column headings of the map) was answered on 2026-12-12 (option a, ledger D-1281, with the names of D-1282) and removed. No open question is left.

## Asked, not decided (names and letters, task NORDIC-NAMES-END-TO-END; asked 2026-12-12)

All six are built with the recommendation and marked PROVISIONAL in `.claude/design/recipe_format_spec.md` (the check codes N01 and N02 and the group id) and in `.claude/design/current_limits.md`. Ledger lines checked: D-1279, D-1283, D-1286 (letters everywhere, one form, the portable set of ids).

### 192. The group id: a space or an emoji (OPEN)

D-1286 says a group id may hold only Latin letters (with accents), digits, `_` and `-`. The demo recipe `1_test_data_ST22_dummy` ('Quality Control', 'Cat' with an emoji, 'QA Canaries') and `figshare_integration` ('AMR Integration') write group ids with spaces and emoji. Built today: an existing group id stays free text; only a character no file name can hold (`< > : " / \ | ? *`), a space or dot at the end, a Windows reserved name and a length over the limits are refused. A NEW group id made in BLUEPRINT follows the portable set.
Options:
- (a) Keep it as built: old group ids stay, new ones are portable.
- (b) Enforce the portable set on every group id and rename the ids in the two recipes (and in any session that keys on a group id) after the demo.
- (c) Allow free text for every group id, also the new ones.
What changes for a user: (a) nothing now; (b) the demo recipe and figshare must be edited and an old session may not find its tab; (c) a group id can hold a space on every system.
Recommendation: (a) until after the demo, then (b), because the group id never reaches a file name today and the demo recipe must not change before the demo.
Your answer:

### 193. Table, join and recipe ids: a space, a dot or an emoji are refused (OPEN; an agent addition beyond D-1286)

Check N01 now refuses a table, join, plot or recipe id that holds a character outside the portable set. Before, a table id with a space, a dot or an emoji passed the check. D-1286 names the set, but the refusal as a check on existing recipes is an addition of the build agent. No shipped recipe is refused (scanned).
Options:
- (a) Keep N01 as built.
- (b) Tell it as an advice (the recipe still loads), and refuse only at the places that make a file name.
- (c) Remove N01 for table ids and keep only the letter fix.
What changes for a user: (a) a user recipe that passed before can be refused with the id, the character and the fix; (b) it loads, with a warning, and may fail at export; (c) nothing is refused, so a table id with a slash can reach a folder name.
Recommendation: (a), because an id becomes a file and folder name on every system, and a refusal at the start is cheaper than a failure at export.
Your answer:

### 194. Capitals or the Unicode form only: one id (OPEN)

N02 refuses two ids of one kind (tables and joins together, groups, plots) that differ only by capitals or by the Unicode form of a letter (D-1286: "ids that differ only by capitals count as the same id"). Windows and macOS put such ids in one file.
Options:
- (a) Refuse as built.
- (b) Allow them and let the export give the second one a suffix (`Tab`, `tab_2`; the export does this anyway).
What changes for a user: (a) a recipe with `Tab` and `tab` is refused until one is renamed; (b) it works, with two names that are one on some systems.
Recommendation: (a), as D-1286 reads.
Your answer:

### 195. Two recipe files that are one id stop the app at start (OPEN)

When two files of the recipes folder have names that are one id (`Rec.yaml` and `rec.yaml`, or the same letter in two Unicode forms), the app stops at start with one plain message that names both. A file system that ignores capitals or the Unicode form would keep only one of the two files.
Options:
- (a) Stop at start, as built.
- (b) Start, list the first file, and tell in HOME that the second is not offered.
What changes for a user: (a) the operator fixes the folder before anything runs; (b) the app runs without one recipe, and the user sees a notice.
Recommendation: (a): the recipe id is the file name, and two of them in one id is a mistake of the folder that should not be hidden.
Your answer:

### 196. A hyphen in a table id: the default marker uses an underscore (OPEN)

The default marker column is `<table id>_not_in_original_data`. A table id with a hyphen gave a marker that the check refused (E06: a column name has letters, digits and underscores). Now the app writes the hyphen of the table id as `_` in the default marker only.
Options:
- (a) As built: the marker has `_` where the id has `-`.
- (b) Allow a hyphen in the marker pattern (a column name with a hyphen is awkward in expressions).
- (c) Refuse a hyphen in a table id.
What changes for a user: (a) the column is named `my_table_not_in_original_data` for the table `my-table`; (b) the column keeps the hyphen; (c) such a table id is refused (D-1286 allows a hyphen).
Recommendation: (a).
Your answer:

### 197. The browser token form `X<HEX>X` (OPEN, a build detail)

The id of an element of the page (a plot, a group, a table) is made from the id of the thing with one rule: small ASCII letters, digits and `_` stay; every other character is written `X` + its code in hexadecimal + `X` (an a with ring above is `XE5X`). The user never sees it. It is one to one, has no hyphen (Shiny reads a hyphen as a module separator) and leaves an existing ASCII id as it was. The same function names the nodes of the BLUEPRINT graph and the diagrams of the export.
Options:
- (a) Keep this form.
- (b) Another form (for example a hash of the id; shorter but not readable in a debug view).
What changes for a user: nothing visible in either case.
Recommendation: (a): simplest reversible form, readable by a developer.
Your answer:

## Counts

2026-12-12, after the records pass: open questions 6 (192 to 197, names and letters, asked 2026-12-12). Question 161 (with 162 and 179) was answered on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
