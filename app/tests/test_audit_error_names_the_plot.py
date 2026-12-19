"""An audit step error names the step and its place (a plot's own tier 3 names the plot), and the audit names EVERY plot it cannot build, not only the first
(PLOT-TABLE-ORDER-1, review point 4; since the third tier went through the audit copy, demo step 7).

Two plots whose steps at their own tier 3 cannot run give ONE error that names both (the step id and `T3:<plot>` of each), `AuditRunError.step_id` and `.place` are those of
the first, and `EXPORT_NOT_CREATED.txt` carries the whole text. The same step that breaks several plots is told once. Real engine, real recipe (the demo).

Mutation index (seen failing): MUTATION E1 `_Run.run` raises at the first failing plot (the second plot is not named).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_error_names_the_plot.py -q
"""
import pytest

from app.modules.export_audit_check import StepFailure, blocked_audit_notice
from app.modules.audit_run import AuditRunError
from app.tests.test_audit_view import RECIPE_ID, World
from app.modules.session_manager import make_audit_step


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    from utils.table_keys import clear_data_analysis_recipe_cache
    yield World(tmp_path_factory.mktemp("error_names_the_plot"))
    clear_data_analysis_recipe_cache()


FIRST, SECOND = "multi_resistance_by_country", "multi_resistance_by_source"     # each the only reader of its own named T3
PLACE = {FIRST: "T3:multiresistant_per_country", SECOND: "T3:multiresistant_per_source"}


def broken(plot, column="not_a_column"):
    """A step at the named T3 that only this plot reads, that cannot run: it filters on a column the table does not have."""
    return [make_audit_step("filter_row", {"column": column, "op": "ge", "value": 2000.0, "na": "remove"}, reason="r", place=PLACE[plot])]


def test_the_error_names_the_step_and_the_plot_in_its_place(world):
    with pytest.raises(AuditRunError) as caught:
        world.audit().run_of(RECIPE_ID, broken(FIRST), world.plans)
    assert f"at {PLACE[FIRST]}" in str(caught.value) and caught.value.place == PLACE[FIRST] and caught.value.step_id.endswith("_1")


def test_two_failing_plots_are_both_named_in_one_error_with_the_first_as_its_step_and_place(world):
    nodes = broken(FIRST) + broken(SECOND)
    with pytest.raises(AuditRunError) as caught:
        world.audit().run_of(RECIPE_ID, nodes, world.plans)
    text = str(caught.value)
    assert f"at {PLACE[FIRST]}" in text and f"at {PLACE[SECOND]}" in text, text
    assert caught.value.place == PLACE[FIRST], "step_id and place are those of the first failure, in the order of the recipe"


def test_a_plot_that_reads_the_same_table_but_has_no_broken_step_is_not_named(world):
    with pytest.raises(AuditRunError) as caught:
        world.audit().run_of(RECIPE_ID, broken(FIRST), world.plans)
    assert SECOND not in str(caught.value) and PLACE[SECOND] not in str(caught.value), "the other plot has a place of its own and no broken step"


def test_the_refusal_text_carries_the_whole_error_and_the_plot_whose_table_showed_it(world):
    with pytest.raises(AuditRunError) as caught:
        world.audit().run_of(RECIPE_ID, broken(FIRST) + broken(SECOND), world.plans)
    text = blocked_audit_notice([StepFailure(caught.value.step_id, caught.value.place, str(caught.value), plots=[FIRST])])
    assert text.startswith("EXPORT NOT CREATED") and FIRST in text
    assert PLACE[FIRST] in text and PLACE[SECOND] in text and "nothing was exported" in text
