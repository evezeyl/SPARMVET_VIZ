"""A density of more rows in one group than the app holds is refused and named; the number is the deployment's to change (FOR_EVE item 429).

# @deps
# consumes: libs/viz_factory/src/viz_factory/plot_size.py (KINDS "density rows"), libs/viz_factory/src/viz_factory/viz_factory.py (plot_limits)
# doc: .claude/design/current_limits.md, docs/deployment/deployment_guide.qmd
# @end_deps

The rules are tested with a small limit. The real sizes run in one process of their own whose memory is limited: without the guard that process ends, and nothing else does.
"""
import json
import subprocess
import sys
import textwrap

import numpy as np
import polars as pl
import pytest
from matplotlib import pyplot as plt
from utils.errors import VisualizationError
from viz_factory.plot_size import KINDS
from viz_factory.viz_factory import VizFactory, draw_checked


def layer(name, **params):
    return {"name": f"plotnine_{name}", "params": params}


def make(table, mapping, *layers, most=20):
    recipe = {"plots": {"p": {"mapping": mapping, "layers": list(layers)}}}
    return VizFactory(plot_limits=None if most is None else {"density rows": most}).render(table.lazy(), recipe, "p")


def groups(**rows):
    """`a=20, b=5`: that many rows of each group, with a value, a second value and a panel."""
    names = [name for name, count in rows.items() for _ in range(count)]
    numbers = np.random.RandomState(1).rand(len(names), 2) * 10
    return pl.DataFrame({"g": names, "v": numbers[:, 0], "w": numbers[:, 1]})


def refusal(plot) -> str:
    with pytest.raises(VisualizationError) as caught:
        draw_checked(plot)
    assert plt.get_fignums() == [], "nothing was drawn"
    return str(caught.value)


def draw(plot):
    plt.close(draw_checked(plot))


ALONG_X, BY_X = {"x": "v", "color": "g"}, {"x": "g", "y": "v"}
DENSITIES = {
    "density": (ALONG_X, layer("geom_density")),
    "its statistic": (ALONG_X, layer("stat_density")),
    "a line of the statistic": (ALONG_X, layer("geom_line", stat="stat_density")),
    "violin": (BY_X, layer("geom_violin")),
    "the statistic of a violin": (BY_X, layer("stat_ydensity")),
    "sina": (BY_X, layer("geom_sina", random_state=1)),
}


@pytest.mark.parametrize("name", list(DENSITIES))
def test_a_group_at_the_limit_is_drawn_and_one_row_more_is_refused(name):
    mapping, density = DENSITIES[name]
    draw(make(groups(a=20, b=5), mapping, density))
    text = refusal(make(groups(a=21, b=5), mapping, density))
    assert f"layer 1 ({density['name']}): the largest group ('a') has 21 rows to calculate a density from, and the app draws at most 20" in text


def test_the_line_says_what_to_write_instead_and_who_can_change_the_limit():
    text = refusal(make(groups(a=21), ALONG_X, layer("geom_density")))
    for words in ("plotnine_geom_histogram", "plotnine_geom_freqpoly", "plotnine_geom_boxplot", "Whoever set up the app can change the limit: `plot_limits.density_rows` in the deployment file"):
        assert words in text
    for instead in ("geom_histogram", "geom_freqpoly"):
        draw(make(groups(a=21), {"x": "v"}, layer(instead, bins=5)))
    draw(make(groups(a=21), BY_X, layer("geom_boxplot")))


MISSING = pl.DataFrame({"g": [None] * 21 + ["b"] * 5, "v": [float(i % 7) for i in range(26)]})


@pytest.mark.parametrize("name", ["density", "violin", "sina"])
def test_a_group_without_a_category_is_named_as_no_value(name):
    mapping, density = DENSITIES[name]
    assert "the largest group (no value) has 21 rows" in refusal(make(MISSING, mapping, density))


