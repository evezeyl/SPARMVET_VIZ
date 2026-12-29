"""The words of BLUEPRINT's "New recipe from data files" screen (design BLUEPRINT.md section 14.2). All of them are PROVISIONAL: Eve reads and corrects them.

One place for the sentences that are new in the step by step way of making a recipe, so that a change of wording is one edit. The sentences of a refused file are not here: they are
HOME's own (`app/shared/file_check.py`).

# @deps
# provides: constant:NAMES_NOT_COMPARED, constant:KIND_NOT_CHOSEN, constant:METADATA_JOIN_LINE, function:kind_not_chosen, constant:FILES_TAKEN, constant:NEXT_JOIN_LINE, constant:KIND_CHOICES, constant:NO_ID_CHOICE, constant:METADATA_NEEDS_ID, function:files_taken, constants HELP_* and MARK_* (the help "?" and the marked lines, D-1154), function:created_line, function:preview_title, function:preview_line
# consumed_by: app/blueprint/screen.py, app/blueprint/help_view.py, app/blueprint/field_mark.py, app/tests/test_blueprint_new_recipe_steps.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 14.2)
# @end_deps
"""
from __future__ import annotations

from typing import Sequence

KIND_CHOICES = {"data": "A data table", "metadata": "The metadata (one row per entity)", "additional": "Additional data (a look-up table)"}      # the keys are the kinds of `scaffold`
NO_ID_CHOICE = "__none__"      # the value of "This table has no id column" in the list of id columns
METADATA_NEEDS_ID = "The metadata needs a column that holds the id of each row, so that an uploaded metadata file can be checked."      # PROVISIONAL words
NEW_RECIPE_ASKS = "For each file, say its table id, the column that holds the id of each row, and the kind of table. \"Preview\" shows the first rows and the proposed type of each column. The joins come later."
PREVIEW_BUTTON = "Preview the data"
NO_JOIN_YET = "The recipe is made with these tables only. You add the joins afterwards, in the open recipe, with \"New join\"."

FILES_TAKEN = "Files taken: {names}."
NO_FILE_TAKEN = "No file was taken."

KIND_NOT_CHOSEN = "Choose..."

# the line after a recipe is made from its tables only: the joins are the next step (HOME's gate refuses a metadata table that no join lists)
NEXT_JOIN_LINE = "The recipe has its tables and no join yet. Next: add a join with \"New join\", then a join step in the Tier 1 of that join."
# shown while the open recipe has a metadata table that no join step brings in (HOME's gate refuses it: S11, J17)
METADATA_JOIN_LINE = ("The metadata table is not joined yet, and HOME cannot open the recipe until it is. "
                      "1) In \"Recipe parts\" (left), choose \"Tier 1\" under the data table. "
                      "2) In \"This part\" (right), press \"New join\", choose metadata_schema and press \"Add the branch\". "
                      "3) In \"Recipe parts\", choose \"Tier 1\" under the new join, press \"+ Add a step here\", choose the action polars_join and set: "
                      "right_ingredient metadata_schema, how left, the first \"Columns\" box the id column, maintain_order left_right. Then press \"Add\".")
NEXT_JOIN_LINE_ONE_TABLE = "The recipe has its table and no plot yet. Next: add a plot or a step."


def files_taken(taken: Sequence[str], refused: Sequence[str]) -> str:
    """The one line after an upload: the refusals of THIS upload first (each in its own words), then the files that were taken. A refusal of an earlier upload is not repeated."""
    parts = list(refused)
    parts.append(FILES_TAKEN.format(names=", ".join(taken)) if taken else NO_FILE_TAKEN)
    return " ".join(parts)


def kind_not_chosen(file_name: str) -> str:
    return f"Say what kind of table {file_name} is: a data table, the metadata or additional data. Nothing was written."


def created_line(table_count: int, has_metadata: bool) -> str:
    """The plain line after the recipe is created: the joins are the next step. Empty with a metadata table: `METADATA_JOIN_LINE` says it and stays on the screen until the join is there."""
    if has_metadata:
        return ""
    if table_count <= 1:
        return NEXT_JOIN_LINE_ONE_TABLE
    return NEXT_JOIN_LINE


