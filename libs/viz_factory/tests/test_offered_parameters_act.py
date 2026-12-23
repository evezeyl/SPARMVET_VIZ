"""No form offers a parameter that the component then always refuses, and the refusal of one says what to write instead.

# @deps
# consumes: libs/viz_factory/src/viz_factory/registry.py (REFUSED_PARAMETERS, COMPONENT_SCHEMAS)
# @end_deps
"""
import matplotlib
import polars as pl
import pytest

matplotlib.use("Agg")

from matplotlib import pyplot as plt
from matplotlib.offsetbox import AnchoredOffsetbox
from utils.component_names import component_family
from utils.errors import VisualizationError
from viz_factory.arguments import argument_catalog
from viz_factory.registry import COMPONENT_SCHEMAS
from viz_factory.viz_factory import VizFactory, draw_checked

TABLE = pl.DataFrame({"g": ["a", "b", "c"], "v": [1.0, 2.0, 3.0]})


def drawn(name, params, fill="v"):
    spec = {"from": "d", "mapping": {"x": "g", "y": "v", "fill": fill, "color": fill},
            "layers": [{"name": "plotnine_geom_col"}, {"name": name, "params": params}]}
    figure = draw_checked(VizFactory().render(TABLE, {"plots": {"p": spec}}, "p"))
    figure.canvas.draw()
    plt.close(figure)


def offered():
    """(component, parameter, a value of its kind) of every parameter a theme, scale or guide form of the app's own offers."""
    for name, schema in sorted(COMPONENT_SCHEMAS.items()):
        if schema["plotnine"] == "exact" or component_family(name) not in ("theme", "scale", "guide"):
            continue
        for parameter, definition in schema["params"].items():
            if parameter == "mapping":
                continue
            value = definition.get("default")
            if value is None:
                options = definition.get("options")
                value = options[0] if options else {"number": 1, "bool": True}.get(definition.get("widget"), "serif")
            yield name, parameter, value


def test_no_offered_parameter_is_refused_as_unknown():
    refused = []
    for name, parameter, value in offered():
        params = {parameter: value}
        if component_family(name) == "guide":
            params["mapping"] = "fill"
        try:
            drawn(name, params, fill="g" if component_family(name) == "guide" else "v")
        except VisualizationError as error:
            said = str(error)
            if "not an argument" in said or "unexpected keyword" in said or "cannot be written" in said:
                refused.append(f"{name}.{parameter}")
    assert refused == []


THEMES_WITHOUT_BASE = ("modif_theme_seaborn", "modif_theme_matplotlib")
VIRIDIS = ("step_scale_fill_viridis_c", "step_scale_color_viridis_c", "step_scale_fill_viridis_d", "step_scale_color_viridis_d")
REMOVED = (
    [(n, p, 12, "modif_element_text") for n in THEMES_WITHOUT_BASE for p in ("base_size",)]
    + [(n, "base_family", "serif", "modif_element_text") for n in (*THEMES_WITHOUT_BASE, "modif_theme_xkcd")]
    + [(n, "direction", -1, "viridis_r") for n in VIRIDIS]
    + [(n, p, 0.5, "gradientn") for n in VIRIDIS[:2] for p in ("begin", "end")]
    + [(n, p, 30, "step_theme_custom") for n in ("modif_guide_colorbar", "modif_guide_colourbar") for p in ("barwidth", "barheight")]
    + [("modif_guide_legend", "label_position", "left", "legend_text_position")]
)


@pytest.mark.parametrize("name, parameter, value, advice", REMOVED, ids=[f"{n}-{p}" for n, p, _v, _a in REMOVED])
def test_a_removed_parameter_is_not_offered_and_the_refusal_says_what_to_write(name, parameter, value, advice):
    assert parameter not in COMPONENT_SCHEMAS[name]["params"]
    assert parameter not in argument_catalog()[name]
    params = {parameter: value}
    if component_family(name) == "guide":
        params["mapping"] = "fill"
    with pytest.raises(VisualizationError) as error:
        drawn(name, params)
    said = str(error.value)
    assert f"'{parameter}' cannot be written" in said and advice in said, said


@pytest.mark.parametrize("name, params", [
    ("modif_element_text", {"target": "text", "size": 20, "family": "serif"}),
    ("step_scale_fill_viridis_c", {"option": "viridis_r"}),
    ("plotnine_scale_fill_gradientn", {"colors": ["#000000", "#ffffff"]}),
    ("step_theme_custom", {"legend_key_width": 30, "legend_key_height": 200}),
    ("step_theme_custom", {"legend_text_position": "left"}),
])
def test_what_the_refusals_advise_draws(name, params):
    drawn(name, params)


def legends(name, params, aesthetic, column):
    geom = "plotnine_geom_col" if aesthetic == "fill" else "plotnine_geom_point"
    spec = {"from": "d", "mapping": {"x": "g", "y": "v", aesthetic: column}, "layers": [{"name": geom}, {"name": name, "params": params}]}
    figure = draw_checked(VizFactory().render(TABLE, {"plots": {"p": spec}}, "p"))
    figure.canvas.draw()
    plt.close(figure)
    return len(figure.findobj(AnchoredOffsetbox))


@pytest.mark.parametrize("name", VIRIDIS)
def test_every_value_the_viridis_form_offers_draws(name):
    fill = "v" if name.endswith("_c") else "g"
    params = COMPONENT_SCHEMAS[name]["params"]
    for option in params["option"]["options"]:
        drawn(name, {"option": option}, fill=fill)
    for guide in params["guide"]["options"]:
        drawn(name, {"guide": guide}, fill=fill)


@pytest.mark.parametrize("name", VIRIDIS)
def test_the_advised_reversed_maps_are_in_the_list(name):
    assert {"viridis_r", "magma_r", "inferno_r", "plasma_r", "cividis_r"} <= set(COMPONENT_SCHEMAS[name]["params"]["option"]["options"])


@pytest.mark.parametrize("name", VIRIDIS)
def test_guide_none_of_viridis_hides_the_legend(name):
    aesthetic = name.split("_")[2]
    fill = "v" if name.endswith("_c") else "g"
    shown = legends(name, {}, aesthetic, fill)
    assert shown > 0 and legends(name, {"guide": "none"}, aesthetic, fill) == 0
