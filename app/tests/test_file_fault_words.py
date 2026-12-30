"""A refused data file says what to correct in the file (D-0763), at the upload check and at the data check of a recipe; accept and refuse are unchanged.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_file_fault_words.py -q
"""
import pytest

from app.shared.file_check import check_file
from ingestion import file_faults
from ingestion.ingestor import ingest, ingest_file, validate_read
from utils import size_limits
from utils.errors import IngestionError
from utils import text_encoding
from utils.text_encoding import bare_carriage_return_line

SCHEMA = {
    "source": {"type": "local_tsv"}, "null_values": [], "strip": False,
    "input_fields": {"sample_id": {"type": "String"}, "value": {"type": "Float64"}},
}
TEXT = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False,
        "input_fields": {"sample_id": {"type": "String"}, "note": {"type": "String"}}}
DATED = {**SCHEMA, "input_fields": {"sample_id": {"type": "String"}, "day": {"type": "Date", "format": "%d/%m/%Y"}}}


def make(tmp_path, content, name="D.tsv"):
    path = tmp_path / name
    path.write_bytes(content.encode() if isinstance(content, str) else content)
    return path


def upload(tmp_path, content, schema=SCHEMA, name="D.tsv"):
    """What the Data Import panel says: the check of HOME's upload (and TEST_LAB's)."""
    return check_file(make(tmp_path, content, name), name, {"D": schema}).error


def opening(tmp_path, content, schema=SCHEMA):
    """What the data check of a recipe says: the read of `ingest` and the one full read."""
    path = make(tmp_path, content)
    with pytest.raises(IngestionError) as raised:
        validate_read(ingest(path, "D", schema), "D", path.name, path=path)
    return raised.value.message


BOTH = pytest.mark.parametrize("told", [upload, opening], ids=["upload", "opening"])


@BOTH
@pytest.mark.parametrize("header,words", [
    ("value ", ["'value '", "a space at the end"]),
    ("  value", ["spaces at the start"]),
    ("value   ", ["spaces at the end"]),
    ("Value", ["'Value'", "capital letters"]),
    ("value\u200b", ["value<U+200B>", "cannot be seen"]),
    ("val\u00adue", ["val<U+00AD>ue"]),
])
def test_a_nearly_right_header_is_named_as_it_stands_with_what_differs(tmp_path, told, header, words):
    message = told(tmp_path, f"sample_id\t{header}\ns1\t1\n")
    assert "for the wanted 'value'" in message
    for word in words:
        assert word in message


@BOTH
def test_two_nearly_right_headers_are_both_named(tmp_path, told):
    message = told(tmp_path, "sample_id  \t Value\ns1\t1\n")
    assert "for the wanted 'sample_id'" in message and "for the wanted 'value'" in message


def test_another_name_is_not_offered_as_nearly_right(tmp_path):
    assert "for the wanted" not in upload(tmp_path, "sample_id\tamount\ns1\t1\n")


@BOTH
@pytest.mark.parametrize("above", ["My report\nmade by Jane Doe\n", "My report\t\t\n\t\t\n", "a title\n"])
def test_title_lines_above_the_column_names_are_told_with_the_line(tmp_path, told, above):
    line = above.count("\n") + 1
    message = told(tmp_path, f"{above}sample_id\tvalue\ns1\t1\n")
    assert f"the column names stand in line {line}" in message and "more fields" not in message


def test_the_way_out_of_title_lines_is_to_look_at_them_not_to_remove_or_respell(tmp_path):
    error = upload(tmp_path, "a title\nsample_id\tvalue\ns1\t1\n")
    assert "Look at the lines above line 2" in error and "Remove" not in error and "spelled exactly" not in error


def test_a_wrong_header_line_is_not_taken_for_a_title_when_the_names_come_again(tmp_path):
    error = upload(tmp_path, "sample_id\tamount\ns1\t1\nsample_id\tvalue\ns2\t2\n")
    assert "stand in line" not in error and "not found" in error


