"""HOME's refusal of a file that is not UTF-8 names the LINE of the first bad byte and how that line reads in Windows-1252 (TL3, D-1190; the words are PROVISIONAL).

The detection itself is `utils.text_encoding` (tested in libs/utils/tests/test_text_encoding.py); here only what ingestion says with it: the exception class that
carries the finding, the words, and that a byte after the first megabyte is told at its true position.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/ingestion/tests/test_ingest_encoding_line.py -q
"""
import pytest

from ingestion.ingestor import check_text_encoding, ingest_file
from utils.errors import IngestionError, NotUtf8Error

SCHEMA = {"null_values": [], "strip": True, "input_fields": {"sample_id": {"type": "String"}, "country": {"type": "String"}}}


def write(tmp_path, raw: bytes, name="f.tsv"):
    f = tmp_path / name
    f.write_bytes(raw)
    return f


def test_a_windows_1252_file_names_its_byte_position_and_its_line(tmp_path):
    f = write(tmp_path, "sample_id\tcountry\nS1\tNorge\nS2\tTromsø\n".encode("cp1252"))
    with pytest.raises(NotUtf8Error) as err:
        ingest_file(f, "S", SCHEMA)
    message = err.value.message
    assert "not UTF-8 text" in message and "Windows-1252" in message
    assert "position 35" in message and "line 3" in message          # the header is 18 bytes, 'S1\tNorge\n' 9, 'S2\tTroms' 8: the byte is at 18 + 9 + 8
    assert 'Tromsø' in message                                   # how that line reads in Windows-1252


def test_the_line_is_counted_for_windows_and_old_mac_line_ends_too(tmp_path):
    for end in ("\r\n", "\r"):
        f = write(tmp_path, f"sample_id\tcountry{end}S1\tNorge{end}S2\tBodø{end}".encode("cp1252"), f"le{len(end)}.tsv")
        with pytest.raises(NotUtf8Error) as err:
            check_text_encoding(f, "S", "f.tsv", full=True, as_text=True)
        assert "line 3" in err.value.message and "Bodø" in err.value.message


def test_a_byte_after_the_first_megabyte_is_at_its_true_position(tmp_path):
    rows = b"".join(b"S%d\tNorge\n" % i for i in range(130000))      # more than 1 MB of valid UTF-8
    head = b"sample_id\tcountry\n"
    f = write(tmp_path, head + rows + "S99\tNorgé\n".encode("cp1252"))
    assert len(rows) > 1 << 20
    with pytest.raises(NotUtf8Error) as err:
        ingest_file(f, "S", SCHEMA)
    position = len(head) + len(rows) + len(b"S99\tNorg")
    assert f"position {position}" in err.value.message and f"line {130001 + 1}" in err.value.message


def test_utf16_and_a_utf8_file_keep_their_own_sentences(tmp_path):
    f = write(tmp_path, "sample_id\tcountry\nS1\tNorge\n".encode("utf-16"))
    with pytest.raises(NotUtf8Error) as err:
        ingest_file(f, "S", SCHEMA)
    assert "UTF-16" in err.value.message and "line" not in err.value.message
    ok = write(tmp_path, "sample_id\tcountry\nS1\tNorgeæøå\n".encode("utf-8"), "ok.tsv")
    assert ingest_file(ok, "S", SCHEMA).collect().height == 1


def test_a_utf32_file_is_named_utf32_not_utf16(tmp_path):
    f = write(tmp_path, "sample_id\tcountry\nS1\tNorge\n".encode("utf-32"))
    with pytest.raises(NotUtf8Error) as err:
        ingest_file(f, "S", SCHEMA)
    assert "UTF-32" in err.value.message and "UTF-16" not in err.value.message


def test_the_refusal_is_still_an_ingestion_error_with_a_tip_and_carries_its_finding(tmp_path):
    f = write(tmp_path, "sample_id\tcountry\nS1\tNorgé\n".encode("cp1252"))
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "S", SCHEMA)
    assert isinstance(err.value, NotUtf8Error)
    assert "UTF-8" in err.value.tip
    assert err.value.finding.family == "Windows-1252" and err.value.finding.bad_byte.line == 2
