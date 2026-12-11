# BLUEPRINT recipe editor: design (study round 2, 2026-12-10)

Author: panel architect and developer, Checker persona (Opus, D-1132). A proposal: nothing on this page is decided by it.
Revision 2 (same day): changes asked by the Sonnet review (`round2/review_sonnet.md`, verdict "sound with changes"): the edit check is now "the re-read recipe equals the intended recipe", the prototype's delete and flow-mapping defects are fixed and a property test over every shipped file is the gate of the text-edit slice (1.3); `cache_keys` and `session_data` are placed (1.2); the shared package is named `app/shared/` and the helpers of the screen are resolved against the boundary test (1.6); the CLI context leak is measured and becomes Q5 (c) (section 7); a documentation slice is added; one Opus slice at a time, the build extraction split in three, S0 dropped (section 10); three questions added (Q3, Q4, Q6).
Revision 3 (same day), Eve's answers: Q1 is DECIDED (D-1137, option a: `app/shared/`), Q2 is DECIDED (D-1139, option A: the text store with the re-read check, the property test before the edit slice is built); D-1138 (a specialised recipe agent) is designed in section 7.1; every slice now names the proof that HOME is unchanged (section 10, own column); the property test result is in 1.3; hooks are verified to stay out with `--setting-sources ""`.
Revision 4 (same day), Eve's answers: Q3 is DECIDED (D-1140: `keys:` blocks and parameter `help`; `context` removed for actions, the checker the only judge; no `format_version` bump, on condition that every check result stays identical); D-1141 (the agent's instructions concise and clear) redesigns 7.1: a short instruction set with the detail of the edited place only, measured at about 2,400 to 3,700 tokens per call instead of 16,000; a sample is in the appendix; the slice of D-1139 is called "the text-edit slice".
Revision 5 (same day), Eve's answers: Q4 to Q6 are DECIDED (D-1142 export, D-1143 the Claude helper, D-1144 sessions), with D-1145 (branching and the map) and D-1146 (the helper gated by the deployment and by the user; Eve's point relayed by the coordinator, not yet in the ledger when this was written); new: the cost of writing each change at once, measured (6.1); export with example data and what HOME's reader must change (6.2); on/off at two levels and the safe keeping of a user's key (7.3); branching and the map (section 3); a build plan (section 12).
Revision 6 (same day), Eve's answers to items 97 to 104: D-1148 (example-data paths from the recipe's folder; S15a no longer conditional), D-1149 (branching only at the end of a tier; Q7 closed, no format change), D-1150 (`--setting-sources ""`; the app's part of the instructions cannot be removed or overridden, 7.1), D-1151 (plan for several users; the deployment keys are item 113), D-1152 (`keyring`, one-user deployments, in the app's requirements), D-1153 (input_fields editable, 2.5), D-1154 (a summary per action and component; the recipe view, selectors and the engine's help, 8.3), D-1155 (one writer, F2).
Tags: **DECIDED (D-number)** = a ledger line taken by Eve; **CONFIRM** = an ADR or record with no ledger line, or a reading that Eve should confirm; **MINE** = my proposal; **OPEN** = a question for Eve (section 11).
Evidence labels: **verified** (read at file:line or run), **reasoned**, **assumed**. Scratch scripts (run, not repository code): `tmpAI/panel/blueprint_testlab_study/round2/scratch/` (`probe1.py` to `probe4.py`, `text_edit_proto.py` version 2, `property_test.py` and its output `property_test.out`), `~/.cache/sparmvet_scratch/ruamel_probe/rt.py`, `~/.cache/sparmvet_scratch/cli_probe/` (the CLI context probe). No repository file was changed.
Governing lines read in the ledger: D-1148 to D-1155, D-1142, D-1143, D-1144, D-1145 (D-1146 relayed), D-1140, D-1141, D-1137, D-1138, D-1139, D-1136, D-0914, D-0798, D-1133, D-1134, D-1135, D-1136 (the coordinator's two corrections of 2026-12-10, recorded as D-1136), D-1105, D-0847, D-0885, D-0174, D-0495, D-0009, D-0079, D-0063, D-0306, D-0308, D-0771, D-1022, D-1025, D-1052, D-0390 to D-0394, D-0065, D-0068, D-0374, D-0376, D-0500, D-0031, D-0143.

---

## 0. Flags first: what reconsiders or touches a decided point, and verified findings

| # | Finding | Evidence | Touches |
|---|---|---|---|
| F1 | D-1136 says a needed piece is "first moved into a library that both import". The table and plot build composes ingestion, transformer and viz_factory; the Clear Lines rule allows that only in the app layer ("`app/` is the ONLY place that wires multiple libraries together"). The build therefore cannot become a library without a new exception to the rule. | verified: `.claude/rules/rules_runtime_environment.md` section 4 (Tier 2: "No peer-to-peer cross-lib imports"; Tier 3); `app/modules/engine_registry.py:27-28` imports both engines; `orchestrator.py:20-25` | D-1136 vs Clear Lines; **DECIDED D-1137** (option a, the shared app package; D-1137 refines D-1136: the build is shared app code, not a library) |
| F2 | D-1135 says writing goes through "the one writer `recipe_factory.py`". The factory itself says it writes NEW text only, and that a tool that changes an existing file must edit its text so that every comment is kept (spec 6.2, DEC07). My design keeps one writer: the factory's dumper makes every new piece of text, and a new text-edit function (same family) places it. It is not a second writer. | verified: `libs/utils/src/utils/recipe_factory.py:14-16`; `.claude/design/recipe_format_spec.md` 6.2 | D-1135, D-0174; **DECIDED D-1155** (one writer; the property test first, D-1139) |
| F3 | The registry field `context` (`t1`, `t2`, `assembly`) disagrees with the checker. 19 actions whose `context` has no `t1` (for example `polars_count`, `polars_group_by`, `polars_pivot`) are accepted in tier 1 by `check_recipe`; no action lists `t3`, yet every action except the three joins is accepted in tier 3. The checker refuses only the joins outside tier 1 (ST05). A form that offers actions by `context` would add a BLUEPRINT rule and hide every action at tier 3. | verified by run: `probe3.py`, `probe4.py`; `recipe_check.py:734` (ST05); `utils/action_names.py:66` (`TIER1_ONLY`) | D-1135 ("adds no rule of its own"), D-0063; ADR-075 section 1 (`context`); **DECIDED D-1140 (ii a)**: `context` removed for actions, the checker the only judge |
| F4 | `check_recipe_set` still refuses a plot id used in two recipes ("plot ids are unique over all recipes"), against D-0771 (repeats allowed). Record contradiction, already in the scout page section 6.1. BLUEPRINT does not run X5 as an error. | verified: `recipe_check.py:1422`; ledger D-0771 | rule H: reported to the coordinator, not solved here |
| F5 | HOME depends on BLUEPRINT code today (full grep in 1.6: 10 import sites in 7 files, and 4 uses of the WrangleStudio object HOME is handed). Retiring the old BLUEPRINT (D-0885 "rebuilt as a whole", D-0031) changes HOME code: `audit_view.py:31` and `audit_places.py:31` import `blueprint_arch.t3_translator`; `export_handlers.py:1955` uses the old navigator's `build_plot_lineage` (a second lineage beside `utils.lineage_data`, which can disagree); `audit_stack.py:262` reads `wrangle_studio.logic_stack` (a "legacy fallback"); `home_theater.py:1527, 2899` mounts the WrangleStudio screen; `help_registry.py:52, 79` reads `blueprint_arch.schema_registry`; `bootloader.py:1256, 1266` builds the agent adapter. | verified by grep | D-1136 (both directions); each removal needs a HOME-unchanged test; replacing the export's old lineage with `lineage_data` would change HOME's export: a HOME decision, not BLUEPRINT's |
| F6 | ADR-076 section 3 (seven tools that Claude calls, a tool loop) is replaced: Claude gets no tools and answers with a list of edits in a fixed form. The ADR-076 rule "the agent never modifies the recipe directly; diff; Apply" is kept. | `architecture_decisions.md:2916-3010` | ADR-076 (no ledger line, scout C5); CONFIRM |
| F7 | ADR-082 section 4 ("BLUEPRINT never authors T3") is stale; the design follows D-0063 (tier 3 may be authored). | scout section 1.5 S2 | none (already superseded) |
| F8 | The moves out of `app/modules` happen while HOME is the released user space (D-1098). Each move is its own slice with HOME's golden baseline and HOME's tests unchanged (section 10). | reasoned | D-1098, D-1136 |
| F9 | A comment-keeping library (ruamel.yaml, round trip with no edit) changes the bytes of 60 of the 126 shipped recipe and fragment files (folded long lines, flow mappings, indentation). Text edits at the positions PyYAML reports keep every byte outside the edited value; the first prototype had a defect found by the review (deleting a step that is not the last also deleted the next one; adding to `{}` failed), fixed in version 2 and checked by a property test over every shipped file (1.3). | verified by run: `rt.py` (ruamel 0.19.1, one indent setting); `text_edit_proto.py` on `testing/recipes/1_test_data_ST22_dummy.yaml` | D-0174, D-0495; **DECIDED D-1139** (no new YAML library) |
| F10 | The verified defects to fix first (brief): `WrangleStudio.apply_logic` swallows a failing step (`wrangle_studio.py:2335`, round-1 run); the CLI adapter passes `--system` (`agent_adapter.py:277`), refused by `claude` 2.1.291, and no tool limit. Both pieces are retired by this design and fixed by construction (one executor, S13; new adapter with a fake-CLI test, S16). The interim fixes S0a and S0b of revision 1 are dropped: the old screen has no users (loaded only by the developer deployment, D-0942; not used to make recipes, D-0848, D-1098), and a fix of code that S21 deletes is a half fix. If Eve wants the old BLUEPRINT used meanwhile, they come back (small, [sonnet/low]). | verified (round 1 run; `claude --help` run here) | brief |
| F11 | The Claude CLI loads the user's CLAUDE.md files (user and project level) unless told not to; with them the text sent is larger than the text shown. A project hook (a `UserPromptSubmit` hook in the folder's `.claude/settings.json`) ran by default. `--setting-sources ""` removed both the CLAUDE.md files and the hook and kept the user's login; `--bare` refused to run without an API key. Auto-memory: not verified. | verified by run (`cli_probe`, `claude` 2.1.291, model haiku, five calls) | D-1105; D-1138; **D-1143, D-1150** (the CLI login with `--setting-sources ""`) |

---

## 1. The core without Shiny

### 1.1 The import rule (DECIDED D-1136, refines D-1133)

BLUEPRINT imports the recipe specification and the libraries; it never imports HOME's handlers or HOME's app modules. A piece BLUEPRINT needs that sits in HOME's modules today is moved first, without changing HOME's behaviour. A test fails when BLUEPRINT imports HOME.

The layers of the design (MINE, inside that rule):

```
libs/utils (Tier 1, pure: polars + pyyaml only)
  recipe_spec.yaml, recipe_check, recipe_loader, recipe_graph, lineage_data, declared_plans, example_data   (exist)
  recipe_factory (the one writer) + recipe_edit (NEW: text edits that keep comments)
  recipe_forms (NEW: form descriptions from the spec and the catalogues; actions_at(place))
  lineage_layout (MOVED from app/modules/lineage_view.py: layout and words of the map)
  build_failure (pure part MOVED from app/modules/build_failure.py: first failing step, plain error texts)
  plot_render_recipe (MOVED from app/modules/opening_build.py)
  t3_translator (MOVED from libs/blueprint_arch: used by HOME's audit only)
  table_keys (MOVED from app/modules/cache_keys.py: the keys of stored tables, ADR-089/ADR-101; imports utils only)
  timestamps, error_notice (MOVED from app/modules: pure helpers the screen needs)
libs/blueprint_arch (Tier 2, imports utils only)
  draft session: files, edit journal, undo/redo, import and export of a recipe and of a session
  claude adapters (CLI, API) and the request and proposal forms
app/shared/ (Tier 3: may compose libraries; imports libs only, never app.modules, app.handlers, app.src)   <- DECIDED D-1137
  catalogues.py (checker_catalogs, engine_tables), engines.py (the engine registry: data_entry, plot_entry, PlotEngines)
  build.py (read a table, tier 1, join, tier 2, tier 3, draw), extracted from orchestrator.py and opening_build.py
  gate.py (HOME's gate verdict and data check), extracted from data_analysis_recipe_validator.py
  notices.py (notification_utils and result_lines: Shiny notices with a result id, used by HOME and BLUEPRINT)
app/blueprint/ (Tier 3, Shiny): handlers, preview service, settings      imports libs + app.shared only
app/src/server.py (the composition root): builds BlueprintSettings from the bootloader and hands it to app/blueprint
HOME (Tier 3): orchestrator (sessions, session files, keys in use, cache, audit), handlers   imports libs + app.shared, never blueprint_arch
```

### 1.2 The build of tables and plots: where it lives (DECIDED D-1137, option a)

What BLUEPRINT needs from HOME's build: reading a source table as HOME reads it (the ingestion with declared types, the full read check of ADR-034, the completion of the ids, D-0613), the choice of the engine per tier (D-0219), tier 1, the assembler of a join and its checks, tier 2, tier 3 step by step, the plain error that names table, tier and step (D-0176), the plot draw with `plot_defaults` and the checked draw. Today all of it sits in `orchestrator.py` (1,218 lines, imports `session_data` at :23 and `engine_registry` at :22), `opening_build.py` (imports the orchestrator at :38), `engine_registry.py`, `build_failure.py`.

| Option | What | For | Against | Rule touched |
|---|---|---|---|---|
| **(a) shared app module extracted from the orchestrator** | Move the session-free functions into a shared app package: `read_table(file, table_id, schema, recipe)`, `ingredient_parts`, `join_parts`, `tier2_parts`, `tier3_parts`, `tier3_frames`, the failure explanations, `write_anchor` into a folder the caller names, `draw`. The orchestrator keeps what is HOME's (the session mapping, `locate_dataset_file`, keys and cache, intake, audit copies) and calls the shared functions. | One executor: BLUEPRINT's preview is HOME's build by construction (the defect of `apply_logic` cannot come back). Plan of every place (`plan_composer.py`) can later read the same functions. | Changes the most central HOME module during HOME's release period (F8). | Clear Lines: legal (app layer). D-1136: "a library" read as "a shared module both import" (CONFIRM) |
| (b) BLUEPRINT's own app module drives the libraries | BLUEPRINT calls `ingest`, the wrangler, the assembler and the plot factory itself. | HOME is not touched. | A second copy of the completion of ids, the read check, the engine choice, the join checks, the tier-3 frames, the error texts: two executors that can differ. This is exactly the defect of round 1 (preview shows 5 rows, HOME refuses). A differential test only finds the differences its fixtures show. Against D-0065's reason ("we aim for one source of truth") and "one authoritative way". | none formally; against the goal |
| (c) a composition library with a named exception | A new `libs/recipe_build` that may import ingestion, transformer and viz_factory (like the `test_lab` exception). | Library-level, as D-1136's words say. | A rule change of Clear Lines (Eve's). | Clear Lines section 4: new exception |
| (d) the build sequence in `libs/utils`, the engine code handed in | utils holds the sequence; the app hands in what touches the libraries: the engine entries (`utils.engines.DataEngineEntry`, `PlotEngineEntry` exist for this, `engines.py:82-97`), the read of a file (`ingest`, `validate_read`) and the store (`write_anchor`). | Library-level without a rule change; the "functional core, thin adapters" shape of the renewal (PLAN.md T1 (i)). | A redesign of the call shape, not a move: more change to HOME's build during HOME's release; one more interface to keep. | Clear Lines: legal |

