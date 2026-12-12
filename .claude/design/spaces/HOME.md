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
| Colours, sizes, buttons | `.claude/rules/rules_css_style_spec.md` (a rule file) |
| Shiny wiring rules R1 to R4, the reactive state object | `.claude/rules/ui_implementation_contract.md` sections 13 and 14 |

The data engine (tiers, keys, the opening build), the plot engine, data matching and the app features documents come later. Until then, this page says what HOME shows; the engine detail is listed in the checklists as "belongs to <document>".

## 0. Words and tags

**Tags.** DECIDED: a ledger line taken by Eve, cited by its D-number; a later line that replaces or refines an earlier one wins. PROVISIONAL: the sources mark the words, names or values as provisional; Eve may change them. "Built" or "not built" is written only where a source states it. "Built differs" names a place where the sources disagree on the built state. Eve's words are not quoted.

**Words** (use these; the old words are retired, D-0646, D-0662):

| Say | Meaning | Do not say |
|---|---|---|
| Data analysis template | A recipe as the deployment lists it. HOME runs a session's own copy of it (D-0954, D-0955) | |
| Entity, key, attribute | The unit an id identifies (a sample, a site), the column that identifies it (it repeats in long tables), a descriptive column. Data-agnostic: "sample" is only an example (D-0512) | |
| T1, T2, T3 | The tiers of a table: after its tier 1 steps, after its tier 2 steps, and the Result data (T3) of a plot. An empty tier equals the one before (D-0179, D-0343) | |
| Result data (T3) | The last data table, the data that arrives at a plot (D-0662) | plot data, the plot's table |
| The table the plot reads | T1, T2 or T3, depending on which tiers have steps (D-0646) | the plot's table |
| Place | Where an audit step is written: a table at T1, at T2, or the Result data (T3) of a plot (D-0662) | scope by plot ("This plot only", "All plots") |
| Places chosen; what the step reaches | The places the user picks in "Path of the data"; what is built from them, shown as information (D-0662) | |
| Exploration filter | A filter that changes only the table viewed; never saved, never exported (D-0327) | preview filter that changes a plot |
| Audit step, trial | A step added with a reason; a step being tried (D-0837) | My view (gone, D-0179) |
| Original, audited, trial | The three states of a table or figure (D-0806) | |
| Lineage | The path of the data through the tiers to the results, back and forth (D-0540) | |

The tiers are a way to do each logical step once: shared steps sit early, and plots branch later (D-0539). The tier rules themselves belong to the data engine document.

## 1. What HOME is for

1. HOME is where the user runs predefined, repeatable analyses and gets publication-ready results. A data analysis template defines the analysis. HOME runs it, lets the user look at the data, and, in Audit mode, change what is shown with a recorded reason.
2. Identity: a HOME user produces results from a pipeline and can show exactly what was done to the data behind each figure.
3. The other user spaces serve HOME: BLUEPRINT builds recipes, TEST_LAB prepares data, GALLERY gives examples (D-0048).
4. HOME's goal is audits that are clear, scientifically correct, reproducible and transparent (D-0528). The software informs and warns, and the user decides; only technical problems block (D-0015, D-0201, D-0531, D-0543, D-0544). It warns only when there is a problem (D-0149).
5. Same data, same template and same steps give the same tables and the same figure. What the user sees is what the export holds (ADR-090; D-0005).

**What HOME does not do.**

- HOME does not build or edit templates or plot specifications. In Audit mode it adds filter and drop steps to a copy of the recipe; the original is never touched (D-0102, D-0120, D-0143). Small aesthetic audit changes on the plot are deferred (D-0145).
- An audit step changes data before the plot, never the plot's own steps (D-0120, D-0662).
- HOME does not clean data. It never changes an id; the recipe's own `strip` may trim spaces at the ends of an id, and the app is to warn about ids that differ only by capitals or invisible characters (D-0593 to D-0596, D-0946, D-0996, D-1178; that warning is not built, section 19). Cleaning lives in TEST_LAB (D-0596).
- HOME does not generate test data (TEST_LAB) or browse examples (GALLERY). There is no in-app handoff between user spaces: what moves between them moves as a file (a template, an export, a session zip), and GALLERY hands nothing into HOME (D-0008, ADR-093; `developer_workflow.md` section 7).
- HOME shows no raw code: an audit step is a named action, never formula text built from user values (D-0023).
- Typing is kept to a minimum: the reason is the one thing the user must type; selectors built from the data are preferred (D-0116, D-0134).

## 2. The screen

**The frame.** Three columns: the left panel (`#nav_sidebar`), the centre (the theater), the right panel (`#audit_sidebar`). All four user spaces share it (D-0375, D-0381).

| Part | What it holds in HOME |
|---|---|
| Banner (top) | The deployment banner: logo, name (`ui_label`), one line of description, from the deployment file (D-0410, D-0474, D-0482) |
| Left panel | Navigation pills (HOME, BLUEPRINT, TEST_LAB, GALLERY), then an accordion of panels from the slot list of the app features file (section 22): Info, Deployment info, Data analysis templates, Filters, Data Import, Export, Session Management, Alerts (D-0011; ADR-073) |
| Centre | The mode row (Audit only with the audit flag), the notices above the theater, the plots area, the data area with "Table to view" and the data preview |
| Right panel | Pipeline Audit (section 13), only with the audit flag |

**Widths** (D-0375, D-0382, D-0384, D-0386; built, values PROVISIONAL). The centre gets at least half of the window, about two thirds where possible. The left panel defaults to 17 % of the window (190 to 340 px), the right panel to 15 % (170 to 340 px). The user drags a handle to change a width; the width is kept in the browser as a share of the window; a double click resets it. The values live in one place (`app/modules/frame_widths.py`). Look: `rules_css_style_spec.md` section 12.

**The right panel and the mode** (D-0375, D-0377, D-0383, D-0385, D-0991; built). Closed in Exploration; the user may open it by hand, and it is empty there. It opens when Audit mode is entered and closes when Audit mode is left. After a visit to another user space it follows the mode again; a hand choice is not kept (D-0991).

**The recipe banner.** The recipe's `info.ui_label` (the file name when the recipe has none) is shown in the mode row; nothing else of `info` is read there. `branding.show_recipe_name: false` in the deployment hides it (D-0410, D-0470, D-0474, D-0482).

**Accordions in the centre** (ADR-043; built). The plots and the data preview are in two accordions, both open by default. The user folds them; the fold is kept across tab changes and across a visit to another user space (section 21).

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

