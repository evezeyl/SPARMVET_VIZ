# Scout: decided state, built state, defects and reuse for BLUEPRINT and TEST_LAB

Task: BLUEPRINT-TESTLAB-STUDY-1 (`.claude/tasks/tasks.md:250`). Scout, read only. No recommendation in this page.
Date of reading: 2026-12-10. Tree: `the repository root`, branch `dev`.
Not read, as ordered: `.claude/outdated/` (not used), any file named `tmp.md`.
Labels: **verified** = read at file:line in this pass; **reported** = taken from a study or record, not re-read here (date given); **reasoned** = my inference.
Path note: the scout brief names `tmpAI/panel/blueprint_testlab_study/`. The Eve exception of 2026-11-29 names `tmpAI/reports/`. This page follows the brief. The coordinator decides which path stays.

---

## 0. Reading order for the panel (short)

- Eve's current scope: BLUEPRINT and TEST_LAB are deferred. Only HOME and GALLERY are built now (D-0896, D-1098). The study comes after the deployment work (D-1104, D-1105).
- What Eve asked of BLUEPRINT is in D-1105 (ledger:1260). What she asked of the study is in D-1104 (ledger:1259).
- Two earlier studies of this same question already exist in the repo (section 5.2). They are dated 2026-11-20/21 and were not re-checked here.

---

## 1. What is DECIDED, CONFIRM, OPEN or SUPERSEDED

Tag counts for section 1: **DECIDED 49, CONFIRM 16, OPEN 15, SUPERSEDED 7** (total 87 rows). S8 (section 1.5) is a contradiction, counted in section 6, not in the 7.

Rule used: DECIDED = a ledger line with status DECIDED and taken by EVE (D-0159, `decision_compliance.md` section 5). CONFIRM = an ADR, spec or design text without its own ledger number, or an agent or provisional line. OPEN = asked, not decided. SUPERSEDED = replaced in whole or in part by a later line.

### 1.1 DECIDED (ledger lines, status EVE / DECIDED)

| # | Line | Date | Decision (short) | Where read |
|---|---|---|---|---|
| 1 | D-0009 | 11-08 | HOME checks every recipe; BLUEPRINT stays manual | ledger:38 (verified) |
| 2 | D-0029 | 11-12 | recipe format: `entity:`, descriptions, fail not warn; HOME rejects, BLUEPRINT reports; audit never writes a plot spec | ledger:58 |
| 3 | D-0031 | 11-12 | BLUEPRINT navigator rebuilt on the recipe graph in libs/utils; no shim | ledger:60 |
| 4 | D-0048 | 11-14 | order of work: HOME, Gallery, then BLUEPRINT and TEST_LAB last | ledger:77 |
| 5 | D-0059 | 11-15 | warnings clearly distinct from errors in checker, HOME and BLUEPRINT | ledger:88 |
| 6 | D-0063 | 11-15 | BLUEPRINT MAY author the plot entry's tier 3; tier 3 is the data step, not the plot recipe | ledger:92 |
| 7 | D-0065 | 11-15 | one join-key rule in libs/utils, used by build, BLUEPRINT preview and checker | ledger:94 |
| 8 | D-0068 | 11-15 | BLUEPRINT join preview catches only expected errors; a programming error is not shown as the user's error | ledger:97 |
| 9 | D-0075 | 11-15 | `get_field_contract` stops returning removed `output_fields`, with a test | ledger:104 |
| 10 | D-0079 | 11-15 | HOME refuses an error recipe; BLUEPRINT shows all warnings; exported report lists warnings | ledger:108 |
| 11 | D-0143 | 11-16 | BLUEPRINT edits recipes for creation; audit makes an `audit_recipe` copy of an `original_recipe` | ledger:172 |
| 12 | D-0174 | 11-16 | a BLUEPRINT save keeps the comments of the recipe file | ledger:203 |
| 13 | D-0271 | 11-18 | order: HOME and GALLERY first; BLUEPRINT and TEST_LAB only where the big recipe change forces it | ledger:303 |
| 14 | D-0306 | 11-18 | tier 3 is "data steps specific to one plot"; BLUEPRINT must build the WHOLE recipe; tier 1 AND tier 2 must be buildable | ledger:340 |
| 15 | D-0307 | 11-18 | BLUEPRINT must still build tier 1 and 2; proof is a RUN on branch `task/engine-keys`; branch not merged before the proof is in Eve's hands | ledger:341 |
| 16 | D-0308 | 11-18 | build as the recipe spec says (tier 1, 2, 3, plot); the tool advises, the user decides; user sees where each step sits | ledger:342 |
| 17 | D-0309 | 11-18 | design revisited before BLUEPRINT is built; global picture first (one page), then solutions, then build plan | ledger:343 |
| 18 | D-0348 | 11-20 | BLUEPRINT is taken after HOME | ledger:382 |
| 19 | D-0374 | 11-20 | BLUEPRINT part: inform the recipe maker of file columns the recipe does not declare. DECIDED, not built | ledger:408 |
| 20 | D-0376 | 11-20 | warning when values read from a file are cast to integer, for BLUEPRINT (note). DECIDED, not built; HOME part is in the same line | ledger:410 |
| 21 | D-0392 | 11-20 | production recipes get the dated name rule; demo recipes stay (working direction, not built) | ledger:426 |
| 22 | D-0393 | 11-20 | dated file for a final save; typo edit may replace; only specific users modify common recipes; a user place is needed (working direction). "Modified" for a session NOT decided | ledger:427 |
| 23 | D-0394 | 11-20 | overwrite control only in the user's own directory; ONE study of the places (architect, data scientist, user) | ledger:428 |
| 24 | D-0395 | 11-20 | BLUEPRINT-REVIEW-1: a review to plan the rebuild; builds and decides nothing | ledger:429 |
| 25 | D-0396 | 11-20 | TEST_LAB-REVIEW-1: same kind of review for TEST_LAB | ledger:430 |
| 26 | D-0493 | 11-22 | read-only verification of BLUEPRINT on seven points (engines, Polars and plotnine decorators, warnings as helpers, all data tiers, lineage for plots, Claude through API and CLI) | ledger:527 |
| 27 | D-0494 | 11-22 | coordinator may build and adapt BLUEPRINT to the new recipe spec. **Conflicts with D-0896, see section 6** | ledger:528 |
| 28 | D-0495 | 11-22 | BLUEPRINT is an IDE to build recipes; no silent overwrite of production recipes; comments kept | ledger:529 |
| 29 | D-0496 | 11-22 | form 3 (derived tables) NOT confirmed; wait for the lineage-picker panel. Form 3 itself is OPEN (section 1.3) | ledger:530 |
| 30 | D-0498 | 11-22 | HOME audit, "remove from all": option C, and a rule for recipe making (one column name, one meaning; declare the ID key) | ledger:532 |
| 31 | D-0500 | 11-22 | sample key = declared entity key plus a column a join equates with it (option B); BLUEPRINT must encourage key declaration | ledger:534 |
| 32 | D-0595 | 11-23 | no data cleaning at least in HOME; the principle does not exclude TEST_LAB | ledger:741 |
| 33 | D-0596 | 11-23 | cleaning tools live in the Test Lab or other user-side tools | ledger:742 |
| 34 | D-0637 | 11-25 | recipe needs one data table; metadata that is not joined is refused; "Test Lab is left alone" | ledger:783 |
| 35 | D-0773 | 11-29 | HOME refuses a metadata that no joined table uses; BLUEPRINT allows it while building | ledger:919 |
| 36 | D-0847 | 11-30 | BLUEPRINT must not disturb HOME's work: BLUEPRINT recipes separate from HOME's (to be dealt with when BLUEPRINT is built) | ledger:997 |
| 37 | D-0848 | 11-30 | BLUEPRINT stays visible and loads; not used to make recipes until properly designed (partly replaced, see S6) | ledger:998 |
| 38 | D-0857 | 11-30 | after the demo: study of BLUEPRINT engine specificity, blocking of adding elements, accordion of the right panel | ledger:1007 |
| 39 | D-0884 | 11-30 | demo: HOME and GALLERY work without BLUEPRINT or TEST_LAB; the demo deployment switches both off | ledger:1036 |
| 40 | D-0885 | 11-30 | direction only: BLUEPRINT rebuilt as a whole (own lineage map, edits of T1, T2, T3 and plots, own user place, UI reviewed). Details OPEN | ledger:1037 |
| 41 | D-0896 | 12-01 | the build now is HOME and GALLERY; BLUEPRINT and TEST_LAB stay deferred | ledger:1050 |
| 42 | D-0942 | 12-02 | only the developer deployment loads BLUEPRINT | ledger:1097 |
| 43 | D-1022 | 12-03 | example-data file `<template id>.data.yaml` next to the template (holds `recipe_id`, file path per table) | ledger:1177 |
| 44 | D-1025 | 12-03 | direction: BLUEPRINT edits templates, gets sessions; a validated recipe is exported to a production template. Details OPEN | ledger:1180 |
| 45 | D-1030 | 12-03 | BLUEPRINT's sessions and draft recipes deferred until BLUEPRINT is redesigned | ledger:1185 |
| 46 | D-1052 | 12-04 | no session: a template's data comes from its example-data file (the BLUEPRINT check uses this). Eve wrote "a (provisional)" | ledger:1207 |
| 47 | D-1098 | 12-07 | the release uses only HOME and GALLERY; BLUEPRINT and TEST_LAB not used | ledger:1253 |
| 48 | D-1104 | 12-07 | after the deployment work: study of how to refactor BLUEPRINT, then TEST_LAB, so both can be used and tested before the refactored version | ledger:1259 |
| 49 | D-1105 | 12-07 | what BLUEPRINT must let the user do (see section 1.4) | ledger:1260 |

