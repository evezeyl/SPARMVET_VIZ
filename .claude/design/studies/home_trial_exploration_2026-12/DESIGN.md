# Trials in Exploration (HOME): design and build plan

Status: DESIGN, brought up to Eve's answers of 2026-12-19 (questions 280.1 to 280.6, D-1613, D-1618 to D-1623). Nothing here is built. Task HOME-TRIAL-IN-EXPLORATION-DESIGN. Base: `dev` d9d540da6; checked against the code of `from:` on branch `task/from-s5-home` (f2bc04731), section 9.
All words shown on screens are PROVISIONAL.

Tags: **DECIDED (D-nnnn)** = a ledger line of Eve. **PROPOSAL** = this page's way to build it, inside the decisions.
**OPEN** = only Eve can say; none is open now (section 11). Facts about the code were read in the files named (verified by reading;
the app was not run). What is only reasoned says so.

## 0. The design in short

1. HOME keeps its two views (D-1580). **Exploration** is for looking and trying. **Audit** is for choosing where a change is made, giving the
   reason and adding it.
2. Both views now show the same data: the recipe's result **with the audit steps already added** (D-1582). The original is in Compare.
3. In Exploration the user builds a condition, or deselects columns, and presses **Try**. It is the only button: there is no Apply on a place (D-1618). The change acts at once on the table she looks at and on
   every table and plot built from it (D-1581), so a table and its plots always agree. Each of them says **TRIAL**, the figure too.
4. There is **one trial at a time**. It stays while she looks at other plots and tables, and it goes with her into Audit, keeping the place where it was made (D-1583, D-1599, D-1619). It stays when she changes the
   condition, until she presses Try again (D-1620). It is lost with Discard, with another recipe or session, or when the app is closed. Only Add makes it an audit step.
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
| [Change it]  [Discard]    |  | > What it reaches       [ ] Compare     [Go to Audit]       |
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
- The band names the place, the rows removed and the plots changed. "What it reaches" opens the full list, with Show beside each. Words (PROVISIONAL, from the user viewpoint): "Plot A is drawn without 9 of 12 countries." (not "Changes 1 plot"); "the table where you made the change" and "affected" (not "place", "reached"); the table is named in "Rows removed there"; the button is "Go to Audit to add it with a reason. Nothing is added yet."; on the card: "Reloading this page deletes the trial."
- The warning of D-1613 stands in the band, before the plot changes: "A trial only means something if it is made at the right table. Where a change belongs depends on why you make it. The app cannot choose it for you." Under it the three sentences of section 2. The band carries no Compare switch beside them when the setup has no audit (D-1623).
- To keep the screen quiet: one mark per plot tab and per table, no mark on a thing the trial does not change.
- **Change it** goes back to the place of the trial and puts the condition in the form again.

### 1.3 Another plot

- A plot the trial reaches: drawn with the trial, marked TRIAL (tab and figure).
- A plot it does not reach: drawn as before, no TRIAL mark. Beside its title: "The trial does not change this plot." The band still says which
  plots it changes.

The trial stays (D-1599).

### 1.4 Another table

The trial stays (D-1599). A table it reaches says TRIAL in the preview title and badge. A table that comes **before** the place on the path says
"The trial starts later on the path, so this table is not changed." A table beside the path says "The trial does not change this table." The condition
in the form that was **not** tried yet is removed, with the notice of today (D-0311: a condition belongs to the table it was built on). The tried condition is not removed: the card still shows it.

### 1.5 To Audit and back

- She presses Audit. The trial follows and **keeps the place where it was made** (D-1583, D-1619). If she had moved to another table meanwhile, the table of the trial is the one that opens, the numbers do not change, and the band says why that table is open ("This table is open because the trial was made here."). The centre shows the place of the trial; "Path of the data" opens with that place chosen; the
  condition is in the Filters panel; the plot stays above when it is built from that place (D-1423). Figures and tables still say TRIAL. The scroll position stays
  (D-1488, D-1584).
- Nothing else to do if the place is right: she writes the reason in the right panel and presses Add. She can **adjust the place before Add** (D-1619): she chooses another place and presses Try again; Add stays off until she has (D-1620), and the page says why.
  "Still a trial. Not saved until you add it with a reason." stands in the band (user viewpoint).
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
"A trial is on. It is NOT in the export. The plots marked TRIAL will look different in the export." (D-1621). **No question is asked**: only steps added to the audit are exported, so the line is enough. The line is there only while a trial is on. The export lists its files (the audited table files are always written, D-1622).

### 1.11 A setup without Audit (for example the web demo)

The same Try, card, band and marks. The button "Go to Audit" and the Compare switch are not there: no Compare in a setup without Audit (D-1623, D-0018). The card says: "This is a trial. It is lost when you leave. It is
not saved and not exported." (D-1531). Discard shows the result again.

## 2. The scope of a trial

