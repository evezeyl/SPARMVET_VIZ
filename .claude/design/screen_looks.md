# How the screens look

Section numbers of: `.claude/rules/rules_css_style_spec.md`

The looks of single screens and surfaces: sizes, places, classes and colours as built. The rules they follow are in `.claude/rules/rules_css_style_spec.md`:
the palette, type scale, shapes and buttons (sections 1 to 8), and what a screen must keep true (the meaning of each colour, no state told by colour alone,
outlines on hover and focus). Each heading below carries the section number of that rule file; the sentences of a section that are rules stay there, under
the same number. A number cited here is that section of this page or, when this page has none, of the rule file. Read both before changing a look.

## 9. Looks: Panel & Surface Catalog

### 9a. Looks: spv-panel (Standard Content Card)

The default white card for any content area. Add `class="spv-panel"` to the wrapping div.

```
bg: #ffffff | border: 1px solid #e9ecef | radius: 8px | shadow: 0 1px 4px rgba(0,0,0,0.08)
```

All `.card` and `.accordion-item` inside `.theater-container-main` inherit this look automatically.

### 9b. Looks: Theater Header Strip

The white pill bar at the top of the Home Theater (holds the data choice "Table to view").

```
bg: #ffffff | border: 1px solid #e9ecef | radius: 8px | shadow: 0 1px 4px rgba(0,0,0,0.08)
min-height: 44px | padding: 6px 14px | margin-bottom: 10px
```

Class: `.theater-header-strip`

### 9c. Looks: View Title Banner

Heading card used at the top of Blueprint, Gallery, Test Lab workspaces.

```
bg: #ffffff | border: 1px solid #e9ecef | radius: 10px | shadow: 0 1px 4px rgba(0,0,0,0.08)
padding: 10px 18px | margin-bottom: 12px
.banner-title:  font-size 1.0rem / weight 700 / color #345beb
.banner-subtitle: font-size 0.78rem / weight 400 / color #6c757d
```

Class: `.view-title-banner`

### 9d. Looks: Comparison Panes

Compare shows two plots side by side in two equal columns (`.spv-compare-panes`, gap 8px), each under its label.

The classes `.reference-pane` and `.active-pane` are still in `theme.css`; no screen uses them.

### 9e. Looks: Audit Nodes (T2 / T3)

Small tag-like blocks inside the audit stack.

| Node type | bg | radius | padding | font-size |
|---|---|---|---|---|
| T2 inherited (Violet) | `#eef0fb` | `4px` | `2px 6px` | `0.8rem` / weight 400 |
| T3 user (Teal-tint) | `#e6f7f5` | `4px` | `2px 6px` | `0.8rem` / weight 400 |

Classes: `.audit-node-tier2`, `.audit-node-tier3`

### 9f. Looks: Gallery Guidance Pane (Note aesthetic)

Soft yellow "note" look to signal educational/guidance content.

```
bg: #fff9c4 | border: 1px solid #f0e68c | radius: 7px
text: #5f5a3a | header bg: #fff3c4
```

ID: `#gallery_guidance_accordion`

### 9g. Looks: Lineage panel of HOME in Audit mode (PROVISIONAL, D-0634: the exact colours are not decided; the meaning of the colours: Eve, 2026-12-01)

Dots are filled with their colour. The words of a node that the legend already says ("As received, read-only", "figure, read-only", "lineage not followed YET", "not a place") are visually hidden (`.spv-lin-sr`, screen reader and hover text only); the text area keeps its sentence for the node hovered or chosen. Type scale: 0.85rem title, 0.8rem body, 0.75rem notes, 0.65rem tags.

