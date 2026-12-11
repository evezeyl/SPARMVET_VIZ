"""HOME's ingestion and TEST_LAB's proposal ask ONE detector (TL3; design section 13, "detector agreement"; D-1164, D-1190).

What is checked on every encoding fixture: what `ingest_file` and `validate_read` say about the encoding of the file is what `utils.text_encoding.detect` finds (refused
or not, and the family named), TEST_LAB's proposal names the same family, and ingestion really calls the detector (a changed detector changes ingestion's verdict).
That nothing else in the source tree detects an encoding is checked in libs/utils/tests/test_text_encoding.py.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/ingestion/tests/test_encoding_detector_agreement.py -q
"""
import pytest

from ingestion.ingestor import ingest, ingest_file, validate_read
from utils import text_encoding
from utils.errors import IngestionError, NotUtf8Error

SCHEMA = {"null_values": [], "strip": True, "input_fields": {"sample_id": {"type": "String"}, "country": {"type": "String"}}}
TEXT = "sample_id\tcountry\nS1\tNorge æøå ÆØÅ\nS2\tTromsø\n"
LONG = b"".join(b"S%d\tNorge\n" % i for i in range(12000))

FIXTURES = {
    "utf8": TEXT.encode("utf-8"),
    "utf8_bom": b"\xef\xbb\xbf" + TEXT.encode("utf-8"),
    "utf16_bom": TEXT.encode("utf-16"),
    "utf16_le_nobom": TEXT.encode("utf-16-le"),
    "utf16_be_nobom": TEXT.encode("utf-16-be"),
    "utf32_bom": TEXT.encode("utf-32"),
    "cp1252": TEXT.encode("cp1252"),
    "latin1": TEXT.encode("latin-1"),
    "cp1252_quotes": "sample_id\tcountry\nS1\t“Norge” – x\n".encode("cp1252"),
    "latin1_byte_81": b"sample_id\tcountry\nS1\tab\x81cd\n",
    "mac_roman": TEXT.encode("mac_roman"),
    "crlf_cp1252": TEXT.replace("\n", "\r\n").encode("cp1252"),
    "bad_after_64kb": b"sample_id\tcountry\n" + LONG + "S99\tNorgé\n".encode("cp1252"),
    "mixed": "sample_id\tcountry\nS1\tTromsø\n".encode("utf-8") + "S2\tBodø\n".encode("cp1252"),
}


def home_family(path):
    """What HOME's ingestion says about the encoding of the file: the family it names, or "UTF-8" when it does not refuse the file for its encoding."""
    try:
        validate_read(ingest(path, "S", SCHEMA), "S", path.name, path=path)
    except NotUtf8Error as err:
        return err.finding.family, err.message
    except IngestionError:
        pass                                        # another refusal (a header, a byte-order mark in the header): not about the encoding
    return "UTF-8", ""


@pytest.mark.parametrize("name", sorted(FIXTURES))
def test_home_and_the_detector_and_the_proposal_agree(tmp_path, name):
    f = tmp_path / f"{name}.tsv"
    f.write_bytes(FIXTURES[name])
    found = text_encoding.detect(f, full=True)
    family, message = home_family(f)
    assert family == found.family
    assert text_encoding.propose(f).finding == found and text_encoding.propose(f).finding.family == family
    if family != "UTF-8":
        assert family in message or (family == "Windows-1252" and "Windows-1252 or Latin-1" in message)
        with pytest.raises(NotUtf8Error):
            ingest_file(f, "S", SCHEMA)


def test_ingestion_calls_the_detector_so_a_changed_detector_changes_its_verdict(tmp_path, monkeypatch):
    f = tmp_path / "ok.tsv"
    f.write_bytes(TEXT.encode("utf-8"))
    assert ingest_file(f, "S", SCHEMA).collect().height == 2
    lie = text_encoding.Finding("UTF-16", "utf-16")
    monkeypatch.setattr(text_encoding, "detect", lambda path, full=False: lie)
    with pytest.raises(NotUtf8Error, match="UTF-16"):
        ingest_file(f, "S", SCHEMA)
