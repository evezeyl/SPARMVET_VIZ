"""A file given again under a name that is there replaces the former one (item 471): the newest file is the one used, and a choice of the former file is kept only when it still fits.

# @deps
# consumes: app/testlab/model.py, app/testlab/words.py
# @end_deps
"""
from pathlib import Path

import openpyxl
import pytest

from app.testlab import words
from app.testlab.model import NO_ID, FileRefused, PrepareModel, ReadFailed

CLOCK = lambda: "2026-01-01T00:00:00"
FIRST = b"sample_id\tvalue\nS1\t1\nS2\t2\n"


def _model(tmp_path) -> PrepareModel:
    return PrepareModel(tmp_path / "scratch", clock=CLOCK)


def _named(m: PrepareModel, name: str, data: bytes):
    entry = m.add(name, data)
    m.use_proposal(name)
    return entry


def _book(path: Path, sheets: list) -> bytes:
    book = openpyxl.Workbook()
    book.remove(book.active)
    for name in sheets:
        sheet = book.create_sheet(name)
        sheet.append(["id"])
        sheet.append(["S1"])
    book.save(path)
    return path.read_bytes()


def _values(m: PrepareModel, label: str) -> list:
    return [list(r) for r in next(t for t in m.tables() if t.label == label).read.rows]


def test_the_new_file_of_a_name_is_the_one_read_and_the_choices_that_fit_are_kept(tmp_path):
    m = _model(tmp_path)
    _named(m, "a.tsv", FIRST)
    _named(m, "meta.tsv", b"sample_id\tplace\nS1\tx\nS2\ty\n")
    m.read_files()
    m.set_id("a.tsv", "sample_id")
    m.set_id("meta.tsv", "sample_id")
    m.set_metadata("meta.tsv")

    entry = m.add("a.tsv", b"sample_id\tvalue\nS9\t9\n")

    assert entry.replaced_gone == ()
    assert [f.name for f in m.files] == ["a.tsv", "meta.tsv"]
    assert (entry.encoding, entry.separator) == ("utf-8", "\t")
    assert m.tables() == ()                     # nothing of the former file is left: the files are read again
    m.read_files()
    assert _values(m, "a.tsv") == [["S9", "9"]]
    assert {t.label: t.id_choice for t in m.tables()} == {"a.tsv": "sample_id", "meta.tsv": "sample_id"}
    assert m.metadata_label() == "meta.tsv"


def test_a_choice_that_no_longer_fits_is_gone_and_named(tmp_path):
    m = _model(tmp_path)
    _named(m, "meta.tsv", FIRST)
    m.read_files()
    m.set_id("meta.tsv", "sample_id")
    m.set_metadata("meta.tsv")

    entry = m.add("meta.tsv", b"isolate;value\nS1;1\n")      # other separator, other id column

    assert words.GONE_SEPARATOR in entry.replaced_gone
    assert entry.separator == ""
    assert words.gone_id("meta.tsv", "sample_id") in entry.replaced_gone and words.GONE_METADATA in entry.replaced_gone
    assert m.metadata_label() == ""
    m.use_proposal("meta.tsv")
    m.read_files()
    assert next(t for t in m.tables()).id_choice == ""      # never taken over: the column is not there


def test_the_id_column_and_the_metadata_are_named_as_gone_when_the_column_is_not_there(tmp_path):
    m = _model(tmp_path)
    _named(m, "meta.tsv", FIRST)
    m.read_files()
    m.set_id("meta.tsv", "sample_id")
    m.set_metadata("meta.tsv")

    entry = m.add("meta.tsv", b"isolate\tvalue\nS1\t1\n")

    assert entry.replaced_gone == (words.gone_id("meta.tsv", "sample_id"), words.GONE_METADATA)
    assert m.metadata_label() == ""


