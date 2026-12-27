"""A session export that makes no export never hands over an empty file: the zip holds `EXPORT_NOT_CREATED.txt` with the sentence, as the export bundle does.

A browser saves what the download yields. An empty `..._session.zip` says nothing to the person who opens it later, and it looks like a saved session.
The four ways to no export: no session store, no session yet, the session changed somewhere else since the page loaded it (item 665), and a failure while the zip is written.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_export_refused.py -q

# @deps
# consumes: app/handlers/session_handlers.py (session_export_active), app/handlers/export_handlers.py (blocked_export_zip), app/modules/changed_elsewhere.py
# @end_deps
"""
import asyncio
import io
import zipfile
from types import SimpleNamespace

import pytest
from shiny import reactive, render, ui

from app.handlers import session_handlers
from app.modules.changed_elsewhere import NOT_EXPORTED_WORDS
from app.tests.test_import_switch import LiveInput


class _Manager:
    def __init__(self, changed: bool = False, failure: Exception | None = None):
        self.changed, self.failure = changed, failure

    def changed_elsewhere(self, sid):
        return self.changed

    def replaced_by_own_import(self, sid):
        return False

    def export_session_zip(self, sid):
        if self.failure:
            raise self.failure
        return b"not reached"


def _download(monkeypatch, manager, session_id: str) -> bytes:
    found = {}
    monkeypatch.setattr(render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    monkeypatch.setattr(render, "download", lambda *a, **k: (lambda fn: found.setdefault(fn.__name__, fn)))
    monkeypatch.setattr(ui, "notification_show", lambda *a, **k: None)
    monkeypatch.setattr(ui, "modal_show", lambda *a, **k: None)
    monkeypatch.setattr(session_handlers, "bootloader", SimpleNamespace(is_enabled=lambda flag: True))
    live = LiveInput()
    for name in ("session_import_upload", "session_delete_all_btn", "session_delete_all_confirm", "session_delete_one_confirm"):
        live.set(name, None)
    session_handlers.define_session_server(
        live, lambda fn: fn, SimpleNamespace(), session_manager=manager, current_app_features=None,
        home_state=reactive.Value({"session_id": session_id}), notification_log=reactive.Value([]))

    async def run():
        with reactive.isolate():
            return b"".join([chunk async for chunk in found["session_export_active"]()])
    return asyncio.run(run())


@pytest.mark.parametrize("manager, session_id, words", [
    (None, "s1", "no session store"),
    (_Manager(), "", "No active session yet"),
    (_Manager(changed=True), "s1", NOT_EXPORTED_WORDS),
    (_Manager(failure=OSError(28, "No space left on device", "/home/somebody/private/s1.tsv")), "s1", "Session export failed"),
], ids=["no_store", "no_session", "changed_elsewhere", "write_fails"])
def test_a_session_export_that_is_not_made_hands_over_a_zip_that_says_why(monkeypatch, manager, session_id, words):
    data = _download(monkeypatch, manager, session_id)
    assert data, "an empty file was handed to the user"
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"]
        text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert words in text
    assert "/home/somebody" not in text, "a file the user may hand on names no folder of this computer"
