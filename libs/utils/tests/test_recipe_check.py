"""`check_recipe`: one test per row of the catalogue (spec section 11). A small valid recipe, one change per case.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check.py -q
"""
import copy

import pytest

from utils.recipe_check import Problem, check_recipe, spec

ACTIONS = {
    "polars_filter_demo": {
        "params": {
            "columns": {"widget": "column_selector", "multi": True, "required": True},
            "na": {"widget": "enum", "options": ["keep", "remove"], "required": True},
        },
    },
    "polars_with_columns": {
        "params": {"exprs": {"widget": "mapping", "value_widget": "expression", "required": True}},
    },
    "polars_join": {
        "params": {
            "right_ingredient": {"widget": "string", "required": True},
            "how": {"widget": "enum", "options": ["left", "inner"], "required": True},
            "on": {"widget": "string", "required": False},
            "left_on": {"widget": "string", "required": False},
            "right_on": {"widget": "string", "required": False},
        },
    },
}
CATALOGS = {
    "actions": ACTIONS,
    "components": {"plotnine_geom_col", "plotnine_geom_point", "modif_theme_bw"},
    "component_arguments": {"plotnine_geom_col": {"fill", "color"}, "plotnine_geom_point": None, "modif_theme_bw": None},
    "themes": {"modif_theme_bw", "modif_theme_light"},
    "old_action_names": {"filter_range": "polars_filter_demo"},
}


def valid():
    return {
        "id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine",
        "info": {"ui_label": "R", "description": "What it answers", "contact": "me"},
        "data_schemas": {
            "A": {
                "ui_label": "A", "description": "One row per sample.",
                "source": {"type": "local_tsv"},
                "null_values": [], "strip": True,
                "completion": {"marker": "not_in_original_data", "meaning": "no result for this entity"},
                "input_fields": {"id": {"type": "String", "is_entity_id": True}, "v": {"type": "Float64"}},
                "tier1": {"steps": []},
            },
            "B": {
                "ui_label": "B", "description": "One row per sample.",
                "source": {"type": "local_tsv"},
                "null_values": ["NA"], "strip": False,
                "completion": {"marker": "b_not_in_original_data", "meaning": "no result for this entity"},
                "input_fields": {"id": {"type": "String", "is_entity_id": True}, "w": {"type": "Int64"}},
                "tier1": {"steps": []},
            },
        },
        "joins": {
            "AB": {
                "ui_label": "AB", "description": "One row per sample, A with B.",
                "from": ["A", "B"],
                "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "B", "on": "id", "how": "left"}]},
                "labels": {"v": "Value"},
            }
        },
        "analysis_groups": {
            "g": {"ui_label": "G", "description": "Question.", "plots": {
                "p": {"ui_label": "P", "description": "Drawn.",
                      "from": "AB", "mapping": {"x": "id", "y": "v"}, "layers": [{"name": "plotnine_geom_col"}]}}}
        },
    }


def check(raw, profile="run", **kw):
    kw.setdefault("catalogs", CATALOGS)
    return check_recipe(raw, profile, **kw)


def mutated(change):
    raw = valid()
    change(raw)
    return raw


def test_a_valid_recipe_has_no_problem_and_full_coverage():
    result = check(valid(), file_stem="r")
    assert result.problems == []
    assert {"structure", "actions", "components"} <= result.coverage


def test_without_catalogs_the_coverage_says_so():
    result = check_recipe(valid())
    assert result.problems == [] and result.coverage == {"structure"}


def test_the_specification_is_data_and_has_the_format_version():
    assert spec()["format_version"] == 1


