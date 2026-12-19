# engine: python-plotnine (the plot components of the coord family, wrapping plotnine)
from typing import Dict, Any

# @deps
# provides: component:coord_cartesian, component:coord_flip, component:coord_fixed, component:coord_equal, component:coord_trans, component:coord_lims
# consumed_by: any YAML plot spec using these component names, libs/viz_factory/src/viz_factory/viz_factory.py (via registry)
# doc: .claude/rules/rules_viz_factory.md
# @end_deps

from plotnine import (
    coord_cartesian, coord_flip, coord_fixed,
    coord_trans, coord_equal, ggplot
)
from viz_factory.registry import register_plot_component


@register_plot_component("plotnine_coord_cartesian", renamed_from="coord_cartesian", ui_schema={
    "label": "Cartesian coordinates",
    "category": "coord",
    "context": ["plot"],
    "tags": ["coord", "cartesian", "zoom", "limits", "xlim", "ylim"],
    "wraps": [{"lib": "plotnine", "attr_path": ["coord_cartesian"]}],
    "plotnine": "exact",
    "allow_extra_params": False,
    "overlay": {
        "xlim": {"widget": "string", "label": "X limits as [min, max] (e.g. [0, 100])"},
        "ylim": {"widget": "string", "label": "Y limits as [min, max]"},
        "expand": {"widget": "bool", "label": "Add padding around data"},
    },
    "description": "Set axis limits without dropping out-of-range data points; prefer over scale limits when zooming in without removing outliers.",
    "yaml_example": "layers:\n  - name: plotnine_coord_cartesian\n    params:\n      xlim: [0, 100]",
})
def handle_coord_cartesian(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Standard Cartesian coordinate system."""
    return p + coord_cartesian(**spec)


@register_plot_component("plotnine_coord_flip", renamed_from="coord_flip", ui_schema={
    "label": "Flip coordinates (x ↔ y)",
    "category": "coord",
    "context": ["plot"],
    "tags": ["coord", "flip", "horizontal", "rotate", "bar"],
    "wraps": [{"lib": "plotnine", "attr_path": ["coord_flip"]}],
    "plotnine": "exact",
    "allow_extra_params": False,
    "overlay": {},
    "description": "Swap x and y axes; use for horizontal bar charts or when x-axis labels are long and overlap vertically.",
    "yaml_example": "layers:\n  - name: plotnine_coord_flip",
})
def handle_coord_flip(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Flipped Cartesian coordinates (x becomes y)."""
    return p + coord_flip(**spec)


@register_plot_component("plotnine_coord_fixed", renamed_from="coord_fixed", ui_schema={
    "label": "Fixed aspect ratio",
    "category": "coord",
    "context": ["plot"],
    "tags": ["coord", "fixed", "aspect", "ratio", "square"],
    "wraps": [{"lib": "plotnine", "attr_path": ["coord_fixed"]}],
    "plotnine": "exact",
    "allow_extra_params": False,
    "overlay": {
        "ratio": {"widget": "number", "label": "Aspect ratio (y/x units)"},
        "xlim": {"widget": "string", "label": "X limits as [min, max]"},
        "ylim": {"widget": "string", "label": "Y limits as [min, max]"},
    },
    "description": "Force a fixed aspect ratio between x and y units; use for scatter plots where equal-unit scaling matters (e.g. geographic or spatial data).",
    "yaml_example": "layers:\n  - name: plotnine_coord_fixed\n    params:\n      ratio: 1",
})
def handle_coord_fixed(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Cartesian coordinates with fixed aspect ratio."""
    return p + coord_fixed(**spec)


@register_plot_component("plotnine_coord_equal", renamed_from="coord_equal", ui_schema={
    "label": "Equal aspect ratio (1:1)",
    "category": "coord",
    "context": ["plot"],
    "tags": ["coord", "equal", "1:1", "square", "aspect"],
    "wraps": [{"lib": "plotnine", "attr_path": ["coord_equal"]}],
    "plotnine": "exact",
    "allow_extra_params": False,
    "overlay": {
        "xlim": {"widget": "string", "label": "X limits as [min, max]"},
        "ylim": {"widget": "string", "label": "Y limits as [min, max]"},
    },
    "description": "Enforce 1:1 aspect ratio (equivalent to coord_fixed with ratio=1); use when x and y share the same unit scale.",
    "yaml_example": "layers:\n  - name: plotnine_coord_equal",
})
def handle_coord_equal(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Shortcut for fixed coordinates with 1:1 ratio."""
    return p + coord_equal(**spec)


@register_plot_component("plotnine_coord_trans", renamed_from="coord_trans", ui_schema={
    "label": "Transformed coordinates",
    "category": "coord",
    "context": ["plot"],
    "tags": ["coord", "transform", "log", "sqrt", "axis"],
    "wraps": [{"lib": "plotnine", "attr_path": ["coord_trans"]}],
    "plotnine": "exact",
    "allow_extra_params": False,
    "overlay": {
        "x": {"widget": "string", "label": "X transformation (e.g. 'log10', 'sqrt')"},
        "y": {"widget": "string", "label": "Y transformation"},
        "xlim": {"widget": "string", "label": "X limits as [min, max]"},
        "ylim": {"widget": "string", "label": "Y limits as [min, max]"},
    },
    "description": "Apply a non-linear transformation to x or y after statistics are computed; unlike log scales, this preserves the geometry but changes axis spacing.",
    "yaml_example": "layers:\n  - name: plotnine_coord_trans\n    params:\n      x: log10",
})
def handle_coord_trans(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Transformed Cartesian coordinates."""
    return p + coord_trans(**spec)


@register_plot_component("step_coord_lims", renamed_from="coord_lims", ui_schema={
    "label": "Coordinate limits (zoom, no data removed)",
    "category": "coord",
    "context": ["plot"],
    "tags": ["coord", "limits", "zoom", "xlim", "ylim"],
    "wraps": [{"lib": "plotnine", "attr_path": ["coord_cartesian"]}],
    "plotnine": "own",
    "allow_extra_params": False,
    "params": {
        "xlim": {"widget": "string", "label": "X limits as [min, max] (zoom: data outside is kept, only the view is cut)", "required": False},
        "ylim": {"widget": "string", "label": "Y limits as [min, max]", "required": False},
    },
    "description": "Set the axis limits by zooming the view: data outside the range is NOT removed and still counts in statistics and fitted lines (use a scale limit to remove data). Not in plotnine: the same call as coord_cartesian under another name.",
    "yaml_example": "layers:\n  - name: step_coord_lims\n    params:\n      xlim: [0, 100]",
})
def handle_coord_lims(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """
    Coordinate-level limits: zoom the view only. Data outside the range is kept (unlike
    scale_x_continuous(limits=...), which removes it before statistics).
    """
    # coord_cartesian cuts the view and removes no data
    return p + coord_cartesian(**spec)
