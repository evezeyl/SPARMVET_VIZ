# HOME

The one design document of the user space HOME (D-1257, D-1260). It replaces the earlier text of this file in place (D-0605); the old text is in git. Every element the user sees and does in HOME is here. The checklists that show where each source went are in `.claude/design/consolidation/home/`.

Shared topics have their own document, and HOME only says what it shows of them:

| Topic | Document |
|---|---|
| Sessions: the register, the sandbox folder, Restore, the zip, growth | `.claude/design/session_register.md` |
| The export bundle: files, keys, audit recipe, import of a bundle | `.claude/design/export_specification.md` |
| Recipe keys and checks | `.claude/design/recipe_format_spec.md` |
| Guardrails (what protects the user, where, the test) | `.claude/design/home_guardrails.md` (its own page, D-0696) |
| What the app cannot do today | `.claude/design/current_limits.md` |
| Colours, sizes, buttons | `.claude/rules/rules_css_style_spec.md` (a rule file); the looks of single screens: `.claude/design/screen_looks.md` |
| Shiny wiring rules R1 to R4, the rule for result lines (rules for agents) | `.claude/rules/ui_implementation_contract.md` section 14 and "Result lines of the panels"; the reactive state object and its dependency graph are in the section "Code names and carried statements from the rules files (D-1260)" of this page |

The data engine (tiers, keys, the opening build), the plot engine, data matching and the app features documents come later. Until then, this page says what HOME shows; the engine detail is listed in the checklists as "belongs to <document>".

## 0. Words and tags

**Tags.** DECIDED: a ledger line taken by Eve, cited by its D-number; a later line that replaces or refines an earlier one wins. PROVISIONAL: the sources mark the words, names or values as provisional; Eve may change them. "Built" or "not built" is written only where a source states it. "Built differs" names a place where the sources disagree on the built state. Eve's words are not quoted.

**Words** (use these; the old words are retired, D-0646, D-0662):

| Say | Meaning | Do not say |
|---|---|---|
| Data analysis template | A recipe as the deployment lists it. HOME runs a session's own copy of it (D-0954, D-0955) | |
| Entity, key, attribute | The unit an id identifies (a sample, a site), the column that identifies it (it repeats in long tables), a descriptive column. Data-agnostic: "sample" is only an example (D-0512) | |
| T1, named T2, named T3 | The places of a table: T1 is the table after its tier 1 steps; a named T2 is a table the recipe makes from it with its own steps; a named T3 reads a named T2 and has steps of its own. The recipe names each T2 and T3 (`ui_label` is required) and a table may have several (D-1426, D-1451) | tier 3 of a plot |
| The figure of a plot | The picture. A plot entry holds no steps: it reads one place with `from:` (a T1, a named T2 or a named T3). No step is written at a figure (D-1426) | Result data (T3) as a place, plot data |
| The table the plot reads | The place its `from:` names (D-1425, D-0646) | the plot's table |
| Place | Where an audit step is written: the T1 of a table, a named T2, or a named T3 (D-0662, D-1466) | scope by plot ("This plot only", "All plots") |
| Steps for this plot | A place the audit makes beside a named T3 that other plots also read, so that a step meant for one plot reaches that plot only. Only an audit step makes it, never the recipe maker (D-1612) | |
| Places chosen; what the step reaches | The places the user picks in "Path of the data"; what is built from them, shown as information (D-0662) | |
| Exploration filter | A filter that changes only the table viewed; never saved, never exported (D-0327) | preview filter that changes a plot |
| Audit step, trial | A step added with a reason; a step being tried (D-0837) | My view (gone, D-0179) |
| Original, audited, trial | The three states of a table or figure (D-0806) | |
| Lineage | The path of the data through the tiers to the results, back and forth (D-0540) | |

The tiers are a way to do each logical step once: shared steps sit early, and plots branch later (D-0539). The tier rules themselves belong to the data engine document.

**Words a user reads** (D-1701, D-1703; DECIDED, not built as a sweep of all texts): no decision number (D-...) stands in a message or a page a user reads (they stay in code comments and in the 'Where:' lines); the recipe TEMPLATE is what the user chooses from the list when making a session, the RECIPE is the session's own copy, and a text that could be unclear says which one it means.

## 1. What HOME is for

1. HOME is where the user runs predefined, repeatable analyses and gets publication-ready results. A data analysis template defines the analysis. HOME runs it, lets the user look at the data, and, in Audit mode, change what is shown with a recorded reason.
2. Identity: a HOME user produces results from a pipeline and can show exactly what was done to the data behind each figure.
3. The other user spaces serve HOME: BLUEPRINT builds recipes, TEST_LAB prepares data, GALLERY gives examples (D-0048).
4. HOME's goal is audits that are clear, scientifically correct, reproducible and transparent (D-0528). The software informs and warns, and the user decides; only technical problems block (D-0015, D-0201, D-0531, D-0543, D-0544). It warns only when there is a problem (D-0149).
5. Same data, same template and same steps give the same tables and the same figure. What the user sees is what the export holds (ADR-090; D-0005).

**What HOME does not do.**

- HOME does not build or edit templates or plot specifications. In Audit mode it adds filter and drop steps to a copy of the recipe; the original is never touched (D-0102, D-0120, D-0143). Small aesthetic audit changes on the plot are deferred (D-0145).
- An audit step changes data before the plot; a plot holds no steps of its own to change (D-0120, D-0662, D-1426).
- HOME does not clean data. It never changes an id; the recipe's own `strip` may trim spaces at the ends of an id, and the app is to warn about every kind of look-alike id that the shared check finds, with a pointer to TEST_LAB (D-0593 to D-0596, D-0946, D-0996, D-1178 as replaced in part by D-1287; built, section 19). Cleaning lives in TEST_LAB (D-0596).
- HOME does not generate test data (TEST_LAB) or browse examples (GALLERY). There is no in-app handoff between user spaces: what moves between them moves as a file (a template, an export, a session zip), and GALLERY hands nothing into HOME (D-0008, ADR-093; `developer_workflow.md` section 7).
- HOME shows no raw code: an audit step is a named action, never formula text built from user values (D-0023).
- Typing is kept to a minimum: the reason is the one thing the user must type; selectors built from the data are preferred (D-0116, D-0134).

## 2. The screen

**The frame.** Three columns: the left panel (`#nav_sidebar`), the centre (the theater), the right panel (`#audit_sidebar`). All four user spaces share it (D-0375, D-0381).

