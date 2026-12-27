# UI Implementation contract: rules for agents

**Status:** the rules of this file are the rules for agents who write UI code. The design text of the user spaces moved to the design documents (D-1260, 2026-12-12); the ledger is the only decision source. Where this file points to a design page, the page is the one source of the design.

| Topic (old section) | Design document |
|---|---|
| HOME screen: shell, modes, header strip, shown item, Try, audit entry, step bar, lineage panel, data preview (sections 1, 2, 3, 4, 5, 6) | `.claude/design/spaces/HOME.md` sections 2 to 14 |
| Filter builder (section 8) | `.claude/design/spaces/HOME.md` section 6 |
| Data Import, metadata update, example data, pipeline data (sections 9 and 10) | `.claude/design/spaces/HOME.md` section 16; `.claude/design/session_register.md` sections 5 and 6; `.claude/design/data_matching.md` sections 6 and 7 |
| Sessions, the register, Restore, the template copy (sections 7.1, 12b, 12d, 12g.8) | `.claude/design/session_register.md` |
| Export panel and bundle, the report, the audit steps file (sections 7.2, 7.3, 12f, 12g.11) | `.claude/design/export_specification.md`; HOME screen: `HOME.md` section 18 |
| Slot registry, panel types, deployment and app features resolution (sections 11 and the last sections) | `.claude/design/app_features_scoping_guide.md` sections 2 to 4; `HOME.md` section 22 |
| Audit step kinds, places, the right panel, column targeting (sections 12a, 12c, 12g) | `.claude/design/spaces/HOME.md` sections 8, 11, 13; `.claude/design/recipe_format_spec.md` (the audit recipe) |
| The state object of HOME, the dependency graph | `.claude/design/spaces/HOME.md`, the section "Code names and carried statements from the rules files (D-1260)" (the state object, verbatim) |
| The id warning (section 15) | `.claude/design/spaces/HOME.md` section 19 |
| Code names, tests and file references that the old text carried | the section "Code names and carried statements from the rules files (D-1260)" of each page |

Checklist of this file: `.claude/design/consolidation/rules_split/ui_implementation_contract.md`.

## Layout rules (HOME)

**Data analysis recipe-Driven Tab Rule** (Exploration; Audit mode draws no tabs, slice 3b): Home tabs and sub-tabs MUST derive exclusively from `analysis_groups` in the active data analysis recipe. No hardcoded tab names or fallback tabs are permitted (ADR-003/ADR-004 compliance).

**Collapsibility Rules**:

- Plot accordion panel: default **expanded**. User-collapsible. Collapse state MUST persist across sub-tab navigation.
- Data accordion panel: default **expanded**. User-collapsible. Collapse state MUST persist across sub-tab navigation.
- Column picker (T3 sandbox): MUST span `width: 100%`, `flex: 1 1 100%`. MUST NOT wrap to multiple rows.
## The audit gatekeeper

- **Logic**: Every audit step (a filter, a column drop) is added with a reason, and a step is never added without one.
- **Reason Mandate**: the reason is a non-empty string (not only spaces), written in the panel of the trial before the step is added (`audit_add.can_add`). FLOW-3 removed the separate Apply, its locked state and the reason boxes of the staged cards (a step has no staged state any more): there is nothing to apply after the Add.
## The two lists and their gates

**Exploration filters and audit steps (D-0016, D-0178, D-0311, D-0327; built 2026-11-20, slice B).** An exploration filter (`applied_filters`) is built on the table viewed and carries the key of that view; it changes only that table and is never applied to a plot, to a stored table or to the export (D-0327). A filter built on another view is not applied (`t3_audit_engine.rows_built_on`, `home_theater._applied_for_view`). Audit-committed nodes (`_t3_filter_rows()`/`_t3_drop_columns()`) are applied only in Audit mode, on top of the T3 table; Source always shows the file as read, and T1 and T2 show the originals in Exploration and, in Audit mode, the audited tables where an audit step changes them (D-0622, built 2026-11-24: `PlaceAudit.table_lazy`; the same tables the export writes as `T<n>_data_audited.tsv`). Any new render function that reads either list MUST apply the same gates. This replaces the `tier_toggle` gate of ADR-085 and the rule of ADR-098 that exploration filters change the plots on My view (D-0179, D-0327).
## Export: what is never exported

- **Exploration filters are NEVER exported** (D-0005, D-0327): the exploration filters (`applied_filters`: what the user tries in Exploration on Source, T1, T2 or T3 to understand the data, not sent to audit) are a sandbox; there is no checkbox to include them and no `FILTERS.txt`.

## Session and panel state rules

**Panel independence rule:** Every top-level panel (Home, Gallery, Blueprint Architect, Test Lab) maintains its own independent state object. Switching panels never resets another panel's state. Gallery sub-tab position, Blueprint selected node, and the Home mode and data choice are all independently preserved.

