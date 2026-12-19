# Trials in Exploration (HOME): design and build plan

Status: DESIGN for Eve, 2026-12-19. Nothing here is built. Task HOME-TRIAL-IN-EXPLORATION-DESIGN. Base: `dev` d9d540da6.
All words shown on screens are PROVISIONAL.

Tags: **DECIDED (D-nnnn)** = a ledger line of Eve. **PROPOSAL** = this page's way to build it, inside the decisions.
**OPEN** = only Eve can say; the six open choices are in section 8. Facts about the code were read in the files named (verified by reading;
the app was not run). What is only reasoned says so.

## 0. The design in short

1. HOME keeps its two views (D-1580). **Exploration** is for looking and trying. **Audit** is for choosing where a change is made, giving the
   reason and adding it.
2. Both views now show the same data: the recipe's result **with the audit steps already added** (D-1582). The original is in Compare.
3. In Exploration the user builds a condition, or deselects columns, and presses **Try**. The change acts at once on the table she looks at and on
   every table and plot built from it (D-1581). Each of them says **TRIAL**, the figure too.
4. There is **one trial at a time**. It stays while she looks at other plots and tables, and it goes with her into Audit (D-1583, D-1599). It is
   lost with Discard, with another recipe or session, or when the app is closed. Only Add makes it an audit step.
5. Nothing of a trial can reach an export, a saved session, the audit log or a stored table (D-1581, D-0837). Section 4 says what
   guarantees it today and which tests are missing.

The words used below:

| Word | Meaning |
|---|---|
| place | A table where a step can be made: T1 of a table, a named T2, a named T3 (after the `from:` change). A figure is never a place (D-1456) |
| trial | A change that is being tried. Not added, not saved, not exported |
| audit step | A change that was added, with a reason. Saved and exported |
| reached | A table or plot that the change really alters: it is built from the place, and its data differ |

## 1. What the user sees, step by step

### 1.1 Exploration, no trial

The plot tabs, "Table to view" and the Tables list are as today. If audit steps were added before, plots and tables show them: the band says
"Audited: 2 steps applied to the recipe". If none, it says "Original recipe". The Compare switch is now here too (DECIDED that the original is one click
away in Compare, D-1582).

```
+-- Filters ----------------+  +-- Recipe title --------------- (o) Exploration  ( ) Audit --+
| Column    [country    v]  |  | Audited: 2 steps applied to the recipe.   [ ] Compare       |
| Operator  [is any of  v]  |  +-------------------------------------------------------------+
| Value     [Norway     x]  |  |  | Plot A | Plot B | Plot C |                               |
| [+ Add]  [Try]  [Reset]   |  |  |  (figure)                                                |
|                           |  +-------------------------------------------------------------+
| Try changes the tables    |  |  Table to view: Source  T1  (o) T3: Counts per country      |
| and plots you see.        |  |  (data preview)                                             |
| Nothing is saved or       |  +-------------------------------------------------------------+
| exported.                 |
+---------------------------+
```

### 1.2 A filter is tried

She looks at T3 of plot A, builds "country is any of: Norway", and presses **Try**. While the app counts, a line says so (as today in Audit).
Then:

```
+-- Filters ----------------+  +-- Recipe title --------------- (o) Exploration  ( ) Audit --+
| TRIAL                     |  | TRIAL: nothing applied, saved, nor exported.                |
| country is any of Norway  |  | country is any of Norway, at T3: Counts per country.        |
| at T3: Counts per country |  | Rows removed there: 9 of 12. Changes 1 plot: Plot A.        |
| [Change it]  [Discard]    |  | > What it reaches       [ ] Compare     [Add it in Audit]   |
+---------------------------+  +-------------------------------------------------------------+
| Column    [           v]  |  |  | Plot A  TRIAL | Plot B | Plot C |                        |
| [+ Add]  [Try]  [Reset]   |  |  |  (figure, with TRIAL written inside it)                  |
+---------------------------+  +-------------------------------------------------------------+
                               |  Table to view: Source  T1  (o) T3: Counts per country      |
                               |  TRIAL  (data preview, 3 rows)                              |
                               +-------------------------------------------------------------+
```

