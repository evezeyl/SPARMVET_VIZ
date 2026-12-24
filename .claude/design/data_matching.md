# Data matching

Status: consolidated 2026-12-12 (task CONSOL-DATA-MATCHING; ledger D-1255 to D-1262). This is the ONE page of data matching: ids that look alike, trimming, text encodings, the check of one file as table data, id patterns, and the characters of Nordic names. It is shared by HOME, which warns, and TEST_LAB, which fixes. Where it differs from an older text, this page wins (D-1259).

How to read it. "Decided" means a ledger line taken by Eve (the D-number is given). "Built" and "not built" are stated only where I have file:line evidence from `dev` at b39ab226. PROVISIONAL is kept where the sources keep it. "Built differs" marks a place where the code is not what is decided. A question that no ledger line answers is under "Open for Eve" with its sources side by side (D-1262).

## Not in this page

| Topic | Where it is |
|---|---|
| The completion of the ids (the lines added for an id that a table lacks, the marker column, the three id checks, the id log) | `data_engine.md` section 3 |
| The id log and the audit log as session files | `session_register.md` |
| The recipe keys `strip`, `null_values`, `completion` as written in a recipe | `recipe_format_spec.md` |
| What HOME shows for ids (the red warning block, "I have read this", the export line) | `spaces/HOME.md` section 19 |
| TEST_LAB as the user sees it (panels, the Excel conversion tool, the anonymiser, dummy data, the batch stacking tool, the change table screens) | the TEST_LAB document (planned CONSOL-TEST-LAB; until then `spaces/TEST_LAB.md` and the round 4 design) |
| The Data Import panel (assigning files, the all-or-none Apply, the copies) | `spaces/HOME.md` and `session_register.md` |
| The scaffolder that writes a recipe from files | BLUEPRINT (D-1163) |

## 1. Purpose and rules that hold everywhere

The app reads files written by pipelines and by people. Two ids that a person reads as one sample can be two different strings (a capital, a space, an invisible character, a decomposed accent). The app never decides they are the same.

| Rule | Source |
|---|---|
| HOME expects clean data. It never changes an id and never cleans data. It warns and refuses a FILE that cannot be read | D-0593 to D-0597, D-0946, D-0951, D-0996, D-1178 (replaced in part by D-1287) |
| The only trimming in HOME is the recipe's own `strip`; the user's own typed filter values are trimmed (see 4) | D-0996, D-0946, D-0626 |
| TEST_LAB holds the full checks and writes corrected COPIES of files. The user's own files are never overwritten | D-0596, D-1161, D-1162, D-1175, D-1179 |
| Ids that look alike are never merged by the app. The user decides each group; "keep separate" is a decision | D-1161, D-1179, D-1239 |
| A strong kind is a probable same id ("same"); a weak kind is "possible, check" and carries its risk in words | D-1161, D-1254 |
| One detector and one look-alike function serve HOME and TEST_LAB; there is no second definition | D-1161, D-1162, D-1190 |
| All TEST_LAB output is UTF-8 | D-1164 |

Words. An **id** is the value of an entity id column. A **look-alike group** is two or more distinct strings that a rule reads as one. A **kind** is the rule that made a group (capitals, invisible, and so on). A **set check** is the comparison of the id sets of several files.

## 2. Ids that look alike: the function

One function does the grouping, `utils.value_variants` (`libs/utils/src/utils/value_variants.py`, 455 lines; D-1161). It is pure and has no Shiny and no file access. It returns groups; it never merges them and never writes.

| Kind | Strength | What it finds | Source |
|---|---|---|---|
| `INVISIBLE_OR_FORM` | strong | an invisible character, a byte-order mark, a non-breaking or other odd space, or Unicode forms of one text (decomposed against composed accents) | D-1161, D-1201 |
| `CAPITALS` | strong | the same letters with other capitals | D-1161, D-1201 |
| `DASH`, `SEPARATOR_KIND` | medium | another dash, another separator character | D-1161 |
| `SEPARATOR_MISSING`, `LEADING_ZEROS`, `AFFIX` | weak | a missing separator, leading zeros, a prefix or suffix | D-1161, D-1254 |
| `SIMILAR` (`similar_pairs`) | guess | ids written alike (`difflib`; HOME from 0.75, TEST_LAB from the value the user sets, 0.7 to start), only for an id that is missing from a table the other is in; found by its own function, not by a key | D-1193, D-1287 |
| `EXCEL_DATE` (`excel_date_groups`) | weak | a value written as Excel shows a name it turned into a date (`2-Sep`, `Sep-2`, `1-Mar-23`; English and Norwegian month names) | D-1287 |

How it works, as built (`value_variants.py`): strongest kind first (`:49` `RULES_VERSION = 4`); capitals are compared after NFC normalisation with `lower()`, not `casefold` (D-1201); NFKC is never used; a group is never merged; `variant_groups`, `similar_pairs`, `excel_date_groups`, `lookalike_groups` (every kind at once), `cleaned`, `spelled`, `group_sentence` and `kind_sentence` (one line for one kind) are the public pieces; `RULES_VERSION` is 4 (TL2 added the two kinds); each weak kind has a risk sentence ("check before you choose") (D-1254); `STRIP_SET` is the 25 code points that Polars `str.strip_chars()` removes, so that "what HOME's strip removes" and "what TEST_LAB trims" are one definition.

Public pieces, as the round 4 design writes them (6.1; the form is PROVISIONAL, the module is built): `Member(value, places)` with `places` the (file or table, line) pairs; `Group(id, kind, strength, members)` with `id` a hash of the kind and the member values, stable across runs; `variant_groups(where, kinds=KINDS)` returns sorted groups, the order of the input changes nothing, nothing is merged; `spelled(value)` writes `S010<U+200B>`, `S1<NBSP>`, `A<U+030A>7`; `group_sentence(group, what)` is the one text HOME and TEST_LAB both use ("Only capitals differ: ..."); `cleaned(value)` is the suggested form. The key of the strongest kind is: the one-letter Unicode form (NFC), format characters (Unicode category Cf) and control characters (U+0000 to U+001F except tab, line feed and carriage return; U+007F to U+009F) removed, Unicode spaces as a plain space, the ends trimmed with the strip set. NFKC is never used, because it changes `²` to `2` and full-width digits. The module is standard library only (no Polars, no file). The design page still shows `RULES_VERSION = 1`; the code has 3 (the design is stale).

