# Review of the round-2 BLUEPRINT design (Sonnet, 2026-12-10)

Verdict: **sound with changes**. The architecture (text store, one executor, spec-driven forms, no Claude tools) is right and mostly well evidenced. Two defects must be fixed before S9 starts: the text-edit prototype silently deletes the wrong step, and the CLI plan leaks context the user is not shown. Nothing in the design reconsiders a decided point silently; the design flags its own tensions (F1, F3, F4).

## 1. Compliance table

| Requirement | Section | Status |
|---|---|---|
| D-1133 right place per step, tier 3 allowed | 3 | covered |
| D-1133 reuse HOME code, never state; never blocking | 1.1, 3, 5 | covered; reinterpreted by D-1136 |
| D-1133 TEST_LAB out of scope | 0 F10, 12 | covered |
| D-1134 export works in HOME, no copy into HOME | 6.2 | covered |
| D-1135 forms from spec + registries | 2 | covered, but the spec lacks kinds/choices/help (2.3, flagged) |
| D-1135 every spec field fillable (info, comment, fields, sources, completion, joins, groups, plots, layers, plot_defaults, entity) | 2.2 | covered; `entity.population` form unclear ("two texts and a choice" for 3 keys) |
| D-1135 writing by the one writer | 1.3, F2 | partly: new text from recipe_factory, placement by new `recipe_edit` (flagged F2; acceptable) |
| D-1105 add/choose places | 3 | covered (adding a NEW table/plot is only implied by the tree "Add") |
| D-1105 preview tables and plots | 4 | covered |
| D-1105 actions with parameters | 2.2 | covered |
| D-1105 undo | 1.4 | covered (soundness issues below) |
| D-1105 every element/component category | 2.2 | covered; 11 free-argument components get a key-value editor |
| D-1105 foldable side panels, centre for large things | 8 | covered |
| D-1105 import/export of recipe and session | 6.3, 6.4 | covered |
| D-1105 Claude via API and CLI, central foldable panel | 7, 8.1 | covered (leak, see 3.5) |
| D-0847/0885 own place and sessions | 6.1 | covered; details OPEN Q6 |
| D-0174/0495 keep comments, never overwrite silently | 1.3, 6.2 | covered (prototype defect below) |
| D-0771 repeated plot ids | 5, F4 | covered; X5 not run |
| D-0063 tier 3 | 3 | covered |
| D-1136 import boundary + test | 1.6 | covered; "a library both import" is not what Q1(a) delivers (flagged F1) |
| D-1136 "shared pieces go into libs/utils" | 1.1 | covered for pure pieces; build core to a shared app package (CONFIRM) |
| workspace_standard: UML and ADR sync law, @deps, build_dep_graph, current_limits, docs qmd | none | **missing** (no slice) |
| CLAUDE.md 2.1: one opus worker at a time | 10 | **violated** (S6, S7, S9, S10, S11, S12, S15 are opus; S6/S9/S10 listed parallel) |

## 2. Claim verification