- The **trial card** (left) and the **trial band** (top of the centre) stay visible in HOME as long as the trial exists, whatever plot or
  table is open. This is the protection against a forgotten trial.
- The band names the place, the rows removed and the plots changed. "What it reaches" opens the full list, with Show beside each.
- **Change it** goes back to the place of the trial and puts the condition in the form again.

### 1.3 Another plot

- A plot the trial reaches: drawn with the trial, marked TRIAL (tab and figure).
- A plot it does not reach: drawn as before, no TRIAL mark. Beside its title: "The trial does not change this plot." The band still says which
  plots it changes.

The trial stays (D-1599).

### 1.4 Another table

The trial stays (D-1599). A table it reaches says TRIAL in the preview title and badge. A table that comes **before** the place on the path says
"The trial starts later on the path, so this table is not changed." A table beside the path says "The trial does not change this table." The condition
in the form that was **not** tried yet is removed, with the notice of today (D-0311: a condition belongs to the table it was built on).

### 1.5 To Audit and back

- She presses Audit. The trial follows (D-1583). The centre shows the place of the trial; "Path of the data" opens with that place chosen; the
  condition is in the Filters panel; the plot stays above when it is built from that place (D-1423). Figures and tables still say TRIAL. The scroll position stays
  (D-1488, D-1584).
- Nothing else to do if the place is right: she writes the reason in the right panel and presses Add. If she wants the change earlier or later on the path,
  she chooses the other place, presses Try, then gives the reason and adds.
- She goes back to Exploration without adding: the trial is still there. Exploration returns to its own tab (D-0802).

### 1.6 Another user space and back

Gallery, Blueprint or Test Lab: the trial waits. Back in HOME, everything is as she left it (D-1599).

### 1.7 Add

In Audit: the reason, then "Confirm and add" at each place (D-0782). The TRIAL marks go, the band says "Audited: 3 steps applied to the recipe", the session is
saved. In Exploration the same tables and plots now show the step as added.

### 1.8 Discard

The card, the band and every TRIAL mark go at once. Tables and plots show the state before the trial: with the added audit steps. No question is
asked, except the one of today when the step was already added at some places and not at others (D-0782 point 4).

### 1.9 Another recipe, another session

The trial ends, with one line: "The trial ended: it was not applied, not saved and not exported." The same when a session is restored or
imported, and (PROPOSAL) when the data or the metadata change under the trial, because its numbers would be wrong. Coming back to the first
recipe does not bring the trial back.

Closing the browser tab, **reloading the page**, or losing the connection to the app also ends it, without a line: the app cannot speak to a
closed page. The help text must say so.

### 1.10 Export while a trial is on

The export is the same as without the trial: the recipe's result plus the added audit steps. The Export panel says, in the amber of a trial, above its button:
"A trial is on. It is NOT in the export. The plots marked TRIAL will look different in the export." Whether the app should also ask is open choice 4.

### 1.11 A setup without Audit (for example the web demo)

The same Try, card, band and marks. The button "Add it in Audit" and the Compare switch are not there. The card says: "This is a trial. It is lost when you leave. It is
not saved and not exported." (D-1531). Discard shows the result again.

## 2. The scope of a trial