Added 2026-11-26 (PROVISIONAL, the owner's test of HOME in Audit mode): the line "Chosen: ..." is 0.8rem, weight 700, `#0b6358` on `#fff3cd` (the amber tint of section 1e) with no border, only a 3 px left bar in the same dark teal `#0b6358` (contrast 6.45 to 1; the `#ffeeba` border of the PK-warn badge is not reused); the tag "no plot" is `#0b6358` on `#e6f7f5` with `#10a395` (6.46 to 1); what is built from the chosen place has a 4 px outline `#ffc107` (the chosen place `#1a1a1a`, 5 px); the dot beside a list line follows (4 px `#1a1a1a` chosen, 3 px `#ffc107` built); the headings of the columns, the numbers of the graphs and the dots' groups use 10 px SVG text in `#6c757d` (a size of the drawing, not of the page scale); the drag handles of the panel show a grip like the one of section 12 (4 x 40 px here; `#6c757d`, `#345beb` on hover and focus); the zoom buttons are the small white buttons of the lineage bar (`#345beb` text). Where an audit step was written (`.spv-audit-place`): 0.8rem, weight 600, `#1a1a1a`. It is told apart from the chosen place (black fill, 5 px stroke) and from what is built from it (amber `#ffc107` 4 px stroke, amber tint on the line) because those are fill and stroke and the hover is an outline drawn outside the shape, and it goes when the mouse leaves.

Built: the names are "As received" and "App start (T1)" (D-1282, `libs/utils/src/utils/lineage_layout.py`), the rows of HOME's map are wider apart (`HOME_DY`), "shown" hangs under its table and "*" lies under it, or beside it when that table is the shown one (`app/tests/test_home_map_shown_mark_browser.py`).

## 13. Looks: HOME mode row and Compare line (slice 1, 2026-11-26; PROVISIONAL, `theme.css` section 30)

The row at the level of the recipe title is the `.view-title-banner` card (section 9c) with `.spv-mode-row`: padding 8px 14px, the title 1.0rem / 700 / `#345beb` cut with an ellipsis, and the mode control at the right, centred vertically in the whole banner (title line and caption) and with its two options of equal width, so that the tick of the open option does not push its word aside (D-0852, built 2026-11-30, `theme.css` section 30). The caption under it is 0.75rem muted (`#6c757d`).

## 14. Looks: HOME Audit mode: the chosen places, the shown mark and the band (slice 3a, 2026-11-26; PROVISIONAL, `theme.css` section 31)

The **band** above the data preview (`.spv-shown-band`) is the line "Chosen" of section 9g: 0.8rem, weight 700 for its first line (400 for the lines after it), `#0b6358` on the amber tint `#fff3cd`, no border, a 3 px left bar `#0b6358` (contrast 6.45 to 1), radius 4px. The **list of the chosen places** (`.spv-lin-staged`) is a white card (border `#dee2e6`, radius 6px) under the bar of the lineage panel; its buttons "Show" are the small white buttons of the lineage bar (`#345beb` text, border `#dee2e6`, radius 6px, 0.75rem / 600), and "Show selection" is a Type 1 primary button (section 4; height 28px, 0.8rem / 600). The **shown mark** (`.spv-lin-shown`, and the SVG text `.spv-lin-shownmark` with its rect `.spv-lin-shownbg` on the map, 10 px like the headings of the map) is a filled green mark with the word "shown" and a tick in white (`#ffffff` on `#1e7e34`, 5.1 to 1; D-1422, `theme.css` section 44; PROVISIONAL: the green is corrected on screen). The old look (the word in `#345beb` on the Violet tint `#eef0fb` with a `#345beb` border) is read with `git show 1582817ac:.claude/outdated/rules/rules_css_style_spec_shown_mark_2026-12-17.md`.

**Where the mark lies and the frame (D-1171; `theme.css` section 44).** On the map the mark is centred under its own table or figure, hanging from the frame like a tab; the `*` of a place lies under it, and beside the frame when that place is the shown one; the rows of HOME's map are 38 map units apart, so that the mark reads as part of its own table (`HOME_DY`, BLUEPRINT keeps 17).

## 15. Looks: HOME Audit mode: trying an audit step (FLOW-1, 2026-11-27; PROVISIONAL, `theme.css` section 32)

The **panel of the trial** (`.spv-trial-panel`) is a white card (border `#e9ecef`, radius 6px) with a dashed left bar `#1a1a1a`; its heading is 0.75rem / 700 on `#ffc107`; the lines are 0.8rem, the notes 0.75rem `#6c757d`; an error is `#d62828` on `#ffe0e0` (section 1e). The **line of the count** (`.spv-try-counting`) is the line "Chosen" of section 9g (0.75rem / 700, `#0b6358` on `#fff3cd`, a 3 px left bar), shown only from the click on Try until Shiny is idle. The button **Try** is a Type 1 primary button (section 4), "Discard" the grey outline button. The right panel holds the counter (`.spv-trial-counter`), the field "Reason for this step (required, one for all places)" (label 0.75rem / 600), the field for the initials and, for each pending place, an optional note and the Type 1 button "Confirm and add" (`place_add_*`).

## 16. Looks: HOME Audit mode: the step bar (2026-11-27; PROVISIONAL, `theme.css` section 33)

The bar (`.spv-stepbar`, a `role="region"` labelled "Create an audit step") is the white card of section 9a (`#ffffff`, `1px solid #e9ecef`, radius 8px, the card shadow) with the band of section 31 as its first line; the step in words and the sentence of where it is written are one quiet information line (`.spv-stepbar-info`, `#0b6358` on `#d5efec`, 0.8rem / 400); the line that says why Try is off is 0.75rem `#6c757d`; the buttons Try (of a condition in the Filters panel, of a column drop beside the table) are Type 1 (section 4); the fold-out is the trial panel of section 15 as a `details` element (summary 0.75rem / 700, 2px `#1a1a1a` focus outline), its body scrolls inside 40% of the window (`.spv-trial-body`, `max-height: 40vh`).

## 17. Looks: HOME Audit mode: the empty plot holder of a table with no plot (2026-11-30; PROVISIONAL, `theme.css` section 34)

Its font size is the page's default text size, not a value of section 2 that the code sets (not verified by a screen check).

## 18. Looks: The BLUEPRINT screen (slice BP-S18, 2026-12-16; PROVISIONAL, `theme.css` section 37)

The top bar, the start card and the export box (`.spv-bp-bar`, `.spv-bp-start`, `.spv-bp-export`) are the white card of section 9a. The three panels (`.spv-bp-left`, `.spv-bp-centre`, `.spv-bp-right`) are white cards of section 9a, 8px radius; a panel folds by a class on the screen. A count of problems in the tree is 0.75rem / 700 `#d62828`; notes are 0.8rem, small notes 0.75rem `#6c757d`; a refusal is `#d62828` on `#ffe0e0` (section 1e); the shared-file question is `#fff3cd` with a 3px `#ffc107` bar; tables use the scientific table tokens of section 1f (`#cbd5e1`, 0.75rem). **The map of the data (`theme.css` section 38, BP-MAP-CENTRE, D-1385)** is a foldable block (`.spv-bp-map`, a `details`) at the top of the CENTRAL panel, above the tabs: the white card of section 9a (border `#e9ecef`, radius 8px, the card shadow), its summary 0.85rem / 700 `#345beb`; the menu of the selected node (`.spv-bp-mapmenu`) is the `#f8f9fa` bar of section 1a under it; a place with a problem is marked in `#d62828`.

## 20. Looks: The BLUEPRINT Claude helper tab (slice BP-S20, 2026-12-16; PROVISIONAL, `theme.css` section 39)

The tab is the last tab of the centre panel. A line that says why the helper is off or that something was not done (`.spv-bp-helper-off`, `.spv-bp-helper-note`) is the amber tint of section 1e (`#fff3cd`) with a 3px `#ffc107` left bar, 0.8rem. Apply is the primary button, Discard the plain one (section 4).

## 23. Looks: HOME Audit mode: the note "incomplete removal" (questions 322 and 412, D-1650, 2026-12-23; PROVISIONAL, `theme.css` after `.spv-audit-samples`)

The sentences under the counts line of the right panel (`.spv-audit-incomplete`) are the information line of section 20: the amber tint `#fff3cd` with the text `#856404` (section 1e) and a 3px `#ffc107` left bar, 0.75rem / 400. The full list (`.spv-audit-places`, a native `details` element, 2026-12-23, questions 366 to 368) is 0.75rem `#1a1a1a` under them, its summary `#345beb` / 600 with the 2px `#345beb` focus outline.

A box has short parts, each with a bold line (700), and the places of a part are a list (`.spv-audit-incomplete-title`, `-head`, `-part`); no new colour, no new size.

## 24. Looks: HOME Audit mode: the foldable boxes of the right panel (items 495, 637, look v1; PROVISIONAL, `theme.css` section 52)

Existing tokens only. A box (`details.spv-sec`) is white with a 1px `#dee2e6` border, radius 6px; its title is the grey `#a0a0a0` of the panels on the left, 0.85rem / 700; a part inside it (`details.spv-sec-part`) has a white title 0.8rem / 700 under a `#e9ecef` line; the number of a title is 0.75rem / 700 at the right. A closed box shows a right-pointing triangle, an open one a down-pointing one; keyboard focus is a 2px `#345beb` outline. A warning on a title (`.spv-sec-warn`, 0.75rem / 700, a 3px left bar) starts with "!": amber `#fff3cd` with `#856404`, red `#ffe0e0` with `#d62828` (not applied), teal `#0b6358` on `#fff3cd` (not finished); it is hidden while its box is open, and so are the numbers beside a title ("20 recipe · 1 audit", "42 before, 41 after"): the open box says them inside. The card around the boxes has no surface of its own. The link "Read the recipe guide" is 0.75rem / 600 `#345beb`, underlined.
