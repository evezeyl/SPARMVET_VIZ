"""A raster whose grid would fill the memory is refused and named before the draw; the app never dies of it.

# @deps
# consumes: libs/viz_factory/src/viz_factory/plot_size.py, libs/viz_factory/src/viz_factory/checked_plot.py, libs/viz_factory/src/viz_factory/viz_factory.py
# doc: .claude/design/current_limits.md
# @end_deps

`geom_raster` makes one cell for every smallest step between two values, however few rows there are. Without the guard the
big cases ask for more memory than the machine has, so they are drawn in a process of their own whose memory is limited:
there numpy gets a refusal of the system, and never the machine a crash. The rules themselves are tested with a small limit.
"""
import copy
import subprocess
import sys
import textwrap

import numpy as np
import polars as pl
import pytest
from matplotlib import pyplot as plt
from utils.errors import VisualizationError
from viz_factory import plot_size
from viz_factory.viz_factory import VizFactory, draw_checked, show_draw_errors


def raster(**params):
    return {"name": "plotnine_geom_raster", "params": params}


def make(table, *layers, x="lon", y="lat"):
    spec = {"mapping": {"x": x, "y": y, "fill": "z"}, "layers": list(layers)}
    return VizFactory().render(table.lazy(), {"plots": {"rain": spec}}, "rain")


def grid(lon, lat, **more):
    return pl.DataFrame({"lon": lon, "lat": lat, "z": np.arange(float(len(lon))), **more})


def drawn(plot):
    figure = draw_checked(plot)
    images = [image.get_array().shape[:2] for ax in figure.axes for image in ax.images]
    plt.close(figure)
    return images


def refusal(plot) -> str:
    with pytest.raises(VisualizationError) as caught:
        draw_checked(plot)
    assert plt.get_fignums() == [], "nothing was drawn"
    return str(caught.value)


# --- the real sizes, under a memory limit ------------------------------------------------------------------------------
BIG = """
    import resource
    import numpy as np, polars as pl
    from utils.errors import VisualizationError
    from viz_factory.viz_factory import VizFactory, draw_checked
    rng = np.random.default_rng(3)
    lon, lat = rng.uniform(0, 100, (2, {rows})).round({decimals})
    table = pl.DataFrame({{"lon": lon, "lat": lat, "z": lon}})
    recipe = {{"plots": {{"rain": {{"mapping": {{"x": "lon", "y": "lat", "fill": "z"}}, "layers": {layers}}}}}}}
    plot = VizFactory().render(table.lazy(), recipe, "rain")
    now = int(open("/proc/self/statm").read().split()[0]) * resource.getpagesize()
    resource.setrlimit(resource.RLIMIT_AS, (now + 1024 ** 3, now + 1024 ** 3))   # one gigabyte more than it holds now
    try:
        draw_checked(plot)
        print("RESULT drawn")
    except VisualizationError as refused:
        print("RESULT", refused)
"""


def in_a_small_process(rows, decimals, layers) -> str:
    """What came of the draw in a process that can ask for one gigabyte more and not for the grid."""
    code = textwrap.dedent(BIG).format(rows=rows, decimals=decimals, layers=layers)
    done = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, timeout=300)
    results = [line for line in done.stdout.splitlines() if line.startswith("RESULT")]
    assert results, done.stderr[-600:]
    return results[0].removeprefix("RESULT ")


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="the memory limit of a process is set the Linux way; without it the test must not run")
@pytest.mark.parametrize("rows, decimals", [(150, 2), (100, 4), (300, 12)])
def test_a_grid_that_would_fill_the_memory_is_refused_by_name(rows, decimals):
    said = in_a_small_process(rows, decimals, [raster()])
    assert said.startswith("Plot 'rain', layer 1 (plotnine_geom_raster): the raster needs ")
    assert "at most 10,000,000" in said and "along x ('lon')" in said and "along y ('lat')" in said and "plotnine_geom_tile" in said


@pytest.mark.skipif(not sys.platform.startswith("linux"), reason="as above")
def test_the_raster_is_not_drawn_either_to_find_what_another_layer_did_wrong():
    """The smoother stops the build before the guard is asked; then the plot is drawn again layer by layer, the raster first."""
    said = in_a_small_process(150, 2, [raster(), {"name": "plotnine_geom_smooth", "params": {"method": "no such method"}}])
    assert said.startswith("Plot 'rain', layer 1 (plotnine_geom_raster): the raster needs ")


# --- the rules, with a small limit -------------------------------------------------------------------------------------
@pytest.fixture
def at_most_100(monkeypatch):
    monkeypatch.setitem(plot_size.KINDS, "raster cells", plot_size.Kind(100, added_up=True))


TEN_BY_TEN = grid([0.0, 1, 9], [0.0, 1, 9])
ELEVEN_BY_TEN = grid([0.0, 1, 10], [0.0, 1, 9])


