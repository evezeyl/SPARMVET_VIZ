"""The rename of the plot components changes no picture (D-1517, D-0091).

`tests/test_data/component_pictures_before_rename.json` holds, for each of the 191 components under its OLD name, the recipe of
its `yaml_example` as it was and the sha256 of the pixels it drew BEFORE the rename (each drawn twice with the same result when the
file was made). This test turns each recipe into the new names (`old_component_names.json`: old name -> new name; `target_dataset`
is `from`), draws it with the registry as it is now and compares the pixels. Two components were not drawn then and are not now:
`geom_smooth` (needs scikit-misc). `guide_label`, which never worked, is
removed and is in neither record.

# @deps
# consumes: libs/viz_factory/tests/test_data/component_pictures_before_rename.json, libs/viz_factory/tests/test_data/old_component_names.json,
#           libs/viz_factory/tests/test_every_yaml_example_renders.py (TABLE), libs/viz_factory/src/viz_factory/old_names.py
# @end_deps
"""
import copy
import hashlib
import json
import warnings
from pathlib import Path

import matplotlib
import numpy as np
import pytest

matplotlib.use("Agg")

import viz_factory  # noqa: F401  (registers the components)
from matplotlib import pyplot as plt
from test_every_yaml_example_renders import TABLE
from viz_factory.old_names import OLD_COMPONENT_NAMES
from viz_factory.viz_factory import VizFactory, draw_checked

DATA = Path(__file__).parent / "test_data"
BEFORE = json.loads((DATA / "component_pictures_before_rename.json").read_text())
OLD_TO_NEW = json.loads((DATA / "old_component_names.json").read_text())
NOT_DRAWN = {"geom_smooth"}
# Pictures that differ from the record ON PURPOSE (old name -> hash of the picture as drawn now). The record stays as it was.
# theme_void: the app's computed axis text drew y tick labels over a written theme_void; what the recipe writes wins
# (plot_config_cascade.md 6.1; `test_no_layer_lost.py` reads the figure).
CHANGED_ON_PURPOSE = {"theme_void": "182ca4782f129982a6ad2cdc6e2f18602f8e6e63d961f60fe77f136a1296a823"}


def renamed(recipe):
    """The recipe as it is written now: `from` for the table, the new name on every layer."""
    recipe = copy.deepcopy(recipe)
    for plot in recipe["plots"].values():
        plot["from"] = plot.pop("target_dataset")
        for layer in plot["layers"]:
            layer["name"] = OLD_TO_NEW[layer["name"]]
    return recipe


def pixels(recipe):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        figure = draw_checked(VizFactory().render(TABLE, recipe, "p"))
    figure.canvas.draw()
    array = np.asarray(figure.canvas.buffer_rgba())
    plt.close(figure)
    return hashlib.sha256(array.tobytes()).hexdigest()


def test_the_record_holds_every_component_once():
    # `step_coord_lims` was never drawn under that name before the rename (it is an alias removed in D-0211, answer 277.1): it is refused with the
    # new name like `coord_lims`, whose picture is compared with that of `plotnine_coord_cartesian`
    assert len(BEFORE) == 190 and set(BEFORE) | {"step_coord_lims"} == set(OLD_TO_NEW) == set(OLD_COMPONENT_NAMES)
    assert OLD_TO_NEW["coord_lims"] == OLD_TO_NEW["step_coord_lims"] == "plotnine_coord_cartesian"
    assert {name for name, entry in BEFORE.items() if entry["sha256"] is None} == NOT_DRAWN


# Recorded recipes that are refused now (old name -> words of the refusal): limits that name no value of the data (the record shows values
# drawn where they do not belong), and a column tied to a look that no layer shows (the record shows a figure without it).
REFUSED_ON_PURPOSE = {name: "name every category in the limits" for name in ("scale_x_discrete", "scale_y_discrete")} | {
    name: "no layer of this figure shows" for name in ("geom_errorbar", "geom_linerange", "geom_ribbon", "scale_linetype", "scale_linetype_discrete",
                                                       "scale_linetype_identity", "scale_linetype_manual")}


@pytest.mark.parametrize("old", sorted(REFUSED_ON_PURPOSE))
def test_a_recorded_recipe_that_would_show_something_false_is_refused(old):
    with pytest.raises(Exception, match=REFUSED_ON_PURPOSE[old]):
        pixels(renamed(BEFORE[old]["recipe"]))


@pytest.mark.parametrize("old", sorted(set(BEFORE) - NOT_DRAWN - set(REFUSED_ON_PURPOSE)))
def test_a_renamed_component_draws_the_same_picture_as_before(old):
    expected = CHANGED_ON_PURPOSE.get(old, BEFORE[old]["sha256"])
    assert pixels(renamed(BEFORE[old]["recipe"])) == expected, f"{old} -> {OLD_TO_NEW[old]} draws another picture"


def test_the_comparison_can_fail():
    """The same recipe with one argument changed gives another hash, so a changed default would show."""
    recipe = renamed(BEFORE["geom_point"]["recipe"])
    recipe["plots"]["p"]["layers"][0]["params"] = {"size": 9}
    assert pixels(recipe) != BEFORE["geom_point"]["sha256"]
