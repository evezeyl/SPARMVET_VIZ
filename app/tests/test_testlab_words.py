"""The approved words of the new TEST_LAB screen (design TEST_LAB.md section 4.3, texts read and approved, D-1289) are used word for word.

Each expected sentence below is copied from the table of section 4.3 with its example values filled in. A change of a word in `app/testlab/words.py` fails here, so a change of an approved
text is a decision, not an edit. The group sentences (texts 6 to 9) are the shared library's (`utils.value_variants`, D-1161) and are not tested here.

# @deps
# consumes: app/testlab/words.py
# doc: .claude/design/spaces/TEST_LAB.md (section 4.3)
# @end_deps
"""
from app.testlab import words


def test_text_1_encoding_proposal():
    assert words.encoding_proposal("amr.csv", "windows-1252", 2, "\u00d82;Troms\u00f8") == (
        "amr.csv is not saved as UTF-8. Read as Windows-1252, line 2 says `\u00d82;Troms\u00f8`. Choose the encoding of this file (proposed: Windows-1252). "
        "TEST_LAB saves the copy as UTF-8; your file is not changed.")


def test_text_2_a_named_encoding_fails():
    assert words.encoding_fails("amr.csv", "utf-8", 2) == "amr.csv cannot be read as UTF-8 (line 2). Nothing was read. Choose another encoding."


def test_text_4_automatic_counts():
    assert words.automatic_line(14, 1, 3) == "Cleaned automatically: 14 spaces at the ends of cells, 1 invisible marker at the start of the file, 3 empty lines. Nothing else changed."


def test_text_5_one_line_of_the_inside_values():
    assert words.inside_line(12, "invisible spaces", 9, "remove") == "12 invisible spaces (9 cells): remove"


def test_text_10_repeat_created_by_the_trim():
    assert words.repeat_after_trim("S1", "metadata.tsv", [153, 154], True) == (
        "After the end spaces were removed, `S1` appears twice in metadata.tsv (lines 153 and 154, identical rows). HOME refuses a metadata file with a repeated id.")


def test_text_11_excel_damage_name_as_date():
    assert words.damage("2-Sep", "mlst.xlsx", 5, "name_as_date") == "`2-Sep` (mlst.xlsx, line 5) looks like a name that Excel turned into a date. It cannot be recovered here."


def test_text_12_shown_and_stored():
    assert words.shown_stored("sample", "results.xlsx", 40, "001", "1") == "Column `sample` in results.xlsx: 40 cells show `001` in Excel but hold the number 1."


def test_text_13_xls_whole_numbers():
    assert words.xls_whole("sample", "results.xls") == (
        "Column `sample` in results.xls holds whole numbers. An old .xls file does not say how Excel showed them, so if Excel showed `001`, the zeros are lost.")


def test_text_14_decimal_comma():
    assert words.column_decimal_comma("mic", "amr.csv", 112, "0,5") == (
        "Column `mic` in amr.csv: 112 values use a comma as the decimal mark (`0,5`), as a computer with Norwegian settings writes them. HOME reads only a dot, on any computer.")


def test_text_15_write_refused():
    assert words.refusal([4, 6], 0) == "Nothing written yet: items 4 and 6 are still open. Decide them, or save your choices so far."


def test_text_18_written():
    assert words.written(["meta.tsv", "amr.tsv"]) == (
        "Written: meta.tsv and amr.tsv, plus the record of what changed (changes.tsv, id_changes.tsv, decisions.yaml). Your original files are not changed. "
        "Upload the copies in HOME (Data Import), or start a recipe from them in BLUEPRINT.")


def test_one_file_and_three_files_are_listed_in_the_plain_way():
    assert words.written(["a.tsv"]).startswith("Written: a.tsv, plus")
    assert words.written(["a.tsv", "b.tsv", "c.tsv"]).startswith("Written: a.tsv, b.tsv and c.tsv, plus")
