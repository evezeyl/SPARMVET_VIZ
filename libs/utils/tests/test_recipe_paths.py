"""The paths an example-data file may name (check PA01; spec section 15, decisions DEC30, D-1225).

Only the shape is judged: relative (also with `..`), absolute and `~` paths are fine; an empty or non-text path, a null character and a web address are refused. Nothing checks
where the path leads (D-1225). The checker is pure.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_paths.py -q
"""
import pytest

from utils.recipe_paths import shape_problems


@pytest.mark.parametrize("path", [
    "assets/test_data/a.tsv",
    "./assets/test_data/a.tsv",
    "example_data.tsv",
    "a b/c.tsv",
    "../data/a.tsv",
    "../../../elsewhere/a.tsv",
    "assets/../data/a.tsv",
    "/home/someone/data.tsv",
    "/etc/passwd",
    "~/data.tsv",
    "~root/data.tsv",
    "C:\\data\\a.tsv",
    "\\\\server\\share\\a.tsv",
])
def test_a_relative_absolute_or_home_path_has_the_right_shape(path):
    assert shape_problems(path) == []


@pytest.mark.parametrize("path", [
    "http://example.org/data.tsv",
    "https://example.org/data.tsv",
    "HTTPS://example.org/data.tsv",
    "ftp://example.org/data.tsv",
    "file:///etc/passwd",
    "file:/etc/passwd",
    "s3://bucket/key",
    "a\x00b.tsv",
    "",
    "   ",
])
def test_a_web_address_a_null_character_or_an_empty_path_is_refused(path):
    assert shape_problems(path), f"allowed but must be refused: {path!r}"


@pytest.mark.parametrize("path", [None, 5, ["a"], {"a": 1}])
def test_a_path_that_is_not_text_is_refused(path):
    assert shape_problems(path)


def test_a_refused_web_address_says_the_app_does_not_download():
    problem = shape_problems("https://example.org/a.tsv")[0]
    assert "does not download" in problem and "Fix:" in problem
