---
trigger: always_on
deps:
  provides: [rule:css_design_tokens, rule:typography_scale, rule:color_palette, rule:button_catalog]
  documents: [config/ui/theme.css]
  consumed_by: [.claude/rules/rules_ui_dashboard.md, .claude/rules/ui_implementation_contract.md]
---

# SPARMVET CSS Style Specification (rules_css_style_spec.md)

**Authority:** @dasharch  
**Status:** ACTIVE — enforced immediately.  
**Source of truth:** `config/ui/theme.css` — read this file; this spec documents WHY each token exists.

**Agent rule:** Before writing a single CSS rule, check this file. If a color, size, or shape you need is not listed here or in `.claude/design/screen_looks.md`, HALT and ask Eve before inventing one.

---

## 1. Color Palette

### 1a. Background & Surface

| What it looks like | Hex | Where used | Rule |
|---|---|---|---|
| Medium grey page background | `#d1d1d1` | Body, outer layout | Page wash — never override on individual panels |
| Darker grey for sidebars | `#c0c0c0` | Left + right sidebars (`--bslib-sidebar-bg`) | Sidebars are visually recessed vs body |
| White card surface | `#ffffff` | Cards, panels, expanded accordions, theater elements | All content lives on white |
| Near-white neutral | `#f8f9fa` | Collapsed accordion headers and other inactive surfaces | Not white, not grey — "inactive surface" |
| Very light neutral | `#fafafa` | `.spv-info-bg` utility | Barely-visible inner panel tint |

### 1b. Borders

| Description | Hex | Where used |
|---|---|---|
| Card / panel / theater header border | `#e9ecef` | All `.spv-panel`, `.theater-header-strip`, nav pill strip |
| Table / comparison pane border | `#dee2e6` | Tables, comparison theater pane, input borders in chat panel |
| Sidebar accordion item border | `#d0d0d0` | `#nav_sidebar .accordion-item` |
| Sidebar accordion button underline | `#909090` | Collapsed accordion button bottom border in nav sidebar |

### 1c. Brand / Action Colors

| Color | Hex | Hover Hex | Category | Used for |
|---|---|---|---|---|
| **SPARMVET Blue** | `#345beb` | `#2a4bc4` | Primary action | Buttons, active tabs, headings in cards, focus rings |
| **SPARMVET Teal** | `#10a395` | `#0d8a7e` | Export / upload | Export bundle, upload, filter "+ Add row" |
| **SPARMVET Amber** | `#ffc107` | `#e0a800` | Discard / pending | Reset, session delete |
| **SPARMVET Error Red** | `#d62828` | `#b91c1c` | Error / destructive | Error banners, danger-delete modal, critical alerts |
| **SPARMVET Shown Green** (PROVISIONAL, D-1422) | `#1e7e34` | - | The item shown | The filled "shown" mark with a tick in the lineage list and map of HOME (white text, 5.1 to 1); nothing else; not the teal of section 9g |

**FORBIDDEN Bootstrap defaults:** `#0d6efd` (Bootstrap primary), `#198754` (success), `#dc3545` (danger). If Bootstrap injects any of these, override with the palette above using `!important`.

### 1d. Text Colors

| Description | Hex | Where used |
|---|---|---|
| Main dark text | `#1a1a1a` | Sidebar labels, accordion button text, most body text |
| Sidebar form label | `#333` | `#nav_sidebar label` rules |
| Brand blue as text | `#345beb` | Card headers, gallery accordion button text, active link text |
| Muted / helper text | `#6c757d` | `.ultra-small`, subtitles, dtype labels, `.banner-subtitle` |
| Text on white buttons (amber) | `#000` | Amber buttons — black for contrast |
| Text on colored buttons (blue/teal) | `#ffffff` | Primary and teal buttons |

### 1e. Status / Semantic Colors

These are the ONLY allowed values for informational banners (connected/error/busy states).
**NEVER use Bootstrap green `#d4edda`/`#155724` or Bootstrap red `#f8d7da`/`#721c24`.**