@BOTH
@pytest.mark.parametrize("mark,word", [(";", "semicolons"), (",", "commas")])
def test_another_separator_in_a_tsv_is_named(tmp_path, told, mark, word):
    message = told(tmp_path, f"sample_id{mark}value\ns1{mark}1\n")
    assert f"separated by {word}, not by tabs" in message


def test_semicolons_in_a_csv_are_named_and_another_csv_is_only_called_a_csv(tmp_path):
    assert "separated by semicolons" in upload(tmp_path, "sample_id;value\ns1;1\n", name="D.csv")
    commas = upload(tmp_path, "sample_id,value\ns1,1\n", name="D.csv")
    assert "is a .csv file." in commas and "comma" not in commas and "semicolons" not in commas


@BOTH
def test_a_bare_carriage_return_names_the_mixed_line_ends_and_its_line(tmp_path, told):
    message = told(tmp_path, b"sample_id\tvalue\ns1\t1\ns2\t30\rs3\t4\ns4\t5\n")
    assert "line ends of the file are mixed: line 3" in message


def test_a_bare_carriage_return_is_named_when_the_reader_fails_on_the_widths(tmp_path):
    message = opening(tmp_path, b"sample_id\tnote\ns1\ta\ns2\tb\rs3\tc\ns4\n", TEXT)
    assert "fewer fields" in message and "line ends of the file are mixed" in message


@pytest.mark.parametrize("content,line", [
    (b"a\tb\nc\td\n", None), (b"a\tb\r\nc\td\n", None), (b'a\tb\n"x\ry"\td\n', None), (b"a\tb\rc\td\r", None),
    (b"a\tb\nc\td\r", 2), (b"a\rb\nc\td\n", 1), (b"a\nb\nc\r\r\n", 3),
])
def test_only_a_carriage_return_on_its_own_counts(tmp_path, content, line):
    assert bare_carriage_return_line(make(tmp_path, content)) == line


def test_windows_and_usual_line_ends_mixed_are_read_rightly(tmp_path):
    got = ingest_file(make(tmp_path, b"sample_id\tvalue\r\ns1\t1\ns2\t2\r\n"), "D", SCHEMA).collect()
    assert got.rows() == [("s1", 1.0), ("s2", 2.0)]


@BOTH
@pytest.mark.parametrize("value", ["0,5", "<0.5", ">32", "12%", "1,024"])
def test_a_refused_number_names_line_column_and_value(tmp_path, told, value):
    message = told(tmp_path, f"sample_id\tvalue\ns1\t1\ns2\t{value}\n")
    assert f"line 3, column 'value': '{value}'" in message
    assert ("HOME reads a dot as the decimal mark" in message) == ("," in value)


def test_the_line_of_a_refused_value_counts_the_lines_of_a_quoted_cell(tmp_path):
    schema = {**SCHEMA, "input_fields": {**TEXT["input_fields"], "value": {"type": "Float64"}}}
    message = upload(tmp_path, 'sample_id\tnote\tvalue\ns1\t"two\nlines"\t1\ns2\tb\tx\n', schema)
    assert "line 4, column 'value': 'x'" in message


def test_a_stripped_value_and_a_renamed_header_are_still_found(tmp_path):
    schema = {**SCHEMA, "strip": True, "input_fields": {"sample_id": {"type": "String"},
                                                          "value": {"type": "Float64", "original_name": "The value"}}}
    message = upload(tmp_path, "sample_id\tThe value\ns1\t 0,5 \n", schema)
    assert "line 2, column 'The value': '0,5'" in message


def test_a_comma_in_a_date_column_says_nothing_about_the_decimal_mark(tmp_path):
    error = upload(tmp_path, "sample_id\tday\ns1\t1,5\n", DATED)
    assert "line 2" in error and "decimal mark" not in error


@BOTH
def test_an_impossible_date_is_refused_with_line_and_value(tmp_path, told):
    message = told(tmp_path, "sample_id\tday\ns1\t01/02/2025\ns2\t31/02/2025\n", DATED)
    assert "line 3, column 'day': '31/02/2025'" in message