The kinds with examples (round 4 design 5.2; PROVISIONAL examples):

| Kind | Example |
|---|---|
| invisible or Unicode form | `S010<U+200B>` / `S010`; `A<U+030A>7` / `Å7` |
| capitals | `S010` / `s010`; `Ø` and `ø`, `Æ` and `æ` are grouped by `lower()`; `ß`/`ss` and `ﬁ`/`fi` are not capitals (D-1201) |
| dash look-alike | `S–009` / `S-009` |
| separator kind | `S_009` / `S-009` / `S.009` |
| separator missing | `S-009` / `S009`; also joins `S1-2` and `S12` |
| leading zeros | `S001` / `S01` / `S1`; also joins different samples when both exist |
| one id inside another (`AFFIX`) | `S001` / `S001_R1`; PROVISIONAL, pipelines add suffixes |
| similar spelling | `S011` / `S001`; a guess; TEST_LAB lists it as an item (section 3.4); HOME warns of it only for an id with no match in another table (D-1287) |

Which values are compared (design 5.2, PROVISIONAL): the id columns of all files form one set (a group may span the metadata and a data table, each member with its files and lines); every other column is grouped within its own column of its own file, so a choice for `NO` in `country` never reaches `NO` in another column.

HOME warns about every kind this function finds (D-1287, which replaces in part D-1178, where HOME's share was the two strong kinds `HOME_KINDS = (INVISIBLE_OR_FORM, CAPITALS)`): one line per kind (D-1205), grouped by strength: sure (invisible characters, a letter stored two ways, only capitals differ); likely (different dashes, different separators); possible, check (a separator missing, leading zeros, a prefix or a suffix); similar spelling, only for an id with no match in another table; a value that Excel turned into a date (possible, check). Each line points to TEST_LAB for the fix, but only where the deployment offers TEST_LAB (D-1190; the pointer is added by HOME's app layer, see the paragraph "How it is to be built" below; without it the line says "Correct them at the source"); HOME changes no id. TEST_LAB shows the same kinds and lists them as items to answer. The similar-spelling and Excel-date kinds are added to the shared function, so that HOME and TEST_LAB find the same things (D-1161). **Built (TL2, 2026-12-12):** `HOME_KINDS` is every kind (`value_variants.py`, `ALL_KINDS`); the similar-spelling kind and the Excel-date kind are in the shared function; TEST_LAB's `_similar` calls `similar_pairs`, so there is one definition. Each line is `<section>: <the kind's words>: <up to three groups>, and N more groups of this kind. <pointer>` (`value_variants.kind_sentence`, `id_completion.lookalike_lines`, `app/modules/id_warning.py`); the words are PROVISIONAL. The version number `RULES_VERSION` is written into what TEST_LAB records so that a change of rules is visible (D-1161).

### 2.1 HOME's warning

Decided: HOME expects clean pipeline data, warns on every kind of look-alike the shared check finds (D-1287; D-1178 limited it to capitals and invisible look-alikes), recommends TEST_LAB and never changes an id (D-0996, D-1178). The warning shows ONE line per kind of detection, even when one group holds the other, because one kind may mean the values are the same while the other does not (D-1205). A warning blocks nothing (D-0581).

How it is built (round 4 design 6.2; PROVISIONAL, an agent design, not a ledger line; built in TL2): `build_report` groups the ids each participating table holds as read (after the recipe's strip) with `lookalike_groups(..., HOME_KINDS)` over all participating tables; `IdReport` gains `lookalikes` and `lookalikes_skipped`; `report_lines` adds ONE line per kind (a kind line lists up to three groups and counts the rest; the log lists them all) with the sentence that HOME never changes an id; `as_dict` adds `lookalike_ids` only when a group exists, so the id log of a recipe without look-alikes does not change. Within one table it also catches what the repeat check misses (`S1` and `S1<U+200B>` in the metadata are two ids, not a repeat). The pointer to TEST_LAB is added by HOME's app layer (`app/modules/id_warning.py`) only where the deployment offers TEST_LAB ("Test Lab's set check lists these and writes corrected copies"); without it the line says "Correct them at the source" (utils does not know the flags). The tables and their keys are not changed by the warning (a test compares the frame hashes with and without). Measured on the shipped recipes with example data (TL2, all kinds): 0 groups, so their id logs do not change (`app/tests/test_id_lookalike_warning.py`). The part of this paragraph in PROVISIONAL is the design's; the decisions are D-1287, D-1205 and D-1178 (its rule that HOME changes no id). The design above names the two strong kinds; D-1287 widens it to every kind of the shared check, grouped by strength as written in the paragraph before.

Built (TL2): HOME's id check (`libs/utils/src/utils/id_completion.py`) uses `value_variants`; `IdReport.lookalikes` holds the groups; `app/modules/id_warning.py` adds the lines and the pointer, which `app/handlers/id_warning_handlers.py` and the export give `bootloader.is_enabled("test_lab_enabled")`. Open points of the build, PROVISIONAL: the words of every line; one line per kind lists three groups before "and N more"; the weak kind of a pair of similar spellings is a group of two. HOME's repeated-id check of the metadata (D-0775, D-0828) still sees only equal strings.

**PROVISIONAL details of TL2 (agent design inside D-1205 and D-1287; the coordinator kept them, 2026-12-12):** (a) a line holds up to 3 groups of its kind, then "and N more groups of this kind" (the log lists them all); (b) Excel date is only for the day-and-month forms with a month name (`2-Sep`, `Sep-2`, `1-Mar-23`; English and Norwegian names), because flagging serials such as 44806 would mark real numeric ids; (c) `RULES_VERSION` is 4. The id log treats a change of the look-alike result as a new state (`id_log._same_state`): an entry made before the look-alike lines, or under other rules, gets a new entry; the same state twice writes nothing.

**For Eve's reading, next to TL-W (PROVISIONAL screen words of HOME's look-alike warning; none read by her yet):**
- Section label at the start of each line: "Sure", "Likely", "Possible, check", "Similar spelling", "Excel date (possible, check)".
- Line ending: "HOME changes no id. Test Lab's set check lists these and writes corrected copies." Where TEST_LAB is not offered: "HOME changes no id. Correct them at the source." The log copy ends with "HOME changes no id." only.
- Kind words: invisible or form "These look the same but are written differently (an invisible character, an unusual space or a separate accent mark)"; capitals "Only capitals differ"; dash "Only the kind of dash differs"; separator "Only the separator differs (a dash, an underscore, a dot or a space)"; separator missing, leading zeros, one id inside another "Possibly the same id, ..." with the sentence "This kind can also join different ids (...): check before you choose."
- New: similar spelling "Similar spelling, a guess: `S001` (A; metadata_schema), `S011` (metadata_schema). They may be two different ids."; Excel date "Looks like a name that Excel turned into a date: `2-Sep` (metadata_schema). It cannot be recovered from the file: check it against the source."
- Overflow: "...; and N more groups of this kind (the log of the ids lists them all)."
- Reading of two decisions (PROVISIONAL): D-1287 asks for a pointer to TEST_LAB on each line, and D-1190 shows TEST_LAB only where `test_lab_enabled` is on. Where TEST_LAB is off, a line therefore ends with "Correct them at the source" instead of the TEST_LAB pointer. This is an agent reading of the two, not a ledger line; Eve may reverse it.

## 3. TEST_LAB: the set check and the cleaning

Built on `dev` (modules `libs/test_lab/src/test_lab/{cleaning,assistant,reading,change_tables,anonymiser}.py`; slices TL1 to TL8 in `tasks_archive_2026_12.md`). The user sees these in the TEST_LAB document; this page holds the matching rules.

| Rule | What it says | Source |
|---|---|---|
| Set check | Compares the id sets of the files and informs. A helper suggestion is accepted by one click. It replaces the pairwise engine as the scope of id work | D-1147, D-1160 |
| Dummy data | The same id set in every file of a dummy set | D-1159 |
| Join key | Data-agnostic: no name such as `sample_id` is assumed | D-1181 |
| Inside-value kinds | Kinds inside a value (invisible, odd spaces, forms) are ticked by default; the user can untick | D-1186, D-1192 |
| Similar spellings | Kept (D-1187); always listed as items to answer, never merged (D-1193). The measure is the design's and the code's (PROVISIONAL, section 3.4) | D-1187, D-1193 |
| Trim | Every cell end is trimmed | D-1176 |
| Corrected copy | Written only when every group is decided; "keep separate" counts as a decision | D-1179 |
| Id change table, revert and replay | Every id change is listed in a table that gives back the ids before (the rematch). Earlier choices are NOT reused automatically: the user is asked whether to reuse them. A decision can be reverted if it was a mistake. The user is expected to fix every item in one run | D-1179, D-1180 |
| Weak kinds | "possible, check", with the risk sentence | D-1254 |
| Batch stacking | Look-alikes are listed, never merged; weak ones "possible, check"; order E (D-1254): convert, stack with the batch column, clean the combined files with the existing cleaning tool, then choose the repeated ids; after stacking the user runs TEST_LAB's file check on the combined files and the stacking tool does no cleaning itself (D-1228). PROPOSAL, not decided: whether the tool requires that check before the ids are chosen | D-1239, D-1254 (D-1254 replaces D-1247 in part, already in the ledger), D-1228 |
| Anonymiser | Keyed hash of an id; personal columns can be merged | D-1194, D-1202 |
| Excel items | Shown-against-stored values, dates written YYYY-MM-DD, headers shown at the trim, `.xls` converted, example-data file on request | D-1189, D-1195 |

The type suggestion for leading zeros moves with the scaffolder to BLUEPRINT (D-1188, D-1163; section 3.6). Id fixes are made in file COPIES and never as recipe steps. A tier-1 rename would leave the sample twice, because the completion of the ids runs before tier 1 (round 4 design, F1; D-1175 reconsiders the part of ADR-084 section 6 that baked id steps into tier 1).

### 3.1 What the tool does by itself and what it asks (round 4 design 5.1; ledger lines as named)

The matching-relevant part of the table. The screens and the order of steps are the TEST_LAB document's.

| What | Automatic or decided | Source |
|---|---|---|
| Decode with the named encoding; write UTF-8, LF, no byte-order mark | automatic once the user names the encoding | D-1164 |
| A byte-order mark at the start of a file | removed, counted | D-0707 |
| Windows (CRLF) and old Mac (CR) line ends between rows | changed to LF, counted | D-0707, D-1161 |
| Spaces at the start and end of every cell: the 25 characters HOME's strip removes | removed, each cell in the change table | D-1176 (refines D-0707, which trimmed "where the recipe maker asks") |
| Plain spaces inside a value | never changed | D-1176 |
| Unusual spaces and invisible characters inside a value (section 3.2) | offered ticked, one click accepts all, each kind can be unticked, every change recorded; nothing inside a value changes before the click | D-1186, D-1192 (D-1186 reconsiders the automatic conversion of D-0707) |
| Another Unicode form (`Å` as one letter or as `A` plus an accent mark) | an item | D-1177 |
| Capitals, dash look-alikes, separator kind, separator missing, leading zeros, one id inside another | items | D-1160 |
| Similar spellings (3.4) | suggestions, always listed as items, never applied without the user | D-1187, D-1193 |
| A line break inside a cell | an item (suggestion: a space) | D-1160 |
| A repeated id in the metadata | an item (keep one row, or keep all and HOME refuses) | D-1160, D-0775 |
| A header the trim or a fix would change | shown at the trim step header by header, "keep as in the file" possible; a header that differs from the chosen recipe's `original_name` is an item; a header is never changed in case or spelling | D-1189 (a) |
| Text decoded twice (`TromsÃ¸`) | an item per column (suggestion `Tromsø`) | D-1160 |
| Decimal comma in a column; Excel shown against stored, damage, `.xls` whole numbers | items per column (never automatic) | D-1160, D-1189 (c), D-1195 |
| A row whose every cell is empty after the trim | removed, its line listed | D-0707 |
| Repeats in a data table, missing-value words found, distinct values of a column with few values, ids missing from a file in both directions, counts per file | information only (built in the lab for the missing ids: a list under Items, the first 50 of each file on the screen, all of them in `report.txt`; PROVISIONAL words) | D-1160 |

D-0707 as a whole: the preparation of the data cleans and REPORTS counts (encoding to UTF-8, BOM removed, CRLF and CR to LF, empty lines dropped). Two of its parts are reconsidered: the automatic conversion of non-breaking and odd spaces (D-1186) and "trimmed where the recipe maker asks" (D-1176).

### 3.2 Characters inside a value (round 4 design 5.8; the list of kinds is PROVISIONAL, D-1186, D-1192)

Found after the trim, in every cell and header. Each kind found is listed with its count and ticked; the fix of a ticked kind applies to every cell holding it when the user clicks "Accept the ticked fixes"; an unticked kind is kept as written and recorded so.

| Kind | Characters | Fix when ticked |
|---|---|---|
| no-break spaces | U+00A0, U+202F, U+2007 | a plain space |
| other Unicode spaces | U+2000 to U+200A, U+205F, U+3000 | a plain space |
| zero-width spaces and joiners used as spaces | U+200B, U+2060, U+FEFF inside a value | removed |
| soft hyphens | U+00AD | removed |
| direction marks | U+200E, U+200F, U+202A to U+202E, U+2066 to U+2069 | removed |
| other invisible format characters | the rest of category Cf, named one by one | removed; NOT ticked when the value also holds letters of a script that uses them (U+200C, U+200D join letters in some scripts and emoji) |
| control characters | U+0000 to U+001F except tab, line feed, carriage return; U+007F to U+009F | removed |

Inner plain spaces are never collapsed (D-1176). A line break inside a quoted cell is an item (3.1), not here. The Unicode form (NFD) is an item (D-1177), not here.

### 3.3 Decisions, the copy and the record (tool behaviour in short; the full screen belongs to the TEST_LAB document)

The decisions are: use a value for all members, keep separate or "not the same", type a value for a member, use the one-letter form or a space for a line break, accept the ticked fixes, keep line N only (repeated metadata id), per column (decimal comma, shown or stored, text decoded twice, `.xls` whole numbers), leave as written. Each is an entry of the decision log (what, the exact member values, files and lines, time); an Undo adds an entry and reopens the item. The corrected copy is written only when every item is decided, items of fields included (D-1179, D-1189 (e)). What is written: the corrected copies, `changes.tsv` (every changed cell and removed row), `id_changes.tsv` (one row per changed id per file; a join on the new id gives back the old one, D-1179), `decisions.yaml` (first line says it is NOT a data analysis recipe; the tool and rules versions, the Unicode version, each input with its SHA-256, encoding, separator, id column; the decision log), `report.txt`, and `<recipe id>.data.yaml` only on request (D-1189 (f)). The forms are PROVISIONAL. The user's originals are never written. Replay: a given record is matched file by file by SHA-256; a decision is reused only when asked (D-1180), and only where every value it names is still there and the group has no new member; the record says which rules and Unicode version made it.

### 3.4 Similar spellings (D-1187 kept; always listed D-1193; the form is the design's, PROVISIONAL)

Compared: only ids missing from at least one file of the set, against the ids of the other files. Measure: `difflib.SequenceMatcher(...).ratio()` of the strict-kind keys. TEST_LAB suggests from the value the user sets with a slider (0.50 to 1.00; it starts at 0.7, `libs/test_lab/src/test_lab/cleaning.py` `SIMILAR_THRESHOLD`; answers 413 and 414); HOME's warning keeps 0.75 (`utils.value_variants.SIMILAR_THRESHOLD`) (the cap `SIMILAR_CAP` of 2,000,000 candidate pairs is code, line 89); the same ratio is also taken on a token-sorted key (split on whitespace, sort, join), the best of the two counts, so that `S 009` and `009 S` (0.60 by `difflib` alone, 1.0 sorted) are found; this keeps what the old `rapidfuzz` `token_set_ratio` gave. The ratio is shown as "a guess". Each pair is a suggestion with "Use <value> for <value>" and "Not the same", never preselected, never in bulk; a pair decided "Not the same" is not offered again in a replay with the same files. The sentence "They differ by one character; they may be two different samples" is shown for the `S011`/`S001` case.

### 3.5 The id column and the join key (D-1181)

Data agnostic: no column name is assumed in TEST_LAB. The id column of each file is named by the user or proposed from the chosen recipe's `is_entity_id` columns (their `original_name`, which belongs to `recipe_format_spec.md`). Without a recipe the screen may say which columns share the most values (information, PROVISIONAL). A decimal-comma conversion is offered only when the non-missing values of the column all have the form `digits,digits`; `1.024` is listed and never converted. The join key of a new recipe is BLUEPRINT's question.

### 3.6 What goes to HOME and to BLUEPRINT (round 4 design 11; files only)

The corrected copies are uploaded in HOME's Data Import, which checks them again (D-1162). On request TEST_LAB writes the example-data file `<recipe id>.data.yaml` (D-1189 (f), D-1022). "New recipe from data files" is BLUEPRINT's (D-1163): it asks the id column and the join key (D-1181) and proposes the types. The Claude helper is gated on or off, off by default, and for now only in BLUEPRINT, never in TEST_LAB (D-1189 (g)).

The type rule (D-1188; it is BLUEPRINT's, the exact rule PROVISIONAL): `utils.field_suggest` reads every row of the column as text; a column whose values keep leading zeros (and similar cases) is suggested as a text type, and the recipe maker may change it. In the design the rule is: a value like `^[+-]?0[0-9]`, a value starting with `+`, or a run of more than 15 digits makes the column `String`; then `Int64`, `Float64`, `Boolean`, `Date` by their patterns; otherwise `String`; no column is marked as id by its name.

Built differs: TL7 (`test_lab.dummy`), TL9 (the converter `app/testlab/`) and TL10 (retirements) are not built. The Data Import hint "Test Lab converts it to UTF-8" is shown when `test_lab_enabled` is on (`app/shared/file_check.py:47` `TEST_LAB_WAY_OUT`), but the converter does not exist yet, so the hint is untrue until TL9 (task TL9-HINT-TRUE). The release feature file keeps TEST_LAB off.

## 4. Trimming

| Where | What happens | Source |
|---|---|---|
| A recipe field with `strip: true` | The reader removes the spaces at both ends: the 25 code points of Polars `strip_chars()` (`libs/ingestion/src/ingestion/declared.py:117`). Nothing else is removed. A non-breaking space INSIDE a value stays | D-0996, D-0946; `current_limits.md` row 17 |
| What the user types in a filter | Leading and trailing spaces are removed before the value is stored or compared (`app/modules/t3_audit_engine.py:380` `trim_typed`); a value picked from the list is never trimmed | D-0626 |
| TEST_LAB | Trims every cell end, in the corrected copy only | D-1176 |
| HOME on an id | Never changes it. A space the recipe does not strip stays in the id | D-0996, D-1178, D-1287 |

## 5. Characters inside a value

The kinds, the characters and the fixes are in 3.2. HOME does not remove any of them: the recipe's `strip` does not see inside a value (`current_limits.md` rows 17 and 22).

## 6. Text encodings

| Point | What is decided | Source |
|---|---|---|
| UTF-8 is the encoding the app reads | HOME reads UTF-8 only. A file that is not UTF-8 is REFUSED, with the encoding named (not only warned) | D-1164, D-1177 replaced in its HOME part by D-1190 |
| The output of other programs is UTF-8 too | The output of the Claude CLI, `git`, `ps` and the other programs the app and its scripts start is read as UTF-8 (`encoding="utf-8"` on every text-mode `subprocess` call). For the error text of Quarto only, `errors="replace"`: an unreadable byte shows as the replacement character and does not stop the message. Built 2026-12-13 (task ENCODING-PROGRAM-OUTPUT-UTF8); not run on Windows. Test: `app/tests/test_program_output_is_utf8.py` | D-1297, refines D-1283 |
| Words of the refusal | A file that looks like UTF-16 is named so. Windows-1252 or Latin-1 text gives the byte position, the LINE of the first bad byte and how that line reads in Windows-1252 | D-1190, TL3 |
| The way out | "Save the file as UTF-8 text (tab-separated) and upload it again; the app does not convert files." Where the deployment offers TEST_LAB (`test_lab_enabled`) it adds that Test Lab converts it | D-1190, D-1185 |
| One detector | `utils.text_encoding` (`libs/utils/src/utils/text_encoding.py`: `detect`, `decode_failure`, `line_reading`, `preview`, `propose`). HOME's ingestion calls it (`libs/ingestion/src/ingestion/ingestor.py:132` `check_text_encoding`, raising `NotUtf8Error`); TEST_LAB calls it through `libs/test_lab/src/test_lab/reading.py` | D-1162, D-1190 |
| TEST_LAB | Detection only PROPOSES; the user names the encoding; the output is UTF-8 | D-1164 |
| Mac Roman | Not supported; a known limit | D-1199 |

How the detector and the proposal work (round 4 design 4.2; the extensions are PROVISIONAL, standard library only): a byte-order mark names UTF-8, UTF-16 or UTF-32; else the whole file is tried as UTF-8; if that fails, the first byte that does not decode is named with its line, and the lines holding bytes above 7F are shown as they read in Windows-1252 (the usual Windows export) so the user sees the letters. UTF-16 without a mark, with an ASCII header, is found by the zero-byte rule; the TEST_LAB proposal must use the same rule, else it falls to Windows-1252 and gives `Ã¥`-style garbage. The decode is strict: a byte that does not decode in the named encoding stops the read of that file with its line and byte; nothing is replaced by a substitute character. A file that mixes two encodings cannot be read with one name: it is refused with the first bad byte ("correct it at the source"). A test (detector agreement) checks that HOME's refusal and TEST_LAB's proposal name the same encoding family on every fixture.

What the conversions do to symbols (UNICODE-NORDIC-STUDY, run 2026-12-10, `dev` at 237816f9; verified by run unless "reasoned"):

| Format | HOME says | What happens |
|---|---|---|
| UTF-8, with or without a byte-order mark | accepted | all symbols survive, NFC and NFD kept as written; the mark is stripped by Polars and the header is clean |
| UTF-16 LE or BE with a mark; UTF-16 LE without a mark (ASCII header) | "looks like UTF-16" | all survive if the converter uses the right UTF-16 variant (zero-byte rule) |
| Windows-1252 | "Windows-1252 or Latin-1" | `æøå ÆØÅ éüß µ°±`, dashes, curly quotes, no-break space survive; Greek letters and any combining mark have no form in it and are already lost at the source (`?`) |
| Latin-1 | same text as Windows-1252 | the two differ only at bytes 80 to 9F (32 bytes); a file with none is the same in both; Latin-1 has no dashes or curly quotes |
| Windows-1252 with byte 81, 8D, 8F, 90 or 9D | refused | undefined in Windows-1252; strict decode stops with line and byte; the user names Latin-1 |
| Mac Roman | read as Windows-1252 | silently wrong (`æøå` becomes `¾¿Œ`), because every byte is valid; the detector cannot see it (D-1199) |
| `.xlsx`, `.xls` | not text | all symbols incl. NFD and Greek survive through openpyxl and calamine (`fastexcel`); `xlrd` is not installed and not needed |
| Excel save formats | reasoned only: "CSV" and "Text (tab delimited)" are Windows-1252 (Mac: Mac Roman); "CSV UTF-8" is UTF-8 with a mark; "Unicode Text" is UTF-16 LE with a mark | not tested with real Excel bytes (96 97 91 92 93 94) |

No conversion normalises Unicode: NFD `Å` stays NFD through UTF-8, UTF-16 and `.xlsx`, so `Å7` in both forms stays two ids after conversion (D-1177; the set check lists them as look-alikes). Only Windows-1252 and Latin-1 cannot carry NFD. `charset_normalizer` is in the venv but is not a usable detector (returns `None` or the wrong family on the fixtures); do not add it, keep the standard-library detector. The five limits proposed for `current_limits.md` by the study (Mac Roman, Windows-1252 against Latin-1, characters lost at the source, byte 81 and its kin refused, NFD against NFC) are not applied on `dev`; they wait for the merge of `task/id-encoding-fixes` and `task/nordic-chars`. The nine test cases of the study (conversion part: per format a file with `Å1 Tromsø`, `Ø2 Bodø`, `Æ3 Ålesund`; detector against HOME's `check_text_encoding`; dashes and quotes; byte 0x81; Mac Roman; NFD through UTF-8, UTF-16 and `.xlsx`; Greek letters; the writer never writes a substitute character; BOM header clean; detector agreement) are the fixtures of the conversion part of NORWEGIAN-CHARS-TEST-1; that part waits for TL9.

Input formats of the tool (round 4 design 4.1, 4.3, 4.4; the TEST_LAB document holds the screens): text `.tsv`, `.txt`, `.csv` with the separator named, a quote opening a quoted cell as HOME's reader reads it (`csv.reader(..., quotechar='"')`); Excel `.xlsx` and `.xlsm` by openpyxl, one sheet per table, an empty sheet said and not stopping the others; `.xls` by `fastexcel` per sheet, converted and not refused (D-1189 (d)), an `.xls` that cannot be opened refused with its reason; Parquet is not an input of the conversion (HOME reads it as it is, D-0602). One cell rule for Excel (D-1189 (b), (c); PROVISIONAL): a whole number as digits, another number in its shortest form, a date as `YYYY-MM-DD`, text as written; a column where the shown and the stored value differ is an item; more than 15 significant digits is an item that cannot be repaired. Each row keeps the line of the file where it starts (a quoted line break makes a row span two lines); for Excel the line is the sheet row; every message, the change table and the id change table use these numbers, and a test compares TEST_LAB's cells with HOME's own read of the same TSV.

Known limits of the detector, as built: Latin-1 and Windows-1252 differ only in the bytes 80 to 9F, so a text without them is read as Windows-1252; the bytes 81, 8D, 8F, 90 and 9D are refused in Windows-1252; UTF-16 without a mark and without ASCII is not recognised; an incomplete UTF-8 sequence at the end of the file is not seen by `detect`. A file with CR-only line endings is read as one line, without a message (`current_limits.md` row 15; Built differs from "no silent error").

Built: the HOME refusal and the shared detector (TL3, commit 45e4b8f4; tests `app/tests/test_data_import_not_utf8_hint.py`, `test_data_import_not_utf8_browser.py`). The app's own text reads (53 `open`/`read_text`/`write_text` calls in 26 files) are made `encoding="utf-8"` (built 2026-12-12 on branch `task/nordic-chars`, commit d577959e, task ENCODING-UTF8-READS; guard test `app/tests/test_text_io_has_encoding.py`).

## 7. The check of one file as table data

`app/shared/file_check.py` (180 lines; TL6, D-1137, D-1162) holds `check_file`, `FileCheck`, `table_kind`, `reason` and `say`. It is the part of the Data Import check that depends on no session; HOME's Data Import (`app/modules/data_import_check.py:48,252`) and TEST_LAB call it.

| Check | Source |
|---|---|
| The format by name: `local_tsv` takes `.tsv`, `local_parquet` takes `.parquet` (a `.txt` is refused though its content could be read) | D-1000 |
| The WHOLE file is read once by the ingestion (`ingest_file`): a row too long or too short, a quote never closed, a byte that is not UTF-8, a value that does not fit its type | D-0035, D-0965, D-1190 |
| An entity id repeated in the metadata file is refused, with the ids and their file lines | D-0775, D-0828 |
| HOME's own session rules (identical metadata, files that share a file, the ids of a metadata update, the copy) stay HOME's, passed in as the hooks `before_read` and `after_read` | D-1137 |

Tests: `app/tests/test_file_check.py`. The refusal is of the FILE, never of the recipe (D-0763).

## 8. Id patterns and reconciliation primitives

| Piece | State | Source |
|---|---|---|
| `libs/utils/src/utils/id_patterns.py` (`detect_patterns`, `apply_pattern`, `suggest_regex`, `PatternSuggestion`) | Built. Imported only by `libs/id_reconciliation`; ADR-084 section 3 said BLUEPRINT's Join Designer would share it; no such importer exists (the `@deps` line of the file that names `join_designer.py` is stale). It retires with `libs/id_reconciliation` (agent-only, a consequence of D-1187 and D-1175; task TL10-ID-PATTERNS-RETIRE: check the second user by grep before the retirement) | ADR-084; Built differs |
| `libs/id_reconciliation` (`core.py`, `matcher.py`, `pattern_detector.py` shim, `recipe_steps.py`, `id_transformation.py`) | Still present and used by `app/handlers/test_lab_handlers.py` and `app/modules/test_lab_studio.py`. Decided: three duplicate pieces retire (D-1175); every function is kept with a named successor inside TEST_LAB and the old modules are removed after the successors' tests pass (D-1187; task TL10) | D-1175, D-1187 |
| `extractor.py`, `aqua_synthesizer.py` of `libs/test_lab` | Still present; decided to retire the same way (extractor and the dummy-data command line also D-1175); `reformatter.py` was removed on 2026-12-23 (item 347 (3)) | D-1175, D-1187 |
| `libs/utils/src/utils/id_patterns.py` | No ledger line names it; it is a consequence of D-1187 (every old function has a named successor; the pattern suggestions go to the named kinds of `utils.value_variants`) and D-1175 (the step that changes all ids of a column at once is retired, which was the only consumer of `apply_pattern` and `suggest_regex`): when `libs/id_reconciliation` goes, this file has no importer and retires with it (agent-only; task TL10-ID-PATTERNS-RETIRE). The successor does not rebuild `suggest_regex`; if anyone wants a regex suggestion kept, that is a new request | D-1187, D-1175 |
| The scaffolder | One scaffolder, in BLUEPRINT | D-1163 |
| Scope of one run | ADR-084 section 5 says one key column per file and that composite keys and joins stay BLUEPRINT's. The pairwise matching is replaced by the set check (D-1147, D-1160). The pairwise part is replaced (D-1147, D-1160, D-1175, D-1187). Composite join keys are BLUEPRINT's by her decisions (D-1163: one scaffolder, with its join-key question, in BLUEPRINT; D-1181: the join key is data-agnostic, no `sample_id` assumed) and ADR-082 Q5; the set check names one id column per file (round 4 design 5.10). A file with two id columns (the pair table) is deferred by her: D-0702 and D-1063 (a list of id columns for a relation table later), D-1169 (an isolate table so that the pair table joins on `isolate1` and `isolate2`). Agent-only, nothing to decide | ADR-084; D-1147, D-1160, D-1163, D-1181, D-0702, D-1169 |
| Stateless toolbox | TEST_LAB keeps no state beyond a run; only named files the user saves persist | ADR-084 section 1 (kept) |

Successors named by the design (round 4 design 10.1 to 10.3; PROVISIONAL forms; D-1175, D-1187). Nothing is dropped.

| Function today | Successor | Old code removed when |
|---|---|---|
| exact match of two id lists (`exact_match`, `reconcile`, `match_pair`) | the set check of `test_lab.cleaning` over all files | TL5a green |
| pattern suggestions (`suggest_patterns`, the `pattern_detector.py` shim) | the named kinds of `utils.value_variants` | TL5a green |
| overlap summary (`precheck_compatibility`) | the counts line of the set check | TL9 in place |
| many-to-many detection | a group lists all its members in every file; nothing is paired one to one | TL5a green |
| the match table (`format_match_table`) | the items table and `report.txt` | TL5b green |
| the step that changes all ids of a column (`generate_transformation`, `apply_recode_step`, `recipe_steps`, `IdTransformation`) | ids corrected in the copy; what changed is `id_changes.tsv`, why is `decisions.yaml` | TL5b green |
| fuzzy matching (`fuzzy_match_batch`, `rapidfuzz`) | similar spellings (3.4): `difflib`, ids missing from a file only, a suggestion per pair, never preselected, never bulk | TL5a green |
| Excel and CSV to TSV (`DataReformatter`) and the Excel extractor (`extractor.py`) | `test_lab.reading` and the one writer | TL5b and TL4 green |
| the anonymiser's hash mode and `build_deanon_steps` | keyed hash, labelled pseudonymisation (D-1194); the file tool "Put the real ids back" | TL8 green |
| the recipe-id check (`assets/scripts/check_recipe_ids.py`, D-0923) | `utils.recipe_ids` (moved; the script calls it; a recipe-format matter), in TEST_LAB the entry "Recipe ids" | TL12 green |
| the library as a whole | removed with the above; ADR-084 section 2 superseded | TL10 |

## 9. Nordic letters (Norwegian, Swedish, Danish, Finnish names)

D-1177 (2026-12-10) says Norwegian letters must be tested ("the app must handle names in data, ids and labels" was an agent's wording that overstated it: tests only). Decided by Eve on 2026-12-12 (D-1279, answer to question 161; refines D-1164 and D-1177): letters such as "Åse", "Ørsted", "Ærø" are allowed everywhere: in the ids (recipe, table, plot and group id), in the labels and in every file and folder name the app writes. Her reason: the options that keep ASCII names would lose compatibility with language-specific names. HOME's part of how a non-UTF-8 file is met is replaced by D-1190 (section 6). In a UTF-8 file the letters are read as they are; a decomposed accent is a look-alike kind (section 2).

Tests, on branch `task/nordic-chars` (commit 2bbae0d3; built 2026-12-12): `app/tests/test_nordic_chars.py`. 26 passed and 2 failed as expected before the encoding fix; after it 29 passed and 1 stays an expected failure, the table-id defect below (builder reports `tmpAI/reports/nordic_chars_builder.md`, `encoding_utf8_builder.md`). Three limit rows were added to `current_limits.md` on that branch. Not run: checks that need Windows or macOS (NTFS paths, upload names in decomposed form from macOS, real Excel Windows-1252 bytes).

**Built differs (D-1279; task NORDIC-NAMES-END-TO-END, branch `task/nordic-chars` built 2026-12-12; the ASCII forms below stay; also TABLE-FOLDER-COLLISION-GUARD):** a table id with a Nordic letter passes the recipe check but its default marker `<id>_not_in_original_data` must be ASCII (check E06, `recipe_spec.yaml:218`, `id_completion.py:146`); the recipe id and plot id forms are ASCII (`recipe_check.py:63, 65, 1246`, an agent reading, PROVISIONAL, overridden by D-1279); the export bundle label is cut to `[A-Za-z0-9_-]` (`export_handlers.py:1141, 2759`), so "Åse" and "Øse" both become `_se` and collide (the time stamp keeps the zips apart); the table folder of the bundle (`_safe_ds_name`, `export_handlers.py:1337`) and other filters (`export_copy.py:30`, `lineage_diagrams.py:83`, `home_theater.py:128-134`) are ASCII. What is not verified (needs Windows, macOS or a PDF): extended NTFS paths, upload names from macOS in decomposed form, real Windows-1252 bytes, the 260 path limit counted in UTF-16 units (code points are counted today), the PDF report with these letters, the download file-name header, old zip tools with UTF-8 member names.

## 10. Excel damage to ids

Excel turns some ids into dates or numbers (`2-Sep`, `1.23457E+11`, `44806`), cuts a number at 15 digits and drops leading zeros. HOME detects only the day-and-month form (`current_limits.md` row 24); HOME warns about a value that Excel turned into a date and shows as day and month (`2-Sep`), with a pointer to TEST_LAB (D-1287; built in TL2; not the number forms). TEST_LAB's Excel items (D-1189, D-1195) show the shown value against the stored one and write dates as YYYY-MM-DD; the tool itself belongs to the TEST_LAB document. Built differs: the converter is not built (TL9).

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `ui_implementation_contract.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- The check (as built; D-0034, DEC24, DEC25) (rules line 344): `utils.text_encoding.detect`
- The format of the file (rules line 345): `data_import_check.table_kind`

