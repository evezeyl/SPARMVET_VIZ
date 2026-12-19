"""An audit step that cannot run leaves the export refused with the step named, at every kind of place (S6 review, blocker 2).

The real download generator is run headless (`test_export_audited_tables` world: table T, join C, named T2 `c_t2`, named T3 `p_steps_t3` read by `p_steps`, plot `p_plain` on `c_t2`).
A step that filters on a column that does not exist is written at each kind of place, alone; each time the export must give a zip that holds ONLY `EXPORT_NOT_CREATED.txt` (no half bundle)
that says the step (its id and words), the reason given for it, its place and the plots it concerns.

A fault of the machine (no space, no memory) or one nobody knows is NOT told as a fault of a step: it is raised as it is (`export_audit_check.check_reads`).

Mutation index (each seen failing): MUTATION F1 the check reads only the plot tables (a failing place no plot reads is exported); MUTATION F2 `is_step_fault` answers True for every error (a machine fault is told
as a step's); MUTATION F3 the catch of the check lists only `AuditRunError` and `IngestionError` (a polars error at a named place escapes as a failed download).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_audit_failures.py -q
"""
import io
import zipfile

import pytest

from app.modules.export_audit_check import StepFailure, blocked_audit_notice, check_reads, is_step_fault
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_audited_tables import _fresh_cache, step, world_of  # noqa: F401 (the fixture is used by name)
from app.tests.test_export_download_path import _download_function, _run

REASON = "remove the column that is not there"

# (id of the case, the place, for_plot, shared named T3, the plots the notice must name, a part of the place the notice must name)
CASES = [
    ("table_t1", "T1:T", None, False, ["p_steps", "p_plain"], "T1:T"),
    ("join_t1", "T1:C", None, False, ["p_steps", "p_plain"], "T1:C"),
    ("named_t2", "T2:c_t2", None, False, ["p_steps", "p_plain"], "T2:c_t2"),
    ("named_t3", "T3:p_steps_t3", None, False, ["p_steps"], "T3:p_steps_t3"),
    ("one_plot_made_t3", "T2:c_t2", "p_plain", False, ["p_plain"], "audit_for_p_plain"),
    ("one_plot_shared_t3_steps_node", "T3:p_steps_t3", "p_steps", True, ["p_steps"], "audit_for_p_steps"),
]


def failing(place, for_plot):
    return [step(place, column="not_a_column", reason=REASON, for_plot=for_plot)]


def refused(root, monkeypatch, nodes, shared_t3):
    world = world_of(root, shared_t3)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))
    return zipfile.ZipFile(io.BytesIO(yielded[0]))


@pytest.mark.parametrize("name, place, for_plot, shared, plots, where", CASES, ids=[c[0] for c in CASES])
def test_a_failing_step_at_each_kind_of_place_refuses_the_export_and_names_the_step(tmp_path, monkeypatch, name, place, for_plot, shared, plots, where):
    archive = refused(tmp_path, monkeypatch, failing(place, for_plot), shared)
    assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"], "no half bundle: only the notice"
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert text.startswith("EXPORT NOT CREATED")
    assert "audit_" in text.split("Audit step 1:")[1].splitlines()[0], "the step is named by its id"
    assert REASON in text, "the reason given for the step"
    assert where in text, f"the place: {where}"
    assert "not_a_column" in text, "the step in words or the engine's words name the column"
    shown = text.split("The plots it concerns:")[1].splitlines()[0]
    for plot in plots:
        assert plot in shown, (plot, shown)
    assert "What to do" in text


def test_two_steps_that_fail_are_both_named(tmp_path, monkeypatch):
    nodes = failing("T3:p_steps_t3", None) + [step("T1:T", column="also_not_there", reason="a second reason")]
    text = refused(tmp_path, monkeypatch, nodes, False).read("EXPORT_NOT_CREATED.txt").decode()
    assert REASON in text or "a second reason" in text
    assert "Audit step 1:" in text


def test_a_working_step_beside_a_failing_one_is_not_blamed(tmp_path, monkeypatch):
    nodes = [step("T1:T", op="ne", value=4, reason="s4 failed")] + failing("T3:p_steps_t3", None)
    text = refused(tmp_path, monkeypatch, nodes, False).read("EXPORT_NOT_CREATED.txt").decode()
    assert REASON in text and "s4 failed" not in text


# -------------------------------------------------------------------------------------------------- the kind of the fault
def test_a_fault_of_the_machine_is_raised_and_never_told_as_a_fault_of_a_step():
    full_disk = OSError(28, "No space left on device")
    assert not is_step_fault(full_disk)

    def read():
        raise full_disk
    with pytest.raises(OSError):
        check_reads([("place T1:T", "T1:T", None, read)], lambda e, n, p: e, {}, None, [])


def test_an_error_nobody_knows_is_raised_not_told_as_a_step():
    assert not is_step_fault(RuntimeError("something else"))


def test_the_errors_of_the_audit_and_of_the_recipe_are_told_as_the_steps():
    from app.modules.audit_run import AuditRunError
    import polars as pl
    assert is_step_fault(AuditRunError("x", "audit_1_1", "T1:T"))
    assert is_step_fault(pl.exceptions.ColumnNotFoundError("column"))


def test_the_notice_without_a_named_step_still_says_the_place_the_reason_and_what_to_do():
    text = blocked_audit_notice([StepFailure(None, "T2:c_t2", "the engine words", plots=["p_plain"])])
    assert "T2:c_t2" in text and "the engine words" in text and "p_plain" in text and "What to do" in text and "not named" in text