| State | Background | Text | Rationale |
|---|---|---|---|
| OK / connected | `#d5efec` | `#0b6358` | Teal 10% tint — stays in brand palette |
| Busy / loading | `#fff3cd` | `#856404` | Amber tint — same family as pending/warning |
| Error / disconnected | `#ffe0e0` | `#d62828` | Error red 20% tint with error red text — distinct from warning/pending |

**Error red:** `#d62828` is now the dedicated error color in the SPARMVET palette. Use it for error banners, danger-delete modals, and critical alerts that require clear distinction from the amber warning/pending state.

### 1f. Component-Specific Colors (do not reuse in other contexts)

| Token | Hex | Only used for |
|---|---|---|
| Audit Tier 2 node bg (Violet) | `#eef0fb` | T2 inherited nodes in audit stack; user messages in chat panels |
| Audit Tier 3 node bg (Teal-tint) | `#e6f7f5` | T3 user nodes in audit stack |
| Gallery guidance note (yellow) | `#fff9c4` | `#gallery_guidance_accordion` pane only |
| Gallery guidance border | `#f0e68c` | Same pane border |
| Gallery guidance text | `#5f5a3a` | Text inside guidance pane |
| Gallery note header bg | `#fff3c4` | Guidance accordion button collapsed |
| Scientific table border | `#cbd5e1` | `.central-theater` table/td/th borders (Slate-300 — stable since §15) |
| Scientific table header bg | `#f1f5f9` | `th` inside central theater tables (Slate-100) |
| Scientific table even-row bg | `#f8fafc` | Even rows in `.central-theater` table (Slate-50) |
| Gallery guidance table border | `#c8b96a` | Tables inside `.gallery-md-pane` (golden, matches note theme) |
| Gallery guidance blockquote border | `#c8b86a` | Left-border accent in guidance blockquote |
| Gallery guidance h2 color | `#3b3620` | Dark olive — example title in guidance pane |
| Gallery guidance even-row | `#fffde7` | Even rows in guidance table |
| Gallery guidance row hover | `#fff8a0` | Row hover in guidance table |
| PK-warn badge border | `#ffeeba` | `.spv-badge-pk-warn` border |

### 1g. Code Editor Surface (YAML / docstring blocks only)

These two colours belong to the old dark code-display blocks (`.bp-escape-pre`, `.bp-help-docstring`). No screen uses those classes now; `theme.css` still holds their rules. Do not use these two colours in new CSS.

| Token | Hex | Only used for |
|---|---|---|
| Code editor bg | `#1e1e2e` | `.bp-escape-pre`, `.bp-escape-container textarea`, `.bp-help-docstring` |
| Code editor text | `#cdd6f4` | Same elements — text on dark editor background |

---

## 2. Typography Scale

All text in the application follows exactly this scale. **No other sizes are permitted.**

| Level | `rem` | `weight` | Named uses |
|---|---|---|---|
| **Primary** | `0.85rem` | 700 | Accordion buttons, card headers, gallery filter titles, section headings |
| **Secondary** | `0.80rem` | 400/600 | Body text, form content, input labels, filter rows |
| **Sub-secondary** | `0.78rem` | 400 | Gallery blockquotes, small labels |
| **Small** | `0.75rem` | 400 | Badges, `.spv-text-xs`, small text in the audit sidebar |
| **Micro** | `0.65rem` | 400 | `.ultra-small`, dtype labels, helper/meta annotations |