### 1.2 CONFIRM (no ledger number, or agent or provisional)

| # | Item | Status as written | Where (verified) |
|---|---|---|---|
| C1 | ADR-039 (TubeMap, Blueprint Architect workflow) | "PROPOSED (April 19, 2026)" | architecture_decisions.md:524 |
| C2 | ADR-040 (bidirectional lineage, Blueprint fields) | "PARTIALLY IMPLEMENTED"; right column text stale (S4) | architecture_decisions.md:563, :565 |
| C3 | ADR-074 (lineage infrastructure as shared provision) | "DECIDED — implementation pending" | architecture_decisions.md:2611 |
| C4 | ADR-075 (BLUEPRINT IDE build mode) | "DECIDED — implementation pending (Phase 31+)" | architecture_decisions.md:2723 |
| C5 | ADR-076 (BLUEPRINT AI agent helper) | "MVP-1 IMPLEMENTED (2026-05-09)"; API and local backends not in it | architecture_decisions.md:2920 |
| C6 | ADR-082 (BLUEPRINT full feature set; umbrella) | "ACCEPTED — decided with Eve 2026-05-20"; no ledger number; partly superseded (S2, S3) | architecture_decisions.md:3812, :3810 |
| C7 | ADR-083 (canonical plot model, BLUEPRINT authoring seam) | "ACCEPTED" | architecture_decisions.md:3951 |
| C8 | ADR-084 (TEST_LAB toolbox architecture) | "ACCEPTED"; note says Test Lab to be adapted later (S5) | architecture_decisions.md:4013, :4011 |
| C9 | Recipe format 1 (ADR-100; `recipe_format_spec.md` section 2.1, DEC01 to DEC57) | "DECIDED by @evezeyl, decision by decision"; no ledger number for each DEC | architecture_decisions.md:5215; recipe_format_spec.md:91 |
| C10 | `.claude/design/spaces/BLUEPRINT.md` | "Status: Build (feature set locked by ADR-082)", "Last updated 2026-05-20". Conflicts with D-0896 | spaces/BLUEPRINT.md:4, :5 |
| C11 | `.claude/design/spaces/TEST_LAB.md` | "Status: Built (checked 2026-11-07)", 94 passing tests stated. Conflicts with D-0896 | spaces/TEST_LAB.md:4, :7 |
| C12 | `.claude/design/developer_workflow.md` | three stages (TEST_LAB prepares and scaffolds, BLUEPRINT builds, HOME runs); no in-app handoff (ADR-093) | developer_workflow.md:61, :75-91, :171-183 |
| C13 | `.claude/knowledge/blueprint_architect_ux_spec.md` | "Partially implemented" (layout, TubeMap, Joint Designer pane described in 5b) | knowledge/blueprint_architect_ux_spec.md:5, :206 |
| C14 | `.claude/rules/rules_test_lab.md` | "ACTIVE — enforced immediately (2026-05-21, ADR-084)"; section 4b bugs partly stale (section 3.2) | rules/rules_test_lab.md:4, :122-150 |
| C15 | `.claude/rules/rules_ui_dashboard.md` section 7 | "Blueprint Architect Invariants"; points to ADR-082 as authority for the T1/T2-vs-T3 boundary (stale, S2) | rules/rules_ui_dashboard.md:176-180 |
| C16 | Eve's rule that BLUEPRINT edits the original and never an audit recipe | stated in blueprint_revision/04 summary (reported, 2026-11-21); the ledger line for it was not found in this pass | blueprint_revision/04_what_blueprint_must_be.md:15 (reported) |

