"""What fixed limits of an axis do to every registered geom and statistic: refused, counted or drawn (FOR_EVE items 446, 484 and 485).

# @deps
# consumes: libs/viz_factory/src/viz_factory/false_plot.py, libs/viz_factory/src/viz_factory/rows_not_drawn.py, libs/viz_factory/tests/test_every_yaml_example_renders.py (a table and a recipe for each component)
# doc: .claude/design/current_limits.md
# @end_deps

The table `EXPECTED` is what a run gives; it is not an opinion. A new component of the registry fails here until its line is added, so that somebody looks at what limits do to it.
"""
import copy
import warnings

import pytest
from matplotlib import pyplot as plt
from test_every_yaml_example_renders import TABLE, recipe_of
from utils.component_names import is_family
from utils.errors import VisualizationError
from viz_factory.registry import COMPONENT_SCHEMAS
from viz_factory.rows_not_drawn import rows_not_drawn
from viz_factory.viz_factory import VizFactory, draw_checked

BARS, CALCULATED, CUT = "refused, a bar is lost", "refused, calculated without some rows", "refused, a shape is cut"
CATEGORY = "refused, a category is left out"   # every component: plotnine would draw it at another place (on a category axis)
COUNTED, UNKNOWN, WHOLE = "drawn, the lost rows are counted", "drawn, the count is not known", "drawn, nothing is lost"
# The first words found in the refusal say which rule it was.
WORDS = {"at the place of another value": CATEGORY, "without them": CALCULATED, "a bar that": BARS, "the bars do not show": BARS, "whole when one of its ends is past a limit": CUT, "would not be whole": CUT}

# (limits on x, limits on y) -> the components
GROUPS = {
    (COUNTED, COUNTED): """
        modif_geom_jitter modif_stat_function plotnine_geom_count plotnine_geom_jitter plotnine_geom_label plotnine_geom_line plotnine_geom_path
        plotnine_geom_point plotnine_geom_qq plotnine_geom_qq_line plotnine_geom_rug plotnine_geom_step plotnine_geom_text plotnine_stat_identity
        plotnine_stat_qq plotnine_stat_qq_line plotnine_stat_sum plotnine_stat_unique""",
    (UNKNOWN, UNKNOWN): """
        modif_geom_sina modif_stat_sina plotnine_geom_sina plotnine_stat_sina""",
    (WHOLE, WHOLE): """
        modif_stat_identity plotnine_geom_abline plotnine_geom_blank plotnine_geom_hline plotnine_geom_vline""",
    (CUT, CUT): """
        plotnine_geom_area plotnine_geom_crossbar plotnine_geom_errorbar plotnine_geom_errorbarh plotnine_geom_linerange plotnine_geom_pointrange
        plotnine_geom_polygon plotnine_geom_raster plotnine_geom_rect plotnine_geom_ribbon plotnine_geom_segment plotnine_geom_spoke plotnine_geom_tile""",
    (BARS, BARS): """
        plotnine_geom_bar plotnine_geom_col plotnine_geom_histogram plotnine_stat_bin plotnine_stat_count""",
    (CALCULATED, CALCULATED): """
        plotnine_geom_bin2d plotnine_geom_bin_2d plotnine_geom_boxplot plotnine_geom_density_2d plotnine_geom_pointdensity plotnine_geom_quantile
        plotnine_geom_smooth plotnine_geom_violin plotnine_stat_bin2d plotnine_stat_bin_2d plotnine_stat_boxplot plotnine_stat_density_2d
        plotnine_stat_ellipse plotnine_stat_hull plotnine_stat_pointdensity plotnine_stat_quantile plotnine_stat_smooth plotnine_stat_summary
        plotnine_stat_summary_bin plotnine_stat_ydensity""",
    (CALCULATED, CUT): """
        plotnine_geom_density plotnine_stat_density""",
    (CALCULATED, UNKNOWN): """
        plotnine_geom_dotplot plotnine_stat_bindot""",
    (CALCULATED, COUNTED): """
        plotnine_geom_freqpoly plotnine_stat_ecdf""",
}
EXPECTED = {name: what for what, names in GROUPS.items() for name in names.split()}


def recipe_with_limits(name, axis, cut):
    """The example of the component, with limits that cut a tenth or a fifth of the axis at the upper end, the lower end or both (or a category there)."""
    recipe = recipe_of(name)
    plot = recipe["plots"]["p"]
    if name.endswith(("geom_errorbar", "geom_linerange", "geom_ribbon")):
        del plot["mapping"]["y"]   # they do not need it, and it would stretch the axis far beyond their ends
    plot["layers"] = [one for one in plot["layers"] if is_family(one["name"], "geom", "stat", "position")]
    free = copy.deepcopy(VizFactory().render(TABLE, recipe, "p"))
    free._build()
    low, *middle, high = getattr(free.layout, f"panel_scales_{axis}")[0].final_limits
    if isinstance(low, str):
        kind, limits = "discrete", {"upper": [low, *middle], "lower": [*middle, high], "both": middle}[cut]
    else:
        first, last = {"upper": (0, 0.8), "lower": (0.2, 1), "both": (0.1, 0.9)}[cut]
        if name.endswith("stat_ellipse"):   # its line reaches far past its rows: a small cut takes only a part of the line (see the test below), a deeper one takes rows
            first, last = {"upper": (0, 0.6), "lower": (0.4, 1), "both": (0.3, 0.7)}[cut]
        kind, limits = "continuous", [float(low + share * (high - low)) for share in (first, last)]
    plot["layers"].append({"name": f"plotnine_scale_{axis}_{kind}", "params": {"limits": limits}})
    return recipe


def what_happens(name, axis, cut):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        plot = VizFactory().render(TABLE, recipe_with_limits(name, axis, cut), "p")
        try:
            plt.close(draw_checked(plot))
        except VisualizationError as error:
            return next(what for words, what in WORDS.items() if words in str(error))
        count = rows_not_drawn(plot)
    return UNKNOWN if not count.known else COUNTED if any(one.losses or one.marks_lost or one.partly for one in count.layers) else WHOLE


@pytest.mark.parametrize("name", [name for name in sorted(COMPONENT_SCHEMAS) if is_family(name, "geom", "stat")])
@pytest.mark.parametrize("cut", ["upper", "lower", "both"])
def test_what_limits_do_to_every_geom_and_statistic(name, cut):
    assert name in EXPECTED, f"{name} has no line in this table: run what_happens('{name}', 'x', 'upper') and for 'y', look at the pictures, and add it"
    expected = tuple(CATEGORY if recipe_with_limits(name, axis, cut)["plots"]["p"]["layers"][-1]["name"].endswith("discrete") else what
                     for axis, what in zip("xy", EXPECTED[name]))
    assert (what_happens(name, "x", cut), what_happens(name, "y", cut)) == expected


def test_an_ellipse_whose_line_alone_is_cut_is_drawn_and_counted():
    """No row is past the limits: the ellipse is the one of the data, and only a part of its line is outside."""
    recipe = recipe_with_limits("plotnine_stat_ellipse", "y", "both")
    recipe["plots"]["p"]["layers"][-1]["params"]["limits"] = [TABLE["y"].min(), TABLE["y"].max()]
    plot = VizFactory().render(TABLE, recipe, "p")
    plt.close(draw_checked(plot))
    assert [(one.losses, bool(one.marks_lost)) for one in rows_not_drawn(plot).layers] == [((), True)]


def test_the_table_names_registered_components_only():
    assert set(EXPECTED) <= set(COMPONENT_SCHEMAS)