| Question | Answer | Status |
|---|---|---|
| Where does it act? | At the place of the table she looks at when she presses Try, and on everything built from it | DECIDED (D-1581, D-1583) |
| Which place is "T3"? | The named T3 the open plot reads: the node its `from:` names (`graph.plot_from`). A figure (`P:<plot>`) is shown, never a place: Try takes the node its `from:` names (`Viewed.data_place`). When the plot reads a T1 or a T2 directly, that T1 or T2 is the place; the trial reaches everything built from it | DECIDED (D-1456, D-1426); the empty T3 "before the plot" of the old text is gone with the `from:` form |
| A T3 read by several plots | The trial changes all of them; the band names them first. "Steps for this plot" (the place `audit_for_<plot>`, `utils.audit_place_id`, D-1514, D-1612) is made by the audit only, at Add; it is not offered in Exploration: it is to be used as little as possible | DECIDED (D-1466, D-1475, D-1514, D-1612); PROPOSAL for the last part |
| A table picked in the Tables list, with no steps of its own | An unwritten tier equals the one before it (259.5a), and `place_path.resolve` gives the written place. The trial is made there, so that the plots below it follow | PROPOSAL (follows D-1420) |
| The path through joins | A joined table reads the T1 of its tables. So a trial at a T2 or T3 does not reach the joined tables. The band says it when it matters | DECIDED (`from:` study 9.3) |
| A plot or table not reached | No mark; one line (1.3, 1.4). A table that is built from the place but does not change counts as not reached | PROPOSAL, as built in Audit |
| No row removed | "No row was removed here. Either nothing matched, or the step is at a wrong place." It is not shown as a trial | DECIDED (D-0816, D-0845) |
| A column drop | Allowed at T1, T2 and T3 (D-0781, D-0878). The column chooser alone only hides columns. The drop starts with its own Try, beside the table (D-1490) | DECIDED; PROPOSAL that the same Try stands in Exploration |
| A drop of a column that a later join, step or plot needs | Refused at Try, with the sentence that names what needs it. Nothing is tried | DECIDED (D-0358, D-0927), as built (`key_drop.DropGate`) |
| A place whose path cannot be followed yet | As in Audit: a row condition can be tried; the band says "The app cannot yet follow the path here, so the list of what it reaches may be incomplete". A drop the join may need is refused. If the path cannot be drawn at all, nothing is tried and the reason is said | DECIDED (D-0452, D-0844) for Audit; PROPOSAL the same here |
| A source file as received; the metadata | Not places (D-0842, D-0632). See section 3 | DECIDED |
| Where does the trial go when she presses Audit? | The place where it was made, not the table she looks at then (D-1619) | DECIDED (D-1619) |
| Warning about the place | Shown before the plot changes: the right table has to be chosen for a trial to mean something; where a change belongs depends on the reason; the app cannot choose or automate it (D-1613) | DECIDED (D-1613) |
| Several trials at once | **One.** One trial may hold several conditions, or several dropped columns, but not conditions and columns together. A new Try replaces it, and says so | DECIDED in Audit (D-0672: one at a time); PROPOSAL the same in Exploration |

**Values that were already computed.** This matters more than before, because plots now move with the trial. When the place comes after a mean, a count, a
rank or an interval was computed, those numbers are **not** computed again. The band must say it, in the decided sentences:

- "A value computed earlier in the path (mean, count, rank, z-score) still includes the removed rows." (D-0820, D-1520)
- "A removal after head, sample or unique does not bring other rows in." (D-0821)
- "To remove a sample from the numbers too, try it at an earlier table: T1: isolates." (D-1521) The link opens that table. The user decides; the app only names it.

These sentences are decided and not built (HOME-TRIAL-SENTENCES-1). They must be on the screen **before** a trial changes a plot in Exploration. They come in the **same delivery** as the first trial that changes a plot, together with the warning of D-1613 (section 1.2) and the word TRIAL inside the figure (section 4.3); no earlier delivery.

**Guards of the scientist viewpoint** (each has a test, section 8):

1. Shown in the band before the plot changes: the three sentences, the link to the earlier table, the rows removed **before and after**, and the line "No row was removed here" (D-0816, D-0845). Words alone are not enough: the mark inside the figure is part of the guard (section 4.3).
2. A condition on an id that matches nothing says so at once: "0 of 7 rows match". A removal that fails silently would look like a clean plot. The comparison of text is exact (case and spaces count); the band says so when the value matches no row but matches one when case and spaces are ignored (PROPOSAL, a hint that names it, never a change of the value).
3. Missing values: a comparison (`!=`, `<`) does not remove a row whose value is missing, and NaN is not null. The band shows the count of rows with a missing value in the column, and the number of rows that were counted in a number the plot shows is not hidden behind the number of rows (a mean over 2 rows of which 1 has a value). PROPOSAL for the words; the counts come from `PlaceEffect`.
4. A trial is lost at a reload, with no line: the card says "Reloading this page deletes the trial."
5. A trial at a table after a mean or count changes the plot but not the numbers computed before it (D-0820): this is the first sentence, not a footnote.

## 3. Today's exploration filters: Try only

### 3.1 What the user sees (DECIDED, D-1618)