def test_an_encoding_named_for_the_former_bytes_is_not_applied_to_new_ones_silently(tmp_path):
    m = _model(tmp_path)
    m.add("a.tsv", "id\tplace\nS1\tBærum\n".encode("latin-1"))
    m.set_format("a.tsv", "latin-1", "\t")

    entry = m.add("a.tsv", "id\tplace\nS1\tBærum\n".encode("utf-8"))      # read as Latin-1 it would give wrong letters, with no error

    assert entry.encoding == ""
    assert words.GONE_ENCODING in entry.replaced_gone


def test_a_new_file_that_is_refused_leaves_the_former_one(tmp_path):
    m = _model(tmp_path)
    m.add("a.tsv", FIRST)
    openpyxl = pytest.importorskip("openpyxl")
    book = openpyxl.Workbook()
    book.active.append(["id"])
    book.active.append(["S1"])
    source = tmp_path / "b.xlsx"
    book.save(source)
    m.add("b.xlsx", source.read_bytes())

    with pytest.raises(FileRefused):
        m.add("b.xlsx", b"not a workbook")

    kept = next(f for f in m.files if f.name == "b.xlsx")
    assert kept.path.read_bytes() == source.read_bytes()


def test_the_same_bytes_again_change_nothing(tmp_path):
    m = _model(tmp_path)
    _named(m, "a.tsv", FIRST)
    m.read_files()
    m.set_id("a.tsv", NO_ID)

    entry = m.add("a.tsv", FIRST)

    assert entry.replaced_gone == ()
    assert m.tables()[0].id_choice == NO_ID


def test_a_removed_file_leaves_no_remembered_choice(tmp_path):
    m = _model(tmp_path)
    _named(m, "a.tsv", FIRST)
    m.read_files()
    m.set_id("a.tsv", "sample_id")
    m.add("a.tsv", b"sample_id\tvalue\nS5\t5\n")
    m.remove("a.tsv")
    _named(m, "a.tsv", FIRST)
    m.read_files()
    assert m.tables()[0].id_choice == ""


def test_after_the_check_the_files_are_locked_and_a_new_file_is_refused_with_the_reason(tmp_path):
    m = _model(tmp_path)
    _named(m, "a.tsv", FIRST)
    m.read_files()
    m.set_id("a.tsv", "sample_id")
    m.check()
    with pytest.raises(FileRefused, match="."):
        m.add("a.tsv", b"sample_id\tvalue\nS5\t5\n")
    assert next(f for f in m.files).path.read_bytes() == FIRST


def test_replaced_twice_before_the_files_are_read_the_id_column_that_is_still_there_is_kept(tmp_path):
    m = _model(tmp_path)
    _named(m, "a.tsv", FIRST)
    m.read_files()
    m.set_id("a.tsv", "sample_id")
    m.add("a.tsv", b"sample_id\tvalue\nS5\t5\n")
    entry = m.add("a.tsv", b"sample_id\tvalue\nS6\t6\n")
    assert entry.replaced_gone == ()
    m.read_files()
    assert m.tables()[0].id_choice == "sample_id"


# --- what was remembered at a replacement is used once: it never comes back over a later choice --------------------------------------

TWO = b"colA\tcolB\nS1\tT1\nS2\tT2\n"


def _replaced_and_read(tmp_path, first_choice: str) -> PrepareModel:
    m = _model(tmp_path)
    _named(m, "a.tsv", TWO)
    m.read_files()
    m.set_id("a.tsv", first_choice)
    m.add("a.tsv", TWO + b"S3\tT3\n")
    m.read_files()
    assert next(iter(m.tables())).id_choice == first_choice
    return m


def _id_of(m: PrepareModel, label: str = "a.tsv") -> str:
    return next(t for t in m.tables() if t.label == label).id_choice


LATER_READS = {
    "the format is named again": lambda m: m.use_proposal("a.tsv"),
    "another file is added": lambda m: _named(m, "b.tsv", FIRST),
}


