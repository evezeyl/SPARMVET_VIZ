"""A choice made for one upload is never used for another (TEST_LAB, Dummy data and Anonymise). Headless: the real `define_server` with a page that holds what a real page
holds while the controls of the new file have not reached the app: nothing for them, and still the values of the file uploaded before.

The same in a real browser: `test_testlab_drawn_for_browser.py`.

# @deps
# consumes: app/handlers/test_lab_handlers.py, app/testlab/choices.py, app/testlab/words.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16)
# @end_deps
"""
import io
import zipfile
from pathlib import Path
from types import SimpleNamespace

from shiny import reactive, render

from app.handlers import test_lab_handlers
from app.testlab import choices, words

CSV = "id,name,age\ny1,Jane Doe,31\ny2,Ola Nordmann,41\n"


class _Input:
    def __init__(self, values):
        self.values = values

    def __getitem__(self, name):
        return lambda: self.values[name]      # KeyError: the page has sent nothing under this name

    def __getattr__(self, name):
        return self[name]


def _server(values, monkeypatch):
    """The outputs and the two result calcs of `define_server`, computed anew at every call."""
    made = {}

    def keep(fn):
        made[fn.__name__] = fn
        return fn

    monkeypatch.setattr(render, "download", lambda **_k: keep)
    monkeypatch.setattr(render, "ui", keep)
    monkeypatch.setattr(reactive, "Calc", keep)
    monkeypatch.setattr(reactive, "Effect", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))

    def output(fn=None, **_options):
        return fn if fn is not None else (lambda f: f)

    test_lab_handlers.define_server(_Input(values), output, SimpleNamespace(), dev_studio=None, bootloader=None)
    return made


def _upload(tmp_path: Path, folder: str, text: str = CSV) -> list:
    (tmp_path / folder).mkdir()
    path = tmp_path / folder / "b.csv"
    path.write_text(text, encoding="utf-8")
    return [{"name": "b.csv", "datapath": str(path), "size": path.stat().st_size}]


def _zip(download) -> dict:
    with reactive.isolate():
        data = b"".join(download())
    z = zipfile.ZipFile(io.BytesIO(data))
    return {n: z.read(n).decode() for n in z.namelist()}


def _said(made, output: str) -> str:
    with reactive.isolate():
        return str(made[output]())


def test_anonymise_makes_nothing_when_the_controls_of_this_file_have_not_arrived(tmp_path, monkeypatch):
    before, now = _upload(tmp_path, "before"), _upload(tmp_path, "now")
    old = choices.upload_token(before)
    values = {"tl_anon_file": now, "tl_anon_run": 1, "tl_anon_pattern": "sequential", "tl_anon_prefix": "ANON", "tl_anon_custom_fmt": "",
              f"tl_anon_id_column_{old}": "id", f"tl_anon_personal_cols_{old}": ["age"]}      # the choices made for the file uploaded before
    made = _server(values, monkeypatch)
    with reactive.isolate():
        result = made["_anon_result"]()
    assert "zip_bytes" not in result and result["error"] == words.CHOICES_NOT_SHOWN_ANON
    assert words.CHOICES_NOT_SHOWN_ANON in _said(made, "tl_anon_status_ui")
    assert words.DOWNLOAD_CLOSED_FAILED in _said(made, "tl_anon_download_ui") and "disabled" in _said(made, "tl_anon_download_ui")

    token = choices.upload_token(now)      # the controls of this file arrive: the next run uses them and nothing else
    values[f"tl_anon_id_column_{token}"] = "id"
    values[f"tl_anon_personal_cols_{token}"] = ["name"]
    files = _zip(_server(values, monkeypatch)["tl_anon_download"])
    assert files["to_share/anonymised_data.tsv"] == "anon_id\tage\nANON_0001\t31\nANON_0002\t41\n"


def test_dummy_data_makes_nothing_when_the_controls_of_these_files_have_not_arrived(tmp_path, monkeypatch):
    before, now = _upload(tmp_path, "before"), _upload(tmp_path, "now")
    old = choices.upload_token(before)
    values = {"tl_dummy_files": now, "tl_dummy_generate": 1, "tl_dummy_seed": "7", "tl_dummy_prefix": "ID", "tl_dummy_keep_map": False, "tl_dummy_ids_from": None,
              f"tl_dummy_id_{old}_0": "0", f"tl_dummy_inv_{old}_0": ["1"], f"tl_dummy_lines_{old}_0": "9"}
    made = _server(values, monkeypatch)
    with reactive.isolate():
        result = made["_dummy_result"]()
    assert "zip" not in result and result["error"] == words.CHOICES_NOT_SHOWN_DUMMY
    assert words.CHOICES_NOT_SHOWN_DUMMY in _said(made, "tl_dummy_status_ui")
    assert "disabled" in _said(made, "tl_dummy_download_ui")

    values[f"tl_dummy_id_{choices.upload_token(now)}_0"] = ""      # the controls of these files are there, with nothing chosen
    files = _zip(_server(values, monkeypatch)["tl_dummy_download"])
    lines = files["b_dummy.tsv"].splitlines()
    assert len(lines) == 3 and "ID0001" not in files["b_dummy.tsv"]      # no id column, no 9 lines: nothing of the file before


def test_the_controls_are_drawn_under_the_name_of_their_upload(tmp_path, monkeypatch):
    now = _upload(tmp_path, "now")
    token = choices.upload_token(now)
    made = _server({"tl_anon_file": now, "tl_dummy_files": now}, monkeypatch)
    anon, dummy = _said(made, "tl_anon_columns_ui"), _said(made, "tl_dummy_options_ui")
    assert f'id="tl_anon_id_column_{token}"' in anon and f'id="tl_anon_personal_cols_{token}"' in anon
    for name in ("id", "inv", "lines"):
        assert f'id="tl_dummy_{name}_{token}_0"' in dummy
    assert f'id="tl_dummy_g_{token}_0_2"' in dummy


def test_an_empty_file_gives_one_line_and_no_file(tmp_path, monkeypatch):
    now = _upload(tmp_path, "empty", "")
    made = _server({"tl_anon_file": now, "tl_anon_run": 1, "tl_dummy_files": now, "tl_dummy_generate": 1}, monkeypatch)
    with reactive.isolate():
        anon, dummy = made["_anon_result"](), made["_dummy_result"]()
    assert anon["error"] == words.ANON_COLUMNS_UNREAD and "zip_bytes" not in anon
    assert dummy["error"] and dummy["error"] != words.CHOICES_NOT_SHOWN_DUMMY and "zip" not in dummy