Try is the only button on a table that is a place. "Apply" goes. A table and its plots always agree: what she sees in the table is what the plots are drawn from. She can still look at a table: she tries, and the plots follow, marked TRIAL and not exported. Discard or Compare gives the earlier state back.

A filter that is not a trial remains in two cases only:

1. **A condition in the form that was not tried yet.** It belongs to the table it was built on. Opening another table removes it, with the notice of today (D-0311).
2. **A filter on a table that is not a place**: a source file as received (`DS:<table>`) or the metadata (D-0842, D-0632). Nothing can be tried there. The button reads **"Filter this view"**, and the line under it says "Only to look. It changes no plot." It is forgotten when she opens another table. This is the filter "for looking" that D-1618 keeps.

### 3.2 Every state and event of both

"View filter" = the filter of case 2. "Form" = the condition not tried yet, case 1.

| Event | Form | View filter | Trial | Decided by |
|---|---|---|---|---|
| Try (first) | kept in the form while she stays on this table | - | starts | D-1581, D-1618 |
| Try again | as above | - | the new one replaces the old one, with a line | D-0672 |
| + Add, or a bin on a row, after a trial | changes | - | **stays**; the line "The form differs from the trial. Press Try to use it."; Add is off, with the reason shown | D-1620 |
| A place chosen in Audit differs from the trial's | - | - | **stays**; same line, same Add guard | D-1620, D-1619 |
| Reset | emptied | removed | stays: Discard is the only way to remove it | PROPOSAL |
| Another plot on the same table | kept | kept | stays | D-0505, D-0506; D-1599 |
| Another plot on another table; T1, T2, T3; another source table; a table picked | removed, with a notice | removed, with a notice | stays | D-0311, D-0772, D-1493; D-1599 |
| Exploration to Audit | replaced by the condition of the trial; with no trial, removed with a notice | removed | follows, **at the place where it was made**; the band says why that table is open | D-0361 in part, D-1583, D-1619 |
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

**One state, one reader (correction of finding F1 of the architect viewpoint).** Today two stores hold a trial: `trial_state` (card, band) and `PlaceTrial._stored` (data, marks); if `_alive()` fails (`audit_trial.py`) the band would claim a reach the plot no longer shows. D-1599 makes the life longer, so the risk grows. There is ONE function, `trial_live()`, that every reader of a trial calls (card, band, marks, tables, plots, Export line, Add guard). The watcher that ends a trial is the one effect that clears both stores and writes the line of the cause.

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
| The placeholder reason | Every tried step carries the text `TRIAL_REASON`, only inside the trial's own copy (`audit_trial.py:78`). Tested on the engine (`test_audit_trial.py:243-252`) | **New guard:** the writer of a save and the export refuse a step whose reason is that text. If any later bug passes a tried step on, the app stops instead of exporting it |
| The export code using a trial later | - | **New guard:** a test that reads the imports of the export, session and log modules and fails when one imports `audit_trial` or `audit_try`, or takes an argument named after a trial |
| The export line and the files | The line above the Export button comes from `trial_live()` and is text only (D-1621) | A test: the export of a session with a trial on is byte-equal to the export without, and the line is there only while a trial is on |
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
2. **The audited table files (DECIDED, D-1622).** They are written whenever an audit step changes a table, whatever view the export is made from; the export no longer depends on the view (ADR-090). **Dependency, not planned here:** the export slice of the `from:` migration builds this already (the files take the names of the `from:` form). This design names it as a requirement of slice T2 and does not plan it a second time; T2 only adds the test that the export is byte-equal in both views. Reopens D-0619 and D-0622 in part.

## 5. The reactive design (for the builder)

### 5.1 The values

| Value | Holds | Written by | Read by |
|---|---|---|---|
| `trial_state` (exists) | None, or the one trial: its place(s), its nodes, the engine's answer, its **own copy** of the condition rows (`TrialWorld.rows` exists, `audit_try.py`; the new part is that the copy is the one the Add guard compares with), the kind. Read only through `trial_live()` (3.2) | `trial_handlers.py` only, in effects | plot, Compare, preview, badges, title, band, card, tab marks, the line of the Export panel |
| `add_blocked` (new) | None, or the sentence why Add is off (the form or the places differ from the trial) | ONE effect (R2, R3: written only when it changes, like `reason_ok`) | the right panel; never computed inside `trial_panel_ui` (R4). Correction of finding F3 |
| `_pending_filters` (exists) | The form | `filter_and_audit_handlers.py`; the effect that carries the trial into Audit | the form, Try |
| `applied_filters` | Only the view filter of a source file or the metadata (D-1618). Renamed, so that no old reader survives by accident | `filter_and_audit_handlers.py` | the preview, for those two views only |
| `shown_item`, `data_view`, `source_table`, `home_mode` | As today | As today; plus "carry into Audit" sets `shown_item` | As today |
| `trial_left_original`, `_audit_compare` | As today | As today | Both views |

### 5.2 The effects that change (R2, R3)

