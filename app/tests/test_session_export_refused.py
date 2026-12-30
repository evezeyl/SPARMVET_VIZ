"""A session export that makes no export never hands over an empty file: the zip holds `EXPORT_NOT_CREATED.txt` with the sentence, as the export bundle does.

A browser saves what the download yields. An empty `..._session.zip` says nothing to the person who opens it later, and it looks like a saved session.
The ways to no export: no session store, no session yet, the session deleted somewhere else, changed somewhere else since the page loaded it or replaced by the user's own
import (item 665), and a failure while the zip is written. The file itself says which: the message on the page goes after some seconds.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_export_refused.py -q

# @deps
# consumes: app/handlers/session_handlers.py (session_export_active), app/handlers/export_handlers.py (blocked_export_zip), app/modules/changed_elsewhere.py
# @end_deps
"""
import asyncio
import io
import re
import zipfile
from types import SimpleNamespace

import pytest
from shiny import reactive, render, ui

from app.handlers import session_handlers
from app.modules import session_register as sr
from app.modules.changed_elsewhere import NOT_EXPORTED_WORDS, REPLACED_NOT_EXPORTED_WORDS
from app.modules.session_manager import SessionManager
from app.tests.test_import_switch import LiveInput


class _Manager:
    def __init__(self, changed: bool = False, failure: Exception | None = None, replaced: bool = False):
        self.changed, self.failure, self.replaced = changed, failure, replaced

    def folder_away(self):
        return None

    def deleted(self, sid):
        return False

    def changed_elsewhere(self, sid):
        return self.changed

    def replaced_by_own_import(self, sid):
        return self.replaced

    def export_session_zip(self, sid):
        if self.failure:
            raise self.failure
        return b"not reached"


def _download(monkeypatch, manager, session_id: str, said: list | None = None, app_folder=None, chosen=None, named: list | None = None) -> bytes:
    found = {}
    said = [] if said is None else said
    monkeypatch.setattr(render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    def download(*a, filename=None, **k):
        if named is not None and filename is not None:
            found["filename"] = filename
        return lambda fn: found.setdefault(fn.__name__, fn)

    monkeypatch.setattr(render, "download", download)
    monkeypatch.setattr(ui, "notification_show", lambda message, *a, **k: said.append(str(message)))
    monkeypatch.setattr(ui, "modal_show", lambda *a, **k: None)
    monkeypatch.setattr(session_handlers, "bootloader", SimpleNamespace(is_enabled=lambda flag: True, get_app_folder=lambda name: app_folder))
    live = LiveInput()
    for name in ("session_import_upload", "session_delete_all_btn", "session_delete_all_confirm", "session_delete_one_confirm"):
        live.set(name, None)
    session_handlers.define_session_server(
        live, lambda fn: fn, SimpleNamespace(), chosen_recipe=lambda: chosen, session_manager=manager, current_app_features=None,
        home_state=reactive.Value({"session_id": session_id}), notification_log=reactive.Value([]))

    async def run():
        with reactive.isolate():
            data = b"".join([chunk async for chunk in found["session_export_active"]()])
            if named is not None:
                named.append(found["filename"]())
            return data
    return asyncio.run(run())


def _refusal_text(data: bytes) -> str:
    assert data, "an empty file was handed to the user"
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"]
        return archive.read("EXPORT_NOT_CREATED.txt").decode()


@pytest.mark.parametrize("manager, session_id, words", [
    (None, "s1", "no session store"),
    (_Manager(), "", "No session was exported"),
    (_Manager(changed=True), "s1", NOT_EXPORTED_WORDS),
    (_Manager(changed=True, replaced=True), "s1", REPLACED_NOT_EXPORTED_WORDS),
    (_Manager(failure=OSError(28, "No space left on device", "/home/somebody/private/s1.tsv")), "s1", "the disk is full"),
], ids=["no_store", "no_session", "changed_elsewhere", "replaced_by_own_import", "write_fails"])
def test_a_session_export_that_is_not_made_hands_over_a_zip_that_says_why(monkeypatch, manager, session_id, words):
    said: list = []
    text = _refusal_text(_download(monkeypatch, manager, session_id, said))
    assert words in text
    assert "message on the page" not in text, "the file is read after the message is gone"
    assert "/home/somebody" not in text, "a file the user may hand on names no folder of this computer"
    assert not any("copy of this session export" in line for line in said)
    if manager is not None:
        assert said, "the page says nothing"
    assert "nothing was saved" not in text, "an export saves nothing: the file says that no export was made"
    if words == REPLACED_NOT_EXPORTED_WORDS:
        assert NOT_EXPORTED_WORDS not in text and not any(NOT_EXPORTED_WORDS in line for line in said)


def test_exporting_a_session_deleted_somewhere_else_does_not_bring_it_back(monkeypatch, tmp_path):
    manager = SessionManager(tmp_path)
    register = sr.new_register("a_recipe", "0" * 64, {})
    sid = register["session_id"]
    manager.loaded(sr.write_register(manager.root / sid, register))
    manager.delete_session(sid)      # another tab of the app
    said: list = []
    text = _refusal_text(_download(monkeypatch, manager, sid, said, app_folder=tmp_path / "exports"))
    assert "deleted" in text
    assert not (manager.root / sid).exists(), "the deleted session's folder was made again"
    assert any("deleted" in line for line in said)
    assert not any("copy of this session export" in line for line in said)


def test_exporting_with_the_sessions_folder_away_does_not_say_the_session_was_deleted(monkeypatch, tmp_path):
    manager = SessionManager(tmp_path)
    register = sr.new_register("a_recipe", "0" * 64, {})
    sid = register["session_id"]
    manager.loaded(sr.write_register(manager.root / sid, register))
    manager.root.rename(tmp_path / "drive_taken_away")
    said: list = []
    text = _refusal_text(_download(monkeypatch, manager, sid, said, app_folder=tmp_path / "exports"))
    assert "folder of the sessions cannot be reached" in text and "deleted" not in text
    assert any("folder of the sessions cannot be reached" in line for line in said) and not any("deleted" in line for line in said)
    assert not manager.root.exists(), "the sessions folder was made again"


def test_a_write_of_a_record_that_is_gone_makes_no_folder(tmp_path):
    folder = tmp_path / "s_gone"
    with pytest.raises(sr.StaleRegister):
        sr.write_register(folder, {"session_id": "s_gone", "revision": 1})
    assert not folder.exists()


@pytest.mark.parametrize("chosen, tail", [("a_recipe", "_a_recipe_session.zip"), (None, "_session.zip")], ids=["hidden_selector", "no_recipe"])
def test_the_exported_session_file_is_named_after_the_open_recipe_also_when_the_selector_is_hidden(monkeypatch, tmp_path, chosen, tail):
    """A deployment may hide the selector: it reports nothing (`LiveInput` here has no recipe box), and the app knows the recipe all the same."""
    named: list = []
    assert _download(monkeypatch, _Manager(), "s1", app_folder=tmp_path, chosen=chosen, named=named) == b"not reached"
    copies = [path.name for path in tmp_path.iterdir()]
    assert len(copies) == 1
    for name in (copies[0], named[0]):
        assert re.fullmatch(r"\d{8}_\d{6}" + tail, name), name
