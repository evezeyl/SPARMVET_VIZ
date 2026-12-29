"""The marked lines of the value a person is working in (D-1154, `app/blueprint/field_mark.py`, `recipe_text_ui(marked=...)`), headless.

# @deps
# consumes: app/blueprint/field_mark.py, app/shared/recipe_text_view.py
# @end_deps
"""
import html
import re
from pathlib import Path

import pytest
from shiny import ui

from app.blueprint import field_mark, words
from app.shared.recipe_text_view import MARKED_CLASS, recipe_text_ui
from utils.recipe_edit import EditRefused

MAIN = """id: r
data_schemas:
  T:
    tier1:
      steps:
        - action: polars_head
          n: 5
    input_fields: !include r/fields.yaml
"""
STEP = ("data_schemas", "T", "tier1", "steps")


@pytest.fixture
def folder(tmp_path: Path) -> Path:
    (tmp_path / "r").mkdir()
    (tmp_path / "r" / "fields.yaml").write_text("a:\n  type: String\n")
    (tmp_path / "r.yaml").write_text(MAIN)
    return tmp_path


def sentence(folder: Path, path: tuple) -> str:
    return field_mark.sentence(field_mark.find(folder / "r.yaml", folder, path))


@pytest.mark.parametrize("path, expected", [
    (STEP + (0, "n"), "Marked: n, line 7 of r.yaml."),
    (STEP + (0,), "Marked: Step 1, lines 6 to 7 of r.yaml."),
    (("data_schemas", "T", "input_fields", "a", "type"), "Marked: type, line 2 of r/fields.yaml."),
    (STEP + (0, "seed"), "seed is not written in the recipe yet. Marked: the part it belongs to, lines 6 to 7 of r.yaml."),
    (STEP + (1, "n"), "The new step is not written in the recipe yet. Marked: the part it belongs to, lines 5 to 7 of r.yaml."),
    (STEP + (1,), "The new step is not written in the recipe yet. Marked: the part it belongs to, lines 5 to 7 of r.yaml."),
    (("data_schemas", "T", "input_fields", field_mark.NEW_ENTRY), "The new entry is not written in the recipe yet. Marked: the part it belongs to, lines 1 to 2 of r/fields.yaml."),
])
def test_the_words_name_the_lines_and_the_file_and_say_when_it_is_not_written(folder, path, expected):
    assert sentence(folder, path) == expected


def test_an_include_outside_the_folder_is_refused_so_the_screen_says_it_cannot_mark(tmp_path):
    (tmp_path / "folder").mkdir()
    (tmp_path / "out.yaml").write_text("k: 1\n")
    (tmp_path / "folder" / "r.yaml").write_text("a: !include ../out.yaml\n")
    with pytest.raises(EditRefused, match="outside the recipe's folder"):
        field_mark.find(tmp_path / "folder" / "r.yaml", tmp_path / "folder", ("a", "k"))


def test_a_box_carries_its_part_and_the_browser_sends_it_back(folder):
    tag = field_mark.tagged(ui.input_text("x", "X"), "tier:schema:T:tier1", STEP + (0, "n"))
    assert field_mark.read(tag.attrs["data-field"]) == ("tier:schema:T:tier1", STEP + (0, "n"))
    for bad in (None, "", "{}", "[1]", '{"at": 1, "path": []}', '{"at": "a", "path": [{}]}', '{"at": "a", "path": "x"}'):
        assert field_mark.read(bad) is None


def test_the_mark_of_a_step_ends_when_another_step_stands_at_its_number():
    raw = {"steps": [{"action": "a"}, {"action": "b"}]}
    held = field_mark.list_item_mark(raw, ("steps", 0, "n"))
    assert field_mark.list_item_mark(raw, ("steps", 0, "n")) == held
    assert field_mark.list_item_mark({"steps": [{"action": "b"}, {"action": "a"}]}, ("steps", 0, "n")) != held
    assert field_mark.list_item_mark({"steps": []}, ("steps", 0, "n")) != held
    assert field_mark.list_item_mark(raw, ("info", "ui_label")) is None      # a named key stays the same one


TEXT = "a: 1\n# one\n# two\n" + "# three\n" * 12 + "b:\n  - x   # <here>\nc: 3\n"


def marked_lines(first: int, last: int) -> list:
    """The text of the marked box, as the page reads it."""
    markup = str(recipe_text_ui(TEXT, marked=(first, last)))
    inner = markup.split(f'<span class="{MARKED_CLASS}">', 1)[1]
    depth, out = 1, ""
    for part in re.split(r"(<span[^>]*>|</span>)", inner):
        depth += part.startswith("<span") - (part == "</span>")
        if depth == 0:
            break
        out += part
    return html.unescape(re.sub(r"<[^>]+>", "", out)).rstrip("\n").split("\n")


@pytest.mark.parametrize("first, last", [(1, 1), (2, 2), (3, 6), (16, 17), (18, 18), (1, 18), (14, 16)])
def test_the_marked_box_holds_exactly_the_lines(first, last):
    assert marked_lines(first, last) == TEXT.split("\n")[first - 1:last]


def test_the_whole_text_is_still_there_escaped_and_a_marked_comment_is_not_folded():
    def plain(markup: str) -> str:
        return html.unescape(re.sub(r"<[^>]+>", "", re.sub(r"<summary>.*?</summary>", "", markup, flags=re.S)))
    for marked in (None, (3, 4), (17, 17)):
        markup = str(recipe_text_ui(TEXT, marked=marked))
        assert plain(markup).strip() == TEXT.strip() and "<here>" not in markup
    assert "<details" in str(recipe_text_ui(TEXT, marked=(17, 17)))          # the long comment outside the mark stays folded
    assert "<details" not in str(recipe_text_ui(TEXT, marked=(3, 4)))
