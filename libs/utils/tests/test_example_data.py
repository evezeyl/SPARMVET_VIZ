"""The example-data file of a template (`utils.example_data`; D-1022, D-0967): its name, its pairing by id, its paths checked as a recipe's development path (PA01, PA02),
and its writer. Every problem is a plain sentence; reading never raises for the content of the file."""
import pytest
from pathlib import Path

from utils.example_data import (EXAMPLE_DATA_SUFFIX, example_data_file_of, example_data_text, is_example_data_file, read_example_data,
                                with_table_added)


def _write(folder: Path, text: str, name: str = "tpl.data.yaml") -> Path:
    path = folder / name
    path.write_text(text, encoding="utf-8")
    return path


def test_the_file_is_named_by_the_template_id_next_to_it(tmp_path):
    assert example_data_file_of(tmp_path / "abc.yaml") == tmp_path / f"abc{EXAMPLE_DATA_SUFFIX}"
    assert is_example_data_file("x/abc.data.yaml") and not is_example_data_file("x/abc.yaml") and not is_example_data_file("x/data.yaml")


def test_a_template_with_no_file_has_no_example_data_and_every_table_is_unlisted(tmp_path):
    example = read_example_data(tmp_path / "tpl.data.yaml", "tpl", ["a", "b"])
    assert not example.found and example.unlisted == ("a", "b") and not example.problems


def test_the_writer_and_the_reader_agree_and_keep_the_order_and_the_comment(tmp_path):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "a.tsv").write_text("id\n1\n", encoding="utf-8")
    (tmp_path / "d" / "b.tsv").write_text("id\n", encoding="utf-8")
    path = _write(tmp_path, example_data_text("tpl", {"b": "d/b.tsv", "a": "./d/a.tsv"}, {"a": "made by hand for the test"}))
    example = read_example_data(path, "tpl", ["a", "b", "c"], base=tmp_path)
    assert list(example.entries) == ["a", "b"] and example.unlisted == ("c",) and not example.problems
    assert example.entries["a"].comment == "made by hand for the test" and example.entries["a"].path == tmp_path / "./d/a.tsv"
    assert all(e.usable for e in example.entries.values())


def test_paired_by_the_id_it_holds_not_by_its_name(tmp_path):
    path = _write(tmp_path, "recipe_id: other\ntables:\n  a:\n    path: d/a.tsv\n")
    example = read_example_data(path, "tpl", ["a"], base=tmp_path)
    assert example.found and not example.entries and "for the template 'other', not 'tpl'" in example.problems[0]


def test_a_path_that_leaves_the_project_or_is_absolute_is_refused_for_its_table_only(tmp_path):
    (tmp_path / "ok.tsv").write_text("id\n", encoding="utf-8")
    path = _write(tmp_path, "recipe_id: tpl\ntables:\n  a:\n    path: ../secret.tsv\n  b:\n    path: /etc/passwd\n  c:\n    path: https://x.org/a.tsv\n  d:\n    path: ok.tsv\n")
    example = read_example_data(path, "tpl", ["a", "b", "c", "d"], base=tmp_path)
    assert [t for t, e in example.entries.items() if not e.usable] == ["a", "b", "c"]
    assert "outside the project" in example.entries["a"].problem and "absolute" in example.entries["b"].problem and "URL" in example.entries["c"].problem
    assert example.entries["d"].usable


def test_paths_start_at_the_folder_of_the_file_and_may_go_up_inside_the_project(tmp_path):
    """D-1148, D-1156: the base is the folder of the example-data file; `../data/a.tsv` reaches a sibling folder as long as it stays inside the project (here: the folder
    that holds pyproject.toml); `from_project` is the same file from the project root."""
    (tmp_path / "pyproject.toml").write_text("[project]\nname='x'\n", encoding="utf-8")
    (tmp_path / "recipes").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "a.tsv").write_text("id\n1\n", encoding="utf-8")
    path = _write(tmp_path / "recipes", "recipe_id: tpl\ntables:\n  a:\n    path: ../data/a.tsv\n  b:\n    path: ../../outside.tsv\n")
    example = read_example_data(path, "tpl", ["a", "b"])
    assert example.entries["a"].usable and example.entries["a"].path.resolve() == (tmp_path / "data" / "a.tsv").resolve()
    assert example.entries["a"].from_project == "data/a.tsv" and example.entries["a"].text == "../data/a.tsv"
    assert not example.entries["b"].usable and "outside the project" in example.entries["b"].problem and example.entries["b"].from_project == ""