- **Try** (`_try_step`): today it returns at once outside Audit (`trial_handlers.py:202`). It takes the place from one new pure function, `place_of_view(shown: Viewed)`: `shown.data_place` in either view (for a figure, the node its `from:` names), checked by `step_place_refusal`, or the sentence why it is not a place. In Exploration there is exactly one place; "Path of the data" is not read.
  **Queued Tries (correction of finding F4):** the compute is synchronous and nothing stops a second click. A Try whose signature (`PlaceTrial.signature`) equals the live trial's is skipped; the Try button is disabled by CSS under `html.shiny-busy`.
- **What ends a trial** (`end_cause`): the causes "you left Audit mode", "the places chosen changed" and "the condition changed" go (D-1620, D-1619). "An audit step was applied or removed" becomes
  "computed again". Recipe, data and session stay.
- **Carry into Audit** (D-1619): runs on the change of `home_mode` from exploration to audit with a trial alive. It sets the shown item to the **place of the trial** (not the table on screen), and the band says why that table is open. It sets the rows of the form to the trial's rows, the kind switch, and for a
  drop the chooser's selection. It sends one message to the page so that "Path of the data" has that place chosen (the choice lives in the page: `lineage_view.js`, `lineage_chosen`; a message like `lineage_forget`
  exists, one to choose does not).
- **The stamp on a row of the form**: `view_key` contains the mode today (`t3_audit_engine.py:83`), so a row built in Exploration counts as "built on another table" in Audit. The stamp becomes the
  place (or the source table), without the mode.
- **A new Add guard** (D-1620): Add writes what was **tried**. When the form or the chosen places differ from the trial, Add is off, with "Press Try again: the condition or the place changed." So nothing is added that was not seen. The guard is the Value `add_blocked`, written by one effect (finding F3 corrected).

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
If (1) or (5) is long, the remedy is NOT to compare only the tables on screen: the band and the tab marks need every reached node (correction of finding F2; `compare_shapes` collects both tables in full, `audit_run.py:201`). The remedy is two steps: first the reach from the graph (`plots_below`, `lineage_back`, cheap) and the row counts and column lists of every reached node, which fill the band and the marks; the full comparison (`same_table`) only for the tables she opens and for the nodes whose counts are equal. That is a change of order, not of result, and a node whose counts are equal is compared before it is called "not changed".

### 5.5 The flags

Try in Exploration needs `interactivity_enabled` only (D-1531). No new flag (PROPOSAL). `t3_sandbox_enabled` keeps the switch, Add and the right panel. Comparison still requires the audit (D-0018),
so a setup without audit has no Compare (D-1623). D-1535 is not touched.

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
| `app/handlers/export_handlers.py` | The line above the button (D-1621); the audited files in every view (D-1622, built by the export slice of the migration) |
| `app/src/www/lineage_view.js`, `config/ui/theme.css` | Choose a place from the app; card and tab marks, with the colours of a trial that exist |

**Removed:** Apply in Exploration and its badge "N preview filter(s) on"; the branch "Exploration shows the originals"; the end causes of 5.2; the sentences "never a plot"; the "Exploration mode" sentences of the export README (D-1622).

### 5.7 HOME-AUDIT-ENTRY-MOVE: what comes first, what is not needed any more

| Its part | Before this design? | Why |
|---|---|---|
| 1 scroll position | Yes | Built on `task/home-scroll-keep` |
| 3 Try in the left Filters panel, right of "+ Add" | **Yes** (D-1618: Try only) | The same button then serves both views. Without it, Try would have to be built twice |
| 4 reason and Add in the right panel | **Yes** | It leaves the centre with the result of the trial only, and that is what Exploration shows too |
| 2 right panel lists the steps of the shown table; 5 audit steps only | Any time | Audit only; not touched here |

Not needed any more: its wording that Apply and the exploration filters stay in the left panel (one button, D-1618). **Try beside the table** for a column drop must be built so that it can stand in Exploration too: build it
without an Audit gate inside, and let the caller decide.

## 6. Sentences that will contradict this design

For Eve's yes (D-1572). Nothing is changed before the build and before her yes. The new sentences follow Eve's answers (D-1613, D-1618 to D-1623). The old wording goes to the archive as usual. The two sentences of `ui_implementation_contract.md` and of `rules_verification_testing.md` that say "never changes a plot" are replaced in the same change as the build, not before.

### 6.1 Rules

**R1. `ui_implementation_contract.md`, "The two lists and their gates", first block.**

- Old: "An exploration filter (`applied_filters`) is built on the table viewed and carries the key of that view; it changes only that table and is never applied to a plot, to a stored table or to the export (D-0327)."
- New: "In Exploration the user tries a change (conditions, or a column drop) with Try. A trial acts on the table it is made at and on every table and plot built from it, each marked TRIAL; it is never in a stored table, a key, a saved
  session, the audit log or the export unless it is added in Audit with a reason (D-1581). It lasts until Discard, Add, a change of recipe or session, or the end of the page (D-1599). A filter that is not a trial (a source file as received, the metadata; D-1618) changes only the table viewed
  and is cleared when that table changes (D-0311)."
