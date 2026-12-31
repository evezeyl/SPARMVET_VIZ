"""A choice made for one upload is never used for another (TEST_LAB, Dummy data and Anonymise). Headless: the real `define_server` with a page that holds what a real page
holds while the controls of the new file have not reached the app: nothing for them, and still the values of the file uploaded before.

The same in a real browser: `test_testlab_drawn_for_browser.py`.

# @deps
# consumes: app/handlers/test_lab_handlers.py, app/testlab/choices.py, app/testlab/words.py, app/testlab/model.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16)
# @end_deps
"""
import io
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
from shiny import reactive, render
from shiny.types import SilentException

from app.handlers import test_lab_handlers
from app.testlab import choices, words
from app.testlab.model import PrepareModel, StaleItem

CSV = "id,name,age\ny1,Jane Doe,31\ny2,Ola Nordmann,41\n"


class _Input:
    def __init__(self, values):
        self.values = values

    def __getitem__(self, name):
        def value():
            if name not in self.values:
                raise SilentException()      # what Shiny raises for a control whose value has not reached the app
            return self.values[name]
        return value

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
    path = tmp_path / folder / "0.csv"      # Shiny stores an upload under a name of its own: the app must say the user's name, not this one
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

    values.update(_dummy_controls(choices.upload_token(now)))      # the controls of these files are there, with nothing chosen
    files = _zip(_server(values, monkeypatch)["tl_dummy_download"])
    lines = files["b_dummy.tsv"].splitlines()
    assert len(lines) == 3 and "ID0001" not in files["b_dummy.tsv"]      # no id column, no 9 lines: nothing of the file before


def _dummy_controls(token: str) -> dict:
    """The controls of one file as the page sends them when nothing was chosen (an empty multiple select is None or empty, never missing)."""
    return {f"tl_dummy_id_{token}_0": "", f"tl_dummy_inv_{token}_0": None, f"tl_dummy_lines_{token}_0": "",
            **{f"tl_dummy_g_{token}_0_{k}": () for k in range(choices.GROUP_SLOTS)}}


@pytest.mark.parametrize("missing", ["id_{t}_0", "inv_{t}_0", "lines_{t}_0", "g_{t}_0_0", "g_{t}_0_2"])
def test_dummy_data_makes_nothing_when_one_control_of_a_file_has_not_arrived(tmp_path, monkeypatch, missing):
    now = _upload(tmp_path, "now")
    token = choices.upload_token(now)
    values = {"tl_dummy_files": now, "tl_dummy_generate": 1, "tl_dummy_seed": "7", "tl_dummy_prefix": "ID", "tl_dummy_keep_map": False, "tl_dummy_ids_from": None,
              **_dummy_controls(token)}
    with reactive.isolate():
        assert "zip" in _server(values, monkeypatch)["_dummy_result"]()      # all there: files are made
    del values["tl_dummy_" + missing.format(t=token)]
    made = _server(values, monkeypatch)
    with reactive.isolate():
        result = made["_dummy_result"]()
    assert "zip" not in result and result["error"] == words.CHOICES_NOT_SHOWN_DUMMY
    assert "disabled" in _said(made, "tl_dummy_download_ui")


@pytest.mark.parametrize("ticked", [None, ()], ids=["none", "empty"])
def test_anonymise_with_no_tick_is_a_choice_and_without_the_ticks_nothing_is_made(tmp_path, monkeypatch, ticked):
    now = _upload(tmp_path, "now")
    token = choices.upload_token(now)
    values = {"tl_anon_file": now, "tl_anon_run": 1, "tl_anon_pattern": "sequential", "tl_anon_prefix": "ANON", "tl_anon_custom_fmt": "",
              f"tl_anon_id_column_{token}": "id"}
    made = _server(values, monkeypatch)
    with reactive.isolate():
        result = made["_anon_result"]()
    assert "zip_bytes" not in result and result["error"] == words.CHOICES_NOT_SHOWN_ANON      # the personal columns have not arrived: not "none"
    assert "disabled" in _said(made, "tl_anon_download_ui")

    values[f"tl_anon_personal_cols_{token}"] = ticked
    files = _zip(_server(values, monkeypatch)["tl_anon_download"])
    assert files["to_share/anonymised_data.tsv"].splitlines()[0] == "anon_id\tname\tage"


def test_a_press_on_the_card_of_a_file_that_was_replaced_or_removed_is_refused(tmp_path):
    model = PrepareModel(tmp_path / "scratch")
    first = model.add("a.tsv", b"id\tv\nx1\t1\n").mark
    model.still_shown(first)
    assert model.add("a.tsv", b"id\tv\nx1\t1\n").mark == first      # the same bytes again: the same file, its card still acts
    second = model.add("a.tsv", b"id\tv\ny1\t2\n").mark
    assert second != first
    with pytest.raises(StaleItem):
        model.still_shown(first)
    model.still_shown(second)
    model.use_proposal("a.tsv")
    model.read_files()
    assert model.mark_of("a.tsv") == second and model.mark_of("b.tsv") == ""
    model.remove("a.tsv")
    with pytest.raises(StaleItem):
        model.still_shown(second)
    model.close()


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
    assert anon["error"] == "Nothing was anonymised: b.csv has no header line: it is empty." and "zip_bytes" not in anon
    assert dummy["error"] and dummy["error"] != words.CHOICES_NOT_SHOWN_DUMMY and "zip" not in dummy


def test_anonymise_names_a_wrong_separator_and_makes_nothing(tmp_path, monkeypatch):
    now = _upload(tmp_path, "semi", "id;name\ns1;a\n")
    made = _server({"tl_anon_file": now, "tl_anon_run": 1}, monkeypatch)
    with reactive.isolate():
        anon = made["_anon_result"]()
    assert "zip_bytes" not in anon and anon["error"].startswith("Nothing was anonymised: 'b.csv' was read with a comma as the separator")
    assert "semicolon" in _said(made, "tl_anon_columns_ui")