def test_with_no_pyproject_the_project_is_the_folder_of_the_file_and_a_parent_is_refused(tmp_path):
    (tmp_path / "recipes").mkdir()
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "a.tsv").write_text("id\n1\n", encoding="utf-8")
    path = _write(tmp_path / "recipes", "recipe_id: tpl\ntables:\n  a:\n    path: ../data/a.tsv\n")
    example = read_example_data(path, "tpl", ["a"])
    assert not example.entries["a"].usable and "outside the project" in example.entries["a"].problem
    # a caller that names the project (a staged world, a test) widens it
    assert read_example_data(path, "tpl", ["a"], project=tmp_path).entries["a"].usable


def test_a_link_inside_the_project_that_leaves_it_is_refused(tmp_path):
    import os
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "a.tsv").write_text("id\n", encoding="utf-8")
    project = tmp_path / "proj"
    project.mkdir()
    os.symlink(outside, project / "link")
    path = _write(project, "recipe_id: tpl\ntables:\n  a:\n    path: link/a.tsv\n")
    assert "outside the project" in read_example_data(path, "tpl", ["a"], project=project).entries["a"].problem


def test_a_containment_root_is_checked_when_given(tmp_path):
    (tmp_path / "in").mkdir()
    (tmp_path / "out").mkdir()
    (tmp_path / "out" / "a.tsv").write_text("id\n", encoding="utf-8")
    path = _write(tmp_path, "recipe_id: tpl\ntables:\n  a:\n    path: out/a.tsv\n")
    example = read_example_data(path, "tpl", ["a"], base=tmp_path, roots=[tmp_path / "in"])
    assert not example.entries["a"].usable and "outside the folders" in example.entries["a"].problem


def test_a_missing_file_a_table_the_template_lacks_and_a_broken_file_are_named(tmp_path):
    path = _write(tmp_path, "recipe_id: tpl\ntables:\n  a:\n    path: gone.tsv\n  z:\n    path: gone.tsv\n")
    example = read_example_data(path, "tpl", ["a"], base=tmp_path)
    assert "is not there" in example.entries["a"].problem and "'z', which the template does not have" in example.problems[0]
    for text, words in (("[1, 2]", "does not hold a mapping"), ("recipe_id: tpl\n", "no 'tables' mapping"), ("recipe_id: [unclosed\n", "cannot be read")):
        assert words in read_example_data(_write(tmp_path, text), "tpl", ["a"]).problems[0]


def test_a_table_added_keeps_every_line_and_lists_the_same_file(tmp_path):
    """W5: a BLUEPRINT branch of a table reads its base's file; the example-data file gets one more entry, and its own lines (comments too) stay as written."""
    text = "# my note\n" + example_data_text("tpl", {"a": "data/a.tsv"}, {"a": "the a file"})
    new = with_table_added(text, "a_b", "data/a.tsv", comment="the same file as a")
    assert new.startswith(text) and "# my note" in new
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "a.tsv").write_text("x\n1\n", encoding="utf-8")
    read = read_example_data(_write(tmp_path, new), "tpl", ["a", "a_b"], base=tmp_path)
    assert read.entries["a_b"].path == read.entries["a"].path and read.entries["a_b"].usable and not read.problems
    with pytest.raises(ValueError, match="already lists"):
        with_table_added(new, "a", "data/a.tsv")
    with pytest.raises(ValueError, match="not an example-data file"):
        with_table_added("tables: {}\n", "a", "data/a.tsv")
    # `tables` not the last key: written again in the standard form (no entry lost)
    odd = "tables:\n  a:\n    path: data/a.tsv\nrecipe_id: tpl\n"
    again = with_table_added(odd, "b", "data/a.tsv")
    assert set(read_example_data(_write(tmp_path, again), "tpl", ["a", "b"], base=tmp_path).entries) == {"a", "b"}
