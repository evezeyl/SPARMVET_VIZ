"""TEST_LAB reading (TL4): files to text cells with their original lines, the named encoding, Excel, the automatic tier, header items.

Design: .claude/design/studies/testlab_2026-12/round4/design.md sections 4, 5.7 and 13 (the TL4 row). Decisions: D-1164, D-1176, D-1189, D-1195, D-1199.

Each group below can fail: the mutations tried by hand when the module was built are listed in tmpAI/reports/tl4_builder.md.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/test_lab/tests/test_reading.py -q   (with every lib's src folder on PYTHONPATH)
"""
import datetime as dt
import time
from pathlib import Path

import polars as pl
import pytest
from openpyxl import Workbook

from ingestion.ingestor import check_text_encoding, ingest_file
from test_lab import reading
from test_lab.reading import ReadRefused, automatic, header_items, proposal, read_text, read_workbook, spell, whole_number_columns, xls_items
from utils import text_encoding
from utils.errors import IngestionError, NotUtf8Error

FIXTURES = Path(__file__).parent / "fixtures"
ROOT = Path(__file__).resolve().parents[3]


def put(tmp_path, content, name="f.tsv", encoding="utf-8"):
    path = tmp_path / name
    path.write_bytes(content if isinstance(content, bytes) else content.encode(encoding))
    return path


def home_cells(path: Path):
    """HOME's own read of a file as text cells: `ingest_file` with every column a String and no strip; a missing cell is read as nothing (null)."""
    headers = pl.scan_csv(path, separator="\t", infer_schema=False).collect_schema().names()
    schema = {"null_values": [], "strip": False, "input_fields": {h: {"type": "String"} for h in headers}}
    frame = ingest_file(path, "T", schema).collect()
    return headers, [tuple("" if v is None else v for v in row) for row in frame.rows()]


# --- encodings ----------------------------------------------------------------------------------------------------------------------

TEXT = "sample_id\tcountry\nS1\tTromsø\nS2\tÅlesund\nS3\tBodø\n"


def test_utf8_named_reads_and_counts_a_byte_order_mark(tmp_path):
    f = put(tmp_path, b"\xef\xbb\xbf" + TEXT.encode())
    r = read_text(f, "utf-8")
    assert r.headers == ("sample_id", "country")                    # the mark is not part of the first header
    assert r.rows[0] == ("S1", "Tromsø") and r.bom == 1
    assert automatic(r).counts.bom == 1


def test_a_codec_that_takes_its_own_mark_away_still_counts_it(tmp_path):
    r = read_text(put(tmp_path, b"\xef\xbb\xbf" + TEXT.encode()), "utf-8-sig")
    assert r.headers[0] == "sample_id" and r.bom == 1
    assert read_text(put(tmp_path, TEXT, "g.tsv"), "utf-8-sig").bom == 0


@pytest.mark.parametrize("encoding", ["windows-1252", "latin-1"])
def test_windows_1252_and_latin_1_files_convert_their_nordic_letters(tmp_path, encoding):
    f = put(tmp_path, TEXT, encoding=encoding)
    r = read_text(f, encoding)
    assert [row[1] for row in r.rows] == ["Tromsø", "Ålesund", "Bodø"]


@pytest.mark.parametrize("raw, name", [
    (TEXT.encode("utf-16"), "utf-16"),                                      # a byte-order mark
    (TEXT.encode("utf-16-le"), "utf-16-le"),                                # none
    (TEXT.encode("utf-16-be"), "utf-16-be"),
    (b"\xff\xfe" + TEXT.encode("utf-16-le"), "utf-16-le"),                  # a mark named with the explicit-endian codec
])
def test_utf_16_with_and_without_a_mark_converts(tmp_path, raw, name):
    r = read_text(put(tmp_path, raw), name)
    assert r.rows[1] == ("S2", "Ålesund") and r.headers[0] == "sample_id"


def test_a_wrong_name_is_refused_with_its_line_and_byte_and_nothing_is_replaced(tmp_path):
    f = put(tmp_path, TEXT, "amr.csv", encoding="windows-1252")
    with pytest.raises(ReadRefused) as err:
        read_text(f, "utf-8")
    assert err.value.line == 2 and err.value.value == 0xF8
    assert err.value.position == len("sample_id\tcountry\nS1\tTroms")
    assert "amr.csv cannot be read as utf-8: line 2, byte" in err.value.message and "Name another encoding" in err.value.message
    assert "�" not in err.value.message


