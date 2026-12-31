# BLUEPRINT

The one design document of the user space BLUEPRINT (D-1257, D-1260). It replaces the page of 2026-05-20 and takes in the study `.claude/design/studies/blueprint_2026-12/round2/design.md` (revision 6), the review `.claude/design/blueprint_revision/` (2026-11-21) and its `prior_work`, ADR-039, ADR-040, ADR-074, ADR-075, ADR-076, ADR-077 and ADR-082, the BLUEPRINT parts of the rules, the contract and the user book (each source has a checklist in `.claude/design/consolidation/blueprint/`, section 20). Nothing is deleted from the sources by this task; their deletion comes later (D-1258).

**How to read it.** Section 0 says what BLUEPRINT is for and what each function is. Sections 1 to 12 keep the numbering of the study (so that the cross-references in the tasks, the code and the records stay valid): the core without Shiny (1), the generated forms (2), places and steps (3), the preview (4), the checks (5), save, export and import (6), the Claude panel (7), layout and words (8), retiring the old code (9), the slices with their state (10), the questions that were answered (11), the build plan (12). Section 13 is the gating, 14 the hand-over to the other user spaces; 15 to 21 are the book-keeping: what Eve settled (15), what is planned or waiting (16), what is open for her (17), where the built code differs (18), the proposed ledger marks (19), the sources (20) and what is not in this page (21).

| Topic | Where it is described |
|---|---|
| The recipe format, the specification `recipe_spec.yaml`, the checker, the example-data file, the file-name and id rules | `.claude/design/recipe_format_spec.md` |
| The build of tables and plots, the tiers, the stored tables and their keys, the completion of the ids | `.claude/design/data_engine.md` |
| The plot cascade, the plot components and their names | `.claude/design/plot_config_cascade.md` |
| Matching rules, look-alikes, the check of one file (`file_check`), trimming, encodings | `.claude/design/data_matching.md` |
| The flags, the deployments, the `blueprint_agent:` block, the sets of app features, the folder `SPARMVET-VIZ_APP` | `.claude/design/app_features_scoping_guide.md` |
| HOME's sessions, the register, the audit log; BLUEPRINT's own sessions in the same register family | `.claude/design/session_register.md` (section 14 points here) |
| The export bundle of HOME | `.claude/design/export_specification.md` |
| The tools that prepare data (set check, copies, dummy data) and the scaffold's former place | `.claude/design/spaces/TEST_LAB.md` |
| HOME's gate, Data Import, the audit steps and the lineage panel | `.claude/design/spaces/HOME.md` |

## 0. Words, purpose and what the study found

### 0.1 Words and tags

- **DECIDED (D-number)**: a ledger line taken by Eve with status DECIDED. A line named in the "Superseded lines" part of the ledger is never cited as current. In the text, "replaced in part" names the line that replaced it.
- **PROVISIONAL**: a point that no decision covers, kept as the sources keep it; nothing is built on it as if decided.
- **PROPOSAL**: a point that no decision covers, written by the study (called MINE there) and kept as the builder's proposal for Eve to read; it has the weight of PROVISIONAL. It changes no result of the science.
- **CONFIRM**: an ADR or a record with no ledger line (the ADR log is removed later, D-1259), or a reading that has no ledger line.
- **Built** always carries file and line; "not built" means the file is absent on `dev` (checked 2026-12-12).
- **Verified, reasoned, assumed** are the evidence labels of the study; a point of this page that says "verified" was read at file and line or run when the study was written, and is re-checked in section 18 where the code is named.
- **A draft** is the recipe being built in BLUEPRINT (a folder of recipe files in a BLUEPRINT session). **A place** is the tier 1 of a table or a join, a named T2, a named T3, the plot defaults or another part that holds steps or fields. A plot is not a place: it draws and reads a place with `from:` (D-1426). **A recipe** is the format of the specification; HOME runs recipes, BLUEPRINT writes drafts (D-0847, D-0848).
- **User space** means HOME, BLUEPRINT, TEST_LAB, GALLERY. **Code module** means a Python file (`rules_app_structure.md`).

### 0.2 What BLUEPRINT is for, and each function

