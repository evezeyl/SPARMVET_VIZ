"""The paths a recipe may name (checks PA01 and PA02; spec section 15, decision DEC30).

The shape rule always applies to a path of an example-data file; a parent folder (`..`) is a fine shape (D-1156), where the path
leads is judged by the project rule (`project_problems`, PA01); containment (PA02) applies when the caller passes the roots it
allows. The checker is pure: it never reads the deployment itself.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_paths.py -q
"""
import os

import pytest

from utils.recipe_paths import containment_problems, project_problems, shape_problems


@pytest.mark.parametrize("path", [
    "assets/test_data/a.tsv",
    "./assets/test_data/a.tsv",
    "config/references/amr/test.tsv",
    "example_data.tsv",
    "a b/c.tsv",
    "../data/a.tsv",
    "../../data/a.tsv",
    "assets/../data/a.tsv",
])
def test_a_relative_path_inside_the_project_has_the_right_shape(path):
    assert shape_problems(path) == []


@pytest.mark.parametrize("path", [
    "/etc/passwd",
    "/home/someone/data.tsv",
    "~/data.tsv",
    "~root/data.tsv",
    "http://example.org/data.tsv",
    "https://example.org/data.tsv",
    "file:///etc/passwd",
    "s3://bucket/key",
    "C:\\data\\a.tsv",
    "\\\\server\\share\\a.tsv",
    "a\x00b.tsv",
    "",
    "   ",
])
def test_an_absolute_home_url_or_empty_path_is_refused(path):
    assert shape_problems(path), f"allowed but must be refused: {path!r}"


@pytest.mark.parametrize("path", [None, 5, ["a"], {"a": 1}])
def test_a_path_that_is_not_text_is_refused(path):
    assert shape_problems(path)


def test_a_refused_path_says_the_fix():
    assert "Fix:" in shape_problems("/etc/passwd")[0]


def test_containment_accepts_a_path_inside_an_allowed_root(tmp_path):
    root = tmp_path / "assets" / "test_data"
    root.mkdir(parents=True)
    assert containment_problems("assets/test_data/a.tsv", [root], base=tmp_path) == []


def test_containment_refuses_a_path_outside_every_root(tmp_path):
    root = tmp_path / "assets" / "test_data"
    root.mkdir(parents=True)
    other = tmp_path / "secret"
    other.mkdir()
    assert containment_problems("secret/a.tsv", [root], base=tmp_path)


def test_containment_accepts_any_of_several_roots(tmp_path):
    one, two = tmp_path / "one", tmp_path / "two"
    one.mkdir(), two.mkdir()
    assert containment_problems("two/a.tsv", [one, two], base=tmp_path) == []


def test_containment_refuses_a_symlink_that_leaves_the_root(tmp_path):
    root = tmp_path / "data"
    root.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "a.tsv").write_text("x")
    os.symlink(outside, root / "link")
    assert containment_problems("data/link/a.tsv", [root], base=tmp_path)


def test_containment_with_no_roots_is_not_judged(tmp_path):
    """No roots passed means the caller did not ask for containment; the shape rule still applies elsewhere."""
    assert containment_problems("anything/a.tsv", None, base=tmp_path) == []


def test_a_root_that_is_a_prefix_of_another_folder_does_not_match(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data_other").mkdir()
    assert containment_problems("data_other/a.tsv", [tmp_path / "data"], base=tmp_path)


# ---- PA01: a path may go up to a parent folder, never outside the project (D-1156) ---------------------------------------


def test_a_path_that_goes_up_and_stays_inside_the_project_is_accepted(tmp_path):
    (tmp_path / "recipes").mkdir()
    (tmp_path / "data").mkdir()
    assert project_problems("../data/a.tsv", base=tmp_path / "recipes", project=tmp_path) == []
    assert project_problems("data/a.tsv", base=tmp_path, project=tmp_path) == []
    assert project_problems("../recipes/../data/a.tsv", base=tmp_path / "recipes", project=tmp_path) == []


def test_a_path_that_leaves_the_project_is_refused_in_plain_words(tmp_path):
    project = tmp_path / "proj"
    (project / "recipes").mkdir(parents=True)
    problems = project_problems("../../outside.tsv", base=project / "recipes", project=project)
    assert problems and "goes outside the project" in problems[0] and "Fix:" in problems[0]
    assert project_problems("../../../etc/passwd", base=project / "recipes", project=project)


def test_a_path_that_lands_in_a_sibling_folder_with_the_same_start_is_outside(tmp_path):
    """The project `proj` is not the folder `proj_other` next to it (a prefix is not containment)."""
    (tmp_path / "proj").mkdir()
    (tmp_path / "proj_other").mkdir()
    assert project_problems("../proj_other/a.tsv", base=tmp_path / "proj", project=tmp_path / "proj")


def test_a_symbolic_link_inside_the_project_that_leaves_it_is_refused(tmp_path):
    project = tmp_path / "proj"
    project.mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "a.tsv").write_text("x")
    os.symlink(outside, project / "link")
    assert project_problems("link/a.tsv", base=project, project=project)
