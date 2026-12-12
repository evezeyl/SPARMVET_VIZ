# Checklist: `.claude/design/spaces/BLUEPRINT.md` of 2026-05-20 (154 lines; the old text, replaced by the new page)

**Complete: yes, element by element.** Method: every line of the old text (read from git `HEAD` of `dev` before the rewrite) is in a row. "Page" means `.claude/design/spaces/BLUEPRINT.md` (the new page); the number is its section. State words: DECIDED (D-number), PROVISIONAL, CONFIRM (no ledger line), superseded by.

| Line(s) | Element | Disposition | State |
|---|---|---|---|
| 1-5 | Title "Visual Data Analysis Recipe IDE", type, status (a first version goes in now, D-1166), last updated 2026-05-20 | page: header; the status is replaced by the page's state tables (10, 16, 18) | D-1166 |
| 7-9 | "Feature set locked: ADR-082 four-layer model, MVP/v2/out-of-scope of 18 functionalities, T1/T2-vs-T3 boundary" | page 0.2 (functions), 0.3 (out of scope, T3 authored), 19 mark 3 (ADR-082 section 4 replaced by D-0063) | ADR-082 CONFIRM; D-0063 DECIDED |
| 13-17 | Purpose: a click-button IDE to build recipes without code; "zero Python/R knowledge" | page 0.2 first paragraph | D-0885, D-1105 |
| 19 | "Space identity: BLUEPRINT users produce and document pipelines" | page 0.2 | CONFIRM |
| 23-53 | Terminology: "branch" is a lineage bifurcation at a node; shared upstream computed once; fragment-per-component `!include`; example `Summary` and `Summary_quality`; Bifurcation Point Rule made interactive (ADR-082 Q3) | page 0.3 ("Branch means") and section 3; narrowed to "end of a tier" by D-1149; the picture of fan-out is the map (D-1145) | D-1145, D-1149 (replaces in part ADR-082 Q3 "at a node"); proposed mark 6 |
| 45-51 | "A branch is NOT" table: graph fan-out; whole-recipe duplication; a Tier 3 audit branch (superseded by D-0063) | page 0.3 (the three distinctions kept in the "Branch means" bullet; T3 authored) | D-0063 |
| 59-61 | Function: open or create a recipe | page 0.2 (draft sessions, new recipe, import); section 6.1, 6.3 | D-1144, D-1105 |
| 62 | Function: add nodes (T1 filter/select, T2 group/aggregate, joint, tidy, wrangle, plot) at the correct position | page 0.2; sections 2, 3 (actions at the place: `actions_at`) | D-1140, D-1105 |
| 63 | Function: configure nodes by auto-generated forms (dropdowns, column pickers, value inputs) | page 2 (generated forms), 2.2 | D-1140, D-1105 |
| 64 | Function: add groups (recipe sections) | page 2.2 (element table: group), 3 | D-1105 |
| 65 | Function: add info/metadata (description, author, version, tags) | page 2.2 (info element, `comment`, `contact`) | D-1105 |
| 66 | Function: visualise the DAG (TubeMap), trace lineage | page 3 (the map, `utils.lineage_layout`), 8.1 | D-1145; ADR-039 CONFIRM |
| 67 | Function: isolate lineage (hide unrelated nodes) | page 16 row 16: deferred, not designed | ADR-082 "v2", no decision |
| 68 | Function: branch at a node (upstream shared, child diverges as a new `!include` fragment) | page 3; at the end of a tier only | D-1145, D-1149 |
| 69 | Function: preview results at any node (live or push) | page 4; the study's preview is on request at a place | D-1137; the trigger is a design point of section 4 (PROVISIONAL) |
| 70 | Function: use actions from the loaded libraries, only valid choices for the node | page 0.3 (library-aware), 2 (`actions_at`) | D-1198, D-1140 |
| 71 | Function: auto-match helper (column mapping, pattern matching on ids, step order from the data) | page 16 row 17: not designed in BLUEPRINT; successors: the input-field proposal (2.5, D-1153), TEST_LAB's set check, the helper (7) | PROVISIONAL |
| 72 | Function: pattern-matching escalation (regex, hint, agentic hook) | page 16 row 17; ADR-082 section 6 puts the agentic escalation out of scope; `id_patterns` retires (D-1161, D-1175, D-1187, TEST_LAB.md 12.3) | superseded by D-1187 (the library retires) |
| 73 | Function: AI recipe assistant (plain-language goal, proposes structure, warns about anti-patterns) | page 7 (the Claude panel); the advice items: page 16 row 21 | D-1138, D-1143 |
| 74 | Function: validate, errors and warnings inline before saving | page 5 (checks after each change, "What HOME would say") | D-0009, D-0079 |
| 75 | Function: save and export the recipe, download | page 6.1, 6.2 (export only when the check passes, D-1142), 6.4 | D-1142, D-1144 |
| 79-84 | Non-goals: not the production run (HOME); not test data (TEST_LAB); not community examples (GALLERY); not a raw-YAML editor as primary (escape hatch allowed) | page 0.3 ("What BLUEPRINT is not") and 13 (the text tab and the edit flag) | CONFIRM; the text tab PROVISIONAL |
| 90 | No coding required; every parameter configurable by UI | page 0.2, 2 | D-1105 |
| 91 | Library-aware; no hard-coded action lists; forms take actions and components from the engine's registry (D-1198) | page 0.3, 2.3 | D-1198 (confirms D-0458) |
| 92 | Input fields proposed only when the table has none (D-1200 refines D-1153) | page 2.5, 0.2 | D-1153, D-1200 |
| 93 | The scaffold is in BLUEPRINT (D-1163); leading-zero columns suggested as text, editable (D-1188) | page 14.2 | D-1163, D-1188 |
| 94 | The output must pass the same validator as any hand-written YAML | page 5 (the checker is the only judge), 0.3 | D-1140 |
| 95 | TubeMap is the primary navigation surface (ADR-039) | page 3, 8.1 (tree and map both reach every place) | ADR-039 CONFIRM; D-1145 |
| 96 | Positive inclusion (ADR-071): the panel only with `blueprint_enabled` | page 13 | D-0007 |
| 97 | Pattern helper shared with TEST_LAB | not kept: the helper `id_patterns` retires (D-1187); `utils.value_variants` is the shared piece (data_matching.md) | superseded by D-1187 |
| 98 | Escalation ladder of pattern matching | page 16 row 17 | superseded by D-1187; ADR-082 section 6 out of scope |
| 99 | AI assistant implementation-aware (knows the actions, performance, what the app can render) | page 7.1 (instructions with the index of actions at the place) | D-1138, D-1141 |
| 100-105 | AI advises and enforces good practice: aggregate early; avoid unnecessary branches; warn before a duplicate wrangle step; flag a missing group key before a join; remind to add info | page 7.1 (Good practice part), 5 (checker advices); the rest page 16 row 21 | PROVISIONAL |
| 111-115 | Code modules: `blueprint_handlers.py`, `wrangle_studio.py` (reused for preview), `orchestrator.py` (reused for preview runs) | replaced: `app/blueprint` plus `app/shared/build.py` (1.2, 1.5); the old modules retire at S21 (9) | D-1136, D-1137 |
| 119-126 | Current State "Done": TubeMap + Lineage Rail + 3-column viewer (ADR-039/040/074); 8-widget forms (ADR-075); action picker, Field Gap Analysis; live preview on Apply; save + download; Visual Fork, 20-step undo, YAML escape hatch, AI agent (ADR-076 MVP-1) | page 18 (built differs: the old screen stands); the new design replaces each (sections 2, 3, 4, 6, 7); the 20-step undo becomes the whole-session undo of 1.4 (PROPOSAL); the forward hint was removed 2026-11-17 | history |
| 128-134 | Gaps: add-node primitive UI (BP-FORMS-UNIFY-1); component forms (BP-COMPONENT-SCHEMA-1/FORMS-1); groups, info, new recipe, validation (BP-GROUPS-1, META-1, NEW-1, VALIDATE-1); Joint Designer (BP-JOINT-1); enum preview, expression editor (BP-ENUM-PREVIEW-1, BP-EXPR-EDITOR-1); lineage isolation v2 | page 2 (add equals edit, every element has a form); 16 rows 16 and 20; the BP-* Phase 32 tasks are history (the build is slices S1 to S21) | history; PROVISIONAL for rows 16, 20 |
| 140-145 | Open questions resolved into ADR-082: preview on Apply; branch as fragment-per-component; escape hatch yes; free-text `comment:` per node with a good-practice tooltip; draft autosave yes; libraries same as HOME; AI advise-only/Socratic with a definition file | page 4, 3, 13, 2.2 (`comment`), 6.1 (each change written at once), 0.3 (same libraries), 7 | ADR-082 CONFIRM; D-1144 (autosave), D-1143 (AI) |
| 147 | Preview trigger: live or Run push; Eve: push, "configurable, default push" | page 4 | PROVISIONAL (the study previews on request at a place; no ledger line) |
| 148 | Branch storage: separate files; Eve: "will mostly be used to create different plots for the same data, or to keep data wide vs long" | page 3 (new element as a fragment file, one edit) | D-1145 |
| 149 | Pattern helper sharing: "if we can reuse we reuse" | page 16 row 17 (the helper retires; the shared piece is `value_variants`) | D-1187 |
| 150 | Escape hatch: yes; how do round-trip edits keep comments | page 1.3 (text store), 13 (edit flag) | D-0174, D-1139 |
| 151 | Undo/redo: session can be saved and autosaved, hook into HOME's | page 1.4, 6.1 | D-1144 (sessions as in HOME) |
| 152 | Libraries in BLUEPRINT: same as HOME, "aware of the same actions" | page 0.3 | ADR-082 section 6 CONFIRM |
| 153 | AI scope boundary: warnings only, never blocking; encourage discussion ("is there a better solution?") | page 5 (information never a block), 7.1 (the helper asks one question when unclear) | D-0009, D-0079 |
| 154 | AI agent decided: specialised recipe agent, role, sending, login, clean command-line context, one summary per action, concise instructions; off at either level never affects building | page 7, 7.1, 7.3, 13 | D-1138, D-1141, D-1143, D-1146, D-1150, D-1154, D-1204 |
