"""`ingest_file`: the read of one candidate file, the same read as `ingest`, followed by one full read (the Data Import check, D-0034, DEC24, DEC25, D-0050).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/ingestion/tests/test_ingest_file.py -q
"""
import polars as pl
import pytest

from ingestion.ingestor import file_kind, ingest, ingest_file
from utils.errors import IngestionError

SCHEMA = {
    "null_values": [], "strip": False,
    "input_fields": {
        "sample_id": {"original_name": "Sample ID", "type": "String"},
        "score": {"type": "Int64"},
    },
}


def write(path, text):
    path.write_text(text)
    return path


def test_it_reads_a_file_exactly_as_the_ingestor_does(tmp_path):
    f = write(tmp_path / "S.tsv", "Sample ID\tscore\textra\ns1\t5\tx\ns2\t7\ty\n")
    expected = ingest(f, "S", SCHEMA)
    got = ingest_file(f, "S", SCHEMA)
    assert got.collect().equals(expected.collect()) and got.collect_schema().names() == ["sample_id", "score"]


def test_it_ignores_the_source_block_of_the_schema(tmp_path):
    f = write(tmp_path / "S.tsv", "Sample ID\tscore\ns1\t5\n")
    got = ingest_file(f, "S", {**SCHEMA, "source": {"type": "local_tsv", "path": str(tmp_path / "nowhere.tsv")}})
    assert got.collect()["score"].to_list() == [5]


def test_a_slug_header_is_refused_with_the_expected_headers(tmp_path):
    f = write(tmp_path / "S.tsv", "sample_id\tscore\ns1\t5\n")
    with pytest.raises(IngestionError, match=r"expected file headers: \['Sample ID'\]"):
        ingest_file(f, "S", SCHEMA)


def test_a_value_that_does_not_fit_names_the_column_and_the_value(tmp_path):
    f = write(tmp_path / "S.tsv", "Sample ID\tscore\ns1\tfive\n")
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "S", SCHEMA)
    assert "'score'" in str(err.value) and "'five'" in str(err.value)


def test_an_empty_file_names_the_file_given_not_the_temporary_path(tmp_path):
    f = write(tmp_path / "0.tsv", "")
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "S", SCHEMA, file_name="my_upload.tsv")
    assert "my_upload.tsv" in str(err.value) and "0.tsv" not in str(err.value)


def test_the_kind_decides_the_read_not_the_name_of_a_temporary_file(tmp_path):
    f = tmp_path / "upload_without_suffix"
    pl.DataFrame({"Sample ID": ["a"], "score": ["3"]}).write_parquet(f)
    assert file_kind(f) == "tsv" and file_kind(tmp_path / "x.parquet") == "parquet"
    got = ingest_file(f, "S", SCHEMA, kind="parquet")
    assert got.collect()["score"].to_list() == [3]
    with pytest.raises(IngestionError):
        ingest_file(f, "S", SCHEMA)          # read as text: not a table


TEXT_SCHEMA = {"null_values": [], "strip": False, "input_fields": {"id": {"type": "String"}, "v": {"type": "String"}}}

DAMAGED = [
    ("extra field, String-only", TEXT_SCHEMA, b"id\tv\na\tb\nc\td\textra\n"),
    ("extra field, typed", SCHEMA, b"Sample ID\tscore\ns1\t5\ns2\t7\textra\n"),
    ("unterminated quote, String-only", TEXT_SCHEMA, b'id\tv\na\t"b\nc\td\n'),
    ("unterminated quote, typed", SCHEMA, b'Sample ID\tscore\n"s1\t5\ns2\t7\n'),
]


@pytest.mark.parametrize("label,schema,content", DAMAGED, ids=[d[0] for d in DAMAGED])
def test_the_whole_file_is_read_so_damage_outside_the_header_and_the_typed_columns_is_refused(tmp_path, label, schema, content):
    f = tmp_path / "x.tsv"
    f.write_bytes(content)
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "D", schema, file_name="my_upload.tsv")
    assert "my_upload.tsv" in str(err.value) and "cannot be read in full" in str(err.value)
    assert "ComputeError" not in str(err.value) and "Failed to read" not in str(err.value)
    assert "UTF-8" in err.value.tip and "tab-separated fields" in err.value.tip


@pytest.mark.parametrize("schema,content", [(TEXT_SCHEMA, b"id\tv\na\tb\xff\n"), (SCHEMA, b"Sample ID\tscore\ns\xff\t5\n")])
def test_a_byte_that_is_not_utf8_is_named_as_the_encoding_with_the_file_given(tmp_path, schema, content):
    f = tmp_path / "x.tsv"
    f.write_bytes(content)
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "D", schema, file_name="my_upload.tsv")
    assert "my_upload.tsv" in str(err.value) and "not UTF-8" in str(err.value)
    assert "UTF-8" in err.value.tip


def test_the_engines_own_ingest_is_unchanged_it_stays_lazy_and_fails_only_when_the_table_is_collected(tmp_path):
    f = tmp_path / "x.tsv"
    f.write_bytes(b"id\tv\na\tb\nc\td\textra\n")
    lf = ingest(f, "D", TEXT_SCHEMA)
    with pytest.raises(Exception, match="more fields"):
        lf.collect()


