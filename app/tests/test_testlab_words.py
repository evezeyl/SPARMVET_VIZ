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


EVE_TEXT = (
    'Prepare and check files. Check that your data files are clean and ready to use in HOME. Add one or more files, the metadata file too: it is often where the problems are. '
    'The app looks at the ids and fields of all the files together, shows each problem as an item, and you decide what to do with it. '
    '(1) Files: add them and check how each is read. Files such as .csv, .xlsx or .xls become the tab-separated UTF-8 file that HOME reads. If many ids of one file share an ending or beginning that the other files do not have (for example ".fasta"), the app proposes to remove it before the files are checked; nothing changes unless you click. '
    '(2) Automatic: the app removes spaces at the ends of cells and empty lines, and lists what it did. '
    '(3) Inside values: invisible or unusual characters; you accept the fix or keep them. '
    '(4) Decide each problem: for example "S2" and "s2" may be the same id; the app only suggests, and you decide. '
    '(5) Check that HOME accepts the copies (not in this version yet). '
    '(6) Write: your decisions go into a copy of your files, with a record of the changes. '
    'Your files are never changed. Nothing is written until every item is decided.'
)      # Eve's answers to items 333 (the opening and the promise) and 356 (the steps), 2026-12-23, typed here word for word so that an edit of words.py cannot pass by comparing the words with themselves


def test_the_explanation_at_the_top_is_eves_text_word_for_word():
    assert " ".join([words.TOOL_TITLE, words.TOOL_INTRO, *words.TOOL_STEPS, words.TOOL_PROMISE]) == EVE_TEXT


def test_detected_line_says_what_was_found_in_plain_words_and_that_it_is_a_guess():
    assert words.detected_line("windows-1252", ";") == ("The app found: characters saved as Windows-1252; columns split by a semicolon. "
                                                        "This is a guess. Check it against your file.")
    assert words.detected_line("utf-8", "\t").startswith("The app found: characters saved as UTF-8; columns split by a tab.")


def test_proposed_line_says_what_the_button_does_to_the_copy():
    line = words.proposed_line("windows-1252", ";")
    assert line == ("Pressing \"Use what was detected\" reads this file as Windows-1252 with a semicolon. Your file is not changed. "
                    "The copy is saved as UTF-8, tab-separated. To read it differently, change the two lists first.")


def test_separator_why_gives_the_counts_and_the_no_separator_case():
    assert words.separator_why({"\t": 0, ",": 0, ";": 4}, ";") == "Why a semicolon: the first line has 4 semicolons and no tabs or commas."
    assert words.separator_why({"\t": 0, ",": 1, ";": 4}, ";") == "Why a semicolon: the first line has 4 semicolons and also 1 comma; the semicolon is the one used most."
    assert words.separator_why({"\t": 0, ",": 0, ";": 0}, "\t") == "The first line has no tab, comma or semicolon. We guessed a tab."


def test_the_texts_do_not_use_technical_names_in_brackets():
    assert "(" not in words.detected_line("windows-1252", ";")


def test_no_id_sentence():
    assert words.NO_ID_OPTION == "This table has no id column (for example a look-up table). No ids will be checked for this table."


def test_the_anonymise_notes_say_not_to_send_the_mapping_file_before_and_after_the_run():
    assert "Do not send the mapping file. Keep it safely." in words.ANON_NOTE_BEFORE
    assert "Do not send the mapping file. Keep it safely" in words.ANON_NOTE_AFTER


def test_the_anonymiser_says_that_the_mapping_file_puts_the_ids_back():
    text = next(t[2] for t in words.OTHER_TOOLS if t[0] == "anonymise")
    assert "mapping file can put the real ids back" in text and "BLUEPRINT" not in text
