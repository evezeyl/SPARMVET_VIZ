"""The order of the levels of a plot and the place of the missing values (D-1299, refines D-0004 and D-1284).

The recipe decides first: it can declare the order of the levels (an `Enum` column) and name its missing values (a fill step), and the app
never overrides that. Only when the recipe says nothing, the real values are in code order and the missing values are last (the grey
`nan` at the end of the legend and at the bottom of a stack), and the picture is the same in every process (the hash seed of Python
used to change the place of the group of the missing values in about one process of six).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/viz_factory/tests/test_missing_values_order.py -q
"""
import hashlib
import inspect
import json
import os
import subprocess
import sys
from pathlib import Path

import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from viz_factory import group_order
from viz_factory.group_order import ordered_id_var, ordered_multitype_sort
from viz_factory.viz_factory import VizFactory

REPO = Path(__file__).resolve().parents[3]


def app_env() -> dict:
    """os.environ with PYTHONPATH set to the sources of THIS checkout (the repository root and every libs/*/src), so that a worktree does not run the main checkout."""
    inherited = os.environ.get("PYTHONPATH")
    path = os.pathsep.join([str(REPO), *(str(p) for p in sorted((REPO / "libs").glob("*/src")))])
    return {**os.environ, "PYTHONPATH": path + (os.pathsep + inherited if inherited else "")}


GREY = "#7F7F7F"

# 7 of these 13 seeds put the group of the missing values FIRST with plotnine's own fallback (found 2026-12-13 by running seeds 0 to 39 with
# this table; the hash of the NaN object also depends on its address, so a seed that flips here is not a promise for another table).
SEEDS = [0, 1, 2, 3, 4, 5, 18, 19, 21, 25, 27, 34, 38]

WORKER = r"""
import json, sys, warnings
warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg")
import polars as pl
from viz_factory.viz_factory import VizFactory
levels = ["alpha", "beta", "gamma", "delta", None]
rows = []
for level, count in zip(levels, [1, 2, 3, 4, 5]):
    rows += [("c0", level)] * count
df = pl.DataFrame(rows, schema=["country", "gene"], orient="row")
spec = {"mapping": {"x": "country", "fill": "gene"}, "layers": [{"name": "plotnine_geom_bar"}]}
plot = VizFactory().render(df, {"plots": {"p": spec}, "plot_defaults": {}}, "p")
plot.draw()
d = plot.layers[0].data.sort_values("ymin")
print("RESULT" + json.dumps([int(round(h)) for h in (d.ymax - d.ymin)]))
"""


def stack_bottom_to_top(df, *, layers=None, fill="gene"):
    """The heights of the segments of the first bar, bottom to top: the table gives each level a different count, so the height names the level."""
    spec = {"mapping": {"x": "country", "fill": fill}, "layers": layers or [{"name": "plotnine_geom_bar"}]}
    plot = VizFactory().render(df, {"plots": {"p": spec}, "plot_defaults": {}}, "p")
    plot.draw()
    data = plot.layers[0].data
    data = data[data.x == 1].sort_values("ymin")
    return [int(round(h)) for h in (data.ymax - data.ymin)], list(data.fill), plot


def counted(levels):
    """One bar (c0) with `count` rows for the k-th level (1, 2, 3, ...); a None level is the missing value."""
    rows = []
    for count, level in enumerate(levels, start=1):
        rows += [("c0", level)] * count
    return pl.DataFrame(rows, schema={"country": pl.String, "gene": pl.String}, orient="row")


def test_same_picture_in_every_process():
    """Fallback: the stack is the same in 13 processes (7 of them flip with plotnine's own fallback) with different hash seeds, the missing values at the bottom, the real values in code order."""
    answers = {}
    env_base = app_env()      # the sources of this checkout, not of the main one
    for seed in SEEDS:  # one process at a time: the machine may be busy
        env = {**env_base, "PYTHONHASHSEED": str(seed)}
        done = subprocess.run([sys.executable, "-c", WORKER], env=env, capture_output=True, text=True, timeout=300)
        assert done.returncode == 0, done.stderr[-2000:]
        line = [ln for ln in done.stdout.splitlines() if ln.startswith("RESULT")][0]
        answers[seed] = json.loads(line[len("RESULT"):])
    # levels alpha=1, beta=2, gamma=3, delta=4, missing=5; the first level in code order is at the top, the missing values at the bottom
    assert set(map(tuple, answers.values())) == {(5, 3, 4, 2, 1)}, answers


