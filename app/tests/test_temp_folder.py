"""D4 of the Windows retest: a temporary folder that a late helper holds must not cancel an export that succeeded (app/modules/temp_folder.py)."""
import errno
import shutil
from pathlib import Path

import pytest

from app.modules.temp_folder import remove_folder, temporary_folder


def _busy():
    return PermissionError(32, "The process cannot access the file because it is being used by another process")


def test_a_folder_that_is_in_use_for_a_moment_is_deleted_at_the_next_try(tmp_path):
    folder = tmp_path / "scratch"
    folder.mkdir()
    (folder / "f.txt").write_text("x")
    calls = []

    def flaky(path):
        calls.append(path)
        if len(calls) < 3:
            raise _busy()
        shutil.rmtree(path)

    pauses = []
    assert remove_folder(folder, remove=flaky, sleep=pauses.append, say=lambda text: None) is True
    assert len(calls) == 3 and len(pauses) == 2 and not folder.exists()


def test_a_folder_that_stays_in_use_never_raises_and_says_so(tmp_path):
    folder = tmp_path / "scratch"
    folder.mkdir()
    said = []

    def always_busy(path):
        raise _busy()

    assert remove_folder(folder, retries=4, remove=always_busy, sleep=lambda s: None, say=said.append) is False
    assert folder.exists() and len(said) == 1 and "could not be deleted yet" in said[0]


def test_an_error_inside_the_block_is_not_hidden_and_the_folder_is_still_removed():
    seen = {}
    with pytest.raises(ValueError):
        with temporary_folder() as folder:
            seen["path"] = Path(folder)
            (seen["path"] / "a").write_text("x")
            raise ValueError("the export failed for its own reason")
    assert not seen["path"].exists()


def test_the_block_ends_normally_when_the_deletion_does_not_work(monkeypatch):
    """The reported defect: the exception of the cleanup used to leave the `with` block and cancel the download."""
    import app.modules.temp_folder as module
    monkeypatch.setattr(module.shutil, "rmtree", lambda path, *a, **k: (_ for _ in ()).throw(_busy()))
    monkeypatch.setattr(module, "PAUSE_SECONDS", 0)
    with temporary_folder(retries=2, pause=0, say=lambda text: None) as folder:
        (Path(folder) / "held").write_text("x")
        result = "download delivered"
    assert result == "download delivered"
    monkeypatch.undo()
    shutil.rmtree(folder, ignore_errors=True)         # the test's own cleaning, the module left it


def test_a_folder_already_gone_is_not_an_error(tmp_path):
    assert remove_folder(tmp_path / "never_made") is True


def test_a_foreign_error_number_is_also_tried_again(tmp_path):
    folder = tmp_path / "s"
    folder.mkdir()
    n = []

    def once(path):
        n.append(1)
        if len(n) == 1:
            raise OSError(errno.EBUSY, "busy")
        shutil.rmtree(path)

    assert remove_folder(folder, remove=once, sleep=lambda s: None) is True


def test_the_export_handler_uses_no_plain_temporary_directory():
    """The three scratch folders of the export (the bundle's files, the report's render, the temporary session of D-1321) go through `temporary_folder`; a plain TemporaryDirectory would bring the defect back."""
    source = (Path(__file__).resolve().parents[1] / "handlers" / "export_handlers.py").read_text(encoding="utf-8")
    assert "TemporaryDirectory(" not in source
    assert source.count("with temporary_folder() as") == 3


def test_the_session_import_and_the_session_part_use_no_plain_temporary_directory():
    """The import reader's scratch folder (the recipe copy judged before anything is written) goes through `temporary_folder` too (ES-3 review)."""
    modules = Path(__file__).resolve().parents[1] / "modules"
    for name in ("session_import.py", "session_part.py"):
        source = (modules / name).read_text(encoding="utf-8")
        assert "TemporaryDirectory(" not in source and "mkdtemp(" not in source, name
    assert "with temporary_folder() as" in (modules / "session_import.py").read_text(encoding="utf-8")