Special cases (allowed and documented):
- `1.0rem` / 700 — gallery h1/h2 example titles, `.banner-title` in view-title-banner
- `0.9rem` — **FORBIDDEN** (outside scale; was introduced in today's agent error — already fixed)

**Font weight:** Only 400 (regular), 600 (medium), 700 (bold). Never 500, 800, 900.  
**Text-transform uppercase:** Only on gallery filter titles and comparison "REFERENCE" badge. Never on accordion buttons or form labels.

---

## 3. Shape & Sizing

### 3a. Border Radius

| Shape | Value | Where used |
|---|---|---|
| Panel / card | `8px` | `.spv-panel`, theater `.card` |
| View title banner | `10px` | `.view-title-banner` (section 9c) |
| Accordion item (theater) | `8px` | `#acc_home_data .accordion-item`, gallery accordions |
| Accordion item (sidebar) | `6px` | `#nav_sidebar .accordion-item` |
| Buttons | `6px` | All action buttons (primary, teal, amber) |
| Small components (badges, inputs) | `3px`–`4px` | Sidebar inputs (`3px`), chat input (`4px`), small badges (`3px`) |
| Round spinner | `50%` | round spinners |

### 3b. Height (Vertical Size)

| Component | Height | Where |
|---|---|---|
| Primary action buttons | `32px` | the "Confirm and add" buttons (`place_add_*`), `#filter_add_row`, export buttons, etc. |
| Compact buttons | `28px` | for example "Show selection" (section 14) |
| Sidebar form inputs / selects | `26px` | `#nav_sidebar .form-select`, `.form-control` |
| Theater header strip | `44px` min | `.theater-header-strip` |
| Nav pill strip | `44px` min | `#nav_sidebar .flex-column > .bg-white` |

### 3c. Gap & Spacing

| Property | Value | Context |
|---|---|---|
| Layout gap (sidebars ↔ theater) | `10px` | `--bslib-sidebar-gap`, `.bslib-grid gap` |
| Theater internal padding | `10px` | `.theater-container-main` |
| Card shadow | `0 1px 4px rgba(0,0,0,0.08)` | All `.spv-panel`, `.theater-header-strip` |
| Sidebar label bottom margin | `5px` | `#nav_sidebar label` |
| Sidebar input bottom margin | `4px` | `#nav_sidebar .shiny-input-container` |

---

## 4. Button Catalog

Every button in the application belongs to exactly one of five types (the type 4 is removed, see below).
Add new buttons by finding the right type — never invent a new color.

### Type 1 — Primary Action (Blue)

> Default for "do something meaningful." Blue = committed, safe, forward-moving action.

- **Color:** `#345beb` bg, `#2a4bc4` hover, white text
- **Size:** `height: 32px`, `border-radius: 6px`, `font-weight: 600`
- **IDs:** `place_add_*` (Confirm and add), `#step_try` (Try), `session_restore_<session>` (Restore), `#btn_apply_gallery_filters`

### Type 2 — Export / Upload / Ingest (Teal)

> Actions that produce output or bring data in. Teal = data flows across a boundary.

- **Color:** `#10a395` bg, `#0d8a7e` hover, white text
- **Size:** `height: 32px`, `border-radius: 6px`, `font-weight: 600`
- **IDs:** `#export_bundle_download`, `#filter_add_row`, `#session_export_active`

### Type 3 — Discard / Delete / Reset (Amber)

> Destructive or state-clearing actions. Amber = stop and think, not irreversibly dangerous.

- **Color:** `#ffc107` bg, `#e0a800` hover, **black text** (`#000`)
- **Size:** `height: 32px`, `border-radius: 6px`, `font-weight: 700`
- **IDs:** `#filter_reset`, `[id^="session_delete_"]`

### Type 4 — Pending / Audit Action (Amber Badge): REMOVED

The type number is kept so that the other numbers stay as they were; a step is added at once with its reason, place by place ("Confirm and add", Type 1, `place_add_*`) (D-0672, D-0782).

### Type 5 — Disabled / Inactive (Grey)

> Button is present but not actionable (e.g. a "Confirm and add" button with no reason typed).

- **Color:** Bootstrap default disabled grey (`#b0b0b0` bg equivalent), cursor not-allowed
- **Applied via:** `disabled` HTML attribute on the button element — CSS handles it natively.
  Do not override disabled styles with custom colors.

---

## 5. Chat / Conversational Panel Pattern

When building any panel that shows a message history:

```css
/* Container */
.my-panel-container {
    background-color: #ffffff;
    border-radius: 8px;             /* panel radius */
    overflow: hidden;
}

/* Message log */
.my-panel-messages {
    background-color: #f8f9fa;      /* surface-neutral */
    font-size: 0.85rem;             /* Primary scale */
}

/* User message bubble */
.my-panel-message.user {
    background-color: #eef0fb;      /* audit-tier2-bg — in-palette */
    color: #1a1a1a;                 /* text-primary-dark */
}

/* System/agent message bubble */
.my-panel-message.agent {
    background-color: #f5f5f5;
    color: #1a1a1a;
}

/* Input field */
.my-panel-input-area input {
    border: 1px solid #dee2e6;      /* border-table */
    font-size: 0.8rem;              /* Secondary scale */
}

/* Send button → always Type 1 Primary */
.my-panel-input-area button {
    background-color: #345beb;
    color: #ffffff;
    font-size: 0.85rem;
    font-weight: 600;
}
.my-panel-input-area button:hover {
    background-color: #2a4bc4;      /* primary-hover — NOT #2643c7 */
}
```

---

## 6. Accordion Header Pattern

| Context | Collapsed bg | Expanded bg | Text color | Shadow on expand |
|---|---|---|---|---|
| `#nav_sidebar` | `#a0a0a0` | same | `#1a1a1a` | none |
| Gallery Preview | `#f8f9fa` | `#ffffff` | `#345beb` | `none !important` |
| Gallery Guidance note | `#fff3c4` | `#fff9c4` | `#345beb` | `none !important` |
| Data preview (`#acc_home_data`) | `#f8f9fa` | `#ffffff` | `#345beb` | — |

All accordion buttons: `font-size: 0.85rem !important`, `font-weight: 700 !important`.  
Always add `box-shadow: none !important` on `:not(.collapsed)` to remove Bootstrap's inset shadow.

---

## 7. Status / Info Banner Pattern

For any banner that shows adapter state, connection status, or informational messages:

```css
.my-banner { font-size: 0.8rem; border-radius: 4px; padding: 8px 10px; }
.my-banner.ok    { background-color: #d5efec; color: #0b6358; }  /* teal tint */
.my-banner.error { background-color: #fff3cd; color: #7a4100; }  /* amber, dark text */
.my-banner.busy  { background-color: #fff3cd; color: #856404; }  /* amber */
```

Do NOT use `#d4edda`/`#155724` (Bootstrap success) or `#f8d7da`/`#721c24` (Bootstrap danger).

---

## 8. Common Violations

Agents frequently introduce these — all are FORBIDDEN:

| What an agent wrote | Why it's wrong | Correct value |
|---|---|---|
| `font-size: 0.9rem` | Outside typography scale | `0.85rem` |
| `color: #0d47a1` | Material Design Blue — not SPARMVET | `#1a1a1a` or `#345beb` |
| `background-color: #e3f2fd` | Material Design Blue 50 | `#eef0fb` |
| `background-color: #d4edda` | Bootstrap success green | `#d5efec` |
| `color: #155724` | Bootstrap success dark | `#0b6358` |
| `background-color: #f8d7da` | Bootstrap danger red | `#fff3cd` |
| `color: #721c24` | Bootstrap danger dark | `#7a4100` |
| `background-color: #0d6efd` | Bootstrap primary blue | `#345beb` |
| Button hover `#2643c7` | Inconsistent — off by one blue | `#2a4bc4` |
| Border `#d0d0d0` or `#e0e0e0` | Off-palette border | `#dee2e6` |
| Missing `!important` on button styles | Python `style=` overrides CSS | Add `!important` |

---

## 9. Panel & Surface Catalog

Every distinct "container" in the app maps to one of these named surfaces. When you add a new panel in Python (Shiny), decide which surface type it is before writing any CSS.

### 9g. Lineage panel of HOME in Audit mode (PROVISIONAL, D-0634: the exact colours are not decided; the meaning of the colours: Eve, 2026-12-01)

The list and the dots of the panel "Path of the data" show MEANING, not tier, and say each meaning ONCE, in the legend above the list (Eve, 2026-12-01), not on each line (`theme.css` section 29; existing tokens only): **grey** `#6c757d` = can be viewed, cannot be edited (a source file, the figure of a plot); **teal** `#10a395` = an editable place (T1, T2, T3) whose lineage can be followed; **red** `#d62828` = the lineage cannot YET be followed (the join of a kind the app does not follow, D-0452, D-0844; a row condition can still be written at such a place, a drop of a column the join may need is refused); **black** `#1a1a1a` = the current selection; **amber** `#ffc107` (tint `#fff3cd` on the list line, `#e0a800` on an arrow) = built from the selection (palette 1c, 1e; it replaces the blue ring); a bold dark `*` (`#0b6358`) = holds an audit step. A **square** is a table, a **circle** is a figure (the picture of a plot). **No colour changes on hover or focus**: a hover and a keyboard focus of a dot or a list line show the same 2px `#345beb` outline (an outline, no fill change; D-0926, `theme.css` section 29, `.spv-lin-dot:hover`, `.spv-lin-line:hover`; PROVISIONAL, a question back to Eve: a keyboard user keeps a visible outline, `:focus-visible`, the accessibility minimum).

Hover and keyboard focus-visible of a dot and of a list line give the same 2 px `#345beb` outline (an outline, never a fill or stroke change, so colour keeps its meaning; D-0926; PROVISIONAL form). The `#ffeeba` border of the PK-warn badge is not reused for the line "Chosen": a colour of one component is not used elsewhere (section 1f).

D-1171 (refines D-0862 and D-0916; the colours stay): the red places are those whose lineage the app was not sure it could follow. Built: the red places; rows of HOME's map set wider apart; "shown" and the `*` under their table (section 14 says where); the names "As received" for the read-only file and "App start (T1)" for a column of original tables only (D-1281, D-1282).

Looks (the surfaces 9a to 9f, and the sizes and places of 9g): `.claude/design/screen_looks.md`, sections 9a to 9g (the same numbers).

---

## 10. Tab & Navigation Patterns

### 10a. Nav Pills (workspace switcher + group tabs)

Active pill: `bg #345beb`, white text, same border-color.  
Inactive pill: text `#345beb`, transparent bg.

Applied to: workspace nav in `#nav_sidebar`, Home analysis group tabs (`.theater-container-main`).

### 10b. Nav Tabs / Underline Tabs (plot sub-tabs)

All nav-tab links in theater: text `#345beb`, no special bg.  
Active tab is handled by Bootstrap (underline or highlight) — do not override the active indicator.

Applied to: plot sub-tabs within each analysis group accordion.

### 10c. Navset Card Tab

The id `#central_theater_tabs` is not in the app: the rule `theme.css` still holds for it matches nothing. Do not write new CSS for that id.

---

## 11. Adding a New CSS Section

When adding a new `/* ── N. Section Name ── */` block to `config/ui/theme.css`:

1. Use only colors from §1 of this spec. New colors require user confirmation.
2. Use only font sizes from §2. `0.9rem` is forbidden.
3. Use border-radius from §3a. Default for new panels: `8px`.
4. For any button: classify into the five types in §4. No sixth type without user confirmation.
5. Update the `Sections` comment block at the top of `theme.css` (lines 9–27).
6. Write a one-line comment explaining which UI element the rules target.
7. Run the hex audit:
   ```bash
   grep -oE '#[0-9a-fA-F]{6}' config/ui/theme.css | sort -u
   ```
   Compare output against §1. Any unlisted hex is a candidate violation.

---

## 12. Side panel widths and drag handle (D-0375, D-0381 to D-0386; built 2026-11-20)

All four user spaces share the frame (`app/src/ui.py`): left panel (`#nav_sidebar`), centre, right panel (`#audit_sidebar`). The side panels follow the
window. **PROVISIONAL values** (her manual test will judge the visuals, D-0386); they are named in ONE place, `app/modules/frame_widths.py`, and read from there by
`ui.py`, `app/src/www/panel_widths.js` (as data attributes) and the tests; this table only says what they are today.

| Panel | Default width | Floor | Ceiling |
|---|---|---|---|
| Left | 17 % of the window (`clamp(190px, 17vw, 340px)`) | 190 px | 340 px |
| Right | 15 % of the window (`clamp(170px, 15vw, 340px)`) | 170 px | 340 px |

- The centre has about two thirds of the window from 1100 to 1920 px (67 % at 1100 px, 68 % at 1920 px, both panels open). After a drag it never goes below half of the window (`MAIN_MIN_SHARE`, D-0384).
- In HOME the right panel is closed in Exploration and open in Audit mode; in the other user spaces it is open (D-0375, D-0381, D-0385).
- Drag handle: bslib's own (`.bslib-sidebar-resize-handle`, a child of the layout). Restyled in `config/ui/theme.css` section 26: a 10 px wide grab area that lies in the 10 px gap between the panel and the main area (section 3c), never over a control of the panel or of the main area (the grab area is bslib's `.resize-indicator`, stretched to fill the 10 px handle, and the grip is drawn by its `::after`; bslib's invisible extra hit area `::before` is removed, `content: none`; the first tab of BLUEPRINT starts at the card's edge, not 8 px to the left; a browser test clicks the control nearest to each handle in HOME, GALLERY, BLUEPRINT and TEST_LAB), with a z-index (5) below the pop-ups of the panel (the date calendar has 10), resize cursor, a grip always visible in the middle of the edge (4 x 48 px, `#6c757d`; `#345beb` on hover, focus and drag), tooltip "Drag to change the panel width. Double-click to reset." (PROVISIONAL words). The right panel's toggle has a 26 px strip of its own at the top of the panel, and the accordion buttons in the right panel use narrower padding so that their chevron stays inside a 170 px panel (PROVISIONAL values).
- A dragged width is stored in the browser's local storage (`spv.panel_widths.v1`) as a share of the window, one value per side (D-0382); a missing or broken value gives the default silently; a double click on the handle removes it. Nothing is sent to the server.
- The 300 px default of `.shiny-input-container` (`theme.css` section 3) is kept: measured at 1100 px, the inputs already follow the panel width.

