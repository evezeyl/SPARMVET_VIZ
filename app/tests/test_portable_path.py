"""D-1460: a machine path is never written into a register, a bundle or a report. `session_register.portable_path` is the one judge.

Mutation (seen failing): MUTATION P1 `portable_path` returns the text unchanged.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_portable_path.py -q
"""
import pytest

from app.modules.session_register import portable_path


@pytest.mark.parametrize("text", ["/home/user/data/a.tsv", "\\\\server\\share\\a.tsv", "C:\\Users\\me\\a.tsv", "c:/Users/me/a.tsv", "~/data/a.tsv", "https://example.org/a.tsv", "ftp://h/a.tsv",
                                  "", "   ", None])
def test_a_machine_path_a_web_address_or_nothing_is_never_written(text):
    assert portable_path(text) is None


@pytest.mark.parametrize("text", ["data/abc.tsv", "sessions/s1/data/abc.tsv", "../data/a.tsv", "a.tsv"])
def test_a_path_from_the_project_or_session_folder_stays_as_it_is(text):
    assert portable_path(text) == text


def test_the_spaces_around_a_path_are_not_written():
    assert portable_path("  data/a.tsv ") == "data/a.tsv"
