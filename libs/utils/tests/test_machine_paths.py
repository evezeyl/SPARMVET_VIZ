"""`utils.machine_paths.without_machine_paths`: what a text of an export may say about a path."""
import pytest

from utils.machine_paths import without_machine_paths

PROJECT, HOME, TMP = "/home/jane/app", "/home/jane", "/tmp"


@pytest.mark.parametrize("text, said", [
    ("[Errno 13] Permission denied: '/home/jane/app/data/a b.tsv'", "[Errno 13] Permission denied: 'data/a b.tsv'"),
    ("no file /home/jane/app/data/x.tsv.", "no file data/x.tsv."),
    ("read /home/jane/lab results/x.tsv", "read lab results/x.tsv"),
    ("cannot open '/home/jane/lab results/x y.tsv' now", "cannot open 'x y.tsv' now"),
    ("file:///tmp/pytest-1/out/report.html:3", "file://report.html:3"),
    ("the folder /home/jane/app is read-only, /tmp too", "the folder the project folder is read-only, a folder of the computer that runs the app too"),
    ("/home/janet/x and /tmpfile and http://site/tmp/x", "/home/janet/x and /tmpfile and http://site/tmp/x"),
    ("nothing to change", "nothing to change"),
])
def test_a_path_of_this_computer_is_written_from_the_project_or_by_its_last_name(text, said):
    assert without_machine_paths(text, inside=[PROJECT], outside=[HOME, TMP]) == said


def test_the_top_folder_is_never_a_folder_to_hide_and_windows_paths_are_found_in_both_spellings():
    assert without_machine_paths("a / b", outside=["/"]) == "a / b"
    assert without_machine_paths(r"open 'C:\\Users\\jane\\d\\x.tsv'", outside=[r"C:\Users\jane"]) == "open 'x.tsv'"
    assert without_machine_paths(r"open C:\Users\jane\d\x.tsv", outside=[r"C:\Users\jane"]) == "open x.tsv"


def test_two_files_outside_with_one_name_are_kept_apart_by_their_last_folder_and_only_then():
    text = "/home/jane/a/x.csv and /tmp/b/x.csv, /tmp/c/y.csv and /tmp/c/y.csv"
    assert without_machine_paths(text, outside=[HOME, TMP]) == "a/x.csv and b/x.csv, y.csv and y.csv"


def test_a_windows_path_in_another_letter_case_is_found_and_a_posix_one_is_not():
    assert without_machine_paths(r"open c:\users\JANE\d\x.tsv", outside=[r"C:\Users\jane"]) == "open x.tsv"
    assert without_machine_paths("open /HOME/JANE/x", outside=[HOME]) == "open /HOME/JANE/x"


def test_a_folder_outside_the_project_is_named_after_the_computer_that_runs_the_app():
    """The reader of a text (of an export, of EXPORT_NOT_CREATED.txt) may sit at another computer than the one the app runs on."""
    said = without_machine_paths("cannot write to /srv/data", outside=["/srv/data"])
    assert said == "cannot write to a folder of the computer that runs the app" and "this computer" not in said