**Eve's choice (D-1137): (a)**, in the folder `app/shared/` (folder name MINE). Not taken: (b) BLUEPRINT driving the libraries itself (two builds), (c) changing the library rule (ADR-099). (d) stays possible later as a refactoring of (a). The reasons below were the recommendation; they stay as the record of the consequences. (a) and (d) both give one executor; (a) is a move, (d) a redesign, so (a) carries less risk to HOME now, and (a) can become (d) later by handing the three library calls in and moving `build.py` to utils. (a) is the only option of the first three where "the same data and recipe give the same result" holds in BLUEPRINT and HOME by construction. The cost is a careful extraction with a strong HOME-unchanged test that exists already: `assets/scripts/golden_baseline.py --check app/tests/golden/baseline.json` (row count, ordered columns and types, content hash of every tier-1, tier-2 and plot table of the shipped recipes, and the same failure for a recipe that fails) and `app/tests/test_golden_baseline.py::test_the_shipped_recipes_still_build_the_same_tables` (verified present). Added to it: an identity test (`orchestrator.tier3_frames is app.shared.build.tier3_frames`, and the same for each extracted function) so that the code is not copied back.

**What the orchestrator imports, and where each goes** (verified `orchestrator.py:17-31`; review 3.4):
- `cache_keys.py` (567 lines, the keys of every stored table, ADR-089 and ADR-101): imports only utils and the standard library, except one late import of HOME's `_load_error_text` (`cache_keys.py:548`). It moves to `libs/utils` as `table_keys` with that small function (pure). The preview names and checks its stored tables with the same keys as HOME ("same key, same table").
- `session_data.py` (`SessionFile`, `user_file_name`, `orchestrator.py:23`): stays HOME's. The split is in the interface: the shared `read_table` takes the resolved file path and the name to show in messages; the orchestrator resolves both from its session files as today. BLUEPRINT resolves them from its example-data file. No HOME session code reaches `app/shared`.
- `engine_registry.py`, `build_failure.py`: to `app/shared` and utils (above). `opening_build.py`'s `draw_plot_proof` and `plot_render_recipe`: the draw goes to `app/shared/build.py`, the recipe dictionary to utils.

### 1.3 The draft and its one store (DECIDED D-1139, option A)

**What a draft is (MINE).** A BLUEPRINT session holds one recipe being built. On disk, in BLUEPRINT's own place (section 6):

```
<app folder>/blueprint/sessions/<session id>/
  session.yaml          the session card: id, name, created, recipe id, where it was imported from (path and SHA-256), session format 1, spec format_version
  recipe/<id>.yaml      the recipe file
  recipe/<id>/...       its included fragments, at the same relative paths as the original
  recipe/<id>.data.yaml the example-data file of the draft (D-1022), paths relative to the session folder
  recipe/data/          copies of the data files (uploads, or the files of an imported example-data file); paths start at the recipe's folder and the export carries `data/` (D-1148)
  journal/              the edit journal (one line per change) and the earlier texts of the changed files (by SHA-256)
  preview/              the tables the preview stored (trial-folder pattern, section 4); emptied when the session opens
```

**The one store is the text of the recipe files** (MINE). The recipe as a dictionary (`raw`), the include map, the problems of the check, the graph and the map are all derived from the text after each change (recipes are small: the ST22 recipe is 419 lines plus its fragments; a re-read is milliseconds, assumed, to measure in S12). Nothing edits the dictionary directly, so the dictionary and the text cannot disagree. Reasons:
- comments and layout of a hand-written file survive by construction: an edit replaces only the bytes of the value it changes (D-0174, D-0495; spec 6.2);
- the draft's files are real recipe files, so HOME's own file-based gate (`checker_problems` plus `engine_load_problems`, `data_analysis_recipe_validator.py:413-428`) runs on them unchanged once moved to the shared package: BLUEPRINT shows exactly what HOME would say;
- a save with no edit is byte-identical; undo is byte-exact; a crash loses nothing (each change is written).

**How the comments of a hand-written file survive: options.**