## Open for Eve

Open: none. One PROVISIONAL reading (NFD counts; Eve may reverse it) (2026-12-12). The five points that stood here are answered, agent-only or PROVISIONAL with a stated reason:

| # | Was | Now |
|---|---|---|
| 1 and 2 (questions 161 and 162, with 179) | Table ids and the export bundle label with Nordic letters | Settled by Eve: D-1279, letters are allowed everywhere (ids, labels, every file and folder name the app writes). Section 9 lists what is built differently (task NORDIC-NAMES-END-TO-END) |
| 3 | ADR-084 section 5: one id column per file, composite keys stay BLUEPRINT's | Agent-only, settled by her other decisions (section 8, row "Scope of one run": D-1163, D-1181, D-0702, D-1169) |
| 4 | Fate of `utils.id_patterns` | Agent-only: it retires with `libs/id_reconciliation` (section 8; task TL10-ID-PATTERNS-RETIRE) |
| 5 | Does HOME's warning of "invisible look-alikes" include a decomposed accent (NFD)? | **PROVISIONAL reading: yes, it counts.** Reason: question 117 (answer b, confirmed by D-1178) was answered from the round 3 study (`round3/data_matching_study.md`), which lists the decomposed form (`Café` in NFD) among its "invisible variants: two samples that look identical" and whose question 3 reads "HOME's warning: capitals only, or invisible characters too? Rec: both". The text of question 117 named a zero-width space, a byte-order mark and a non-breaking space and did not name this case, and D-1177 gives Unicode forms to TEST_LAB; no ledger line says either way, so this stays PROVISIONAL (an agent reading, not a decision). The design and the task ID-LOOKALIKE-WARN-1 already count NFD and NFC in `INVISIBLE_OR_FORM`, a kind HOME's warning covers under D-1287 (invisible characters and a letter stored two ways); not built in HOME yet. Eve may reverse it at any time |

