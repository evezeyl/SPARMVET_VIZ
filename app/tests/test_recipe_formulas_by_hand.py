"""The formulas of two shipped recipes, each on a few rows written here, with the result worked out by hand.

A stored table says that a result changed, not which result is right. Each test below takes the steps from the recipe as it is shipped and runs them on rows
made for the cases: the resistance score of the demo recipe, its year filter, its N50 z-score, and the pair id of `cgmlst_hamming`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_formulas_by_hand.py -q
"""
import contextlib
import io
import statistics
from pathlib import Path

import polars as pl
import pytest

import transformer.actions  # noqa: F401  (loads the registry)
from transformer.data_wrangler import DataWrangler
from utils.config_loader import ConfigManager

ROOT = Path(__file__).resolve().parents[2]


def _recipe(name: str) -> dict:
    with contextlib.redirect_stdout(io.StringIO()):
        return ConfigManager(str(ROOT / "testing" / "recipes" / f"{name}.yaml")).raw_config


def _run(rows: pl.DataFrame, steps: list) -> pl.DataFrame:
    return DataWrangler().run(rows.lazy(), steps).collect()


def test_the_resistance_score_counts_each_predicted_drug_and_nothing_else():
    steps = _recipe("1_test_data_ST22_dummy")["joins"]["Summary_phenotype_length_fragmentation"]["tier1"]["steps"]
    assert [s["action"] for s in steps[:3]] == ["modif_filter", "polars_with_columns", "polars_group_by"], "the score is made by the first three steps"
    rows = pl.DataFrame([("two", "phenotype", "Ampicillin"), ("two", "phenotype", "Tetracycline"), ("two", "phenotype", "Susceptible"),
                         ("two", "phenotype", "unknown[aac]"), ("two", "gene", "blaTEM"), ("none", "phenotype", "Susceptible"),
                         ("none", "phenotype", "unknown[x]"), ("not_known", "phenotype", None), ("not_known", "phenotype", ""),
                         ("other_lines_only", "gene", "tetA")],
                        schema={"sample_id": pl.String, "category": pl.String, "value": pl.String}, orient="row").with_columns(ST=pl.lit("ST22"))
    scores = dict(_run(rows, steps[:3]).select("sample_id", "phenotype_count").iter_rows())
    # 'Susceptible' and 'unknown...' add nothing; a line that is not a phenotype is not counted; a sample with nothing written has NO score (not 0)
    assert scores == {"two": 2, "none": 0, "not_known": None}


def test_the_year_filter_keeps_2023_to_2025_and_names_the_era():
    steps = _recipe("1_test_data_ST22_dummy")["joins"]["MLST_with_metadata"]["tier2"]["samples_with_era"]["steps"]
    rows = pl.DataFrame({"year": [2021, 2022, 2023, 2024, 2025, 2026, None]}, schema={"year": pl.Int64})
    assert _run(rows, steps).select("year", "era").rows() == [(2023, "Early"), (2024, "Recent"), (2025, "Recent")]


def test_the_n50_z_score_uses_the_mean_and_the_sample_standard_deviation_of_all_samples():
    steps = _recipe("1_test_data_ST22_dummy")["joins"]["QA_population_zscore"]["tier2"]["n50_with_zscore"]["steps"]
    values = [10, 20, 30, 60]
    scores = _run(pl.DataFrame({"n50": values}), steps)["n50_zscore"].to_list()
    # statistics.stdev divides by n - 1; dividing by n (the population figure) would give other numbers
    expected = [(v - statistics.mean(values)) / statistics.stdev(values) for v in values]
    assert scores == pytest.approx(expected)


def test_the_pair_id_is_the_two_isolates_sorted_and_a_pair_written_twice_is_kept_once():
    steps = _recipe("cgmlst_hamming")["joins"]["pairs_with_information"]["tier2"]["pairs"]["steps"]
    rows = pl.DataFrame([("iso_b", "iso_a", 5), ("iso_a", "iso_b", 9), ("iso_a", "iso_c", 1)],
                        schema={"isolate1": pl.String, "isolate2": pl.String, "hamming": pl.Int64}, orient="row"
                        ).with_columns(missing_alleles_pair=pl.lit(0), species=pl.lit("s"), schema=pl.lit("x"), schema_origin=pl.lit("o"))
    assert _run(rows, steps).select("pair_id", "hamming").rows() == [("iso_a|iso_b", 5), ("iso_a|iso_c", 1)]
