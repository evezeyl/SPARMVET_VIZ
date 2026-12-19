"""A step on a column that is gone after a metadata update is told by the audit's own plain error at that step; nothing is dropped silently (S1, M725; built in full by S6).

The metadata is updatable (M723 to M726): the same session keeps its steps (`test_steps_cannot_mix_live.py`) and the audit runs them again on the new metadata. A step whose column the new
metadata no longer has cannot run. What the user sees today is the audit's own error: it names the step and the place it is written at (`AuditRunError.step_id`, `.place`), and the run does
not go on without the step. The red mark and the set-aside of M725 (the update proceeds, the step waits for the user) are slice S6; this test is the floor that must hold until then.

Mutation: this test fails if the run does not raise (pytest.raises); the audit run raises at the step that cannot run.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_step_on_a_vanished_column_is_told.py -q
"""
import pytest

from app.modules.audit_run import AuditRunError
from app.modules.session_manager import make_audit_step
from app.tests.test_audit_view import RECIPE_ID, World


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    from utils.table_keys import clear_data_analysis_recipe_cache
    yield World(tmp_path_factory.mktemp("vanished_column"))
    clear_data_analysis_recipe_cache()


def _step(column, place="T2:samples_with_era"):
    return make_audit_step("filter_row", {"column": column, "op": "ge", "value": 2000.0, "na": "remove"}, reason="made before the metadata update", place=place)


def test_a_step_on_a_column_that_is_gone_is_a_plain_error_at_that_step(world):
    gone = _step("column_the_new_metadata_lacks")
    with pytest.raises(AuditRunError) as caught:
        world.audit().run_of(RECIPE_ID, [gone], world.plans)
    assert caught.value.step_id.startswith("audit_") and caught.value.place == "T2:samples_with_era"      # the id of the step in the audit copy
    assert "column_the_new_metadata_lacks" in str(caught.value), str(caught.value)


def test_the_step_is_not_skipped_when_other_steps_can_run(world):
    """The control and the point: a good step beside the bad one does not make the bad one disappear."""
    good, gone = _step("year"), _step("column_the_new_metadata_lacks")
    with pytest.raises(AuditRunError) as caught:
        world.audit().run_of(RECIPE_ID, [good, gone], world.plans)
    assert caught.value.step_id.endswith("_2") and "column_the_new_metadata_lacks" in str(caught.value), "the second step of the copy is the bad one"


def test_the_good_step_alone_runs(world):
    run = world.audit().run_of(RECIPE_ID, [_step("year")], world.plans)
    assert run is not None
