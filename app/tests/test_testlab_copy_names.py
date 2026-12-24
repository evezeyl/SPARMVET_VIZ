"""The copy made from a workbook tab follows the rules of an uploaded name, and two names that differ only by capitals or by how an accented letter
is stored are one name (TEST_LAB; D-1286). Every file is invented here."""
import unicodedata

import openpyxl
import pytest

from app.testlab import words
from app.testlab.model import FileRefused, PrepareModel

DECOMPOSED = unicodedata.normalize("NFD", "å")


def _book(folder, name, sheet):
    book = openpyxl.Workbook()
    book.active.title = sheet
    book.active.append(["sample_id"])
    book.active.append(["S1"])
    folder.mkdir(exist_ok=True)
    book.save(folder / name)
    return folder / name


def _read(tmp_path, *paths, **kw):
    m = PrepareModel(tmp_path / "scratch", clock=lambda: "2026-01-01T00:00:00", **kw)
    for p in paths:
        m.add_path(p)
    for f in m.files:
        if f.kind == "text":
            m.use_proposal(f.name)
    m.read_files()
    return m


def test_a_tab_copy_that_differs_from_an_uploaded_name_only_by_capitals_is_refused(tmp_path):
    (tmp_path / "mine").mkdir()
    text = tmp_path / "mine" / "book_isolates.tsv"
    text.write_text("sample_id\nS1\n")
    with pytest.raises(FileRefused, match="Book_isolates.tsv"):
        _read(tmp_path, text, _book(tmp_path / "mine", "Book.xlsx", "isolates"))


def test_a_tab_copy_too_long_for_a_file_name_is_refused_with_the_book_and_the_tab(tmp_path):
    path = _book(tmp_path / "mine", "b" * 240 + ".xlsx", "s" * 30)
    with pytest.raises(FileRefused) as stop:
        _read(tmp_path, path)
    assert "s" * 30 in str(stop.value)


def test_a_tab_copy_named_like_a_record_file_is_refused(tmp_path):
    with pytest.raises(FileRefused, match="record"):
        _read(tmp_path, _book(tmp_path / "mine", "id.xlsx", "changes"))


def test_a_tab_name_stored_as_two_parts_is_written_as_one_and_said(tmp_path):
    m = _read(tmp_path, _book(tmp_path / "mine", "book.xlsx", "Ga" + DECOMPOSED))
    assert m.tables()[0].read.name == "book_Gaå"
    line = m.sheet_summary("book.xlsx")
    assert "book_Gaå.tsv" in line and "written in another form" in line
    assert "written in another form" not in words.tabs_taken("book.xlsx", ["Gaå"], [])


@pytest.mark.parametrize("tab", ["data ", "v1."])
def test_a_tab_that_ends_with_a_space_or_a_dot_gives_a_legal_file_name_and_is_read(tmp_path, tab):
    assert _read(tmp_path, _book(tmp_path / "mine", "book.xlsx", tab)).tables()[0].read.name == f"book_{tab}"


def test_a_tab_with_a_character_no_file_name_holds_is_refused(tmp_path):
    with pytest.raises(FileRefused, match="U\\+003C"):
        _read(tmp_path, _book(tmp_path / "mine", "book.xlsx", "a<b"))
