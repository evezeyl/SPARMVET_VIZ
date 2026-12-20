"""The read note: the separator used, the columns got, a caution on one column (TL-READ-DELIM-1)."""
import pytest

from utils.read_note import SeparatorMisread, note_of_file, read_note, require_columns


def _file(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_tab_file_with_columns_says_the_read_and_no_caution(tmp_path):
    f = _file(tmp_path, "a.tsv", "id\tx\n1\t2\n")
    note = note_of_file(f, 2)
    assert note.caution is None and note.columns == 2
    assert note.said == "'a.tsv' was read with a tab as the separator and gave 2 columns."


def test_comma_content_in_a_tsv_is_cautioned_with_the_comma_named(tmp_path):
    f = _file(tmp_path, "a.tsv", "id,x,y\n1,2,3\n")
    note = note_of_file(f, 1)
    assert note.looks_like == ","
    assert "gave 1 column" in note.sentence and "2 commas" in note.sentence and "is the separator a comma, not a tab" in note.sentence


def test_csv_by_name_is_judged_by_its_content_too(tmp_path):
    f = _file(tmp_path, "a.csv", "id,x\n1,2\n")
    assert note_of_file(f, 1).looks_like == ","


def test_semicolon_file(tmp_path):
    f = _file(tmp_path, "a.tsv", "id;x;y\n1;2;3\n")
    note = note_of_file(f, 1)
    assert note.looks_like == ";" and "semicolon" in note.caution


def test_really_one_column_is_a_caution_not_a_refusal(tmp_path):
    f = _file(tmp_path, "ids.tsv", "id\nA1\nA2\n")
    note = note_of_file(f, 1)
    assert note.caution and note.looks_like is None and "list of ids" in note.caution
    require_columns(f, 1)    # does not raise


def test_empty_file_gives_no_column_caution(tmp_path):
    f = _file(tmp_path, "e.tsv", "")
    note = note_of_file(f, 0)
    assert note.caution and "no column" in note.caution and note.looks_like is None


def test_quoted_field_that_holds_the_other_separator_is_not_a_comma_file(tmp_path):
    f = _file(tmp_path, "q.tsv", '"a,b,c"\n"1,2"\n')
    note = note_of_file(f, 1)
    assert note.looks_like is None and note.caution          # one real column: cautioned, the commas inside quotes are not separators
    two = _file(tmp_path, "q2.tsv", 'id\t"a,b"\n1\t2\n')
    assert note_of_file(two, 2).caution is None               # a quoted comma in a two-column tab file is no caution


def test_blank_lines_before_the_header_and_a_bom_are_skipped(tmp_path):
    f = tmp_path / "b.tsv"
    f.write_bytes("\ufeff\n\nid,x\n1,2\n".encode("utf-8"))
    assert note_of_file(f, 1).looks_like == ","


def test_read_note_singular_column_wording():
    assert read_note("x.tsv", "\t", 1, "id").said.endswith("gave 1 column.")


def test_require_columns_refuses_comma_content_only(tmp_path):
    with pytest.raises(SeparatorMisread, match="comma"):
        require_columns(_file(tmp_path, "a.tsv", "id,x\n1,2\n"), 1)
    require_columns(_file(tmp_path, "b.tsv", "id\tx\n1\t2\n"), 2)
