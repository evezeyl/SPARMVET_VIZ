"""Where the value at a path of a recipe is written (`utils.recipe_edit.value_lines`, D-1154): the file, the lines, and whether it is written.

# @deps
# consumes: libs/utils/src/utils/recipe_edit.py
# @end_deps
"""
from pathlib import Path

import pytest

from utils.recipe_edit import EditRefused, value_lines

MAIN = """id: r
info:
  ui_label: A name
data_schemas:
  T:
    tier1:
      steps:
        - action: polars_sort      # first
          by: [a,
               b]
        - action: polars_select
          exprs:
            - a
            - b
    input_fields: !include r/fields.yaml
  U:
    tier1: !include r/u_tier1.yaml
    source: {}
    note:
    text: |
      one
      two
"""
FIELDS = """# the fields
a:
  type: String
b:
  type: Int64
"""
TIER = """steps:
  - action: polars_head
    n: 5
"""


@pytest.fixture
def recipe(tmp_path: Path) -> Path:
    (tmp_path / "r").mkdir()
    (tmp_path / "r" / "fields.yaml").write_text(FIELDS)
    (tmp_path / "r" / "u_tier1.yaml").write_text(TIER)
    (tmp_path / "r.yaml").write_text(MAIN)
    return tmp_path / "r.yaml"


def marked(recipe: Path, path: tuple):
    found = value_lines(recipe, path)
    lines = found.file.read_text().split("\n")
    return found.file.name, "\n".join(lines[found.first - 1:found.last]), found.found


STEPS = ("data_schemas", "T", "tier1", "steps")

WRITTEN = [
    (("info", "ui_label"), "r.yaml", "  ui_label: A name"),
    (STEPS + (0,), "r.yaml", "        - action: polars_sort      # first\n          by: [a,\n               b]"),
    (STEPS + (0, "by"), "r.yaml", "          by: [a,\n               b]"),
    (STEPS + (0, "by", 1), "r.yaml", "               b]"),
    (STEPS + (1, "exprs"), "r.yaml", "          exprs:\n            - a\n            - b"),
    (STEPS + (1, "exprs", 1), "r.yaml", "            - b"),
    (("data_schemas", "U", "text"), "r.yaml", "    text: |\n      one\n      two"),
    (("data_schemas", "U", "note"), "r.yaml", "    note:"),
    (("data_schemas", "T", "input_fields", "b", "type"), "fields.yaml", "  type: Int64"),
    (("data_schemas", "T", "input_fields", "b"), "fields.yaml", "b:\n  type: Int64"),
    (("data_schemas", "T", "input_fields"), "fields.yaml", "a:\n  type: String\nb:\n  type: Int64"),
    (("data_schemas", "U", "tier1", "steps", 0, "n"), "u_tier1.yaml", "    n: 5"),
]


@pytest.mark.parametrize("path, name, text", WRITTEN, ids=[".".join(map(str, p)) for p, _, _ in WRITTEN])
def test_the_lines_are_those_of_the_value_in_the_file_that_holds_it(recipe, path, name, text):
    assert marked(recipe, path) == (name, text, len(path))


@pytest.mark.parametrize("path, found, name, first", [
    (STEPS + (0, "maintain_order"), 5, "r.yaml", "        - action: polars_sort      # first"),
    (STEPS + (2,), 4, "r.yaml", "      steps:"),
    (STEPS + (2, "n"), 4, "r.yaml", "      steps:"),
    (("data_schemas", "T", "input_fields", "c", "type"), 3, "fields.yaml", "a:"),
    (("data_schemas", "U", "tier1", "steps", 0, "seed"), 5, "u_tier1.yaml", "  - action: polars_head"),
    (("nothing",), 0, "r.yaml", "id: r"),
])
def test_a_value_that_is_not_written_gives_the_lines_of_the_part_it_belongs_to(recipe, path, found, name, first):
    got_name, text, got_found = marked(recipe, path)
    assert (got_name, got_found, text.split("\n")[0]) == (name, found, first)
    assert got_found < len(path)


def test_crlf_and_a_byte_order_mark_keep_the_line_numbers(tmp_path):
    (tmp_path / "r.yaml").write_bytes(b"\xef\xbb\xbfid: r\r\ninfo:\r\n  ui_label: x\r\n")
    found = value_lines(tmp_path / "r.yaml", ("info", "ui_label"))
    assert (found.first, found.last) == (3, 3)


def test_an_anchor_and_its_alias_are_read(tmp_path):
    (tmp_path / "r.yaml").write_text("id: r\nx: &one\n  a: 1\ny: *one\n")
    assert value_lines(tmp_path / "r.yaml", ("y",)).first == 4


def test_a_file_that_does_not_read_is_refused(tmp_path):
    (tmp_path / "r.yaml").write_text("id: [\n")
    with pytest.raises(EditRefused):
        value_lines(tmp_path / "r.yaml", ("id",))


def test_a_key_that_a_merge_brings_in_is_marked_where_it_is_written(tmp_path):
    recipe = tmp_path / "m.yaml"
    recipe.write_text("a: &x\n  type: String\nb:\n  <<: *x\n  note: 1\n", encoding="utf-8")
    got = value_lines(recipe, ("b", "type"))
    assert (got.first, got.last, got.found) == (2, 2, 2)


@pytest.mark.parametrize("text, path, line", [
    ("a:\n  on: [id]\n  how: left\n", ("a", "on"), 2),
    ("a:\n  'on': [x]\n  on: [id]\n", ("a", "on"), 3),          # the loader renames the unquoted one "on", over the quoted one
    ("a:\n  on: [id]\n  'on': [x]\n", ("a", "on"), 2),
    ("a: &x\n  how: left\nb:\n  <<: *x\n  how: inner\n", ("b", "how"), 5),
    ("a: &x\n  how: left\nb:\n  how: inner\n  <<: *x\n", ("b", "how"), 4),
    ("a:\n  k: 1\n  k: 2\n", ("a", "k"), 3),
])
def test_a_key_is_marked_where_the_loader_takes_it_from(tmp_path, text, path, line):
    recipe = tmp_path / "r.yaml"
    recipe.write_text(text, encoding="utf-8")
    got = value_lines(recipe, path)
    assert (got.first, got.last, got.found) == (line, line, len(path))


@pytest.mark.parametrize("include", ["../out.yaml", "r/../../out.yaml"])
@pytest.mark.parametrize("path", [("a",), ("a", "k")])
def test_a_file_outside_the_recipe_folder_is_refused(tmp_path, include, path):
    (tmp_path / "folder").mkdir()
    (tmp_path / "out.yaml").write_text("k: 1\n", encoding="utf-8")
    (tmp_path / "folder" / "r.yaml").write_text(f"a: !include {include}\n", encoding="utf-8")
    with pytest.raises(EditRefused):
        value_lines(tmp_path / "folder" / "r.yaml", path)