## 13. HOME mode row and Compare line (slice 1, 2026-11-26; PROVISIONAL, `theme.css` section 30)

The control is a segmented control of two radios: border 1px `#345beb`, radius 6px, each option 0.8rem / 600 in `#345beb` on `#ffffff`; the open option is `#ffffff` on `#345beb` with a tick before its word (the state is in text, not in colour alone); a focused option has a 2px `#1a1a1a` outline. The Compare line above the plots (`.spv-compare-line`) holds the standard switch, 0.8rem, left-aligned (a right-aligned switch moves when the right panel opens). No new colour.

Looks: `.claude/design/screen_looks.md`, section 13.

## 14. HOME Audit mode: the chosen places, the shown mark and the band (slice 3a, 2026-11-26; PROVISIONAL, `theme.css` section 31)

Existing tokens only. The place shown is told apart from the chosen places (the dark line) by a word and a tick, not by colour alone. "Show" stays the plain white button, so that only the filled mark says what is shown (D-1422).

The frame (PROVISIONAL: a proposal of an agent, not a decision of Eve): the shown table or figure has a 2px outline `#1e7e34`, no fill (`.spv-lin-shownframe`), a little larger than the dot so that it lies outside the dark ring of a chosen place; the amber of what is built from it and the blue outline of hover and focus stay as they are (section 9g).