def test_a_named_encoding_that_cannot_decode_the_end_of_the_file_is_refused(tmp_path):
    f = put(tmp_path, b"a\tb\n1\t\xc3")                                       # a UTF-8 sequence cut off by the end
    with pytest.raises(ReadRefused):
        read_text(f, "utf-8")


def test_an_unknown_encoding_and_a_bad_separator_are_refused(tmp_path):
    f = put(tmp_path, TEXT)
    with pytest.raises(ReadRefused, match="not known"):
        read_text(f, "utf-99")
    with pytest.raises(ReadRefused, match="separator"):
        read_text(f, "utf-8", separator="|")


def test_latin_1_named_on_a_file_with_windows_bytes_warns_in_the_preview(tmp_path):
    f = put(tmp_path, b"id\tnote\nS1\t\x93hello\x94\n")                      # 93 and 94 are quotes in Windows-1252, control characters in Latin-1
    assert read_text(f, "latin-1").preview.warning
    assert not read_text(f, "windows-1252").preview.warning
    assert not read_text(put(tmp_path, TEXT, "g.tsv", encoding="latin-1"), "latin-1").preview.warning      # no byte 80 to 9F: no warning


FILES = {
    "utf8": TEXT.encode(), "utf8_bom": b"\xef\xbb\xbf" + TEXT.encode(), "cp1252": TEXT.encode("cp1252"), "latin1": TEXT.encode("latin-1"),
    "utf16_bom": TEXT.encode("utf-16"), "utf16_le": TEXT.encode("utf-16-le"), "utf16_be": TEXT.encode("utf-16-be"),
    "cp1252_undefined": b"id\tv\nS1\t\x81\n", "bad_after_head": b"id\tv\n" + b"S\tx\n" * 30000 + b"S\t\xf8\n",
}


@pytest.mark.parametrize("label", sorted(FILES))
def test_the_proposal_is_HOMEs_detector_and_names_an_encoding_that_reads_the_file(tmp_path, label):
    """Detector agreement: TEST_LAB's proposal is `utils.text_encoding.propose`, the verdict HOME's ingestion gives; the proposed name reads the file strictly."""
    f = put(tmp_path, FILES[label])
    p = proposal(f)
    assert p.finding == text_encoding.detect(f, full=True)
    try:
        check_text_encoding(f, "S", f.name, full=True, as_text=True)
        home_refuses = False
    except NotUtf8Error:
        home_refuses = True
    assert home_refuses == (not p.finding.is_utf8)
    if label != "cp1252_undefined":                                      # byte 81 has no letter in Windows-1252: strict decoding refuses it
        assert read_text(f, p.encoding).headers[0] == "id" or read_text(f, p.encoding).headers[0] == "sample_id"
    else:
        with pytest.raises(ReadRefused):
            read_text(f, p.encoding)


def test_no_second_detector_in_the_reading_module():
    source = (ROOT / "libs/test_lab/src/test_lab/reading.py").read_text(encoding="utf-8")
    assert "_utf16_guess" not in source and "chardet" not in source and "BOM_UTF16" not in source.split("_MARKS")[0]
    assert "text_encoding.propose" in source


# --- lines, quotes, the cells --------------------------------------------------------------------------------------------------------

def test_a_quoted_line_break_makes_one_cell_and_later_rows_keep_their_lines(tmp_path):
    f = put(tmp_path, 'id\tnote\nS1\t"two\nlines"\nS2\tplain\n\nS3\tlast\n')
    r = read_text(f, "utf-8")
    assert r.rows == (("S1", "two\nlines"), ("S2", "plain"), (), ("S3", "last"))
    assert r.lines == (2, 4, 5, 6) and r.header_line == 1
    a = automatic(r)
    assert a.lines == (2, 4, 6)                                                # the empty line 5 is removed and its number is kept in the change
    assert [c.line for c in a.changes if c.rule == reading.RULE_EMPTY_ROW] == [5]


@pytest.mark.parametrize("end", ["\r\n", "\r", "\n"])
def test_lines_are_counted_the_same_for_every_kind_of_line_end(tmp_path, end):
    f = put(tmp_path, end.join(["id\tv", "S1\ta", "S2\tb", "S3\tc"]) + end)
    r = read_text(f, "utf-8")
    assert r.lines == (2, 3, 4)
    assert (r.crlf, r.cr, r.lf) == {"\r\n": (4, 0, 0), "\r": (0, 4, 0), "\n": (0, 0, 4)}[end]


