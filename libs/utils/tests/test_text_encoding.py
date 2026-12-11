"""The detector of the encoding of a text file (TL3; D-1164, D-1177, D-1190, D-1199): one function for HOME's refusal and for TEST_LAB's proposal.

What is checked, on small files built from text: the family and the codec proposed for UTF-8 (with and without a byte-order mark), UTF-16 (with a mark, without
one, both byte orders), UTF-32 and an 8-bit text; the first bad byte with its position counted from the start of the file (also after the first megabyte), its LINE
(CRLF, LF and a lone CR end a line, also when the chunk end cuts a CRLF) and how that line reads in Windows-1252; that a named encoding that cannot read the file
says where, strictly, and that Latin-1 never fails; the preview of the lines with letters in both readings and the warning only for Latin-1 with bytes 80 to 9F; and
that the detector lives in ONE module (no second `_utf16_guess` and no second set of byte-order-mark bytes in the source tree).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_text_encoding.py -q
"""
import re
from pathlib import Path

import pytest

from utils import text_encoding as te

TEXT = "sample_id\tcountry\nS1\tNorge æøå ÆØÅ\nS2\tTromsø\n"


def write(tmp_path, raw: bytes, name="f.tsv") -> Path:
    f = tmp_path / name
    f.write_bytes(raw)
    return f


# ---- the verdict -------------------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name,raw,family,encoding,bom", [
    ("ascii", b"id\tx\nS1\tabc\n", "UTF-8", "utf-8", False),
    ("utf8", TEXT.encode("utf-8"), "UTF-8", "utf-8", False),
    ("utf8_bom", b"\xef\xbb\xbf" + TEXT.encode("utf-8"), "UTF-8", "utf-8", True),
    ("empty", b"", "UTF-8", "utf-8", False),
    ("utf16_bom", TEXT.encode("utf-16"), "UTF-16", "utf-16", True),
    ("utf16_be_bom", b"\xfe\xff" + TEXT.encode("utf-16-be"), "UTF-16", "utf-16", True),
    ("utf16_le_nobom", TEXT.encode("utf-16-le"), "UTF-16", "utf-16-le", False),
    ("utf16_be_nobom", TEXT.encode("utf-16-be"), "UTF-16", "utf-16-be", False),
    ("utf32_bom_le", TEXT.encode("utf-32"), "UTF-32", "utf-32", True),
    ("utf32_bom_be", b"\x00\x00\xfe\xff" + TEXT.encode("utf-32-be"), "UTF-32", "utf-32", True),
    ("cp1252", TEXT.encode("cp1252"), "Windows-1252", "windows-1252", False),
    ("latin1", TEXT.encode("latin-1"), "Windows-1252", "windows-1252", False),       # the bytes cannot tell the two apart
    ("mac_roman", TEXT.encode("mac_roman"), "Windows-1252", "windows-1252", False),  # not recognised and not supported (D-1199): read as Windows-1252
])
def test_the_family_and_the_codec_to_propose(tmp_path, name, raw, family, encoding, bom):
    for full in (False, True):
        found = te.detect(write(tmp_path, raw, f"{name}.tsv"), full=full)
        assert (found.family, found.encoding, found.bom) == (family, encoding, bom)
        assert found.is_utf8 == (family == "UTF-8")
        assert (found.bad_byte is not None) == (family == "Windows-1252")


def test_a_utf32_mark_is_not_taken_for_utf16(tmp_path):
    # FF FE 00 00 begins with the UTF-16 little-endian mark: the longer mark has to be asked first
    assert te.detect(write(tmp_path, TEXT.encode("utf-32"))).family == "UTF-32"


def test_utf16_without_a_mark_and_without_ascii_is_a_known_limit(tmp_path):
    # `current_limits.md`: no zero byte beside an ASCII letter and no mark, so the guess does not fire; the file is still refused, under the wrong name
    for name, text in (("zh", "\u6837\u672c\t\u56fd\u5bb6\n\u4e00\t\u6311\u5a01\n"), ("el", "\u03b1\u03b2\t\u03b3\n")):
        found = te.detect(write(tmp_path, text.encode("utf-16-le"), f"{name}.tsv"), full=True)
        assert not found.is_utf8 and found.family == "Windows-1252"