MISSING LEDGER LINE: none found. D-1189 points a to g are recorded in the ledger by reference to question 133, whose text is only in the git history of `FOR_EVE/QUESTIONS.md`; that is a note, not a missing decision.

## Built differs

| Where | Decided or documented | Built |
|---|---|---|
| HOME's look-alike warning | D-1287 (replaces in part D-1178), D-1205 | built (TL2): `id_completion.py` uses `value_variants`; `app/modules/id_warning.py`; task ID-LOOKALIKE-WARN-1 |
| Data Import hint "Test Lab converts it to UTF-8" | D-1190, D-1185 | shown when `test_lab_enabled`, but no converter (TL9; task TL9-HINT-TRUE) |
| Retired modules | D-1175, D-1187 | `libs/id_reconciliation`, `extractor.py`, `aqua_synthesizer.py` still present (TL10 not built; `reformatter.py` removed 2026-12-23); `libs/id_reconciliation` still in root `pyproject.toml:56` |
| `utils.id_patterns` | retires with `libs/id_reconciliation` (agent-only: D-1187, D-1175; task TL10-ID-PATTERNS-RETIRE) | still present, imported only by `libs/id_reconciliation` |
| `rules_test_lab.md`, ADR-084, `spaces/TEST_LAB.md`, docs pages `test_lab_rationale.qmd`, `test_lab_sdk.qmd`, `developer_workflow.qmd`, `debugging_pipelines.qmd`, `developer_how_to.qmd` | pairwise engine, id steps baked into tier 1 | stale: replaced by D-1147, D-1160, D-1175, D-1187; record work (task TL-D) |
| `utils.id_patterns` shared with BLUEPRINT | ADR-084 section 3, `rules_test_lab.md` 2c | no importer in `blueprint_arch` |
| Own text reads as UTF-8 | task ENCODING-UTF8-READS | built 2026-12-12 (branch `task/nordic-chars`) |
| CR-only line endings | no silent error (D-0050) | read as one line without a message (`current_limits.md` row 15) |

