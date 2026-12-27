"""D-1553: every first write gives a plain error, no switch, no write test at start.

Each place is tried with a REAL read-only (or unreadable) folder made in `tmp_path` (not as root: root ignores folder rights). What the user saw before is in the docstring of each test.

Mutation index (each seen failing): W1 `temporary_folder` without the WriteFailure; W2 `export_bundle_download` without its WriteFailure catch; W3 the Bootloader clean-up without its guard;
W4 `reason_words` calls every cause a permission problem; W5 `SessionManager.not_writable_text` without the cause.

Run: PYTHONPATH=. ./.venv/bin/python assets/scripts/run_capped.py -- ./.venv/bin/python -m pytest app/tests/test_write_first_error.py -q
"""
import asyncio
import errno
import os
import tempfile
import zipfile
import io

import pytest

from app.modules.session_manager import SessionManager
from app.modules.temp_folder import temporary_folder
from app.shared.write_failure import WriteFailure, reason_words, write_failure_text

pytestmark = pytest.mark.skipif(os.geteuid() == 0, reason="root ignores folder permissions")


@pytest.fixture
def ro(tmp_path):
    folder = tmp_path / "ro"
    folder.mkdir()
    folder.chmod(0o500)
    yield folder
    folder.chmod(0o700)


def test_the_cause_is_the_one_the_system_gave_never_another():
    assert "no right" in reason_words(PermissionError(errno.EACCES, "Permission denied"))[0]
    assert "read-only" in reason_words(OSError(errno.EROFS, "Read-only file system"))[0]
    full = write_failure_text("The session", "/x", OSError(errno.ENOSPC, "No space left on device"))
    assert "disk is full" in full and "right" not in full and "permission" not in full.lower()       # MUTATION W4 fails here
    other = write_failure_text("The session", "/x", OSError(errno.EIO, "Input/output error"))
    assert "Input/output error" in other and "right to write" not in other
    assert "/x" in full and "Suggestion:" in full
    assert "right to read there" in write_failure_text("The store", "/x", PermissionError(errno.EACCES, "Permission denied"), reading=True)


def test_a_scratch_folder_that_cannot_be_made_gives_the_plain_line_with_its_place(ro, monkeypatch):
    """Before: PermissionError from mkdtemp inside the export (a failed download, no message)."""
    monkeypatch.setattr(tempfile, "tempdir", str(ro))
    with pytest.raises(WriteFailure) as caught:                                                        # MUTATION W1 fails here
        with temporary_folder():
            pass
    assert str(ro) in caught.value.text and "no right to write" in caught.value.text and "scratch folder" in caught.value.text


def test_the_sessions_warning_names_the_real_cause(ro):
    """Before: 'cannot be written' with no cause."""
    text = SessionManager(ro).not_writable_text()
    assert str(ro) in text and "no right to write" in text                                              # MUTATION W5 fails here


def test_a_full_disk_is_not_called_a_permission_problem(tmp_path, monkeypatch):
    sm = SessionManager(tmp_path)
    sm.write_error = OSError(errno.ENOSPC, "No space left on device")
    text = sm.not_writable_text()
    assert "disk is full" in text and "no right" not in text


def test_the_export_says_the_scratch_folder_failed_and_not_quarto(tmp_path, ro, monkeypatch):
    """Before: the download failed with no message. Now: one error notification with the line and a zip that holds only EXPORT_NOT_CREATED.txt."""
    from app.tests.test_cache_chain import World
    from app.tests.test_export_download_path import _download_function, _run
    world = World(tmp_path)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    function = _download_function(world, view, notes, monkeypatch)
    monkeypatch.setattr(tempfile, "tempdir", str(ro))
    yielded = _run(function)                                                                            # MUTATION W2 fails here (the error goes up)
    assert len(yielded) == 1
    names = zipfile.ZipFile(io.BytesIO(yielded[0])).namelist()
    assert names == ["EXPORT_NOT_CREATED.txt"]
    text = zipfile.ZipFile(io.BytesIO(yielded[0])).read("EXPORT_NOT_CREATED.txt").decode()
    # the file of the zip names no folder of this computer (92f25c411); the screen, where the user acts, gives the place (D-1553)
    assert str(ro) not in text and "scratch folder" in text and "no right to write" in text and "Quarto" not in text
    assert any(kind == "error" and str(ro) in message and "no right to write" in message for kind, message in notes), notes


