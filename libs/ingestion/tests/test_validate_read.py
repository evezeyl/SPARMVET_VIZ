"""validate_read: a damaged file fails as IngestionError (table, file, tip) at the read; anything that is not a content error is a bug and passes through.

Run: PYTHONPATH=... ./.venv/bin/python -m pytest libs/ingestion/tests/test_validate_read.py -q
"""
import polars as pl
import pytest

from ingestion.ingestor import validate_read
from utils.errors import IngestionError


def _scan(tmp_path, content: bytes):
    path = tmp_path / "t.tsv"
    path.write_bytes(content)
    return pl.scan_csv(path, separator="\t", infer_schema=False)


def test_a_readable_file_passes(tmp_path):
    validate_read(_scan(tmp_path, b"a\tb\n1\t2\n"), "T", "t.tsv")


@pytest.mark.parametrize("content", [b"a\tb\n1\t2\n3\t4\t5\n", b'a\n"x\ny\n', b"a\nx\xff\n"], ids=["ragged", "open quote", "not utf-8"])
def test_a_damaged_file_is_an_ingestion_error_naming_table_and_file(tmp_path, content):
    with pytest.raises(IngestionError) as raised:
        validate_read(_scan(tmp_path, content), "T", "t.tsv")
    assert "'T'" in raised.value.message and "t.tsv" in raised.value.message and raised.value.tip
    assert isinstance(raised.value.__cause__, pl.exceptions.ComputeError)


def test_an_error_that_is_not_a_file_content_error_is_not_hidden(tmp_path):
    lf = _scan(tmp_path, b"a\n1\n").select(pl.col("missing_column"))
    with pytest.raises(pl.exceptions.ColumnNotFoundError):
        validate_read(lf, "T", "t.tsv")


def test_a_missing_file_is_an_ingestion_error_naming_table_and_file(tmp_path):
    lf = pl.scan_csv(tmp_path / "gone.tsv", separator="\t", infer_schema=False)
    with pytest.raises(IngestionError) as raised:
        validate_read(lf, "T", "gone.tsv")
    assert "'T'" in raised.value.message and "gone.tsv" in raised.value.message and raised.value.tip


# -- a row with FEWER fields than the header is refused as a damaged file, like a row with too many (D-0965) ------------

def _check(tmp_path, content: bytes, name="t.tsv"):
    path = tmp_path / name
    path.write_bytes(content)
    lf = pl.scan_csv(path, separator="\t", infer_schema=False)
    validate_read(lf, "T", name, path=path)


def test_a_short_row_is_refused_with_table_file_and_line(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _check(tmp_path, b"a\tb\tc\n1\t2\t3\n4\t5\n6\t7\t8\n")
    message = raised.value.message
    assert "'T'" in message and "t.tsv" in message and "line 3" in message and "fewer" in message
    assert raised.value.tip


def test_a_short_row_with_windows_line_ends_is_refused_on_its_line(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _check(tmp_path, b"a\tb\tc\r\n1\t2\t3\r\n4\t5\t6\r\n7\t8\r\n")
    assert "line 4" in raised.value.message


def test_a_short_row_after_a_quoted_field_with_a_newline_names_the_line_it_starts_on(tmp_path):
    with pytest.raises(IngestionError) as raised:
        _check(tmp_path, b'a\tb\n"x\ny"\t2\nonly\n')
    assert "line 4" in raised.value.message


def test_a_second_blank_line_at_the_end_is_refused_with_its_line(tmp_path):
    """D-1486: it was accepted before; Polars reads it as a row of missing values."""
    with pytest.raises(IngestionError) as raised:
        _check(tmp_path, b"a\tb\tc\n1\t2\t3\n\n")
    assert "line 3" in raised.value.message


@pytest.mark.parametrize("content", [
    b"a\tb\tc\n1\t2\t3\n",                        # plain
    b"a\tb\tc\n1\t2\t3",                          # no final newline
    b"a\tb\tc\r\n1\t2\t3\r\n",                    # Windows line ends
    b"a\tb\tc\n1\t\t\n\t\t\n",                    # empty last columns, tabs kept: same number of fields
    b'a\tb\n"x\ty"\t2\n',                         # a quoted field holds the separator
    b'a\tb\n"x\ny"\t2\n',                         # a quoted field holds a newline
    b'a\tb\n"x ""q"" y"\t2\n',                    # doubled quotes
], ids=["plain", "no final newline", "crlf", "empty last columns", "quoted tab", "quoted newline", "doubled quotes"])
def test_a_file_with_every_row_complete_is_accepted(tmp_path, content):
    _check(tmp_path, content)


def test_a_parquet_file_has_no_rows_to_check(tmp_path):
    path = tmp_path / "t.parquet"
    pl.DataFrame({"a": ["1"], "b": [None]}).write_parquet(path)
    validate_read(pl.scan_parquet(path), "T", "t.parquet", path=path)
