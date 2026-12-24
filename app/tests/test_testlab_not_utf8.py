"""Dummy data and Anonymise read UTF-8 only: the line they show for another encoding names a way that works (D-1799). This runs that way for a latin-1 file with a Norwegian letter in a
column name and in a cell: "Prepare and check files" with latin-1 chosen, then the written copy is read by both tools.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_testlab_not_utf8.py -q
"""
import io
import zipfile

import pytest

from app.testlab import words
from app.testlab.model import PrepareModel
from test_lab import dummy
from test_lab.anonymiser import Anonymiser

LATIN = "pr\u00f8ve_id;by\nS1;Troms\u00f8\nS2;Bod\u00f8\n".encode("latin-1")


def test_the_way_the_message_names_gives_a_copy_that_both_tools_read(tmp_path):
    source = tmp_path / "town.csv"
    source.write_bytes(LATIN)
    for read in (lambda: dummy.read_table(source, separator=";"), lambda: Anonymiser().anonymise(source, id_column="pr\u00f8ve_id", personal_columns=[], out_dir=tmp_path)):
        with pytest.raises(Exception, match="cannot be read as utf-8"):
            read()
    model = PrepareModel(tmp_path / "scratch", clock=lambda: "2026-01-01T00:00:00")
    model.add_path(source)
    model.set_format("town.csv", "latin-1", ";")
    model.read_files()
    model.set_id("town.csv", "pr\u00f8ve_id")
    model.check()
    model.write()
    with zipfile.ZipFile(io.BytesIO(model.zip_bytes())) as zf:
        (name,) = [n for n in zf.namelist() if n.startswith("town")]
        copy = tmp_path / name
        copy.write_bytes(zf.read(name))
    assert copy.read_bytes().decode("utf-8") == "pr\u00f8ve_id\tby\nS1\tTroms\u00f8\nS2\tBod\u00f8\n"
    assert dummy.read_table(copy).headers == ("pr\u00f8ve_id", "by")
    out = tmp_path / "anon"
    out.mkdir()
    anonymised, _mapping = Anonymiser().anonymise(copy, id_column="pr\u00f8ve_id", personal_columns=[], out_dir=out)
    assert anonymised.columns == ["anon_pr\u00f8ve_id", "by"] and anonymised["by"].to_list() == ["Troms\u00f8", "Bod\u00f8"]
    assert words.ENTRY in words.NOT_UTF8 and "unzip" in words.NOT_UTF8      # the copies come as a zip