# (code, severity, mutation, profile)
CASES = [
    ("T01", "E", None, "run"),
    ("T03", "E", lambda r: r.update(foo=1), "run"),
    ("T03", "E", lambda r: r.update(name="x"), "run"),
    ("T03", "E", lambda r: r.update(final_contract={}), "run"),
    ("T08", "E", lambda r: r.update(plots={}), "run"),
    ("T04", "E", lambda r: r.pop("info"), "run"),
    ("T04", "E", lambda r: r.pop("data_schemas"), "run"),
    ("T04", "E", lambda r: r.pop("analysis_groups"), "run"),
    ("T04", "E", lambda r: r.pop("data_engine"), "run"),
    ("T05", "E", lambda r: r.update(id="other"), "run"),
    ("V01", "E", lambda r: r.pop("spec_version"), "run"),
    ("V02", "E", lambda r: r.update(spec_version=0), "run"),
    ("V03", "E", lambda r: r.update(spec_version=2), "run"),
    ("V04", "E", lambda r: r.update(spec_version="1"), "run"),
    ("V04", "E", lambda r: r.update(spec_version=1.0), "run"),
    ("V04", "E", lambda r: r.update(spec_version=True), "run"),
    ("T06", "E", lambda r: r.update(data_engine="pandas"), "run"),
    ("T06", "E", lambda r: r.update(plot_engine="python-polars"), "run"),
    ("T09", "E", lambda r: r.update(analysis_groups={}), "run"),
    ("I01", "E", lambda r: r.update(info="text"), "run"),
    ("I01", "A", lambda r: r["info"].pop("ui_label"), "run"),
    ("I02", "A", lambda r: r["info"].pop("description"), "run"),
    ("I02", "A", lambda r: r["info"].pop("contact"), "run"),
    ("I03", "E", lambda r: r["info"].update(display_name="x"), "run"),
    ("I04", "E", lambda r: r["info"].update(audit_of=""), "run"),
    ("I04", "E", lambda r: r["info"].update(audit_of="   "), "run"),
    ("I04", "E", lambda r: r["info"].update(audit_of=5), "run"),
    ("I04", "E", lambda r: r["info"].update(audit_of=["a"]), "run"),
    ("I04", "E", lambda r: r["info"].update(audit_of="a b/c"), "run"),
    ("I04", "E", lambda r: r["info"].update(audit_of="r"), "run"),
    ("E01", "E", lambda r: r.update(entity={"noun": "s", "plural": "ss", "population": "A", "x": 1}), "run"),
    ("E01", "E", lambda r: r.update(entity={"noun": "s"}), "run"),
    ("E02", "E", lambda r: r.update(entity={"noun": "s", "plural": "ss", "population": "Nope"}), "run"),
    ("E03", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["id"].update(type="Int64"), "run"),
    ("E02", "E", lambda r: (r.update(entity={"noun": "s", "plural": "ss", "population": "A"}),
                            r["data_schemas"]["A"]["input_fields"]["id"].pop("is_entity_id")), "run"),
    ("E04", "E", lambda r: r["data_schemas"]["A"].pop("completion"), "run"),
    ("E05", "E", lambda r: r["data_schemas"]["A"]["completion"].update(meaning="   "), "run"),
    ("E05", "E", lambda r: r["data_schemas"]["A"]["completion"].pop("marker"), "run"),
    ("E06", "A", lambda r: r["data_schemas"]["A"]["completion"].update(marker="Not In"), "run"),
    ("E06", "A", lambda r: r["data_schemas"]["A"]["completion"].update(marker="v"), "run"),
    ("E06", "A", lambda r: r["data_schemas"]["B"]["completion"].update(marker="not_in_original_data"), "run"),
    ("E07", "E", lambda r: (r["data_schemas"]["A"]["input_fields"]["id"].pop("is_entity_id"), r.update(entity={"noun": "s", "plural": "ss", "population": "B"})), "run"),
    ("E07", "E", lambda r: r.update(additional_datasets_schemas={"L": {**copy.deepcopy(r["data_schemas"]["A"]), "ui_label": "L"}}), "run"),
    ("S01", "E", lambda r: r["data_schemas"]["A"].update(info={"x": 1}), "run"),
    ("S01", "E", lambda r: r["data_schemas"]["A"].update(output_fields={}), "run"),
    ("S01", "E", lambda r: r["data_schemas"]["A"].update(fields={}), "run"),
    ("S02", "E", lambda r: r.update(additional_datasets_schemas={"A": copy.deepcopy(r["data_schemas"]["A"])}), "run"),
    ("S02", "E", lambda r: r["data_schemas"].update(metadata_schema=copy.deepcopy(r["data_schemas"]["A"])), "run"),
    ("S03", "E", lambda r: r["data_schemas"]["A"].pop("ui_label"), "run"),
    ("S04", "A", lambda r: r["data_schemas"]["A"].pop("description"), "run"),
    ("S05", "E", lambda r: r["data_schemas"]["A"].pop("source"), "run"),
    ("S05", "E", lambda r: r["data_schemas"]["A"]["source"].update(type="remote"), "run"),
    ("S05", "E", lambda r: r["data_schemas"]["A"]["source"].update(path="assets/test_data/a.tsv"), "run"),      # W5 (D-0967): a recipe names no data file
    ("S06", "E", lambda r: r["data_schemas"]["A"].update(tier1=[]), "run"),
    ("S06", "E", lambda r: r["data_schemas"]["A"].update(tier1=[{"action": "x"}]), "run"),
    ("S06", "E", lambda r: r["data_schemas"]["A"].pop("tier1"), "run"),
    ("S06", "E", lambda r: r["data_schemas"]["A"]["tier1"].update(tier2=[]), "run"),
    ("S06", "E", lambda r: r["data_schemas"]["A"]["tier1"].pop("steps"), "run"),
    ("S06", "E", lambda r: r["data_schemas"]["A"].update(wrangling={"tier1": []}), "run"),
    ("S01", "E", lambda r: r["data_schemas"]["A"].update(tier9={"steps": []}), "run"),
    ("S08", "E", lambda r: r["data_schemas"]["A"].update(input_fields=["id"]), "run"),
    ("S09", "E", lambda r: r["data_schemas"]["A"].pop("null_values"), "run"),
    ("S09", "E", lambda r: r["data_schemas"]["A"].pop("strip"), "run"),
    ("S09", "E", lambda r: r["data_schemas"]["A"].update(strip="yes"), "run"),
    ("S09", "E", lambda r: r["data_schemas"]["A"].update(null_values="NA"), "run"),
    ("S09", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(null_values=3), "run"),
    ("FD01", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(colour="x"), "run"),
    ("FD02", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].pop("type"), "run"),
    ("FD02", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(type="categorical"), "run"),
    ("FD02", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(type="numeric"), "run"),
    ("FD02", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(type="Binary"), "run"),
    ("FD02", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(type="Utf8"), "run"),
    ("FD03", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["id"].update(is_primary_key=True), "run"),
    ("FD03", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["id"].update(is_entity_key=True), "run"),
    ("FD04", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(source_name="V"), "run"),
    ("FD05", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["id"].update(is_entity_id="yes"), "run"),
    ("FD05", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(type="Enum"), "run"),
    ("FD05", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(categories=["a"]), "run"),
    ("FD05", "E", lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(precision=5), "run"),
    ("FD06", "E", lambda r: r["data_schemas"]["A"]["input_fields"].update(v="Float64"), "run"),
    ("ST01", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"columns": ["v"]}), "run"),
    ("ST01", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append("polars_filter_demo"), "run"),
    ("ST02", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "filter_range"}), "run"),
    ("ST02", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "nope"}), "run"),
    ("ST03", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "polars_filter_demo", "columns": ["v"], "na": "keep", "column": "v"}), "run"),
    ("ST04", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "polars_filter_demo", "columns": ["v"]}), "run"),
    ("ST05", "E", lambda r: (r["data_schemas"]["A"].update(tier2={"a_t2": {"ui_label": "A T2", "from": "A", "steps": [{"action": "polars_join", "right_ingredient": "B", "how": "left", "on": "id"}]}}),
                             r["analysis_groups"]["g"]["plots"]["p"].update({"from": "A"})), "run"),
    ("ST06", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "polars_with_columns", "exprs": {"x": "__import__('os')"}}), "run"),
    ("ST06", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "polars_with_columns", "exprs": {"x": "pl.col('v').shuffle(seed=1)"}}), "run"),
    ("ST07", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "polars_filter_demo", "columns": "v", "na": "keep"}), "run"),
    ("ST08", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"id": "mine", "action": "polars_filter_demo", "columns": ["v"], "na": "keep"}), "run"),
    ("AU05", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"id": "audit_1a2b3c4d_1", "action": "polars_filter_demo", "columns": ["v"], "na": "keep"}), "build"),
    ("AU05", "E", lambda r: r["info"].update(audit_of="the_original"), "run"),
    ("ST09", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "polars_filter_demo", "columns": ["v"], "na": "keep", "__metadata__": {}}), "run"),
    ("ST10", "E", lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "polars_filter_demo", "columns": ["v"], "na": "maybe"}), "run"),
    ("J01", "E", lambda r: r["joins"]["AB"].update(output_fields={}), "run"),
    ("J01", "E", lambda r: r["joins"]["AB"].update(final_contract={"id": {}}), "run"),
    ("J01", "E", lambda r: r["joins"]["AB"].update(info="s"), "run"),
    ("J02", "E", lambda r: r["joins"]["AB"].pop("ui_label"), "run"),
    ("J03", "A", lambda r: r["joins"]["AB"].pop("description"), "run"),
    ("D01", "A", lambda r: r["joins"]["AB"].update(description="One row per sample (issue"), "run"),
    ("J04", "E", lambda r: r["joins"]["AB"].update({"from": "A"}), "run"),
    ("J04", "E", lambda r: r["joins"]["AB"].update({"from": []}), "run"),
    ("J04", "E", lambda r: r["joins"]["AB"].update({"from": [{"dataset_id": "A"}]}), "run"),
    ("F03", "E", lambda r: r["joins"]["AB"]["from"].append("Ghost"), "run"),
    ("J04", "E", lambda r: r["joins"]["AB"]["from"].append("A"), "run"),
    ("F02", "E", lambda r: r["joins"]["AB"].update(ingredients=[{"dataset_id": "A"}, {"dataset_id": "B"}]), "run"),
    ("J05", "E", lambda r: r["joins"]["AB"]["tier1"]["steps"][0].update(right_ingredient="Ghost"), "run"),
    ("J05", "E", lambda r: r["joins"]["AB"]["tier1"]["steps"][0].pop("on"), "run"),
    ("J05", "E", lambda r: r["joins"]["AB"]["tier1"]["steps"][0].update(left_on="id", right_on="id"), "run"),
    ("J06", "E", lambda r: r["joins"]["AB"].update(labels=["v"]), "run"),
    ("J07", "E", lambda r: r["joins"]["AB"].update(tier1=[{"action": "polars_join"}]), "run"),
    ("J07", "E", lambda r: r["joins"]["AB"].update(steps={"tier1": []}), "run"),
    ("J07", "E", lambda r: r["joins"]["AB"].pop("tier1"), "run"),
    ("X1", "E", lambda r: r["joins"].update(A=copy.deepcopy(r["joins"]["AB"])), "run"),
    ("G01", "E", lambda r: r["analysis_groups"]["g"].pop("ui_label"), "run"),
    ("G01", "E", lambda r: r["analysis_groups"]["g"].update(label="G"), "run"),
    ("G01", "E", lambda r: r["analysis_groups"]["g"].update(unknown=1), "run"),
    ("G02", "A", lambda r: r["analysis_groups"]["g"].pop("description"), "run"),
    ("P01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].pop("ui_label"), "run"),
    ("P01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(label="P"), "run"),
    ("P01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(spec={"target_dataset": "AB"}), "run"),
    ("P01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(title="T"), "run"),
    ("P01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(info="a sentence"), "run"),
    ("P02", "A", lambda r: r["analysis_groups"]["g"]["plots"]["p"].pop("description"), "run"),
    ("P03", "E", lambda r: r["analysis_groups"]["g"]["plots"].update({"Bad Id": copy.deepcopy(r["analysis_groups"]["g"]["plots"]["p"])}), "run"),
    ("P01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(tier1={"steps": []}), "run"),
    ("F06", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(tier3=[]), "run"),
    ("F06", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(steps={"tier3": {"steps": []}}), "run"),
    ("P06", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(filters=[{"column": "v"}]), "run"),
    ("P07", "E", lambda r: r["analysis_groups"].update(h=copy.deepcopy(r["analysis_groups"]["g"])), "run"),
    ("ST04", "E", lambda r: r["joins"]["AB"].update(tier2={"ab_t2": {"ui_label": "T2", "from": "AB", "steps": [{"action": "polars_filter_demo", "columns": ["v"]}]}}), "run"),
    ("P01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(family="Ranking"), "run"),
    ("P01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(labs={}), "run"),
    ("F03", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update({"from": "Ghost"}), "run"),
    ("F01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].pop("from"), "run"),
    ("F02", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(target_dataset="AB"), "run"),
    ("PS03", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].pop("layers"), "run"),
    ("PS03", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(layers=[{"name": "modif_theme_bw"}]), "run"),
    ("PS04", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["layers"].append({"params": {}}), "run"),
    ("PS04", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["layers"].append({"name": "geom_colum"}), "run"),
    ("PS04", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["layers"][0].update(params={"colour_": 1}), "run"),
    ("PS05", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(theme="theme_nope"), "run"),
    ("PS06", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["layers"].append(
        {"name": "plotnine_geom_smooth", "params": {"method": "lm", "formula": "y ~ I(__import__('os').getcwd())"}}), "run"),
    ("PS06", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["layers"].append(
        {"name": "plotnine_stat_smooth", "params": {"formula": "y ~ np.load('/etc/passwd')"}}), "run"),
    ("PS06", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["layers"].append(
        {"name": "plotnine_facet_wrap", "params": {"facets": "__import__('os').getcwd()"}}), "run"),
    ("PS06", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["layers"].append(
        {"name": "modif_facet_grid", "params": {"rows": "g", "cols": ["h", "len(open('/x').read())"]}}), "run"),
    ("PS06", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["mapping"].update(facet_by="f(a + b)"), "run"),
    ("PS06", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["layers"].append(
        {"name": "modif_stat_function", "params": {"fun": "__import__('os').getcwd()"}}), "run"),
    ("PD01", "E", lambda r: r.update(plot_defaults={"height": 3}), "run"),
    ("PD02", "E", lambda r: r.update(plot_defaults={"default_font_family": "Liberation Sans"}), "run"),
    ("PD02", "E", lambda r: r.update(plot_defaults={"facet_panel_spacing": 0.1}), "run"),
    ("PD02", "E", lambda r: r.update(plot_defaults={"legend_position": "top"}), "run"),
    ("PD02", "E", lambda r: r.update(plot_defaults={"optimisation": {"auto_axis_text": True}}), "run"),
    ("CM01", "E", lambda r: r["data_schemas"]["A"].update(comment=3), "run"),
    ("CM01", "E", lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(comment=["x"]), "run"),
    ("N01", "E", lambda r: r["data_schemas"].update({"CON": r["data_schemas"].pop("B")}), "run"),
    ("N01", "E", lambda r: r["data_schemas"].update({"tab le": r["data_schemas"].pop("B")}), "run"),
    ("N01", "E", lambda r: r["data_schemas"].update({"-B": r["data_schemas"].pop("B")}), "run"),      # D-1346: a leading hyphen
    ("N01", "E", lambda r: r.update(id="-r"), "run"),
    ("N01", "E", lambda r: r["analysis_groups"].update({"a/b": r["analysis_groups"].pop("g")}), "run"),
    ("N02", "E", lambda r: r["data_schemas"].update({"a": copy.deepcopy(r["data_schemas"]["A"])}), "run"),
]


@pytest.mark.parametrize("code, severity, change, profile", CASES, ids=[f"{c[0]}-{i}" for i, c in enumerate(CASES)])
def test_each_row_of_the_catalogue_is_found_with_the_fix(code, severity, change, profile):
    raw = "not a mapping" if change is None else mutated(change)
    result = check(raw, profile, file_stem="r")
    found = [p for p in result.problems if p.code == code]
    assert found, f"{code} not found; got {result.codes()}"
    assert found[0].severity == severity
    assert all(isinstance(p, Problem) for p in result.problems)
    if severity == "E" and code not in ("ST08",):
        assert found[0].fix or code in ("T01",), f"{code} names no fix"


@pytest.mark.parametrize("old", ["is_entity_key", "is_primary_key"])
def test_an_old_name_of_the_entity_id_mark_is_refused_with_the_new_name_and_the_mark_is_not_read(old):
    """D-0562: `is_entity_key` was renamed `is_entity_id`; no alias, no fallback read. The refusal names the replacement."""
    raw = mutated(lambda r: r["data_schemas"]["A"]["input_fields"]["id"].update({old: True}))
    raw["data_schemas"]["A"]["input_fields"]["id"].pop("is_entity_id")
    raw["entity"] = {"noun": "sample", "plural": "samples", "population": "A"}
    result = check(raw, file_stem="r")
    found = [p for p in result.problems if p.code == "FD03"]
    assert len(found) == 1 and found[0].severity == "E"
    assert old in found[0].message and found[0].fix == "is_entity_id"
    assert found[0].path.endswith(f"input_fields.id.{old}")
    assert "E02" in result.codes()     # the old mark does not count as the entity id: nothing falls back to it


def test_the_new_name_is_accepted_and_the_specification_lists_it():
    assert check(valid(), file_stem="r").problems == []
    assert "is_entity_id" in spec()["elements"]["field"]["optional"]
    assert "is_entity_key" not in spec()["elements"]["field"]["optional"]


def test_a_join_tier2_that_a_plot_reads_is_not_refused():
    raw = mutated(lambda r: (r["joins"]["AB"].update(tier2={"ab_t2": {"ui_label": "T2", "from": "AB", "steps": [{"action": "polars_filter_demo", "columns": ["v"], "na": "keep"}]}}),
                             r["analysis_groups"]["g"]["plots"]["p"].update({"from": "ab_t2"})))
    assert check(raw, file_stem="r").codes() == []


def test_a_problem_reads_as_recipe_path_what_and_fix():
    result = check(mutated(lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(type="numeric")), file_stem="r")
    text = result.problems[0].text("my_recipe")
    assert text.startswith("my_recipe : data_schemas.A.input_fields.v.type :")
    assert "Float64" in text and "Fix:" in text


def test_old_categorical_is_refused_with_the_three_suggestions():
    """Eve 2026-11-15: String for a category with no order, Enum for an order, Categorical also accepted.

    The order drawn for each was verified on a plot: String alphabetical, Enum as written, Categorical as the rows come.
    """
    problem = check(mutated(lambda r: r["data_schemas"]["A"]["input_fields"]["v"].update(type="categorical"))).problems[0]
    assert "no longer read" in problem.message
    assert "write `String` for a category with no order" in problem.fix and "alphabetical order" in problem.fix
    assert "write `Enum` with `categories:`" in problem.fix
    assert "`Categorical` is also accepted" in problem.fix and "order of the rows" in problem.fix
    assert not problem.fix.startswith("write Categorical")


def test_build_profile_accepts_placeholders_that_run_refuses():
    raw = valid()
    raw["analysis_groups"] = {}
    assert "T09" in check(raw, "run").codes()
    assert check(raw, "build").problems == []


AUDIT_CODES = ("ST08", "ST03", "AU05")
AUDIT_STEP = {"id": "audit_1a2b3c4d_1", "action": "modif_filter", "column": "v", "op": "gt", "value": 1, "na": "keep", "comment": "why"}


def audit_codes(raw, profile):
    return [code for code in check(raw, profile).codes() if code in AUDIT_CODES]


def with_audit_step(raw, *steps):
    raw["data_schemas"]["A"]["tier1"]["steps"].extend(dict(step) for step in steps)
    return raw


def test_an_audit_id_is_accepted_only_in_the_profile_audit_and_every_other_id_is_refused():
    """D-1280, D-1290: an audit step is a plain step with an audit id in the steps of its tier. Only the profile `audit` (a session) may hold one; in `run` (the recipes folder), `build`
    (BLUEPRINT) and `gallery` it is refused (AU05), also when the recipe names its original in `info.audit_of`; an id that is not of the audit form is refused everywhere (ST08)."""
    raw = mutated(lambda r: with_audit_step(r, AUDIT_STEP))
    assert audit_codes(raw, "audit") == []
    for profile in ("run", "build", "gallery"):
        assert audit_codes(raw, profile) == ["AU05"], profile
    named = mutated(lambda r: (with_audit_step(r, AUDIT_STEP), r["info"].update(audit_of="the_original")))
    assert audit_codes(named, "audit") == []
    for profile in ("run", "build"):
        assert audit_codes(named, profile) == ["AU05", "AU05"], profile   # both places are named: the key and the step
    ill_formed = mutated(lambda r: with_audit_step(r, {**AUDIT_STEP, "id": "audit_zz"}))
    other = mutated(lambda r: with_audit_step(r, {**AUDIT_STEP, "id": "my_step"}))
    for profile in ("run", "build", "audit"):
        assert audit_codes(ill_formed, profile) == ["ST08"], profile
        assert audit_codes(other, profile) == ["ST08"], profile


def test_the_refusal_of_a_step_id_says_who_writes_it_and_where_it_is():
    problems = [p for p in check(mutated(lambda r: with_audit_step(r, {**AUDIT_STEP, "id": "my_step"})), "audit").problems if p.code == "ST08"]
    assert len(problems) == 1 and problems[0].path == "data_schemas.A.tier1.steps[1].id" and "the app writes it" in problems[0].message


def audit_problems(raw, profile="audit"):
    return [p for p in check(raw, profile).problems if p.code == "ST08"]


def test_an_audit_step_of_an_action_that_is_not_a_filter_or_a_drop_is_refused_in_an_audit_recipe():
    """D-0322 (kept by D-1280): the audit steps are a filter, a column drop or a removal by key; the list is `action_names.AUDIT_ACTIONS`, the one the audit copy reads."""
    wrong = {**AUDIT_STEP, "action": "polars_sort", "by": ["v"]}
    wrong = {k: v for k, v in wrong.items() if k not in ("column", "op", "value", "na")}
    found = audit_problems(mutated(lambda r: with_audit_step(r, wrong)))
    assert [p.path for p in found] == ["data_schemas.A.tier1.steps[1].action"] and "polars_sort" in found[0].message and "modif_filter" in found[0].message
    assert audit_problems(mutated(lambda r: with_audit_step(r, AUDIT_STEP))) == []


def test_an_audit_step_without_a_reason_is_refused_whatever_the_blank():
    """D-1280: each audit step carries its reason in `comment`: absent, empty, blank and not-text are all refused."""
    for reason in (None, "", "   ", 5):
        step = {k: v for k, v in AUDIT_STEP.items() if k != "comment"}
        if reason is not None:
            step["comment"] = reason
        found = [p for p in audit_problems(mutated(lambda r, step=step: with_audit_step(r, step))) if p.path.endswith(".comment")]
        assert len(found) == 1 and "no reason" in found[0].message, reason


def test_the_same_audit_id_twice_is_refused():
    raw = mutated(lambda r: with_audit_step(r, AUDIT_STEP, AUDIT_STEP))
    problems = [p for p in check(raw, "audit").problems if p.code == "ST08"]
    assert len(problems) == 1 and "used twice" in problems[0].message and problems[0].path.endswith("steps[2].id")


def test_the_removed_two_list_form_is_refused_with_the_new_form_named():
    """D-1280: `audit_steps` in a tier and `audit_comment` on a step are not read, never skipped: a plain line says how to write them now."""
    listed = mutated(lambda r: r["data_schemas"]["A"]["tier1"].update(audit_steps=[dict(AUDIT_STEP)]))
    for profile in ("run", "build", "audit", "gallery"):
        found = [p for p in check(listed, profile).problems if "audit_steps" in p.message or p.path.endswith("audit_steps")]
        assert found, profile
        assert "plain step" in " ".join(p.message + p.fix for p in found) or "steps of its tier" in " ".join(p.message + p.fix for p in found), profile
    registered = {"id": "audit_1a2b3c4d_1", "action": "polars_filter_demo", "columns": ["v"], "na": "keep", "audit_comment": "why"}
    old_reason = mutated(lambda r: with_audit_step(r, registered))
    found = [p for p in check(old_reason, "audit").problems if p.code == "ST03" and p.path.endswith("audit_comment")]
    assert found and "comment" in found[0].fix + found[0].message


def test_a_step_may_carry_a_comment():
    raw = mutated(lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append(
        {"action": "polars_filter_demo", "columns": ["v"], "na": "keep", "comment": "why"}))
    assert check(raw).problems == []


def test_the_formula_of_a_mapping_step_is_checked():
    ok = mutated(lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append(
        {"action": "polars_with_columns", "exprs": {"x": "pl.col('v') * 2"}}))
    assert check(ok).problems == []


def test_a_plot_tier3_even_empty_is_f06_because_a_plot_only_draws():
    """D-1426: a plot holds no steps; its old `tier3` (empty or not) is F06, its steps are not judged as steps (they belong in a named place)."""
    raw = mutated(lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(tier3={"steps": []}))
    assert check(raw).codes() == ["F06"]
    bad = mutated(lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(tier3={"steps": [{"action": "polars_filter_demo", "columns": ["v"]}]}))
    assert check(bad).codes() == ["F06"]


def test_a_step_of_a_named_place_is_judged_like_any_step_and_filters_of_a_plot_are_p06():
    good = mutated(lambda r: (r["joins"]["AB"].update(tier2={"ab_t2": {"ui_label": "T2", "from": "AB", "steps": [{"action": "polars_filter_demo", "columns": ["v"], "na": "keep"}]}}),
                              r["analysis_groups"]["g"]["plots"]["p"].update({"from": "ab_t2"})))
    assert check(good).problems == []
    bad = copy.deepcopy(good)
    bad["joins"]["AB"]["tier2"]["ab_t2"]["steps"][0].pop("na")
    assert "ST04" in check(bad).codes()
    with_filters = mutated(lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(filters=[{"column": "v"}]))
    assert "P06" in check(with_filters).codes()


def test_a_wrong_form_names_the_old_action_replacement():
    raw = mutated(lambda r: r["data_schemas"]["A"]["tier1"]["steps"].append({"action": "filter_range"}))
    st02 = next(p for p in check(raw).problems if p.code == "ST02")
    assert "polars_filter_demo" in st02.fix


# ---- paths (PA01), the recipe graph (J08), the gallery profile, the set -----------------------------------------

def test_a_recipe_that_names_a_data_file_is_refused_with_a_plain_line_and_one_without_passes():
    """W5 (D-0967, D-1022): the source says how a file is read (its type); the file itself is named in the example-data file of the template. The path
    check PA01 applies to that file (`utils.example_data`, test_example_data.py), never to a recipe."""
    raw = valid()
    assert check(raw).problems == []
    raw["data_schemas"]["A"]["source"]["path"] = "assets/test_data/a.tsv"
    (s05,) = [p for p in check(raw).problems if p.code == "S05"]
    assert s05.path == "data_schemas.A.source.path" and "names no data file" in s05.message and "example-data file" in s05.fix
    assert [p.code for p in check(raw).problems] == ["S05"]      # one line, not a second "unknown key" for the same path


class Graph:
    def __init__(self, columns):
        self.columns = columns

    def columns_of(self, dataset_id):
        return self.columns.get(dataset_id)


def test_a_column_in_both_ingredients_that_is_not_a_key_is_j08():
    graph = Graph({"A": ["id", "v", "total"], "B": ["id", "total"]})
    result = check(valid(), graph=graph)
    j08 = [p for p in result.problems if p.code == "J08"]
    assert j08 and "total" in j08[0].message and j08[0].fix
    assert "columns" in result.coverage


def test_the_join_key_in_both_ingredients_is_fine():
    graph = Graph({"A": ["id", "v"], "B": ["id", "w"]})
    assert check(valid(), graph=graph).problems == []


def test_the_same_plot_id_in_two_recipes_is_no_problem_a_plot_id_is_unique_per_recipe():
    """D-0771, D-1168: a plot id is unique within its recipe; two recipes may use the same one. The checker judges one recipe at a time and has no check across
    recipes (the former set check X5 is removed); inside one recipe the same id in two groups is still P07."""
    import utils.recipe_check as recipe_check
    one, two = valid(), valid()
    two["id"] = "s"
    assert [p.code for p in check(one, file_stem="r").problems] == [] and [p.code for p in check(two, file_stem="s").problems] == []
    assert not hasattr(recipe_check, "check_recipe_set"), "no check across recipes of a folder: a plot id is unique per recipe only"
    twice = valid()
    twice["analysis_groups"]["h"] = copy.deepcopy(twice["analysis_groups"]["g"])
    assert "P07" in [p.code for p in check(twice, file_stem="r").problems]


def test_audit_of_naming_another_recipe_is_accepted_and_absent_is_accepted():
    assert [p.code for p in check(valid()).problems if p.code == "I04"] == []
    named = valid()
    named["info"]["audit_of"] = "1_test-data_ST22"
    assert [p.code for p in check(named).problems if p.code == "I04"] == []


def test_the_gallery_profile_refuses_audit_of():
    raw = gallery_recipe()
    assert "GP07" not in [p.code for p in check(raw, profile="gallery").problems]
    raw["info"]["audit_of"] = "some_other"
    found = [p for p in check(raw, profile="gallery").problems if p.code == "GP07"]
    assert found and found[0].path == "info.audit_of" and found[0].fix


@pytest.mark.parametrize("key", ["ui_label", "description", "contact", "submission_date", "source_url"])
@pytest.mark.parametrize("how", ["missing", "blank"])
def test_gallery_info_field_is_required_one_message_each(key, how):
    raw = gallery_recipe()
    assert "GP08" not in [p.code for p in check(raw, profile="gallery").problems]
    if how == "missing":
        raw["info"].pop(key)
    else:
        raw["info"][key] = "   "
    found = [p.path for p in check(raw, profile="gallery").problems if p.code == "GP08"]
    assert found == [f"info.{key}"]


def test_info_fields_are_not_required_outside_the_gallery_profile():
    raw = gallery_recipe()
    raw["info"].pop("source_url")
    assert "GP08" not in [p.code for p in check(raw, profile="run").problems]


def gallery_recipe():
    raw = valid()
    raw["id"] = "bar_simple"
    raw["joins"] = {}
    del raw["data_schemas"]["B"]
    raw["analysis_groups"]["g"]["plots"]["p"]["from"] = "A"
    raw["info"].update(ui_label="Bar", description="A bar chart.", contact="https://github.com/evezeyl/SPARMVET_VIZ/issues",
                       submission_date="2026-04-10", source_url="https://r-graph-gallery.com/barplot.html")
    raw["analysis_groups"]["g"]["plots"]["p"]["taxonomy"] = {
        "family": "Ranking", "pattern": "1 Numeric, 1 Categorical", "difficulty": "Simple", "show": "ranking", "sample_size": "any"}
    return raw


def test_a_good_gallery_example_passes_the_gallery_profile():
    assert check(gallery_recipe(), "gallery", file_stem="bar_simple").problems == []


@pytest.mark.parametrize("code, change", [
    ("GP01", lambda r: r["analysis_groups"].update(h=copy.deepcopy(r["analysis_groups"]["g"]))),
    ("GP02", lambda r: r["analysis_groups"]["g"]["plots"]["p"].pop("taxonomy")),
    ("GP02", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["taxonomy"].pop("show")),
    ("GP03", lambda r: r["analysis_groups"]["g"]["plots"]["p"]["taxonomy"].update(family="Nonsense")),
    ("GP04", lambda r: r.update(id="other")),
])
def test_each_gallery_rule_is_found(code, change):
    raw = gallery_recipe()
    change(raw)
    assert code in check(raw, "gallery", file_stem="bar_simple").codes()


def test_a_missing_companion_file_is_gp05(tmp_path):
    (tmp_path / "example_data.tsv").write_text("x")
    result = check(gallery_recipe(), "gallery", file_stem="bar_simple", bundle_dir=tmp_path)
    assert [p.path for p in result.problems if p.code == "GP05"] == ["example_meta.md", "preview_plot.png"]


def test_an_unknown_profile_is_a_programming_error():
    with pytest.raises(ValueError, match=r"profile 'other' is not one of"):
        check_recipe(valid(), "other")


# -- what a plot component is to plotnine, shown with a wrong argument (ADR-106 V1) ----------------

KINDS = {"plotnine_geom_col": "exact", "plotnine_geom_point": "modified", "modif_theme_bw": "own"}


def _wrong_argument_message(component, kinds):
    def put_wrong_argument(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"][0].update(name=component, params={"colr_": 1})
    catalogs = {**CATALOGS, "component_arguments": {**CATALOGS["component_arguments"], component: {"fill"}}}
    if kinds is not None:
        catalogs["component_kinds"] = kinds
    result = check(mutated(put_wrong_argument), catalogs=catalogs, file_stem="r")
    return next(p.message for p in result.problems if p.code == "PS04" and "colr_" in p.message)


def test_a_wrong_argument_says_what_the_component_is_to_plotnine():
    assert "exactly plotnine's geom_col" in _wrong_argument_message("plotnine_geom_col", KINDS)
    assert "changes plotnine's geom_point" in _wrong_argument_message("plotnine_geom_point", KINDS)
    assert "is not in plotnine" in _wrong_argument_message("modif_theme_bw", KINDS)


def test_without_the_kinds_the_message_is_as_before():
    message = _wrong_argument_message("plotnine_geom_col", None)
    assert message == "colr_ is not an argument of plotnine_geom_col"


# -- random_state: accepted on a random layer and only on a random layer (SEED-HOLDS-1) --------------------------------

RANDOM_CATALOGS = {**CATALOGS, "components": CATALOGS["components"] | {"modif_geom_sina", "plotnine_geom_pointrange", "plotnine_geom_bar"},
                   "component_arguments": {**CATALOGS["component_arguments"], "plotnine_geom_point": {"position", "alpha", "stat"}, "modif_geom_sina": {"random_state", "scale"},
                                           "plotnine_geom_pointrange": {"stat", "fun_data", "color"}, "plotnine_geom_bar": {"fill", "stat"}}}


def _seed_problems(name, params):
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"][0].update(name=name, params=params)
    result = check(mutated(put), catalogs=RANDOM_CATALOGS, file_stem="r")
    return [p for p in result.problems if p.code == "PS04" and "random_state" in p.message]


@pytest.mark.parametrize("name, params", [
    ("modif_geom_sina", {"random_state": 0}),
    ("plotnine_geom_point", {"position": "jitter", "random_state": 0}),
    ("plotnine_geom_point", {"position": "jitterdodge", "random_state": 3}),
    ("plotnine_geom_pointrange", {"stat": "summary", "fun_data": "mean_cl_boot", "random_state": 0}),
    ("plotnine_geom_pointrange", {"stat": "summary", "random_state": 0}),
    ("plotnine_geom_point", {"stat": "sina", "random_state": 0}),
    ("plotnine_geom_bar", {"stat": "sina", "random_state": 0}),
    ("plotnine_geom_point", {"position": "position_jitter", "random_state": 0}),
    ("plotnine_geom_point", {"position": "position_jitterdodge", "random_state": 0}),
    ("plotnine_geom_point", {"stat": "stat_sina", "random_state": 0}),
    ("plotnine_geom_pointrange", {"stat": "stat_summary", "random_state": 0}),
])
def test_a_seed_is_accepted_on_a_random_layer(name, params):
    assert _seed_problems(name, params) == []


@pytest.mark.parametrize("name, params", [
    ("plotnine_geom_point", {"random_state": 0}),
    ("plotnine_geom_point", {"position": "dodge", "random_state": 0}),
    ("plotnine_geom_bar", {"random_state": 0}),
    ("plotnine_geom_pointrange", {"random_state": 0}),
    ("plotnine_geom_pointrange", {"stat": "summary", "fun_data": "mean_se", "random_state": 0}),
    ("plotnine_geom_point", {"position": "position_dodge", "random_state": 0}),
])
def test_a_seed_is_refused_on_a_layer_that_is_not_random(name, params):
    assert len(_seed_problems(name, params)) == 1


@pytest.mark.parametrize("written", [None, "random", " RANDOM ", "abc", "1.5", 2.5, True])
@pytest.mark.parametrize("name, params", [
    ("modif_geom_sina", {}),
    ("plotnine_geom_point", {"position": "jitter"}),
    ("plotnine_geom_pointrange", {"stat": "summary", "fun_data": "mean_cl_boot"}),
])
def test_null_or_random_as_a_seed_is_refused_with_the_fix(name, params, written):
    """PROVISIONAL (S1): a seed is a number; the checker names the fix."""
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"][0].update(name=name, params={**params, "random_state": written})
    result = check(mutated(put), catalogs=RANDOM_CATALOGS, file_stem="r")
    found = [p for p in result.problems if p.code == "PS04" and "random_state" in p.message]
    assert len(found) == 1 and "random_state: 0" in found[0].fix and "number" in found[0].message


@pytest.mark.parametrize("written", [0, 7, "5"])
def test_a_number_as_a_seed_is_not_refused_by_s1(written):
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"][0].update(name="modif_geom_sina", params={"random_state": written})
    result = check(mutated(put), catalogs=RANDOM_CATALOGS, file_stem="r")
    assert not [p for p in result.problems if p.code == "PS04" and "random_state" in p.message]


@pytest.mark.parametrize("written", [-1, "-3", 2 ** 32, 2 ** 70, "4294967296"])
def test_a_seed_outside_the_range_of_the_generator_is_refused_plainly_by_the_check(written):
    """numpy takes 0 to 2**32 - 1; a seed outside it must be refused here in plain words, not die later with numpy's own message."""
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"][0].update(name="modif_geom_sina", params={"random_state": written})
    result = check(mutated(put), catalogs=RANDOM_CATALOGS, file_stem="r")
    found = [p for p in result.problems if p.code == "PS04" and "random_state" in p.message]
    assert len(found) == 1 and "0 to 4294967295" in found[0].message and "random_state: 0" in found[0].fix


@pytest.mark.parametrize("written", [0, 2 ** 32 - 1, "4294967295"])
def test_the_ends_of_the_range_are_seeds(written):
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"][0].update(name="modif_geom_sina", params={"random_state": written})
    result = check(mutated(put), catalogs=RANDOM_CATALOGS, file_stem="r")
    assert not [p for p in result.problems if p.code == "PS04" and "random_state" in p.message]


# -- PROVISIONAL (S3): plot_defaults.random_state is the one seed of the whole recipe --------------------------------

def _with_plot_defaults(value):
    def put(r):
        r["plot_defaults"] = {"random_state": value}
    return check(mutated(put), file_stem="r")


@pytest.mark.parametrize("value", [0, 7, 123456, "7"])
def test_the_checker_knows_the_recipe_seed_key(value):
    assert [p for p in _with_plot_defaults(value).problems if p.path.startswith("plot_defaults")] == []


@pytest.mark.parametrize("value", [None, "random", "abc", True, 1.5, [1]])
def test_the_recipe_seed_is_a_whole_number(value):
    found = [p for p in _with_plot_defaults(value).problems if p.path.startswith("plot_defaults")]
    assert len(found) == 1 and found[0].code == "PD01" and "random_state: 0" in found[0].fix


# -- PS06: a text of a layer that plotnine evaluates as Python (PLOT-TEXT-RUNS-CODE-1) --------------------------------------

def _layer_problems(params, name="plotnine_geom_smooth", catalogs=CATALOGS):
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"].append({"name": name, "params": params})
    return [p for p in check(mutated(put), catalogs=catalogs, file_stem="r").problems if p.code == "PS06"]


def test_ps06_is_found_without_any_catalogue_and_names_the_layer_and_the_text():
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"].append(
            {"name": "plotnine_geom_smooth", "params": {"formula": "y ~ I(eval(x))"}})
    found = [p for p in check_recipe(mutated(put)).problems if p.code == "PS06"]
    assert len(found) == 1
    assert found[0].path.endswith("layers[2].params.formula")
    assert "'y ~ I(eval(x))'" in found[0].message and "'eval'" in found[0].message
    assert found[0].fix.startswith("Suggestion: ")


@pytest.mark.parametrize("name, params", [
    ("plotnine_geom_smooth", {"method": "lm", "formula": "y ~ x + I(x**2)"}),
    ("plotnine_geom_smooth", {"method": "lm", "formula": "y ~ np.log(x)"}),
    ("plotnine_stat_smooth", {"formula": "y ~ bs(x, df=4)"}),
    ("plotnine_facet_wrap", {"facets": "~ metric"}),
    ("plotnine_facet_wrap", {"facets": "country"}),
    ("modif_facet_grid", {"facets": "row_group ~ col_group"}),
    ("modif_facet_grid", {"rows": "a", "cols": "b"}),
])
def test_ps06_leaves_what_a_scientist_writes_alone(name, params):
    assert _layer_problems(params, name) == []


def test_ps06_refuses_a_function_text_of_stat_function_with_the_message_when_the_recipe_is_checked():
    from utils.plot_text_check import STAT_FUNCTION_TEXT_BLOCKED
    found = _layer_problems({"fun": "lambda x: x ** 2"}, "modif_stat_function")
    assert len(found) == 1 and STAT_FUNCTION_TEXT_BLOCKED in found[0].message


def test_ps06_facet_by_in_the_mapping_is_a_plain_column_name():
    ok = mutated(lambda r: r["analysis_groups"]["g"]["plots"]["p"]["mapping"].update(facet_by="country"))
    assert "PS06" not in check(ok, file_stem="r").codes()


def test_a_closed_bracket_description_gets_no_cut_advice_and_every_element_is_looked_at():
    assert "D01" not in check(valid()).codes()
    for where, change in {
        "info": lambda r: r["info"].update(description="What it answers (issue"),
        "schema": lambda r: r["data_schemas"]["A"].update(description="One row per sample (issue"),
        "group": lambda r: r["analysis_groups"]["g"].update(description="Which (issue"),
        "plot": lambda r: r["analysis_groups"]["g"]["plots"]["p"].update(description="Bars (issue"),
    }.items():
        assert "D01" in check(mutated(change)).codes(), where


# -- the layers of plot_defaults go through the same layer checks as the layers of a plot (D-0050)
def _with_defaults_layers(layers):
    def put(raw):
        raw["plot_defaults"] = {"layers": layers}
    return mutated(put)


def test_defaults_layers_unknown_component_is_reported():
    result = check(_with_defaults_layers([{"name": "theme_bww"}]), file_stem="r")
    found = [p for p in result.problems if p.code == "PS04" and p.path.startswith("plot_defaults.layers[1]")]
    assert found and "theme_bww" in found[0].message and "modif_theme_bw" in found[0].fix


def test_defaults_layers_unknown_argument_is_reported():
    result = check(_with_defaults_layers([{"name": "plotnine_geom_col", "params": {"colr_": 1}}]), file_stem="r")
    assert [p for p in result.problems if p.code == "PS04" and "colr_" in p.message and p.path.startswith("plot_defaults.layers")]


def test_defaults_layers_valid_block_is_accepted_and_needs_no_geom():
    result = check(_with_defaults_layers([{"name": "modif_theme_bw"}]), file_stem="r")
    assert result.problems == []


def test_defaults_layers_that_is_not_a_list_is_reported():
    result = check(_with_defaults_layers({"name": "modif_theme_bw"}), file_stem="r")
    assert [p for p in result.problems if p.path == "plot_defaults.layers"]


# --- P07: a plot id written in two groups of one recipe (RESULT-ID-TWICE-NOT-REFUSED, D-0050) ---------

def _second_group(raw, name="h", plot_id="p"):
    group = copy.deepcopy(raw["analysis_groups"]["g"])
    group["plots"] = {plot_id: group["plots"].pop("p")} if plot_id != "p" else group["plots"]
    raw["analysis_groups"][name] = group


def test_p07_names_the_id_and_both_groups_in_one_line():
    found = [p for p in check(mutated(_second_group), file_stem="r").problems if p.code == "P07"]
    assert len(found) == 1
    text = found[0].message
    assert "'p'" in text and "'g'" in text and "'h'" in text
    assert "'g' and 'h'" in text, "the group written first in the recipe is named first"
    assert found[0].path == "analysis_groups.h.plots.p" and found[0].fix


def test_p07_three_groups_give_one_line_per_extra_entry_each_naming_the_first_group():
    def change(raw):
        _second_group(raw, "h")
        _second_group(raw, "k")
    found = [p for p in check(mutated(change), file_stem="r").problems if p.code == "P07"]
    assert [p.path for p in found] == ["analysis_groups.h.plots.p", "analysis_groups.k.plots.p"]
    assert "'g' and 'h'" in found[0].message and "'g' and 'k'" in found[1].message, [p.message for p in found]


def _h_written_before_g(raw):
    # 'h' is written first in the recipe and sorts after 'g': a sorted message would name 'g' first
    g = raw["analysis_groups"]["g"]
    raw["analysis_groups"] = {"h": copy.deepcopy(g), "g": g}


def test_p07_names_the_group_written_first_even_when_it_sorts_later():
    found = [p for p in check(mutated(_h_written_before_g), file_stem="r").problems if p.code == "P07"]
    assert len(found) == 1, [p.message for p in found]
    assert "'h' and 'g'" in found[0].message, found[0].message
    assert found[0].path == "analysis_groups.g.plots.p"


def test_p07_does_not_fire_when_the_ids_differ_and_the_recipe_is_unchanged():
    assert check(mutated(lambda r: _second_group(r, "h", "q")), file_stem="r").problems == []
    assert check(valid(), file_stem="r").problems == []


def test_p07_ids_that_differ_only_by_case_are_different_ids_here_and_p03_refuses_the_capital():
    codes = check(mutated(lambda r: _second_group(r, "h", "P")), file_stem="r").codes()
    assert "P07" not in codes and "P03" in codes


def test_p07_the_loader_refuses_a_plot_id_twice_in_one_group(tmp_path):
    from utils.strict_yaml import DuplicateKeyError, load_strict
    text = "plots:\n  p: {a: 1}\n  p: {a: 2}\n"
    with pytest.raises(DuplicateKeyError):
        load_strict(text)


# ---------------------------------------------------------------- letters in ids (D-1279, D-1286)

AE, OE, AA, UAE = "\u00e6", "\u00f8", "\u00e5", "\u00c6"


def _codes(change, **kw):
    kw.setdefault("file_stem", "r")
    return check(mutated(change), **kw).codes()


def test_a_plot_id_with_the_nordic_letters_is_not_refused_for_its_letters():
    def change(r):
        r["analysis_groups"]["g"]["plots"] = {"pl" + AE + OE + AA + "t": r["analysis_groups"]["g"]["plots"]["p"]}
    assert _codes(change) == [] or all(c not in ("P03", "N01") for c in _codes(change))


def test_a_plot_id_with_a_capital_or_a_space_is_still_p03_and_the_capital_nordic_letter_too():
    for bad in ("P", "a b", "pl" + UAE + "t", "-a"):
        def change(r, bad=bad):
            r["analysis_groups"]["g"]["plots"] = {bad: r["analysis_groups"]["g"]["plots"]["p"]}
        assert "P03" in _codes(change), bad


def test_a_table_id_with_a_letter_passes_and_its_default_marker_passes_e06():
    def change(r):
        r["data_schemas"]["t" + AE + "b"] = r["data_schemas"].pop("B")
        r["data_schemas"]["t" + AE + "b"]["completion"]["marker"] = "t" + AE + "b_not_in_original_data"
    codes = _codes(change)
    assert "E06" not in codes and "N01" not in codes


def test_a_group_id_may_be_free_text_but_not_hold_a_character_no_file_name_may_hold():
    for ok in ("Quality Control", "Cat \U0001f431", "Gr" + OE + "n"):
        assert "N01" not in _codes(lambda r, ok=ok: r["analysis_groups"].update({ok: r["analysis_groups"].pop("g")})), ok
    for bad in ("a:b", "a|b", "a?", "end.", "end "):
        assert "N01" in _codes(lambda r, bad=bad: r["analysis_groups"].update({bad: r["analysis_groups"].pop("g")})), bad


def _group_codes(gid):
    return _codes(lambda r: r["analysis_groups"].update({gid: r["analysis_groups"].pop("g")}))


def test_d1305_every_character_no_file_name_can_hold_is_n01_in_a_group_id_and_emoji_and_cjk_pass():
    for ch in '/\\:*?"<>|' + "\x00\x1f\n\t":
        assert "N01" in _group_codes("a" + ch + "b"), repr(ch)
    for ok in ("\u8d28\u91cf \u63a7\u5236", "Cat \U0001f431", "QA Canaries", "AMR Integration", "Quality Control", "a b", "x-y.z"):
        assert "N01" not in _group_codes(ok), ok
    # decided (D-1305 keeps what N01 did): a space or a dot at the end, and a reserved name, are refused
    for bad in ("end ", "end.", "CON", "nul"):
        assert "N01" in _group_codes(bad), bad


def test_d1305_the_group_id_is_free_text_but_table_join_plot_and_recipe_ids_are_not():
    assert "N01" in _codes(lambda r: r["data_schemas"].update({"tab le": r["data_schemas"].pop("B")}))
    assert "P03" in _codes(lambda r: r["analysis_groups"]["g"].update(plots={"a b": r["analysis_groups"]["g"]["plots"]["p"]}))
    assert "N01" in _codes(lambda r: r.update(id="a b"), file_stem="a b")


def test_d1305_a_ui_label_is_free_text_and_never_n01():
    def change(r):
        r["analysis_groups"]["g"]["ui_label"] = 'Cat \U0001f431 / "AMR": <a|b>*?'
        r["analysis_groups"]["g"]["plots"]["p"]["ui_label"] = "a/b:c?"
    assert "N01" not in _codes(change)


def test_two_group_ids_that_are_one_letter_in_two_unicode_forms_are_n02_and_the_capital_pair_too():
    import unicodedata
    nfd = unicodedata.normalize("NFD", AA)
    def forms(r):
        r["analysis_groups"]["g" + AA] = copy.deepcopy(r["analysis_groups"]["g"])
        r["analysis_groups"]["g" + nfd] = copy.deepcopy(r["analysis_groups"]["g"])
    found = [p for p in check(mutated(forms), file_stem="r").problems if p.code == "N02"]
    assert found and "Unicode form" in found[0].message
    def capitals(r):
        r["analysis_groups"]["G"] = copy.deepcopy(r["analysis_groups"]["g"])
    assert "N02" in _codes(capitals)


def test_the_file_name_in_the_other_unicode_form_is_the_same_recipe_id_t05_and_gp04_compare_in_nfc():
    import unicodedata
    nfd = unicodedata.normalize("NFD", "r" + AA)
    assert "T05" not in _codes(lambda r: r.update(id="r" + AA), file_stem=nfd)
    assert "T05" in _codes(lambda r: r.update(id="r" + AA), file_stem="r" + OE)


def test_a_windows_reserved_name_and_a_too_long_name_are_n01_in_every_kind_of_id():
    assert "N01" in _codes(lambda r: r.update(id="nul"), file_stem="nul")
    assert "N01" in _codes(lambda r: r.update(id="lpt1"), file_stem="lpt1")
    long_id = "a" + OE * 200                                 # 401 bytes: over what a Linux file name takes, under the 255 characters
    assert "N01" in _codes(lambda r: r.update(id=long_id), file_stem=long_id)


# ST16 (D-1294): an audit step stands after every one of the recipe's own steps of its tier; the app never writes otherwise, a hand-made file is refused.
OWN_FILTER = {"action": "modif_filter", "column": "v", "op": "gt", "value": 0, "na": "keep"}
OWN_FILTER_2 = {"action": "modif_filter", "column": "v", "op": "lt", "value": 9, "na": "keep"}


def audit_n(number):
    return {**AUDIT_STEP, "id": f"audit_1a2b3c4d_{number}"}


def _named_t2(r):
    return r["joins"]["AB"].setdefault("tier2", {}).setdefault("ab_t2", {"ui_label": "T2", "steps": [dict(OWN_FILTER)]})


def _named_t3(r):
    _named_t2(r)
    return r["joins"]["AB"].setdefault("tier3", {}).setdefault("ab_t3", {"ui_label": "T3", "from": "ab_t2"})


TIER_LISTS = {
    "tier1": lambda r: r["data_schemas"]["A"].setdefault("tier1", {}),
    "tier2": _named_t2,
    "tier3": _named_t3,
}


def st16(tier, *steps):
    raw = valid()
    TIER_LISTS[tier](raw)["steps"] = [dict(step) for step in steps]
    return [(p.code, p.path) for p in check(raw, "audit").problems if p.code == "ST16"]


@pytest.mark.parametrize("tier", ["tier1", "tier2", "tier3"])
def test_st16_an_audit_step_before_an_own_step_is_refused_in_every_tier_kind(tier):
    assert st16(tier, audit_n(1), OWN_FILTER) != []
    assert st16(tier, OWN_FILTER, audit_n(1), OWN_FILTER_2) != []
    assert st16(tier, audit_n(1), audit_n(2), OWN_FILTER) == [("ST16", st16(tier, audit_n(1), audit_n(2), OWN_FILTER)[0][1])]


@pytest.mark.parametrize("tier", ["tier1", "tier2", "tier3"])
def test_st16_passes_for_audit_only_own_only_and_audit_after_own(tier):
    assert st16(tier, audit_n(1), audit_n(2)) == []
    assert st16(tier, OWN_FILTER, OWN_FILTER_2) == []
    assert st16(tier, OWN_FILTER, OWN_FILTER_2, audit_n(1), audit_n(2)) == []


def test_st16_names_the_tier_the_table_and_the_step():
    problem = [p for p in check(_with_tier1(audit_n(1), OWN_FILTER), "audit").problems if p.code == "ST16"][0]
    assert "data_schemas.A.tier1" in problem.path and "modif_filter" in problem.message and "audit_1a2b3c4d_1" in problem.message


def _with_tier1(*steps):
    raw = valid()
    raw["data_schemas"]["A"]["tier1"] = {"steps": [dict(step) for step in steps]}
    return raw


def _n01(change):
    return [p.message for p in check(mutated(change), "run", file_stem="r").problems if p.code == "N01"]


@pytest.mark.parametrize("table", ["1_B", "B-1", "B1"])
def test_a_table_id_with_a_digit_first_or_a_hyphen_inside_is_not_N01_D_1346(table):
    assert not _n01(lambda r: r["data_schemas"].update({table: r["data_schemas"].pop("B")}))


def test_a_join_id_with_a_leading_hyphen_is_N01_D_1346():
    def change(r):
        r["joins"] = {"-J": {"ui_label": "J", "description": "d", "from": ["A"], "tier1": {"steps": []}}}
    found = _n01(change)
    assert any("starts with a hyphen" in m for m in found), found


def test_tier2_on_a_table_no_plot_reads_is_allowed_s07_and_j14_are_removed():
    """D-1365: every table may have a tier 2; the checks S07 (schema) and J14 (join) that refused it are gone."""
    step = {"action": "polars_filter_demo", "columns": ["v"], "na": "keep"}
    schema = mutated(lambda r: r["data_schemas"]["A"].update(tier2={"a_t2": {"ui_label": "A T2", "from": "A", "steps": [step]}}))
    join = mutated(lambda r: (r["joins"]["AB"].update(tier2={"ab_t2": {"ui_label": "T2", "from": "AB", "steps": [step]}}), r["analysis_groups"]["g"]["plots"]["p"].update({"from": "A"})))
    for raw in (schema, join):
        codes = check(raw, "run", file_stem="r").codes()
        assert "S07" not in codes and "J14" not in codes, codes


# -- the exact random components write their seed (D-1603) ------------------------------------------------------------

EXACT_CATALOGS = {**CATALOGS, "components": CATALOGS["components"] | {f"plotnine_{n}" for n in ("geom_jitter", "geom_sina", "stat_sina")} | {"modif_geom_jitter"},
                  "component_arguments": {**CATALOGS["component_arguments"], "plotnine_geom_jitter": {"width", "random_state"},
                                          "plotnine_geom_sina": {"scale"}, "plotnine_stat_sina": {"scale", "random_state"}, "modif_geom_jitter": {"width"}}}


def _exact_problems(name, params):
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"][0].update(name=name, params=params)
    result = check(mutated(put), catalogs=EXACT_CATALOGS, file_stem="r")
    return [p for p in result.problems if p.code == "PS04" and "random_state" in p.message]


@pytest.mark.parametrize("name", ["plotnine_geom_jitter", "plotnine_geom_sina", "plotnine_stat_sina"])
@pytest.mark.parametrize("params", [{}, {"random_state": None}, {"random_state": "random"}, {"random_state": True}, {"random_state": "abc"}])
def test_an_exact_random_component_without_a_seed_number_is_refused(name, params):
    found = _exact_problems(name, params)
    assert len(found) == 1, found
    assert "modif_" + name[len("plotnine_"):] in found[0].fix


@pytest.mark.parametrize("name", ["plotnine_geom_jitter", "plotnine_geom_sina", "plotnine_stat_sina"])
@pytest.mark.parametrize("seed", [0, 7, "7"])
def test_an_exact_random_component_with_a_seed_number_passes(name, seed):
    assert _exact_problems(name, {"random_state": seed}) == []


def test_the_modified_component_needs_no_written_seed():
    assert _exact_problems("modif_geom_jitter", {}) == []


# -- an exact random layer needs a written seed: on the layer, or once in plot_defaults (D-1603, 2026-12-20) ------------------

EXACT_SEED_CATALOGS = {**RANDOM_CATALOGS, "components": RANDOM_CATALOGS["components"] | {"plotnine_stat_summary", "plotnine_geom_jitter", "modif_geom_jitter"},
                  "component_arguments": {**RANDOM_CATALOGS["component_arguments"], "plotnine_stat_summary": {"fun_data", "fun_y"},
                                          "plotnine_geom_jitter": {"width", "height"}, "modif_geom_jitter": {"width", "random_state"}}}


def _exact_seed_problems(name, params, plot_defaults=None):
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"][0].update(name=name, params=params)
        if plot_defaults is not None:
            r["plot_defaults"] = plot_defaults
    result = check(mutated(put), catalogs=EXACT_SEED_CATALOGS, file_stem="r")
    return [p for p in result.problems if "random_state" in p.message or p.code == "PD01"]


@pytest.mark.parametrize("name, params", [
    ("plotnine_stat_summary", {}),
    ("plotnine_stat_summary", {"fun_data": "mean_cl_boot"}),
    ("plotnine_geom_point", {"position": "jitter"}),
    ("plotnine_geom_point", {"position": "position_jitterdodge"}),
    ("plotnine_geom_jitter", {}),
])
def test_an_exact_random_layer_without_a_seed_is_refused_naming_both_ways(name, params):
    found = _exact_seed_problems(name, params)
    assert len(found) == 1 and found[0].code == "PS04" and "plot_defaults" in found[0].fix and "random_state" in found[0].fix


@pytest.mark.parametrize("name, params", [
    ("plotnine_stat_summary", {"fun_data": "mean_se"}),      # no resampling: no seed
    ("plotnine_geom_point", {"position": "dodge"}),
    ("modif_geom_jitter", {}),
])
def test_what_draws_no_random_number_or_brings_its_seed_needs_none(name, params):
    assert _exact_seed_problems(name, params) == []


@pytest.mark.parametrize("name, params", [
    ("plotnine_stat_summary", {}), ("plotnine_geom_point", {"position": "jitter"}), ("plotnine_geom_jitter", {}),
])
@pytest.mark.parametrize("layer_seed", [None, 0, 4])
def test_a_seed_in_plot_defaults_or_on_the_layer_is_enough(name, params, layer_seed):
    layer = params if layer_seed is None else {**params, "random_state": layer_seed}
    assert _exact_seed_problems(name, layer, {"random_state": 0}) == []   # 0 is a seed
    if layer_seed is not None:
        assert _exact_seed_problems(name, layer) == []


@pytest.mark.parametrize("written", [None, "random", "abc", True])
def test_a_wrong_seed_in_plot_defaults_is_told_once_not_for_each_layer(written):
    found = _exact_seed_problems("plotnine_geom_jitter", {}, {"random_state": written})
    assert [p.code for p in found] == ["PD01"]


# -- PS10: a trend line never ignores a weight in silence (FOR_EVE item 428) ----------------------------------------------------
def _weighted(layer_params, *, mapped=True, defaults=None, name="plotnine_geom_smooth"):
    def put(r):
        plot = r["analysis_groups"]["g"]["plots"]["p"]
        if mapped:
            plot["mapping"]["weight"] = "w"
        if layer_params is not None:
            plot["layers"].append({"name": name, "params": layer_params})
        if defaults is not None:
            r["plot_defaults"] = {"layers": [{"name": name, "params": defaults}]}
    return [(p.severity, p.path, p.message, p.fix) for p in check_recipe(mutated(put)).problems if p.code == "PS10"]


@pytest.mark.parametrize("params", [{}, {"method": "auto"}, {"method": "glm"}, {"method": "rlm", "formula": "y ~ x"}, {"method": "lowess"}])
def test_a_weight_that_a_trend_line_would_ignore_is_refused(params):
    [(severity, path, message, fix)] = _weighted(params)
    assert severity == "E" and path.endswith(".layers[2].params.method")
    assert message.startswith("plotnine_geom_smooth: ") and "ignore the weight 'w'" in message and params.get("method", "auto") in message
    assert ("depends on the number of rows" in message) == (params.get("method", "auto") == "auto")
    assert "method: lm" in fix and "method: loess" in fix and "weight out of the mapping" in fix


@pytest.mark.parametrize("params", [{"method": "lm"}, {"method": "ols"}, {"method": "wls"}, {"method": "loess"}, {"method": "glm", "inherit_aes": False}])
def test_a_trend_line_that_uses_the_weight_is_not_refused(params):
    assert _weighted(params) == []


def test_no_weight_no_refusal():
    assert _weighted({"method": "glm"}, mapped=False) == []


def test_a_geom_with_the_smooth_statistic_is_refused_and_a_smooth_geom_with_another_statistic_is_not():
    assert len(_weighted({"stat": "smooth", "method": "glm"}, name="plotnine_geom_point")) == 1
    assert _weighted({"stat": "identity"}) == []


def test_a_trend_line_of_plot_defaults_is_refused_for_the_plot_that_maps_a_weight():
    [(_, path, message, _)] = _weighted(None, defaults={"method": "glm"})
    assert path == "plot_defaults.layers[1].params.method" and "analysis_groups.g.plots.p" in message
    assert _weighted(None, defaults={"method": "glm"}, mapped=False) == []


# -- PS07: numbers that fix an axis (FOR_EVE item 446) -------------------------------------------------------------------------
def _fixed_axis_advices(name, params):
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"].append({"name": name, "params": params})
    return [(p.severity, p.path.rsplit(".", 1)[1], p.message) for p in check_recipe(mutated(put)).problems if p.code == "PS07"]


@pytest.mark.parametrize("name, params, keys", [
    ("plotnine_scale_y_continuous", {"limits": [0, 40]}, ["limits"]),
    ("modif_scale_x_continuous", {"limits": [None, 40]}, ["limits"]),       # one fixed end is enough
    ("plotnine_scale_y_log10", {"limits": [1, 1000]}, ["limits"]),
    ("plotnine_lims", {"x": [0, 9], "y": [0, 40]}, ["x", "y"]),
    ("plotnine_coord_cartesian", {"ylim": [0, 40]}, ["ylim"]),
])
def test_numbers_that_fix_an_axis_are_an_advice(name, params, keys):
    found = _fixed_axis_advices(name, params)
    assert [key for _, key, _ in found] == keys and {severity for severity, _, _ in found} == {"A"}
    assert all(("zoom" in message) == (name == "plotnine_coord_cartesian") for _, _, message in found)
    assert not any("None" in message or "[" in message for _, _, message in found), "no Python in a line for the user"


@pytest.mark.parametrize("name, params, words, complaint", [
    ("plotnine_scale_y_continuous", {"limits": [0, 40]}, "The y axis is fixed from 0 to 40, whatever the data are.", True),
    ("plotnine_scale_y_continuous", {"limits": [0, None]}, "The y axis starts at 0; its top follows the data.", False),
    ("plotnine_scale_x_continuous", {"limits": [0, None]}, "The x axis starts at 0; its right end follows the data.", False),
    ("plotnine_scale_y_log10", {"limits": [None, 100]}, "The y axis ends at 100; its bottom follows the data. Data past a limit make the app refuse the plot", False),
    ("plotnine_coord_cartesian", {"ylim": [5, None]}, "it shows the y axis from 5.", True),
])
def test_the_advice_on_an_axis_says_what_is_true_and_one_free_end_is_no_complaint(name, params, words, complaint):
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"]["layers"].append({"name": name, "params": params})
    found = [p for p in check_recipe(mutated(put)).problems if p.code == "PS07"]
    assert len(found) == 1 and words in found[0].message and bool(found[0].fix) == complaint


def test_a_zoom_on_an_axis_that_coord_trans_transforms_is_told_as_what_it_is():
    """plotnine 0.15.4 transforms the two ends twice: `ylim: [2, 20]` with `y: log10` shows about 0.3 to 1.4."""
    [(severity, key, message)] = _fixed_axis_advices("plotnine_coord_trans", {"y": "log10", "ylim": [2, 20]})
    assert (severity, key) == ("A", "ylim") and "The plot shows another part of the y axis than the numbers say" in message
    [(_, _, message)] = _fixed_axis_advices("plotnine_coord_trans", {"y": "log10", "xlim": [2, 20]})
    assert "it shows the x axis from 2 to 20" in message, "the other axis can be zoomed"


@pytest.mark.parametrize("name, params", [
    ("plotnine_scale_x_discrete", {"limits": ["ST22", "ST45"]}),       # a list of categories
    ("plotnine_scale_x_date", {"limits": ["2020-01-01", "2020-12-31"]}),
    ("plotnine_scale_fill_gradient", {"limits": [0, 100]}),       # not an axis
    ("plotnine_scale_y_continuous", {"limits": [None, None]}),
    ("plotnine_scale_y_continuous", {"limits": [0, 100]}),       # a percentage: the range has a meaning
    ("plotnine_lims", {"x": [-1, 1], "y": [0, 1]}),              # a correlation, a share
    ("plotnine_scale_y_continuous", {"breaks": [0, 40]}),
    ("plotnine_lims", {"fill": [0, 40]}),
    ("plotnine_scale_y_continuous", None),
])
def test_what_does_not_fix_a_number_axis_gets_no_advice(name, params):
    assert _fixed_axis_advices(name, params) == []


# -- PS08: bars and stacks on an axis that does not keep lengths (FOR_EVE item 485) ------------------------------------------------
LOG, SQRT = {"name": "plotnine_scale_y_log10"}, {"name": "plotnine_scale_y_continuous", "params": {"trans": "sqrt"}}
STACK, NO_LENGTH = "a stack adds up lengths, which this axis does not keep", "the length of a bar does not show its value"


def _length_advices(layers, **mapping):
    def put(r):
        r["analysis_groups"]["g"]["plots"]["p"].update(layers=layers, mapping={"x": "id", "y": "v", **mapping})
    return [p for p in check_recipe(mutated(put)).problems if p.code == "PS08"]


def bars(name="plotnine_geom_col", **params):
    return {"name": name, "params": params}


@pytest.mark.parametrize("layers, mapping, words", [
    ([bars(), LOG], {"fill": "w"}, STACK),
    ([LOG, bars()], {"fill": "w"}, STACK),                                     # the order of the layers does not matter
    ([bars(mapping={"fill": "w"}), LOG], {}, STACK),
    ([bars(position="fill"), SQRT], {"color": "w"}, STACK),
    ([bars("plotnine_geom_area"), LOG], {"group": "w"}, STACK),
    ([bars("plotnine_geom_density", position="stack"), LOG], {"fill": "w"}, STACK),
    ([bars("plotnine_geom_density"), {"name": "modif_position_fill"}, LOG], {"fill": "w"}, STACK),
    ([bars("plotnine_geom_histogram"), {"name": "plotnine_coord_trans", "params": {"y": "log10"}}], {"fill": "w"}, STACK),
    ([bars(), LOG], {}, "On a log10 axis " + NO_LENGTH + ", and the bar starts at 1 and not at 0."),
    ([bars(), LOG], {"fill": "id"}, NO_LENGTH),                                # the colour of x itself: one bar for each place
    ([bars(position="dodge"), LOG], {"fill": "w"}, NO_LENGTH),
    ([bars(), {"name": "modif_position_dodge"}, LOG], {"fill": "w"}, NO_LENGTH),
    ([bars(), SQRT], {}, "On a sqrt axis " + NO_LENGTH + "."),                 # it starts at 0
])
def test_bars_and_stacks_on_an_axis_that_does_not_keep_lengths_are_an_advice(layers, mapping, words):
    found = _length_advices(layers, **mapping)
    assert [p.severity for p in found] == ["A"] and words in found[0].message


COORD_LOG = {"name": "plotnine_coord_trans", "params": {"y": "log10"}}


@pytest.mark.parametrize("layers, mapping, message, fix", [      # that each way draws: test_every_remedy_works.py
    ([bars(), LOG], {"fill": "w"}, STACK, "draw bars side by side (`position: dodge`), draw points, or use a plain axis for the stack."),
    ([bars("plotnine_geom_area"), LOG], {"fill": "w"}, STACK, "draw a line for each group (plotnine_geom_line), or use a plain axis for the stack."),
    ([bars(), COORD_LOG], {"fill": "w"}, STACK, "draw points, or use a plain axis for the stack."),
    ([bars(), COORD_LOG], {}, "the app refuses the plot: a bar starts at 0", "draw points, or use a plain axis for the bars."),
    ([bars("plotnine_geom_histogram"), LOG], {"fill": "w", "y": None}, STACK, "draw bars side by side (`position: dodge`), or use a plain axis for the stack."),
    ([bars("plotnine_geom_bar"), LOG], {"y": None}, NO_LENGTH, "use a plain axis for the bars."),       # a count is in no column
])
def test_the_advice_names_only_what_this_layer_can_be(layers, mapping, message, fix):
    [found] = _length_advices(layers, **mapping)
    assert message in found.message and found.fix.endswith("Suggestion: " + fix)


@pytest.mark.parametrize("layers, mapping", [
    ([bars()], {"fill": "w"}),
    ([bars(), {"name": "plotnine_scale_y_continuous"}], {"fill": "w"}),
    ([bars(), {"name": "plotnine_scale_y_reverse"}], {"fill": "w"}),
    ([bars(), {"name": "plotnine_scale_x_log10"}], {"fill": "w"}),             # the lengths are on y
    ([bars("plotnine_geom_point"), LOG], {"fill": "w"}),
    ([bars("plotnine_geom_area"), LOG], {}),                                   # one area: a line with colour below it
    ([bars("plotnine_geom_density"), LOG], {"fill": "w"}),                     # not stacked
    ([{"name": 5}, "text", bars(position={"a": 1}), {"name": "plotnine_scale_y_continuous", "params": {"trans": ["log10"]}}], {}),   # a broken recipe has its own errors
])
def test_other_plots_get_no_advice_about_lengths(layers, mapping):
    assert _length_advices(layers, **mapping) == []



# -- PS11: a later setting that cancels an earlier one (item 576) -----------------------------------------------------------------
def test_ps11_names_the_later_setting_of_one_list_and_leaves_an_override_of_plot_defaults():
    def put(r):
        plot = next(iter(next(iter(r["analysis_groups"].values()))["plots"].values()))
        plot["mapping"] = {**plot["mapping"], "color": "a", "colour": "b", "facet_by": "g"}
        plot["layers"] = [{"name": "plotnine_geom_point"}, {"name": "plotnine_coord_flip"}, {"name": "plotnine_coord_fixed"},
                          {"name": "plotnine_facet_wrap", "params": {"facets": "h"}}]
        r["plot_defaults"] = {"layers": [{"name": "plotnine_scale_x_log10"}, {"name": "plotnine_scale_x_sqrt"}]}

    found = sorted(p.path for p in check_recipe(mutated(put)).problems if p.code == "PS11")
    assert [path.split(".")[-1] for path in found] == ["layers[3]", "layers[4]", "mapping", "layers[2]"] and found[-1] == "plot_defaults.layers[2]", found

    def override(r):
        plot = next(iter(next(iter(r["analysis_groups"].values()))["plots"].values()))
        plot["layers"] = [{"name": "plotnine_geom_point"}, {"name": "plotnine_scale_x_log10"}]
        r["plot_defaults"] = {"layers": [{"name": "plotnine_scale_x_sqrt"}]}

    assert not [p for p in check_recipe(mutated(override)).problems if p.code == "PS11"]


def test_ps12_refuses_a_weight_that_a_layer_would_leave_out():
    def put(layers):
        def change(r):
            plot = next(iter(next(iter(r["analysis_groups"].values()))["plots"].values()))
            plot["mapping"] = {**plot["mapping"], "weight": "w"}
            plot["layers"] = layers
        return [(p.path.split(".")[-1], p.message) for p in check_recipe(mutated(change)).problems if p.code == "PS12"]

    assert [path for path, _ in put([{"name": "plotnine_geom_point"}])] == ["layers[1]"]
    assert [path for path, _ in put([{"name": "plotnine_geom_bar"}, {"name": "plotnine_stat_summary"}])] == ["layers[2]"]
    assert not put([{"name": "plotnine_geom_bar"}, {"name": "plotnine_geom_text", "params": {"stat": "count"}}, {"name": "plotnine_geom_point"}])
    assert not put([{"name": "plotnine_geom_point"}, {"name": "plotnine_geom_smooth", "params": {"method": "lm"}}])
