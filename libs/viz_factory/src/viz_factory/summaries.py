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
from viz_factory.registry import COMPONENT_SCHEMAS

SUMMARIES: Dict[str, str] = {
    # geoms: what is drawn
    "geom_boxplot": "Box plot: the median, the middle half of the values and the outliers of each group.",
    "geom_violin": "Violin plot: the shape of the distribution of the values of each group.",
    "geom_point": "Points: one dot for each row, placed by its two values.",
    "geom_line": "A line joining the points from left to right.",
    "geom_bar": "Bars whose height is the number of rows in each category.",
    "geom_col": "Bars whose height is a value that is already in the table.",
    "geom_histogram": "Histogram: bars that count how many values fall in each interval.",
    "geom_smooth": "A smooth trend line through the points, with a band of uncertainty.",
    "geom_density": "A smooth curve that shows where the values are most frequent.",
    "geom_errorbar": "Vertical error bars between a lower and an upper value that are already in the table.",
    "geom_pointrange": "A point with a vertical range around it, such as an estimate with its interval.",
    "geom_tile": "Coloured rectangles on a grid, the usual way to draw a heatmap.",
    "geom_raster": "A heatmap of equal rectangles, faster than tiles for large grids.",
    "geom_text": "Text written at the position of each row.",
    "geom_label": "Text written at the position of each row, on a background box.",
    "geom_jitter": "Points moved a little at random so that points on top of each other can be seen.",
    "geom_step": "A line that goes in steps, such as a survival curve.",
    "geom_segment": "Straight line segments from one position to another.",
    "geom_abline": "A straight reference line given by its slope and where it starts.",
    "geom_area": "A filled area under a line.",
    "geom_bin_2d": "Counts of points in square cells, coloured by how many points fall in each.",
    "geom_blank": "Draws nothing; only makes sure the axes have room for given values.",
    "geom_count": "Points whose size grows with the number of rows at the same position.",
    "geom_crossbar": "A hollow bar from a lower to an upper value with a line at the centre value.",
    "geom_density_2d": "Contour lines that show where points are densest in two dimensions.",
    "geom_dotplot": "Stacks of dots, one dot for each value.",
    "geom_errorbarh": "Horizontal error bars between a left and a right value that are already in the table.",
    "geom_freqpoly": "A line that joins the counts of a histogram, handy to compare several groups.",
    "geom_hline": "A horizontal reference line at a value you give.",
    "geom_linerange": "A vertical line from a lower to an upper value, with no point.",
    "geom_path": "A line that joins the points in the order of the rows, not from left to right.",
    "geom_pointdensity": "Points coloured by how crowded the area around them is.",
    "geom_polygon": "Filled shapes drawn from the corner points of each group.",
    "geom_qq": "Quantile-quantile plot: compares your values with a theoretical distribution, for example the normal one.",
    "geom_qq_line": "The reference line of a quantile-quantile plot.",
    "geom_quantile": "Lines that follow chosen quantiles of the values (quantile regression).",
    "geom_rect": "Rectangles given by their four edges.",
    "geom_ribbon": "A shaded band between a lower and an upper line, such as a confidence interval.",
    "geom_rug": "Small ticks along the axes that show where the values are.",
    "geom_sina": "Points spread sideways to follow the shape of the distribution, like a violin made of dots.",
    "geom_spoke": "Short line segments from each point, given by an angle and a length.",
    "geom_vline": "A vertical reference line at a value you give.",
    # stats: how the values are computed before they are drawn
    "stat_count": "Counts the rows at each value; this is what a bar chart draws.",
    "stat_bin": "Cuts the values into intervals and counts the rows in each; this is what a histogram draws.",
    "stat_identity": "Uses the values as they are, with no computation.",
    "stat_summary": "Computes a summary of the values of each group, for example the mean with its error.",
    "stat_boxplot": "Computes the numbers a box plot draws: median, quartiles, whiskers and outliers.",
    "stat_ydensity": "Computes the shape of the distribution of each group; this is what a violin plot draws.",
    "stat_smooth": "Fits a smooth trend line with its band of uncertainty.",
    "stat_density": "Computes a smooth estimate of how frequent the values are.",
    "stat_qq": "Computes the values for a quantile-quantile plot.",
    "stat_ecdf": "Computes the cumulative share of values up to each value.",
    "stat_unique": "Removes rows that are exactly repeated before drawing.",
    "stat_function": "Draws a mathematical function; blocked in recipes for now.",
    "stat_bin_2d": "Counts the points in square cells in two dimensions.",
    "stat_bindot": "Groups the values into bins for a dot plot.",
    "stat_density_2d": "Computes a smooth estimate of where the points are densest in two dimensions.",
    "stat_ellipse": "Draws an ellipse around each group of points.",
    "stat_hull": "Draws the smallest convex outline around each group of points.",
    "stat_qq_line": "Computes the reference line of a quantile-quantile plot.",
    "stat_quantile": "Fits lines that follow chosen quantiles of the values.",
    "stat_sina": "Computes the sideways positions that follow the shape of the distribution.",
    "stat_sum": "Counts the rows at each pair of values, so crowded positions can be shown.",
    "stat_summary_bin": "Cuts the x values into intervals and summarises the y values in each.",
    # labels and annotation
    "labs": "Sets the title, the axis names and the legend titles.",
    "xlab": "Sets the name of the x axis.",
    "ylab": "Sets the name of the y axis.",
    "ggtitle": "Sets the title (and an optional subtitle) of the plot.",
    "annotate": "Adds one text, rectangle or line at a position you give.",
    # themes: the look of the whole plot
    "theme_gray": "The default look: grey background with white grid lines.",
    "theme_bw": "A white background with grey grid lines and a black frame.",
    "theme_linedraw": "A white background with thin black lines only.",
    "theme_light": "A white background with light grey lines.",
    "theme_minimal": "A very plain look with no background and light grid lines.",
    "theme_classic": "Only the two axes, with no grid lines.",
    "theme_void": "No axes, no grid, no background; only the data.",
    "theme_dark": "A dark grey background.",
    "theme_538": "The look of the FiveThirtyEight website.",
    "theme_matplotlib": "The look of the Python library matplotlib.",
    "theme_seaborn": "The look of the Python library seaborn.",
    "theme_tufte": "A look with the least ink, after Edward Tufte.",
    "theme_xkcd": "A hand-drawn look, for informal figures.",
    "theme_dashboard": "The look made for the SPARMVET app screens.",
    "theme_publication": "A plain look with a larger font, made for figures in articles.",
    "theme_legend_position": "Moves the legend to the top, bottom, left or right, or hides it.",
    "theme_custom": "Changes single parts of the look, each one named, when no ready-made look fits.",
    "element_text": "Sets how a piece of text looks (size, colour, angle) inside a theme.",
    "element_line": "Sets how a line looks (colour, thickness, dashes) inside a theme.",
    "element_rect": "Sets how a rectangle looks (fill, border) inside a theme.",
    "element_blank": "Removes a part of the plot, for example a grid line or an axis.",
    # colour and fill scales
    "scale_color_gradient": "Colours points from one colour to another by a number.",
    "scale_fill_gradient": "Fills shapes from one colour to another by a number.",
    "scale_color_gradient2": "Colours points by a number with two colours around a middle value.",
    "scale_fill_gradient2": "Fills shapes by a number with two colours around a middle value.",
    "scale_color_gradientn": "Colours points by a number along a list of colours you give.",
    "scale_fill_gradientn": "Fills shapes by a number along a list of colours you give.",
    "scale_color_distiller": "Colours points by a number with a ColorBrewer palette.",
    "scale_fill_distiller": "Fills shapes by a number with a ColorBrewer palette.",
    "scale_color_cmap": "Colours points by a number with a named matplotlib colour map.",
    "scale_fill_cmap": "Fills shapes by a number with a named matplotlib colour map.",
    "scale_color_viridis_d": "Colours categories with the viridis palette, which stays clear for colour-blind readers.",
    "scale_fill_viridis_d": "Fills categories with the viridis palette, which stays clear for colour-blind readers.",
    "scale_color_viridis_c": "Colours points by a number with the viridis palette.",
    "scale_fill_viridis_c": "Fills shapes by a number with the viridis palette.",
    "scale_color_cmap_d": "Colours categories with a named matplotlib colour map.",
    "scale_fill_cmap_d": "Fills categories with a named matplotlib colour map.",
    "scale_color_discrete": "Colours categories with the default colours.",
    "scale_fill_discrete": "Fills categories with the default colours.",
    "scale_color_brewer": "Colours categories with a ColorBrewer palette.",
    "scale_fill_brewer": "Fills categories with a ColorBrewer palette.",
    "scale_color_manual": "Colours categories with exact colours that you choose.",
    "scale_fill_manual": "Fills categories with exact colours that you choose.",
    "scale_color_hue": "Colours categories with evenly spaced hues (the default).",
    "scale_fill_hue": "Fills categories with evenly spaced hues (the default).",
    "scale_color_continuous": "Colours points by a number with the default colours.",
    "scale_fill_continuous": "Fills shapes by a number with the default colours.",
    "scale_color_identity": "Uses the colour names found in a column as they are.",
    "scale_fill_identity": "Uses the colour names found in a column as fill colours as they are.",
    # axis scales
    "scale_x_continuous": "Sets the ticks, labels and limits of a number x axis.",
    "scale_y_continuous": "Sets the ticks, labels and limits of a number y axis.",
    "scale_x_discrete": "Sets the order and labels of a category x axis.",
    "scale_y_discrete": "Sets the order and labels of a category y axis.",
    "scale_x_log10": "Puts the x axis on a log scale (each step is ten times larger).",
    "scale_y_log10": "Puts the y axis on a log scale (each step is ten times larger).",
    "scale_x_reverse": "Turns the x axis around, so large values come first.",
    "scale_y_reverse": "Turns the y axis around, so large values are at the bottom.",
    "scale_x_datetime": "Sets the format and ticks of an x axis of dates with time.",
    "scale_y_datetime": "Sets the format and ticks of a y axis of dates with time.",
    "scale_x_date": "Sets the format and ticks of an x axis of dates.",
    "scale_y_date": "Sets the format and ticks of a y axis of dates.",
    "scale_x_sqrt": "Puts the x axis on a square-root scale.",
    "scale_y_sqrt": "Puts the y axis on a square-root scale.",
    "scale_x_symlog": "Log scale for x that also works with zero and negative values.",
    "scale_y_symlog": "Log scale for y that also works with zero and negative values.",
    "scale_x_timedelta": "Sets the format of an x axis that shows durations.",
    "scale_y_timedelta": "Sets the format of a y axis that shows durations.",
    # size, shape, transparency, line type
    "scale_size_continuous": "Sets the size of points by a number.",
    "scale_size_discrete": "Sets the size of points by a category.",
    "scale_shape_discrete": "Sets the shape of points by a category.",
    "scale_alpha_continuous": "Sets the transparency by a number.",
    "scale_alpha_discrete": "Sets the transparency by a category.",
    "scale_linetype_discrete": "Sets the type of line (solid, dashed ...) by a category.",
    "scale_stroke_continuous": "Sets the thickness of the border of points by a number.",
    "scale_size_identity": "Uses the numbers found in a column as point sizes as they are.",
    "scale_shape_identity": "Uses the shape codes found in a column as they are.",
    "scale_alpha_identity": "Uses the numbers found in a column as transparency as they are.",
    "scale_linetype_identity": "Uses the line types found in a column as they are.",
    "scale_stroke_identity": "Uses the numbers found in a column as border thickness as they are.",
    "scale_alpha": "Sets the transparency by a number (the short form).",
    "scale_alpha_manual": "Sets the transparency of each category as you choose.",
    "scale_size": "Sets the size of points by a number (the short form).",
    "scale_size_manual": "Sets the size of each category as you choose.",
    "scale_size_area": "Sets the size of points so that the area, not the width, follows the number.",
    "scale_shape": "Sets the shape of points by a category (the short form).",
    "scale_shape_manual": "Sets the shape of each category as you choose.",
    "scale_linetype": "Sets the type of line by a category (the short form).",
    "scale_linetype_manual": "Sets the line type of each category as you choose.",
    # facets: one panel for each group
    "facet_wrap": "Splits the plot into panels, one for each value of a column, laid out in a grid that wraps.",
    "facet_grid": "Splits the plot into panels in rows and columns, by the values of one or two columns.",
    "facet_rows": "Splits the plot into panels stacked in rows, by the values of one column.",
    "facet_cols": "Splits the plot into panels side by side, by the values of one column.",
    "facet_null": "No panels: one plot only.",
    "facet_scales": "Says whether the panels share the same axis limits or each has its own.",
    "facet_space": "Gives each panel a size that follows its range, when the axes are free.",
    "facet_labeller": "Sets how the title of each panel is written.",
    "facet_margins": "Adds panels that sum up all the groups.",
    # coordinates
    "coord_cartesian": "Zooms to a range without removing the data outside it.",
    "coord_flip": "Swaps the x and y axes, for example to draw horizontal bars.",
    "coord_fixed": "Fixes the ratio between the length of one unit of x and one unit of y.",
    "coord_equal": "Makes one unit of x as long as one unit of y.",
    "coord_trans": "Changes the scale of the axes after the values are computed.",
    "coord_lims": "Sets the axis limits and removes the data outside them.",
    # positions
    "position_identity": "Draws each element exactly at its position, with no shifting.",
    "position_stack": "Stacks the elements of a group on top of each other.",
    "position_fill": "Stacks the elements and scales each stack to 100 percent.",
    "position_dodge": "Places the elements of a group side by side.",
    "position_dodge2": "Places the elements side by side with a small space between them.",
    "position_jitter": "Moves the points a little at random so that points on top of each other can be seen.",
    "position_jitterdodge": "Places grouped points side by side and moves them a little at random.",
    "position_nudge": "Moves everything by a fixed amount, for example to keep a label off its point.",
    # legends
    "guides": "Sets the legends of several features of the plot at once.",
    "guide_legend": "Shows the categories as a list of keys.",
    "guide_colorbar": "Shows a number scale as a colour bar.",
    "guide_colourbar": "Shows a number scale as a colour bar (British spelling).",
    "guide_none": "Hides a legend.",
    "guide_nrow": "Sets the number of rows of a legend.",
    "guide_ncol": "Sets the number of columns of a legend.",
    "guide_title": "Sets the title of a legend.",
    "guide_label": "Not available in plotnine: legend labels are set in the legend guide itself.",
    "guide_direction": "Lays a legend out horizontally or vertically.",
    "guide_reverse": "Reverses the order of the keys of a legend.",
}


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
            "wraps": wraps, "engine_help": wrapped_doc(wraps)}


apply()
