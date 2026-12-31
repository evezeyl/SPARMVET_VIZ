"""More cases of the read note: two other separators, the way out, several columns then rows of another width (TL-READ-DELIM-1, D-0050)."""
from utils.read_note import note_of_file, other_separators_sentence, read_note


def _file(tmp_path, name, text):
    p = tmp_path / name
    p.write_text(text, encoding="utf-8")
    return p


def test_two_other_separators_are_both_named_and_none_is_taken(tmp_path):
    note = note_of_file(_file(tmp_path, "a.tsv", "id;a,b;c,d,e\n"), 1)
    assert "3 commas and 2 semicolons" in note.sentence
    assert "Only you can tell" in note.sentence and "columns would then be" not in note.sentence


def test_the_way_out_is_said_with_another_separator_only():
    said = read_note("a.tsv", "\t", 1, "id,x", way_out="Do this.")
    assert said.sentence.endswith("The columns would then be 2. Do this.")
    assert "Do this." not in read_note("a.tsv", "\t", 1, "id", way_out="Do this.").sentence


def test_one_column_names_the_separators_not_used():
    assert "(a comma or a semicolon)" in read_note("a.tsv", "\t", 1, "id").sentence
    assert "(a tab or a semicolon)" in read_note("a.csv", ",", 1, "id").sentence


def test_other_separators_sentence(tmp_path):
    f = _file(tmp_path, "a.csv", "id;a,b;c\n")
    assert "2 semicolons" in other_separators_sentence(f, ",") and "a comma as the separator" in other_separators_sentence(f, ",")
    assert other_separators_sentence(_file(tmp_path, "b.csv", "id,a\n"), ",") == ""
