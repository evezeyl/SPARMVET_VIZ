# engine: python-plotnine (the plot components of the guide family, wrapping plotnine)
from dataclasses import fields
from typing import Dict, Any, Optional

# @deps
# provides: component:guides, component:guide_legend, component:guide_colorbar, component:guide_colourbar, component:guide_none, component:guide_nrow, component:guide_ncol, component:guide_title, component:guide_label, component:guide_direction, component:guide_reverse
# consumed_by: any YAML plot spec using these component names, libs/viz_factory/src/viz_factory/viz_factory.py (via registry)
# doc: .claude/rules/rules_viz_factory.md
# @end_deps

from plotnine import (
    guides, guide_legend, guide_colorbar,
    ggplot
)
from viz_factory.errors import CannotAct
from viz_factory.registry import register_plot_component

# plotnine keeps one guide per aesthetic and a new one replaces it, which would drop the settings written before. The settings
# written for an aesthetic are kept on its guide and given to the next one, so they are all in the figure whatever their order.
_WRITTEN = "_sparmvet_written"   # settings written so far
_KIND = "_sparmvet_kind"         # "legend" or "colorbar" when a layer says which, else None
_CLASSES = {"legend": guide_legend, "colorbar": guide_colorbar}
_KIND_NAMES = {"legend": "legend", "colorbar": "colorbar", "colourbar": "colorbar"}
_KIND_WORDS = {"legend": "a legend", "colorbar": "a colour bar"}


def _settings_of(kind: str) -> set:
    return {f.name for f in fields(_CLASSES[kind]) if f.init}


def _set_guide(p: ggplot, mapping: str, kind: Optional[str], settings: Dict[str, Any]) -> ggplot:
    """Set `settings` on the guide of the aesthetic `mapping`, keeping what was written for it before.

    `kind` is the kind of guide the layer asks for, None for a setting that both kinds or the legend have. A later value of the
    same setting wins, and so does a later kind; a setting the resulting guide does not have is refused.
    """
    aesthetic = "color" if mapping == "colour" else mapping
    old = getattr(p.guides, aesthetic, None)
    if isinstance(old, str):
        kind = kind or _KIND_NAMES.get(old)
    written = {**getattr(old, _WRITTEN, {}), **settings}
    kind = kind or getattr(old, _KIND, None)
    drawn = kind or "legend"
    other = "legend" if drawn == "colorbar" else "colorbar"
    lost = sorted(name for name in written if name not in _settings_of(drawn) and name in _settings_of(other))
    if lost:
        raise CannotAct(f"{', '.join(lost)}: not a setting of {_KIND_WORDS[drawn]}, and {aesthetic} is given {_KIND_WORDS[drawn]}",
                        f"remove {', '.join(lost)}, or remove the layer that makes the guide of {aesthetic} {_KIND_WORDS[drawn]}")
    guide = _CLASSES[drawn](**written)
    setattr(guide, _WRITTEN, written)
    setattr(guide, _KIND, kind)
    return p + guides(**{aesthetic: guide})


