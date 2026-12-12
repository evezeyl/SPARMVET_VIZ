# Checklist: the design files that point to BLUEPRINT

> **Heading-level for `ui_panel_map_current.md`, `uml_model_plan.md`, `plot_authoring_model.md`, `adr076_mvp*.md`, `developer_workflow.md` and `functionality_dependency_map.md`: not enough for deletion** of those files.

**Complete for the BLUEPRINT passages found by a search of each file's headings and "blueprint" lines.** The files are not edited here.

| File and lines | Element | Disposition | State |
|---|---|---|---|
| `.claude/design/developer_workflow.md:6, 21, 26-27` | BLUEPRINT's identity: "users produce and document pipelines"; "BLUEPRINT builds the recipes HOME runs" | page 0.2 | CONFIRM |
| `developer_workflow.md:61, 89` | the stage diagram; "`final_contract` and joins-strategy are the developer's job in BLUEPRINT" | page 14.2; the `final_contract` sentence is stale (removed, D-0034): page 18 row 15 | superseded by D-0034 |
| `developer_workflow.md:91` "Stage 3: Build pipeline (BLUEPRINT)" | the stage text | page 0.2, 3, 5, 6 | CONFIRM |
| `developer_workflow.md:164-173` | the Gallery has no handoff; flags independent | page 14.3, 13 | ADR-093 CONFIRM |
| `developer_workflow.md:180-181` "Send to" table: TEST_LAB scaffold ZIP into BLUEPRINT; BLUEPRINT saves to disk and HOME's selector picks it up | the hand-over files | page 14.1, 14.2; both rows stale (D-1163; D-1144) | page 18 row 15 |
| `functionality_dependency_map.md` section 7 (BLUEPRINT's functions to flags and cascades) | the map from a function to its flag | page 13 and 0.2; the map follows the scoping guide | CONFIRM |
| `plot_authoring_model.md:132-151` how BLUEPRINT works | the old authoring path | page 2.2, 3; the old path retires | superseded |
| `plot_authoring_model.md:172-191` lossless round-trip | comments and layout kept | page 1.3 | D-0174, D-1139 |
| `plot_authoring_model.md:238-254` the tier-3 commit bug | the old code's behaviour | page 16 row 11 (TIER3-STILL-VALID-TEST) | open |
| `adr076_mvp.md`, `adr076_mvp2_backend_options.md` | the MVP-1 and the backend options for MVP-2 | answered by D-1138, D-1143, D-1150 to D-1152; history | history |
| `ui_panel_map_current.md` VIEW 2 "Blueprint Architect" (line 137) | the CSS selectors and panel names of the old screen | page 13 (panel names retire at S18, S21) | superseded |
| `uml_model_plan.md:77-79` UC-BLUEPRINT, UI-BLUEPRINT (2026-11-08) | the UML use case and wireframe | page 18 row 16 (redrawn in BP-D2) | open |
| `home_audit_steps.md` mechanics 8 (D-0500) | BLUEPRINT encourages declaring the entity key | page 15 row 30, 5, 8.2 | D-0500 |
| `home_redesign_intent` operation 10 / O6 | a recipe in use: BLUEPRINT warns or blocks (no ledger line) | page 14.1: cannot arise | PROVISIONAL |
| `recipe_format_spec.md` section 18 (the recipe writer), Q5 "what BLUEPRINT must change" | the writer's rules and what BLUEPRINT must change | pointer: the spec owns the format; page 1.3, 2.3 | CONFIRM |
| `session_register.md` section 14 (BLUEPRINT sessions), "172 When BLUEPRINT writes a draft" | BLUEPRINT's sessions and the cost of writing at once | page 6.1 (the register family; the cost measured 170 to 210 ms) | D-1144; PROVISIONAL |
| `data_engine.md`, `plot_config_cascade.md`, `export_specification.md` | pointers to BLUEPRINT for screens | the pages point here | CONFIRM |
