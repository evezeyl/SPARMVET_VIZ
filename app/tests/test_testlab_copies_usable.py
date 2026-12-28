"""What "Prepare and check files" writes is usable by every screen of the app, whatever form the input had (item 470).

One table of inputs (encodings, line ends, separators, an Excel sheet). Each holds non-ASCII letters in the headers, the ids and the values, an empty cell, a quoted value
that holds the separator and a quoted value that holds a line end. The chain is what a person does: add the file, use what the screen offers (the proposal, or the encoding
and separator she names), read, choose the id column, check, leave the line break in the cell as written, download. The written file is then read by the five readers of the
app; each must accept it and hold the intended table, cell by cell. Every value here is invented.

# @deps
# consumes: app/testlab/model.py, app/shared/file_check.py, app/modules/data_import_check.py, libs/test_lab/src/test_lab/dummy.py, libs/test_lab/src/test_lab/anonymiser.py, app/blueprint/new_recipe_flow.py
# doc: .claude/design/spaces/TEST_LAB.md (section 2)
# @end_deps
"""
import io
import zipfile
from pathlib import Path

import openpyxl
import pytest

from app.blueprint.new_recipe_flow import UploadedFiles, preview_of
from app.modules.data_import_check import Candidate, check_candidates
from app.shared.file_check import check_file
from app.testlab.model import PrepareModel
from ingestion.ingestor import ingest_file
from test_lab import dummy
from test_lab.anonymiser import Anonymiser, column_names

HEADERS = ["pr\u00f8ve_id", "\u00e6 \u00e5", "\u00e9_\u00df"]          # ø; æ å; é ß
ROWS = [["\u00f81", "", "bl\u00e5{SEP}1"], ["\u00e52", "\u00c6r\u00f8", "to{NL}linjer"], ["\u00e93", "\u00df", "x"]]
ENDS = {"lf": ["\n"], "crlf": ["\r\n"], "cr": ["\r"], "mixed": ["\r\n", "\n", "\r"]}
SCHEMA = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False, "input_fields": {h: {"type": "String"} for h in HEADERS}}

# (codec the file is saved with, encoding the person names; None: she presses "Use the proposal")
ENCODINGS = [("cp1252", "windows-1252"), ("latin-1", "latin-1"), ("utf-16", "utf-16"), ("utf-16-le", None), ("utf-16-be", None),
             ("utf-16-le", "utf-16"), ("utf-16-be", "utf-16"), ("utf-8-sig", "utf-8"), ("utf-8", "utf-8")]
CASES = [(codec, named, "lf", "\t", "\n") for codec, named in ENCODINGS]
CASES += [("utf-8", "utf-8", ends, sep, inner) for ends in ENDS for sep, inner in (("\t", "\n"), (",", "\r\n"), (";", "\r"))]
CASES += [("cp1252", "windows-1252", "cr", ";", "\n"), ("utf-16-be", "utf-16", "crlf", ";", "\n")]


def _rows(sep: str, inner: str) -> list:
    return [[v.replace("{SEP}", sep).replace("{NL}", inner) for v in row] for row in ROWS]


def _delimited(sep: str, ends: str, inner: str) -> str:
    def quoted(value: str) -> str:
        return '"' + value.replace('"', '""') + '"' if any(c in value for c in (sep, "\n", "\r", '"')) else value
    lines = [HEADERS] + _rows(sep, inner)
    return "".join(sep.join(quoted(v) for v in row) + ENDS[ends][i % len(ENDS[ends])] for i, row in enumerate(lines))


def _workbook() -> bytes:
    book = openpyxl.Workbook()
    sheet = book.active
    sheet.title = "Ark"
    for row in [HEADERS] + _rows("\t", "\n"):
        sheet.append([v if v != "" else None for v in row])
    buffer = io.BytesIO()
    book.save(buffer)
    return buffer.getvalue()


