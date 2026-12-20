"""A cut or ragged data file is refused with a plain message that names the file and the line (FOR_EVE 249.7); a blank last line is not a row.

Goes through `ingest_file` (the read HOME's Data Import and `check_file` use). Run:
PYTHONPATH=. ./.venv/bin/python -m pytest libs/ingestion/tests/test_cut_and_ragged_files.py -q
"""
import pytest

from ingestion.ingestor import ingest_file
from utils.errors import IngestionError

SCHEMA = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False,
          "input_fields": {"a": {"original_name": "a", "type": "String"}, "b": {"original_name": "b", "type": "String"},
                           "c": {"original_name": "c", "type": "String"}}}


def _read(tmp_path, content: bytes):
    path = tmp_path / "data.tsv"
    path.write_bytes(content)
    return ingest_file(path, "T", SCHEMA).collect()


def test_a_last_line_cut_with_fewer_fields_is_refused_naming_the_line(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _read(tmp_path, b"a\tb\tc\n1\t2\t3\n4\t5\t6\n7\t8")
    assert "data.tsv" in raised.value.message and "line 4" in raised.value.message and raised.value.tip


def test_a_ragged_middle_line_with_fewer_fields_is_refused_naming_the_line(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _read(tmp_path, b"a\tb\tc\n1\t2\t3\n4\t5\n6\t7\t8\n")
    assert "data.tsv" in raised.value.message and "line 3" in raised.value.message


def test_a_middle_line_with_more_fields_is_refused_naming_the_line(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _read(tmp_path, b"a\tb\tc\n1\t2\t3\n4\t5\t6\t7\n8\t9\t10\n")
    assert "data.tsv" in raised.value.message and "line 3" in raised.value.message


BASE = b"a\tb\tc\n1\t2\t3\n4\t5\t6"


def test_a_trailing_newline_is_not_a_row(tmp_path):
    assert _read(tmp_path, BASE + b"\n").rows() == _read(tmp_path, BASE).rows() == [("1", "2", "3"), ("4", "5", "6")]


def test_an_extra_blank_last_line_is_refused_naming_the_line(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _read(tmp_path, BASE + b"\n\n")
    assert "data.tsv" in raised.value.message and "line 4" in raised.value.message and raised.value.tip


def test_several_blank_last_lines_name_the_first_one(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _read(tmp_path, BASE + b"\n\n\n\n")
    assert "line 4" in raised.value.message


def test_a_blank_line_between_rows_is_refused_naming_the_line(tmp_path):
    """Polars reads it as a row of missing values; a blank line is not a row, so the file is refused (it was read silently before)."""
    with pytest.raises(IngestionError) as raised:
        _read(tmp_path, b"a\tb\tc\n1\t2\t3\n\n4\t5\t6\n")
    assert "data.tsv" in raised.value.message and "blank line inside the table" in raised.value.message and "line 3" in raised.value.message and raised.value.tip


def test_an_extra_blank_last_line_is_refused_through_check_file(tmp_path):
    from app.shared.file_check import check_file
    path = tmp_path / "data.tsv"
    path.write_bytes(BASE + b"\n\n")
    verdict = check_file(path, "data.tsv", {"T": SCHEMA})
    assert verdict.error and "line 4" in verdict.error and "data.tsv" in verdict.error


def test_the_same_refusals_reach_home_through_check_file(tmp_path):
    from app.shared.file_check import check_file
    path = tmp_path / "data.tsv"
    path.write_bytes(b"a\tb\tc\n1\t2\t3\n4\t5")
    verdict = check_file(path, "data.tsv", {"T": SCHEMA})
    assert verdict.error and "line 3" in verdict.error and "data.tsv" in verdict.error


def test_two_blank_last_lines_with_windows_line_ends_are_refused_naming_the_line(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _read(tmp_path, b"a\tb\tc\r\n1\t2\t3\r\n\r\n\r\n")
    assert "data.tsv" in raised.value.message and "line 3" in raised.value.message and raised.value.tip


def test_one_trailing_windows_line_end_is_not_a_row(tmp_path):
    assert _read(tmp_path, b"a\tb\tc\r\n1\t2\t3\r\n").rows() == [("1", "2", "3")]


def test_a_header_followed_by_two_blank_lines_is_refused_naming_the_line(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _read(tmp_path, b"a\tb\tc\n\n\n")
    assert "line 2" in raised.value.message
    assert _read(tmp_path, b"a\tb\tc\n").rows() == []              # the header alone stays a valid, empty table
