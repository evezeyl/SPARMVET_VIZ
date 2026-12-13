# Questions for Eve

Owner: the coordinator.

**Rules (short).**
- A question is listed here only when the ledger (`.claude/knowledge/decision_ledger.md`) does not answer it. Search the ledger first and name the lines checked.
- Before a question is put to her or called settled, the records are verified across all of them (rule D-1262, 2026-12-12). Conflicting records are shown side by side.
- Only Eve decides. Until she answers, the build goes on with the recommendation, marked PROVISIONAL.
- When Eve is answering, no agent writes in this file. Agents write here only after she says she is done.
- Her answers go to the ledger. They never stay only here. An answered item is removed from this file once the ledger has it.
- Sections with no open question are not listed.

**Checked 2026-12-12:** questions 162 to 191 were checked against all records on 2026-12-12. The ones that were revised, settled or need no decision were recorded and removed (see the ledger lines D-1267 to D-1282 and the marks in the "Superseded lines" section of the ledger). Question 161 (Nordic letters, with former 162 and 179) was answered on 2026-12-12 (option A, ledger D-1279) and removed. Question 175 (the form of the audit recipe) was answered on 2026-12-12 (option b, ledger D-1280) and removed. Question 187 (the column headings of the map) was answered on 2026-12-12 (option a, ledger D-1281, with the names of D-1282) and removed. Of those, none is left open; the five below (198 to 202) are new, from the build of AUDIT-ONE-FORM (2026-12-12).

## Open questions

All five come from the build of AUDIT-ONE-FORM (D-1280, branch `task/audit-one-form`). Ledger checked: D-1280 states none of the five choices (it fixes the one form, the audit id and the reason in `comment`). Until you answer, the option built is used and marked PROVISIONAL in `recipe_format_spec.md` and `export_specification.md`.

