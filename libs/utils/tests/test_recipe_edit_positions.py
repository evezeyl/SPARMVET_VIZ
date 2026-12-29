"""What a refused edit of BLUEPRINT says counts the items of a list from 1, in the form of every other place (`steps[1]`), D-0342."""
import pytest

from utils.recipe_edit import EditRefused, insert_item, move_item, remove_item, set_value

TEXT = "a:\n  steps:\n    - {x: 1}\n    - {x: 2}\n"


@pytest.mark.parametrize("edit, said", [
    (lambda: set_value(TEXT, ("a", "steps", 0, "x", "y"), 3), "a.steps[1].x holds a single value"),
    (lambda: set_value(TEXT, ("a", "steps", 5, "x"), 3), "there is no item 6 at a.steps (2 items)"),
    (lambda: insert_item(TEXT, ("a", "steps"), 3, {}), "there is no position 4 in a.steps (2 items)"),
    (lambda: remove_item(TEXT, ("a", "steps"), 2), "there is no item 3 in a.steps (2 items)"),
    (lambda: move_item(TEXT, ("a", "steps"), 0, 2), "there is no position 3 in a.steps (2 items)"),
    (lambda: set_value(TEXT, ("a", "steps", 1, "x", "y"), 3), "a.steps[2].x holds a single value"),
])
def test_a_refused_edit_counts_from_1(edit, said):
    with pytest.raises(EditRefused) as refused:
        edit()
    assert said in str(refused.value), str(refused.value)