def test_a_rule_of_the_recipe_keeps_its_own_text_and_a_readable_file_returns_a_lazy_table(tmp_path):
    f = write(tmp_path / "S.tsv", "Sample ID\tscore\ns1\tfive\n")
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "S", SCHEMA)
    assert "cannot be read in full" not in str(err.value) and "values that do not fit the declared type" in str(err.value)
    g = write(tmp_path / "G.tsv", "Sample ID\tscore\ns1\t5\n")
    assert isinstance(ingest_file(g, "S", SCHEMA), pl.LazyFrame)


def test_an_empty_file_is_empty_in_plain_words(tmp_path):
    f = write(tmp_path / "0.tsv", "")
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "S", SCHEMA, file_name="my_upload.tsv")
    assert str(err.value) == "The file 'my_upload.tsv' is empty: it has no header line and no rows." and "NoDataError" not in str(err.value)


# D-1177: a file that is not UTF-8 is refused with the encoding named, before the column check (PROVISIONAL wording)
ENC_SCHEMA = {"null_values": [], "strip": True,
              "input_fields": {"sample_id": {"type": "String"}, "country": {"type": "String"}}}
ENC_TEXT = "sample_id\tcountry\nS1\tNorgeæøå\n"


@pytest.mark.parametrize("name,raw", [
    ("utf16_bom", ENC_TEXT.encode("utf-16")),
    ("utf16_le_nobom", ENC_TEXT.encode("utf-16-le")),
    ("utf16_be_nobom", ENC_TEXT.encode("utf-16-be")),
])
def test_utf16_gives_the_encoding_sentence_not_the_column_message(tmp_path, name, raw):
    f = tmp_path / f"{name}.tsv"
    f.write_bytes(raw)
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "S", ENC_SCHEMA)
    assert "UTF-16" in err.value.message and "not UTF-8" in err.value.message
    assert "not found" not in err.value.message and "UTF-8" in err.value.tip


def test_cp1252_in_the_data_gives_the_encoding_sentence(tmp_path):
    f = tmp_path / "cp.tsv"
    f.write_bytes("sample_id\tcountry\nS1\tNorgé ø\n".encode("cp1252"))
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "S", ENC_SCHEMA)
    assert "not UTF-8" in err.value.message and "Windows-1252" in err.value.message


def test_cp1252_in_the_header_gives_the_encoding_sentence_in_ingest_too(tmp_path):
    f = tmp_path / "cph.tsv"
    f.write_bytes("sample_id\tpaís\nS1\tx\n".encode("cp1252"))
    with pytest.raises(IngestionError, match="not UTF-8"):
        ingest(f, "S", ENC_SCHEMA)


def test_utf8_with_norwegian_letters_reads_fine(tmp_path):
    f = tmp_path / "ok.tsv"
    f.write_text(ENC_TEXT, encoding="utf-8")
    assert ingest_file(f, "S", ENC_SCHEMA).collect()["country"].to_list() == ["Norgeæøå"]


def test_utf8_with_a_bom_reads_fine(tmp_path):
    f = tmp_path / "bom.tsv"
    f.write_bytes(b"\xef\xbb\xbf" + ENC_TEXT.encode("utf-8"))
    frame = ingest_file(f, "S", ENC_SCHEMA).collect()
    assert frame.height == 1
    assert frame.columns == ["sample_id", "country"]        # the mark is not part of the first column name (the user guide says a BOM file works)
    assert frame["country"].to_list() == ["Norgeæøå"]


def test_utf8_with_a_missing_column_keeps_the_column_message(tmp_path):
    f = tmp_path / "miss.tsv"
    f.write_text("sample_id\tother\nS1\tx\n", encoding="utf-8")
    with pytest.raises(IngestionError) as err:
        ingest_file(f, "S", ENC_SCHEMA)
    assert "not UTF-8" not in err.value.message and "country" in err.value.message


def _long_file(tmp_path, tail: bytes):
    f = tmp_path / "long.tsv"
    rows = b"".join(b"S%d\tNorge\n" % i for i in range(12000))      # well over 64 KB of valid UTF-8
    assert len(rows) > 70000
    f.write_bytes(b"sample_id\tcountry\n" + rows + tail)
    return f


def test_a_non_utf8_byte_after_64kb_gets_the_encoding_message_in_validate_read(tmp_path):
    from ingestion.ingestor import validate_read
    f = _long_file(tmp_path, "S99\tNorgé\n".encode("cp1252"))
    lf = ingest(f, "S", ENC_SCHEMA)          # the head is fine: the lazy read does not see the byte
    with pytest.raises(IngestionError, match="not UTF-8 text") as err:
        validate_read(lf, "S", "my.tsv", path=f)
    assert "cannot be read in full" not in err.value.message
    with pytest.raises(IngestionError, match="not UTF-8 text"):
        ingest_file(f, "S", ENC_SCHEMA)