Looks: `.claude/design/screen_looks.md`, section 14.

## 15. HOME Audit mode: trying an audit step (FLOW-1, 2026-11-27; PROVISIONAL, `theme.css` section 32)

Existing tokens only. A **trial** (a step tried, not applied) is the amber of the audited tables (`#ffc107`, black text, section 1c) with a **dashed frame** (`outline: 2px dashed #1a1a1a`): the label "TRIAL ..." says what it is, the dashed frame says it again in a shape, so the state is not told by colour alone (`.spv-view-badge-trial` on the badges and the labels of the panes of Compare; `.spv-shown-band-trial` on the band: amber tint `#fff3cd`, dark text `#1a1a1a`, dashed frame). There is no separate mark: "Confirm and add" itself records that the user verified the place (D-0782). Without a reason the button "Confirm and add" is disabled, with one line under the places in the note style (0.75rem `#6c757d`); on a step card in the right panel the line "User verified" or "not marked as verified" (`.spv-audit-verified`) is 0.75rem / 600 `#6c757d`. No new colour, no new size.

Looks: `.claude/design/screen_looks.md`, section 15.

## 16. HOME Audit mode: the step bar (2026-11-27; PROVISIONAL, `theme.css` section 33)

Existing tokens only. There is no switch between kinds of step: the button pressed names the kind. No new colour, no new size.

