# Checklist: the ADRs that name BLUEPRINT (`.claude/knowledge/architecture_decisions.md`)

> **Item-level for ADR-076 sections 1 to 11 and ADR-082; heading-level for ADR-039, 040, 074, 075, 077 and the other ADRs: not enough for deletion** (the ADR log is removed later, D-1259, after its own checklist).

**Complete for the seven ADRs that carry BLUEPRINT's design; the other ADRs that merely name BLUEPRINT are listed with what they say.** Method: the section headings of ADR-039, 040, 074, 075, 076, 077 and 082 were read and each section given a disposition; for the others the lines naming BLUEPRINT were counted (076: 41, 082: 27, 073: 24, 075: 21, 071: 12, 067: 10, 074: 10, 079, 083, 084, 094, 092, 093, 099: 8 to 9 each, 040: 7, 078: 6, 044: 5, 097: 5) and read in the sections that concern it. The ADR log is not edited here: it is removed later (D-1259); the ADRs have almost no ledger lines, so each is CONFIRM (a record, no ledger line) unless a ledger number is named. Proposed marks: page 19.

| ADR and section | Element | Disposition | State |
|---|---|---|---|
| ADR-039 (line 522) | the Blueprint Architect workflow and the TubeMap as the primary navigation | page 3, 8.1 (a map and a tree both reach every place); the TubeMap library (Cytoscape, ADR-040 open issue on the library) is replaced by HOME's own map | CONFIRM; D-1145 |
| ADR-040 (561) 1 to 3 | two TubeMap levels; the 3-column Interface panel; bidirectional navigation | superseded by the generated form of the part (page 2) and the map (page 3) | CONFIRM; superseded by D-1105, D-1140, D-1145 |
| ADR-040 4 and 5 | per-plot wrangling (the plot's own tier 3); assembly branching representation | page 3 (tier 3 of a plot, branch at the end of a tier) | D-0063, D-1149 |
| ADR-040 (technical foundation, phases 18-G bugs) | module helpers in `server.py`, reactive values, role dispatch, the lineage rail, live view | history of the old code; retires at S21 (page 9) | history |
| ADR-074 (2607) 1 to 5 | the lineage infrastructure as shared provision: the two navigator functions, two tracking modes, the export bundle's `lineage_graph.json` and `report.qmd` additions | the functions moved to `utils.recipe_structure` (S21a built); the export belongs to HOME (`export_specification.md`) | CONFIRM; built |
| ADR-075 (2719) 1 | the action schema embedded in the decorator (`ui_schema`) | page 2.1 to 2.3 (`ui_schema` is read by the form builder; `context` removed, D-1140) | CONFIRM; D-1140 replaces `context` |
| ADR-075 2, 3 | the widget vocabulary; the colour widget model (nested, v1) | page 2.2, 2.4 (`WIDGETS` of `recipe_forms`; every parameter has a widget); the colour widget: not designed in the study | CONFIRM; PROVISIONAL |
| ADR-075 4 | documentation strategy: `description`, `wraps` to runtime `__doc__`, `yaml_example` | page 8.3 (summary per action, help from `wraps`) | D-1154 |
| ADR-075 5 | position rules: BLUEPRINT enforces DAG validity (an action only where valid) | page 2.3 (`actions_at(place)` from the checker) | D-1140 (replaces the `context` tag) |
| ADR-075 6 | apply gate and edit or remove after Apply (edit in place, a 20-step undo deque, the YAML escape hatch) | page 1.4 (whole-session undo from the journal), 13 (the escape hatch is the text tab, editable with the flag) | PROPOSAL; ADR-075/077 CONFIRM |
| ADR-075 7 | the flag `data_analysis_recipe_edit_enabled` (was `manifest_edit_enabled`) | page 13 | CONFIRM (fatal cascade, ADR-077) | <!-- audit:allow-old-word -->
| ADR-075 8 | the searchable action picker | page 2.1 (the index of actions at the place) | D-1140 |
| ADR-076 (2916) 1 | three adapter backends, one protocol | page 7, 7.3; the scoping guide section 7 | D-1143 (CLI and API; `local` not built) |
| ADR-076 2 | the persona configuration shape (the `blueprint_agent:` block) | scoping guide section 7; page 13 | CONFIRM |
| ADR-076 3 | the three-layer knowledge architecture: the system prompt, the seven tools, per-turn context | the seven tools and the tool loop are replaced: Claude gets no tools and answers with a list of edits; the prompt and context layers are page 7.1 | D-1138, D-1143; page 0.4 F6 |
| ADR-076 4 | data visibility toggle (off, schema_summary, full_sample) | page 7.3 (the recipe is sent without asking, data only after a Yes); the scoping guide section 7 | D-1143 |
| ADR-076 5 | propose-before-apply: the conversation log, decision accordion, pending diff, Apply (gated), Reject, data toggle | page 7.2 (a proposal is shown as a diff; Apply then Undo); the rule "the agent never modifies the recipe directly" kept | D-1138; the panel S20 |
| ADR-076 6 | the flag `blueprint_agent_enabled` (Group D) | page 13 (the fatal error replaces "forced to false") | ADR-077; scoping guide |
| ADR-076 7 | the creation report ("Manifest creation report") | not in the study: a record of what the helper changed lives in the journal ("which changes came from Claude", page 11 last paragraph) | PROVISIONAL |
| ADR-076 8 | Two-Category Law compliance | page 1.5 (no Shiny in the core) | CONFIRM |
| ADR-076 9 | confirmed non-decisions (deferred) | page 16 row 13 (the conversation memory study) | CONFIRM |
| ADR-076 10, 11 | the tool-call mechanism (JSON in a fenced block) and the subprocess isolation discipline for the CLI | replaced: no tool calls; the CLI is started with `--setting-sources ""` and the isolation rules of page 7.1 | D-1138, D-1150 |
| ADR-077 (3238) | fail fast over silent suppression for the Group D cascade | page 13 | CONFIRM; kept |
| ADR-082 (3808) 1 | the four-layer feature lock (navigation, forms, data view, helpers) | page 0.2 (the functions table covers the four layers) | CONFIRM |
| ADR-082 2, 2a | decisions on seven open questions; refinements from the old page (preview on Apply; branch as fragments; escape hatch; `comment`; autosave; libraries; AI advise) | page 4, 3, 13, 2.2, 6.1, 0.3, 7 | CONFIRM; revised in part (D-1143, D-1149) |
| ADR-082 3 | the MVP inventory of the 18 functionalities | page 0.2 (the table); the MVP, v2 and out-of-scope marks become the state tables of 10 and 16 | CONFIRM |
| ADR-082 4 | "BLUEPRINT never authors T3" | replaced by D-0063 | superseded; mark 3 |
| ADR-082 5 | form architecture: add equals edit; component forms; renderer reuse | page 2 (one form builder for add and edit, for actions and components) | CONFIRM; D-1105 |
| ADR-082 6 | out of scope (explicit) | page 0.3 (the "Out of scope" bullet) | CONFIRM |
| ADR-082 consequences and implementation order (BP-FORMS-UNIFY-1 ... BP-SMOKE-1, Phase 32) | the Phase 32 task list | history; the slices of page 10 replace it | history |
| ADR-073 | the sidebar slot registry (BLUEPRINT's panel lists) | page 13 | CONFIRM |
| ADR-071 | positive inclusion | page 13 | CONFIRM |
| ADR-079, 083, 084, 092, 093, 094, 097, 099, 067, 044, 078 | the lines that name BLUEPRINT: ADR-083 (canonical plot model and BLUEPRINT's authoring seam) is `plot_config_cascade.md` and page 2.2; ADR-093 (no handoff, the Gallery) is page 14; ADR-092 (one flag, `id` equals the file name) is D-0007; ADR-094 (HOME checks every recipe, BLUEPRINT stays manual) is D-0009 and page 5; ADR-099 point 16 is D-0031 | page 2.2, 5, 13, 14 | CONFIRM |
