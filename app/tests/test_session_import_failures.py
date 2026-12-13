"""The failure branches of the import of a session zip (S1, W4a; .claude/design/session_register.md, "Import session").

Real zips made by a real manager (`test_session_import_safety._session_zip`). The rules: a damaged zip is refused WHOLE with the member named and nothing is written; a "replace" that
fails half-way puts the stored session back as it was and leaves no temporary folder; a zip that carries folder entries is imported like any other.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_import_failures.py -q
"""
import io
import zipfile
from pathlib import Path

import pytest

from app.modules.session_manager import SessionImportRefused, SessionManager
from app.tests.test_session_import_safety import BIG, KEY, OTHER, _session_zip, _tree


@pytest.fixture()
def sm(tmp_path):
    return SessionManager(tmp_path / "user")


def _rewritten(zip_bytes, replace=None, extra=()):
    out = io.BytesIO()
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zin, zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zout:
        for info in zin.infolist():
            data = zin.read(info.filename)
            if replace and info.filename.endswith(replace[0]):
                data = replace[1]
            zout.writestr(info, data)
        for name, data in extra:
            zout.writestr(name, data)
    return out.getvalue()


def test_a_register_that_is_not_json_refuses_the_whole_zip_names_the_file_and_writes_nothing(sm):
    damaged = _rewritten(_session_zip(), replace=("session.json", b"{ this is not json"))
    with pytest.raises(SessionImportRefused) as err:
        sm.import_session_zip(damaged, limits=BIG)
    text = str(err.value)
    assert text.startswith("The zip was refused and nothing was written: the file ") and "session.json" in text and "is not readable JSON" in text
    assert not sm.root.exists() or _tree(sm.root) == [], "nothing was written"
    assert not sm.root.exists() or not [p for p in sm.root.iterdir() if p.name.startswith(".")], "no temporary folder left"


def test_a_save_that_is_not_json_refuses_the_whole_zip_and_writes_nothing(sm):
    zip_bytes = _session_zip()
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as z:
        save = next(n for n in z.namelist() if "/audits/" in n and n.endswith(".json"))
    damaged = _rewritten(zip_bytes, replace=(save.rsplit("/", 1)[-1], b"\x00\x01 not json"))
    with pytest.raises(SessionImportRefused, match="is not readable JSON"):
        sm.import_session_zip(damaged, limits=BIG)
    assert not sm.root.exists() or _tree(sm.root) == []


def test_a_zip_with_folder_entries_is_imported_like_any_other(sm):
    with_folders = _rewritten(_session_zip(), extra=((f"{KEY}/audits/", b""), (f"{KEY}/empty_folder/", b"")))
    assert sm.import_session_zip(with_folders, limits=BIG) == KEY
    assert (sm.root / KEY / "empty_folder").is_dir() and (sm.root / KEY / "session.json").exists()


def test_a_replace_that_fails_half_way_puts_the_stored_session_back_and_leaves_nothing_else(sm, monkeypatch):
    sm.import_session_zip(_session_zip("original"), limits=BIG)
    before = _tree(sm.root)
    real_rename = Path.rename

    def failing(self, target):
        if self.parent.name.startswith(".i") and Path(target).name == KEY:      # the move of the staged session into place
            raise OSError("disk error while moving the new session into place")
        return real_rename(self, target)
    monkeypatch.setattr(Path, "rename", failing)
    with pytest.raises(OSError, match="disk error"):
        sm.import_session_zip(_session_zip("incoming", main=OTHER), limits=BIG, on_exists="replace")
    monkeypatch.undo()
    assert _tree(sm.root) == before, "the stored session is exactly as it was"
    assert sm.read_register(KEY)["label"] == "original"
    assert [p.name for p in sm.root.iterdir()] == [KEY], "no backup and no temporary folder left"