| Question | Answer | Status |
|---|---|---|
| Where does it act? | At the place of the table she looks at when she presses Try, and on everything built from it | DECIDED (D-1581, D-1583) |
| Which place is "T3"? | The named T3 the open plot reads. When the plot reads a T1 or a T2 directly, the empty T3 before that plot: the trial then changes **this plot only** | DECIDED for a step (D-1456); PROPOSAL that a trial uses the same rule |
| A T3 read by several plots | The trial changes all of them; the band names them first. "This plot only" (the node of D-1514) is offered in Audit, not in Exploration: it is to be used as little as possible | DECIDED (D-1466, D-1475, D-1514); PROPOSAL for the last part |
| A table picked in the Tables list, with no T3 steps | Its T3 equals its T2 (or T1). The trial is made at that T2 or T1, so that the plots below it follow. It is never made at an empty T3 that nothing reads | PROPOSAL (follows D-1420) |
| The path through joins | A joined table reads the T1 of its tables. So a trial at a T2 or T3 does not reach the joined tables. The band says it when it matters | DECIDED (`from:` study 9.3) |
| A plot or table not reached | No mark; one line (1.3, 1.4). A table that is built from the place but does not change counts as not reached | PROPOSAL, as built in Audit |
| No row removed | "No row was removed here. Either nothing matched, or the step is at a wrong place." It is not shown as a trial | DECIDED (D-0816, D-0845) |
| A column drop | Allowed at T1, T2 and T3 (D-0781, D-0878). The column chooser alone only hides columns. The drop starts with its own Try, beside the table (D-1490) | DECIDED; PROPOSAL that the same Try stands in Exploration |
| A drop of a column that a later join, step or plot needs | Refused at Try, with the sentence that names what needs it. Nothing is tried | DECIDED (D-0358, D-0927), as built (`key_drop.DropGate`) |
| A place whose path cannot be followed yet | As in Audit: a row condition can be tried; the band says "The app cannot yet follow the path here, so the list of what it reaches may be incomplete". A drop the join may need is refused. If the path cannot be drawn at all, nothing is tried and the reason is said | DECIDED (D-0452, D-0844) for Audit; PROPOSAL the same here |
| A source file as received; the metadata | Not places (D-0842, D-0632). See section 3 | DECIDED |
| Several trials at once | **One.** One trial may hold several conditions, or several dropped columns, but not conditions and columns together. A new Try replaces it, and says so | DECIDED in Audit (D-0672: one at a time); PROPOSAL the same in Exploration |

**Values that were already computed.** This matters more than before, because plots now move with the trial. When the place comes after a mean, a count, a
rank or an interval was computed, those numbers are **not** computed again. The band must say it, in the decided sentences:

- "A value computed earlier in the path (mean, count, rank, z-score) still includes the removed rows." (D-0820, D-1520)
- "A removal after head, sample or unique does not bring other rows in." (D-0821)
- "To remove a sample from the numbers too, try it at an earlier table: T1: isolates." (D-1521) The link opens that table. The user decides; the app only names it.

These sentences are decided and not built (HOME-TRIAL-SENTENCES-1). They must be on the screen **before** a trial changes a plot in Exploration.

## 3. Today's exploration filters: are they the trial now?

### 3.1 What the user would see

Today "Apply" in Exploration filters the table she looks at, and never a plot. If that stayed beside Try, the panel would have two buttons that look alike:

| Button | The table | The plots | When she opens another table | Can be added |
|---|---|---|---|---|
| Apply (today) | filtered | not changed | forgotten | no |
| Try (new) | filtered | changed | kept | yes |

A scientist cannot be expected to remember this difference. Two filters could also be on at once: an applied one on the table, and a tried one under it.
The table would then show fewer rows than the plot above it, and no mark would explain it.

**PROPOSAL (open choice 1): one button, one kind.** On every table that is a place, the button is **Try**, and what it makes **is** the trial. "Apply" goes.

A filter that is not a trial then remains in two cases only, and for both D-0311 holds as D-1599 says:

1. **A condition in the form that was not tried yet.** It belongs to the table it was built on. Opening another table removes it, with the notice of today.
2. **A filter on a table that is not a place**: a source file as received, or the metadata. Nothing can be tried there. The button reads
   **"Filter this view"**, and the line under it says "Only to look. It changes no plot." It is forgotten when she opens another table.

### 3.2 Every state and event of both

"View filter" = the filter of case 2. "Form" = the condition not tried yet, case 1.