## Proposed ledger marks (not made here)

D-1177 "HOME warns" part replaced by D-1190 and D-0707 reconsidered in part by D-1176 and D-1186: both already stated in the relations of D-1190, D-1176 and D-1186. D-1247 is replaced in part by D-1254: already in the ledger. ADR-084: no "superseded" mark; the ADR log goes and its citations are repointed (D-1259): repoint ADR-084 to this page and to the ledger lines D-1147, D-1160, D-1175, D-1187 (sections 2 and 6), and for section 5 only its pairwise part (the single-key and composite-key part is agent-only and settled by D-1163, D-1181, D-0702, D-1169, section 8).

## Sources consolidated

Each source has a checklist in `.claude/design/consolidation/data_matching/<source file name>.md`. A source is deleted only when its checklist says complete (D-1258); here no source is deleted.

| Source | Checklist |
|---|---|
| `studies/testlab_2026-12/round4/design.md` | `round4_design.md.md` |
| `studies/testlab_2026-12/round3/data_matching_study.md` | `data_matching_study.md.md` |
| `studies/testlab_2026-12/unicode_nordic_study.md` | `unicode_nordic_study.md.md` |
| `studies/testlab_2026-12/00_scout_decided_state.md`, `01_function_inventory.md` | `studies_scout_inventory.md.md` |
| `studies/testlab_2026-12/{architect,scientist,user,review_sonnet}.md`, `round2/*`, `round3/review_sonnet.md`, `round4/review_sonnet.md` | `studies_panels_and_reviews.md.md` |
| `spaces/TEST_LAB.md` | `TEST_LAB.md.md` |
| `.claude/rules/rules_test_lab.md` | `rules_test_lab.md.md` |
| `.claude/rules/rules_data_analysis_recipe_structure.md` | `rules_data_analysis_recipe_structure.md.md` |
| `.claude/rules/ui_implementation_contract.md` | `ui_implementation_contract.md.md` |
| `.claude/knowledge/architecture_decisions.md` (ADR-084) | `architecture_decisions.md.md` |
| `developer_workflow.md`, `current_limits.md` | `developer_workflow_and_current_limits.md.md` |
| `docs/` pages on the TEST_LAB id tools and encodings | `docs_pages.md.md` |
| `tmpAI/reports/nordic_chars_builder.md`, `encoding_utf8_builder.md` | `builder_reports.md.md` |