def preview_title(table_id: str) -> str:
    return f"Preview of {table_id}"


def preview_line(shown: int, total: int) -> str:
    """The line above the preview table: how many rows are shown of how many, and that the types are only proposed."""
    rows = f"All {total} rows" if shown >= total else f"The first {shown} of {total} rows"
    return (f"{rows}, as the file is read (nothing is converted). The type under each column name is the one proposed; a column you choose as the id is written as text (String). "
            "You can change a type later in the Fields tab.")


# The rows a plot does not draw (D-1854). The lines themselves are those of `app.shared.plot_rows_line`, as in HOME. PROVISIONAL.


def close_rows(one: bool) -> str:
    """The button that closes the rows of a line; the button that opens them is `app.shared.plot_rows_line.show_rows_words`."""
    return "Close this row" if one else "Close these rows"


def rows_shown(shown: int, total: int) -> str:
    rows = f"All {total} rows" if shown >= total else f"The first {shown} of {total} rows"
    return f"{rows} of the line, from the table the plot reads."


# "Used in ..." and "these texts still say ..." (items 536, 537, 553). All PROVISIONAL.
USED_TITLE = "Where is it used?"
COUNT = "{uses} {u} in {places} {p}"
AT_LEAST = "{count} that the app could follow. There may be more"
MADE_IN = "Made in {where}."
PLACE_USED_IN = "Used in {n} {places}."
PLACE_READ_BY = "Read by:"
PLACE_FIGURES = "Figures built from it, directly or through other places:"
PLACE_NOT_READ = "No other place reads it and no figure is built from it."
COLUMN_CHOICE = "A column"
COLUMN_NOT_CHOSEN = "Choose..."
HOW_A_COLUMN_IS_USED = {"name": "", "formula": "in a formula", "pattern": "by a column pattern", "all": "the step takes every column", "key": "join key", "figure": "drawn", "label": "display name", "written": "written again"}
OLD_TITLE = "These texts still say what the recipe no longer has"
OLD_COMPARED = "Compared with the last {n} changes (of {total}); what only an older state of the recipe said is not listed."
OLD_EXPLAIN = "The recipe was changed. Read each text: change it, or say that it is right. Nothing is changed for you."
OLD_SAYS = "says {word}"
OLD_NOT_SEARCHED = "Not searched: a one-digit number in the guide, and a name or category that still stands somewhere else in the recipe."
GUIDE_LINE = "{where}, line {line} of the guide file"
GUIDE_GROUP = "{word}: {n} sentences of the guide"
RECIPE_DOES_NOT_READ = "the recipe does not read as it is now"
OLD_OPEN = "Open"
OLD_RIGHT = "This is right"
GUIDE_CHANGED = "The recipe changed since you last checked the guide."
GUIDE_CHECKED = "I checked it"
# the tab "Guide" (item 634; PROVISIONAL)
GUIDE_TAB = "Guide"
GUIDE_HOW = "Read only here. The guide is written outside the app. The app finds it by its name, {name}, in the folder of the recipe file."
GUIDE_COPY = "This is the copy this draft holds. After you change the guide file, press \"Read the guide again\". The file is {file}."
GUIDE_NO_ORIGIN = "This is the copy this draft holds, and it cannot be read again: {why}"
NO_ORIGIN_SESSION = "this draft came from a session file, which records no place on the computer that runs the app."
NO_ORIGIN_HERE = "this draft records no recipe file it was imported from on the computer that runs the app."
GUIDE_AGAIN = "Read the guide again"
GUIDE_READ = "The guide was read again from {file}."
GUIDE_SAME = "Nothing changed: {file} reads as the copy of this draft."
GUIDE_GONE = "There is no guide file {file} any more."
GUIDE_GONE_NONE = "There is no guide file {file}."
GUIDE_PROBLEM = "The guide was not read again. {problem}"
GUIDE_KEPT = "The draft keeps its copy."
# a draft without a guide (the one who writes the recipe is told what to write, not to ask an author)
GUIDE_WRITE = ("This recipe has no guide yet. To write one, make a text file named {name}. Its first line is \"{version} {label}\", then comes the sentence \"{first}\", "
               "then the quick guide, in this order (each heading after ##): {parts}. Only if necessary, add details: the heading \"{more}\" that says what they hold, "
               "then the heading \"{details}\" with the details under it.")
