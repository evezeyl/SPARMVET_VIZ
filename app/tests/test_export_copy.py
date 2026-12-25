"""The copy of every export in the exports folder (D-1095, D-1100; CONTAINER-PATHS-1): the module, the folder of the app and the wiring in the two handlers.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_copy.py -q
Break check (each makes a test below fail): in export_copy.py write the target directly (no temporary file) or overwrite an existing name; in export_handlers.py remove the call of
_write_server_copy; in session_handlers.py the same; in app_root.py remove the `exports` folder.
"""
from __future__ import annotations

import os
from pathlib import Path

import pytest

from app.modules import export_copy
from app.modules.app_root import FOLDERS, app_folder, build_app_root

ROOT = Path(__file__).resolve().parents[2]


def test_the_copy_is_written_with_the_bytes_and_leaves_no_temporary_file(tmp_path):
    path, problem = export_copy.write_export_copy(tmp_path / "exports", "20261208_101010_me_results.zip", b"PK-bytes")
    assert problem is None and path == tmp_path / "exports" / "20261208_101010_me_results.zip" and path.read_bytes() == b"PK-bytes"
    assert [p.name for p in (tmp_path / "exports").iterdir()] == ["20261208_101010_me_results.zip"]


def test_a_name_that_exists_is_never_overwritten(tmp_path):
    first, _ = export_copy.write_export_copy(tmp_path, "a_results.zip", b"one")
    second, _ = export_copy.write_export_copy(tmp_path, "a_results.zip", b"two")
    third, _ = export_copy.write_export_copy(tmp_path, "a_results.zip", b"three")
    assert (first.name, second.name, third.name) == ("a_results.zip", "a_results_2.zip", "a_results_3.zip")
    assert (first.read_bytes(), second.read_bytes(), third.read_bytes()) == (b"one", b"two", b"three")


def test_a_name_with_a_path_or_odd_characters_stays_a_file_in_the_folder(tmp_path):
    path, _ = export_copy.write_export_copy(tmp_path / "e", "../../etc/pass wd?.zip", b"x")
    assert path.parent == tmp_path / "e" and path.name == "pass_wd_.zip"
    empty, _ = export_copy.write_export_copy(tmp_path / "e", "...", b"x")
    assert empty.parent == tmp_path / "e" and empty.name == "export"


def test_a_folder_that_cannot_be_written_is_told_in_one_sentence_and_nothing_is_raised(tmp_path):
    blocker = tmp_path / "a_file"
    blocker.write_text("x")
    path, problem = export_copy.write_export_copy(blocker / "exports", "r.zip", b"x")
    assert path is None and "could not be written" in problem and "handed to your browser" in problem and "Suggestion:" in problem and str(blocker) in problem


def test_a_failed_write_leaves_no_temporary_file(tmp_path, monkeypatch):
    def broken(path):
        raise OSError(28, "No space left on device")
    monkeypatch.setattr(export_copy, "fsync_file", broken)
    path, problem = export_copy.write_export_copy(tmp_path, "r.zip", b"x")
    assert path is None and "No space left" in problem
    assert list(tmp_path.iterdir()) == [], "the half-written file is removed"


def test_the_exports_folder_is_one_of_the_app_folders_and_is_built_at_start(tmp_path):
    assert FOLDERS["exports"] == export_copy.EXPORTS_KEY == "exports"
    build_app_root(tmp_path / "u")
    assert app_folder(tmp_path / "u", "exports").is_dir()
    assert app_folder(tmp_path / "u", "exports") == tmp_path / "u" / "SPARMVET-VIZ_APP" / "exports"


def test_both_downloads_write_the_copy_before_they_hand_the_bytes_over():
    """The two handlers that produce a download call the copy (a text check: the real download is tested in the browser tests, test_export_download.py and test_session_export_import_browser.py)."""
    export = (ROOT / "app" / "handlers" / "export_handlers.py").read_text(encoding="utf-8")
    session = (ROOT / "app" / "handlers" / "session_handlers.py").read_text(encoding="utf-8")
    assert "_write_server_copy(f\"{ts}_{safe_name}_results.zip\", _bytes)" in export and "_bytes)\n        yield _bytes" in export
    assert "_write_server_copy(_active_session_export_filename(), _zip)" in session and "_zip)\n        yield _zip" in session
    assert export.count("write_export_copy(bootloader.get_app_folder(\"exports\")") == 1 and session.count("write_export_copy(bootloader.get_app_folder(\"exports\")") == 1
