"""A value that is not in the written limits of a discrete axis is refused: plotnine draws it at the place of another value
(item 666, point 3). For a colour, a shape and the like the value is not moved, and the user is told.

# @deps
# consumes: libs/viz_factory/src/viz_factory/false_plot.py, libs/viz_factory/src/viz_factory/viz_factory.py
# @end_deps
"""
import io
import itertools

import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from utils.errors import VisualizationError
from viz_factory.checked_plot import draw_checked, plot_warnings
from viz_factory.viz_factory import VizFactory

CLASSES = ["0-10", "11-20", "21-30", "31+"]


def L(component, **params):
    return {"name": component, "params": params}


X_LIMITS = L("plotnine_scale_x_discrete", limits=CLASSES, drop=False)


def frame(values, dtype=pl.String):
    return pl.DataFrame({"c": pl.Series(values, dtype=pl.String).cast(dtype), "n": [3] * len(values), "f": ["p"] * len(values),
                         "h": [3] * len(values)})


def draw(data, mapping, layers, warnings=None):
    recipe = {"plots": {"p": {"mapping": mapping, "layers": layers}}}
    plot = VizFactory().render(data.lazy(), recipe, "p")
    if warnings is not None:
        warnings.extend(plot_warnings(plot))
    draw_checked(plot, "p").savefig(io.BytesIO(), format="png")


HAVE = [list(have) for k in range(5) for have in itertools.combinations(CLASSES, k)]


@pytest.mark.parametrize("have", HAVE, ids=["+".join(have) or "none" for have in HAVE])
def test_a_value_outside_the_limits_is_refused_whatever_else_the_data_holds(have):
    with pytest.raises(VisualizationError, match=r"the limits written for x .*leave out 1 of .* rows? of 'c' \('missing'\).*Fix: name every category"):
        draw(frame([*have, "missing"]), {"x": "c", "y": "n"}, [L("plotnine_geom_col"), X_LIMITS])


OTHER_WAYS = {
    "points": ([L("plotnine_geom_point"), X_LIMITS], {"x": "c", "y": "n"}),
    "text": ([L("plotnine_geom_text"), X_LIMITS], {"x": "c", "y": "n", "label": "f"}),
    "bars_counted": ([L("plotnine_geom_bar"), X_LIMITS], {"x": "c"}),
    "dodge": ([L("plotnine_geom_col", position="dodge"), X_LIMITS], {"x": "c", "y": "n", "fill": "f"}),
    "facets": ([L("plotnine_geom_col"), X_LIMITS, L("plotnine_facet_wrap", facets=["f"])], {"x": "c", "y": "n"}),
    "drop": ([L("plotnine_geom_col"), L("plotnine_scale_x_discrete", limits=CLASSES)], {"x": "c", "y": "n"}),
    "lims": ([L("plotnine_geom_col"), L("plotnine_lims", x=CLASSES)], {"x": "c", "y": "n"}),
    "y": ([L("plotnine_geom_point"), L("plotnine_scale_y_discrete", limits=CLASSES)], {"x": "n", "y": "c"}),
    "flipped": ([L("plotnine_geom_col"), X_LIMITS, L("plotnine_coord_flip")], {"x": "c", "y": "n"}),
}


@pytest.mark.parametrize("way", OTHER_WAYS)
def test_every_shape_and_both_axes_are_refused(way):
    layers, mapping = OTHER_WAYS[way]
    with pytest.raises(VisualizationError, match="leave out 1 of 2 rows of 'c' .'missing'"):
        draw(frame(["31+", "missing"]), mapping, layers)


@pytest.mark.parametrize("dtype", [pl.String, pl.Categorical, pl.Enum(["0-10", "31+", "missing"])], ids=["text", "categorical", "enum"])
def test_the_type_of_the_column_does_not_matter(dtype):
    with pytest.raises(VisualizationError, match="leave out 1 of 2 rows of 'c' .'missing'"):
        draw(frame(["31+", "missing"], dtype), {"x": "c", "y": "n"}, [L("plotnine_geom_col"), X_LIMITS])


def test_an_empty_value_outside_the_limits_is_refused():
    with pytest.raises(VisualizationError, match=r"leave out 1 of 2 rows of 'c' \(no value\)"):
        draw(frame(["31+", None]), {"x": "c", "y": "n"}, [L("plotnine_geom_col"), X_LIMITS])


def test_values_that_are_all_in_the_limits_are_drawn():
    draw(frame(["31+", "0-10"]), {"x": "c", "y": "n"}, [L("plotnine_geom_col"), X_LIMITS])
    draw(frame(["31+", "missing"]), {"x": "c", "y": "n"}, [L("plotnine_geom_col"), L("plotnine_scale_x_discrete", limits=[*CLASSES, "missing"])])


@pytest.mark.parametrize("look,drawn", [("color", "grey"), ("fill", "grey"), ("shape", "not drawn"), ("linetype", "not drawn")])
def test_a_value_outside_the_limits_of_a_look_is_drawn_and_told(look, drawn):
    said = []
    draw(frame(["31+", "missing"]), {"x": "h", "y": "n", look: "c"},
         [L("plotnine_geom_line" if look == "linetype" else "plotnine_geom_point"), L(f"plotnine_scale_{look}_discrete", limits=CLASSES)], said)
    assert any(f"not in the limits written for {'colour' if look == 'color' else look}" in one.problem and "'missing'" in one.problem and drawn in one.problem for one in said), said
