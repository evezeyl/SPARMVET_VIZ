"""HOME says "wrong file" only for a fault of the file itself (D-1687; refines D-0763, D-0764; task HOME-DATA-CHECK-FILE-PROBLEM-KIND).

A table that could not be read because of the machine (an OS error such as no right or no space, no memory) or of the app's own code is told as that, with a suggestion,
never as a refused file. A missing file stays "missing", a file with a real fault stays "wrong file". Words are PROVISIONAL.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_wrong_file_kind.py -q
"""
import errno

import polars as pl
import pytest

from app.modules.import_switch import Uploads
from app.modules import data_import_check  # noqa: F401  (the importers of the changed modules load together)
from app.modules.data_analysis_recipe_validator import data_status_of, data_status_text
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.shared.failure_kind import APP, FILE, MACHINE, fault_owner
from app.shared.file_check import reason
from app.tests.test_data_analysis_recipe_data_check import _listed, _make_data_analysis_recipe
from utils.errors import IngestionError
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _status(recipe):
    return data_status_of(check_data_analysis_recipe_data(recipe, with_ids=False))


def _failing_read(monkeypatch, error):
    def boom(self, *args, **kwargs):
        raise error
    monkeypatch.setattr(DataOrchestrator, "prepare_ingredient", boom)


def test_a_real_fault_of_the_file_is_still_a_wrong_file(tmp_path):
    recipe = _listed(_make_data_analysis_recipe(tmp_path, reads_header="sample_id\tread_count"))
    check = check_data_analysis_recipe_data(recipe, with_ids=False)
    assert [p.kind for p in check.problems] == ["wrong_file"]
    status = data_status_of(check)
    assert status.wrong and not status.faults and "is refused" in status.wrong[0]


def test_a_missing_file_stays_missing(tmp_path):
    recipe = _listed(_make_data_analysis_recipe(tmp_path))
    (tmp_path / "b.tsv").unlink()
    check = check_data_analysis_recipe_data(recipe, with_ids=False)
    assert [p.kind for p in check.problems] == ["missing_file"]
    assert data_status_of(check).missing and not data_status_of(check).faults


@pytest.mark.parametrize("error", [
    PermissionError(errno.EACCES, "Permission denied"),
    OSError(errno.ENOSPC, "No space left on device"),
    OSError("the disk failed"),
    MemoryError("no memory"),
    OSError(errno.EIO, "Input/output error"),
], ids=["permission", "disk_full", "plain_oserror", "memory", "io_error"])
def test_a_machine_fault_is_told_as_a_machine_fault_with_a_suggestion(tmp_path, monkeypatch, error):
    recipe = _listed(_make_data_analysis_recipe(tmp_path))
    _failing_read(monkeypatch, error)
    check = check_data_analysis_recipe_data(recipe, with_ids=False)
    assert check.problems and all(p.kind == "machine_fault" for p in check.problems)
    status = data_status_of(check)
    assert status.faults and not status.wrong and not status.missing and not status.usable
    assert "A file or the machine failed, not your recipe" in status.faults[0] and "reload" in status.faults[0]
    text = data_status_text("proj", status, uploads=Uploads(True, True))
    assert "Not read:" in text and "Refused:" not in text and "is refused" not in text


def test_a_machine_error_wrapped_in_the_ingestion_error_is_still_the_machines(tmp_path, monkeypatch):
    recipe = _listed(_make_data_analysis_recipe(tmp_path))
    try:
        try:
            raise PermissionError(errno.EACCES, "Permission denied")
        except PermissionError as cause:
            raise IngestionError("could not read the file") from cause
    except IngestionError as wrapped:
        _failing_read(monkeypatch, wrapped)
    assert [p.kind for p in check_data_analysis_recipe_data(recipe, with_ids=False).problems][0] == "machine_fault"


def test_a_fault_of_the_apps_own_code_is_not_a_wrong_file_either(tmp_path, monkeypatch):
    recipe = _listed(_make_data_analysis_recipe(tmp_path))
    _failing_read(monkeypatch, KeyError("oops"))
    check = check_data_analysis_recipe_data(recipe, with_ids=False)
    assert all(p.kind == "app_fault" for p in check.problems)
    assert "Fault in the app, not in your recipe" in data_status_of(check).faults[0]


def test_the_owner_of_a_fault():
    assert fault_owner(IngestionError("a value does not fit")) == FILE
    assert fault_owner(pl.exceptions.SchemaError("bad")) == FILE
    assert fault_owner(FileNotFoundError(errno.ENOENT, "gone")) == FILE      # the place of the file decides: missing
    assert fault_owner(PermissionError(errno.EACCES, "no")) == MACHINE
    assert fault_owner(MemoryError()) == MACHINE
    assert fault_owner(pl.exceptions.ComputeError("io error (os error 28)")) == MACHINE
    assert fault_owner(KeyError("x")) == APP


def test_data_import_does_not_call_a_machine_fault_a_refused_file():
    machine = reason(PermissionError(errno.EACCES, "Permission denied"))
    assert "not because of the file itself" in machine and "Suggestion:" in machine
    real = reason(IngestionError("The column 'reads' is declared as Float64"))
    assert "not because of the file itself" not in real and "Float64" in real
