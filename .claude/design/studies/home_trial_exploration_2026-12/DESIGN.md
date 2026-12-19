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

