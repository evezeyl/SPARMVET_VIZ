"""A recipe and its included files as one text that keeps the comments (item 667): the text reads as the same recipe for every file written here, or it is refused.

# @deps
# consumes: libs/utils/src/utils/recipe_flat_text.py (one_text, comment_spans, Unplaced), libs/utils/src/utils/recipe_loader.py (load_recipe)
# doc: .claude/design/session_workspace.md (W2)
# @end_deps
"""
import pytest
import yaml

from utils.recipe_edit import same_recipe
from utils.recipe_flat_text import Unplaced, as_yaml_lines, comment_spans, one_text
from utils.recipe_loader import load_recipe


def _files(folder, **files):
    for name, text in files.items():
        path = folder / f"{name}.yaml"
        path.write_bytes(text.encode("utf-8"))
    return folder / "r.yaml"


def _same(path, tmp_path):
    """The text of `one_text` written as a file of its own reads as the recipe; returns it."""
    text = one_text(path)
    flat = tmp_path / "flat" / path.name
    flat.parent.mkdir(exist_ok=True)
    flat.write_text(text, encoding="utf-8")
    assert same_recipe(load_recipe(flat)[0], load_recipe(path)[0])
    return text


HOSTILE = {
    "comments_at_every_level": dict(r="# top\nid: r\nsteps: !include a.yaml  # why here\nend: 1\n",
                                    a="# first of a\n- one  # beside\n# between\n- two\n   # deeper\n"),
    "block_text_with_a_hash": dict(r="id: r\nwhy: |\n  # not a comment\n  text # nor this\nmore: !include a.yaml\n", a="k: >-\n  # also text\n  folded\n# a comment\n"),
    "tabs": dict(r="id: r #\ta tab in a comment\nx: !include a.yaml\n", a="k: |\n  one\ttwo\n  \tthree\nq: \"a\tb\"  # c\n"),
    "windows_line_ends": dict(r="# c\r\nid: r\r\nx: !include a.yaml\r\n", a="# d\r\nk: |\r\n  one\r\n  two\r\nz: 1\r\n"),
    "no_last_line_end": dict(r="id: r\nx: !include a.yaml\ny: 2", a="k: 1  # last"),
    "included_twice": dict(r="id: r\nx: !include a.yaml\ny: !include a.yaml\n", a="# said once, shown at both places\nk: 1\n"),
    "quoted_on": dict(r="id: r\nx: !include a.yaml\n", a="'on': [a]  # quoted\nk: {other: 1}\n"),
    "nested_and_list": dict(r="id: r\nl:\n  - !include a.yaml\n  - key: !include b.yaml\n    next: 1\n", a="# in a list\np: !include b.yaml\nq: 2\n", b="- 1  # one\n- 2\n"),
    "flow_and_scalar_children": dict(r="id: r\nx: !include a.yaml\ny: !include b.yaml\nz: !include c.yaml\n", a="# empty tier\n{steps: []}\n", b="# only a comment\n", c="word\n"),
    "document_markers_and_bom": dict(r="﻿id: r\nx: !include a.yaml\n", a="﻿# c\n---\nk: 1\n...\n"),
}


@pytest.mark.parametrize("name", sorted(HOSTILE))
def test_a_hostile_recipe_as_one_text_reads_as_the_same_recipe_and_keeps_every_comment(name, tmp_path):
    path = _files(tmp_path, **HOSTILE[name])
    text = _same(path, tmp_path)
    assert "!include" not in text and "\r" not in text
    for source in HOSTILE[name].values():
        normal = source.replace("\r\n", "\n").lstrip("﻿")
        for first, last in comment_spans(normal):
            assert normal[first:last] in text, (name, normal[first:last])


def test_an_include_that_cannot_be_written_in_its_place_is_refused_not_changed(tmp_path):
    path = _files(tmp_path, r="id: r\nx: {a: !include a.yaml}\n", a="k: 1\n")
    with pytest.raises(Unplaced, match="brackets"):
        one_text(path)


def test_a_block_that_keeps_its_last_blank_lines_is_refused_or_the_same(tmp_path):
    path = _files(tmp_path, r="id: r\nx: !include a.yaml\ny: 1\n", a="k: |+\n  text\n\n\n")
    try:
        _same(path, tmp_path)
    except Unplaced:
        pass


def test_an_unquoted_on_is_refused_because_the_kept_copy_would_read_it_as_true(tmp_path):
    path = _files(tmp_path, r="id: r\nx: !include a.yaml\n", a="on: [a]  # unquoted\n")
    with pytest.raises(Unplaced, match="same recipe"):
        one_text(path)


def test_the_reason_of_a_refusal_holds_no_folder_of_this_computer(tmp_path):
    path = _files(tmp_path, r="id: r\nx: !include gone.yaml\n")
    with pytest.raises(Unplaced) as told:
        one_text(path, {"id": "r"})
    assert "gone.yaml" in str(told.value) and str(tmp_path) not in str(told.value)


def test_a_shortcut_is_refused_as_the_loader_refuses_it(tmp_path):
    path = _files(tmp_path, r="id: r\nx: &n 1\ny: *n\n")
    with pytest.raises(Unplaced):
        one_text(path)


def test_comments_are_found_outside_values_only():
    text = "a: '# no'  # yes\nb: |  # beside the bar\n  # no\nc: x#no\n# yes\nd: http://h/#no\n"
    assert [text[a:b] for a, b in comment_spans(text)] == ["# yes", "# beside the bar", "# yes"]
    assert comment_spans("a: 'open\n# x") == []


# -- line ends ----------------------------------------------------------------------------------------------------------------

LINE_ENDS = ["\n", "\r\n", "\r", "\x85", "\u2028", "\u2029"]


@pytest.mark.parametrize("sep", LINE_ENDS, ids=ascii)
def test_a_comment_ends_where_yaml_ends_the_line(sep):
    text = f"a: 1  # note{sep}b: 2\n"
    assert yaml.safe_load(text) == {"a": 1, "b": 2}
    assert [text[a:b].rstrip("\r") for a, b in comment_spans(text)] == ["# note"]
    read = as_yaml_lines(text)
    assert len(read) == len(text) and yaml.safe_load(read) == {"a": 1, "b": 2} and read.split("\n")[1] == "b: 2"


@pytest.mark.parametrize("sep", LINE_ENDS, ids=ascii)
def test_a_block_header_comment_ends_where_yaml_ends_the_line(sep):
    text = f"k: |  # c{sep}  # in the value\nb: 1\n"
    assert yaml.safe_load(text)["k"].strip() == "# in the value"
    assert [text[a:b].rstrip("\r") for a, b in comment_spans(text)] == ["# c"]
