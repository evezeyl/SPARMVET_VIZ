"""What the box of the tab "Recipe text" and the forms of BLUEPRINT were drawn for (`app/blueprint/drawn_for.py`). No browser.

# @deps
# consumes: app/blueprint/drawn_for.py
# @end_deps
"""
from app.blueprint.drawn_for import KEPT_BOXES, TextBoxes, kind_of, script, stamp
from app.blueprint.open_forms import content_mark


def test_each_drawing_of_the_box_keeps_its_own_file_and_text():
    boxes = TextBoxes()
    first = boxes.new_drawing("draft", "a.yaml", "A")
    second = boxes.new_drawing("draft", "b.yaml", "B")
    assert first != second and boxes.shown == second
    assert boxes.get(first) == ("draft", "a.yaml", "A")          # what arrives late from the first box is still A's
    assert boxes.get(second) == ("draft", "b.yaml", "B")


def test_the_same_file_drawn_again_is_another_box():
    boxes = TextBoxes()
    first = boxes.new_drawing("draft", "a.yaml", "before")
    second = boxes.new_drawing("draft", "a.yaml", "after")
    assert first != second
    assert boxes.get(first)[2] == "before"


def test_no_box_shown_and_an_unknown_number():
    boxes = TextBoxes()
    assert boxes.shown is None and boxes.get(1) is None and boxes.get(None) is None
    number = boxes.new_drawing("draft", "a.yaml", "A")
    boxes.none_shown()
    assert boxes.shown is None and boxes.get(number) is not None


def test_only_the_oldest_drawings_are_forgotten():
    boxes = TextBoxes()
    numbers = [boxes.new_drawing("draft", f"{n}.yaml", "") for n in range(KEPT_BOXES + 1)]
    assert boxes.get(numbers[0]) is None
    assert boxes.get(numbers[1]) is not None and boxes.get(numbers[-1]) is not None


def test_a_stamp_differs_with_what_the_form_stands_for():
    assert stamp("panel", "draft", "fields:A", 3) == stamp("panel", "draft", "fields:A", 3)
    assert stamp("panel", "draft", "fields:A", 3) != stamp("panel", "draft", "fields:B", 3)
    assert stamp("panel", "draft", "fields:A", 3) != stamp("panel", "draft", "fields:A", 4)
    assert stamp("panel", "draft") != stamp("place", "draft")
    assert kind_of(stamp("place", "draft")) == "place"
    assert kind_of("") == ""


def test_the_script_sends_to_the_inputs_of_the_screen():
    names = ("bp-text_typed", "bp-drawn_from", "bp-typed_from", "bp-file_from", "bp-typed_boxes", "bp-lost_boxes")
    text = str(script(*names))
    for name in names + ("data-box", "data-drawn"):
        assert name in text


def test_the_content_mark_takes_any_keys_and_tells_contents_apart():
    assert content_mark({True: "a", "x": 1}) == content_mark({True: "a", "x": 1})      # an unquoted `on` is a key that cannot be sorted with the others
    assert content_mark({True: "a"}) != content_mark({True: "b"})
    assert content_mark([True, {"a": 1}]) != content_mark([False])