def test_fallback_real_values_in_code_order_missing_last():
    heights, colours, _ = stack_bottom_to_top(counted(["alpha", "beta", "gamma", None]))
    assert heights == [4, 3, 2, 1]
    assert colours[0] == GREY and GREY not in colours[1:]


def test_levels_of_mixed_case_and_accents_are_in_code_order():
    # code order (D-1284): capitals before small letters, "Z" < "a" < "Å" < "Æ" < "Ø" < "å"
    names = ["a", "Z", "Ø", "Å", "å", "Æ"]
    heights, _, plot = stack_bottom_to_top(counted(names + [None]))
    expected_code_order = sorted(names)
    # bottom to top = missing, then the last level in code order ... the first level in code order at the top
    by_count = {name: count for count, name in enumerate(names, start=1)}
    assert heights == [7] + [by_count[n] for n in reversed(expected_code_order)]


def test_no_missing_value_no_grey_entry():
    heights, colours, plot = stack_bottom_to_top(counted(["alpha", "beta", "gamma"]))
    assert heights == [3, 2, 1]
    assert GREY not in colours
    assert list(plot.scales.get_scales("fill").final_limits) == ["alpha", "beta", "gamma"]


def test_all_values_missing_one_segment_and_no_crash():
    """Every value missing: one segment of the whole height. plotnine trains no scale on a column with nothing in it, so there is no legend
    entry and the segment has plotnine's default bar colour (#595959), not the grey of `nan` (a limit, `.claude/design/current_limits.md`)."""
    df = pl.DataFrame({"country": ["c0"] * 3, "gene": pl.Series([None, None, None], dtype=pl.String)})
    heights, colours, _ = stack_bottom_to_top(df)
    assert heights == [3] and len(colours) == 1


def test_missing_values_are_labelled_nan_in_the_legend():
    _, _, plot = stack_bottom_to_top(counted(["alpha", "beta", None]))
    limits = list(plot.scales.get_scales("fill").final_limits)
    assert limits[:2] == ["alpha", "beta"] and str(limits[2]) == "nan" and len(limits) == 3


def test_recipe_that_names_its_missing_values_shows_them_so_and_no_nan_is_added():
    """The recipe names the missing values (here a text "unknown", as a fill step would write it): a real level, in its place in code order."""
    named = counted(["alpha", "beta", None]).with_columns(pl.col("gene").fill_null("unknown"))
    heights, colours, plot = stack_bottom_to_top(named)
    limits = list(plot.scales.get_scales("fill").final_limits)
    assert limits == ["alpha", "beta", "unknown"]
    assert GREY not in colours and "nan" not in [str(x) for x in limits]
    assert heights == [3, 2, 1]  # "unknown" is the last level in code order, so at the bottom: the recipe's own text, not a fallback


def test_recipe_that_declares_the_order_keeps_it():
    """An Enum column: the order of its categories is the recipe's; the app does not sort it again."""
    df = counted(["alpha", "beta", "gamma"]).with_columns(pl.col("gene").cast(pl.Enum(["gamma", "alpha", "beta"])))
    heights, _, plot = stack_bottom_to_top(df)
    assert list(plot.scales.get_scales("fill").final_limits) == ["gamma", "alpha", "beta"]
    assert heights == [2, 1, 3]  # bottom to top: beta (2), alpha (1), gamma (3): the first category of the recipe is at the top


def test_scale_limits_written_in_the_recipe_are_kept():
    layers = [{"name": "plotnine_geom_bar"}, {"name": "plotnine_scale_fill_discrete", "params": {"limits": ["gamma", "beta", "alpha"]}}]
    _, _, plot = stack_bottom_to_top(counted(["alpha", "beta", "gamma", None]), layers=layers)
    assert list(plot.scales.get_scales("fill").final_limits) == ["gamma", "beta", "alpha"]