**A template with a bug is not in the list** (D-0766, D-0760 to D-0768, which refine D-0009 and D-0184; ADR-107; built). Its structure is checked once at start. A template whose structure check fails (a missing included file, a YAML error, a name too long for the Windows path budget with room for the audit suffix, D-1120, D-1126) is listed beneath the selector with its reason and the contact (`info.contact`, else the deployment's contact, else none; D-0079). New template files need a restart; BLUEPRINT and a change of user space recheck changed files. When a recheck drops the template that is open, the selector moves to the first available template with a notice (built, ADR-104 `follow_gate`); whether it should go to the empty choice instead is not decided (ADR-107, open points; see Open for Eve 3). Testing a template before production is a task to study (D-0761, ADR-094 point 7); this gate does not replace it.

**A default named by the deployment that has a bug** (D-0767; built). With the selector visible, HOME opens on the empty choice and shows the named template's error. With the selector hidden, the app does not start and names the problems and the contact.

**Choosing a template loads nothing by itself** (D-1057, D-1058; built). When sessions of the template exist, HOME lists them ("Sessions of this template"): continue a session on its data, or start a new session with data the user chooses. It never opens one by itself. A session is one template content plus one set of main data (D-1062). The session rules are in `session_register.md` sections 5.2 and 9.

**The data is checked when the user chooses** (D-0760, D-0763, D-0764, D-0768, D-0184; built). There is no check of the data at start and no periodic check. A template is never removed from the list because of its data.

| Case | What HOME shows |
|---|---|
| A file is missing | The table and the missing file are named; nothing is built; the user provides the file (Data Import, or where the recipe expects it) and chooses again (D-0764) |
| A file is wrong (a column missing, a value that does not take its type, a step that cannot run on it) | The FILE is refused, named with its table, the engine's reason and pointers (check it against the declared columns and types; ask the contact) (D-0763) |
| A table with no rows | Valid, with a plain warning beneath the selector (D-0745, D-0970) |
| A metadata file with a repeated id | The file is refused, each id named with its lines (D-0775, D-0828, D-0888) |
| A row with fewer fields than the header | The file is refused as damaged, with the line number (D-0965) |
| A file that is not UTF-8 | Refused, the encoding named; where TEST_LAB is offered, "Test Lab converts it to UTF-8" (D-1177, D-1190) |

A recipe bug and a file problem cannot yet be told apart in every case: a step that cannot run on the data is told as a problem of the file (D-0765; `current_limits.md`).

**Example data** (D-1022, D-1057, D-0967; built, words PROVISIONAL). A template may list example files in `<template id>.data.yaml`. Before the first run on them HOME asks above the theater: "This session uses example data from the template. It is not your own data. Replace it or continue." with one line per table and two buttons. Nothing is built before the answer. "Continue" copies the listed files into the session; "Replace it" opens Data Import. Without Data Import only "Continue" is offered. The rules: `session_register.md` section 5.4.

**Pipeline data** (D-0974, D-1007, D-1049; built, words PROVISIONAL). In a deployment that names a pipeline data file, HOME copies the listed files into the session without a question. All or none: if anything is wrong, nothing is imported and the theater says why. No example data is offered there. The rules: `session_register.md` section 5.5.

**The template copy line** (D-0954, D-1032; built). A line above the plots always says that the session runs on its copy of the template and the day it was taken. There is no button.

**A changed template** (D-0954, D-0958, D-0979, D-1060, D-1061; built, words PROVISIONAL). When the template's content differs from the session's copy (a comment-only edit does not count), HOME shows one amber notice above the theater before anything is built from the changed template: the template's name, the day its files changed, the parts that differ, and two buttons, "Keep my copy" and "Start a new session on the new template". There is no update button (D-0958). The new session keeps the old one unchanged and listed (D-1061, which replaces the delete part of D-1028). Rules: `session_register.md` section 4.1.

**The opening build** (D-0326, D-0334, D-0335, D-0336, D-0343, D-0363, D-0372, D-1002; built). When a template opens, HOME builds and stores every table and draws every plot once as the proof that it draws. The first opening shows a progress line in plain words ("tables 12 of 24, plots 5 of 17"). While a template opens, the screen does not keep the previous one (D-0372). The session's copy is checked at every opening (D-1002).

- A plot that receives more than 1,000,000 rows gives a plain warning; nothing is refused (D-0336, D-0363).
- A table that cannot be built or a plot that cannot be drawn does not refuse the template. A notice names it and the reason, says it may be a problem of the data file, and stays on the page above the theater; the plot shows its own error in its place (D-0766; ADR-107).
- The toast "loaded" is shown only after an opening that found nothing.
- What is built and how it is stored belongs to the data engine document.

## 4. The two modes and the header

**Two modes, exclusive** (D-0016, D-0179, D-0180, D-0310). Exploration is for looking. Audit mode is the only way to change data, a plot or an export (D-0016). There is no "My view" any more (D-0179).

**The mode row** (D-0852, D-0653, D-0655; D-0652 is the direction and is PROVISIONAL, to be confirmed as a whole; built, words PROVISIONAL). A row at the level of the recipe title: the title on the left, the control "Exploration | Audit" on the right, centred vertically, with two options of equal width and a tick in text on the open one. One caption line under it says what the open mode does. The control is a labelled radio group (keyboard arrows change it). Without the audit flag there is no control: the app is always in Exploration. Look: `rules_css_style_spec.md` section 13.

**Defaults** (D-0365; built). HOME starts in Exploration with "Table to view" on T3. A restored session that holds audit steps opens in Audit mode.

**Switching mode clears the exploration filters** with a notice; the audit steps are kept (D-0361). Leaving Audit mode forgets the item shown and ends a trial (sections 10, 11).

**"Table to view"** is shown in Exploration only, below the plots area and just above the data preview (D-0310, D-0851, D-0860; built). It is hidden in Audit mode, where the item shown decides the table (section 10).

**Compare** is one switch above the plots, in Audit mode only (section 14).

## 5. Exploration

**The plots** (ADR-043; D-0019, D-0180, D-0327, D-0802; built). Group tabs come from the template's `analysis_groups`; each group has plot tabs. No tab is hard-coded. Each plot shows one version only: the Result, drawn from its T3. There is no choice of plot version, and an exploration filter never changes a plot. Exploration keeps its own tab when the user comes back from Audit mode (D-0802).

> Reading of D-0019 ("Exploration has ONE plot"): one plot VERSION, the Result (D-0180: no button to select a plot version). Exploration keeps its own tabs (D-0802). The "tabs stay in Exploration" part of D-0657 is PROVISIONAL, not Eve's (D-0668); D-0657's own part is "no tabs in Audit mode". The lines agree; the mark "D-0019 refined by D-0180, D-0802" is in the list for the ledger batch (Open for Eve, end).

**"Table to view"** (D-0310, D-0311; built). The data choice of the open plot: Source, T1, T2 or T3.

| Choice | The data preview shows |
|---|---|
| Source | A source table as read from the file; a second list "Source table" picks which one |
| T1 | The table the open plot reads, after tier 1 |
| T2 | After tier 2 (equal to T1 when the table has no tier 2 steps) |
| T3 | The Result data (T3): what the plot is drawn from |

Plots never show T1 (D-0001).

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

**Notices in Exploration** (built, words PROVISIONAL). Under the Filters buttons: "Exploration: filters change this table only, never a plot. Nothing here is exported." The Export panel repeats that exploration is not exported.

**Built differs: the notice by configuration** (D-1263, DECIDED IN PART: the two Exploration texts; agreed 2026-11-12, `home_preview_filters.md` lines 84-86). The agreed design has two texts and never names a function the configuration lacks: without Audit mode, "Filters here change the table you are looking at. They are not saved and never exported. The plot is the Result and does not change."; with Audit mode available, the same text plus "To change a plot, use Audit mode." Built: one text for every configuration (`app/handlers/filter_and_audit_handlers.py:748`, `app/handlers/home_theater.py:2063`), which matches neither agreed text; the sentence "To change a plot, use Audit mode." is not in `app/` (text search).

**Reshuffle** is not offered in Exploration (D-0341).

## 6. The Filters panel

One filter form, mounted once, in the left panel, in both modes (D-0893; built). In Exploration it makes exploration filters. In Audit mode the same form stages the condition of an audit step, which is tried in the step bar (section 11). Only the widgets are shared; the two uses behave differently.

**The rows.** "+ Add" puts a row (column, operator, value) in the staged list; "Apply" (Exploration) makes the staged rows the applied list; a bin on a row removes it; "Reset" clears both. A staged row carries the key of the table it was built on (section 10).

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

**Values keep their type** (ADR-104 point 7, D-0863; built). The panel stores the real value, in the type of the column. What the user types is trimmed of spaces at both ends; a value picked from the list is never trimmed (D-0626). A value that is only spaces counts as no value (PROVISIONAL).

**Missing values** (D-0042, D-0043, ADR-103; built). Every filter states `na: keep|remove`; there is no default in the step. The tick "Keep the rows with no value in this column" is preselected by operator (`!=` and none-of: keep; the others: remove), and the user can flip it. Under it the dialog counts the missing values and the NaN of the table. The text "NA" in a text column is a value. The step reads "rows with no <column> records are removed" or "... kept" (D-0811; one function for every place it is shown). NaN is counted on its own ("a failed calculation"), never folded into missing, and `na` does not touch it (ADR-103 point 5). A stored step or row without `na` is read as `remove` (ADR-103; contract section 8).

**Empty text is not missing** (D-0865, D-0988; built, words PROVISIONAL). For a text column that holds the empty text: "Empty {column}: N rows, not counted as missing. Treated as text in this recipe." When the recipe has missing-value words, they are named.

**Between** (D-0503, D-0504, D-0505, D-0915; built). Both ends start empty, and "+ Add" refuses the row until both hold a value: "Give both values for 'between': the lower and the upper. Nothing was added." (PROVISIONAL). Under the boxes a line states only the data: "The column runs from X to Y", "All values are X", or "No number in this column (all missing)"; it must never say something false (D-0915).

**The value box is redrawn only when its kind changes** (D-0503, D-0505, D-0506; built). A change of operator within the same kind keeps what was typed. At a change of kind the box starts empty.

**Whole numbers** (D-0812, D-0869, which confirms the PROVISIONAL D-0864; built). In the Filters dialog a decimal column whose values are all whole is shown as whole numbers ("2024"). The stored and compared value does not change, and the data preview shows the true type.

**Typed or pasted ids** (D-0134). Only where a selector cannot do it, with the report "n ids matched, m not found".

## 7. The data preview

The same preview serves both modes. In Exploration it shows the table of "Table to view"; in Audit mode the item shown (section 10).

**The title and the badge** (D-0488; built, words PROVISIONAL). The title names what is shown ("Data Preview: <name>"). A badge says what the panel shows ("Viewing: T2", "Plot: Result", "Plot: Audited") with "identical to" lines ("T2 identical to T1"). In Audit mode the badge says original, audited or "TRIAL, not applied". The badge is never part of an exported image.

**The two facts of every preview** (D-0488; built). The row count ("N rows", or "Showing 100 of N rows" when "All rows" is off), counted on the same table the grid is cut from. When the column chooser hides columns: "N column(s) hidden; add them back in the column chooser". In Audit mode an unselected column is a drop candidate: "N column(s) not shown, not dropped; ...". The hidden-columns sentence is shown only when the chooser belongs to the table now shown (D-0050).

**Rows** (built). 100 rows by default; "All rows" in the header shows all. A click on the switch does not fold the panel.

**The column chooser** (built). Hides columns in the preview only. In Audit mode the columns not selected are the candidate of a column drop (section 11); its label reads "Columns (deselect to drop: use the bar above)" (D-0878, PROVISIONAL).

**Tables no plot reads** must be viewable in the preview (D-0457). In Audit mode they are places like any other (section 8). How Exploration reaches them is not decided.

## 8. Audit mode: the model

The model, in six sentences (D-0662, D-0675, D-0553):

1. An audit step is applied in data, never in a plot.
2. Where it is applied is a place: a table at T1, at T2, or the Result data (T3) of a plot.
3. The scope of a step is the place or places the user chooses in "Path of the data". Nothing else says where a step goes (D-0531).
4. What is built from a place follows by the recipe and is shown as information; it is not chosen and not ticked.
5. At most one place on a path. Several places only for independent histories: the first places of several original tables (D-0547, D-0549, D-0555). A step wanted in several plots separately means choosing the Result data (T3) of each.
6. What the user verifies is the table at the place.

**Two kinds of step** (D-0022, D-0322). A condition on rows (filter by a value or a list of values) and a column drop. A removal by key is the third kind the check of an audit recipe allows (D-0322).

**One mechanism at every tier** (D-0535, D-0541, D-0618; built). Every step is a node with its place (`T1:<table>`, `T2:<table>`, `T3:<plot>`). A step is added at the end of its tier (D-0146, D-0355). Steps run tier 1, then tier 2, then tier 3, and inside a tier in the order added (D-0096).

**The audit copy** (D-0040, D-0102, D-0135, D-0954, D-0977; built). HOME builds an audit copy of the session's recipe from the applied steps and reads its tables. The original steps are never changed or removed there (D-0102). The audit copy's file form belongs to the export document (`export_specification.md` section 4).

**What HOME reads in Audit mode** (D-0622; built). The plot, the T3 view, the column chooser, the filter form and Compare's audited pane read the audited table. T1 and T2 show the audited table where an applied step changes it, the original otherwise, and the badge says which. Source stays the file as read. A step that cannot run shows its error at the plots it reaches; the rest stays usable.

**The metadata is not a place** (D-0632, D-0899; built). No audit step is written there; it shows only as "+ meta" on a table that takes it in. A stored step at the metadata is refused at its first read, with a plain line at the plots it reaches; the user removes it.

**A source file is not a place** (D-0842; built). It can be shown read-only; the screen says so.

**A table no plot reads is a place** (D-0451, D-0627, D-0675; built). It can be chosen and shown; its card says no figure changes, and its audited file is in an export made in Audit mode.

**Recipe change** (built; task AUDIT-STEPS-SURVIVE-RECIPE-CHANGE; D-0814). A change of template sets the steps aside for their own template, with a notice; they come back when the user returns to it. A step is never applied to a table of the same name in another template.

**Purpose of the audit** (D-0094, D-0199, D-0200). Small changes in the data for publication-ready figures, not data exploration. The user is advised to try and add one step at a time. The help says "the place you choose expresses your intent", with examples.

**The place decides which rows a step sees** (D-0197, D-0198; built as the place model). A step sees the rows of the table at its place: at T1 the user may see 28 samples, at T2 only 21, because the template's own steps run in between. To remove a set of samples everywhere, the user writes the step as early as possible in the lineage. An earlier place covers the later ones only within one chain, only while the column is unchanged in between, and never in another chain; these three cautions are to be tested (D-0198).

## 9. Path of the data (the lineage panel)

In Audit mode only, a collapsible panel "Path of the data" below the mode row; it is open on entering Audit mode (D-0629, D-0644, D-0655; built, words and colours PROVISIONAL). It is never drawn without the audit flag.

**The list** (D-0645, D-0866; built). Grouped by independent graph, in data-flow order (a table before what is built from it, plots last). One line per node: a plain name with a short tag ("Summary: Table, T1", "AMR Heatmap: Result data, T3", "Source file", "Figure"), "no plot" for a result table no plot reads, the number of its graph, and "[+ meta]" for a table that takes the metadata in. Names come from the recipe's `ui_label`, else the id with underscores as spaces; equal names get the id in brackets.

**The map** (D-0629, D-0634, D-0898, D-0916, D-0925, D-0926; built). One dot per node, arrows left to right. A square is a table, a circle is a figure.

| Mark | Meaning |
|---|---|
| Grey | Can be viewed, not edited: a source file, a figure, a table that is not a place |
| Teal | An editable place whose lineage can be followed |
| Red | A place whose lineage cannot YET be followed (an anti, right, full or cross join, D-0452, D-0454, D-0844); it is still editable (D-0925) |
| Black | The current selection |
| Amber | Built from the selection |
| `*` | The place holds an audit step |

Each meaning is said once, in the legend above the list (D-0854, D-0916; built). A hover or keyboard focus shows an outline and changes no colour (D-0926). Colours and sizes: `rules_css_style_spec.md` section 9g.

**Source files and figures** (D-0631, D-0842, D-0899; built). Source files are grey dots at the start, one per original table, with an arrow into tier 1; the metadata is not drawn as its own source. A figure is a grey circle after its Result data. Neither can be chosen; each has its own "Show".

**Headings** (D-0810; built). A map column is a level, not a tier: "Original tables" or "Level N", with a hover text. D-0859 asks for T1, T2, T3 instead of "Level N"; not built (see Open for Eve).

**The tag of a joined table** (D-0813, D-0948, D-0998; built). It lists the tables it is made of in the order of its join steps, from the base table: "= FastP + meta + ResFinder". A join the app does not follow carries its kind in brackets ("(full)", "(self-join)"); left, inner and semi carry none. The text area lists the numbered steps with their kinds and keys, and says that a repeated key on the right adds rows.

**The text area** (built). For the node hovered or focused (else the chosen place): name and tier, what it is, the number of columns, why it cannot be chosen, what is built from it, and the steps between it and each result.

**Choosing** (D-0547, D-0655, D-0656, D-0803, D-0890; built). One chosen place per independent graph; a second click in the same graph replaces the first. "All original tables of this group" chooses the first places of a graph. A count line says "Built from here: N other tables and M plots" (PROVISIONAL). A node that cannot be chosen says why.

**Whole recipe / Around my selection** (D-0627; built). One chosen place shows its lineage back and forward in a compact layout; several are shown at their places on the whole map.

**How a column is followed through the lineage** (D-0351, D-0352, D-0353, refining D-0325 and D-0347). The engine's plan says where a column exists and its type. Beside it, the walk reads a short fixed list of what a step writes (a rename, the keys and suffix of a join, the columns of a drop or a select), checked against the plan. When the two disagree, the column is shown grey with the reason, never guessed, and a test on every shipped template fails (D-0351). A column is judged at the tier it is on; two renames inside one tier are the same column (D-0352; what holds across tiers is a coordinator's reading that Eve was asked to confirm). A column recomputed under its own name is the same column with a note, for example "one row per group after this step; a filter here removes groups, not rows", and the rows affected are shown before the user confirms (D-0353).
Built: the walk and its notes exist as data (`libs/utils/src/utils/lineage_walk.py`, `step_effects.py`; tests `test_lineage_walk.py`, `test_step_effects.py`); a condition that does not fit a place is named at Try (section 11). Not built: the screen that showed the grey column and the note was the audit dialog, removed by D-0675; no screen of today shows the note (no use of the notes in `app/`, text search). The rows affected per place are shown by the trial (section 11).

