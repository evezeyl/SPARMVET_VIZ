"""Every data copy the lab writes is UTF-8, LF line ends, tab-separated, and HOME's own reader reads it back with the same values (item 348 (c); TEST_LAB.md section 2; D-1164).

The input is a Windows-1252 file with semicolons and CRLF line ends that holds `ø` in a header and in values. The chain is what a user does: Prepare and check files (through the
screen's model, so the files are those of the download), then Anonymise the prepared copy, then Dummy data from the prepared copy. Every value here is invented.

A dummy copy made from a `.csv` file is written tab-separated with the ending `.tsv` and says so. Not covered: the mapping files (`#` lines and then a table) are records, not data copies.

# @deps
# consumes: app/testlab/model.py, libs/test_lab/src/test_lab/anonymiser.py, libs/test_lab/src/test_lab/dummy.py, libs/ingestion/src/ingestion/ingestor.py (ingest_file)
# doc: .claude/design/spaces/TEST_LAB.md (section 2)
# @end_deps
"""
import io
import zipfile

import polars as pl
import pytest

from app.testlab.model import PrepareModel
from ingestion.ingestor import ingest_file
from test_lab import dummy
from test_lab.anonymiser import Anonymiser, separate_outputs

HEADER = ["sample_id", "kommune_\u00f8", "note"]
ROWS = [["S001", "Troms\u00f8", "bl\u00e5 1,5"], ["S002", "Bod\u00f8", "\u00c6r\u00f8"], ["S003", "\u00d8rsta", "x"]]


def _read_copy(data: bytes, tmp_path, name: str) -> tuple:
    """The bytes of a written copy: check the form, then read them with HOME's reader (every column text, no strip)."""
    assert not data.startswith(b"\xef\xbb\xbf"), f"{name}: byte-order mark"
    assert b"\r" not in data, f"{name}: a line end other than LF"
    text = data.decode("utf-8")
    assert text.endswith("\n") and "\t" in text.split("\n")[0], f"{name}: not tab-separated"
    path = tmp_path / "read" / name.replace("/", "_")
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(data)
    headers = text.split("\n")[0].split("\t")
    schema = {"null_values": [], "strip": False, "input_fields": {h: {"type": "String"} for h in headers}}
    frame = ingest_file(path, "T", schema).collect()
    assert frame.columns == headers, name
    return headers, [["" if v is None else v for v in row] for row in frame.rows()]


def _prepared(tmp_path) -> bytes:
    """The corrected copy of a Windows-1252, semicolon, CRLF file, as the screen's download holds it."""
    source = "".join(";".join(r) + "\r\n" for r in [HEADER, *ROWS]).encode("cp1252")
    model = PrepareModel(tmp_path / "scratch", clock=lambda: "2026-01-01T00:00:00")
    model.add("kommuner.csv", source)
    model.set_format("kommuner.csv", "windows-1252", ";")
    model.read_files()
    model.set_id("kommuner.csv", "sample_id")
    model.check()
    assert model.item_view() is None, "this input has nothing to decide"
    model.write()
    with zipfile.ZipFile(io.BytesIO(model.zip_bytes())) as zf:
        for name in zf.namelist():
            if name.endswith(".tsv") and name != "kommuner.tsv":          # changes.tsv, id_changes.tsv: tables too
                _read_copy(zf.read(name), tmp_path, name)
        return zf.read("kommuner.tsv")


def test_the_prepared_copy_is_utf8_lf_tab_and_home_reads_the_same_values(tmp_path):
    headers, rows = _read_copy(_prepared(tmp_path), tmp_path, "kommuner.tsv")
    assert headers == HEADER and rows == ROWS


def test_the_anonymised_copy_of_a_prepared_copy_is_read_back(tmp_path):
    prepared = tmp_path / "kommuner.tsv"
    prepared.write_bytes(_prepared(tmp_path))
    out = tmp_path / "anon"
    Anonymiser().anonymise(prepared, id_column="sample_id", out_dir=out)
    share, _ = separate_outputs(out)
    headers, rows = _read_copy((share / "anonymised_kommuner.tsv").read_bytes(), tmp_path, "anonymised_kommuner.tsv")
    expected = pl.read_csv(share / "anonymised_kommuner.tsv", separator="\t", infer_schema=False)
    assert headers == expected.columns and "kommune_\u00f8" in headers
    assert sorted(r[headers.index("kommune_\u00f8")] for r in rows) == sorted(r[1] for r in ROWS)
    assert sorted(r[headers.index("note")] for r in rows) == sorted(r[2] for r in ROWS)


def test_the_dummy_copy_of_a_prepared_copy_is_read_back(tmp_path):
    prepared = tmp_path / "kommuner.tsv"
    prepared.write_bytes(_prepared(tmp_path))
    table = dummy.read_table(prepared, id_column="sample_id")
    result = dummy.make_dummy([table], 1)
    files = dummy.output_files(result, [table])
    headers, rows = _read_copy(files["kommuner_dummy.tsv"], tmp_path, "kommuner_dummy.tsv")
    assert headers == HEADER
    assert rows == [list(r) for r in result.tables[0].rows]
    assert {r[1] for r in rows} <= {r[1] for r in ROWS}, "the values are picked from the file, letters unchanged"


def test_the_dummy_copy_made_from_a_comma_file_is_tab_separated_and_named_tsv(tmp_path):
    source = tmp_path / "kommuner.csv"
    source.write_bytes(("\n".join(['sample_id,kommune_\u00f8,note', 'S001,Troms\u00f8,"bl\u00e5 1,5"', 'S002,Bod\u00f8,\u00c6r\u00f8']) + "\n").encode("utf-8"))
    table = dummy.read_table(source, id_column="sample_id")
    result = dummy.make_dummy([table], 1)
    files = dummy.output_files(result, [table])
    assert sorted(files) == sorted([dummy.RECORD_NAME, "kommuner_dummy.tsv"])
    headers, rows = _read_copy(files["kommuner_dummy.tsv"], tmp_path, "kommuner_dummy.tsv")
    assert headers == HEADER and rows == [list(r) for r in result.tables[0].rows]
    said = result.plan.written_as
    assert len(said) == 1 and "kommuner.csv" in said[0] and "kommuner_dummy.tsv" in said[0] and "tab" in said[0]
    assert said[0] in dummy.format_plan(result.plan), "the command says it too"


def test_a_tab_separated_tsv_file_needs_no_such_sentence(tmp_path):
    source = tmp_path / "a.tsv"
    source.write_bytes(b"sample_id\tv\nS1\t1\n")
    assert dummy.plan([dummy.read_table(source, id_column="sample_id")]).written_as == ()


def test_two_files_that_would_be_written_under_one_name_are_refused(tmp_path):
    (tmp_path / "a.tsv").write_bytes(b"sample_id\tv\nS1\t1\n")
    (tmp_path / "A.csv").write_bytes(b"sample_id,v\nS1,1\n")
    tables = [dummy.read_table(tmp_path / "a.tsv", id_column="sample_id"), dummy.read_table(tmp_path / "A.csv", id_column="sample_id")]
    with pytest.raises(dummy.DummyRefused, match="one name"):
        dummy.make_dummy(tables, 1)