def test_columns_in_another_order_give_the_same_values(tmp_path):
    one = ingest_file(make(tmp_path, "sample_id\tvalue\ns1\t1\ns2\t2\n", "a.tsv"), "D", SCHEMA).collect()
    other = ingest_file(make(tmp_path, "value\tsample_id\n1\ts1\n2\ts2\n", "b.tsv"), "D", SCHEMA).collect()
    assert other.select(one.columns).equals(one) and other["value"].to_list() == [1.0, 2.0]


@pytest.mark.parametrize("content", ["sample_id\tvalue\t\ns1\t1\tx\n", "sample_id\t\tvalue\t\ns1\ta\t1\tb\n"], ids=["one", "two"])
def test_empty_headers_of_extra_columns_are_accepted_and_not_imported(tmp_path, content):
    assert upload(tmp_path, content) == ""
    got = ingest_file(make(tmp_path, content), "D", SCHEMA).collect()
    assert got.rows() == [("s1", 1.0)] and got.columns == ["sample_id", "value"]


def test_an_empty_declared_header_is_refused_as_missing(tmp_path):
    assert "not found" in upload(tmp_path, "sample_id\t\ns1\t1\n")


def test_a_file_with_the_header_only_is_accepted_at_an_upload(tmp_path):
    assert upload(tmp_path, "sample_id\tvalue\n") == ""
    assert ingest_file(make(tmp_path, "sample_id\tvalue\n"), "D", SCHEMA).collect().height == 0


# A hint is given only when it is sure: following a wrong one can spoil a file.

ONE = {**SCHEMA, "input_fields": {"value": {"type": "Float64"}}}
ONE_TEXT = {**SCHEMA, "input_fields": {"note": {"type": "String"}}}


@BOTH
@pytest.mark.parametrize("content,schema", [
    ("id\tamount\ns1\t1\nsample_id\tvalue\n", SCHEMA),          # a row of data holds the names
    ("amount\tkind\n1\tvalue\n2\tx\n", ONE),                    # one wanted name, and a cell equals it
    ("comment\tcolumn\nx\tnote\n", ONE_TEXT),
    ("Report\tJane Doe\nsample_id\tvalue\ns1\t1\n", SCHEMA),     # a line above with two filled cells may be the header
    ("a title\nvalue\ns1\n", ONE),                              # the line of the name has one filled cell
], ids=["data-row", "data-cell", "data-text", "two-cells-above", "one-cell-line"])
def test_no_line_is_named_when_the_lines_above_may_be_the_table(tmp_path, told, content, schema):
    message = told(tmp_path, content, schema)
    assert "stand in line" not in message and "not found" in message


@BOTH
@pytest.mark.parametrize("content,schema", [
    ("other\tcomment;value\na\t1\n", ONE),
    ("sample\tMIC, value\na\t1\n", ONE),
    ("other\tsample_id;value\na\t1\n", SCHEMA),
    ("MIC, value\n1\n", ONE),
    ("sample_id;value\tother\na\t1\n", SCHEMA),
], ids=["semicolon-in-header", "comma-in-header", "all-names-in-one-header", "one-column", "names-in-the-first-column"])
def test_no_separator_is_named_for_a_file_that_may_be_tab_separated(tmp_path, told, content, schema):
    message = told(tmp_path, content, schema)
    assert "separated by" not in message and "not found" in message


def test_a_separator_is_named_when_empty_tabs_end_the_line(tmp_path):
    assert "separated by semicolons" in upload(tmp_path, "sample_id;value\t\t\ns1;1\t\t\n")


@BOTH
@pytest.mark.parametrize("value", ["0,5", "1,024", "1,024,000", "1.024,5"])
def test_a_comma_in_a_number_never_leads_to_writing_a_dot_in_its_place(tmp_path, told, value):
    message = told(tmp_path, f"sample_id\tvalue\ns1\t{value}\n")
    assert f"'{value}'" in message
    assert "The comma is what cannot be read" in message and "a thousand is written 1024, without any mark" in message
    assert "not a comma" not in message and "1.024," not in message.replace(value, "") and "1.024 " not in message


