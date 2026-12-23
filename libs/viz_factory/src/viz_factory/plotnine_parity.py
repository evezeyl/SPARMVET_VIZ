# engine: python-plotnine (the exact plot components of the objects plotnine has and no other module registers)
"""Plot components that are exactly a plotnine object: the exact twin of a `modif_` component, the plotnine objects that had no
component (D-0212, VIZ-PARITY-30-1) and the other spelling of the names plotnine spells twice (D-0213).

Each is `return p + <plotnine object>(**spec)`: the parameters are read from plotnine (`overlay` of the schema is empty),
and the name is `plotnine_` plus plotnine's own name. The description of a twin is the sentence of its `modif_` neighbour
without the change; where the `modif_` component adds something, the exact one is the way to write plotnine's own call
(D-0091, D-0210). Not registered here: `xlim` and `ylim` (their limits are positional arguments, a recipe passes keywords),
`geom_map` (needs geopandas) and the labellers (a recipe writes their name as a value).

# @deps
# provides: component:plotnine_theme_bw, component:plotnine_scale_colour_manual, component:plotnine_annotation_logticks
# consumes: libs/viz_factory/src/viz_factory/registry.py
# consumed_by: libs/viz_factory/src/viz_factory/__init__.py, libs/viz_factory/src/viz_factory/summaries.py
# doc: .claude/design/viz_rename_impact_2026-11-15.md, .claude/rules/rules_viz_factory.md
# @end_deps
"""
from typing import Any, Dict

from plotnine import (
    annotate,
    annotation_logticks,
    annotation_stripes,
    expand_limits,
    facet_grid,
    geom_bin2d,
    ggtitle,
    guides,
    lims,
    scale_alpha,
    scale_alpha_datetime,
    scale_alpha_ordinal,
    scale_color_datetime,
    scale_color_desaturate,
    scale_color_gray,
    scale_color_grey,
    scale_color_hue,
    scale_color_ordinal,
    scale_colour_brewer,
    scale_colour_cmap,
    scale_colour_cmap_d,
    scale_colour_continuous,
    scale_colour_datetime,
    scale_colour_desaturate,
    scale_colour_discrete,
    scale_colour_distiller,
    scale_colour_gradient,
    scale_colour_gradient2,
    scale_colour_gradientn,
    scale_colour_gray,
    scale_colour_grey,
    scale_colour_hue,
    scale_colour_identity,
    scale_colour_manual,
    scale_colour_ordinal,
    scale_fill_datetime,
    scale_fill_desaturate,
    scale_fill_gray,
    scale_fill_grey,
    scale_fill_hue,
    scale_fill_ordinal,
    scale_size,
    scale_size_area,
    scale_size_datetime,
    scale_size_ordinal,
    scale_size_radius,
    scale_stroke,
    scale_x_continuous,
    scale_y_continuous,
    stat_bin2d,
    stat_identity,
    stat_pointdensity,
    theme,
    theme_538,
    theme_bw,
    theme_classic,
    theme_dark,
    theme_gray,
    theme_grey,
    theme_light,
    theme_linedraw,
    theme_matplotlib,
    theme_minimal,
    theme_seaborn,
    theme_tufte,
    theme_void,
    theme_xkcd,
    watermark,
    xlab,
    ylab,
    ggplot,
)
from viz_factory.registry import REFUSED_PARAMETERS, register_plot_component

