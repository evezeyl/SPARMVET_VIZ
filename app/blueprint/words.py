"""The words of BLUEPRINT's "New recipe from data files" screen (design BLUEPRINT.md section 14.2). All of them are PROVISIONAL: Eve reads and corrects them.

One place for the sentences that are new in the step by step way of making a recipe, so that a change of wording is one edit. The sentences of a refused file are not here: they are
HOME's own (`app/shared/file_check.py`).

# @deps
# provides: constant:KIND_NOT_CHOSEN, constant:METADATA_JOIN_LINE, function:kind_not_chosen, constant:FILES_TAKEN, constant:NEXT_JOIN_LINE, constant:KIND_CHOICES, function:files_taken, function:created_line, function:preview_title, function:preview_line
# consumed_by: app/blueprint/screen.py, app/tests/test_blueprint_new_recipe_steps.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 14.2)
# @end_deps
"""
from __future__ import annotations

from typing import Sequence

KIND_CHOICES = {"data": "A data table", "metadata": "The metadata (one row per sample)", "additional": "Additional data (a look-up table)"}      # the keys are the kinds of `scaffold`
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
