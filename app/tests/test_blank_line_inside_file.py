"""A blank line INSIDE a tab-separated data file is refused with one plain message, the same one on every surface; it is never read as a row of missing values.

Polars reads a blank line between two rows as a row of missing values, which changes counts, means and joins without a word (no silent error). The refusal
lives in `ingestion.ingestor.check_row_widths`; HOME's Data Import (`check_file`), the recipe's data check (`app.shared.build.read_plain`), BLUEPRINT's
scaffold (`read_tables`) and the ingestion's own `ingest_file` all reach it, so each is tested once with the same cases and the same words.
A table with ONE column keeps its old behaviour (an empty line is the only way to write a missing value there): an OPEN CHOICE, tested as unchanged.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blank_line_inside_file.py -q
"""
import pytest

from app.blueprint.scaffold import ScaffoldRefused, read_tables
from app.shared.build import ReadMemo, SourceFile, read_plain
from app.shared.file_check import check_file
from ingestion.ingestor import check_row_widths, ingest_file
from utils.errors import IngestionError

SCHEMA2 = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False,
           "input_fields": {"a": {"original_name": "a", "type": "String"}, "b": {"original_name": "b", "type": "String"}}}
SCHEMA1 = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False, "input_fields": {"a": {"original_name": "a", "type": "String"}}}

# (content, the line named) -- every one is refused
REFUSED = {
    "after_header": (b"a\tb\n\n1\t2\n", 2),
    "between_rows": (b"a\tb\n1\t2\n\n3\t4\n", 3),
    "several_name_the_first": (b"a\tb\n1\t2\n\n\n\n3\t4\n", 3),
    "windows_line_ends": (b"a\tb\r\n1\t2\r\n\r\n3\t4\r\n", 3),
    "windows_after_header": (b"a\tb\r\n\r\n1\t2\r\n", 2),
}
# every one is valid and gives these rows
VALID = {
    "first_line_blank_is_skipped_by_polars": (b"\na\tb\n1\t2\n", [("1", "2")]),
    "one_trailing_line_end": (b"a\tb\n1\t2\n", [("1", "2")]),
    "no_trailing_line_end": (b"a\tb\n1\t2", [("1", "2")]),
    "tabs_only_is_a_full_row_of_empty_values": (b"a\tb\n1\t2\n\t\n3\t4\n", [("1", "2"), ("", ""), ("3", "4")]),
    "blank_lines_inside_a_quoted_field": (b'a\tb\n1\t"x\n\ny"\n3\t4\n', [("1", "x\n\ny"), ("3", "4")]),
}


def _write(tmp_path, content):
    path = tmp_path / "data.tsv"
    path.write_bytes(content)
    return path


@pytest.mark.parametrize("name", REFUSED)
def test_a_blank_line_inside_the_file_is_refused_naming_table_file_and_line(tmp_path, name):
    content, line = REFUSED[name]
    with pytest.raises(IngestionError) as raised:
        ingest_file(_write(tmp_path, content), "T", SCHEMA2)
    message = raised.value.message
    assert "'T'" in message and "data.tsv" in message and f"line {line} is empty" in message and "blank line inside the table" in message
    assert raised.value.tip and "does not drop it" in raised.value.tip


@pytest.mark.parametrize("name", VALID)
def test_valid_files_with_look_alike_lines_stay_valid(tmp_path, name):
    content, rows = VALID[name]
    assert ingest_file(_write(tmp_path, content), "T", SCHEMA2).collect().rows() == rows


def test_a_line_of_spaces_only_is_refused_as_a_short_row(tmp_path):
    with pytest.raises(IngestionError) as raised:
        ingest_file(_write(tmp_path, b"a\tb\n1\t2\n  \n3\t4\n"), "T", SCHEMA2)
    assert "fewer fields than the header" in raised.value.message and "line 3" in raised.value.message


def test_blank_lines_at_the_end_keep_their_own_message(tmp_path):
    with pytest.raises(IngestionError) as raised:
        ingest_file(_write(tmp_path, b"a\tb\n1\t2\n\n\n"), "T", SCHEMA2)
    assert "ends with a blank line" in raised.value.message and "line 3" in raised.value.message


def test_a_header_with_nothing_after_it_stays_a_valid_empty_table(tmp_path):
    assert ingest_file(_write(tmp_path, b"a\tb\n"), "T", SCHEMA2).collect().rows() == []


def test_a_table_with_one_column_keeps_its_blank_lines_as_empty_cells(tmp_path):
    """OPEN CHOICE (reported): with one column an empty line is the only way to write an empty cell, so it is read as one."""
    content = _write(tmp_path, b"a\n1\n\n3\n")
    assert ingest_file(content, "T", SCHEMA1).collect().rows() == [("1",), ("",), ("3",)]
    assert ingest_file(content, "T", {**SCHEMA1, "null_values": [""]}).collect().rows() == [("1",), (None,), ("3",)]      # D-1855: no value only where the recipe says so
    with pytest.raises(IngestionError):                       # the end-of-file rule of before is unchanged too
        ingest_file(_write(tmp_path, b"a\n1\n\n\n"), "T", SCHEMA1)


def test_a_parquet_file_is_not_checked(tmp_path):
    path = tmp_path / "x.parquet"
    path.write_bytes(b"not text")
    check_row_widths(path, "T", "x.parquet")


@pytest.mark.parametrize("name", REFUSED)
def test_every_surface_says_the_same_words(tmp_path, name):
    """HOME's Data Import (check_file), the recipe's data check (read_plain, under read_table), BLUEPRINT's scaffold (read_tables) and ingest_file."""
    content, line = REFUSED[name]
    path = _write(tmp_path, content)
    with pytest.raises(IngestionError) as library:
        ingest_file(path, "data", SCHEMA2)
    home = check_file(path, "data.tsv", {"data": SCHEMA2})
    assert not home.ok and home.error and library.value.message in home.error
    with pytest.raises(IngestionError) as data_check:
        read_plain(SourceFile(path, "data.tsv"), "data", SCHEMA2, ReadMemo())
    assert library.value.message in data_check.value.message
    with pytest.raises(ScaffoldRefused) as scaffold:
        read_tables([path])
    assert scaffold.value.reason == home.error and f"line {line} is empty" in scaffold.value.reason