BLUEPRINT is the user space where a person writes and checks a data analysis recipe: the tables and how they are read, the steps of each tier, the joins and the plots. It is "rebuilt as a whole" (D-0885): its lineage map is redone, the user adds steps to T1 and to named T2s and named T3s, and plots that read them, it has its own read-and-write place for recipes being developed (never HOME's recipe folder, so that nothing is erased), its own sessions, and the elements are added in a form where nothing needs to be typed freehand (D-0885, D-1105). It writes the text of the recipe files and nothing else: HOME runs the recipe. A first version goes into the app now (D-1166, which replaces in part D-0896, D-1104 and D-1133); the study of the later build is done by this page and the slices of section 10.

| Function | Design | Section |
|---|---|---|
| Choose and add places: tables, joins, plots, tiers, plot defaults, info, input fields; every element of the specification can be added | the tree and the map; generated forms (D-1105, D-1140, D-1145) | 2, 3, 8.1 |
| Add, edit, delete and move steps with their parameters; copy steps to another place | forms from `recipe_spec.yaml` and the registries; one text editor of the recipe files (D-1139, D-1140) | 1.3, 2, 3 |
| Branch: a new join from a table's tier 1, a new plot from a tier end, a copy of a plot | at the end of a tier only (D-1145, D-1149) | 3 |
| Rename or delete a named T2 or named T3 (one undoable edit; a delete of a place that is read asks first and names every reader) | the map menu and the place panel; `utils.recipe_branch.rename_place`, `delete_place`; text edit `RenameKey` (D-1463, D-1466; words PROVISIONAL) | 3 |
| Input fields of a table: proposed from the file, type, delete | `utils.field_suggest`, only for a table with no fields yet (D-1153, D-1188, D-1200) | 2.5 |
| Preview of the table and the plot at a place, of a half-built recipe | the shared build in `app/shared` on BLUEPRINT's own folder (D-1137) | 4 |
| Checks after each change; "What HOME would say" | the checker and HOME's gate, information, never a block (D-0009, D-0079) | 5 |
| Undo, redo, and a journal of the changes | a draft session on disk (D-1139, D-1144) | 1.4, 6.1 |
| Save, rename, restore, delete, export and import of a session | BLUEPRINT's own sessions (D-1144, D-1105) | 6.1, 6.4 |
| Export a recipe for HOME, with its example data; import a recipe | only when the check passes; the date in the folder name only (D-1142, D-1382, D-1148) | 6.2, 6.3 |
| New recipe from data files (the scaffold: every column text, the user picks the id and the kind of each table; the joins come later, 2026-12-23) | one scaffolder, in BLUEPRINT (D-1163, D-1188, D-1181; task BP-S12d) | 14.2 |
| The Claude helper: reads the recipe and the user's description and adjusts the recipe until it is good (D-1143); it proposes a list of edits that the user applies or discards (ADR-076 section 5 and the study F6, PROVISIONAL: no ledger line says "no tools" or "the user applies each change") | a specialised recipe agent (D-1138), concise instructions (D-1141), gated by the deployment and by the user (D-1146), clean command line (D-1150), keys per user (D-1143, D-1152) | 7 |
| Help for every action and component at the place | a one-line summary and the engine help from `wraps` (D-1154) | 8.3 |
| The text of the recipe file shown beside the form; editable only with the flag `data_analysis_recipe_edit_enabled` (ADR-075, ADR-077; the study offered it editable everywhere: agent design that keeps the decided flag, PROVISIONAL, section 13) | one edit, re-read and compared (D-1139) | 1.3, 8.1, 13 |
| Hide the nodes unrelated to the selection ("isolate the lineage") | listed as a user function in ADR-082; deferred to v2, no ledger line, no task | 16 |

### 0.3 What BLUEPRINT is not, and the rules that hold everywhere

- **Not a data cleaning tool.** BLUEPRINT writes recipe text; it changes no data file and no id (D-0946, D-0996). Cleaning of files is TEST_LAB's, in copies.
- **No second rule.** The checker (`recipe_check`) is the only judge of what a recipe may hold; the forms are generated from the specification and the registries (D-1140). "BLUEPRINT adds no rule of its own."
- **BLUEPRINT informs and never blocks the building** (D-0009, D-0079): a recipe with problems is shown with its problems; only the export for HOME is refused when the check does not pass (D-1142).
- **Nothing the user wrote is erased** (D-0885, D-0495, D-0847): an import never writes the original; the work lives in BLUEPRINT's own sessions; a name clash is told, never overwritten (D-0390 to D-0394, D-1142).
- **Library-aware** (D-1198): the actions and components offered at a place come from the registries and the checker's rule for that place (`actions_at(place)`), for every engine the app has a library for.
- **Positive inclusion** (ADR-071, D-0007): the BLUEPRINT screen, its handlers and its helper exist only with `blueprint_enabled` (section 13).
- **The recipe author is responsible** for the quality of the recipe (the engine runs any registered step); BLUEPRINT gives information, the person decides (agent principles).
- **A named T3 may be authored** in BLUEPRINT: the data steps that go to a plot are a named T3 that the plot reads with `from:`; a plot holds no steps (D-1426, which reconsiders D-0063; ADR-082 section 4 "BLUEPRINT never authors T3" stays replaced). The node "steps for this plot" is made only by the audit, never by BLUEPRINT (D-1612; check F12 refuses it in the `build` profile). HOME's audit steps stay HOME's (D-0665; `spaces/HOME.md`).
- **"Branch" means** (D-1145, D-1149): a split of the lineage that is made at the END of a tier (a new join, a new plot or a copy of a plot as fragment files); a split in the middle of a tier is written as copied steps. The TubeMap fan-out is the picture of it.
- **Out of scope** (kept from ADR-082 section 6; CONFIRM, no ledger line): real-time collaboration or concurrent editing (one user, one session); a diff viewer or version control of recipes (git is the tool); a migration of recipes when an action is renamed (a script, `ACTION-RENAME-1`; the plot rename is VIZ-RENAME-BUILD-ORDER); a full data profiler; a different library set from HOME's.
- **No cross-space handoff in the app** (ADR-093, `developer_workflow.md`): what BLUEPRINT hands over to HOME is a recipe file the user moves by hand (section 14).

### 0.4 What the study found at its start (F1 to F11) and where each stands now

The table is the study's own, kept as written (section "0. Flags first" of the study, revision 6); the second table says what became of each point.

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

Where each point stands (2026-12-12):

| # | What became of it | State |
|---|---|---|
| F1 | The shared build lives in `app/shared/` (not a library, Clear Lines kept): `build.py`, `gate.py`, `engines.py`, `catalogues.py`, `notices.py`, `failure_kind.py`, `file_check.py` (D-1137, option a; D-1133's "reuses HOME's code" replaced in part by D-1136). Built (slices S7, S8a, S8b, S8c, S9). | DECIDED D-1136, D-1137; built |
| F2 | One writer family: the factory writes new text, `utils.recipe_edit` places it and edits existing text so that comments stay (D-1139). Built (S10). | DECIDED D-1135, D-1139; built |
| F3 | `context` is removed for actions and the checker is the only judge; `actions_at(place)` is built (`libs/utils/src/utils/recipe_check.py:151`); the field itself stays in the registry entries until S21 (section 18, row 3). No `format_version` bump, on the condition that every check result stays identical (tested in S11). | DECIDED D-1140; built in part |
| F4 | `check_recipe_set` no longer exists (the set check X5 was removed 2026-12-11, `rules_data_analysis_recipe_structure.md` section 8); a plot id is unique per recipe, repeats across recipes are allowed (D-0771, D-1168). BLUEPRINT runs no set check. | DECIDED D-0771, D-1168; built |
| F5 | HOME no longer imports BLUEPRINT code for the audit or the export (S5 `t3_translator`, S21a the two navigator functions); the mounts of the old `WrangleStudio` in HOME remain until S21 (section 18, row 2). | DECIDED D-0885, D-0031, D-1136; S21 open |
| F6 | ADR-076 section 3 (seven tools, a tool loop) is replaced: Claude gets no tools and answers with a list of edits in a fixed form; "the agent never modifies the recipe directly, a diff is shown, the user applies" is kept (section 7). | DECIDED D-1138, D-1143 (ADR-076 section 3: no ledger line, replaced by them) |
| F7 | ADR-082 section 4 "BLUEPRINT never authors T3" is replaced by D-0063; the page follows D-0063 (section 0.3). | DECIDED D-0063 |
| F8 | The moves out of `app/modules` were done as their own slices with HOME's golden baseline unchanged (S1 to S9, all merged). | built |
| F9 | The text store edits the text at the positions the YAML reader reports; no comment-keeping YAML library (D-1139); the property test over every shipped recipe file and fragment is the gate (`libs/utils/tests/test_recipe_edit_property.py`; the fixed sample runs by default, the full run with `SPARMVET_FULL_RECIPE_EDIT_GATE=1`, D-1197). | DECIDED D-1139, D-1197; built |
| F10 | The swallowing `apply_logic` (`app/modules/wrangle_studio.py:2325-2336`) and the `--system` argument of the old CLI adapter (`libs/blueprint_arch/src/blueprint_arch/agent_adapter.py:277`) are still in the old code; both retire with S21; the new CLI adapter (`app/blueprint/helper_adapters.py`, S16) passes no `--system` and disables every tool (`--tools ""`); nothing new calls the old code. | S16 built on branch, S21 open |
| F11 | The CLI is started with `--setting-sources ""` so that the user's CLAUDE.md files and project hooks are not loaded and the login is kept; the app's part of the instructions cannot be removed or overridden (D-1150). The new code (`libs/blueprint_arch/src/blueprint_arch/recipe_agent.py`) is built; the adapter that runs the CLI with that flag is built on branch `task/bp-s16` (`app/blueprint/helper_adapters.py:128`; section 7.2, Built state); the canary probe runs on request. | DECIDED D-1150; adapter built, awaiting review |

## 1. The core without Shiny

### 1.1 The import rule (DECIDED D-1136, refines D-1133)

BLUEPRINT imports the recipe specification and the libraries; it never imports HOME's handlers or HOME's app modules. A piece BLUEPRINT needs that sits in HOME's modules today is moved first, without changing HOME's behaviour. A test fails when BLUEPRINT imports HOME.

The layers of the design (PROPOSAL, inside that rule):

```
libs/utils (Tier 1, pure: polars + pyyaml only)
  recipe_spec.yaml, recipe_check, recipe_loader, recipe_graph, lineage_data, declared_plans, example_data   (exist)
  recipe_factory (the one writer) + recipe_edit (NEW: text edits that keep comments)
  recipe_forms (NEW: form descriptions from the spec and the catalogues; actions_at(place))
  lineage_layout (MOVED from app/modules: layout and words of the map)
  build_failure (pure part MOVED from app/modules: first failing step, plain error texts)
  plot_render_recipe (MOVED from app/shared/opening_build.py)
  t3_translator (MOVED from libs/blueprint_arch: used by HOME's audit only)
  table_keys (MOVED from app/modules: the keys of stored tables, ADR-089/ADR-101; imports utils only)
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

**Eve's choice (D-1137): (a)**, in the folder `app/shared/` (folder name PROPOSAL). Not taken: (b) BLUEPRINT driving the libraries itself (two builds), (c) changing the library rule (ADR-099). (d) stays possible later as a refactoring of (a). The reasons below were the recommendation; they stay as the record of the consequences. (a) and (d) both give one executor; (a) is a move, (d) a redesign, so (a) carries less risk to HOME now, and (a) can become (d) later by handing the three library calls in and moving `build.py` to utils. (a) is the only option of the first three where "the same data and recipe give the same result" holds in BLUEPRINT and HOME by construction. The cost is a careful extraction with a strong HOME-unchanged test that exists already: `assets/scripts/golden_baseline.py --check app/tests/golden/baseline.json` (row count, ordered columns and types, content hash of every tier-1, tier-2 and plot table of the shipped recipes, and the same failure for a recipe that fails) and `app/tests/test_golden_baseline.py::test_the_shipped_recipes_still_build_the_same_tables` (verified present). Added to it: an identity test (`orchestrator.tier3_frames is app.shared.build.tier3_frames`, and the same for each extracted function) so that the code is not copied back.

**What the orchestrator imports, and where each goes** (verified `orchestrator.py:17-31`; review 3.4):
- `cache_keys.py` (567 lines, the keys of every stored table, ADR-089 and ADR-101): imports only utils and the standard library, except one late import of HOME's `_load_error_text` (`cache_keys.py:548`). It moves to `libs/utils` as `table_keys` with that small function (pure). The preview names and checks its stored tables with the same keys as HOME ("same key, same table").
- `session_data.py` (`SessionFile`, `user_file_name`, `orchestrator.py:23`): stays HOME's. The split is in the interface: the shared `read_table` takes the resolved file path and the name to show in messages; the orchestrator resolves both from its session files as today. BLUEPRINT resolves them from its example-data file. No HOME session code reaches `app/shared`.
- `engine_registry.py`, `build_failure.py`: to `app/shared` and utils (above). `opening_build.py`'s `draw_plot_proof` and `plot_render_recipe`: the draw goes to `app/shared/build.py`, the recipe dictionary to utils.

### 1.3 The draft and its one store (DECIDED D-1139, option A)

**What a draft is (PROPOSAL).** A BLUEPRINT session holds one recipe being built. On disk, in BLUEPRINT's own place (section 6):

```
<app folder>/blueprint/sessions/<session id>/
  session.yaml          the session card: id, name, created, recipe id, where it was imported from (path and SHA-256), session format 1, spec format_version
  recipe/<id>.yaml      the recipe file
  recipe/<id>/...       its included fragments, at the same relative paths as the original
  recipe/<id>_guide.md the guide of the recipe, when the imported recipe has one (D-1634); the tab Guide shows it for reading only (section 8.5); BLUEPRINT does not edit it or ask for it (D-1656, D-1657)
  recipe/<id>.data.yaml the example-data file of the draft (D-1022), paths relative to the session folder
  recipe/data/          copies of the data files (uploads, or the files of an imported example-data file); paths start at the recipe's folder and the export carries `data/` (D-1148)
  journal/              the edit journal (one line per change) and the earlier texts of the changed files (by SHA-256)
  preview/              the tables the preview stored (trial-folder pattern, section 4); emptied when the session opens
```

**The one store is the text of the recipe files** (PROPOSAL). The recipe as a dictionary (`raw`), the include map, the problems of the check, the graph and the map are all derived from the text after each change (recipes are small: the ST22 recipe is 419 lines plus its fragments; a re-read is milliseconds, assumed, to measure in S12). Nothing edits the dictionary directly, so the dictionary and the text cannot disagree. Reasons:
- comments and layout of a hand-written file survive by construction: an edit replaces only the bytes of the value it changes (D-0174, D-0495; spec 6.2);
- the draft's files are real recipe files, so HOME's own file-based gate (`checker_problems` plus `engine_load_problems`, `data_analysis_recipe_validator.py:413-428`) runs on them unchanged once moved to the shared package: BLUEPRINT shows exactly what HOME would say;
- a save with no edit is byte-identical; undo is byte-exact; a crash loses nothing (each change is written).

**How the comments of a hand-written file survive: options.**

| Option | How | For | Against | Evidence |
|---|---|---|---|---|
| **A. Text edits at PyYAML's positions** (chosen, D-1139) | `yaml.compose` gives every node its start and end position; an edit replaces, inserts or deletes the text of one value; the new text is made by the factory's dumper (`recipe_text`) and indented to its place. | No new library. Every untouched byte stays. The technique is already used in four modules of `libs/utils` (`recipe_migration.py` "edits the TEXT at the positions the YAML parser reports", `strict_form_migration.py`, `contract_migration.py`, `engine_keys_migration.py`). | Own code (about 300 to 400 lines with tests, reasoned). Comments INSIDE a replaced value go with it; a comment line just above a deleted item stays where it was; a flow-style value (`tier1: {steps: []}`) is rewritten in block style when an item is added to it. | Prototype version 2 and its property test over every shipped file (results below). |
| B. ruamel.yaml round trip | Load into a commented tree, change it, dump. | Mature; handles moves. | A new library (D-0174: Eve's yes). With no edit at all, 60 of 126 shipped files change bytes; `!include` needs its own constructor and representer; the placement of comments after a structural change is the library's choice, not visible. | run (`rt.py`) |
| C. Dictionary store, written again | Edit `raw`, write with `recipe_text`. | Simplest code. | Loses every `#` comment and the include layout: against D-0174, D-0495 and spec 6.2. | factory docstring |

**The check of every edit (PROPOSAL, after the review):** an edit is computed twice, on the recipe in memory (the intended recipe) and on the text. The new text is read back; if it does not read, or if what it reads differs from the intended recipe, the edit is **refused** with the reason and nothing is written. "Valid YAML" is not enough: the first prototype's delete removed two steps and still read as valid YAML (found by the review). With this check a fault of the placement can only show as a refusal, never as a silent wrong recipe.

**Rules of placement (PROPOSAL):** a span ends at the content end of its node (PyYAML's end mark of a block collection lies at the next token; `utils.recipe_migration._content_end` already encodes this); an edit inside a flow collection (`{}`, `[]`, `{steps: []}`, `{p: 1}`: the shapes a new draft has) rewrites the outermost flow ancestor in block style; an `!include` value keeps its tag; when an edit cannot be placed safely it replaces the whole value and the user is told which comments were inside it; a comment line above a deleted item stays where it is.

**Prototype version 2, re-run (verified, `scratch/property_test.py`, output `property_test.out`, 492 s):** every node of the 134 shipped recipe and fragment files (`testing/recipes`, `assets/gallery_data`), seven edit kinds (set a scalar, set a collection, add a key, remove a key, insert an item at the start, middle and end, delete an item, insert then delete): **18,528 edits, 0 silent errors, 0 crashes.**
- 17,883 accepted; each read back equal to the intended recipe, and the bytes outside the replaced region were unchanged in every accepted edit. 3,651 of them went through the flow-to-block rewrite.
- Insert then delete: 443 gave the original bytes exactly; 404 passed through a flow rewrite (the flow line comes back in block style, equal as a recipe, not byte-compared).
- 645 refused (3.5 %), each with its reason and nothing written. 93 are legitimate (the item or the file would become empty). The rest (552) are placement cases the prototype does not handle yet, mainly the first key of a list item written on the dash line (`- action: ...`): removing or replacing that key breaks the item. **the text-edit slice must place this case**; the check made each of them a refusal, never a silent change.
- The defects the review found (delete took the next item; add on `{}` and on `{p: 1}`; the `!include` tag lost on set) pass their spot checks.
- What the property test does not cover: edits of several values at once (a proposal is applied edit by edit, each checked), hand-written files unlike the shipped ones (each edit is still checked), where a reader expects a comment after a structural edit.

**The gate of the text-edit slice (D-1139; S10 in the table):** the property test runs over every shipped recipe file and fragment before the edit code is built into BLUEPRINT; pass = 0 silent errors and 0 crashes, every accepted edit leaves the bytes outside its region unchanged, and the dash-line refusals are gone.

The duplicated helpers (`_find`, `_pairs`, `_line_start`, `_pair_span`, `_apply`) of the migration modules (verified: three copies, `recipe_migration.py:66-89, 352`, `strict_form_migration.py:40-66`, `contract_migration.py:35-62`) are what option A needs once. **PROPOSAL:** write `utils.recipe_edit` as the one place; the migration modules may move onto it later (not part of BLUEPRINT's slices; they are one-off tools).

### 1.4 The edit list and undo (PROPOSAL)

An **edit** is a small value with a path in the resolved recipe (the path the checker prints in `Problem.path`):
`SetValue(path, value)`, `AddKey(path, key, value)`, `RemoveKey(path)`, `InsertItem(path, index, value)`, `RemoveItem(path, index)`, `MoveItem(path, from, to)`, `ReplaceFile(file, text)` (the YAML text tab when the edit flag is on, section 13, or a pasted file), `AddFile(file, text)` (a new fragment), `SplitInclude(path)` (give one place its own copy of a shared fragment).

Applying an edit:
1. resolve the path through the include map: which file holds this value, and the path inside that file (an `!include` scalar is followed into its file, `config_loader.py:55` relative to the recipe folder);
2. if that file is included at more than one place, the edit is not applied silently: the caller gets the list of the other places (the ST22 recipe includes `Summary_input_fields.yaml` for two tables, verified) and the user chooses "change both" or "give this table its own copy first" (`SplitInclude`);
3. compute the new text with `utils.recipe_edit`; re-read it; if it no longer reads as YAML, the edit is refused and nothing changes (invariant);
4. write the file, append a journal line `{n, time, origin: form | text | claude | import, what (plain sentence), files: {path: [sha before, sha after]}}` and keep the text before (by SHA-256);
5. derive again `raw`, the problems, the graph.

**Undo** puts back the texts before of the last change (byte-exact); **redo** puts back the texts after; a new change after an undo clears the redo list (the screen says "Redo is no longer possible after a new change"). Undo of `AddFile` or `SplitInclude` deletes the file it made. Before restoring, the current SHA-256 of each file is compared with the journal; a file changed outside BLUEPRINT (edited by hand in the session folder) is not overwritten: "The file X was changed outside BLUEPRINT; undo stopped. Nothing was changed." The depth is the whole session (PROPOSAL; the journal is on disk, so undo works after reopening a session); the journal keeps whole texts per change, small for recipes (the ST22 recipe and its fragments are tens of kilobytes) and said in the session card. A Claude proposal applied is one change (one undo). Tests without a browser: the property test of 1.3 (the gate of S10); undo of N random edits gives the original bytes; undo after a hand edit of a session file is refused; redo is cleared by a new change; a shared fragment is reported.

### 1.5 Where each piece lives, checked against Clear Lines

| Piece | Place | Imports | Legal? |
|---|---|---|---|
| `recipe_edit`, `recipe_forms`, `lineage_layout`, `build_failure` (pure part), `plot_render_recipe`, `t3_translator`, `table_keys`, `timestamps`, `error_notice` | `libs/utils` | pyyaml, polars, utils, standard library | yes (Tier 1) |
| `failure_kind`, `RECIPE_FAULT_TYPES` | `app/shared` | needs `viz_factory.parameters.ComponentParameterError` (`build_failure.py:35`) | yes (Tier 3); cannot go to utils |
| Draft session, journal, import and export, Claude adapters | `libs/blueprint_arch` | utils, pyyaml; the adapters import `anthropic` (D-1143) and `keyring` (D-1152) lazily, but both are declared in the app `pyproject.toml` only (D-1152), not in `libs/blueprint_arch/pyproject.toml` | yes (Tier 2) |
| catalogues, engine registry, build core, HOME gate, data check, notices | `app/shared` | transformer, viz_factory, ingestion, utils, shiny (notices) | yes (Tier 3), D-1137 |
| preview service, Shiny handlers, `BlueprintSettings` | `app/blueprint` | libs, `app.shared` | yes |

D-1136 lists `blueprint_arch` among the shared libraries; the Draft is BLUEPRINT's own state, so it goes there rather than into `libs/utils` (PROPOSAL; the coordinator's note allows "draft model, edit list, undo" in utils; I keep utils for what HOME or scripts can also use: the text edits, the forms, the layout).

### 1.6 The import-boundary test (DECIDED that it exists, D-1136; form PROPOSAL)

One test file on the pattern of `libs/utils/tests/test_engine_boundary.py` (imports read with `ast`, also inside functions; each rule shown to fail on a small tree the test builds). Rules:
1. the new BLUEPRINT code (`libs/blueprint_arch/**` after S21, `app/blueprint/**`) imports nothing from `app.modules`, `app.handlers` or `app.src`; it gets the deployment's settings from `server.py` as a value (`BlueprintSettings`: the BLUEPRINT folder, the flags, the agent configuration, the palettes), not by importing the bootloader;
2. `app/shared/**` imports nothing from `app.modules`, `app.handlers` or `app.src` (so it cannot carry HOME in);
3. HOME's files import nothing of BLUEPRINT (`blueprint_arch`, `app.blueprint`, the old BLUEPRINT modules); today's imports are in a named allow-list (below), each with the slice that removes it; the test fails when an entry is stale, and the list is empty after S21;
4. `libs/utils` imports no other library of the repository; a domain library imports only utils (the `test_lab` exception kept). No test enforces Clear Lines today (verified: none found by grep).
The old BLUEPRINT files (`blueprint_handlers.py`, `wrangle_studio.py` and the modules they alone used) were deleted in S21 (commit cc7132093); `app/tests/test_import_boundary.py` now checks that no file of HOME's tree names them (rule 5); rule 1 applies to the new code from its first line.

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
| notices with a result id | `notification_utils.py` + `result_lines.py` in `app/modules` (Shiny, pure) | move to `app/shared/notices.py` (S7); HOME imports them there |
| times | `timestamps.py` in `app/modules` (pure) | move to utils (S7) |
| plain error notices | `error_notice.py` in `app/modules` (utils only) | move to utils (S7) |
| "computes only when open" | `orchestrator_helpers.blueprint_is_open`, `safe_input` | BLUEPRINT's own (it reads its own tab); `safe_input` moves to `app/shared` if HOME and BLUEPRINT both need it |
| error rendering | `app/src/render/pipeline_error_renderers.py` (`render_blueprint_inline`) | BLUEPRINT's own renderer of a `Problem` in `app/blueprint` |
| path length | `app/modules/name_budget.py` (imports `app_root`, `orchestrator`) | `utils.path_length` directly |
| plot defaults form, tier refusal, plot view, validate runner, load-or-problems | `plot_defaults_form`, `blueprint_tier_refusal`, `blueprint_plot_view`, `validate_runner`, `data_analysis_recipe_validator` | replaced by `recipe_forms`, `actions_at`, `app.shared.build`, `app.shared.gate`; the old ones go in S21 |
| data changed during a build | `data_change_notice` | the words move with `app/shared/build.py` (S8b) |

What the test cannot see: an import done by text (`importlib` with a computed name), a dependency through a file path (reading HOME's folders by path); the second is covered by the isolation tests of section 4.

### 1.7 Fit with the renewal (WORKBENCH `PLAN.md:147`, study V section 14)

PLAN.md O1 (c) leaves open whether recipe editing is a layer outside or inside the app; study V section 14 proposes BLUEPRINT in layers L0 (schema completion in an editor), L1 (check), L2 (scaffold), L3 (preview), L4 (assistant), L5 (form editor, "hard; only if L0-L4 fail"), and "not planned: graph editor, 20-step undo, branches". The design keeps every layer headless so the rewrite can keep the core (reasoned):
- the spec additions of section 2 (kinds, choices, descriptions of every key) are what an editor schema (L0, a JSON Schema for VS Code) is generated from; one slice can generate it later (PROPOSAL, not in this plan);
- the check (L1) is `check_recipe` (exists); the preview (L3) is the shared build core plus the Draft, both without Shiny; the assistant (L4) is the adapter plus the proposal check, without Shiny; the form (L5) is data (`recipe_forms`) plus a thin renderer: only the renderer is Shiny;
- undo is a journal of text changes, close to what git gives (study V's "editor undo, git");
- what the rewrite would throw away: the Shiny screen (S18 to S20). If the rewrite changes the recipe language (T2 options b or c), the spec-driven pieces change with the spec, and the pattern carries over.

---

## 2. Generated forms

### 2.1 How (PROPOSAL)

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
| | `tier1` | step list (see `tier`) |
| | `tier2`, `tier3` | the named T2s and named T3s of the table, by id (see `named_t2`, `named_t3`) |
| `field` | `type` | choice of the Polars types a text file can hold (`utils.polars_types.text_dtype_names`) |
| | `ui_label`, `original_name` | texts |
| | `categories` | ordered list (for Enum) |
| | `scale` (required), `precision` | numbers (Decimal). The fields table has a box for `scale`; its placeholder says how many digits after the point the data file has, and nothing is written from it |
| | `format`, `time_unit`, `time_zone` | texts and choices (dates) |
| | `is_entity_id` | yes/no, with one line saying why it matters (D-0500; the words are O5, open) |
| | `null_values`, `strip` | as on the schema, marked "override" |
| `join` | `ui_label`, `description`, `comment` | texts |
| | `from` | ordered list of table ids (the first is the base, said in the form) |
| | `tier1` | step list (the joins and the steps shared by everything built from the table) |
| | `tier2`, `tier3` | the named T2s and named T3s of the joined table, by id |
| | `labels` | mapping column to display text |
| `group` | `ui_label`, `description`, `comment` | texts |
| | `plots` | ordered list of plot entries (up and down: the tab order, spec section 5 category 3) |
| `plot` | `plot_engine` | choice (`ENGINES`), optional |
| | `ui_label`, `description`, `comment` | texts |
| | `taxonomy` | one choice per axis of `gallery.axes` from `gallery.terms` |
| | `from` | choice of a table, a named T2 or a named T3 (the place the plot draws from; recipe_spec `recipe.places`) |
| | `mapping` | rows of aesthetic and column; columns from the place's columns |
| | `layers` | list of `layer` |
| | `theme` | choice from `catalogs.themes` |
| | `facet_by`, `palette`, `labels`, `guides`, `filters` | see 2.3: their value form is not machine-readable today |
| `named_t2`, `named_t3` | `ui_label` (required), `from`, `steps` (at least one), `why`, `description`, `data_engine` | texts and choices; `from` of a named T2 is the table it sits in, `from` of a named T3 a named T2 of that table |
| `tier` | `steps` | ordered list of steps; each step: action choice from `actions_at(place)`, then the action's `ui_schema.params` form, then `comment`. `id` is never written by BLUEPRINT (audit only, spec 7.5) |
| | `data_engine` | choice, optional |
| `plot_defaults` | `palette`, `theme`, `layers`, `random_state` | as on a plot; `random_state` a whole number |
| `layer` | `name`, `params`, `comment` | component choice from `catalogs.components`; params from `COMPONENT_SCHEMAS[name].params`; a key-value editor for the 11 components with free arguments (verified count) |
| `tiers` | (data) | which tiers each element has: the source of the places (section 3) |
| `reserved_schema_ids` | (data) | the id of the metadata table: not offered as a table id |
| `completion` (block) | `keys`, `marker_pattern`, `marker_suffix`, `starting_meaning` | used by the `schema.completion` form |
| `renamed`, `old_shapes`, `removed`, `renamed_types`, `type_suggestions` | (data) | not forms: the check's messages for an imported old recipe say what to write now; BLUEPRINT does not migrate a recipe itself (no shim) |
| `gallery` | `axes`, `terms`, `display`, `companion_files`, `required_info` | taxonomy choices; the Gallery check |

**Built 2026-12-26 (item 464, D-1878; words PROVISIONAL).** The right panel holds, under the single keys of the chosen part (one Save, one change), groups of boxes with a Save each:

| Chosen part | Groups |
|---|---|
| Table | how the file is read (`source.type`); what an added line means (`completion`, data tables and metadata); the engine of tier 1 |
| Fields | "All keys" of a field opens every key it may hold (a key of another type is offered only when the field holds it); "Add a field" (name and type, the type is not guessed) |
| Join | `from` (chosen tables, in the order chosen); the engine of tier 1 |
| Plot | the mapping (aesthetic and column); the layers (add, up, down, remove; "Arguments" opens the boxes of the component); the Gallery axes of a recipe that is a Gallery example |
| Info card, Entity, Plot defaults | offered also when the recipe does not have them; the first value written makes the section. Plot defaults has the layers too |

Rules of these boxes: a box left as it is writes nothing; a box emptied takes its key away (never writes false); one Save is one change that Undo takes back; the recipe text keeps its comments and order. A form never writes over what another writer (another window on the same draft) changed since it was drawn: the form of a step or a layer compares its element, the form of a table, a field or a plot compares what its boxes write, a row of the list of fields compares its field; it then says "What you clicked was changed or moved meanwhile. Nothing was changed; it is shown again as it is now." (words PROVISIONAL; code `app/blueprint/open_forms.py`). The same holds for every other control that writes (words PROVISIONAL): "Apply this text" (the whole file as the box showed it; refused, the box keeps what was typed and a button shows the file as it is now), Undo and Redo (the journal as long as the button was shown with), the upload of a data file (the file listed for the table), "Delete this place" (the question and the place's content) and "I checked it" (the recipe and the guide). The Claude helper's Apply refuses a file changed since the proposal. Not covered, because there is nothing to compare: "Delete" of a whole draft in the list of sessions (it asks first). "This is right" only adds one sentence to a list, and adding a table, field, step, layer, place or plot adds without replacing (refused when what it adds to is gone, below). A column list offers only what a step makes or a table declares, never a name that a step only reads. The joined table of a join step is chosen from the tables of the recipe. A recipe counts as a Gallery example for the axes when a plot already has `taxonomy` or `info` holds `submission_date` or `source_url` (the builder's reading, to be decided). A refused change keeps what was typed in its box: the forms, the scale and format boxes of the list of fields, and the tab "Recipe text", where the reason is shown beside the box, with the line when the text does not read. What is typed in that tab and not applied is kept, per file, when the box is drawn again, until it is applied or taken back with "Show the file as it is now". Each redraw of the page reads the draft again, so Undo and Redo act on what is shown.

**A box or a form writes only into what it was shown for, and a correct click is not refused** (words PROVISIONAL; code `app/blueprint/drawn_for.py`). Purpose: a recipe is the method, so the app never puts text into a file or a part other than the one the user was looking at, also when the server has already drawn the next one and the browser still shows the old one; and a slow line or a busy server must not make the user do the work twice. A click is refused only when it would write into another file or part than the one the form was drawn for, or over a change of that part that the user has not seen. The box of "Recipe text" sends back the file it was drawn for (text typed there late is kept for that file and said). Every form that writes sends back its draft and the part or step it stands for, and it compares what it writes, not the whole table or plot (another window that changed something else there is no reason to refuse): a form of keys or of arguments the places its boxes write, a row of the list of fields its field, each button of a row of steps or of layers its step or layer, Up and Down also the one it changes places with, the button of the data file the file listed for the table, the rename of a named place who reads it. A form that only adds ("Add field", "Add" of an entry, "Add layer", "Propose the fields", a new step) writes over nothing: it is refused when the table, plot, place or block it adds to is gone or has another id, not when something inside it changed; a name written meanwhile is refused. The same click of "Add layer" sent twice adds one layer. A copy or a branch takes what it copies as it is at the click. A step or layer form, or a row button, whose step or layer was moved meanwhile is refused and shown again at its new place. A write made from the screen itself is not a change made by others (a second Save from the same form is written, also from a step form that its first Save closed; a change elsewhere, a background check and an Undo of another part are no reason). A refused click never takes away what was typed: it is shown below the message with the name of its box until the user closes it. Text typed while a form is drawn again is put back into its box; when somebody else wrote another value there meanwhile it is kept below the message instead. "Apply this text" clicked twice writes once. Undo and Redo are not forms of a part: they compare only with the last drawing of the page.

Open points of this rule: (1) an Undo or Redo clicked after the server drew a change and before the browser showed it takes that change back; refusing it would also refuse a quick second Undo. (2) A choice made in a list (not typed text) while its form is drawn again can be lost without a line. (3) A second click of "Add the branch", "Rename" or "Delete" of a form that its first click closed writes nothing; with another text than the first click it is refused and the text is kept.

No form yet (edit the recipe text): `info.submission_date` and `info.source_url`, so a new Gallery example and its axes cannot be made by the forms; `facet_by` of a plot when it is not written in the mapping, `labels`, `guides`, `filters` of a plot (section 2.3); an empty list written as `[]` in a key of a field. Proof: `app/tests/test_blueprint_rebuild_from_forms.py` writes a shipped Gallery table and plot again through the form objects and compares the two.

`palette` of a plot and of `plot_defaults` is a list of the palettes a recipe can name, each with its number of colours (item 676; `plot_config_cascade.md` section 5.2). A name that is not in the list is kept and marked.

### 2.3 What is missing so that BLUEPRINT adds no rule of its own (verified unless marked)

1. **No kind and no description per key in `recipe_spec.yaml`.** The file lists only required and optional keys per element. The kind (text, yes/no, list of texts, mapping, choice), the allowed values and the help line of each key are only in the prose of `recipe_format_spec.md` section 7. A form that knew them from that prose would hold rules of its own. **DECIDED D-1140 (i):** a `keys:` block per element, for example `strip: {kind: bool, help: "strip whitespace of text before the missing-value words are applied"}`, `type: {kind: choice, choices_from: polars_text_types}`, `from: {kind: choice, choices_from: recipe.places}`. A named source (`choices_from`) is given by the caller as data, like the checker's catalogues. The checker can read the same block for its type checks (one source). No `format_version` bump, **DECIDED D-1140 (iii)**, on the condition below. Why the condition: the header of the file says a key, a requirement or the engine names change it; a `keys:` block adds no key to a recipe, but if the checker reads it and becomes stricter than today, the meaning changes. The condition: every shipped and retest recipe gives the identical check result before and after (a test in S11).
2. **The value form of `facet_by`, `palette`, `labels`, `guides`, `filters` of a plot is not described as data** (spec 7.8 says two forms of `facet_by` and of `filters` are both read today). Until it is, the form shows them as YAML text checked by the checker. Palette names come from the deployment's `config/palettes.yaml` (assumed reading of `PlotEngines` factory arguments).
3. **No aesthetic list for `mapping`**: the allowed aesthetic names are not in a catalogue (not found by grep in the spec); the form offers free names checked by the checker, or the plot library publishes the list (PROPOSAL).
4. **No description per parameter in `ui_schema`**: 205 action parameters and 2,072 component parameters have a `label` and no `description` (verified count, `probe2.py`; one parameter has a `hint`). The action and the component have a description; their parameters do not. **DECIDED D-1140 (i):** an optional `help` per parameter, filled first for the actions the shipped recipes use (WORKBENCH weakness A2: 9 actions and 34 components used).
5. **`context` contradicts the checker** (F3). Either it is removed and the checker's rule is the one source, or the checker reads `context` (which would make HOME refuse recipes it accepts today). **DECIDED D-1140 (ii a): removed for actions**; the checker's `TIER1_ONLY` and ST05 are the one rule; a `context` hint of the plot components may stay. Readers today (verified by grep): only old BLUEPRINT code (`schema_registry.py:91, 112`, `agent_context.py:105`, `agent_tools.py:108`) and registry tests (`libs/transformer/tests/test_ui_schemas.py`; the file `test_schema_registry.py` of `libs/blueprint_arch/tests` was removed with the old screen in S21); HOME does not read it. The field and its old readers go together in S21 (no half state: until then the new code never reads it, a test in S11).
6. Which optional field keys apply to which type (`categories` for Enum, `precision` for Decimal, `format` for dates) is a checker rule in code (FD05, not re-read); a `shown_when` in the `keys:` block would let the form show only what applies, from the same data (PROPOSAL).

### 2.4 Tests (each can fail; break the code once and see it fail)

- `test_every_spec_key_has_a_form`: walks every element of `recipe_spec.yaml`; `form_of` returns one field per required and optional key with a known kind; fails when a key is added to the spec without its `keys:` entry.
- `test_every_registered_action_and_component_has_a_form`: for each name in the catalogues, every parameter has a widget of `WIDGETS` and the form builds; fails for a new widget name or a parameter the form cannot show.
- `test_the_form_offers_what_the_checker_accepts`: for each action and each tier (1, 2 of a table, 1, 2 of a join, 3 of a plot) the action's own `yaml_example` is placed and checked; `actions_at(place)` must equal the set the checker accepts there. This test would fail today if the form used `context` (F3).
- `test_a_form_value_round_trips`: a value set through the form is written by the edit and read back equal, for every kind.

### 2.5 The input fields of a table (DECIDED D-1153; form PROPOSAL)

Column names and types are part of the recipe (sent to the helper without asking, D-1153), so the person must be able to correct them:
- **Pre-filled from the data:** when a table gets a data file, BLUEPRINT proposes its `input_fields` from the file: one field per column, a type suggestion, the original name. The suggestion code exists in TEST_LAB (`test_lab/bootstrapper.py:49-71` `_map_dtype`, `_sanitize_name`; `scaffolder.py:155-169` `_infer_fields`; verified); BLUEPRINT may not import `test_lab` (a domain library, Clear Lines), so these move to `utils.field_suggest` (pure; utils already uses Polars, e.g. `missing_values.py`) and TEST_LAB imports them from there (one way, slice S11c). The proposal is one edit (one undo), shown before it is applied.
- **Type corrected:** each field's type is a choice from the recipe's type list (`type_suggestions` and the authorized types of the spec); the preview reads the file with HOME's read (`app/shared` `read_table`, the full read check of ADR-034), so a wrong type shows as the read check's problem at once. A field of type `Date`, `Datetime` or `Time` has a box beside the type for its `format` (item 409: required, never guessed; an empty box removes it).
- **Fields of unwanted columns deleted:** a table need not import every column. HOME's ingestion accepts a file with columns that are not declared and does not import them, with a warning naming them (verified: `libs/ingestion/src/ingestion/ingestor.py:70-82`, severity `warning`, "file columns ... are not declared in input_fields and were not imported"). BLUEPRINT shows the same line in the preview ("3 columns of the file are not imported: ..."). Deleting a field that a step, a join key or `is_entity_id` uses gives the checker's problem at once (never blocked, D-0009).
Tests (S11c): the suggestions of `utils.field_suggest` equal TEST_LAB's before the move on every shipped data file; TEST_LAB's scaffolder tests unchanged; a deleted field gives the not-imported line in the preview and HOME's gate gives the same verdict; a corrected type changes the read check's result as HOME's read does.

### 2.6 Column names while a formula is typed (DECIDED D-1790: column names only; built, words and layout PROVISIONAL)

- **What:** while the caret stands inside `pl.col('...` or `pl.col("...` in a formula box of a step (`named_exprs`, `named_aggs`, `predicates`; the registry's `expression`), a list offers the columns of the table BEFORE that step: first the exact name (capitals count), then those that begin with what is typed, then those that contain it. A click takes one; Enter or Tab takes one only after an arrow key chose it (Ctrl+Z takes it back); Escape closes. No line is chosen when the list opens, so Enter or Tab on a name that is right never replaces it with a longer or other one (PROVISIONAL choice of the builder: one rule, no special case for a finished name).
- **Where:** `app/src/www/formula_columns.js`, in the page only: the names travel with the box as the form is drawn (`ScreenModel.formula_columns`, `screen.offering_columns`), so no letter asks the server and no form is drawn again. After a change in another window they are those of the draft as the form was drawn.
- **Writing a name:** Python escapes (a quote, a backslash), then the quoting of the YAML value the caret stands in. A name an unquoted YAML value cannot hold (brackets with a comma, `: `, ` #`) is shown, not taken, with the way out. A name from `^` to `$` is shown, not taken: `pl.col` reads it as a pattern and would give another column without a message.
- **No list:** outside `pl.col`, when no column is known, and for `modif_join_where` (its formulas read both tables, and the names a clash gets are not known there). When the app knows only some columns, the list says so.

---

## 3. Places and steps

**A place** is the tier 1 of a table or a join, or a named T2 or named T3 written inside its table under `tier2:` or `tier3:` (a named T2 reads the tier 1 of its table; a named T3 reads a named T2 of the same table; each has a required `ui_label`, a `from:` and at least one step). The list comes from `recipe_spec.yaml` (`schema` and `join` hold `tier1`, `tier2` and `tier3`; a plot holds no tier), not from BLUEPRINT (DECIDED that it builds at the correct place, D-1133, D-0308, D-1452, D-1470).

**Choosing a place** (PROPOSAL): two ways that select the same thing.
- **The map** (a foldable block of the CENTRAL panel, above the tabs; D-1385): `utils.lineage_of(draft raw, declared_plan_book(graph))` laid out by `utils.lineage_layout` (moved from `lineage_view.py`, D-1136). Verified by run (`probe1.py`): `lineage_of`, `places_of`, `declared_plan_book` and `check_recipe` work on a half-built draft dictionary with no app import. A click on a dot selects that table, join or plot.
- **The recipe tree** (left panel): elements as the spec lists them; under each table "Tier 1" and its named T2s and named T3s; a plot shows what it reads (`from:`) and its drawing. The map offers "New named T2", "New named T3", "New plot", "New join" and "Copy plot" (`app/blueprint/map_panel.py:44`).
- **A joined table that reads a joined table** (refused, F05) is drawn and marked "!"; where the joins lead back to themselves the looping entries of `from:` are left out of the drawing only (items 605, 606).
- **When the graph cannot be drawn** (for example a join names a table that does not exist: `build_graph` raises, verified), the map says "The map cannot be drawn: <the check's problem>" and the tree and the forms keep working (D-0009, D-0079: never blocking).

**Adding a step** (right panel): the form says where the step sits and what follows from it, in plain words (DECIDED that the user sees where each step sits, D-0308):
- the place and the file it is written in ("Tier 1 of table Summary, file `wrangling/Summary_wrangling.yaml`"), and the other places of a shared file (1.4);
- what is built from here: `built_from_sentence` of the layout ("Built from here: 2 other tables and 3 plots");
- for tier 2 of a table: it runs only when a plot reads this table directly (spec 7.3, DEC16), with the list of those plots ("none" is said);
- for a named T3: data steps that prepare one result; steps that several places need belong in tier 1 or in a named T2 (D-1426);
- the action choice offers `actions_at(place)`; the column choices offer the columns BEFORE that step (built, item 464; from the preview when the steps before it run on the data, else those the recipe declares, `RecipeUses.columns_before`), and those of the joined table for `right_on` and `by_right`; a column that is not in the list can be typed; a value the check takes (`*`, a column pattern, a formula) is not marked, another is marked "(not a column here)" when every column is known and "(the app cannot know this column)" when not (words PROVISIONAL);
- the step is inserted at the position the user chooses (end by default); "Add" makes one edit (one undo).

**Adding a new element** (D-1105: "add and choose places"; D-1135: every element): the tree has "Add" on each container the spec allows: a table (data, additional, or the one metadata table), a join (choose the base table and the others), a group, a plot in a group (choose what it reads: `from:`, a table, a named T2 or a named T3), a layer, an entity block, `plot_defaults`. A new element is written with the factory's pieces (`minimal_schema`, `minimal_join`, `minimal_plot`), so it starts in the shape the format asks for, and the check says at once what is still missing (for example a plot with no geom layer, PS03). The id is typed by the user; a repeated id is refused before writing (the check's own rule, X1, shown in the form).

**Branching (DECIDED D-1145; meaning of a branch: ADR-082 Q3 and `.claude/design/spaces/BLUEPRINT.md`: a lineage bifurcation at a node, upstream shared, downstream divergent).** What the format can hold today (verified): a table's tier 1 is shared by every join that lists the table as an ingredient and by every plot that reads the table; a join is shared by every plot that reads it; an ingredient is a table only (`recipe_check.py:904`, J04: "dataset_id of an ingredient is the id of a schema"), so a join does not read a join; a tier has no split inside its steps. "Branch from here" (on a map node or a tree node; one edit, one undo; each new element written as its own fragment file in `assembly/` or `plots/`, as the shipped recipes do) offers what the format holds:
- at a table: a new join with this table as an ingredient (the others chosen), or a new plot reading this table (its tier 2 then runs for that plot, DEC16);
- at a join: a new plot reading it;
- at a plot: a copy of the plot with another `from:`, mapping or layers ("Copy plot");
- **only at the end of a tier (DECIDED D-1149):** a branch starts where a tier ends (the end of a table's tier 1 feeds several joins, or plots that read the table; the end of a named T2 feeds several named T3s and plots; Eve's example in `1_test_data_ST22_dummy`: T1 to T2a and T2b, T2a to T3aa and T3ab). "Branch from here" is offered on a tier's end node, never on a step inside a tier. A split inside a tier is written as copied steps (D-1149, Q7 option a): an ordinary edit "Copy steps to...", not offered as a branch; the copied steps are repeated work and the screen says so. No format change.
With these, BLUEPRINT can write every shape of recipe HOME builds (D-1145). Tests (headless, S12a): each action on each kind of tier end gives a recipe whose map has one more child at that node (no branch action exists on a step inside a tier: a test), whose check is otherwise unchanged, and whose new fragment file is where the shipped recipes put it.

**The map for navigation (DECIDED D-1145):** HOME's own map layout (`utils.lineage_layout`, moved in S2), so BLUEPRINT and HOME draw the same picture. A click on a node selects its place (the same as the tree); a node's menu has "Branch from here", "Add a step here", "Show in the recipe text"; nodes with a problem are marked from the check; the fan-out of a branch is drawn. A named T2 or T3 node's menu also has "Rename this place" and "Delete this place" (PROVISIONAL words): a rename changes the key and every `from:` that reads it in ONE edit (readers found through the recipe graph, never by text search; one undo gives the original bytes back; the place's file, if it has one, keeps its old name; `ui_label` and the recipe guide are not changed, and the result line says the guide may still name the old id). A delete of a place nothing reads asks once and is one edit; a delete of a place that is read names every reader and offers cancel, or delete and let the readers read what the deleted place read (they lose its steps); that second answer is not offered when it would break the format (a named T2 read by a named T3), and the line says why. The selection stays on the renamed place, or goes to the parent after a delete. Tests (headless, S19): for every shipped recipe every place of `places_of` is reachable from the map or the tree; a click and a tree choice select the same place.

**What a new branch starts as** (kept from the user book, `docs/workflows/blueprint_architect.qmd` section 4; PROVISIONAL, no ledger line, changes no result): a new join starts with an empty tier 1 (the shared part is what is kept, the divergent tail is authored anew: a prefilled copy would suggest "tweak from here", which is an edit of the original); a branch of a plot is a copy of the original entry under the new id, with the branch name as `ui_label`, because an empty plot cannot render.

**Reuse** (D-1136): `recipe_graph`, `places_of`, `lineage_data`, `declared_plans` (utils) are reused. HOME's `audit_places.py`, `audit_place_view.py`, `audit_try.py` are HOME's (they hold audit rules and HOME state) and are not used.

---

## 4. Preview of a half-built recipe

**One executor (DECIDED D-1137):** the preview calls the shared build core, the functions HOME's orchestrator calls. `WrangleStudio.apply_logic` is retired (S21), not repaired.

**As far as the steps run.** For the selected place:
1. read each source table the place needs from the draft's example data (as HOME reads it: declared types, full read check, completion of ids);
2. run tier 1 of each ingredient, the join, tier 2, tier 3, through the same `*_parts` functions; tier 3 step by step (`tier3_frames`); for tier 1 and 2 the failing step is found with `first_failing_step` (`build_failure.py:66`, halving; moved to utils in S3);
3. show the table after the last step that ran, the first 100 rows (PROPOSAL), and for each step the rows before and after;
4. a failing step is marked in the step list with the plain error (D-0176) and the table after the step before it is shown; a place below a failing one says "not built" and why;
5. a plot is drawn from its table with `plot_render_recipe` and the checked draw.

Only what is on screen is computed (the place shown and its plot). Errors: only the recipe's errors (`RECIPE_FAULT_TYPES`) are shown as the recipe's; another exception is shown as "a fault of the app, not of your recipe: report it" (D-0068).

**Its own folder (trial-folder pattern, `steps_effect.py`):** the stored tables of a preview are written in `<session>/preview/`, named and keyed by the same functions as HOME's tables, emptied when the session opens and when the recipe text or the data change. It is never inside HOME's folders and never shared by two sessions (fixes B6 of the scout page by construction). Whether a disk store is needed at all is measured in S13; an in-memory result per (text hash, data hash, place, step) may be enough (PROPOSAL). Measured: see the Built state below.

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

**Built state (slice S13, built and reviewed 2026-12-12 on branch `task/bp-s13`):** `app/blueprint/preview_service.py`, `PreviewService(session, *, plot_engines=None)` (`:177`). A place is `Place(name, tier, step)` (`:73`): tier 1 or 2 of a table or a join, tier 3 the data of a plot; `step` None is the table after the last step, `step` k the table after the first k steps. `preview(place)` (`:387`) gives `Preview(place, head, rows, columns, steps, key)` (the first `HEAD_ROWS` = 100 rows, `:66`) or `PreviewFailed(place, text, tip, kind, failed_at, before)` (`:94`); `step_rows(place)` (`:404`) the rows after each step up to the first that fails; `draw(plot_id)` (`:423`) the figure by `draw_plot`. Every table is built by the parts HOME's orchestrator calls (`ingredient_parts`, `join_parts` and its assembler, `tier2_parts`, `tier3_parts`, `tier3_frames`, `store_table`, `draw_plot`, the `explain_*_failure`), in HOME's order (`_tier1` `:242`, `_tier2` `:304`, `_tier3` `:336`); the module only adds a prefix of the steps of a tier. The full table of a tier is stored in `<session>/preview/` under the names of `tier1/2/3_path_for` and the keys of `utils.table_keys`, served again only under its key; the folder is refused when it does not lie inside the session's folder (a link, `_own_folder` `:192`), emptied when the service starts and when the recipe's file set or the data change (`_state` `:214`); a table built while its inputs changed is shown and not stored (`_unchanged` `:376`, as HOME). Errors (`_failed` `:434`): a fault of the recipe or its data is shown with the build's plain words and the place where it failed (`failed_at`, `FailedAt(name, tier, step)`); a failing step of the place asked for carries the table after the step before it (`before`); `PreviewFailed.not_built` says that the failure is upstream; a failure of the machine is said as the machine's; anything else as a fault of the app (D-0068). The one change to an existing file: `app/shared/build.py` adds `FailedAt` (`:391`) and the explanations set `error.failed_at` (`:411`); the sentences are unchanged and HOME reads none of it (golden baseline result-identical).
  Measured on the demo recipe (`app/tests/debug_preview_cost.py`, median of 3, 15 joins and 20 plots, under a 1-minute load of 4.9 to 6.7 from a browser run in another worktree): first look at a join 0.21 s (largest 0.24 s), at the data of a plot 0.24 s (largest 0.33 s); second look (the stored table) 0.04 s (largest 0.09 s); the same first look with the store replaced by a collect into memory 0.18 s and 0.20 s; the tables take at most 0.06 MB in memory. All under the proposed budget of 1 s. Found while measuring: the draft's example-data file was read again for every file the build asked for (67 times for one look at the plot `virulence_bar`); the cause is fixed in the reader: `DraftTableReader.look()` (`draft_reader.py`) reads the file once per use (one preview, step list or draw of the service, one data check of `check_service.py`) and keeps nothing after it, so a changed file is read again at the next use (tests `test_one_look_reads_the_example_data_file_once_and_a_changed_file_is_read_again`, `test_the_data_check_of_a_draft_reads_the_example_data_file_once`); the first fix, a copy inside the service, is removed. Before the fix a second look at that plot took 0.58 s and a first look 0.88 s, after it 0.09 s and 0.31 s (both under load). Measured again with the fix in the reader (median of 3, load 4.2 to 4.9): first look at a join 0.18 to 0.22 s, at the data of a plot 0.19 to 0.28 s, a second look 0.02 to 0.07 s; the numbers above stand. Reading (PROVISIONAL): the tables are stored on disk, because the write adds about 30 ms to a first look, a second look is about 45 ms, and the store is the one HOME uses (one path, keys in the file); a memory cache would add a second store for little gain on tables of this size.
  Tests: `app/tests/test_blueprint_preview_service.py` (21): the differential test against HOME's build (`DataOrchestrator.materialize_tier1/2/3` of the same files) on messy data (ids with spaces and case, NaN, `NA` and empty cells, ids missing from one table, an empty group) at tier 1 of a table, of the metadata and of a join, tier 2 and the data of a plot; five drafts broken on purpose (a column typo, a cast that does not fit, an old action name, a missing column at tier 2, a tier-3 step on a missing column) give HOME's error; every join, tier 2 and plot of the demo recipe equals HOME's table; break it once; HOME's folders byte-identical with the same times; a link refused; two sessions isolated; the folder emptied on a change of the data and of the recipe text; the no-file words, an empty file and a header-only file; the failing step, upstream and tier-3 marks; a fault of the app; places that do not exist; the step rows and the draw; no shared part defined again. Mutations seen failing: a tier stored without its last step, `empty()` doing nothing, a link accepted, an unknown error reported as the recipe's.
  PROVISIONAL (no decision names them): the 100 rows (the PROPOSAL above); every name and sentence; a join has no step 0 (before its first step there are only the tables of its `from:`, each previewed by its own name: "The join 'X' has no table before its first step: its tables are those of its `from:`."); the folder emptied when the service starts (one service per open session); the store on disk. The no-file words are those of `app/blueprint/draft_reader.py` (S14), not the sentence of the list above. Not built here: the screen (S18), the information of D-0374 and D-0376, the preview running after the change with "Preview updating" (not needed at these costs).

---

## 5. Checks: information, never a block

**What runs after each change** (PROPOSAL; DECIDED that BLUEPRINT reports and never blocks: D-0009, D-0079, D-1133):
- the reading problems of the draft's files (`load_recipe`: T01, T02, T10, T11, T13) and `check_recipe(raw, "build", catalogs=..., graph=..., home_gate=False)`: the build profile accepts the placeholders of a recipe being built (`analysis_groups: {}`, empty tiers; spec section 3). Verified by run: a new draft of `minimal_recipe(plots={})` gives only advices in `build` and T09 in `run`;
- shown as one line at the top: "2 errors, 3 warnings" (error and warning look different, D-0059), and as a list grouped by element; each problem opens the form at its path.

**What HOME would say** (on request, and always in the export dialog): HOME's gate run on the draft's files, the same function HOME uses at start (moved to `app/shared/gate.py` in S9): the `run` profile with `home_gate=True` (S11, D-0773), the coverage HOME requires (`REQUIRED_COVERAGE`, `data_analysis_recipe_validator.py:58`), the engine load, and the data check on the draft's example data. Shown with HOME's own words: "HOME would refuse this recipe: ..." or "HOME would open this recipe (3 warnings, listed in its report)". A check that cannot run counts as a refusal there, as in HOME (`validate_data_analysis_recipe` "the one guard of the gate", :425-427). **Ids not in the metadata (item 725; built, words PROVISIONAL):** when HOME would not refuse the recipe, "What HOME would say" also shows HOME's sentences about ids of the example data that are not in the metadata (one line per table, then what that does; `CheckService.metadata_id_lines`, the words of `utils.id_completion`). They inform only. HOME's ways to fix it are not said.

**The figures (built, item 624, D-1133, D-0335):** when the maker opens "See why", and only then, HOME's own opening (`app/shared/opening_build.run_opening`: every table built, every plot drawn once) runs on the draft, with a progress bar, and its problems and warnings are listed in HOME's words. HOME opens a recipe whose figure cannot be drawn and reports it (D-0766), so this is said, and it is no refusal. It is not run when HOME would refuse the recipe or a table has no usable example data; the window then names the table, the listed file and why. When HOME's data check finds a fault the run is still made, so that the table, tier and step are named; the recipe is not exported. The result starts with one line of counts, and a line with a place opens it. The check line uses the gate only; Export for HOME needs this run (6.2), made once for one state of the recipe and data. After a change the figures are said to be not checked.

**Other profiles** (PROPOSAL): "Check as a Gallery example" runs the `gallery` profile on request (the info keys of `gallery.required_info`). The `audit` profile is never used: an audit recipe (`info.audit_of`) is HOME's; importing one is refused with "This is an audit copy made by HOME of recipe X. BLUEPRINT edits original recipes." (D-0143; CONFIRM C16 of the scout page).

**The set check:** BLUEPRINT never reads HOME's recipe folder (D-1133: never HOME's state; D-1134: the user moves the file). Plot ids may repeat across recipes (D-0771), so X5 is not run (F4). What can still clash when the user moves the file is the recipe id (the file name): the export dialog offers "Compare with a folder of recipes" where the user names a folder; BLUEPRINT lists the files of the same id there. It reads only the folder the user names (PROPOSAL).

**From a problem to its form (PROPOSAL):** the checker's path (`joins.j.from[2]`, `data_schemas.Summary.tier1.steps[3].column`) is split into keys and 1-based indexes; the form node is the deepest element of the spec on that path (here the join `j`, field `from`, item 2; the step 3 of tier 1 of `Summary`, field `column`). A path that names no existing node (a missing key) opens its parent element with the field marked.

**A problem of a whole step (built):** the form of a step shows a problem of one field at its box, and above the boxes every other problem of that step (the step as a whole, or a key that has no box), in the words of the list of problems (`ScreenModel.whole_step_problems`). At every box of a form an error is red; an advice of the check is amber and starts with "Warning:", the word of the list of problems (`form_panels.problem_box`; PROVISIONAL).

**Tests:** a problem path of every check code produced on the shipped and retest recipes (and on drafts made broken on purpose) opens an existing form node by this rule; the "HOME would say" verdict equals HOME's gate result on the same files for every shipped and retest recipe; a draft with errors can still be edited and its session exported.

---

## 6. Save, export, import

### 6.1 BLUEPRINT's own place and sessions (DECIDED D-1144, D-1142; D-0847)

- **Place (DECIDED D-1144):** `SPARMVET-VIZ_APP/blueprint/sessions/<session id>/` (layout in 1.3), in the user directory by default (D-1142), plus `exports/`. It may sit in the same parent folder as HOME's folders but is separate from them. The folder name is spelled once, in the table of app folders (`app_root.FOLDERS`, which today has `blueprint_drafts`, used by the old handlers at `blueprint_handlers.py:356`). BLUEPRINT does not import `app_root` (which imports HOME's `session_data`, `app_root.py:3`): the path arrives in `BlueprintSettings` (1.6). Old drafts are not read (as today, `current_limits.md:116`).
- **Refused at start (DECIDED D-1144):** the app does not start when the BLUEPRINT folder is inside the folder HOME reads recipes from (`locations.data_analysis_recipes`), with one plain line: "The BLUEPRINT folder X is inside HOME's recipe folder Y. Move one of them; nothing was started." (slice S12c; Eve may revise this later, D-1144).
- **Sessions as in HOME (DECIDED D-1144, D-1142):** new, rename, restore (open a listed session where it was left), export, import (6.4), delete (only by the user, the session's name in the question). Same verbs and words as HOME's session panel (PROPOSAL); the code is BLUEPRINT's own, since HOME's session code is HOME's (D-1137). Sessions are listed by name, recipe id and last change. Steps are added and deleted (D-1144) as edits (1.4), each undoable.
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

Reading (PROPOSAL): a third of a second per change is light for a change made when a field is committed (Enter, leaving the field, Add, Delete, Apply) and too heavy for every keystroke, so a change is written on commit, never per keystroke. Most of the time is YAML parsing: loading again only the file that changed (the others kept by SHA-256) would remove most of the 192 ms (reasoned, to measure in S12). The preview of a join and of a plot was measured in S13 on the demo recipe: about a fifth to a third of a second for a first look, under the proposed budget of 1 s (section 4, Built state). Not measured: a slow network disk.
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
- **The complete run (items 668 to 670; built, words PROVISIONAL):** every table of the recipe, the metadata and the look-up tables too, has example data (invented data is enough), and every table is built and every figure drawn, or nothing is exported. Each failure is named with its place. Not a failure: an advice, a warning, a figure of a table with no row. A fault of the machine or the app is said as that. The verdict counts for exactly the state exported. The exported folder is not run a second time: HOME's gate and data check run on it.
- **Leaving the data out (items 392 and 696; built as one checkbox):** the data files are then not written, and BLUEPRINT offers, without writing it, the sentence for the guide: "This recipe was run completely with example data that is not included."
- **Name (DECIDED D-1382, it changes D-1142 on the dated id; words PROVISIONAL):** the date is NOT in the recipe id. The exported recipe keeps its id and file name (`<id>.yaml`, ADR-092); the date is in the folder name `<id>_YYYY-MM-DD/` and in `info.exported_date` of the exported recipe (the key name is the builder's, PROVISIONAL). Shown before export as one note ("The recipe id stays ST22; the date 2026-12-10 is in the folder name"). Reason: a dated id broke HOME's length rule for the demo recipe on Windows. Fragments keep their relative paths. A second export the same day finds the folder there and is refused (below). Old wording: D-1142.
- **Where:** a new folder `exports/<id>_YYYY-MM-DD/` (the date only in the folder name), or a folder the user names. BLUEPRINT never writes into HOME's recipe folder by itself; most users move the export by hand into the folder HOME reads and test it there (D-1142, D-1134).
- **Id clash (DECIDED D-1142, changed by D-1382; words PROVISIONAL):** no two recipes may carry one name, and the user keeps them different (D-1382); BLUEPRINT does not rename, does not choose and does not overwrite. Two exports of one recipe on two days carry the same id. When the folder the user names holds a recipe with this id (directly in it, or in an export folder next to the new one), BLUEPRINT makes the export and tells the user, with the file names: "A recipe with the id ST22 is already there: ST22.yaml, ST22_2026-12-09/ST22.yaml. Nothing was overwritten. HOME refuses two recipes with one id, so change the id (and the file name) of one of them before both are in HOME's recipe folder."
- **Example data (DECIDED D-1142):** BLUEPRINT can write the example-data file `<id>.data.yaml` (`recipe_id` equal to the id) with copies of the data files, so the recipe opens in HOME with example data when no other data is there (HOME then asks "Replace it or continue", W4b, D-1022). The copies go to `data/` inside the exported folder. At the export the files to be copied are listed, and the user may export with no data (D-1786; choosing other files is not built).
  - **The paths start at the recipe's own folder (DECIDED D-1148, option a; Eve may revise it after seeing it work):** the export writes `data/<file>`, inside the exported folder, which the existing path rule (PA01) accepts, and the folder moves as one piece.
  - **What HOME's reader must change** (verified by grep; one slice, S15a, HOME-touching): `orchestrator.py:349, 467, 476` pass `base=self.example_base` (the project root, default `.`, `orchestrator.py:247`); for a template's example-data file the base becomes that file's own folder (the pipeline data file, `:404`, keeps its own base: CONFIRM); the cache signature at `:461` uses the same base; the header written by `utils.example_data.example_data_text` (`example_data.py:153`, "Paths are relative to the project root") changes; the 10 shipped example-data files (8 under `testing/recipes`, 2 test fixtures, verified by `find`) are rewritten. Their data sits in `testing/data/...`, outside the recipe folder, so either the data moves under the recipe folders or PA01 allows a parent folder inside the project (PA02 containment): Item 112 is DECIDED (D-1156, then D-1225): an example-data path counts from the template's own folder, may go up with `..`, may be absolute, and nothing checks that the file stays inside a project; the shipped data stays in `testing/data` and nothing is moved. S15a is built (merge 2bb9e800).
- **The guide** (D-1634, D-1656; built 2026-12-20): the export writes the draft's `<id>_guide.md` beside the recipe, byte for byte. A recipe without a guide is exported all the same; a guide that cannot be read is told in the notes.
- **Never overwrite silently** (D-0495, D-0394): a target that exists is refused: "A folder named X is already there. Nothing was written. Choose another name or folder."
- Tests: the exported folder, copied into a fresh recipe folder, passes HOME's gate and builds with HOME's build (golden-style record), with its example data when written; the id clash warning names the file; an existing target is not touched (bytes); the imported original is never written (SHA-256 before and after).
- **Built state (slice S15, built 2026-12-12):** `app/blueprint/export_service.py`, `export_for_home(recipe_file, target_dir, today, *, check)` (`:102`) returns `Exported(folder, recipe_file, recipe_id, id_change, warnings, data_files)` or `Refused(text, problems)`. HOME's verdict (`CheckService.home_would_say`) is asked first (`:117`) and again of the exported copy built in a hidden folder next to its place (the new id is longer, so HOME's rule of the stored names can refuse it), then the folder is renamed into place; a refused recipe leaves nothing, not even the target folder. The sentences "Not exported: ..." and "A folder named X is already there ..." are those above; the id clash is compared with the recipes directly inside the target folder, the way HOME finds them (`_recipe_ids_in`, `:79`). Data files, wherever they lie (outside the draft's folder, outside the project, absolute), are copied to `data/<file>`; a listed file that cannot be used is told and left out. Tests: `app/tests/test_blueprint_export_service.py` (18). PROVISIONAL (no decision names them): the data problems of the example data (HOME opens the recipe and refuses the FILE) of the exported folder refuse the export when the data is included (the screen asks the complete run first); the id clash is looked for only directly in the target folder; an include that leaves the recipe's folder refuses the export (a draft holds none, its imports go to `imported/`); the words other than the two of this section; a second export on one day is refused as written above (the user names another folder or day). Not built here: the session export (6.4), the import (6.3), the screen (S18), the rename `example_base` to `pipeline_base`.

### 6.3 Import of a recipe (DECIDED D-1105)

The user names a recipe file. BLUEPRINT makes a new session and copies the file and every file it includes (the include walk of `load_recipe`), at the same relative paths, its guide when it has one (the `example_meta.md` of a Gallery example becomes `<id>_guide.md`, D-1634, D-1662), and the example-data file and its data if present (section 4). An include that leaves the recipe's folder (for example a fragment in `assets/ref_data/`) cannot be copied at the same relative path; the user is told which, and chooses "copy it into the draft and change the include line" or "cancel" (PROPOSAL). The copy goes to `imported/` and the include line is rewritten in the draft's first state, told in the import notes, and is not a change of the journal: undo would otherwise restore an include the draft cannot read (a path outside its folder, possibly absolute). An outside include whose file is not found is refused at import with one plain sentence (PROVISIONAL), because the line would keep the absolute path of the machine in the draft and in an exported zip (6.4). The check runs at once; a recipe in an old shape gets the check's message with the rewrite tool named (no migration inside BLUEPRINT, no shim).

### 6.4 Export and import of a session (DECIDED D-1105; form PROPOSAL)

- Export: one zip of the session folder (card, recipe files, example data, the journal; the data copies only if ticked; the Claude conversation ALWAYS, whole, DECIDED D-1785, which replaces "only if ticked"; not built). No key, no token, no absolute path of the machine in it (assumed safe if the card holds only relative paths; a test checks the zip for the home folder and the key's name).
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

**CLI** (flags verified on `claude` 2.1.291 with `claude --help`): `claude -p --output-format json --json-schema <Proposal schema> --system-prompt-file <instructions file of 7.1> --tools "" --strict-mcp-config --disable-slash-commands --no-session-persistence --model <model>` plus `--setting-sources ""` (D-1143, below), the message on standard input, run in an empty working folder. `--tools ""` disables every tool, so the CLI can read, write and run nothing; `--strict-mcp-config` with no config loads no tool server. At start the adapter reads `claude --help` and checks that each flag it needs is there; a missing flag makes the panel say "The installed claude command does not support --tools; the Claude panel is off" (PROPOSAL).

**What else the CLI sends (F11, measured).** Without more flags the CLI adds the user's CLAUDE.md files to what it sends, so the text the user is shown is not all that is sent. The probe (`~/.cache/sparmvet_scratch/cli_probe/`: a CLAUDE.md with a canary word in the working folder; the user-level `~/.claude/CLAUDE.md` exists; three calls to the model `haiku`, `--tools ""`, `--system-prompt`):

| Flags | Canary of the folder's CLAUDE.md | User-level CLAUDE.md content | Project hook (`UserPromptSubmit`, touches a file) | Login |
|---|---|---|---|---|
| none more | sent (the model gave the word) | sent (the model named the user's rules files) | ran (file created) | the user's login works |
| `--setting-sources ""` | not sent ("NONE") | not sent ("NO") | did not run (no file) | the user's login works |
| `--bare` | not run: "Not logged in" | not run | not run | refused: `--bare` reads only `ANTHROPIC_API_KEY` or a key helper, never the login (help text) |

Verified: `--setting-sources ""` keeps out the CLAUDE.md files (user and project) and the project hooks, and the user's login still works. Not verified: auto-memory (the probe would have to write a memory file under `~/.claude/projects/`, outside the scratch places this study may write). Reasoned: with `--system-prompt-file` the CLI's default system text, where memory is placed, is replaced; to prove in S16. Since D-1138 the agent must work in a known context, so option (c) of revision 2 (the CLI as it is, with a warning) no longer fits; D-1143 keeps the CLI login and the API key, with a toggle; of the two clean contexts only `--setting-sources ""` keeps the login, so it is the one designed for (DECIDED D-1150); `--bare` is not used.

**The test of what is sent (S16):** a probe test, marked to run on request because it calls the model, in a throw-away home folder (`HOME` set to a test folder, so the user's own files are never written): a canary in a CLAUDE.md of the working folder and of the test home, a canary hook in a settings file of each level that writes a file when it runs, and a canary auto-memory entry; with the chosen flags the model must not see the canaries and the hook file must not appear. The everyday tests use the fake `claude` (below), which checks the flags and the input.

**API:** the system prompt is the same instructions file (7.1), sent as the `system` text; the `anthropic` Python SDK (a new dependency allowed by D-1143 and declared in the app `pyproject.toml` only, with `keyring`, D-1152; built in S16b: in `pyproject.toml` and `uv.lock`). Where the key comes from and where it is held: 7.3. The answer is asked in the Proposal form (structured output or one tool whose input is the Proposal; whichever the SDK version supports, checked in S16).

**What is sent (DECIDED D-1143; shown on request, "Show exactly what is sent"):** without asking each time: the agent's instructions (7.1), the person's own description of what the data should become and what they want to see, the draft's text (the files of the selected element, or all of them on request), the check problems, and the column names and types at the selected place (they are part of the recipe, DECIDED D-1153, on condition that the person can correct them: 2.5). **Rows of the files are sent only after asking** (D-1143; values written in the recipe or repeated in the conversation are sent as written): when the helper needs data to test the recipe (values, counts, ranges, rows), the panel asks "Send the first 20 rows of table FastP (5 columns) to Claude? No rows of your files have been sent so far." with exactly what would be sent; No sends nothing. The shown text and the sent text are the same object (a test compares them; a test that no data value is in any request before a Yes).

**The contact of a recipe is not sent (question 561; built 2026-12-25; words PROVISIONAL).** It can hold the name or address of a person who did not agree. `info.contact`, however it is written (quoted, over several lines, in an included file, through an alias or a merge key), is replaced by "(contact not sent)" in the recipe text, keeping the line numbers. In the problems of the check, a whole value of the contact and a mail or web address in it are replaced, never single words. The person's message and the conversation are sent as written. A recipe file that does not read as YAML and may hold the contact is not sent (the problems then go with their code and line only, and the tab says what to correct). A proposal never changes the contact, and one that writes "(contact not sent)" elsewhere is refused. A name in a comment or other free text is sent; no search for names is made (`helper_contact.py`).

**No folder of the user's computer is sent (built 2026-12-25, helper slice 1a; the words are PROVISIONAL).** A problem of the check, a recipe or a message can write a full path (a missing include file gave the session folder, with the account name in it). In everything sent beside the instructions, except rows a person agreed to send: a path inside the recipe folder is written relative to it; the session, project, home and data folders are written "(a folder of this computer)"; a field of a check problem in which the app still sees a full path, or a path that goes up to a named folder (`../../name/x`), is replaced by "(not sent: ...)". Capitals, the kind of slash and doubled backslashes make no difference (`helper_request.mask_folders`, `holds_a_path`). The screen keeps the full texts. **A path that would be sent as written is named before sending (item 598, D-2013; words PROVISIONAL):** above "Ask Claude", with its place (recipe file and line, the message, the conversation), for what the app recognises as a path in the text as it is sent, and for what is left of a path after the words that replace a known folder (`paths_in`, `recipe_paths`, `problem_paths`, `talk_paths`); each is shown to the closing quote or the end of the line (at most `NAMED_LIMIT` characters, cut before a later path, which is then shown apart). Rows offered by a data question are named under that question. When Ask is pressed and a path was not shown on the page yet, that press shows it and sends nothing; the next press sends. Asking stays possible. NOT covered: a path of a folder the app does not know, written by a person in a recipe or a message, is sent as written; in a check problem, a single folder `/name` or a folder whose name starts with another sign than a letter, a digit, `.`, `~` or `$` is not seen as a path; if Claude proposes an edit of a value that held a known folder, the proposal holds the replacement words (the diff shows it before Apply).

### 7.1 The recipe agent (DECIDED D-1138; concise and clear, DECIDED D-1141; the form below is PROPOSAL)

**The instruction set, in this order (short first, detail last):**

| # | Part | Content | Source | Size (measured, `scratch/agent_prompt_proto.py`) |
|---|---|---|---|---|
| 1 | What you return | the Proposal form; one line per edit: why and what it does to the data; the draft only; ask one question rather than guess | curated | ~6 lines |
| 2 | Good practice | the listed names only, steps in full form, change only what is asked, keep names and comments, one step one thing, the right tier, a type change is a visible step, fix the reported problem first | curated; the few recipe rules it states are those of `rules_data_analysis_recipe_structure.md` sections 7 and 11 in one line each (CONFIRM the choice) | ~6 lines |
| 2b | Removals in an audit (item 738) | five questions asked about an added or changed step; the helper says it asked and tested nothing, and recommends testing the recipe (in part 2's list) | curated | 2 lines |
| 3 | Data science and statistics | rows and samples removed, assumptions named, sample size, ties, uncertainty, misuse, sources (D-1138, the statistics honesty of `panel-statistician`) | curated | ~8 lines |
| 1-3 together | | | shipped with the app inside `blueprint_arch` (not a deployment file), so it cannot be replaced (D-1150, below); today's `blueprint_default.md` (the old default file of `config/ui/agents/`) (200 lines, verified) describes three tools the new adapters do not have and holds its own copy of recipe rules; its AMR knowledge can stay as an optional deployment section | 2,100 characters |
| 4 | Recipe structure | each element with its required and optional keys, the tiers of each element (with D-1140 the `keys:` blocks add the kind of each key, one word) | generated from `recipe_spec.yaml` | 14 lines, 1,300 characters |
| 5 | List of what is allowed (DECIDED that it is sent, D-1913) | every action: name, purpose, parameter names with the required ones marked, by category; plot components: names by category. Without a place (the tab gives none) it holds every action the check accepts in some tier and every component, the same text for every message; at a place, the actions of `actions_at(place)` (D-1140) and the components only at a plot or `plot_defaults` | generated from the two registries and the checker's rule | actions 8,700, components 6,500 characters (counted 2026-12-25) |
| 6 | Full entries | the full description, parameters (kind, required, choices) and example of each action or component that the person's message names (at most 8, `MAX_NAMED_DETAILS`, D-2012; what is left out is named), sent beside the message; at a place also of those already there, in the instructions | generated, selected by the app | one entry: median 540, largest 2,200 characters |

The draft's text, the check problems (code, place, message, as the checker writes them, except for folders: see below) and the column names and types are what is sent (section 7, D-1143), sent beside the instructions, not inside them. No list of check codes in the instructions (a second text that could disagree with the checker's messages; none exists today, verified).

**Size per call (counted 2026-12-25; tokens are characters divided by 4, no tokenizer run).** The tab sends no place, so every message carries the same instructions: 22,276 characters (about 5,600 tokens), of which the curated file is 3,388, the list of actions about 8,700 and the plot components 6,500; the test keeps them under 28,000. Beside them go the full entries of what the message names (one entry median 540, largest 2,200 characters, at most 8, about 15,000 together) and the message itself, which grows with the recipe, the problems and the conversation. With a place (built in `recipe_agent`, not sent by the tab) the instructions were 9,400 to 14,800 characters for three places of `1_test_data_ST22_dummy` (measured 2026-12-12, before the list was made longer).

Revision 3 sent the whole spec and both registries: about 63,000 characters, 16,000 tokens. Consequences to know: an action the agent picks from the index without its detail may get a parameter wrong; then the check refuses or flags it before Apply, and the next turn carries the detail (the action is now at the place). A purpose line is the first sentence of the action's description; the prototype cut it at 70 characters, which cut words: S16a uses the whole first sentence, or a `summary` per action (a registry addition, CONFIRM). A sample is in the appendix.

**The app's part cannot be removed or overridden (DECIDED D-1150; form PROPOSAL).** Parts 1 to 6 are the app's part: the recipe rules and requirements. They are assembled by code from files inside the `blueprint_arch` package and the generated file, never from a path a deployment or a person names. ADR-076's `instructions_file` changes meaning: it names an **addition** of the deployment (for example AMR knowledge), and the person may write an addition of their own in the panel (D-1143: instructions included as much as possible, so an addition is optional). Additions are placed after the app's part under the heading "Additions (they do not change the rules above)". This reconsiders ADR-076 section 2 ("a Markdown file containing the system prompt template"): recorded in D2 as decided by D-1150.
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

### 7.2 Proposals and tests (PROPOSAL)

**A proposal becomes edits only on the user's click:** the edits are applied to a copy of the draft; if one cannot be applied (a path that does not exist, a YAML error), the proposal is shown as not applicable with the reason. Otherwise the panel shows the diff of each file and the check before and after ("Before: 2 errors. After: 1 error, 1 new warning."). Apply makes one change in the journal with origin `claude` (one undo); Discard changes nothing. Claude never writes (ADR-076 invariant).

**Tests:**
- a fake `claude` command on `PATH` (a small script) records its arguments, its instructions file and its input and answers a fixed JSON: the test fails if `--system` is passed, if `--tools ""`, `--setting-sources ""`, `--strict-mcp-config` or `--system-prompt-file` is missing, if the instructions file differs from the one shown, if the input differs from the text shown to the user; an answer that is not JSON, or not a Proposal, is shown as an error and nothing changes;
- a fake API client injected into the adapter (no network): the key is read from the environment only; with no key the adapter says so and the panel is off; the request body equals the shown context;
- a proposal that would break the YAML or touch an unknown path is refused; Apply then Undo gives the original bytes.
What these tests cannot see: what a real model answers (beyond the canary probe); a new CLI version that changes its flags between the start check and a call; the quality of the advice.

**Built state (slice S16, built 2026-12-12 on branch `task/bp-s16`, awaiting review; headless, no screen, no switch, no key handling):** three modules in `app/blueprint/`, which import only the libraries and `app/shared` (S1 boundary test).
- `helper_request.py`: what is sent. `build_request(session, message, *, place, additions, conversation, consents)` (`:259`) gives `HelperRequest(system, user_text)` (`:213`); `shown()` is exactly what goes out. The system text is `recipe_agent.assemble` over the app's curated file `config/ui/agents/recipe_agent.md` (`APP_INSTRUCTIONS_FILE`, read by `app_instructions_text` `:70`; missing or empty file: `HelperUnavailable`, the helper is off), so the app's part is always first and a deployment's text can only come after the heading "Additions" (D-1150). The person's text is never a system text. The user text holds the draft's recipe files (the main file and its includes, `recipe_files_text` `:223`; never the example-data file and never a data file), the problems of the build check (recipe only), the data the person agreed to send, the conversation, the full entries of what the message names, then the message. Data values go out only through a `DataConsent` (`:87`), which only `DataOffer.answer(True)` (`:105`) can make; `offer_data` (`:118`) reads the asked rows locally (the table as read from its file with its declared types, no recipe step) and asks "Send the first N rows of table T (k columns) to Claude?", saying what was already sent. `build_request` refuses any other object (D-1143).
- `helper_proposal.py`: the answer. `PROPOSAL_SCHEMA` (`:76`) is the JSON form both backends ask for: an explanation, edits of six kinds (set, add key, remove key, insert item, remove item, move item; a path, a value as JSON text, a reason each), a question, or a request for data. `parse_proposal` (`:212`) refuses anything else with a plain sentence (`ProposalRefused`). `review(session, proposal)` (`:255`) computes the edits through `DraftSession.change` as one `Compound` (the D-1139 edit path; nothing is written); a refused edit or an edit of a shared fragment gives `NotApplicable` with the reason. `apply_reviewed` (`:269`) commits one journal line with origin `claude` (one undo, byte-exact).
- `helper_adapters.py`: the two backends, same `ask(request)` giving a `Proposal` or `AskFailed(message)` (`:90`). `CliAdapter` (`:113`) runs `claude --print --output-format json --json-schema <schema> --system-prompt-file instructions.md --tools "" --setting-sources "" --strict-mcp-config --disable-slash-commands --no-session-persistence --model <model>` (`argv` `:162`; the instructions are written to that file, never given as an argument), the user text on standard input, in a new folder that holds only that file and is removed with it, with only the person's own sign-in: every variable named `ANTHROPIC*` or `CLAUDE*`, and `AWS_BEARER_TOKEN_BEDROCK`, is taken out of its environment, except `CLAUDE_CONFIG_DIR` and `CLAUDE_CODE_GIT_BASH_PATH` (PROVISIONAL: a sign-in given by variables is not passed on; items 504, 505); `available()` (`:142`) reads `claude --help` and says which flag is missing, refuses a program too old to read the instructions from a file (`--system-prompt-file`, written in the help as `--system-prompt[-file]`), and on Windows refuses a `.cmd` or `.bat` command (its arguments pass through cmd.exe, limit 8,191 characters). `ApiAdapter` (`:237`) imports `anthropic` only when asked; one Messages request (`body` `:268`): the system text with a cache mark, one user message, structured output with `PROPOSAL_SCHEMA`; the key is the person's, given by the caller at each call (D-1857: none is read from the environment; an `ANTHROPIC_CUSTOM_HEADERS` of the app that signs in stops the request), sent only to `https://api.anthropic.com` (`ANTHROPIC_BASE_URL` is not followed), never in a message; no fallback model.
- Tests: `app/tests/test_blueprint_helper.py` (fake `claude` on `PATH`, fake API client; exact arguments, no `--system`, the run folder holds only the instructions file, the Windows refusal, no value of a data file in any request before a Yes with a planted value, the app's rules first and not replaceable, 14 malformed answers change no file, review, apply, undo); `app/tests/test_blueprint_helper_list.py` (the list equals the registries and the checker's rule, the same first text for every message and its ceiling of 28,000 characters, the full entries, no folder of the computer in a request); the canary probe `app/tests/test_blueprint_helper_canary.py` runs only with `SPARMVET_RUN_CLAUDE_CANARY=1` (its docstring says how): a control run without the flags must see a planted project CLAUDE.md, auto-memory note and hook, the adapter's run must see none, and no line of the user's own CLAUDE.md may come back.
- PROVISIONAL (no decision names them, for Eve): which variables the CLI's environment loses; the data sent is the table as read from its file (Source), not a tier; the number of rows is what Claude asks, shown to the person, not capped; the words of the question; the probe uses the user's real home folder (the login lives there) with planted files that it removes. Not verified by a run: the field `structured_output` of the CLI's JSON answer (read in the binary; the canary run will show it) and the API's acceptance of the schema. Not built here: the check before and after in the panel (S20), the switch, the key and the deployment gate (S16b, S16c). The old `blueprint_arch.agent_adapter` stays until S21; nothing new calls it.

**Ticks (D-1970; built on branch `task/helper-step-texts`, awaiting review).** The changes to the recipe are taken together with one tick; every text the proposal writes, changes or removes (heading, sentence, explanation and display name of a column, figure text, reason, note and the other sentences) has its own (`app/blueprint/helper_ticks.py`); an unticked text is left out of the edits, so its line of the file is not written again. The line about a text that no longer agrees stands under its box. The one-page sheet of D-1913 is not built, so there are no sheet lines. Apply writes what is ticked as one change (one undo); with every box ticked it is the proposal as reviewed. A ticked part whose check has an error the draft does not have now is not written, and the error is named. With nothing that can be applied ticked, Apply is off and the panel says why. The panel names each text that no longer agrees (PROVISIONAL reading of D-1970): an old sentence left over a changed step, a new sentence taken without its change, a text whose place only the changes make. PROVISIONAL (for the owner): every box starts ticked; the words; which keys of a recipe are texts. Tests: `app/tests/test_blueprint_helper_ticks.py`, `app/tests/test_blueprint_helper_ticks_browser.py`.

### 7.3 On or off, and the key (DECIDED D-1143, D-1146; the form PROPOSAL)

**Two levels of on and off.** Off at either level never affects building (D-1143).

| Level | Who decides | Where it is set | When off |
|---|---|---|---|
| 1. Deployment (D-1146) | whoever deploys the app | app features: `features.blueprint_agent_enabled` and the `blueprint_agent:` block (ADR-076 section 2; `rules_app_features_flags.md` Group D; validator Rule 7: the agent needs `blueprint_enabled`). Which backends are allowed: the list `backends: [claude_api, claude_cli]` (the only key read, `app/shared/helper_deployment.py`; a file that still has the older `backend` is refused at start) | positive inclusion (ADR-071): no Claude panel in the page, no adapter made, `anthropic` never imported, `claude` never called |
| 2. User (D-1143), only inside an allowed deployment | the person | the panel: a switch on/off and, when both backends are allowed, a toggle API key / Claude login; kept in the user's settings | the panel shows only the switch; no adapter is called |

The building code (`recipe_edit`, the session, the forms, the preview, the checks, the export) imports nothing of the adapters (a rule of the boundary test, S1 style); the adapters are made by the screen only when both levels are on.

**The API key (D-1143: each user's key is used by that user only and kept safely; never written in a recipe, a session, a log or an export). D-1857: a deployment never gives a key that others use; each person uses their own plan or their own key, and no key is read from the environment of the app:**

| Where the key comes from | Allowed when | Held where | Used by |
|---|---|---|---|
| typed by the person in the panel (a password field) | the API backend is allowed | only in the memory of that person's server session (a Python object, never bound to an output, never sent back to the browser) | that person, until the session ends |
| the system keyring (KDE Wallet, Secret Service), "Remember on this computer" | only on a deployment for one user (desktop, standalone) | the keyring of the account that runs the app | that account |

**A shared server with several users:** the keyring and the Claude login of the CLI belong to the account that runs the server, not to the person in the browser. On a deployment for many users the keyring is not offered and the CLI backend is not offered: the app starts with the helper OFF for the run and BLUEPRINT says why (D-1300; it no longer refuses to start; else every user would use one person's login). No deployment key says today whether one or many people use the app (verified: grep of `config/app_features/`). **Plan for several users (DECIDED D-1151):** today a deployment is more an app launch than a deployment, and each user will be logged on their own system; the keys (`users: one | many`, `many` when absent, and `backends`) are DECIDED (D-1157: `users: one | many`, a missing line counts as `many`; the allowed `backends`; a study of multi-user deployments when there is capacity). Until then S16b builds what does not depend on them (the user's switch and toggle, the key in the session memory, the keyring where one user runs the app) on the keys of that time, `blueprint_agent_enabled` and `backend` (`backend` is removed since); S16c adds the keys of D-1157. **`keyring` (DECIDED D-1152):** added, offered only on one-user deployments, declared in `libs/blueprint_arch/pyproject.toml` and in the app's requirements (`pyproject.toml` `dependencies`, then `uv lock`, which the portable release reads, `pyproject.toml:33-36`); imported only where the keyring is offered. The same for `anthropic` (D-1143).

**Standing rule of the helper (DECIDED D-1388, Eve 2026-12-17):** the Claude helper changes ONLY the recipe being worked on, never another recipe. It may suggest, explain that other recipes share the same mechanism, and copy an existing mechanism into the present recipe; for a file shared by several recipes the own copy for this recipe is the allowed way. To change another recipe, the user imports it into BLUEPRINT and asks there, or does it another way. Data rows are sent only after a Yes asked each time (D-1391); the whole recipe text is sent (D-1389). The conversation (text, not data rows) is saved with the session, after a study (D-1392).

**The CLI login:** the CLI runs with the login of the account running the app, with `--setting-sources ""` (DECIDED D-1150); the S16 probe proves that personal memory does not load. BLUEPRINT never reads or stores that login.

**Tests (S16b):**
- deployment off: the app starts headless in a fresh process, a BLUEPRINT flow runs (new recipe, add and delete a step, preview, check, export): `anthropic` is not in `sys.modules`, the fake `claude` on `PATH` records no call, the page holds no Claude panel;
- user off: the same flow; the fake API client and the fake CLI record no call;
- the same flow gives the same files and results with the helper on (not used) and off: building is unaffected;
- every deployment file of `config/app_features/` passes the validator before and after the new keys; `users: many` (or no line) with `claude_cli` starts the app with the helper off, one line in the start text and the same sentence in the Claude tab of BLUEPRINT (D-1300, D-1390);
- a known fake key, typed in the panel, is found nowhere after the flow: not in the session folder, the session zip, the export, the logs, the conversation file or any error text; it is gone after the session ends.
What these tests do not catch: a key copied by the person into a recipe comment (the check could warn on a key-like text: PROPOSAL, later); the safety of the keyring itself.

**Built state (slice S16b, built 2026-12-12 on branch `task/bp-s16b`, awaiting review; headless, no screen, no deployment key added):** `app/blueprint/helper_access.py` (no Shiny; imports the libraries and `app.blueprint.helper_adapters` only inside `make_adapter`).
- Level 1: `deployment_helper(agent_flag, agent_config, *, blueprint_enabled)` gives `DeploymentHelper(enabled, backends, model, reason)` from the flag `blueprint_agent_enabled` and the block `blueprint_agent:` as they are today: the allowed backends are the list `backends`; off, with a plain reason, for a flag off, BLUEPRINT off, `enabled: false` in the block, no `backends` or a list that is not valid, or no `model`.
- Level 2: `HelperPreferences(on, backend)` with `load_preferences(path)` and `save_preferences(path, preferences)` (a JSON file with the switch and the backend, never a key; a file that cannot be read gives the defaults and a notice); `status(deployment, preferences)` joins the two levels (`off_at` `deployment` or `user`, the one backend of a deployment that allows one, `choices` when it allows both and the person has not chosen).
- The key: `ApiKeyHolder` holds the typed key in its own memory (no `repr`, no pickle, `end()` forgets it), the keyring (`remember`, `forget_remembered`; `keyring_offered` is an argument of the caller and defaults to NOT offered, the rule of a missing `users` line, D-1157; `keyring` is imported only when it is offered; every failure is one plain sentence without the key). Use order: typed, keyring; nothing else (D-1857).
- `make_adapter(deployment, preferences, holder)` makes the `CliAdapter` or the `ApiAdapter` (key from `holder.key` at each call) only when both levels are on and a backend is chosen; else `HelperOff(reason)` and nothing imported or started. `anthropic` and `keyring` are in the app's `pyproject.toml` `dependencies` and in `uv.lock` (18 packages more: 77 for Linux, 73 for Windows); the import-boundary test has a rule 6 (the building files of `app/blueprint/` import no `helper_*` module; `anthropic` only in `helper_adapters.py`, `keyring` only in `helper_access.py`).
- Tests: `app/tests/test_blueprint_helper_access.py` (61): every shipped app features file, the status table, the preferences file, the holder, the keyring (fake module; a sentinel package proves it is imported only when offered), the building flow in a fresh process with the deployment off, the person off, the helper on and unused (same files and verdicts; `anthropic`, `keyring` and the adapters not loaded unless an adapter is made; the fake `claude` never started), a typed key found nowhere (session folder, both zips member by member, the export, the preferences file, the requests, the errors), the lock.
- Not built here: the deployment keys `users`, `backends` and their validator rules (S16c); the panel with the switch, the toggle and the key field (S20); the folder of the preferences file (no per-user settings store exists in the app: the caller gives the path).
- PROVISIONAL (for Eve): the helper is off until the person switches it on; with both backends allowed nothing is chosen for the person; `enabled: false` inside `blueprint_agent:` turns the helper off; the file of the preferences; every sentence. `anthropic` and `keyring` are declared in the app's requirements only (D-1152 says "the app's requirements toml"): the code that imports them is in `app/blueprint`, not in the library.
- PROVISIONAL (for Eve), its own point: `model` is required in the block `blueprint_agent:` for BOTH backends (a block without it turns the helper off with a plain reason). This conflicts with the comment "claude_api only" beside `model` in `config/app_features/developer.yaml`, which says the model is for the API backend only; the comment is not changed here. The value `claude-opus-4-7` of the shipped file is not verified. Options for Eve: one model for both backends (as built), `model` for the API backend only (the CLI then uses its own default), or one model per backend.


**Built state (slice S16c, built 2026-12-12 on branch `task/bp-s16c`, built on branch, not on dev; PROVISIONAL words and forms):** the deployment keys of D-1157, read by `app/shared/helper_deployment.py` (pure; the validator and the helper use the same functions).
- `users: one | many`: top level of the DEPLOYMENT file; a missing line counts as `many`; any other value stops the app at start (a missing line or `many` with the command line allowed does not: the helper is off for the run and the reason is said, D-1300). `backends`: a list in the `blueprint_agent:` block of the app features file (`claude_cli`, `claude_api`; empty, not a list, an unknown name or a name twice stops the app); absent, no backend is allowed; the older key `backend` is removed and refused at start. The block keys `key` and `api_key_env` are removed and refused at start (D-1857).
- Validator (`AppFeaturesValidator.validate(..., deployment_config=)`, `server.py` passes the deployment file; fatal, one plain line naming the key): `users` wrong value; `backends` shape; with the helper on (the flag as resolved with `app_features_override`) and the command line allowed, `users` not `one` (a missing line too): refused. A file alone (no deployment file given) skips the rules that need `users`.
- `deployment_helper(..., users=)` gives `DeploymentHelper.users`, `keyring_offered` (only `one`); `key_holder(deployment)` builds the `ApiKeyHolder` from them; the command line on `many` makes the helper off with a reason (the same rule as at start).
- Shipped files: `testing/deployments/local.yaml`, `cgmlst_full_default.yaml` and `retest.yaml` (app features `developer`, command line, helper on) now say `users: one`; without it the helper would be off for the run with the reason said (a missing line counts as `many`, D-1300). Tests: `app/tests/test_helper_deployment_keys.py`.
- **PROVISIONAL choices of the builder, for Eve (S16c), each with its options:**
  - (a) DECIDED (D-1300, Eve 2026-12-13, option b): CLI allowed on `many` or without the line: the app starts with the helper off and says why (start text and the Claude tab of BLUEPRINT, D-1390); built. The other Rule 8 refusals (a wrong `users` or `backends` value) stay fatal; the ledger does not say otherwise.
  - (b) `users` at the top level of the deployment file (as built) versus inside the `blueprint_agent:` block. The ledger (D-1157) says only "a deployment declares".
  - (c), (d) ANSWERED by D-1857 (2026-12-24) and built: a deployment never gives a shared key; `key: deployment` and `api_key_env` are removed.
  - (e) The older key `backend` is removed (2026-12-24): only `backends` is read.
---

## 8. Layout and words

### 8.1 The screen (PROPOSAL; Eve's suggestion D-1105: foldable side panels, centre for what must be seen large)

```
+--------------------------------------------------------------------------------------------------+
| BLUEPRINT  Session: amr_study (draft of amr_study.yaml)   [Undo] [Redo]                          |
| Check: 2 errors, 3 warnings - you can keep building.  HOME would refuse it. [See why]            |
| [Import recipe] [New recipe] [Sessions] [Export for HOME] [Export session]                       |
+----------------------+-------------------------------------------------+-------------------------+
| < LEFT (foldable)    |  CENTRE                                         | RIGHT (foldable) >      |
| Recipe parts (tree)  |  v Map of the data (foldable block)             | Tier 1 of table Summary |
|   Info card          |    o Summary -- o j1                            | file: wrangling/Sum...  |
|   Tables             |    o Quality --/  \                             | Built from here:        |
|    Summary           |                    o plot                       |  1 table, 2 plots       |
|     Fields           |    [action bar of the chosen node]              | Steps:                  |
|     Tier 1  (!)      |  [Table] [Plot] [Recipe text] [Guide] [Claude]  |  1 polars_with_columns  |
|     Tier 2 (empty)   |  Table Summary, after step 2 of 3 (tier 1)      |  2 modif_filter         |
|   Joins              |  412 rows -> 380 rows at step 2                 |  3 modif_filter  (!)    |
|   Groups and plots   |  +------------------------------------------+   | [+ Add a step here]     |
|   Plot defaults      |  | sample_id | score | ...                  |   | --- form of step 3 ---  |
|                      |  +------------------------------------------+   | Column [scor     v]     |
| Alerts (HOME's own   |  Step 3 stopped: the column 'scor' does not     | Operator [ge v]         |
| panel; the problems  |  exist. Did you mean 'score'?                   | Missing values [keep v] |
| of BLUEPRINT too)    |                                                 | Comment [            ]  |
+----------------------+-------------------------------------------------+-------------------------+
```

The left panel holds the tree of the recipe parts (foldable) and BLUEPRINT's own Alerts panel, which shows only the lines of BLUEPRINT (DECIDED D-1383 and D-1412: an Alerts panel per user space); the right panel holds the form of that part; the centre shows the table, the plot, the recipe text (editable only with the flag `data_analysis_recipe_edit_enabled`, section 13; a change there is one edit), and the Claude helper as a tab of this centre panel, possibly the last tab (D-1364; it replaces the folding under the centre views). The box drawn under the table in the picture above shows the helper's content when its tab is open.

**The map is in the central panel (DECIDED D-1385, Eve 2026-12-17; it replaces the left-panel place drawn above and in D-1145):** a foldable block above the tabs, as in the old screen. The recipe tree stays in the left panel; the action bar (the node menu) stays under the map (D-1384). The picture above shows the earlier place of the map and the tab [Problems]: read them as replaced (the map in the centre, the problems in BLUEPRINT's own Alerts panel, D-1383, D-1412). The script that draws the map is `app/src/www/lineage_view.js`, directly in `www/` with the other browser scripts (D-1386, D-1396), and is tested in both HOME and BLUEPRINT.

**Problems (DECIDED D-1394, D-1395; built, task BP-ALERTS-ONLY):** the Problems tab of the centre is removed. The problems of the check are listed in ONE place, BLUEPRINT's own Alerts panel in the left panel (each user space has its own, D-1412), and only the present ones: a line is removed when its problem is fixed and all the lines of a draft are removed when the draft changes or closes. The counts in the tree, the "!" of the map and the check line stay. **From a problem to its place (DECIDED D-1407; built, task BP-PROBLEM-CLICK):** each BLUEPRINT line of Alerts carries the tree key of the place that fixes it (`ScreenModel.alert_lines`, from `problem_form.py`); while BLUEPRINT is the open user space and enabled, the line is a button (keyboard reachable) that picks that place through the same `pick(key)` as a tree click (`_alert_pick`); a click on the "!" or "i" of a map dot picks the place too. A line with no place stays plain text. BLUEPRINT's lines are shown only in BLUEPRINT's own Alerts panel (D-1412), so no switch of the open user space is needed and the earlier open point is closed. Build task of the Alerts-only part: BP-MAP-CENTRE.

**Marks on the map and the tree (DECIDED D-1405, refines D-1380; built, task BP-INFO-MARK; the colours and the rule "an error wins" are PROVISIONAL):** a place of the map with at least one error (severity E) carries a "!" (error red); a place with only advices (severity A) carries an "i" (muted grey); the letter tells the kind, not the colour alone. The tree line shows "! (N to look at)" for errors and "i (N to read)" for information, apart. The counts come from `problem_places` (`app/blueprint/map_panel.py`) and `TreeNode.problems` / `TreeNode.infos`. HOME's map is unchanged ("*" for audit steps).

### 8.2 The words at the key moments (PROPOSAL, plain; to be read by Eve)

| Moment | Words |
|---|---|
| New recipe | "New recipe. Give it a short id (letters, digits, _ or -). The file will be <id>.yaml in this BLUEPRINT session. Nothing in HOME changes. Next: add your data files." After the files: "Files taken: amr.tsv, metadata.tsv." After the creation: "The recipe has its tables and no join yet. Next: add the joins with \"New join\". A metadata table needs its join (a left join from a data table) before HOME can open the recipe." |
| Add a table (D-1381) | "Add a table. Choose one data file. It is checked as a new recipe's files are. Nothing changes in the recipe until you add it." After: "Add table lookup from lookup.tsv." plus the notes; "The table is added as a data table (or additional data, or the metadata, by the kind chosen) with an empty tier 1. Join it to the others afterwards. The data file is copied into this session and is not part of undo." |
| Import | "Imported amr_study.yaml into a new session. The original file is not changed. 4 included files and 3 data files were copied. Check: 0 errors, 2 warnings." |
| Shared file | "Table Summary_quality shares these steps with Summary, so your new step would change both. This step goes into wrangling/Summary_wrangling.yaml. [Add to both] [Give Summary its own copy first] [Cancel]" |
| Tier 2 | "This step changes table A's own result. Joins that use table A read its T1, so they will not see it." (shown only when table A also feeds a join; M809 point 4, the Tier 2 moment is row 4; D-1365: tier 2 runs for any table, the row's old sentence is withdrawn; built 2026-12-17, D-1380: the words are `utils.recipe_tiers.tier2_unseen_words`, shared with HOME's check, advice S12, `recipe_format_spec.md`) |
| Named T3 | "A named T3 reads a named T2 and has data steps of its own. A plot has no steps: it reads a place with `from:`." (PROPOSAL, not in the code as written) |
| Step counts | "Step 2 (modif_filter): 412 rows before, 380 after (32 removed)." |
| Step counts at a join (D-1811; built) | "Step 1 (polars_join): 42 lines became 126 at this join." Numbers only, at the join's tier 1; before the first join step the rows are those of the first table of `from:` as the join reads it (the lines the completion of the ids added are counted; when the result holds such lines the sentence says how many, or says that it may, when the column that marks them is not in the result; words PROVISIONAL). Not known: no join sentence |
| Step fails | "Table Summary stops at step 3 (modif_filter): the column 'scor' does not exist. Did you mean 'score'? Shown: the table after step 2." |
| Below a failure | "Not built: plot amr_bar reads table Summary, which stops at step 3." |
| No data | "Table Quality has no data file in this session. Upload one, or name it in the example data." |
| Check line | "2 errors, 3 warnings. You can keep building. HOME would refuse this recipe." |
| HOME's view | "What HOME would say: <HOME's own message>." / "HOME would open this recipe. Its report would list 3 warnings." |
| Export, allowed | "HOME would open this recipe. BLUEPRINT writes the folder exports/amr_study_2026-12-10 with the recipe and 4 included files. Move them into HOME's recipe folder yourself; BLUEPRINT does not copy into HOME." |
| Export, refused (D-1142) | "Not exported: HOME would refuse this recipe (2 errors, below). Correct them, or use Export session to keep or share your work." |
| Target exists | "A folder named amr_study_2026-12-10 is already there. Nothing was written. Choose another name or folder." |
| Claude, before sending | "Claude (through the API) will receive the app's instructions with its list of steps and plot parts, the descriptions of steps your message names, the recipe text (3 files, 210 lines), the 2 problems of the check, this conversation and your message, with the folders the app knows replaced. No rows of your files are sent unless you say yes to the rows shown. The contact of your recipe is not sent; other text of the recipe, your message and this conversation are sent as written and may hold names. [Show exactly what is sent]" (built, words PROVISIONAL). The question about rows carries in error red, above its buttons: "Do not send confidential data. You decide, and you are responsible for what is sent." |
| Claude, proposal | "Claude proposes 2 changes (shown below). After them: 1 error, 3 warnings (now: 2 errors). Nothing changes until you click Apply." |
| Undo | "Undone: 'Add step modif_filter to tier 1 of Summary' (from the form)." |
| Programming error | "This is a fault of the app, not of your recipe. Nothing was changed. Please report it with this text: ..." (D-0068) |

Jargon replaced: "place" is not shown (the screen says "tier 1 of table X"); "profile" is not shown ("What HOME would say", "Check as a Gallery example"); "entity" stays only where the recipe key is named, with its help line.

### 8.3 Seeing the detail (D-1154; the help "?" and the marked lines BUILT, form and words PROVISIONAL)

- **The lines of the box a person works in** (built). The mark follows the focus of a box of a form (no button at each box: one act, the same by mouse and by keyboard). The tab "Recipe text" then shows the file that holds the value (an included file too), its lines marked, and one line in words: "Marked: name, lines 12 to 15 of file." A value not written yet marks the part it belongs to and says so; a new step or layer says it is not written. The tab is not brought to the front: "?Recipe" or "Show in the recipe text" does that. Read-only text: the lines are marked in it. Editable text box: it is never drawn again or written over for a mark; the marked lines and two lines around them are shown above it, with a line saying that typed, unapplied text is not in them. The mark goes when another part is chosen, another step or layer stands where it was, or the draft was changed elsewhere (another window) since the page was drawn. A key is marked where the loader takes it from (an unquoted `on:`, a key written twice). A file outside the recipe's folder is not read: the line says the place cannot be shown. When another file than the shown one holds typed text that is not applied, one line names it and how to see it. Marked forms: steps (Action and its values), field type, format and scale, the boxes of an element (info, table, join, group, plot and so on), the new id of a place, the layers. NOT built: the diff of the file after a change.
- **The path** is that of the edit: `utils.recipe_edit.value_lines` (the positions of the text, `!include` followed). Code: `app/blueprint/field_mark.py`, `app/shared/recipe_text_view.py` (`marked`).
- **Selectors:** actions from `actions_at(place)` (by category, with the one-line summary), plot components by category, columns from the place's columns (the preview's when data is there, else the declared plan), types from the spec's list, places from the map and the tree.
- **The engine's help** (built). "?" beside the action of each step (and of the one being written) and beside each layer's component (and the one to add) opens, in the form, our summary and description, what is not offered of the wrapped function (`not_exposed`), and, folded, the help of the function it wraps (`wraps`), as plain text. The name of each "?" tells the step or layer ("Help on step 2, polars_sort"). An entry that wraps nothing says that it has no engine help of its own. No network, no web address added. Opening it is done in the browser only, so no form is drawn again; it is closed when the form is drawn again. Each library gives the help of its own entries (`engine_help_of_action`, `engine_help_of_component`), as HOME's `help_registry` reads it. Code: `app/blueprint/help_view.py`.
Tests: `app/tests/test_blueprint_field_help.py` (every registered action and component gives a text), `libs/utils/tests/test_recipe_value_lines.py`, `app/tests/test_blueprint_field_mark.py`, `app/tests/test_blueprint_field_help_browser.py`.

### 8.4 "Where is it used?" and "These texts still say ..." (built; words, colours and the limit of 6 are PROVISIONAL)

Both lists are in the right panel, above and below the form of the part. They inform: nothing is refused and no file of the recipe or of the guide is written. HOME reads neither list. Code: `utils/recipe_uses.py`, `utils/old_words.py`, `app/blueprint/used_lists.py` and `used_panel.py`.

**A heading whose steps changed (item 579, D-1994; words PROVISIONAL).** The list also holds a heading and sentence that stand as they were while the steps under them changed since the oldest compared state that holds them (a step added, removed or moved, another action, operator, join kind or handling of missing values). Rewriting the heading or the sentence takes it off; "This is right" keeps it off until the steps change again. Only changes made in BLUEPRINT are seen. The helper's instructions ask it to draft headings and sentences, one edit for each text.

- **Used in.** For a table or step: "Used in N places": the places that read it and the figures built from it. For a column: one line per use, headed "N uses in M places", each line opening its place; "Made in ..." names the step that makes the column and is not counted. A step that summarises the whole table (the registry's aggregation actions that ask for no column) and a formula that takes columns without naming them (a type, a position, a selector) are listed as taking every column. What cannot be followed is said, and the head then says there may be more.
- **Texts that may be old.** After a change, the texts of the recipe and the sentences of the guide that say a value the recipe has less often than before, or that stands elsewhere now (a number is judged per place and per argument, so swapped limits are found). "Open" goes to the place; "This is right" is kept in the session, outside the recipe. A guide sentence says its heading and line number; its "Open" shows the tab Guide at that sentence (8.5). Six or more guide sentences for one word are closed under one line with their number. A recipe that does not read says that the list cannot be made.
- **Earlier states** are read once and kept in the session folder `read-states` (not exported; a copy that only saves time).

### 8.5 The tab Guide (item 634; words and layout PROVISIONAL)

For reading only. It is there only with BLUEPRINT; the button "?Recipe guide" beside "?Recipe" and the "Open" of a guide sentence (8.4) lead to it.

- **The same page as HOME.** The notices about the guide, the author's text and the places and steps read from the recipe are drawn by one component, `app/shared/guide_page.py`, with HOME's safety rules for text of others. So the recipe maker reads what a user of the recipe reads.
- **Advice to the writer** (items 692 to 694; built, words PROVISIONAL). The tab, and no page of HOME, advises when the quick guide has nothing under "Do not do", "Do" or "What each figure counts" and when it is longer than 600 words (`utils.recipe_guide.writer_advices`). Nothing is refused. For a draft with no guide it names the quick-guide form; advice, words and template page read one list, `utils.recipe_guide.QUICK_FORM`.
- **Which file.** The guide beside the draft's recipe file, found by `utils.recipe_guide.find_guide`; the tab names it by its file name only (from `guide_name`). It is written outside the app.
- **The draft holds a copy**, made at the import (6.3), and **"Read the guide again"** replaces it (item 678; the way of working with the guide is PROVISIONAL until Eve has tried it: task GUIDE-WORK-TRY-1). It reads the guide beside the recipe file the draft was imported from, found and limited as at the import, writes only the draft's copy (never the file read; the recipe of the draft is untouched), and the list of 8.4 follows. One line says what happened: read again, nothing changed, the file is gone, or why it cannot be used; in the last two the draft keeps its copy. The new copy is what the export and the session file carry. **The place** is the one the app wrote in the card at "Import recipe" (`imported_from.path`); a session file never brings one (`export_session` leaves it out and `import_session` does not take one in). A draft from a session file, or a new recipe, has no button and one line says why. A draft made by "Import recipe" before this change has the place (the card holds it since S12). **Without a guide** the tab says what to write, the name of the file and where to put it (PROVISIONAL words).
- **At a sentence.** The part of the text written on that line (paragraph, list item, table row, heading, block of code) has a frame, the old word is bold and underlined, the line and the sentence are said above, and the page scrolls there once for each click. The sentence is looked up in the list as it is now: after an edit that removes it from the list, nothing is framed and the tab says so.
- **In view.** The tabs lie below the map, so what opens one brings it into view: "?Recipe", "?Recipe guide" and the map's "Show in the recipe text" scroll to the tab bar once the tab is drawn (`app/blueprint/into_view.py`, one way for all; an "Open" of a sentence scrolls to the sentence). A tab opened below the fold shows the draft as it is now: the outputs in the tabs have a box of their own (`config/ui/theme.css`), without which the browser side of Shiny does not notice that they are shown.
- **Code:** `app/blueprint/guide_tab.py`. Tests: `app/tests/test_blueprint_guide_tab.py`, `test_blueprint_guide_tab_browser.py`.

### 8.6 The map reduced to one table or plot (D-1788; built; words, layout and the rules marked PROVISIONAL)

- **How.** "Focus the map on this" in the node menu of the map (a button, reachable by keyboard; a plot is chosen in the tree, a figure dot cannot be clicked). "Show all" in the note above the map ends it.
- **What stays.** What is before and what is after the chosen node in `utils.recipe_graph` (`lineage_back`, `lineage_forward`); no second computation. A branch that has only the metadata in common is hidden; the metadata itself stays when the chosen table uses it. The metadata chosen: what is built from it (PROVISIONAL). So the other inputs of a later join are hidden, and the note names them: "Hidden, but used by a later join: X, Y." (PROVISIONAL).
- **Said on the page.** How many tables and plots are hidden, and how many problems are outside the focus. The recipe, undo, the checks and the Alerts are untouched.
- **After an edit.** The focus follows: a table added after the focused one is shown. When the focused node is deleted or renamed, the focus ends and one line says so; the line goes when Undo brings the node back or a new focus is made. It is not saved. After "Focus" the keyboard focus is on "Show all", after "Show all" on "Focus the map on this".
- HOME's switch "Show: Whole recipe / Around my selection" is hidden on BLUEPRINT's map, so that there is one way to reduce it (PROVISIONAL).
- **Code:** `app/blueprint/map_panel.py`, `utils/lineage_layout.py` (`view_data(only=)`). Tests: `app/tests/test_blueprint_focus.py`, `test_blueprint_focus_ids_browser.py`.

### 8.7 Matching ids while a join is designed (D-1791; built; words and place PROVISIONAL)

The form of a `polars_join` step says, directly under its key boxes, how many of the key values of this table are found in the second one, and the reverse, in at most four lines. Counted: the tables as they are at that place of the recipe (after the steps before the join), from the draft's example data through the preview service; counted again only when the tables, their data, a key or `nulls_equal` change (the keys of the stored tables say so). Above 200,000 rows in the data files of the tables of the step (PROVISIONAL limit) no count is made, and one line says so with the number of rows: the tables are read and built again for it (23 s measured at 1 million rows in each of two tables). The recipe's entity word is used when the key is the entity id, else "different values of <columns>"; a key of several columns counts the combinations. A missing value in a key has a line only when there is one (with `nulls_equal` it counts as a value). A found value that is only on a line added by the completion of ids is said; when a step before the join removed or renamed the column that marks those lines, or changed its type, the form says that this cannot be told. A step before the join that overwrites that column with other true or false values is not seen: the count then takes the new values, and added lines can be left out without a word (`current_limits.md`). Different key types: said, no count. No data, or a step that fails: one line in the app's words (the table and the step, no engine text). The other join kinds are not counted, and the form says so. The app chooses no key and no join kind. A parameter of the registry names what the screen draws under its box (`slot`). Code: `app/blueprint/join_ids.py`, `ScreenModel.join_id_lines`. Tests: `app/tests/test_blueprint_join_ids.py`, `test_blueprint_focus_ids_browser.py`.

---

## 9. Retiring the old code

DECIDED: BLUEPRINT is rebuilt as a whole (D-0885), its navigator rebuilt on the recipe graph with no shim (D-0031); a removal leaves a tombstone (rules_legacy_management, agent principle 4).

**DONE at BP-S21** (merged 2026-12-17, ADR-109), except `libs/blueprint_arch/src/blueprint_arch/new_recipe.py`, which is still there.

| Goes | Condition before removal (HOME first, F5) |
|---|---|
| `app/modules/wrangle_studio.py` (WrangleStudio, `apply_logic`, TubeMap screen) | HOME's `home_theater.py:1527, 2899` stops mounting it; `audit_stack.py:262` legacy fallback (`home_state is None`) checked: unreachable then removed with a test, or turned into a HOME task |
| `app/handlers/blueprint_handlers.py` (incl. `_undo` with no caller, Save that overwrites) | new BLUEPRINT handlers in place |
| `libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py`, `blueprint_mapper.py` (TubeMap data) | `export_handlers.py:1955` no longer uses `build_plot_lineage`: the two functions move unchanged out of blueprint_arch (to utils or HOME's export code) with a byte test of the export; replacing them by `lineage_data` is a separate HOME decision |
| `group_plot_manager.py`, `join_designer.py` (offers `outer`, not an action), `new_recipe.py` | replaced by edits and `recipe_factory.minimal_recipe` |
| `schema_registry.py` | `help_registry.py:52, 79` and `server.py:46` read the catalogues from the shared package |
| `agent_adapter.py`, `agent_context.py`, `agent_tools.py`, `agent_tool_parser.py` | new adapters (S16); `bootloader.py:1256, 1266` builds the new one |
| `app/modules/blueprint_plot_view.py`, `blueprint_tier_refusal.py`, `plot_defaults_form.py`, `validate_runner.py`, `orchestrator_helpers.blueprint_is_open` | each checked by grep for HOME callers first |
| the TubeMap JavaScript and CSS (grep in `app/src`) | |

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

| # | Slice | Tests that can fail | Proof that HOME is unchanged | Size | Model | After | State (2026-12-12, `tasks.md`) |
|---|---|---|---|---|---|---|---|
| **Phase A: moves, HOME unchanged** | | | | | | | |
| S1 | Import-boundary test (1.6) with the allow-list of the grep | each rule fails on a planted tree; a stale allow-list entry fails | touches no HOME code (one test file); HOME suite green | M | [sonnet/medium] | - | DONE merge 28bb4d9b |
| S2 | MOVE `lineage_view.py` to `utils.lineage_layout`; the browser script becomes a shared asset | `view_data` of every shipped recipe recorded before, equal after; `test_lineage_view` moved, green | `view_data` of every shipped recipe equal; golden baseline; selected browser tests of HOME's lineage view | M | [sonnet/medium] | - | DONE merge fe8957ba |
| S3 | MOVE the pure part of `build_failure.py` to utils | `test_build_failure_names`, `test_opening_failures` unchanged; golden baseline (it records failures) unchanged | golden baseline (its failures section); `test_build_failure_names`, `test_opening_failures` | S | [sonnet/medium] | - | DONE merge a43eaf94 |
| S4 | MOVE `plot_render_recipe` to utils | the dictionary of every plot of the shipped recipes equal before and after | plot dictionaries equal; golden baseline (plots section) | S | [sonnet/low] | - | DONE merge 2d0da464 |
| S5 | MOVE `t3_translator` to utils; HOME's audit imports it there | HOME audit tests unchanged; audit trial outputs on the demo recipe recorded before, equal after; allow-list shrinks | audit trial outputs equal; HOME audit tests; selected browser tests of the audit | S | [sonnet/low] | S1 | DONE merge 25a2a99f |
| S6 | MOVE `cache_keys.py` to `utils.table_keys` (with `_load_error_text`) | `test_cache_keys`, `test_engine_keys`, `test_table_keys`, `test_tier3_reader`, `test_audit_keys` unchanged; the keys of every table of the shipped recipes recorded before, equal after | keys of every table equal; golden baseline; the five key tests | M | [sonnet/high] | - | DONE merge 6af89458 |
| S7 | Create `app/shared/`: `catalogues.py`, `engines.py` (the engine registry), `failure_kind`, `notices.py`; `timestamps`, `error_notice` to utils; HOME and `help_registry` import from there | catalogues equal before and after; HOME's gate verdict on every shipped and retest recipe recorded before, equal after; notice tests unchanged | catalogues and gate verdicts equal; golden baseline; selected browser tests | M | [opus/high] | D-1137, S3 | DONE merge 7556892c |
| S8a | Extract `read_table` (ingestion, full read check, completion of ids; file path and shown name passed in; `SessionFile` stays in the orchestrator) | golden baseline; `test_read_source`; the data-check results unchanged; identity test | golden baseline; identity tests; data-check results equal; selected browser tests | M | [opus/high] | S6, S7 | DONE merge 2f664b52 |
| S8b | Extract `ingredient_parts`, `join_parts`, `tier2_parts`, the store into a named folder, the failure explanations | golden baseline; opening tests; identity tests | golden baseline; identity tests; opening tests; selected browser tests | M-L | [opus/high] | S8a | DONE merge f9b5520d |
| S8c | Extract `tier3_parts`, `tier3_frames`, the draw | golden baseline (plots section); tier-3 store tests; identity tests | golden baseline (plots); identity tests; tier-3 store tests; selected browser tests | M | [sonnet/high] | S8b, S4 | DONE merge 301fcc8c |
| S9 | `app/shared/gate.py`: HOME's gate verdict and data check moved out of `data_analysis_recipe_validator.py` | verdicts and data-check results equal before and after on every recipe, faulty retest recipes included | verdicts and data checks equal on every shipped and faulty retest recipe; golden baseline | M | [sonnet/high] | S7 | DONE merge d90f51c8 |
| D1 | Records of phase A: UML (`docs/UML/app.mdj` through the StarUML tool: the new packages `app/shared`, the moved modules, the layers of 1.1), then `audit_uml_model.py --project-root .`; an ADR for the layers and the import rule (D-1136) and the shared package; `@deps` and `build_dep_graph`; `.claude/design/engine_boundary_map.md` for moved engine files | `audit_uml_model.py` and `audit_docs_sync.py` pass; the engine-boundary test passes with the moved files listed | records only; `audit_uml_model.py`, `audit_docs_sync.py` | M | [sonnet/medium] | S2-S9 | open |
| **Phase B: the core, headless** | | | | | | | |
| S10 | **The text-edit slice**: `utils.recipe_edit` (1.3, 1.4): the gate of this slice is the property test over every shipped recipe file and fragment (0 silent errors; every accepted edit leaves the bytes outside its region unchanged; insert then delete gives the same bytes; the dash-line first key placed, 1.3) | the property test; break the content-end rule once: the test fails | a new module no HOME file imports; HOME suite green; S1 boundary test | L | [opus/high] | D-1139 | DONE merge d104e27f |
| S11 | Spec `keys:` blocks and optional parameter `help` (D-1140 i), `utils.recipe_forms`, `actions_at` from the checker's rule (D-1140 ii) | the four tests of 2.4; the check result (codes, places, messages) of every shipped and retest recipe identical before and after: the condition of D-1140 (iii), no `format_version` bump; a test that the new code never reads `context` | HOME's checker reads the spec and the registries: the check result of every shipped and retest recipe equal before and after; `help_registry` output equal; golden baseline | M | [opus/medium] | D-1140, S10 | DONE merge 79efe2f7 |
| S11b | A `summary` per action and component (D-1154) and the engine help of each library from `wraps` (8.3); `help_registry` calls it | every entry has a one-line summary; every help resolves | registries and `help_registry` are HOME's too: `help_registry` output equal before and after (apart from the new summary); registry tests | M | [sonnet/medium] | S11 | DONE merge 0d95b75b |
| S11c | `utils.field_suggest` moved from TEST_LAB; the input-fields edits: pre-fill, type, delete (2.5, D-1153) | the tests of 2.5 | TEST_LAB's scaffolder tests unchanged; HOME not touched (S1 boundary test) | S-M | [sonnet/medium] | S10 | DONE merge b49196bf |
| S12 | `blueprint_arch` draft session (D-1144): folder, store, journal, undo and redo, new recipe, import recipe, rename, restore, delete, export and import of a session; each change written on commit; only the changed file loaded again | the cost per change measured on the demo recipe (6.1) and recorded; import never writes the original; undo after reopening; undo refused after a hand edit; a session zip holds no key and no absolute path; an import with an outside include is told | BLUEPRINT only; S1 boundary test | M-L | [opus/medium] | S10 | DONE built `draft_session.py` |
| S12a | Branch actions, headless (section 3, D-1145, D-1149): at the end of a tier only: new join from a table's tier 1, new plot from a tier end, copy of a plot; "Copy steps to..." as an ordinary edit; each new element as a fragment file, one edit | the branch tests of section 3; check unchanged apart from the new element | BLUEPRINT only; S1 boundary test | M | [sonnet/high] | S11, S12 | DONE merge c046ae44 |
| S12c | Start check (D-1144): refuse to start when the BLUEPRINT folder is inside HOME's recipe folder, one plain line | a planted folder inside is refused; beside it starts | the app start is HOME's too: every deployment file of `config/app_features/` starts as before (headless start test); HOME suite | S | [sonnet/medium] | S12 | DONE merge 429b3a25 |
| S13 | Preview service in `app/blueprint` on `app/shared/build.py`, own folder, keys of `utils.table_keys` | the differential test against HOME's build on messy fixtures; break it once; HOME's folders untouched; two sessions isolated; no-file words | calls `app/shared` read-only: HOME's folders untouched (test); golden baseline | M | [opus/high] | S8c, S12 | built on branch `task/bp-s13`, awaiting review (section 4, Built state) |
| S14 | Check service: build profile after each change, "What HOME would say", Gallery check, problem-to-form rule (section 5) | verdict equal to HOME's gate on the same files; every problem path opens a form node | BLUEPRINT only; same verdict as HOME's gate on the same files | S-M | [sonnet/medium] | S9, S11, S12 | DONE merge 1b1f2851 |
| S15a | HOME's reader of example-data paths relative to the recipe's folder (6.2, D-1148): `orchestrator.py:349, 461, 467, 476`, `example_data_text`, the 10 shipped example-data files (their data stays in `testing/data`, D-1225) | each shipped example-data file resolves to the same data files before and after (absolute paths compared); a moved recipe folder still finds its data | golden baseline; example-data and Data Import tests; selected browser tests of Data Import | M | [sonnet/high] | D-1148, D-1156 with D-1225 | DONE merge 2bb9e800 |
| S15 | Export for HOME (6.2, D-1142, D-1148): only when the check passes, date in the folder name and in `info.exported_date` (the id unchanged, D-1382), id clash warning, example-data file and data copies | the export tests of 6.2: the exported folder passes HOME's gate and builds from a fresh folder, with its example data | BLUEPRINT only; the exported recipe passes HOME's gate from a fresh folder | M | [sonnet/medium] | S14, S15a | open |
| S16 | Claude adapters (CLI with `--setting-sources ""`, API), proposals as edits, what is sent (D-1143: recipe without asking, rows of the files only after a Yes) | fake CLI and fake API tests (7.2); no row of a data file in a request before a Yes; the canary probe test (on request) | BLUEPRINT only; S1 boundary test | M | [opus/medium] | S12, D-1143 | built on branch `task/bp-s16`, awaiting review (7.2, Built state) |
| S16b | On/off and the key (7.3, D-1143, D-1146, D-1152): the deployment gate on the existing keys, the user's switch and API/CLI toggle, the key in the session memory or the keyring; `keyring` and `anthropic` in the app's requirements and `uv lock` | the tests of 7.3 (except the `users` and `backends` tests) | app features are shared with HOME: every deployment file validates as before; HOME suite; the portable release smoke test (`smoke_portable_release.py`) with the new lock | M | [sonnet/high] | S16 | built on branch task/bp-s16b, awaiting review (2026-12-12; section 7.3 Built state) |
| S16c | The deployment keys of D-1157 (`users`, `backends`, `key`) and their validator rules (D-1151) | `users: many` with the CLI refused at start; the keyring not offered on `many` | every deployment file validates as before; HOME suite | S | [sonnet/medium] | S16b, D-1157 | open |
| S16a | Recipe agent instructions (7.1, D-1138, D-1141): the curated file (parts 1 to 3) rewritten; the generator of parts 4 to 6 (structure, index by `actions_at`, detail at the place); the committed `recipe_agent.generated.md`; the deployment's `instructions_file` points at the curated file | snapshot, coverage, place-detail, no-copy and length tests (7.1); break the spec once: the snapshot test fails | the deployment key `instructions_file` changes: bootloader config tests; HOME suite (the old chat panel reads it until S21) | M | [sonnet/high] | S11 | DONE merge 9f277564 |
| S17 | Eve reads the words of section 8.2 (first use, plain words) and the curated agent instructions (7.1) before the screen is built | her corrections written into 8.2 and the curated file | no code | - | Eve | S14, S16a | open |
| **Phase C: the screen and the clean-up** | | | | | | | |
| S18 | Shiny screen in `app/blueprint`: layout, tree, generated forms, preview tabs, check line, undo, recipe text tab; `server.py` wires it with `BlueprintSettings` | a few browser tests (add a step, see the preview, undo); the rest is covered headless | `server.py` changes: HOME suite, golden baseline, selected browser tests plus the smoke set (D-0798) | L | [sonnet/medium] | S11-S15 (S17 does not gate it: the screen is built with the words as they are, D-1367) | open |
| S19 | Map panel (D-1145): choosing places, the node menu with "Branch from here" | a click selects the same place as the tree (browser); every place reachable from map or tree (headless); the map's data equal to `lineage_layout` | BLUEPRINT only; S1 boundary test | M | [sonnet/medium] | S2, S12a, S18 | open |
| S20 | Claude panel in the centre | proposal shown as a diff; Apply then Undo (browser) | BLUEPRINT only; S1 boundary test | S-M | [sonnet/medium] | S16, S16a, S16b, S18 | open |
| S21a | MOVE the two navigator functions HOME's export uses (`build_plot_lineage`, `recipe_structure_of_file` and their helpers) out of `blueprint_arch`, unchanged | the lineage section of an export of the demo recipe recorded before, byte-equal after | the lineage section of an export of the demo recipe byte-equal; HOME export tests | S-M | [sonnet/medium] | - | DONE merge 1a43b1c1 |
| S21 | Retire the old code (section 9); remove `context` from every action entry together with its old readers and registry tests (D-1140 ii; the plot-component hint may stay); HOME's mounts of WrangleStudio removed (`home_theater.py:1527, 2899`; `audit_stack.py:262` checked: unreachable then removed with a test, else a HOME task); tombstones | S1 with an empty allow-list; a grep test finds no `wrangle_studio` name in HOME files; a test that no action entry has `context`; HOME suite, golden baseline, selected browser tests unchanged | HOME suite, golden baseline, selected browser tests; S1 with an empty allow-list | M | [sonnet/medium] | S18-S20, S21a | open |
| D2 | Records of phases B and C: UML of BLUEPRINT (screen layout, components, wiring); an ADR for the BLUEPRINT rebuild that marks what it supersedes in ADR-039, ADR-040, ADR-075 (UI parts; `context` of actions, D-1140), ADR-076 section 3, ADR-082; `.claude/design/spaces/BLUEPRINT.md` (status, layout); `current_limits.md` (old drafts not read; what BLUEPRINT cannot do yet); the user documentation pages of BLUEPRINT; `@deps`, `build_dep_graph` | `audit_uml_model.py`, `audit_docs_sync.py` pass; a grep for the retired module names in `.claude/design` and `docs` finds only tombstones | records only; `audit_uml_model.py`, `audit_docs_sync.py` | M | [sonnet/medium] | S21 | open |

Parallel work (examples): S1 to S6 and S21a together (separate files, three at a time) while the first Opus slice (the text-edit slice, S10) runs; S9 and S8c beside S8b; S14 and S15 beside S13 or S16; S19 and S20 together after S18.

What these tests do not catch: whether a recipe is good science; where a reader expects a comment after a structural edit (a comment above a deleted step stays); the behaviour of a real model (beyond the canary probe); a CLI that changes between the start check and a call; HOME paths that no shipped recipe exercises (the golden baseline covers the shipped recipes only); performance on large data (measured in S13).

---

## 11. Questions of the study, answered (history)

Q1 to Q7 are answered (D-1137, D-1139, D-1140, D-1142, D-1143, D-1144, D-1149; with D-1138, D-1141, D-1145, D-1146, D-1148, D-1150 to D-1155). Items 112 and 113 are answered too (D-1156 with D-1225, and D-1157). Nothing is open.

**Q1. Where the shared build of tables and plots lives: DECIDED D-1137 (2026-12-10), option (a)** the shared app package `app/shared/`, taken out of HOME's build without HOME's session code, used by HOME and BLUEPRINT; HOME's behaviour proven unchanged by its reference outputs (the golden baseline). Not taken: BLUEPRINT driving the libraries itself; changing the library rule. Consequences in 1.2, slices S6 to S9.

**Q2. The one store of a recipe being built and how comments survive: DECIDED D-1139 (2026-12-10), option (a)** the text of the recipe files; only the edited lines change; each edit is re-read and compared with the expected recipe, else refused; comments kept (pointers for the recipe maker, D-0174); no new YAML library; the property test over every shipped recipe file and fragment passes before the edit slice is built (1.3; the text-edit slice). Not taken: ruamel.yaml; the dictionary written again.

**Q3. What the specification must say so that BLUEPRINT adds no rule of its own: DECIDED D-1140 (2026-12-10).** (i) yes: a `keys:` block per element in `recipe_spec.yaml` and an optional `help` per parameter in the registries' `ui_schema`; (ii) option (a): `context` removed for actions, the checker is the only judge (a plot-component hint may stay); (iii) option (a): no `format_version` bump, on condition that the check results are identical before and after. Consequences: 2.3, S11 (the identical-results test), S21 (the removal with its readers), D2 (ADR-075).

**Q4. Export for HOME: DECIDED D-1142 (2026-12-10).** Export only when the recipe passes the check; folder name `<id>_YYYY-MM-DD`, the recipe id unchanged (D-1382 changes the dated id); BLUEPRINT can write the example-data file with the data copies; a warning with the file name on an id clash in a folder the user names; BLUEPRINT sessions renamed and exported as in HOME. The base of the example-data paths: the recipe's own folder (D-1148; the shipped data stays in `testing/data`, D-1156, D-1225). Consequences: 6.2, S15a, S15.

**Q5. Claude: DECIDED D-1143 (2026-12-10), refining D-1138, with D-1146.** The helper reads the recipe and the person's description and adjusts the recipe until it is good; the recipe is sent without asking, rows of the files only after asking; the `anthropic` package may be added; each user's key kept for that user only; on/off by the deployment (D-1146) and by the user, off never affecting building; API key and CLI login both, with a toggle; the instructions included as much as possible. Consequences: section 7, 7.3, S16, S16b.

**Q6. BLUEPRINT's place and sessions: DECIDED D-1144 (2026-12-10)**, with D-1145. Sessions as in HOME in `SPARMVET-VIZ_APP/blueprint/sessions/<session id>/`; restore, export, import; each change written at once (cost measured in 6.1); add and delete steps; the BLUEPRINT folder separate from HOME's, the start refused when it is inside HOME's recipe folder. Branching and the map (D-1145): section 3. Consequences: 6.1, S12, S12a, S12c, S19.

**Q7. A branch in the middle of a tier: DECIDED D-1149 (2026-12-10), option (a).** Branching is only at the end of a tier; a split inside a tier is written as copied steps; no format change.

Items 97 to 104 answered: D-1148 to D-1155. Items 112 and 113 answered: D-1156 (replaced in part by D-1225) and D-1157.

Not asked again (answered by the design or already open elsewhere): a check that cannot run counts as a refusal in "What HOME would say", as in HOME; the journal records which changes came from Claude (the recipe itself does not); the words that encourage declaring the sample key stay O5 of the scout page; the scaffold from data files is TEST_LAB's, after BLUEPRINT (D-1133); "alternative (b)" of D-1104 for the lineage was not found by round 1 and the map follows D-1136 (`lineage_layout`).


---

## 12. Build plan (PROPOSAL; slices of section 10 in build order)

State 2026-12-12: steps 1 to 7 are built apart from S13 (the preview, open) and D1 (open); steps 8 to 11 are open except S15a and S16a. The order after D-1184 is plan B (the step numbers of `tasks.md` differ by one from BLUEPRINT's step 7 on).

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
| 8 | S16 Claude adapters [opus/medium] | S15a example-data reader (after D-1156 with D-1225) [sonnet/high]; S15 export [sonnet/medium] | fake CLI and API tests; export passes HOME's gate from a fresh folder |
| 9 | (no Opus slice) | S16b on/off and key [sonnet/high]; S16c deployment keys (after D-1157) [sonnet/medium]; S17 Eve reads the words of 8.2 and the curated instructions (does not gate S18, D-1367) | the tests of 7.3; Eve's corrections written in |
| 10 | (no Opus slice) | S18 screen [sonnet/medium]; then S19 map with branching [sonnet/medium] and S20 Claude panel [sonnet/medium] | browser tests of the screen; HOME suite and selected browser tests (`server.py` changed) |
| 11 | (no Opus slice) | S21 retire the old code [sonnet/medium]; then D2 records [sonnet/medium] | S1 with an empty allow-list; no action entry has `context`; audits of UML and documents pass |

**Points of no return and what checks them:** the moves of phase A change HOME's imports (checked by the golden baseline, the identity tests and HOME's suite at each merge, so each move can be reverted alone); S11 changes the specification HOME's checker reads (checked by the identical-results test); S15a changes where HOME looks for example data (checked by the resolved-files test); S11b changes what `help_registry` shows (checked by its output before and after); S21 deletes the old BLUEPRINT (checked by the empty allow-list and the grep tests; done last, after the new screen is in).

**What remains to prove or to measure during the build (state 2026-12-12 in section 10; the open decisions are none, section 17):**
- Items 112 and 113 are DECIDED (D-1156 with D-1225; D-1157).
- To prove: personal memory does not load with `--setting-sources ""` (the S16 probe, D-1150).
- To measure: the preview cost of a join and a plot (S13); the cost per change after loading only the changed file (S12).
- CONFIRM (minor, PROPOSAL): the folder name `app/shared/`; each library giving the help of its own entries (8.3); the heading of the additions (7.1).
What this plan cannot show: whether the screens are pleasant to use (Eve's review in S17 and after S18); the quality of the helper's advice; HOME paths that no shipped recipe exercises.

---


---

## 13. Gating and where BLUEPRINT loads

The matrix of the flags and the sets is `app_features_scoping_guide.md` (sections 3 and 7); this section says what holds for BLUEPRINT.

- **One flag for the whole user space: `blueprint_enabled`** (D-0007, ADR-092): the nav pill, the panels, the handlers and the helper exist only with it (positive inclusion, ADR-071); `server.py` creates the studio and calls the handlers only when the flag is on (as built `app/src/server.py:200`).
- **The edit flag and the helper flag** (Group D, ADR-077; `rules_app_features_flags.md`): `data_analysis_recipe_edit_enabled` and `blueprint_agent_enabled` both require `blueprint_enabled`; with it off they are a fatal error at start and never rewritten to false (ADR-077; CONFIRM, no ledger line). `blueprint_agent_enabled` is off in every scientist set and on in `developer` and `qa`.
- **The recipe text tab** (section 8.1): the study makes it editable ("a change there is one edit"). The existing flag says a hand edit of the recipe is allowed only with `data_analysis_recipe_edit_enabled` (ADR-075, ADR-077: the escape hatch is read-only otherwise). No decision of Eve covers the combination; this page keeps the decided flag: **the recipe text tab is always shown, and it is editable only when the flag is on** (an agent design choice that restricts a function the study offered; PROVISIONAL; forms edit the recipe in every case, so nothing needs the text tab to be editable; the alternative, an editable tab in every set, is a one-line change of this section and sections 0.2, 1.4 and 8.1 follow it).
- **Which deployments load BLUEPRINT:** D-0942 (2026-12-02) said only the developer deployment loads BLUEPRINT, with no change to the deployment files "for now": that was the deferral of the demo period (D-0896, D-0884). D-1166 (2026-12-10, later) ends the deferral: a first version of BLUEPRINT and TEST_LAB goes into the app now. The ledger's relation of D-1166 names D-1133, D-0896, D-1104 and D-1098 (in part); it does not name D-0848. D-0848 is replaced in part by D-1025 (the ledger's relation of D-1025). That D-1166 also replaces D-0942 in part is a reading, CONFIRM, not a ledger mark (proposed mark 8, not applied). Which sets carry BLUEPRINT, its edit flag and its helper flag is the configuration review, which D-1288 (the other sets are test sets owned by the agents) and the task `CONFIG-REVIEW-1` carry. As built: on in `developer`, `standalone` and `qa`; off in the pipeline sets, `web-demo` and `release/app_features_release.yaml:10`; the demo deployment locks it off (D-0884).
- **The block `blueprint_agent:`** (backends, model, data visibility) is described in the scoping guide section 7 (ADR-076 sections 1, 2, 4, 6; D-1143, D-1146, D-1151, D-1152, D-1157); the helper's own behaviour is section 7 here. The deployment decides whether the helper exists and which backends are allowed; inside a deployment that allows it the user's own switch and the API or CLI toggle apply; off at either level never affects building recipes through the screens (D-1146). A deployment declares `users: one` or `users: many` (a missing line counts as `many`) and lists the allowed backends; the `keyring` package is offered only on one-user deployments (D-1151, D-1152, D-1157).
- **BLUEPRINT's folder** (D-1144): `SPARMVET-VIZ_APP/blueprint/sessions/<session id>/`; it is never inside the folder HOME reads recipes from, and the app refuses to start when it is (built, `app/src/bootloader.py:192`, `app_root.blueprint_folder_inside_home`; the test of every shipped deployment checks only the pure function, task BP-S12C-DEPLOY-TEST).
- **The sidebars** are declared per set in `workspaces.blueprint` and reach the screen through the registry (D-0011; `config/ui/sidebars/blueprint_standard_left.yaml`, `blueprint_standard_right.yaml`). The panel types of the old screen (`blueprint_main` freestanding, `blueprint_surgeon`, `blueprint_action_help`, `blueprint_plot_defaults`, `blueprint_branch_node`, `blueprint_agent_chat`; the table of panel types left `ui_implementation_contract.md` on 2026-12-12, D-1260: `app_features_scoping_guide.md` section 4) belong to the old code and are replaced at S18 and S21; the panel types of the new screen are PROPOSAL: the layout of section 8.1 (a left panel for the tree and the map, a right panel for the form of the part, a centre for the table, plot, recipe text, problems and the Claude panel), registered in the same registry.
- **Panel names in the rules and the user book that no longer exist** (`blueprint_logic`, `blueprint_nav`): kept in the checklists; the pages are rewritten by the task that edits those files (section 18, row 11).

## 14. Hand-over to the other user spaces (files only: ADR-093, `developer_workflow.md` section 7)

### 14.1 To HOME

A recipe leaves BLUEPRINT only as an export folder that the user moves by hand to the recipe folder HOME reads (D-1134, D-1142; ADR-093: no in-app handoff). The export is offered only when the check passes; the folder holds the recipe files, the example-data file `<id>.data.yaml` and, when asked, copies of the data files (section 6.2). HOME then checks it as every recipe (structure at start, data when it is chosen: `rules_data_analysis_recipe_structure.md` section 11a, ADR-107). BLUEPRINT never writes HOME's recipe folder, so a recipe cannot be "in use" in HOME while BLUEPRINT changes it (D-0847, D-1144); the open point of `home_redesign_intent` operation 10 (O6: what happens when a recipe is changed while HOME has it open) therefore does not arise through BLUEPRINT (reasoned; PROVISIONAL, no ledger line). A recipe the user copies into HOME's folder by hand is rechecked by HOME's own paths (`Bootloader.recheck_changed_data_analysis_recipes`).

### 14.2 From TEST_LAB: "New recipe from data files" (the scaffold; D-1163, D-1181, D-1188; task BP-S12d)

The scaffold (a recipe made from TSV files) moved from TEST_LAB to BLUEPRINT so that there is one scaffolder (D-1163). It is BLUEPRINT's slice BP-S12d (`tasks.md:78`; built headless, see Built state below): every column starts as text; the user picks the id column; a column named like an id is shown as information only; no `sample_id` is assumed anywhere in the code (D-1181); the type rule is that a column whose values keep leading zeros, and similar cases, is text, and the recipe maker may change it (D-1188; the exact rule is `spaces/TEST_LAB.md` section 13). It also replaces the name guess and the 100-row sample of `utils.field_suggest` (section 18, row 7). The files it writes are recipe files in a BLUEPRINT session, and the example-data file lists the user's files (section 6.2). The four defects of the old bootstrapper (it wrote a `plotting` key instead of `analysis_groups`, hard-coded a metadata schema, had no `joins: {}` stub, and baked id-cleaning steps into tier 1) go away with it: the old scaffolder retires with TEST_LAB's TL10 and BLUEPRINT's S21. The task `TL-SCAFFOLD-ZIP-RECIPE-RELATIVE` (the old scaffolder's zip assumes the project folder) is settled by that retirement.

**CHANGED DESIGN (Eve, 2026-12-23, her answer to item 350; it CHANGES BP-S12d, D-1163 and D-1181; built, task BP-NEW-RECIPE-STEPS; the words are PROVISIONAL): a recipe is made step by step, the first screen holds the tables only.** Before this, the screen of "New recipe from data files" also asked for the join of every table (the table to join with, the key on both sides, the kind of join) and which table is the metadata. Everything at once was too much for the recipe maker, and the step by step way lets the Claude helper help at each step. Now:
1. The first screen asks, for each file, only three things: the table id, the id column (or "This table has no id column") and the kind of table: a data table, additional data (a look-up table) or the metadata (D-1404, as in "Add a table"). It asks nothing about joins, and no type table: the types are proposed and can be changed later in the Fields tab. **The kind has no default (PROVISIONAL, built 2026-12-23): it starts at "Choose..." and Create is refused, in one sentence that names the file, while a kind is not chosen. The app informs and does not choose; a silent "data table" would let a metadata file be written as data with no error.** Giving another file, or the same file again, keeps what was chosen for the files already there (an id column that the new content of a file no longer has goes back to "Choose..."); a new recipe starts empty. Two files whose names give the same table id (`a-b.tsv`, `a_b.tsv`) are both shown, each card says so, and Create is refused while two ids are equal.
2. A button "Preview the data" on each file opens a popup that shows the first rows of the file as read (text, nothing converted) and the proposed type of each column, with the note of the rule (why a column is text, whether every row has its own value, whether the name often holds an id), so that the user chooses with the data in front of her. The type shown is the one that will be written: the column chosen as the id is shown as `String`, and the line above the table says so for a column chosen later. The number of rows is `PREVIEW_ROWS` in `app/blueprint/new_recipe_flow.py` (20, PROVISIONAL, Eve's proposal; one constant).
3. The recipe is created with the tables only (`scaffold.scaffold_tables`; `create_session` has no join argument): data tables in `data_schemas`, the metadata as `metadata_schema` (one at most), look-up tables in `additional_datasets_schemas` with no id column and no `completion` (E07). The joins are added afterwards in the open recipe with "New join" and a join step (the map and the checks help). One plain line says what comes next. With a metadata table it stays on the screen, under the message line, until a left join step brings the metadata in (`ScreenModel.metadata_needs_join`): it names the whole step (the tier 1 of the data table, "New join", then a join step in the tier 1 of the new join: a join made by "New join" has no step yet). BLUEPRINT holds a metadata with no join, and its check does NOT show it (no finding, no "!" in the tree): the rule that refuses it, S11, is HOME's gate only (D-0773), and is listed only behind "See why" under "What HOME would say". The Claude helper is given the check findings, so it is not told either. A new recipe shows "HOME would refuse" for having no plot as well. A recipe of source tables alone is valid.
4. `scaffold.scaffold` with `JoinChoice` (the joins in one go) is kept and tested as it was (its join code is what "New join" shares in spirit); the screen does not use it any more.
The words are in `app/blueprint/words.py`. The old "join choices" and "Which table is the metadata?" controls are gone from the screen.

**A refused file (Eve's items 348 and 349, 2026-12-23; built):** a file is checked when it is given, not later: a name that is not `.tsv`, a file that is not UTF-8 and a row of another width are refused at once, in HOME's own words (`app/shared/file_check.py`), and a refused file is NOT kept in the list, so it never blocks the files given after it. Where the deployment offers Test Lab (`test_lab_enabled`, handed in as `BlueprintSettings.test_lab_offered`) the refusal points to the Test Lab tool: for a file that is not UTF-8 the way out is HOME's (`TEST_LAB_WAY_OUT`), and for a file refused by its name the one shared sentence `TEST_LAB_CONVERT_POINTER` says that "Prepare and check files" converts it to a UTF-8 tab-separated copy. A new upload also replaces the refusal line of the upload before (one line for each upload: the refusals of that upload, then "Files taken: ...").

**The top bar (Eve's item 348, 2026-12-23):** the grey text of the top banner is on a new line under the title, as in GALLERY and TEST_LAB (the `.spv-bp-titles` block of `config/ui/theme.css`).

**Built state (BP-S12d, 2026-12-12; the words of the notes and the rule's limits are PROVISIONAL, for Eve; the screen part of it is changed by the block above):** the scaffold is built headless; the screen is BP-S18.
- `app/blueprint/scaffold.py`: `read_tables` (`:161`) reads each file as text, all rows, and gives each column its proposed type, the reason it is text, whether every row is different and whether its name often holds an id (`often_an_id`, `:63`, information only); `scaffold` (`:181`) takes the user's choices (`TableChoice`, `JoinChoice`) and writes the draft through `utils.recipe_factory` with its example-data file (paths relative to the recipe's folder, D-1148). `id_column` has no default (a table with no id is stated as `None`), a missing join key or kind of join is refused, nothing is written before every choice is checked, a file is never replaced. The id column and the join keys start as `String` (D-0225); the user's type is kept as written; the metadata is joined `left` and put last (J16) and the notes say so.
- `libs/utils/src/utils/field_suggest.py` (`read_text_table` `:77`, `suggest_type` `:94`, `suggest_columns` `:124`): the type rule over every row of the column, no name list, no 100-row sample, no Categorical. The name guess `ENTITY_ID_NAMES`, `SAMPLE_ROWS`, `map_dtype`, `read_sample` and `CARDINALITY_THRESHOLD` are gone. `utils.recipe_edit.prefill_input_fields` calls it with the table's own `null_values` and `strip`.
- The old TEST_LAB scaffold stays until TL10: `libs/test_lab/src/test_lab/bootstrapper.py:22` keeps its own `ENTITY_ID_NAMES` (a copy that retires with it; it marks `is_entity_id` itself in `fields_of`, `:67`), and `scaffolder.py` keeps `join_key="sample_id"`.
- Tests: `app/tests/test_blueprint_scaffold.py` (the draft passes the build profile with no plot, HOME's gate with a plot, the joined table builds, no column name in the code, the type examples of `spaces/TEST_LAB.md` section 13), `libs/utils/tests/test_field_suggest.py`.
- Limits told to Eve: the 16-digit limit counts the whole-number part only (a long measured decimal stays a number); `NaN` among numbers makes the column text (the user adds `NaN` to the table's missing words or changes the type); Categorical is no longer proposed; `Boolean` is proposed for lower-case `true` and `false` only; `Datetime` and `Time` are no longer proposed (the old rule inferred them; a column of dates with a time is text until the user changes it); a file that is not UTF-8 text is refused in HOME's own words (the byte, the line, "save as UTF-8"): `scaffold.py:149` calls the ingestion's `check_text_encoding` and shows it through `app/shared/file_check.py` `reason`, as HOME's Data Import does (D-1177, D-1190); test `test_a_file_that_is_not_utf8_is_refused_in_the_words_home_gives`.

**Add a table to an open recipe (BP-ADD-TABLE, D-1381; built, words PROVISIONAL):** the top bar of an open recipe has "Add a table from a data file". One file is read as a new recipe's files are (`scaffold.table_schema`, the one place that makes a schema; the same UTF-8 and whole-file check, the same proposed types, D-1188), the user names the table id (refused when used by a table, a join or `metadata_schema`, or not portable) and the id column (or "no id column"; never assumed, D-1181) and may change types. `ScreenModel.add_table` makes ONE edit (one undo): the schema in `data_schemas` with an empty tier 1, and the data file listed in the example-data file; the check runs after it. The file's bytes are copied into `recipe/data/` before and stay after an Undo (a data file is not part of undo; a refusal removes the copy it made). **Three kinds (BP-ADD-TABLE-KINDS, D-1404, built, words PROVISIONAL):** the box asks "What kind of table is it?": a data table (`data_schemas`), additional data, a look-up table (`additional_datasets_schemas`; it declares no id column and gets no `completion`, E07; the box does not ask for an id column), or the metadata (`metadata_schema`: its id is always `metadata_schema`, the box does not ask for a table id; it keeps its id column and its `completion`). Each kind is ONE undoable edit (`ScreenModel.add_table(choice, kind)`, `scaffold.table_schema(choice, kind)`). Only one metadata is allowed: when the recipe has one, the box does not offer the choice and says so in one line, and `add_table` refuses a second. With no data table yet the metadata is still added; BLUEPRINT's check then shows S10 in its Alerts (S11 is HOME's gate only, J16 and J17 show only once a join lists the metadata); the box says in one line that the metadata is joined with a left join from a data table in tier 1 and that the recipe needs another table. The metadata is not a node of the map (D-0632): it shows in the tree. OPEN (PROVISIONAL rule built): whether BLUEPRINT should refuse the metadata before any data table (built: it does not). **Where the new section lands (BP-ONE-TABLE-BRANCH task 2, built):** the metadata is written just after `data_schemas`, additional data after the metadata (or after `data_schemas`), both before `joins` and `analysis_groups`, the order the scaffold writes (`AddKey(..., before=...)` of `utils.recipe_edit`; the comment lines right above the next section stay with it). Tests: `app/tests/test_blueprint_add_table.py`, `libs/utils/tests/test_recipe_edit.py`.

**What a data file must be (D-1000; the owner decided 2026-12-20; built):** BLUEPRINT judges a data file by its NAME, like HOME's Data Import: only a tab-separated file (`.tsv`, in any case of letters) is taken, at every entry ("New recipe from data files", "Add a table", the data file of a table). It is the one rule of `app/shared/file_check.py` (`name_refusal`), with the same rule and, apart from HOME's words for its own panel ("This dataset", "Data Import"), the same sentence: a `.csv`, `.txt`, Excel or Parquet file is refused with "Convert it to a tab-separated file (.tsv) first, then upload it again." (words PROVISIONAL), and a refused file adds nothing to the draft and leaves the files already chosen as they are. The pickers say "tab-separated text, .tsv" and offer only `.tsv`. The content is NOT checked (which separator is inside is not guessed), so a `.tsv` that holds commas is read with a tab; the file card no longer says the separator. The file is never converted. Parquet: BLUEPRINT has no Parquet entry and refuses a `.parquet` file by name, as before.

**A one-table branch (BP-ONE-TABLE-BRANCH, D-1418, built, words PROVISIONAL):** "New join" with no other table chosen makes a join with ONE ingredient, a branch of that table: its own tier 2 and plots. The box says so: "A join with no other table is a branch of this table: its own tier 2 and plots." The recipe check shows no error (only the advice J03, a description) and HOME's gate has no problem with it (`app/tests/test_blueprint_one_table_branch.py`). Still refused, questions for Eve: a branch from a joined table (D-0344) and from a tier 2 end.

### 14.3 To and from GALLERY

GALLERY has no handoff (ADR-093: a user copies YAML by hand). BLUEPRINT's Gallery check ("could this recipe be a Gallery example", section 5) is information only. A recipe that BLUEPRINT exports is not a Gallery bundle; the Gallery's own rules are `rules_gallery_standards.md`.

---

## 15. Settled by Eve

| # | Point | Decided in | Where it is here |
|---|---|---|---|
| 1 | One flag `blueprint_enabled` for the whole user space; recipe `id` equals the file name | D-0007 | 13 |
| 2 | BLUEPRINT may author a named T3 (the data steps that go to a plot, which reads it with `from:`); a plot holds no steps (replaces ADR-082 section 4; D-1426 reconsiders D-0063's plot tier 3) | D-0063, D-1426, D-0306 | 0.3 |
| 3 | One pure join-key rule in `libs/utils`, called by the build, the preview and the checker; the preview catches only the expected errors | D-0065, D-0068 | 4, 5 |
| 4 | BLUEPRINT shows every warning and never blocks the building; errors and warnings look distinct; informing about undeclared file columns is BLUEPRINT's | D-0009, D-0059, D-0079, D-0374 | 5 |
| 5 | The recipe graph is one in `libs/utils`; the navigator is rebuilt on it; no shim, no half fix | D-0031, D-0065 | 1.1, 9 |
| 6 | A save keeps the comments of the recipe file | D-0174 | 1.3 |
| 7 | BLUEPRINT is an IDE to build recipes; an existing production recipe is not replaced by mistake; comments can be added and are never lost | D-0495, D-0393, D-0394 | 6.1, 6.2 |
| 8 | DROPPED (D-1552, 2026-12-19): the recipe file name rule `name_date` and the refusal of an upload under an existing name; a better way is the session copy (D-1034) and the export original (D-1292). Was: a recipe file name is `name_date` (ISO date); an upload under an existing name is refused; overwrite only in the user's own place | D-0390 to D-0394 (replaced in part, D-1552) | 6.1, 6.2 |
| 9 | BLUEPRINT must not disturb HOME's recipes; its recipes are separate | D-0847 | 6.1, 13 |
| 10 | BLUEPRINT is rebuilt as a whole (D-0885 is a direction, "details open"; D-1105 says what it must do): its map is redone, the user adds steps at T1, T2, T3 and plots, it has its own place and sessions, the elements are added in forms | D-0885, D-1105 | 0.2 |
| 11 | BLUEPRINT creates and edits drafts that are not production recipes; after validation it exports one; it has sessions | D-1025 (replaces in part D-0848; D-1030 replaced by D-1144) | 6 |
| 12 | The imports of BLUEPRINT: a layered rule (what BLUEPRINT may import), the boundary test, the moves, no HOME code reached through BLUEPRINT | D-1136 (refines D-1133) | 1.1, 1.6 |
| 13 | The shared build of tables and plots is `app/shared/`, taken out of HOME's build, tested by HOME's golden baseline | D-1137 | 1.2 |
| 14 | The recipe is held as text; each edit is re-read and compared with the expected recipe, else refused; comments kept; no new YAML library; the property test over every shipped recipe file passes first | D-1139 | 1.3 |
| 15 | `keys:` blocks in the specification and `help` per parameter; `context` removed for actions, the checker is the only judge; no `format_version` bump if every check result stays identical | D-1140 | 2.3 |
| 16 | A specialised recipe agent; the instructions concise and clear: a short fixed part plus the detail of the edited place only | D-1138, D-1141 | 7.1 |
| 17 | Export only when the check passes; the date in the folder name only (D-1382); a warning on an id clash; BLUEPRINT may write the example-data file and the data copies; sessions as in HOME | D-1142 | 6.2 |
| 18 | The helper reads the recipe and the description and adjusts the recipe until it is good; the recipe is sent without asking, rows of the files only after asking; the `anthropic` package may be added; each user's key kept for that user only; on and off by the deployment and by the user; API key and CLI both, with a toggle | D-1143, D-1146, D-1152 | 7, 7.3 |
| 19 | BLUEPRINT's sessions: as in HOME, in `SPARMVET-VIZ_APP/blueprint/sessions/<session id>/`; restore, export, import; each change written at once; the folder never inside HOME's recipe folder | D-1144 (replaces D-1030) | 6.1 |
| 20 | BLUEPRINT allows branching between places and joins and has a good lineage map for navigation, so that the user can do in it all that is possible in HOME (D-1145); a branch is made only at the end of a tier (D-1149). That the map is HOME's layout is D-1136 (the layout moved to `libs/utils`); the node menu with "Branch from here" is the study's design (PROPOSAL) | D-1145, D-1149, D-1136 | 3 |
| 21 | Example-data paths start at the recipe's own folder; relative or absolute, and the file must end in an allowed folder (project folder, the deployment's `locations`, the pipeline data file's folder; D-1596); the shipped data stays in `testing/data` | D-1148, D-1156, D-1225, D-1596 (D-1225's "any path" replaced in part by D-1596) | 6.2 |
| 22 | The Claude CLI runs with `--setting-sources ""`; the app's part of the instructions cannot be removed or overridden | D-1150 | 7.1 |
| 23 | Plan for several users: `users: one` or `many` (missing = `many`), the allowed `backends`; the keyring on one-user deployments only; a study of multi-user deployments when there is capacity | D-1151, D-1152, D-1157 | 7.3, 13 |
| 24 | Each action and component has a one-line summary; each library gives the help of its own entries; the help of the action at the place is shown | D-1154 | 8.3 |
| 25 | The input fields of a table are proposed from the file only for a table that has none, and each proposal is editable; a column with leading zeros is suggested as text | D-1153, D-1188, D-1200 | 2.5 |
| 26 | The scaffold moves to BLUEPRINT: one scaffolder | D-1163 | 14.2 |
| 27 | A first version of BLUEPRINT and TEST_LAB goes into the app now (replaces in part D-1133, D-0896, D-1104 and D-1098's deferral); the build order of plan B | D-1166, D-1184 | 10, 12 |
| 28 | The length of recipe, table and plot ids is checked against the stored-name budget (guidelines for names made in BLUEPRINT) | D-1165, D-1117 | 5 |
| 29 | (moved to section 16 row 27: D-0827 and D-0846 are deferrals, not decisions) | - | - |
| 30 | BLUEPRINT encourages declaring the entity key (the sample key) (the words stay PROPOSAL) | D-0500 | 5, 8.2 |
| 31 | Plot ids are unique within a recipe; no set check across recipes | D-0771, D-1168 | 5 |
| 32 | The unique recipe id is checked by one function, also from TEST_LAB and at save in BLUEPRINT | D-0923, D-1187 | 5, 6.2 |

## 16. Planned or waiting

| # | Point | Task or wait | State |
|---|---|---|---|
| 1 | The slices of section 10 that are open: S13 preview, S15 export, S16 adapters, S16b on/off and key, S16c deployment keys, S17 Eve reads the words, S18 screen, S19 map, S20 Claude panel, S21 retire the old code, D1 and D2 records | `tasks.md:60, 74, 87-100` (BP-D1, BP-S13, BP-S15, BP-S16, BP-S16b, BP-S16c, BP-S17, BP-S18, BP-S19, BP-S20, BP-S21, BP-D2) | open |
| 2 | "New recipe from data files" | BP-S12d (`tasks.md:78`) | built headless (14.2, Built state); the screen is BP-S18 |
| 3 | The plot component rename (`plotnine_`, `modif_`, `step_`) is built BEFORE BLUEPRINT writes recipes | VIZ-RENAME-BUILD-ORDER (`tasks.md:21`; D-0091, D-0210, D-0218, D-1166) | open |
| 4 | The check of the length of new ids with one shared stored-name formula | BP-ID-LENGTH-CHECK (`tasks.md:81`; D-1165, D-1117) | open |
| 5 | The full HOME data check on a copy after a field edit | BP-S11c-GATE-TEST (`tasks.md:66`) | open |
| 6 | The old chat panel and the new curated instructions differ (a "Proposal" against fenced tool calls) until S21 | BP-HELPER-OLD-PANEL-PROMPT (`tasks.md:68`) | open |
| 7 | `amr_knowledge.md` is not wired, uses unprefixed plot names and is stricter than D-1153 | BP-AMR-KNOWLEDGE-FILE (`tasks.md:69`) | open |
| 8 | The deployment key `blueprint_agent.instructions_file` can point elsewhere than the curated file (D-1150) | BP-INSTRUCTIONS-FILE-KEY (`tasks.md:70`): S16b does not read the key, so the app's part cannot be given twice or replaced; what the key means from now (an addition of the deployment, D-1150) and its old meaning for the old chat panel until S21 wait for Eve (7.3 Built state, open point 1) | open |
| 9 | The start test over every shipped deployment | BP-S12C-DEPLOY-TEST (`tasks.md:77`) | open |
| 10 | `DataOrchestrator(example_base=...)` is only the base of a pipeline's data file after D-1225; rename it | BP-S15a-RENAME-EXAMPLE-BASE (`tasks.md:84`) | open |
| 11 | A test for the tier-3 path when `still_valid` is None | TIER3-STILL-VALID-TEST (`tasks.md:73`) | open |
| 12 | The shared lineage script's location: decided, `app/src/www/` (D-1396); it is at `app/src/www/shared/` until BP-ALERTS-ONLY moves it | LINEAGE-JS-LOCATION, BP-ALERTS-ONLY | decided, being built |
| 13 | The helper's conversation is kept with the BLUEPRINT session and goes when the session goes (DECIDED D-1392, D-1784); how is a study, and the report of the conversation is decided with it (D-1783) | BP-AGENT-SESSION-MEMORY-STUDY, BLUEPRINT-SESSIONS (`tasks.md`) | study |
| 14 | The configuration review: which sets carry BLUEPRINT, its edit flag and its helper flag; the release set has all four off | CONFIG-REVIEW-1 (`tasks.md:297, 939`), D-0303, D-1288 | waiting |
| 15 | Three recipe ideas of a parked-wishes line | `tasks.md:79` (NOT DECIDED, no build path) | parked |
| 16 | "Isolate the lineage" (hide the nodes that are neither before nor after the clicked table; DECIDED D-1788) | BLUEPRINT-LINEAGE-FOCUS (closed, section 8.6) | built |
| 17 | The "escalation ladder" of the old page (auto-match, then patterns, then the user decides) is not in the study: its successors are TEST_LAB's set check and similar spellings (D-1161, D-1187, D-1193), the proposal of input fields (D-1153) and the helper | no task | recorded; not designed in BLUEPRINT |
| 18 | The engine in BLUEPRINT: decided: the action selector and the forms take the actions and components from the engine's registry (D-1198, confirms D-0458); an engine the app has no library for is refused (D-0239). Not designed: showing the engine of each part, changing the engine of a part that has steps, a per-tier data engine (the review's E1 to E7) | BLUEPRINT-ENGINE-STUDY-1 (`tasks.md:746`, ACTIVE, D-1166, a study: engine specificity, blocking the adding of elements, the right panel's accordion) | study active |
| 19 | The old BLUEPRINT's items parked by the review (`blueprint_revision/GUIDE.md` 7.1 to 7.13): each is either answered by this page or a recorded wish; see `consolidation/blueprint/blueprint_revision.md` | various | recorded |
| 20 | The Joint Designer pane of ADR-082 Q5 (composite-key pickers and a key-match preview with real data, BP-JOINT-1): the study replaces `join_designer.py` by the generated form of the join step (`on`, `left_on`, `right_on`, `how`, the keys read from the spec) and the preview of the joined table (sections 2.2, 3, 4); the live count of matching keys is not designed. A future overlap preview calls the one join-key rule (D-0065). The old Joint Designer offered `outer`, which is not an action (retires with it) | none | PROVISIONAL; deferred, changes no result |
| 21 | The advice items of the old page and ADR-082 (aggregate early; avoid a branch that is not needed; warn before a step that duplicates a tidy action; flag a missing group key before a join; remind to add info before sharing; a good-practice hover tip on the `comment` field): the checker's advices and the agent's "Good practice" instructions (7.1) carry the first and the fourth; the others are not designed; advice never blocks (D-0009, D-0079) | none | PROVISIONAL |
| 22 | Join counts (rows in, rows out, keys with no match, for the recipe maker, HOME's recipe information and the report) | JOIN-COUNTS-1 (`tasks.md:248`; PROVISIONAL, Eve's point L32); the preview of a joined table (section 4) is where BLUEPRINT would show them | open |
| 23 | The recipe-to-Python idea (a restricted Polars and plotnine file and back) | PY-RECIPE-1 (`tasks.md:181`, idea only, no build) | parked |
| 24 | After a failed load the old screen shows the previous recipe with a console line only | BP-STALE-VIEW-1 (`tasks.md:333`): retires with the old screen (S21); the new design opens a recipe with its problems listed (section 5) | retires with S21 |
| 25 | The recipe form with derived tables ("form 3", `from:`; D-0496, D-0517, D-0518, D-0525): Eve did not confirm it; no later decision exists (her typed turns from 2026-11-22 checked, and the ledger); the format built is format 1. It is a recipe-format matter: one non-blocking item O13 in the "Open for Eve" of `.claude/design/recipe_format_spec.md` (section 21), with the options and a recommendation. A change of format brings BLUEPRINT's forms with it | `.claude/design/recipe_format_spec.md` section 21 (O13); no task | waiting for Eve, owner recipe_format_spec |
| 26 | The rule of recipe making "one column name for one meaning; declare the ID key" is decided (D-0498; BLUEPRINT encourages declaring the key, D-0500). Where it is written is not decided (a checker advice, the helper's Good practice part (7.1), the user book): proposal, no result changes: the Good practice part and the user book | RECIPE-RULE-ONE-NAME-ONE-MEANING (`tasks.md:1098`) | PROVISIONAL (placing) |
| 27 | After a failed load, "Check again", where HOME goes after a BLUEPRINT save, a lasting line for failed plots (Q-042 b, c, d): DEFERRED to the BLUEPRINT design (D-0827, D-0846), no decision. This page answers the part that depends on BLUEPRINT: recipes are separate and never written into HOME's folder (D-0847, D-1144), so HOME goes nowhere after a save and the user moves the export by hand (14.1); BLUEPRINT checks after each change (5). The HOME-side lines ("Check again" in HOME, a lasting line for failed plots) stay deferred | BLUEPRINT-ENGINE-STUDY-1 (`tasks.md:746`) names them | deferred |

### 16.1 The other open BLUEPRINT tasks of `tasks.md` (the slices BP-S* are in section 10): what became of each

| Task (`tasks.md` line) | Fate |
|---|---|
| BLUEPRINT-AFTER-RECIPE-1 (241) | records what changes after the recipe change; the recipe changes have landed; answered by sections 2 and 9; closes with this task |
| BLUEPRINT-CHECK-RECIPE-1 (242) | the "Fix Format" button and the legacy note belong to the old screen: retires with S21; the new design shows the checker's problems with a path to the form (5) |
| BP-STALE-VIEW-1 (333) | row 24: retires with S21; a failed load shows its problems (5) |
| BLUEPRINT-TESTLAB-STUDY-1 (353) | the study this page consolidates (round 2, D-1105, D-1166): done in effect; the coordinator closes the task |
| BP-COMMENTS-1 (554) | answered by D-1139 (a text store, no new library; comments kept, D-0174): the library question is closed |
| BLUEPRINT-PLOT-DEFAULTS-FORM-1 (650), BP-FORM-FIX (836) | the old plot-defaults form (drops `random_state` and `layers`, writes `theme_light`) retires with S21; the new form is generated from the specification (2.2; the four dead keys are refused, D-0220, D-0242) |
| BP-FORM-THEME-FIELDS (837) | old form retires; the theme and nested argument values stay open as a format question: how arguments and nested objects are passed is not decided (D-0218, `rules_viz_factory.md` 1a) |
| BLUEPRINT-HELP-STEP-MODIF-1 (689) | ACTIVE (D-1166): the mechanism is 8.3 (a summary per action, D-1154); the texts for `step_` and `modif_` are the task: open |
| BLUEPRINT-VISIBLE-LOAD-1 (727) | a check for the demo (D-0848, D-0884, D-0942); D-1166 ends that deferral: retires |
| BLUEPRINT-ENGINE-STUDY-1 (746) | row 18: ACTIVE study, open |
| BLUEPRINT-RECIPE-LOCATION (875), BLUEPRINT-RECIPES-FOLDER-IGNORES-DEPLOYMENT (977) | answered by D-1144 and D-0847: BLUEPRINT has its own folder in the app folder, never HOME's; the old listing retires with S21; where an import may come from is 6.3 |
| BLUEPRINT-PLOT-PREVIEW-NOT-MOUNTED-1 (941), BLUEPRINT-NODE-CLICK-WRONG-TABLE-1 (942) | defects of the old screen: retire with S21; the new preview (S13) and map (S19, test "a click selects the same place as the tree") replace them |
| BLUEPRINT-REMOVED-BUTTON-AND-HINT-1 (947), BLUEPRINT-TIER-REFUSAL-MESSAGE-1 (954) | branch-only provisional changes of the old screen (D-0306, D-0307, D-0308): retire with S21; the refusal is answered by D-1140 (checker judges the place) |
| BLUEPRINT-PLOT-RECIPE-BUILDER-STUDY-1 (950) | the need of D-0305 (retired, replaced by D-0306; since D-1426 a plot holds no data steps, they are a named T3): answered in design by the plot form of 2.2 (target, mapping, layers, theme, engine) and D-0306; the study task stays until the coordinator closes it |
| BLUEPRINT-GLOBAL-PICTURE-1 (951), BLUEPRINT-DESIGN-FINDINGS-1 (976), BLUEPRINT-VERIFY-SEVEN-POINTS (1230) | the whole-picture page, the findings and the read-only verification of the old BLUEPRINT (D-0309, D-0493): this page and `blueprint_revision.md` answer them; the old code retires; the coordinator closes them |
| BLUEPRINT-TIER1-TIER2-PROOF-AFTER-HOME-GALLERY (978) | D-0307's proof on the old code is moot; the tests of S10, S11 and S12a build tiers 1, 2 and 3 headless (PROVISIONAL reading) |
| BLUEPRINT-DUPLICATE-PLOT-ID-SHOWN-WRONG (1217) | D-0534 is replaced by D-0771 and D-1168 (a plot id is unique per recipe; repeats across recipes are allowed); inside one recipe the checker's P07; the old navigator retires with S21 |
| BLUEPRINT-ID-REUSED-AND-LEFT-OUT-NOT-SHOWN (1227) | a defect of the old navigator (`RecipeStructure.left_out`): retires with S21; whether the checker refuses a table id reused as a join id is to be verified at S18 |
| BLUEPRINT-PREVIEW-READS-HOME-TABLE (1231) | answered by D-1137: the preview has its own folder and reads no HOME state (S13, test that HOME's folders are untouched and two sessions are isolated) |
| BLUEPRINT-UNDECLARED-COLUMNS (1269) | closed, not reported (D-1438) |
| BLUEPRINT-CAST-TO-INTEGER-WARNING (1274) | D-0376: page 4 ("information that Eve decided BLUEPRINT gives"); built as the advice ST29 of the recipe check, for a column known to hold decimals (`libs/utils/src/utils/recipe_check.py`, `_integer_cast_advice`) |
| BLUEPRINT-JOIN-OUTER-OPTION (1303) | the Joint Designer retires (row 20); the join form takes `how` from the specification and the registry, where `outer` is not an action: retires with S21 |
| BLUEPRINT-AGENT-API-1 (`tasks.md:362`) | the API backend of the helper: answered by D-1143 (the `anthropic` package, API key and CLI login, a toggle); built in S16 and S16b; open until then |
| TIER3-WORDS-MIXUP-CHECK-1 (`tasks.md:952`) | a documentation task that waits for Eve's choice A, B or C (TIER3-READER-AND-TEXTS-1): the seven mix-ups of the two meanings of T3 in the old texts. The page keeps the two apart (since D-1426 the recipe's tier 3 is a named T3 that a plot reads; HOME has no plot place, a step is written at a named T3 or at "steps for this plot") and the words of 8.2 are read at S17; the task stays open for the old texts |
| CONFIG-STEPS-WRITE-1 (`tasks.md:302`) | where BLUEPRINT and the tools write recipe steps: answered by D-1144 (BLUEPRINT's own folder and sessions) and D-1139 (one text writer); closes |
| BLUEPRINT-SESSIONS-DESIGN, BLUEPRINT-REBUILD-STUDY (`tasks.md:38`) | named in the records of the rebuild: answered by sections 1.4 and 6.1 (D-1144) and by this page; the coordinator closes them |

## 17. Open for Eve

None open.

Where the nearest points stand (each is a design choice inside decisions of Eve, or goes to the configuration review; none is an inconsistency between decisions):

- **The recipe text tab and the edit flag** (section 13): agent design, PROVISIONAL. The study's proposal (editable in every set) and the flag of ADR-075 and ADR-077 (`data_analysis_recipe_edit_enabled`) are not both decided by Eve; the page keeps the flag because it is the existing rule and the forms edit the recipe in every set.
- **Which sets carry BLUEPRINT** (D-0942 against D-1166): a reading, CONFIRM, not a ledger mark, that D-1166 replaces D-0942 in part (section 13, mark 8). D-0848 is replaced in part by D-1025, not by D-1166. The choice of the sets is settled in CONFIG-REVIEW-1, with Eve's confirmation (D-1288); the release set has it off (`release/app_features_release.yaml:10`, Built differs row 10).
- **The old page's "advise only", "branch at a node", "never T3" and "reuse WrangleStudio"** are revised by D-1143, D-1149, D-0063 and D-1136 (and D-1166 for the deferral); they are recorded as revisions in section 19, not as open points.
- **The proposal-before-apply discipline** (the helper proposes a list of edits, the user applies or discards each; no tools) comes from ADR-076 section 5 and the study (F6), consistent with D-1143 ("adjusts the recipe until a good recipe is built", which the line does not further specify): PROVISIONAL, no ledger line says it.
- **Recipe form 3 (derived tables, `from:`, D-0496)**: not BLUEPRINT's question: it is one non-blocking item (O13) in `recipe_format_spec.md` section 21, row 25 of section 16 points there; it blocks nothing here.
- **The rule "one column name, one meaning; declare the ID key" (D-0498)** is decided; only its placing is open (section 16 row 26, PROVISIONAL).
- **The study's items 112 and 113** are answered: D-1156 and D-1225; D-1157.
- **The words of section 8.2 and the curated agent instructions** wait for her reading (slice S17); that is her review, not a conflict. The screen does not wait for it (D-1367).

## 18. Built differs

Read on `dev` 2026-12-12; rows 1 to 5, 8, 9, 11 and 16 brought up to date on 2026-12-17 (after BP-S21, task BP-D2, ADR-109); the other rows are as of 2026-12-12 and are checked again when their task is done.

| # | Where | Decided or documented | Built |
|---|---|---|---|
| 1 | The screen | one screen in `app/blueprint` (section 8.1) | CLOSED at BP-S21 (merged 2026-12-17): the screen is `app/blueprint/screen.py` with `screen_model.py`, `map_panel.py`, `helper_tab.py`, `check_service.py`, `preview_service.py`, `export_service.py`, `new_recipe_flow.py`, `scaffold.py`; the old screen is removed. The Problems tab is removed and Alerts is the one problem list, BLUEPRINT's own Alerts panel (D-1394, D-1395, D-1412: Alerts are not shared between user spaces; built, BP-ALERTS-ONLY, ALERTS-PER-SPACE) |
| 2 | HOME mounts the old studio | S21 removes them | CLOSED at BP-S21: HOME no longer mounts the old screen; `app/tests/test_import_boundary.py` (rule 5) finds no name of it in HOME's tree |
| 3 | The `context` field | removed for actions (D-1140 ii), at S21 | CLOSED for the action entries (commit cc713209, merged with BP-S21); the plot component entries still carry it (`libs/viz_factory/src/viz_factory/facets/core.py:58, 81, 126`): D-1140 (ii) names actions only, so this is not a defect of the closed point; whether components lose it too is not decided |
| 4 | Old library code | retired at S21 | CLOSED at BP-S21 except `libs/blueprint_arch/src/blueprint_arch/new_recipe.py`, which is still there (section 9); `blueprint_arch` holds `draft_session.py`, `recipe_agent.py`, `new_recipe.py`. The READMEs of `libs/transformer` and `libs/viz_factory` still show the import of the retired registry (task BLUEPRINT-AFTER-S21) |
| 5 | The import boundary | an empty allow-list at S21 | CLOSED at BP-S21: the old names are refused by a grep test of HOME's tree (rule 5); the allow-list no longer names the old screen |
| 6 | The new helper | the adapters (CLI with `--setting-sources ""`, API) and the panel (S16, S20) | `libs/blueprint_arch/src/blueprint_arch/recipe_agent.py` (instructions and the edit form) and `config/ui/agents/recipe_agent.md`, `recipe_agent.generated.md` are built; `keyring` and `anthropic` are in the app `pyproject.toml` and `uv.lock` only (D-1152; S16b); the old adapter is retired (BP-S21); the adapters are `app/blueprint/helper_adapters.py` and the panel `app/blueprint/helper_tab.py` |
| 7 | Field suggestions | no role from a name (D-1181), the type rule of D-1188 | built (BP-S12d): `libs/utils/src/utils/field_suggest.py` reads every row as text and marks no id by name; `app/blueprint/scaffold.py` is the scaffold (section 14.2, Built state); the old TEST_LAB scaffold keeps its own name guess (`bootstrapper.py:22`) until TL10 |
| 8 | The export | S15 | CLOSED: `app/blueprint/export_service.py` is built and the screen calls it (BP-S18); the session export is in `libs/blueprint_arch/src/blueprint_arch/draft_session.py` (BP-S12) |
| 9 | The preview | S13 | CLOSED: `app/blueprint/preview_service.py` is built and merged; the screen shows the table and the plot (BP-S18) |
| 10 | The release | a first BLUEPRINT in the app (D-1166) | `release/app_features_release.yaml:10` has `blueprint_enabled: false` and the agent flag false (`:12`); `release/profile.toml` excludes the sidebars; the demo deployment locks it off (D-0884) |
| 11 | The records | the page is the design; the rules and the user book follow it (D-1260) | BP-D2 (2026-12-17) did: ADR-109 with the marks on ADR-039, 040, 075, 076 (section 3) and 082; the UML (`docs/UML/app.mdj`); this page; `current_limits.md`; `docs/workflows/blueprint_architect.qmd`, `docs/user_guide/blueprint_data_analysis_recipe_authoring.qmd` and the pages named in `tasks.md`. STILL OLD: `.claude/rules/rules_ui_dashboard.md` section 7, `.claude/rules/rules_app_structure.md` (directory map and ownership matrix), `.claude/design/app_features_scoping_guide.md` and `CLAUDE.md` name the retired modules and the old sidebar panels; ADR-074 is an open question for Eve (item 243) |
| 12 | Flags | the helper only where the deployment allows | `config/app_features/developer.yaml:14` and `qa.yaml:28` have `blueprint_agent_enabled: true`; the `blueprint_agent:` block is at `developer.yaml:50` and `qa.yaml:60`; `instructions_file` at `:56` and `:66` can point away from the curated file (BP-INSTRUCTIONS-FILE-KEY) |
| 13 | Code pointers | `@deps` and docstrings of the new code name this study | 24 files under `libs/`, `app/` and `assets/scripts/` (for example `libs/utils/src/utils/recipe_edit.py`, `libs/blueprint_arch/src/blueprint_arch/draft_session.py`, `app/blueprint/check_service.py`, `assets/scripts/build_recipe_agent_instructions.py`) and 4 tests name `studies/blueprint_2026-12/round2/design.md` sections; they follow this page when the study is deleted (D-1255) |
| 14 | The old page's header | 18 functions | the table of 15 rows in the old text; replaced by this page |
| 15 | The developer journey | stage 3 builds in BLUEPRINT; the scaffold is BLUEPRINT's (D-1163); BLUEPRINT's recipe reaches HOME only by the user's hand (D-0847, D-1144) | `.claude/design/developer_workflow.md:89` still says `final_contract` is the developer's job in BLUEPRINT (removed, D-0034); `:180` says the TEST_LAB scaffold ZIP is opened in BLUEPRINT; `:181` says HOME's selector picks up a recipe saved to disk (BLUEPRINT's folder is never HOME's) |
| 16 | The UML | the use case and the screen of BLUEPRINT follow this page | CLOSED 2026-12-17 (BP-D2): UC-BLUEPRINT, UI-BLUEPRINT and C4-COMP-BLUEPRINT are redrawn for the new screen (map block in the centre, BLUEPRINT's own Alerts on the left, no Problems tab); COM-REACTIVE-BLUEPRINT is deleted with the old handlers; `lineage_view.js` is tagged `app/src/www/lineage_view.js` (D-1396, built); `audit_uml_model.py` passes |

## 19. Proposed ledger marks (not made here)

NEW lines naming the old numbers; the ledger is edited by its owner only.

| # | Mark | Old numbers |
|---|---|---|
| 1 | The design of the BLUEPRINT user space lives in `.claude/design/spaces/BLUEPRINT.md`; the study round 2 and `blueprint_revision/` are replaced by it | D-1132 to D-1157, D-1197, D-1198, D-1200, D-1204 cite the study as source; D-0395 (the review) |
| 2 | Items 112 and 113 of the study are closed: item 112 by D-1156 as replaced in part by D-1225 (D-1225's own line already says it replaces D-1156 in part), item 113 by D-1157 | D-1156, D-1225, D-1157 |
| 3 | An ADR-log mark, not a ledger line: ADR-082 section 4 ("BLUEPRINT never authors T3") is replaced by D-0063; it is already marked in the ADR table cell and in `rules_ui_dashboard.md` | ADR-082, D-0063 |
| 4 | ADR-076 section 3 (seven tools and a tool loop) is replaced in practice by the study (F6: Claude gets no tools and answers with a list of edits), consistent with D-1138 and D-1143, which do not themselves say "no tools": to be confirmed by Eve or left as an ADR-log mark; the meaning of `instructions_file` is read with D-1150; the wording "forced to false" of section 6 is replaced by ADR-077's fatal error | ADR-076, D-1138, D-1143, D-1150 |
| 5 | The `context` field of actions in ADR-075 is replaced by D-1140 (the checker is the only judge) | ADR-075, D-1140 |
| 6 | The meaning of "branch at a node" (ADR-082 Q3, the old page) is narrowed by D-1149 to the end of a tier | ADR-082, D-1145, D-1149 |
| 7 | The old page's "AI advise only" and "the agent never blocks" are read with D-1143 and D-1146 (the helper adjusts the recipe until it is good, D-1143; off never affects building, D-1146; "the user applies each change" is ADR-076 section 5, not a ledger line) | D-1143, D-1146 |
| 8 | Reading, CONFIRM, not a ledger mark, not applied (ledger review, 2026-12-12): D-1166 replaces D-0942 (only the developer deployment loads BLUEPRINT, "for now") in part. A first version goes into the app now; which sets carry it is settled in CONFIG-REVIEW-1, with Eve's confirmation (D-1288) | D-0942, D-1166, D-1288 |
| 9 | D-0308's refusal of a tier-2 step in a tier-1 file is answered by D-1140 (the checker is the only judge of the place; the form writes at the chosen place; her "Q3 ok"); "moot" is the builder's reading through D-1140, to be confirmed | D-0308, D-1140 |
| 10 | D-0306 and D-0307 (D-0305 is retired, replaced by D-0306; the tier 3 button, the "Forward clear" hint, proof that tier 1 and 2 can be built) are carried by section 3 and slices S11 and S12a; the tasks close when their own proofs are run (BLUEPRINT-REMOVED-BUTTON-AND-HINT-1, BLUEPRINT-TIER1-TIER2-PROOF-AFTER-HOME-GALLERY, BLUEPRINT-PLOT-RECIPE-BUILDER-STUDY-1 are open in `tasks.md`, section 16) | D-0306, D-0307 |
| 11 | The layout of `blueprint_architect_ux_spec.md` (the tube map header, the central stack, the right sidebar of logic) is replaced by the layout of section 8.1 (D-1105, D-1145) | D-1105, D-1145 |
| 12 | Not applied (ledger review, 2026-12-12): D-0848 is already marked as replaced in part by D-1025 (D-1025's relation names it). D-1166 does not name D-0848 and is not a mark for it; the rest of D-0848 stands | D-0848, D-1025 |
| 13 | ADR-039, ADR-040, ADR-074, ADR-075 (UI parts), ADR-076 sections 1 to 11 as to the helper's behaviour, ADR-077 (kept) and ADR-082 are carried in this page and in the scoping guide; the ADR log may drop them with the rest (D-1259) | ADR-039, 040, 074, 075, 076, 077, 082 |

## 20. Sources consolidated

| Source | Checklist (`.claude/design/consolidation/blueprint/`) |
|---|---|
| `.claude/design/spaces/BLUEPRINT.md` of 2026-05-20 (old text) | `BLUEPRINT.md.md` |
| `.claude/design/studies/blueprint_2026-12/round2/design.md` (revision 6) | `round2_design.md.md` |
| the other files of `studies/blueprint_2026-12/` (the scout page, round 1, the reviews, the briefs, README) | `studies_blueprint_other.md` |
| `.claude/design/blueprint_revision/` and its `prior_work` | `blueprint_revision.md` |
| `.claude/knowledge/blueprint_architect_ux_spec.md` | `blueprint_architect_ux_spec.md.md` |
| ADR-039, 040, 073, 074, 075, 076, 077, 082 and the other ADRs that name BLUEPRINT | `architecture_decisions.md.md` |
| `.claude/rules/rules_ui_dashboard.md` section 7, `rules_app_structure.md`, `rules_app_features_flags.md` Group D, `app_features_scoping_guide.md` sections 2 to 4 (old 11d and 11e) | `rules_and_contract.md` |
| `.claude/design/developer_workflow.md`, `functionality_dependency_map.md` section 7, `plot_authoring_model.md`, `ui_panel_map_current.md`, `uml_model_plan.md`, `adr076_mvp*.md` | `design_and_contract_pointers.md` |
| `docs/workflows/blueprint_architect.qmd`, `docs/user_guide/blueprint_data_analysis_recipe_authoring.qmd` (user book, follows the design, D-1260) | `docs_pages.md` |
| the inventory `tmpAI/reports/design_inventory_B_bp_gallery_testlab.md` (section BLUEPRINT) | `design_inventory.md` |
| elements that other checklists assigned to this page | `assigned_by_other_checklists.md` |

## 21. Not in this page

- The recipe format and the specification: `.claude/design/recipe_format_spec.md`.
- The tiers, the stored tables and their keys, the completion of the ids: `.claude/design/data_engine.md`.
- The plot cascade and the plot names: `.claude/design/plot_config_cascade.md`.
- Matching rules and the check of one file: `.claude/design/data_matching.md`.
- The flags, the sets and the deployments: `.claude/design/app_features_scoping_guide.md`.
- HOME's sessions, register and audit log: `.claude/design/session_register.md`.
- HOME's export bundle: `.claude/design/export_specification.md`.
- The tools that prepare data: `.claude/design/spaces/TEST_LAB.md`.
- HOME's gate, Data Import, the audit and the lineage panel: `.claude/design/spaces/HOME.md`.
- The how-to for a user: the user book (`docs/`), which follows this design.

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
- One step does one thing. Put it where it belongs: tier 1 cleans one table or one join; a named tier 2 sits in its table or join and summarises after it; a named tier 3 reads one named tier 2 and prepares one result; a plot only draws and writes `from:`, never steps.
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
- tiers: a schema has tier1, tier2, tier3; a join has tier1, tier2, tier3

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

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `rules_ui_dashboard.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- The Joint Designer pane (BP-JOINT-1, ADR-082 Q5) (rules line 195): the file `join_designer.py` of `libs/blueprint_arch` was removed in S21 (commit cc7132093); the join form is generated from the specification (section 2.2)
- YAML escape hatch (rules line 204): `blueprint_handlers.py:1426-1439` (file removed in S21), `bootloader.is_enabled("data_analysis_recipe_edit_enabled")`