| Event | Form | View filter | Trial | Decided by |
|---|---|---|---|---|
| Try (first) | kept in the form while she stays on this table | - | starts | D-1581 |
| Try again | as above | - | the new one replaces the old one, with a line | D-0672 |
| + Add, or a bin on a row, after a trial | changes | - | **open choice 3**; recommended: stays, with the line "The form differs from the trial. Press Try to use it." | D-0839 against D-1599 |
| Reset | emptied | removed | stays: Discard is the only way to remove it | PROPOSAL |
| Another plot on the same table | kept | kept | stays | D-0505, D-0506; D-1599 |
| Another plot on another table; T1, T2, T3; another source table; a table picked | removed, with a notice | removed, with a notice | stays | D-0311, D-0772, D-1493; D-1599 |
| Exploration to Audit | replaced by the condition of the trial; with no trial, removed with a notice | removed | follows | D-0361 in part, D-1583 |
| Audit to Exploration | as for another table | - | stays | D-1599; PROPOSAL (D-1599 does not name this direction) |
| Another user space and back | kept | kept | stays | D-0938, D-1599 |
| An audit step is removed with its bin | kept | - | computed again on the new state, with a line | PROPOSAL (today it ends) |
| "Confirm and add" at one of several places | kept | - | computed again for the places left (as built) | D-0782 |
| Add at the last place | emptied | - | ends: it is an audit step now | D-1599 |
| Discard | kept | - | ends | D-1599 |
| Another recipe or session; a restore; an import | removed | removed | ends, with a line | D-1599 |
| The data or the metadata change | removed | removed | ends, with a line | PROPOSAL: the numbers would be wrong |
| Reload, closed tab, lost connection | lost | lost | lost, no line | D-1599 |

When the form is removed because she opened another table, and it holds exactly the trial's condition, there is no notice: nothing is lost, the card still shows it.

**A trial that leaves a plot with nothing to draw.** The plot's place shows the plain error, with TRIAL; the band says the same; Discard brings the plot back.
The trial is not refused: trying is how the user finds out. The refusal of an undrawable plot when a recipe is **opened** stays as it is (D-1581).

## 4. Correctness: how a trial cannot become a result

### 4.1 What protects today, and what is missing

| Where a trial could leak | What stops it today (read in the code) | Missing |
|---|---|---|
| The export | The export reads the added steps only (`_audited_t3_lf`, `_audit_run_for_export`); no trial reader is handed to it (`export_handlers.py` signature) | No test exports **while a trial is on**. The existing test compares three texts for the view (`test_export_unchanged_by_the_view.py:27`), with no trial and no real change of mode |
| The export check C4 | `steps_check` (`session_part.py:67`) compares the steps in the view with the last save. A trial is in neither | A test that C4 gives the same answer with a trial on |
| A saved session, a session zip | A save is written from `audit_pipeline` (`audit_session_save.py`); a trial is never in it | A test with a trial started in Exploration |
| The audit log | Written only at Add, removal, restore and export | The same |
| The stored tables | The trial is built in its own folder `audit_trial/<token>`, one per page (`audit_trial.py`, module text) | A test that hashes `tables/` and `audit_tables/` before and after a Try in Exploration |
| The keys | `apply_trial` moves a stored table only when the key inside the file is the key wanted (`_move_if_key`) | - (tested) |
| The placeholder reason | Every tried step carries the text `TRIAL_REASON`, only inside the trial's own copy (`audit_trial.py:78`) | **New guard:** the writer of a save and the export refuse a step whose reason is that text. If any later bug passes a tried step on, the app stops instead of exporting it |
| The export code using a trial later | - | **New guard:** a test that reads the imports of the export, session and log modules and fails when one imports `audit_trial` or `audit_try`, or takes an argument named after a trial |
| An old trial after a crash | `clean_trials` empties the folders at start | Known gap, not new: two app processes on one user folder empty each other's trials (`current_limits.md:128`) |

A remark found on the way: the plot render names `test_filters_change_the_table_not_the_plot.py` as its guard (`home_theater.py:999`). That file is not on any branch.
So the rule "an exploration filter never changes a plot" has less protection than the code says. The new tests must not rely on it.

### 4.2 The cache keys

Nothing changes in the keys. A trial's tables carry the key of the steps tried, inside the trial's own folder. D-1581 "never in a key" is read as: no key of a stored or exported
table changes because a trial exists. The test of 4.1 (folders hashed before and after) proves it.

### 4.3 What the TRIAL mark covers