- Old: "Audit-committed nodes (`_t3_filter_rows()`/`_t3_drop_columns()`) are applied only in Audit mode, on top of the T3 table; Source always shows the file as read, and T1 and T2 show the originals in Exploration and, in Audit mode, the audited tables where an audit step changes them (D-0622, ...)."
- New: "Added audit steps are applied in both views: every table and plot shows the audited data where a step changes it (D-1582, D-0622). The original is in Compare. Source always shows the file as read."

**R2. Same file, "Export: what is never exported".**

- Old: "**Exploration filters are NEVER exported** (D-0005, D-0327): the exploration filters (`applied_filters`: what the user tries in Exploration on Source, T1, T2 or T3 to understand the data, not sent to audit) are a sandbox; there is no checkbox to include them and no `FILTERS.txt`."
- New: "**A trial and a view filter are NEVER exported** (D-0005, D-1581): an export made while a trial is on is the same as one made without it, and the Export panel says so. There is no checkbox to include a trial and no `FILTERS.txt`."

**R3. `rules_verification_testing.md`, section 9.**

- Old: "exploration (filters tried in Exploration on Source, T1, T2 or T3) is a sandbox, never changes a plot and is never exported (D-0327)."
- New: "a trial changes the plots it reaches on the screen only, marked TRIAL, and is never exported, saved or stored unless it is added with a reason (D-1581). A test that touches the export or a session also runs with a trial on."

**R4. `rules_ui_dashboard.md`, section 1.**

- Old: "**T3 = Publication Finisher (...):** Tier 3 scope is **permanently locked** to the audit steps: row filters, row exclusions and column drops, each with a reason."
- New: "**The audit adds only row filters, row exclusions and column drops, at a place (T1, a named T2, a named T3), each with a reason.** The same changes can be tried, without a reason, in Exploration and in Audit (D-1581)."
- Old: "When a plot is "In-Calculation" (recalc ONLY applies to Tier 3 since Tiers 1/2 are immutable Parquet caches), the UI must use a dimming overlay with a "recalculating" message."
- New: "When a plot is being computed, the UI must use a dimming overlay with a "recalculating" message. A trial or an audit step at T1 or T2 recomputes the tables below it, in a folder of its own; the stored tables of the original recipe never change."

**R5. `rules_app_features_flags.md`, Group B.**

- Old: "t3_sandbox_enabled ← the audit: "Mode: Exploration | Audit" switch, Try and Add to audit pipeline, right sidebar audit panel". New: "... switch, Add to audit pipeline, right sidebar audit panel (Try needs `interactivity_enabled` only, D-1531)".
- Old: "comparison_mode_enabled ← the Compare switch of Audit mode ("Original" | "Audited")". New: "... the Compare switch, in Exploration and in Audit (D-1582)".

**R6. `rules_viz_factory.md`, section 4.**

- Old: "HOME passes no exploration filter to a plot (D-0327)."
- New: "HOME never passes a filter to a plot through this interface: a trial or an audit step changes the table the plot reads (D-1581)."

**R7. `rules_css_style_spec.md`, sections 13 to 16.** The trial band, the trial look and Compare are named for Audit mode only. New: "in both views". One section is added for the card, the tab mark and the mark inside the figure, with the existing colours of a trial.

**R8. ADR-099** (point 1 says Exploration and audit are two different things, and that Exploration shows the original data). Needs a new ADR that replaces that point in part, and the mark on ADR-099. `agent_principles.md` point 2 ("exploration is never exported") stays true.

### 6.2 Design pages

| Page | Old sentence | Change |
|---|---|---|
| `spaces/HOME.md` 4 | "Audit mode is the only way to change data, a plot or an export (D-0016)." | "Audit is the only way to change an export. A trial changes what the screen shows, marked TRIAL." |
| 4 | "**Switching mode clears the exploration filters** with a notice ... Leaving Audit mode forgets the item shown and ends a trial" | "A trial follows in both directions. A condition not tried yet is cleared." |
| 4 | "**Compare** is one switch above the plots, in Audit mode only" | "... in both views, when the setup has the audit." |
| 5 | "Each plot shows one version only: the Result, drawn from its T3 ... an exploration filter never changes a plot." | "Each plot shows the audited result, or the trial when it reaches it. Compare shows the original." |
| 5 | The table "Change / Exploration filters" and the notice "Exploration: filters change this table only, never a plot. Nothing here is exported." | The table of 3.2 of this page; "Try changes the tables and plots you see. Nothing is saved or exported." |
| 11 | "**A trial ends** (built). With Discard ... when the condition, the places chosen, the mode, the template or data, the applied steps or a restored session change." | The list of 3.2 |
| 6, 7, 10, 14, 18, 20, 21, 22 | Sentences that give a trial, a band or Compare to Audit only | Same change, written at the build |
| `home_audit_what_is_true_now.md` | Sentence 6: "Exploration never changes a plot and is never exported" | "A trial, in either view, is never exported." |
| `home_guardrails.md` sections 2, 3, 5 | The row "Exploration filters changing a plot" | Replaced by the guards of 4.1 |
| `export_specification.md` 16, 45, 110 | Rule 2; the reminder; the audited files "in Audit mode" | As R2; D-1622 |
| `plot_config_cascade.md` 26 | "An exploration filter never changes a plot" | Removed |
| `current_limits.md` | - | New lines: one trial at a time; lost at a reload; no mark on rows copied by hand; no Compare without audit |

