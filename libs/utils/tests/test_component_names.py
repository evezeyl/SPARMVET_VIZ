"""The shape of a plot component name is read in one place (utils.component_names; D-0091, slice SV).

# @deps
# consumes: libs/utils/src/utils/component_names.py
# @end_deps
"""
import pytest

from utils.component_names import (
    COMPONENT_PREFIXES, component_family, has_component_prefix, is_family, plotnine_name_of, scale_aesthetic, split_component_name)


@pytest.mark.parametrize("name, prefix, rest", [
    ("plotnine_geom_point", "plotnine_", "geom_point"),
    ("modif_theme_bw", "modif_", "theme_bw"),
    ("step_facet_rows", "step_", "facet_rows"),
    ("geom_point", None, "geom_point"),
    ("labs", None, "labs"),
    ("", None, ""),
])
def test_split(name, prefix, rest):
    assert split_component_name(name) == (prefix, rest)
    assert has_component_prefix(name) == (prefix is not None)
    assert plotnine_name_of(name) == rest


@pytest.mark.parametrize("name, family", [
    ("plotnine_geom_point", "geom"), ("plotnine_stat_summary_bin", "stat"), ("modif_theme_bw", "theme"),
    ("step_theme_dashboard", "theme"), ("plotnine_theme", "theme"), ("plotnine_coord_flip", "coord"),
    ("step_facet_rows", "facet"), ("plotnine_scale_fill_manual", "scale"), ("modif_position_dodge", "position"),
    ("modif_element_text", "element"), ("step_guide_title", "guide"), ("plotnine_guides", "guides"),
    ("plotnine_labs", "labs"), ("modif_annotate", "annotate"), ("geom_point", "geom"),
])
def test_family(name, family):
    assert component_family(name) == family
    assert is_family(name, family)
    assert not is_family(name, "nothing")


def test_a_prefix_inside_a_name_is_not_a_prefix():
    # only the start counts: a name that holds the word later is not prefixed
    assert split_component_name("geom_plotnine_x") == (None, "geom_plotnine_x")
    assert component_family("geom_plotnine_x") == "geom"


@pytest.mark.parametrize("name, aesthetic", [
    ("plotnine_scale_fill_manual", "fill"), ("plotnine_scale_color_manual", "color"), ("plotnine_scale_colour_manual", "color"),
    ("modif_scale_x_continuous", "x"), ("plotnine_scale_y_log10", "y"), ("modif_scale_alpha", "alpha"),
    ("modif_scale_size_area", "size"), ("plotnine_geom_point", ""), ("plotnine_scale", ""),
])
def test_scale_aesthetic(name, aesthetic):
    assert scale_aesthetic(name) == aesthetic


def test_the_three_prefixes():
    assert COMPONENT_PREFIXES == ("plotnine_", "modif_", "step_")