| Claim | Result |
|---|---|
| (a) text store keeps comments and bytes outside an edit; insert-then-delete round-trips | **PARTLY WRONG.** Re-ran `text_edit_proto.py` on ST22: ALL OK (set, add key, insert into flow list, add schema, no-edit identical). But `delete_item` on a non-last block-mapping item also removes the NEXT item: `steps:\n  - action: a\n  - action: b\n  - action: c` delete index 0 gives only `- action: c`; index 1 gives only `- action: a`. Cause: PyYAML's end mark of a block mapping node sits at the start of the next item, then `find("\n", e-1)` runs to the end of that next line. Output is valid YAML, so the design's invariant 3 ("refuse if it no longer reads as YAML") does not catch it. Insert-then-delete worked only because the inserted item was last. Also: `add_key` to an empty `{}` raises IndexError and to a non-empty flow mapping (`info: {p: 1}`) writes invalid YAML; `joins: {}`, `analysis_groups: {}`, `tier1: {steps: []}` are the shapes `recipe_factory` writes for a new draft, so the first group/plot/join of a new recipe hits this. `set_value` on a scalar with `!include` would drop the tag (not tried; `scalar_text` uses SafeDumper). A block scalar as last value worked; CRLF input gets mixed line ends; anchors set-through worked. |
| (b) ruamel changes 60 of 126 files with no edit | **VERIFIED** (60 of 127 on `testing/recipes` + `assets/gallery_data`, minus `*.data.yaml`; ruamel 0.19.1 in the scratch venv, settings as in `rt.py`). Dependent on dump settings; a tuned config may reduce it but not to zero (folded long lines, flow mappings). |
| (c) registry `context` vs checker | **VERIFIED.** 22 actions lack `t1`, 19 after removing the 3 joins; none lists `t3`; `check_recipe` put each action's own `yaml_example` in tiers 1, 2 and 3: only the three joins are refused (ST05) in tiers 2 and 3. |
| (d) X5 still refuses repeated plot ids | **VERIFIED** (`recipe_check.py:1405-1424`, message "plot ids are unique over all recipes"). |
| (e) HOME imports BLUEPRINT code in seven places | **VERIFIED in substance, count differs.** Imports of `blueprint_arch`: `export_handlers.py:1955`, `audit_view.py:31`, `audit_places.py:31`, `help_registry.py:52,79`, `bootloader.py:1256,1266`; plus `server.py:27,46,296` (WrangleStudio, schema_registry, blueprint_handlers) and `home_theater.py:1527,2899`, `audit_stack.py:262` (WrangleStudio state, not an import). Allow-list in S1 must be built from a grep, not from "seven". |
| (f) CLI flags `--tools ""`, `--system-prompt` | **VERIFIED** on claude 2.1.291 (`--tools` "Use "" to disable all tools"; `--system-prompt`; also `--json-schema`, `--strict-mcp-config`, `--no-session-persistence`, `--bare`). `agent_adapter.py:277` passes `--system`: confirmed. |
| (g) build cannot be a library under Clear Lines; shared app package is legal | **VERIFIED as to the rule text** (Tier 2: no peer imports; Tier 3 "ONLY layer that orchestrates multiple libraries"). Caveat: D-1136 says "a library"; a shared package under `app/` is a reading to confirm (the design does). Also unsaid: the shared package must live outside `app/modules` and `app/handlers`, or the design's own boundary rule 2 fails (folder not named). |
| 205 action / 2,072 component params without `description` | VERIFIED (probe2: 2072 without description; action count not re-derived). |
| Not checked | golden-baseline run, `--help` of nothing else, UML/ADR files, timing of re-read (design says assumed). |

## 3. Soundness

### 3.1 Text store (robust for structural edits?)
The choice (text as the one store, edits at PyYAML positions) is right and beats ruamel on D-0174/D-0495. But "prototype proved it" overreaches: it tested 4 edits on ST22 and one fragment. Found above: wrong-item delete, `{}`/flow add_key, include scalars. Likely further breakages (not run): comment lines between items when inserting before an item, a comment block that belongs to the next section being separated from it (case run: new key landed after `# SECTION two`, dict right, comment reading wrong), `MoveItem` (= delete + insert, inherits the delete bug), moving a table between files, tab/CRLF.
Required changes:
1. The invariant must be: **re-read dict == dict edited in memory**, not "reads as YAML". Refuse and say so when they differ. This alone makes every silent bug a visible refusal.
2. Write `recipe_edit` property-first: for every shipped recipe and fragment, for every node, apply every edit kind and compare with the in-memory edit (the design lists this test; make it the gate of S9, and make S9 fix the delete/flow cases before anything depends on it).
3. Flow containers: say the rule (rewrite the outermost flow ancestor as block, as `insert_item` does) and apply it to `add_key` too. Empty `{}` and `[]` are the normal shape of a new draft.
4. Fall back honestly: when an edit cannot be placed safely, replace the whole value and tell the user which comments were inside it.

