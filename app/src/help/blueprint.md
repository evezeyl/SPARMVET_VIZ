## BLUEPRINT: quick reference

**BLUEPRINT** is where you build and edit a data analysis recipe. You work on a draft. **Export for HOME** writes a new folder; your recipe folder does not change until you move that folder there yourself.

### Start
On the start page, choose **New recipe from data files** (you upload data files, give each table an id, and say how the tables join), or **Import** a recipe file. **Sessions** lists your drafts: open one or delete one.

### Top bar
The bar shows the session name and the buttons: **Undo**, **Redo**, **Add a table from a data file**, **New recipe**, **Import recipe**, **Sessions**, **Export for HOME** and **Export session**. The check line says whether the recipe passes the checks. **See why** shows what HOME would say about this recipe.

### Left: recipe parts
A tree of the recipe: tables, their fields, tiers and steps, joins, groups and plots. Click a node to work on it. A node with a problem shows a red **!**. A node with only information shows an **i**. **Fold** hides the panel.

### Centre: map of the data
At the top of the centre panel. It draws how the tables flow into joins and plots. Clicking a node on the map or in the tree chooses the same part. Under the map, a menu for the chosen part: **Branch from here**, **Add a step here**, **Show in the recipe text**.

### Centre: work tabs
- **Table**: the data at the chosen place. Use **Show the table after step** to see the table after a given step.
- **Plot**: the picture of the chosen plot.
- **Recipe text**: the recipe file as text. The button **?Recipe** at the top opens this tab. You can edit the text only when the app setup allows it. **Apply this text** checks it first.
- **Claude**: the last tab, only where your deployment offers the helper. Claude proposes changes as a list. You see the difference and the check before and after. **Apply** makes one change that **Undo** takes back. Rows of your files are sent only after you say Yes; the contact of your recipe is not sent; other values and free text (descriptions, comments) of your recipe or repeated in the conversation are sent as written and may hold names. A full path that the app recognises in that text is shown before it is sent; it does not recognise every form.

### Right: this part
The form of the chosen part. For a tier: its steps (**Edit**, **Up**, **Down**, **Delete**) and **+ Add a step here**. For a table: its fields, with **Propose the fields from the data file**. For a plot or join: its settings.

If a part is shared with another place, you are asked first: **Add to both**, or give this place its own copy.

### Add a table from a data file
Adds one table to the open recipe. Choose the file, give the table id, choose the column that holds the id of each row (or say there is none), and check the proposed types. The file is checked as for a new recipe. Then **Add the table**.

### Problems and the Alerts panel
The problems the check finds are listed in BLUEPRINT's own Alerts panel (left panel), and only the present ones. A line that names a place is a button: click it to open that place. Alerts are not shared with the other user spaces. When you fix a problem, its line goes.

### Export
**Export for HOME** writes the recipe into the folder you name. **Export session** writes a zip file of the session, with the data copies if you tick the box.