@pytest.mark.parametrize("first, later", [("colA", "colB"), ("colA", NO_ID), (NO_ID, "colB")])
@pytest.mark.parametrize("act", LATER_READS)
def test_a_choice_made_by_hand_after_a_replacement_is_never_overwritten_by_the_former_one(tmp_path, first, later, act):
    m = _replaced_and_read(tmp_path, first)
    m.set_id("a.tsv", later)

    LATER_READS[act](m)
    m.read_files()

    assert _id_of(m) in ("", later), "the former choice came back over the later one"


def test_a_later_replacement_keeps_the_choice_made_last(tmp_path):
    m = _replaced_and_read(tmp_path, "colA")
    m.set_id("a.tsv", "colB")

    m.add("a.tsv", TWO)
    m.read_files()

    assert _id_of(m) == "colB"


def test_a_read_that_fails_after_a_replacement_keeps_the_choice_for_the_next_read(tmp_path):
    m = _model(tmp_path)
    _named(m, "a.tsv", TWO)
    m.read_files()
    m.set_id("a.tsv", "colB")
    m.add("a.tsv", TWO + b"S3\tT3\n")
    m.add("b.tsv", "x\ty\n\u00e5\t1\n".encode("latin-1"))
    m.set_format("b.tsv", "utf-8", "\t")
    with pytest.raises(ReadFailed):
        m.read_files()

    m.set_format("b.tsv", "latin-1", "\t")
    m.read_files()

    assert _id_of(m) == "colB"


def test_a_format_named_after_a_replacement_stays(tmp_path):
    m = _replaced_and_read(tmp_path, "colA")
    m.set_format("a.tsv", "latin-1", "\t")
    m.read_files()
    _named(m, "b.tsv", FIRST)
    m.read_files()
    entry = next(f for f in m.files if f.name == "a.tsv")
    assert (entry.encoding, entry.separator) == ("latin-1", "\t")


def test_the_metadata_table_named_after_a_replacement_stays(tmp_path):
    m = _model(tmp_path)
    for name in ("meta.tsv", "other.tsv"):
        _named(m, name, FIRST)
    m.read_files()
    m.set_id("meta.tsv", "sample_id")
    m.set_id("other.tsv", "sample_id")
    m.set_metadata("meta.tsv")
    m.add("meta.tsv", FIRST + b"S3\t3\n")
    m.read_files()
    m.set_metadata("other.tsv")

    _named(m, "b.tsv", FIRST)
    m.read_files()

    assert m.metadata_label() == "other.tsv"


def test_the_ticks_set_after_a_replacement_stay(tmp_path):
    book = _book(tmp_path / "one.xlsx", ["x", "y"])
    m = _model(tmp_path)
    m.add("book.xlsx", book)
    m.set_sheets("book.xlsx", ["x"])
    m.add("book.xlsx", _book(tmp_path / "two.xlsx", ["x", "y", "z"]))
    m.set_sheets("book.xlsx", ["y"])
    m.read_files()
    _named(m, "b.tsv", FIRST)
    m.read_files()
    assert next(f for f in m.files if f.name == "book.xlsx").ticked == ("y",)


def test_the_sentence_about_choices_is_said_only_when_the_earlier_file_had_one(tmp_path):
    m = _model(tmp_path)
    m.add("data.tsv", b"sample_id\nA\n")
    entry = m.add("data.tsv", b"sample_id\nB\n")
    assert words.replaced(entry.name, entry.replaced_gone, entry.replaced_had_choices) == "data.tsv replaced by the new file."
    entry = m.add("data.tsv", b"sample_id\nB\n")                                       # the very same bytes again
    assert words.replaced(entry.name, entry.replaced_gone, entry.replaced_had_choices) == "data.tsv replaced by the new file."
    m.set_format("data.tsv", "utf-8", "\t")
    entry = m.add("data.tsv", b"sample_id\nC\n")
    assert words.replaced(entry.name, entry.replaced_gone, entry.replaced_had_choices) == "data.tsv replaced by the new file. Your choices still fit and are kept."