def test_an_8_bit_text_is_never_decoded_with_a_substitute_character(tmp_path):
    f = write(tmp_path, b"id\tx\nS1\tab\x81cd \xe9\n")
    found = te.detect(f, full=True)
    assert "�" not in (found.line_reading or "") and "\\x81" in found.line_reading


# ---- where the first bad byte is ---------------------------------------------------------------------------------------------------------------------------

def test_the_bad_byte_has_its_position_its_line_and_its_value(tmp_path):
    found = te.detect(write(tmp_path, TEXT.encode("cp1252")), full=True)
    # the header is 18 bytes, 'S1\tNorge ' is 9 more and the first letter of the second line is the 28th byte
    assert (found.bad_byte.position, found.bad_byte.line, found.bad_byte.value) == (18 + 9, 2, 0xE6)
    assert found.line_reading == "S1\\tNorge æøå ÆØÅ"


def test_the_windows_1252_reading_of_the_line_is_the_letters(tmp_path):
    found = te.detect(write(tmp_path, "id\tcity\nS1\tTromsø\n".encode("cp1252")), full=True)
    assert found.line_reading == "S1\\tTromsø" and found.bad_byte.line == 2


@pytest.mark.parametrize("end", ["\n", "\r\n", "\r"])
def test_the_line_is_counted_for_every_kind_of_line_end(tmp_path, end):
    raw = end.join(["id\tx", "S1\ta", "S2\tb", "S3\tTromsø", ""]).encode("cp1252")
    found = te.detect(write(tmp_path, raw), full=True)
    assert found.bad_byte.line == 4 and found.line_reading == "S3\\tTromsø"


def test_a_crlf_cut_by_the_end_of_a_chunk_is_one_line_end(tmp_path, monkeypatch):
    monkeypatch.setattr(te, "CHUNK", 8)
    # the first chunk is 'abcdefg' and its CR; the second begins with the LF of that line end
    raw = "abcdefg\r\nS1\ta\r\nS2\tb\r\nS3\tTroms\u00f8\r\n".encode("cp1252")
    f = write(tmp_path, raw)
    assert raw[7:9] == b"\r\n"
    assert [(n, s, e) for n, s, e, _ in te._lines(f)] == [(1, 0, 7), (2, 9, 13), (3, 15, 19), (4, 21, 30)]
    found = te.detect(f, full=True)
    assert found.bad_byte.line == 4 and found.line_reading == "S3\\tTroms\u00f8"


def test_a_byte_after_the_first_megabyte_is_at_its_true_position(tmp_path):
    rows = b"".join(b"S%d\tNorge\n" % i for i in range(130000))
    head = b"sample_id\tcountry\n"
    assert len(rows) > 1 << 20
    f = write(tmp_path, head + rows + "S99\tNorgé\n".encode("cp1252"))
    found = te.detect(f, full=True)
    assert found.bad_byte.position == len(head) + len(rows) + len(b"S99\tNorg") and found.bad_byte.line == 130002


def test_a_byte_in_the_first_byte_of_a_chunk_and_at_the_head_boundary(tmp_path):
    f = write(tmp_path, b"a" * (te.HEAD_BYTES - 1) + b"\xf8\n")        # F8 starts no UTF-8 letter at all
    assert te.detect(f, full=False).bad_byte.position == te.HEAD_BYTES - 1
    g = write(tmp_path, b"a" * te.HEAD_BYTES + b"\xe9\n", "g.tsv")
    assert te.detect(g, full=False).is_utf8                       # past the head: not looked at when the whole file is not read
    assert te.detect(g, full=True).bad_byte.position == te.HEAD_BYTES