**198. How does the checker tell an audit recipe?** (Needed because D-0354 says `info.audit_of` is legal only in an audit recipe, and a step with an audit id is legal only there.)
- Built: a recipe of the profile `audit`, or of `run` or `build` with a text in `info.audit_of` (the exported audit recipe then opens in HOME's gate). Weak point: whoever types `audit_of` by hand gets audit ids accepted.
- Option b: the profile `audit` only; HOME could not open an exported audit recipe until D-0690 (HOME reads an audit recipe, parked) is built.
- Recommendation: keep the built option until D-0690.
- Also built with it: the key-drop part of ST08 (a drop of a key column a later join reads) judges in the profile `audit` (by names, as AU04 did) and in `run` or `build` only when the engine's plan is given; no app caller gives it, so HOME's gate does not judge it (by names alone it would refuse the app's own export). The audit copy and the engine still judge it with the plan.

**199. What does the `comment` of an exported audit step hold?**
- Built: the reason, then "; Note at this place: <note>" when the place has a note. The date and the verification stay in `audit_steps.yaml`; the comment of the tier links each audit id to its step there.
- Option b: the reason only (the note stays only in `audit_steps.yaml`). Option c: the old form, with the date and "Audit step <id>" in the comment.
- Recommendation: keep the built option (the note is what the user wrote at the place; the recipe stays readable alone).

**200. Does the reproducibility part of the export carry the audit ids?**
- Built: no. It carries the same steps as plain steps, under the id of the ORIGINAL (a recipe that is not an audit recipe may hold no audit id, and `audit_of` may not equal its own id). The audit recipe, a separate file, carries the ids.
- Option b: wait for D-1268 (one audited file; task EXPORT-REPRODUCIBILITY-TWO-PARTS) and then have one file with ids. Option c: allow audit ids in the reproducibility part (needs a change of rule ST08).
- Recommendation: keep the built option as a bridge until D-1268 is built.

**201. May an audit step stand before one of the recipe's own steps (a hand-made file only)?** The app never writes it: it appends at the end of the tier.
- Built: allowed. The steps run in the order written and the key of the table keeps the position, so the result is never silently the same as another order.
- Option b: refuse it in the checker (an audit step comes after the own steps, as D-0332 said). Option c: other.
- Recommendation: option b is simpler to explain; the built option costs a few lines in the key. Your choice.

**202. A new audit on an exported audit recipe (a new limit, see `current_limits.md`, Audit).** Before this branch the exported audit recipe held plain steps and could be audited again. Now it holds audit ids, and the app refuses an original that already holds audit steps.
- (a) Keep the refusal (the user audits the original, then exports again). Built.
- (b) Allow a new audit on an exported audit recipe: its existing audit steps stay as they are, and the new ids continue the numbering of D-0321.
- (c) Other.
- Related: D-0690 (HOME reading an audit recipe, parked after the demo).
- Recommendation: (a) until D-0690; then decide (b) with it. When the refusal is shown, `integrity_errors` also gives a second line, "An original step was removed (17 in the original, 16 in the copy)", which is confusing because no step was removed; it is worth fixing together with option (b) (code not changed now).

**203. In which encoding does the app read the output of other programs (task ENCODING-UTF8-READS)?** The app starts other programs (the Claude CLI, `git`, `ps`, Quarto) and reads what they print as text with `subprocess(..., text=True)`. That uses the computer's own encoding, not UTF-8 stated in the code (D-1283 says every read states UTF-8; it speaks of files, so this was not decided for program output).
- What the user sees: the answer of the Claude CLI (`app/blueprint/helper_adapters.py:171`, `libs/blueprint_arch/src/blueprint_arch/agent_adapter.py:293`) and the text of a failed Quarto render (`export_handlers.py:2448`). On a Windows computer that is not set to UTF-8, letters such as æ, ø, å in the answer could come out wrong. `git` and `ps` give ASCII in practice (a version, a commit id, a time), so they change nothing.
- (a) UTF-8 strict everywhere: one rule, one test, the same on every computer. Risk: a program that prints in the computer's encoding fails to decode (an error instead of wrong letters).
- (b) Per program: UTF-8 where the program prints UTF-8 (to verify for each), the computer's own encoding elsewhere, with a comment that says why. Most exact, but more to verify and to keep.
- (c) Leave as built: nothing to change, wrong letters possible on Windows in the Claude answer.
- Recommendation: (a) for the Claude CLI calls (they carry the user's text and the proposal the user reads), and the same for the others so the rule stays one line and a test can hold it; ASCII-only programs are not affected.
- Not verified: no run on Windows; which encoding Quarto prints its messages in; that the Claude CLI prints UTF-8 on Windows (reasoned from the way it writes JSON, not run).

**204. Should the four import checks ("legs") be recorded when the bundle has no `session` block (task IMPORT-LEGS-IN-SESSION-EVENT)?** The import now writes the results of the data, engine, recipe and t3_steps checks into the `bundle_imported` event (D-0435 point 1: the result is kept in the record). That event is written only when the bundle names the session it was made from (its `session` block). Bundles from before that block exist. No ledger line decides this (D-0435 says the result is kept; D-1272 says a check only informs).
- What the user sees: nothing in the app; the difference is in the session's record. With the bundle as built, a bundle with no `session` block and a mismatch leaves no trace of the mismatch in the session.
- (a) As built: record only when the bundle names its session. Nothing else changes.
- (b) Always write the `bundle_imported` event when a session is made; the origin fields are then empty (no exporting session) and `legs` is filled. The record always holds the checks. Cost: a changed event for old bundles; a test that today expects no event without the block (`app/tests/test_session_zip_s10.py`) must be adapted.
- (c) Write a separate event for the checks (own kind), always, and leave `bundle_imported` as it is.
- Recommendation: (b). D-0435 says the result is kept in the record, and a mismatch is the case where a record matters most; leaving old bundles out would hide it exactly there. The check only informs (D-1272), so it blocks nothing.

**205. Should a re-import of a bundle whose session already exists record its own results (task IMPORT-LEGS-IN-SESSION-EVENT)?** The same bundle imported twice finds the session that already holds it and makes none (D-1062), and no new event is written. The second import may run on another machine state (another app commit, another local recipe), so its four checks can differ from the first. No ledger line decides this (D-0435, D-1272).
- What the user sees: the toast and the report of the second import show the new results; the session's record shows only the first.
- (a) As built: no new event; the record keeps the first import's results.
- (b) Add an event of its own (for example `bundle_checked`) with the new `legs` and the time, to the existing session. The record then shows every check, as the checks of one import never replace another.
- (c) Replace `legs` in the first event. Not recommended: it changes an event after it was written (the register events are append only).
- Recommendation: (b). The record stays append only, nothing is overwritten, and a user who sees a mismatch in the second report can find it in the session too. Cost: one more event kind in the closed list of events.

*Note (not a question):* Restore does not judge the recipe of a session's copy (it checks the copy's bytes and the save's hash). A copy that holds the removed `audit_steps` key is refused by the gate when HOME opens it and by the engine at a build, with a plain line that names the new form; so it is not silent and it changes no result. The user may first see "restored" and then the refusal.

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

2026-12-12, after the records pass: open questions 14 (192 to 197 names and letters, asked 2026-12-12; 198 to 202 AUDIT-ONE-FORM; 203 encoding of program output; 204 and 205 import checks in the session record, asked 2026-12-13). Question 161 (with 162 and 179) was answered on 2026-12-12 (D-1279); 175 (D-1280); 187 (D-1281). Questions 163, 164 to 169, 170 to 174, 176 to 178, 180 to 186 and 188 to 191 were recorded or removed on 2026-12-12 (ledger D-1267 to D-1278 and the marks of the "Superseded lines" section); 178 and 180 were removed earlier (D-0046, D-1261).
