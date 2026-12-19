"""The arguments ncol, nrow and reverse of the legend guides change the picture (review of the rename, point 3).

The picture test of the rename draws these guides on `fill` while `color` is mapped to the same column; plotnine then merges
the two legends and the arguments show nothing, so that test cannot see a dropped argument. Here the guide is on `color`
(only `color` is mapped), where every argument has an effect. A guide that ignores an argument draws the same picture as no
guide, and the test fails.
"""
import hashlib
import warnings

import matplotlib
import numpy as np
import pytest

matplotlib.use("Agg")

import viz_factory  # noqa: F401  (registers the components)
from matplotlib import pyplot as plt
from test_every_yaml_example_renders import TABLE
from viz_factory.viz_factory import VizFactory, draw_checked


def pixels(guide_layer):
    layers = [{"name": "plotnine_geom_point"}] + ([guide_layer] if guide_layer else [])
    recipe = {"plots": {"p": {"from": "d", "mapping": {"x": "x", "y": "y", "color": "g"}, "layers": layers}}}
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = draw_checked(VizFactory().render(TABLE, recipe, "p"))
    figure.canvas.draw()
    array = np.asarray(figure.canvas.buffer_rgba())
    plt.close(figure)
    return hashlib.sha256(array.tobytes()).hexdigest()


CASES = {
    "modif_guide_legend ncol": {"name": "modif_guide_legend", "params": {"mapping": "color", "ncol": 3}},
    "modif_guide_legend nrow": {"name": "modif_guide_legend", "params": {"mapping": "color", "nrow": 1}},
    "modif_guide_legend reverse": {"name": "modif_guide_legend", "params": {"mapping": "color", "reverse": True}},
    "step_guide_ncol": {"name": "step_guide_ncol", "params": {"mapping": "color", "ncol": 3}},
    "step_guide_nrow": {"name": "step_guide_nrow", "params": {"mapping": "color", "nrow": 1}},
    "step_guide_reverse": {"name": "step_guide_reverse", "params": {"mapping": "color", "reverse": True}},
}


@pytest.mark.parametrize("case", sorted(CASES))
def test_the_argument_changes_the_picture(case):
    assert pixels(CASES[case]) != pixels(None), f"{case}: the picture equals the one without the guide, so the argument is ignored"


def test_two_values_of_the_same_argument_draw_two_different_pictures():
    two = {"name": "step_guide_ncol", "params": {"mapping": "color", "ncol": 2}}
    assert pixels(CASES["step_guide_ncol"]) != pixels(two)