def test_a_two_byte_letter_cut_by_the_head_boundary_is_not_a_bad_byte(tmp_path):
    f = write(tmp_path, b"a" * (te.HEAD_BYTES - 1) + "æ".encode("utf-8") + b"\n")
    assert te.detect(f, full=False).is_utf8 and te.detect(f, full=True).is_utf8


def test_a_file_that_mixes_two_encodings_is_refused_at_its_first_bad_byte(tmp_path):
    raw = "id\tx\nS1\tTromsø\n".encode("utf-8") + "S2\tBodø\n".encode("cp1252")
    found = te.detect(write(tmp_path, raw), full=True)
    assert found.bad_byte.line == 3 and found.line_reading == "S2\\tBodø"


def test_a_long_line_is_cut_around_the_byte(tmp_path):
    long = b"x" * 500 + b"\xe9" + b"y" * 500
    found = te.detect(write(tmp_path, b"id\n" + long + b"\n"), full=True)
    assert found.line_reading.startswith("...") and found.line_reading.endswith("...") and "é" in found.line_reading
    assert len(found.line_reading) <= te.WIDTH + 6


def test_the_incomplete_letter_at_the_very_end_is_not_seen_by_detect_but_is_by_a_named_decode(tmp_path):
    f = write(tmp_path, ("id\tx\nS1\tNorg" + "æ").encode("utf-8")[:-1])
    assert te.detect(f, full=True).is_utf8                    # as before the move: the reader's own message tells it
    bad = te.decode_failure(f, "utf-8")
    assert bad is not None and bad.line == 2 and bad.value == 0xC3


# ---- a named encoding that cannot read the file -------------------------------------------------------------------------------------------------------------

def test_a_named_utf8_that_cannot_read_a_windows_file_names_line_and_byte(tmp_path):
    f = write(tmp_path, "id\tcity\nS1\tØ2\nS2\tTromsø\n".encode("cp1252"))
    bad = te.decode_failure(f, "utf-8")
    assert (bad.line, bad.value, bad.position) == (2, 0xD8, 11)       # 'id\tcity\n' is 8 bytes, 'S1\t' 3 more


def test_windows_1252_stops_at_a_byte_it_does_not_define_and_latin_1_reads_it(tmp_path):
    f = write(tmp_path, b"id\tx\nS1\tab\x81cd\n")
    bad = te.decode_failure(f, "windows-1252")
    assert (bad.line, bad.value) == (2, 0x81)
    assert te.decode_failure(f, "latin-1") is None


def test_latin_1_reads_every_file_and_utf8_text_reads_as_utf8(tmp_path):
    assert te.decode_failure(write(tmp_path, bytes(range(256)) * 3), "latin-1") is None
    assert te.decode_failure(write(tmp_path, TEXT.encode("utf-8"), "u.tsv"), "utf-8") is None


def test_a_named_utf16_that_cannot_read_gives_a_position_and_no_line(tmp_path):
    bad = te.decode_failure(write(tmp_path, "id\næ\n".encode("utf-16-le") + b"\x00\xd8"), "utf-16-le")      # a lone high surrogate
    assert bad is not None and bad.line is None and bad.position == len("id\næ\n".encode("utf-16-le"))


# ---- the preview ---------------------------------------------------------------------------------------------------------------------------------------------

def test_the_preview_shows_the_lines_with_letters_in_both_readings(tmp_path):
    f = write(tmp_path, "id\tx\nS1\tabc\nS2\tTromsø\nS3\tBodø\nS4\txæ\nS5\tyå\n".encode("cp1252"))
    shown = te.preview(f, "windows-1252")
    assert [(p.number, p.named, p.other) for p in shown.lines] == [(3, "S2\\tTromsø", "S2\\tTromsø"), (4, "S3\\tBodø", "S3\\tBodø"),
                                                                    (5, "S4\\txæ", "S4\\txæ")]       # three lines at most
    assert shown.windows_only == () and not shown.warning


def test_a_line_with_several_letters_is_shown_once(tmp_path):
    shown = te.preview(write(tmp_path, TEXT.encode("cp1252")), "windows-1252")
    assert [p.number for p in shown.lines] == [2, 3]               # line 2 holds six letters outside A to Z


