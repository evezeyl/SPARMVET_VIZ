"""D-1349: the user page "Names and the command line" exists, is in the book, and says the rules that the code holds.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_names_page.py -q
"""
from pathlib import Path

from utils import portable_names

ROOT = Path(__file__).resolve().parents[2]
PAGE = ROOT / "docs" / "user_guide" / "names_and_the_command_line.qmd"


def test_the_page_is_in_the_book_next_to_its_neighbours():
    assert PAGE.is_file()
    assert "user_guide/names_and_the_command_line.qmd" in (ROOT / "docs" / "_quarto.yml").read_text(encoding="utf-8")


def test_the_page_says_the_quoting_rules_of_D_1349():
    text = PAGE.read_text(encoding="utf-8")
    assert "pl.col('gene name')" in text and "space, a hyphen or a comma" in text                  # a column in a formula
    assert "--" in text and "./" in text and "leading hyphen" not in text.split("## A hyphen first")[0]  # a hyphen first
    assert "-LiteralPath" in text and "CON" in text and "255 bytes" in text                      # Windows, reserved names, length


def test_what_the_page_says_about_the_hyphen_is_what_the_code_does():
    assert portable_names.id_problem("-ab", kind="table id") is not None
    assert portable_names.id_problem("3_test_no_joins", kind="table id") is None
    assert "starts with a hyphen" in portable_names.id_problem("-ab", kind="recipe id")