def test_a_comma_in_a_word_says_nothing_about_the_decimal_mark(tmp_path):
    assert "decimal mark" not in upload(tmp_path, "sample_id\tvalue\ns1\tno, never\n")


def test_a_long_cell_is_cut_with_its_full_length(tmp_path):
    cell = "q" * 10_000
    message = upload(tmp_path, f"sample_id\tvalue\ns1\t{cell}\n")
    assert f"column 'value': '{'q' * 80}... (10000 characters)'" in message


def test_a_long_header_is_cut_with_its_full_length(tmp_path):
    header = "value" + "\u200b" * 3000
    message = upload(tmp_path, f"sample_id\t{header}\ns1\t1\n")
    hint = message[message.index("The file has the header"):]
    assert "... (3005 characters)' for the wanted 'value'" in hint and len(hint.split("for the wanted")[0]) < 800


def test_long_wanted_names_are_cut_in_the_layout_refusal(tmp_path):
    long = "w" * 200
    schema = {**SCHEMA, "input_fields": {"sample_id": {"type": "String"}, long: {"type": "String"}}}
    message = upload(tmp_path, f"a title\nsample_id\t{long}\ns1\tx\n", schema)
    assert "w" * 80 + "... (200 characters)" in message and long not in message


def test_two_spaces_against_one_are_named_as_that(tmp_path):
    schema = {**SCHEMA, "input_fields": {"sample_id": {"type": "String"}, "value": {"type": "Float64", "original_name": "The  value"}}}
    message = upload(tmp_path, "sample_id\tThe value\ns1\t1\n", schema)
    assert "the number of spaces between two words (1 in the file, 2 in the wanted name)" in message
    assert "cannot be seen" not in message


@pytest.mark.parametrize("content,walked", [(b"a\tb\nc\td\n", False), (b"a\tb\r\nc\td\r\n", False), (b"a\tb\nc\t\rd\n", True)], ids=["lf", "crlf", "lone"])
def test_a_file_without_a_lone_carriage_return_is_not_walked_for_its_quotes(tmp_path, monkeypatch, content, walked):
    reads, real = [], text_encoding._marks_outside_quotes
    monkeypatch.setattr(text_encoding, "_marks_outside_quotes", lambda path: reads.append(path) or real(path))
    bare_carriage_return_line(make(tmp_path, content))
    assert bool(reads) == walked


@pytest.mark.parametrize("content,line", [(b"a\n\r\nb\n", None), (b"ab\r\ncd\r\n", None), (b"ab\r\rcd\n", 1), (b"abc\nd\r", 2)])
def test_a_carriage_return_at_the_edge_of_a_block_is_judged_right(tmp_path, monkeypatch, content, line):
    monkeypatch.setattr(text_encoding, "CHUNK", 3)
    assert bare_carriage_return_line(make(tmp_path, content)) == line


def test_the_layout_is_read_from_a_bounded_head(tmp_path, monkeypatch):
    path = make(tmp_path, "a title\n" * 3 + "sample_id\tvalue\n")
    monkeypatch.setattr(file_faults, "HEAD_CHARS", 8)
    assert file_faults.title_line_fault(path, ["sample_id", "value"]) is None
    assert file_faults._head(make(tmp_path, "x" * 100, "long.tsv")) == []


def test_a_csv_that_is_too_large_to_be_read_is_not_looked_into(tmp_path, monkeypatch):
    looked = []
    monkeypatch.setattr("app.shared.file_check.separator_of", lambda *a: looked.append(a))
    with size_limits.using(max_data_file_mb=1):
        error = upload(tmp_path, "sample_id;value\n" + "s1;1\n" * 300_000, name="D.csv")
    assert not looked and "is a .csv file." in error


@BOTH
@pytest.mark.parametrize("above", ["# columns;sample_id;value", "Run of Jane Doe, sample_id, value"], ids=["semicolons", "commas"])
def test_a_line_that_lists_the_names_above_a_tab_header_is_a_title_line_not_a_separator(tmp_path, told, above):
    message = told(tmp_path, f"{above}\nsample_id\tvalue\ns1\t1\n")
    assert "separated by" not in message and "the column names stand in line 2" in message
