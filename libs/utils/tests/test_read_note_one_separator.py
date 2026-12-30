"""A reader that makes a file from what it read refuses when the app cannot be sure how the file is separated (TL-READ-DELIM-1, D-0050).

# @deps
# consumes: libs/utils/src/utils/read_note.py (require_columns, columns_by)
# @end_deps
"""
import pytest

from utils.read_note import NAME_THE_SEPARATOR_ON_THE_COMMAND_LINE, SeparatorMisread, columns_by, require_columns


def _file(tmp_path, text, name="a.tsv", encoding="utf-8"):
    p = tmp_path / name
    p.write_bytes(text.encode(encoding))
    return p


@pytest.mark.parametrize("text, used, other, expected", [
    ("a;b\n1;2\n3;4\n", ",", ";", 2),
    ("a;b;c\r\n1;2;3\r\n", ",", ";", 3),
    ("a;b\r1;2\r", ",", ";", 2),                              # CR line ends
    ("a;b\n\n;\n1;2\n", ",", ";", 2),                         # lines with nothing but separators are not counted
    ("a;b\n1;2\n3\n", ",", ";", 0),                           # one line differs
    ("a;b\n1;2;3\n", ",", ";", 0),
    ("a;b\n", ",", ";", 0),                                   # nothing under the header to compare
    ("", ",", ";", 0),
    ("abc\n1;2\n", ",", ";", 0),                              # the header is not split
    ('"a;b"\n1;2\n', ",", ";", 0),                            # a quoted name is never split
    ('id\t"city, country"\nS1\tOslo, Norway\n', "\t", ",", 0),
    ('a;b\n"x\ny";2\n', ",", ";", 2),                         # a quoted line break stays in its line
    ('id 5";name;dob\n1;2;3\n', "\t", ";", 3),                # a quote inside a name opens nothing
    ('a;b\n"x;2\n', ",", ";", 2),                             # a quote never closed: the signs are counted as they stand
    ("id  name   dob\nS1  Jane    1990\n", "\t", " ", 3),     # a run of spaces counts once
    (" id name \n S1 x\n", "\t", " ", 2),                     # spaces at the ends are no columns
])
def test_columns_by(text, used, other, expected):
    assert columns_by(text, used, other) == expected


REFUSED = [
    ("a.csv", "lab, no;id\n1,5;ID77\n", 2, ",", "a semicolon splits every line into 2 columns"),
    ("a.csv", "id;name;weight, kg\nID77;Jane Doe;1,5\n", 2, ",", "a semicolon splits every line into 3 columns"),
    ("a.csv", "id\tname, full\nS1\tDoe, Jane\n", 2, ",", "a tab splits every line into 2 columns"),
    ("a.tsv", "id|name|dob\nID77|Jane|1990\n", 1, "\t", "a vertical bar splits every line into 3 columns"),
    ("a.tsv", "id name dob\nID77 Jane 1990\n", 1, "\t", "a space splits every line into 3 columns"),
    ("a.tsv", 'id 5";name;dob\nS1;Jane;1990\n', 1, "\t", "a semicolon splits every line into 3 columns"),
    ("a.tsv", "Sample, name\nS1\n", 1, "\t", "holds 1 comma"),
    ("a.tsv", "id;name\n", 1, "\t", "holds 1 semicolon"),     # header only: as before
]


@pytest.mark.parametrize("name, text, columns, used, said", REFUSED)
def test_refused(tmp_path, name, text, columns, used, said):
    with pytest.raises(SeparatorMisread) as refused:
        require_columns(_file(tmp_path, text, name), columns, file_name="mine" + name[1:], separator=used, way_out="Do this.")
    words = str(refused.value)
    assert said in words and words.startswith("'mine" + name[1:]) and "double quotes" in words


@pytest.mark.parametrize("text, columns, used", [
    ("id\tnote\nS1\ta, b; c | d\nS2\tx, y; z | w\n", 2, "\t"),                  # free text in a tab file
    ("id\tcity, country\nS1\tOslo, Norway\nS2\tunknown\n", 2, "\t"),            # one line without the sign
    ('id\t"city, country"\nS1\tOslo, Norway\n', 2, "\t"),                       # the name in double quotes: the way out
    ("sample id\tcollection date\nS 1\t12 May\n", 2, "\t"),                     # spaces are not looked for with two columns or more
    ("sample id\nS001\nS002\n", 1, "\t"),
    ("sample id\n", 1, "\t"),
    ('"Sample, name"\nNO, 2020\n', 1, "\t"),
    ('"full name"\nJane Doe\n', 1, "\t"),
    ('"a|b"\nx|y\n', 1, "\t"),
    ("id\nS1\n", 1, "\t"),
    ("id, name\n", 2, ","),
])
def test_passes(tmp_path, text, columns, used):
    require_columns(_file(tmp_path, text), columns, separator=used)


def test_the_way_out_of_a_bar_or_a_space_is_to_save_with_tabs(tmp_path):
    with pytest.raises(SeparatorMisread) as refused:
        require_columns(_file(tmp_path, "id|name\nS1|x\n"), 1, way_out=NAME_THE_SEPARATOR_ON_THE_COMMAND_LINE)
    assert "Save the file with tabs" in str(refused.value) and "--separator" not in str(refused.value)


def test_utf16_is_read_with_its_encoding(tmp_path):
    f = _file(tmp_path, "a;b\n1;2\n", "a.csv", "utf-16")
    with pytest.raises(SeparatorMisread, match="semicolon"):
        require_columns(f, 1, separator=",", encoding="utf-16")


def test_a_one_column_file_with_cr_line_ends_is_judged_by_its_header_alone(tmp_path):
    require_columns(_file(tmp_path, "id\rx,y\r"), 1)


@pytest.mark.parametrize("way_out", ["Do this.", NAME_THE_SEPARATOR_ON_THE_COMMAND_LINE])
def test_two_or_more_columns_get_the_quoted_name_first_and_the_way_out_only_if_the_separator_is_wrong(tmp_path, way_out):
    """A right file would be refused again after naming the same separator: so quoting comes first and the way out is said for a wrong separator only."""
    with pytest.raises(SeparatorMisread) as refused:
        require_columns(_file(tmp_path, "id\tcity, country\nS1\tOslo, Norway\n"), 2, way_out=way_out)
    words = str(refused.value)
    assert words.index("double quotes") < words.index("If a tab is not what separates the columns") < words.index(way_out)
