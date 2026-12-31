"""The export is made whatever `SOURCE_DATE_EPOCH` of the computer holds (EXPORT-SOURCE-DATE-EPOCH): the real download generator, with each kind of figure.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_source_date_epoch.py -q
"""

# @deps
# consumes: app/handlers/export_handlers.py (the download generator), app/tests/test_export_download_path.py, libs/utils/src/utils/zip_write.py
# @end_deps
import io
import zipfile

import pytest

from app.tests.test_export_download_path import World, _download_function, _fresh_cache, _run  # noqa: F401 - _fresh_cache is the autouse fixture


def _bundle(tmp_path, monkeypatch, value, plot_format="png"):
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    monkeypatch.delenv("SOURCE_DATE_EPOCH", raising=False)
    if value is not None:
        monkeypatch.setenv("SOURCE_DATE_EPOCH", value)
    notes = []
    yielded = _run(_download_function(world, view, notes, monkeypatch, extra_values={"export_plot_format": plot_format}))
    assert not [text for kind, text in notes if kind == "error"], notes
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert archive.testzip() is None
    names = [name.split("/", 1)[1] for name in archive.namelist()]      # the top folder carries the time of the export
    assert "EXPORT_NOT_CREATED.txt" not in names and not [name for name in names if "ERROR" in name], names
    assert any(name.endswith(f"/plots/p.{plot_format}") for name in names), names
    return archive


@pytest.mark.parametrize("plot_format", ["png", "svg", "pdf"])
@pytest.mark.parametrize("value", ["0", "315446400", "315619200", None, "abc"])
def test_the_bundle_is_made(tmp_path, monkeypatch, value, plot_format):
    """315446400 and 315619200: one day before and one day after the start of 1980."""
    _bundle(tmp_path, monkeypatch, value, plot_format)


def test_a_date_before_1980_is_written_as_the_first_date_of_a_zip(tmp_path, monkeypatch):
    assert {i.date_time for i in _bundle(tmp_path, monkeypatch, "0").infolist()} == {(1980, 1, 1, 0, 0, 0)}


def test_a_date_a_zip_holds_is_written_as_before(tmp_path, monkeypatch):
    import time
    assert {i.date_time for i in _bundle(tmp_path, monkeypatch, "1000000000").infolist()} == {tuple(time.localtime(1000000000)[:6])}


@pytest.mark.parametrize("value", ["0", "abc"])
def test_a_refused_export_is_handed_over_too(monkeypatch, value):
    from app.handlers.export_handlers import blocked_export_zip
    monkeypatch.setenv("SOURCE_DATE_EPOCH", value)
    archive = zipfile.ZipFile(io.BytesIO(blocked_export_zip("why")))
    assert archive.read("EXPORT_NOT_CREATED.txt") == b"why"