**HOME comes back as it was after a visit to another user space** (design: `.claude/design/spaces/HOME.md` section 21). The rule that keeps it:

- **Why it was lost, and the rule that keeps it (section 14, R4 applied to a return).** A render that mounts a control draws it from a choice it reads ISOLATED (a click must not draw it again). When the user leaves HOME the page takes HOME's elements away, and when she returns it puts them up again: the browser then gives each output its LAST VALUE, which is the last draw, older than what the user did since; the new control reports that old value to the app as if she had chosen it ("Table to view" went back to T3, the open group to the first, Compare to off, the places chosen to none, which ended a trial). The fix has two parts that work together: (1) when the user leaves HOME the page forgets the last value of the outputs listed in `app/modules/home_return.py` (`app/src/www/return_state.js`); (2) every output of that list reads `_home_visits` (the number of returns, `home_theater.py`; `home_visits` for the handlers that are in another file), so the app draws it again, from the choice as it is now, when HOME is back. An output on the list that does not read the counter would stay empty: `app/tests/test_home_return_state.py` checks that every one does. A NEW output that mounts a control from an isolated choice goes on that list. Controls that `dynamic_tabs` mounts itself ("All rows", the data panel's fold) read the value the app still holds for them, isolated, so a redraw of `dynamic_tabs` does not reset them either (`accordion_values`, `accordion_open` in `orchestrator_helpers.py`). The places chosen in the lineage panel are kept by the page in `lineage_view.js` while the panel is away and forgotten (message `lineage_forget`) when Audit mode is left. The plots and the lines under them (`MODE_OUTPUTS`, same file) are forgotten at a change of mode too and read `home_mode`, so that the figure of the other mode is never shown first. The Alerts are one output for each user space (`notification_log_panel_ui` for HOME, `notification_log_<space>_ui` for the others), so the copy put back in a space's panel is that space's own.
- **The Alerts fold of each user space stays as the user left it.** Problem: the app draws the Alerts closed at every new line, and a visit to another user space put back a closed one. The page remembers the user's click for each of these outputs and sets it again on what is put into the page (`app/src/www/return_state.js`). Test: `app/tests/test_alerts_fold_stays_browser.py`.
- **The groups of the session list stay open or closed as the page has them** when the Session panel is drawn again (`keepGroups` in `app/src/www/return_state.js`). Problem: while the app worked it had not yet heard the click and drew from the older state, so a card closed by itself. Test: `app/tests/test_session_groups_stay_open_browser.py`.
---

## 14. Reactive Write Discipline (Phase 22-H, 2026-04-25)

Companion rule to ADR-045 (Two-Category Law). The Two-Category Law allows handler files to contain only `@render.*` and `@reactive.*` decorators; this section adds **what may execute inside each**.

**Rule R1 — Renders are read-only.**  A `@render.*` function MUST NOT call `reactive.Value.set(...)` on any reactive value, directly or transitively. Renders read state and return UI; they never write state.

**Why:** Writing to a reactive value during a render invalidates downstream readers immediately, while the render is still running. Shiny's client/server state machine then sees illegal transitions and emits messages such as:

> Shiny server sent a message that the output 'X' is recalculating, but the output is in an unexpected state of: 'idle'.
> Shiny server has sent a progress message for 'X', but the output is in an unexpected state of: 'running'.
> Shiny server sent a message that the output 'X' has been recalculated, but the output is in an unexpected state of: 'invalidated'.

These errors are not actionable from the client side — they are always a symptom of a `set()` call inside a render.

**Rule R2 — State writes belong in `@reactive.Effect`.**  Any computation that updates a `reactive.Value` (provenance hashes, sync between input and shim values, applying transplant nodes) must live in a dedicated `@reactive.Effect`, separate from the render that reads the result.

**Rule R3 — Effects must be idempotent.**  When an `@reactive.Effect` writes to a `reactive.Value` it also reads (directly or transitively), it must guard the write with an equality check:

```python
@reactive.Effect
def _sync_X():
    new_val = compute()
    cur = state.get()
    if cur.get("X") != new_val:        # idempotent guard — prevents reactive loop
        state.set({**cur, "X": new_val})
```

Without the guard, the effect re-fires every tick and produces an infinite reactive loop.

**Lesson source:** Phase 22-H bug fix `_sync_session_provenance` (data_batch_hash + data_analysis_recipe_sha256 sync). First implementation placed the writes inside `dynamic_tabs` render; produced the three client-state errors above on every tab switch. Fix: extract to standalone `@reactive.Effect` with idempotent guard.

**Rule R4 — Don't read an input inside the render that mounts it.**  If a `@render.ui` builds an `input_*` widget AND reads that same widget's value to compute part of the rendered output, every interaction with the widget invalidates the render. The widget is destroyed and re-mounted on every keystroke/click, wiping the user's transient state (cursor position, partial selection, scroll, focus).