### 6.3 User documentation

| File and line | Old | New |
|---|---|---|
| `user_guide/system_transparency.qmd:67` | "Your filters change the table you view and never the plot. Nothing here is saved or exported." | "You can **try** a change. It acts on the tables and plots built from the table you look at, each marked TRIAL. Nothing is saved or exported until you add it in Audit." |
| same, 95 and 104 | "In Exploration this is a **preview**: it changes the **table you view only** ... and never a plot."; "click **Apply** to show the filter in the data table" | Rewritten for Try, the card and Discard |
| `user_guide/audit_pipeline.qmd:10` | "Exploration (look at the data; one plot, the Result; nothing is saved)" | "Exploration (look at the result with your added steps, and try changes; nothing is saved)" |
| same, 126 | "in Exploration mode every view shows the original" | "both views show the audited data; the original is in Compare" |
| same, 130 | "When you export in **Exploration** mode the table files are the originals only" | Removed (D-1622) |
| `user_guide/glossary_and_feedback.qmd:27` | "Nothing is saved, exported, or changed in a plot." | "You can try changes. They are marked TRIAL, and are not saved or exported." Add: **Trial** |
| `appendix/FAQ.qmd:63` | "Click **Apply** (in Exploration) — the filter is a temporary preview ... never a plot" | Rewritten for Try |
| `workflows/ui_app_features.qmd:122, 375`; `workflows/dashboard_app.qmd:54` | "filters change the table you view only" | As R1 |

The guides also need one new short part: "A trial is lost when you reload the page." and the warning of D-1613 in plain words.

## 7. Where a decision leads to a confusing result

Nothing here reopens a decision by itself. These are the points where the decided text, followed to the letter, would surprise the user.

**C1. The most natural trial is made at the latest table.** HOME starts on T3 (D-0365, D-1492) and a trial is made at the table she looks at (D-1583). The screen warns that the right place has to be chosen (D-1613). But T3 often comes after the means and counts. Example: T1 lists the samples, T3 holds the
mean per country. She wants to leave out three bad samples. At T3 she can only leave out a whole country, and the means still contain the bad samples. Her own rule says: remove a sample as early as possible (D-1521). *Remedy, in this design:* the sentences of
section 2, with the link to the earlier table, shown before anything else in the band. The app informs and does not move the trial. **This is the point that can give a wrong reading of a figure. It must be in the first slice that lets a trial change a plot.**

**C2. "The table she was looking at" can be another table than the one of the trial.** D-1583 was said before D-1599. With D-1599 she may try at T1 of *isolates*, then open plot C, which reads another table, then press Audit. If the place became the table she looks at *then*, the same condition would move to
another table, or would not fit there, and the result would change without a click of hers. *Decided (D-1619):* the trial keeps the place where it was made, and the band says why that table is open.

**C3. D-0839 ends a trial when the condition changes; D-1599 does not name this.** In Exploration she will often type the next condition while looking at the trial. If that ends the trial, every plot changes back at the first "+ Add". *Decided (D-1620):* the trial stays until Try is pressed again; Add is off meanwhile and the page says why.

**C4. The two views look the same.** After D-1582 and D-1583 both show audited data and both show the trial. A user may ask why there are two. *Remedy:* the line under the switch says the difference: "Exploration: look and try." / "Audit: choose where a change is made, give the reason, add it."

**C5. A figure on the screen that is not the figure of the export.** Our rule is that what the figure shows is what the export contains. With a trial on, this is not true, by decision. The mark inside the figure is therefore not a decoration: without it the rule is broken. The trial must not be released to users before that mark is in.

**C6. "T3" does not always reach the same plots.** At a place that one plot reads, the trial changes one plot; at a place that three plots read, it changes three. The choice looks the same on the screen. *Remedy:* the band always counts and names the plots. A figure shown is never the place: Try takes the node its `from:` names (section 9).

## 8. Build plan

Waits for the `from:` merge on `dev` (the code of section 9) and for parts 1, 3 and 4 of HOME-AUDIT-ENTRY-MOVE (D-1530). T0 and the pure parts of T1 and T4 can start now. **One rule of delivery:** the sentences of D-0820, D-0821, D-1520, D-1521, the warning of D-1613 and the word TRIAL inside the figure come in the SAME delivery as the first trial that changes a plot: T1, T4 and T5 are merged to `dev` together; no earlier merge lets a trial change a plot.

Size: S = under 150 lines of code and tests, M = 150 to 500, L = over 500 (rough). Model tags follow the project table.