SUMMARIES: Dict[str, str] = {
    "plotnine_stat_identity": "Uses the values as they are, with no computation.",
    "plotnine_theme_gray": "The default look: grey background with white grid lines.",
    "plotnine_theme_bw": "A white background with grey grid lines and a black frame.",
    "plotnine_theme_linedraw": "A white background with thin black lines only.",
    "plotnine_theme_light": "A white background with light grey lines.",
    "plotnine_theme_minimal": "A very plain look with no background and light grid lines.",
    "plotnine_theme_classic": "Only the two axes, with no grid lines.",
    "plotnine_theme_void": "No axes, no grid, no background; only the data.",
    "plotnine_theme_dark": "A dark grey background.",
    "plotnine_theme_538": "The look of the FiveThirtyEight website.",
    "plotnine_theme_matplotlib": "The look of the Python library matplotlib.",
    "plotnine_theme_seaborn": "The look of the Python library seaborn.",
    "plotnine_theme_tufte": "A look with the least ink, after Edward Tufte.",
    "plotnine_theme_xkcd": "A hand-drawn look, for informal figures.",
    "plotnine_xlab": "Sets the name of the x axis.",
    "plotnine_ylab": "Sets the name of the y axis.",
    "plotnine_ggtitle": "Sets the title (and an optional subtitle) of the plot.",
    "plotnine_annotate": "Adds one text, rectangle or line at a position you give.",
    "plotnine_scale_x_continuous": "Sets the ticks, labels and limits of a number x axis.",
    "plotnine_scale_y_continuous": "Sets the ticks, labels and limits of a number y axis.",
    "plotnine_scale_alpha": "Sets the transparency by a number (the short form).",
    "plotnine_scale_size": "Sets the size of points by a number (the short form).",
    "plotnine_scale_size_area": "Sets the size of points so that the area, not the width, follows the number.",
    "plotnine_scale_color_hue": "Colours categories with evenly spaced hues (the default).",
    "plotnine_scale_fill_hue": "Fills categories with evenly spaced hues (the default).",
    "plotnine_facet_grid": "Splits the plot into panels in rows and columns, by the values of one or two columns.",
    "plotnine_guides": "Sets the legends of several features of the plot at once.",
    "plotnine_scale_color_datetime": "Colours a date-time column with a continuous colour map (plotnine's own scale_color_datetime).",
    "plotnine_scale_color_ordinal": "Colours an ordered category with a colour map (plotnine's own scale_color_ordinal).",
    "plotnine_scale_color_desaturate": "Colours a number from grey to a colour (plotnine's own scale_color_desaturate).",
    "plotnine_scale_color_gray": "Colours categories with greys (plotnine's own scale_color_gray).",
    "plotnine_scale_color_grey": "Colours categories with greys (grey spelling) (plotnine's own scale_color_grey).",
    "plotnine_scale_colour_datetime": "Colours a date-time column with a continuous colour map (plotnine's own scale_colour_datetime).",
    "plotnine_scale_colour_ordinal": "Colours an ordered category with a colour map (plotnine's own scale_colour_ordinal).",
    "plotnine_scale_colour_desaturate": "Colours a number from grey to a colour (plotnine's own scale_colour_desaturate).",
    "plotnine_scale_colour_gray": "Colours categories with greys (plotnine's own scale_colour_gray).",
    "plotnine_scale_colour_grey": "Colours categories with greys (grey spelling) (plotnine's own scale_colour_grey).",
    "plotnine_scale_fill_datetime": "Colours a date-time column with a continuous colour map (plotnine's own scale_fill_datetime).",
    "plotnine_scale_fill_ordinal": "Colours an ordered category with a colour map (plotnine's own scale_fill_ordinal).",
    "plotnine_scale_fill_desaturate": "Colours a number from grey to a colour (plotnine's own scale_fill_desaturate).",
    "plotnine_scale_fill_gray": "Colours categories with greys (plotnine's own scale_fill_gray).",
    "plotnine_scale_fill_grey": "Colours categories with greys (grey spelling) (plotnine's own scale_fill_grey).",
    "plotnine_scale_alpha_datetime": "Maps a date-time column to the alpha (plotnine's own scale_alpha_datetime).",
    "plotnine_scale_alpha_ordinal": "Maps an ordered category to the alpha (plotnine's own scale_alpha_ordinal).",
    "plotnine_scale_size_datetime": "Maps a date-time column to the size (plotnine's own scale_size_datetime).",
    "plotnine_scale_size_ordinal": "Maps an ordered category to the size (plotnine's own scale_size_ordinal).",
    "plotnine_scale_size_radius": "Maps a number to the radius of the points (plotnine's own scale_size_radius).",
    "plotnine_scale_stroke": "Maps a number to the stroke width (plotnine's own scale_stroke).",
    "plotnine_annotation_logticks": "Draws logarithmic tick marks on the axes.",
    "plotnine_annotation_stripes": "Draws alternating bands behind the plot.",
    "plotnine_expand_limits": "Widens the axes so that they include values that you give.",
    "plotnine_lims": "Sets the limits of several axes at once; values outside are removed.",
    "plotnine_theme": "Changes single settings of the look of the plot.",
    "plotnine_watermark": "Puts an image file over the plot.",
    "plotnine_stat_pointdensity": "Counts the neighbours of each point (the stat of the point-density geom).",
    "plotnine_geom_bin2d": "Counts of points in square cells, coloured by how many points fall in each (spelling geom_bin2d).",
    "plotnine_stat_bin2d": "Counts the points in square cells in two dimensions (spelling stat_bin2d).",
    "plotnine_theme_grey": "The default look: grey background with white grid lines (spelling theme_grey).",
    "plotnine_scale_colour_brewer": "Colours categories with a ColorBrewer palette (spelling scale_colour_brewer).",
    "plotnine_scale_colour_cmap": "Colours points by a number with a named matplotlib colour map (spelling scale_colour_cmap).",
    "plotnine_scale_colour_cmap_d": "Colours categories with a named matplotlib colour map (spelling scale_colour_cmap_d).",
    "plotnine_scale_colour_continuous": "Colours points by a number with the default colours (spelling scale_colour_continuous).",
    "plotnine_scale_colour_discrete": "Colours categories with the default colours (spelling scale_colour_discrete).",
    "plotnine_scale_colour_distiller": "Colours points by a number with a ColorBrewer palette (spelling scale_colour_distiller).",
    "plotnine_scale_colour_gradient": "Colours points from one colour to another by a number (spelling scale_colour_gradient).",
    "plotnine_scale_colour_gradient2": "Colours points by a number with two colours around a middle value (spelling scale_colour_gradient2).",
    "plotnine_scale_colour_gradientn": "Colours points by a number along a list of colours you give (spelling scale_colour_gradientn).",
    "plotnine_scale_colour_hue": "Colours categories with evenly spaced hues (the default) (spelling scale_colour_hue).",
    "plotnine_scale_colour_identity": "Uses the colour names found in a column as they are (spelling scale_colour_identity).",
    "plotnine_scale_colour_manual": "Colours categories with exact colours that you choose (spelling scale_colour_manual).",
}


