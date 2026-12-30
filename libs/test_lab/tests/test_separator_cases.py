"""Dummy data and Anonymise name a wrong separator and make nothing (TL-READ-DELIM-1, D-0050)."""
import pytest

from test_lab import dummy
from test_lab.anonymiser import Anonymiser, column_names
from test_lab.reading import ReadRefused
from utils.read_note import SeparatorMisread


def _file(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


MISREAD = [("a.tsv", "id,name\ns1,a\n", "comma"), ("a.tsv", "id;name\ns1;a\n", "semicolon"), ("a.csv", "id;name\ns1;a\n", "semicolon"),
           ("a.csv", "id\tname\ns1\ta\n", "a tab"), ("a.csv", "id;name;n\ns1;a;1,5\n", "semicolon")]      # the last one also has rows of another width


@pytest.mark.parametrize("name, text, word", MISREAD)
def test_dummy_data_names_the_separator(tmp_path, name, text, word):
    with pytest.raises(dummy.DummyRefused) as refused:
        dummy.read_table(_file(tmp_path, name, text))
    said = str(refused.value)
    assert "gave 1 column" in said and word in said and "Prepare and check files" in said


@pytest.mark.parametrize("name, text, word", MISREAD)
def test_anonymise_refuses_and_writes_nothing(tmp_path, name, text, word):
    f = _file(tmp_path, name, text)
    with pytest.raises(SeparatorMisread, match=word):
        column_names(f, name)
    out = tmp_path / "out"
    out.mkdir()
    with pytest.raises(SeparatorMisread, match="Prepare and check files"):
        Anonymiser().anonymise(f, id_column=text.splitlines()[0], personal_columns=[], out_dir=out)
    assert list(out.iterdir()) == []


def test_a_comma_file_with_quoted_commas_is_right(tmp_path):
    f = _file(tmp_path, "a.csv", 'id,name\ns1,"a,b"\n')
    assert column_names(f, f.name) == ["id", "name"]
    assert dummy.read_table(f).headers == ("id", "name")


def test_one_real_column_is_used(tmp_path):
    f = _file(tmp_path, "ids.tsv", "id\ns1\n")
    assert column_names(f, f.name) == ["id"]
    anon, _ = Anonymiser().anonymise(f, id_column="id", personal_columns=[])
    assert anon.height == 1


def test_an_empty_file_is_said_to_be_empty(tmp_path):
    f = _file(tmp_path, "e.tsv", "")
    with pytest.raises(ReadRefused, match="it is empty"):
        column_names(f, f.name)


def test_rows_of_another_width_say_that_a_second_separator_is_there(tmp_path):
    f = _file(tmp_path, "b.csv", "id;a,b,c\ns1\n")
    with pytest.raises(dummy.DummyRefused, match="also holds 1 semicolon"):
        dummy.read_table(f)
    with pytest.raises(ValueError, match="also holds 1 semicolon"):
        Anonymiser().anonymise(f, id_column="b", personal_columns=[])
