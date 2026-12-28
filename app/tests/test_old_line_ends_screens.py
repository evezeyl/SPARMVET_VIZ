"""The screens say the same about a file whose lines end with a carriage return only (D-1882), and Test Lab is named only because it converts such a file."""
import io
import zipfile

import pytest

from app.blueprint.scaffold import ScaffoldRefused, check_readable
from app.shared.file_check import TEST_LAB_WAY_OUT_LINES, check_file
from app.testlab.model import PrepareModel
from test_lab.anonymiser import column_names

DATA = b"id\tnote\rx1\tone\rx2\ttwo\r"
SCHEMA = {"source": {"type": "local_tsv"}, "null_values": [], "strip": False, "input_fields": {"id": {"type": "String"}, "note": {"type": "String"}}}


def _file(tmp_path, data=DATA):
    path = tmp_path / "made_up.tsv"
    path.write_bytes(data)
    return path


@pytest.mark.parametrize("offered", [False, True])
def test_data_import_refuses_and_names_test_lab_only_where_it_is_offered(tmp_path, offered):
    error = check_file(_file(tmp_path), "made_up.tsv", {"t": SCHEMA}, test_lab_offered=offered).error
    assert "carriage return" in error
    assert (TEST_LAB_WAY_OUT_LINES in error) is offered and ("Test Lab" in error) is offered


def test_a_new_recipe_in_blueprint_refuses_it_in_the_same_words(tmp_path):
    with pytest.raises(ScaffoldRefused, match="carriage return"):
        check_readable(_file(tmp_path), "t")


def test_test_lab_converts_the_file_into_one_the_app_reads(tmp_path):
    model = PrepareModel(tmp_path / "scratch", clock=lambda: "2026-01-01T00:00:00")
    model.add("made_up.tsv", DATA)
    model.set_format("made_up.tsv", "utf-8", "\t")
    model.read_files()
    table = model.tables()[0]
    model.set_id(table.label, "id")
    model.check()
    assert model.item_view() is None
    model.write()
    with zipfile.ZipFile(io.BytesIO(model.zip_bytes())) as archive:
        copy = archive.read("made_up.tsv")
    model.close()
    out = _file(tmp_path, copy)
    assert check_file(out, out.name, {"t": SCHEMA}).error == ""
    assert b"\r" not in copy and copy.count(b"\n") == 3


def test_the_anonymise_screen_shows_the_columns_of_such_a_file(tmp_path):
    assert column_names(_file(tmp_path), "made_up.tsv") == ["id", "note"]
