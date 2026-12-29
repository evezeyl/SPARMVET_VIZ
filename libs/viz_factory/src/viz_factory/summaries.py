"""The plain-language `summary` of every plot component: one sentence for a scientist who does not program (D-1154).

Why here and not in each decorator: 191 components are registered in seven modules; one list that a person can read from top to
bottom is what Eve reads and corrects (BLUEPRINT slice S17). The words are PROVISIONAL.

Imported last by `viz_factory` (`__init__`), after every component has registered its schema.

# @deps
# provides: registry-field:summary, function:engine_help_of_component
# consumes: libs/viz_factory/src/viz_factory/registry.py (COMPONENT_SCHEMAS), libs/utils/src/utils/engine_help.py (wrapped_doc)
# consumed_by: libs/viz_factory/src/viz_factory/__init__.py, app/modules/help_registry.py
# doc: .claude/knowledge/decision_ledger.md (D-1154, D-1198), .claude/design/studies/blueprint_2026-12/round2/design.md (8.3)
# @end_deps
"""
from typing import Any, Dict

from utils.engine_help import wrapped_doc
from viz_factory.plotnine_parity import SUMMARIES as _EXACT_SUMMARIES
from viz_factory.registry import COMPONENT_SCHEMAS

SUMMARIES: Dict[str, str] = {
    # geoms: what is drawn
    "plotnine_geom_boxplot": "Box plot: the median, the middle half of the values and the outliers of each group.",
    "plotnine_geom_violin": "Violin plot: the shape of the distribution of the values of each group.",
    "plotnine_geom_point": "Points: one dot for each row, placed by its two values.",
    "plotnine_geom_line": "A line joining the points from left to right.",
    "plotnine_geom_bar": "Bars whose height is the number of rows in each category.",
    "plotnine_geom_col": "Bars whose height is a value that is already in the table.",
    "plotnine_geom_histogram": "Histogram: bars that count how many values fall in each interval.",
    "plotnine_geom_smooth": "A smooth trend line through the points, with a band of uncertainty.",
    "plotnine_geom_density": "A smooth curve that shows where the values are most frequent.",
    "plotnine_geom_errorbar": "Vertical error bars between a lower and an upper value that are already in the table.",
    "plotnine_geom_pointrange": "A point with a vertical range around it, such as an estimate with its interval.",
    "plotnine_geom_tile": "Coloured rectangles on a grid, the usual way to draw a heatmap.",
    "plotnine_geom_raster": "A heatmap of equal rectangles, faster than tiles for large grids.",
    "plotnine_geom_text": "Text written at the position of each row.",
    "plotnine_geom_label": "Text written at the position of each row, on a background box.",
    "modif_geom_jitter": "Points moved a little at random so that points on top of each other can be seen.",
    "plotnine_geom_jitter": "Points moved a little at random (you write the seed number).",
    "plotnine_geom_step": "A line that goes in steps, such as a survival curve.",
    "plotnine_geom_segment": "Straight line segments from one position to another.",
    "plotnine_geom_abline": "A straight reference line given by its slope and where it starts.",
    "plotnine_geom_area": "A filled area under a line.",
    "plotnine_geom_bin_2d": "Counts of points in square cells, coloured by how many points fall in each.",
    "plotnine_geom_blank": "Draws nothing; only makes sure the axes have room for given values.",
    "plotnine_geom_count": "Points whose size grows with the number of rows at the same position.",
    "plotnine_geom_crossbar": "A hollow bar from a lower to an upper value with a line at the centre value.",
    "plotnine_geom_density_2d": "Contour lines that show where points are densest in two dimensions.",
    "plotnine_geom_dotplot": "Stacks of dots, one dot for each value.",
    "plotnine_geom_errorbarh": "Horizontal error bars between a left and a right value that are already in the table.",
    "plotnine_geom_freqpoly": "A line that joins the counts of a histogram, handy to compare several groups.",
    "plotnine_geom_hline": "A horizontal reference line at a value you give.",
    "plotnine_geom_linerange": "A vertical line from a lower to an upper value, with no point.",
    "plotnine_geom_path": "A line that joins the points in the order of the rows, not from left to right.",
    "plotnine_geom_pointdensity": "Points coloured by how crowded the area around them is.",
    "plotnine_geom_polygon": "Filled shapes drawn from the corner points of each group.",
    "plotnine_geom_qq": "Quantile-quantile plot: compares your values with a theoretical distribution, for example the normal one.",
    "plotnine_geom_qq_line": "The reference line of a quantile-quantile plot.",
    "plotnine_geom_quantile": "Lines that follow chosen quantiles of the values (quantile regression).",
    "plotnine_geom_rect": "Rectangles given by their four edges.",
    "plotnine_geom_ribbon": "A shaded band between a lower and an upper line, such as a confidence interval.",
    "plotnine_geom_rug": "Small ticks along the axes that show where the values are.",
    "modif_geom_sina": "Points spread sideways to follow the shape of the distribution, like a violin made of dots.",
    "plotnine_geom_sina": "Points spread sideways to follow the shape of the distribution (you write the seed number).",
    "plotnine_geom_spoke": "Short line segments from each point, given by an angle and a length.",
    "plotnine_geom_vline": "A vertical reference line at a value you give.",
    # stats: how the values are computed before they are drawn
    "plotnine_stat_count": "Counts the rows at each value; this is what a bar chart draws.",
    "plotnine_stat_bin": "Cuts the values into intervals and counts the rows in each; this is what a histogram draws.",
    "modif_stat_identity": "Uses the values as they are, with no computation.",
    "plotnine_stat_summary": "Computes a summary of the values of each group, for example the mean with its error.",
    "plotnine_stat_boxplot": "Computes the numbers a box plot draws: median, quartiles, whiskers and outliers.",
    "plotnine_stat_ydensity": "Computes the shape of the distribution of each group; this is what a violin plot draws.",
    "plotnine_stat_smooth": "Fits a smooth trend line with its band of uncertainty.",
    "plotnine_stat_density": "Computes a smooth estimate of how frequent the values are.",
    "plotnine_stat_qq": "Computes the values for a quantile-quantile plot.",
    "plotnine_stat_ecdf": "Computes the cumulative share of values up to each value.",
    "plotnine_stat_unique": "Removes rows that are exactly repeated before drawing.",
    "modif_stat_function": "Draws a mathematical function; blocked in recipes for now.",
    "plotnine_stat_bin_2d": "Counts the points in square cells in two dimensions.",
    "plotnine_stat_bindot": "Groups the values into bins for a dot plot.",
    "plotnine_stat_density_2d": "Computes a smooth estimate of where the points are densest in two dimensions.",
    "plotnine_stat_ellipse": "Draws an ellipse around each group of points.",
    "plotnine_stat_hull": "Draws the smallest convex outline around each group of points.",
    "plotnine_stat_qq_line": "Computes the reference line of a quantile-quantile plot.",
    "plotnine_stat_quantile": "Fits lines that follow chosen quantiles of the values.",
    "modif_stat_sina": "Computes the sideways positions that follow the shape of the distribution.",
    "plotnine_stat_sina": "Computes the sideways positions that follow the shape of the distribution (you write the seed number).",
    "plotnine_stat_sum": "Counts the rows at each pair of values, so crowded positions can be shown.",
    "plotnine_stat_summary_bin": "Cuts the x values into intervals and summarises the y values in each.",
    # labels and annotation
    "plotnine_labs": "Sets the title, the axis names and the legend titles.",
    "modif_xlab": "Sets the name of the x axis.",
    "modif_ylab": "Sets the name of the y axis.",
    "modif_ggtitle": "Sets the title (and an optional subtitle) of the plot.",
    "modif_annotate": "Adds one text, rectangle or line at a position you give.",
    # themes: the look of the whole plot
    "modif_theme_gray": "The default look: grey background with white grid lines.",
    "modif_theme_bw": "A white background with grey grid lines and a black frame.",
    "modif_theme_linedraw": "A white background with thin black lines only.",
    "modif_theme_light": "A white background with light grey lines.",
    "modif_theme_minimal": "A very plain look with no background and light grid lines.",
    "modif_theme_classic": "Only the two axes, with no grid lines.",
    "modif_theme_void": "No axes, no grid, no background; only the data.",
    "modif_theme_dark": "A dark grey background.",
    "modif_theme_538": "The look of the FiveThirtyEight website.",
    "modif_theme_matplotlib": "The look of the Python library matplotlib.",
    "modif_theme_seaborn": "The look of the Python library seaborn.",
    "modif_theme_tufte": "A look with the least ink, after Edward Tufte.",
    "modif_theme_xkcd": "A hand-drawn look, for informal figures.",
    "step_theme_dashboard": "The look made for the SPARMVET app screens.",
    "step_theme_publication": "A plain look with a larger font, made for figures in articles.",
    "step_theme_legend_position": "Moves the legend to the top, bottom, left or right, or hides it.",
    "step_theme_custom": "Changes single parts of the look, each one named, when no ready-made look fits.",
    "modif_element_text": "Sets how a piece of text looks (size, colour, angle) inside a theme.",
    "modif_element_line": "Sets how a line looks (colour, thickness, dashes) inside a theme.",
    "modif_element_rect": "Sets how a rectangle looks (fill, border) inside a theme.",
    "modif_element_blank": "Removes a part of the plot, for example a grid line or an axis.",
    # colour and fill scales
    "plotnine_scale_color_gradient": "Colours points from one colour to another by a number.",
    "plotnine_scale_fill_gradient": "Fills shapes from one colour to another by a number.",
    "plotnine_scale_color_gradient2": "Colours points by a number with two colours around a middle value.",
    "plotnine_scale_fill_gradient2": "Fills shapes by a number with two colours around a middle value.",
    "plotnine_scale_color_gradientn": "Colours points by a number along a list of colours you give.",
    "plotnine_scale_fill_gradientn": "Fills shapes by a number along a list of colours you give.",
    "plotnine_scale_color_distiller": "Colours points by a number with a ColorBrewer palette.",
    "plotnine_scale_fill_distiller": "Fills shapes by a number with a ColorBrewer palette.",
    "plotnine_scale_color_cmap": "Colours points by a number with a named matplotlib colour map.",
    "plotnine_scale_fill_cmap": "Fills shapes by a number with a named matplotlib colour map.",
    "step_scale_color_viridis_d": "Colours categories with the viridis palette, which stays clear for colour-blind readers.",
    "step_scale_fill_viridis_d": "Fills categories with the viridis palette, which stays clear for colour-blind readers.",
    "step_scale_color_viridis_c": "Colours points by a number with the viridis palette.",
    "step_scale_fill_viridis_c": "Fills shapes by a number with the viridis palette.",
    "plotnine_scale_color_cmap_d": "Colours categories with a named matplotlib colour map.",
    "plotnine_scale_fill_cmap_d": "Fills categories with a named matplotlib colour map.",
    "plotnine_scale_color_discrete": "Colours categories with the default colours.",
    "plotnine_scale_fill_discrete": "Fills categories with the default colours.",
    "plotnine_scale_color_brewer": "Colours categories with a ColorBrewer palette.",
    "plotnine_scale_fill_brewer": "Fills categories with a ColorBrewer palette.",
    "plotnine_scale_color_manual": "Colours categories with exact colours that you choose.",
    "plotnine_scale_fill_manual": "Fills categories with exact colours that you choose.",
    "modif_scale_color_hue": "Colours categories with evenly spaced hues (the default).",
    "modif_scale_fill_hue": "Fills categories with evenly spaced hues (the default).",
    "plotnine_scale_color_continuous": "Colours points by a number with the default colours.",
    "plotnine_scale_fill_continuous": "Fills shapes by a number with the default colours.",
    "plotnine_scale_color_identity": "Uses the colour names found in a column as they are.",
    "plotnine_scale_fill_identity": "Uses the colour names found in a column as fill colours as they are.",
    # axis scales
    "modif_scale_x_continuous": "Sets the ticks (whole numbers only with `breaks_integer`), labels and limits of a number x axis.",
    "modif_scale_y_continuous": "Sets the ticks (whole numbers only with `breaks_integer`), labels and limits of a number y axis.",
    "plotnine_scale_x_discrete": "Sets the order and labels of a category x axis.",
    "plotnine_scale_y_discrete": "Sets the order and labels of a category y axis.",
    "plotnine_scale_x_log10": "Puts the x axis on a log scale (each step is ten times larger).",
    "plotnine_scale_y_log10": "Puts the y axis on a log scale (each step is ten times larger).",
    "plotnine_scale_x_reverse": "Turns the x axis around, so large values come first.",
    "plotnine_scale_y_reverse": "Turns the y axis around, so large values are at the bottom.",
    "plotnine_scale_x_datetime": "Sets the format and ticks of an x axis of dates with time.",
    "plotnine_scale_y_datetime": "Sets the format and ticks of a y axis of dates with time.",
    "plotnine_scale_x_date": "Sets the format and ticks of an x axis of dates.",
    "plotnine_scale_y_date": "Sets the format and ticks of a y axis of dates.",
    "plotnine_scale_x_sqrt": "Puts the x axis on a square-root scale.",
    "plotnine_scale_y_sqrt": "Puts the y axis on a square-root scale.",
    "plotnine_scale_x_symlog": "Log scale for x that also works with zero and negative values.",
    "plotnine_scale_y_symlog": "Log scale for y that also works with zero and negative values.",
    "plotnine_scale_x_timedelta": "Sets the format of an x axis that shows durations.",
    "plotnine_scale_y_timedelta": "Sets the format of a y axis that shows durations.",
    # size, shape, transparency, line type
    "plotnine_scale_size_continuous": "Sets the size of points by a number.",
    "plotnine_scale_size_discrete": "Sets the size of points by a category.",
    "plotnine_scale_shape_discrete": "Sets the shape of points by a category.",
    "plotnine_scale_alpha_continuous": "Sets the transparency by a number.",
    "plotnine_scale_alpha_discrete": "Sets the transparency by a category.",
    "plotnine_scale_linetype_discrete": "Sets the type of line (solid, dashed ...) by a category.",
    "plotnine_scale_stroke_continuous": "Sets the thickness of the border of points by a number.",
    "plotnine_scale_size_identity": "Uses the numbers found in a column as point sizes as they are.",
    "plotnine_scale_shape_identity": "Uses the shape codes found in a column as they are.",
    "plotnine_scale_alpha_identity": "Uses the numbers found in a column as transparency as they are.",
    "plotnine_scale_linetype_identity": "Uses the line types found in a column as they are.",
    "plotnine_scale_stroke_identity": "Uses the numbers found in a column as border thickness as they are.",
    "modif_scale_alpha": "Sets the transparency by a number (the short form).",
    "plotnine_scale_alpha_manual": "Sets the transparency of each category as you choose.",
    "modif_scale_size": "Sets the size of points by a number (the short form).",
    "plotnine_scale_size_manual": "Sets the size of each category as you choose.",
    "modif_scale_size_area": "Sets the size of points so that the area, not the width, follows the number.",
    "plotnine_scale_shape": "Sets the shape of points by a category (the short form).",
    "plotnine_scale_shape_manual": "Sets the shape of each category as you choose.",
    "plotnine_scale_linetype": "Sets the type of line by a category (the short form).",
    "plotnine_scale_linetype_manual": "Sets the line type of each category as you choose.",
    # facets: one panel for each group
    "plotnine_facet_wrap": "Splits the plot into panels, one for each value of a column, laid out in a grid that wraps.",
    "modif_facet_grid": "Splits the plot into panels in rows and columns, by the values of one or two columns.",
    "step_facet_rows": "Splits the plot into panels stacked in rows, by the values of one column.",
    "step_facet_cols": "Splits the plot into panels side by side, by the values of one column.",
    "plotnine_facet_null": "No panels: one plot only.",
    "step_facet_scales": "Says whether the panels share the same axis limits or each has its own.",
    "step_facet_space": "Gives each panel a size that follows its range, when the axes are free.",
    "step_facet_labeller": "Sets how the title of each panel is written.",
    "step_facet_margins": "Adds panels that sum up all the groups.",
    # coordinates
    "plotnine_coord_cartesian": "Zooms to a range without removing the data outside it.",
    "plotnine_coord_flip": "Swaps the x and y axes, for example to draw horizontal bars.",
    "plotnine_coord_fixed": "Fixes the ratio between the length of one unit of x and one unit of y.",
    "plotnine_coord_equal": "Makes one unit of x as long as one unit of y.",
    "plotnine_coord_trans": "Changes the scale of the axes after the values are computed.",
    # positions
    "modif_position_identity": "Draws each element exactly at its position, with no shifting.",
    "modif_position_stack": "Stacks the elements of a group on top of each other.",
    "modif_position_fill": "Stacks the elements and scales each stack to 100 percent.",
    "modif_position_dodge": "Places the elements of a group side by side.",
    "modif_position_dodge2": "Places the elements side by side with a small space between them.",
    "modif_position_jitter": "Moves the points a little at random so that points on top of each other can be seen.",
    "modif_position_jitterdodge": "Places grouped points side by side and moves them a little at random.",
    "modif_position_nudge": "Moves everything by a fixed amount, for example to keep a label off its point.",
    # legends
    "modif_guides": "Sets the legends of several features of the plot at once.",
    "modif_guide_legend": "Shows the categories as a list of keys.",
    "modif_guide_colorbar": "Shows a number scale as a colour bar.",
    "modif_guide_colourbar": "Shows a number scale as a colour bar (British spelling).",
    "step_guide_none": "Hides a legend.",
    "step_guide_nrow": "Sets the number of rows of a legend.",
    "step_guide_ncol": "Sets the number of columns of a legend.",
    "step_guide_title": "Sets the title of a legend.",
    "step_guide_direction": "Lays a legend out horizontally or vertically.",
    "step_guide_reverse": "Reverses the order of the keys of a legend.",
}

SUMMARIES.update(_EXACT_SUMMARIES)


def apply() -> None:
    """Write `summary` on every listed component; a listed name the registry does not hold is an error."""
    for name, text in SUMMARIES.items():
        if name not in COMPONENT_SCHEMAS:
            raise KeyError(f"summary for a plot component that is not registered: {name}")
        COMPONENT_SCHEMAS[name]["summary"] = text


def engine_help_of_component(name: str) -> Dict[str, Any]:
    """The help of one plot component, built from the registry: our `summary` and `description`, the function it wraps and its plotnine help (D-1154)."""
    schema = COMPONENT_SCHEMAS[name]
    wraps = schema.get("wraps") or []
    return {"name": name, "summary": schema.get("summary", ""), "description": schema.get("description", ""),
            "wraps": wraps, "engine_help": wrapped_doc(wraps), "not_exposed": dict(schema.get("not_exposed") or {})}


apply()
