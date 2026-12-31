"""The separator in doubt on the TEST_LAB screens (Dummy data, Anonymise, Prepare and check files): the user's file is named and the way out works (D-0050).

The screen tools are driven through the real `define_server`, as in `test_testlab_drawn_for.py`; an upload is stored under another name than the user's, as Shiny does.

# @deps
# consumes: app/handlers/test_lab_handlers.py, app/testlab/model.py, libs/test_lab/src/test_lab/anonymiser.py, libs/test_lab/src/test_lab/dummy.py
# @end_deps
"""
import io
import zipfile

import pytest
from shiny import reactive

from app.testlab import choices, words
from app.testlab.model import PrepareModel
from app.tests.test_testlab_drawn_for import _dummy_controls, _said, _server, _upload, _zip
from test_lab import dummy
from test_lab.anonymiser import Anonymiser, column_names


def _upload_tsv(tmp_path, folder, text) -> list:
    (tmp_path / folder).mkdir()
    path = tmp_path / folder / "0.tsv"
    path.write_text(text, encoding="utf-8")
    return [{"name": "b.tsv", "datapath": str(path), "size": path.stat().st_size}]


def _results(tmp_path, monkeypatch, folder, text, upload=_upload):
    now = upload(tmp_path, folder, text)
    made = _server({"tl_anon_file": now, "tl_anon_run": 1, "tl_dummy_files": now, "tl_dummy_generate": 1}, monkeypatch)
    with reactive.isolate():
        return made, made["_anon_result"](), made["_dummy_result"]()


@pytest.mark.parametrize("text", ["", "lab, no;id\n1,5;ID77\n", "a,b\n1\n"], ids=["empty", "separator", "width"])
def test_the_screens_name_the_users_file_and_not_the_upload(tmp_path, monkeypatch, text):
    made, anon, dummy_ = _results(tmp_path, monkeypatch, "u", text)
    for said in (anon["error"], dummy_["error"], _said(made, "tl_anon_columns_ui"), _said(made, "tl_dummy_options_ui")):
        assert "0.csv" not in said
    assert "b.csv" in dummy_["error"]
    if text != "a,b\n1\n":      # a row of another width: Polars refuses it before `_read` does in Anonymise (older: the screen says the columns could not be read)
        assert "b.csv" in anon["error"]


def test_a_quoted_column_name_goes_through_both_screen_tools(tmp_path, monkeypatch):
    _, anon, dummy_ = _results(tmp_path, monkeypatch, "bad", "lab, no\nID77\n", _upload_tsv)
    for said in (anon["error"], dummy_["error"]):
        assert "put the column name in double quotes" in said

    now = _upload_tsv(tmp_path, "good", '"lab, no"\nID77\n')
    token = choices.upload_token(now)
    values = {"tl_anon_file": now, "tl_anon_run": 1, "tl_anon_pattern": "sequential", "tl_anon_prefix": "ANON", "tl_anon_custom_fmt": "",
              f"tl_anon_id_column_{token}": "lab, no", f"tl_anon_personal_cols_{token}": None}
    files = _zip(_server(values, monkeypatch)["tl_anon_download"])
    assert "ID77" not in files["to_share/anonymised_data.tsv"] and "ANON_0001" in files["to_share/anonymised_data.tsv"]

    values = {"tl_dummy_files": now, "tl_dummy_generate": 1, "tl_dummy_seed": "7", "tl_dummy_prefix": "ID", "tl_dummy_keep_map": False, "tl_dummy_ids_from": None,
              **_dummy_controls(token)}
    assert "b_dummy.tsv" in _zip(_server(values, monkeypatch)["tl_dummy_download"])


@pytest.mark.parametrize("source", ['"Sample, name"\nID77\n', "Sample, name\nID77\n"], ids=["quoted", "not quoted"])
def test_the_one_column_copy_of_prepare_and_check_files_is_taken_by_both_tools(tmp_path, source):
    model = PrepareModel(tmp_path / "scratch", clock=lambda: "2026-01-01T00:00:00")
    model.add("ids.tsv", source.encode())
    model.set_format("ids.tsv", "utf-8", "\t")
    model.read_files()
    assert list(model.tables()[0].read.headers) == ["Sample, name"]
    model.set_id("ids.tsv", "Sample, name")
    model.check()
    model.write()
    with zipfile.ZipFile(io.BytesIO(model.zip_bytes())) as zf:
        copy = tmp_path / "ids.tsv"
        copy.write_bytes(zf.read("ids.tsv"))
    model.close()
    assert column_names(copy, copy.name) == ["Sample, name"]
    assert dummy.read_table(copy).headers == ("Sample, name",)
    anon, _ = Anonymiser().anonymise(copy, id_column="Sample, name")
    assert anon.height == 1


def test_following_the_first_advice_of_a_right_file_of_two_columns_opens_both_screen_tools(tmp_path, monkeypatch):
    _, anon, dummy_ = _results(tmp_path, monkeypatch, "bad", "id\tcity, country\nID77\tOslo, Norway\n", _upload_tsv)
    for said in (anon["error"], dummy_["error"]):
        assert said.index("put every column name that holds a comma in double quotes") < said.index('"Prepare and check files"')
    now = _upload_tsv(tmp_path, "good", 'id\t"city, country"\nID77\tOslo, Norway\n')
    token = choices.upload_token(now)
    values = {"tl_anon_file": now, "tl_anon_run": 1, "tl_anon_pattern": "sequential", "tl_anon_prefix": "ANON", "tl_anon_custom_fmt": "",
              f"tl_anon_id_column_{token}": "id", f"tl_anon_personal_cols_{token}": None}
    assert "to_share/anonymised_data.tsv" in _zip(_server(values, monkeypatch)["tl_anon_download"])
    values = {"tl_dummy_files": now, "tl_dummy_generate": 1, "tl_dummy_seed": "7", "tl_dummy_prefix": "ID", "tl_dummy_keep_map": False, "tl_dummy_ids_from": None,
              **_dummy_controls(token)}
    assert "b_dummy.tsv" in _zip(_server(values, monkeypatch)["tl_dummy_download"])


def test_both_screens_say_that_a_real_id_elsewhere_stays(tmp_path, monkeypatch):
    now = _upload_tsv(tmp_path, "s", "id\tnote\tID88\nID77\tsee ID77\tx\nID88\ty\tz\n")
    token = choices.upload_token(now)
    values = {"tl_anon_file": now, "tl_anon_run": 1, "tl_anon_pattern": "sequential", "tl_anon_prefix": "ANON", "tl_anon_custom_fmt": "",
              f"tl_anon_id_column_{token}": "id", f"tl_anon_personal_cols_{token}": None}
    made = _server(values, monkeypatch)
    said = _said(made, "tl_anon_status_ui")
    assert "Share only the folder `to_share`. " + words.ANON_REAL_IDS_ELSEWHERE in said
    written = _zip(made["tl_anon_download"])["to_share/anonymised_data.tsv"]
    assert "see ID77" in written and "ID88" in written.splitlines()[0]       # what the sentence says is true

    values = {"tl_dummy_files": now, "tl_dummy_generate": 1, "tl_dummy_seed": "7", "tl_dummy_prefix": "ID", "tl_dummy_keep_map": False, "tl_dummy_ids_from": None,
              **_dummy_controls(token)}
    assert dummy.REAL_IDS_ELSEWHERE in _said(_server(values, monkeypatch), "tl_dummy_status_ui")
