"""Item 469: the download handlers of Dummy data and Anonymise themselves refuse when a setting changed after the run (a request that arrives from an old page).

The real `define_server` of TEST_LAB is called without a browser; the result of the run is put in place by the test.

# @deps
# consumes: app/handlers/test_lab_handlers.py, app/testlab/outdated.py, app/testlab/words.py
# doc: .claude/design/spaces/TEST_LAB.md (section 16)
# @end_deps
"""
import asyncio
from types import SimpleNamespace

import pytest
from shiny import reactive, render

from app.handlers import test_lab_handlers
from app.testlab import outdated, words

RUNS = {"dummy": ("tl_dummy_download", "_dummy_result", "tl_dummy_generate", "zip"),
        "anonymise": ("tl_anon_download", "_anon_result", "tl_anon_run", "zip_bytes")}


class _Input:
    def __init__(self, values):
        self.values = values

    def __getitem__(self, name):
        return lambda: self.values[name]

    def __getattr__(self, name):
        return self[name]


def _handlers(values, monkeypatch):
    downloads, results = {}, {}

    def calc(fn):
        return lambda: results[fn.__name__] if fn.__name__ in results else fn()

    def download(**_kwargs):
        def keep(fn):
            downloads[fn.__name__] = fn
            return fn
        return keep

    monkeypatch.setattr(render, "download", download)
    monkeypatch.setattr(render, "ui", lambda fn: fn)
    monkeypatch.setattr(reactive, "Calc", calc)
    monkeypatch.setattr(reactive, "Effect", lambda fn: fn)
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    def output(fn=None, **_options):      # `@output` and `@output(suspend_when_hidden=False)`
        return fn if fn is not None else (lambda f: f)

    test_lab_handlers.define_server(_Input(values), output, SimpleNamespace(), dev_studio=None, bootloader=None)
    return downloads, results


def _run(download):
    async def collect():
        return [chunk async for chunk in download()]
    with reactive.isolate():
        return asyncio.run(collect())


@pytest.mark.parametrize("tool", sorted(RUNS))
def test_the_download_handler_gives_the_file_and_refuses_after_a_setting_changed(tool, monkeypatch):
    handler, result_name, button, field = RUNS[tool]
    values = {name: "a" for name in outdated._names(tool, 2)}
    values[outdated.SETTINGS[tool][0]] = [{"datapath": "/u/1", "name": "a.tsv"}]
    values[button] = 1
    downloads, results = _handlers(values, monkeypatch)

    def value(name, default=None):
        return values.get(name, default)

    with reactive.isolate():
        results[result_name] = {"made_from": outdated.snapshot(tool, value), field: b"the file", "seed": 1, "stem": "a"}
    assert _run(downloads[handler]) == [b"the file"]
    values[outdated.SETTINGS[tool][1]] = "another"
    with pytest.raises(RuntimeError) as refused:
        _run(downloads[handler])
    assert str(refused.value) == words.CHANGED_RUN_AGAIN