**Moving around** (D-0644; built). Pan by drag or arrow keys; zoom with buttons, + and -, or Ctrl and the wheel; reset with "Reset view" or 0. Drag handles resize the list, the map and the text area; the sizes are kept in the browser.

**Decided, not built:**

- Better names for "source file" and "origin table", more vertical spacing between branches, and "shown" and `*` both under the table with `*` visible beside "shown" (D-1171).
- After the demo: a lineage place for plots that is not selectable yet (D-0853); better selecting and showing on the map (D-0855, D-0868); a way to show several chosen places (D-0804); a review of the colour meaning (D-0862); a study of following a full join (D-0887, D-0897).

How the lineage is computed (the walk, the readings of a step, renames) belongs to the data engine document.

## 10. What is shown in Audit mode

**Choosing only stages; Show shows** (D-0655, D-0656, D-0805, D-0868; built). A choice in the lineage changes nothing in the preview, the plots or the filter form. The chosen places are listed under the panel's bar ("Chosen places"), each with "Show". "Show selection" shows the first place clicked. "Show" makes a place the item shown.

**Several chosen places** (D-0803, D-0890; built, words PROVISIONAL). The first clicked is shown; the band says "First clicked shown, N other places not shown. Select individually to show." The user shows one place at a time to verify it.