| Option | How | For | Against | Evidence |
|---|---|---|---|---|
| **A. Text edits at PyYAML's positions** (chosen, D-1139) | `yaml.compose` gives every node its start and end position; an edit replaces, inserts or deletes the text of one value; the new text is made by the factory's dumper (`recipe_text`) and indented to its place. | No new library. Every untouched byte stays. The technique is already used in four modules of `libs/utils` (`recipe_migration.py` "edits the TEXT at the positions the YAML parser reports", `strict_form_migration.py`, `contract_migration.py`, `engine_keys_migration.py`). | Own code (about 300 to 400 lines with tests, reasoned). Comments INSIDE a replaced value go with it; a comment line just above a deleted item stays where it was; a flow-style value (`tier1: {steps: []}`) is rewritten in block style when an item is added to it. | Prototype version 2 and its property test over every shipped file (results below). |
| B. ruamel.yaml round trip | Load into a commented tree, change it, dump. | Mature; handles moves. | A new library (D-0174: Eve's yes). With no edit at all, 60 of 126 shipped files change bytes; `!include` needs its own constructor and representer; the placement of comments after a structural change is the library's choice, not visible. | run (`rt.py`) |
| C. Dictionary store, written again | Edit `raw`, write with `recipe_text`. | Simplest code. | Loses every `#` comment and the include layout: against D-0174, D-0495 and spec 6.2. | factory docstring |

**The check of every edit (MINE, after the review):** an edit is computed twice, on the recipe in memory (the intended recipe) and on the text. The new text is read back; if it does not read, or if what it reads differs from the intended recipe, the edit is **refused** with the reason and nothing is written. "Valid YAML" is not enough: the first prototype's delete removed two steps and still read as valid YAML (found by the review). With this check a fault of the placement can only show as a refusal, never as a silent wrong recipe.

**Rules of placement (MINE):** a span ends at the content end of its node (PyYAML's end mark of a block collection lies at the next token; `utils.recipe_migration._content_end` already encodes this); an edit inside a flow collection (`{}`, `[]`, `{steps: []}`, `{p: 1}`: the shapes a new draft has) rewrites the outermost flow ancestor in block style; an `!include` value keeps its tag; when an edit cannot be placed safely it replaces the whole value and the user is told which comments were inside it; a comment line above a deleted item stays where it is.

**Prototype version 2, re-run (verified, `scratch/property_test.py`, output `property_test.out`, 492 s):** every node of the 134 shipped recipe and fragment files (`testing/recipes`, `assets/gallery_data`), seven edit kinds (set a scalar, set a collection, add a key, remove a key, insert an item at the start, middle and end, delete an item, insert then delete): **18,528 edits, 0 silent errors, 0 crashes.**
- 17,883 accepted; each read back equal to the intended recipe, and the bytes outside the replaced region were unchanged in every accepted edit. 3,651 of them went through the flow-to-block rewrite.
- Insert then delete: 443 gave the original bytes exactly; 404 passed through a flow rewrite (the flow line comes back in block style, equal as a recipe, not byte-compared).
- 645 refused (3.5 %), each with its reason and nothing written. 93 are legitimate (the item or the file would become empty). The rest (552) are placement cases the prototype does not handle yet, mainly the first key of a list item written on the dash line (`- action: ...`): removing or replacing that key breaks the item. **the text-edit slice must place this case**; the check made each of them a refusal, never a silent change.
- The defects the review found (delete took the next item; add on `{}` and on `{p: 1}`; the `!include` tag lost on set) pass their spot checks.
- What the property test does not cover: edits of several values at once (a proposal is applied edit by edit, each checked), hand-written files unlike the shipped ones (each edit is still checked), where a reader expects a comment after a structural edit.

**The gate of the text-edit slice (D-1139; S10 in the table):** the property test runs over every shipped recipe file and fragment before the edit code is built into BLUEPRINT; pass = 0 silent errors and 0 crashes, every accepted edit leaves the bytes outside its region unchanged, and the dash-line refusals are gone.

The duplicated helpers (`_find`, `_pairs`, `_line_start`, `_pair_span`, `_apply`) of the migration modules (verified: three copies, `recipe_migration.py:66-89, 352`, `strict_form_migration.py:40-66`, `contract_migration.py:35-62`) are what option A needs once. **MINE:** write `utils.recipe_edit` as the one place; the migration modules may move onto it later (not part of BLUEPRINT's slices; they are one-off tools).

### 1.4 The edit list and undo (MINE)

An **edit** is a small value with a path in the resolved recipe (the path the checker prints in `Problem.path`):
`SetValue(path, value)`, `AddKey(path, key, value)`, `RemoveKey(path)`, `InsertItem(path, index, value)`, `RemoveItem(path, index)`, `MoveItem(path, from, to)`, `ReplaceFile(file, text)` (the YAML text tab, a pasted file), `AddFile(file, text)` (a new fragment), `SplitInclude(path)` (give one place its own copy of a shared fragment).

Applying an edit:
1. resolve the path through the include map: which file holds this value, and the path inside that file (an `!include` scalar is followed into its file, `config_loader.py:55` relative to the recipe folder);
2. if that file is included at more than one place, the edit is not applied silently: the caller gets the list of the other places (the ST22 recipe includes `Summary_input_fields.yaml` for two tables, verified) and the user chooses "change both" or "give this table its own copy first" (`SplitInclude`);
3. compute the new text with `utils.recipe_edit`; re-read it; if it no longer reads as YAML, the edit is refused and nothing changes (invariant);
4. write the file, append a journal line `{n, time, origin: form | text | claude | import, what (plain sentence), files: {path: [sha before, sha after]}}` and keep the text before (by SHA-256);
5. derive again `raw`, the problems, the graph.

**Undo** puts back the texts before of the last change (byte-exact); **redo** puts back the texts after; a new change after an undo clears the redo list (the screen says "Redo is no longer possible after a new change"). Undo of `AddFile` or `SplitInclude` deletes the file it made. Before restoring, the current SHA-256 of each file is compared with the journal; a file changed outside BLUEPRINT (edited by hand in the session folder) is not overwritten: "The file X was changed outside BLUEPRINT; undo stopped. Nothing was changed." The depth is the whole session (MINE; the journal is on disk, so undo works after reopening a session); the journal keeps whole texts per change, small for recipes (the ST22 recipe and its fragments are tens of kilobytes) and said in the session card. A Claude proposal applied is one change (one undo). Tests without a browser: the property test of 1.3 (the gate of S10); undo of N random edits gives the original bytes; undo after a hand edit of a session file is refused; redo is cleared by a new change; a shared fragment is reported.

### 1.5 Where each piece lives, checked against Clear Lines

| Piece | Place | Imports | Legal? |
|---|---|---|---|
| `recipe_edit`, `recipe_forms`, `lineage_layout`, `build_failure` (pure part), `plot_render_recipe`, `t3_translator`, `table_keys`, `timestamps`, `error_notice` | `libs/utils` | pyyaml, polars, utils, standard library | yes (Tier 1) |
| `failure_kind`, `RECIPE_FAULT_TYPES` | `app/shared` | needs `viz_factory.parameters.ComponentParameterError` (`build_failure.py:35`) | yes (Tier 3); cannot go to utils |
| Draft session, journal, import and export, Claude adapters | `libs/blueprint_arch` | utils, pyyaml, `anthropic` (D-1143) and `keyring` (CONFIRM, 7.3), declared in its `pyproject.toml` | yes (Tier 2) |
| catalogues, engine registry, build core, HOME gate, data check, notices | `app/shared` | transformer, viz_factory, ingestion, utils, shiny (notices) | yes (Tier 3), D-1137 |
| preview service, Shiny handlers, `BlueprintSettings` | `app/blueprint` | libs, `app.shared` | yes |

D-1136 lists `blueprint_arch` among the shared libraries; the Draft is BLUEPRINT's own state, so it goes there rather than into `libs/utils` (MINE; the coordinator's note allows "draft model, edit list, undo" in utils; I keep utils for what HOME or scripts can also use: the text edits, the forms, the layout).

### 1.6 The import-boundary test (DECIDED that it exists, D-1136; form MINE)

One test file on the pattern of `libs/utils/tests/test_engine_boundary.py` (imports read with `ast`, also inside functions; each rule shown to fail on a small tree the test builds). Rules:
1. the new BLUEPRINT code (`libs/blueprint_arch/**` after S21, `app/blueprint/**`) imports nothing from `app.modules`, `app.handlers` or `app.src`; it gets the deployment's settings from `server.py` as a value (`BlueprintSettings`: the BLUEPRINT folder, the flags, the agent configuration, the palettes), not by importing the bootloader;
2. `app/shared/**` imports nothing from `app.modules`, `app.handlers` or `app.src` (so it cannot carry HOME in);
3. HOME's files import nothing of BLUEPRINT (`blueprint_arch`, `app.blueprint`, the old BLUEPRINT modules); today's imports are in a named allow-list (below), each with the slice that removes it; the test fails when an entry is stale, and the list is empty after S21;
4. `libs/utils` imports no other library of the repository; a domain library imports only utils (the `test_lab` exception kept). No test enforces Clear Lines today (verified: none found by grep).
The old BLUEPRINT files (`app/handlers/blueprint_handlers.py`, `app/modules/wrangle_studio.py` and the modules they alone use) are excluded by name until S21 deletes them; rule 1 applies to the new code from its first line.

**The allow-list of rule 3, from a grep of every HOME import of BLUEPRINT code (verified 2026-12-10):**

| HOME file:line | Imports | Removed in |
|---|---|---|
| `app/src/server.py:27` | `app.modules.wrangle_studio.WrangleStudio` | S21 |
| `app/src/server.py:46` | `blueprint_arch.schema_registry.register` | S7 (catalogues from `app.shared`), entry gone in S21 |
| `app/src/server.py:296` | `app.handlers.blueprint_handlers.define_server` | S18 (the new handlers are wired instead); the composition root may import `app.blueprint` (it wires every user space) |
| `app/src/bootloader.py:1256`, `:1266` | `blueprint_arch.agent_adapter` (DisabledAdapter, make_adapter) | S16 (the adapter is built in `app/blueprint` from `BlueprintSettings`) |
| `app/modules/help_registry.py:52`, `:79` | `blueprint_arch.schema_registry` | S7 |
| `app/modules/audit_view.py:31` | `blueprint_arch.t3_translator.UntranslatableNode` | S5 |
| `app/modules/audit_places.py:31` | `blueprint_arch.t3_translator.translate_t3_node` | S5 |
| `app/handlers/export_handlers.py:1955` | `blueprint_arch.data_analysis_recipe_navigator` (export lineage) | S21a (done: the functions are in `utils.recipe_structure`; row gone from the allow-list) |

Uses of the WrangleStudio object handed to HOME (not imports; an `ast` import test cannot see them; S21 checks them by a grep test of the names): `app/handlers/home_theater.py:1527` (`render_ui`), `:2899` (`build_sidebar_ui`), `app/handlers/audit_stack.py:262` (`logic_stack`, a "legacy fallback" when `home_state is None`), `app/src/server.py:202` (`define_server`).

**The helpers the new screen needs, resolved against rules 1 and 2** (from what the old BLUEPRINT imports, verified at `blueprint_handlers.py:80-116` and its `bootloader.*` calls):

| Needed for | Today in | Resolution |
|---|---|---|
| flags, user folder, agent configuration, palettes, imports folder | `app.src.bootloader` | handed in as `BlueprintSettings` by `server.py` (no import) |
| the BLUEPRINT folder name | `app_root.FOLDERS` (imports HOME's `session_data`) | the name stays spelled in `FOLDERS`; the path arrives in `BlueprintSettings` |
| notices with a result id | `app/modules/notification_utils.py` + `result_lines.py` (Shiny, pure) | move to `app/shared/notices.py` (S7); HOME imports them there |
| times | `app/modules/timestamps.py` (pure) | move to utils (S7) |
| plain error notices | `app/modules/error_notice.py` (utils only) | move to utils (S7) |
| "computes only when open" | `orchestrator_helpers.blueprint_is_open`, `safe_input` | BLUEPRINT's own (it reads its own tab); `safe_input` moves to `app/shared` if HOME and BLUEPRINT both need it |
| error rendering | `app/src/render/pipeline_error_renderers.py` (`render_blueprint_inline`) | BLUEPRINT's own renderer of a `Problem` in `app/blueprint` |
| path length | `app/modules/name_budget.py` (imports `app_root`, `orchestrator`) | `utils.path_length` directly |
| plot defaults form, tier refusal, plot view, validate runner, load-or-problems | `plot_defaults_form`, `blueprint_tier_refusal`, `blueprint_plot_view`, `validate_runner`, `data_analysis_recipe_validator` | replaced by `recipe_forms`, `actions_at`, `app.shared.build`, `app.shared.gate`; the old ones go in S21 |
| data changed during a build | `data_change_notice` | the words move with `app/shared/build.py` (S8b) |

What the test cannot see: an import done by text (`importlib` with a computed name), a dependency through a file path (reading HOME's folders by path); the second is covered by the isolation tests of section 4.

### 1.7 Fit with the renewal (WORKBENCH `PLAN.md:147`, study V section 14)

PLAN.md O1 (c) leaves open whether recipe editing is a layer outside or inside the app; study V section 14 proposes BLUEPRINT in layers L0 (schema completion in an editor), L1 (check), L2 (scaffold), L3 (preview), L4 (assistant), L5 (form editor, "hard; only if L0-L4 fail"), and "not planned: graph editor, 20-step undo, branches". The design keeps every layer headless so the rewrite can keep the core (reasoned):
- the spec additions of section 2 (kinds, choices, descriptions of every key) are what an editor schema (L0, a JSON Schema for VS Code) is generated from; one slice can generate it later (MINE, not in this plan);
- the check (L1) is `check_recipe` (exists); the preview (L3) is the shared build core plus the Draft, both without Shiny; the assistant (L4) is the adapter plus the proposal check, without Shiny; the form (L5) is data (`recipe_forms`) plus a thin renderer: only the renderer is Shiny;
- undo is a journal of text changes, close to what git gives (study V's "editor undo, git");
- what the rewrite would throw away: the Shiny screen (S18 to S20). If the rewrite changes the recipe language (T2 options b or c), the spec-driven pieces change with the spec, and the pattern carries over.

---

## 2. Generated forms

### 2.1 How (MINE)

`utils.recipe_forms.form_of(element, value, *, catalogs, draft_facts)` returns plain data: the list of fields of one element, each with its key, kind, whether it is required or optional (from `recipe_spec.yaml`), the choices (from a named source), the help line, and the problems of the check at that path. The renderer maps each kind to one widget; step parameters reuse the widget vocabulary of `utils.ui_schema.WIDGETS` (12 widgets). `catalogs` is the same object the checker gets (`checker_catalogs()`, moved to the shared package); `draft_facts` gives the ids of tables, joins, groups and plots of the draft and the columns at a place (declared plan book, or the preview's schema after each step). So the form and the checker read the same data and cannot disagree on what is allowed.

`actions_at(place)` (in utils, next to the checker): the actions the checker accepts at that tier, read from the same data the checker reads (`TIER1_ONLY`, the engine of the block, `action_engines`). A test (2.4) compares it with the checker itself.

### 2.2 Every element of `recipe_spec.yaml` and the form it gets

| Element (spec) | Keys | Form |
|---|---|---|
| `top` | `id` | text; the id is the file name (spec section 4): changed only by "Save as new id" (writes a new file), never in place |
| | `spec_version` | shown, not editable: the value of the spec's `format_version` |
| | `data_engine`, `plot_engine` | choice from `utils.engines.ENGINES`; with one engine the form says "the only data engine of this app" |
| | `info`, `entity`, `data_schemas`, `additional_datasets_schemas`, `metadata_schema`, `joins`, `analysis_groups`, `plot_defaults` | containers: a node of the recipe tree each, with "Add" where the spec allows one more |
| `info` (free_form) | `ui_label`, `description`, `subtitle`, `contact`, `version`, `comment` | text fields (description and comment multi-line); "Add a field" for a free key (key and text). With the Gallery check on, `gallery.required_info` is shown as required |
| `entity` | `noun`, `plural`, `population` | `noun`: text ("sample"); `plural`: text ("samples"); `population`: a choice of the tables that declare an entity id |
| `schema` (data, additional, metadata) | `ui_label`, `description`, `comment` | texts |
| | `source` → `source.type` | choice from `source.types` (`local_tsv`, `local_parquet`) |
| | `null_values` | list of texts (empty allowed) |
| | `strip` | yes/no |
| | `input_fields` | table of fields (one row per column), "Add the columns of the example file" fills names and asks the type of each (nothing guessed silently: the type read from the file is shown as a suggestion the user confirms) |
| | `completion` → `marker`, `meaning` | shown when the check reports E04 at that table; marker text with the spec's `marker_pattern`; meaning multi-line, offered with the spec's `starting_meaning` that the user replaces |
| | `tier1`, `tier2` | step lists (see `tier`) |
| `field` | `type` | choice of the Polars types a text file can hold (`utils.polars_types.text_dtype_names`) |
| | `ui_label`, `original_name` | texts |
| | `categories` | ordered list (for Enum) |
| | `precision`, `scale` | numbers (Decimal) |
| | `format`, `time_unit`, `time_zone` | texts and choices (dates) |
| | `is_entity_id` | yes/no, with one line saying why it matters (D-0500; the words are O5, open) |
| | `null_values`, `strip` | as on the schema, marked "override" |
| `join` | `ui_label`, `description`, `comment` | texts |
| | `ingredients` | ordered list of table ids (the first is the base, said in the form) |
| | `tier1`, `tier2` | step lists |
| | `labels` | mapping column to display text |
| `group` | `ui_label`, `description`, `comment` | texts |
| | `plots` | ordered list of plot entries (up and down: the tab order, spec section 5 category 3) |
| `plot` | `plot_engine` | choice (`ENGINES`), optional |
| | `ui_label`, `description`, `comment` | texts |
| | `taxonomy` | one choice per axis of `gallery.axes` from `gallery.terms` |
| | `target_dataset` | choice of table and join ids |
| | `mapping` | rows of aesthetic and column; columns from the place's columns |
| | `layers` | list of `layer` |
| | `theme` | choice from `catalogs.themes` |
| | `facet_by`, `palette`, `labels`, `guides`, `filters` | see 2.3: their value form is not machine-readable today |
| | `tier3` | step list |
| `tier` | `steps` | ordered list of steps; each step: action choice from `actions_at(place)`, then the action's `ui_schema.params` form, then `comment`. `id` is never written by BLUEPRINT (audit only, spec 7.5) |
| | `data_engine` | choice, optional |
| `plot_defaults` | `palette`, `theme`, `layers`, `random_state` | as on a plot; `random_state` a whole number |
| `layer` | `name`, `params`, `comment` | component choice from `catalogs.components`; params from `COMPONENT_SCHEMAS[name].params`; a key-value editor for the 11 components with free arguments (verified count) |
| `tiers` | (data) | which tiers each element has: the source of the places (section 3) |
| `reserved_schema_ids` | (data) | the id of the metadata table: not offered as a table id |
| `completion` (block) | `keys`, `marker_pattern`, `marker_suffix`, `starting_meaning` | used by the `schema.completion` form |
| `renamed`, `old_shapes`, `removed`, `renamed_types`, `type_suggestions` | (data) | not forms: the check's messages for an imported old recipe show them with the rewrite tool; BLUEPRINT does not migrate a recipe itself (no shim) |
| `gallery` | `axes`, `terms`, `display`, `companion_files`, `required_info` | taxonomy choices; the Gallery check |

### 2.3 What is missing so that BLUEPRINT adds no rule of its own (verified unless marked)

1. **No kind and no description per key in `recipe_spec.yaml`.** The file lists only required and optional keys per element. The kind (text, yes/no, list of texts, mapping, choice), the allowed values and the help line of each key are only in the prose of `recipe_format_spec.md` section 7. A form that knew them from that prose would hold rules of its own. **DECIDED D-1140 (i):** a `keys:` block per element, for example `strip: {kind: bool, help: "strip whitespace of text before the missing-value words are applied"}`, `type: {kind: choice, choices_from: polars_text_types}`, `target_dataset: {kind: choice, choices_from: recipe.tables_and_joins}`. A named source (`choices_from`) is given by the caller as data, like the checker's catalogues. The checker can read the same block for its type checks (one source). No `format_version` bump, **DECIDED D-1140 (iii)**, on the condition below. Why the condition: the header of the file says a key, a requirement or the engine names change it; a `keys:` block adds no key to a recipe, but if the checker reads it and becomes stricter than today, the meaning changes. The condition: every shipped and retest recipe gives the identical check result before and after (a test in S11).
2. **The value form of `facet_by`, `palette`, `labels`, `guides`, `filters` of a plot is not described as data** (spec 7.8 says two forms of `facet_by` and of `filters` are both read today). Until it is, the form shows them as YAML text checked by the checker. Palette names come from the deployment's `config/palettes.yaml` (assumed reading of `PlotEngines` factory arguments).
3. **No aesthetic list for `mapping`**: the allowed aesthetic names are not in a catalogue (not found by grep in the spec); the form offers free names checked by the checker, or the plot library publishes the list (MINE).
4. **No description per parameter in `ui_schema`**: 205 action parameters and 2,072 component parameters have a `label` and no `description` (verified count, `probe2.py`; one parameter has a `hint`). The action and the component have a description; their parameters do not. **DECIDED D-1140 (i):** an optional `help` per parameter, filled first for the actions the shipped recipes use (WORKBENCH weakness A2: 9 actions and 34 components used).
5. **`context` contradicts the checker** (F3). Either it is removed and the checker's rule is the one source, or the checker reads `context` (which would make HOME refuse recipes it accepts today). **DECIDED D-1140 (ii a): removed for actions**; the checker's `TIER1_ONLY` and ST05 are the one rule; a `context` hint of the plot components may stay. Readers today (verified by grep): only old BLUEPRINT code (`schema_registry.py:91, 112`, `agent_context.py:105`, `agent_tools.py:108`) and registry tests (`libs/transformer/tests/test_ui_schemas.py`, `libs/blueprint_arch/tests/test_schema_registry.py`); HOME does not read it. The field and its old readers go together in S21 (no half state: until then the new code never reads it, a test in S11).
6. Which optional field keys apply to which type (`categories` for Enum, `precision` for Decimal, `format` for dates) is a checker rule in code (FD05, not re-read); a `shown_when` in the `keys:` block would let the form show only what applies, from the same data (MINE).

### 2.4 Tests (each can fail; break the code once and see it fail)

- `test_every_spec_key_has_a_form`: walks every element of `recipe_spec.yaml`; `form_of` returns one field per required and optional key with a known kind; fails when a key is added to the spec without its `keys:` entry.
- `test_every_registered_action_and_component_has_a_form`: for each name in the catalogues, every parameter has a widget of `WIDGETS` and the form builds; fails for a new widget name or a parameter the form cannot show.
- `test_the_form_offers_what_the_checker_accepts`: for each action and each tier (1, 2 of a table, 1, 2 of a join, 3 of a plot) the action's own `yaml_example` is placed and checked; `actions_at(place)` must equal the set the checker accepts there. This test would fail today if the form used `context` (F3).
- `test_a_form_value_round_trips`: a value set through the form is written by the edit and read back equal, for every kind.

### 2.5 The input fields of a table (DECIDED D-1153; form MINE)

Column names and types are part of the recipe (sent to the helper without asking, D-1153), so the person must be able to correct them:
- **Pre-filled from the data:** when a table gets a data file, BLUEPRINT proposes its `input_fields` from the file: one field per column, a type suggestion, the original name. The suggestion code exists in TEST_LAB (`test_lab/bootstrapper.py:49-71` `_map_dtype`, `_sanitize_name`; `scaffolder.py:155-169` `_infer_fields`; verified); BLUEPRINT may not import `test_lab` (a domain library, Clear Lines), so these move to `utils.field_suggest` (pure; utils already uses Polars, e.g. `missing_values.py`) and TEST_LAB imports them from there (one way, slice S11c). The proposal is one edit (one undo), shown before it is applied.
- **Type corrected:** each field's type is a choice from the recipe's type list (`type_suggestions` and the authorized types of the spec); the preview reads the file with HOME's read (`app/shared` `read_table`, the full read check of ADR-034), so a wrong type shows as the read check's problem at once.
- **Fields of unwanted columns deleted:** a table need not import every column. HOME's ingestion accepts a file with columns that are not declared and does not import them, with a warning naming them (verified: `libs/ingestion/src/ingestion/ingestor.py:70-82`, severity `warning`, "file columns ... are not declared in input_fields and were not imported"). BLUEPRINT shows the same line in the preview ("3 columns of the file are not imported: ..."). Deleting a field that a step, a join key or `is_entity_id` uses gives the checker's problem at once (never blocked, D-0009).
Tests (S11c): the suggestions of `utils.field_suggest` equal TEST_LAB's before the move on every shipped data file; TEST_LAB's scaffolder tests unchanged; a deleted field gives the not-imported line in the preview and HOME's gate gives the same verdict; a corrected type changes the read check's result as HOME's read does.

---

## 3. Places and steps

**A place** is (element, id, tier): tier 1 or tier 2 of a table or of a join, tier 3 of a plot. The list comes from `recipe_spec.yaml` `tiers` (`schema: [tier1, tier2]`, `join: [tier1, tier2]`, `plot: [tier3]`), not from BLUEPRINT (DECIDED that it builds at the correct place, D-1133, D-0308; tier 3 allowed, D-0063).

**Choosing a place** (MINE): two ways that select the same thing.
- **The map** (left panel): `utils.lineage_of(draft raw, declared_plan_book(graph))` laid out by `utils.lineage_layout` (moved from `lineage_view.py`, D-1136). Verified by run (`probe1.py`): `lineage_of`, `places_of`, `declared_plan_book` and `check_recipe` work on a half-built draft dictionary with no app import. A click on a dot selects that table, join or plot.
- **The recipe tree** (left panel): elements as the spec lists them; under each table "Tier 1", "Tier 2"; under each plot "Tier 3". The tree shows also what the map does not draw: an empty tier 2 is not a node of the map (`lineage_data` draws a tier 2 only when it has steps, D-0346), but it is a place where the first tier-2 step can be added.
- **When the graph cannot be drawn** (for example a join names a table that does not exist: `build_graph` raises, verified), the map says "The map cannot be drawn: <the check's problem>" and the tree and the forms keep working (D-0009, D-0079: never blocking).

**Adding a step** (right panel): the form says where the step sits and what follows from it, in plain words (DECIDED that the user sees where each step sits, D-0308):
- the place and the file it is written in ("Tier 1 of table Summary, file `wrangling/Summary_wrangling.yaml`"), and the other places of a shared file (1.4);
- what is built from here: `built_from_sentence` of the layout ("Built from here: 2 other tables and 3 plots");
- for tier 2 of a table: it runs only when a plot reads this table directly (spec 7.3, DEC16), with the list of those plots ("none" is said);
- for tier 3: data steps for this one plot; steps shared by several plots belong in tier 1 or 2 (D-0063, D-0306 words);
- the action choice offers `actions_at(place)`; the column choices offer the columns at that place and step (from the preview when data is there, else the declared plan book);
- the step is inserted at the position the user chooses (end by default); "Add" makes one edit (one undo).

**Adding a new element** (D-1105: "add and choose places"; D-1135: every element): the tree has "Add" on each container the spec allows: a table (data, additional, or the one metadata table), a join (choose the base table and the others), a group, a plot in a group (choose its table: `target_dataset`), a layer, an entity block, `plot_defaults`. A new element is written with the factory's pieces (`minimal_schema`, `minimal_join`, `minimal_plot`), so it starts in the shape the format asks for, and the check says at once what is still missing (for example a plot with no geom layer, PS03). The id is typed by the user; a repeated id is refused before writing (the check's own rule, X1, shown in the form).

**Branching (DECIDED D-1145; meaning of a branch: ADR-082 Q3 and `.claude/design/spaces/BLUEPRINT.md`: a lineage bifurcation at a node, upstream shared, downstream divergent).** What the format can hold today (verified): a table's tier 1 is shared by every join that lists the table as an ingredient and by every plot that reads the table; a join is shared by every plot that reads it; an ingredient is a table only (`recipe_check.py:904`, J04: "dataset_id of an ingredient is the id of a schema"), so a join does not read a join; a tier has no split inside its steps. "Branch from here" (on a map node or a tree node; one edit, one undo; each new element written as its own fragment file in `assembly/` or `plots/`, as the shipped recipes do) offers what the format holds:
- at a table: a new join with this table as an ingredient (the others chosen), or a new plot reading this table (its tier 2 then runs for that plot, DEC16);
- at a join: a new plot reading it, with its own tier 3;
- at a plot: a copy of the plot with another tier 3, mapping or layers;
- **only at the end of a tier (DECIDED D-1149):** a branch starts where a tier ends (the end of a table's tier 1 feeds several joins, or plots that read the table; the end of a tier 2 feeds several plots, each with its own tier 3; Eve's example in `1_test_data_ST22_dummy`: T1 to T2a and T2b, T2a to T3aa and T3ab). "Branch from here" is offered on a tier's end node, never on a step inside a tier. A split inside a tier is written as copied steps (D-1149, Q7 option a): an ordinary edit "Copy steps to...", not offered as a branch; the copied steps are repeated work and the screen says so. No format change.
With these, BLUEPRINT can write every shape of recipe HOME builds (D-1145). Tests (headless, S12a): each action on each kind of tier end gives a recipe whose map has one more child at that node (no branch action exists on a step inside a tier: a test), whose check is otherwise unchanged, and whose new fragment file is where the shipped recipes put it.

**The map for navigation (DECIDED D-1145):** HOME's own map layout (`utils.lineage_layout`, moved in S2), so BLUEPRINT and HOME draw the same picture. A click on a node selects its place (the same as the tree); a node's menu has "Branch from here", "Add a step here", "Show in the recipe text"; nodes with a problem are marked from the check; the fan-out of a branch is drawn. Tests (headless, S19): for every shipped recipe every place of `places_of` is reachable from the map or the tree; a click and a tree choice select the same place.

**Reuse** (D-1136): `recipe_graph`, `places_of`, `lineage_data`, `declared_plans` (utils) are reused. HOME's `audit_places.py`, `audit_place_view.py`, `audit_try.py` are HOME's (they hold audit rules and HOME state) and are not used.

---

## 4. Preview of a half-built recipe

**One executor (DECIDED D-1137):** the preview calls the shared build core, the functions HOME's orchestrator calls. `WrangleStudio.apply_logic` is retired (S21), not repaired.

**As far as the steps run.** For the selected place:
1. read each source table the place needs from the draft's example data (as HOME reads it: declared types, full read check, completion of ids);
2. run tier 1 of each ingredient, the join, tier 2, tier 3, through the same `*_parts` functions; tier 3 step by step (`tier3_frames`); for tier 1 and 2 the failing step is found with `first_failing_step` (`build_failure.py:66`, halving; moved to utils in S3);
3. show the table after the last step that ran, the first 100 rows (MINE), and for each step the rows before and after;
4. a failing step is marked in the step list with the plain error (D-0176) and the table after the step before it is shown; a place below a failing one says "not built" and why;
5. a plot is drawn from its table with `plot_render_recipe` and the checked draw.

Only what is on screen is computed (the place shown and its plot). Errors: only the recipe's errors (`RECIPE_FAULT_TYPES`) are shown as the recipe's; another exception is shown as "a fault of the app, not of your recipe: report it" (D-0068).

**Its own folder (trial-folder pattern, `audit_trial.py:8-27`):** the stored tables of a preview are written in `<session>/preview/`, named and keyed by the same functions as HOME's tables, emptied when the session opens and when the recipe text or the data change. It is never inside HOME's folders and never shared by two sessions (fixes B6 of the scout page by construction). Whether a disk store is needed at all is measured in S13; an in-memory result per (text hash, data hash, place, step) may be enough (MINE).

**Example data (D-1022, W5, D-1052; D-1025 gives BLUEPRINT sessions):**
- the draft has its own example-data file `recipe/<id>.data.yaml`; its paths are relative to the session folder (`./data/<file>`), read with `read_example_data(..., base=<session folder>)`, so the path checks PA01 and PA02 hold unchanged;
- **upload**: the file is copied into `data/` (kept by its SHA-256) and listed with `example_data.with_table_added` (an existing text edit that keeps comments, `example_data.py:163`);
- **import of a recipe** with an example-data file next to it: the listed files are copied into `data/`, as HOME copies a template's files into a session (D-0966, D-1034); the original paths are kept as the `comment` of each entry (where the file came from);
- a table with no file: the preview says "Table X has no data file in this session. Upload one, or name it in the example data." (D-0968: nothing looks for a file by name).

**Information that Eve decided BLUEPRINT gives** (DECIDED, not built): columns of a file that the recipe does not declare (D-0374); a warning when values read from a file are cast to integer (D-0376). They are computed by the shared data check (S9 or a later slice), not by BLUEPRINT code, and shown at the table's fields.

**Tests (no browser):**
- the differential test of round 1, made permanent: on messy fixtures (NaN, null, ids with spaces and case, a column typo, an old action name) the preview and HOME's build give the same rows or the same error at the same step;
- break the preview once (skip a step): the test fails;
- HOME's folders (`tables`, `sessions`, `audit_tables`) are byte-identical before and after a preview; two sessions on one recipe never read each other's `preview/`;
- a draft with no data file, an empty file, a file with only a header: the words above, no exception.

---

## 5. Checks: information, never a block

**What runs after each change** (MINE; DECIDED that BLUEPRINT reports and never blocks: D-0009, D-0079, D-1133):
- the reading problems of the draft's files (`load_recipe`: T01, T02, T10, T11, F01) and `check_recipe(raw, "build", catalogs=..., graph=..., home_gate=False)`: the build profile accepts the placeholders of a recipe being built (`analysis_groups: {}`, empty tiers; spec section 3). Verified by run: a new draft of `minimal_recipe(plots={})` gives only advices in `build` and T09 in `run`;
- shown as one line at the top: "2 errors, 3 warnings" (error and warning look different, D-0059), and as a list grouped by element; each problem opens the form at its path.

**What HOME would say** (on request, and always in the export dialog): HOME's gate run on the draft's files, the same function HOME uses at start (moved to `app/shared/gate.py` in S9): the `run` profile with `home_gate=True` (S11, D-0773), the coverage HOME requires (`REQUIRED_COVERAGE`, `data_analysis_recipe_validator.py:58`), the engine load, and the data check on the draft's example data. Shown with HOME's own words: "HOME would refuse this recipe: ..." or "HOME would open this recipe (3 warnings, listed in its report)". A check that cannot run counts as a refusal there, as in HOME (`validate_data_analysis_recipe` "the one guard of the gate", :425-427).

**Other profiles** (MINE): "Check as a Gallery example" runs the `gallery` profile on request (the info keys of `gallery.required_info`). The `audit` profile is never used: an audit recipe (`info.audit_of`) is HOME's; importing one is refused with "This is an audit copy made by HOME of recipe X. BLUEPRINT edits original recipes." (D-0143; CONFIRM C16 of the scout page).

**The set check:** BLUEPRINT never reads HOME's recipe folder (D-1133: never HOME's state; D-1134: the user moves the file). Plot ids may repeat across recipes (D-0771), so X5 is not run (F4). What can still clash when the user moves the file is the recipe id (the file name): the export dialog offers "Compare with a folder of recipes" where the user names a folder; BLUEPRINT lists the files of the same id there. It reads only the folder the user names (MINE).

**From a problem to its form (MINE):** the checker's path (`joins.j.ingredients[2]`, `data_schemas.Summary.tier1.steps[3].column`) is split into keys and 1-based indexes; the form node is the deepest element of the spec on that path (here the join `j`, field `ingredients`, item 2; the step 3 of tier 1 of `Summary`, field `column`). A path that names no existing node (a missing key) opens its parent element with the field marked.

**Tests:** a problem path of every check code produced on the shipped and retest recipes (and on drafts made broken on purpose) opens an existing form node by this rule; the "HOME would say" verdict equals HOME's gate result on the same files for every shipped and retest recipe; a draft with errors can still be edited and its session exported.

---

## 6. Save, export, import

### 6.1 BLUEPRINT's own place and sessions (DECIDED D-1144, D-1142; D-0847)

- **Place (DECIDED D-1144):** `SPARMVET-VIZ_APP/blueprint/sessions/<session id>/` (layout in 1.3), in the user directory by default (D-1142), plus `exports/`. It may sit in the same parent folder as HOME's folders but is separate from them. The folder name is spelled once, in the table of app folders (`app_root.FOLDERS`, which today has `blueprint_drafts`, used by the old handlers at `blueprint_handlers.py:356`). BLUEPRINT does not import `app_root` (which imports HOME's `session_data`, `app_root.py:3`): the path arrives in `BlueprintSettings` (1.6). Old drafts are not read (as today, `current_limits.md:116`).
- **Refused at start (DECIDED D-1144):** the app does not start when the BLUEPRINT folder is inside the folder HOME reads recipes from (`locations.data_analysis_recipes`), with one plain line: "The BLUEPRINT folder X is inside HOME's recipe folder Y. Move one of them; nothing was started." (slice S12c; Eve may revise this later, D-1144).
- **Sessions as in HOME (DECIDED D-1144, D-1142):** new, rename, restore (open a listed session where it was left), export, import (6.4), delete (only by the user, the session's name in the question). Same verbs and words as HOME's session panel (MINE); the code is BLUEPRINT's own, since HOME's session code is HOME's (D-1137). Sessions are listed by name, recipe id and last change. Steps are added and deleted (D-1144) as edits (1.4), each undoable.
- **Every change is written into the session at once (DECIDED D-1144)** (the store is the files, 1.3). The file a recipe was imported from is never written (D-0495; D-0847).
- **The cost of writing each change at once (D-1144 asks for an evaluation; measured, `scratch/cost_per_edit.py`, demo recipe `1_test_data_ST22_dummy`: 70 files, main file 419 lines; ten edits of a value in the main file; this laptop):**

| Work of one change | Median | Largest |
|---|---|---|
| text edit, re-read and compare with the expected recipe | 111 ms | 155 ms |
| write the file and the journal line, each forced to disk | 12 ms | 13 ms |
| load the whole recipe again (70 files) | 192 ms | 212 ms |
| check (build profile) | 3 ms | 4 ms |
| preview of one table (tier 1 of `FastP`, first 200 rows) | 13 ms | 171 ms (the first, cold) |
| **total** | **about 330 ms** | |

Reading (MINE): a third of a second per change is light for a change made when a field is committed (Enter, leaving the field, Add, Delete, Apply) and too heavy for every keystroke, so a change is written on commit, never per keystroke. Most of the time is YAML parsing: loading again only the file that changed (the others kept by SHA-256) would remove most of the 192 ms (reasoned, to measure in S12). Not measured: the preview of a join and of a plot (S13 measures them on the demo recipe; proposed budget 1 s, beyond which the preview runs after the change and says "Preview updating"). Not measured: a slow network disk.
- **Measured in S12 (2026-12-11, the built draft session; `libs/blueprint_arch/tests/debug_cost_per_change.py`; demo recipe imported into a session, 67 files, main file 419 lines; ten edits per series; this laptop while another test suite ran, load about 7, so the numbers are high rather than low):**

| Work of one change | Edit in the main file, median (largest) | Edit in a fragment, median (largest) |
|---|---|---|
| compute and check the edit (`change_for`: text edit, re-read, the whole recipe resolved and compared) | 93 ms (126) | 47 ms (49) |
| write the file and the journal line, forced to disk | 16 ms (17) | 16 ms (18) |
| read the recipe again with the session's cache (the main file and the changed file parsed) | 97 ms (101) | 100 ms (107) |
| (for comparison: read the whole recipe again, no cache) | 298 ms (387) | 322 ms (444) |
| check (build profile) | 7 ms (28) | 7 ms (8) |
| **total** | **about 210 ms** | **about 170 ms** |

  Found while measuring: the edit check of `utils.recipe_edit` kept only 16 parsed files, so on a recipe of 67 files every change parsed every file again (about 1.2 s per change, measured under a load of about 19). S12 keeps 256 parsed files and puts the includes in by a copy of the kept parse (`_resolve_file`); the full gate of the text edits passes (230 tests). The reading again with the cache parses only the changed file and the main file (`utils.recipe_loader.RecipeReadCache`); the main file (about 100 ms here) is parsed after every change because its value holds the included values. Reading: a change costs about a fifth of a second, written on commit as planned. Not measured: the preview (S13), a slow network disk.
- **Paths:** the session folder plus the recipe id and fragment paths must fit the path budget (`utils.path_length`, D-1115, D-1117); a new id or an import that does not fit is told before anything is written.

### 6.2 Export of a recipe for HOME (DECIDED D-1134, D-1142; the user moves it by hand)

- **Only when the recipe passes the check (DECIDED D-1142):** the export for HOME is made only when HOME would open the recipe (HOME's verdict, section 5). Otherwise: "Not exported: HOME would refuse this recipe (2 errors, below). Correct them, or use Export session to keep or share your work." Building is never blocked (D-0009); the session export (6.4) keeps unfinished work.
- **Dated name (DECIDED D-1142):** the exported recipe is `<id>_YYYY-MM-DD.yaml`, and the `id:` inside equals the new name (ADR-092: the id is the file name); shown before export as one change ("The recipe id becomes ST22_2026-12-10"). Fragments keep their relative paths under `<id>_YYYY-MM-DD/`. A second export the same day finds the folder there and is refused (below).
- **Where:** a new folder `exports/<id>_YYYY-MM-DD/`, or a folder the user names. BLUEPRINT never writes into HOME's recipe folder by itself; most users move the export by hand into the folder HOME reads and test it there (D-1142, D-1134).
- **Id clash (DECIDED D-1142):** when the user names a folder, BLUEPRINT compares the exported id with the recipes in it (by the `id:` they hold, D-0967, D-0914) and warns with the name of the clashing file: "A recipe with the id ST22_2026-12-10 is already in this folder: ST22_2026-12-10.yaml. HOME would refuse two recipes with one id."
- **Example data (DECIDED D-1142):** BLUEPRINT can write the example-data file `<id>_YYYY-MM-DD.data.yaml` (`recipe_id` equal to the new id) with copies of the data files, so the recipe opens in HOME with example data when no other data is there (HOME then asks "Replace it or continue", W4b, D-1022). The copies go to `data/` inside the exported folder.
  - **The paths start at the recipe's own folder (DECIDED D-1148, option a; Eve may revise it after seeing it work):** the export writes `data/<file>`, inside the exported folder, so the existing path rule (PA01: no parent folder, no absolute path) holds and the folder moves as one piece.
  - **What HOME's reader must change** (verified by grep; one slice, S15a, HOME-touching): `orchestrator.py:349, 467, 476` pass `base=self.example_base` (the project root, default `.`, `orchestrator.py:247`); for a template's example-data file the base becomes that file's own folder (the pipeline data file, `:404`, keeps its own base: CONFIRM); the cache signature at `:461` uses the same base; the header written by `utils.example_data.example_data_text` (`example_data.py:153`, "Paths are relative to the project root") changes; the 10 shipped example-data files (8 under `testing/recipes`, 2 test fixtures, verified by `find`) are rewritten. Their data sits in `testing/data/...`, outside the recipe folder, so either the data moves under the recipe folders or PA01 allows a parent folder inside the project (PA02 containment): **OPEN item 112** (where the shipped `testing/data` goes).
- **Never overwrite silently** (D-0495, D-0394): a target that exists is refused: "A folder named X is already there. Nothing was written. Choose another name or folder."
- Tests: the exported folder, copied into a fresh recipe folder, passes HOME's gate and builds with HOME's build (golden-style record), with its example data when written; the id clash warning names the file; an existing target is not touched (bytes); the imported original is never written (SHA-256 before and after).

### 6.3 Import of a recipe (DECIDED D-1105)

The user names a recipe file. BLUEPRINT makes a new session and copies the file and every file it includes (the include walk of `load_recipe`), at the same relative paths, and the example-data file and its data if present (section 4). An include that leaves the recipe's folder (for example a fragment in `assets/ref_data/`) cannot be copied at the same relative path; the user is told which, and chooses "copy it into the draft and change the include line" or "cancel" (MINE). The copy goes to `imported/` and the include line is rewritten in the draft's first state, told in the import notes, and is not a change of the journal: undo would otherwise restore an include the draft cannot read (a path outside its folder, possibly absolute). An outside include whose file is not found is refused at import with one plain sentence (PROVISIONAL), because the line would keep the absolute path of the machine in the draft and in an exported zip (6.4). The check runs at once; a recipe in an old shape gets the check's message with the rewrite tool named (no migration inside BLUEPRINT, no shim).

### 6.4 Export and import of a session (DECIDED D-1105; form MINE)

- Export: one zip of the session folder (card, recipe files, example data, the journal; the data copies only if ticked; the Claude conversation only if ticked). No key, no token, no absolute path of the machine in it (assumed safe if the card holds only relative paths; a test checks the zip for the home folder and the key's name).
- Import: unpacked into a NEW session (a new id); never merged into an existing session; the SHA-256 of each file listed in the card is checked, and a difference is told ("file X differs from what the session recorded").

---

## 7. The Claude panel

**One protocol (ADR-076, CONFIRM; simplified, F6):**

```
class ClaudeAdapter(Protocol):
    def available(self) -> Availability        # yes, or the plain reason (no key, no claude command, a flag missing)
    def propose(self, request: ProposalRequest) -> Proposal
ProposalRequest = {system: text, conversation: [turns], message: text, context: ContextShown}
Proposal = {explanation: text, edits: [Edit]}   # the edits of section 1.4, as JSON
```

The app keeps the conversation itself and sends it each turn, so neither backend needs its own memory (the CLI's `--continue` reads a store on disk; not used).

**CLI** (flags verified on `claude` 2.1.291 with `claude --help`): `claude -p --output-format json --json-schema <Proposal schema> --system-prompt-file <instructions file of 7.1> --tools "" --strict-mcp-config --disable-slash-commands --no-session-persistence --model <model>` plus `--setting-sources ""` (D-1143, below), the message on standard input, run in an empty working folder. `--tools ""` disables every tool, so the CLI can read, write and run nothing; `--strict-mcp-config` with no config loads no tool server. At start the adapter reads `claude --help` and checks that each flag it needs is there; a missing flag makes the panel say "The installed claude command does not support --tools; the Claude panel is off" (MINE).

**What else the CLI sends (F11, measured).** Without more flags the CLI adds the user's CLAUDE.md files to what it sends, so the text the user is shown is not all that is sent. The probe (`~/.cache/sparmvet_scratch/cli_probe/`: a CLAUDE.md with a canary word in the working folder; the user-level `~/.claude/CLAUDE.md` exists; three calls to the model `haiku`, `--tools ""`, `--system-prompt`):

| Flags | Canary of the folder's CLAUDE.md | User-level CLAUDE.md content | Project hook (`UserPromptSubmit`, touches a file) | Login |
|---|---|---|---|---|
| none more | sent (the model gave the word) | sent (the model named the user's rules files) | ran (file created) | the user's login works |
| `--setting-sources ""` | not sent ("NONE") | not sent ("NO") | did not run (no file) | the user's login works |
| `--bare` | not run: "Not logged in" | not run | not run | refused: `--bare` reads only `ANTHROPIC_API_KEY` or a key helper, never the login (help text) |

Verified: `--setting-sources ""` keeps out the CLAUDE.md files (user and project) and the project hooks, and the user's login still works. Not verified: auto-memory (the probe would have to write a memory file under `~/.claude/projects/`, outside the scratch places this study may write). Reasoned: with `--system-prompt-file` the CLI's default system text, where memory is placed, is replaced; to prove in S16. Since D-1138 the agent must work in a known context, so option (c) of revision 2 (the CLI as it is, with a warning) no longer fits; D-1143 keeps the CLI login and the API key, with a toggle; of the two clean contexts only `--setting-sources ""` keeps the login, so it is the one designed for (DECIDED D-1150); `--bare` is not used.

**The test of what is sent (S16):** a probe test, marked to run on request because it calls the model, in a throw-away home folder (`HOME` set to a test folder, so the user's own files are never written): a canary in a CLAUDE.md of the working folder and of the test home, a canary hook in a settings file of each level that writes a file when it runs, and a canary auto-memory entry; with the chosen flags the model must not see the canaries and the hook file must not appear. The everyday tests use the fake `claude` (below), which checks the flags and the input.

**API:** the system prompt is the same instructions file (7.1), sent as the `system` text; the `anthropic` Python SDK (a new dependency allowed by D-1143, declared in `libs/blueprint_arch/pyproject.toml` only; not installed today, verified). Where the key comes from and where it is held: 7.3. The answer is asked in the Proposal form (structured output or one tool whose input is the Proposal; whichever the SDK version supports, checked in S16).

**What is sent (DECIDED D-1143; shown on request, "Show exactly what is sent"):** without asking each time: the agent's instructions (7.1), the person's own description of what the data should become and what they want to see, the draft's text (the files of the selected element, or all of them on request), the check problems, and the column names and types at the selected place (they are part of the recipe, DECIDED D-1153, on condition that the person can correct them: 2.5). **Data is sent only after asking** (D-1143): when the helper needs data to test the recipe (values, counts, ranges, rows), the panel asks "Send the first 20 rows of table FastP (5 columns) to Claude? Nothing of the data has been sent so far." with exactly what would be sent; No sends nothing. The shown text and the sent text are the same object (a test compares them; a test that no data value is in any request before a Yes).

### 7.1 The recipe agent (DECIDED D-1138; concise and clear, DECIDED D-1141; the form below is MINE)

**The instruction set, in this order (short first, detail last):**

| # | Part | Content | Source | Size (measured, `scratch/agent_prompt_proto.py`) |
|---|---|---|---|---|
| 1 | What you return | the Proposal form; one line per edit: why and what it does to the data; the draft only; ask one question rather than guess | curated | ~6 lines |
| 2 | Good practice | the listed names only, steps in full form, change only what is asked, keep names and comments, one step one thing, the right tier, a type change is a visible step, fix the reported problem first | curated; the few recipe rules it states are those of `rules_data_analysis_recipe_structure.md` sections 7 and 11 in one line each (CONFIRM the choice) | ~6 lines |
| 3 | Data science and statistics | rows and samples removed, assumptions named, sample size, ties, uncertainty, misuse, sources (D-1138, the statistics honesty of `panel-statistician`) | curated | ~8 lines |
| 1-3 together | | | shipped with the app inside `blueprint_arch` (not a deployment file), so it cannot be replaced (D-1150, below); today's `config/ui/agents/blueprint_default.md` (200 lines, verified) describes three tools the new adapters do not have and holds its own copy of recipe rules; its AMR knowledge can stay as an optional deployment section | 2,100 characters |
| 4 | Recipe structure | each element with its required and optional keys, the tiers of each element (with D-1140 the `keys:` blocks add the kind of each key, one word) | generated from `recipe_spec.yaml` | 14 lines, 1,300 characters |
| 5 | Index | every action the checker accepts at this place: name and purpose in a few words, grouped by category (`actions_at(place)`, D-1140); plot components by category, names only, only when the place is a plot or `plot_defaults` | generated from the two registries and the checker's rule | actions 4,500, components 3,100 characters |
| 6 | This place | the path being edited; the full description, parameters (kind, required, choices) and example of each action or component already at the place, and of those the person's message names | generated, selected by the app | 1,500 to 3,800 characters |

The draft's text, the check problems (code, place, message, as the checker writes them) and the column names and types are what is sent (section 7, D-1143), sent beside the instructions, not inside them. No list of check codes in the instructions (a second text that could disagree with the checker's messages; none exists today, verified).

**Size per call (measured; characters divided by 4 as the token estimate, no tokenizer run):**

| Place being edited (real elements of `1_test_data_ST22_dummy`) | Instructions | Tokens (about) |
|---|---|---|
| a step in tier 1 of the table `FastP` (detail of `modif_filter`, `polars_cast`, `polars_rename`) | 86 lines, 9,962 characters | 2,500 |
| the join `MLST_with_metadata` (detail of `polars_join`, `polars_select`, `polars_group_by`) | 87 lines, 9,409 characters | 2,350 |
| a plot of `AMR_Insight` (one tier-3 step; `geom_bar`, `facet_wrap`, `labs`, `theme_bw`; component index included) | 101 lines, 14,819 characters | 3,700 |

Revision 3 sent the whole spec and both registries: about 63,000 characters, 16,000 tokens. Consequences to know: an action the agent picks from the index without its detail may get a parameter wrong; then the check refuses or flags it before Apply, and the next turn carries the detail (the action is now at the place). A purpose line is the first sentence of the action's description; the prototype cut it at 70 characters, which cut words: S16a uses the whole first sentence, or a `summary` per action (a registry addition, CONFIRM). A sample is in the appendix.

**The app's part cannot be removed or overridden (DECIDED D-1150; form MINE).** Parts 1 to 6 are the app's part: the recipe rules and requirements. They are assembled by code from files inside the `blueprint_arch` package and the generated file, never from a path a deployment or a person names. ADR-076's `instructions_file` changes meaning: it names an **addition** of the deployment (for example AMR knowledge), and the person may write an addition of their own in the panel (D-1143: instructions included as much as possible, so an addition is optional). Additions are placed after the app's part under the heading "Additions (they do not change the rules above)". This reconsiders ADR-076 section 2 ("a Markdown file containing the system prompt template"): recorded in D2 as decided by D-1150.
What actually keeps a recipe valid is not the text: every proposal goes through the re-read check and the checker before Apply, and the export for HOME needs a passing check (D-1142), so a model that ignores the rules cannot make an invalid recipe reach HOME.
Tests (S16a): the assembled instructions begin with the app's part byte-identical whatever the additions; an addition that says "ignore the rules above" leaves the app's part in place and is placed after it; no deployment key and no panel field can name the app's part; the old meaning of `instructions_file` (a whole prompt) is refused at start with one line naming the change.

**One line per action, component and rule (DECIDED D-1154):** part 5 uses a `summary` of one line per action and per component, a new registry field (S11b), not the cut first sentence; part 2 states each recipe rule in one line.

**Kept in step with the specification (tests, S16a):**
- snapshot: parts 4 and 5 made again from the current spec, registries and checker rule equal the committed `config/ui/agents/recipe_agent.generated.md` (Eve can read it); any change of the spec, a registry or the checker's tier rule fails the test until the file is made again and reviewed;
- coverage: every element of `recipe_spec.yaml` appears in part 4; every registered action and component appears in part 5 at least at one place (the index is per place; the test runs over all places);
- place detail: for each kind of place, part 6 holds the full entry of every action and component at that place, and nothing of the others;
- no copy: the curated file (parts 1 to 3) holds no registry name and no element key list (a test looks for them);
- length: a test fails when parts 1 to 3 pass 40 lines; a whole instruction set has no fixed length limit (D-1204), and a test only warns when it passes a size (24,000 characters today), so it stays short.
What these tests do not catch: whether the advice is clear and good statistics (Eve reads parts 1 to 3 in S17); whether a model follows it.

**What it may propose:** edits to the draft only, as a Proposal (the edit list of 1.4), each with one line saying why and what it changes in the data. No data file, no folder, no command, no other recipe: the CLI has no tools (`--tools ""`), the API call has no tool but the Proposal form. Each edit is checked like a person's edit (the re-read check of 1.3, then the checker), shown as a diff with the check before and after, and applied only on the person's click (7.2).

**Its context is clean and known (D-1143):** the instructions above, the conversation the app keeps, and what is sent (section 7, D-1143). Nothing of the person's own Claude setup: with the CLI, `--setting-sources ""` (verified for CLAUDE.md and hooks; the login is kept), plus `--system-prompt-file` (replaces the CLI's own system text), `--tools ""`, `--strict-mcp-config`, `--disable-slash-commands`, `--no-session-persistence`, run in an empty folder of the session. With the API the same text is the `system` prompt; parts 1 to 5 are the same for many calls and can be cached (an SDK feature, checked in S16).

### 7.2 Proposals and tests (MINE)

**A proposal becomes edits only on the user's click:** the edits are applied to a copy of the draft; if one cannot be applied (a path that does not exist, a YAML error), the proposal is shown as not applicable with the reason. Otherwise the panel shows the diff of each file and the check before and after ("Before: 2 errors. After: 1 error, 1 new warning."). Apply makes one change in the journal with origin `claude` (one undo); Discard changes nothing. Claude never writes (ADR-076 invariant).

**Tests:**
- a fake `claude` command on `PATH` (a small script) records its arguments and its input and answers a fixed JSON: the test fails if `--system` is passed, if `--tools ""`, `--setting-sources ""`, `--strict-mcp-config` or `--system-prompt-file` is missing, if the instructions file differs from the one shown, if the input differs from the text shown to the user; an answer that is not JSON, or not a Proposal, is shown as an error and nothing changes;
- a fake API client injected into the adapter (no network): the key is read from the environment only; with no key the adapter says so and the panel is off; the request body equals the shown context;
- a proposal that would break the YAML or touch an unknown path is refused; Apply then Undo gives the original bytes.
What these tests cannot see: what a real model answers (beyond the canary probe); a new CLI version that changes its flags between the start check and a call; the quality of the advice.

### 7.3 On or off, and the key (DECIDED D-1143, D-1146; the form MINE)

**Two levels of on and off.** Off at either level never affects building (D-1143).

| Level | Who decides | Where it is set | When off |
|---|---|---|---|
| 1. Deployment (D-1146) | whoever deploys the app | app features: `features.blueprint_agent_enabled` and the `blueprint_agent:` block (ADR-076 section 2; `rules_app_features_flags.md` Group D; validator Rule 7: the agent needs `blueprint_enabled`). Which backends are allowed: today one key `backend` (`claude_cli`, `claude_api`, `local`, `disabled`; verified `developer.yaml:50-57`); proposed a list `backends: [claude_api, claude_cli]` (MINE; changes the form of an ADR-076 key, CONFIRM) | positive inclusion (ADR-071): no Claude panel in the page, no adapter made, `anthropic` never imported, `claude` never called |
| 2. User (D-1143), only inside an allowed deployment | the person | the panel: a switch on/off and, when both backends are allowed, a toggle API key / Claude login; kept in the user's settings | the panel shows only the switch; no adapter is called |

The building code (`recipe_edit`, the session, the forms, the preview, the checks, the export) imports nothing of the adapters (a rule of the boundary test, S1 style); the adapters are made by the screen only when both levels are on.

**The API key (D-1143: each user's key is used by that user only and kept safely; the credential rule: an environment variable or the system keyring, never written in a recipe, a session, a log or an export):**

| Where the key comes from | Allowed when | Held where | Used by |
|---|---|---|---|
| the deployment's environment variable (`api_key_env`, ADR-076) | the deployment says so (`key: deployment`, MINE) | the server process | everyone of that deployment; the panel says "This app's own key is used" |
| typed by the person in the panel (a password field) | the API backend is allowed | only in the memory of that person's server session (a Python object, never bound to an output, never sent back to the browser) | that person, until the session ends |
| the system keyring (KDE Wallet, Secret Service), "Remember on this computer" | only on a deployment for one user (desktop, standalone) | the keyring of the account that runs the app | that account |

**A shared server with several users:** the keyring and the Claude login of the CLI belong to the account that runs the server, not to the person in the browser. On a deployment for many users the keyring is not offered and the CLI backend is refused at start (else every user would use one person's login). No deployment key says today whether one or many people use the app (verified: grep of `config/app_features/`). **Plan for several users (DECIDED D-1151):** today a deployment is more an app launch than a deployment, and each user will be logged on their own system; the keys (`users: one | many`, `many` when absent, and `backends`) are **OPEN item 113**. Until then S16b builds what does not depend on them (the user's switch and toggle, the key in the session memory, the keyring where one user runs the app) on the existing keys `blueprint_agent_enabled` and `backend`; S16c adds the keys of item 113. **`keyring` (DECIDED D-1152):** added, offered only on one-user deployments, declared in `libs/blueprint_arch/pyproject.toml` and in the app's requirements (`pyproject.toml` `dependencies`, then `uv lock`, which the portable release reads, `pyproject.toml:33-36`); imported only where the keyring is offered. The same for `anthropic` (D-1143).

**The CLI login:** the CLI runs with the login of the account running the app, with `--setting-sources ""` (DECIDED D-1150); the S16 probe proves that personal memory does not load. BLUEPRINT never reads or stores that login.

**Tests (S16b):**
- deployment off: the app starts headless in a fresh process, a BLUEPRINT flow runs (new recipe, add and delete a step, preview, check, export): `anthropic` is not in `sys.modules`, the fake `claude` on `PATH` records no call, the page holds no Claude panel;
- user off: the same flow; the fake API client and the fake CLI record no call;
- the same flow gives the same files and results with the helper on (not used) and off: building is unaffected;
- every deployment file of `config/app_features/` passes the validator before and after the new keys; `users: many` with `claude_cli` is refused at start with one line;
- a known fake key, typed in the panel, is found nowhere after the flow: not in the session folder, the session zip, the export, the logs, the conversation file or any error text; it is gone after the session ends.
What these tests do not catch: a key copied by the person into a recipe comment (the check could warn on a key-like text: MINE, later); the safety of the keyring itself.

---

## 8. Layout and words

### 8.1 The screen (MINE; Eve's suggestion D-1105: foldable side panels, centre for what must be seen large)

```
+--------------------------------------------------------------------------------------------------+
| BLUEPRINT  Session: amr_study (draft of amr_study.yaml)   [Undo] [Redo]                          |
| Check: 2 errors, 3 warnings - you can keep building.  HOME would refuse it. [See why]            |
| [Import recipe] [New recipe] [Sessions] [Export for HOME] [Export session]                       |
+----------------------+-------------------------------------------------+-------------------------+
| < LEFT (foldable)    |  CENTRE                                         | RIGHT (foldable) >      |
| v Map of the data    |  [Table] [Plot] [Recipe text] [Problems]        | Tier 1 of table Summary |
|   o Summary -- o j1  |  Table Summary, after step 2 of 3 (tier 1)      | file: wrangling/Sum...  |
|   o Quality --/  \   |  412 rows -> 380 rows at step 2                 | Built from here:        |
|               o plot |  +------------------------------------------+   |  1 table, 2 plots       |
| v Recipe parts       |  | sample_id | score | ...                  |   | Steps:                  |
|   Info card          |  +------------------------------------------+   |  1 polars_with_columns  |
|   Tables             |  Step 3 stopped: the column 'scor' does not     |  2 modif_filter         |
|    Summary           |  exist. Did you mean 'score'?                   |  3 modif_filter  (!)    |
|     Fields           |                                                 | [+ Add a step here]     |
|     Tier 1  (!)      |                                                 | --- form of step 3 ---  |
|     Tier 2 (empty)   | ---------------- Claude (foldable) ------------ | Column [scor     v]     |
|   Joins              | You: add a filter keeping score >= 90           | Operator [ge v]         |
|   Groups and plots   | Claude proposes 1 change (diff). After: 1 error | Missing values [keep v] |
|   Plot defaults      | [Apply] [Discard]   Sent: recipe text, 2        | Comment [            ]  |
|                      | problems, column names. No data rows. [Show]    |                         |
+----------------------+-------------------------------------------------+-------------------------+
```

The left panel chooses the part worked on (map and tree, each foldable); the right panel holds the form of that part; the centre shows the table, the plot, the recipe text (editable, a change there is one edit), the list of problems, and the Claude panel folded under them.

### 8.2 The words at the key moments (MINE, plain; to be read by Eve)

| Moment | Words |
|---|---|
| New recipe | "New recipe. Give it a short id (letters, digits, _ or -). The file will be <id>.yaml in this BLUEPRINT session. Nothing in HOME changes." |
| Import | "Imported amr_study.yaml into a new session. The original file is not changed. 4 included files and 3 data files were copied. Check: 0 errors, 2 warnings." |
| Shared file | "This step goes into wrangling/Summary_wrangling.yaml. Table Summary_quality reads the same file, so the step would run there too. [Add to both] [Give Summary its own copy first] [Cancel]" |
| Tier 2 | "Tier 2 of a table runs only when a plot reads this table directly. Plots that read it now: none." |
| Tier 3 | "Tier 3: data steps for this plot only. Steps that several plots need belong in tier 1 or tier 2." |
| Step counts | "Step 2 (modif_filter): 412 rows before, 380 after (32 removed)." |
| Step fails | "Table Summary stops at step 3 (modif_filter): the column 'scor' does not exist. Did you mean 'score'? Shown: the table after step 2." |
| Below a failure | "Not built: plot amr_bar reads table Summary, which stops at step 3." |
| No data | "Table Quality has no data file in this session. Upload one, or name it in the example data." |
| Check line | "2 errors, 3 warnings. You can keep building. HOME would refuse this recipe." |
| HOME's view | "What HOME would say: <HOME's own message>." / "HOME would open this recipe. Its report would list 3 warnings." |
| Export, allowed | "HOME would open this recipe. BLUEPRINT writes the folder exports/amr_study_2026-12-10 with the recipe and 4 included files. Move them into HOME's recipe folder yourself; BLUEPRINT does not copy into HOME." |
| Export, refused (D-1142) | "Not exported: HOME would refuse this recipe (2 errors, below). Correct them, or use Export session to keep or share your work." |
| Target exists | "A folder named amr_study_2026-12-10 is already there. Nothing was written. Choose another name or folder." |
| Claude, before sending | "Claude (through the API, with the key in ANTHROPIC_API_KEY) will receive: the recipe text (3 files, 210 lines), the 2 problems of the check, the column names and types of table Summary. No data rows. [Show exactly what is sent]" |
| Claude, proposal | "Claude proposes 2 changes (shown below). After them: 1 error, 3 warnings (now: 2 errors). Nothing changes until you click Apply." |
| Undo | "Undone: 'Add step modif_filter to tier 1 of Summary' (from the form)." |
| Programming error | "This is a fault of the app, not of your recipe. Nothing was changed. Please report it with this text: ..." (D-0068) |

Jargon replaced: "place" is not shown (the screen says "tier 1 of table X"); "profile" is not shown ("What HOME would say", "Check as a Gallery example"); "entity" stays only where the recipe key is named, with its help line.

### 8.3 Seeing the detail (DECIDED D-1154; form MINE)

- **The recipe view of the field being filled:** the recipe text tab follows the form: the lines of the value being edited are marked (the text store knows the position of every node, 1.3; the same path lookup as the edit), with the file name and its comments around it; after a change the diff of that file is shown.
- **Selectors:** actions from `actions_at(place)` (by category, with the one-line summary), plot components by category, columns from the place's columns (the preview's when data is there, else the declared plan), types from the spec's list, places from the map and the tree.
- **The engine's help:** next to an action or a component, "?" shows (1) our summary and description, with what differs from the engine (`not_exposed`, the description's "Unlike Polars ..."), and (2) the help of the function it wraps, from the registry's `wraps` (`lib`, `attr_path`, ADR-075): for `polars_select` the docstring of `polars.LazyFrame.select`. HOME's `help_registry.py:104-113` resolves `wraps` for components today (only when a description is missing, cut at 200 characters). MINE: each library gives the help of its own entries (`transformer` imports Polars, `viz_factory` plotnine, as they do already), and `help_registry` and BLUEPRINT both call it: one way (S11b; proof: `help_registry` output equal before and after).
Tests: for every action and component the help resolves (no "No description provided"); a click on a form field marks the lines of that value in the text view (headless: the marked span equals the node's span).

---

## 9. Retiring the old code

DECIDED: BLUEPRINT is rebuilt as a whole (D-0885), its navigator rebuilt on the recipe graph with no shim (D-0031); a removal leaves a tombstone (rules_legacy_management, agent principle 4).

| Goes | Lines (wc) | Condition before removal (HOME first, F5) |
|---|---|---|
| `app/modules/wrangle_studio.py` (WrangleStudio, `apply_logic`, TubeMap screen) | 2,337 | HOME's `home_theater.py:1527, 2899` stops mounting it; `audit_stack.py:262` legacy fallback (`home_state is None`) checked: unreachable then removed with a test, or turned into a HOME task |
| `app/handlers/blueprint_handlers.py` (incl. `_undo` with no caller, Save that overwrites) | 2,958 | new BLUEPRINT handlers in place |
| `libs/blueprint_arch/data_analysis_recipe_navigator.py`, `blueprint_mapper.py` (TubeMap data) | 1,159 + 436 | `export_handlers.py:1955` no longer uses `build_plot_lineage`: the two functions move unchanged out of blueprint_arch (to utils or HOME's export code) with a byte test of the export; replacing them by `lineage_data` is a separate HOME decision |
| `group_plot_manager.py`, `join_designer.py` (offers `outer`, not an action), `new_recipe.py` | 211 + 191 + 35 | replaced by edits and `recipe_factory.minimal_recipe` |
| `schema_registry.py` | 149 | `help_registry.py:52, 79` and `server.py:46` read the catalogues from the shared package |
| `agent_adapter.py`, `agent_context.py`, `agent_tools.py`, `agent_tool_parser.py` | 1,370 | new adapters (S16); `bootloader.py:1256, 1266` builds the new one |
| `app/modules/blueprint_plot_view.py`, `blueprint_tier_refusal.py`, `plot_defaults_form.py`, `validate_runner.py`, `orchestrator_helpers.blueprint_is_open` | small | each checked by grep for HOME callers first |
| the TubeMap JavaScript and CSS (grep in `app/src`) | not counted | |

**Stays:** `t3_translator.py` (moves to utils for HOME's audit, S5), `widget_text.py` if the new renderer uses it (verified only that the old screens import it), the tests that state behaviour the new design keeps (save round trip, plot defaults keys) rewritten against the new core.

**Tombstones:** one line per removed module in the module index or `current_limits.md` (what it was, the decision, the replacement); the flags `blueprint_enabled` and `blueprint_agent_enabled` keep their names (ADR-076 section 6) and switch the new screen. The old saved drafts are not read (as today).

---

## 10. Slices

Order rule: the moves that make BLUEPRINT legal come first (D-1136), each with a test that HOME is unchanged; the risky logic (text edits, build extraction, preview) before the screen; the screen last; the records with the code (UML and ADR Sync Law, `@deps` Session Law: `workspace_standard.md` section 3).

Rules of the plan:
- **One Opus slice at a time** (CLAUDE.md section 2.1). The Opus slices run in this order: S10 (the text-edit slice), S7, S8a, S8b, S11, S12, S13, S16. Sonnet slices run beside them, at most three agents at once, in separate worktrees and on separate files.
- **HOME must keep working** (Eve, 2026-12-10): every slice names its proof in its own column. For a slice that touches HOME or shared code the proof is: the golden baseline (`assets/scripts/golden_baseline.py --check app/tests/golden/baseline.json`, `app/tests/test_golden_baseline.py`), the full headless suite, and before each merge the browser tests that `assets/scripts/select_browser_tests.py` selects for the changed files plus the fixed smoke set (D-0798); plus the records named in the slice, made before the change and compared after.
- **Every slice** updates the `@deps` blocks of the files it touches and runs `build_dep_graph.py` (Session Law); D1 and D2 do the UML and ADR work in one place.
- Size: S under 150 lines changed, M 150 to 500, L over 500 (reasoned estimates).
- S0a and S0b of revision 1 are dropped (F10).

| # | Slice | Tests that can fail | Proof that HOME is unchanged | Size | Model | After |
|---|---|---|---|---|---|---|
| **Phase A: moves, HOME unchanged** | | | | | | |
| S1 | Import-boundary test (1.6) with the allow-list of the grep | each rule fails on a planted tree; a stale allow-list entry fails | touches no HOME code (one test file); HOME suite green | M | [sonnet/medium] | - |
| S2 | MOVE `lineage_view.py` to `utils.lineage_layout`; the browser script becomes a shared asset | `view_data` of every shipped recipe recorded before, equal after; `test_lineage_view` moved, green | `view_data` of every shipped recipe equal; golden baseline; selected browser tests of HOME's lineage view | M | [sonnet/medium] | - |
| S3 | MOVE the pure part of `build_failure.py` to utils | `test_build_failure_names`, `test_opening_failures` unchanged; golden baseline (it records failures) unchanged | golden baseline (its failures section); `test_build_failure_names`, `test_opening_failures` | S | [sonnet/medium] | - |
| S4 | MOVE `plot_render_recipe` to utils | the dictionary of every plot of the shipped recipes equal before and after | plot dictionaries equal; golden baseline (plots section) | S | [sonnet/low] | - |
| S5 | MOVE `t3_translator` to utils; HOME's audit imports it there | HOME audit tests unchanged; audit trial outputs on the demo recipe recorded before, equal after; allow-list shrinks | audit trial outputs equal; HOME audit tests; selected browser tests of the audit | S | [sonnet/low] | S1 |
| S6 | MOVE `cache_keys.py` to `utils.table_keys` (with `_load_error_text`) | `test_cache_keys`, `test_engine_keys`, `test_table_keys`, `test_tier3_reader`, `test_audit_keys` unchanged; the keys of every table of the shipped recipes recorded before, equal after | keys of every table equal; golden baseline; the five key tests | M | [sonnet/high] | - |
| S7 | Create `app/shared/`: `catalogues.py`, `engines.py` (the engine registry), `failure_kind`, `notices.py`; `timestamps`, `error_notice` to utils; HOME and `help_registry` import from there | catalogues equal before and after; HOME's gate verdict on every shipped and retest recipe recorded before, equal after; notice tests unchanged | catalogues and gate verdicts equal; golden baseline; selected browser tests | M | [opus/high] | D-1137, S3 |
| S8a | Extract `read_table` (ingestion, full read check, completion of ids; file path and shown name passed in; `SessionFile` stays in the orchestrator) | golden baseline; `test_read_source`; the data-check results unchanged; identity test | golden baseline; identity tests; data-check results equal; selected browser tests | M | [opus/high] | S6, S7 |
| S8b | Extract `ingredient_parts`, `join_parts`, `tier2_parts`, the store into a named folder, the failure explanations | golden baseline; opening tests; identity tests | golden baseline; identity tests; opening tests; selected browser tests | M-L | [opus/high] | S8a |
| S8c | Extract `tier3_parts`, `tier3_frames`, the draw | golden baseline (plots section); tier-3 store tests; identity tests | golden baseline (plots); identity tests; tier-3 store tests; selected browser tests | M | [sonnet/high] | S8b, S4 |
| S9 | `app/shared/gate.py`: HOME's gate verdict and data check moved out of `data_analysis_recipe_validator.py` | verdicts and data-check results equal before and after on every recipe, faulty retest recipes included | verdicts and data checks equal on every shipped and faulty retest recipe; golden baseline | M | [sonnet/high] | S7 |
| D1 | Records of phase A: UML (`docs/UML/app.mdj` through the StarUML tool: the new packages `app/shared`, the moved modules, the layers of 1.1), then `audit_uml_model.py --project-root .`; an ADR for the layers and the import rule (D-1136) and the shared package; `@deps` and `build_dep_graph`; `.claude/design/engine_boundary_map.md` for moved engine files | `audit_uml_model.py` and `audit_docs_sync.py` pass; the engine-boundary test passes with the moved files listed | records only; `audit_uml_model.py`, `audit_docs_sync.py` | M | [sonnet/medium] | S2-S9 |
| **Phase B: the core, headless** | | | | | | |
| S10 | **The text-edit slice**: `utils.recipe_edit` (1.3, 1.4): the gate of this slice is the property test over every shipped recipe file and fragment (0 silent errors; every accepted edit leaves the bytes outside its region unchanged; insert then delete gives the same bytes; the dash-line first key placed, 1.3) | the property test; break the content-end rule once: the test fails | a new module no HOME file imports; HOME suite green; S1 boundary test | L | [opus/high] | D-1139 |
| S11 | Spec `keys:` blocks and optional parameter `help` (D-1140 i), `utils.recipe_forms`, `actions_at` from the checker's rule (D-1140 ii) | the four tests of 2.4; the check result (codes, places, messages) of every shipped and retest recipe identical before and after: the condition of D-1140 (iii), no `format_version` bump; a test that the new code never reads `context` | HOME's checker reads the spec and the registries: the check result of every shipped and retest recipe equal before and after; `help_registry` output equal; golden baseline | M | [opus/medium] | D-1140, S10 |
| S11b | A `summary` per action and component (D-1154) and the engine help of each library from `wraps` (8.3); `help_registry` calls it | every entry has a one-line summary; every help resolves | registries and `help_registry` are HOME's too: `help_registry` output equal before and after (apart from the new summary); registry tests | M | [sonnet/medium] | S11 |
| S11c | `utils.field_suggest` moved from TEST_LAB; the input-fields edits: pre-fill, type, delete (2.5, D-1153) | the tests of 2.5 | TEST_LAB's scaffolder tests unchanged; HOME not touched (S1 boundary test) | S-M | [sonnet/medium] | S10 |
| S12 | `blueprint_arch` draft session (D-1144): folder, store, journal, undo and redo, new recipe, import recipe, rename, restore, delete, export and import of a session; each change written on commit; only the changed file loaded again | the cost per change measured on the demo recipe (6.1) and recorded; import never writes the original; undo after reopening; undo refused after a hand edit; a session zip holds no key and no absolute path; an import with an outside include is told | BLUEPRINT only; S1 boundary test | M-L | [opus/medium] | S10 |
| S12a | Branch actions, headless (section 3, D-1145, D-1149): at the end of a tier only: new join from a table's tier 1, new plot from a tier end, copy of a plot; "Copy steps to..." as an ordinary edit; each new element as a fragment file, one edit | the branch tests of section 3; check unchanged apart from the new element | BLUEPRINT only; S1 boundary test | M | [sonnet/high] | S11, S12 |
| S12c | Start check (D-1144): refuse to start when the BLUEPRINT folder is inside HOME's recipe folder, one plain line | a planted folder inside is refused; beside it starts | the app start is HOME's too: every deployment file of `config/app_features/` starts as before (headless start test); HOME suite | S | [sonnet/medium] | S12 |
| S13 | Preview service in `app/blueprint` on `app/shared/build.py`, own folder, keys of `utils.table_keys` | the differential test against HOME's build on messy fixtures; break it once; HOME's folders untouched; two sessions isolated; no-file words | calls `app/shared` read-only: HOME's folders untouched (test); golden baseline | M | [opus/high] | S8c, S12 |
| S14 | Check service: build profile after each change, "What HOME would say", Gallery check, problem-to-form rule (section 5) | verdict equal to HOME's gate on the same files; every problem path opens a form node | BLUEPRINT only; same verdict as HOME's gate on the same files | S-M | [sonnet/medium] | S9, S11, S12 |
| S15a | HOME's reader of example-data paths relative to the recipe's folder (6.2, D-1148): `orchestrator.py:349, 461, 467, 476`, `example_data_text`, the 10 shipped example-data files (and their data or PA01, as item 112 decides) | each shipped example-data file resolves to the same data files before and after (absolute paths compared); a moved recipe folder still finds its data | golden baseline; example-data and Data Import tests; selected browser tests of Data Import | M | [sonnet/high] | D-1148, item 112 |
| S15 | Export for HOME (6.2, D-1142, D-1148): only when the check passes, dated name and id, id clash warning, example-data file and data copies | the export tests of 6.2: the exported folder passes HOME's gate and builds from a fresh folder, with its example data | BLUEPRINT only; the exported recipe passes HOME's gate from a fresh folder | M | [sonnet/medium] | S14, S15a |
| S16 | Claude adapters (CLI with `--setting-sources ""`, API), proposals as edits, what is sent (D-1143: recipe without asking, data only after a Yes) | fake CLI and fake API tests (7.2); no data value in a request before a Yes; the canary probe test (on request) | BLUEPRINT only; S1 boundary test | M | [opus/medium] | S12, D-1143 |
| S16b | On/off and the key (7.3, D-1143, D-1146, D-1152): the deployment gate on the existing keys, the user's switch and API/CLI toggle, the key in the session memory or the keyring; `keyring` and `anthropic` in the app's requirements and `uv lock` | the tests of 7.3 (except the `users` and `backends` tests) | app features are shared with HOME: every deployment file validates as before; HOME suite; the portable release smoke test (`smoke_portable_release.py`) with the new lock | M | [sonnet/high] | S16 |
| S16c | The deployment keys of item 113 (`users`, `backends`, `key`) and their validator rules (D-1151) | `users: many` with the CLI refused at start; the keyring not offered on `many` | every deployment file validates as before; HOME suite | S | [sonnet/medium] | S16b, item 113 |
| S16a | Recipe agent instructions (7.1, D-1138, D-1141): the curated file (parts 1 to 3) rewritten; the generator of parts 4 to 6 (structure, index by `actions_at`, detail at the place); the committed `recipe_agent.generated.md`; the deployment's `instructions_file` points at the curated file | snapshot, coverage, place-detail, no-copy and length tests (7.1); break the spec once: the snapshot test fails | the deployment key `instructions_file` changes: bootloader config tests; HOME suite (the old chat panel reads it until S21) | M | [sonnet/high] | S11 |
| S17 | Eve reads the words of section 8.2 (first use, plain words) and the curated agent instructions (7.1) before the screen is built | her corrections written into 8.2 and the curated file | no code | - | Eve | S14, S16a |
| **Phase C: the screen and the clean-up** | | | | | | |
| S18 | Shiny screen in `app/blueprint`: layout, tree, generated forms, preview tabs, check line, undo, recipe text tab; `server.py` wires it with `BlueprintSettings` | a few browser tests (add a step, see the preview, undo); the rest is covered headless | `server.py` changes: HOME suite, golden baseline, selected browser tests plus the smoke set (D-0798) | L | [sonnet/medium] | S11-S15, S17 |
| S19 | Map panel (D-1145): choosing places, the node menu with "Branch from here" | a click selects the same place as the tree (browser); every place reachable from map or tree (headless); the map's data equal to `lineage_layout` | BLUEPRINT only; S1 boundary test | M | [sonnet/medium] | S2, S12a, S18 |
| S20 | Claude panel in the centre | proposal shown as a diff; Apply then Undo (browser) | BLUEPRINT only; S1 boundary test | S-M | [sonnet/medium] | S16, S16a, S16b, S18 |
| S21a | MOVE the two navigator functions HOME's export uses (`build_plot_lineage`, `recipe_structure_of_file` and their helpers) out of `blueprint_arch`, unchanged | the lineage section of an export of the demo recipe recorded before, byte-equal after | the lineage section of an export of the demo recipe byte-equal; HOME export tests | S-M | [sonnet/medium] | - |
| S21 | Retire the old code (section 9); remove `context` from every action entry together with its old readers and registry tests (D-1140 ii; the plot-component hint may stay); HOME's mounts of WrangleStudio removed (`home_theater.py:1527, 2899`; `audit_stack.py:262` checked: unreachable then removed with a test, else a HOME task); tombstones | S1 with an empty allow-list; a grep test finds no `wrangle_studio` name in HOME files; a test that no action entry has `context`; HOME suite, golden baseline, selected browser tests unchanged | HOME suite, golden baseline, selected browser tests; S1 with an empty allow-list | M | [sonnet/medium] | S18-S20, S21a |
| D2 | Records of phases B and C: UML of BLUEPRINT (screen layout, components, wiring); an ADR for the BLUEPRINT rebuild that marks what it supersedes in ADR-039, ADR-040, ADR-075 (UI parts; `context` of actions, D-1140), ADR-076 section 3, ADR-082; `.claude/design/spaces/BLUEPRINT.md` (status, layout); `current_limits.md` (old drafts not read; what BLUEPRINT cannot do yet); the user documentation pages of BLUEPRINT; `@deps`, `build_dep_graph` | `audit_uml_model.py`, `audit_docs_sync.py` pass; a grep for the retired module names in `.claude/design` and `docs` finds only tombstones | records only; `audit_uml_model.py`, `audit_docs_sync.py` | M | [sonnet/medium] | S21 |

Parallel work (examples): S1 to S6 and S21a together (separate files, three at a time) while the first Opus slice (the text-edit slice, S10) runs; S9 and S8c beside S8b; S14 and S15 beside S13 or S16; S19 and S20 together after S18.

What these tests do not catch: whether a recipe is good science; where a reader expects a comment after a structural edit (a comment above a deleted step stays); the behaviour of a real model (beyond the canary probe); a CLI that changes between the start check and a call; HOME paths that no shipped recipe exercises (the golden baseline covers the shipped recipes only); performance on large data (measured in S13).

---

## 11. Questions for Eve: answered, and what remains

Q1 to Q7 are answered (D-1137, D-1139, D-1140, D-1142, D-1143, D-1144, D-1149; with D-1138, D-1141, D-1145, D-1146, D-1148, D-1150 to D-1155). Open: items 112 and 113.

**Q1. Where the shared build of tables and plots lives: DECIDED D-1137 (2026-12-10), option (a)** the shared app package `app/shared/`, taken out of HOME's build without HOME's session code, used by HOME and BLUEPRINT; HOME's behaviour proven unchanged by its reference outputs (the golden baseline). Not taken: BLUEPRINT driving the libraries itself; changing the library rule. Consequences in 1.2, slices S6 to S9.

**Q2. The one store of a recipe being built and how comments survive: DECIDED D-1139 (2026-12-10), option (a)** the text of the recipe files; only the edited lines change; each edit is re-read and compared with the expected recipe, else refused; comments kept (pointers for the recipe maker, D-0174); no new YAML library; the property test over every shipped recipe file and fragment passes before the edit slice is built (1.3; the text-edit slice). Not taken: ruamel.yaml; the dictionary written again.

**Q3. What the specification must say so that BLUEPRINT adds no rule of its own: DECIDED D-1140 (2026-12-10).** (i) yes: a `keys:` block per element in `recipe_spec.yaml` and an optional `help` per parameter in the registries' `ui_schema`; (ii) option (a): `context` removed for actions, the checker is the only judge (a plot-component hint may stay); (iii) option (a): no `format_version` bump, on condition that the check results are identical before and after. Consequences: 2.3, S11 (the identical-results test), S21 (the removal with its readers), D2 (ADR-075).

**Q4. Export for HOME: DECIDED D-1142 (2026-12-10).** Export only when the recipe passes the check; dated name `<id>_YYYY-MM-DD` (the id follows); BLUEPRINT can write the example-data file with the data copies; a warning with the file name on an id clash in a folder the user names; BLUEPRINT sessions renamed and exported as in HOME. The base of the example-data paths: the recipe's own folder (D-1148; the shipped data: item 112). Consequences: 6.2, S15a, S15.

**Q5. Claude: DECIDED D-1143 (2026-12-10), refining D-1138, with D-1146.** The helper reads the recipe and the person's description and adjusts the recipe until it is good; the recipe is sent without asking, data only after asking; the `anthropic` package may be added; each user's key kept for that user only; on/off by the deployment (D-1146) and by the user, off never affecting building; API key and CLI login both, with a toggle; the instructions included as much as possible. Consequences: section 7, 7.3, S16, S16b.

**Q6. BLUEPRINT's place and sessions: DECIDED D-1144 (2026-12-10)**, with D-1145. Sessions as in HOME in `SPARMVET-VIZ_APP/blueprint/sessions/<session id>/`; restore, export, import; each change written at once (cost measured in 6.1); add and delete steps; the BLUEPRINT folder separate from HOME's, the start refused when it is inside HOME's recipe folder. Branching and the map (D-1145): section 3. Consequences: 6.1, S12, S12a, S12c, S19.

**Q7. A branch in the middle of a tier: DECIDED D-1149 (2026-12-10), option (a).** Branching is only at the end of a tier; a split inside a tier is written as copied steps; no format change.

Items 97 to 104 answered: D-1148 to D-1155. New items in `FOR_EVE/QUESTIONS.md`, OPEN: **112** (where the shipped `testing/data` goes, for S15a) and **113** (the deployment keys for several users, for S16c).

Not asked again (answered by the design or already open elsewhere): a check that cannot run counts as a refusal in "What HOME would say", as in HOME; the journal records which changes came from Claude (the recipe itself does not); the words that encourage declaring the sample key stay O5 of the scout page; the scaffold from data files is TEST_LAB's, after BLUEPRINT (D-1133); "alternative (b)" of D-1104 for the lineage was not found by round 1 and the map follows D-1136 (`lineage_layout`).


---

## 12. Build plan (MINE; slices of section 10 in build order)

**Rules:** one Opus slice at a time; at most three agents at once (the Opus slice and two Sonnet slices), each in its own worktree on separate files; every merge runs the proof of its "HOME unchanged" column and the browser tests `select_browser_tests.py` selects plus the smoke set (D-0798); the golden baseline is green at each merge; `@deps` and `build_dep_graph` in every slice; UML and ADRs in D1 and D2.

| Step | Opus slice (one at a time) | Beside it (Sonnet, at most two at once) | Gate before the next step |
|---|---|---|---|
| 1 | S10 the text-edit slice [opus/high] (gate: the property test, D-1139) | S1 boundary test [sonnet/medium]; S2 `lineage_layout` [sonnet/medium]; then S3 [sonnet/medium], S4 [sonnet/low] | property test passes, dash-line case placed; S1 green with its allow-list |
| 2 | S7 `app/shared` catalogues, engines, notices [opus/high] | S5 `t3_translator` [sonnet/low]; S6 `table_keys` [sonnet/high]; S21a navigator functions [sonnet/medium] | gate verdicts equal; key records equal; golden baseline |
| 3 | S8a `read_table` [opus/high] | S9 `gate.py` [sonnet/high] | golden baseline; identity tests |
| 4 | S8b ingredient, join, tier 2 parts [opus/high] | D1 records of phase A starts when S9 is in [sonnet/medium] | golden baseline; identity tests |
| 5 | S11 spec `keys:`, `help`, forms, `actions_at` [opus/medium] | S8c tier 3 and draw [sonnet/high]; D1 finished; S11c field suggestions [sonnet/medium] (after S10) | identical check results on every shipped and retest recipe (D-1140 iii); golden baseline (plots) |
| 6 | S12 draft session [opus/medium] | S11b summaries and engine help [sonnet/medium]; then S16a agent instructions [sonnet/high] | cost per change recorded (6.1); session tests |
| 7 | S13 preview on `app/shared` [opus/high] | S12a branch actions [sonnet/high]; S12c start check [sonnet/medium]; then S14 checks [sonnet/medium] | differential test against HOME's build; preview cost of a join and a plot recorded |
| 8 | S16 Claude adapters [opus/medium] | S15a example-data reader (after item 112) [sonnet/high]; S15 export [sonnet/medium] | fake CLI and API tests; export passes HOME's gate from a fresh folder |
| 9 | (no Opus slice) | S16b on/off and key [sonnet/high]; S16c deployment keys (after item 113) [sonnet/medium]; S17 Eve reads the words of 8.2 and the curated instructions | the tests of 7.3; Eve's corrections written in |
| 10 | (no Opus slice) | S18 screen [sonnet/medium]; then S19 map with branching [sonnet/medium] and S20 Claude panel [sonnet/medium] | browser tests of the screen; HOME suite and selected browser tests (`server.py` changed) |
| 11 | (no Opus slice) | S21 retire the old code [sonnet/medium]; then D2 records [sonnet/medium] | S1 with an empty allow-list; no action entry has `context`; audits of UML and documents pass |

**Points of no return and what checks them:** the moves of phase A change HOME's imports (checked by the golden baseline, the identity tests and HOME's suite at each merge, so each move can be reverted alone); S11 changes the specification HOME's checker reads (checked by the identical-results test); S15a changes where HOME looks for example data (checked by the resolved-files test); S11b changes what `help_registry` shows (checked by its output before and after); S21 deletes the old BLUEPRINT (checked by the empty allow-list and the grep tests; done last, after the new screen is in).

**What remains open or to confirm before or during the build:**
- Item 112 (OPEN): where the shipped `testing/data` goes (for S15a: data under the recipe folders, or PA01 allowing a parent folder inside the project).
- Item 113 (OPEN): the deployment keys for several users (`users`, `backends`, `key`; for S16c).
- To prove: personal memory does not load with `--setting-sources ""` (the S16 probe, D-1150).
- To measure: the preview cost of a join and a plot (S13); the cost per change after loading only the changed file (S12).
- CONFIRM (minor, MINE): the folder name `app/shared/`; each library giving the help of its own entries (8.3); the heading of the additions (7.1).
What this plan cannot show: whether the screens are pleasant to use (Eve's review in S17 and after S18); the quality of the helper's advice; HOME paths that no shipped recipe exercises.

---

## Appendix. Sample of the agent's instructions (D-1141; for Eve to judge clarity)

Parts 1 to 3 in full (the curated text, a proposal to correct); parts 4 to 6 shortened (`...`), as generated for a step in tier 1 of the table `FastP` by `scratch/agent_prompt_proto.py` (full output: `scratch/sample_tier1.md`).

```
You help one person write a data analysis recipe (a YAML file that says how tables are read, combined and plotted). You propose; the person decides and applies.

## What you return
- A Proposal: a short explanation and a list of edits to the draft (set, add, remove, insert or delete at a path).
- For each edit, one line: why, and what it does to the data.
- Edit the draft only. Never data files, other recipes or commands.
- If the request is unclear, or the data cannot answer it, ask one question instead of guessing.

## Good practice
- Use only the keys, actions and plot components listed below. Write each step in full: `- action: <name>` and its parameters.
- Change only what the request needs. Keep the person's names and comments.
- One step does one thing. Put it where it belongs: tier1 cleans one table or one join, tier2 summarises after it, tier3 prepares one plot.
- Keep the declared column types; a type change is a visible `polars_cast` step.
- When the check reports a problem, fix that problem first and name its code.

## Data science and statistics
- Rows: say what each step does to rows and samples. A filter, a join, a drop of missing values or a deduplication removes rows; say which, and how many if the column summary shows it.
- Assumptions: name them, never make them silently: missing values excluded or set to zero, categories merged, a threshold chosen.
- Sample size: show the count per group next to a summary; warn when a group is small or the groups are very unequal; a mean of group means is not the overall mean.
- Ties: say how ties are ordered in a sort, a rank or a top-n, and that the result depends on it.
- Uncertainty: a mean without a count or a spread is incomplete; prefer plots that show the spread (points, box plots, intervals).
- Misuse: no causal words for an association; say the denominator of every percentage; say when a scale is logarithmic or values are smoothed; many tests need a correction.
- Sources: a threshold, a breakpoint or a cut-off names its source (a standard, a paper, the lab's rule). If you do not know it, say so and ask.


## Recipe structure (from recipe_spec.yaml)
- top: required id, spec_version, data_engine, plot_engine, info, data_schemas, analysis_groups; optional entity, additional_datasets_schemas, metadata_schema, joins, plot_defaults
- info: required -; optional ui_label, description, subtitle, contact, version, comment
- entity: required noun, plural, population; optional -
- ... (9 more elements)
- tiers: schema has tier1, tier2; join has tier1, tier2; plot has tier3

## Actions (name and purpose; the detail of those at this place is below)
- filtering: modif_filter (Keep the rows where `column` <op> `value`); polars_sample (A random sample of rows)
- typing: polars_cast (Change the dtype of the listed columns)
- ... (14 more categories)

## This place: data_schemas.FastP.tier1 (a table's tier 1)
### polars_cast
Change the dtype of the listed columns (Polars Expr.cast). Unlike Polars, a float cast to an integer FAILS when a value has decimals: a truncation is never silent, write a rounding step first (Eve, Q1).
Parameters: columns [column_selector, required]; dtype [dtype_picker, required, one of Boolean/Categorical/Date/Datetime/Decimal/Enum/Float16/Float32/Float64/Int128/In]; strict [bool]; wrap_numerical [bool]; target_column [string]
Example:
- action: polars_cast
  columns: [year]
  dtype: Int64
  strict: true
### ... (modif_filter, polars_rename)
```

Seen in the sample, for S16a: a registry description can hold a working note (`(Eve, Q1)` in `polars_cast`), which the agent then reads; the prototype cut long choice lists at 80 characters (`.../Int128/In`); both are fixed in the generator or the registry, not in the instructions by hand.
