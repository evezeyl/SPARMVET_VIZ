"""An isolate with no count of missing alleles has its own place, "missing", last in the figure, with a neutral colour: with every
combination of empty classes it is never drawn at the place of a class (item 666, point 3; the invented test data has no such isolate).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_cgmlst_missing_category.py -q
"""
import contextlib
import io
import itertools
from pathlib import Path

import matplotlib
import polars as pl
import pytest

import transformer.actions  # noqa: F401
from transformer.data_wrangler import DataWrangler
from utils.table_keys import load_data_analysis_recipe
from viz_factory.viz_factory import VizFactory, draw_checked

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[2]
RECIPE = ROOT / "testing" / "recipes" / "cgmlst_hamming.yaml"
with contextlib.redirect_stdout(io.StringIO()):
    RAW = load_data_analysis_recipe(RECIPE).raw
PLOT = RAW["analysis_groups"]["typing_qc"]["plots"]["missing_alleles_categories"]
CLASSES = {"0-10": 3, "11-20": 15, "21-30": 25, "31+": 40}
HAVE = [list(have) for k in range(5) for have in itertools.combinations(CLASSES, k)]


def steps_of(name, node=RAW):
    """The steps of the named place, wherever the recipe writes it."""
    if isinstance(node, dict):
        if name in node and isinstance(node[name], dict) and "steps" in node[name]:
            return node[name]["steps"]
        for value in node.values():
            found = steps_of(name, value)
            if found is not None:
                return found
    return None


@pytest.mark.parametrize("have", HAVE, ids=["+".join(have) or "none" for have in HAVE])
def test_an_isolate_with_no_count_is_at_its_own_place(have):
    counts = [CLASSES[one] for one in have] + [None]
    table = pl.LazyFrame({"isolate": [f"i{n}" for n in range(len(counts))], "missing_alleles_isolate": pl.Series(counts, dtype=pl.Int64)})
    with contextlib.redirect_stdout(io.StringIO()):
        shown = DataWrangler().run(table, steps_of("isolates_per_missing_category")).collect()
        plot = VizFactory().render(shown, {"plots": {"p": PLOT}}, "p")
        draw_checked(plot).savefig(io.BytesIO(), format="png")
        built = plot
        built._build()
    bars = built.layers[0].data
    assert sorted(round(x) for x in bars["x"]) == [*[list(CLASSES).index(one) + 1 for one in have], 5]
    assert shown.filter(pl.col("category") == "missing")["bar_colour"].to_list() == ["#6c757d"]
