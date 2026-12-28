"""BLUEPRINT says at a join how many lines became how many (D-1811, item 410), and at the other steps the rows before and after.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_join_lines.py -q
"""
import pytest

from app.blueprint.preview_service import Place, PreviewService, StepRows
from app.blueprint.screen_model import step_count_lines
from app.tests.blueprint_recipe_fixture import CLEAN, M_DATA
from app.tests.test_blueprint_preview_service import _fresh_cache, quiet, session_of  # noqa: F401 - the fixture empties the recipe cache


def counted(tmp_path, place, **data):
    return quiet(PreviewService(session_of(tmp_path, CLEAN, **data)).step_rows, place)


def test_a_join_that_multiplies_lines_says_both_numbers(tmp_path):
    rows = counted(tmp_path, Place("C", 1), m_data=M_DATA + "S2\tNO\nS2\tNO\n")     # the metadata holds S2 three times; T has 6 lines in its file and one added for s9
    assert rows.failed is None
    assert step_count_lines(rows) == ["Step 1 (polars_join): 7 lines became 9 at this join.", "Step 2 (polars_sort): 9 rows before, 9 after (0 removed)."]


def test_a_join_that_keeps_the_number_of_lines_says_it_too(tmp_path):
    rows = counted(tmp_path, Place("C", 1))
    assert step_count_lines(rows)[0] == "Step 1 (polars_join): 7 lines became 7 at this join."


def test_the_steps_of_a_table_are_said_in_numbers(tmp_path):
    """The screen wrote the whole count record where the number goes."""
    rows = counted(tmp_path, Place("c_clean", 2))
    start, filtered, ordered = (count for _number, _action, count in rows.rows)
    assert step_count_lines(rows) == [f"Step 1 (modif_filter): {start} rows before, {filtered} after ({start - filtered} removed).",
                                      f"Step 2 (polars_sort): {filtered} rows before, {ordered} after (0 removed)."]


@pytest.mark.parametrize("start, rows, said", [
    (None, ((1, "polars_join", 8),), ["Step 1 (polars_join): 8 rows after."]),          # the rows before are not known: no join line
    (1, ((1, "polars_join", 3),), ["Step 1 (polars_join): 1 line became 3 at this join."]),
    (None, ((1, "polars_join", 8), (2, "polars_join_asof", 5)), ["Step 1 (polars_join): 8 rows after.", "Step 2 (polars_join_asof): 8 lines became 5 at this join."]),
    (None, ((0, None, 2), (1, "polars_explode", 7)), ["Step 1 (polars_explode): 7 rows after."]),
    (None, ((0, None, 2),), []),
    (None, (), []),
])
def test_the_sentences(start, rows, said):
    assert step_count_lines(StepRows(Place("C", 1), rows, start=start)) == said