### 3.2 Edits inside `!include` fragments, shared fragments
Path resolution through the include map and the "shared fragment: change both or SplitInclude" dialog are sound and well argued (ST22 includes `Summary_input_fields.yaml` twice, VERIFIED by grep count 2). Not prototyped: SplitInclude (copy file + rewrite an include scalar, which is the `!include` tag case above), and an include path that leaves the recipe folder (design handles by telling the user).

### 3.3 Undo and redo by journal
Sound: texts-before by SHA, byte-exact, survives restart. Gaps: redo after a new edit (clear redo stack, say so); undo of `AddFile`/`SplitInclude` must delete the file; the journal stores whole files per change, so size grows with recipe size times edits (small; say it); undo and a file changed outside BLUEPRINT (a user editing the session file by hand) must check the SHA before restoring and refuse otherwise.

### 3.4 Preview isolation
Real for what the design names (own `preview/` folder, no HOME state), but **the extraction list is incomplete**: `orchestrator.py` also imports `app.modules.cache_keys` (keys of every stored table, used throughout), `app.modules.session_data` (SessionFile), `engine_registry`, `id_completion` is utils (fine). S6/S7 do not move `cache_keys.py`; without it the shared build core cannot name or validate stored tables, and BLUEPRINT would import HOME's `app.modules` (breaking the S1 rule). Either move `cache_keys` to the shared package (it is also what proves "same key = same table" for HOME) or let the preview store nothing and say so. Also the BLUEPRINT Shiny package needs notification, timestamp and path-length helpers that live in `app/modules` today (`notification_utils`, `result_lines`, `timestamps`) and `app.src.bootloader` (user folder, flags, palettes); rule 1 of the boundary test forbids `app.modules.*` and is silent on `app.src`. Decide and list them, or the test fails on day one.

### 3.5 Claude panel
- `--tools ""` + `--system-prompt` + `--json-schema` are real flags. But the CLI also loads the user's CLAUDE.md, auto-memory, hooks and plugins unless `--bare`, and `--bare` disables OAuth (API key only, from `claude --help`). So "the CLI uses the user's own login" and "show exactly what is sent" cannot both hold with the plan as written: the shown text is not the whole input. Either run with `--bare` (CLI then needs `ANTHROPIC_API_KEY`, and the two backends are no longer different in login), or `--setting-sources ""` plus an empty working folder and a test that proves no extra context is sent (NOT verified here which of these removes the user-level CLAUDE.md). Add this to the test list; it is a privacy and reproducibility point (D-0155-style: nothing silent). Eve should be told.
- Passing `--tools ""` once at start through the `--help` text read is brittle but acceptable; also check the exit code and refuse output that is not the Proposal schema (planned).
- Applying a proposal as one journal change, with before/after check, is sound.