| Shown | Mark | Today |
|---|---|---|
| The figure | The word TRIAL and "not applied, not saved, not exported" written **inside the picture** | **Missing.** Today the mark stands beside the figure (`_badge_ui`, `trial_plot_label_ui`), so a saved picture does not carry it |
| The plot tab, the line in the Tables list | TRIAL after the name of every plot and table it reaches | Missing |
| The band, the trial card | Always, while a trial exists | Band: Audit only. Card: new |
| The data preview | In its title and its badge | Audit only |
| Compare | Left: "Audited: steps applied" (the state before the trial). Right: "TRIAL". The switch that puts the original on the left stays (D-0671). With no trial: original on the left, audited on the right | Audit only |
| A picture saved from the browser (right click) | Carries the mark, because it is inside the picture | Missing |
| A table | HOME has no download of a table or a picture (no `render.download` outside the export, the session and TEST_LAB). Rows copied by hand from the preview carry no mark: this cannot be prevented, and the help says it | - |

The mark is put on by HOME after the plot is drawn (PROPOSAL). The plot library and the recipe know nothing about it, so the export, which draws its own figure, cannot get it. It is written over
the edge of the picture and must not move or resize the plot: a test compares the picture with and without the mark outside the marked area.

### 4.4 Exploration and Audit must show what the export holds

Two things follow from D-1582 and are needed for "what the figure shows is what the export contains":

1. **The seeds of Reshuffle.** A seed kept with Reshuffle is part of the export. Today the Exploration figure does not use it (`home_theater.py:1025-1031`). It must, or the same plot looks different in
   the two views. The Reshuffle **button** stays in Audit only (D-0341).
2. **The audited table files.** Today the export writes `T1_data_audited.tsv` beside `T1_data.tsv` only when it is made in Audit mode (`export_handlers.py:1150`). The reason was that Exploration
   showed the originals. That reason is gone. See open choice 5.

## 5. The reactive design (for the builder)

### 5.1 The values

| Value | Holds | Written by | Read by |
|---|---|---|---|
| `trial_state` (exists) | None, or the one trial: its place(s), its nodes, the engine's answer, its **own copy** of the condition rows (new), the kind | `trial_handlers.py` only, in effects | plot, Compare, preview, badges, title, band, card, tab marks, the line of the Export panel |
| `_pending_filters` (exists) | The form | `filter_and_audit_handlers.py`; the effect that carries the trial into Audit | the form, Try |
| `applied_filters` | Only the view filter of a source file or the metadata (choice 1). Renamed, so that no old reader survives by accident | `filter_and_audit_handlers.py` | the preview, for those two views only |
| `shown_item`, `data_view`, `source_table`, `home_mode` | As today | As today; plus "carry into Audit" sets `shown_item` | As today |
| `trial_left_original`, `_audit_compare` | As today | As today | Both views |

### 5.2 The effects that change (R2, R3)

- **Try** (`_try_step`): today it returns at once outside Audit (`trial_handlers.py`). It takes the place from one new pure function, `place_of_view(view, plot, table, graph)`: the place of the table
  on screen in either view, or the sentence why it is not a place. In Exploration there is exactly one place; "Path of the data" is not read.
- **What ends a trial** (`end_cause`): the causes "you left Audit mode", "the places chosen changed" and (choice 3) "the condition changed" go. "An audit step was applied or removed" becomes
  "computed again". Recipe, data and session stay.
- **Carry into Audit**: runs on the change of `home_mode` from exploration to audit with a trial alive. It sets the shown item to the trial's place, the rows of the form to the trial's rows, the kind switch, and for a
  drop the chooser's selection. It sends one message to the page so that "Path of the data" has that place chosen (the choice lives in the page: `lineage_view.js`, `lineage_chosen`; a message like `lineage_forget`
  exists, one to choose does not).
- **The stamp on a row of the form**: `view_key` contains the mode today (`t3_audit_engine.py:83`), so a row built in Exploration counts as "built on another table" in Audit. The stamp becomes the
  place (or the source table), without the mode.
- **A new Add guard**: Add writes what was **tried**. When the form or the chosen places differ from the trial, Add is off, with "Press Try again: the condition or the place changed." So nothing is added that was not seen.

### 5.3 The outputs

