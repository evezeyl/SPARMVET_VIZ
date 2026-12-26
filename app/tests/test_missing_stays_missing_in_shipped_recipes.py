"""A missing value in a shipped recipe looks like a missing value: it is not given the colour or the count of a real value.

Each case runs the recipe's own steps on a small table with a value left out. The data is invented.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_missing_stays_missing_in_shipped_recipes.py -q
"""
import contextlib
import io
from pathlib import Path

import polars as pl
import pytest
import yaml

import transformer.actions  # noqa: F401
from transformer.data_wrangler import DataWrangler
from utils.table_keys import load_data_analysis_recipe

RECIPES = Path(__file__).resolve().parents[2] / "testing" / "recipes"
GREY = "#6c757d"


def steps_of(name, node):
    """The steps of the named place, wherever the recipe writes it."""
    if isinstance(node, dict):
        if isinstance(node.get(name), dict) and "steps" in node[name]:
            return node[name]["steps"]
        for value in node.values():
            found = steps_of(name, value)
            if found is not None:
                return found
    return None


def run(table: dict, steps) -> pl.DataFrame:
    with contextlib.redirect_stdout(io.StringIO()):
        return DataWrangler().run(pl.LazyFrame(table), steps).collect()


@pytest.fixture(scope="module")
def cgmlst():
    with contextlib.redirect_stdout(io.StringIO()):
        return load_data_analysis_recipe(RECIPES / "cgmlst_hamming.yaml").raw


def test_a_pair_with_no_distance_is_grey_not_far(cgmlst):
    shown = run({"missing_alleles_pair": [1, 2, 3], "hamming": pl.Series([3, 100, None], dtype=pl.Int64)}, steps_of("pairs_per_hamming_missing", cgmlst))
    assert dict(zip(shown["hamming"], shown["point_colour"])) == {3: "#d62828", 100: "#345beb", None: GREY}


def test_an_isolate_with_no_percentage_is_grey_not_poor(cgmlst):
    typed = pl.Series([99, 92, 50, None, 0], dtype=pl.Int64)
    shown = run({"isolate": list("abcde"), "typed_alleles_isolate": typed, "scheme_size": pl.Series([100, 100, 100, 100, 0], dtype=pl.Int64)},
                steps_of("percent_typed", cgmlst))
    assert shown["bar_colour"].to_list() == ["#2e9e5b", "#f28e2b", "#d62828", GREY, GREY]


def test_a_sample_with_no_phenotype_has_no_resistance_count():
    steps = yaml.safe_load((RECIPES / "1_test_data_ST22_dummy/assembly/Summary_phenotype_length_fragmentation_assembly.yaml").read_text())["steps"]
    rows = [("s1", "Ampicillin"), ("s1", None), ("s2", "Susceptible"), ("s3", "unknown[x]"), ("s4", None), ("s5", "")]
    shown = run({"sample_id": [r[0] for r in rows], "ST": ["22"] * len(rows), "category": ["phenotype"] * len(rows),
                 "value": pl.Series([r[1] for r in rows], dtype=pl.String)}, steps[:3])
    assert dict(zip(shown["sample_id"], shown["phenotype_count"])) == {"s1": 1, "s2": 0, "s3": 0, "s4": None, "s5": None}
