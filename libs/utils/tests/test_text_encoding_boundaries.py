"""Boundaries of text_encoding: the length where UTF-16 is guessed, a tie of zero bytes, the head limit in plain numbers, bytes 80 and 9F, the cut of a long line."""
from utils import text_encoding as te


def write(tmp_path, raw: bytes, name="f.tsv"):
    f = tmp_path / name
    f.write_bytes(raw)
    return f


def test_an_empty_file_is_utf8_without_a_mark_and_has_no_bad_byte(tmp_path):
    found = te.detect(write(tmp_path, b""), full=True)
    assert (found.family, found.encoding, found.bom, found.bad_byte) == ("UTF-8", "utf-8", False, None)


def test_a_file_of_only_spaces_is_utf8(tmp_path):
    found = te.detect(write(tmp_path, b"   \n   \n"), full=True)
    assert (found.family, found.encoding) == ("UTF-8", "utf-8")


def test_nordic_letters_and_a_cyrillic_a_are_utf8_and_a_byte_order_mark_is_reported(tmp_path):
    raw = b"\xef\xbb\xbf" + "id\tNorge \u00e6\u00f8\u00e5 \u0430\n".encode("utf-8")      # the last letter is Cyrillic a
    found = te.detect(write(tmp_path, raw), full=True)
    assert (found.family, found.encoding, found.bom) == ("UTF-8", "utf-8", True)


def test_four_bytes_with_a_zero_beside_each_letter_are_utf16(tmp_path):
    found = te.detect(write(tmp_path, b"a\x00b\x00"))
    assert (found.family, found.encoding) == ("UTF-16", "utf-16-le")


def test_three_bytes_with_a_zero_are_utf8_text_not_utf16(tmp_path):
    found = te.detect(write(tmp_path, b"a\x00b"))
    assert (found.family, found.encoding) == ("UTF-8", "utf-8")


def test_the_same_number_of_zero_bytes_at_even_and_odd_places_is_read_little_endian(tmp_path):
    found = te.detect(write(tmp_path, b"a\x00\x00b"))
    assert (found.family, found.encoding) == ("UTF-16", "utf-16-le")


def test_a_bad_byte_at_the_last_byte_of_the_head_is_seen_and_the_next_one_is_not(tmp_path):
    seen = write(tmp_path, b"a" * 65535 + b"\xf8\n")
    assert te.detect(seen, full=False).bad_byte.position == 65535
    not_seen = write(tmp_path, b"a" * 65536 + b"\xf8\n", "g.tsv")
    assert te.detect(not_seen, full=False).is_utf8
    assert te.detect(not_seen, full=True).bad_byte.position == 65536


def test_the_byte_9f_alone_is_a_windows_only_byte(tmp_path):
    p = te.preview(write(tmp_path, b"id\nS1\x9f\n"), "latin-1")
    assert p.windows_only == (0x9F,) and p.warning is True


def test_the_byte_80_is_found_and_its_line_is_the_first_line_that_holds_one(tmp_path):
    p = te.preview(write(tmp_path, b"id\nS1\nS2\x80\nS3\x93\n"), "windows-1252")
    assert p.windows_only == (0x80, 0x93) and p.windows_only_line == 3 and p.warning is False


def test_a_long_line_is_cut_to_120_characters_with_60_before_the_byte(tmp_path):
    f = write(tmp_path, b"a" * 200 + b"\xe9" + b"b" * 200 + b"\n")
    assert te.line_reading(f, 1, "windows-1252", around=200) == "..." + "a" * 60 + "\u00e9" + "b" * 59 + "..."


def test_a_line_of_exactly_the_width_is_shown_whole_without_dots(tmp_path):
    f = write(tmp_path, b"a" * 119 + b"\xe9\n")
    assert te.line_reading(f, 1, "windows-1252") == "a" * 119 + "\u00e9"


def test_a_line_that_is_not_there_gives_none(tmp_path):
    assert te.line_reading(write(tmp_path, b"id\n"), 5) is None
