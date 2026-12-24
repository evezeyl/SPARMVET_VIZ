"""TEST_LAB keeps the special characters of a file (TEST-LAB-KEEP-SPECIAL-CHARS; D-1297, D-1283): letters such as æ, ø, å, ö, é and letters that are not Latin
come out as they went in, in cells, column names, sheet names and file names, in every tool that reads a file: Prepare and check files (text and Excel),
Dummy data and Anonymise. A text file is read in the encoding the user names; Dummy data and Anonymise read UTF-8 and refuse other bytes.

# @deps
# consumes: libs/test_lab/src/test_lab/assistant.py, reading.py, dummy.py, anonymiser.py
# @end_deps
"""
import pytest
from openpyxl import Workbook

from test_lab import assistant, cleaning, dummy
from test_lab.anonymiser import Anonymiser, read_mapping_file
from test_lab.assistant import Run, Source
from test_lab.cleaning import Table
from test_lab.reading import ReadRefused, automatic, read_text, read_workbook

LATIN = "æøåÆØÅöéß"
OTHER = "ΩЖ中"
HEADERS = ("sample_id", "sted_ø", "note")


def _rows(extra: str) -> list:
    return [("blå1", "Tromsø", LATIN + extra), ("Åse2", "Málaga", "é ö" + extra)]


def _text(rows) -> str:
    return "".join("\t".join(r) + "\n" for r in [HEADERS, *rows])


def _copy_of(run: Run, out) -> tuple:
    if any(v == assistant.PENDING for v in run.kind_states().values()):
        run.accept_fixes()
    assert not run.open_items(), run.open_items()
    run.write(out)
    copies = [p for p in out.iterdir() if p.suffix == ".tsv" and p.name not in assistant.RECORD_FILES]
    assert len(copies) == 1, copies
    return copies[0].name, copies[0].read_bytes()


@pytest.mark.parametrize("encoding, extra", [("utf-8", OTHER), ("utf-8-sig", OTHER), ("utf-16", OTHER), ("cp1252", ""), ("latin-1", "")])
def test_prepare_writes_the_letters_it_read_in_cells_column_names_and_the_file_name(tmp_path, encoding, extra):
    source = tmp_path / "prøve_å.tsv"
    source.write_bytes(_text(_rows(extra)).encode(encoding))
    run = Run([Source(source, Table(automatic(read_text(source, encoding)), id_column="sample_id"))])
    name, data = _copy_of(run, tmp_path / "out")
    assert name == "prøve_å.tsv"
    assert data.decode("utf-8") == _text(_rows(extra))


def test_prepare_reads_the_letters_of_an_excel_file_and_its_sheet_name(tmp_path):
    book = Workbook()
    sheet = book.active
    sheet.title = "Arkø"
    for row in [HEADERS, *_rows(OTHER)]:
        sheet.append(list(row))
    book.save(tmp_path / "bok_æ.xlsx")
    table = read_workbook(tmp_path / "bok_æ.xlsx").tables[0]
    assert table.name == "bok_æ_Arkø" and table.headers == HEADERS and list(table.rows) == _rows(OTHER)
    run = Run([Source(tmp_path / "bok_æ.xlsx", Table(automatic(table), id_column="sample_id"))])
    name, data = _copy_of(run, tmp_path / "out")
    assert name == "bok_æ_Arkø.tsv" and data.decode("utf-8") == _text(_rows(OTHER))


def test_dummy_data_keeps_the_letters_of_column_names_values_and_file_names(tmp_path):
    source = tmp_path / "prøve_å.tsv"
    source.write_bytes(_text(_rows(OTHER)).encode("utf-8"))
    tables = [dummy.read_table(source, id_column="sample_id")]
    files = dummy.output_files(dummy.make_dummy(tables, seed=3), tables)
    lines = [line.split("\t") for line in files["prøve_å_dummy.tsv"].decode("utf-8").splitlines()]
    assert tuple(lines[0]) == HEADERS
    for column in (1, 2):                                   # picked from the real values of the column: each comes out whole
        assert {line[column] for line in lines[1:]} <= {row[column] for row in _rows(OTHER)}


def test_anonymise_keeps_the_letters_and_the_mapping_gives_the_ids_back(tmp_path):
    source = tmp_path / "prøve_å.tsv"
    source.write_bytes(_text(_rows(OTHER)).encode("utf-8"))
    out = tmp_path / "out"
    Anonymiser().anonymise(source, id_column="sample_id", personal_columns=["sted_ø"], out_dir=out)
    anonymised = (out / "anonymised_prøve_å.tsv").read_text(encoding="utf-8")
    assert anonymised.splitlines()[0] == "anon_sample_id\tnote" and LATIN + OTHER in anonymised
    mapping, _ = read_mapping_file(out / "mapping_sample_id.tsv")
    assert {"blå1", "Åse2"} <= set(mapping.to_series(0))
    assert "Tromsø" in (out / "mapping_sample_id.tsv").read_text(encoding="utf-8")


@pytest.mark.parametrize("encoding", ["cp1252", "latin-1"])
def test_dummy_data_and_anonymise_refuse_another_encoding_and_never_replace_a_letter(tmp_path, encoding):
    source = tmp_path / "old.tsv"
    source.write_bytes(_text(_rows("")).encode(encoding))
    with pytest.raises(dummy.DummyRefused, match="cannot be read as utf-8"):
        dummy.read_table(source)
    with pytest.raises(ReadRefused, match="cannot be read as utf-8"):
        Anonymiser().anonymise(source, id_column="sample_id", out_dir=tmp_path / "out")
    assert not (tmp_path / "out").exists()
