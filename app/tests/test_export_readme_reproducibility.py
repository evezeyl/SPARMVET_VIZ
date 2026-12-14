"""The README of the bundle and the notification tell what happened to the session part (D-0050 "No silent error that is the rule.";
D-1317, D-1321). The real download generator runs headless as in `test_export_download_path.py`.

Cases: the session part built at export (no session was saved); the build raised (the README says NOT built, a notification is shown,
`session_ERROR.txt` is in the zip); the part is listed under "Contents". The tick of the old reproducibility part is gone (D-1315).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_readme_reproducibility.py -q
"""
import io
import zipfile
from unittest import mock

import pytest

from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.test_cache_chain import World
from app.tests.test_export_download_path import _download_function, _run


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _export(tmp_path, monkeypatch):
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    function = _download_function(world, view, notes, monkeypatch)
    zf = zipfile.ZipFile(io.BytesIO(_run(function)[0]))
    readme = zf.read(next(n for n in zf.namelist() if n.endswith("/README.txt"))).decode()
    line = next(ln for ln in readme.splitlines() if ln.startswith("Session part"))
    session_notes = [m for _t, m in notes if "session part" in m.lower()]
    return zf, readme, line, session_notes


def test_a_session_part_built_at_export_says_so(tmp_path, monkeypatch):
    zf, readme, line, notes = _export(tmp_path, monkeypatch)
    assert "built at export" in line and "NOT built" not in line and notes == []
    assert any("/session/" in n and n.endswith("session.json") for n in zf.namelist())
    assert "session/" in readme.split("Contents:")[1]


def test_a_session_part_that_could_not_be_built_says_not_built(tmp_path, monkeypatch):
    """Fails without the fix: the README would say the part is there while the zip holds only session_ERROR.txt."""
    monkeypatch.setattr("app.handlers.export_handlers.build_temporary_session", mock.Mock(side_effect=ValueError("cannot build")))
    zf, _readme, line, notes = _export(tmp_path, monkeypatch)
    assert any(n.endswith("session_ERROR.txt") for n in zf.namelist())
    assert not any("/session/" in n and n.endswith("session.json") for n in zf.namelist())
    assert line.startswith("Session part     : NOT built") and "session_ERROR.txt" in line
    assert notes and "cannot build" in notes[0], "the first note says what went wrong (a second one may sum up the incomplete bundle, D-0050)"
