"""A figure is refused for a value its axis has no place for exactly when the line with the rows is there (D-1859).

Two modules judge "no place": `false_plot.py` refuses the figure, `rows_not_drawn.py` names the rows. This walk over every registered geom ties them: an
infinite value and a 0 on a logarithm, in each column of a place. The clean table of each case must be drawn, so that a refusal is about the value alone.

# @deps
# consumes: app/shared/plot_rows_line.py, libs/viz_factory/src/viz_factory/false_plot.py, libs/viz_factory/src/viz_factory/rows_not_drawn.py, libs/viz_factory/src/viz_factory/registry.py
# doc: .claude/design/current_limits.md, .claude/design/spaces/HOME.md section 12
# @end_deps

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_refused_rows_every_geom.py -q
"""
import warnings

import matplotlib
import matplotlib.pyplot as plt
import polars as pl
import pytest

from app.shared.plot_rows_line import plot_lines
from utils.errors import VisualizationError
from viz_factory.checked_plot import draw_checked
from viz_factory.registry import COMPONENT_SCHEMAS
from viz_factory.viz_factory import VizFactory

matplotlib.use("Agg")

N = 12
TABLE = {
    "x": [float(i % 4 + 1) for i in range(N)], "y": [float(i // 4 + 1) for i in range(N)],
    "v": [float((i * 7) % N + 1) for i in range(N)],
    "lo": [0.5 + 0.1 * i for i in range(N)], "hi": [20.0 + i for i in range(N)],
    "s": [1.0] * N, "lab": ["l"] * N, "g": ["a", "b", "c"] * 4,
}
XY = {"x": "x", "y": "y"}
RANGE = {"x": "x", "ymin": "lo", "ymax": "hi"}
MAPPINGS = {      # geom: what it maps, where it is not x and y
    **dict.fromkeys(("bar", "histogram", "freqpoly", "density", "dotplot"), {"x": "v"}),
    **dict.fromkeys(("qq", "qq_line"), {"sample": "v"}),
    **dict.fromkeys(("errorbar", "linerange", "ribbon"), RANGE),
    **dict.fromkeys(("crossbar", "pointrange"), {**RANGE, "y": "v"}),
    **dict.fromkeys(("boxplot", "violin", "sina", "col"), {"x": "g", "y": "v"}),
    "jitter": {"x": "x", "y": "v"},
    **dict.fromkeys(("line", "point", "path", "step", "area", "smooth", "quantile", "polygon"), {"x": "v", "y": "hi"}),
    "errorbarh": {"y": "v", "xmin": "lo", "xmax": "hi"},
    "rect": {"xmin": "lo", "xmax": "hi", "ymin": "lo", "ymax": "hi"},
    "segment": {"x": "lo", "y": "lo", "xend": "hi", "yend": "hi"},
    "spoke": {"x": "v", "y": "hi", "angle": "s", "radius": "s"},
    "text": {**XY, "label": "lab"}, "label": {**XY, "label": "lab"},
    "hline": {"yintercept": "v"}, "vline": {"xintercept": "v"}, "abline": {"intercept": "v", "slope": "s"},
}
PARAMS = {"jitter": {"random_state": 1}, "sina": {"random_state": 1}, "smooth": {"method": "lm"}}
AXIS = {"x": "x", "xmin": "x", "xmax": "x", "xend": "x", "xintercept": "x", "sample": "y",
        "y": "y", "ymin": "y", "ymax": "y", "yend": "y", "yintercept": "y", "intercept": "y"}
# The cases where a figure is refused and no row is named, each with the reason. Each is checked to still differ.
EXCEPTIONS = {
    ("plotnine_geom_blank", case): "geom_blank draws no row, it only stretches the axes: no row is counted for it"
    for case in ("inf in x", "-inf in x", "0.0 in x", "inf in y", "-inf in y", "0.0 in y")
}
EXCEPTIONS[("plotnine_geom_qq", "0.0 in sample")] = "the refusal is about the values the statistic calculates, not about a value on an axis of the table"
# No column of the table reaches these from a recipe: their lines are values written in the recipe itself.
NO_COLUMN = {"plotnine_geom_hline", "plotnine_geom_vline", "plotnine_geom_abline"}
GEOMS = sorted(name for name in COMPONENT_SCHEMAS if "_geom_" in name)


def _plot(geom: str, mapping: dict, data: dict, extra=()):
    short = geom.split("_geom_")[1]
    layers = [{"name": geom, "params": PARAMS.get(short, {})}, *extra]
    return VizFactory().render(pl.DataFrame(data, strict=False).lazy(), {"plots": {"p": {"mapping": mapping, "layers": layers}}}, "p")


def _refused(geom, mapping, data, extra) -> str:
    """The words of the refusal, or "" when the figure is drawn."""
    plot = _plot(geom, mapping, data, extra)
    try:
        plt.close(draw_checked(plot))
    except VisualizationError as error:
        return str(error)
    finally:
        plt.close("all")
    return "shown as a message" if getattr(plot._sparmvet, "shown_as_message", False) else ""


def _cases(geom: str):
    mapping = MAPPINGS.get(geom.split("_geom_")[1], XY)
    for aesthetic, column in mapping.items():
        axis = AXIS.get(aesthetic)
        if axis is None:
            continue
        log = ({"name": f"plotnine_scale_{axis}_log10", "params": {}},)
        for value, extra in ((float("inf"), ()), (float("-inf"), ()), (0.0, log)):
            yield mapping, column, aesthetic, value, extra


def _disagreements(geom: str) -> tuple[list, int]:
    found, judged = [], 0
    for mapping, column, aesthetic, value, extra in _cases(geom):
        case = f"{value} in {aesthetic}"
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            if _refused(geom, mapping, TABLE, extra):
                continue      # refused without the value too (a bar on a logarithm starts at 0): nothing to tie
            judged += 1
            data = {**TABLE, column: [value if i == 5 else one for i, one in enumerate(TABLE[column])]}
            refused = _refused(geom, mapping, data, extra)
            lines = plot_lines(_plot(geom, mapping, data, extra))
        named = [line for line in lines if "cannot be drawn with them" in line.text and 5 in line.rows]
        if bool(refused) != bool(named):
            found.append((case, refused[:160], [line.text for line in lines]))
    return found, judged


@pytest.mark.parametrize("geom", [geom for geom in GEOMS if geom not in NO_COLUMN])
def test_a_figure_is_refused_for_a_value_exactly_when_its_row_is_named(geom):
    found, judged = _disagreements(geom)
    assert judged, "no case of this geom was judged: its clean table is refused"
    listed = {case for name, case in EXCEPTIONS if name == geom}
    assert {case for case, *_ in found} == listed, found


@pytest.mark.parametrize("geom", sorted(NO_COLUMN))
def test_a_geom_that_takes_no_column_still_takes_none(geom):
    mapping = MAPPINGS[geom.split("_geom_")[1]]
    endless = {**TABLE, "v": [float("inf")] * N}
    assert _refused(geom, mapping, endless, ()) == _refused(geom, mapping, TABLE, ()), "it reads a column now: tie it in the walk"


def test_the_named_geoms_are_registered():
    assert {name for name, _ in EXCEPTIONS} | NO_COLUMN <= set(GEOMS)
