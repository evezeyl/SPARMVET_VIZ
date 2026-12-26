"""Item 628, cgMLST (invented test data: 50 isolates, 1 225 pairs): what the figures say after each use the guide of the recipe names under "Do not do", and after
what it says to do in its place. The numbers of the guide are checked here, against the app's own audit path.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_cgmlst_removal_cases.py -q
"""
import contextlib
import io
from pathlib import Path

import polars as pl
import pytest

import transformer.actions  # noqa: F401
from app.modules.audit_view import PlaceAudit
from app.modules.orchestrator import DataOrchestrator
from app.modules.plan_composer import compose_plan_book
from app.modules.session_manager import make_audit_step
from utils.recipe_graph import build_graph
from utils.table_keys import load_data_analysis_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
RECIPE = "cgmlst_hamming"
GUIDE = RECIPES / f"{RECIPE}_readme.md"
RAW = pl.read_csv(ROOT / "testing/data/cgmlst_hamming/invented_cgmlst_hamming_distance.tsv", separator="\t")
FIGURES = ["missing_alleles_categories", "pct_typed", "hamming_scatter"]
ISOLATES = sorted(set(RAW["isolate1"]) | set(RAW["isolate2"]))
ISOLATE = ISOLATES[len(ISOLATES) // 2]


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    """(steps, each (place, column, operator, value)) -> what the three figures count: isolates in the bars, isolates in the histogram, pairs."""
    work = tmp_path_factory.mktemp("cgmlst")
    with contextlib.redirect_stdout(io.StringIO()):
        orchestrator = DataOrchestrator(RECIPES)
        loaded = load_data_analysis_recipe(RECIPES / f"{RECIPE}.yaml")
        plans = compose_plan_book(orchestrator, RECIPE, loaded, build_graph(loaded.raw))
    number = [0]

    def figures(*steps) -> dict:
        number[0] += 1
        nodes = [make_audit_step("filter_row", {"column": c, "op": o, "value": v, "na": "keep"}, reason="test", place=p, started_from="subtab_hamming_scatter")
                 for p, c, o, v in steps]
        with contextlib.redirect_stdout(io.StringIO()):
            audit = PlaceAudit(orchestrator, work / "original", work / f"audit_{number[0]}").run_of(RECIPE, nodes, plans)
            tables = {}
            for figure in FIGURES:
                table = audit.plot_table(figure)
                tables[figure] = (audit.original_plot_lazy(figure) if table is None else table).collect()
        return {"bars": tables["missing_alleles_categories"]["n_isolates"].sum(), "histogram": tables["pct_typed"].height,
                "pairs": tables["hamming_scatter"]["n_pairs"].sum(), "categories": tables["missing_alleles_categories"].height}
    return figures


ALWAYS = ("T1:hamming", "hamming", "ge", 0)      # removes nothing: the figures through the same path


def test_without_a_removal(run):
    assert (len(ISOLATES), RAW.height) == (50, 1225)
    got = run(ALWAYS)
    assert (got["bars"], got["histogram"], got["pairs"]) == (50, 50, 1225)


def test_an_isolate_removed_in_one_column_stays_and_in_both_columns_leaves(run):
    one = run(("T1:hamming", "isolate1", "ne", ISOLATE))
    assert (one["bars"], one["histogram"]) == (50, 50) and one["pairs"] == 1225 - RAW.filter(pl.col("isolate1") == ISOLATE).height
    assert RAW.filter(pl.col("isolate2") == ISOLATE).height == 25, "the pairs it stays in, as the guide says"
    both = run(("T1:hamming", "isolate1", "ne", ISOLATE), ("T1:hamming", "isolate2", "ne", ISOLATE))
    assert (both["bars"], both["histogram"], both["pairs"]) == (49, 49, 1176)


def test_pairs_chosen_by_distance_at_t1_lose_isolates_and_at_isolate_pairs_do_not(run):
    near = RAW.filter(pl.col("hamming") <= 7)
    left = len(set(near["isolate1"]) | set(near["isolate2"]))
    at_t1 = run(("T1:hamming", "hamming", "le", 7))
    assert (at_t1["bars"], at_t1["histogram"], at_t1["pairs"]) == (left, left, near.height) and (left, near.height) == (33, 28)
    at_pairs = run(("T2:pairs", "hamming", "le", 7))
    assert (at_pairs["bars"], at_pairs["histogram"], at_pairs["pairs"]) == (50, 50, 28)


def test_an_isolate_removed_from_the_isolate_table_is_still_in_the_distances(run):
    got = run(("T2:isolates", "isolate", "ne", ISOLATE))
    assert (got["bars"], got["histogram"], got["pairs"]) == (49, 49, 1225)


def test_missing_alleles_of_one_column_keep_every_isolate_in_the_typing_figures(run):
    got = run(("T1:hamming", "missing_alleles_isolate1", "le", 20))
    assert (got["bars"], got["histogram"], got["pairs"]) == (50, 50, 540)


def test_missing_alleles_of_both_columns_at_the_pairs_file_table_choose_the_isolates(run):
    got = run(("T1:hamming", "missing_alleles_isolate1", "le", 20), ("T1:hamming", "missing_alleles_isolate2", "le", 20))
    assert (got["bars"], got["histogram"], got["pairs"]) == (21, 21, 210)


def test_a_category_with_few_isolates_removed_has_no_bar_while_its_isolates_are_there(run):
    before, after = run(ALWAYS), run(("T3:isolates_per_missing_category", "n_isolates", "ge", 10))
    assert after["categories"] < before["categories"] and after["bars"] < 50 and after["histogram"] == 50


def test_the_numbers_of_the_guide_are_the_numbers_checked_here():
    table = GUIDE.read_text(encoding="utf-8").split("## Do not do\n")[1].split("**Warning.**")[0]
    for number in ("50 isolates", "1 225 pairs", "25 pairs", "49 isolates, 1 176 pairs", "33 of 50", "28 pairs", "540 of 1 225 pairs", "21 isolates, 210 pairs"):
        assert number in table, number