@pytest.mark.parametrize("density", [layer("geom_violin"), layer("stat_ydensity"), layer("geom_sina", random_state=1, method="density")])
def test_a_largest_group_that_the_limits_leave_out_breaks_nothing(density):
    """Its place on the axis is empty then, and it is not calculated either: only what is calculated counts."""
    plot = make(groups(a=30, b=5), BY_X, density, layer("scale_x_discrete", limits=["b"]))
    try:
        draw(plot)
    except VisualizationError as error:
        assert "leave out 30 of 35 rows" in str(error)


def test_the_rows_of_a_group_count_and_not_the_sum():
    draw(make(groups(a=20, b=20, c=20), ALONG_X, layer("geom_density")))
    assert "has 60 rows" in refusal(make(groups(a=20, b=20, c=20), {"x": "v"}, layer("geom_density")))


def test_each_panel_has_its_own_groups_and_the_panel_is_named():
    panels = layer("facet_wrap", facets="g")
    draw(make(groups(a=20, b=20), {"x": "v"}, layer("geom_density"), panels))
    assert "the largest group ('b') has 21 rows" in refusal(make(groups(a=20, b=21), {"x": "v"}, layer("geom_density"), panels))


def test_missing_values_are_not_counted():
    table = pl.concat([groups(a=20), pl.DataFrame({"g": ["a"] * 9, "v": [None] * 5 + [float("nan")] * 4, "w": [1.0] * 9})])
    draw(make(table, ALONG_X, layer("geom_density")))
    draw(make(table, BY_X, layer("geom_violin")))


def test_a_sina_that_counts_and_a_density_in_two_directions_hold_no_rows_times_points():
    draw(make(groups(a=30), BY_X, layer("geom_sina", method="counts", random_state=1)))
    draw(make(groups(a=30), {"x": "v", "y": "w"}, layer("geom_density_2d")))


def test_the_other_limits_are_no_settings_and_are_not_changed():
    assert {name for name, kind in KINDS.items() if kind.setting} == {"density rows"}
    assert KINDS["density rows"].most == 50_000
    draw(make(groups(a=30), {"x": "v"}, layer("geom_histogram", bins=25), most=1))


REAL = textwrap.dedent("""
    import json, resource
    import numpy as np, polars as pl
    from viz_factory.viz_factory import VizFactory, draw_checked
    pl.DataFrame({"a": [1.0]}).lazy().collect()       # Polars makes its threads before the limit
    GB = 1024 ** 3
    recipe = lambda name, mapping: {"plots": {"p": {"mapping": mapping, "layers": [{"name": name}]}}}
    draw_checked(VizFactory().render(pl.DataFrame({"v": [1.0, 2.0, 4.0]}).lazy(), recipe("plotnine_geom_density", {"x": "v"}), "p"))
    held = int(open("/proc/self/statm").read().split()[0]) * resource.getpagesize()
    resource.setrlimit(resource.RLIMIT_AS, (held + GB // 2, held + GB // 2))
    table = pl.DataFrame({"v": np.random.RandomState(1).rand(100_000)}).with_columns(g=pl.lit("a")).lazy()
    said = []
    for name, mapping in (("plotnine_geom_density", {"x": "v"}), ("plotnine_geom_violin", {"x": "g", "y": "v"})):
        try:
            draw_checked(VizFactory().render(table, recipe(name, mapping), "p"))
            said.append("drawn")
        except BaseException as error:
            said.append(f"{type(error).__name__}: {error}")
    print(json.dumps(said))
""")


def test_the_real_size_is_refused_before_the_memory_is_asked_for():
    done = subprocess.run([sys.executable, "-c", REAL], capture_output=True, text=True, timeout=300)
    assert done.returncode == 0, done.stderr[-2000:]
    for said in json.loads(done.stdout.splitlines()[-1]):
        assert "has 100,000 rows to calculate a density from, and the app draws at most 50,000" in said
