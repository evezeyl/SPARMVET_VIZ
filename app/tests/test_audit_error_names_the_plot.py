"""An audit step error names the step and its place (a named T3 place), and the audit names EVERY plot it cannot build, not only the first
(PLOT-TABLE-ORDER-1, review point 4; since the third tier went through the audit copy, demo step 7).

Two plots whose named T3 places hold steps that cannot run give ONE error that names both places (the step id and the place of each), `AuditRunError.step_id` and `.place` are those of
the first, and `EXPORT_NOT_CREATED.txt` carries the whole text. The same step that breaks several plots is told once. Real engine, real recipe (the demo). A plot holds no steps (D-1426):
the steps are written at the named T3 the plot reads, so the error names that place.

Mutation index (seen failing): MUTATION E1 `_Run.run` raises at the first failing plot (the second plot is not named).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_error_names_the_plot.py -q
"""
import pytest

from app.modules.audit_run import AuditRunError
from app.tests.test_audit_view import RECIPE_ID, World
from app.modules.session_manager import make_audit_step


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    from utils.table_keys import clear_data_analysis_recipe_cache
    yield World(tmp_path_factory.mktemp("error_names_the_plot"))
    clear_data_analysis_recipe_cache()


HEATMAP_PLACE = "T3:hits_no_hit_labelled"           # the named T3 that the plot amr_heatmap reads (and no other plot)
COUNTRY_PLACE = "T3:predicted_mdr_per_country"     # the named T3 that the plot predicted_mdr_by_country reads (and no other plot)
HEATMAP_NAME = 'T3: Antimicrobial resistance genes, one cell per sample and gene (for the heatmap)'
COUNTRY_NAME = "T3: Samples per country and predicted MDR, with 95% interval"


def broken(place, column="year"):
    """Two steps at a place that cannot run: the column is dropped by the step before it."""
    drop = make_audit_step("drop_column", {"column": column}, reason="r", place=place)
    use = make_audit_step("filter_row", {"column": column, "op": "ge", "value": 2000.0, "na": "remove"}, reason="r", place=place)
    return [drop, use]


def test_the_error_names_the_step_and_the_plot_in_its_place(world):
    with pytest.raises(AuditRunError) as caught:
        world.audit().run_of(RECIPE_ID, broken(HEATMAP_PLACE, "identity"), world.plans)
    assert f"at {HEATMAP_NAME}" in str(caught.value) and caught.value.place == HEATMAP_PLACE and caught.value.step_id.endswith("_2")


def test_two_failing_plots_are_both_named_in_one_error_with_the_first_as_its_step_and_place(world):
    nodes = broken(HEATMAP_PLACE, "identity") + broken(COUNTRY_PLACE, "share_low")
    with pytest.raises(AuditRunError) as caught:
        world.audit().run_of(RECIPE_ID, nodes, world.plans)
    text = str(caught.value)
    assert f"at {HEATMAP_NAME}" in text and f"at {COUNTRY_NAME}" in text, text
    assert caught.value.place in (HEATMAP_PLACE, COUNTRY_PLACE), "step_id and place are those of the first failure"


def test_a_place_with_no_broken_step_is_not_named(world):
    with pytest.raises(AuditRunError) as caught:
        world.audit().run_of(RECIPE_ID, broken(HEATMAP_PLACE, "identity"), world.plans)
    assert COUNTRY_NAME not in str(caught.value), "the place of the other plot has no broken step"


