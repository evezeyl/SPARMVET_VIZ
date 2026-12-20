"""Exact edges of the Windows path limits (D-1115). `windows` is always given by argument, never read from the machine."""
from utils import path_length as pl


def test_constants_are_the_decided_numbers():
    assert pl.WINDOWS_MAX_PATH == 259
    assert pl.USER_DATA_RELATIVE_BUDGET == 120
    assert pl.APP_FOLDER_RELATIVE_BUDGET == 126


def test_too_long_edge_259_allowed_260_not():
    assert pl.too_long("a" * 259) is False
    assert pl.too_long("a" * 260) is True
    assert pl.too_long("") is False


def test_too_long_edge_with_own_limit():
    assert pl.too_long("abc", limit=3) is False
    assert pl.too_long("abcd", limit=3) is True


def test_too_long_counts_characters_not_bytes():
    assert pl.too_long("\u00e9" * 259) is False
    assert pl.too_long("\u00e9" * 260) is True


def test_on_windows_follows_the_argument_both_ways():
    assert pl.on_windows(True) is True
    assert pl.on_windows(False) is False
    assert pl.on_windows(1) is True
    assert pl.on_windows(0) is False


def test_path_problem_edge_259_none_260_sentence():
    assert pl.path_problem("a" * 259, windows=True) is None
    msg = pl.path_problem("a" * 260, "a table", windows=True)
    assert msg is not None
    assert msg.startswith("The path of a table would be 260 characters long, and Windows stops at 259: ")
    assert ("a" * 260) in msg


def test_path_problem_default_what_is_a_file():
    assert pl.path_problem("a" * 260, windows=True).startswith("The path of a file would be 260")


def test_path_problem_is_none_when_not_windows_even_if_very_long():
    assert pl.path_problem("a" * 1000, windows=False) is None
    assert pl.path_problem("", windows=True) is None


def test_path_problem_own_limit_edge_and_named_in_text():
    assert pl.path_problem("abc", windows=True, limit=3) is None
    msg = pl.path_problem("abcd", windows=True, limit=3)
    assert "4 characters long, and Windows stops at 3: abcd." in msg


def test_longest_allowed_folder_is_exact_for_both_budgets():
    assert pl.longest_allowed_folder(120) == 138
    assert pl.longest_allowed_folder(126) == 132
    assert pl.longest_allowed_folder(0) == 258
    assert pl.longest_allowed_folder(10, limit=100) == 89


def test_folder_problem_edge_allowed_folder_ok_one_more_refused():
    assert pl.folder_problem("a" * 138, 120, "The folder", "Shorten it.", windows=True) is None
    msg = pl.folder_problem("a" * 139, 120, "The folder", "Shorten it.", windows=True)
    assert msg == ("The folder is too deep for Windows: " + "a" * 139 + " is 139 characters, and the app writes files up to 120 characters below it, "
                   "so with Windows' limit of 259 characters the folder may be at most 138 characters long. Shorten it.")


def test_folder_problem_app_budget_edge():
    assert pl.folder_problem("b" * 132, pl.APP_FOLDER_RELATIVE_BUDGET, "x", "y", windows=True) is None
    assert pl.folder_problem("b" * 133, pl.APP_FOLDER_RELATIVE_BUDGET, "x", "y", windows=True) is not None


def test_folder_problem_none_when_not_windows_or_empty():
    assert pl.folder_problem("a" * 1000, 120, "x", "y", windows=False) is None
    assert pl.folder_problem("", 120, "x", "y", windows=True) is None


def test_folder_problem_own_limit_used_in_allowed_and_text():
    assert pl.folder_problem("a" * 79, 20, "F", "A.", windows=True, limit=100) is None
    msg = pl.folder_problem("a" * 80, 20, "F", "A.", windows=True, limit=100)
    assert "limit of 100 characters the folder may be at most 79 characters long. A." in msg