def test_a_cr_inside_a_quoted_cell_is_not_a_line_end(tmp_path):
    f = put(tmp_path, 'id\tcountry\r\nS1\t"Nor\rway"\r\nS2\tSweden\r\n', encoding="utf-8")
    r = read_text(f, "utf-8")
    assert r.rows == (("S1", "Nor\rway"), ("S2", "Sweden")) and r.lines == (2, 4)       # one cell; the row after it is on line 4 (a CR is a line end to the reader)
    assert r.crlf == 3 and r.cr == 0                                                  # the CR inside the quotes is not counted as a line end


def test_utf_16_with_a_quoted_line_break_keeps_the_original_lines(tmp_path):
    text = 'id\tnote\r\nS1\t"a\r\nb"\r\nS2\tz\r\n'
    r = read_text(put(tmp_path, text.encode("utf-16")), "utf-16")
    assert r.rows == (("S1", "a\r\nb"), ("S2", "z")) and r.lines == (2, 4)             # lines are counted on text, not on bytes
    assert r.crlf == 4 - 1 and r.bom == 1


def test_numeric_looking_ids_stay_text(tmp_path):
    ids = [f"{i:03d}" for i in range(1, 151)]
    f = put(tmp_path, "sample\tn\n" + "".join(f"{i}\t{int(i)}\n" for i in ids))
    r = read_text(f, "utf-8")
    assert [row[0] for row in r.rows] == ids and all(isinstance(c, str) for row in r.rows for c in row)
    headers, home = home_cells(f)
    assert [row[0] for row in home] == ids                                               # HOME reads the same text


def test_an_18_digit_id_is_not_rounded(tmp_path):
    f = put(tmp_path, "id\n123456789012345678\n")
    assert read_text(f, "utf-8").rows[0] == ("123456789012345678",)


def test_the_first_non_empty_line_is_the_header_as_in_polars(tmp_path):
    f = put(tmp_path, "\n\nid\tv\nS1\ta\n")
    r = read_text(f, "utf-8")
    assert r.headers == ("id", "v") and r.header_line == 3 and r.skipped_lines == (1, 2)
    assert automatic(r).counts.empty_lines == 2
    assert pl.scan_csv(f, separator="\t", infer_schema=False).collect_schema().names() == ["id", "v"]


def test_an_empty_file_has_no_header_and_is_refused(tmp_path):
    with pytest.raises(ReadRefused, match="no header line"):
        read_text(put(tmp_path, ""), "utf-8")
    with pytest.raises(ReadRefused, match="no header line"):
        read_text(put(tmp_path, "\n\n"), "utf-8")


def test_text_after_a_closing_quote_and_an_unclosed_quote_are_never_read_in_silence(tmp_path):
    with pytest.raises(ReadRefused, match="line 2 has text after a closing quote") as err:
        read_text(put(tmp_path, 'a\tb\n"x"y\t2\n'), "utf-8")                              # csv alone would give `xy`
    assert err.value.line == 2
    with pytest.raises(ReadRefused, match="quote opened on line 3 is never closed"):
        read_text(put(tmp_path, 'a\tb\n1\t2\n3\t"open\n4\t5\n'), "utf-8")
    assert read_text(put(tmp_path, 'a\tb\n1\tx"y"z\n', "g.tsv"), "utf-8").rows == (("1", 'x"y"z'),)        # a quote inside an unquoted cell is text, as in HOME


def test_a_row_of_another_width_is_listed_and_kept(tmp_path):
    r = read_text(put(tmp_path, "a\tb\tc\n1\t2\n1\t2\t3\n1\t2\t3\t4\n"), "utf-8")
    assert r.width_problems == ((2, 2), (4, 4)) and r.rows[0] == ("1", "2")
    a = automatic(r)
    assert a.rows[0] == ("1", "2") and a.rows[2] == ("1", "2", "3", "4")                      # never padded or cut


def test_the_separator_is_the_one_named(tmp_path):
    assert read_text(put(tmp_path, "a;b\n1;2\n"), "utf-8", ";").rows == (("1", "2"),)
    assert read_text(put(tmp_path, "a,b\n1,2\n", "g.csv"), "utf-8", ",").rows == (("1", "2"),)
    assert read_text(put(tmp_path, "a,b\n1,2\n", "h.tsv"), "utf-8", "\t").headers == ("a,b",)