**The item shown** (D-0653, D-0655; built). A table node shows its table (audited where an applied step changes it, original otherwise). A plot node shows its Result data (T3). With nothing shown, the table the open plot reads is shown. Every reader of "the table on screen" asks one reader (`audit_place_view`): the preview, its title and badge, the column chooser, the filter form, the band.

**The band** (D-0806; built, words PROVISIONAL). An amber line above the preview names the item shown and its state. The three states are always in words: "Original Recipe", "Audited: Steps applied to Recipe", "TRIAL: Nothing applied, saved, nor exported." It also says "No plot reads this table.", or that the open plot is not built from it. After a Restore it says "Restored session: N audit steps are applied." until the user shows something.

**One plot area, no plot tabs** (D-0657, D-0808, D-0850, D-0867, D-0877; built). In Audit mode the plots area shows one item.

| Item shown | Plot area |
|---|---|
| A plot | "Plot shown: <name>", the audited plot, its badge, Reshuffle when the plot has a random layer, and Compare |
| A table plots are built from | A note: "No figure: <name> is a table, not the Result data (T3) of a plot.", the plots built from it named as information, and "To see a figure, choose a plot in Path of the data and press Show." |
| A table no plot is built from | An empty plot holder, muted and centred: "No plot for this table". Not an error (D-0867, D-0877; `rules_css_style_spec.md` section 17) |