def _convert(tmp_path: Path, name: str, data: bytes, named, sep) -> Path:
    model = PrepareModel(tmp_path / "scratch", clock=lambda: "2026-01-01T00:00:00")
    model.add(name, data)
    if name.endswith(".xlsx"):
        pass
    elif named is None:
        model.use_proposal(name)
    else:
        model.set_format(name, named, sep)
    model.read_files()
    table = model.tables()[0]
    assert list(table.read.headers) == HEADERS
    model.set_id(table.label, HEADERS[0])
    model.check()
    while (item := model.item_view()) is not None:
        model.press(item.item_id, "leave")          # the line break inside the cell stays as written
    model.write()
    with zipfile.ZipFile(io.BytesIO(model.zip_bytes())) as archive:
        (copy,) = [n for n in archive.namelist() if n.endswith(".tsv") and n not in ("changes.tsv", "id_changes.tsv")]
        out = tmp_path / copy
        out.write_bytes(archive.read(copy))
    model.close()
    return out


class _OneTable:
    """What HOME's Data Import asks of the orchestrator for a recipe with one table and no stored session."""

    runs_a_copy = False

    def dataset_schemas(self, recipe_id):
        return {"T": SCHEMA}


def _every_reader_takes_it(out: Path, want: list, tmp_path: Path, monkeypatch) -> None:
    assert check_file(out, out.name, {"T": SCHEMA}).error == ""
    cells = [["" if v is None else v for v in row] for row in ingest_file(out, "T", SCHEMA).collect().rows()]
    assert cells == want                                                      # what check_file and HOME read
    monkeypatch.setattr("app.modules.data_import_check.same_file_tables", lambda *_: {})
    monkeypatch.setattr("app.modules.data_import_check.missing_copies", lambda *_: {})
    monkeypatch.setattr("app.modules.data_import_check._metadata_update_context", lambda *_: None)
    monkeypatch.setattr("app.modules.data_import_check.identical_metadata_refusal", lambda *_: "")
    (verdict,) = check_candidates(_OneTable(), "r", [Candidate(out.name, out, "T")])
    assert verdict.error == ""
    table = dummy.read_table(out, name=out.name, separator="\t", id_column=HEADERS[0])      # as the Dummy data screen reads it
    assert list(table.headers) == HEADERS and [list(r) for r in table.rows] == want
    assert column_names(out, out.name) == HEADERS                                           # as the Anonymise screen reads it
    anonymised, mapping = Anonymiser().anonymise(out, id_column=HEADERS[0])
    assert anonymised.columns == ["anon_" + HEADERS[0], *HEADERS[1:]]
    assert sorted(list(r[1:]) for r in anonymised.rows()) == sorted(r[1:] for r in want)
    assert sorted(mapping["original_" + HEADERS[0]].to_list()) == sorted(r[0] for r in want)
    uploaded = UploadedFiles(tmp_path)                                                      # "New recipe from data files"
    uploaded.add(out.name, out.read_bytes())
    (info,) = uploaded.read()
    shown = preview_of(info, 10)
    assert list(shown.headers) == HEADERS and [list(r) for r in shown.first_rows] == want and shown.rows == len(want)
    uploaded.close()


@pytest.mark.parametrize("codec, named, ends, sep, inner", CASES, ids=[f"{c}-{n or 'proposal'}-{e}-{ord(s)}" for c, n, e, s, _ in CASES])
def test_the_copy_of_a_text_file_is_usable_everywhere(tmp_path, monkeypatch, codec, named, ends, sep, inner):
    data = _delimited(sep, ends, inner).encode(codec)
    name = "data.tsv" if sep == "\t" else "data.csv"
    out = _convert(tmp_path, name, data, named, sep)
    assert out.read_bytes().decode("utf-8").startswith(HEADERS[0] + "\t")
    _every_reader_takes_it(out, _rows(sep, inner), tmp_path, monkeypatch)


def test_the_copy_of_an_excel_sheet_is_usable_everywhere(tmp_path, monkeypatch):
    out = _convert(tmp_path, "data.xlsx", _workbook(), None, None)
    _every_reader_takes_it(out, _rows("\t", "\n"), tmp_path, monkeypatch)