# --- the automatic tier --------------------------------------------------------------------------------------------------------------

def test_the_trim_counts_each_cell_and_lists_it_with_its_original_line(tmp_path):
    f = put(tmp_path, "id\tv\r\n S1 \tok\r\nS2\t\u00a0x\u00a0\r\n\r\n\t \r\nS3\tinner  space\r\n")
    a = automatic(read_text(f, "utf-8"))
    assert a.rows == (("S1", "ok"), ("S2", "x"), ("S3", "inner  space")) and a.lines == (2, 3, 6)
    assert a.counts == reading.Counts(end_spaces=2, bom=0, windows_line_ends=6, old_mac_line_ends=0, empty_lines=2)
    trims = [(c.line, c.column, c.before, c.after) for c in a.changes if c.rule == reading.RULE_TRIM]
    assert trims == [(2, "id", " S1 ", "S1"), (3, "v", "\u00a0x\u00a0", "x")]
    assert {(c.line) for c in a.changes if c.rule == reading.RULE_EMPTY_ROW} == {4, 5}
    assert all(c.file == "f.tsv" and c.automatic for c in a.changes)


def test_inner_spaces_and_inner_invisible_characters_are_not_touched_by_the_automatic_tier(tmp_path):
    f = put(tmp_path, "id\tv\nS\u200b1\ta  b\nS\u00a02\tć\n")
    a = automatic(read_text(f, "utf-8"))
    assert a.rows == (("S\u200b1", "a  b"), ("S\u00a02", "ć")) and a.counts.end_spaces == 0


def test_the_trim_is_the_same_as_the_strip_of_HOMEs_recipes_for_every_code_point(tmp_path):
    """TEST_LAB's trim and HOME's `strip` (ingestion, Polars `str.strip_chars()`) give the same text for the code points that can stand in a TSV cell (F6)."""
    chars = [chr(c) for c in range(0x110000) if not (0xD800 <= c <= 0xDFFF) and chr(c) not in '\t\n\r"' and c != 0x0b + 0x2000]
    chars = [c for c in chars if c.isprintable() is False or c.isspace() or ord(c) < 0x3100]            # every space-like and control character, and the Latin and Greek ranges
    lines = ["id\tv"] + [f"R{i}\t{c}x{c}" for i, c in enumerate(chars)]
    f = put(tmp_path, "\n".join(lines) + "\n")
    ours = automatic(read_text(f, "utf-8")).rows
    schema = {"null_values": [], "strip": True, "input_fields": {"id": {"type": "String"}, "v": {"type": "String"}}}
    home = ingest_file(f, "T", schema).collect().rows()
    assert [r[1] for r in ours] == [r[1] for r in home] and len(ours) == len(chars)
    stripped = {c for c, r in zip(chars, ours) if r[1] == "x"}
    assert " " in stripped and "\u00a0" in stripped and "\u200b" not in stripped and "\x1f" not in stripped    # Python's strip removes 1C to 1F, Polars' does not (F6): ours is Polars'


def test_the_byte_order_mark_and_line_ends_are_counted_for_every_encoding(tmp_path):
    a = automatic(read_text(put(tmp_path, b"\xef\xbb\xbfid\tv\r\nS1\ta\r\nS2\tb\r\n"), "utf-8"))
    assert (a.counts.bom, a.counts.windows_line_ends, a.counts.old_mac_line_ends) == (1, 3, 0)
    a = automatic(read_text(put(tmp_path, b"id\tv\rS1\ta\rS2\tb\r", "m.tsv"), "utf-8"))
    assert (a.counts.bom, a.counts.windows_line_ends, a.counts.old_mac_line_ends) == (0, 0, 3)


def test_nothing_changes_when_there_is_nothing_to_clean(tmp_path):
    a = automatic(read_text(put(tmp_path, TEXT), "utf-8"))
    assert a.changes == () and a.counts == reading.Counts(0, 0, 0, 0, 0) and a.rows == tuple(read_text(put(tmp_path, TEXT, "g.tsv"), "utf-8").rows)


# --- header items --------------------------------------------------------------------------------------------------------------------

