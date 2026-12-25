"""A failing audit step gives the user ONE plain line at every kind of place, not only at tier 1 (review of S6, point 2).

Try returns the line in `TrialResult.error` (never raises): it names the step and the place, the column, and carries no Polars class name or traceback. The kinds of place: the tier 1 of a
table, a named T2, a named T3. The failures: a column that is not there (`ColumnNotFoundError`) and a comparison the column's type cannot make (`TransformationError`, a text value against a
number). The place for one plot has its own test beside the fix of its writer (`test_audit_one_plot_drop_home.py`).

Mutation: `PlaceTrial.try_step` lets the error through unchanged (no `_plain`, or no catch) -> the line carries the class name or the test raises.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_failing_step_every_place.py -q
"""
import pytest

from app.modules.audit_trial import PlaceTrial
from app.modules.session_manager import make_audit_step
from app.tests.test_audit_view import RECIPE_ID, World

PLACES = [("T1:ResFinder", "identity"), ("T2:hits_by_gene_count", "identity"), ("T3:hits_no_hit_labelled", "identity")]
# The name each place has in a message: the name HOME gives it (D-1766), with the `ui_label` the recipe files write.
TOLD = {"T1:ResFinder": "T1: ResFinder",
        "T2:hits_by_gene_count": "T2: Antimicrobial resistance gene hits with the gene count of their sample, most genes first (of ResFinder_genes)",
        "T3:hits_no_hit_labelled": 'T3: Antimicrobial resistance genes, one cell per sample and gene (for the heatmap) (of ResFinder_genes)'}
RAW_WORDS = ("Traceback", "polars.exceptions", "ColumnNotFoundError", "ComputeError", "SchemaError")


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    from utils.table_keys import clear_data_analysis_recipe_cache
    yield World(tmp_path_factory.mktemp("failing_step"))
    clear_data_analysis_recipe_cache()


def tried(place, column, value):
    return [make_audit_step("filter_row", {"column": column, "op": "ge", "value": value, "na": "remove"}, reason="x", place=place)]


@pytest.mark.parametrize("place,_column", PLACES)
def test_a_column_that_is_not_there_is_one_plain_line_naming_the_column_and_the_place(world, tmp_path, place, _column):
    result = PlaceTrial(world.orch, world.audit(), tmp_path / "audit_trial").try_step(RECIPE_ID, [], tried(place, "no_such_column_here", 1), world.plans)
    assert result.error and "no_such_column_here" in result.error, result
    assert not any(w in result.error for w in RAW_WORDS), result.error
    assert f" at {TOLD[place]} cannot be applied: " in result.error, result.error


@pytest.mark.parametrize("place,column", PLACES)
def test_a_value_the_column_type_cannot_be_compared_with_is_one_plain_line(world, tmp_path, place, column):
    result = PlaceTrial(world.orch, world.audit(), tmp_path / "audit_trial").try_step(RECIPE_ID, [], tried(place, column, "not a number"), world.plans)
    assert result.error, "the step must be refused or told, never run silently"
    assert not any(w in result.error for w in RAW_WORDS), result.error
