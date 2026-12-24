"""The kinds of bad data that the removed tools knew, each shown by the screen's own model (the successor tests of TL10; `spaces/TEST_LAB.md` section 8 lists the kinds).

Each test gives files with one kind of bad data to the model of "Prepare and check files" and asserts what the user is told and what the written copy holds. The kinds already
covered elsewhere (missing values, a value of the wrong type such as `2023.0` in a whole-number column, a repeated metadata id, an extra column, a wrong encoding, capitals,
separators, zero-width spaces, the other Unicode form, a short row, a byte-order mark) are not repeated here. Every file is invented in this test.

# @deps
# consumes: app/testlab/model.py, app/testlab/words.py, libs/test_lab (through the model)
# doc: .claude/design/spaces/TEST_LAB.md (sections 5.1, 8)
# @end_deps
"""
import csv
import datetime as dt
import io
import zipfile

import pytest
from openpyxl import Workbook

from app.testlab import words
from app.testlab.model import PrepareModel

CLOCK = lambda: "2026-01-01T00:00:00"      # noqa: E731


def _checked(tmp_path, files: dict) -> PrepareModel:
    """The model after "Check the files": each file added as given (bytes), the proposals used, `sample_id` named, `meta.tsv` the metadata."""
    folder = tmp_path / "mine"
    folder.mkdir()
    m = PrepareModel(tmp_path / "scratch", clock=CLOCK)
    for name, data in files.items():
        (folder / name).write_bytes(data)
        m.add_path(folder / name)
        if not name.endswith(".xlsx"):
            m.use_proposal(name)
    m.read_files()
    for table in m.tables():
        m.set_id(table.label, "sample_id")
    m.set_metadata("meta.tsv")
    m.check()
    return m


def _items(m: PrepareModel) -> list:
    return [(i.category, m.run.item_number(i.id)) for i in m.run.open_items()]


def _written(m: PrepareModel, press: str = "") -> dict:
    """Decide every item with its LAST button (which changes nothing) unless `press` begins a button's label; then write and give the files of the zip."""
    while (view := m.item_view()) is not None:
        chosen = next((b for b in view.buttons if press and b.label.startswith(press)), view.buttons[-1])
        m.press(view.item_id, chosen.key, "x")
    m.write()
    with zipfile.ZipFile(io.BytesIO(m.zip_bytes())) as zf:
        return {name: zf.read(name).decode("utf-8") for name in zf.namelist()}


def _rows(text: str) -> list:
    return list(csv.reader(io.StringIO(text), delimiter="\t"))


def test_an_id_missing_from_a_file_or_only_in_one_file_is_told_in_both_directions(tmp_path):
    m = _checked(tmp_path, {"meta.tsv": b"sample_id\tv\nkeep\t1\nonly_meta\t2\n", "data.tsv": b"sample_id\tw\nkeep\t1\nonly_data\t2\n"})
    assert dict(m.missing_ids()) == {"meta.tsv": (("only_data", ("data.tsv",)),), "data.tsv": (("only_meta", ("meta.tsv",)),)}
    report = _written(m)["report.txt"]
    assert "meta.tsv lacks 1 id of the other files:\n    `only_data` (in data.tsv)" in report
    assert "data.tsv lacks 1 id of the other files:\n    `only_meta` (in meta.tsv)" in report


def test_files_with_the_same_ids_say_that_no_id_is_missing_and_one_file_has_no_such_list(tmp_path):
    same = _checked(tmp_path, {"meta.tsv": b"sample_id\nkeep\n", "data.tsv": b"sample_id\nkeep\n"})
    assert all(not ids for _table, ids in same.missing_ids())
    assert "none: every file has every id of the other files." in _written(same)["report.txt"]
    (tmp_path / "one").mkdir()
    one = _checked(tmp_path / "one", {"meta.tsv": b"sample_id\nkeep\n"})
    assert one.missing_ids() == () and "Ids missing from a file" not in _written(one)["report.txt"]