def test_headers_the_trim_or_an_invisible_character_would_change_are_items_and_spelled(tmp_path):
    f = put(tmp_path, "sample_id\tcountry\u200b\t\ufeffyear\tcountry \tcountry\nS1\ta\t1\tb\tc\n")
    a = automatic(read_text(f, "utf-8"))
    by = {i.column: i for i in a.header_items}
    assert set(by) == {1, 2, 3, 4} and 0 not in by
    assert by[1].spelled == "country<U+200B>" and by[1].kinds == ("unusual",) and "U+200B ZERO WIDTH SPACE" in by[1].unusual
    assert by[2].spelled == "<U+FEFF>year" and "unusual" in by[2].kinds
    assert by[3].kinds == ("trim", "same_after_trim") and by[3].trimmed == "country" and by[3].same_as == (4,)
    assert by[4].kinds == ("same_after_trim",) and by[4].same_as == (3,)
    assert a.read.headers[3] == "country "                                              # a header is never changed here


def test_two_equal_headers_are_an_item_and_a_clean_header_is_not():
    assert [i.column for i in header_items(("a", "b", "a"), 1)] == [0, 2]
    assert header_items(("a", "b", "c"), 1) == ()


def test_spell_writes_invisible_characters_and_combining_marks_only_when_not_in_the_one_letter_form():
    assert spell("S010\u200b") == "S010<U+200B>"
    assert spell("Å7") == "A<U+030A>7" and spell("Å7") == "Å7"                      # `Å7` as two code points is spelled, as one letter it is not
    assert spell("กิ") == "กิ"                                               # a Thai letter with its vowel mark is NFC: not spelled
    assert spell("a\tb\nc") == "a<U+0009>b<U+000A>c" and spell("a\u00a0b") == "a<U+00A0>b"


# --- HOME reads the same cells ---------------------------------------------------------------------------------------------------------

def shipped_tsv():
    out = []
    for base in ("testing/data", "assets/gallery_data"):
        out += sorted((ROOT / base).rglob("*.tsv"))
    return out


def test_HOMEs_read_of_the_cells_agrees_on_every_shipped_data_file():
    compared = 0
    for path in shipped_tsv():
        try:
            headers, home = home_cells(path)
        except (IngestionError, NotUtf8Error, pl.exceptions.PolarsError):
            continue                                                                          # a file HOME itself refuses is not compared
        ours = read_text(path, "utf-8")
        assert list(ours.headers) == headers, path
        rows = [row for row in ours.rows if any(c != "" for c in row)]
        assert [tuple(r) for r in rows] == [h for h in home if any(c != "" for c in h)], path
        compared += 1
    assert compared >= 30                                                                     # most of the shipped files really were compared


def test_HOMEs_read_agrees_on_a_file_with_quotes_empty_cells_and_padding(tmp_path):
    """The read keeps the cells exactly as HOME's reader gives them (no trim: that is the automatic tier's, and it is counted)."""
    f = put(tmp_path, 'id\tnote\tx\nS1\t"a ""q"" b"\t\nS2\t\t"two\nlines"\nS3\t"tab\there"\t z \nS4\t\u00a0nb\u00a0\t-\n')
    headers, home = home_cells(f)
    assert [tuple(r) for r in read_text(f, "utf-8").rows] == home
    assert home[:3] == [("S1", 'a "q" b', ""), ("S2", "", "two\nlines"), ("S3", "tab\there", " z ")] and home[3][1] == "\u00a0nb\u00a0"


# --- Excel .xlsx -----------------------------------------------------------------------------------------------------------------------

def make_book(path, build):
    wb = Workbook()
    build(wb)
    wb.save(path)
    return path


def sheet(wb, title, header, rows, first=True):
    ws = wb.active if first else wb.create_sheet()
    ws.title = title
    ws.append(header)
    for r in rows:
        ws.append(r)
    return ws


def test_an_empty_sheet_is_said_and_stops_nothing(tmp_path):
    def build(wb):
        sheet(wb, "prøver", ["sample", "country"], [("S1", "Tromsø")])
        wb.create_sheet("tom")
    book = read_workbook(make_book(tmp_path / "b.xlsx", build))
    assert book.empty_sheets == ("tom",) and [t.sheet for t in book.tables] == ["prøver"]
    t = book.tables[0]
    assert t.name == "b_prøver" and t.rows == (("S1", "Tromsø"),) and t.kind == "xlsx" and t.encoding is None


