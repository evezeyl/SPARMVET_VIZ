"""The data sets the equality check runs on, and the engine result of each (EQUALITY-CHECK-1, PROVISIONAL; re-pointed to the demo recipe on 2026-11-29)."""
from functools import lru_cache
from pathlib import Path

from app.tests.equality import reference_1_test_data_ST22_dummy as reference
from app.tests.equality.engine_black_box import EngineResult, run_engine

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SHIPPED_DATA = ROOT / "testing/data/1_test_data_ST22_dummy"
FILE_NAMES = {
    "metadata": "test_metadata_20260307_105756.tsv",
    "amr": "test_data_ResFinder_20260307_105756.tsv",
    "plasmid": "test_data_PlasmidFinder_20260307_105756.tsv",
    "mlst": "test_data_MLST_results_20260307_105756.tsv",
}
RECIPE = "1_test_data_ST22_dummy"

# name -> (recipes folder, recipe id, data folder, the recipe's `null_values`)
SCENARIOS = {
    "clean": (ROOT / "testing/recipes", RECIPE, SHIPPED_DATA, []),
    "dirty": (HERE / "recipes", f"{RECIPE}_dirty", HERE / "data/dirty", [""]),
    "emptied": (HERE / "recipes", f"{RECIPE}_emptied", HERE / "data/emptied", [""]),
    "dirty_no_null_text": (HERE / "recipes", f"{RECIPE}_dirty_no_null_text", HERE / "data/dirty", []),
}
# Every scenario has the `completion` blocks of the shipped recipe (the staged recipes are a part of it, written by make_dirty_data.py).
COMPLETED = {"clean", "dirty", "emptied", "dirty_no_null_text"}
SCHEMA_TABLES = ["metadata_schema", "ResFinder", "PlasmidFinder", "AMR_phenotype_reference"]
JOIN_TABLES = ["ResFinder_genes", "ResFinder_with_metadata", "PlasmidFinder_with_metadata"]
ALL_TABLES = SCHEMA_TABLES + JOIN_TABLES
PLOTS = reference.PLOT_TARGETS
# table -> the id of its named T2 that the hand-written side has a counterpart for. A table with no named T2 has no T2 (D-1424): its old "T2" was its T1.
NAMED_T2 = reference.NAMED_T2
# every named place of the covered tables with the table and the tier it is written in: each has its own comparison (and a test says so)
PLACES = reference.PLACES
SCENARIOS_WITH_PLACES = ("clean", "dirty", "emptied")


def files_of(scenario: str) -> dict[str, Path]:
    return {key: SCENARIOS[scenario][2] / name for key, name in FILE_NAMES.items()}


def hand_table(scenario: str, name: str, tier: int = 1):
    """One hand-written table of a scenario; raises when the recipe's meaning cannot be applied to the data."""
    return _hand_table(scenario, name, tier)


@lru_cache(maxsize=None)
def _hand_table(scenario: str, name: str, tier: int):
    fn = reference.reference_table if tier == 1 else reference.reference_table_t2
    return fn(name, files_of(scenario), SCENARIOS[scenario][3], scenario in COMPLETED)


def hand_place(scenario: str, place: str):
    """One named place of the recipe, written by hand."""
    return _hand_place(scenario, place)


@lru_cache(maxsize=None)
def _hand_place(scenario: str, place: str):
    return reference.reference_place(place, files_of(scenario), SCENARIOS[scenario][3], scenario in COMPLETED)


def hand_plot_table(scenario: str, plot_id: str):
    """The table a plot draws from (its tier 3), written by hand from the join of its target."""
    return _hand_plot_table(scenario, plot_id)


@lru_cache(maxsize=None)
def _hand_plot_table(scenario: str, plot_id: str):
    return reference.sample_counts_table(plot_id, hand_table(scenario, reference.PLOT_TARGETS[plot_id]))


@lru_cache(maxsize=None)
def engine_result(scenario: str) -> EngineResult:
    recipes_dir, recipe_id, _, _ = SCENARIOS[scenario]
    return run_engine(recipes_dir, recipe_id, ALL_TABLES, PLOTS, NAMED_T2, PLACES)