@pytest.mark.parametrize("arr, expected", [
    (["b", float("nan"), "a"], ["a", "b", float("nan")]),
    ([None, "b", "a"], ["a", "b", None]),
    ([3, "a", 1, float("nan"), None], [1, 3, "a", float("nan"), None]),
    (["Æ", "Å", "Z"], ["Z", "Å", "Æ"]),
    ([], []),
])
def test_ordered_multitype_sort(arr, expected):
    got = ordered_multitype_sort(arr)
    assert [repr(x) for x in got] == [repr(x) for x in expected]


def test_ordered_multitype_sort_ignores_the_order_of_its_input():
    values = ["x", "m", "a", None, float("nan"), "Z"]
    assert [repr(v) for v in ordered_multitype_sort(values)] == [repr(v) for v in ordered_multitype_sort(list(reversed(values)))]


def test_recipe_order_with_missing_values_puts_missing_last_not_on_top():
    """D-1326, second fix: an Enum column (the recipe's own order) that also holds missing values: the categories keep the recipe's order, the missing values are last
    (bottom of the stack, end of the legend), not on top as plotnine's own rule for a categorical would have it."""
    df = counted(["alpha", "beta", "gamma", None]).with_columns(pl.col("gene").cast(pl.Enum(["gamma", "alpha", "beta"])))
    heights, colours, plot = stack_bottom_to_top(df)
    assert [str(x) for x in plot.scales.get_scales("fill").final_limits] == ["gamma", "alpha", "beta", "nan"]
    assert heights == [4, 2, 1, 3]  # bottom to top: missing (4), beta (2), alpha (1), gamma (3)
    assert colours[0] == GREY and GREY not in colours[1:]


def test_recipe_order_without_missing_values_is_not_changed():
    df = counted(["alpha", "beta", "gamma"]).with_columns(pl.col("gene").cast(pl.Enum(["gamma", "alpha", "beta"])))
    heights, colours, _ = stack_bottom_to_top(df)
    assert heights == [2, 1, 3] and GREY not in colours


def test_recipe_order_with_every_value_missing_does_not_fail():
    df = pl.DataFrame({"country": ["c0"] * 3, "gene": pl.Series([None, None, None], dtype=pl.String)}).with_columns(pl.col("gene").cast(pl.Enum(["a", "b"])))
    heights, _, _ = stack_bottom_to_top(df)
    assert heights == [3]


def test_ordered_id_var_missing_get_the_last_group_and_other_cases_are_plotnines():
    import pandas as pd
    cat = pd.Series(pd.Categorical(["b", None, "a", "b"], categories=["b", "a", "unused"]))
    assert ordered_id_var(cat, drop=True) == [1, 3, 2, 1]
    assert ordered_id_var(pd.Series(["b", "a", "b"]), drop=True) == group_order.ORIGINAL_ID_VAR(pd.Series(["b", "a", "b"]), True)
    assert ordered_id_var(cat.dropna(), drop=True) == group_order.ORIGINAL_ID_VAR(cat.dropna(), True)


# Guard: the two plotnine functions that group_order.py replaces. The replacements copy their behaviour, so when plotnine changes the source of either,
# this test fails and a person reads the new code, decides whether the replacement is still right (or can go), and updates the hash.
PLOTNINE_SOURCE_HASHES = {
    "multitype_sort": "e8ffec652e6f20344e1df6c82e53a36795a67d3212642eab7de712df0046c30b",
    "_id_var": "af5ca35573ff57c660064c5aa1dbd1a8a3fc3907d74c8781713909393c737624",
}


@pytest.mark.parametrize("name, function", [("multitype_sort", group_order.ORIGINAL_MULTITYPE_SORT), ("_id_var", group_order.ORIGINAL_ID_VAR)])
def test_guard_plotnine_source_of_the_replaced_functions_is_unchanged(name, function):
    import plotnine
    found = hashlib.sha256(inspect.getsource(function).encode()).hexdigest()
    assert found == PLOTNINE_SOURCE_HASHES[name], (
        f"plotnine {plotnine.__version__} changed plotnine._utils.{name}: read it, check libs/viz_factory/src/viz_factory/group_order.py still gives the "
        f"same order in every process (or remove the replacement), then update PLOTNINE_SOURCE_HASHES")