def test_a_number_shown_001_and_stored_1_is_an_item_not_a_silent_change(tmp_path):
    def build(wb):
        ws = sheet(wb, "s", ["sample", "n"], [(i, i) for i in (1, 2, 10)])
        for c in ws["A"][1:]:
            c.number_format = "000"
    t = read_workbook(make_book(tmp_path / "b.xlsx", build)).tables[0]
    assert t.rows == (("1", "1"), ("2", "2"), ("10", "10"))                                    # written as stored: nothing is chosen for the user
    assert [(s.header, s.cells) for s in t.shown_stored] == [("sample", ((2, "001", "1"), (3, "002", "2"), (4, "010", "10")))]


def test_a_whole_number_is_written_as_digits_and_other_cells_by_the_one_rule(tmp_path):
    def build(wb):
        sheet(wb, "s", ["year", "mic", "d", "t", "b", "text", "none"],
              [(2023, 0.5, dt.date(2023, 9, 2), dt.datetime(2024, 1, 31, 13, 5), True, "Å 7", None), (2024.0, 4.0, dt.datetime(2022, 12, 1), dt.time(8, 30), False, "x", None)])
    t = read_workbook(make_book(tmp_path / "b.xlsx", build)).tables[0]
    assert t.rows[0] == ("2023", "0.5", "2023-09-02", "2024-01-31 13:05:00", "TRUE", "Å 7", "")
    assert t.rows[1][:2] == ("2024", "4") and t.rows[1][2] == "2022-12-01" and t.rows[1][3] == "08:30:00" and t.rows[1][4] == "FALSE"
    rules = {(c.line, c.column): (c.before, c.after, c.rule) for c in t.changes}
    assert rules[(2, "d")] == ("2023-09-02 00:00:00", "2023-09-02", reading.RULE_DATE)
    assert (2, "year") not in rules and (2, "mic") not in rules                                  # a cell already written as it is stored is no change
    assert all(c.automatic for c in t.changes)


def test_the_cell_to_text_rule_for_the_values_openpyxl_can_give():
    plain = reading._plain
    assert [plain(v) for v in (2024.0, 4.0, 0.5, 1e-07, 1.5e20, -3, 7, True, False, None)] == ["2024", "4", "0.5", "0.0000001", "150000000000000000000", "-3", "7", "TRUE", "FALSE", ""]
    assert plain(dt.datetime(2024, 1, 31, 0, 0)) == "2024-01-31" and plain(dt.datetime(2024, 1, 31, 0, 0, 1)) == "2024-01-31 00:00:01" and plain(dt.timedelta(hours=26, minutes=5)) == "26:05:00"
    assert reading._rule_for(2024.0) == reading.RULE_WHOLE and reading._rule_for(dt.date(2024, 1, 1)) == reading.RULE_DATE and reading._rule_for(7) == ""


def test_an_18_digit_number_is_damage_that_cannot_be_repaired_and_a_text_of_digits_is_not(tmp_path):
    def build(wb):
        sheet(wb, "s", ["big", "txt"], [(123456789012345678, "123456789012345678"), (42, "42")])
    t = read_workbook(make_book(tmp_path / "b.xlsx", build)).tables[0]
    assert [(d.kind, d.line, d.header, d.cell, d.certain) for d in t.damage] == [("more_than_15_digits", 2, "big", "A2", True)]
    assert t.rows[0][1] == "123456789012345678"


def test_a_name_that_excel_turned_into_a_date_is_damage_and_a_real_date_is_not(tmp_path):
    def build(wb):
        ws = sheet(wb, "s", ["gene", "when"], [(dt.date(2023, 9, 2), dt.date(2023, 9, 2)), (dt.date(2023, 3, 1), dt.date(2023, 3, 1))])
        for r in (2, 3):
            ws[f"A{r}"].number_format = "d-mmm"
            ws[f"B{r}"].number_format = "yyyy-mm-dd"
    t = read_workbook(make_book(tmp_path / "b.xlsx", build)).tables[0]
    assert [(d.kind, d.line, d.cell, d.shown, d.stored) for d in t.damage] == [("name_as_date", 2, "A2", "2-Sep", "2023-09-02"), ("name_as_date", 3, "A3", "1-Mar", "2023-03-01")]
    assert all(c.header == "gene" for c in t.damage)


