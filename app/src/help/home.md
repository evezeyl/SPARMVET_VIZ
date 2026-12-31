## Home — Quick Reference

**Home** is the main analysis theater. Data analysis recipe-defined `analysis_groups` become tabs; each group's plots appear as sub-tabs.

### The mode and the header strip
The **mode** control "Exploration | Audit" sits at the right of the recipe title, in a row of its own; it exists only when the audit is switched on in your setup. Below it the strip has up to two rows ("Table to view", and the list of source tables while Source is chosen).

| Choice | What it does |
|---|---|
| **Mode: Exploration** | Look at the data. One plot per plot tab, drawn from the plot's table. Filters change the table you view and never the plot. Nothing here is saved or exported. |
| **Mode: Audit** | Create audit steps (filters and column drops with a reason). There are no plot tabs: you see the one table or plot that you show from **Path of the data**. A plot is the **audited plot**: the original with your audit steps. A figure whose table has no row says so under it, and in Audit mode after which step no row is left. The switch **Compare with the original** (above the plot) shows both side by side. |

| Table to view (Exploration only) | What the data preview table shows |
|---|---|
| **Source** | One source table as read from its file, before any step of the recipe. A second list names the source tables that feed the open plot (one table: the list still shows it) |
| **T1** | The table the open plot reads, after the tier-1 steps of the recipe |
| **T2** | The same table after the tier-2 steps (T2 = T1 if the recipe has none) |
| **T3** | The table the plot is drawn from: its named T3, or the place it reads when it has none |

The badge next to the table says which table it is and when two tables are the same. In Audit mode "Table to view" is not drawn: you see the table that you show from **Path of the data**, audited where an audit step changes it. A step can be written at any table of "Path of the data". The "As received" files stay as read.

### Filters (left sidebar)
**A filter is built on the table you are viewing, and it is cleared when that table changes.**

- In **Exploration**, a filter changes the **table only**. Use it to check "what is this data?". It does not change any plot, and it is never saved or exported. A badge says "N preview filter(s) on, not saved".
- When you change what you view (the table to view, the source table, the plot tab, the mode or the recipe), the staged and applied filters are removed and a notice says so. Nothing is carried over silently.
- In **Audit** mode the same form builds the condition of an audit step. There is no Apply.
- Under each filter the box **Keep the rows with no value in this column** says what happens to rows that are empty in that column, with the number of such rows. It starts ticked for "not equal" and "none of" and unticked for the others. Check it before you add the step.

### Adding an audit step (Audit mode)
The audit is for small changes that make plots ready for publication, not for exploring data. Advice: add and check one step at a time.

A step is added in this order.

1. **Show** a table or a plot from **Path of the data**.
2. Build the step. For a condition on rows, fill in a row in the **Filters** panel and press "+ Add". To drop columns, show a table and deselect the columns in the column chooser.
3. Press **Try**. For a condition, Try is in the **Filters** panel, to the right of "+ Add". For a column drop, it is **Try the column drop** beside the table. Try shows, for each place, what the step would change. Nothing is applied, saved or exported.
4. In the right panel, write the **reason** (required, one reason for the whole decision). You may type your initials; the app does not check them.
5. Press **Confirm and add** at one place. This writes the step at that place only, and records "User verified" with the time. Do the same at each other place where you want the step, after you have looked at it.

A place where you do not press the button has no step. The panel counts the places written and pending, and the export says which are which.

Operators: **= equals**, **≠ not equal**, **> greater than**, **≥ greater or equal**, **< less than**, **≤ less or equal**, **↔ between** (numbers); **∈ any of**, **∉ none of** (categories). Choosing one value shows as "column = value"; several values show as "any of".

A column of **whole numbers** (an integer type) takes whole numbers only, for every operator: a decimal such as 12.5 is refused with a line under the box and nothing is added. A column of decimal numbers takes decimals.

The right panel (Pipeline Audit) lists the audit steps you added for what you show, each with where it was written, when it was verified, its reason and a bin that removes it at that place only (the other places of the same step keep it until you remove it there). Exploration never writes audit steps. The right panel opens when you choose **Audit** mode and closes when you leave it; opened by hand in Exploration it is empty.

The side panels follow the window width. To change a panel's width, drag the grip on its edge (double-click it to go back to the default width). The width is kept in this browser, on this machine, as a share of the window; the centre always keeps at least half of the window.

### Removing ids (Audit mode)
When you remove ids (for example samples), do it as early as possible: in the first table that holds them. Everything built from that table then follows. An id can be in several tables: repeat it for each. Check in "Path of the data" which figures a place reaches. Keeping them in one figure can be right, for example for quality control.

### The seed line and Reshuffle
A plot with a random layer (for example jitter) shows a line with its plot: the seed and where it comes from, for example "seed 0, written in the recipe". The same data and recipe then give the same picture everywhere. In **Audit** mode, a plot whose seed is written nowhere also has **Reshuffle**: it draws another arrangement and pins it as an audit step; **Remove the pinned seed** goes back. A seed written in the recipe is kept, so those plots have no Reshuffle.

### The recipe and its guide (?Recipe, ?Recipe guide)
Two buttons stand above Info while a recipe is chosen. When you fold the left panel they stand at the top of the middle of the page.

- **?Recipe** shows the recipe itself to read: its tables, steps and plots, with the files it includes written in their places. It is the copy your session runs, and you cannot change it here. In Audit mode it does not hold the steps you add.
- **?Recipe guide** shows the guide the author of the recipe wrote: what the recipe does, and where a filter belongs. Under it stand the places and steps as the recipe itself writes them. The guide does not describe your audit steps. The line under the buttons says when a recipe has no guide or when there is a note about it, for example that it was written for another version of the recipe.

Both open in the right panel (in a setup without one, in a window over the page). **Open larger** shows the page in a wide window that you can move.

### Info and Alerts (left sidebar)
**Info** shows what the recipe says about itself. **Alerts** lists the notices of this session (for example that a recipe was loaded or that filters were removed).

### Data Preview
Shows up to the first 100 rows of the table you chose to view for the active plot. Toggle **All rows** to remove the cap. In Exploration the column selector above the table hides columns from the preview only. In Audit mode, deselecting a column of a table is the start of a drop step.

### Reproducibility bundle
Set a bundle label, pick a **Quality** preset (Web or Publication ≥600 DPI), a **Plot format** (PNG / SVG / PDF), a **Report format** (HTML / PDF / DOCX), and the plot size in inches, then click **Export Bundle**. Every export holds all plots of the loaded recipe. The bundle contains the plots, the underlying data, the data analysis recipe YAML, and a report with your audit trail. The bundle also holds your raw data files and your whole session. Check that they may be shared before you send it. Only filters sent to audit are exported — exploration-only filters never are.

**Import bundle** (above the export fields) reads a reproducibility bundle made earlier and checks it (a session zip is refused there: use Import session in the Session panel); it stores a new session and never changes the app that is open. Nothing is opened by itself: find the session in the Session panel and press Restore.

### Sessions
**Export session (.zip)** downloads the whole folder of the active session: the session's copy of the recipe, **the copies of your data files**, your saved audit steps and the logs. Check that you may share the data before you send the file. Exploration filters are never saved. Each saved session is listed with **Restore** (reload it) and **Delete Session**; Delete asks for a confirmation first ("Delete this session? It cannot be undone.") and Cancel changes nothing.