def test_an_unreadable_store_at_start_says_one_line_and_the_app_starts(tmp_path, monkeypatch, capsys):
    """Before: a traceback at start (PermissionError from the clean-up of the stored tables)."""
    from app.tests.test_bootloader_launch import _deployment
    from app.src.bootloader import Bootloader
    for var in ("SPARMVET_DEPLOYMENT", "SPARMVET_APP_FEATURES", "SPARMVET_PERSONA", "SPARMVET_PROFILE", "SPARMVET_CONNECTOR", "SPARMVET_DATA_ANALYSIS_RECIPE"):  # audit:allow-old-word
        monkeypatch.delenv(var, raising=False)
    monkeypatch.setenv("HOME", str(tmp_path / "home"))
    (tmp_path / "home").mkdir()
    dep, root = _deployment(tmp_path)
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))
    monkeypatch.setenv("SPARMVET_APP_FEATURES", "qa")
    first = Bootloader()
    tables = first.get_app_folder("tables")
    tables.chmod(0o000)
    try:
        Bootloader()                                                                                    # MUTATION W3 fails here (PermissionError)
    finally:
        tables.chmod(0o700)
    out = capsys.readouterr().out
    line = [l for l in out.splitlines() if "to clean up" in l]
    assert line and str(tables) in line[0] and "no right to read there" in line[0] and "starts anyway" in line[0]


def _import_screen(tmp_path, monkeypatch):
    from app.tests.test_session_import_safety import Screen, _session_zip
    return Screen(tmp_path, monkeypatch), _session_zip("one")


def test_the_import_shows_a_write_failure_line(tmp_path, monkeypatch):
    """The handler shows the plain line of a WriteFailure (stubbed import_zip)."""
    import app.modules.session_import as si
    screen, data = _import_screen(tmp_path, monkeypatch)
    def boom(*a, **k):
        raise WriteFailure("The imported session", "/x", OSError(errno.ENOSPC, "No space left on device"))
    monkeypatch.setattr(si, "import_zip", boom)
    screen.upload_zip(data)
    assert any("disk is full" in m for m in screen.texts("error")), screen.notes


def test_a_plain_oserror_in_the_import_is_not_told_as_a_write_failure(tmp_path, monkeypatch):
    """A FileNotFoundError (a bug or a bad zip) stays the general "Import failed" line. MUTATION: catch OSError in the handler again -> fails."""
    import app.modules.session_import as si
    screen, data = _import_screen(tmp_path, monkeypatch)
    def boom(*a, **k):
        raise FileNotFoundError(errno.ENOENT, "No such file")
    monkeypatch.setattr(si, "import_zip", boom)
    screen.upload_zip(data)
    errors = screen.texts("error")
    assert errors and all("could not be written" not in m for m in errors) and any("Import failed" in m for m in errors), screen.notes


def test_a_real_unwritable_sessions_folder_reaches_the_write_failure_line(tmp_path, monkeypatch):
    """No stub: the sessions folder is read-only; the import says its place and cause."""
    screen, data = _import_screen(tmp_path, monkeypatch)
    root = screen.manager.root
    root.chmod(0o500)
    try:
        screen.upload_zip(data)
    finally:
        root.chmod(0o700)
    errors = screen.texts("error")
    assert errors and str(root) in errors[0] and "no right to write" in errors[0] and "Import failed" not in errors[0], screen.notes
