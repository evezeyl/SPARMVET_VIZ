"""The key candidates read from the demo recipe (read only).

Moved from libs/utils/tests/test_key_candidates.py (D-0801, M751 point 2a): these tests read the shipped app recipes, data or examples, so they belong to the app and not to the library.
"""
from pathlib import Path
import pytest
from utils import action_names
from utils.recipe_graph import key_candidate_sources, key_candidates_for
from utils.recipe_loader import load_recipe

DEMO = Path(__file__).resolve().parents[2] / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml"


@pytest.fixture(scope="module")
def demo():
    raw, problems = load_recipe(str(DEMO))
    assert raw is not None
    return raw


def test_demo_the_aggregate_has_its_group_columns(demo):
    # the aggregate is the named T2 `country_year_counts`; the table that holds it has no aggregation in its tier 1 (D-1463: a table id reads its tier 1 only)
    assert key_candidates_for(demo, "country_year_counts") == [("country", "year_label")]
    assert key_candidates_for(demo, "QA_aggregated_no_key") == [("sample_id",)]


def test_demo_the_value_over_all_samples_has_the_entity_key(demo):
    assert key_candidates_for(demo, "QA_population_zscore") == [("sample_id",)]
    assert key_candidates_for(demo, "n50_with_zscore") == [("sample_id",)]


def test_demo_the_per_sample_table_offers_the_group_columns_only(demo):
    """The entity key is not offered here: the steps that say the kind of a gene (polars_explode, polars_with_row_index) are not read by the walk by names, so it never
    says that `sample_id` is still there."""
    assert key_candidates_for(demo, "amr_genes_per_sample") == [("sample_id", "country")]
    assert key_candidates_for(demo, "QA_AMR_per_sample") == []                    # its tier 1 alone has no aggregation


def test_demo_a_long_table_with_an_unreadable_step_offers_nothing(demo):
    assert key_candidates_for(demo, "Quast_with_metadata") == []


def test_nothing_in_the_demo_recipe_is_read_as_a_declared_key(demo):
    """The library reads no recipe key for the declared key (its name and place are not decided, D-0489): no candidate of the demo is told as declared in the recipe."""
    assert all(source != "declared in the recipe" for table in demo["joins"] for _, source in key_candidate_sources(demo, table))