@register_plot_component("plotnine_annotate", ui_schema={
    "label": "Annotate (free-form layer)",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["annotate", "text", "segment", "rect", "line", "arrow"],
    "wraps": [{"lib": "plotnine", "attr_path": ["annotate"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Add a single annotation geometry (text, rect, segment) at specified coordinates without a data source; use for static annotations like significance brackets.",
    "yaml_example": "layers:\n  - name: plotnine_annotate\n    params:\n      geom: text\n      x: 2020\n      y: 80\n      label: 'n=42'",
})
def plotnine_annotate(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + annotate(**spec)


@register_plot_component("plotnine_annotation_logticks", ui_schema={
    "label": "Log ticks",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["annotation", "log", "ticks"],
    "wraps": [{"lib": "plotnine", "attr_path": ["annotation_logticks"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Draw logarithmic tick marks on the axes; use with a log10 scale. Exactly plotnine's annotation_logticks.",
    "yaml_example": "layers:\n  - name: plotnine_annotation_logticks\n    params:\n      sides: bl",
})
def plotnine_annotation_logticks(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + annotation_logticks(**spec)


@register_plot_component("plotnine_annotation_stripes", ui_schema={
    "label": "Alternating stripes",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["annotation", "stripes", "background"],
    "wraps": [{"lib": "plotnine", "attr_path": ["annotation_stripes"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Draw alternating stripes behind the plot to help reading; exactly plotnine's annotation_stripes.",
    "yaml_example": "layers:\n  - name: plotnine_annotation_stripes\n    params:\n      direction: vertical",
})
def plotnine_annotation_stripes(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + annotation_stripes(**spec)


@register_plot_component("plotnine_expand_limits", ui_schema={
    "label": "Expand the limits",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["scale", "limits", "expand"],
    "wraps": [{"lib": "plotnine", "attr_path": ["expand_limits"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Widen the scale limits so that they include given values, without removing data; exactly plotnine's expand_limits.",
    "yaml_example": "layers:\n  - name: plotnine_expand_limits\n    params:\n      y: [0, 12]",
})
def plotnine_expand_limits(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + expand_limits(**spec)


@register_plot_component("plotnine_facet_grid", ui_schema={
    "label": "Facet grid (2D panels)",
    "category": "facet",
    "context": ["plot"],
    "tags": ["facet", "grid", "panel", "2D", "rows", "cols"],
    "wraps": [{"lib": "plotnine", "attr_path": ["facet_grid"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Arrange panels in a 2D grid defined by row and column variables; use when cross-tabulating two categorical variables.",
    "yaml_example": "layers:\n  - name: plotnine_facet_grid\n    params:\n      rows: Year\n      cols: Country",
})
def plotnine_facet_grid(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + facet_grid(**spec)


@register_plot_component("plotnine_geom_bin2d", ui_schema={
    "label": "2D bin heatmap (geom_bin2d spelling)",
    "category": "correlation",
    "context": ["plot"],
    "tags": ["bin2d", "heatmap", "density", "2d", "count", "correlation"],
    "wraps": [{"lib": "plotnine", "attr_path": ["geom_bin2d"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "2D rectangular binning coloured by count; use to reveal structure in dense scatter plots where individual points overlap. The other spelling of geom_bin_2d; exactly plotnine's geom_bin2d.",
    "yaml_example": "layers:\n  - name: plotnine_geom_bin2d\n    params:\n      bins: 30",
})
def plotnine_geom_bin2d(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + geom_bin2d(**spec)


@register_plot_component("plotnine_ggtitle", ui_schema={
    "label": "Plot title (ggtitle)",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["label", "ggtitle", "title", "subtitle"],
    "wraps": [{"lib": "plotnine", "attr_path": ["ggtitle"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Set the plot title and optional subtitle; a shorthand alternative to labs(title=..., subtitle=...).",
    "yaml_example": "layers:\n  - name: plotnine_ggtitle\n    params:\n      title: AMR prevalence by year",
})
def plotnine_ggtitle(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + ggtitle(**spec)


@register_plot_component("plotnine_guides", ui_schema={
    "label": "Guides container",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "legend", "colorbar", "hide", "none"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guides"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Control the guide (legend) for multiple aesthetics at once; use instead of individual scale guide= params when you need to configure several guides together.",
    "yaml_example": "layers:\n  - name: plotnine_guides\n    params:\n      color: legend\n      fill: colorbar",
})
def plotnine_guides(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + guides(**spec)


@register_plot_component("plotnine_lims", ui_schema={
    "label": "Limits of several scales",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["scale", "limits"],
    "wraps": [{"lib": "plotnine", "attr_path": ["lims"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Set the limits of several scales at once (data outside is removed); exactly plotnine's lims.",
    "yaml_example": "layers:\n  - name: plotnine_lims\n    params:\n      x: [0, 30]",
})
def plotnine_lims(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + lims(**spec)


@register_plot_component("plotnine_scale_alpha", ui_schema={
    "label": "Alpha scale (generic)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "alpha", "opacity", "generic"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_alpha"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Shorthand continuous alpha scale; equivalent to scale_alpha_continuous \u2014 maps a numeric variable to transparency.",
    "yaml_example": "layers:\n  - name: plotnine_scale_alpha",
})
def plotnine_scale_alpha(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_alpha(**spec)


@register_plot_component("plotnine_scale_alpha_datetime", ui_schema={
    "label": "Alpha scale (date-time)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "alpha", "date-time"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_alpha_datetime"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Maps a date-time column to the alpha; exactly plotnine's scale_alpha_datetime.",
    "yaml_example": "layers:\n  - name: plotnine_scale_alpha_datetime",
})
def plotnine_scale_alpha_datetime(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_alpha_datetime(**spec)


@register_plot_component("plotnine_scale_alpha_ordinal", ui_schema={
    "label": "Alpha scale (ordinal)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "alpha", "ordinal"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_alpha_ordinal"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Maps an ordered category to the alpha; exactly plotnine's scale_alpha_ordinal.",
    "yaml_example": "layers:\n  - name: plotnine_scale_alpha_ordinal",
})
def plotnine_scale_alpha_ordinal(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_alpha_ordinal(**spec)


@register_plot_component("plotnine_scale_color_datetime", ui_schema={
    "label": "Color scale (date-time)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "date-time"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_color_datetime"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours a date-time column with a continuous colour map; exactly plotnine's scale_color_datetime.",
    "yaml_example": "layers:\n  - name: plotnine_scale_color_datetime",
})
def plotnine_scale_color_datetime(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_color_datetime(**spec)


@register_plot_component("plotnine_scale_color_desaturate", ui_schema={
    "label": "Color scale (desaturate)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "desaturate"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_color_desaturate"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours a number from grey to a colour; exactly plotnine's scale_color_desaturate.",
    "yaml_example": "layers:\n  - name: plotnine_scale_color_desaturate\n    params:\n      color: red",
})
def plotnine_scale_color_desaturate(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_color_desaturate(**spec)


@register_plot_component("plotnine_scale_color_gray", ui_schema={
    "label": "Color scale (gray)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "gray"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_color_gray"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours categories with greys; exactly plotnine's scale_color_gray.",
    "yaml_example": "layers:\n  - name: plotnine_scale_color_gray\n    params:\n      start: 0.2",
})
def plotnine_scale_color_gray(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_color_gray(**spec)


@register_plot_component("plotnine_scale_color_grey", ui_schema={
    "label": "Color scale (grey)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "grey"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_color_grey"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours categories with greys (grey spelling); exactly plotnine's scale_color_grey.",
    "yaml_example": "layers:\n  - name: plotnine_scale_color_grey\n    params:\n      start: 0.2",
})
def plotnine_scale_color_grey(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_color_grey(**spec)


@register_plot_component("plotnine_scale_color_hue", ui_schema={
    "label": "Color hue (default discrete colour)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "hue", "discrete", "categorical"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_color_hue"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Evenly-spaced hues from the HCL colour wheel for discrete colour; the plotnine default discrete colour scale \u2014 use scale_color_viridis_d for accessibility.",
    "yaml_example": "layers:\n  - name: plotnine_scale_color_hue",
})
def plotnine_scale_color_hue(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_color_hue(**spec)


@register_plot_component("plotnine_scale_color_ordinal", ui_schema={
    "label": "Color scale (ordinal)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "ordinal"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_color_ordinal"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours an ordered category with a colour map; exactly plotnine's scale_color_ordinal.",
    "yaml_example": "layers:\n  - name: plotnine_scale_color_ordinal",
})
def plotnine_scale_color_ordinal(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_color_ordinal(**spec)


@register_plot_component("plotnine_scale_colour_brewer", ui_schema={
    "label": "Color brewer (discrete RColorBrewer) (scale_colour_brewer spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "brewer", "discrete", "qualitative"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_brewer"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Map a discrete colour variable to an RColorBrewer palette; a practical choice for categorical data when a named palette name is sufficient. The other spelling of scale_color_brewer; exactly plotnine's scale_colour_brewer.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_brewer\n    params:\n      palette: Set1\n      type: qual",
})
def plotnine_scale_colour_brewer(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_brewer(**spec)


@register_plot_component("plotnine_scale_colour_cmap", ui_schema={
    "label": "Color matplotlib colormap (continuous) (scale_colour_cmap spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "cmap", "matplotlib", "continuous"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_cmap"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Map a continuous colour variable using a matplotlib colormap by name; use when the colourmap name is already known from Python/matplotlib conventions. The other spelling of scale_color_cmap; exactly plotnine's scale_colour_cmap.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_cmap\n    params:\n      cmap_name: viridis",
})
def plotnine_scale_colour_cmap(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_cmap(**spec)


@register_plot_component("plotnine_scale_colour_cmap_d", ui_schema={
    "label": "Color matplotlib colormap (discrete) (scale_colour_cmap_d spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "cmap", "matplotlib", "discrete"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_cmap_d"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Map a discrete colour variable to a matplotlib colormap; use when the colormap name is from matplotlib and the variable is categorical. The other spelling of scale_color_cmap_d; exactly plotnine's scale_colour_cmap_d.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_cmap_d\n    params:\n      cmap_name: tab10",
})
def plotnine_scale_colour_cmap_d(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_cmap_d(**spec)


@register_plot_component("plotnine_scale_colour_continuous", ui_schema={
    "label": "Color continuous (default continuous colour) (scale_colour_continuous spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "continuous", "generic"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_continuous"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Generic continuous colour scale dispatcher; delegates to the default continuous scale \u2014 rarely needed directly unless resetting a previously set scale. The other spelling of scale_color_continuous; exactly plotnine's scale_colour_continuous.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_continuous",
})
def plotnine_scale_colour_continuous(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_continuous(**spec)


@register_plot_component("plotnine_scale_colour_datetime", ui_schema={
    "label": "Colour scale (date-time)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "colour", "date-time"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_datetime"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours a date-time column with a continuous colour map; exactly plotnine's scale_colour_datetime.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_datetime",
})
def plotnine_scale_colour_datetime(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_datetime(**spec)


@register_plot_component("plotnine_scale_colour_desaturate", ui_schema={
    "label": "Colour scale (desaturate)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "colour", "desaturate"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_desaturate"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours a number from grey to a colour; exactly plotnine's scale_colour_desaturate.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_desaturate\n    params:\n      color: red",
})
def plotnine_scale_colour_desaturate(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_desaturate(**spec)


@register_plot_component("plotnine_scale_colour_discrete", ui_schema={
    "label": "Color scale (discrete default) (scale_colour_discrete spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "discrete", "categorical"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_discrete"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Default discrete colour scale; use when you want plotnine to choose colours automatically for a categorical variable without specifying a palette. The other spelling of scale_color_discrete; exactly plotnine's scale_colour_discrete.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_discrete",
})
def plotnine_scale_colour_discrete(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_discrete(**spec)


@register_plot_component("plotnine_scale_colour_distiller", ui_schema={
    "label": "Color distiller (RColorBrewer continuous) (scale_colour_distiller spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "distiller", "brewer", "continuous"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_distiller"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Map a continuous colour variable using an RColorBrewer palette; use for sequential or diverging continuous data when a named palette name is sufficient. The other spelling of scale_color_distiller; exactly plotnine's scale_colour_distiller.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_distiller\n    params:\n      palette: Blues",
})
def plotnine_scale_colour_distiller(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_distiller(**spec)


@register_plot_component("plotnine_scale_colour_gradient", ui_schema={
    "label": "Color gradient (2-stop continuous) (scale_colour_gradient spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "gradient", "continuous", "sequential"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_gradient"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Map a continuous variable to a 2-colour gradient; the simplest continuous colour scale \u2014 use scale_color_viridis_c for perceptual uniformity. The other spelling of scale_color_gradient; exactly plotnine's scale_colour_gradient.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_gradient\n    params:\n      low: '#132B43'\n      high: '#56B1F7'",
})
def plotnine_scale_colour_gradient(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_gradient(**spec)


@register_plot_component("plotnine_scale_colour_gradient2", ui_schema={
    "label": "Color gradient2 (diverging 3-stop) (scale_colour_gradient2 spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "gradient", "diverging", "midpoint", "continuous"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_gradient2"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Diverging 2-stop gradient with a midpoint; use when the variable has a meaningful centre (e.g. z-scores, log fold-change). The other spelling of scale_color_gradient2; exactly plotnine's scale_colour_gradient2.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_gradient2\n    params:\n      low: blue\n      mid: white\n      high: red\n      midpoint: 0",
})
def plotnine_scale_colour_gradient2(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_gradient2(**spec)


@register_plot_component("plotnine_scale_colour_gradientn", ui_schema={
    "label": "Color gradientn (multi-stop continuous) (scale_colour_gradientn spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "gradient", "multi-stop", "continuous"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_gradientn"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Map a continuous variable to an n-colour gradient; use for custom multi-stop palettes (e.g. temperature maps, clinical risk scores). The other spelling of scale_color_gradientn; exactly plotnine's scale_colour_gradientn.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_gradientn\n    params:\n      colors: [blue, white, red]",
})
def plotnine_scale_colour_gradientn(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_gradientn(**spec)


@register_plot_component("plotnine_scale_colour_gray", ui_schema={
    "label": "Colour scale (gray)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "colour", "gray"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_gray"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours categories with greys; exactly plotnine's scale_colour_gray.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_gray\n    params:\n      start: 0.2",
})
def plotnine_scale_colour_gray(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_gray(**spec)


@register_plot_component("plotnine_scale_colour_grey", ui_schema={
    "label": "Colour scale (grey)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "colour", "grey"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_grey"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours categories with greys (grey spelling); exactly plotnine's scale_colour_grey.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_grey\n    params:\n      start: 0.2",
})
def plotnine_scale_colour_grey(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_grey(**spec)


@register_plot_component("plotnine_scale_colour_hue", ui_schema={
    "label": "Color hue (default discrete colour) (scale_colour_hue spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "hue", "discrete", "categorical"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_hue"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Evenly-spaced hues from the HCL colour wheel for discrete colour; the plotnine default discrete colour scale \u2014 use scale_color_viridis_d for accessibility. The other spelling of scale_color_hue; exactly plotnine's scale_colour_hue.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_hue",
})
def plotnine_scale_colour_hue(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_hue(**spec)


@register_plot_component("plotnine_scale_colour_identity", ui_schema={
    "label": "Color identity (use raw values as colours) (scale_colour_identity spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "identity", "raw"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_identity"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Use literal colour values from a data column as colours; the data column must already contain valid colour strings (hex or named). The other spelling of scale_color_identity; exactly plotnine's scale_colour_identity.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_identity",
})
def plotnine_scale_colour_identity(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_identity(**spec)


@register_plot_component("plotnine_scale_colour_manual", ui_schema={
    "label": "Color manual (explicit palette) (scale_colour_manual spelling)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "color", "manual", "custom", "palette"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_manual"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Map a discrete colour variable to exact hex values; use when brand colours or institution-specific palettes must be applied precisely. The other spelling of scale_color_manual; exactly plotnine's scale_colour_manual.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_manual\n    params:\n      values: ['#345beb', '#10a395', '#ffc107']",
})
def plotnine_scale_colour_manual(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_manual(**spec)


@register_plot_component("plotnine_scale_colour_ordinal", ui_schema={
    "label": "Colour scale (ordinal)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "colour", "ordinal"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_colour_ordinal"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours an ordered category with a colour map; exactly plotnine's scale_colour_ordinal.",
    "yaml_example": "layers:\n  - name: plotnine_scale_colour_ordinal",
})
def plotnine_scale_colour_ordinal(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_colour_ordinal(**spec)


@register_plot_component("plotnine_scale_fill_datetime", ui_schema={
    "label": "Fill scale (date-time)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "fill", "date-time"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_fill_datetime"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours a date-time column with a continuous colour map; exactly plotnine's scale_fill_datetime.",
    "yaml_example": "layers:\n  - name: plotnine_scale_fill_datetime",
})
def plotnine_scale_fill_datetime(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_fill_datetime(**spec)


@register_plot_component("plotnine_scale_fill_desaturate", ui_schema={
    "label": "Fill scale (desaturate)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "fill", "desaturate"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_fill_desaturate"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours a number from grey to a colour; exactly plotnine's scale_fill_desaturate.",
    "yaml_example": "layers:\n  - name: plotnine_scale_fill_desaturate\n    params:\n      color: red",
})
def plotnine_scale_fill_desaturate(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_fill_desaturate(**spec)


@register_plot_component("plotnine_scale_fill_gray", ui_schema={
    "label": "Fill scale (gray)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "fill", "gray"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_fill_gray"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours categories with greys; exactly plotnine's scale_fill_gray.",
    "yaml_example": "layers:\n  - name: plotnine_scale_fill_gray\n    params:\n      start: 0.2",
})
def plotnine_scale_fill_gray(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_fill_gray(**spec)


@register_plot_component("plotnine_scale_fill_grey", ui_schema={
    "label": "Fill scale (grey)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "fill", "grey"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_fill_grey"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours categories with greys (grey spelling); exactly plotnine's scale_fill_grey.",
    "yaml_example": "layers:\n  - name: plotnine_scale_fill_grey\n    params:\n      start: 0.2",
})
def plotnine_scale_fill_grey(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_fill_grey(**spec)


@register_plot_component("plotnine_scale_fill_hue", ui_schema={
    "label": "Fill hue (default discrete fill)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "fill", "hue", "discrete", "categorical"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_fill_hue"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Evenly-spaced hues for discrete fill; the plotnine default \u2014 use scale_fill_viridis_d instead when accessibility matters.",
    "yaml_example": "layers:\n  - name: plotnine_scale_fill_hue",
})
def plotnine_scale_fill_hue(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_fill_hue(**spec)


@register_plot_component("plotnine_scale_fill_ordinal", ui_schema={
    "label": "Fill scale (ordinal)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "fill", "ordinal"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_fill_ordinal"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Colours an ordered category with a colour map; exactly plotnine's scale_fill_ordinal.",
    "yaml_example": "layers:\n  - name: plotnine_scale_fill_ordinal",
})
def plotnine_scale_fill_ordinal(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_fill_ordinal(**spec)


@register_plot_component("plotnine_scale_size", ui_schema={
    "label": "Size scale (generic)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "size", "generic", "bubble"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_size"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Shorthand continuous size scale; equivalent to scale_size_continuous \u2014 maps a numeric variable to point size.",
    "yaml_example": "layers:\n  - name: plotnine_scale_size",
})
def plotnine_scale_size(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_size(**spec)


@register_plot_component("plotnine_scale_size_area", ui_schema={
    "label": "Size area (area-proportional bubble sizes)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "size", "area", "bubble", "proportional"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_size_area"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Map a continuous variable to point area (not radius); use for bubble charts where area proportional to value is the perceptually correct encoding.",
    "yaml_example": "layers:\n  - name: plotnine_scale_size_area",
})
def plotnine_scale_size_area(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_size_area(**spec)


@register_plot_component("plotnine_scale_size_datetime", ui_schema={
    "label": "Size scale (date-time)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "size", "date-time"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_size_datetime"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Maps a date-time column to the size; exactly plotnine's scale_size_datetime.",
    "yaml_example": "layers:\n  - name: plotnine_scale_size_datetime",
})
def plotnine_scale_size_datetime(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_size_datetime(**spec)


@register_plot_component("plotnine_scale_size_ordinal", ui_schema={
    "label": "Size scale (ordinal)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "size", "ordinal"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_size_ordinal"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Maps an ordered category to the size; exactly plotnine's scale_size_ordinal.",
    "yaml_example": "layers:\n  - name: plotnine_scale_size_ordinal",
})
def plotnine_scale_size_ordinal(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_size_ordinal(**spec)


@register_plot_component("plotnine_scale_size_radius", ui_schema={
    "label": "Size scale (radius)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "size", "radius"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_size_radius"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Maps a number to the radius of the points; exactly plotnine's scale_size_radius.",
    "yaml_example": "layers:\n  - name: plotnine_scale_size_radius",
})
def plotnine_scale_size_radius(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_size_radius(**spec)


@register_plot_component("plotnine_scale_stroke", ui_schema={
    "label": "Stroke scale (continuous)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "stroke", "continuous"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_stroke"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Maps a number to the stroke width; exactly plotnine's scale_stroke.",
    "yaml_example": "layers:\n  - name: plotnine_scale_stroke",
})
def plotnine_scale_stroke(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_stroke(**spec)


@register_plot_component("plotnine_scale_x_continuous", ui_schema={
    "label": "X axis (continuous)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "x", "continuous", "axis", "numeric"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_x_continuous"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Control x-axis breaks, labels, limits, and expand for continuous numeric variables; use to customise tick spacing or suppress auto-expansion.",
    "yaml_example": "layers:\n  - name: plotnine_scale_x_continuous\n    params:\n      breaks: [0, 25, 50, 75, 100]",
})
def plotnine_scale_x_continuous(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_x_continuous(**spec)


@register_plot_component("plotnine_scale_y_continuous", ui_schema={
    "label": "Y axis (continuous)",
    "category": "scale",
    "context": ["plot"],
    "tags": ["scale", "y", "continuous", "axis", "numeric"],
    "wraps": [{"lib": "plotnine", "attr_path": ["scale_y_continuous"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Control y-axis breaks, labels, limits, and expand for continuous numeric variables; use to set a fixed y range or custom tick marks.",
    "yaml_example": "layers:\n  - name: plotnine_scale_y_continuous\n    params:\n      limits: [0, 100]",
})
def plotnine_scale_y_continuous(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + scale_y_continuous(**spec)


@register_plot_component("plotnine_stat_bin2d", ui_schema={
    "label": "Stat: 2D binning (stat_bin2d spelling)",
    "category": "correlation",
    "context": ["plot"],
    "tags": ["stat", "bin2d", "heatmap", "density", "2d", "count"],
    "wraps": [{"lib": "plotnine", "attr_path": ["stat_bin2d"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "2D rectangular binning computing count per bin; the default stat for geom_bin_2d \u2014 use to change binwidth or resolution. The other spelling of stat_bin_2d; exactly plotnine's stat_bin2d.",
    "yaml_example": "layers:\n  - name: plotnine_stat_bin2d\n    params:\n      bins: 20",
})
def plotnine_stat_bin2d(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + stat_bin2d(**spec)


@register_plot_component("plotnine_stat_identity", ui_schema={
    "label": "Stat: identity (passthrough)",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["stat", "identity", "passthrough", "utility"],
    "wraps": [{"lib": "plotnine", "attr_path": ["stat_identity"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Pass data through unchanged (no statistical transformation); the default stat for most geoms \u2014 specify explicitly only when overriding another stat.",
    "yaml_example": "layers:\n  - name: plotnine_stat_identity",
})
def plotnine_stat_identity(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + stat_identity(**spec)


@register_plot_component("plotnine_stat_pointdensity", ui_schema={
    "label": "Stat: point density",
    "category": "correlation",
    "context": ["plot"],
    "tags": ["stat", "density", "points"],
    "wraps": [{"lib": "plotnine", "attr_path": ["stat_pointdensity"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Compute the density of the neighbours around each point; the stat of geom_pointdensity. Exactly plotnine's stat_pointdensity.",
    "yaml_example": "layers:\n  - name: plotnine_stat_pointdensity",
})
def plotnine_stat_pointdensity(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + stat_pointdensity(**spec)


@register_plot_component("plotnine_theme", ui_schema={
    "label": "Theme settings",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "settings"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Change single theme settings of the plot; exactly plotnine's theme. A recipe writes the element settings as typed values (see step_theme_custom).",
    "yaml_example": "layers:\n  - name: plotnine_theme\n    params:\n      legend_position: bottom",
})
def plotnine_theme(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme(**spec)


@register_plot_component("plotnine_theme_538", ui_schema={
    "label": "Theme FiveThirtyEight (538)",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "538", "fivethirtyeight", "news", "editorial"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_538"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "FiveThirtyEight-style theme with soft gridlines and custom fonts; use for editorial data journalism aesthetics.",
    "yaml_example": "layers:\n  - name: plotnine_theme_538",
})
def plotnine_theme_538(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_538(**spec)


@register_plot_component("plotnine_theme_bw", ui_schema={
    "label": "Theme black & white",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "bw", "black", "white", "clean"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_bw"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Black-and-white theme with white background and dark gridlines; a good default for publications and reports.",
    "yaml_example": "layers:\n  - name: plotnine_theme_bw",
})
def plotnine_theme_bw(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_bw(**spec)


@register_plot_component("plotnine_theme_classic", ui_schema={
    "label": "Theme classic (axes only)",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "classic", "axes", "no-grid", "publication"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_classic"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Classic axes-only theme (no gridlines, no panel border background); the standard for journal figures in many life-science journals.",
    "yaml_example": "layers:\n  - name: plotnine_theme_classic",
})
def plotnine_theme_classic(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_classic(**spec)


@register_plot_component("plotnine_theme_dark", ui_schema={
    "label": "Theme dark",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "dark", "night", "dark-background"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_dark"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Dark grey panel background; use for screen display when a dark UI background makes a dark plot less jarring.",
    "yaml_example": "layers:\n  - name: plotnine_theme_dark",
})
def plotnine_theme_dark(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_dark(**spec)


@register_plot_component("plotnine_theme_gray", ui_schema={
    "label": "Theme gray (ggplot2 default)",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "gray", "grey", "ggplot2", "default"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_gray"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "ggplot2 default theme with grey panel background and white gridlines; familiar to R users but less clean than theme_bw for publications.",
    "yaml_example": "layers:\n  - name: plotnine_theme_gray",
})
def plotnine_theme_gray(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_gray(**spec)


@register_plot_component("plotnine_theme_grey", ui_schema={
    "label": "Theme gray (ggplot2 default) (theme_grey spelling)",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "gray", "grey", "ggplot2", "default"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_grey"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "ggplot2 default theme with grey panel background and white gridlines; familiar to R users but less clean than theme_bw for publications. The other spelling of theme_gray; exactly plotnine's theme_grey.",
    "yaml_example": "layers:\n  - name: plotnine_theme_grey",
})
def plotnine_theme_grey(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_grey(**spec)


@register_plot_component("plotnine_theme_light", ui_schema={
    "label": "Theme light",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "light", "clean", "minimal"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_light"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Light grey axes and gridlines on white background; a clean default that is lighter than theme_bw \u2014 use for dashboard or web output.",
    "yaml_example": "layers:\n  - name: plotnine_theme_light",
})
def plotnine_theme_light(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_light(**spec)


@register_plot_component("plotnine_theme_linedraw", ui_schema={
    "label": "Theme linedraw",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "linedraw", "black", "lines"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_linedraw"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Theme with white background and black lines/ticks only; the cleanest monochrome option for print output.",
    "yaml_example": "layers:\n  - name: plotnine_theme_linedraw",
})
def plotnine_theme_linedraw(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_linedraw(**spec)


@register_plot_component("plotnine_theme_matplotlib", ui_schema={
    "label": "Theme matplotlib (default)",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "matplotlib", "python", "default"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_matplotlib"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "not_exposed": {name: f"{why}; {instead}" for name, (why, instead) in REFUSED_PARAMETERS["plotnine_theme_matplotlib"].items()},
    "description": "Matplotlib default theme; use when visual consistency with Python matplotlib output is needed.",
    "yaml_example": "layers:\n  - name: plotnine_theme_matplotlib",
})
def plotnine_theme_matplotlib(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_matplotlib(**spec)


@register_plot_component("plotnine_theme_minimal", ui_schema={
    "label": "Theme minimal",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "minimal", "clean", "no-background"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_minimal"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Minimal theme with no background annotations; maximises data-ink ratio \u2014 use for clean figures in manuscripts.",
    "yaml_example": "layers:\n  - name: plotnine_theme_minimal",
})
def plotnine_theme_minimal(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_minimal(**spec)


@register_plot_component("plotnine_theme_seaborn", ui_schema={
    "label": "Theme seaborn",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "seaborn", "stats", "sns"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_seaborn"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Seaborn-style theme with whitegrid aesthetic; use when visual consistency with seaborn output is needed.",
    "yaml_example": "layers:\n  - name: plotnine_theme_seaborn",
})
def plotnine_theme_seaborn(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_seaborn(**spec)


@register_plot_component("plotnine_theme_tufte", ui_schema={
    "label": "Theme Tufte (minimalist data-ink)",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "tufte", "minimalist", "data-ink", "publication"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_tufte"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Edward Tufte's minimalist theme with no gridlines and axis spines removed; use for highly data-dense tables-as-charts.",
    "yaml_example": "layers:\n  - name: plotnine_theme_tufte",
})
def plotnine_theme_tufte(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_tufte(**spec)


@register_plot_component("plotnine_theme_void", ui_schema={
    "label": "Theme void (no axes, no grid)",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "void", "blank", "empty", "map"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_void"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Empty theme with no axes or background; use for network plots, map layers, or any visualisation that supplies its own spatial context.",
    "yaml_example": "layers:\n  - name: plotnine_theme_void",
})
def plotnine_theme_void(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_void(**spec)


@register_plot_component("plotnine_theme_xkcd", ui_schema={
    "label": "Theme xkcd (hand-drawn style)",
    "category": "theme",
    "context": ["plot"],
    "tags": ["theme", "xkcd", "comic", "hand-drawn", "fun"],
    "wraps": [{"lib": "plotnine", "attr_path": ["theme_xkcd"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "xkcd webcomic-style hand-drawn theme; use for informal or illustrative figures only \u2014 not for scientific publications.",
    "yaml_example": "layers:\n  - name: plotnine_theme_xkcd",
})
def plotnine_theme_xkcd(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + theme_xkcd(**spec)


@register_plot_component("plotnine_watermark", ui_schema={
    "label": "Watermark image",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["annotation", "image", "watermark"],
    "wraps": [{"lib": "plotnine", "attr_path": ["watermark"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Draw an image file over the plot; exactly plotnine's watermark (the file is named by `filename`).",
    "yaml_example": "layers:\n  - name: plotnine_watermark\n    params:\n      filename: assets/gallery_data/bar_simple/preview_thumb.png",
})
def plotnine_watermark(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + watermark(**spec)


@register_plot_component("plotnine_xlab", ui_schema={
    "label": "X-axis label",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["label", "xlab", "axis", "x", "title"],
    "wraps": [{"lib": "plotnine", "attr_path": ["xlab"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Set the x-axis label; a shorthand alternative to using labs with an x= parameter.",
    "yaml_example": "layers:\n  - name: plotnine_xlab\n    params:\n      label: Year of isolation",
})
def plotnine_xlab(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + xlab(**spec)


@register_plot_component("plotnine_ylab", ui_schema={
    "label": "Y-axis label",
    "category": "annotation",
    "context": ["plot"],
    "tags": ["label", "ylab", "axis", "y", "title"],
    "wraps": [{"lib": "plotnine", "attr_path": ["ylab"]}],
    "plotnine": "exact",
    "allow_extra_params": True,
    "overlay": {},
    "description": "Set the y-axis label; a shorthand alternative to using labs with a y= parameter.",
    "yaml_example": "layers:\n  - name: plotnine_ylab\n    params:\n      label: Number of isolates",
})
def plotnine_ylab(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    return p + ylab(**spec)