D-0850 point 1 (a table shows a plot only when it is that plot's own target table) is not built; D-0877 keeps the note for a table with plots. The words are kept short and judged in the UI (D-0809).

**The plot shown is the open plot** (built). Every reader of "the open plot" (the filter form, the trial, the column chooser, the badge, the right panel) reads it. While a table is shown no plot is open.

**The condition belongs to the table** (D-0654, D-0839; built). A staged condition is kept when the same table is shown again (also through another plot that reads it). When another table is shown it is cleared, with a notice that names the cause. While a trial exists, showing another item keeps the condition and the trial (D-0839); Try then refuses rows built on another table.

**Leaving Audit mode** forgets the item shown; it is never saved (D-0302). Exploration gets its own tab back (D-0802).

## 11. Creating a step: the step bar and Try

**The one way** (D-0662, D-0672, D-0782; D-0663 replaced in part by D-0782; built). A step is created in one way, one at a time: show an item (and choose the places), stage the step, Try it, give the reason, then "Confirm and add" at each place. There is no pop-up of plot choices, no "Send to Audit", no staged cards and no separate Apply (D-0672, D-0675).

**The step bar** (D-0663 as replaced in part by D-0782: the reason and the add moved to the entry of the right panel; D-0893, D-0841; built, words and layout PROVISIONAL). A region "Create an audit step" with the data preview, in Audit mode only:

1. The band (section 10).
2. The switch "Step to create": "Condition on rows" or "Drop columns". One kind at a time (D-0672).
3. The step in words: the staged rows, or the columns the chooser does not select.
4. The one button "Try". When it cannot be tried it is off, with one plain sentence: no row staged; no table or Result data shown for a drop; no column deselected (D-0840, D-0878).
5. The fold-out of the answer (the places, what the step does there, "Discard"); it can be folded and scrolls inside 40 % of the window.

The condition form stays in the Filters panel; the column drop is next to the table (D-0893; the form in the bar is not to be built). The order of the step bar is revisited after the demo test (D-0841). Look: `rules_css_style_spec.md` section 16.

**A drop at every tier** (D-0781, D-0878; built). A column drop can be tried at a T1, T2 or T3 place, scoped like a condition.

**Try refuses, and nothing is tried, when** (D-0803, D-0842, D-0358, D-0861, D-0927; built, words PROVISIONAL):

- the item shown is a source file or not a place;
- places are chosen and the place shown is not among them: "First clicked shown, N other places not shown. Select individually to show. Nothing was tried.";
- the condition does not fit a place (the column is not there, or has another type), named;
- a drop removes a join key that a later join still needs (D-0358, D-0861, which replaces D-0843; D-0371 is replaced in part by D-0927: the refusal shows the reason and blocks nothing else);
- a drop removes a column a later step or a plot reads (D-0927). This replaces an earlier design in which a broken plot said "column X was dropped by audit step N" (`home_audit_steps.md` lines 310-316), for new steps only: steps already written (a restore, the template's own steps) are not judged again. A drop that passes keeps a warning that the app cannot read formulas inside steps (D-0781).

**The trial** (D-0656, D-0837, D-0838; the count per place is D-0650, PROVISIONAL; built). The engine computes the effect at every place tried. A line "Counting the rows each place loses..." shows from the click. The fold-out gives, for each place, the rows (or columns) the step removes there ("removes no row" said plainly) and what the places reach, as information. It says "Try is a test. To apply, press Add." (D-0837, D-0860). A Try needs no reason (D-0838).

**Warnings of a trial** (block nothing; words PROVISIONAL):

| Case | Warning |
|---|---|
| No row removed | "No row was removed here. Either nothing matched, or the step is at a wrong place." (D-0816, D-0845). Not built: the trial says only "removes no row" (`app/modules/audit_try.py:261`) |
| The same step already applied at the same place | A warning, not only "0 rows removed" (D-0819) |
| A value computed earlier in the tier (z-score, mean, rank) | One sentence: it still includes the removed rows (D-0820). Not built (after the demo) |
| A removal after head, sample or unique | One sentence: it does not bring other rows in (D-0821). Not built (after the demo) |
| A join with no tier 2 steps | The step may create its tier 2 (D-0818). Not built: a T2 of a table with no tier-2 steps is not a place today (`app/tests/test_audit_drop_at_tables.py:79`); see Open for Eve 4 |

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

The flow reads left to right (D-0778; built): build and Try on the left, check the places in the centre, give the reason and add on the right. The entry sits at the top of the Pipeline Audit panel.

**One decision, one reason** (D-0782, D-0026, D-0920; built, words PROVISIONAL). The reason is typed once and written as the comment of the step at each place. Once the first place is written the reason is locked. Hashtags are a suggested convention (D-0026).

**"Confirm and add" per place** (D-0782, D-0815, D-0677; built). One act per place: it records "User verified" with the moment of the click and the initials, and writes the step at that place only. The initials are typed once per session and not checked ("not recorded" when none). The button is enabled only with a reason that is not empty and not only spaces; when it is off, one line says why.

**An optional note per place** (D-0782 point 1; built). It is written on the step of that place only.

**After each Add** (D-0782 point 3; built). The trial of the places still pending is recomputed on the new state, and a notice says so. When the last place is written, the staged condition and the reason are cleared.

**The counter** (D-0782 point 4; built). "Step '<condition>': written at 2 of 4 places. Still pending: <names>. Nothing is written at a pending place." The pending places are derived, never stored twice.

**Leaving with places pending** (D-0782; built). Discard, or a new Try that replaces the trial, asks once: "N places have no step. Leave them out?". Any other end of the trial gives one notice naming the places without the step.

**What is saved** (D-0302, D-0672, D-0680; built). Each Add and each removal saves the session. Only added steps are saved; a trial or a staged condition is not. The save format belongs to `session_register.md` section 7.

**Not offered:** a different reason per place (that would be two decisions).

## 13. The right panel: Pipeline Audit

**It follows the item shown** (D-0657, D-0779, D-0807; built). A plot: "My Adjustments - <name>" with the steps it is built from, at any tier. A table: its heading as the lineage writes it, with the steps written at that table or above it on its path.

**One accordion per tier** (D-0779, D-0647; built). A table at T1 has Tier 1; at T2, Tiers 1 and 2; a plot, the tiers of the table it reads and its own Tier 3. A panel holds the recipe's own steps of that tier (violet), then the audit steps written there (another colour, under "My adjustments" in bold blue). The title counts both: "Tier 2 (3 recipe steps, 1 audit step)". All open when drawn; what the user folds is kept when the panel redraws.

**An audit step card** (D-0670, D-0681, D-0782, D-0920; built, words PROVISIONAL). "Written at <name>: Table, T1" (and for a table how many plots are built from there); the condition in words; the reason; "User verified (time, initials)" or "not marked as verified"; a line when its decision is written at some places only ("Written at 1 of 3 places of this decision; not at: ..."); a bin. When the decision is written at several places, the card says so before the bin is used (D-0920). A filter on a join key carries a key warning on its card and in the report; the operator is kept as the user chose it, never turned into its opposite (ADR-049 as amended, contract section 12g.3 and 12g.5, `app/handlers/audit_stack.py:352`; built).

**Removing a step** (D-0780, D-0790, D-0817, D-0684; built). The bin removes the step at that place only; the other places keep it until the user removes it there. No reason is asked. The session is saved, the audit log records the removal, and the notice names where the step is still written.

**Exploration.** The panel is empty there (D-0383). The Pending badge and Apply no longer exist (D-0377, D-0672).

**Seen elsewhere:** a step written at a table no plot reads is listed on every plot with "No plot is built from there, so no figure changes. ..." (D-0627).

**"Remove from all the data"** (D-0416, D-0498 to D-0501, D-0695). Built as a library step only: it writes the removal at tier 1 of the places left ticked. There is no screen; the user selects the first places of the independent graphs in the lineage and applies there (D-0695).

**Not settled:** whether the per-table sample counts and the check line of D-0097 still belong in the panel (see Open for Eve).

## 14. Compare and Reshuffle

**Compare** (D-0018, D-0147, D-0671; built, words PROVISIONAL). One switch "Compare with the original", above the plots, left-aligned, in Audit mode only and with the comparison flag; absent otherwise, never greyed. It shows two panes: "Original (before your audit steps)" and "Audited (after N steps)", where N counts the applied decisions that reach the plot ("Audited (no steps yet)" with none). The panes may stack when narrow. The data preview stays one table.

**Compare beside a trial** (D-0671; built). The left pane is "Before this step: your applied steps" (or "no earlier step, so the same as the original"), the right pane the trial. A switch "Show the original on the left" puts the original there.

**Reshuffle** (D-0341, D-0052, D-0056; built). The button is offered only in Audit mode, for a plot with a random layer, and hidden when the recipe fixes the seed. A pinned seed is kept per plot (`t3_plot_overrides`) and listed in the export as a plot seed. How a reshuffle is written as an audit step is not decided (D-0341). The seed rules belong to the plot engine document.

**Removed:** the Plot Style panel (colour, shape, fill) and its pop-up (D-0665). Small aesthetic changes are deferred (D-0145).

## 15. The audit log as HOME shows it

The log exists for every session (D-0673, D-0679, D-0683, D-0894; built 2026-12-01). It records each step added and removed, with the place, the reason, "user verified" with who and when, and all the ids of removed rows (D-0688, D-0689). A tried step has no record (D-0783). HOME shows:

- the initials box, typed once per session, used by "Confirm and add" and the log (D-0677);
- the log's size warning, when a record or the file passes a limit; it cuts and blocks nothing. Its limits, words and place are open (D-0689). Built with PROVISIONAL limits: a notice above 1 MB for one record and 10 MB for the file, a strong warning above 10 MB and 50 MB (`app/modules/audit_log.py:57-58`), as proposed in `studies/scratch_records_2026-11/panel/audit_log/DESIGN_FOR_THE_OWNER.md` lines 136-150;
- the delete confirmation of a session, which says the log goes with it (D-0683).

The file, its records and its copy in every export: `session_register.md` section 12 and `export_specification.md` section 8. Times are local with the UTC offset (D-0928).

## 16. The Data Import panel and the metadata update

**The panel** (D-0034, D-0763, D-0720, D-1034; built, words PROVISIONAL). Gate: `metadata_ingestion_enabled`; the multi-file part also needs `import_helper_enabled` and `data_ingestion_enabled` (section 22). The user uploads files and assigns each to a table.

**The check, before anything is written** (D-0763, D-0965, D-1190; built). Each file is read whole by the ingestion as the data of that table: format by name, declared columns, types, missing-value words. The refusal is the ingestion's reason in plain words; for headers the way out is written for the person who uploads. An undeclared extra column is accepted (D-0374: HOME tells nothing about it).

**The format** (D-1000; built). A file must have the format its table is read from (`.tsv`, `.parquet`). A comma-separated or Excel file is refused with what to do. Converting a file for the user is not decided.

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
| After a template is chosen | "Sessions of this template": "Continue this session", "Start a new session with data I choose" (D-1058) |
| Session Management panel | Cards grouped by template: the editable label (Enter saves: "Name saved."), the data files with dates and size, the metadata version, the audit ("none yet", or steps and saves), "last used" (D-0724, D-0728) |
| Above the cards | One quiet line when the stored sessions pass 10 GB or 20 sessions; it deletes and blocks nothing (D-0994, D-0997, D-1015, D-1172) |
| A card | Restore, Export session (zip), Delete with a confirmation that names the data files, their size and the logs that go with it (D-0378, D-0683, D-0982) |
| The panel header | Import session (zip) |
| A refused session | A red card with the reason and only Delete (D-0742, D-0962) |

**Restore** (D-0711, D-0712, D-0960, D-0961, D-1032; built). The user always presses Restore; HOME does not reopen a session after a reload (D-0950). A refused Restore applies nothing and says why in one plain line. A restored session runs on its own copy of the template, with an amber line and no button back (D-0947, D-0959). The audit's name is "Audit of <session label>" (D-0728). One audit is shown (D-0718, D-0944).

**Deleting the session the view is on** clears its audit steps from the view, with one notice (built).

## 18. The Export panel

The bundle's content and its checks are in `export_specification.md`. HOME shows (D-0288 to D-0301, D-0389, D-1250; built, words PROVISIONAL):

- **Fields:** the bundle label, quality, plot format (default SVG), report format (default HTML), plot width and height (D-0294). There is no scope choice: every export holds all plots (D-0292).
- **Two ticks**, "Publication" and "Reproducibility", and one Export button; at least one tick must be on, else the button is off with a reason (D-0298, which replaces in part D-0295 and D-0013). A short line beside "Reproducibility" warns about raw data; no confirmation box (D-0301). **Built differs:** the panel has ONE checkbox, "Also include a reproducibility/reimport bundle", and the publication part is always made (`app/handlers/export_handlers.py:801-804`, read at `:1205`); a raw-data warning exists, but AFTER the export, as a 12-second notice ("This reproducibility bundle includes your actual raw data files ... anonymise it before sharing", `app/handlers/export_handlers.py:1840-1848`) and in the README; the short line BESIDE the tick that D-0301 asks for is not built. `export_specification.md` section 2 marks the same gap.
- **Field memory:** the fields belong to the loaded template and session, are kept in memory only, survive a visit to BLUEPRINT, and go back to the defaults for new data; the label is never remembered (D-0288, D-0291, D-0296, D-0299, D-0300).
- **The button waits** for the server to hold the values, with a plain state; with no session it opens after a short idle fallback with "may not have been received" (D-0270, D-1250).
- **Reminders:** exploration is not exported; when steps exist the export is the Result plus the applied steps (D-0005, D-0327).
- **The id log line:** "This export includes the log of the ids: N warning(s)", red until read (section 19).
- **A changed template or data since the view opened:** nothing is exported; an error notice explains, and the download holds only `EXPORT_NOT_CREATED.txt` (D-0005).
- **Import a reproducibility bundle** sits in this panel. It becomes a session of its template, and the message says where to find it (D-1053; `session_register.md` section 10.4).

## 19. The id warning

When a template opens, HOME runs the three checks of the ids and writes the id log of the session (D-0581, D-0582, D-0585, D-0613, D-0725; built, words PROVISIONAL).

- **Where:** a red block above the tabs, in every configuration, only when something was found: lines added to a table ("missing in original table", then the recipe maker's sentence), ids not in the metadata, lines with no usable id, a log that could not be written, failed checks.
- **Content:** a title, one line per finding, the place of the log, "Show the log of the ids", and "I have read this".
- **The button blocks nothing.** The click is written in the log ("read in the app", the date). Then the block is one quiet line ("Id warnings read on <date>. Show again"). A new template version or new data shows the red block again.
- **Look-alike ids** (D-0951, D-1161, D-1178, D-1205; DECIDED, NOT built: task ID-LOOKALIKE-WARN-1, `tasks.md:119`; `current_limits.md` line 22 says HOME neither warns nor refuses today). When built: one line per kind of detection (invisible character, capitals), even when one group holds the other; the warning recommends TEST_LAB; no id is changed.
- **Export:** a line in the Export panel; README and report say what was found and whether it was read (D-0582).

The completion of the ids belongs to the data engine document; the id log file: `session_register.md` section 12.

## 20. Messages, notices and result lines

**Three levels** (D-0026, D-0059, D-0079, D-0118, D-0149). Information, warning, block (technical only). Errors and warnings look distinct. Warn only when there is a problem.

**One result line per action** (built 2026-12-06, PROVISIONAL). In the Data Import, Export and Session panels the result of an action is one line. A new result of the panel replaces the one before. What one action says is gathered into one line when it ends. A change of template or mode removes the line; a change of session too. A dialog closes when its action ends. The rule and its code: `ui_implementation_contract.md`, "Result lines of the panels".

**Notices that are drawn from the state** need no clearing: the template notice, the session list, the id warning, the trial panel.

**Alerts** (D-0011; ADR-060; built). Every message is also kept in the Alerts panel of the left side.

**While a plot is recomputed** (rules_ui_dashboard.md section 1, "State Feedback"). The rule asks for a dimming overlay with a "recalculating" message. **Built differs:** after an upload there is no such overlay (contract section 9, step 7); the first opening shows a progress line instead (D-0334). Which outputs show Shiny's own busy state is not checked here.

**Plain language** (D-0176, D-0260). An error says what happened and where (template, table, step, column) and gives a "Suggestion: ...". Where a template fails is turned into the file and line in one function (D-0342; DECIDED, not built).

## 21. Coming back to HOME

A visit to GALLERY, BLUEPRINT or TEST_LAB and the return changes nothing of HOME (D-0938, D-0991 to D-0995; built; D-1251 below). Kept: the template, the mode, "Table to view" and the source table, the open group and plot tab, "All rows", the folded data panel, the columns chosen, the staged filter rows, the column and operator of an unfinished row, the value typed in it, the left panels open, the session groups opened; in Audit mode also the item shown, the places chosen, the lineage panel's fold, Compare, the kind of step, a trial in progress and the folded tiers. The value picked from a list, the ends of "between" and the date boxes are kept with the same rule (D-1251; decided; built on branch `task/typed-value-all`, not merged).

Not kept: the right panel opened or closed by hand (it follows the mode, D-0991). A switch of user space ends no trial and clears no filter. "All rows" and the data fold keep their state when the template changes (D-0995).

How this is built (the counter of returns, the list of outputs) is in `ui_implementation_contract.md` section 13.

## 22. What HOME shows per app feature flag

The flags and their cascades belong to the app features document; the authoritative matrix today is `.claude/rules/rules_app_features_flags.md`. What HOME shows:

| Flag | HOME shows |
|---|---|
| `interactivity_enabled` | "Table to view", the Filters panel, the column chooser. Off: no strip, the plots show the Result and the table shows T3 |
| `t3_sandbox_enabled` | The mode control, Audit mode, "Path of the data", the step bar, the right panel. Requires comparison, sessions and export, as a fatal check at start (D-0018) |
| `comparison_mode_enabled` | The Compare switch in Audit mode; requires the audit (D-0018) |
| `session_management_enabled` | The Session Management panel, the session list of a template |
| `export_enabled` | The Export panel; independent of interactivity |
| `metadata_ingestion_enabled` | The Data Import panel (metadata) |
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
| Pure rules (no Shiny) | `app/modules/audit_place_view.py`, `audit_shown.py`, `audit_try.py`, `audit_trial.py`, `audit_add.py`, `audit_places.py`, `audit_view.py`, `audit_run.py`, `audit_tiers.py`, `audit_log.py`, `audit_log_use.py`, `step_bar.py`, `t3_audit_engine.py`, `view_badge.py`, `opening_build.py`, `home_return.py`, `frame_widths.py` |
| Shared with BLUEPRINT | `app/shared/` (the build, the gate, the file check, notices) |
| The lineage | `libs/utils/src/utils/lineage_data.py`, `lineage_layout.py`; `app/src/www/lineage_view.js` |

The handler map and the ownership table are in `rules_ui_dashboard.md` section 6 and `rules_app_structure.md` sections 2 and 6. The UML model of HOME is in `docs/UML/app.mdj` (the diagrams `UI-HOME-*`, `HOME-*` and `DM-KEYS-HOME-AUDIT`; catalogue: `uml_model_plan.md`); a change to the screen is checked against it (`workspace_standard.md`, UML and ADR sync).

## 25. Deferred and later

| Item | State |
|---|---|
| Palette override in HOME | Deferred; not in the UI |
| Auto-label rules (when labels rotate, truncate or hide) | Needs a spec; the axis-text adjustment belongs to the plot engine document |
| Recipe switch (original or audit recipe) | Direction, parked after the demo (D-0694; D-0690 is PROVISIONAL) |
| Plot as a lineage place | After the demo (D-0853) |
| Several chosen places shown together | After the demo (D-0804) |
| Navigation between templates when the selector is hidden | Not decided |
| How Exploration reaches a table no plot reads | Not decided (D-0457) |
| A recipe of tables only | Refused before HOME for now (D-0655 point 6) |
| Making "User verified" required | Not needed: "Confirm and add" records the verification itself (D-0782 point 2, D-0815) |
| A way for several people (beyond initials) | Later (D-0677) |
| A maintenance panel that removes sessions | Deferred (D-0944; task SESSION-REGISTER-S11) |
| Typed value of a list, between ends and date boxes kept on return | Decided (D-1251); built on branch `task/typed-value-all`, not merged |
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
| D-0026 and D-1266: the first list of checks (`home_audit_steps.md` section 19, lines 576-582 and 601-618) | D-1266 (DECIDED IN PART) approves the checks named "in": counts, reach, large removal, used column, no effect or empty, later steps that summarise rows, incomplete removal (C3), technical block. Built or covered: reach (I2, the trial, section 11); used column (W4, refused, D-0927); no effect, in part ("removes no row" is said, D-0501; a repeat at the same place is warned, D-0819; an empty table or plot is not warned); technical block (B1). Not built: counts with entities as well as rows and entities that lose all their rows (I1); large removal (W1, default more than 20 % of rows or entities, a setting); later steps that summarise rows (C1, D-0820, after the demo); incomplete removal (C3: the condition still matches elsewhere, also look-alike values such as `' S2'`, `'s2'`); the tick "I understand" on a warning, recorded and exported (source line 579). Not part of the approved first version: a group under 3 entities (W3) and the census (I3), named "later" in the list she saw; a plot losing a level (W2), never put to her. C2 was withdrawn by Eve on 2026-11-12. See Open for Eve 6 |
| D-0023: the affected plot is the one whose Result data (T3) content differs | Built in part as "table changed / no row changed" in the trial (section 11, D-0822); the per-line "picture changed" is not built |
| ADR-099 (agreed 2026-11-11, `home_preview_filters.md` section 2): the Filters panel header names what it acts on, for example "Filters: T1 table of <name>" | Not built: no such header in `app/handlers/` (text search). The data badge says "N preview filter(s) on, not saved; they change this table only, never a plot" (`app/modules/view_badge.py:147`) |
| D-1265: the reason box offers the tags already used as suggestions, if it does not cost much (DECIDED with its condition) | Not built |
| D-0027: a read-only pop-up per node, in its own window, made by a pure function | The text area of "Path of the data" gives the node's facts (section 9); a pop-up in its own window is not built |
| D-0199, D-0200: the node the user picks expresses the intent | A sample removed early in the lineage is removed everywhere after it; a year hidden only from one figure is a step at that plot's Result data (T3), and the report says so. The sentence goes into the user help with examples (D-0200); the help text is not written |

**Proposals and design intent: no decision of Eve, or conflicting records** (kept so they are not lost; none is to be built without her yes):

| Item | Source | State |
|---|---|---|
| A helper "use the values of this column from the current selection as a list" (remove by an attribute that only some tables have) | `home_audit_steps.md` lines 119-121 (the dialog design of 2026-11-12, gone with D-0675); no ledger line | Not built; today the user filters at a place that has the attribute (D-0197) |
| "Honest checks": a clean result says "no issue found by checks A, B, C", never "safe"; a page on what the audit guarantees and what it does not | `home_audit_steps.md` line 660 (an agent review, D8) | Not built; `home_guardrails.md` is the nearest page; CONFLICTING records: part of "D1-D14 (trimmed)", see Open for Eve 5 |
| "N audit steps active" shown in Exploration and in the plot header | `home_audit_steps.md` line 662 (D10) | Not built in Exploration; Audit mode shows "Audited (after N steps)" (section 14); CONFLICTING records: part of "D1-D14 (trimmed)", see Open for Eve 5 |
| Compare with the same axes on both panes (an option) | `home_audit_steps.md` line 541 (flaw 12, low priority) | Not built; each pane uses its own axes |
| A review gate before an audit export | `home_audit_steps.md` line 657 (D5); intent page O12 | Not built; CONFLICTING records: part of "D1-D14 (trimmed)", see Open for Eve 5 |
| An `audit_policy` block in the configuration (threshold, minimum group size, minimum reason, initials required) | `home_audit_steps.md` line 659 (D7) | Not built; would belong to the app features document; CONFLICTING records: part of "D1-D14 (trimmed)", see Open for Eve 5 |
| The render surfaces of a runtime error: a red card in the plot area with "Inspect data", "How to fix" and a "who" chip; a toast with a detail window; an entry in the audit panel | ADR-079 (agent authority; tasks `DIAG-RUNTIME-*`; the dispatch wired by ADR-094) | Built in part: a plot shows its own error in its place and a notice names it (section 3); the card's parts as listed are not checked |

## Open for Eve

Checked under D-1262: for each point, the ledger (relation fields and the superseded section), the tasks, the history of the questions file, the handoffs and their archive, the design and study files, the session transcripts and the commit messages, as the verification `tmpAI/reports/verify_open_items_C_home.md` (2026-12-12) records. A decision of Eve found outside the ledger got its own line (D-1263 to D-1266). What remains below is open or has conflicting records, shown side by side.

1. **The right panel per tier and the per-table counts (OPEN).** Records: D-0097 (Eve, 2026-11-15, answer "a)") asks each table's accordion to show the table name with its Raw and Result sample counts, its recipe steps, the audit steps that reach it with their status, and a check line; D-0084 and D-0085 (Eve) make the "recipe overview" accordions in the right panel with one layout switch to a pop-up; task RECIPE-OVERVIEW-1 (`tasks.md:430`) is still open as "DECIDED 2026-11-15"; D-0097 is not in the superseded section. D-0779 (Eve, 2026-11-29) sets one accordion per tier that follows the place shown and says nothing on counts or the check line; D-0807 (Eve) refines it. Built: per tier, no counts (contract section 12g.6). Question: are the sample counts and the check line still wanted, and where? Options: (a) add them to the tier panels of D-0779; (b) drop them, because the trial and the counter of the entry already show the rows per place; (c) keep D-0097 for later. Recommendation: (b) for now (the counts are shown where the step is applied, D-0501), and record that D-0779 replaces D-0097. Ledger lines checked: D-0084, D-0085, D-0097, D-0501, D-0779, D-0807.
2. **Headings of the lineage map (CONFLICTING RECORDS).** Side by side: D-0859 (Eve, 2026-11-30): "can we have T1, T2, T3 instead of Level 1 ...", after the demo if time is short; nobody replaced it in her words. D-0810 (Eve "yes" to a proposal that read "Level T<x>"; built as "Level N"). D-0891 (2026-12-01): her answer to the question of a column that MIXES tiers was "use case please"; the scribe recorded it as "withdrawn, already decided by D-0810". Task LINEAGE-TIER-NAMES-T1-T2-T3-1 (`tasks.md:751`) carries the T1/T2/T3 name but its text says "heading as D-0810". Code: "Original tables" and "Level N" (`libs/utils/src/utils/lineage_layout.py:239`). A map column is a level and can hold several tiers (contract section 2). Question: keep "Level N" with the tiers in the hover text, or label by tier where a column holds one tier only? Options: (a) keep "Level N" (as built); (b) a tier label where the column holds one tier, "Level N" elsewhere; (c) tier labels everywhere, which needs a layout by tier. Recommendation: (b): it follows D-0859 where it can be true and keeps "Level N" for the mixed case D-0891 left open. Ledger lines checked: D-0810, D-0859, D-0891.
3. **A recheck drops the template that is open (OPEN; deferred in part by Eve).** Records: built, the selector moves to the first available template with a notice (`follow_gate`, `app/handlers/recipe_gate_handlers.py:40`, test `app/tests/test_recipe_gate_handlers.py:17`; ADR-104). ADR-107 lists the case as open (`architecture_decisions.md` line 5437). D-0767 (Eve) covers only a named default at start (the empty choice); D-0765 keeps the empty choice always offered; D-0762 says HOME never opens a template by itself. D-0846 (Eve, 2026-11-30) defers "where HOME goes after a BLUEPRINT save" to the BLUEPRINT design ("not our problem yet"); D-0847 and D-1144 (Eve) keep BLUEPRINT's recipes apart from HOME's (the app refuses to start when the BLUEPRINT folder is inside HOME's recipe folder), so the usual trigger, a BLUEPRINT save, should no longer touch HOME's templates; `app/handlers/blueprint_handlers.py:280` still calls the recheck today. Question: when a recheck (on a change of user space or a new choice) drops the open template, should HOME go to the empty choice? Options: (a) the empty choice, with a notice that names the template and its problem; (b) the first available template (as built); (c) leave it to the BLUEPRINT design (D-0846). Recommendation: (a), because HOME never opens a template the user did not choose (D-0762, D-0767). Ledger lines checked: D-0762, D-0765, D-0767, D-0768, D-0846, D-0847, D-1144.
4. **An empty tier as a place (CONFLICTING RECORDS).** Side by side: D-0346 (Eve; the line says "which she confirmed"; her words "only the lowest tier should be possible to tick"): an empty tier is not a separate place. The superseded section of the ledger: "the principle is not yet confirmed by Eve" for the flow after the dialog (D-0675). D-0818 (Eve, 2026-11-29): a step on a join with no tier 2 steps may create its tier 2 ("it might eg need to add filters in T2 while they would not be possible to write in T1"). Built and tested: hidden (`libs/utils/src/utils/lineage_data.py` lines 10-12; `app/modules/audit_try.py:60`; `app/tests/test_audit_drop_at_tables.py:79`: the T2 of a table with no tier-2 steps is not a place). D-0818 is not built (section 11). Question: is an empty tier 2 a place where a step can be written? Options: (a) hidden (D-0346, as built); (b) shown and choosable when the step cannot be written at T1 (D-0818); (c) hidden in general, offered only for the D-0818 case. Recommendation: (c): it keeps the lineage simple (D-0346) and gives the case Eve named (D-0818). Ledger lines checked: D-0346, D-0675, D-0818, the superseded section (the D-0346 entry).
5. **The trimmed list D1-D14 (CONFLICTING RECORDS).** Side by side: `home_audit_reading_guide.md` records the items D1 to D14 of the agent review (`home_audit_steps.md` lines 651-666) as "accepted (Eve)" in their trimmed form; D-1264 (Eve, "O7 ok- you need to add the definition but fine") accepts O7, which names "D1-D14 (trimmed)", with a condition, and records that the trimmed list was not found as a text in the transcript or the design files. The items it concerns in HOME: honest checks (D8), "N audit steps active" in Exploration (D10), a review gate before an audit export (D5), an `audit_policy` block (D7); they sit in section 25 "Proposals and design intent". Question: which items of D1-D14 are accepted? Options: (a) name them now; (b) treat all four as proposals until a design asks for them. Recommendation: (b), because the trimmed text is not recorded anywhere. Ledger lines checked: D-1264, D-0028.
6. **The checks that D-1266 did not approve, and the order (OPEN in part).** D-1266 (Eve) approves the first version: counts, reach, large removal, used column, no effect or empty, later steps that summarise rows, incomplete removal (C3), technical block. Named "later" in the list she saw: a group under 3 entities (W3) and the census (I3); never put to her: a plot losing a level (W2). D-0501 (Eve, later) says no warnings about the natural consequences downstream. D-0095 (Eve) adds the signals of section 11. Most items are not built (section 25). Question: are W3, I3 and W2 still wanted after D-0501, and in which order are the approved checks built? Options: (a) build the approved checks after the demo, drop W2, W3, I3 under D-0501; (b) build all, W3 and I3 later. Recommendation: (a). Ledger lines checked: D-0026, D-0095, D-0149, D-0501, D-0816, D-0819, D-0820, D-0927, D-1266.

**Marks for the ledger batch** (settled by Eve's later lines; bookkeeping, not a question; the line D-0667 that records part of them is PROVISIONAL):

| Line | Mark | By (Eve's lines) |
|---|---|---|
| D-0016 | replaced in part (Apply/Cancel; "audit mode replaces My view") | D-0672, D-0675, D-0782 (and D-0179 for "My view") |
| D-0019 | refined ("one plot" = one plot version; Exploration keeps its tabs) | D-0180, D-0802 (D-0657 only for "no tabs in Audit mode", D-0668) |
| D-0022 | replaced in part (the tick lines; the two step kinds stand) | D-0675, D-0662 |
| D-0045 | replaced in part (where the copy is kept; the user's file is never touched stands) | D-0720, then D-1034 (which replaces in part D-0720) |

**Not for Eve here: belongs to other documents.**

- **D-0028, the step compiler.** Accepted by Eve with its condition by D-1264 ("O7 ok- you need to add the definition but fine": the definition is to be added). It turns one user step into the registered actions of the audit recipe. It belongs to the data engine document `.claude/design/data_engine.md` (on dev since fe9f8d30), which does not yet mention it (text search): a point for that document's owner.
- **D-0088, re-base before an audit export.** Not resolved: the ledger says it waits for the owner (line 714) and also "replaced in part by D-0712 and D-0662" (superseded section). It belongs to `export_specification.md`, "Open for Eve" point 4.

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
