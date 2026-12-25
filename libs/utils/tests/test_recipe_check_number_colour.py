"""PS14 (advice, item 559): a number column as the colour of a plot whose layer calculates from several rows."""
import pytest

from utils.recipe_check import check_recipe


def recipe(layer: str, *, role: str = "fill", type_: str = "Int64", steps: list | None = None, source: str = "d", tier2: dict | None = None) -> dict:
    table = {"ui_label": "d", "description": "one row is a sample", "source": {"type": "tsv"}, "null_values": [], "strip": True,
             "input_fields": {"g": {"type": "String"}, "code": {"type": type_}}, "tier1": {"steps": steps or []}}
    if tier2:
        table["tier2"] = tier2
    return {"id": "r", "recipe_format": 1, "info": {"ui_label": "r"}, "data_schemas": {"d": table},
            "analysis_groups": {"a": {"ui_label": "a", "plots": {"p": {"ui_label": "p", "description": "p", "from": source, "mapping": {"x": "g", role: "code"},
                                                                     "layers": [{"name": layer}]}}}}}


def said(raw: dict) -> list:
    found = check_recipe(raw)
    problems = getattr(found, "problems", found)
    return [(p.severity, p.path) for p in problems if p.code == "PS14"]


@pytest.mark.parametrize("layer", ["plotnine_geom_bar", "plotnine_geom_boxplot", "plotnine_geom_violin", "plotnine_geom_density", "plotnine_geom_histogram",
                                   "plotnine_geom_smooth"])
@pytest.mark.parametrize("role", ["fill", "color"])
def test_a_number_as_colour_on_a_calculated_shape_is_advised(layer, role):
    assert said(recipe(layer, role=role)) == [("A", f"analysis_groups.a.plots.p.mapping.{role}")]


@pytest.mark.parametrize("raw", [
    recipe("plotnine_geom_point"), recipe("plotnine_geom_col"),                                   # the rows are drawn as they are
    recipe("plotnine_geom_bar", type_="String"),                                                  # a category
    recipe("plotnine_geom_bar", steps=[{"action": "polars_cast", "columns": ["code"], "dtype": "String"}]),
    recipe("plotnine_geom_bar", steps=[{"action": "polars_with_columns", "named_exprs": {"code": "pl.col('g')"}}]),   # the type is not known
], ids=["point", "col", "text", "cast", "not known"])
def test_nothing_is_said_else(raw):
    assert said(raw) == []


def test_the_type_is_followed_into_a_named_place():
    place = {"n": {"ui_label": "n", "from": "d", "steps": [{"action": "polars_cast", "columns": ["code"], "dtype": "String"}]}}
    assert said(recipe("plotnine_geom_bar", tier2=place, source="n")) == []
    keep = {"n": {"ui_label": "n", "from": "d", "steps": [{"action": "polars_drop_nulls", "subset": ["code"]}]}}
    assert said(recipe("plotnine_geom_bar", tier2=keep, source="n"))