def test_the_limit_itself_is_drawn_and_one_column_more_is_refused(at_most_100):
    assert drawn(make(TEN_BY_TEN, raster())) == [(10, 10)]
    said = refusal(make(ELEVEN_BY_TEN, raster()))
    assert "needs 110 cells, and the app draws at most 100" in said and "11 along x ('lon') and 10 along y ('lat')" in said


@pytest.mark.parametrize("lon, lat", [
    ([0.0, 0.25, 7.5], [0.0, 3, 6]), ([5.0, 5, 5], [0.0, 1, 40]), ([0.0, 10, 20], [0.1, 0.2, 0.3]), ([-3.0, -2.5, 4], [1e6, 1e6 + 1, 1e6 + 9]),
    ([0.0, 1, None], [0.0, 1, 50]), ([0.0, 1, float("nan")], [0.0, 1, 50]), ([1, 2, 30], [1, 2, 3])])
def test_the_size_that_is_judged_is_the_size_that_is_drawn(lon, lat):
    plot = make(pl.DataFrame({"lon": lon, "lat": lat, "z": [1.0, 2, 3]}, strict=False), raster())
    built = copy.deepcopy(plot)
    built._build()
    judged = [(rows, columns) for columns, rows in plot_size.raster_grids(built.layers[0], built)]
    assert judged == drawn(plot)


def test_the_panels_are_added_up_because_their_pictures_are_held_together(at_most_100):
    table = grid([0.0, 1, 7] * 2, [0.0, 1, 7] * 2, place=["a"] * 3 + ["b"] * 3)   # 8 by 8 in each panel
    said = refusal(make(table, raster(), {"name": "plotnine_facet_wrap", "params": {"facets": "place"}}))
    assert "needs 64 cells in the largest of 2 grids, 128 in all" in said
    assert drawn(make(table, raster())) == [(8, 8)]


def test_the_layer_that_is_named_is_the_raster(at_most_100):
    point = {"name": "plotnine_geom_point", "params": {}}
    assert refusal(make(ELEVEN_BY_TEN, point, {"name": "plotnine_labs", "params": {"title": "t"}}, raster())).startswith(
        "Plot 'rain', layer 3 (plotnine_geom_raster): ")


def test_a_raster_on_names_is_judged_by_the_number_of_names(at_most_100):
    names = [f"n{number:02}" for number in range(11)]
    assert "121 cells" in refusal(make(grid(names, names), raster()))
    assert drawn(make(grid(names[:10], names[:10]), raster())) == [(10, 10)]


def test_a_statistic_that_draws_a_raster_is_judged_too(at_most_100):
    plot = make(ELEVEN_BY_TEN, {"name": "plotnine_stat_identity", "params": {"geom": "raster"}})
    assert "layer 1 (plotnine_stat_identity): the raster needs 110 cells" in refusal(plot)


def test_a_layer_without_a_raster_is_never_refused(at_most_100):
    figure = draw_checked(make(ELEVEN_BY_TEN, {"name": "plotnine_geom_tile", "params": {}}))
    plt.close(figure)


def test_a_screen_shows_the_line_in_the_place_of_the_plot_and_a_file_gets_the_error(at_most_100, tmp_path):
    plot, told = make(ELEVEN_BY_TEN, raster()), []
    figure = show_draw_errors(plot, on_error=told.append).draw()
    shown = " ".join(" ".join(text.get_text() for text in figure.texts).split())
    plt.close(figure)
    assert len(told) == 1 and "needs 110 cells" in str(told[0]) and "needs 110 cells" in shown
    with pytest.raises(VisualizationError, match="needs 110 cells"):
        plot.save(tmp_path / "never.png", verbose=False)
    assert not (tmp_path / "never.png").exists()


# --- the way out that the line gives -----------------------------------------------------------------------------------
def test_tiles_with_a_written_width_and_height_show_every_row_that_the_raster_could_not():
    """Without a written width a tile is as wide as the smallest step, thinner than a point of the picture: nothing is seen."""
    from matplotlib.collections import PolyCollection
    rng = np.random.default_rng(3)
    lon, lat = rng.uniform(0, 100, (2, 150)).round(2)
    figure = draw_checked(make(grid(lon, lat), {"name": "plotnine_geom_tile", "params": {"width": 2, "height": 2}}))
    figure.canvas.draw()
    ax = figure.axes[0]
    tiles = [ax.transData.transform(path.vertices) for one in ax.collections if isinstance(one, PolyCollection) for path in one.get_paths()]
    plt.close(figure)
    assert len(tiles) == 150 and min(np.ptp(tile, axis=0).min() for tile in tiles) > 2, "each row has a tile of more than two points"


def test_a_grid_that_is_even_and_full_draws_as_before():
    lon, lat = (values.ravel().astype(float) for values in np.meshgrid(np.arange(30), np.arange(20)))
    assert drawn(make(grid(lon, lat), raster())) == [(20, 30)]