GUIDE_PUT = "Put it beside the recipe file, as {file}, then press \"Read the guide again\"."
GUIDE_PUT_IMPORT = "Put it in the folder of the recipe file you import, and import the recipe. The name follows the recipe file."
GUIDE_AS_HOME = "What a user of this recipe reads in HOME:"
GUIDE_ADVICE = "Advice for the writer of the guide (nothing is refused): {advice}"
GUIDE_AT = "Framed below: line {line} of the guide, which still says {word}."
GUIDE_AT_GONE = "That sentence is no longer in the list, so nothing is framed."
GUIDE_UNREAD = "The places and steps of the recipe cannot be listed, and its version not compared: the recipe does not read as it is now."
OLD_UNREADABLE = "The list of texts that may be old cannot be made: {why}"

# item 610: the figure could not be drawn, so the names a scale is given were not held against the values (PROVISIONAL)
NAMES_NOT_COMPARED = "The names given to labels or colours were not compared with the data: the figure was not drawn from its data."

# "Apply this text" when the file changed since the box was drawn (PROVISIONAL)
TEXT_CHANGED = "This file was changed meanwhile. Nothing was changed. What you typed is still in the box: copy what you need, then press \"Show the file as it is now\"."
TEXT_RELOAD = "Show the file as it is now (drops what you typed)"
TEXT_NOT_SHOWN = "Nothing was changed: the text you applied was in the box of {name}, which is not the file shown any more."
TEXT_STILL_KEPT = "What you typed is kept for {name}: choose it to see it."
TEXT_LATE = "What you typed in the box of {name} while another box was being drawn is kept for that file: choose it to see it."
TEXT_UNKNOWN_BOX = "What you typed was in a box the app does not know any more. It was not saved."

# what was typed in a form and not written (PROVISIONAL)
KEPT_BELOW = "What you had typed is kept below."
KEPT_TITLE = "Typed in a form and not written. Copy what you need."
KEPT_CLOSE = "Close"

# the help "?" of a step or a layer (D-1154). PROVISIONAL.
HELP_ON = "Help on {place}, {name}"
HELP_STEP = "step {number}"
HELP_STEP_CHANGED = "step {number} being changed"
HELP_STEP_NEW = "the new step"
HELP_LAYER = "layer {number}"
HELP_LAYER_NEW = "the new layer"
HELP_UNKNOWN = "The app does not know {name}, so it has no help for it."
HELP_NO_DESCRIPTION = "No description is written for it."
HELP_NOT_OFFERED = "Settings of the engine that are not offered here:"
HELP_ENGINE = "Help of {function}, as its authors wrote it"
HELP_NOTHING_WRAPPED = "It has no engine help of its own: it wraps no single function of the engine."
HELP_ENGINE_EMPTY = "It has no engine help of its own: {function}, which it wraps, has no help text."

# the lines of the field being filled, in the tab "Recipe text" (D-1154). PROVISIONAL.
MARK_ONE = "line {first} of {name}"
MARK_MANY = "lines {first} to {last} of {name}"
MARK_WRITTEN = "Marked: {what}, {lines}."
MARK_NOT_WRITTEN = "{what} is not written in the recipe yet. Marked: the part it belongs to, {lines}."
MARK_OTHER_FILE = "The box \"File\" shows another file: choose {name} there to see the lines."
MARK_TYPED = "The marked lines are those of the recipe as saved: what you typed in the box below is not applied."
TEXT_WAITING = "What you typed for {names} is not applied. Nothing of it is lost: choose the file in the box \"File\" to see it."
MARK_NOT_POSSIBLE = "The lines cannot be marked: {why}"
MARK_STEP = "step {number}"
MARK_NEW_STEP = "The new step"
MARK_NEW_ENTRY = "The new entry"
MARK_RECIPE = "The recipe"