## 4. Slice plan
- **Order** is right (moves first, with HOME-unchanged proof; core before screen). The import-boundary test (S1) before the moves is correctly placed.
- **Proof that HOME is unchanged:** golden baseline covers builds of shipped recipes only; the gate verdicts, the audit path (S5), `help_registry`, and the bootloader agent adapter need their own before/after records (S6, S8 say so; S5 and the agent moves do not). The nightly/selected browser tests (`select_browser_tests.py`, D-0798) must run before each merge of S2-S8: not mentioned.
- **S0a/S0b** patch code that S19 deletes: they conflict with "no half fixes/no shims" unless the old screen is still in use; justify or drop S0a (the preview defect disappears with S12). S0b is cheap and the flag fix is useful as a reference for S15.
- **Missing slices:** (i) docs and records: UML (`docs/UML/app.mdj` + `audit_uml_model.py`), ADR superseding notes (ADR-076 section 3, ADR-075 UI parts, ADR-082), `current_limits.md`, `.claude/design` pages, `@deps` and `build_dep_graph` after S19; (ii) move of `cache_keys`/`session_data` (3.4); (iii) a first-use plain-words review by Eve of section 8.2 before S16.
- **Parallelism:** S6, S9, S10 all opus and "parallel" breaks the one-opus-at-a-time rule; S7 is [opus/high] L on the most central HOME module during HOME's release (F8): consider splitting S7 into extract-per-function slices, each with the golden check. At most 3 agents and distinct worktrees: S2-S5 in parallel is fine (separate files); S6/S8 touch `data_analysis_recipe_validator.py`/`engine_registry`, check overlap.
- **Tags/sizes:** S9 is M-L but includes the whole text-edit library; given 3.1, size L and opus/high stays. S12 (preview) after S7+S11 is the right place for the "break it once" test.
- **Tests that can fail:** good in S1, S9 (once the invariant is the dict-equality), S12 (differential), S15 (fake CLI). Weak: S16's "a few browser tests" (acceptable), S13 "every problem path opens a form node" (needs a definition for paths with indexes like `joins.j.ingredients[2]`).
- Interim risk to HOME at each move is correctly framed; the removal of `wrangle_studio` from `home_theater`/`server` (S19) is the largest and is last; good.

## 5. The six OPEN questions
They are the right ones, plainly phrased, with options. Missing or to sharpen:
- **Q1** also needs: where the shared package folder is (not `app/modules`), whether `cache_keys`/`session_data` go with it, and the Option (d) "dependency injection in `libs/utils`" (utils holds the sequence, the app hands in `ingest`, wrangler and plot callables). I would still choose (a). **Answer: (a), with the folder and the cache_keys question settled in the same answer.**
- **Q2** **(a), conditional**: text edits with the dict-equality invariant and the property test as the S9 gate; ruamel stays the fallback only if Eve says yes to a new library. Tell Eve the prototype delete bug was found by this review.
- **Q3(i)** yes (spec `keys:` blocks and parameter `help`); also say whether a spec change that adds keys needs a `format_version` bump (CONFIRM) because the recipe check and old tools read the spec. **Q3(ii)** (a) remove `context` for actions (and check `help_registry`, the old picker and ADR-075 section 1 first); a `context` hint for plot components may stay.
- **Q4** (a) export only when HOME would open it (matches D-1025 "after validation"); (c) dated name yes but note it changes the recipe id (D-0914: no two recipes with one id); (d) data copies only on tick, with the example-data paths written for the target. Add a question the design did not ask: **does BLUEPRINT warn when the exported id already exists in a folder the user names?** (it proposes it; make it a stated answer).
- **Q5** (a) recipe text + problems + column names and types, no rows (consistent with ADR-076); (b) SDK: acceptable only as a declared dependency of `blueprint_arch` with Eve's yes (D-0174 rule on new libraries); plain HTTP is the alternative. **Add Q5(c): the CLI context leak and `--bare` vs OAuth (section 3.5).**
- **Q6** recommended layout fine; add one plain question the design left unasked: **where may an import copy files from, and may BLUEPRINT's folder sit inside the HOME recipe folder?** (it must not: D-0847). Recommend the layout as written.
Also missing: **who owns the old `blueprint_drafts` data** (not read: fine, but say so to the user once).

## 6. Most important changes (ranked)
1. Make "re-read dict equals expected dict" the edit invariant; fix `delete_item` and flow `add_key` before S9 claims; make the property test the S9 gate.
2. List and move `cache_keys`/`session_data` (or drop preview storage) and settle `app.src`/notification helpers for the boundary test.
3. CLI leak: decide `--bare`/`--setting-sources`, add a test that proves nothing beyond the shown text is sent; tell Eve.
4. Add the docs/UML/ADR slice; one opus worker at a time; split S7.
5. Rebuild the allow-list from grep; add browser smoke before merges of S2-S8.