| Slice | What | Files | Tests that can fail | Size, tag | After |
|---|---|---|---|---|---|
| T0 Guards first | The guards of 4.1: a save and an export refuse a step whose reason is `TRIAL_REASON`; an import test (no module of export, session or log imports `audit_trial` or `audit_try`); export, session zip and log with a trial on (the trial is made in Audit, as today): folders `tables/` and `audit_tables/` hashed before and after; the export line test is added in T5 | `session_part.py`, `audit_session_save.py`, `export_handlers.py`, new `app/tests/test_trial_never_leaves.py` | Put a tried step in the list to save: refused. Hand a trial reader to the export: the test fails | S, `[sonnet/medium]` | now (rename the files with the `from:` merge) |
| T1 Sentences and warning | HOME-TRIAL-SENTENCES-1 (D-0820, D-0821, D-0845, D-1520, D-1521) with the earlier table named and linked; the warning of D-1613; the guards 2 and 3 of section 2 (zero matches, missing values); as a pure, table-driven function of `TrialWorld.rows` and the step effects | `audit_try.py`, `utils/step_effects.py` reader, new tests | Headless: a filter after a mean, after `head`, with no match, with a missing value; a place with nothing before it gives no sentence; remove a sentence and the test fails | M, `[sonnet/high]` | pure part now; wiring after `from:` |
| T2 Same data in both views | D-1582: `table_for` with one rule (trial, audited, original) for both views, the gates of `_in_audit()` on data, badges, Compare in Exploration when the setup has the audit, the seeds of Reshuffle in the figure; D-1623 no Compare without the audit; the byte-equal test of the export in both views (the audited files themselves, D-1622, come from the export slice of the migration: a dependency) | `audit_place_view.py`, `home_theater.py`, `view_badge.py`, `tables_list.py` | Headless: with two steps, the plot's table in Exploration equals the T3 file of the export, and the figure carries the seed; the export is byte-equal in both views. Browser: the original is one click away; no Compare in `web-demo` | L, `[opus/high]` | `from:` merged; the export slice of the migration |
| T3 The life of a trial | `trial_live()` (one reader, F1); `place_of_view(Viewed)` using `data_place` and `step_place_refusal`; the stamp (`view_identity`, `view_key`) without the mode; `end_cause` without the three causes; compute again; the Add guard Value (F3); the equal-signature skip and the busy CSS (F4). Still no Try in Exploration. **Then the measurements of 5.4**, with the two-step comparison (F2) | `audit_try.py`, `audit_trial.py`, `t3_audit_engine.py`, `trial_handlers.py`, `audit_place_view.py` (the new function only) | Headless, one test for each row of 3.2; Add after a changed condition or place is off; a second Try with an equal signature does no work; the watcher and the card agree after `_alive()` fails | L, `[opus/high]` | T2, ENTRY-MOVE 3 and 4 |
| T4 The mark | TRIAL inside the figure; on tabs and in the Tables list. Pure module `trial_mark.py` first, wired later | `trial_mark.py` (new, in the engine list), `theme.css`, `home_theater.py` | Headless: the figure with a trial has the text, the export's figure has not; the picture is the same outside the marked area. Browser: marking a tab does not change the open tab | M, `[sonnet/high]` | pure part now; wiring after T2 |
| T5 Try in Exploration | One button (Try; Apply goes), "Filter this view" on a source file and the metadata only, the card, the band with the words of section 1.2, the line above the Export button, setups without audit. The column drop stays in T7 | `filter_and_audit_handlers.py`, `trial_handlers.py`, `home_theater.py`, `export_handlers.py` | Headless: 3.2 again from Exploration. Browser: 1.2 to 1.4, 1.6, 1.8 to 1.11; GALLERY and back; the start test of every setup; the export line is only there while a trial is on | L, `[opus/high]` | T1, T3, T4 |
| T6 Carry into Audit | The place of the trial (D-1619), the band that says why, the place adjustable before Add, form, kind, "Path of the data" with that place chosen, and back | `home_theater.py`, `trial_handlers.py`, `lineage_view.js` | Browser: try at T1, open another plot, go to Audit: place T1, the numbers unchanged, the band says why, the condition in the form, the trial alive, Add writes exactly that; change the place: Add off until Try | M, `[opus/high]` | T5 |
| T7 Column drop | The drop with its own Try beside the table, in both views, with the refusal of `key_drop.DropGate` | `trial_handlers.py`, `filter_and_audit_handlers.py` | Headless: a drop a later join needs is refused; the drop reaches the plots below | M, `[sonnet/high]` | T5 |
| T8 Words and documents | Section 6 after Eve's yes; the ADR; UML; limits; help texts, with the reload sentence | `.claude/`, `docs/` | The documentation tests; the flag matrix test | M, `[sonnet/medium]` | T6 |

