"""The shipped recipes whose counted things are samples say so (item 643): the section `entity`, with the table that lists every sample once.

The app reads the words from this section where it speaks of what is counted; a recipe without it is spoken of as "entities".

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_entity_word_shipped.py -q
"""
import contextlib
import csv
import io
from pathlib import Path

import pytest

from utils.config_loader import ConfigManager
from utils.example_data import read_example_data

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
# recipe -> the table that lists every sample once
ABOUT_SAMPLES = {"1_test_data_ST22_dummy": "metadata_schema", "figshare_integration": "metadata_schema", "3_test_no_joins": "MLST", "retest/retest_tier2": "Samples"}
# why the others of these folders have none: cgmlst_hamming counts pairs of isolates and has no table of isolates; stress_test_master counts synthetic records; the three
# other retest recipes have no table that is a list of samples (their tables hold genes or variants)
WITHOUT = {"cgmlst_hamming", "stress_test_master", "retest/retest_bad_select_column", "retest/retest_broken_header", "retest/retest_top_n_other"}


def raw_of(name: str) -> dict:
    with contextlib.redirect_stdout(io.StringIO()):
        return ConfigManager(str(RECIPES / f"{name}.yaml")).raw_config


def test_every_recipe_of_the_folder_is_listed_here():
    found = {p.relative_to(RECIPES).with_suffix("").as_posix() for folder in (RECIPES, RECIPES / "retest") for p in folder.glob("*.yaml") if not p.name.endswith(".data.yaml")}
    assert found == set(ABOUT_SAMPLES) | WITHOUT


@pytest.mark.parametrize("name", sorted(ABOUT_SAMPLES))
def test_the_recipe_says_that_it_counts_samples(name):
    assert raw_of(name).get("entity") == {"noun": "sample", "plural": "samples", "population": ABOUT_SAMPLES[name]}


@pytest.mark.parametrize("name", sorted(ABOUT_SAMPLES))
def test_the_population_lists_every_sample_of_its_example_data_once(name):
    raw, table = raw_of(name), ABOUT_SAMPLES[name]
    schema = raw[table] if table == "metadata_schema" else raw["data_schemas"][table]
    [column] = [spec.get("original_name", key) for key, spec in schema["input_fields"].items() if spec.get("is_entity_id")]
    listed = read_example_data(RECIPES / f"{name}.data.yaml", raw["id"]).usable_entries[table].path
    with open(listed, newline="", encoding="utf-8") as handle:
        ids = [row[column] for row in csv.DictReader(handle, delimiter="\t") if row[column]]
    assert ids and len(ids) == len(set(ids))


@pytest.mark.parametrize("name", sorted(WITHOUT))
def test_a_recipe_that_counts_other_things_has_no_section(name):
    assert "entity" not in raw_of(name)