def test_latin_1_named_on_a_file_with_windows_quotes_gives_the_warning_and_both_readings(tmp_path):
    f = write(tmp_path, b"id\tx\nS1\tabc\nS2\t\x93quoted\x94 Troms\xf8\nS3\tz\n")      # 93 and 94: the curly quotes of Windows-1252
    shown = te.preview(f, "latin-1")
    assert shown.warning and shown.windows_only == (0x93, 0x94) and shown.windows_only_line == 3
    line = shown.lines[0]
    assert line.number == 3 and line.named == "S2\\t\\x93quoted\\x94 Tromsø" and line.other == "S2\\t“quoted” Tromsø"
    assert not te.preview(f, "windows-1252").warning                       # the guard is for the name that cannot hold these bytes as letters


def test_a_file_without_bytes_80_to_9f_gives_no_warning_in_latin_1(tmp_path):
    f = write(tmp_path, TEXT.encode("latin-1"))
    shown = te.preview(f, "latin-1")
    assert not shown.warning and shown.windows_only == () and shown.windows_only_line is None and shown.lines


def test_the_preview_of_a_utf16_file_is_none_and_of_a_plain_ascii_file_has_no_lines(tmp_path):
    assert te.preview(write(tmp_path, TEXT.encode("utf-16")), "utf-16") is None
    assert te.preview(write(tmp_path, b"id\tx\nS1\ta\n", "a.tsv"), "utf-8").lines == ()


def test_a_preview_line_in_the_second_chunk_has_its_number(tmp_path, monkeypatch):
    monkeypatch.setattr(te, "CHUNK", 16)
    f = write(tmp_path, ("id\tx\n" + "S1\tabcdefgh\n" * 5 + "S9\tTromsø\n").encode("cp1252"))
    assert te.preview(f, "windows-1252").lines[0].number == 7


# ---- the proposal --------------------------------------------------------------------------------------------------------------------------------------------

def test_the_proposal_is_the_finding_of_the_detector_and_the_preview_in_that_encoding(tmp_path):
    f = write(tmp_path, TEXT.encode("cp1252"))
    proposal = te.propose(f)
    assert proposal.finding == te.detect(f, full=True) and proposal.encoding == "windows-1252"
    assert proposal.preview.lines[0].number == 2
    assert te.propose(write(tmp_path, TEXT.encode("utf-16"), "u.tsv")).preview is None
    assert te.propose(write(tmp_path, TEXT.encode("utf-8"), "v.tsv")).encoding == "utf-8"


def test_a_file_that_is_not_there_raises_the_os_error(tmp_path):
    with pytest.raises(OSError):
        te.detect(tmp_path / "missing.tsv")


# ---- one detector ------------------------------------------------------------------------------------------------------------------------------------------

def _source_files():
    root = Path(__file__).resolve().parents[3]
    for folder in ("libs", "app", "assets", "scripts"):
        for path in (root / folder).rglob("*.py"):
            parts = path.relative_to(root).parts
            if "tests" in parts or path.name.startswith("test_") or ".venv" in parts or "node_modules" in parts or "build" in parts:      # build/: the copy that packaging tests make
                continue
            yield path


def test_the_detector_and_the_byte_order_marks_live_only_in_text_encoding():
    owner = Path(te.__file__).resolve()
    patterns = [re.compile(r"_utf16_guess"), re.compile(r"BOM_UTF(8|16|32)"), re.compile(r"\\xef\\xbb\\xbf|\\xff\\xfe|\\xfe\\xff", re.I)]
    found = {}
    for path in _source_files():
        if path.resolve() == owner or path.name == "sandbox_windows.py":     # a script that WRITES a UTF-8 mark into a file for a Windows machine, no detection
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        for pattern in patterns:
            if pattern.search(text):
                found.setdefault(str(path), []).append(pattern.pattern)
    assert not found, f"a second detector or a second set of byte-order-mark bytes: {found}"
