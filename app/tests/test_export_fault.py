"""A fault of the machine during the export ends in ONE plain line and a zip that says the export was not created (FROM-EXPORT-FIX point 1).

The real download generator is run headless (`test_export_audited_tables` world). A disk that is full (OSError 28), no memory, a Polars error that carries an operating-system error
number, or an error nobody knows, is raised where the export reads a place. Before the fix the exception left `export_bundle_download` and the user got a failed download with no word.

What must hold: the generator hands over ONE zip that holds only `EXPORT_NOT_CREATED.txt`; the notification and the zip say the computer stopped the export (a machine fault: disk full, memory)
and that it is NOT the user's audit steps or recipe; an unexpected fault gets the line for an unexpected fault and the traceback in the log (never swallowed).

Mutation index (each seen failing): MUTATION M1 the handler catches `WriteFailure` only (the exception leaves the generator); MUTATION M2 `export_fault_text` tells every error as the machine's
(the unexpected fault says the computer); MUTATION M3 the machine words ignore the error number (a full disk is not named).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_fault.py -q
"""
import io
import logging
import zipfile

import polars as pl
import pytest

from app.modules import export_places
from app.modules.export_fault import export_fault_text
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_audited_tables import _fresh_cache, step, world_of  # noqa: F401 (the fixture is used by name)
from app.tests.test_export_download_path import _download_function, _run

MACHINE_CASES = [
    ("disk_full", OSError(28, "No space left on device"), "disk is full"),
    ("no_memory", MemoryError(), "out of memory"),
    ("polars_with_os_error", pl.exceptions.ComputeError("No space left on device (os error 28)"), "disk is full"),
    ("read_only", OSError(30, "Read-only file system"), "read-only"),
]


def _export_with_a_fault(root, monkeypatch, error, with_step):
    world = world_of(root, False)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")

    def broken(self, *args, **kwargs):
        raise error
    monkeypatch.setattr(export_places.PlaceReader, "place", broken)
    notes = []
    kwargs = audit_kwargs(world, [step("T1:T", op="ne", value=4, reason="s4 failed")]) if with_step else {}
    yielded = _run(_download_function(world, view, notes, monkeypatch, flags=FLAGS, **kwargs))
    return yielded, notes


@pytest.mark.parametrize("name, error, words", MACHINE_CASES, ids=[c[0] for c in MACHINE_CASES])
def test_a_fault_of_the_machine_ends_in_one_plain_line_and_no_half_zip(tmp_path, monkeypatch, name, error, words):
    yielded, notes = _export_with_a_fault(tmp_path, monkeypatch, error, with_step=True)
    assert len(yielded) == 1, "one zip, nothing else"
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"], "no half bundle"
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert words in text and "computer" in text, text
    assert "not a fault of your audit steps or your recipe" in text
    assert "Suggestion:" in text
    shown = [m for t, m in notes if t == "error"]
    assert shown and words in shown[-1], notes


def test_an_unexpected_fault_gets_the_unexpected_line_and_stays_in_the_log(tmp_path, monkeypatch, caplog):
    with caplog.at_level(logging.ERROR):
        yielded, notes = _export_with_a_fault(tmp_path, monkeypatch, RuntimeError("a bug of ours"), with_step=True)
    text = zipfile.ZipFile(io.BytesIO(yielded[0])).read("EXPORT_NOT_CREATED.txt").decode()
    assert "unexpected fault" in text and "RuntimeError" not in text and "a bug of ours" not in text, "no error name for the reader; the log has it"
    assert "computer stopped it" not in text, "an unknown fault is not blamed on the machine"
    assert any("a bug of ours" in (r.exc_text or "") or (r.exc_info and "a bug of ours" in str(r.exc_info[1])) for r in caplog.records), "the traceback is in the log"
    assert [m for t, m in notes if t == "error" and "unexpected fault" in m]


def test_a_fault_of_the_machine_without_audit_steps_is_told_too(tmp_path, monkeypatch):
    world = world_of(tmp_path, False)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    real = world.orch.compute_data_analysis_recipe_keys
    state = {"calls": 0}

    def full_disk_at_the_second_call(*args, **kwargs):
        state["calls"] += 1
        if state["calls"] >= 1:
            raise OSError(28, "No space left on device")
        return real(*args, **kwargs)
    monkeypatch.setattr(world.orch, "compute_data_analysis_recipe_keys", full_disk_at_the_second_call)
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS))
    assert len(yielded) == 1
    assert "disk is full" in zipfile.ZipFile(io.BytesIO(yielded[0])).read("EXPORT_NOT_CREATED.txt").decode()


def test_the_text_of_each_fault_is_one_line_with_a_suggestion():
    for _name, error, _words in MACHINE_CASES:
        text, machine = export_fault_text(error)
        assert machine and "\n" not in text and text.count("Suggestion:") == 1
    text, machine = export_fault_text(RuntimeError("x"))
    assert not machine and "\n" not in text


# -------------------------------------------------------------------------------------------------- a fault of the recipe (the review's F5)
def _recipe_faults():
    from utils.errors import RecipeLoadError
    from utils.recipe_graph import GraphProblem, RecipeGraphError
    return [("graph", RecipeGraphError([GraphProblem("plots.p.from", "names 'nowhere'")]), "nowhere")]


@pytest.mark.parametrize("name, error, words", _recipe_faults(), ids=[c[0] for c in _recipe_faults()])
def test_a_fault_of_the_recipe_is_told_as_the_recipes_not_as_unexpected(tmp_path, monkeypatch, caplog, name, error, words):
    """Before: the line said "an unexpected fault ... report it with the app's log" for a recipe that changed on disk after it was opened."""
    world = world_of(tmp_path, False)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    notes = []
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    path.write_text(path.read_text().replace("from: C", "from: nowhere"))      # the recipe changed on disk after HOME opened it: the REAL path, no patched error
    with caplog.at_level(logging.ERROR):
        yielded = _run(_download_function(world, view, notes, monkeypatch, flags=FLAGS))
    text = zipfile.ZipFile(io.BytesIO(yielded[0])).read("EXPORT_NOT_CREATED.txt").decode()
    assert "the recipe" in text and words in text, text
    assert "unexpected" not in text and "report it" not in text and "computer" not in text, text
    assert "Suggestion:" in text and "Validate" in text
    assert not [r for r in caplog.records if r.levelno >= logging.ERROR], "a fault of the recipe is no programming error: no traceback in the log"
    assert [m for t, m in notes if t == "error" and "recipe" in m]


def test_the_machine_still_wins_over_the_recipe_and_an_unknown_error_stays_unexpected():
    from utils.errors import RecipeLoadError
    error = RecipeLoadError("x")
    error.__cause__ = OSError(28, "No space left on device")
    text, machine = export_fault_text(error)
    assert machine and "disk is full" in text
    assert "unexpected" in export_fault_text(KeyError("k"))[0]


def test_a_recipe_file_that_cannot_be_read_is_told_as_the_recipes_too():
    """A broken YAML gives `RecipeLoadError` (in the harness it is raised before the handler, so the line is proved on the function the handler calls)."""
    from utils.errors import RecipeLoadError
    text, machine = export_fault_text(RecipeLoadError("cannot load data analysis recipe: Malformed YAML"))
    assert not machine and "the recipe or its data could not be used" in text and "Malformed YAML" in text and "unexpected" not in text and "report it" not in text
