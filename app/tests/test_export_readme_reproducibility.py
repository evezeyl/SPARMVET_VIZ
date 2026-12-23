"""The README of the bundle and the notification tell what happened to the session part (D-0050 "No silent error that is the rule.";
D-1317, D-1321). The real download generator runs headless as in `test_export_download_path.py`.

Cases: the session part built at export (no session was saved), listed under "Contents" (a failure to build it refuses the export: test_export_errors_visible.py). The tick of the old reproducibility part is gone (D-1315).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_readme_reproducibility.py -q
"""
import io
import zipfile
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


def test_the_readme_and_every_picture_record_the_key_of_the_table_the_plot_was_drawn_from(tmp_path, monkeypatch):
    """The real export writes `plot <id>: table_key=<key>` in the README and the same key in the text of the picture (`sparmvet:table_key`), and the key is the one the keys of the
    recipe give for that plot (`plot_key_of`). It was held by a per-plot T3 file test removed with the `from:` change.
    MUTATION K1: the export records no plot key (`plot_keys` empty)."""
    from PIL import Image

    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    zf = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch))[0]))
    readme = zf.read(next(n for n in zf.namelist() if n.endswith("/README.txt"))).decode()
    pngs = [n for n in zf.namelist() if n.endswith(".png") and "/plots/" in n]
    assert pngs
    for name in pngs:
        plot_id = name.rsplit("/", 1)[1][: -len(".png")]
        key = view.plot_key_of(plot_id)
        assert key
        assert f"  plot {plot_id}: table_key={key}" in readme.splitlines()
        assert Image.open(io.BytesIO(zf.read(name))).text.get("sparmvet:table_key") == key