| Part | What it holds in HOME |
|---|---|
| Banner (top) | The deployment banner: logo, name (`ui_label`), one line of description, from the deployment file (D-0410, D-0474, D-0482) |
| Left panel | Navigation pills (HOME, BLUEPRINT, TEST_LAB, GALLERY), the line "?Recipe" and "?Recipe guide" (the recipe and its guide, section 3; item 639), then an accordion of panels from the slot list of the app features file (section 22): Info, Deployment info, Data analysis templates, Filters, Data Import, Export, Session, Alerts (D-0011; ADR-073; HOME's own lines only, D-1412) |
| Centre | The mode row (Audit only with the audit flag), the notices above the theater, the plots area, the data area with "Table to view" and the data preview |
| Right panel | The guide or the recipe while it is open (section 3), in both modes; Pipeline Audit (section 13), only with the audit flag |

**Info panel.** One renderer draws the Info of the open recipe in HOME and of the example in GALLERY (`app/modules/info_view.py`; the lines come from `data_analysis_recipe_info.info_lines`): every key of `info` as written, nested ones indented. GALLERY also shows addresses as links and renames two labels; HOME does neither (D-0902, D-0917; `GALLERY.md`).

**Widths** (D-0375, D-0382, D-0384, D-0386; built, values PROVISIONAL). The centre gets at least half of the window, about two thirds where possible. The left panel defaults to 17 % of the window (190 to 340 px), the right panel to 15 % (170 to 340 px). The user drags a handle to change a width; the width is kept in the browser as a share of the window; a double click resets it. The values live in one place (`app/modules/frame_widths.py`). Look: `rules_css_style_spec.md` section 12.

**The right panel and the mode** (D-0375, D-0377, D-0383, D-0385, D-0991; built). Closed in Exploration; the user may open it by hand, and it is empty there. It opens when Audit mode is entered and closes when Audit mode is left; while the guide of the recipe is open it stays open in both modes (D-1655, `frame_widths.right_panel_open`). After a visit to another user space it follows the mode again; a hand choice is not kept (D-0991).

**The recipe banner.** The recipe's `info.ui_label` (the file name when the recipe has none) is shown in the mode row; nothing else of `info` is read there. `branding.show_recipe_name: false` in the deployment hides it (D-0410, D-0470, D-0474, D-0482).

**Accordions in the centre** (ADR-043; built). The plots and the data preview are in two accordions, both open by default. The user folds them; the fold is kept across tab changes and across a visit to another user space (section 21). The fold of a plot belongs to its recipe, its plot and its mode: Exploration and Audit mode each keep their own (PROVISIONAL).

**Positive inclusion** (ADR-071). A feature that is off is absent, never greyed. The design is the same in every configuration; the app features file only switches functions on or off. A side panel whose slot list is `visible: false`, or whose panels are all switched off, is left out of the page and the centre takes its width (ADR-073 rule 5).

**Folding a side panel** (ADR-062; built). Each side panel has the bslib toggle at its edge; the app only makes it smaller and keeps it above the content. The right panel's toggle has a strip of its own at the top of the panel (`rules_css_style_spec.md` section 12).

**Names of the parts in the page** (built; the full list of selectors: `ui_panel_map_current.md`, which stays the reference for tests).

| Part | Selector |
|---|---|
| Deployment banner | `.sparmvet-banner` |
| Mode row (recipe title and mode control) | `.view-title-banner.spv-mode-row` |
| Header strip ("Table to view") | `.theater-header-strip` |
| Navigation pills | `#nav_sidebar .flex-column > .bg-white` |
| Left panel, right panel | `#nav_sidebar`, `#audit_sidebar` |
| Centre | `.central-theater` |
| Group tabs (Exploration) | `#home_groups_nav` |
| Data preview accordion | `#acc_home_data` |
| Recipe steps and audit steps in the right panel | `.audit-node-tier2`, `.audit-node-tier3` |

## 3. Choosing a data analysis template and opening it

**The list** (D-0955, D-1016; built). The left panel "Data analysis templates" lists the templates that passed the structure check. Its first entry is always the empty choice ("Choose a data analysis template"); the user can go back to it at any time (D-0765). With no template chosen, the centre says "No data analysis template is chosen yet. Choose one in the list 'Data analysis template' on the left." When no template passed, it says so and points to BLUEPRINT or TEST_LAB where the deployment has them (D-0741). The words are PROVISIONAL.

**A template with a bug is not in the list** (D-0766, D-0760 to D-0768, which refine D-0009 and D-0184; ADR-107; built). Its structure is checked once at start. A template whose structure check fails (a missing included file, a YAML error, a name too long for the Windows path budget with room for the audit suffix, D-1120, D-1126) is listed beneath the selector with its reason and the contact (`info.contact`, else the deployment's contact, else none; D-0079). New template files need a restart; BLUEPRINT and a change of user space recheck changed files. When a recheck drops the template that is open, the selector moves to the first available template with a notice (built, ADR-104 `follow_gate`); whether it should go to the empty choice instead is deferred by Eve to the BLUEPRINT design (D-0846; see Open for Eve, point 3). Testing a template before production is a task to study (D-0761, ADR-094 point 7); this gate does not replace it.

**A default named by the deployment that has a bug** (D-0767; built). With the selector visible, HOME opens on the empty choice and shows the named template's error. With the selector hidden, the app does not start and names the problems and the contact.

**Choosing a template loads nothing by itself** (D-1057, D-1058; built). When sessions of the template exist, HOME lists them ("Sessions of this template"): continue a session on its data, or start a new, empty session with data the user chooses (also the same data: the earlier session stays). It never opens one by itself. A session is one template content plus one set of main data (D-1062); several sessions can share them. The session rules are in `session_register.md` sections 5.2 and 9.

With several stored sessions on the data, HOME shows only "Choose a session" and its sentence (words PROVISIONAL) until the user chooses, and prepares nothing in the meantime (`session_register.md`, "Waiting for the choice of a session").

**No advice of the recipe checker in HOME** (Eve, 2026-12-23; built). Advice about a recipe belongs in BLUEPRINT: HOME shows none under the recipe choice, for any advice code. Refused recipes, "Warnings about the data", the notice that another recipe was opened and everything that blocks stay. So a user of HOME does not see, for example, that a join does not read a table's own tier 2 (S12) or that the app chose another marker name (E06): the recipe author corrects it or explains it in the guide of the recipe. BLUEPRINT shows every advice (Alerts lines, the "i" marks) with one line that says HOME does not (PROVISIONAL words; `app/tests/test_checker_advice_visible.py`).

**The data is checked when the user chooses** (D-0760, D-0763, D-0764, D-0768, D-0184; built). There is no check of the data at start and no periodic check. A template is never removed from the list because of its data.

| Case | What HOME shows |
|---|---|
| A file is missing | The table and the missing file are named; nothing is built; the user provides the file (Data Import, or where the recipe expects it) and chooses again (D-0764) |
| A file is wrong (a column missing, a value that does not take its type, a step that cannot run on it) | The FILE is refused, named with its table, the engine's reason and pointers (check it against the declared columns and types; ask the contact) (D-0763) |
| A table cannot be read because of the machine or of the app, not of its file (no right, no space, no memory, a fault in the app's code) | NOT called a wrong file (D-1687; built, words PROVISIONAL): one line "A file or the machine failed, not your recipe" (or "Fault in the app, not in your recipe"), the table, the detail and the suggestion to check the files and reload; the same in Data Import ("not because of the file itself"). `app/shared/failure_kind.py` `fault_owner` decides; the problem kinds are `machine_fault` and `app_fault`. A missing file stays missing, and a file refused for its content stays wrong. Test: `app/tests/test_wrong_file_kind.py` |
| A table with no rows | Valid, with a plain warning beneath the selector (D-0745, D-0970) |
| A metadata file with a repeated id | The file is refused, each id named with its lines (D-0775, D-0828, D-0888) |
| A row with fewer fields than the header | The file is refused as damaged, with the line number (D-0965) |
| A file that is not UTF-8 | Refused, the encoding named; where TEST_LAB is offered, "Test Lab converts it to UTF-8" (D-1177, D-1190) |

A recipe bug and a file problem cannot yet be told apart in every case: a step that cannot run on the data is told as a problem of the file (D-0765; `current_limits.md`).

**Example data** (D-1022, D-1057, D-0967; built, words PROVISIONAL). A template may list example files in `<template id>.data.yaml`. Before the first run on them HOME asks above the theater: "This session uses example data from the template. It is not your own data. Replace it or continue." with one line per table and two buttons. Nothing is built before the answer. "Continue" copies the listed files into the session; "Replace it" opens Data Import. Where the user's own data files AND metadata cannot both be uploaded, only "Continue" is offered, and the sentence ends "Choose Continue to use it." with one line saying why. The rules: `session_register.md` section 5.4.

**Pipeline data** (D-0974, D-1007, D-1049; built, words PROVISIONAL). In a deployment that names a pipeline data file, HOME copies the listed files into the session without a question. All or none: if anything is wrong, nothing is imported and the theater says why. No example data is offered there. The rules: `session_register.md` section 5.5.

**The template copy line** (D-0954, D-1032; built). A line above the plots always says that the session runs on its copy of the template and the day it was taken. There is no button.

**A changed template** (D-0954, D-0958, D-0979, D-1060, D-1061; built, words PROVISIONAL). When the template's content differs from the session's copy (a comment-only edit does not count), HOME shows one amber notice above the theater before anything is built from the changed template: the template's name, the day its files changed, the parts that differ, and two buttons, "Keep my copy" and "Start a new session on the new template". There is no update button (D-0958). The new session keeps the old one unchanged and listed (D-1061, which replaces the delete part of D-1028). Rules: `session_register.md` section 4.1.

**The opening build** (D-0326, D-0334, D-0335, D-0336, D-0343, D-0363, D-0372, D-1002; built). When a template opens, HOME builds and stores every table and draws every plot once as the proof that it draws. The first opening shows a progress line in plain words ("tables 12 of 24, plots 5 of 17"). While a template opens, the screen does not keep the previous one (D-0372; built, `app/handlers/opening_handlers.py`, although the ledger line still says not built). The session's copy is checked at every opening (D-1002).

- A plot that receives more than 1,000,000 rows gives a plain warning; nothing is refused (D-0336, D-0363).
- A table that cannot be built or a plot that cannot be drawn does not refuse the template. A notice names it and the reason, says it may be a problem of the data file, and stays on the page above the theater; the plot shows its own error in its place (D-0766; ADR-107). Every independent fault is one line with its place and table; for each failed place ONE more line says which places and plots below it were not checked, and a fault below a failed place is not told (FROM-HOME-FIX, words PROVISIONAL; `app/shared/opening_build.py`).
- The toast "loaded" is shown only after an opening that found nothing.
- What is built and how it is stored belongs to the data engine document.

### The guide of the recipe

Decided in D-1634, D-1635, D-1637 to D-1639, D-1655 to D-1663, D-1668 and D-0084; built 2026-12-20 (RECIPE-GUIDE-BUILD). Every word on the screen and the layout are PROVISIONAL.

**The need.** A user who chooses a filter must first know what the recipe already did, and at which place. The recipe holds the steps; only its author can say what they are for.

**The file.** `<recipe id>_guide.md`, beside the recipe, found by its name alone (D-1634). Nothing in the recipe names it. The author writes it; the app writes no guide, changes none and adds no line to one (D-1663, D-1660). Its form (`libs/utils/src/utils/recipe_guide.py`):

| Part | Rule |
|---|---|
| First line | `Written for recipe version: 1.8`, typed by the author: the text of `info.version` of the recipe (D-1663, D-1537) |
| First sentence | Fixed: "This guide describes the recipe as its author wrote it. It does not describe the steps you add in Audit mode. You choose those steps, and you are responsible for them." (D-1660, D-1663) |
| Two layers (items 692 to 694; built, words PROVISIONAL) | The **quick guide** comes first and is enough by itself, at most 600 words without the version line: "The question this recipe answers", "Do not do", "Do", the fixed warning `OTHER_USES_WARNING`, "What each figure counts", "Where to read more". The **details** are optional, under the heading "Details"; what was tried stands only there |
| Headings (D-1661) | A guide with "Do" or "Do not do" owes "The question this recipe answers" only. A guide with neither is an older one and owes "The question this recipe answers"; "The data it expects"; "The steps and places, and what happens there"; "What each figure shows and does not show" (optional) |
| Reasons | A threshold or a choice the recipe gives no reason for is written "no justification given"; a reason is never invented (D-1659) |

The example is `testing/recipes/1_test_data_ST22_dummy_guide.md`. **Acceptance test (D-1661):** from the guide and the map "Path of the data", a user understands what is done and chooses filters at the right place.

**Where the user reads it.**

- Two buttons stand side by side on a line of their own wherever a recipe is in use (item 639, it changes the name of D-1658): "?Recipe" opens the recipe itself to read, "?Recipe guide" its guide. In HOME the line is at the top of the left panel, above Info, in both modes, visible also when Info is folded; a second copy stands at the top of the centre column and the style sheet shows it only while the left panel is folded (PROVISIONAL, the builder's way to keep it there). The line exists only while a recipe is chosen.
- **The recipe to read** ("?Recipe") is in the same accordion panel ("Recipe"), window and pop-up as the guide; one page at a time, the button pressed last. It is the text of the copy the view runs (before the question about the example data is answered: the template as read), with the included files in their places; their `#` comment lines are kept (item 667), shown where they stand in another colour and in italics, a long one in a closed fold; a session made before says that its copy holds none. It is shown as text only, by the one element `app/shared/recipe_text_view.py` (also BLUEPRINT's "Recipe text" and GALLERY's "YAML Example"). A folder of the computer that runs the app (the home folder or the folder the app runs in) written in it is shown as words, and the page says so. In Audit mode the page says that the audit steps are not in it and where they are. BLUEPRINT shows "?Recipe" only (it opens the tab "Recipe text"); GALLERY shows the recipe and its guidance already; TEST_LAB has no recipe in use.
- "?Recipe guide" opens the guide in the right panel, in both modes (D-1655): above what Audit mode shows there, at most 45 % of the window high. The guide is ONE accordion panel there, "Recipe guide" (Eve, 2026-12-21, item 302: both the guide and the audit panel stay in view, the user folds and unfolds the guide as the work needs): shown unfolded when the button asks for it (PROVISIONAL); a fold the user makes is kept over a redraw (a change of recipe or mode) and over a visit to another user space (the state is held by `recipe_guide_handlers.py`, the output is on the list `home_return.RETURN_OUTPUTS`); the button asks again, it is shown unfolded. "Open larger" shows the same page in a movable window that does not block the page (D-1720; built): a browser `dialog` in the page shell opened with `show()`, dragged by its title bar (the arrow keys on the title bar move it), Escape closes it, the focus goes in and comes back to the button, it goes when the user leaves HOME, and under about 900 px the button is not offered (the folding panel is the way); own script `app/src/www/guide_window.js`, no library (ADR-071); its text is the output `recipe_guide_window_ui`, drawn although the window is hidden (`suspend_when_hidden=False`); "Close" removes the guide from the panel (a fold only hides the text). In a setup with no right panel each button opens its page as a pop-up (a modal).
- **The two layers on the page** (items 692, 693; built): the quick guide is open and the details are one closed fold ("Details: ..."). The guide is split only at a heading "Details" (level 1 or 2) that comes after a heading "Do not do"; any other guide is shown as one text, so nothing is folded away that its author did not mean as details. When a sentence framed for BLUEPRINT stands in the details, the fold is open. The export writes the guide file as it is; the report names it and does not print it (D-1694).
- The page holds, in this order: what the app has to say about the guide, the author's text, and "The places and steps, read from the recipe": every place and plot with what it reads, its `why`, its steps and their `comment`, as the recipe writes them (D-1637, D-1638). That list is folded when there is a guide and open when there is none.
- The `why` of one place is also in the text area of "Path of the data" (section 9).
- The guide can be read before the question about the example data is answered: nothing is opened for it.

**What HOME says, and never refuses** (D-1656, D-1657, D-1661). One line under the buttons ("This recipe has no guide: its author wrote no overall explanation of it.", "There is 1 note about this guide."), and the sentence on the page (for a missing guide also why a guide matters, item 631), for: no guide; a guide that cannot be read (not UTF-8, empty, longer than the size limit, a link that leaves the recipe's folder); a version that is missing or is not the recipe's (the labels are free text: the app says that they differ, never which is newer; the steps are not compared, D-1657); the fixed sentence missing (the notice gives it); the warning missing from a quick guide (the notice gives it); a heading that is missing or empty. A version label is cut at 80 characters where it is told; when the recipe writes its version as a number (YAML reads `1.10` as 1.1) a sentence asks the recipe maker to write it between quotes, and 1.1 and 1.10 are not made equal. A session register whose record of the guide is not what the app writes is told in one sentence; a session whose guide was too long to copy says that it was not copied and why. In an export a fault of the guide never stops the export: the bundle is written without the guide and README, report and notice say so (a fault of the machine is still raised). A link of the guide to another file is shown as its text; a `//host` link opens in a new tab.

**A guide is text from somebody else.** It is shown through `app/shared/safe_markdown.py` only: nothing in it runs, HTML is shown as text, a picture is never loaded; one named by a web address is a link (D-1662; `home_guardrails.md` section 9).

**It travels with the recipe**, as the example-data file does (D-1634): into the session beside the copy of the template, so into every zip and through import and Restore (`session_register.md` section 4.2); into the export bundle beside the audit steps (`export_specification.md` section 3); into and out of BLUEPRINT. A session that holds no guide shows the one the template has now and says so (D-1662). A Gallery example's guide is its `example_meta.md` (D-1662). BLUEPRINT says nothing about a missing guide (D-1657).

**The size limit** (D-1767, D-1768; built, key name and words PROVISIONAL). A guide longer than the limit is not shown; the sentence names the limit in force. The limit is 200 kB (1 kB = 1000 bytes), or `recipe_guide.max_kb` of the deployment file; a value that is not a number above 0 and at most 10000 (PROVISIONAL), or an unknown key in the block, stops the app at start. It holds in HOME, in the export and in BLUEPRINT.

**A guide with the old file name** (D-1763; built, words PROVISIONAL). A file `<recipe id>_readme.md` is not a second name: it is never opened and never converted. Where there is no guide under the new name, one line says that a guide with the old name is there and must be renamed: on the guide page of HOME (template or session), on BLUEPRINT's tab Guide and in its import and export notes, in the README and report of an export (which then holds no guide), and in the report of an import of a session or bundle. Where both files are there, the new one is shown and one line in the same places says that the file with the old name is not read.

## 4. The two modes and the header

**Two modes, exclusive** (D-0016, D-0179, D-0180, D-0310). Exploration is for looking. Audit mode is the only way to change data, a plot or an export (D-0016). There is no "My view" any more (D-0179).

**The mode row** (D-0852, D-0653, D-0655; D-0652 is the direction and is PROVISIONAL, to be confirmed as a whole; built, words PROVISIONAL). A row at the level of the recipe title: the title on the left, the control "Exploration | Audit" on the right, centred vertically, with two options of equal width and a tick in text on the open one. One caption line under it says what the open mode does. The control is a labelled radio group (keyboard arrows change it). Without the audit flag there is no control: the app is always in Exploration. Look: `screen_looks.md` section 13; its rules: `rules_css_style_spec.md` section 13.

**Defaults** (D-0365; built). HOME starts in Exploration with "Table to view" on T3. A restored session that holds audit steps opens in Audit mode.

**Switching mode clears the exploration filters** with a notice; the audit steps are kept (D-0361). Leaving Audit mode forgets the item shown and ends a trial (sections 10, 11).

**The page keeps its place on a switch (D-1488, D-1584; built, PROVISIONAL).** The centre column (`#main_layout_inner`) is what scrolls; the switch draws it again, so its old offset showed another part (measured: 500 px became 0). At the user's own change of the mode control the page (`app/src/www/scroll_keep.js`) records the block at the top of the view (mode row, lineage panel, plots, "Table to view" strip, step bar, data preview) and its distance from the top, and the offset of the left panel if it scrolls; until the server is idle and the page has stopped changing it puts that block at the same distance (within about 6 px); a block that the other mode does not have is replaced by the nearest one above it; the end of the page is never passed. A wheel, key or click of the user, or a change of user space, recipe or session, ends it at once; nothing is kept for later. The focus stays on the mode control. PROVISIONAL choices: the list of blocks, the 1 px slack for "the block at the top", and that the left panel keeps its pixel offset (no block).

**"Table to view"** is shown in Exploration only, below the plots area and just above the data preview (D-0310, D-0851, D-0860; built). It is hidden in Audit mode, where the item shown decides the table (section 10).

**Compare** is one switch above the plots, in Audit mode only (section 14).

## 5. Exploration

**The plots** (ADR-043; D-0019, D-0180, D-0327, D-0802; built). Group tabs come from the template's `analysis_groups`; each group has plot tabs. No tab is hard-coded. Each plot shows one version only: the figure, drawn from the table its `from:` names (T1, a named T2 or a named T3). There is no choice of plot version, and an exploration filter never changes a plot. Exploration keeps its own tab when the user comes back from Audit mode (D-0802).

> Reading of D-0019 ("Exploration has ONE plot"): one plot VERSION, the Result (D-0180: no button to select a plot version). Exploration keeps its own tabs (D-0802). The "tabs stay in Exploration" part of D-0657 is PROVISIONAL, not Eve's (D-0668); D-0657's own part is "no tabs in Audit mode". The lines agree; the mark "D-0019 refined by D-0180, D-0802" is in the list for the ledger batch (Open for Eve, end).

**"Table to view"** (D-0310, D-0311; built). The data choice of the open plot: Source, T1, and `T2: <name>` or `T3: <name>` for each named place on its path, and `T3` for the table the plot is drawn from. With a table picked in the Tables section (below), the choice applies to that table.

**A click while HOME draws the control again is kept** (built; `app/src/www/keep_click.js`). "Table to view", the list of source tables and "All rows" are drawn by the server with the choice it knew at that moment. Each click on one of them is counted and sent with it, and the drawn control says how many clicks the server had taken (`data-seen-click`). A draw that had not taken the last click gets that click before it is shown. A draw that had taken it is left as it is, so a choice the app makes (a table the new plot does not have) shows; a draw that no longer offers the clicked value is left too. Why in the page: these controls are drawn again when the open plot changes, because their choices change, so no output of their own can keep them unmounted. Tests: `app/tests/test_home_strip_click_browser.py`.

**A carried T3 on a picked table** (D-1699; built): when the carried choice is T3 ("T3", a named T3, or the steps of one plot, read as T3) and the table picked does not offer it, the choice goes to that table's own named T3 if it has exactly one, else to its named T2 if it has exactly one, else to T1; the control always shows the place chosen; a missing place is not listed (no greyed button). `place_path.fallback_of_table`. **DECIDED, not built** (D-1700): a long name in the Compare titles and the table list is cut after two lines with '...' and shown in full on hover, in both modes.

**The Tables section** (D-1397 to D-1400; built 2026-12-17, branch `task/exploration-tables`; words PROVISIONAL). A panel "Tables" in the LEFT panel (panel type `tables` in `config/ui/sidebars/home_standard_left.yaml`, shown under the flag `interactivity_enabled`, the gate of the data choice; `tables_list_ui`, `app/modules/tables_list.py`) lists every table of the recipe: the data tables, the additional tables, the joins and the metadata (D-1399). Tables only: no plot is listed, and the plot tabs stay. Under each name a line says "read by <plots>" or "no plot reads it". The radio marks the table the open plot reads; a plot tab click shows that plot's own table and the list marks it again (D-1398). A table picked from the list does not stay under another plot: a click on a plot tab (the tab changes) ends the pick, and so does a click on the tab of the plot already open (D-1415; `app/src/www/tab_reclick.js` sends `tab_reclick`, `_end_pick_on_reclick`). Choosing the table the open plot reads is following, not a pick. **With a table picked the plot area draws no plot** (D-1413, D-1416; built 2026-12-18, branch `task/tables-list-followup`; words PROVISIONAL): it lists the plots built from the table (its whole lineage, also after joins) as buttons named by the plot tabs, a click opens that plot's tab (its group, then the tab) with the plot's own table and ends the pick, and with no plot in the lineage it says "No plot for this table". No plot opens without a click. **The choices of a picked table** (D-1410, D-1420; built, words PROVISIONAL): the choice offers Source, T1 and the named places of that table (`T2: <name>`, `T3: <name>`). A choice that the picked table does not offer is never an error: a carried T3 goes as said above (D-1699), a carried named T2 is shown as the T1 of that table and labelled T1. What D-1420 says for a place with no steps (T3 equals T2) is not what the choice does now (see `current_limits.md`). **Source** lists the source files that feed the picked table, read-only (D-1414). This is the Tables list in Exploration only; it does not conflict with D-1423 (Audit mode: a double click on a table of the open plot's lineage keeps the plot above), which acts on the map in Audit mode, where the Tables list is not drawn.
- A picked table that no plot reads: the plot area is the empty holder "No plot for this table" (D-1397, D-0808, D-0867; not an error), the data preview is that table and its title names it; a choice the table does not offer is shown as above (a carried T3: D-1699; else T1, labelled T1).
- Source, T1 and T2 apply to the picked table with the same readers as for the table of a plot (`_resolve_active_lf` with the table in place of the table the plot's `from:` names). Source names the source tables that feed the picked table. A pick, like the data choice, clears the exploration filters with the notice of D-0311 (the key of the view holds the table).
- Viewing is exploration (D-0327): nothing changes a plot, a stored table or the export (D-1402: the README gets no new line).
- Audit mode: the panel only says that tables are chosen in "Path of the data" (the metadata is not a place there, D-1400, decided again with the lineage review). Exploration keeps the pick while Audit mode is open, as it keeps the data choice (HOM-08); it is not saved in a session.
- PROVISIONAL readings, the closest rule where no decision speaks (Eve confirms): a picked table that some plot reads (directly or through a join, the metadata included) keeps the open plot in the plot area, and the title of the preview names the table; the list and the strip are on the return list of `home_return.py`.

| Choice | The data preview shows |
|---|---|
| Source | A source table as read from the file; a second list "Source table" picks which one |
| T1 | The T1 of the table the open plot reads |
| T2 | The named T2 on the path of the open plot (equal to T1 when the path has none) |
| T3 | The table the open plot is drawn from: the place its `from:` names; it equals T1 or the named T2 when the plot reads that place (the choice then says "the table the plot shows") |

Plots never show T1 (D-0179).

**Exploration filters** (D-0014 as refined, D-0175, D-0177, D-0178, D-0311, D-0327, D-0505, D-0506, D-0772; built). A filter is built on the table viewed and changes only that table. It is never applied to a plot, a stored table or the export, and never saved. Several filters can be applied together, and each can be removed.

| Change | Exploration filters |
|---|---|
| The viewed table changes (data choice, source table) | Cleared, with a notice (D-0311) |
| T1 to T2 of a table with no tier 2 steps | Cleared too (D-0772) |
| Another plot that reads the same table | Kept, no notice (D-0505, D-0506) |
| Another plot that reads another table | Cleared, with a notice |
| A mode switch | Cleared (D-0361) |
| A change of template | Cleared (ADR-099 point 1, as built) |

A filter can be made only on a column of the table viewed (D-0175, D-0196).

**The notice under the Filters buttons in Exploration** (D-1263; built). It names no function the setup lacks. Without Audit mode: "Filters here change the table you are looking at. They are not saved and never exported. The plot is the Result and does not change."; with Audit mode, the same text plus "To change a plot, use Audit mode." In Audit mode the panel says how an audit step is built (a third text is not decided). The Export panel repeats that exploration is not exported. The first text stops being true of the plot when trying in Exploration is built (D-1581, D-1684).

**Reshuffle** is not offered in Exploration (D-0341).

**The caption and remarks of a figure (D-1948; built; words and looks PROVISIONAL).** Under the plot, inside the plot panel, without a click: the recipe's `figure_caption`, then its `figure_remarks`, then the app's own remarks, as plain text (`app/modules/figure_notes.py`, the output `plot_notes_<plot id>`). Nothing is shown when there is nothing to say. In Compare there is one block under both panes. It stays when the figure is refused (D-2027). While a step is tried that changes the figure's table, one line says the step is not counted there.

**The lines under a figure (D-1965; built; words and looks PROVISIONAL).** Under each picture, apart from the caption and remarks: the audit steps that change the figure with the entities they removed or left with fewer rows, the rows not drawn with their cause, and the warnings of the drawing. They are computed with the picture, so no line stays from the figure before. In Compare each picture has its own rows and warnings, and the audit line stands under the audited picture only; a trial gets no audit line. A count that cannot be made says why. The export report and the notes file say the same.

## 6. The Filters panel

**The heading names what it acts on** (ADR-099; built, words PROVISIONAL): "Filters: <the words of Table to view> of <the table's label>", for example "Filters: T1 of Isolate scores"; in Audit mode the words are those of the place of the item shown, and they follow what a Try would act on: with two chosen places both are named ("Filters: T1: ResFinder and T1: Quality metrics"), with more the first and the count of the others ("Filters: T1: ResFinder and 2 other chosen places"), with "This step reaches: Only <plot>" the plot ("Filters: only the data of <plot>"). Only "Filters" while no table can be named, when a Try would refuse the places chosen, or without interactivity.

One filter form, mounted once, in the left panel, in both modes (D-0893; built). In Exploration it makes exploration filters. In Audit mode the same form stages the condition of an audit step, and its button Try is on the row of the form's buttons, to the right of "+ Add" (D-1490; built, PROVISIONAL); the line that says why Try is off is under that row (section 11). Only the widgets are shared; the two uses behave differently.

**The rows.** "+ Add" puts a row (column, operator, value) in the staged list; "Apply" (Exploration) makes the staged rows the applied list; a bin on a row removes it; "Reset" clears both. A staged row carries the key of the table it was built on (section 10). The key holds the recipe, the mode and the choice of table, not the columns: when the table behind the same view loses the column of a filter, or holds it with another type (new data, a recipe changed on disk), the staged and the applied filters that no longer fit are removed with one notice that names each filter and the reason (`_drop_filters_on_missing_column`; PROVISIONAL words); a filter whose value no longer exists stays (an empty table is a valid answer). The data preview never skips a filter: one that cannot run is told in the table's place (D-0050, ADR-104 point 1).

**Operators by column type** (D-0061, D-0774, ADR-104 point 4; built). The list follows the column's type from the table schema; the value list comes from the whole column.

| Column type | Operators | Value box |
|---|---|---|
| Number | `=`, `!=`, `>`, `>=`, `<`, `<=`, between; plus any-of and none-of when the plot uses it as a discrete axis | Number boxes |
| Integer | As number | Whole numbers only; a decimal is refused with a line next to the box (D-0376) |
| Date, date and time | any-of, none-of, every comparison, between | Date picker |
| Time of day, duration | Comparisons and between | Typed values; eight duration units (D-0774) |
| True/false | `=`, `!=` | Two-choice control |
| Text, category | any-of, none-of, `=`, `!=` | A list; text greater and less is not offered (D-0061) |
| Another type (binary, lists) | none; the dialog says so | |

**Has a value** (D-1854; built, words PROVISIONAL). Every type above also offers "has a value". It takes no value and has no tick: it removes the empty (null) cells and, in a column of decimal numbers, NaN. An empty text or a text of only spaces is a value and stays; the form says so for a text column. In the audit recipe it is `polars_drop_nulls` and, for decimal numbers, `polars_drop_nans` on that column.

**Show these rows** (D-1854; built in Audit mode, words PROVISIONAL). A line under the figure about rows that are not drawn has the button "Show these rows". The data preview of the shown item then holds only those rows, with all their columns, under a line that says so with their number and the total, and the button "Show the whole table". It only looks: it is never a filter and never exported, and it ends when the recipe, data, session, mode, plot, place shown, data choice, audit steps or trial change, and at a visit to another user space. The title and the badge above the rows are their own: they name the table of the figure and say that these are the rows the figure does not draw; closing the view brings back the table shown before. During a trial that the figure is drawn from, the title and the badge say TRIAL as for every table of a trial. A line with the rows says on which table the Filters panel and Try act (the item shown). While the rows are shown, the column chooser, its explanations of the columns and the column drop's Try are not there (they belong to the other table; D-1799); the chooser comes back with the user's choice. With more than 100 rows and "All rows" off, the line says that the first 100 are shown. One switch (`SHOW_ROWS_IN_EXPLORATION`, `app/handlers/plot_rows_handlers.py`) is off until question 150.1 is answered. The left pane of Compare has no button.

**Prepare a step that removes these rows** (D-1854; built in Audit mode, words PROVISIONAL). Beside "Show these rows", a line whose rows are not drawn only because a column is empty has this button (one button for each such column, which then names it). It shows the table the figure reads and puts the condition "has a value" in the step being built, as "+ Add" would. Nothing is tried, added or removed: Try, the reason and "Confirm and add" stay the user's. It refuses, in words, while a condition is being built, a step is tried, other places are chosen or "This step reaches" names another plot. The prepared condition is taken away when the recipe, data, session or audit steps change. There is no button for a polygon (each row is a corner: without one the shape can be another one; the exception is a polygon refused for a value the axis has no place for, next paragraph), where the step would remove a row the line does not count, where the drawn line or band has a gap at the row (removing the row would close it; an empty value at an end, or an empty x of a line drawn in the order of x, leaves no gap and the button is there), where another layer draws the row, where rows are lost for another cause as well, where the recipe gives missing values no colour, where the line is about a shape calculated from several rows, or in Exploration (question 150 is open). Where the button is missing in Audit mode, one line beside "Show these rows" says why. After the step the figure is calculated again without the rows: axes, categories, panels, colours, sizes and jittered points can change, and the trial box says so by "Confirm and add" for a prepared condition.

**A figure refused for a value the axis has no place for** (D-1859; built in Audit mode, words PROVISIONAL): 0 or below on a logarithm, below 0 on a square root, an infinite value on any axis. The line under it names the column and the number of rows, with "Show these rows" and the button above. The condition it prepares is one that removes exactly those rows and keeps the rows with no value: above 0 (logarithm), at least 0 (square root), none of infinity and minus infinity, or between 0 and infinity. A polygon that is refused this way has the button too: after the step the figure is drawn without that corner, the shape can be another one, and nothing under the button or the figure says so. No button for another axis transformation, where no such condition is exact (`pseudo_log` with an infinite value has one). Where a statistic fails on the very value (a histogram, a frequency polygon) or the plot is not counted (a dot plot), the rows known before the statistic are still named. No rows are named for `geom_blank`, which draws no row, nor for a value that a statistic calculates.

**Values keep their type** (ADR-104 point 7, D-0863; built). The panel stores the real value, in the type of the column. What the user types is trimmed of spaces at both ends; a value picked from the list is never trimmed (D-0626). A value that is only spaces counts as no value (PROVISIONAL).

**Missing values** (D-0042, D-0043, ADR-103; built). Every filter states `na: keep|remove`; there is no default in the step. The tick "Keep the rows with no value in this column" is preselected by operator (`!=` and none-of: keep; the others: remove), and the user can flip it. PROVISIONAL (not decided): the tick belongs to the condition the form shows (table shown, column, operator, recipe); "+ Add", a change of the value and a visit to another user space keep it, and a change of the table, column, operator or recipe, or "Reset", puts it back to the default. Under it the dialog counts the missing values and the NaN of the table. The text "NA" in a text column is a value. The step reads "rows with no <column> records are removed" or "... kept" (D-0811; one function for every place it is shown). NaN is counted on its own ("a failed calculation"), never folded into missing, and `na` does not touch it (ADR-103 point 5). A stored step or row without `na` is read as `remove` (ADR-103; contract section 8).

**Empty text is not missing** (D-0865, D-0988; built, words PROVISIONAL). For a text column that holds the empty text: "Empty {column}: N rows, not counted as missing. Treated as text in this recipe." When the recipe has missing-value words, they are named.

**Between** (D-0503, D-0504, D-0505, D-0915; built). A lower end above the upper is put in order without a word (as built; not decided). Both ends start empty, and "+ Add" refuses the row until both hold a value: "Give both values for 'between': the lower and the upper. Nothing was added." (PROVISIONAL). Under the boxes a line states only the data: "The column runs from X to Y", "All values are X", or "No number in this column (all missing)"; it must never say something false (D-0915).

**The value box is redrawn only when its kind changes** (D-0503, D-0505, D-0506; built). A change of operator within the same kind keeps what was typed. At a change of kind the box starts empty.

**Whole numbers** (D-0812, D-0869, which confirms the PROVISIONAL D-0864; built). In the Filters dialog a decimal column whose values are all whole is shown as whole numbers ("2024"). The stored and compared value does not change, and the data preview shows the true type.

**Typed or pasted ids** (D-0134). Only where a selector cannot do it, with the report "n ids matched, m not found".

## 7. The data preview

The same preview serves both modes. In Exploration it shows the table of "Table to view"; in Audit mode the item shown (section 10).

**The title and the badge** (D-0488; built, words PROVISIONAL). The title names what is shown ("Data Preview: <name>"). A badge says what the panel shows ("Viewing: T2", "Plot reads <place>", "Plot: Audited") with "identical to" lines ("T2 identical to T1"). In Audit mode the badge says original, audited or "TRIAL, not applied". The badge of a plot names the place the plot reads as the data choice does ("T3: <ui_label>"), and the tag beside a step in "Active Filters" names the place the step is written at in the same form (walk W2; words PROVISIONAL). The badge is never part of an exported image.

**The two facts of every preview** (D-0488; built). The row count ("N rows", or "Showing 100 of N rows" when "All rows" is off), counted on the same table the grid is cut from. When the column chooser hides columns: "N column(s) hidden; add them back in the column chooser". In Audit mode an unselected column is a drop candidate: "N column(s) not shown, not dropped; ...". The hidden-columns sentence is shown only when the chooser belongs to the table now shown (D-0050).

**Rows** (built). 100 rows by default; "All rows" in the header shows all. A click on the switch does not fold the panel.

**The column chooser** (built). Hides columns in the preview only. In Audit mode the columns not selected are the candidate of a column drop (section 11); its label reads "Columns (deselect to drop: use the bar above)" (D-0878, PROVISIONAL).

**Tables no plot reads** must be viewable in the preview (D-0457). In Audit mode they are places like any other (section 8). Exploration reaches them through the Tables section of the left panel (D-1397; section 4).

## 8. Audit mode: the model

The model, in six sentences (D-0662, D-0675, D-0553):

1. An audit step is applied in data, never in a plot.
2. Where it is applied is a place: the T1 of a table, a named T2 or a named T3. Never a figure.
3. The scope of a step is the place or places the user chooses in "Path of the data". Nothing else says where a step goes (D-0531).
4. What is built from a place follows by the recipe and is shown as information; it is not chosen and not ticked.
5. At most one place on a path. Several places only for independent histories: the first places of several original tables (D-0547, D-0549, D-0555). A step wanted in one plot only is made with the choice "This step reaches" (section 11).
6. What the user verifies is the table at the place.

**Two kinds of step** (D-0022, D-0322). A condition on rows (filter by a value or a list of values) and a column drop. A removal by key is the third kind the check of an audit recipe allows (D-0322).

**One mechanism at every tier** (D-0535, D-0541, D-0618; built). Every step is a node with its place (`T1:<table>`, `T2:<named T2>`, `T3:<named T3>`, or the place "steps for this plot"). A step is added at the end of its tier (D-0146, D-0355). Steps run tier 1, then tier 2, then tier 3, and inside a tier in the order added (D-0096).

**The audit copy** (D-0040, D-0102, D-0135, D-0954, D-0977; built). HOME builds an audit copy of the session's recipe from the applied steps and reads its tables. The original steps are never changed or removed there (D-0102). The audit copy's file form belongs to the export document (`export_specification.md` section 4).

**What HOME reads in Audit mode** (D-0622; built). The plot, the T3 view, the column chooser, the filter form and Compare's audited pane read the audited table. T1 and T2 show the audited table where an applied step changes it, the original otherwise, and the badge says which. Source stays the file as read. A step that cannot run shows its error at the plots it reaches; the rest stays usable.

**The metadata is not a place** (D-0632, D-0899; built). No audit step is written there; it shows only as "+ meta" on a table that takes it in. A stored step at the metadata is refused at its first read, with a plain line at the plots it reaches; the user removes it.

**The grey node "As received" is not a place** (D-0842; the name is D-1282, 2026-12-12: the file as the pipeline delivered it, read-only; built). It can be shown read-only; the screen says so.

**A table no plot reads is a place** (D-0627, D-0675; built), at its tier 1 and, when it has tier-2 steps, at its tier 2 (D-1365: tier 2 runs on any table, a table at the end of a chain is a result). It can be chosen and shown; its card says no figure changes, and its audited file is in an export made in Audit mode.

**Recipe change** (built; task AUDIT-STEPS-SURVIVE-RECIPE-CHANGE; D-0814). A change of template sets the steps aside for their own template, with a notice; they come back when the user returns to it. A step is never applied to a table of the same name in another template.

**Purpose of the audit** (D-0094, D-0199, D-0200). Small changes in the data for publication-ready figures, not data exploration. The user is advised to try and add one step at a time. The help says "the place you choose expresses your intent", with examples.

**The place decides which rows a step sees** (D-0197, D-0198; built as the place model). A step sees the rows of the table at its place: at T1 the user may see 28 samples, at T2 only 21, because the template's own steps run in between. To remove a set of samples everywhere, the user writes the step as early as possible in the lineage. An earlier place covers the later ones only within one chain, only while the column is unchanged in between, and never in another chain; these three cautions are to be tested (D-0198).

## 9. Path of the data (the lineage panel)

In Audit mode only, a collapsible panel "Path of the data" below the mode row; it is open on entering Audit mode (D-0629, D-0644, D-0655; built, words and colours PROVISIONAL). It is never drawn without the audit flag.

**The list** (D-0645, D-0866; built). Grouped by independent graph, in data-flow order (a table before what is built from it, plots last). One line per node: a plain name with a short tag ("Summary: Table, T1", "AMR Heatmap: Figure" for the figure of a plot (the words of `lineage_layout.line_text`), a named place as "T2: <ui_label>" or "T3: <ui_label>", "<name>: As received", "Figure"), "no plot" for a result table no plot reads, the number of its graph, and "[+ meta]" for a table that takes the metadata in. Names come from the recipe's `ui_label`, else the id with underscores as spaces; equal names get the id in brackets.

**The map** (D-0629, D-0634, D-0898, D-0916, D-0925, D-0926; built). One dot per node, arrows left to right. A square is a table, a circle is a figure.

| Mark | Meaning |
|---|---|
| Grey | Can be viewed, not edited: the "As received" file (D-1282), a figure, a table that is not a place |
| Teal | An editable place whose lineage can be followed |
| Red | A place whose lineage cannot YET be followed (an anti, right, full or cross join, D-0452, D-0454, D-0844); it is still editable (D-0925) |
| Black | The current selection |
| Amber | Built from the selection |
| `*` | The place holds an audit step |

Each meaning is said once, in the legend above the list (D-0854, D-0916; built). A hover or keyboard focus shows an outline and changes no colour (D-0926). Colours: `rules_css_style_spec.md` section 9g; sizes: `screen_looks.md` section 9g.

**"As received" files and figures** (D-0631, D-0842, D-0899; the name D-1282). The grey dots (the file as the pipeline delivered it) are at the start, one per original table, with an arrow into tier 1; the metadata is not drawn as its own source. A figure is a grey circle after the place it reads. Neither can be chosen; each has its own "Show".

**Headings** (D-1281, D-1282, D-0859; built). A map column that holds only the tier 1 of original tables is headed "App start (T1)"; a column that mixes tiers is headed "Level N" (a column is a level, not a tier: a joined table's tier 1 and an original table's tier 2 can share one). The dots keep T1, T2, T3 in their names and hover texts (D-0859, built for these since 2026-12-01). The hover texts of D-1282 (wording PROVISIONAL): "The file as the pipeline delivered it. It cannot be changed." for "As received", and "The first tables made from the input files. Your audit steps can start here." for "App start (T1)". The same words apply wherever these two things are named (map, list, legend, hover texts, user book). D-1281 refines D-0859 and D-0810 for the headings; D-1282 replaces in part D-0810 (the heading "Original Tables").

**The tag of a joined table** (D-0813, D-0948, D-0998; built). It lists the tables it is made of in the order of its join steps, from the base table: "= FastP + meta + ResFinder". A join the app does not follow carries its kind in brackets ("(full)", "(self-join)"); left, inner and semi carry none. The text area lists the numbered steps with their kinds and keys, and says that a repeated key on the right adds rows.

**The text area** (built). For the node hovered or focused (else the chosen place): name and tier, what it is, the number of columns, why it cannot be chosen, what is built from it, and the steps between it and each result. When the recipe writes a `why` at the place, it is the line "Why (written in the recipe): ..." (D-1655, D-1638; built 2026-12-20).

**Choosing** (D-0547, D-0655, D-0656, D-0803, D-0890; built). One chosen place per independent graph; a second click in the same graph replaces the first. "All original tables of this group" chooses the first places of a graph. A count line says "Built from here: N other tables and M plots" (PROVISIONAL). A node that cannot be chosen says why.

**Whole recipe / Around my selection** (D-0627; built). One chosen place shows its lineage back and forward in a compact layout; several are shown at their places on the whole map.

**How a column is followed through the lineage** (D-0351, D-0352, D-0353, refining D-0325 and D-0347). The engine's plan says where a column exists and its type. Beside it, the walk reads a short fixed list of what a step writes (a rename, the keys and suffix of a join, the columns of a drop or a select), checked against the plan. When the two disagree, the column is shown grey with the reason, never guessed, and a test on every shipped template fails (D-0351). A column is judged at the tier it is on; two renames inside one tier are the same column (D-0352; what holds across tiers is a coordinator's reading that Eve was asked to confirm). A column recomputed under its own name is the same column with a note, for example "one row per group after this step; a filter here removes groups, not rows", and the rows affected are shown before the user confirms (D-0353).
Built: the walk and its notes exist as data (`libs/utils/src/utils/lineage_walk.py`, `step_effects.py`; tests `test_lineage_walk.py`, `test_step_effects.py`); a condition that does not fit a place is named at Try (section 11). Not built: the screen that showed the grey column and the note was the audit dialog, removed by D-0675; no screen of today shows the note (no use of the notes in `app/`, text search). The rows affected per place are shown by the trial (section 11).

**Moving around** (D-0644; built). Pan by drag or arrow keys; zoom with buttons, + and -, or Ctrl and the wheel; reset with "Reset view" or 0. Drag handles resize the list, the map and the text area; the sizes are kept in the browser.

**Decided, not built:**

- The names "As received" and "App start (T1)" are decided (D-1282). Built with them (D-1171, PROVISIONAL sizes): the rows of HOME's map are wider apart (`HOME_DY`; BLUEPRINT's map keeps its spacing), and "shown" hangs from the frame under its own table, the `*` under its table, or beside it when that table is the shown one. An arrow that passes there runs behind the mark. A frame in the green of the mark around the shown table or figure is a proposal of an agent, not a decision (PROVISIONAL, `rules_css_style_spec.md` section 14).
- After the demo: a lineage place for plots that is not selectable yet (D-0853); better selecting and showing on the map (D-0855, D-0868); a way to show several chosen places (D-0804); a review of the colour meaning (D-0862); a study of following a full join (D-0897).

How the lineage is computed (the walk, the readings of a step, renames) belongs to the data engine document.

## 10. What is shown in Audit mode

**Choosing only stages; Show shows** (D-0655, D-0656, D-0805, D-0868; built). A choice in the lineage changes nothing in the preview, the plots or the filter form. The chosen places are listed under the panel's bar ("Chosen places"), each with "Show". "Show selection" shows the first place clicked. "Show" makes a place the item shown.

**Several chosen places** (D-0803, D-0890; built, words PROVISIONAL). The first clicked is shown; the band says "First clicked shown, N other places not shown. Select individually to show." The user shows one place at a time to verify it.

**The item shown** (D-0653, D-0655; built). A table node shows its table (audited where an applied step changes it, original otherwise). A plot node shows the figure, and the table below it is the table the plot reads (the place its `from:` names). With nothing shown, the table the open plot reads is shown. Every reader of "the table on screen" asks one reader (`audit_place_view`): the preview, its title and badge, the column chooser, the filter form, the band.

**The band** (D-0806; built, words PROVISIONAL). An amber line above the preview names the item shown and its state. The three states are always in words: "Original Recipe", "Audited: Steps applied to Recipe", "TRIAL: Nothing applied, saved, nor exported." It also says "No plot reads this table.", or that the open plot is not built from it. After a Restore it says "Restored session: N audit steps are applied." until the user shows something.

**One plot area, no plot tabs** (D-0657, D-0808, D-0850, D-0867, D-0877; built). In Audit mode the plots area shows one item.

| Item shown | Plot area |
|---|---|
| A plot | "Plot shown: <name>", the audited plot, its badge, Reshuffle when the plot has a random layer, and Compare |
| A table in the lineage of the plot that was open (D-1423; built, words PROVISIONAL) | The plot stays above (with its Compare), the table is shown below in the data preview, and one line says which is which: "Plot: <name>. Table below: <table>, on the way to this plot." The plot is forgotten when a table outside its lineage is shown, a plot is shown, or Audit mode is left |
| A table plots are built from (not in the lineage of the plot that was open) | A note: "No figure: <name> is a table. A figure is a plot." (PROVISIONAL words), the plots built from it named as information, and "To see a figure, choose a plot in Path of the data and press Show." |
| A table no plot is built from | An empty plot holder, muted and centred: "No plot for this table". Not an error (D-0867, D-0877; `rules_css_style_spec.md` section 17) |

D-0850 point 1 (a table shows a plot only when it is the table that plot reads) is not built; D-0877 keeps the note for a table with plots. The words are kept short and judged in the UI (D-0809).

**The plot shown is the open plot** (built). Every reader of "the open plot" (the filter form, the trial, the column chooser, the badge, the right panel) reads it. While a table is shown no plot is open for them; the plot area may still keep the last plot above for a table of its lineage (D-1423: `home_theater._track_held_plot`, `audit_shown.plot_kept_above`; a step written at the table is the table's, not the plot's).

**A double click on a node of the map or the list shows it** (D-1421; built 2026-12-17, words PROVISIONAL; HOME's panel only, BLUEPRINT's map is unchanged). Same as the button "Show" on that node (a table or plot that can be chosen, a source file or a figure through its `show_place`). A single click chooses, as before; every click toggles as before, nothing is swallowed; the browser's own double click event (both clicks on the same element) shows the node and puts the choice back as it was before the first click (two toggles of one node already do; a node chosen among several needs the put-back). Keyboard: Shift+Enter on a focused dot or line shows it (Enter and Space still choose). **The shown one is a filled green mark with a tick** (D-1422; green `#1e7e34`, PROVISIONAL), in the list and on the map; "Show" stays a plain button.

**The condition belongs to the table** (D-0654, D-0839; built). A staged condition is kept when the same table is shown again (also through another plot that reads it). When another table is shown it is cleared, with a notice that names the cause. While a trial exists, showing another item keeps the condition and the trial (D-0839); Try then refuses rows built on another table.

**Leaving Audit mode** forgets the item shown; it is never saved (D-0302). Exploration gets its own tab back (D-0802).

## 11. Creating a step: the step bar and Try

**The one way** (D-0662, D-0672, D-0782; D-0663 replaced in part by D-0782; built). A step is created in one way, one at a time: show an item (and choose the places), stage the step, Try it, give the reason, then "Confirm and add" at each place. There is no pop-up of plot choices, no "Send to Audit", no staged cards and no separate Apply (D-0672, D-0675).

**The step bar** (D-0663 as replaced in part by D-0782, D-1490, D-1491: Try moved to the Filters panel, the reason and the add are in the right panel; D-0893, D-0841; built, words and layout PROVISIONAL). A region "Create an audit step" with the data preview, in Audit mode only:

1. The band (section 10).
2. The control "This step reaches", when it is offered (below).
3. ONE quiet information line (the light teal `#d5efec`, text `#0b6358`, normal weight, no strong border; D-1491): the step in words (the staged rows, or the columns the chooser does not select) and the one sentence that says which place will hold the step and which plots it reaches. The trial result stays in the centre.
4. The column drop's own button Try, beside the table (D-1490). When it cannot be tried it is off, with one plain sentence: no table shown for a drop; no column deselected (D-0840, D-0878).
5. The fold-out of the answer (the places, what the step does there, "Discard"); it can be folded and scrolls inside 40 % of the window. A new Try draws it open; a fold the user makes is kept over a visit to another user space.

The button Try of a CONDITION is in the Filters panel on the left, to the right of "+ Add" on the same row (D-1490), with its one plain line (no row staged; a figure shown) under the row. There is no switch between the kinds of step: the button that is pressed names the kind, one at a time (D-0672). The reason and "Confirm and add" are in the entry of the right panel (D-1491, section 12).

**Which plots a step reaches** (D-1456, D-1469, D-1475, D-1514, D-1612, D-1613; built on branch `task/from-one-plot`, words PROVISIONAL). When the step is meant for ONE place and two or more plots are built from it, the bar shows the control "This step reaches": "Every plot that reads this table (N)" (the default, with the plots listed by name in the line under it before the step is added) or "Only <plot>". One plain line says which place will hold the step, before Try and again in the trial panel: the place itself when the plot is its only reader, else the next empty tier before the plot (a named T2, then a named T3), the place "steps for this plot" only when the plot reads a named T3 that other plots read. With a figure shown and nothing chosen, Try is off, the line says what to do and one click ("Show the table this plot reads") reaches the table; there is no new panel. The app never chooses or moves a step for the user. The rule (place and sentence) is one pure function, `app/modules/step_reach.py`, over `utils.step_for_one_plot`; the control follows R4 (it is mounted from a choice read isolated and is on the list of `home_return`). The step is stored with the plot it is for (`for_plot` on the step), so Save, Restore, import and the export carry it, and the hash of the steps changes when that plot changes.

**The place the audit made is a place of Audit mode** (D-1514, D-1612; built on branch `task/from-oneplot-trial`, PROVISIONAL form: the smallest that follows the decisions). In Audit mode the graph and the lineage of HOME (list, map, the shown item, the right panel) are those of the recipe plus the places the audit made for steps for one plot (`audit_places.audited_shape`: the audit copy of the steps that carry `for_plot` only; the steps for every plot stay marks on the places and tables). The new place is a line and a dot of "Path of the data" with its label ("steps for this plot") and the mark that it holds an audit step; the mark is on the place the plot reads (`audit_places.effective_place`), never on the shared place the step started from. It can be shown: its table is the audited one, the band names it, the plot reads it, so the preview of the open plot is the table the figure is drawn from. The card of the step in the right panel says "Written at" that place. In Exploration the originals stay. Where the engine's columns of the new place are not in the plan book of the original recipe, the lineage says the columns are not known (never guessed). Try of a step when other steps are applied compares the table the plot read before with the table it reads with the step tried, on the place it read before (`PlaceTrial._place_before`). Not decided: a step written at the made place by itself (a regular step at `PS:` or at the new named place) depends on the one-plot step; the bin removes one step at a time (see `current_limits.md`). When such a step is added, the item shown follows to the place it made (PROVISIONAL, the smallest form: the table and the plot shown are the audited ones; the user can show the original place again from "Path of the data"). One line says why the page moved (item 307, 2026-12-21; words PROVISIONAL): the result line of the add (the audit notifier, the same id, so it replaces the line of the add and says everything once) reads "Step added to the audit pipeline at <place>. Written at 1 of 1 place. Now showing the place of this plot (<plot label>)."; it is written only when the page really moved (`audit_add.jump_notice`), is replaced at the next action and goes with the scope change of the result lines. Built: `trial_handlers._follow_made_place`; browser test `app/tests/test_shiny_step_order.py`. The bin (D-0817, PROVISIONAL): before a step is removed the audit is checked on the steps that would remain (`audit_stack.removal_refusal`; the copy built and every audited table read, HOME's `_audit_steps_problem`); a removal that breaks them is refused with one sentence and nothing is saved; when the steps already fail, a removal is the way out. A step at a place the recipe does not have is listed with its bin under "Steps that cannot be placed".

The condition form and its Try stay in the Filters panel; the column drop and its own Try are next to the table (D-0893, D-1490; the form in the bar is not to be built). The order of the step bar is to be revisited (D-0841; demo condition lifted, D-1293). Look: `screen_looks.md` section 16.

**A drop at every tier** (D-0781, D-0878; built). A column drop can be tried at a T1, T2 or T3 place, scoped like a condition.

**Try refuses, and nothing is tried, when** (D-0803, D-0842, D-0358, D-0861, D-0927; built, words PROVISIONAL):

- the item shown is a source file or not a place;
- places are chosen and the place shown is not among them: "First clicked shown, N other places not shown. Select individually to show. Nothing was tried.";
- the condition does not fit a place (the column is not there, or has another type), named;
- a drop removes a join key that a later join still needs (D-0358, D-0861, which replaces D-0843; D-0371 is replaced in part by D-0927: the refusal shows the reason and blocks nothing else);
- a drop removes a column a later step or a plot reads (D-0927). This replaces an earlier design in which a broken plot said "column X was dropped by audit step N" (`home_audit_steps.md` lines 310-316), at Try and by the audit copy (the same rule at every door: a step written in a copy, an imported copy, the export); the template's own steps are not judged. A saved session that holds such a drop is restored without that step, like a key drop: ONE notice names the step, its reason, the place, the column and what reads it, and says that the step was not restored; every other step is kept (`session_manager.split_key_drops`, which asks the audit copy's own rule; PROVISIONAL choice of the coordinator until it is confirmed). A drop that passes keeps the one warning of `key_drop.drop_warning` (D-0781, D-0927; words PROVISIONAL): the app cannot see whether a formula reads the column, which later steps hold a formula, and that the result can change or a step can fail. Which columns a step reads, and what happens to the drop (built; one function, `utils.step_effects.read_of`; every registered action, every column and every place is compared with what the engine does in `app/tests/test_drop_is_judged_as_it_runs.py`):
  - the step names the column in an argument (`NAMED_READS`): refused, the build would fail;
  - the step holds a formula (`FORMULA_PARAMS`): the formula is not read (D-0356, D-0444). The drop is accepted and the warning names the step; a formula that needs the column fails at Try with the step and the column named, and the step cannot be added; a formula that takes its columns by a pattern, a type or `pl.all()` gives another result, which Try shows at the table;
  - the step reads EVERY column because an argument is left out (`ALL_COLUMNS_WHEN_ABSENT`: remove duplicates, drop rows with missing values or NaN, pivot, unpivot, open the struct columns): refused. The build would NOT fail: it would keep other rows without a word;
  - the step takes its columns by a pattern written where it lists them (`columns: ['^n.*$']`): worked out on the columns of the table at that step, and refused when the column is among them (here too the build would give another result without a word);
  - a join kept the column of another table apart with a suffix (`x` and `x_right`): after the drop `x` holds the values of the OTHER table and `x_right` is gone. Refused when a later step or plot reads one of the two names; accepted with a note that says it when nobody does (D-0477);
  - a later step writes the column anew in a named argument (`target_column`, `new_column`) without reading it: not refused, nothing but the order of the columns changes. A formula that writes the column anew is not read, so the column stays the dropped one for the app, and a later step that names it refuses the drop;
  - the drop leaves a table with no column, at the place or at a later one, together with the columns the audit dropped already: refused (such a table has no rows either, and the build would not fail). Words PROVISIONAL;
  - For a drop the Try also MEASURES: at every table it reaches, the audited table is compared with the original, and what changed besides the column (rows, other columns, other values) is said in one line (`audit_run.changed_besides`).

**The trial** (D-0656, D-0837, D-0838; the count per place is D-0650, PROVISIONAL; built). The engine computes the effect at every place tried. A line "Counting the rows each place loses..." shows from the click. The fold-out gives, for each place, the rows (or columns) the step removes there ("removes no row" said plainly) and what the places reach, as information. It says "Try is a test. To apply, press Add." (D-0837, D-0860). A Try needs no reason (D-0838).

**Warnings of a trial** (block nothing; words PROVISIONAL):

| Case | Warning |
|---|---|
| No row removed | "No row was removed here. Either nothing matched, or the step is at a wrong place." (D-0816, D-0845). BUILT (PROVISIONAL words): one warning line for each place where a tried row step removes no row, next to the plain "removes no row" count (`app/modules/audit_try.py`, `no_row_removed_warnings`; test `app/tests/test_trial_sentences.py`); a column drop gets none |
| The same step already applied at the same place | A warning, not only "0 rows removed" (D-0819) |
| A value computed earlier in the tier (z-score, mean, rank) | One sentence: it still includes the removed rows (D-0820). BUILT, words PROVISIONAL: a line of the "who reads this place" block, shown only for a row filter and only when a step before the place (its own or one above) computes over rows; the steps are read by `computes_over_rows` in `app/modules/audit_readers.py` (the names `polars_rank`, `polars_cum_sum`, `polars_cum_count`, and a call such as mean, std, rank, cum_*, over in the expressions of `polars_with_columns` or `polars_select`; a text heuristic, PROVISIONAL). An aggregation is told by the line of D-1520, not repeated. A computed value written after the place gives no sentence |
| A removal after head, sample or unique | One sentence: it does not bring other rows in (D-0821). BUILT, words PROVISIONAL: the same block, row filters only, when a step before the place is head, tail, slice, limit, gather_every, top_k, bottom_k, sample or unique (`KEEPS_SOME_ROWS_ACTIONS`, taken from `action_names.POSITION_ACTIONS` plus sample, unique, top_k and bottom_k) `top_k` and `bottom_k` are in this list by D-1712. |
| A join with no tier 2 steps | The step may create its tier 2 (D-0818, later than D-0346, which it replaces in part). **Built differs:** a T2 of a table with no tier-2 steps is not a place today (`app/tests/test_audit_drop_at_tables.py:79`); task HOME-EMPTY-T2-PLACE-1 |

**Signals of the audit are warnings or information, never a block** (D-0095, refined by D-0149 and D-0501). Only a technical problem blocks (D-0015, D-0026). A long list of steps alone is not a signal, and a series of steps of one kind counts as one change (D-0095). There are no warnings about the natural consequences downstream: the difference is shown where the step is applied, and zero rows removed is the signal of a wrong place (D-0501).

| Signal (D-0095) | State |
|---|---|
| Several places still pending | Built as the counter of the entry (section 12) |
| A step that repeats an earlier one at the same place | Built (D-0819, the table above) |
| A step that overlaps or contradicts an earlier one (other than a repeat) | Not built |
| A step that leaves a table or a plot empty | Not built (no such warning in `app/modules/audit_try.py`) |
| Many diverse steps at different places | Not built; the thresholds were asked and not decided (D-0095) |

**What shows the trial** (D-0806, D-0671; built). The item shown shows the trial in words: the preview title "(TRIAL, not applied)", its badge, the band, the plot area's title, the figure drawn from the trial. An item the step does not change says "The step you are trying does not change this." The filter form and the column chooser read the table before the step. Compare beside a trial: section 14.

**A trial ends** (built). With Discard (no notice), or with one plain notice when the condition, the places chosen, the mode, the template or data, the applied steps or a restored session change. Nothing of a trial is saved, exported or stored (D-0302, D-0327, D-0783, D-0837). "Picture changed" counts only rows the step changed; the picture is not a place (D-0822).

## 12. Adding a step: the audit entry

The flow reads left to right (D-0778; built): build and Try on the left, check the places in the centre, give the reason and add on the right. The entry sits at the top of the Pipeline Audit panel. For a table shown the panel lists the steps of that table (the recipe's own steps first, then the audit steps written at the table or above it; D-1489, built), and it lists audit steps only: the exploration filters stay in the Filters panel on the left (D-1497; built). While no step reaches the item shown, the panel says "No audit step yet" for a plot, and for a table that none is written at it or above it.

**One decision, one reason** (D-0782, D-0026, D-0920; built, words PROVISIONAL). The reason is typed once and written as the comment of the step at each place. Once the first place is written the reason is locked. Hashtags are a suggested convention (D-0026). Under the box one line lists the tags used in the reasons of the steps of this session (D-1265; words PROVISIONAL); it is information only: no suggestion is written into the box and none is offered inside it (a list inside the box would replace the whole text typed).

**What a step acts on** (D-1995; built, words PROVISIONAL). At the moment of adding, the entry says for one place: "This step acts on what the recipe has made at this place, and on everything built from it. The recipe and its criteria stay as written."; for several places: "at each of these places, and on everything built from them"; for a step of one plot only ("This step reaches: Only <plot>"): "This step acts on what the recipe has made for <plot>. No other plot changes."

**"Confirm and add" per place** (D-0782, D-0815, D-0677; built). Every node written this way records `user_verified` (True), `verified_at` (the moment of the click) and `verified_by` (the initials, or "not recorded"), `decision_places` (every place the decision was tried at: what makes "not written" known after the trial is gone) and `rows_before`, `rows_after`, `columns_before`, `columns_after` (what the user saw at that place); none of these reaches `audit_places.nodes_signature` (the keys of the audit copy). One act per place: it records "User verified" with the moment of the click and the initials, and writes the step at that place only. The initials are typed once per session and not checked ("not recorded" when none). The button is enabled only with a reason that is not empty and not only spaces; when it is off, one line says why.

**An optional note per place** (D-0782 point 1; built). It is written on the step of that place only. The `comment` of an audit step is "<reason>; Note at this place: <note>; <day>" (D-1291, D-1312; built, `audit_places.audit_comment`): no note part when the place has no note, the day is the local day of "User verified" (for example 2026-12-13; an invalid moment leaves it out), the full moment; and the mark stay in `audit_steps.yaml`.

**After each Add** (D-0782 point 3; built). The trial of the places still pending is recomputed on the new state, and a notice says so. When the last place is written, the staged condition and the reason are cleared.

**The counter** (D-0782 point 4; built). "Step '<condition>': written at 2 of 4 places. Still pending: <names>. Nothing is written at a pending place." The pending places are derived, never stored twice.

**Leaving with places pending** (D-0782, D-1706; built). Discard, a new Try that replaces the trial, or a Restore (from a card or from the list of the template, Eve 2026-12-23) asks once: "N places have no step. Leave them out?". The Restore makes its checks first, so a Restore that is refused asks nothing and the trial stays; then, before anything is switched, "Leave them out" ends the trial and restores; "Keep going" restores nothing and leaves the trial as it was. The question appears only when the decision is written at some places and pending at others; in every other state the Restore goes on as before. The one question code is `trial_handlers._ask_leave`; the Restore reaches it through `app/modules/restore_gate.py` (`RestoreGate`, made by `home_theater`, registered by the trial handlers, asked by `session_handlers._restore_asking`). The Restore that goes on by itself after the move to a session's own copy does not ask again. Any other end of the trial (mode, recipe, condition, places) gives one notice naming the places without the step. Tests: `app/tests/test_restore_half_written_trial.py`.

**What is saved** (D-0302, D-0672, D-0680; built). Each Add and each removal saves the session. Only added steps are saved; a trial or a staged condition is not. The save format belongs to `session_register.md` section 7.

**What a removal takes away from the figures** (items 615, 628, 632, 643, 651, 652; built, words PROVISIONAL; `app/modules/removal_facts.py`). For each figure a tried row step reaches, the box of the step says before "Confirm and add": how many samples (the recipe's own word) would no longer be counted, how many stay with some lines removed, and how many removed lines had no value in the column of a condition whose box "Keep the rows with no value in this column" is off (only lines that ticking that box would keep, added up over the tables). The ids are behind a fold. The samples are counted on the table the figure reads, or the nearest table above it that holds a sample id, after the recipe's steps before the first grouping and after the plot's `filters`; when a step that can take rows out comes later (a row step after the grouping, an audit step at the grouped table, a plot filter on a grouped table) the app says it cannot tell. An id whose lines the recipe leaves out before counting is in no number. It informs and blocks nothing. After the steps are added the "Samples" box of the right panel says the same without "would" (the original recipe against the steps in force, computed from the current tables), with a warning on the closed box. Nothing is written in a figure.

**Not offered:** a different reason per place (that would be two decisions).

## 13. The right panel: Pipeline Audit

**It follows the item shown** (D-0657, D-0779, D-0807; built). A plot: "My Adjustments — <name>" with the steps of the places on the path to the place it reads. A table: its heading as the lineage writes it, with the steps written at that table or above it on its path.

**Foldable boxes, one per tier** (D-0779, D-0647; items 495, 578, 581 to 584, 637; built, words and looks PROVISIONAL; `app/modules/audit_sections.py`). The panel has, from the top: the recipe and the table it is about; the link "Read the recipe guide" (for a recipe without a guide, one sentence that says so and why a guide matters; item 638); "Step being added", only while a step is tried (section 12); the line "My Adjustments — <name>"; "Steps that cannot be placed", when there are any; one box for each tier of the item shown (a table at T1 has "T1: <table>"; a named place has the places that lead to it, "T1: <table>", "T2: <ui_label>", "T3: <ui_label>"; a plot, the places on the path to the place it reads, `audit_tiers.py`); and the box of the counts last, titled with the recipe's plural ("Samples" below stands for it; "Entities" without a word). The word for what is counted is the recipe's own (section `entity`: noun, plural; "entity" and "entities" without one; item 643, `utils.entity_words`). A tier box holds two parts, "Recipe steps" (violet) and "Audit steps" (the cards); while folded its title gives the two numbers ("20 recipe · 1 audit"), open it leaves them to the two parts. The names of the plots a place reaches are a fold of the card.

**Headings and sentences in "Recipe steps"** (item 579, D-2050, D-2063; built, words and looks PROVISIONAL; `app/modules/recipe_steps_block.py`). A recipe may write on a step a heading (`ui_label`) and a sentence (`description`, `recipe_format_spec.md` section 7.5). The steps from a heading to the next one are then shown under it, with the sentence; their lines, and the formulas they hold, are in a fold ("N steps"), closed at first and remembered like the other folds. Steps before the first heading are shown one by one; a recipe without a heading is one numbered list, as before. The count in the title is the number of steps. The guide page lists the steps under the same headings. The app writes none of these words itself. Rows and entities per group are decided and not built (slice S3).
- **Counts beside a headed group** (item 579, S3; words PROVISIONAL; `app/modules/step_counts.py`). Under each heading: the rows, and the different values of the recipe's entity id column, where the group begins and where it ends ("95 -> 92 rows, 42 samples", in the recipe's word). Taken only when the box of a place and its "Recipe steps" part are open (the panel is drawn once more when they are opened), on the tables the view shows, so audit steps written upstream are counted; the audit steps of the place itself come after its recipe steps and are not in these counts; a join starts from its first table. What is computed: the source table is read once and each recipe step of the place runs once, group by group, in memory; the counting itself stores nothing (a table of another place that it reads, and that is not stored yet, is built and stored by the view as when the user looks at it); the counts are kept while the recipe, the data, the steps and the place are the same. A step that fails or a table that cannot be read gives "not counted", with one line in the Alerts panel and the app's log that names the place; where the place has audit steps of its own, one line says that the counts are of the recipe steps, before them; an id column that is not there "<plural> not known". A recipe with no heading has no counts. Nothing is exported.

**Folds** (items 581, 583). Every box is folded at the start. A box opens on the event that changed what it holds: a step added, set aside, applied again or restored opens its tier and its "Audit steps"; Try opens "Step being added"; "Samples" opens when an added step leaves a note on removed samples, or a removed step changes that note. A redraw, a change of the table shown, of the mode or a visit to another user space changes no fold. The folds are kept until the page is closed and are not saved in the session; another recipe or other data starts folded. Opening a recipe that already has steps (also coming back to it) opens no box: the user opens them; restoring a saved session opens what it restores. A fold made before there is a session belongs to the recipe and data it was made on.

**Names on a step card** (D-2064; built, words and looks PROVISIONAL). The card of a row condition that is in force has a fold "N <plural> with no row left at this place": the names (at most 20, then "and N more" and the file, `audit_steps.yaml` of an export), from the same list as that file and the report (`export_specification.md` section 7). "No <noun> lost all its rows at this place." or why no names can be given otherwise. A column drop and a step set aside have no line. The panel reads the audit log once per draw for it.

**After a removal** (D-0817, D-0560; built, words PROVISIONAL). The removed step leaves at once. Each applied step added after it that the removal can reach (its place is the removed place, or is built from it; `audit_places.removal_can_reach`) is marked "NOT KNOWN yet" and saved so, before anything is measured: its card, `audit_steps.yaml` and the report give no number and no name. After the page has shown that, the steps that wait are measured (rows and names from one measurement, the engine of the metadata update), saved, and the audit log gets a `steps_reapplied` record with `after_removal`; its older lines stay. A session closed before the measurement keeps the steps as not known and they are measured when it is opened again. The measurement holds the server: an export or another user's action is answered after it ends. A step that cannot be measured stays applied and not known; it is measured again by a metadata update or by a later removal that reaches it. Steps the removal cannot reach and set-aside steps are left as they are; nothing is measured at a redraw.

**Warnings** (item 581). What needs attention stands on the title of every box that holds it and is shown while that box is folded, so it is on the highest folded title: the step acts on the primary key, steps set aside, steps written at some places only, steps that cannot be placed, a step that is tried and not added, and for "Samples" how many figures the removed samples are still in and in how many other figures they may still be counted (a figure is in only one of the two numbers), that not every figure could be checked, that ids like a removed one remain. A number of removed samples is said only where it is known: one only when a single condition that names one id to remove is behind the whole sentence and that id is seen still there or counted, several when the figures still show several; else "What was removed may still be counted ..." (PROVISIONAL). Words and "!" say it, not colour alone. A title is a button of the keyboard (Enter or Space).

**An audit step card** (D-0670, D-0681, D-0782, D-0920; built, words PROVISIONAL). "Written at T1: <table>", "T2: <label> (of <table>)" or "T3: <label> (of <table>)" (the one name of a place in every message, D-1766, `utils.place_names.place_name`; and for a table how many plots are built from there); the condition in words; the reason; "User verified (time, initials)" or "not marked as verified"; a line when its decision is written at some places only ("Written at 1 of 3 places of this decision; not at: ..."); a bin. When the decision is written at several places, the card says so before the bin is used (D-0920). A filter on a join key carries a key warning on its card and in the report; the operator is kept as the user chose it, never turned into its opposite (ADR-049 as amended, contract section 12g.3 and 12g.5, `app/handlers/audit_stack.py:352`; built).

**Removing a step** (D-0780, D-0790, D-0817, D-0684; built). The bin removes the step at that place only; the other places keep it until the user removes it there. No reason is asked. The session is saved, the audit log records the removal, and the notice names where the step is still written.

**The audit log comes first** (item 577; built, words PROVISIONAL). "Confirm and add", the bin and the seed pin of Reshuffle write their line in the audit log first and change the result only when the line is on the disk. When it cannot be written a box "Waiting for the audit log" says why, with "Try again" and "Cancel"; the trial, the reason and the chosen places stay, also after Cancel. A step that fails after its line was written gets a second line "STEP NOT ADDED" (the log is only added to).

**A damaged log, and what the log keeps of the figures** (items 577, 615; built, words PROVISIONAL). A log that is cut or was changed takes no line: the app says it is damaged, that no step can be added or removed in this session and that "Start a new session" in the Session panel gives a new one on the same data with none of the added steps, with no "Try again". Bytes that are no UTF-8 text are damage too. The record of an added step holds what the step takes away from each figure, with all the ids; the record of a removal, and of the steps applied again after a metadata update, holds what the steps still in force take away.

**Exploration.** The panel is empty there (D-0383), except for the guide of the recipe when the user opened it (section 3, D-1655). The Pending badge and Apply no longer exist (D-0377, D-0672).

**Seen elsewhere:** a step written at a table no plot reads is listed on every plot with "No plot is built from there, so no figure changes. ..." (D-0627).

**"Remove from all the data"** (D-0416, D-0498 to D-0501, D-0695). Built as a library step only: it writes the removal at tier 1 of the places left ticked. There is no screen; the user selects the first places of the independent graphs in the lineage and applies there (D-0695).

**What the panel lists is decided (D-1277, 2026-12-12; replaces in part D-0097):** the recipe steps and the audit steps of each tier, one accordion per tier, following the place shown. The per-table sample counts and the check line of D-0097 were not re-decided by it: the counts are decided by D-1650 and BUILT (2026-12-22: one line "samples: 42 before, 40 after" under the heading of the right panel when a table is shown; samples are the different values of the first entity id column present in the table, named in the tooltip of the line, `app/modules/place_samples.py`; no line when the place has no entity id column; informs, blocks nothing; words PROVISIONAL); the incomplete-removal check C3 (D-1266, Eve's answer to question 322 of 2026-12-23) is BUILT as two sentences under the counts line, each only when true, informing and blocking nothing: (a) the same condition would still remove rows at another place that holds the column and where the step is not written, (b) ids that look like a removed one remain (words PROVISIONAL; `app/modules/incomplete_removal.py`; the rule and its purpose: `home_audit_steps.md`, "C3 as built"); the old words "Raw" and "Result" are gone (Source, T1, T2, T3).

## 14. Compare and Reshuffle

**Compare** (D-0018, D-0147, D-0671; built, words PROVISIONAL). One switch "Compare with the original", above the plots, left-aligned, in Audit mode only and with the comparison flag; absent otherwise, never greyed. It shows two panes: "Original (before your audit steps)" and "Audited (after N steps)", where N counts the applied decisions that reach the plot ("Audited (no steps yet)" with none). The panes may stack when narrow. The data preview stays one table.

**The colours of the audited figure** (item 690, decided by Eve; built). A category that is in the audited figure has the colour it has in the original figure, in Compare, in the trial, in the audited view without Compare and in the export. The app builds the original again, reads the colour of each category from it and gives the audited scale those colours by name; nothing is written in the recipe and nothing is stored, so a session or bundle run again gets the same colours. The legend shows the categories present. The rules, the cases and what is not covered: `plot_config_cascade.md` 5.2.

**Compare beside a trial** (D-0671; built). The left pane is "Before this step: your applied steps" (or "no earlier step, so the same as the original"), the right pane the trial. A switch "Show the original on the left" puts the original there.

**Reshuffle** (D-0341, D-0052, D-0056; built). The button is offered only in Audit mode, for a plot with a random layer, and hidden when the recipe fixes the seed. A pinned seed is kept per plot (`t3_plot_overrides`) and listed in the export as a plot seed. How a reshuffle is written as an audit step is not decided (D-0341). The seed rules belong to the plot engine document. A click carries the recipe and session its button was drawn for: when another is open by the time the app processes it (the recipe was changed just before), nothing is written and one line says that the click was not applied (words PROVISIONAL).

**Removed:** the Plot Style panel (colour, shape, fill) and its pop-up (D-0665). Small aesthetic changes are deferred (D-0145).

## 15. The audit log as HOME shows it

The log exists for every session (D-0673, D-0679, D-0683, D-0894; built 2026-12-01). It records each step added and removed, with the place, the reason, "user verified" with who and when, and all the ids of removed rows (D-0688, D-0689). A tried step has no record (D-0783). HOME shows:

- the initials box, typed once per session, used by "Confirm and add" and the log (D-0677);
- the log's size warning, when a record or the file passes a limit; it cuts and blocks nothing. Its limits, words and place are open (D-0689). Built with PROVISIONAL limits: a notice above 1 MB for one record and 10 MB for the file, a strong warning above 10 MB and 50 MB (`app/modules/audit_log.py:57-58`), as proposed in `studies/scratch_records_2026-11/panel/audit_log/DESIGN_FOR_THE_OWNER.md` lines 136-150;
- the delete confirmation of a session, which says the log goes with it (D-0683).

The file, its records and its copy in every export: `session_register.md` section 12 and `export_specification.md` section 8. Times are local with the UTC offset (D-0928).

## 16. The Data Import panel and the metadata update

**The panel** (D-0034, D-0763, D-0720, D-1034; built, words PROVISIONAL). Gate: `metadata_ingestion_enabled` or `data_ingestion_enabled` (the latter needs `import_helper_enabled`; section 22). A setup with data upload and no metadata upload is refused at the start (D-1880); with metadata upload only, the panel takes one metadata file. The user uploads files and assigns each to a table.

**The check, before anything is written** (D-0763, D-0965, D-1190; built). Each file is read whole by the ingestion as the data of that table: format by name, declared columns, types, missing-value words. The refusal is the ingestion's reason in plain words; for headers the way out is written for the person who uploads. An undeclared extra column is accepted (D-0374: HOME tells nothing about it).

**The format** (D-1000; built). A file must have the format its table is read from (`.tsv`, `.parquet`). A comma-separated or Excel file is refused with what to do. Converting a file for the user is not decided.

**Where the data tables name no id column** (D-1911, D-1912; built, words PROVISIONAL). Problem: a metadata file of another study was joined without a word. The linking column is the key of a join that brings the metadata in (several columns: all together); every such step of every joined table is compared, as text, with the values of the data at that step. Beside a table without an id column, the joins of the tables that name one are compared too, so that a file is refused only when it matches none of the tables that could be compared; the refusal shows a few values of the data and of the file. Some match: the app says how many and which are missing, and asks before it keeps anything (take the file, or cancel: nothing changes); new data that opens the new-session dialog carries the numbers in that dialog, and there is one dialog. All match: no question. No comparison possible (no data file yet, a step that fails): the file is taken and one plain line says why; it is made when a data file is uploaded, and is then told, never a refusal of the data. Where the data tables name their id column, the set of ids is judged (the metadata update below). A refusal of a metadata file names the file and points to the guide of the recipe when it has one.

**All files or none** (built). If one file is refused, none is written, and each file shows its reason. Two files for one table, or for two tables that read one file now, are both refused. When the file replaced is the data of other tables too, every one of them must read it.

**Copies, never the user's file** (D-0720, D-0729, D-1034; built). Accepted files are copied into the session's own folder; the user's file is never written. The success notice names each file and every table that reads it and says the user's files were not changed. Rules: `session_register.md` section 5.3.

**The metadata update** (D-0713 to D-0715, D-0985 to D-0987, D-1017 to D-1021; built). An upload that changes only the metadata updates the current session.

- A new id outside the session's set, or the loss of an id only the earlier metadata held, refuses the file, the ids named. Ids it does not describe are accepted, and the result says the metadata is NOT complete (D-0714, D-0986, D-1019).
- An upload equal to the metadata in use is refused with a plain line (D-1020). One equal to an earlier version is a change back to it (D-1021).
- Every applied step is applied again and re-measured. A step that cannot run is set aside, red on its card, never applied, and tried again at the next update (D-0715).
- Both places show it: the step card ("Applied again on metadata m2: it removes N of M rows here ...", or "SET ASIDE, not applied ...") and the result block of Data Import (the file, the version, the NOT complete warning, one line per step) (D-0987).
- There is no "update to the current recipe" (D-0958).

The version and the event records: `session_register.md` section 6.

**Not built:** the conversion of a comma-separated or Excel file (`ExcelHandler` exists; the sheet-to-table converter is deferred); the dialog before an Apply that brings other main data.

## 17. Sessions as HOME shows them

The session itself (what it holds, Restore and its refusals, the zip, growth, deletion) is in `session_register.md`. HOME shows (D-1058, D-0724, D-0728, D-0944, D-0950; built, words PROVISIONAL):

| Place | What HOME shows |
|---|---|
| After a template is chosen | "Sessions of this template": "Continue this session", and the button for a new session ("with data I choose" where data can be uploaded, "Start a new session" where only example data can be taken, none where neither); a session of earlier example data is marked (D-1058; items 594, 595) |
| Session panel | Cards grouped by template: the editable label (Enter saves: "Name saved."), the data files with dates and size, the metadata version, the audit ("none yet", or steps and saves), "last used" (D-0724, D-0728) |
| Above the cards | One quiet line when the stored sessions pass 10 GB or 20 sessions; it deletes and blocks nothing (D-0994, D-0997, D-1015, D-1172) |
| A card | Restore, Export session (zip), Delete with a confirmation that names the data files, their size and the logs that go with it (D-0378, D-0683, D-0982) |
| The panel header | Import session (zip) |
| A refused session | A red card with the reason and only Delete (D-0742, D-0962) |

**Restore** (D-0711, D-0712, D-0960, D-0961, D-1032; built). The user always presses Restore; HOME does not reopen a session after a reload (D-0950). A refused Restore applies nothing and says why in one plain line. A restored session runs on its own copy of the template, with an amber line and no button back (D-0947, D-0959). The audit's name is "Audit of <session label>" (D-0728). One audit is shown (D-0718, D-0944). A session whose template is not in the deployment (an imported bundle; D-1252, built 2026-12-12, the words PROVISIONAL) is not refused for "no recipe is open": after the version and copy checks pass, the recipe is listed in THIS view only, as running on the session's own copy (`DataOrchestrator.add_copy_only`, `listed_recipes`; the selector entry reads "<id> (session copy, no template here)", PROVISIONAL label), the selector moves to it, and the Restore goes on when the selector holds it (`session_handlers._open_on_own_copy`, `_continue_own_copy_restore`). A warning says "The template '<id>' itself is not in this deployment: this session runs on its own copy only." and the line above the theater says it too (`#home_recipe_template_absent`). Every other Restore check still applies; the template is never run instead (D-0960). Choosing another recipe takes the entry out of the selector and forgets the run (PROVISIONAL: the entry could instead stay until the session is deleted). A session of a template that is present in the deployment but rejected by the gate is refused for the gate's reason, not for its recipe id: a session of another recipe is no longer refused (item 305, 2026-12-21; the first half of D-0317 is retired and replaced by D-1696; D-1252). Tests: `app/tests/test_session_import_failures.py` (it replaced `test_bundle_import_failures.py`, removed with the bundle importer, ES-3), `test_recipe_gate_handlers.py`, `test_restore_own_copy_browser.py`. (The picker of older saves and "Start fresh T3" are not built.)

**The Restore guarantee** (D-1747, D-1861). An audit step is accepted only if a saved session brings it back. The guarantee holds **per app version** and is tested again for each version. Built: a round-trip test for each kind of step (add, save, Restore, same tables and plots), `app/tests/test_restore_round_trip.py` (headless) and `test_restore_round_trip_browser.py`; they run with the full headless suite and the browser list before a merge. The release workflow (`.github/workflows/portable-release.yml`) runs only the smoke tests of the built release, not these two: they are run by hand for each version before its tag (`docs/deployment/release_howto.qmd` section 4). The Restore check of join-key drops stays as it is until the refactor. The table of what an audit step accepts and refuses is still to be shown to Eve (task AUDIT-RESTORABLE-353).

**Deleting the session the view is on** clears its audit steps from the view, with one notice (built).

## 18. The Export panel

The bundle's content and its checks are in `export_specification.md`. HOME shows (D-0288 to D-0301, D-0389, D-1250; built, words PROVISIONAL):

- **Fields:** the bundle label, quality, plot format (default SVG), report format (default HTML), plot width and height (D-0294). There is no scope choice: every export holds all plots (D-0292).
- **No tick, one Export button (D-1315, which replaces D-0298; built in ES-2).** Every bundle holds the results and the whole session (`session/<session id>/`, the raw data files included) and can be reimported. A short line beside the button warns about raw data: "The raw data files go into the zip. Check that they may be shared."; no confirmation box (D-0301; `app/handlers/export_handlers.py`, `raw_data_warning`; PROVISIONAL words). A separate selection export (D-1316) is NOT built. `export_specification.md` section 2.
- **Field memory:** the fields belong to the loaded template and session, are kept in memory only, survive a visit to BLUEPRINT, and go back to the defaults for new data; the label is never remembered (D-0288, D-0291, D-0296, D-0299, D-0300). A choice made after another template was picked, or after the empty choice, and before the session of that template is shown (the whole opening) is never stored for the session that was left; only the user's LAST choice is held. When the session is shown: if the value of the choice is still on the screen (the session has the same value) it is remembered for that session, with no notice; if the fields of the session replace it, the user is told with the notice "may not have been received" (D-0050; built 2026-12-19 and 2026-12-20, `app/src/www/export_ready.js`, `held`; the server names the recipe the key belongs to, `export_handlers.recipe_of_shown_session`).
- **The button waits** for the server to hold the values, with a plain state; with no session it opens after a short idle fallback that says what is true (words PROVISIONAL): "Your last change may not have been received" when the user changed a field, else "The panel could not be checked in time" (D-0270, D-1250).
- **Reminders:** exploration is not exported; when steps exist the export is the Result plus the applied steps (D-0005, D-0327).
- **The guide of the recipe** goes into every bundle beside the audit steps, unchanged (D-1639, D-1660; section 3).
- **The id log line:** "This export includes the log of the ids: N warning(s)", red until read (section 19).
- **A changed heading or sentence** (item 649, D-2063; built, words PROVISIONAL). The explanations of columns (`column_descriptions`, the `description` of a field) are treated the same way. Changing only these builds no table again. A session runs its own copy of the template, so changed words of a template come with a new session; the notice of the changed template then says that only headings or sentences of recipe steps differ and that no table or figure changes (`template_notice.py`, the comparison of `utils.step_texts`), and says both where a part differs too. It says that no table or figure changes only when the two recipes without those texts are written the same, with the same order in every list and mapping and the same kind of every value (1, 1.0 and true differ); else it says that a table or a figure can differ. The first press of Export after such a change builds the stored tables again, makes no export (the download holds `EXPORT_NOT_CREATED.txt`) and says the old and the new words; the next press makes the export. A press counts as that next one only when the page has shown the notice and told the server so (`export_notice_seen`, `export_ready.js`): a double click, or a press made while the tables are built, gets the notice again; the second click of a double click is stopped on the page. One more change asks again; no change since the words were last checked asks nothing. Checked is kept per recipe, not per session, because edited words reach the app with a new session (`logs/step_texts/<recipe>.json` of the app folder, `app/modules/step_text_check.py`): the words of the first export when nothing was recorded, and those of each export made after a notice. The last 20 checked states are kept, so a session on an older copy does not ask again. Whoever uses the same user folder shares the record: words one person checked are not asked of the other. A record that cannot be read, or cannot be written, asks (the headings and sentences as they are are listed, there are no old words) and the export is made at the next press; where nothing can be written it asks again after a reload. A page reloaded between the two presses is told again.
- **A changed template or data since the view opened:** nothing is exported; an error notice explains, and the download holds only `EXPORT_NOT_CREATED.txt` (D-0005).
- **Import** sits in this panel: the control "Import bundle" of the Reproducibility bundle panel takes a reproducibility bundle and "Import session" of the Session panel takes a session zip; both are read by the one reader (`session_import.py`, ADR-108) and each refuses the other kind with a line that names the right panel and button (D-1340, D-1342). The import is all or nothing and becomes a session; the message says where to find it, and the user opens it with Restore (D-1053; `session_register.md` sections 10.2 and 10.4).

## 19. The id warning

When a template opens, HOME runs the three checks of the ids and writes the id log of the session (D-0581, D-0582, D-0585, D-0613, D-0725; built, words PROVISIONAL).

- **Where:** a red block above the tabs, in every configuration, only when something was found: lines added to a table ("missing in original table", then the recipe maker's sentence), ids not in the metadata, lines with no usable id, a log that could not be written, failed checks.
- **Ids that are not in the metadata** (D-0568, D-0569; built, words PROVISIONAL). One line for each table: the table, the count in the recipe's word for what is counted, and the ids, each as written (invisible characters spelled out). The first 12 are named, then "and N more" (the log of the ids lists them all). The same line is in the text of the log and in the export (`utils.id_completion.not_in_metadata_line`). After these lines, one line says what this does to the figures and what to do: upload the complete metadata again (with `metadata_ingestion_enabled`), remove the ids with audit steps at every table that holds them, also where the app added a line for them (with Audit mode), or, with neither, ask the person who runs the app. It is not counted as a warning of its own. The check is on the files as read, so the warning stays after audit steps, and the line says so.
- **Content:** a title, one line per finding, the place of the log (its path from the app's own folder on, `SPARMVET-VIZ_APP/logs/id_logs/<session id>.id_log.yaml`, never what stands before it), "Show the log of the ids", and "I have read this".
- **The button blocks nothing.** The click is written in the log ("read in the app", the date). Then the block is one quiet line ("Id warnings read on <date>. Show again"). A new template version or new data shows the red block again. So does a warning with other look-alike lines: the click records a fingerprint of the look-alike result (`utils.id_log.lookalike_fingerprint`, `app/modules/id_warning.py` `content_fingerprint`), and a click counts only for the content it saw; a click made before the look-alike lines existed counts for a warning without them only, and a click made when the warning gave only the number of the ids that are not in the metadata does not count for the warning that names them, so HOME never hides a warning the user has not seen (PROVISIONAL, D-0613; added in TL2).
- **Look-alike ids** (D-0951, D-1161, D-1287 which replaces in part D-1178, D-1205; DECIDED, built in TL2 (2026-12-12): task ID-LOOKALIKE-WARN-1, `.claude/tasks/tasks.md:139`; `current_limits.md` line 22). HOME warns about every kind of look-alike or ambiguous id that the shared check `utils.value_variants` finds, one line per kind (D-1205), even when one group holds the other, grouped by strength: sure (invisible characters, a letter stored two ways, only capitals differ); likely (different dashes, different separators); possible, check (a separator missing, leading zeros, a prefix or a suffix); similar spelling, only for an id with no match in another table (for two ids that differ only in their numbers only when neither has a match and one digit differs or two neighbouring digits are swapped, items 473, 515; the warning then says once that a wrong number that is another real id cannot be found); a value that Excel turned into a date. Each line points to TEST_LAB for the fix, but only where the deployment offers TEST_LAB (D-1190; without it the line says "Correct them at the source"; `data_matching.md` section 2.1, paragraph "How it is to be built"); HOME changes no id (D-0996, D-1178's rule that stands). The warning blocks nothing. **As built:** `value_variants.HOME_KINDS` is every kind; `id_completion.build_report` fills `IdReport.lookalikes`; `app/modules/id_warning.py` writes one line per kind, each beginning with its section ("Sure:", "Likely:", "Possible, check:", "Similar spelling:", "Excel date (possible, check):") and closed by "HOME changes no id." and either the TEST_LAB pointer or "Correct them at the source."; the log (`id_log.yaml`) carries the groups when there are any; the shipped recipes hold none (`app/tests/test_id_lookalike_warning.py`). Rules of the kinds: `data_matching.md` sections 2 and 3; TEST_LAB's side: `spaces/TEST_LAB.md` section 7.
- **Export:** a line in the Export panel; README and report say what was found and whether it was read (D-0582).

The completion of the ids belongs to the data engine document; the id log file: `session_register.md` section 12.

## 20. Messages, notices and result lines

**Three levels** (D-0026, D-0059, D-0079, D-0118, D-0149). Information, warning, block (technical only). Errors and warnings look distinct. Warn only when there is a problem.

**One result line per action** (built 2026-12-06, PROVISIONAL). In the Data Import, Export and Session panels the result of an action is one line. A new result of the panel replaces the one before. What one action says is gathered into one line when it ends. A change of template or mode removes the line; a change of session too. A dialog closes when its action ends. The rule and its code: `ui_implementation_contract.md`, "Result lines of the panels".

**No value is sent for an output that is out of date** (built 2026-12-30). Problem: the page refuses such a value, and with it everything else the server sent at the same moment, so a click looked lost and the chosen template did not open. Context: what the app works out in one go is sent together; Shiny kept the value of an output that had left the page and had gone out of date again. It protects: what the app worked out for a click reaches the page. Code: `app/modules/stale_outputs.py` (it uses private parts of Shiny 1.10.0); test: `app/tests/test_no_stale_output.py`.

**Notices that are drawn from the state** need no clearing: the template notice, the session list, the id warning, the trial panel.

**Alerts** (D-0011; ADR-060; built). Every message of HOME is also kept in the Alerts panel of the left side; that panel shows only HOME's lines, never those of another user space (D-1412).

**While a plot is recomputed** (rules_ui_dashboard.md section 1, "State Feedback"). The rule asks for a dimming overlay with a "recalculating" message. **Built differs:** after an upload there is no such overlay (contract section 9, step 7); the first opening shows a progress line instead (D-0334). Which outputs show Shiny's own busy state is not checked here.

**Plain language** (D-0176, D-0260). An error says what happened and where (template, table, step, column) and gives a "Suggestion: ...". Where a template fails is turned into the file and line in one function (D-0342; DECIDED, not built).

## 21. Coming back to HOME

A visit to GALLERY, BLUEPRINT or TEST_LAB and the return changes nothing of HOME (D-0938, D-0991 to D-0995; built; D-1251 below). Kept: the template, the mode, "Table to view" and the source table, the open group and plot tab, "All rows", the folded data panel, the columns chosen, the staged filter rows, the column and operator of an unfinished row, the value typed in it, the left panels open, the session groups opened; in Audit mode also the item shown, the places chosen, the lineage panel's fold, Compare, the kind of step, a trial in progress and the open boxes of the right panel. The value picked from a list, the ends of "between" and the date boxes are kept with the same rule (D-1251; built 2026-12-12, PROVISIONAL): for every kind of box, a typed text or number, a value picked from a list, the two ends of `between` (number or date) and its choice of ends, a true/false choice, a date, a date and time, a time of day, a duration with its unit. `filter_value_ui` is on the list of `home_return.py`, reads the counter of the returns and, only on the draw after a return, reads each box isolated and draws it with that value; a change of KIND of box still resets it (D-0503). Tests: `test_the_value_typed_in_an_unfinished_filter_row_stays`, `app/tests/test_home_return_state_values_browser.py`.

**While the app is busy** (a recipe opens), the server cannot draw what another user space needs, so the page decides what is shown (built; words PROVISIONAL; `app/modules/panel_of_space.py`). Each user space shows only its own things: the left panel drawn for it, or else the one line "This panel comes when the app is free."; HOME's notices, session list, mode row and recipe buttons of the centre are shown in HOME only. In HOME, the guide or recipe card, its larger window and the line about the guide are hidden until the new recipe is open. Test: `app/tests/test_frames_during_opening_browser.py`.

The guide of the recipe stays open or closed as it was, and its accordion panel folded or unfolded as it was (section 3). Not kept: the right panel opened or closed by hand (it follows the mode, D-0991). A switch of user space ends no trial and clears no filter. "All rows" and the data fold keep their state when the template changes (D-0995). A plot panel folded with the arrow of its header (it has no visible title, HOM-38) stays folded; the other plots stay as they were. Test: `test_a_plot_the_user_folded_stays_folded`.

How this is built (the counter of returns, the list of outputs) is in the rule "Why it was lost, and the rule that keeps it" of `ui_implementation_contract.md` (the names of the outputs: the section "Code names and carried statements from the rules files (D-1260)" of this page).

## 22. What HOME shows per app feature flag

The flags and their cascades belong to the app features document; the authoritative matrix today is `.claude/rules/rules_app_features_flags.md`. What HOME shows:

| Flag | HOME shows |
|---|---|
| `interactivity_enabled` | "Table to view", the Filters panel, the column chooser. Off: no strip, the plots show the Result and the table shows T3 |
| `t3_sandbox_enabled` | The mode control, Audit mode, "Path of the data", the step bar, the right panel. Requires comparison, sessions and export, as a fatal check at start (D-0018) |
| `comparison_mode_enabled` | The Compare switch in Audit mode; requires the audit (D-0018) |
| `session_management_enabled` | The Session panel, the session list of a template |
| `export_enabled` | The Export panel; independent of interactivity |
| `metadata_ingestion_enabled` | The Data Import panel (metadata); the panel is also shown with `data_ingestion_enabled` alone (data files only) |
| `import_helper_enabled`, `data_ingestion_enabled` | The multi-file part of Data Import; a deployment may switch it off |
| `data_analysis_recipe_selector.visible` | The template list; hidden, the deployment must name the template |
| `testing_mode` | Pre-fills the data from the template's example data (PROVISIONAL use under D-1057) |

No code compares app feature names; only flags gate (ADR-053). The panels of HOME come from the slot list `workspaces.home` of the app features file (ADR-073; contract section 11).

## 23. Guardrails and limits

- Every guardrail of HOME and the audit (what it protects from, what the user sees, where, the test): `home_guardrails.md`.
- The known gaps of those guardrails: `home_guardrail_gaps.md`.
- What the app cannot do today: `current_limits.md` (sections Data and ids, Recipes, Upload and sessions, Audit, Export, Deployment and security, Length of names).
- Some rows of these three pages are older than this document; the consolidation report lists them for their owners (checklists `consolidation/home/home_guardrails.md`, `home_guardrail_gaps.md`, `current_limits.md`).

## 24. Code modules

| Area | Modules |
|---|---|
| The screen | `app/handlers/home_theater.py` and its handlers: `filter_and_audit_handlers.py`, `step_bar_handlers.py`, `trial_handlers.py`, `lineage_handlers.py`, `audit_stack.py`, `export_handlers.py`, `session_handlers.py`, `session_list_handlers.py`, `data_import_handlers.py`, `opening_handlers.py`, `id_warning_handlers.py`, `metadata_update_handlers.py`, `pipeline_data_handlers.py`, `result_lines_handlers.py` |
| Pure rules (no Shiny) | `app/modules/audit_place_view.py`, `audit_shown.py`, `audit_try.py`, `audit_trial.py`, `steps_effect.py`, `audit_add.py`, `audit_places.py`, `audit_view.py`, `audit_run.py`, `audit_tiers.py`, `audit_log.py`, `audit_log_use.py`, `step_bar.py`, `t3_audit_engine.py`, `view_badge.py`, `app/shared/opening_build.py`, `home_return.py`, `frame_widths.py` |
| Shared with BLUEPRINT | `app/shared/` (the build, the gate, the file check, notices) |
| The recipe and its guide | `app/handlers/recipe_guide_handlers.py` (the buttons, the pages), `app/shared/recipe_text_view.py` (the text of a recipe), `app/shared/guide_page.py` (the page of a guide, the one BLUEPRINT's tab Guide shows too), `app/modules/recipe_guide_view.py` (what HOME and the export say), `app/modules/recipe_copy.py` (`guide_for`, the copy in the session), `libs/utils/src/utils/recipe_guide.py` (the file, its form) |
| The lineage | `libs/utils/src/utils/lineage_data.py`, `lineage_layout.py`; `app/src/www/lineage_view.js` |

The handler map and the ownership table are in `rules_ui_dashboard.md` section 6 and `rules_app_structure.md` section 6. The UML model of HOME is in `docs/UML/app.mdj` (the diagrams `UI-HOME-*`, `HOME-*` and `DM-KEYS-HOME-AUDIT`; catalogue: `uml_model_plan.md`); a change to the screen is checked against it (`workspace_standard.md`, UML and ADR sync).

## 25. Deferred and later

| Item | State |
|---|---|
| Palette override in HOME | Deferred; not in the UI |
| Auto-label rules (when labels rotate, truncate or hide) | Needs a spec; the axis-text adjustment belongs to the plot engine document |
| Recipe switch (original or audit recipe) | Direction, parked (D-0694; D-0690 is PROVISIONAL; demo condition lifted, D-1293; see D-1292) |
| Plot as a lineage place | After the demo (D-0853) |
| Several chosen places shown together | After the demo (D-0804) |
| Navigation between templates when the selector is hidden | Not decided |
| How Exploration reaches a table no plot reads | Decided and built: the Tables section of the left panel (D-1378, D-1397 to D-1400) |
| A recipe of tables only | Refused before HOME for now (D-0655 point 6) |
| Making "User verified" required | Not needed: "Confirm and add" records the verification itself (D-0782 point 2, D-0815) |
| A way for several people (beyond initials) | Later (D-0677) |
| A maintenance panel that removes sessions | Deferred (D-0944; task SESSION-REGISTER-S11) |
| Typed value of a list, between ends and date boxes kept on return | Decided (D-1251); built 2026-12-12 (branch `task/typed-value-all`) |
| Switching an audit step off without removing it (a "power" toggle, a struck-through card, an export warning that lists the steps switched off) | Design intent of contract sections 1 and 12c, not built (task STM-NODE); the bin removes a step for real today |
| User preferences saved in the user folder | Deferred (contract, "User Preferences") |
| Steps written between other steps or at the start of a list | Not decided; steps go at the end of the tier list for now (D-0146) |
| A small help button in the audit dialog | Asked, not decided (D-0149) |
| A help section beside the screen | Studied, no decision (task HELP-BESIDE) |
| Import of a recipe or bundle only for an authorised person, by configuration; formulas only from an allowed list | Decided (D-0030; the allow-list as built accepted for now, D-0064, replaced in part by D-0283 for the size limit of the session zip); the per-person gate is not built (the app has no user identity) |

**Decided, not built** (no code found; evidence in the checklists `consolidation/home/home_audit_steps.md` and `studies.md`):

| Decision | What the user would see |
|---|---|
| D-0026: attrition per step and a count in the figure caption | For each audit step, how many rows (entities) it removes, and the figure caption gives the count drawn. Not built: no `attrition` or caption count in `app/` or `libs/` (text search) |
| D-0026 and D-1266: the first list of checks (`home_audit_steps.md` section 19, lines 576-582 and 601-618) | D-1266 (DECIDED IN PART) approves the checks named "in": counts, reach, large removal, used column, no effect or empty, later steps that summarise rows, incomplete removal (C3), technical block. Built or covered: reach (I2, the trial, section 11); used column (W4, refused, D-0927); no effect, in part ("removes no row" is said, D-0501; a repeat at the same place is warned, D-0819; an empty table or plot is not warned); technical block (B1). Later steps that summarise rows (C1): built 2026-12-22 (D-0820: the trial says that a value computed earlier still includes the removed rows, `app/modules/audit_readers.py`; it reads the formula text, PROVISIONAL). Not built: counts with entities as well as rows and entities that lose all their rows (I1); large removal (W1, default more than 20 % of rows or entities, a setting); incomplete removal (C3: the condition still matches elsewhere, also look-alike values such as `' S2'`, `'s2'`); the tick "I understand" on a warning, recorded and exported (source line 579). Not part of the approved first version: a group under 3 entities (W3) and the census (I3), named "later" in the list she saw; a plot losing a level (W2), never put to her. C2 was withdrawn by Eve on 2026-11-12. The order is settled (D-0820, D-0821, D-0845; task HOME-TRIAL-SENTENCES-1); W2, W3 and I3 are not approved and stay unbuilt (D-0501, D-0149) |
| D-0023: the affected plot is the one whose table (the place it reads) content differs | Built in part as "table changed / no row changed" in the trial (section 11, D-0822); the per-line "picture changed" is not built |
| D-0027: a read-only pop-up per node, in its own window, made by a pure function | The text area of "Path of the data" gives the node's facts (section 9); a pop-up in its own window is not built |
| D-0199, D-0200: the node the user picks expresses the intent | A sample removed early in the lineage is removed everywhere after it; a year hidden only from one figure is a step for that plot only ("This step reaches" > "Only <plot>"), and the report says so. The sentence goes into the user help with examples (D-0200); the help text is not written |

**Proposals and design intent: no decision of Eve, or conflicting records** (kept so they are not lost; none is to be built without her yes):

| Item | Source | State |
|---|---|---|
| A helper "use the values of this column from the current selection as a list" (remove by an attribute that only some tables have) | `home_audit_steps.md` lines 119-121 (the dialog design of 2026-11-12, gone with D-0675); no ledger line | Not built; today the user filters at a place that has the attribute (D-0197) |
| "Honest checks": a clean result says "no issue found by checks A, B, C", never "safe"; a page on what the audit guarantees and what it does not | `home_audit_steps.md` line 660 (an agent review, D8) | Not built; `home_guardrails.md` is the nearest page; proposal of the agent review, not shown to Eve (D-1278) |
| "N audit steps active" shown in Exploration and in the plot header | `home_audit_steps.md` line 662 (D10) | Not built in Exploration; Audit mode shows "Audited (after N steps)" (section 14); proposal of the agent review, not shown to Eve (D-1278) |
| Compare with the same axes on both panes (an option) | `home_audit_steps.md` line 541 (flaw 12, low priority) | Not built; each pane uses its own axes |
| A review gate before an audit export | `home_audit_steps.md` line 657 (D5); intent page O12 | Not built; proposal of the agent review, not shown to Eve (D-1278) |
| An `audit_policy` block in the configuration (threshold, minimum group size, minimum reason, initials required) | `home_audit_steps.md` line 659 (D7) | Not built; would belong to the app features document; proposal of the agent review, not shown to Eve (D-1278) |
| The render surfaces of a runtime error: a red card in the plot area with "Inspect data", "How to fix" and a "who" chip; a toast with a detail window; an entry in the audit panel | ADR-079 (agent authority; tasks `DIAG-RUNTIME-*`; the dispatch wired by ADR-094) | Built in part: a plot shows its own error in its place and a notice names it (section 3); the card's parts as listed are not checked |

## Code names and carried statements from the rules files (D-1260)

The numbers "(rules line N)" below are the line numbers of the rules files as they were at dev 4122f00f, before the split; they do not match the files now.

**From `ui_implementation_contract.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- Disable (Strikethrough) (rules line 14): `node.get("active", True)`
- Trash (Permanent) (rules line 15): `[n for n in nodes if n.get("id") not in ids_to_delete]`, `audit_stack.py:585`
- Removing an audit step (rules line 17): D-0314, `t3_delete_<id>`
- 2. Shell Architecture (The 3-Zone Navigator) — Updated ADR-043/ADR-044 (rules line 20): ADR-044
- 3-column nested shell (rules line 22): ADR-044
- Left Sidebar (rules line 24): `:1091`, `export_handlers.py:744`
- collapsible accordion panel (rules line 27): `navset_underline`
- Exploration | Audit (rules line 29): `home_plots_area_ui`, `theater_header`
- The two choices "Data to show" and "Plot to show" of ADR-086, the view (rules line 37): ADR-086
- The mode row and the Compare switch (slice 1 of the header strip, buil (rules line 39): `_home_gate`, `_mode_row_shown`, `_sync_mode_row_shown`, `app/tests/test_home_mode_row_browser.py`, `app/tests/test_home_view_choices.py`, `app/tests/test_mode_row_gate.py`, `app/tests/test_mode_row_redraw_browser.py`, `audit_compare`, `compare_switch_ui`, `home_mode_row_ui`, `home_mode_title_ui`, `mode_caption_ui`, `plot_cmp_label_{p_id}`
- Implementation status (rules line 41): `home_mode_row_ui`
- The condition belongs to the table shown (D-0654) (rules line 57): `_forget_shown_item`, `_open_audit_mode_after_restore`, `app/modules/steps_aside.py`, `app/tests/test_audit_shown.py`, `app/tests/test_audit_shown_browser.py`, `app/tests/test_audit_steps_survive_recipe_change.py`, `audit_shown.selection_problem`, `data_strip_ui`, `home_theater._audit_shown_table`, `home_theater._audit_write_ok`, `home_theater._set_audit_steps_aside_on_recipe_change`, `lineage_handlers._show_place`, `shown_band_ui`, `shown_item`, `test_filters_cleared_on_recipe_change.py`, `view_identity(shown, recipe, plot_has_own_steps, columns)`
- Try an audit step before it is applied (FLOW-1 of the new Audit flow, (rules line 59): `DropGate.plain_refusal`, `PlaceTrial.try_step`, `TRY_SENTENCE`, `app/src/www/trial_counting.js`, `app/tests/test_audit_try.py`, `audit_place_view.condition_fits`, `audit_try.end_cause`, `audit_try.repeat_warnings`, `audit_try.trial_places`, `test_audit_same_step.py`, `test_audit_try_browser.py`, `test_trial_panel_dependencies.py`, `trial_left_original`, `view_badge(..., trial_words=)`
- One decision, one reason (rules line 61): D-0314, `PlaceTrial.apply_trial(..., only=<the nodes of the place>)`, `app/tests/test_audit_add.py`, `audit_add.can_add`, `audit_add.pending_places`, `audit_initials`, `audit_places.nodes_signature`, `columns_after`, `columns_before`, `decision_places`, `place_add_<n>_<i>`, `rows_after`, `rows_before`, `t3_delete_<id>_<place>`, `task/audit-entry-redesign`, `test_audit_add_browser.py`, `test_demo_walk_audit.py`, `test_trial_panel_dependencies.py`, `trial_entry_ui`, `trial_initials_<n>`, `trial_reason_<n>`, `verified_by`
- The plot shown IS the open plot (rules line 63): `_exploration_subtab`, `_sync_open_plot`, `app/modules/audit_shown.py`, `app/tests/test_audit_one_plot_browser.py`, `app/tests/test_audit_shown.py`, `app/tests/test_demo_walk_audit.py`, `audit_places.nodes_reaching_node`, `home_plots_area_ui`, `home_state["audit_shown_place"]`, `plot_cell_<id>`, `table_shown_lines`
- Follow-ups of the audit entry (branch task/audit-followups, 2026-12-01 (rules line 65): D-0460, D-0502, `_try_step`, `audit_add.several_places_line`, `audit_place_view.step_place_refusal`, `audit_tiers.tiers_open`, `bundle_log_last_hash`, `libs/utils/src/utils/timestamps.py`, `place_note`, `source_view`
- condition (rules line 67): `PlaceEffect.columns_removed`, `audit_add.can_add`, `audit_places.place_lines`, `audit_places_path.js`, `audit_stack._handle_delete`, `audit_try.drop_fit_problem`, `audit_try.panel_model`, `choice_problem`, `path_rows`, `step_try`, `test_audit_join_key_drops.py`, `test_audit_places_browser.py`, `test_demo_walk_audit.py`, `test_home_join_keys.py`, `test_shiny_add_blocked.py`, `test_trial_panel_dependencies.py`, `trial_handlers._try_step`
- The step bar (built 2026-11-27 on branch task/step-bar; every word, th (rules line 69): `app/handlers/step_bar_handlers.py`, `shown_band_ui`, `step_bar_drop_actions_ui`, `step_try_ui`, `step_try_why_ui`, `step_bar_condition_ui`, `step_bar_drop_ui`, `step_bar_ui`, `step_try`, `step_try_drop`
- Decided 2026-12-01 (D-0893, Eve, answer to H-8) (rules line 71): `app/tests/test_step_bar_browser.py`, `fb_op`, `fb_value`, `filter_form_ui`, `filter_op_ui`, `filter_rows_ui`, `filter_type_ui`, `filter_value_ui`, `filter_whole_number_ui`, `form_slots`
- Defaults, as built (app/src/server.py:140-141): the mode starts on Exp (rules line 73): `app/src/server.py:140-141`, `server.py:138-139`
- When the viewed table changes, the exploration filters are removed, wi (rules line 74): `view_key`, `viewed_table`
- The three tiers are ONE mechanism (built 2026-11-24, app/modules/audit (rules line 77): `PlaceAudit.plot_lazy`, `RecipeGraph.chosen_places_problem`, `audit_try.trial_places`
- The lineage panel of HOME in Audit mode (built 2026-11-25, branch task (rules line 79): D-0630, `app/handlers/lineage_handlers.py`, `input.lineage_chosen`, `lineage_panel_ui`, `plan_composer.compose_plan_book`, `task/lineage-data-function`, `utils.lineage_data.lineage_of`
- The list (rules line 80): `Lineage.sources`, `RecipeGraph.places()`, `key_drop.py:98-100`, `lineage_view.LEGEND`, `lineage_view.column_headings`, `lineage_view.graph_labels`, `lineage_view.layout`, `lineage_view.line_text`, `lineage_view.made_of_tag`, `lineage_view.view_data`, `made_of_lines`, `recipe_graph.places()`, `spv.lineage_layout.v1`, `utils.display_names`, `utils.lineage_data.JoinStep`
- The choice (rules line 81): `.spv-lin-dot.built`, `.spv-lin-edge.built`, `.spv-lin-line.built`, `lineage_marks`, `lineage_view.around_ids`
- From the view to the step (FLOW-3) (rules line 82): `audit_try.trial_places`
- A result table no plot reads (D-0627, D-0630) (rules line 83): D-0630
- Tests: app/tests/test_lineage_layout.py (headless), test_lineage_view_ (rules line 84): `test_lineage_view_browser.py`
- The metadata table is not an audit place (D-0632; built 2026-11-25, br (rules line 86): `RecipeGraph.places()`, `audit_copy.add_step`, `audit_shown.request_to_show`, `audit_try.trial_places`, `recipe_tiers.METADATA_NOT_A_PLACE`, `task/lineage-data-function`
- The lineage as data (built 2026-11-25, PROVISIONAL, no screen yet; D-0 (rules line 88): D-0630, `brings_metadata`, `utils.lineage_data.lineage_of(raw, plans)`
- What HOME reads (built for the demo 2026-11-24, audit_places.py, audit (rules line 90): `<app folder>/audit_tables`, `audit_run.run_audit`, `utils.audit_copy`
- The T1 and T2 views in Audit mode (D-0622; built 2026-11-24, the words (rules line 92): `PlaceAudit.table_lazy`, `_resolve_active_lf`, `app/tests/test_audit_tier_views.py`, `test_audit_tier_views_browser.py`
- The two facts of every data preview (D-0488; built; the WORDS are PROV (rules line 94): `PREVIEW_ROW_LIMIT`, `_chooser_key`, `app/src/www/preview_switch.js`, `home_data_preview_badge`, `preview_col_selector_key`
- The gatekeeper at "Confirm and add" (AUDIT-ENTRY-REDESIGN, 2026-12-01; (rules line 110): `audit_add.can_add`
- Brush on Active T3 Plot (rules line 116): `home_theater.py:22`
- Col Drop in Active T3 Table (rules line 117): `df.drop_columns()`
- Step bar "Try" (rules line 120): `step_try`
- removed (rules line 160): `btn_max_plot`, `btn_max_table`, `btn_reset_theater`, `theater_grid`
- Table Ref (rules line 166): `table_ref`
- Table Active (rules line 167): `home_theater.py:22`, `table_active`
- Where the form lives (step bar, 2026-11-27, PROVISIONAL) (rules line 305): `step_try`
- _pending_filters: staging area (reactive.Value[list]) — rows added by (rules line 308): `_pending_filters`, `reactive.Value[list]`
- applied_filters: committed (reactive.Value[list]) — exploration only, (rules line 309): `_applied_for_view`, `_clear_filters_on_view_change`, `home_data_preview`, `reactive.Value[list]`
- The condition belongs to the table it was built on (FLOW-1 review, 202 (rules line 311): `t3_audit_engine.rows_built_elsewhere`
- filter_apply (rules line 314): `_pending_filters`, `filter_apply`
- step_try (rules line 315): `audit_try.tried_nodes`, `step_try`
- Each row (rules line 317): `otherwise, NA-RULE-63); a row or audit step without it is read as`, `utils.filter_words`, `utils.filter_words.no_value_words`
- Operators by column type (ADR-104 points 4 and 7, app/modules/t3_audit (rules line 319): `app/modules/t3_audit_engine.py:349-376`, `collect_schema()`, `ops_for_column`, `value_widget_for`
- Value box redraw (as built, 2026-11-22; dev after merge 51be0a46) (rules line 321): `date_range`, `datetime_range`, `dialog_schema_signature`, `duration_range`, `time_range`, `value_box_kind`, `value_widget_for`
- Value type rule (ADR-104 point 7) (rules line 323): `dialog_value`
- The range line is built only from the data (D-0915; built, words PROVI (rules line 324): `number_widget_limits`, `t3_audit_engine.range_line_text`
- The empty text is not missing (D-0865; built, words PROVISIONAL; utils (rules line 325): `app/tests/test_shiny_filter_range_and_empty.py`, `column_missing_words`, `libs/utils/tests/test_empty_text_sentence.py`, `utils.missing_values.empty_text_sentence`
- Typed values are trimmed (D-0626; built 2026-11-24) (rules line 328): `dialog_value`, `t3_audit_engine.trim_typed`, `typed_operand`
- Purpose (rules line 334): `SPARMVET-VIZ_APP/sessions/<session id>/data/`
- App reads sheet names from the workbook (via ExcelHandler — libs/inges (rules line 387): `libs/ingestion/src/ingestion/excel_handler.py`
- Design intent (not yet built, F-07) (rules line 553): `audit_stack.py:585`
- No silent conversion (rules line 697): `primary_key_warning=True`
- Rationale (amended 2026-04-30, AUDIT-1) (rules line 700): `sample_id == S2`
- At the places of the trial: the place shown, plus the other places cho (rules line 704): `RecipeGraph.chosen_places_problem`, `audit_try.fit_problem`, `drop_fit_problem`
- The panel follows the item SHOWN in the centre (not the set of places (rules line 725): `app/modules/audit_tiers.py`, `audit_tier_accordion`, `trial_entry_ui`
- There is no "re-include" node type. The user undoes by removing the st (rules line 741): `audit_stack.py:445-446`
- section 13 of the old contract: the state object of HOME (code block) (rules lines 755-792), verbatim:

  ## 13. Home Module State Object

  The Home module state object is a `reactive.Value` dict that **survives all panel switches** (Home → Gallery → Blueprint → Home). Its audit steps and plot overrides are serialized to the T3 Ghost on apply (D-0302).

  ```python
  home_state = reactive.Value({
      # Navigation
      "active_group_tab": None,          # str: active analysis_group tab id
      "active_plot_subtab": None,        # str: the OPEN plot ("subtab_<plot>"): Exploration = its tab, Audit mode = the plot shown, "" while a table is shown (slice 3b)
      "audit_shown_place": None,         # str: Audit mode, the lineage node of the item shown ("T3:<plot>", "T1:<table>", "T2:<table>"); None in Exploration (the right panel follows it)
      # (no tier_toggle: the mode and the data choice are the reactive values home_mode, data_view and source_table of server.py)

      # Accordion collapse states (True = expanded)
      "accordion_plots_expanded": True,
      "accordion_data_expanded": True,

      # Filter state (left sidebar)
      "_pending_filters": [],            # list of {column, op, value} — staged, not yet applied
      "applied_filters": [],             # list of {column, op, value, ...} — exploration rows applied on filter_apply, for the view they were built on

      # audit steps (wrangling nodes — filter, exclusion, drop_column; developer_raw_yaml is removed)
      "audit_pipeline": [],                   # the committed audit steps of every tier, ONE flat list in the order added, each with its place (FLOW-3 stage B; PROVISIONAL name; §12g.1)
      "audit_saves_count": 0,            # how many times the audit steps were saved in this session (the session panel counts the saves; it was `t3_apply_count`)
      "primary_keys": [],                # list of column names — union of all assembly join keys (§12g.2)

      # T3 session provenance (links state to ghost file and data analysis recipe)
      "t3_ghost_file": None,             # str: path to the ghost file this session was restored from (None if new)
      "t3_ghost_saved_at": None,         # ISO str: timestamp of last ghost write

      # T3 plot overrides: the seed pin of a plot (separate from wrangling steps)
      "t3_plot_overrides": {},           # {plot_subtab_id: {random_state}}: the Reshuffle seed pin only (D-0665, D-1304)

      # Assembly provenance
      "data_analysis_recipe_sha256": None,           # str: SHA256 of the active data analysis recipe at assembly time
      "assembly_timestamp": None,        # ISO str: when the last assembly completed
  })
  ```


- HOME comes back as it was (HOME-RETURN-STATE; Eve, 2026-12-02, FOR_EVE (rules line 795): `filter_value_ui`, `test_the_value_typed_in_an_unfinished_filter_row_stays`
- State persistence (rules line 799): `audit_{timestamp}.json`
- section 13 of the old contract: the reactive dependency graph (rules lines 801-813), verbatim:

  **Reactive dependency graph:**

  ```
  active_group_tab ──► active_plot_subtab ──► table the plot reads
                                            │
                          home_mode ───────►│──► plot render (Exploration: the Result; Audit: + audit steps)
                          audit_pipeline ──►│
                          t3_plot_overrides►│
  data_view, source_table, applied_filters ──► data preview only
  ```

  A change of the viewed table clears `_pending_filters` and `applied_filters` with a notice (DECIDED: D-0311). A change to a plot that reads the same table clears nothing (DECIDED, D-0505, D-0506; built: the key holds the table, not the plot); a change to a plot that reads another table clears with the notice; a mode switch clears them (DECIDED, D-0361); a recipe change clears them (as built, ADR-099 point 1). `t3_audit_steps` are never cleared by navigation.


- When HOME opens a recipe it makes the three checks of the ids and writ (rules line 873): `<app folder>/logs/id_logs/<session id>.id_log.yaml`, `_write_id_log`, `utils.id_log`
- Where and when (rules line 875): `output_ui("id_warning_ui")`
- The export (rules line 878): `export_id_warning_ui`
- Wiring (rules line 879): `Shiny.setInputValue(..., {priority: 'event'})`, `app/tests/test_id_warning.py`, `app/tests/test_id_warning_browser.py`, `id_run_state`
- The banners (names pass, D-0410, D-0411, D-0470, D-0474, D-0482) (rules line 889): `app/modules/recipe_banner.py`, `branding.banner`

**From `rules_ui_dashboard.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- Two kinds of file in a session (rules line 15): `audits/<audit id>/audit_{timestamp}.json`
- The Gatekeeper (rules line 36): `home_theater.py:2948`
- Mode and data choice (D-0016, D-0019, D-0310, D-0327; built 2026-11-20 (rules line 72): old rules §2/§5 (now sections 2 to 14 of this page)

**From `rules_app_structure.md`** (moved 2026-12-12 when the rules file was reduced to rules; the prose of these places is in the sections of this page; only names, tests, file references and verbatim statements that no page held are listed):

- export_bundle_download | @render.download (async) | Generates and yiel (rules line 249): `@render.download`
- _export_bundle_filename() | helper | Reactive-safe filename: YYYYMMDD_ (rules line 250): `YYYYMMDD_HHMMSS_<name>_results.zip`, `_export_bundle_filename()`

## Open for Eve

Nothing is open on this page (2026-12-12). The six points that stood here were checked under D-1262 (verifications `tmpAI/reports/verify_open_items_C_home.md` and `verify_questions_F.md`, items 186 to 191) and are answered by Eve's lines, by a later line of hers, or deferred by her:

| Earlier point | Now |
|---|---|
| 1 (186) The right panel per tier and the per-table counts | D-1277 (her answer to Q-015 of 2026-11-29, read with D-0779 and D-0807): the right panel lists the recipe steps and the audit steps of each tier and follows the place shown; it replaces in part D-0097. The counts and the check line were not re-decided (D-0501, D-0782, D-1266 C3); they are not built. Section 13 |
| 2 (187) Headings of the lineage map | D-1281 and D-1282: a column that holds only the tier 1 of original tables is "App start (T1)", a mixed column is "Level N"; the grey node is "As received". D-0859 (later than D-0810) stands for the node names and hover texts. D-0891 is not a decision (a scribe's reading of her request for a use case; the use case was shown and answered). Section 9. Built (checked 2026-12-25) |
| 3 (188) A recheck drops the template that is open | Settled by deferral: D-0846 (where HOME goes after a BLUEPRINT save belongs to the BLUEPRINT design, not a problem for now); D-0847 and D-1144 keep BLUEPRINT's recipes apart from HOME's, so the usual trigger is gone. Built: the selector moves to the first available template with a notice (`recipe_gate_handlers.py:40`). A fit with D-0762 and D-0767 (the empty choice) is for the BLUEPRINT design |
| 4 (189) An empty tier as a place | D-0818 (2026-11-29) is later than D-0346 (2026-11-20), names it and says yes: the T2 of a join with no tier-2 steps is a place; the rest of D-0346 stands (the dialog tick lines are gone, D-0675). Section 11. Built differs, task HOME-EMPTY-T2-PLACE-1 |
| 5 (190) The trimmed list D1-D14 | D-1278 (corrects D-1264): what she accepted as O7 is three items, the step compiler, the event log and the pre-export review gate, with their specifications still to be confirmed; D7, D8 and D10 were not shown to her and are proposals; "D1-D14 (trimmed)" is not hers. The event log was decided later as the audit log (D-0679, D-0683, D-0748). The review gate has no specification (task PRE-EXPORT-REVIEW-GATE-SPEC) |
| 6 (191) The checks she did not approve, and the order | Settled: D-1266 approves the first list; the sentences D-0820, D-0821 and D-0845 are to be built (task HOME-TRIAL-SENTENCES-1; demo condition lifted, D-1293); W2, W3 and I3 were not approved and stay unbuilt (D-0501, D-0149). Section 25 |

**Marks for the ledger batch** (bookkeeping, not a question; the line D-0667 that records part of them is PROVISIONAL):

| Line | Mark | By (Eve's lines) |
|---|---|---|
| D-0016 | replaced in part (Apply/Cancel; "audit mode replaces My view") | D-0672, D-0675, D-0782 (and D-0179 for "My view") |
| D-0019 | refined ("one plot" = one plot version; Exploration keeps its tabs) | D-0180, D-0802 (D-0657 only for "no tabs in Audit mode", D-0668) |
| D-0022 | replaced in part (the tick lines; the two step kinds stand) | D-0675, D-0662 |
| D-0045 | replaced in part (where the copy is kept; the user's file is never touched stands) | D-0720, then D-1034 (which replaces in part D-0720) |
| D-0097 | replaced in part (the per-table overview and its steps list; the counts and the check line stand) | D-1277 |
| D-0346 | replaced in part (the empty tier 2 of a join is a place) | D-0818 |
| D-0810 | replaced in part (the heading "Original Tables") | D-1282, D-1281 (the headings), D-0859 (node names) |
| D-1264 | corrected in part (the list D1 to D14) | D-1278 |

**Not for Eve here: belongs to other documents.**

- **D-0028, the step compiler.** Accepted by Eve with its condition (D-1278: the definition is to be added; it corrects D-1264). It turns one user step into the registered actions of the audit recipe. It belongs to the data engine document `.claude/design/data_engine.md`, which does not yet mention it (text search): a point for that document's owner.
- **D-0088, re-base before an audit export.** Settled by D-1270 (2026-12-12): no re-base; the part "a broken step blocks the export" stands. `export_specification.md` section 9.

## Sources consolidated

Each source has a checklist in `.claude/design/consolidation/home/<file name>.md` that says where every HOME element went.

| Source | Checklist |
|---|---|
| `.claude/design/spaces/HOME.md` (old text) | `HOME.md.md` |
| `.claude/design/home_audit_what_is_true_now.md` | `home_audit_what_is_true_now.md` |
| `.claude/design/home_preview_filters.md` | `home_preview_filters.md` |
| `.claude/design/home_audit_steps.md` | `home_audit_steps.md` |
| `.claude/design/home_redesign_intent_and_consequences.md` | `home_redesign_intent_and_consequences.md` |
| `.claude/design/home_observations_and_future.md` | `home_observations_and_future.md` |
| `.claude/design/home_stage2_mechanism_spec.md` | `home_stage2_mechanism_spec.md` |
| `.claude/design/home_audit_reading_guide.md` | `home_audit_reading_guide.md` |
| `.claude/design/home_guardrail_gaps.md` | `home_guardrail_gaps.md` |
| `.claude/design/home_guardrails.md` (stays, D-0696) | `home_guardrails.md` |
| `.claude/design/ui_panel_map_current.md` | `ui_panel_map_current.md` |
| `.claude/design/design_t3_export_threading.md` | `design_t3_export_threading.md` |
| `.claude/design/developer_workflow.md` (HOME parts) | `developer_workflow.md` |
| `.claude/design/current_limits.md` (stays, linked) | `current_limits.md` |
| `.claude/rules/ui_implementation_contract.md` (HOME sections) | `ui_implementation_contract.md` |
| `.claude/rules/rules_ui_dashboard.md` (HOME parts) | `rules_ui_dashboard.md` |
| `.claude/rules/rules_app_features_flags.md` (what HOME shows) | `rules_app_features_flags.md` |
| `.claude/rules/rules_viz_factory.md` (Reshuffle, seed) | `rules_viz_factory.md` |
| `.claude/knowledge/architecture_decisions.md` (HOME ADRs) | `architecture_decisions.md` |
| `.claude/design/studies/` (HOME studies) | `studies.md` |
| `.claude/design/home_evidence/` | `home_evidence.md` |
| `.claude/design/exploration/` | `exploration.md` |
| `.claude/design/decisions_2026-11-14/` | `decisions_2026-11-14.md` |
| `docs/` HOME pages | `docs_pages.md` |