def test_scientific_notation_is_damage_in_a_number_and_in_a_text(tmp_path):
    def build(wb):
        ws = sheet(wb, "s", ["a", "b"], [(1.5e20, "1.23E+17"), (0.5, "plain")])
        ws["A2"].number_format = "0.00E+00"
    t = read_workbook(make_book(tmp_path / "b.xlsx", build)).tables[0]
    assert {(d.kind, d.cell) for d in t.damage} >= {("scientific_notation", "A2"), ("scientific_notation", "B2")}
    assert all(d.cell != "B3" and d.cell != "A3" for d in t.damage)


def test_a_format_that_is_not_rendered_is_named_and_not_guessed(tmp_path):
    def build(wb):
        ws = sheet(wb, "s", ["f"], [(0.75,)])
        ws["A2"].number_format = "# ?/?"
    t = read_workbook(make_book(tmp_path / "b.xlsx", build)).tables[0]
    assert t.unrendered_formats == (("f", "# ?/?"),) and t.shown_stored == () and t.rows == (("0.75",),)


def test_excel_lines_are_the_sheet_rows_with_empty_rows_and_columns_before_the_data(tmp_path):
    def build(wb):
        ws = wb.active
        ws.title = "s"
        ws["B3"], ws["C3"] = "id", "v"
        ws["B4"], ws["C5"] = "S1", "z"
        ws["B7"] = "late"
    t = read_workbook(make_book(tmp_path / "b.xlsx", build)).tables[0]
    assert t.header_line == 3 and t.headers == ("", "id", "v") and t.lines == (4, 5, 7)
    assert t.rows[0][1] == "S1" and t.rows[2][1] == "late" and t.lines_relative is False


def test_the_automatic_tier_trims_excel_cells_and_removes_empty_rows(tmp_path):
    def build(wb):
        sheet(wb, "s", ["id", "v"], [(" S1 ", "a"), (None, None), ("S2", "b ")])
    a = automatic(read_workbook(make_book(tmp_path / "b.xlsx", build)).tables[0])
    assert a.rows == (("S1", "a"), ("S2", "b")) and a.lines == (2, 4) and a.counts.end_spaces == 2


def test_a_formula_is_told_and_a_formula_without_a_saved_value_is_read_empty(tmp_path):
    def build(wb):
        sheet(wb, "s", ["a", "b"], [(1, "=A2+1")])
    book = read_workbook(make_book(tmp_path / "f.xlsx", build))
    assert book.has_formulas is True and book.tables[0].rows == (("1", ""),)           # written by a program: no value was saved with the formula
    plain = read_workbook(make_book(tmp_path / "p.xlsx", lambda wb: sheet(wb, "s", ["a"], [(1,)])))
    assert plain.has_formulas is False


def test_one_sheet_can_be_chosen_and_a_file_that_is_not_a_workbook_is_refused(tmp_path):
    def build(wb):
        sheet(wb, "one", ["a"], [(1,)])
        sheet(wb, "two", ["b"], [(2,)], first=False)
    p = make_book(tmp_path / "b.xlsx", build)
    assert [t.sheet for t in read_workbook(p, sheets=["two"]).tables] == ["two"]
    bad = tmp_path / "bad.xlsx"
    bad.write_bytes(b"this is not a zip file")
    with pytest.raises(ReadRefused, match="cannot be opened as an Excel workbook"):
        read_workbook(bad)
    with pytest.raises(ReadRefused, match="not an Excel file"):
        read_workbook(put(tmp_path, TEXT))


# --- Excel .xls ------------------------------------------------------------------------------------------------------------------------

def test_the_xls_fixture_converts_with_its_nordic_letters_and_the_empty_sheet_is_said():
    book = read_workbook(FIXTURES / "tricky.xls")
    assert book.empty_sheets == ("tom",) and [t.sheet for t in book.tables] == ["prøver"]
    t = book.tables[0]
    assert t.kind == "xls" and t.headers == ("sample", "country", "mic", "date", "big", "whole")
    assert [r[1] for r in t.rows] == ["Tromsø", "Ålesund", "Bodø"]
    assert [r[3] for r in t.rows] == ["2023-09-02", "2024-01-31", "2022-12-01"]
    assert t.rows[0][4] == "123456789012345696" and t.rows[2][2] == "4"
    assert {(c.line, c.column) for c in t.changes if c.rule == reading.RULE_DATE} == {(2, "date"), (3, "date"), (4, "date")}
    assert t.lines == (2, 3, 4) and t.lines_relative is True


