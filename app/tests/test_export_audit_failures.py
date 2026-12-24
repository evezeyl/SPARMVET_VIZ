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

import polars as pl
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


def named(place):
    """HOME's name of a place of this world (D-1766)."""
    return {"T3:p_steps_t3": "T3: Own steps of p_steps", "T2:c_t2": "T2: C second tier"}.get(place, place.replace(":", ": "))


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
    assert named(where) in text, f"the place: {where}"
    assert "not_a_column" in text, "the step in words or the engine's words name the column"
    shown = text.split("The plots it concerns:")[1].splitlines()[0]
    for plot in plots:
        assert plot in shown, (plot, shown)
    assert "What to do" in text


PAIRS = [
    # (id of the case, the two failing steps [(place, column, reason, for_plot)], shared named T3)
    ("t1_and_t3", [("T1:T", "col_one", "reason one", None), ("T3:p_steps_t3", "col_two", "reason two", None)], False),
    ("t3_and_t1_in_the_other_order", [("T3:p_steps_t3", "col_one", "reason one", None), ("T1:T", "col_two", "reason two", None)], False),
    ("t2_and_t3", [("T2:c_t2", "col_one", "reason one", None), ("T3:p_steps_t3", "col_two", "reason two", None)], False),
    ("t1_and_t2", [("T1:C", "col_one", "reason one", None), ("T2:c_t2", "col_two", "reason two", None)], False),
    ("two_at_the_same_t3", [("T3:p_steps_t3", "col_one", "reason one", None), ("T3:p_steps_t3", "col_two", "reason two", None)], False),
    ("shared_t1_and_one_plot_step", [("T1:T", "col_one", "reason one", None), ("T2:c_t2", "col_two", "reason two", "p_plain")], False),
]


@pytest.mark.parametrize("name, specs, shared", PAIRS, ids=[c[0] for c in PAIRS])
def test_every_step_that_fails_by_itself_is_named_also_in_one_lineage(tmp_path, monkeypatch, name, specs, shared):
    """FROM-EXPORT-FIX point 2: after the first failing step the search goes on with the table as it was before it, so a second failing step of the same lineage is named too, with a
    line that says it was judged without the first. Before the fix only the upstream step was named."""
    nodes = [step(place, column=column, reason=reason, for_plot=plot) for place, column, reason, plot in specs]
    text = refused(tmp_path, monkeypatch, nodes, shared).read("EXPORT_NOT_CREATED.txt").decode()
    assert "reason one" in text and "reason two" in text, text
    assert "col_one" in text and "col_two" in text, "the engine words of each step"
    assert "Audit step 1:" in text and "Audit step 2:" in text
    assert text.count("Audit step ") == 2, "each step once"
    assert "judged without it" in text and "Found after step" in text, "the second step says it was judged without the first"
    for block in text.split("Audit step ")[1:]:
        own = "col_one" if "reason one" in block else "col_two"
        assert own in block.split("The engine says:")[1].split("\n")[0], f"the engine words of a step are its own: {block}"


def test_three_failing_steps_in_one_lineage_are_all_named(tmp_path, monkeypatch):
    nodes = [step("T1:T", column="c1", reason="r1"), step("T2:c_t2", column="c2", reason="r2"), step("T3:p_steps_t3", column="c3", reason="r3")]
    text = refused(tmp_path, monkeypatch, nodes, False).read("EXPORT_NOT_CREATED.txt").decode()
    for reason in ("r1", "r2", "r3"):
        assert reason in text, (reason, text)
    assert text.count("Audit step ") == 3


def test_a_step_that_works_beside_two_failing_ones_is_not_blamed(tmp_path, monkeypatch):
    nodes = [step("T1:T", op="ne", value=4, reason="s4 failed"), step("T2:c_t2", column="c2", reason="r2"), step("T3:p_steps_t3", column="c3", reason="r3")]
    text = refused(tmp_path, monkeypatch, nodes, False).read("EXPORT_NOT_CREATED.txt").decode()
    assert "r2" in text and "r3" in text and "s4 failed" not in text


def test_a_single_failing_step_has_no_line_about_other_steps(tmp_path, monkeypatch):
    text = refused(tmp_path, monkeypatch, failing("T1:T", None), False).read("EXPORT_NOT_CREATED.txt").decode()
    assert "judged without" not in text and "Found after" not in text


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
        check_reads([("place T1: T", "T1:T", None, read)], lambda e, n, p: e, {}, None, [])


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


# ------------------------------------------------------------------ FROM-EXPORT-FIX point 3: a refusal made while the audit copy is built
COPY_REFUSALS = [
    ("wrong_value_type", "T1:T", None, dict(column="score", op="ge", value="abc", reason="a text where a number is needed")),
    ("one_plot_wrong_value_type", "T2:c_t2", "p_plain", dict(column="score", op="ge", value="abc", reason="a text for one plot")),
]


@pytest.mark.parametrize("name, place, for_plot, kwargs", COPY_REFUSALS, ids=[c[0] for c in COPY_REFUSALS])
def test_a_step_the_copy_refuses_names_its_id_its_reason_its_place_and_its_plots(tmp_path, monkeypatch, name, place, for_plot, kwargs):
    node = step(place, for_plot=for_plot, **kwargs)
    text = refused(tmp_path, monkeypatch, [node], False).read("EXPORT_NOT_CREATED.txt").decode()
    first = text.split("Audit step 1:")[1].splitlines()
    assert node["id"] in first[0], "the step is named by its id, not 'not named'"
    assert "not named" not in text and "not known" not in text and "none found" not in text, text
    assert kwargs["reason"] in text, "the reason given for the step"
    assert f"The place: {named(place)}" in text
    shown = text.split("The plots it concerns:")[1].splitlines()[0]
    assert shown.strip(), shown
    if for_plot:
        assert for_plot in shown
    assert "The step: " in text