### 1.3 OPEN (asked or named, not decided)

| # | Open point | Source (verified) |
|---|---|---|
| O1 | BLUEPRINT recipe form 3 (derived tables, results, `from:`, names `derived_tables`, `results`, `result:`) and the HOME lineage-picker panel that Eve waits for | ledger:530 (D-0496: "NOT decided") |
| O2 | Gallery/BLUEPRINT questions Q-042 b, c, d (the "open recipe disappears" and "Check again" wording) | ledger:976 (D-0827); FOR_EVE/QUESTIONS.md:108 |
| O3 | HOME gate: "Check again" button, where HOME goes after a BLUEPRINT save, a lasting line for failed plots. Deferred to BLUEPRINT design | ledger:996 (D-0846) |
| O4 | D-0495 questions: whether slice 1 starts before HOME and Gallery answers; Save with errors refused or written with problems shown; a plot mapping to a missing column as refusal or advice; how "production ready" is known; how Save protects an existing file | ledger:529 (text "NOT decided") |
| O5 | the form of BLUEPRINT's encouragement to declare the entity key | ledger:534 (D-0500, "NOT decided") |
| O6 | where the recipe-making rule "one column name, one meaning; declare the ID key" is written and whether it becomes a checker advice | ledger:532 (D-0498) |
| O7 | where the plot-id clash check across recipes runs; which of two clashing recipes is refused; the words of the two messages | ledger:568 (D-0534 text, "NOT decided") |
| O8 | the BLUEPRINT build plan itself (to be proposed to Eve; no BLUEPRINT code before she sees it) | ledger:528 (D-0494, "NOT decided") |
| O9 | whether a recipe name carries the date and the id, and whether BLUEPRINT adds the date or the user types it | ledger:425 (D-0391 "to verify"); blueprint_revision/03:49 (reported) |
| O10 | the library question for keeping comments on save (ruamel.yaml, only with Eve's yes) | tasks.md:468 (BP-COMMENTS-1) |
| O11 | where BLUEPRINT lists and keeps its recipes (app folder only today; deployment location?) | FOR_EVE/QUESTIONS.md:108 (Q-026); tasks.md:829 (BLUEPRINT-RECIPE-LOCATION, "waits for Eve") |
| O12 | the default join key of the Test Lab scaffold when the field is left empty (`sample_id` today) | FOR_EVE/QUESTIONS.md:108 (Q-028, recommendation b); tasks.md:830; test_lab_handlers.py:423-425 |
| O13 | the BLUEPRINT warning words and place for "a decimal cast to integer" (D-0376) and for "undeclared file columns" (D-0374) | ledger:408, :410; tasks.md:1302, :1307 |
| O14 | what TEST_LAB must be (its purpose, the five journeys, whether it shows only in developer and qa setups) | lab_revision/04_what_test_lab_must_be.md:5-16 (reported, 2026-11-21) |
| O15 | design of the Claude AI agent in BLUEPRINT: no ledger decision found; the API backend and any write tool are not decided | ledger grep for Claude, AI agent, assistant: only D-0226 and D-1111 match (verified); blueprint_revision/07:7 (reported) |

### 1.4 What Eve asked BLUEPRINT to do (D-1105, verified at ledger:1260)

Add and choose places (tables and plots); preview tables and plots; add actions with their parameters; undo a mistake; add every element the recipe specification asks for (info, input schemas and the rest of the format); every category of component of a recipe can be added. Suggested layout (the study proposes it): foldable elements in the side panels, centre kept for large tables, plots and the Claude panel. Import and export of a recipe and of a session. Claude works through both the API and the CLI, in a central foldable panel (the side panel was too small). Eve also states that the current BLUEPRINT is not adapted to the current recipe spec.

### 1.5 SUPERSEDED (whole or in part)

| # | Line | Replaced by | Where (verified) |
|---|---|---|---|
| S1 | D-0305 (button "Add plot wrangling" and the plot recipe builder need) | in part by D-0306 | ledger:339 |
| S2 | ADR-082 §4 and Q2: "BLUEPRINT never authors T3" | D-0063 (ADR-100 note, 2026-11-15); the ADR-082 table cell itself says "superseded 2026-11-15" | architecture_decisions.md:3840, :4555 |
| S3 | ADR-082 note "Q2 OPEN, awaiting Eve" | D-0063 | architecture_decisions.md:3810 |
| S4 | ADR-040 right column "shows output_fields and final_contract" | ADR-100 point 5 (DEC23) | architecture_decisions.md:563; :5227 |
| S5 | ADR-084 bootstrapper output "format 0" | ADR-100; "Test Lab is to be adapted later" | architecture_decisions.md:4011 |
| S6 | D-0848 "BLUEPRINT edits the template" | in part by D-1025; the rest of D-0848 stands | ledger:1314 |
| S7 | D-0637 "NOT decided" part | D-0773 | ledger:1298 |
| S8 | D-0534 "BLUEPRINT silent error must be fixed; plot id unique across recipes" | the ledger's own superseded list says "replaced by D-0771". **D-0771 says the opposite on plot ids** (section 6, contradiction 1). Not counted in the 7 | ledger:1297 (verified); ledger:917 (verified) |

---

## 2. What is BUILT, and how it matches recipe format 1

Format 1 facts used (verified): tiers are their own keys `tier1`, `tier2`, `tier3` (recipe_format_spec.md:296, :306); action names prefixed `polars_`, `modif_`, `step_` (ADR-100 point 6, architecture_decisions.md:5228); no `final_contract`, no `output_fields`, no `wrangling` container (recipe_format_spec.md:326-330, :396); `ui_label` on tables, joins, groups, plots (recipe_format_spec.md:367-412); no `spec:` on a plot entry (recipe_format_spec.md:330, :177); the table file is named by `<id>.data.yaml`, the recipe names no data path (recipe_format_spec.md:388; D-0967, D-1022); `spec_version: 1` required (recipe_format_spec.md:264-270).

Legend: **Built** = code exists (not re-run in this pass). **Built, out of date** = code exists but does something other than the format or a decision says. **Not built** = not in code.

| # | Feature | Where (file:line) | State | Out of date with format 1 / decisions (what, where) | Tests that exist (names only) |
|---|---|---|---|---|---|
| 1 | Recipe list and opening a recipe | `app/handlers/blueprint_handlers.py:975` (list from a fixed folder `config/data_analysis_recipes/pipelines`, reported); load path `:418-447` (`load_config_or_problems`, no recipe check) | **Built, out of date** | reads the fixed folder, not the deployment's (tasks.md:931; blueprint_revision/03 §1.4, reported); opens a recipe without the recipe check (tasks.md:1248) | `app/tests/test_blueprint_failed_load.py`, `test_blueprint_known_defects.py`, `test_shiny_blueprint_known_defects.py`, `test_blueprint_handlers_names.py` |
| 2 | New recipe draft | `libs/blueprint_arch/src/blueprint_arch/new_recipe.py`; `app/handlers/blueprint_handlers.py:2713-2721` (writes `ui_label`, format 1 draft) | **Built, format 1** | slug regex refuses hyphens (`_SLUG_RE_NEW` at `:2636`, reported); no dated-name rule (D-0390 to D-0392 not built) | `libs/blueprint_arch/tests/test_new_recipe.py` |
| 3 | Navigator, graph, node CRUD | `libs/blueprint_arch/src/blueprint_arch/data_analysis_recipe_navigator.py` (format 1 comments at `:593`, `:615`, `:933`: "no `output_fields`") | **Built, format 1** | the TubeMap click loads the wrong table's steps (tasks.md:896, open defect) | `libs/blueprint_arch/tests/test_navigator_new_shape.py`, `test_navigator_on_graph.py`; `app/tests/test_shipped_navigator_on_graph.py`, `test_blueprint_node_selection.py` |
| 4 | Action picker and forms from `ui_schema` | `libs/blueprint_arch/src/blueprint_arch/schema_registry.py`; `app/modules/wrangle_studio.py` (`WrangleStudio` class `:117`, `_render_action_form` `:2015`, `apply_logic` `:2325`); join selector uses `polars_join` (`blueprint_handlers.py:360`) | **Built, format 1 in actions; out of date in two places** | (a) the agent prompt still tells the model to use `mutate` (`libs/blueprint_arch/src/blueprint_arch/agent_context.py:209-212`, verified); (b) 193 plot components are registered without the prefix; the rename is not built (rules_viz_factory section 1a, reported in blueprint_revision/03 §1.7) | `libs/blueprint_arch/tests/test_schema_registry.py`, `test_widget_text.py`; `app/tests/test_blueprint_widget_forms.py`, `test_writers_emit_format_one.py` |
| 5 | Plot-defaults form | cited at `blueprint_handlers.py:1877-1901` in tasks.md:564 and :790. **Stale cite**: those lines now hold the chat tool loop (verified). The form was not re-located | **Built, defect** (tasks.md:564: drops `random_state` and `layers`, writes `theme_light`; fix waits for Eve's yes) | the form's keys (not re-verified) | `app/tests/test_blueprint_plot_defaults_form.py` |
| 6 | Group and plot create, delete, assign | `libs/blueprint_arch/src/blueprint_arch/group_plot_manager.py` | **Library built**; UI state not verified (BLUEPRINT.md:129 lists BP-GROUPS-1 as a gap) | not checked against format 1 in this pass | `libs/blueprint_arch/tests/test_group_plot_manager.py` |
| 7 | Joint Designer (joins) | `libs/blueprint_arch/src/blueprint_arch/join_designer.py:27` (`JOIN_HOW_OPTIONS` includes `outer`) | **Library built**; the pane: not verified (BLUEPRINT.md:130 lists BP-JOINT-1 as a gap; ux spec section 5b describes tab 4) | `outer` is not an action of the join (tasks.md:1336, open) | `libs/blueprint_arch/tests/test_join_designer.py`; `app/tests/test_blueprint_joint_step_name.py` |
| 8 | Tier 3 of a plot entry | `libs/blueprint_arch/src/blueprint_arch/t3_translator.py` (library) | **Not built in the UI** (blueprint_revision/04 §5, reported: "cannot write tier 3"); the engine reads tier 3 (blueprint_revision/04 summary item 6, reported) | D-0063 allows it; BLUEPRINT.md:51 still says "BLUEPRINT never authors T3" (stale) | `libs/blueprint_arch/tests/test_t3_translator.py` |
| 9 | Save (component file and master file) | `app/handlers/blueprint_handlers.py` (component write `open(comp_path,"w")` near `:1188`; info save near `:2630`, reported in blueprint_revision/03 §1.5) | **Built, out of date** | overwrites in place; drops comments (tasks.md:697; D-0174 and D-0495 say keep them); no dated copy (D-0390 to D-0394); after a save the changed recipe is checked against HOME's gate (`tell_save_outcome`, reported) | `app/tests/test_blueprint_save_roundtrip.py`, `test_removed_applied_step_is_saved.py` |
| 10 | Validate | `app/handlers/blueprint_handlers.py` (imports `validate_data_analysis_recipe`, `validate_data_analysis_recipe_data`, `checker_advices`; comment block at `:24-27`, verified); calls at `:2835-2863` (verified) | **Built, out of date** | runs HOME's profile `run`; the format says BLUEPRINT uses `build` (blueprint_revision/04 item 7, reported); a fresh "new recipe" passes `build` and fails `run` | no test name for Validate found beyond those in row 1 |
| 11 | Preview on Apply (data glimpse and plot) | `app/modules/wrangle_studio.py:2325` (`apply_logic`); preview in `blueprint_handlers.py` | **Built, partly** | the plot-preview output is not mounted in the page (tasks.md:895, open) | `app/tests/test_blueprint_plot_preview_engine.py`, `test_blueprint_computes_only_when_open.py` |
| 12 | Undo, 20 steps | BLUEPRINT.md:124 says built | **Built, unreachable (reported)**: "undo (no caller)" (blueprint_revision/04 summary item 4, 2026-11-21) | not re-verified | none found by name |
| 13 | YAML escape hatch (Tab 3) | ux spec section 5 (`blueprint_architect_ux_spec.md:200`) | **Not verified** | not checked | none found by name |
| 14 | Claude AI agent (chat) | `libs/blueprint_arch/src/blueprint_arch/agent_adapter.py`, `agent_tools.py` (`:7`, `:235`: "format 1 has no output_fields"), `agent_context.py`; chat loop `blueprint_handlers.py:1877-1901` | **MVP-1 built (ADR-076); chat broken (reported)**: panel calls the adapter with an argument it does not accept, and the recipe context does not read `!include` (blueprint_revision/07, run in that review, not re-run here). API backend, local backend, write tool, Apply gate: **not built** | prompt lists tools that do not exist (blueprint_revision/07:13, reported); `mutate` (row 4) | `libs/blueprint_arch/tests/test_agent_tools.py`, `test_agent_adapter_without_fcntl.py`; `app/tests/test_blueprint_agent_instructions_shape.py` |
| 15 | Visual Fork, branches | BLUEPRINT.md:124 says built (BP-VISUAL-FORK-1); `branchable_roles` at `blueprint_handlers.py:1552` (verified) | **Not verified** | the branch concept was redefined by ADR-082 Q3; D-0263 and D-0267 are named in D-1047 (ledger:1202) | `libs/blueprint_arch/tests/test_branch_plan.py` |
| 16 | Test Lab: reformatter, extractor, anonymiser, AquaSynthesizer | `libs/test_lab/src/test_lab/reformatter.py`, `extractor.py`, `anonymiser.py`, `aqua_synthesizer.py`; UI in `app/handlers/test_lab_handlers.py` (37 handler defs, verified count; TEST_LAB.md:7 says 990 lines) | **Built**; no browser test of any tool (lab_revision/03 item 40, reported 2026-11-21) | anonymiser de-anonymise step uses the old action name `join` (`anonymiser.py:228-246`, reported) | `libs/test_lab/tests/test_reformatter.py`, `test_extractor.py`, `test_synthesizer.py`, `test_anonymiser.py` |
| 17 | Test Lab: scaffold (bootstrapper and scaffolder) | `libs/test_lab/src/test_lab/bootstrapper.py` (`spec_version: 1` `:198`; `ui_label` `:128`, `:202`; tier as include `:138`; `joins: {}` stub `:217`; example-data file `:223`, verified); `scaffolder.py` (`spec_version` `:207`, `ui_label` `:137`, `:211`; `.data.yaml` `:149`, verified) | **Built, format 1 (keys match)** | the silent `sample_id` key (`test_lab_handlers.py:423-425`, verified; tasks.md:830); the list of 2026-11-21 defects in section 3.2 was NOT re-checked against the current code | `libs/test_lab/tests/test_bootstrapper.py` (20 test defs), `test_scaffolder.py`; `app/tests/test_writers_emit_format_one.py` |
| 18 | Test Lab: ID reconciliation (library and UI) | `libs/id_reconciliation/src/id_reconciliation/` (`core.py`, `matcher.py`, `recipe_steps.py`, `id_transformation.py`, `pattern_detector.py`, `data_structures.py`); UI `test_lab_handlers.py:58-320` (verified defs) | **Built**; 3 cleaning defects marked xfail (lab_revision/03 items 11-13, reported 2026-11-21); `pattern_detector.py` is a shim (tasks.md:446, open) | the library lives at `libs/id_reconciliation`, which the Dockerfile did not install (issue #90, closed 2026-12-10, D-1089; tasks.md:238) | `libs/id_reconciliation/tests/test_core.py`, `test_matcher.py`, `test_pattern_detector.py`, `test_transformation.py`, `test_recipe_steps.py`, `test_suggested_steps.py`, `test_mutate_formula.py`, `id_reconciliation_integrity_suite.py`; `app/tests/test_id_cleaning_steps_reach_a_recipe.py` |

Notes for section 2:
- The recipe-writing test `app/tests/test_writers_emit_format_one.py` is the strongest format-1 evidence found (name only; not read).
- Row 8 (tier 3): the engine reads tier 3 (reported); the checker no longer refuses it (reported in blueprint_revision/04 summary item 6).

---

## 3. Known defects and limits

### 3.1 BLUEPRINT (tasks.md and current_limits.md, verified at the line)

| # | Item | Where | State |
|---|---|---|---|
| B1 | Failed load: the previous recipe stays visible, console line only | tasks.md:232 (BP-STALE-VIEW-1) | open |
| B2 | Plot preview output not mounted; no plot visible in BLUEPRINT | tasks.md:895 | open |
| B3 | Tapping a source table node loads another table's steps | tasks.md:896 | open |
| B4 | Duplicate plot id: wrong plot shown until Validate (decided fix, D-0534) | tasks.md:1248 | open |
| B5 | A table id reused as a join id gives a silent split; `RecipeStructure.left_out` shown nowhere | tasks.md:1258 | open |
| B6 | BLUEPRINT preview reads HOME's table while HOME has another recipe | tasks.md:1262 | open |
| B7 | Plot id uniqueness across recipes is not checked at start (only the Gallery manager calls `check_recipe_set`) | current_limits.md:41 (verified: "Not decided") | contradicts D-0534 (section 6) |
| B8 | Plot defaults form drops `random_state` and `layers`, writes `theme_light` | tasks.md:564, :790 | open, waits for Eve's yes |
| B9 | "Add plot wrangling" button and "Forward clear" hint removed on branch `task/engine-keys` only | tasks.md:901 | PROVISIONAL, branch-only |
| B10 | Tier-2 step saved into a tier-1 file: refused with a message; message to be improved | tasks.md:908 (provisional, D-0308) | open |
| B11 | `outer` join offered in the Joint Designer, not an action | tasks.md:1336; join_designer.py:27 | open |
| B12 | Undeclared file columns not reported | tasks.md:1302 (D-0374) | not started |
| B13 | Cast-to-integer warning not built | tasks.md:1307 (D-0376) | not started |
| B14 | Keep comments on save (library question open) | tasks.md:468 (BP-COMMENTS-1) | not started |
| B15 | Save overwrites in place; no dated copy; no overwrite control | tasks.md:697 (BLUEPRINT-SAVE-COMMENTS-1); blueprint_revision/03 §1.5 (reported) | open |
| B16 | Recipe folder fixed, not the deployment's | tasks.md:931, :829 | open, waits for Eve |
| B17 | Prefix-less plot component names; rename not built | rules_viz_factory section 1a (reported via blueprint_revision/03 §1.7) | rename waits for impact list |
| B18 | Plot-defaults fix and theme fields | tasks.md:790-791 | open |
| B19 | "Lineage isolation" (hide unrelated nodes) deferred to v2 | BLUEPRINT.md:132 | deferred |
| B20 | Agent off turns off most of BLUEPRINT (Joint Designer, groups, "+ New", Validate, plot defaults) | blueprint_revision/07 summary item 8 (reported) | not re-verified |
| B21 | Chat cannot work (adapter argument, no session, prompt built with the instructions file) | blueprint_revision/07 summary item 5 (reported) | not re-verified |
| B22 | Security: Claude Code CLI tools not restricted (read, write, run) | blueprint_revision/07 summary item 9 (reported) | not re-verified |
| B23 | Four built parts are unreachable (Save hidden, plot preview never mounted, undo no caller, agent controls) | blueprint_revision/04 summary item 4 (reported) | not re-verified |
| B24 | Stale citations in tasks.md: `blueprint_handlers.py:1877-1901` (now chat loop), `:418-446` (now `:416-447`), `:975`; `ingestion_handlers.py:38-54` (ledger:424 says `:44-51`) | tasks.md:564, :1248, :790, :1207; ledger:424 | records to correct |
| B25 | Open GitHub issues about BLUEPRINT or TEST_LAB | none named as open in the current design files. Issue numbers named for BLUEPRINT or Test Lab (historical): #33, #42 (`ui_implementation_contract.md:466`, `:486`; `tasks/uml_findings.md:10`), #53 (`logs/handoffs/archive/handoff_archive_2026-11-25.md:716`), #55 (same archive, `:730`). `gh` was not available to this scout: state not verified | not verified |

Also in current_limits.md (verified): `:35` a metadata-only recipe is refused, BLUEPRINT may hold it while building; `:116` the BLUEPRINT drafts of a user directory before 2026-11-28 (`_blueprint_drafts/`) are not read; `:119` the Gallery has no handoff into HOME or BLUEPRINT (by design, ADR-093).

### 3.2 TEST_LAB (lab_revision/03_parked_items_and_known_gaps.md, section 2 table, 41 items, dated 2026-11-21, reported, NOT re-checked)

Grouped by tool. Item numbers are the study's own.
- Scaffolding (items 1 to 10): tables named after upload numbers (`'0'`, `'1'`); a temporary upload path written as the source (refused by the checker, PA01); a numeric-looking id becomes `Int64` (refused; D-0225 says the sample id is never a number, ledger:254); the engine refuses every scaffold (no analysis group); silent `sample_id` key (`test_lab_handlers.py:423-425` still present, verified); the entity key guessed from a column name (D-0082 says keys are declared, ledger:111); an inner join written (the study cites ADR-084 point 6); recipe id not checked; every file read as tab.
- ID reconciliation (items 11 to 18): the cleaning step breaks ids that matched exactly (xfail); hyphen-to-underscore gives a step that does nothing (xfail); the prefix step empties an id (xfail); fuzzy matches not written as steps; "a reason is required" not enforced; delimiter by file ending; fallbacks `ref_id`/`target_id` and threshold 0.7; `id_patterns` `@deps` names `join_designer.py` wrongly.
- Synthetic data (items 19 to 24): text columns with more than 15 values become `value_A/B/C`, no dates; a comma file read as tab gives one column; no seed in the download; the duplicate slider silently does nothing; error rates read inside `except Exception: pass`; only the first 100 rows read.
- Anonymisation (items 25 to 30): a missing id crashes (`KeyError None`); one file on screen only; unsalted 8-character hash, collisions not reported; key column renamed `anon_<column>` without a word; mapping in the same ZIP with no warning; de-anonymise step uses `join`.
- Reformatting and extractor (items 31 to 34): unticking every sheet gives all sheets; delimiter not guessed; two sheet names may map to one file name; the extractor has no screen and skips a missing key silently.
- Whole space (items 35 to 42): 21 `except Exception` blocks; results not reset when a panel closes; no log of what a tool produced; `test_lab` imports `utils` without declaring it (also tasks.md:285); no browser test; two audit greps fail; TESTLAB-REVIEW-1 appears twice in tasks.md with two states (the study cites `tasks.md:347, 677`).

TEST_LAB open tasks in tasks.md: TESTLAB-EMPTY-KEY-DEFAULT (:830, waits for Eve); TESTLAB-REFORMAT-CONVERSION (:831, low priority, plan only); TESTLAB-ID-SCRIPT-UPDATE (:1150, waits for D-0946 confirmation); TESTLAB-PYPROJECT-UTILS (:285, user action).

---

## 4. HOME pieces BLUEPRINT could reuse (file paths, verified names)

| Piece | File | Function or class (line) | Facts |
|---|---|---|---|
| Lineage view (data and layout) | `app/modules/lineage_view.py` | `view_data` (:330), `node_detail` (:291), `built_from_sentence` (:277), `layout` (:175), `column_headings` (:222), `made_of_lines` (:98) | built for HOME; no BLUEPRINT import found by this pass (not checked) |
| Lineage diagrams (report) | `app/modules/lineage_diagrams.py` | module (not read in detail) | for the PDF and Word report (D-1106, D-1116) |
| Recipe graph | `libs/utils/src/utils/recipe_graph.py` | `RecipeGraph` (:165), `build_graph` (:643), `places_of` (:532) | D-0031 says the BLUEPRINT navigator is rebuilt on it (ledger:60); navigator tests named "on_graph" |
| Place model | `app/modules/audit_places.py`, `app/modules/audit_place_view.py`; `places_of` above | module level (not read in detail) | the place is a node of the graph; D-0675 is the decision (ledger:821) |
| Step bar | `app/modules/step_bar.py` | `try_state` (:56) | pure function of kind, rows, place, columns, selection |
| Try | `app/modules/audit_try.py` | `trial_places` (:56), `trial_has_state` (:331) | trial folders are per session (current_limits.md:95 cites `audit_trial.py:8-12`, reported) |
| Recipe checker | `libs/utils/src/utils/recipe_check.py` | `check_recipe` (:1439), `PROFILES` (:61: run, build, gallery, audit), `check_recipe_set` (:1404), `plot_keys` (:97) | one checker for HOME, BLUEPRINT, importer, Gallery, scripts (ADR-100 point 3) |
| HOME recipe gate and loader | `app/modules/data_analysis_recipe_validator.py` | `load_uploaded_recipe` (:246), `checker_advices` (:386), `validate_data_analysis_recipe` (:413, `home_gate` flag), `data_paths_of` (:519) | BLUEPRINT Validate calls these (verified `blueprint_handlers.py:24-27`, `:2863`) |
| Data check | `app/modules/data_analysis_recipe_validator.py` | `validate_data_analysis_recipe_data` (:556), `data_status_of` (:765), `data_status_text` (:778) | checks declared fields against the file; BLUEPRINT imports it (verified `blueprint_handlers.py:93`) |
| Opening build | `app/modules/opening_build.py` | `build_plan` (:90), `opening_signature` (:105) | plan of what is built when a recipe opens |
| Recipe tiers and paths | `libs/utils/src/utils/recipe_tiers.py` (`author_steps`, used by BLUEPRINT at `blueprint_handlers.py:630`), `recipe_paths.py`, `recipe_loader.py`, `recipe_factory.py` | modules (not read in detail) | `author_steps` is called by BLUEPRINT (verified call) |
| Join key rule | `libs/utils` (one rule, D-0065) | not located by name in this pass | ledger:94 |

---

## 5. Reusable material in the renewal WORKBENCH and in the repo

### 5.1 WORKBENCH (`~/Documents/Insync/gdrive/OBSWORK/20_GITS/VIZAPP_RENEWAL/WORKBENCH`)

Read: `PLAN.md` (start), `WEAKNESSES_AND_FIXES.md` (start). Searched the rest by name and grep. The WORKBENCH holds no BLUEPRINT design: grep for BLUEPRINT, TEST_LAB, recipe maker, scaffold, bootstrap gives options and sizes only (verified). This matches Eve's note "no good BLUEPRINT plan there yet" (tasks.md:250).

| File (WORKBENCH) | What it holds | Relevance to the study |
|---|---|---|
| `PLAN.md:7` | decided (`DECISIONS/ADR-0001-rewrite-with-reuse.md`): rewrite as new, copying what can be reused | the reuse rule of the renewal; status "preparation" (`PLAN.md:5`) |
| `PLAN.md:147` | option O1 v1 scope includes "(c) plus recipe editing (BLUEPRINT)" | option, not decided |
| `PLAN.md:273` | 4.4: "BLUEPRINT layers L0 to L4 (study V section 14)" | option |
| `STUDIES/B_engine/EVALUATION_PLAN_DATA_DRIVEN_CORE.md:189-199` | BLUEPRINT in layers L0 to L5 with difficulty (L0 completion and check in VS Code schema; L2 scaffold from data, "old TEST_LAB bootstrapper, easy"; L5 form editor, hard) | paper test, nothing run (reasoned by that study) |
| `STUDIES/B_engine/EVALUATION_PLAN_DATA_DRIVEN_CORE.md:142-146` | BLUEPRINT forms need a catalogue; "HOME audit needs much less" | option |
| `STUDIES/B_engine/SOLUTION_SEARCH_2026-12-04/APP_SHELL_AND_UI.md:11, :25-26, :55` | move BLUEPRINT to VS Code plus CLI (5,000 to 8,000 lines saved, loses live preview and chat); TEST_LAB as scripts (1,100 lines) | option; a study by the renewal |
| `STUDIES/B_engine/SOLUTION_SEARCH_2026-12-04/SYNTHESIS.md:25, :47, :49, :65` | same options, with cost guesses | guesses, as that study labels them |
| `STUDIES/B_engine/SOLUTION_SEARCH_2026-12-04/CODE_MAP.md:19, :52, :55, :77` | BLUEPRINT about 9,100 handler and library lines (row 17); TEST_LAB about 2,670 (row 20); five files hold 12,000 lines | counts by `wc -l`, per that study |
| `STUDIES/P_process/CODE_SIZE_BUDGET.md:30, :37` | BLUEPRINT, Gallery, TEST_LAB leaving the app saves 6,600 to 9,600 lines | estimate |
| `STUDIES/B_engine/TABLE_DRIVEN_ADAPTERS_2026-12-03.md:20, :62` | BLUEPRINT forms already come from a `ui_schema` per action | fact (reported) |
| `STUDIES/B_engine/RECIPE_FILE_SYNTAX_2026-12-03.md:13, :21` | "The curator uses BLUEPRINT"; machines also write recipes (session copy, audit recipe, scaffolding) | relevant to who writes recipes |
| `STUDIES/B_engine/TWO_CRITIQUES_2026-12-03.md:20` | who writes recipes: end users pick a template; the curve falls on the template curator (BLUEPRINT and 34 Gallery examples help) | to confirm in the renewal's R |
| `AFTER_DEMO_PROFESSIONALISATION.md:72` | "**Decided: a new feature is development (release and tests); a new recipe is configuration.**" | marked Decided in the renewal workbench; **not** in the SPARMVET ledger (CONFIRM) |
| `AFTER_DEMO_PROFESSIONALISATION.md:271` | optional packages: test_lab, blueprint_arch, id_reconciliation, viz_gallery | structure |
| `WEAKNESSES_AND_FIXES.md:18` (A2) | surface too wide: 68 actions, about 191 plot components; shipped recipes use 9 and 34 | verified (read) |
| `STUDIES/P_process/REVIEW_OF_THE_PREPARATION_PLAN_2026-12-04.md:42` (H7) | keep the BLUEPRINT AI agent code out of user images | a review point |
| `STUDIES/D_deployment/CONTAINERS_2026-12-03.md:23` | installs a removed folder and misses blueprint_arch, id_reconciliation, test_lab | SPARMVET Dockerfile issue (#90, closed) |

### 5.2 Prior studies inside SPARMVET_VIZ (not in the WORKBENCH; reported, not re-checked)

These were written by agents on 2026-11-20 and 2026-11-21 under D-0395 and D-0396. They are the most direct prior work for this study. Each has a summary of ten lines at its top. Some lines are stale (section 6).

- `.claude/design/blueprint_revision/` (ORDER.md, GUIDE.md, 01 to 07, 06_proposal_*.md, SUBTASKS.md, prior_work/ with GAP_REPORT parts 1 to 4, GLOBAL_PICTURE, recipe_places studies, step4_REVIEW).
  - `04_what_blueprint_must_be.md` (summary lines 5-16): what BLUEPRINT must be; four built parts unreachable; save writes format 1 but drops comments, overwrites, cannot write tier 3; Validate profile mismatch.
  - `03_parked_items_and_known_gaps.md` §1.1 to §1.8: column pickers that follow the lineage; cast-to-integer warning; undeclared columns; fixed recipe folder; save overwrites in place; hyphen in the name rule; old plot component names.
  - `07_ai_agent_planned_vs_existing.md` (summary lines 5-16): what the agent was planned to be, what is built (MVP-1, CLI backend, three read-only tools), what is not, and that the chat cannot work today (run, not re-run).
- `.claude/design/lab_revision/` (ORDER.md, GUIDE.md, 01_sources.md to 06_proposal_*.md, SUBTASKS.md).
  - `03_parked_items_and_known_gaps.md` §2 (41-item table of defects with file:line, state "R", "run" or "D").
  - `04_what_test_lab_must_be.md` (summary lines 5-16): her description (`ORDER.md`), five journeys, file hand-offs, the recipe the scaffold writes cannot be opened in BLUEPRINT (one `.yaml` upload) or HOME, reproducibility of synthetic data.
  - `02_planned_vs_existing.md` §K (contradictions between sources, listed not resolved): pointer only, not read.
- `.claude/design/exploration/2026-11-18_test_lab_review.md` (named in tasks.md:847; exists; not read).
- `.claude/design/studies/scratch_records_2026-11/engine_keys/BLUEPRINT_T1_T2_PROOF.md` and `blueprint_plot_open_report.md` (exist; not read; tasks.md:932 names the proof).
- `.claude/design/outdated/blueprint_full_feature_set_research.md` (outdated; not read; ADR-082 says RESOLVED).

---

## 6. Contradictions between records (rule H: stop and report)

1. **Plot ids across recipes (D-0534 vs D-0771 and the ledger's superseded list).**
   - D-0534 (ledger:568, 2026-11-23, EVE, DECIDED): "the uniqueness of a plot id across the recipes of a deployment is enforced" (Eve's words: "Enforce it, or drop the rule text = enforce").
   - The ledger's superseded list (ledger:1297) says "D-0534: replaced by D-0771".
   - D-0771 (ledger:917, 2026-11-29, EVE): "Plot ids stay as the author wrote them, and two recipes may use the same ones."
   - current_limits.md:41: the cross-recipe plot-id check "is not run by the app at start ... Not decided."
   - tasks.md:1248 keeps the BLUEPRINT part open.
   - Result: one decided line says enforce, the later decided line says allow, and the superseded list names the later one as the replacement. No line says in words that it replaces D-0534.
2. **BLUEPRINT work now (D-0494) vs BLUEPRINT deferred (D-0896, D-0848, D-1030).**
   - D-0494 (ledger:528, 2026-11-22, EVE, DECIDED): the coordinator may build and adapt BLUEPRINT while HOME and Gallery wait; "not decided: the build plan itself".
   - D-0896 (ledger:1050, 2026-12-01): "BLUEPRINT and TEST_LAB stay deferred".
   - D-1098 (ledger:1253): the release uses only HOME and GALLERY.
   - The superseded list (ledger:1288-1324) does not name D-0494 (read in full). No line says D-0494 is replaced.
3. **Status of BLUEPRINT and TEST_LAB in the design files vs the decisions.**
   - `spaces/BLUEPRINT.md:4` "Status: Build" (last updated 2026-05-20) vs D-0896 "deferred".
   - `spaces/TEST_LAB.md:4` "Built (checked 2026-11-07)" vs D-0896 "stay deferred". Built code and deferred development can both be true; the file does not say so.
4. **"BLUEPRINT never authors tier 3."**
   - ADR-082 §4 and Q2 (architecture_decisions.md:3840), BLUEPRINT.md:51, and rules_ui_dashboard.md:176-180 still say it.
   - D-0063 (ledger:92) says BLUEPRINT MAY author the plot entry's tier 3. The ADR-082 cell says "superseded 2026-11-15". The superseded list does not name D-0063.
5. **HOME and BLUEPRINT recipe separation (D-0847) vs what the save does.**
   - D-0847 (ledger:997): recipes edited in BLUEPRINT must be separate from the recipes HOME uses; "to be dealt with when BLUEPRINT is built".
   - blueprint_revision/03 §1.5 (reported, read 2026-11-21): Save rewrites the component and master files in place (blueprint_handlers.py near `:1188` and `:2630`). This is a gap, not yet a contradiction, because D-0847 says "when built". Listed for the panel.
6. **Test Lab "built" and "to be adapted later".**
   - TEST_LAB.md:4 says built; ADR-084:4011 says "Test Lab is to be adapted later (Eve 2026-11-14: Blueprint and Test Lab last)". D-0048 (ledger:77) gives the order. Both can stand; the records should say which.
7. **Citations that no longer match the code.** tasks.md:564, :790 (`blueprint_handlers.py:1877-1901`), tasks.md:1248 (`:418-446`), test_lab_handlers.py cited at `:422,424` (now `:423,425`), and D-0390's `ingestion_handlers.py:44-51` vs tasks.md:1207 `:38-54`. Not a decision conflict; a records fix.

---

## 7. Not found, not verified

- Not found: any ledger line that names the BLUEPRINT AI agent, the API backend or its design. (Verified by grep.)
- Not found: any ledger line that names ADR-039, 040, 074, 075, 076, 082 or 084 by number. (Verified by grep. ADR-082 has "decided with Eve 2026-05-20" in its own text, before the ledger began on 2026-11-08.)
- Not found: an open GitHub issue list (no `gh`). Issue numbers are listed in section 3.1 B25.
- Not re-run: any test. Test counts are the design files' claims (TEST_LAB.md:7: 94 tests).
- Not verified: the browser state of BLUEPRINT (Save, Validate, preview, undo, YAML tab); the recipe-folder behaviour; the `task/engine-keys` branch (tasks.md:901, 908, 1264 cite it; not checked).
- Not read by this scout: `libs/blueprint_arch` modules beyond their names and grep hits; `app/modules/audit_places.py`, `audit_place_view.py`, `lineage_diagrams.py`; `libs/utils/src/utils/recipe_loader.py`, `recipe_factory.py`; `developer_workflow.md` beyond the grep hits; `rules_ui_dashboard.md` beyond the section 7 grep.
- Not used: `.claude/outdated/`; any file named `tmp.md`.

---

## 8. Process

- Read first: `.claude/workflows/agent_principles.md`, `.claude/workflows/decision_compliance.md` (verified).
- Ledger read by grep and by line ranges (verified). Ledger lines too long for grep output were read with the file read tool.
- No file in the repository was changed. The only file written is this page.