def test_xls_whole_number_columns_are_told_only_for_the_marked_ones():
    t = read_workbook(FIXTURES / "tricky.xls").tables[0]
    assert [t.headers[i] for i in whole_number_columns(t)] == ["sample", "big", "whole"]       # `mic` and the dates are not whole numbers
    assert xls_items(t, []) == ()
    items = xls_items(t, ["sample", "mic"])
    assert [(i.header, i.count) for i in items] == [("sample", 3)]                                  # `mic` is marked but holds no whole numbers only
    assert xls_items(automatic(t).read, ["whole"])[0].count == 3


def test_a_number_written_with_a_leading_zero_rules_the_column_out_of_whole_numbers(tmp_path):
    r = read_text(put(tmp_path, "id\nS1\n007\n12\n"), "utf-8")
    assert whole_number_columns(r) == ()
    assert whole_number_columns(read_text(put(tmp_path, "id\n1\n12\n-5\n0\n", "g.tsv"), "utf-8")) == (0,)
    assert xls_items(read_text(put(tmp_path, "id\n1\n", "h.tsv"), "utf-8"), ["id"]) == ()           # only an .xls has the item


def test_the_xls_damage_of_digits_is_uncertain_because_an_xls_cannot_tell_a_number_from_a_text():
    t = read_workbook(FIXTURES / "tricky.xls").tables[0]
    assert [(d.kind, d.header, d.certain) for d in t.damage] == [("more_than_15_digits", "big", False)]


def test_an_xls_that_cannot_be_opened_is_refused_with_the_way_out(tmp_path):
    bad = tmp_path / "bad.xls"
    bad.write_bytes(b"\xd0\xcf\x11\xe0 not really")
    with pytest.raises(ReadRefused, match="Save it as .xlsx in Excel, then add it again"):
        read_workbook(bad)


# --- speed (measured, no limit: the budget is PROVISIONAL, design 13) ----------------------------------------------------------------------

def test_speed_is_measured_on_a_large_text_file(tmp_path, capsys):
    columns, rows = 30, 20000
    head = "\t".join(f"c{i}" for i in range(columns))
    body = "\n".join("\t".join(f"v{r}_{c}" if c else f"S{r:06d}" for c in range(columns)) for r in range(rows))
    f = put(tmp_path, head + "\n" + body + "\n")
    t0 = time.perf_counter()
    r = read_text(f, "utf-8")
    t1 = time.perf_counter()
    a = automatic(r)
    t2 = time.perf_counter()
    with capsys.disabled():
        print(f"\n[speed] {rows} rows x {columns} columns ({f.stat().st_size / 1e6:.1f} MB): read {t1 - t0:.2f} s, automatic {t2 - t1:.2f} s")
    assert len(a.rows) == rows and a.changes == ()


def test_the_stress_file_of_the_shipped_recipe_reads_and_equals_HOMEs_cells(capsys):
    path = ROOT / "testing/data/STRESS/STRESS_data.tsv"
    t0 = time.perf_counter()
    r = read_text(path, "utf-8")
    elapsed = time.perf_counter() - t0
    headers, home = home_cells(path)
    assert len(r.rows) == 10000 and [tuple(x) for x in r.rows] == home
    with capsys.disabled():
        print(f"\n[speed] STRESS_data.tsv 10,000 rows: read {elapsed:.2f} s")


def test_a_workbook_that_unpacks_to_more_than_a_data_file_is_refused(tmp_path):
    """The limit on a data file (set small here) holds for the unpacked workbook too: one that fits is read, one byte more is refused before it is opened."""
    import zipfile

    import openpyxl

    from utils import size_limits
    book = openpyxl.Workbook()
    for _ in range(20_000):
        book.active.append(["x" * 100])
    path = tmp_path / "a.xlsx"
    book.save(path)
    unpacked = sum(info.file_size for info in zipfile.ZipFile(path).infolist())
    mb = unpacked // size_limits.MB + 1
    assert path.stat().st_size < (mb - 1) * size_limits.MB < unpacked      # the file itself is small: only its content is large
    with size_limits.using(max_data_file_mb=mb):
        assert reading.read_workbook(path).tables
    with size_limits.using(max_data_file_mb=mb - 1):
        with pytest.raises(reading.ReadRefused, match="unpacked, the workbook holds more than") as caught:
            reading.read_workbook(path)
    assert "size_limits.max_data_file_mb" in caught.value.message
