"""The list of palettes says the number of colours each really has (item 676): the number is compared with a figure drawn with it.

# @deps
# consumes: libs/viz_factory/src/viz_factory/palettes.py (offered_palettes), libs/viz_factory/src/viz_factory/viz_factory.py (VizFactory.render)
# @end_deps
"""
import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from matplotlib.colors import to_hex
from viz_factory.checked_plot import draw_checked
from viz_factory.palettes import offered_palettes
from viz_factory.viz_factory import VizFactory

REGISTRY = {"nvi_like": ["#111111", "#222222", "#333333"]}
COUNTED = [(name, count) for name, count in offered_palettes(REGISTRY) if count is not None]


@pytest.mark.parametrize("name,count", COUNTED)
def test_a_figure_with_two_more_groups_has_exactly_that_many_colours(name, count):
    df = pl.DataFrame({"g": [f"g{i:02d}" for i in range(count + 2)]})
    spec = {"mapping": {"x": "g", "fill": "g"}, "layers": [{"name": "plotnine_geom_bar"}], "palette": name}
    axes = draw_checked(VizFactory(palette_registry=REGISTRY).render(df, {"plots": {"p": spec}}, "p"), "p").axes[0]
    colours = [to_hex(colour) for collection in axes.collections for colour in collection.get_facecolor()]
    assert colours.count("#7f7f7f") == 2 and len(set(colours) - {"#7f7f7f"}) == count


def test_the_deployment_and_built_in_ones_are_in_and_a_continuous_one_has_no_number():
    found = dict(offered_palettes(REGISTRY))
    assert found["nvi_like"] == 3 and found["sparmvet_brand"] == 6 and found["Dark2"] == 8 and found["viridis"] is None
    assert dict(offered_palettes({"Set1": ["#111111"]}))["Set1"] == 1, "a deployment name wins, as when it is drawn"
    assert len([name for name, _ in offered_palettes({"Set1": ["#111111"]}) if name == "Set1"]) == 1