- `table_for` (`audit_place_view.py:261`) has a branch that always gives the originals in Exploration. It goes: both views use trial, then audited, then original. `_resolve_active_lf`,
  the plot render, the badges, the title and the chooser lose their `_in_audit()` gate on **data**; they keep it on **controls**. This is the heart of the change, and it removes code.
- The band, the card, the tab marks and the line of the Export panel are outputs of their own. They mount no input that another state redraws (R4). The tabs are **not** drawn again for a mark: redrawing them would lose the open
  tab. The marks come from a small output of styles, or a message to the page; the builder chooses, and a browser test checks that the open tab stays.
- Every new output that mounts a control from an isolated choice goes on the list of `home_return.py`.
- No render writes a value (R1). The notices use the one result line of the `audit` panel (`notices.py`); the card and the band are state, not notices.

### 5.4 What is computed again, and what must be measured

| Change | Computed again |
|---|---|
| Try | The steps from the place down, for the whole recipe; then both versions of every reached table are compared (`_compare`, `same_table`); then the open plot, the preview, its row count |
| Another plot tab | Its table and its figure. **The T3 of an audited or tried recipe is never stored**, so it is computed at every look |
| Discard | The open plot, the preview, its row count |
| To Audit and back | The open plot; no new trial |

Not measured here. To measure on cgMLST before slice T3 is accepted, and again on the web demo's machine: (1) the time from Try to the figure; (2) the part of `_compare` in it, since it reads every reached table in full; (3) a change
of plot tab with a trial on, against without; (4) the memory at the highest point; (5) how long the page does not answer, because a Try holds the app's one loop; (6) two users who press Try at the same time.
If (1) or (5) is long, the first remedy is to compare only the tables on screen at once and the others when "What it reaches" is opened. That is a change of order, not of result.

### 5.5 The flags

Try in Exploration needs `interactivity_enabled` only (D-1531). No new flag (PROPOSAL). `t3_sandbox_enabled` keeps the switch, Add and the right panel. Comparison still requires the audit (D-0018),
so a setup without audit has no Compare (open choice 6). D-1535 is not touched.

### 5.6 Files

| File | Change |
|---|---|
| `app/modules/audit_place_view.py` | `table_for` with one rule for both views; `place_of_view` |
| `app/modules/audit_try.py` | `end_cause`, `world_of` without mode and places; the sentences for Exploration |
| `app/modules/t3_audit_engine.py`, `view_badge.py`, `tables_list.py` | The stamp without the mode; badges and marks in both views |
| `app/modules/trial_mark.py` (new) | The mark inside the figure. It is listed in the engine boundary list |
| `app/handlers/trial_handlers.py` | Try in both views; carry; compute again; the Add guard |
| `app/handlers/filter_and_audit_handlers.py` | Try in the Filters panel; the card; "Filter this view" |
| `app/handlers/home_theater.py` | The data gates; band, Compare and marks in Exploration; seeds |
| `app/handlers/export_handlers.py` | The line above the button; choice 5 |
| `app/src/www/lineage_view.js`, `config/ui/theme.css` | Choose a place from the app; card and tab marks, with the colours of a trial that exist |

**Removed:** Apply in Exploration and its badge "N preview filter(s) on"; the branch "Exploration shows the originals"; the end causes of 5.2; the sentences "never a plot"; the "Exploration mode" sentences of the export README (choice 5).

### 5.7 HOME-AUDIT-ENTRY-MOVE: what comes first, what is not needed any more

| Its part | Before this design? | Why |
|---|---|---|
| 1 scroll position | Yes | Built on `task/home-scroll-keep` |
| 3 Try in the left Filters panel, right of "+ Add" | **Yes** | The same button then serves both views. Without it, Try would have to be built twice |
| 4 reason and Add in the right panel | **Yes** | It leaves the centre with the result of the trial only, and that is what Exploration shows too |
| 2 right panel lists the steps of the shown table; 5 audit steps only | Any time | Audit only; not touched here |

Not needed any more: its wording that Apply and the exploration filters stay in the left panel (if choice 1 is one button). **Try beside the table** for a column drop must be built so that it can stand in Exploration too: build it
without an Audit gate inside, and let the caller decide.

