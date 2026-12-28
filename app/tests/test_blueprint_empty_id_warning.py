"""Before "Create the recipe", BLUEPRINT says that the chosen id column has lines with no id, and how many."""
import pytest

from app.blueprint.new_recipe_flow import empty_id_warning
from app.blueprint.scaffold import read_file


def info_of(tmp_path, text):
    path = tmp_path / "data.tsv"
    path.write_text(text, encoding="utf-8")
    return read_file(path)


@pytest.mark.parametrize("text, lines", [
    ("iso\tv\nA\t1\n\t2\n", "1 line has"),
    ("iso\tv\nA\t1\n\t2\n   \t3\n\t4\n", "3 lines have"),
    ("iso\tv\n\t1\n\t2\n", "2 lines have"),
], ids=["one", "empty_and_spaces", "all"])
def test_the_lines_without_an_id_are_counted(tmp_path, text, lines):
    said = empty_id_warning(info_of(tmp_path, text), "iso")
    assert said.startswith(f"Warning: {lines} no id in the column 'iso'")
    assert "You can still create the recipe" in said


@pytest.mark.parametrize("text, column", [
    ("iso\tv\nA\t1\nB\t\n", "iso"),       # empty cells in another column only
    ("iso\tv\nNA\t1\n", "iso"),           # the recipe does not say that NA means no value
    ("iso\tv\n", "iso"),                   # no line at all
    ("iso\tv\n\t1\n", ""),                # no column chosen yet
    ("iso\tv\n\t1\n", "__none__"),        # the table has no id column
], ids=["other_column", "na", "no_rows", "not_chosen", "no_id_column"])
def test_nothing_is_said_when_no_line_lacks_its_id(tmp_path, text, column):
    assert empty_id_warning(info_of(tmp_path, text), column) == ""