@register_plot_component("modif_guides", renamed_from="guides", ui_schema={
    "label": "Guides container",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "legend", "colorbar", "hide", "none"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guides"]}],
    "plotnine": "modified",
    "allow_extra_params": True,
    "params": {
        "color": {"widget": "enum", "label": "Color guide", "required": False,
                  "options": ["legend", "colorbar", "none"]},
        "fill": {"widget": "enum", "label": "Fill guide", "required": False,
                 "options": ["legend", "colorbar", "none"]},
        "shape": {"widget": "enum", "label": "Shape guide", "required": False,
                  "options": ["legend", "none"]},
        "size": {"widget": "enum", "label": "Size guide", "required": False,
                 "options": ["legend", "none"]},
        "linetype": {"widget": "enum", "label": "Linetype guide", "required": False,
                     "options": ["legend", "none"]},
        "alpha": {"widget": "enum", "label": "Alpha guide", "required": False,
                  "options": ["legend", "none"]},
    },
    "description": "Control the guide (legend) for multiple aesthetics at once; use instead of individual scale guide= params when you need to configure several guides together. Differs from plotnine: the values `legend` and `colorbar` build that guide, `none` or `false` hides the guide, and any other value is refused. Settings written by other guide layers for the same aesthetic are kept.",
    "yaml_example": "layers:\n  - name: modif_guides\n    params:\n      color: legend\n      fill: colorbar",
})
def handle_guides_group(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """
    Main guides container. Allows setting multiple guides at once.
    Example:
      params:
        color: "none"
        fill: "legend"
    """
    for mapping, guide_type in spec.items():
        if guide_type is None:      # plotnine's own default of `guides`: nothing is set
            continue
        if guide_type == "none" or guide_type is False:
            p = p + guides(**{mapping: False})
        elif isinstance(guide_type, str) and guide_type in _KIND_NAMES:
            p = _set_guide(p, mapping, _KIND_NAMES[guide_type], {})
        else:
            raise CannotAct(f"{guide_type!r} is not a guide (given for {mapping})",
                            "write one of legend, colorbar, colourbar, none")
    return p


@register_plot_component("modif_guide_legend", renamed_from="guide_legend", ui_schema={
    "label": "Legend guide",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "legend", "key", "rows", "cols"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guide_legend"]}],
    "plotnine": "modified",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic to apply guide to (e.g. color, fill)", "required": True},
        "title": {"widget": "string", "label": "Legend title (default: scale name)", "required": False},
        "nrow": {"widget": "number", "label": "Number of rows in key", "required": False},
        "ncol": {"widget": "number", "label": "Number of columns in key", "required": False},
        "reverse": {"widget": "bool", "label": "Reverse key order", "required": False, "default": False},
        "label_position": {"widget": "enum", "label": "Key label position", "required": False,
                           "default": "right", "options": ["top", "bottom", "left", "right"]},
    },
    "description": "Render a discrete guide as a key-legend; the default for categorical fill/colour \u2014 configure nrow, ncol, or key size here. Differs from plotnine: `mapping` names the aesthetic (color, fill, ...) the guide is set for, and without it the plot fails with a message.",
    "yaml_example": "layers:\n  - name: modif_guide_legend\n    params:\n      mapping: fill\n      nrow: 2",
})
def handle_guide_legend(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """
    Apply a legend guide to a specific mapping.
    MANDATORY key: 'mapping' (e.g., 'color', 'fill', 'shape')
    """
    mapping = spec.pop("mapping", None)
    if not mapping:
        raise CannotAct("guide_legend needs 'mapping', the aesthetic the guide is for",
                        "write mapping: fill (or color, shape, size ...)")
    return _set_guide(p, mapping, "legend", spec)


@register_plot_component("modif_guide_colorbar", renamed_from="guide_colorbar", ui_schema={
    "label": "Colorbar guide",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "colorbar", "continuous", "gradient"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guide_colorbar"]}],
    "plotnine": "modified",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic to apply guide to (e.g. color, fill)", "required": True},
        "title": {"widget": "string", "label": "Colorbar title", "required": False},
        "barwidth": {"widget": "number", "label": "Bar width (grid units)", "required": False},
        "barheight": {"widget": "number", "label": "Bar height (grid units)", "required": False},
        "nbin": {"widget": "number", "label": "Number of color bins", "required": False, "default": 300},
        "reverse": {"widget": "bool", "label": "Reverse colorbar direction", "required": False, "default": False},
    },
    "description": "Render a continuous guide as a gradient colour bar; use with continuous fill/colour scales to show the value range. Differs from plotnine: `mapping` names the aesthetic (color, fill, ...) the guide is set for, and without it the plot fails with a message.",
    "yaml_example": "layers:\n  - name: modif_guide_colorbar\n    params:\n      mapping: fill",
})
def handle_guide_colorbar(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """
    Apply a colorbar guide to a specific mapping (usually color or fill).
    MANDATORY key: 'mapping'
    """
    mapping = spec.pop("mapping", None)
    if not mapping:
        raise CannotAct("guide_colorbar needs 'mapping', the aesthetic the guide is for",
                        "write mapping: fill (or color, shape, size ...)")
    return _set_guide(p, mapping, "colorbar", spec)


@register_plot_component("modif_guide_colourbar", renamed_from="guide_colourbar", ui_schema={
    "label": "Colourbar guide (alias)",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "colorbar", "colourbar", "continuous", "gradient"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guide_colorbar"]}],
    "plotnine": "modified",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic to apply guide to", "required": True},
        "title": {"widget": "string", "label": "Colourbar title", "required": False},
        "barwidth": {"widget": "number", "label": "Bar width (grid units)", "required": False},
        "barheight": {"widget": "number", "label": "Bar height (grid units)", "required": False},
    },
    "description": "British spelling alias for guide_colorbar; identical behaviour \u2014 use whichever spelling is consistent with the rest of your data analysis recipe. Differs from plotnine: the same call as guide_colorbar of this registry, written with the other spelling.",
    "yaml_example": "layers:\n  - name: modif_guide_colourbar\n    params:\n      mapping: fill",
})
def handle_guide_colourbar(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Alias for guide_colorbar."""
    return handle_guide_colorbar(p, spec)


@register_plot_component("step_guide_none", renamed_from="guide_none", ui_schema={
    "label": "Remove guide (hide legend)",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "none", "hide", "remove", "legend"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guides"]}],
    "plotnine": "own",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic to hide guide for (e.g. color, fill)", "required": True},
    },
    "description": "Suppress a guide entirely; use when the legend adds no information (e.g. fill is redundant with a text label or facet strip). Not in plotnine: hides the guide of the aesthetic named by `mapping`, the same as `guides` with false; without `mapping` the plot fails with a message.",
    "yaml_example": "layers:\n  - name: step_guide_none\n    params:\n      mapping: fill",
})
def handle_guide_none(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """
    Remove the guide for a specific mapping.
    MANDATORY key: 'mapping'
    """
    mapping = spec.pop("mapping", None)
    if not mapping:
        raise CannotAct("guide_none needs 'mapping', the aesthetic the guide is for",
                        "write mapping: fill (or color, shape, size ...)")
    return p + guides(**{mapping: False})


@register_plot_component("step_guide_nrow", renamed_from="guide_nrow", ui_schema={
    "label": "Legend rows count",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "legend", "rows", "layout"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guide_legend"]}],
    "plotnine": "own",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic (e.g. color, fill)", "required": True},
        "nrow": {"widget": "number", "label": "Number of rows in legend", "required": True},
    },
    "description": "Set the number of rows in a legend; use to control legend layout when many categories would produce an overly tall legend. Not in plotnine: guide_legend with only the number of rows set, written as `nrow` (or `value`) for the aesthetic named by `mapping`; without `mapping` the plot fails with a message.",
    "yaml_example": "layers:\n  - name: step_guide_nrow\n    params:\n      mapping: fill\n      nrow: 2",
})
def handle_guide_nrow(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """
    Helper to set nrow for a legend.
    MANDATORY key: 'mapping', 'nrow' (or 'value')
    """
    mapping = spec.pop("mapping", None)
    nrow = spec.pop("nrow", spec.pop("value", None))
    if not mapping:
        raise CannotAct("guide_nrow needs 'mapping', the aesthetic the guide is for",
                        "write mapping: fill (or color, shape, size ...)")
    if nrow is None:
        raise CannotAct("guide_nrow needs 'nrow', the number it sets",
                        "write nrow: 2 (the key `value` is also read)")
    return _set_guide(p, mapping, None, {"nrow": nrow, **spec})


@register_plot_component("step_guide_ncol", renamed_from="guide_ncol", ui_schema={
    "label": "Legend columns count",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "legend", "cols", "columns", "layout"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guide_legend"]}],
    "plotnine": "own",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic (e.g. color, fill)", "required": True},
        "ncol": {"widget": "number", "label": "Number of columns in legend", "required": True},
    },
    "description": "Set the number of columns in a legend; use to arrange legend keys horizontally when legend width is constrained. Not in plotnine: guide_legend with only the number of columns set, written as `ncol` (or `value`) for the aesthetic named by `mapping`; without `mapping` the plot fails with a message.",
    "yaml_example": "layers:\n  - name: step_guide_ncol\n    params:\n      mapping: fill\n      ncol: 3",
})
def handle_guide_ncol(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """
    Helper to set ncol for a legend.
    MANDATORY key: 'mapping', 'ncol' (or 'value')
    """
    mapping = spec.pop("mapping", None)
    ncol = spec.pop("ncol", spec.pop("value", None))
    if not mapping:
        raise CannotAct("guide_ncol needs 'mapping', the aesthetic the guide is for",
                        "write mapping: fill (or color, shape, size ...)")
    if ncol is None:
        raise CannotAct("guide_ncol needs 'ncol', the number it sets",
                        "write ncol: 2 (the key `value` is also read)")
    return _set_guide(p, mapping, None, {"ncol": ncol, **spec})


@register_plot_component("step_guide_title", renamed_from="guide_title", ui_schema={
    "label": "Legend title",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "legend", "title"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guide_legend"]}],
    "plotnine": "own",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic (e.g. color, fill)", "required": True},
        "title": {"widget": "string", "label": "Legend title text", "required": True},
    },
    "description": "Override the title of a specific guide; use when the default column name would be unclear to report readers. Not in plotnine: guide_legend with only the title set, written as `title` (or `value`) for the aesthetic named by `mapping`; without `mapping` the plot fails with a message.",
    "yaml_example": "layers:\n  - name: step_guide_title\n    params:\n      mapping: fill\n      title: Resistance class",
})
def handle_guide_title(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Helper to set title for a guide."""
    mapping = spec.pop("mapping", None)
    title = spec.pop("title", spec.pop("value", None))
    if not mapping:
        raise CannotAct("guide_title needs 'mapping', the aesthetic the guide is for",
                        "write mapping: fill (or color, shape, size ...)")
    if title is None:
        raise CannotAct("guide_title needs 'title', the text it sets",
                        "write title: Resistance class (the key `value` is also read)")
    return _set_guide(p, mapping, None, {"title": title, **spec})


@register_plot_component("step_guide_label", renamed_from="guide_label", ui_schema={
    "label": "Legend labels toggle",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "legend", "labels", "show", "hide"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guide_legend"]}],
    "plotnine": "own",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic (e.g. color, fill)", "required": True},
        "labels": {"widget": "bool", "label": "Show labels", "required": False, "default": True},
    },
    "description": "Not in plotnine: meant to set the legend labels through guide_legend, which has no `labels` argument, so it CANNOT WORK today and fails on every use with a message (the label text is set with `labels` on the scale, the look with element_text on legend_text_legend). Kept until it is decided whether to rebuild or remove it.",
    "yaml_example": "layers:\n  - name: step_guide_label\n    params:\n      mapping: fill\n      labels: [Susceptible, Resistant]",
})
def handle_guide_label(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Cannot work today: plotnine's guide_legend has no `labels` argument. Fails with a message that says so.

    It was meant to toggle, rotate and set the font of the legend labels (tasks_archive_viz_factory.md). Whether to rebuild it on
    plotnine's own means or to remove it is for Eve to decide (VIZ-STANDARD-1); until then it does not pretend to act.
    """
    raise CannotAct(
        "guide_label cannot work: it passes `labels` to plotnine's guide_legend, which has no such argument",
        "set the label text with `labels` on the scale (for example plotnine_scale_fill_manual with labels: [A, B]) and the look of the legend "
        "labels with modif_element_text and target legend_text_legend (element_blank hides them); guide_label waits for a decision")


@register_plot_component("step_guide_direction", renamed_from="guide_direction", ui_schema={
    "label": "Legend direction",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "legend", "direction", "horizontal", "vertical"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guide_legend"]}],
    "plotnine": "own",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic (e.g. color, fill)", "required": True},
        "direction": {"widget": "enum", "label": "Legend direction", "required": True,
                      "default": "horizontal", "options": ["horizontal", "vertical"]},
    },
    "description": "Set the guide layout direction to horizontal or vertical; use horizontal for a legend placed below or above the plot. Not in plotnine: guide_legend with only the direction (horizontal when absent) set, written as `direction` (or `value`) for the aesthetic named by `mapping`; without `mapping` the plot fails with a message.",
    "yaml_example": "layers:\n  - name: step_guide_direction\n    params:\n      mapping: fill\n      direction: horizontal",
})
def handle_guide_direction(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Helper to set direction for a guide."""
    mapping = spec.pop("mapping", None)
    direction = spec.pop("direction", spec.pop("value", "horizontal"))
    if not mapping:
        raise CannotAct("guide_direction needs 'mapping', the aesthetic the guide is for",
                        "write mapping: fill (or color, shape, size ...)")
    return _set_guide(p, mapping, None, {"direction": direction, **spec})


@register_plot_component("step_guide_reverse", renamed_from="guide_reverse", ui_schema={
    "label": "Reverse legend",
    "category": "guide",
    "context": ["plot"],
    "tags": ["guide", "legend", "reverse", "order"],
    "wraps": [{"lib": "plotnine", "attr_path": ["guide_legend"]}],
    "plotnine": "own",
    "allow_extra_params": False,
    "params": {
        "mapping": {"widget": "string", "label": "Aesthetic (e.g. color, fill)", "required": True},
        "reverse": {"widget": "bool", "label": "Reverse legend key order", "required": False, "default": True},
    },
    "description": "Reverse the order of legend keys; use when the natural ordering of a factor places the most important category at the bottom of the legend. Not in plotnine: guide_legend with only whether the order is reversed (true when absent) set, written as `reverse` (or `value`) for the aesthetic named by `mapping`; without `mapping` the plot fails with a message.",
    "yaml_example": "layers:\n  - name: step_guide_reverse\n    params:\n      mapping: fill\n      reverse: true",
})
def handle_guide_reverse(p: ggplot, spec: Dict[str, Any]) -> ggplot:
    """Helper to reverse a guide."""
    mapping = spec.pop("mapping", None)
    reverse = spec.pop("reverse", spec.pop("value", True))
    if not mapping:
        raise CannotAct("guide_reverse needs 'mapping', the aesthetic the guide is for",
                        "write mapping: fill (or color, shape, size ...)")
    return _set_guide(p, mapping, None, {"reverse": reverse, **spec})