Looks: `.claude/design/screen_looks.md`, section 16.

## 17. HOME Audit mode: the empty plot holder of a table with no plot (2026-11-30; PROVISIONAL, `theme.css` section 34)

Existing tokens only. The holder (`.spv-no-plot-holder`) is the empty plot area shown in Audit mode for a table that no plot is built from (D-0808, D-0867, D-0877): a minimum height of 220 px and nothing else of its own (no border, no background, no shadow, so it does not look like an error or a figure). Its one sentence "No plot for this table" is the muted text `#6c757d` (Bootstrap `text-muted`, section 1d), centred horizontally and vertically (Bootstrap `d-flex`, `align-items-center`, `justify-content-center`). The sentence is information, not an error: it takes no error colour (`#d62828`, section 1e) and no warning tint. No new colour.

Looks: `.claude/design/screen_looks.md`, section 17.

## 18. The BLUEPRINT screen (slice BP-S18, 2026-12-16; PROVISIONAL, `theme.css` section 37)

Existing tokens only. The tree nodes are 0.8rem; the chosen node is `#eef0fb` with a 3px `#345beb` left bar and weight 700 (the state is the bar and the weight, not colour alone); a hover is a 2px `#345beb` outline (never a fill change, as in section 9g). The recipe tree stays in the left panel: only the map is in the central panel (D-1385). Buttons are the small white buttons of the lineage bar; the one primary action of a box is Type 1 (section 4). No new colour, no new size.

