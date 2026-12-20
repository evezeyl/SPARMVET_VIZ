# GALLERY

The one design document of the user space GALLERY (D-1257, D-1260). It replaces the page of 2026-11-08 and takes in the Gallery text of `rules_gallery_standards.md`, the Gallery parts of `rules_ui_dashboard.md` and `ui_implementation_contract.md`, the cheatsheet `TAXONOMY_CHEATSHEET.md`, the Gallery ADRs (025, 028, 033, 035, 037, 038, 057, 061, 063, 093), the Gallery studies of 2026-11 and the Gallery task lines. One checklist for each source is in `.claude/design/consolidation/gallery/` (D-1258). Nothing is deleted from the sources by this page; they are removed later by their own tasks (D-1259, CONSOL-RULES-SPLIT).

**How to read it.** Sections 1 to 10 say what the Gallery is and does; every point carries its ledger number. Section 11 lists what Eve decided, section 12 what is planned or waiting, section 13 what is open for her, section 14 where the code or the records differ from this page (file and line), sections 15 and 16 the marks proposed for the ledger and the sources, section 17 what is not here.

| Topic | Where it is described |
|---|---|
| Recipe format, the `gallery` profile (GP01 to GP08), the taxonomy as a key of the plot entry, the spec data file, the example of a whole recipe | `.claude/design/recipe_format_spec.md` section 9 |
| The draw of a plot, the plot cascade, seeds | `.claude/design/plot_config_cascade.md` |
| The deployment, the flag `gallery_enabled`, the folders, the sidebar slot lists | `.claude/design/app_features_scoping_guide.md` |
| HOME: the shared Info renderer's twin (`data_analysis_recipe_info`), the return to HOME after a visit to GALLERY | `.claude/design/spaces/HOME.md` |
| The rules a builder must follow for a bundle (files, commands, never edit the index by hand) | `.claude/rules/rules_gallery_standards.md` (agent rules stay; CONSOL-RULES-SPLIT moves them) |
| Cross-space handoff: always a file, never in the app | `.claude/design/developer_workflow.md` section 7 |

## 0. Words and tags

- **DECIDED (D-number)**: a ledger line taken by Eve with status DECIDED. A line named in the "Superseded lines" part of the ledger is never cited as current.
- **PROVISIONAL**: a point that no decision covers, kept as the sources keep it or as the builder chose it; nothing is built on it as if decided. It changes no result of a scientific figure.
- **CONFIRM**: a record or a reading that has no ledger line.
- **PROPOSAL**: a point written for Eve to read; it has the weight of PROVISIONAL.
- **Built** always carries file and line; "not built" means the file or the field is absent on `dev` (read 2026-12-12).
- An **example** is one bundle in `assets/gallery_data/<id>/`: a recipe of format 1 with its data, text and picture. The **name** of an example is the `ui_label` of its plot entry. The **tag strip** is the line of icons under the heading of `example_meta.md`. A **term** is one allowed word of an axis. An **advice** is a message the check shows and that blocks nothing.

## 1. What GALLERY is, and its boundary (DECIDED D-0008, D-0796; the records ADR-093 and ADR-071 are CONFIRM)

GALLERY is a browsable, static reference of plot examples: the user sees a rendered picture, a sample of the data, the recipe, a guidance text and the information about the example (who to contact, the method source). It answers "what could I draw, and how is it written" before a person builds a recipe (D-0048: the other spaces serve HOME and GALLERY gives examples).

- **Static reference browser (DECIDED ADR-093, D-0008).** GALLERY runs no analysis, builds and edits no recipe, stores no user data, and has no interactive handoff into HOME, BLUEPRINT or any other space. The "Clone to Sandbox" button that wrote an example into HOME's tier 3 was removed on 2026-11-08 because tier 3 is the audit of a user's own analysis and never a place to import recipe content from anywhere, and because Eve chose to keep the user spaces independent with no special case. To reuse an example a person copies the YAML by hand from the YAML tab (`developer_workflow.md` section 7). If a machine-assisted "start a recipe from this example" is ever wanted, it is a new BLUEPRINT feature decided on its own, not a revival of this path.
- **A picture named by a web address in a guidance text is shown as a link the user can click; nothing is loaded when a text is opened (D-1668; BUILT: `app/shared/safe_markdown.py`, tested in `app/tests/test_safe_markdown.py`).**
- **No computation at browse time (`rules_ui_dashboard.md` section 5, ADR-037).** The screen serves the stored pictures, the YAML text and the JSON index of `assets/gallery_data/`; it does not draw or materialise anything when the user browses (a test of the picture's key at start is not a draw, section 7). The one exception is the check at start, which reads every recipe once (section 2.3, DECIDED D-0039 DEC48).
- **Positive inclusion (ADR-071 record, CONFIRM: no ledger line of its own; the rule is built and tested).** The Gallery panels are mounted and the check at start runs only when `gallery_enabled` is on (section 9).
- **The demo scope (DECIDED D-0796):** for the demo the Gallery as built (plots and taxonomy) was enough; the search and the submission form were not needed. The demo is past (D-1166); search and contribution are in section 12.

## 2. The bundle, the index and the check at start

### 2.1 What one example holds (DECIDED D-0039 DEC47, D-0251, D-0400; the file rules: `rules_gallery_standards.md` section 1)

`assets/gallery_data/<id>/` holds: `data_analysis_recipe.yaml` (a standard recipe of format 1 checked in the profile `gallery`; its `id` equals the folder name, GP04), `example_data.tsv` (the invented data), `example_meta.md` (the guidance text), `preview_plot.png` (the picture, 960 x 600, PNG), `preview_thumb.png` (written with the picture by the same script) and `preview_plot.picture_key.json` (written by the script, never by hand). The data contract of an example is the recipe's own `input_fields`; the recipe names no data file (W5, D-0967; the data of an example is its bundle's `example_data.tsv`). The rule text calls this a "triplet" and says "exactly" while it lists six files: that wording is stale (section 14).

Beside the 34 examples `assets/gallery_data/` holds three files that are not examples: `gallery_index.json`, `TAXONOMY_CHEATSHEET.md` and `example_template.md` (37 entries in all, read 2026-12-12).

### 2.2 `example_meta.md` (ADR-061 and ADR-063 records, kept, CONFIRM; D-0397, D-0901)

**It is the guide of the example** (D-1662; built 2026-12-20): `utils.recipe_guide.find_guide` gives it for an example, so no example is said to have no guide, and an example imported into BLUEPRINT takes it along as `<id>_readme.md`. Its form stays the one below; the first line, the fixed sentence and the headings of a recipe's guide (`HOME.md` section 3) are not asked of it. `app/tests/test_gallery_guides.py`.

The format is fixed: `##` the heading (see section 4: a description of the example), then a `>` line, the **tag strip** (six icons with the six values: family, data pattern, difficulty, geom, what it shows, sample size), then `###` sections: Suitability, Data Schema (Tier 1), Transformation Logic (Tier 2), Interpretations, About the data, Inspiration & Resources (read in `bar_simple`). Each guidance text says in "About the data" that the data are invented and names the script that made them when one did (section 6). The pane is styled by `config/ui/theme.css` section 17 (`.gallery-md-pane`).

**The strip is stored in the file and equals the taxonomy by test** (CONFIRM: no ledger line says "stored"; DEC48 says it is built from `taxonomy`). `GalleryManager.submit_example` writes it with `with_tag_strip` (`gallery_manager.py:257`, `taxonomy.py`); the 34 shipped files carry it; `app/tests/test_gallery_examples_are_recipes.py:67` fails when a file's strip differs from its recipe's taxonomy. The screen shows the file's text.

