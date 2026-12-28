"""A file whose lines end with a carriage return only is refused, with why and how to convert it (D-1882); everything else is read as before."""
import pytest

from ingestion.ingestor import ingest, ingest_file, validate_read
from utils import text_encoding
from utils.errors import IngestionError, OldLineEndsError

SCHEMA = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False, "input_fields": {"id": {"type": "String"}, "note": {"type": "String"}}}

OLD = {
    "rows": b"id\tnote\rx1\tone\rx2\ttwo\r",
    "no_end_after_the_last_row": b"id\tnote\rx1\tone",
    "header_line_only_with_an_end": b"id\tnote\r",
    "byte_order_mark": b"\xef\xbb\xbfid\tnote\rx1\tone\r",
    "quoted_field_holds_a_line_feed": b'id\tnote\rx1\t"a\nb"\r',
    "quote_in_the_middle_of_a_value": b'id\tnote\rx1\t5"\rx2\ttwo\r',
}
NOT_OLD = {
    "lf": b"id\tnote\nx1\tone\n",
    "crlf": b"id\tnote\r\nx1\tone\r\n",
    "header_only_without_end": b"id\tnote",
    "empty": b"",
    "carriage_return_in_quotes": b'id\tnote\nx1\t"a\rb"\n',
    "carriage_return_in_quotes_with_a_doubled_quote": b'id\tnote\nx1\t"a ""\r"" b"\n',
    "carriage_return_in_quotes_in_a_header_without_end": b'id\t"no\rte"',
    "mixed_lf_first": b"id\tnote\nx1\tone\rx2\ttwo\r",
    "mixed_cr_first": b"id\tnote\rx1\tone\nx2\ttwo\n",
}


def _file(tmp_path, data: bytes, name: str = "made_up.tsv"):
    path = tmp_path / name
    path.write_bytes(data)
    return path


@pytest.mark.parametrize("data", OLD.values(), ids=OLD.keys())
def test_old_line_ends_are_recognised(tmp_path, data):
    assert text_encoding.only_cr_line_ends(_file(tmp_path, data))


@pytest.mark.parametrize("data", NOT_OLD.values(), ids=NOT_OLD.keys())
def test_other_files_are_not_taken_for_old_ones(tmp_path, data):
    assert not text_encoding.only_cr_line_ends(_file(tmp_path, data))


def test_a_long_file_is_judged_across_the_blocks(tmp_path, monkeypatch):
    monkeypatch.setattr(text_encoding, "CHUNK", 4)
    for data in OLD.values():
        assert text_encoding.only_cr_line_ends(_file(tmp_path, data)), data
    for data in NOT_OLD.values():
        assert not text_encoding.only_cr_line_ends(_file(tmp_path, data)), data


@pytest.mark.parametrize("read", [lambda p: ingest(p, "t", SCHEMA), lambda p: ingest_file(p, "t", SCHEMA),
                                  lambda p: validate_read(None, "t", p.name, path=p)], ids=["ingest", "ingest_file", "validate_read"])
def test_every_way_a_file_is_read_refuses_it_with_why_and_how(tmp_path, read):
    with pytest.raises(OldLineEndsError) as caught:
        read(_file(tmp_path, OLD["rows"]))
    assert "made_up.tsv" in str(caught.value) and "carriage return" in str(caught.value) and "one line" in str(caught.value)
    assert "CSV UTF-8 (Comma delimited)" in caught.value.tip


def test_an_empty_table_with_usual_ends_stays_accepted(tmp_path):
    assert ingest_file(_file(tmp_path, b"id\tnote\n"), "t", SCHEMA).collect().height == 0


def test_a_carriage_return_in_a_quoted_value_is_read(tmp_path):
    table = ingest_file(_file(tmp_path, NOT_OLD["carriage_return_in_quotes"]), "t", SCHEMA).collect()
    assert table["note"].to_list() == ["a\rb"]


def test_the_refusal_is_an_ingestion_error(tmp_path):
    with pytest.raises(IngestionError):
        ingest_file(_file(tmp_path, OLD["rows"]), "t", SCHEMA)