# -------------------------------------------------------------------------------------------------- the three mutations the review left alive (FROM-EXPORT-FIX point 7)
@pytest.mark.parametrize("error", [pl.exceptions.ComputeError("failed to write: No space left on device (os error 28)"),
                                   pl.exceptions.ComputeError("could not read: Input/output error (os error 5)"),
                                   MemoryError()], ids=["polars_disk_full", "polars_io", "memory"])
def test_a_machine_fault_that_polars_words_is_not_a_fault_of_a_step(error):
    """MUTATION K1: `is_step_fault` ignores the machine kind. A polars error that carries an operating-system error is the computer's, whatever its class."""
    assert not is_step_fault(error)

    def read():
        raise error
    with pytest.raises(type(error)):
        check_reads([("place T1: T", "T1:T", None, read)], lambda e, n, p: e, {}, None, [])


def test_an_error_of_the_audit_that_was_caused_by_the_machine_is_the_machines():
    """MUTATION K1 (the one that is not equivalent): `is_step_fault` answers by the type only. `AuditRunError` is the audit's own type, but built on a disk that is full it is a fault of
    the computer, and the export must stop with the machine's line, not blame the step."""
    from app.modules.audit_run import AuditRunError
    error = AuditRunError("the table could not be written", "audit_1_1", "T1:T")
    error.__cause__ = OSError(28, "No space left on device")
    assert not is_step_fault(error)

    def read():
        raise error
    with pytest.raises(AuditRunError):
        check_reads([("place T1: T", "T1:T", None, read)], lambda e, n, p: e, {}, None, [])


def test_the_notice_names_every_failure_it_is_given_not_only_the_first():
    """MUTATION K2: the notice stops after the first failure."""
    text = blocked_audit_notice([StepFailure("audit_1_1", "T1:T", "words one", step_words="step one", reason="why one", plots=["p_a"]),
                                 StepFailure("audit_2_1", "T3:x", "words two", step_words="step two", reason="why two", plots=["p_b"], found_after="audit_1_1")])
    for part in ("audit_1_1", "audit_2_1", "words one", "words two", "why one", "why two", "p_a", "p_b"):
        assert part in text, part
    assert text.count("Audit step ") == 2 and "Found after step" in text


def test_the_probe_of_the_run_leaves_out_a_made_place_that_no_tried_step_fills(tmp_path, monkeypatch):
    """MUTATION K3: the probe of `audit_run` keeps the empty place that only a later step fills. A working step at T1, then a failing step for one plot: the run tries the T1 step first,
    with the place of the one-plot step still empty; that must not make the working step the culprit."""
    nodes = [step("T1:T", op="ne", value=4, reason="the working step"), step("T2:c_t2", column="not_a_column", reason="the failing one-plot step", for_plot="p_plain")]
    text = refused(tmp_path, monkeypatch, nodes, False).read("EXPORT_NOT_CREATED.txt").decode()
    assert "the failing one-plot step" in text and "the working step" not in text and text.count("Audit step ") == 1, text


# -------------------------------------------------------------------------------------------------- a step that fails because an earlier valid step took its column (the review's F2a)
def _keep_score(place, reason, column="score"):
    from app.tests.test_export_audited_tables import make_audit_step
    return make_audit_step("filter_row", {"column": column, "op": "ge", "value": 3, "dtype": "Int64", "na": "remove"}, reason=reason, place=place, started_from="subtab_p_steps")


def _drop(place, column, reason="drop it"):
    from app.tests.test_export_audited_tables import make_audit_step
    return make_audit_step("drop_column", {"column": column}, reason=reason, place=place, started_from="subtab_p_steps")


def test_a_step_that_fails_because_a_valid_step_before_it_took_its_column_names_that_step(tmp_path, monkeypatch):
    """A drop is valid when nothing after its place reads the column (D-0782 b, D-0927): `score` at the end of the plot's steps. A later filter of the same place that names `score` then
    fails, because the drop took it; the notice names the step that lost its column and the step that took it, once."""
    drop = _drop("T3:p_steps_t3", "score", reason="drop the score")
    keep = _keep_score("T3:p_steps_t3", "keep the high ones")
    text = refused(tmp_path, monkeypatch, [drop, keep], False).read("EXPORT_NOT_CREATED.txt").decode()
    assert "keep the high ones" in text
    assert "Column 'score' was removed by the step" in text and f"at {named('T3:p_steps_t3')}" in text, text
    first = text.split("Audit step 2:")[0]
    assert "keep the high ones" in first and "Column 'score' was removed by the step" in first, "the note is on the step that lost its column"
    assert text.count("Column 'score' was removed") == 1, "said once, on the step that lost the column, not on the drop"


def test_nothing_is_said_about_a_removing_step_when_the_column_never_existed(tmp_path, monkeypatch):
    """Not certain, so nothing is said: the column was never there, the drop of another column is no cause."""
    nodes = [_drop("T3:p_steps_t3", "score", reason="drop the score"), _keep_score("T3:p_steps_t3", "the missing one", column="not_a_column")]
    text = refused(tmp_path, monkeypatch, nodes, False).read("EXPORT_NOT_CREATED.txt").decode()
    assert "the missing one" in text and "was removed by the step" not in text, text