### 2.3 The index and the check at start (DECIDED D-0039 DEC48, D-0833, D-0834, D-0835; the sole-source index is the ADR-037 record, CONFIRM)

- **The index is the only source of what is listed (ADR-037).** `gallery_index.json` has `metadata` (generated_at, count, coverage, rejected), `registry` (per example: name, recipe path, `has_preview`, `has_thumb`, the taxonomy) and `pivot` (per axis, per term, the list of examples: `by_family`, `by_pattern`, `by_difficulty`, `by_geom`, `by_show`, `by_sample_size`). The screen never scans the folders or parses YAML to filter; it intersects the lists of the pivot. Nobody edits the index by hand: it is made by `assets/scripts/refresh_gallery.py` (a check without `--apply` writes nothing) or by `GalleryManager` (`libs/viz_gallery/src/viz_gallery/gallery_manager.py:60`).
- **The check.** Every example is judged by the one checker of the recipe format (`check_recipe`, profile `gallery`) with the registries of the actions and the plot components, at the index rebuild, at app start and in the tests (DEC48). An example that fails is **left out** of the list with its reason (never listed, never opened); it is never dropped silently (D-0834: "a failing example is left out").
- **At start** (`app/src/bootloader.py:258-336`): only when `gallery_enabled` is on, `check_gallery_at_start` (`app/modules/gallery_examples.py:48`) runs, `rejected_gallery_examples` and `stale_gallery_pictures` are recorded (section 7), and `gallery_index_status` says whether the index could be written. `GalleryManager.sync_index` (`gallery_manager.py:189`) compares the whole built index with the file and rewrites it on any difference; when the folder is read-only (`not_writable`) the old index stays and the failing example is still left out in memory. A check that cannot run does not stop the app (`bootloader.py:325`) and the screen says so.
- **A repeated name** (PROVISIONAL, `gallery_manager.py:107-120`): two examples with the same name (the plot's `ui_label`): the first in folder-name order is kept and the later one is left out, with its reason; D-0397 says "a clash of two equal names is reported". A plot id is not compared: it is unique within its recipe only (D-0771, D-1168).
- **The library declares plotnine** (DECIDED D-0835): `libs/viz_gallery/pyproject.toml` names it (a builder wrote it, Eve reviews).
- **Not verified (task GALLERY-INDEX-FILE-TEST-1, ACTIVE):** whether the index file is rewritten when the Gallery folder is read-only, and a test (D-0834; the demo timing is lifted, D-1293).

## 3. The taxonomy

The classification of an example is the `taxonomy` mapping on the plot entry of its recipe (DECIDED D-0034, D-0039 DEC47): five typed axes, and a sixth, `geom`, **derived** from the recipe (not typed). The words and the order are the data file `libs/utils/src/utils/recipe_spec.yaml` (`gallery.axes` line 342, the terms 344-359, `display`, `required_info`); the checker (GP02, GP03) and the filter panel read it. How it is checked: `recipe_format_spec.md` section 9.

| Axis | Words (the spec; the meaning text is in the spec and the cheatsheet) | Who sets it |
|---|---|---|
| Family (purpose) | Comparison, Correlation, Distribution, Evolution, Part-to-Whole, Ranking | the author's judgement |
| Data pattern | eleven patterns, `2 Categorical` among them (added by D-0903) | typed; checked against the mapped columns (D-0402) |
| Difficulty | Simple, Intermediate, Advanced | typed; checked against the number of geom layers (D-0402) |
| What it shows | change, comparison (added by D-0903), distribution, frequency, normality, proportion, ranking, relationship, trend, uncertainty | the author's judgement |
| Sample size | any, individual points, medium+, large | typed; checked against the real row count (D-0402) |
| Primary geom | the plotnine name (without the prefix) of the first layer of the family geom or stat, for example `geom_bar` for `plotnine_geom_bar` | derived, not typed (built: `taxonomy.py:33 first_geom`) |

- **Chart type: a new typed axis, DECIDED, NOT built (D-0398 points 2 and 3).** A typed axis in plain words (a violin plot, a box plot, a line chart, a QQ plot, a dumbbell chart), several values for one example, written by the author in the `taxonomy` mapping, with the allowed words and a one-line plain explanation each in the spec with the other axes; the format version is unchanged; an agent adds it to the 34 examples. The words and the value of each example are not written anywhere (section 12). With it, the **geom filter lists ALL the geom and stat layers of an example** (D-0398 point 1; derived, nothing typed; an example is found under each; the filter's name says what it is). Built today the geom is the first layer only (`taxonomy.py:33`; 11 of the 34 examples have two or more layers, `studies_gallery_study.md`): section 14.
- **Where the words live (DECIDED D-0399; NOT built).** The spec holds the words and their meanings; the cheatsheet is generated from it; a test fails if a generated file differs; the same source must be extractable into the documentation page and later the in-app help (her requirement: novice users read the help, not the YAML). Built today the cheatsheet is written by hand and no generator or test exists. Which documentation form is used is not decided (a generated Quarto include is the DRY form of `rules_documentation_aesthetics.md`).
- **Tag checks (DECIDED D-0402, D-0403; NOT built).** The check compares three typed tags with the recipe and the data: the data pattern with the mapped columns (x, y, colour, fill, size, group, facets) and their declared types; the sample size with the real number of rows (per group when the plot is grouped; a time series counts points); the difficulty with the number of geom layers. A mismatch is an **advice**, never an error: it is shown in the check report and the example stays; after the review every advice goes in one table for Eve. Family, what it shows and the guidance text stay the author's judgement. Not decided: whether an advice later becomes an error (D-0403). **The three counting rules and the new pattern values (count-only plots, dates, a number used as a category) are to be proposed to Eve first, written in the spec, then built (D-0402)**; they are not decided (section 12). The studies' proposals are in `studies_gallery_taxonomy.md` and `studies_gallery_verify.md` (checklists).
- **Meaning of the terms on screen (DECIDED D-0404; NOT built).** The meaning of each filter term shows on hover or click of a small visible mark next to the heading (not a visible line), from the same source as D-0399; the full text is also in the documentation. To check when built: how a novice finds the mark, and that a click works on a touch screen.
- **Who decides the axes (DECIDED D-0892, D-0895).** The data science and statistician panels choose the axes and the chart types; labels are readable (spaces, no underscores). Eve sees each changed picture before it is written, one by one (D-0934 refines D-0401 and D-0732). D-0895 (later) replaces the "after the demo" timing of the axes study (D-0830) with "before the demo"; it does not name D-0831 (the Chart type words after the axes decision), which stays, the axes decision being now D-0892 (CONFIRM). The demo is past and the structure of the axes is not changed (section 12).

## 4. Names and the Info panel

### 4.1 The name and the heading (DECIDED D-0387, D-0397, D-0405, D-0406; the keys: D-0407, D-0409, D-0410)

- **The name of an example is the `ui_label` of its plot entry** (D-0387; built: `taxonomy.py` `example_name`). It is the one line the list shows. The recipe's own name is `info.ui_label` (the banner of HOME reads it, D-0410). The old keys `info.label` and `ui_title` are gone (the names pass, applied 2026-11-23); texts that still say `label` are stale (section 14).
- **The names take the words of the headings; the headings become real descriptions (DECIDED D-0397).** The example names that differed from the heading of their guidance page take the words of today's headings; the `##` heading of `example_meta.md` is rewritten as a real description, longer than the name, by the data scientist and the user viewpoint together; name and heading are concordant, not necessarily identical; only the name is shown in the list; no line above the heading. No check of "concordant" is built. **Built: not done** (12 of the 34 names still differ from their headings, for example "Bar Simple" and "Bar Chart"; the headings are short): section 14. A name may repeat a tag ("Simple", "Advanced" repeat the difficulty): the user viewpoint found that confusing (`studies_gallery_study.md`).
- **`info.ui_label` and the plot `ui_label` may differ** (D-0405: no check enforces equality; the plot's is short, the recipe's may be a bit longer; authors are encouraged to keep them coherent: an advice at most). The seven kinds of name and the rules for them (one fallback function; no invented text) are D-0406 (`recipe_format_spec.md`).

### 4.2 The Info panel (DECIDED D-0902, D-0917, D-0937, D-0990, D-1114; built)

- **Where and how.** The info of the example shown is shown in the left sidebar, the same place and the same renderer as the Info of HOME (`app/modules/info_view.py`; the slot `gallery_info` of `config/ui/sidebars/gallery_focus_left.yaml`; the output `gallery_info_ui`, `app/handlers/gallery_handlers.py:161`), so that a user with a problem can contact the people concerned (D-0917).
- **The five required keys of `info`** (GP08, one message per missing key; D-0937 option b, contact required): `ui_label` (the name), `description` (a short description), `contact` (for now the repository `https://github.com/evezeyl/SPARMVET_VIZ`, which redirects to how to contribute and to its issues), `submission_date`, `source_url` (the page the METHOD of the example came from, its "Inspiration & Resources" link). The data are invented, so `source_url` is not a data source; the screen calls it **"Method source"** (DECIDED D-0990). The keys are shown as written (D-1114; friendlier labels are a later app-development matter). `CONTRIBUTING.md` and `.github/ISSUE_TEMPLATE/` (bug report, request or question) exist (D-0937).
- **An edit of `info` changes the bytes of the recipe, so the key of the picture**: section 7.

## 5. The screen

### 5.1 The frame and the sidebars (DECIDED D-0011, D-0381; ADR-057, ADR-071, ADR-073 records, CONFIRM)

The Gallery uses the frame of the app: a left panel, a centre, a right panel, with the widths and the drag handle of the other user spaces (D-0375, D-0381; `rules_css_style_spec.md` section 12). Every space's sidebars come from a slot list of the app features file through one registry (D-0011; the Gallery's left block is a "freestanding" panel type, because it is one cohesive unit). Left: `config/ui/sidebars/gallery_focus_left.yaml` = `notification_log`, `gallery_info`, `gallery_main`; right: `gallery_focus_right.yaml`. Panels are registered in `app/modules/sidebar_registry.py`; a "focus" is by the slot list (ADR-038's masking is replaced by the registry).

### 5.2 Left sidebar: the example and the filters (DECIDED D-0368, D-0379; the OR/AND rule and the accordions are the ADR-063 and ADR-057 records, CONFIRM; built)

- **The example** is chosen in a dropdown, "Example", at the top (`gallery_recipe_select`).
- **The filters** are six groups, "Gallery Taxonomy": family, data pattern, difficulty, primary geom, what it shows, sample size, each a group of ticks with "Select all" (`gallery_viewer.py:72`, `:94`), collapsed at first. The panels read the spec through `filter_panels` (`gallery_viewer.py:109`); the Apply reads `FILTER_AXES`, a hand copy of the six axes (`gallery_listing.py:85`, used at `gallery_handlers.py:267`; section 14).
- **The rule (ADR-063):** within one axis the examples ticked are joined (OR); across the axes they must all match (AND); an axis with nothing ticked does not filter (an empty selection is no filter, not "filter everything"); the valid set is the intersection. Ticks act only after **Apply** (`btn_apply_gallery_filters`); a line under the filters says so, the help explains it (D-0368; done for the speed of the screen). No decision line covers "nothing ticked = no filter": built behaviour, PROVISIONAL, it changes no result.
- **"Clear all ticks"** (`gallery_clear_ticks`, `gallery_viewer.py:148`; DECIDED D-0379; built).
- **Apply keeps the example shown when it still matches** the filters (D-0368, a bug fix); when no example matches, a default screen that stays says "nothing within this selection" (`NO_MATCH_TEXT`).
- **Kept across a switch of space** (D-0368; built: `gallery_state`, `gallery_handlers.py:69-75`): the selected example and the filters stay when the user goes to another space and comes back. HOME's own return state is HOME's (D-0938, D-0991).

### 5.3 The centre: the example (ADR-033 content and ADR-061 layout records, CONFIRM; built)

Two collapsible accordions, both open at first (`gallery_viewer.py:24`): "Preview" with three tabs, **Plot Preview** (the stored picture, `gallery_preview_img`), **Data Sample** (the data of the example, `gallery_static_data`) and **YAML Example** (the recipe as text to copy by hand, `gallery_yaml_preview`); and "Visual Cookbook: Guidance" (`gallery_md_content`: the `example_meta.md` as formatted text, in the soft yellow note style). External links of a guidance text open in a new tab (`external_links_new_tab`, only http and https are changed; the walk of 2026-11-18, task GALLERY-LEFTOVERS). What the old page called "inspect an example: description, required columns, dependencies, the raw recipe" is, as built (PROVISIONAL, no decision): the description and the "Data Schema (Tier 1)" section of the guidance text (the columns the data must have), the data sample, and the recipe text in the YAML tab, whose `input_fields` list the required columns with their types and whose first lines name the engines. There is no separate list of "dependencies". A banner above says what the Gallery is and how to ask for a missing example: the GitHub button of the left navigation (section 8).

### 5.4 The right panel (PROVISIONAL)

A static "Gallery Explorer" card (`gallery_right_info`); ADR-057 defers its real content "to a future ADR once Gallery Explorer functionality is defined"; no decision since (task UX-GALLEXP-1, section 12).

### 5.5 What the user is told (DECIDED D-0833, D-0834, D-0400; built)

Under the filters a block says, in plain words: "N example(s) not shown, failed the check:" with the name (the folder name) and the first reason of each; "N example(s) shown with a picture that is not current:" with the reason (`gallery_listing.py:40-70`); and "The gallery folder is read-only, so the list was not rewritten." or "The gallery check could not run, so the list may be out of date." when the index could not be written or the check failed. Nothing is shown when nothing is wrong (D-0833: the line stays "can help detect problems, and if nothing detected it is not shown"). The line gives the folder name, not the name of the example (section 14).

### 5.6 The help (built)

`app/src/help/gallery.md` is the in-app help: the six filter groups and "Select all", "ticks act only after Apply", a group with nothing ticked does not filter, the three tabs and the guidance pane, no in-app handoff (ADR-093), a difficulty guide. The help that stays open beside the screen and the hover marks are D-0404's studies (section 12).

### 5.7 Search (NOT built; PLANNED RESEARCH-HELP-1)

A keyword search: a `keywords: [list]` in the example's recipe, taken into `gallery_index.json` by `refresh_gallery.py`, and a text search in the Gallery UI (split on spaces, AND of the tokens across keywords and taxonomy). Where `keywords` lives is decided by the recipe specification, so the task comes after that. Not for the demo (D-0796). The old page asked "local or GitHub API search": the first is the only one planned; no decision on the other.

## 6. The examples: content, data, verification

- **34 examples, kept as they were done (DECIDED D-0900)**; no example is reverted. They draw through the app's own path (`app/modules/gallery_examples.py`: the recipe loaded by the `ConfigManager`, the table built by the orchestrator, the plot rendered by the plot engine the recipe names; DECIDED D-0077: all recipes rewritten to the new format and every one works, the screen as before).
- **The data are invented (D-0901 DECIDED; no real patient data is the ADR-025 record, CONFIRM).** No real patient data in any example. The steps that compute a value (for example a mean) go into the recipe of the example when the data needs them; a fix of the data itself stays in the data file; titles are short (D-0901). The invented data of 10 examples are made by `assets/scripts/gallery_synthetic_data.py` (fixed seeds, `--list`, `app/tests/test_gallery_synthetic_data.py`) and the page says so in "About the data". Every guidance text says the data are invented (the review added the section; no ledger line makes it a rule, PROVISIONAL, the rule file's section 1 says it).
- **Verified critically (DECIDED D-0401, D-0693, D-0732, D-0755).** All 34 were verified by the data scientist, the user viewpoint (a person new to data science) and the statistician; each verification says what was read or run; the claims in the texts (biology, EUCAST, statistics) are VERIFIED by sources read and by runs, never inferred (D-0693); questions about a Gallery recipe go first to the two panel viewpoints, who bring options with a recommendation (D-0755). D-0732 is the order: the corrections of the wrong examples are applied first, then a second verification of what was not corrected; D-0934 (later) is the rule for the pictures: one by one with her yes per example. No record shows a yes per example for the merge: D-0895 says she reviews the merged pictures in dev and any can be reverted (the coordinator's reading), and D-0900 is her blanket keep of the examples as done. The review is merged (`707a564a`, 2026-12-01): 34 examples relabelled and corrected, pictures redrawn, default axis titles without underscores (D-0892, D-0895). The three examples that taught something wrong (heatmap_correlation, tile_simple, dumbbell) were corrected first.
- **Choices kept (DECIDED D-0903, D-0904, D-0919, D-0921, D-0900):** the tag values "2 Categorical" and "comparison"; a log2 axis in the MIC box and violin examples (the review also changed `beeswarm_sina`; D-0832 dropped its filter that removed nothing); violins trimmed so that each ends at its lowest and highest real value, with the text saying so; the lollipop drawn as a point and a range; the simple box plot with a fill colour (the colour PROVISIONAL, the builder's). `ridgeline_advanced` was renamed in the review (its content is stacked density panels, not a ridgeline) and kept (D-0900).
- **The texts that changed are reviewed by Eve later, in her own time (DECIDED D-1174, which replaces in part D-0933; task GALLERY-TEXTS-SHOW-EVE).** The pictures are changed one by one, with her yes per example (DECIDED D-0934).
- **Claims not yet sourced (D-0693 requires it; PLANNED, section 12):** the ISO 20776-1 two-fold dilution series, the log transform of MIC, cross-resistance, clonal spread and antibiotic use, the 95 percent CI of a fit with few points, the CI overlap reading, and whether the values of `step_chart` are real or illustrative (`studies_gallery_verify.md`).
- **When a recipe is outdated (DECIDED D-0753):** a builder says plainly that the recipe is outdated and must be removed or updated; Gallery recipes are updated to the current spec where they are not yet.

## 7. The pictures and the picture key (DECIDED D-0400, D-0401, D-0732, D-0934, D-0989; built)

- **The picture** is stored (PNG, 960 x 600, pixels at 120 dpi) and drawn by `assets/scripts/gallery_previews.py` through the app's own path; the app never draws it at runtime (no drawing at runtime, D-0400 point 1). Without `--apply` the script changes nothing: the new pictures go to `--out` and each is compared pixel by pixel with the stored one (identical, size only, differs N percent, new). `--apply` writes the pictures whose content did not change and the new ones; a picture whose content differs is written only with `--changed` as well, so that a figure never changes without a person seeing it (D-0401 "a picture changes only after she has seen it", D-0732, D-0934 "one by one with her yes per example"). An example that fails the check gets no picture and its reason is printed. A bundle is never committed without a valid picture. The script fails when its input files change during a build (D-0181).
- **The key** (D-0400): `preview_plot.picture_key.json` holds `key` and `parts` (the hash of the recipe file, the hash of the data file, the plotnine version) (`libs/viz_gallery/src/viz_gallery/picture_key.py`). At start the app compares them; a picture that is not current is shown in the notice of section 5.5 ("shown with a picture that is not current"); the example stays listed. A changed plotnine version triggers a redraw and a look. No pixel comparison is used for the key (pixels are fragile across machines and fonts).
- **An edit of `info`** changes the recipe file and so the key; Eve chose to rewrite the keys and keep the pixels (D-0989 option a, against the coordinator's recommendation); the script rewrites the key for a picture that is kept. Whether the key should leave `info` out is not decided: agent design, PROVISIONAL, no result changes.
- **The automation of the redraw (DECIDED D-0400 point 3; NOT built, PLANNED GALLERY-PICTURE-REDRAW-AUTOMATION):** a test or a pre-commit step finds a stale key and runs the script into a staging folder; an unchanged picture is applied, a changed one is seen by a person. It starts when the Gallery work is more or less finished.
- **Seeds (ADR-090, `rules_viz_factory.md` section 8):** a random layer in an example carries a fixed seed; `test_shipped_recipes_write_their_seeds.py` checks it. The cascade is `plot_config_cascade.md`.

## 8. Contribution and community

- **Built:** the GitHub button under the workspace tabs of the left navigation opens the repository of the project (`app/handlers/home_theater.py:2657`; the address is the constant `_GITHUB_REPO_URL` at `:116`, not read from the deployment: task GALLERY-LEFTOVERS-1 (c)); the banner of the Gallery tells the user to use it to ask for a missing example. The contact of an example is the repository's issues (D-0937); `CONTRIBUTING.md` says how to contribute and `.github/ISSUE_TEMPLATE/` holds the issue forms (a bug report, a request or a question).
- **Not built, not decided:** a pre-filled GitHub issue, a guided form that makes a pull request, a view of pending or merged community examples. The old page named all three. D-0796: the submission form is not needed for the demo. The dead modal (`GalleryViewer.submission_modal_ui` with its button ids and `autofill_meta_from_audit`) was removed (D-0046, merged `4896670e`).
- **`GalleryManager.submit_example` stays as a library function** (DECIDED D-0046: "the functionalities ideas need to be kept, dead code can go"; `gallery_manager.py:218`): it checks a submitted bundle with the one checker, stages it, writes the tag strip and rebuilds the index; no screen calls it; the tests do. It is documented here as not used by the app.
- **A copy button for the YAML** (finding F5 of the check of 2026-11-18): no decision. ADR-093 says copy by hand; the YAML tab is a verbatim text. Parked, not a conflict.

## 9. Gating, deployment, release and the frame

- **Flag** `gallery_enabled` (ADR-052 point 5, ADR-071): independent of the other user-space flags; on for `standalone`, `developer`, `qa`; off for the pipeline files (the matrix and the cascade rules: `app_features_scoping_guide.md`, `rules_app_features_flags.md` group D). The navigation pill and the panels exist only when it is on; the check at start runs only when it is on.
- **Folder:** `locations.gallery` of the deployment file; `SPARMVET_GALLERY_DIR` overrides it for one run, and a deployment may lock any of the three settable folders (user data, recipes, Gallery) (DECIDED D-1101, D-1118; `bootloader.py:339`). A start option wins over the environment variable, which wins over the settings file (D-1118).
- **Release (DECIDED D-1068, D-1078):** the release holds HOME and GALLERY, the configuration of the demo and the recipes; the container carries the same examples, configuration and Gallery as the zip. D-1098 ("the release uses only HOME and GALLERY") is replaced in part by D-1158 and D-1166 (a first version of BLUEPRINT and TEST_LAB goes in now). The Gallery folder can be read-only in a release: section 2.3.
- **Offline (PROVISIONAL; the old page's "local-first", no decision).** The Gallery reads only its local folder (index, recipes, pictures, data, texts) and works with no network. Only the external links of a guidance text (R Graph Gallery) need it; they open in a new tab. No network feature is built: the online link check (`assets/scripts/check_gallery_links.py`) is a script, not in the tests, and there is no community feature to degrade (section 8). Search on GitHub is not planned (section 5.7).
- **The frame** (D-0381, D-0375, D-0385): section 5.1. **After a visit to GALLERY HOME is as it was** (D-0938, D-0991 to D-0995): HOME's page.

## 10. Code, scripts and tests as built

### 10.1 Modules (the full list with lines: `consolidation/gallery/code_scripts_tests_as_built.md`)

| Module | Role |
|---|---|
| `libs/viz_gallery/src/viz_gallery/taxonomy.py` | the taxonomy from the spec: axes, the derived geom, the name, the tag strip, the filter panels |
| `.../gallery_manager.py` | the check of the examples, the index, the repeated-name rule, `sync_index`, `submit_example` |
| `.../picture_key.py` | the key of a picture and its status; `stale_pictures` |
| `.../example_recipe.py` | writes an example recipe (used by `submit_example`) |
| `app/modules/gallery_examples.py` | the check at start, the index rebuild, the table and the sample of an example, the draw of a picture, by the app's own path |
| `app/modules/gallery_listing.py` | the listing and the notice lines; `external_links_new_tab` |
| `app/modules/gallery_viewer.py` | the screen: the sidebar, the centre, the banner |
| `app/handlers/gallery_handlers.py` | the reactive wiring: ticks, Apply, the example choice, the outputs, the kept state |
| `app/modules/info_view.py` | the shared Info renderer (HOME and GALLERY) |
| `app/src/bootloader.py` | the check at start, the Gallery location |
| `assets/scripts/refresh_gallery.py`, `gallery_previews.py`, `gallery_synthetic_data.py`, `gallery_add_info.py`, `check_gallery_links.py` | the index, the pictures, the invented data, the info keys (done), the online link check |

### 10.2 Boundaries

`libs/viz_gallery` is a Tier 2 domain library: no Shiny, no peer domain library, `utils` declared, plotnine declared (D-0835; `rules_runtime_environment.md` section 4). The handlers hold the wiring only (the Two-Category Law, ADR-045). The check at start and the shared draw path are the app layer (`app/modules/`).

### 10.3 Tests as built (by file, count in brackets; read 2026-12-12, not re-run for this page)

`libs/viz_gallery/tests/test_gallery_bundle.py` (43); `app/tests/`: `test_gallery_app_path` (9), `test_gallery_check_at_start` (9), `test_gallery_examples_are_recipes` (8), `test_gallery_full_check` (7), `test_gallery_index_paths` (4), `test_gallery_link_form` (3), `test_gallery_listing` (12), `test_gallery_picture_key` (16), `test_gallery_sample` (3), `test_gallery_script_loaded` (2), `test_gallery_synthetic_data` (3), `test_gallery_texts_and_links` (5), `test_gallery_viewer_taxonomy` (4), `test_shiny_gallery_filters` (9), `test_shiny_gallery_info` (2), `test_shiny_gallery_left_out` (3), `test_shiny_gallery_state` (2), `test_debug_gallery_reads_plot_entry` (2). Per-example content rules belong in `app/tests/test_every_recipe_follows_the_spec.py`; a component shared by HOME and GALLERY is tested once (DECIDED D-1014).

### 10.4 Tests that are missing or weak (each one: break the code once and see it fail)

| # | Test | State |
|---|---|---|
| 1 | The index file is rewritten when the folder is writable and not when it is read-only | missing: GALLERY-INDEX-FILE-TEST-1 (active) |
| 2 | The Chart type axis: the words are in the spec, every example carries values from them, the geom filter lists all layers (D-0398) | not built with the axis |
| 3 | The cheatsheet equals the file generated from the spec (D-0399) | not built with the generator |
| 4 | A tag advice per mismatch of pattern, sample size and difficulty (D-0402, D-0403), with the derived-pattern fixture (a numeric year, a String date, a numeric coded category, a computed column) | not built with the checks |
| 5 | A mapped column is in the data file and its declared type fits, checked at start and not only by the script | no decision (finding F6); not built |
| 6 | The hover mark of each filter term exists and works by click (D-0404) | not built with the mark |
| 7 | A stale picture is reported when a recipe or a data file is edited (exists for the key: `test_gallery_picture_key.py`) | built; an edit of the plotnine version is the redraw's job |
| 8 | `libs/viz_gallery/tests/debug_gallery_ui_logic.py` asserts nothing (1 test; no `assert` in the file) | weak |

## 11. Settled by Eve

| # | Point | Decided in | Where it is here |
|---|---|---|---|
| 1 | The Gallery clone into tier 3 is removed; GALLERY is a static reference browser with no handoff to another space | D-0008 (ADR-093) | 1 |
| 2 | Every workspace sidebar goes through one slot registry; the notification log moves to the left | D-0011 | 5.1 |
| 3 | A gallery example is a standard recipe in the `gallery` profile; the taxonomy is on the plot entry (the five typed axes and the derived `geom` are the text of DEC47 and `recipe_spec.yaml:342`); the check runs at rebuild, at start and in tests | D-0034, D-0039 (DEC47, DEC48), D-0251, D-0252 | 2, 3 |
| 4 | `beeswarm_sina` is converted; all gallery recipes work and the screen stays as before | D-0062, D-0077 | 6 |
| 5 | `submit_example` stays; the dead submission code goes | D-0046 | 8 |
| 6 | The preview command fails when its input files change during a build | D-0181 | 7 |
| 7 | The selected example and the filters are kept across a switch of space; Apply keeps the shown example; a stable "nothing within this selection" screen; "Clear all ticks" | D-0368, D-0379 | 5.2 |
| 8 | The side panels of GALLERY use the same widths and drag mechanism as HOME | D-0375, D-0381 | 5.1 |
| 9 | The name of an example is the plot's `ui_label` | D-0387 | 4.1 |
| 10 | The Gallery study first (map, UML, logic review, the recipe rules the Gallery lacks, ADRs 061 and 063 reviewed) | D-0388 | 12 |
| 11 | Names take the words of the headings; headings become real descriptions; concordant, not identical; only the name in the list | D-0397 | 4.1 |
| 12 | A new typed axis "Chart type"; the geom filter lists all geom and stat layers; an agent adds the axis to the 34 | D-0398 | 3 |
| 13 | The spec holds the words and meanings; the cheatsheet and the documentation are generated from it | D-0399 | 3 |
| 14 | A key of recipe, data and plotnine version proves a picture is current; stale shown in the notice; PNG, 960 x 600; a redraw automation planned | D-0400, D-0989 | 7 |
| 15 | All 34 examples verified critically by the data scientist, the user viewpoint and the statistician; a picture changes only after she has seen it | D-0401, D-0732, D-0934 | 6, 7 |
| 16 | Three tags are checked against the recipe and the data; a mismatch is an advice; the counting rules proposed to her first | D-0402, D-0403 | 3 |
| 17 | The meaning of each filter term on hover or click of a small mark | D-0404 | 3 |
| 18 | `info.label` and the plot's `ui_label` may differ; the seven kinds of name | D-0405, D-0406 | 4.1 |
| 19 | The display keys carry `ui_`; the recipe's one name key is `info.ui_label` | D-0407, D-0409, D-0410 | 4.1 |
| 20 | Claims in the texts are verified by sources and runs; questions about a Gallery recipe go first to the data scientist and the statistician | D-0693, D-0755 | 6 |
| 21 | A builder says plainly when a recipe is outdated; the Gallery recipes are updated | D-0753 | 6 |
| 22 | For the demo the Gallery as built was enough; search and the submission form were not needed | D-0796 | 1, 8 |
| 23 | The index-file point, the left-out line, the folder that cannot be written, the plotnine declaration | D-0833, D-0834, D-0835 (D-0832: the `beeswarm_sina` filter) | 2.3, 5.5 |
| 24 | The axes and chart types are chosen by the data science and statistician panels; labels readable; timing before the demo (D-0895 replaces D-0830 on timing); the examples are kept as done | D-0892, D-0895, D-0900 | 3, 6 |
| 25 | Computing steps go in the recipe; data fixes stay in the data; titles short | D-0901 | 6 |
| 26 | The Info view: the same place and way as HOME's; the five fields, contact required; "Method source"; keys as written | D-0902, D-0917, D-0937, D-0990, D-1114 | 4.2 |
| 27 | The tag values "2 Categorical" and "comparison" are added; a log2 axis; violins trimmed; lollipop and simple box plot kept | D-0903, D-0904, D-0919, D-0921 | 3, 6 |
| 28 | The Gallery text review goes on without showing Eve each text; she reviews them later, in her own time | D-0933, D-1174 | 6 |
| 29 | Gallery pictures are changed one by one with her yes per example; the fingerprints are rewritten, the pixels stay | D-0934, D-0989 | 7 |
| 30 | The one-time converter is removed; a component shared by HOME and GALLERY is tested once | D-1012, D-1014 | 10.3 |
| 31 | HOME returns to its previous open state after a visit to GALLERY | D-0938 | 9 |
| 32 | The release holds HOME and GALLERY; the container carries the same Gallery; the folders are settable and lockable | D-1068, D-1078, D-1101, D-1118 | 9 |
| 33 | The recipes folder of the release must be writable; the release then used only HOME and GALLERY: that second part is replaced in part by D-1158 and D-1166 (BLUEPRINT and TEST_LAB go in now) | D-1098, D-1158, D-1166 | 9 |
| 34 | The design of each workspace is gathered into one document, with one checklist for each source | D-1257, D-1258, D-1259, D-1260, D-1262 | header |

## 12. Planned or waiting

| # | Item | Waits for | Source |
|---|---|---|---|
| 1 | The structure of the axes: the studies proposed merging family and what it shows, reading the data pattern from the recipe, banding the sample size, a "what my table looks like" axis; D-0892 gives the choice to the panels; the archive marks GALLERY-AXES-STUDY-1 and GALLERY-CHART-TYPE-1 done (`707a564a`) but the spec still has the five axes and no Chart type words: no record says what the panels chose | a builder with the two panels, then the spec text (D-0398, D-0399, D-0402), then the pictures one by one with her yes | D-0892, D-0895; `studies_gallery_taxonomy.md`; `tasks.md:1062, 1072` |
| 2 | Chart type: the words and one value for each example, written in the spec, then in the 34 recipes; the geom filter lists all layers | item 1 | D-0398, D-0831; task GALLERY-CHART-TYPE-AXIS |
| 3 | The counting rules of the three checked tags and the new pattern values (count-only plots, dates, a number used as a category, three numbers and a category) are PROPOSED to Eve, then written in the spec, then built; then the advice table for her | a proposal for her reading | D-0402, D-0403; task GALLERY-TAG-CHECKS; the open rules are listed in `studies_gallery_verify.md` |
| 4 | The words of the taxonomy are generated: the spec to the cheatsheet, the documentation page and the help | D-0399; item 1 | task GALLERY-TAXONOMY-ONE-SOURCE |
| 5 | The hover or click mark of each filter term | item 4 (the same source) | D-0404; task GALLERY-FILTER-TERM-MEANINGS |
| 6 | The help that stays open beside the screen (a study, nothing built) | none named | D-0404 second study |
| 7 | The redraw automation of the pictures | the Gallery work nearly finished | D-0400; task GALLERY-PICTURE-REDRAW-AUTOMATION |
| 8 | The second verification of what is not corrected, and the sources for the claims not yet sourced (section 6) | a builder with the statistician | D-0732, D-0693; task GALLERY-VERIFY-ALL-34 |
| 9 | The texts that changed are read by Eve | her time | D-1174; task GALLERY-TEXTS-SHOW-EVE |
| 10 | The index file on a read-only folder: verify and add a test | active | D-0834; task GALLERY-INDEX-FILE-TEST-1 |
| 11 | Keyword search | the recipe spec gives `keywords` its place | task RESEARCH-HELP-1 |
| 12 | The right panel "Gallery Explorer": its real content | no decision | ADR-057 point 4; UX-GALLEXP-1 |
| 13 | GALLERY-LEFTOVERS-1: the rule files list a removed button id and `exporter.py` (rule files: Eve's yes), the GitHub address from the deployment, unused imports | Eve's yes on the rule files | `tasks.md:918` |
| 14 | The Gallery UML actualised from this page (GALLERY-STUDY part b needs StarUML running); the C4 diagram is crowded | StarUML | `tasks.md:1283, 371` |
| 15 | A bundle for the choropleth (MAP-A-GALLERY-1); map and flow chart types (GALLERY-MAP, GALLERY-FLOW, deferred) | the map and layout work | `tasks.md:429-433` |
| 16 | The choice of the plot engine in the Gallery; the engine-specific refactoring plan | open (D-0856; demo condition lifted, D-1293) | task ENGINE-REFACTOR-GALLERY-ENGINE-PLAN-1 |
| 17 | The records of section 14 are corrected (the rule file, the docs, the ADR log text, the old tasks, the UML wireframe) | the owners of those files (CONSOL-RULES-SPLIT, the user-book task) | section 14 |
| 18 | Contribution flow: a pre-filled issue, a guided form, a view of community examples | no decision | section 8 |
| 19 | D-0402 says the three tags "stay typed (not derived)"; the studies proposed reading the data pattern from the recipe. D-0402 stands until Eve says otherwise. The proposal goes to her with the counting rules of item 3, as a PROPOSAL, not as a question now | the proposal of item 3 | D-0402; `studies_gallery_taxonomy.md` |
| 20 | ORDER (for the coordinator, not a question for Eve): D-0401 wants each example written once, after the Chart type words and the counting rules; the review (`707a564a`) already rewrote the 34 recipes, texts and keys before the Chart type axis exists. The next rewrite (the Chart type values, the tag corrections of item 3, the second verification of item 8) should be ONE pass over the 34, after the Chart type words are in the spec: it waits for GALLERY-CHART-TYPE-AXIS (`tasks.md:1062`), GALLERY-TAXONOMY-ONE-SOURCE (`tasks.md:1063`), GALLERY-TAG-CHECKS (`tasks.md:1068`) and GALLERY-VERIFY-ALL-34 (`tasks.md:1065`); each picture and key is rewritten again then | items 1 to 4, 8 | D-0401 point 2 (the order is the coordinator's) |

## 13. Open for Eve

None open.

Where the earlier open points stand (each is settled by a later decision, or is a design choice inside her decisions, or goes to her reading; none is an inconsistency between decisions):

- **Who decides the axes and when.** D-0830 said "after the demo, she decides"; D-0892 (she, later) says the panels choose; D-0895 moves the timing before the demo (it names D-0830 only; D-0831 follows the axes decision). This is a revision, proposed as a mark (section 15 point 1), not a conflict. What the panels chose is not recorded (section 12 item 1): a task, not a question.
- **"Show her a draft table of the chart types before anything is written into recipes" (D-0398) against "the panels choose the chart types" (D-0892).** The same revision: D-0892 is later. Her sight of each changed picture stays (D-0934).
- **The tag counting rules.** D-0402 asks that they be proposed to her first; it is a pending proposal (section 12 item 3), not a choice between two decisions.
- **Whether an advice later becomes an error.** D-0403 says "not decided"; nothing is built; it waits for the first advice table.
- **The claims without a source, the invented data, ridgeline.** D-0693 requires sources (a task); the guidance texts say the data are invented (the review); `ridgeline_advanced` was renamed and kept (D-0900).
- **The ledger line "Asked, not decided" of the Gallery (old A07: M89, M94 D11/D12, "G-b": where the user reads why an example is left out; "one plain sentence is owed").** Settled by a later decision: D-0833 (2026-11-29, her "A Keep") keeps the line "N example(s) not shown, failed the check" under the filters, with the reason; built (section 5.5). Proposed mark 10: the entry is closed by D-0833. No question to Eve.
- **A copy button, "no tick = no filter", a duplicate-name rule, a picture key that includes `info`, the right panel's content, search scope, contribution flow.** Agent design or parked items inside her decisions (D-0046, D-0368, D-0397, D-0400, D-0796, D-0937, ADR-093); each changes no result; PROVISIONAL.

## 14. Built differs

| # | Where | Decided or documented | Built or found |
|---|---|---|---|
| 1 | The geom axis | all geom and stat layers, a filter name that says so (D-0398 point 1) | the first layer only: `libs/viz_gallery/src/viz_gallery/taxonomy.py:33`; ADR-063, `rules_gallery_standards.md` sections 2 and 2e, `TAXONOMY_CHEATSHEET.md` and `recipe_format_spec.md` section 9 say "first layer" |
| 2 | The Chart type axis | a typed axis in the spec and in the 34 recipes (D-0398) | none: `recipe_spec.yaml:342` lists five axes; no `chart_type` in code or recipes; `tasks.md:1062` open while `tasks_archive_2026_12.md:75` marks GALLERY-CHART-TYPE-1 done |
| 3 | The cheatsheet | generated from the spec, a test fails on a difference (D-0399) | written by hand (125 lines), no generator, no test; the rule file and ADR-063 still call it the single source |
| 4 | Names and headings | names take the words of the headings (D-0397) | 12 of the 34 names differ from their headings: bar_simple, boxplot_faceted, boxplot_simple, density_simple, heatmap_correlation, histogram_simple, lollipop_advanced, point_faceted, point_simple, tile_simple, violin_faceted, violin_simple (index `registry.name` against the first line of `example_meta.md`, read 2026-12-12); `tasks.md:1061` open |
| 5 | The hover mark of the filter terms | D-0404 | no mark in `gallery_viewer.py`; the help line of the filters and the help page are text only |
| 6 | The tag checks | D-0402, D-0403 | no pattern, sample size or difficulty check found: `recipe_format_spec.md` section 9 says "built state not checked"; the check judges the five typed words only (`libs/utils/src/utils/recipe_check.py:1395-1404`, GP02, GP03) and no list of geom names |
| 7 | The key to `info` | the key is rewritten, pixels stay (D-0989) | the key hashes the whole recipe file (`picture_key.py:58`), so every `info` edit makes a picture not current until the key is rewritten |
| 8 | The left-out line | "N example(s) not shown, failed the check" with the reason (D-0833) | the line names the folder (`name` of `rejected`, `gallery_listing.py:55`), not the example's name; a name that differs from its folder shows the folder |
| 9 | The second axis list | the spec is the one source of the words (D-0399, DEC47) | `FILTER_AXES` at `app/modules/gallery_listing.py:85` (read by the Apply, `gallery_handlers.py:267`) is a hand copy of the six axes; the panels read the spec |
| 10 | The GitHub address | from the deployment (task GALLERY-LEFTOVERS-1 (c)) | the constant `_GITHUB_REPO_URL` at `app/handlers/home_theater.py:116` (the task text says `:68`) |
| 11 | `rules_gallery_standards.md` | `info` holds five keys (GP08), a bundle of six files, the strip generated | section 2 intro says `info` holds `label`; section 1 says "Triplet ... exactly" and lists six files; section 2e says first layer (the terms of D-0903 are in the rule file and the cheatsheet) |
| 12 | `docs/user_guide/viz_gallery.qmd`, `docs/appendix/viz_factory_components.qmd` 479-532, `libs/viz_gallery/README.md` | the current bundle and scripts | "four files", "all six fields in the `info` block", the scripts `generate_previews.py` and `refresh_gallery.py` in a folder `assets/` of the library (neither exists there; the scripts are `assets/scripts/gallery_previews.py` and `assets/scripts/refresh_gallery.py` at the project root), "open a PR" |
| 13 | ADR-037 | the script `assets/scripts/refresh_gallery.py`, the class `GalleryManager` | the ADR names `refresh_gallery.py` in the library's own `assets/` folder and `GalleryIndexer`; ADR-028's mandatory files (`recipe_manifest.yaml`, `LICENSE.md`, `README.md`) are not in any bundle <!-- audit:allow-old-word --> |
| 14 | `assets/gallery_data/example_template.md` | the strip with six values (ADR-061, ADR-063) | 41 lines with three tags |
| 15 | `ui_panel_map_current.md` VIEW 4 | the screen as built | the wireframe still shows "select + clone btn" and a "Steps" panel |
| 16 | `rules_ui_dashboard.md` section 2 | the left panels are `notification_log`, `gallery_info`, `gallery_main` | names `gallery_search` as the one panel (`app_features_scoping_guide.md` row 14 lists it) |
| 17 | `current_limits.md:61` | merged in `707a564a` (`d17e28a4`) | says "built on branch `task/gallery-review`, not merged" |
| 18 | `rules_app_structure.md:50` | `exporter.py` does not exist (removed 2026-11-14) | the directory map lists `SubmissionExporter (exporter.py)` |
| 19 | The task lines | GALLERY-STUDY, GALLERY-NAMES-HEADINGS, GALLERY-TAXONOMY-REVIEW and NAME-FIELDS-PURPOSE-TABLE "wait for her reading" (`tasks.md:1060-1075`) | stale against D-0892, D-0895, D-0397 and the names pass; the first status note of `tasks.md:782` says "IN REVIEW, not merged" |
| 20 | The ledger line D-0379 | the button exists (`gallery_viewer.py:148`) | the status of D-0379 reads "DECIDED, not built" |
| 21 | `docs/UML/risks_and_technical_debt.md:48` | the modal is gone (D-0046) | the row on `submission_modal_ui` stays (named by the check of 2026-11-18) |
| 22 | The strip of `example_meta.md` | "built from `taxonomy`" (DEC48) | stored in each file, written at submission and checked by test (section 2.2): CONFIRM that "generated" means written by the tool, not by hand |
| 23 | `current_limits.md:114` (HOME's) | a typed value in the add-row form is kept after a visit (D-0993) | the line says it is not kept: reported to HOME's page, not Gallery's |
| 24 | `libs/viz_gallery/tests/debug_gallery_ui_logic.py` | a test that can fail | asserts nothing (1 test). (An assertion in `test_gallery_texts_and_links.py` that could not fail was fixed by `1868565f`, 2026-11-18: not a finding) |

## 15. Proposed ledger marks (not made here)

NEW lines naming the old numbers; the ledger is edited by its owner only.

| # | Mark | Old numbers |
|---|---|---|
| 1 | The "after the demo" timing of the Gallery axes study is replaced by "before the demo" (D-0895 names D-0830 only); the demo is past and the work is open (section 12 items 1, 2); who chooses is D-0892. D-0831 (the Chart type words after the axes decision) stays; the axes decision is now D-0892 (CONFIRM) | D-0830 (D-0831 read with D-0892: CONFIRM) |
| 2 | CONFIRM (the builder's reading; D-0892's relation names only D-0830): "Show Eve a draft table of the chart-type words before anything is written into recipes" is replaced in part by D-0892 (the panels choose the axes and chart types); her sight of each changed picture stays (D-0934) | D-0398 point 3 and its "not decided" |
| 3 | The design of the GALLERY user space lives in `.claude/design/spaces/GALLERY.md`; ADRs 025, 028, 033, 035, 037, 038, 057, 061, 063 and 093 are carried in sections 1, 2, 3 and 5 and the ADR log may drop their Gallery text (D-1259) | ADR-025, 028, 033, 035, 037, 038, 057, 061, 063, 093 |
| 4 | ADR-061's strip of three tags and ADR-063's "first layer" and "six fields in `info`" are replaced by D-0039 (DEC47), D-0398 and the spec; the strip in the file has six values | ADR-061, ADR-063 |
| 5 | The status of D-0379 is "DECIDED, built" (the button `gallery_clear_ticks` exists) | D-0379 |
| 6 | The status of D-0387 is "DECIDED, built" (`taxonomy.py` `example_name`; the code no longer reads `info.label`) | D-0387 |
| 7 | D-0397 point 1 is DECIDED and NOT built: 12 names still differ from their headings | D-0397 |
| 8 | The pictures: D-0732 is an order (corrections first, then a second verification), D-0895 a review in dev after the merge (the coordinator's reading: "applied and merged ... any picture can be reverted"), D-0900 her blanket keep of the 34 as done, D-0934 the later rule (one by one, her yes per example). No yes per example is recorded for the merged pictures | D-0732, D-0895, D-0900, D-0934 |
| 9 | The records of GALLERY-AXES-STUDY-1 and GALLERY-CHART-TYPE-1 (archived "DONE") say what was done: tags and labels of the five axes were chosen and two tag values added (D-0903); the structure of the axes and the Chart type were not built | `tasks_archive_2026_12.md:74-75` |
| 10 | The entry of "Asked, not decided" (old A07, M89/M94 D11/D12, Gallery G-b: where the user reads why an example is left out) is closed by D-0833 | old A07, D-0833 |

## 16. Sources consolidated

| Source | Checklist (`.claude/design/consolidation/gallery/`) |
|---|---|
| `.claude/design/spaces/GALLERY.md` of 2026-11-08 (old text) | `GALLERY.md.md` |
| `.claude/rules/rules_gallery_standards.md` | `rules_gallery_standards.md.md` |
| `.claude/rules/rules_ui_dashboard.md` (Gallery parts) | `rules_ui_dashboard.md.md` |
| `.claude/rules/ui_implementation_contract.md` (Gallery parts) | `ui_implementation_contract.md.md` |
| `assets/gallery_data/TAXONOMY_CHEATSHEET.md` | `TAXONOMY_CHEATSHEET.md.md` |
| ADR-025, 028, 033, 035, 037, 038, 052, 056, 057, 061, 063, 071, 073, 093 | `architecture_decisions.md.md` |
| `docs/user_guide/viz_gallery.qmd`, `app/src/help/gallery.md`, `libs/viz_gallery/README.md`, the Gallery lines of other user-book pages | `docs_pages.md` |
| the inventory `tmpAI/reports/design_inventory_B_bp_gallery_testlab.md` (section Gallery) | `design_inventory.md` |
| the GALLERY task lines of `.claude/tasks/tasks.md` and the archive | `tasks.md.md` |
| the Gallery lines of `developer_workflow.md`, `functionality_dependency_map.md`, `ui_panel_map_current.md`, `current_limits.md`, `app_features_scoping_guide.md`, `uml_model_plan.md`, `plot_config_cascade.md`, `recipe_format_spec.md`, `home_guardrails.md`, `session_register.md` | `design_and_contract_pointers.md` |
| the code, the scripts and the tests of the Gallery | `code_scripts_tests_as_built.md` |
| `.claude/design/decisions_2026-11-14/rule_file_proposals/rules_gallery_standards.md.proposal.md` | `rule_file_proposal_rules_gallery_standards.md` |
| the study `.claude/design/studies/scratch_records_2026-11/panel/gallery_study/` (9 files) and `status_2026-11/QUESTIONS_GALLERY_2026-11-26.md` | `studies_gallery_study.md`, `studies_questions_gallery_2026-11-26.md` |
| `.../panel/gallery_taxonomy/` | `studies_gallery_taxonomy.md` |
| `.../panel/gallery_check/` | `studies_gallery_check.md` |
| `.../panel/gallery_verify/` | `studies_gallery_verify.md` |
| `.claude/design/outdated/recipe_format_gallery_options_2026-11-13.md` | `outdated_recipe_format_gallery_options.md` |
| `.claude/design/decisions_2026-11-14/briefs/brief_joins_gallery.md` and its scratch copy | `brief_joins_gallery.md` |

Files that only mention the Gallery and are not Gallery design: `exploration/2026-11-17_*` and `2026-11-18_step_split_wide_design.md` (the engine and the recipe forms; the call sites `gallery_examples.py:119`), `feature_extension/` (the R backend, the maps; a tree image "returned to the gallery/home theater"), `blueprint_revision/` (a Gallery text copied by hand starts a recipe).

## 17. Not in this page

- Recipe format, the profile `gallery`, GP01 to GP08, the spec data file: `.claude/design/recipe_format_spec.md` section 9.
- The draw of a plot, the cascade, seeds: `.claude/design/plot_config_cascade.md`, `rules_viz_factory.md`.
- The deployment, the flag cascade, the sidebar slot lists, the folders: `.claude/design/app_features_scoping_guide.md`.
- HOME's Info panel and the return to HOME: `.claude/design/spaces/HOME.md`.
- The how-to of the Gallery for a user: the user book (`docs/`), which follows this design (D-1260).
- The rules a builder follows for a bundle: `.claude/rules/rules_gallery_standards.md` (CONSOL-RULES-SPLIT).

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `ui_implementation_contract.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- who finds an old reference to gallery_source/developer_raw_yaml-from-G (rules line 614): `gallery_source`
- The transplanted node carried a gallery_source metadata field: {galler (rules line 619): `gallery_source`, `{gallery_id, gallery_yaml_hash}`

**From `rules_gallery_standards.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- The Gallery shows them in the Info panel of its left sidebar, the same (rules line 67): `assets/scripts/gallery_add_info.py`
