# Checklist: `.claude/rules/rules_ui_dashboard.md`, the Gallery parts

**Complete: yes** (for the Gallery parts; the rest of the file is HOME's and the frame's). Method: the whole file was read; every line that names the Gallery was found by search and read in its section: section 2 (focus mode, the sidebars), section 3 (the matrix column), section 5 (Gallery isolation, caching, taxonomy and indexing), section 7 (BLUEPRINT only; no Gallery text). GL = `.claude/design/spaces/GALLERY.md`.

| Section and line | Element | Disposition and state |
|---|---|---|
| 2, "The Focus Mode (ADR-038)" | the Gallery left sidebar shows only the `gallery_search` panel; no Import or Session controls: focus mode by the slot list | GL section 5 (as built the left sidebar is `notification_log`, `gallery_info`, `gallery_main`, `config/ui/sidebars/gallery_focus_left.yaml`; the name `gallery_search` is stale: `app_features_scoping_guide.md` row 14 already lists it). Not a conflict of decisions; GL section 14 lists it. DECIDED D-0011 (every workspace through the registry), ADR-073 |
| 2, Sidebars | "Panels are registered in `sidebar_registry.py` (`PANEL_REGISTRY`)" | GL section 9; owner: `app_features_scoping_guide.md` section on the sidebars (pointer) |
| 3, matrix (Gallery column) | Gallery is on for `standalone`, `developer`, `qa`, off for the pipeline files | GL section 9; matrix owner `app_features_scoping_guide.md` (rows `gallery_enabled`) (pointer) |
| 5, "Gallery Isolation Boundary (TBD-03, ADR-093)" | static reference browser; no runtime Polars materialisation or Plotnine objects; serves pre-rendered `.png`, YAML recipes and JSON metadata from `assets/gallery_data/` only; no interactive handoff; reuse by hand | GL section 1 and 2 (DECIDED ADR-093, D-0008). Agent rule stays in the rules file (CONSOL-RULES-SPLIT) |
| 5, "Hierarchical Asset Caching (TBD-02)" | one static dict for parsed assets: `_asset_cache[recipe][dataset][plot][asset_type]` | not Gallery: the Bootloader's; not in GL (GL section 17) |
| 5, "Gallery Taxonomy & Indexing (ADR-037)" | no filesystem scan or YAML parsing for filtering; filtering from `gallery_index.json`; set intersections; `refresh_gallery.py` | GL section 2 and 5 (the ADR-037 record, CONFIRM; D-0834 DECIDED for the start check) |
| 5 | "pre-rendered `.png`" while the Gallery also runs the start check (reads the recipes at start to check them) | the start check is the exception that D-0039 DEC47/48 decided: GL section 2 (the check reads the recipes; the browsing does not) |

Counts: 7 rows, all with a disposition.
