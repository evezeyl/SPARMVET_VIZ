# Checklist: `.claude/knowledge/blueprint_architect_ux_spec.md` (296 lines; "UX & Visual Specification" of the old screen)

**Complete at section level (every heading read; the node-colour and palette tables read as headings, not value by value).** The file is the layout and visual specification of the old BLUEPRINT screen (the "Flight Deck": TubeMap on top, a central stack, a right panel). Its layout is replaced by the layout of page 8.1 (D-1105: foldable side panels, the centre kept for what must be seen large; D-1145: HOME's map). The file is not edited or deleted here (D-1258); it moves to the archive with the old code at S21.

| Lines | Element | Disposition | State |
|---|---|---|---|
| 1-16 | Title, status, purpose | not carried (history of the old screen) | superseded by page 8.1 |
| 17-42 | 1 Layout: the 3-zone shell (Zone A TubeMap, Zone B tabs, Zone C bottom card) | replaced: the layout of page 8.1 (left panel tree and map, right panel form, centre table, plot, recipe text, problems, Claude panel) | D-1105 (suggestion), PROPOSAL |
| 43-47 | 2.1 TubeMap purpose | page 3 (the map is for navigation; the same data as HOME's `lineage_layout`) | D-1145; ADR-039 CONFIRM |
| 48-62 | 2.2 node colours (the established visual language) | replaced by HOME's map meaning (`rules_css_style_spec.md` 9g: shape for table or figure, colour for meaning); the colours are HOME's tokens | D-1136, D-1145 |
| 63-69 | 2.3 the Full Chain Rule (a click shows the whole chain) | page 3 (a click selects a place; the lineage is HOME's `lineage_data`) | PROVISIONAL |
| 70-90 | 2.4 the click bridge (JS to Shiny) | page 3 and 8.1 (a click on the map selects the same place as the tree); the code is S19; the old input `blueprint_node_clicked` retires | D-1145 |
| 91-110 | 2.5 Cytoscape.js and dagre (session 5 migration) | not carried: the new map uses HOME's script and layout (`app/src/www/lineage_view.js`, location decided at S19) | D-1136; LINEAGE-JS-LOCATION |
| 111-128 | 2.6 click to interface-fields bridge | page 3 (selecting a place opens its form) | PROVISIONAL |
| 129-138 | 3 Zone B tab 1: Focus (logic) | page 2, 3 (the form of the step) | superseded by 8.1 |
| 139-165 | 4 Zone B tab 2: Interface (fields), the 3-column contract viewer | page 2.5 (input fields), 8.1 | ADR-040 CONFIRM; superseded by D-1140 forms |
| 166-199 | 4.1 upstream backtracking for plot nodes | `build_plot_lineage` moved to `utils.recipe_structure` (S21a built); the map and the preview read the lineage there | D-1136; built |
| 200-205 | 5 Zone B tab 3: YAML (raw source) | page 8.1 (the recipe text tab), 13 (editable only with the edit flag, PROVISIONAL), 1.3 | D-1139 |
| 206-231 | 5b Zone B tab 4: Joint Designer (BP-JOINT-1, ADR-082 Q5) | page 16 row 20 (the join form and the preview carry it; the key-match preview is deferred) | PROVISIONAL |
| 232-259 | 6 Zone C: permanent bottom card (Live Data Glimpse, preview) | page 4 and 8.1 (the preview tabs: table, plot) | superseded |
| 260-277 | 7 the Lineage Rail (right sidebar) | page 8.1 (the left panel holds tree and map) | superseded by D-1145 |
| 278-296 | 8 colour palette summary | `rules_css_style_spec.md` stays the authority for colours; the new screen uses its tokens (no new colour) | CONFIRM |