def test_the_list_of_missing_ids_follows_the_decisions(tmp_path):
    m = _checked(tmp_path, {"meta.tsv": b"sample_id\nABC-1\nkeep\n", "data.tsv": b"sample_id\nabc-1\nkeep\n"})
    assert dict(m.missing_ids())["meta.tsv"] == (("abc-1", ("data.tsv",)),)
    view = m.item_view()
    m.press(view.item_id, view.buttons[0].key)
    assert all(not ids for _table, ids in m.missing_ids())


def test_an_end_space_in_an_id_is_trimmed_counted_and_written_in_the_change_table(tmp_path):
    m = _checked(tmp_path, {"meta.tsv": b"sample_id\nS003 \n", "data.tsv": b"sample_id\nS003\n"})
    assert "1 space at the ends of cells" in m.automatic_text() and _items(m) == []
    out = _written(m)
    assert _rows(out["meta.tsv"])[1] == ["S003"]
    assert ["S003 ", "S003", "automatic"] == [_rows(out["changes.tsv"])[1][k] for k in (5, 6, 10)]


def test_a_lost_leading_zero_is_an_item_and_keeping_the_ids_apart_changes_nothing(tmp_path):
    m = _checked(tmp_path, {"meta.tsv": b"sample_id\n007\n", "data.tsv": b"sample_id\n7\n"})
    view = m.item_view()
    assert "leading zeros" in view.title and "`007`" in view.lines[0] and "`7`" in view.lines[0]
    assert m.refusal() is not None, "nothing is written while it is not answered"
    out = _written(m, "Keep separate")
    assert _rows(out["meta.tsv"])[1] == ["007"] and _rows(out["data.tsv"])[1] == ["7"]


def test_text_decoded_twice_is_an_item_and_is_corrected_only_when_the_user_says_so(tmp_path):
    files = {"meta.tsv": "sample_id\nÃ¸st\n".encode(), "data.tsv": "sample_id\nøst\n".encode()}
    m = _checked(tmp_path, files)
    assert any("decoded twice" in " ".join(v.lines) for v in [m.item_view()])
    assert _rows(_written(m, "Correct the text")["meta.tsv"])[1] == ["øst"]
    (tmp_path / "left").mkdir()
    left = _checked(tmp_path / "left", files)
    assert _rows(_written(left)["meta.tsv"])[1] == ["Ã¸st"]


def test_a_name_that_excel_turned_into_a_date_is_an_item_and_is_never_guessed_back(tmp_path):
    book = Workbook()
    book.active.title = "g"
    book.active.append(["sample_id", "gene"])
    book.active.append(["S001", dt.datetime(2023, 9, 2)])
    book.active["B2"].number_format = "d-mmm"
    held = io.BytesIO()
    book.save(held)
    m = _checked(tmp_path, {"meta.tsv": b"sample_id\nS001\n", "genes.xlsx": held.getvalue()})
    view = m.item_view()
    assert view.title == words.TITLE_DAMAGE and "turned into a date" in view.lines[0] and "cannot be recovered" in view.lines[0]
    assert m.refusal() is not None
    assert _rows(_written(m)["genes_g.tsv"])[1] == ["S001", "2023-09-02"]


@pytest.mark.parametrize("end, counted", [("\r\n", "3 Windows line ends"), ("\r", "3 old Mac line ends")])
def test_windows_and_old_mac_line_ends_are_read_as_rows_and_counted(tmp_path, end, counted):
    data = end.join(["sample_id\tv", "S001\t1", "S002\t2", ""]).encode()
    m = _checked(tmp_path, {"meta.tsv": data, "data.tsv": b"sample_id\nS001\nS002\n"})
    out = _written(m)
    assert _rows(out["meta.tsv"]) == [["sample_id", "v"], ["S001", "1"], ["S002", "2"]]
    assert "\r" not in out["meta.tsv"] and counted in out["report.txt"]


def test_a_decimal_comma_is_an_item_of_its_column_and_changes_only_when_the_user_says_so(tmp_path):
    m = _checked(tmp_path, {"meta.tsv": b"sample_id\tmic\nS001\t0,5\nS002\t0,25\n"})
    view = m.item_view()
    assert "decimal" in " ".join(view.lines)
    assert [r[1] for r in _rows(_written(m)["meta.tsv"])[1:]] == ["0,5", "0,25"]