Looks: `.claude/design/screen_looks.md`, section 18.

## 20. The BLUEPRINT Claude helper tab (slice BP-S20, 2026-12-16; PROVISIONAL, `theme.css` section 39)

Existing tokens only. A proposal is the "Shared file" box of section 18 (`.spv-bp-shared`) with its diff in the `.spv-bp-pre` box of section 18: an added line is `#0b6358` on `#e6f7f5`, a removed line `#d62828` on `#ffe0e0` (the sign `+` or `-` at the start of the line says it too, so colour is not the only signal), a line of context `#6c757d`. No new colour, no new size.

Looks: `.claude/design/screen_looks.md`, section 20.

## 21. The BLUEPRINT marks "!" and "i" (BP-INFO-MARK, D-1405, 2026-12-17; PROVISIONAL, `theme.css` section 41)

Existing tokens only. On the map and in the tree of BLUEPRINT, an error (severity E) is marked "!" in error red `#d62828` (section 1c) and information (severity A, the advices) is marked "i" in the muted grey `#6c757d` (section 1d, 0.75rem / 700 in the tree). The letter carries the meaning, not the colour alone. Where a place has both, "!" is shown (PROVISIONAL). No new colour, no new size.

## 22. BLUEPRINT problem to its place (BP-PROBLEM-CLICK, D-1407, 2026-12-17; PROVISIONAL, `theme.css` section 43)

Existing tokens only. A BLUEPRINT line of the Alerts panel that opens its place is a button drawn as text: it keeps the colour of its line (section 1c, 1e), is underlined, and shows a 2px `#345beb` outline on hover and keyboard focus (as the lineage dots, section 9g; an outline, never a fill change). The "!" or "i" of a BLUEPRINT map dot is clickable (pointer cursor). No new colour, no new size.

## 23. HOME Audit mode: the note "incomplete removal" (questions 322 and 412, D-1650, 2026-12-23; PROVISIONAL, `theme.css` after `.spv-audit-samples`)

Existing tokens only. They are information, not an error: no error red. No new colour, no new size.

Looks: `.claude/design/screen_looks.md`, section 23.

## 24. HOME Audit mode: the foldable boxes of the right panel (items 495, 637; PROVISIONAL, `theme.css` section 52)

Looks: `.claude/design/screen_looks.md`, section 24.

## 25. The guide of the recipe (`theme.css` sections 45, 47 and 51; PROVISIONAL)

The guide uses existing tokens only: the button is the small white button (0.75rem / 700 above Info), a notice is `#fff3cd` with a 3px `#ffc107` bar, headings of the text are 1.0rem and 0.85rem, tables use the scientific table tokens, in Audit mode the card is at most 45vh high.
