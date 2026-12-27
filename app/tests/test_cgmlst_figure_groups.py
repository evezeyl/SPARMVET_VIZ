"""The colour groups of the cgMLST figures: their borders (7, 90, 95), which group is drawn on top, and that a bar of the percent typed holds
its lower border (item 544). The recipe's own steps and figures on small invented tables.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_cgmlst_figure_groups.py -q
"""
import contextlib
import io
from pathlib import Path

import matplotlib
import polars as pl
import pytest

import transformer.actions  # noqa: F401
from transformer.data_wrangler import DataWrangler
from utils.table_keys import load_data_analysis_recipe
from viz_factory.viz_factory import VizFactory

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[2]
with contextlib.redirect_stdout(io.StringIO()):
    RAW = load_data_analysis_recipe(ROOT / "testing" / "recipes" / "cgmlst_hamming.yaml").raw
BLUE, RED, GREEN, ORANGE = "#345beb", "#d62828", "#2e9e5b", "#f28e2b"


def table_of(place, data) -> pl.DataFrame:
    """The table of a tier 3 place of the recipe, made from `data` by the recipe's own steps."""
    steps = RAW["joins"]["pairs_with_information"]["tier3"][place]["steps"]
    with contextlib.redirect_stdout(io.StringIO()):
        return DataWrangler().run(pl.LazyFrame(data), steps).collect()


def drawn(table, group, plot_id) -> pl.DataFrame:
    """The rows of the figure's first layer as plotnine draws them, in the order of drawing."""
    plot = RAW["analysis_groups"][group]["plots"][plot_id]
    with contextlib.redirect_stdout(io.StringIO()):
        built = VizFactory().render(table.lazy(), {"plots": {"p": plot}}, "p")
        built._build()
    return built.layers[0].data


def typed_table(shares) -> pl.DataFrame:
    """One isolate for each share, in percent with two decimals, of a scheme of 10000."""
    typed = [round(share * 100) for share in shares]
    return table_of("percent_typed", {"isolate": [f"i{n}" for n in range(len(typed))], "typed_alleles_isolate": typed, "scheme_size": [10000] * len(typed)})


def test_the_distance_groups_border_at_7():
    shown = table_of("pairs_per_hamming_missing", {"missing_alleles_pair": [1, 2, 3], "hamming": [6, 7, 8]})
    assert dict(zip(shown["hamming"], shown["distance_group"])) == {6: "7 or less", 7: "7 or less", 8: "more than 7"}


def test_the_typed_groups_border_at_90_and_95():
    shares = [89.99, 90.0, 90.01, 94.99, 95.0, 95.01]
    assert typed_table(shares)["typed_group"].to_list() == [
        "under 90 %", "90 to under 95 %", "90 to under 95 %", "90 to under 95 %", "95 % or more", "95 % or more"]


def test_the_close_pairs_are_drawn_on_top():
    """The rows come in mixed; every red point is drawn after every blue point."""
    table = table_of("pairs_per_hamming_missing", {"missing_alleles_pair": [1, 2, 3, 4], "hamming": [3, 8, 5, 100]})
    assert list(drawn(table, "pair_distances", "hamming_scatter")["color"]) == [BLUE, BLUE, RED, RED]


@pytest.mark.parametrize("shares,bars", [
    # one value on each border, its neighbour just below, and the highest value
    ([89.99, 90.0, 94.99, 95.0, 100.0], [(89, RED), (90, ORANGE), (94, ORANGE), (95, GREEN), (100, GREEN)]),
    ([100.0, 100.0], [(100, GREEN)]),
], ids=["borders", "all at 100"])
def test_a_bar_of_the_percent_typed_holds_its_lower_border(shares, bars):
    data = drawn(typed_table(shares), "typing_qc", "pct_typed")
    held = data[data["count"] > 0]
    assert sorted((round(x), fill) for x, fill in zip(held["xmin"], held["fill"])) == bars
    assert held["count"].sum() == len(shares)      # no value is lost