**Symptom:** A widget appears to "snap back" — the user clicks, sees a brief effect, then the change reverts.

**Fix:** Split into two outputs. The widget-mounting output should depend only on schema-level inputs (column lists, dataset, tier mode). The display output that *reads* the widget value goes in a separate, smaller output (e.g. a count label, a button with a count, a summary line). Re-rendering the small display on each interaction is cheap and correct; re-rendering the widget itself is the bug.

**Lesson source (MODE-ROW-REDRAW-1, 2026-11-29, fixed 2026-11-30):** a control must not be mounted by an output that other state redraws. The mode radio sat inside `dynamic_tabs`; a redraw of that output after a click on Audit (a recipe or data change, the end of the opening) put the radio back on Exploration. Fix: the mode row is its own output above `dynamic_tabs` (design: `.claude/design/spaces/HOME.md` section 4).

**Lesson source:** Phase 22-I (column-drop audit). `home_col_selector_ui` mounted `input_selectize("preview_col_selector")` AND read it to compute the audit-button count. Deselecting a column → re-render → selectize rebuilt with `selected=cols` (all) → user's deselection wiped. Fix: extract `col_drop_audit_btn_ui` as a separate output.

### Result lines of the panels (Eve, 2026-12-06; PROVISIONAL words and names; built)

**Rule: idle -> action -> ONE result -> idle.** In the Data Import, Export and Session panels (and the session list, the template notice, the id warning, the audit trial) the result of an action is ONE line. The line belongs to its action:

1. **Replaced at the next action.** Each panel writes its result with ONE fixed notification id (`app/shared/notices.py`: `data_import`, `export`, `session`, `audit`; the part `steps` is the second line of a metadata upload, `changed` the note that a source data file changed). `make_notifier(notification_log, panel, part)` (`app/shared/notices.py`) sets it, so a new result of the panel replaces the one before on the screen; no panel keeps two results.
2. **One action, one line.** What one action says (for example a Restore: the data loaded, the template copy it runs, a warning about the metadata, "restored") is shown together as ONE line when the action ends, never as several lines that replace one another. The action is the block `with _notify.action():` or the decorator `@_notify.as_one_result` on its handler; the type of the line is the most serious one said, its duration the longest; the Alerts panel still keeps every message (`combine` in `app/shared/notices.py`).
3. **Cleared when what it talks about is gone.** One effect (`app/handlers/result_lines_handlers.py`) follows the scope (recipe, mode, session): a change of the recipe or of the mode removes the line of every panel; a change from one session to another, and the same two changes, raise `areas_epoch`, which the result areas that stay on the page read to forget their result (the report of an imported bundle, the result of a metadata update, the files waiting for their table at a change of recipe). A change from no session to a session (the upload that made it) takes nothing away. The start of an export removes the report of an import (`export_started`). The effect writes only when the scope moved (R3); the outputs only read the epoch (R1, R4).
4. **A dialog closes when its action ends** (the new-session question, the delete question): the handler removes it before it writes its result.
5. **Derived notices need no clearing** because they are drawn from the state: the template notice (gone after "Keep my copy" or when the content is equal again), the session list (while nothing is loaded), the id warning (its click problem holds a signature of recipe and data), the trial panel (it ends with the causes of `audit_try.end_cause`, mode and recipe first).

A new message in a panel uses the notifier of its panel; a new result area that stays on the page reads `areas_epoch`. Tests: `app/tests/test_result_lines.py` (headless), `app/tests/test_cgmlst_walk_browser.py` (the walk asserts after each step that the line of that step is shown and the line of the step before is gone). Not in this rule yet: the notices of the opening, the lineage, the audit stack, the filter panel and the recipe gate (they write plain notifications).

---

# CSS & Styling Rules (ADR-055, 2026-05-02)

- **CSS lives in `config/ui/theme.css`** — not inline in Python code. This is the authoritative base stylesheet, loaded at startup by `app/src/ui.py` via `bootloader.get_theme_css_path()` and injected via `ui.tags.style()`.
- **New UI styling MUST go in `config/ui/theme.css`** (or an app features specific override CSS file). Do not add `style=` attributes on individual components unless the value is truly one-off and cannot be expressed as a reusable CSS rule.
- **Branding belongs to the deployment** (ADR-091): the `branding:` block of the deployment file declares `theme_css: "config/ui/theme.css"`. A deployment overrides this key to point at a custom CSS file — no Python changes needed. `bootloader.get_theme_css_path()` resolves the active path.
## UI configuration

**Path resolution (2026-05-02, ADR-048 §11):** `bootloader.get_location(key)` returns paths from `connector.resolve_paths()` output (`self._resolved_locations`), not from the raw deployment dict. UI code must always call `bootloader.get_location(key)` — never read `locations` from the deployment file directly.