- **In parallel:** T0 with anything. T1 (pure part) beside T4 (pure part) beside T2: they touch other files. T3, T5, T6 and the wiring of T4 all touch `home_theater.py` and `trial_handlers.py` and go one after the other.
- **One merge to `dev`** for T1, T4 and T5 (see the rule of delivery above); T0, T2, T3 may merge earlier because no trial changes a plot there.
- **Tests that must change**, because they pin the old rule: `test_shiny_smoke.py` (the class for preview filters), `test_exploration_apply_browser.py`, `test_filters_cleared_on_view_change.py`, `test_filters_kept_on_same_table.py`,
  `test_trial_panel_dependencies.py` (leaving Audit ends the trial; a changed condition ends it), `test_export_audited_tables.py:97`, `test_reshuffle_audit_only.py`, `test_home_view_choices.py`, `test_view_badge.py`. Each is rewritten to the new rule, not deleted. The file `test_filters_change_the_table_not_the_plot.py` named at `home_theater.py:999` does not exist; the comment is corrected.
- **Break it once:** for T2 to T7, the builder switches the new behaviour off and shows the test that fails.

## 9. Check against the `from:` format (branch `task/from-s5-home`, f2bc04731)

Read in the code of that branch, not run. The page of this design was written against the old form; what changes:

| Old text | In the `from:` code | What the trial does |
|---|---|---|
| "the empty T3 before the plot", "T3 of a plot" | A plot has no tables of its own. Its figure is the node `P:<plot>`; its parent is the node its `from:` names (`RecipeGraph.plot_from`, `plot_table`; `recipe_graph.py`) | Try uses the node `from:` names, never `P:` |
| a place | `T1:<table>`, `T2:<named T2>`, `T3:<named T3>` only (`STEP_PLACE_PREFIXES`, `step_place_refusal`, `audit_place_view.py`); `P:` and `DS:` are shown, never places | `place_of_view` calls `step_place_refusal` first; a source file gets its own sentence (`source_try_refusal`) |
| "This plot only" | The place `audit_for_<plot>` ("steps for this plot", `utils.audit_place_id`: `audit_place_id`, `is_audit_place_id`, `plot_of_audit_place`), made by the audit at Add; only that plot's `from:` changes | Not offered in Exploration. A trial at a shared T3 reaches all its plots; the band names them (`plots_below`, `audit_places.py`). At Add in Audit she may choose the plot-only place (D-1514, D-1612) |
| the view | `Viewed` has `place`, `data_place`, `choice`, `shown_plot` in both modes; `viewed()` resolves Exploration with `place_path.resolve` | `place_of_view` = `Viewed.data_place` |
| the original in Exploration | `table_for` returns `readers.place(data)` in Exploration, and `readers.trial_place` only in Audit | T2 gives both views the order trial, audited, original (`Readers.trial_place`, `audited_place`, `place`) |
| the stamp of a row | `view_identity(shown, recipe_id, columns)` | the stamp without the mode; keep the table and the place |
| the trial engine | `PlaceTrial.try_step`, `trial_place(node)`, `trial_plot(plot_id)` (reads `P:<plot>` in `changed`), `apply_trial`, `_compare`, `signature`, `discard`, `clean_trials` | all reused; `changed` holds the `P:` ids the band names |
| the translation of a trial | `utils.t3_translator.translate_t3_node`; `audit_copy_for`, `place_nodes`, `nodes_signature` (`audit_places.py`) | unchanged |

**Functions the trial will use (they exist):** `viewed`, `table_for`, `step_place_refusal`, `view_identity` (`audit_place_view.py`); `trial_places`, `tried_nodes`, `tried_drop_nodes`, `world_of`, `end_cause`, `panel_model`, `compare_left_label`, `band_trial_line`, `trial_has_state` (`audit_try.py`); `PlaceTrial` (`audit_trial.py`); `plots_below`, `nodes_reaching_plot`, `nodes_reaching_node` (`audit_places.py`); `RecipeGraph.plot_from`, `places`, `below`, `lineage_back`, `chosen_places_problem` (`recipe_graph.py`); `key_drop.DropGate`; `utils.audit_place_id`.

**What must be added:** `place_of_view`; `trial_live()`; the `add_blocked` Value; `trial_mark.py`; the sentences module (T1); in `table_for` the mode-free order; in `end_cause` the removal of three causes; a message to the page that chooses a place in "Path of the data" (only `lineage_forget` exists). **Not added:** a reader for a plot's own table (a plot owns none, D-1466).

**Check to run at T3 against the merged code:** the open plot may be `P:<plot>` of a plot built from a `T2`; Try then acts at that T2 and reaches the other plots below it. A test with one table read by three plots and one read directly from a T1 covers it.

## 10. Not decided here, not asked now

- Remembering a trial over a page reload: not possible without saving it, and D-1581 says it is never saved.
- A trial of conditions and dropped columns together (one at a time, D-0672).
- The words on the screen: Eve reads them when she tests (D-1498).
- "This plot only" for a shared T3 stays an act of Audit (D-1514).

## 11. Questions for Eve

None. Every choice of the old section 9 is decided (D-1618 to D-1623, D-1613), and the parts of the design that are only a proposal (the words of the guards, the two-step comparison, the order of the slices) are inside Eve's decisions and are read by her when she tests (D-1498). If a measurement of 5.4 shows that a Try is too slow for the web demo, that goes back to her as a new question with its options.
