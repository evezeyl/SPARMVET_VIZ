"""Dummy data never reads a comma file as one column silently (TL-READ-DELIM-1, the successor of the check of the removed older generator)."""
import pytest

from test_lab import dummy


def test_a_comma_file_named_tsv_is_refused_with_the_separator(tmp_path):
    path = tmp_path / "amr.tsv"
    path.write_text("sample_id,gene\ns1,a\ns2,b\n", encoding="utf-8")
    with pytest.raises(dummy.DummyRefused, match="comma"):
        dummy.read_table(path)


def test_a_real_one_column_file_still_reads(tmp_path):
    path = tmp_path / "ids.tsv"
    path.write_text("sample_id\ns1\ns2\n", encoding="utf-8")
    assert dummy.read_table(path).headers == ("sample_id",)
