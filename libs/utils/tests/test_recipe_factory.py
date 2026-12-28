"""`utils.recipe_factory`: a minimal valid recipe in format 1 as a dictionary, and the writers of recipe text (W8).

The factory is the shared helper of the tests and of every program that writes a recipe, so what it returns must pass
the checker and load through the app's loader, and what it writes must keep the order of the keys.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_factory.py -q
"""
import pytest
import yaml

from utils.config_loader import ConfigManager
from utils.recipe_check import check_recipe, spec
from utils.recipe_factory import (Include, minimal_join, minimal_named_place, minimal_plot, minimal_recipe, minimal_schema, recipe_text,
                                  write_fragment, write_recipe)
from utils.recipe_loader import check_recipe_file, load_recipe
from utils.strict_yaml import load_strict

TOP_ORDER = ["id", "spec_version", "data_engine", "plot_engine", "info", "data_schemas", "analysis_groups"]


def codes(result):
    return [p.code for p in result.errors]


# -- the dictionary

def test_the_default_recipe_has_no_error_in_profile_run():
    result = check_recipe(minimal_recipe("tiny"), "run", file_stem="tiny")
    assert result.errors == []


def test_the_top_level_keys_come_in_the_order_of_the_specification():
    assert list(minimal_recipe("tiny")) == TOP_ORDER


def test_the_version_and_the_engines_are_read_from_the_specification_data():
    recipe = minimal_recipe("tiny")
    assert recipe["spec_version"] == spec()["format_version"]
    assert recipe["data_engine"] in spec()["engines"]["data_engine"]
    assert recipe["plot_engine"] in spec()["engines"]["plot_engine"]


def test_the_label_is_the_id_unless_given():
    assert minimal_recipe("tiny")["info"] == {"ui_label": "tiny"}
    assert minimal_recipe("tiny", label="Tiny recipe")["info"] == {"ui_label": "Tiny recipe"}


def test_no_old_key_is_written():
    recipe = minimal_recipe("tiny", joins={"C": minimal_join(["table"], [])})
    text = recipe_text(recipe)
    for old in ("output_fields", "final_contract", "display_name", "is_primary_key", "source_name"):
        assert old not in text
    assert "name" not in recipe["info"]


def test_two_calls_share_no_object():
    first, second = minimal_recipe("tiny"), minimal_recipe("tiny")
    first["data_schemas"]["table"]["input_fields"]["sample_id"]["type"] = "Int64"
    assert second["data_schemas"]["table"]["input_fields"]["sample_id"]["type"] == "String"


def test_the_arguments_are_not_changed_by_the_call():
    schemas = {"a": minimal_schema({"x": "String"}, label='a')}
    plots = {"p": minimal_plot("a", {"x": "x"})}
    recipe = minimal_recipe("tiny", schemas=schemas, steps=[{"action": "anything"}], plots=plots)
    recipe["analysis_groups"]["main"]["plots"]["p"]["ui_label"] = "changed"
    assert schemas["a"]["tier1"] == {"steps": []}
    assert plots["p"]["ui_label"] == "Plot of a"


def test_given_schemas_and_plots_are_used_as_they_are():
    schemas = {"reads": minimal_schema({"sample_id": "String", "reads": "Int64"}, entity_key="sample_id", label='reads')}
    plots = {"reads_per_sample": minimal_plot("reads", {"x": "sample_id", "y": "reads"}, [{"name": "plotnine_geom_col"}])}
    recipe = minimal_recipe("tiny", schemas=schemas, plots=plots)
    assert check_recipe(recipe, "run", file_stem="tiny").errors == []
    assert list(recipe["data_schemas"]) == ["reads"]
    assert recipe["data_schemas"]["reads"]["input_fields"]["sample_id"] == {"type": "String", "is_entity_id": True}
    assert recipe["data_schemas"]["reads"]["input_fields"]["reads"] == {"type": "Int64"}
    assert recipe["analysis_groups"]["main"]["plots"]["reads_per_sample"]["layers"] == [{"name": "plotnine_geom_col"}]


def test_the_default_plot_draws_the_first_column_of_the_first_schema():
    schemas = {"reads": minimal_schema({"country": "String", "reads": "Int64"}, label='reads')}
    recipe = minimal_recipe("tiny", schemas=schemas)
    (plot_id, plot), = recipe["analysis_groups"]["main"]["plots"].items()
    assert plot_id == "tiny_plot"
    assert plot["from"] == "reads" and "target_dataset" not in plot and plot["mapping"] == {"x": "country"}


def test_the_default_plot_draws_the_first_join_when_there_is_one():
    recipe = minimal_recipe("tiny", joins={"C": minimal_join(["table"], [])})
    assert check_recipe(recipe, "run", file_stem="tiny").errors == []
    assert list(recipe) == TOP_ORDER[:6] + ["joins", "analysis_groups"]
    (plot,) = recipe["analysis_groups"]["main"]["plots"].values()
    assert plot["from"] == "C"
    assert recipe["joins"]["C"]["from"] == ["table"] and "ingredients" not in recipe["joins"]["C"]
    assert recipe["joins"]["C"]["tier1"] == {"steps": []}


def test_without_plots_the_recipe_is_a_draft_valid_in_profile_build_only():
    draft = minimal_recipe("tiny", plots={})
    assert draft["analysis_groups"] == {}
    assert check_recipe(draft, "build", file_stem="tiny").errors == []
    assert codes(check_recipe(draft, "run", file_stem="tiny")) == ["T09"]


def test_steps_go_to_tier1_of_the_only_schema_in_the_given_order():
    steps = [{"action": "b_second_in_the_alphabet", "columns": ["value"]}, {"action": "a_first_in_the_alphabet"}]
    recipe = minimal_recipe("tiny", steps=steps)
    assert recipe["data_schemas"]["table"]["tier1"] == {"steps": steps}


def test_steps_with_several_schemas_are_refused_because_the_place_is_not_said():
    schemas = {"a": minimal_schema({"x": "String"}, label='a'), "b": minimal_schema({"x": "String"}, label='b')}
    with pytest.raises(ValueError, match="minimal_schema"):
        minimal_recipe("tiny", schemas=schemas, steps=[{"action": "anything"}])


def test_a_schema_without_columns_is_refused_by_the_default_plot_with_a_plain_message():
    with pytest.raises(ValueError, match="no column"):
        minimal_recipe("tiny", schemas={"empty": minimal_schema({}, label='e')})


def test_a_schema_without_columns_is_accepted_when_the_plots_are_given():
    schemas = {"empty": minimal_schema({}, label='e')}
    assert check_recipe(minimal_recipe("tiny", schemas=schemas, plots={}), "build", file_stem="tiny").errors == []


def test_the_schema_states_how_missing_values_are_read():
    schema = minimal_schema({"x": "String"}, label='a')
    assert schema["null_values"] == [""] and schema["strip"] is False
    schema = minimal_schema({"x": "String"}, null_values=["NA"], strip=True, tier2={"t2": minimal_named_place("T2", "a", [{"action": "s"}], "T2 of a")}, label='a')
    assert schema["null_values"] == ["NA"] and schema["strip"] is True
    assert (schema["tier1"], schema["tier2"]) == ({"steps": []}, {"t2": {"ui_label": "T2 of a", "from": "a", "steps": [{"action": "s"}]}})


def test_a_field_can_be_given_as_a_full_mapping():
    schema = minimal_schema({"level": {"type": "Enum", "categories": ["low", "high"]}}, label='a')
    assert schema["input_fields"]["level"] == {"type": "Enum", "categories": ["low", "high"]}


def test_an_entity_key_that_is_not_a_column_is_refused():
    with pytest.raises(ValueError, match="sample_id"):
        minimal_schema({"x": "String"}, entity_key="sample_id", label='a')


def test_a_plot_only_draws_it_holds_no_steps_and_has_no_tier3():
    plot = minimal_plot("table", {"x": "sample_id"})
    assert "tier3" not in plot and "steps" not in plot and plot["from"] == "table"
    with pytest.raises(TypeError):
        minimal_plot("table", {"x": "sample_id"}, tier3=[])


def test_a_named_place_has_ui_label_from_and_steps_and_why_only_when_given():
    t2 = minimal_named_place("T2", "table", [{"action": "s"}], "Counted", why="one plot needs it")
    assert list(t2) == ["ui_label", "why", "from", "steps"] and t2["from"] == "table"
    assert "why" not in minimal_named_place("T3", "t2", [{"action": "s"}], "Per plot")
    with pytest.raises(ValueError, match="'T2' or 'T3'"):
        minimal_named_place("T4", "table", [], "x")


def test_the_old_single_tier_form_of_tier2_is_refused_by_the_factory():
    with pytest.raises(ValueError, match="old form"):
        minimal_schema({"x": "String"}, tier2=[{"action": "s"}])
    with pytest.raises(ValueError, match="old form"):
        minimal_join(["a"], [], tier3=[{"action": "s"}])


# -- the text

def test_the_written_recipe_passes_the_checker_and_loads_through_the_loader_of_the_app(tmp_path):
    path = write_recipe(tmp_path / "tiny.yaml", minimal_recipe("tiny"))
    assert check_recipe_file(path).errors == []
    loaded = ConfigManager(str(path)).raw_config
    assert loaded["id"] == "tiny" and loaded["spec_version"] == 1
    assert list(loaded["data_schemas"]["table"]["input_fields"]) == ["sample_id", "value"]


def test_the_written_text_keeps_the_order_of_the_keys(tmp_path):
    """The order of the groups is the order of the tabs: a writer that sorts would put `a_last` first."""
    recipe = minimal_recipe("tiny")
    main = recipe["analysis_groups"].pop("main")
    recipe["analysis_groups"] = {"z_first": main, "a_last": {"ui_label": "Last", "plots": {}}}
    path = write_recipe(tmp_path / "tiny.yaml", recipe)
    text = path.read_text(encoding="utf-8")
    assert [text.index(f"\n{key}:") for key in TOP_ORDER[1:]] == sorted(text.index(f"\n{key}:") for key in TOP_ORDER[1:])
    assert text.startswith("id: tiny\n")
    assert text.index("z_first:") < text.index("a_last:")
    raw, problems = load_recipe(path)
    assert problems == [] and list(raw["analysis_groups"]) == ["z_first", "a_last"]


def test_a_recipe_whose_id_is_not_the_file_name_is_not_written(tmp_path):
    with pytest.raises(ValueError, match="other"):
        write_recipe(tmp_path / "other.yaml", minimal_recipe("tiny"))
    assert not (tmp_path / "other.yaml").exists()


def test_nothing_to_write_is_refused(tmp_path):
    with pytest.raises(ValueError, match=r"the recipe id is None but the file is 'tiny'"):
        write_recipe(tmp_path / "tiny.yaml", {})
    assert not (tmp_path / "tiny.yaml").exists()


def test_the_join_key_on_is_written_quoted(tmp_path):
    """An unquoted `on` is read back as the boolean true (check T07)."""
    schemas = {"a": minimal_schema({"sample_id": "String"}, label='a'), "b": minimal_schema({"sample_id": "String"}, label='b')}
    join = minimal_join(["a", "b"], [{"action": "some_join", "right_ingredient": "b", "on": "sample_id", "how": "left"}])
    path = write_recipe(tmp_path / "tiny.yaml", minimal_recipe("tiny", schemas=schemas, joins={"C": join}))
    assert "'on': sample_id" in path.read_text(encoding="utf-8")
    raw, problems = load_recipe(path)
    assert problems == [] and raw["joins"]["C"]["tier1"]["steps"][0]["on"] == "sample_id"


def test_one_object_used_twice_is_written_twice_not_as_an_anchor(tmp_path):
    fields = {"sample_id": "String"}
    shared = minimal_schema(fields, label='a')["input_fields"]
    recipe = minimal_recipe("tiny", schemas={"a": minimal_schema(fields, label='a'), "b": minimal_schema(fields, label='b')})
    recipe["data_schemas"]["a"]["input_fields"] = shared
    recipe["data_schemas"]["b"]["input_fields"] = shared
    text = recipe_text(recipe)
    assert "&id" not in text and "*id" not in text
    assert text.count("sample_id:") == 2


def test_text_outside_ascii_is_kept_readable(tmp_path):
    path = write_recipe(tmp_path / "tiny.yaml", minimal_recipe("tiny", label="Prøver fra Tromsø"))
    assert "Prøver fra Tromsø" in path.read_text(encoding="utf-8")


def test_an_include_is_written_as_a_tag_and_the_fragment_is_read_back(tmp_path):
    recipe = minimal_recipe("tiny")
    fields = recipe["data_schemas"]["table"]["input_fields"]
    recipe["data_schemas"]["table"]["input_fields"] = Include("tiny/table_input_fields.yaml")
    write_fragment(tmp_path / "tiny" / "table_input_fields.yaml", fields)
    path = write_recipe(tmp_path / "tiny.yaml", recipe)
    assert "input_fields: !include 'tiny/table_input_fields.yaml'\n" in path.read_text(encoding="utf-8")
    assert check_recipe_file(path).errors == []
    assert ConfigManager(str(path)).raw_config["data_schemas"]["table"]["input_fields"] == fields


def test_a_fragment_keeps_its_comment_lines_and_holds_the_value_itself(tmp_path):
    path = write_fragment(tmp_path / "f" / "steps.yaml", {"tier1": []}, comment="Candidate key: sample_id\nWrite the steps here")
    text = path.read_text(encoding="utf-8")
    assert text.startswith("# Candidate key: sample_id\n# Write the steps here\n")
    assert load_strict(text) == {"tier1": []}


def test_an_empty_fragment_is_written_as_an_empty_mapping_or_list(tmp_path):
    assert load_strict(write_fragment(tmp_path / "a.yaml", {}).read_text()) == {}
    assert load_strict(write_fragment(tmp_path / "b.yaml", []).read_text()) == []


def test_a_fragment_that_is_not_a_mapping_or_a_list_is_refused(tmp_path):
    with pytest.raises(ValueError, match=r"a fragment is a mapping or a list, not NoneType"):
        write_fragment(tmp_path / "a.yaml", None)
    assert not (tmp_path / "a.yaml").exists()


def test_the_text_is_plain_yaml_for_any_reader():
    assert yaml.safe_load(recipe_text(minimal_recipe("tiny"))) == minimal_recipe("tiny")


def test_a_schema_with_an_entity_id_states_the_completion_block_and_one_without_has_none():
    from utils.recipe_factory import minimal_schema
    start = spec()["completion"]["starting_meaning"]
    data = minimal_schema({"sample_id": "String", "v": "Float64"}, entity_key="sample_id", label='a')
    meta = minimal_schema({"sample_id": "String"}, entity_key="sample_id", table_id="metadata_schema", label='m')
    by_field = minimal_schema({"sample_id": {"type": "String", "is_entity_id": True}}, label='b')
    plain = minimal_schema({"x": "Int64"}, label='c')
    assert data["completion"] == {"marker": "not_in_original_data", "meaning": start}   # the bare suffix: minimal_recipe puts the schema's id in front
    assert meta["completion"] == {"marker": "metadata_schema_not_in_original_data", "meaning": start}
    assert by_field["completion"] == data["completion"] and "completion" not in plain
    other = minimal_schema({"sample_id": "String"}, entity_key="sample_id", completion={"marker": "m", "meaning": "unknown"}, label='a')
    assert other["completion"] == {"marker": "m", "meaning": "unknown"}


def test_every_schema_with_the_default_marker_gets_its_own_id_in_front_of_it_and_a_marker_that_was_written_is_never_changed():
    schemas = {"A": minimal_schema({"sample_id": "String"}, entity_key="sample_id", label='a'),
               "B": minimal_schema({"sample_id": "String"}, entity_key="sample_id", label='b'),
               "C": minimal_schema({"sample_id": "String"}, entity_key="sample_id", completion={"marker": "mine", "meaning": "unknown"}, label='c')}
    recipe = minimal_recipe("r", schemas=schemas)
    assert [recipe["data_schemas"][t]["completion"]["marker"] for t in "ABC"] == ["A_not_in_original_data", "B_not_in_original_data", "mine"]
    assert schemas["A"]["completion"]["marker"] == "not_in_original_data", "the arguments are not changed"
    assert check_recipe(recipe, "run", file_stem="r").errors == []
    alone = minimal_recipe("r", schemas={"A": minimal_schema({"sample_id": "String"}, entity_key="sample_id", label='a')})
    assert alone["data_schemas"]["A"]["completion"]["marker"] == "A_not_in_original_data"   # one table or many: the same pattern



def test_a_schema_names_no_data_file_and_the_writer_lists_the_files_in_the_example_data_file(tmp_path):
    """W5 (D-0967, D-1022): the source holds only the type; `write_recipe(data=...)` writes `<id>.data.yaml` next to the recipe, read back by its reader."""
    from utils.example_data import read_example_data
    schema = minimal_schema({"sample_id": "String"}, entity_key="sample_id", table_id="A")
    assert schema["source"] == {"type": "local_tsv"} and schema["ui_label"] == "A"
    (tmp_path / "a.tsv").write_text("sample_id\nx\n")
    path = write_recipe(tmp_path / "tiny.yaml", minimal_recipe("tiny", schemas={"A": schema}), data={"A": "a.tsv"})
    read = read_example_data(tmp_path / "tiny.data.yaml", "tiny", ["A"], base=tmp_path, allowed=(tmp_path,))
    assert path.name == "tiny.yaml" and read.usable_entries["A"].path == tmp_path / "a.tsv"
    assert not (tmp_path / "other.data.yaml").exists()
    write_recipe(tmp_path / "other.yaml", minimal_recipe("other", schemas={"A": schema}))
    assert not (tmp_path / "other.data.yaml").exists()      # no data given: no example-data file


OLD_COMPONENTS = {"geom_point": "plotnine_geom_point", "theme_bw": "plotnine_theme_bw"}


def test_minimal_plot_refuses_an_old_component_name_with_the_new_one():
    with pytest.raises(ValueError) as err:
        minimal_plot("table", {"x": "a"}, [{"name": "geom_point"}], old_components=OLD_COMPONENTS)
    text = str(err.value)
    assert "'geom_point' is the old name of the plot component 'plotnine_geom_point'" in text
    assert "write plotnine_geom_point" in text and "layers[0].name" in text


def test_minimal_plot_refusal_is_the_wording_of_the_check():
    from utils.component_names import old_name_sentence
    with pytest.raises(ValueError) as err:
        minimal_plot("table", {"x": "a"}, [{"name": "plotnine_geom_bar"}, {"name": "theme_bw"}], old_components=OLD_COMPONENTS)
    assert old_name_sentence("theme_bw", "plotnine_theme_bw") in str(err.value) and "layers[1]" in str(err.value)


def test_minimal_plot_new_and_unknown_names_behave_as_before():
    layers = [{"name": "plotnine_geom_point"}, {"name": "not_a_component"}]
    assert minimal_plot("table", {"x": "a"}, layers, old_components=OLD_COMPONENTS)["layers"] == layers
    assert minimal_plot("table", {"x": "a"}, [{"name": "geom_point"}])["layers"] == [{"name": "geom_point"}]   # no table, nothing known
    assert minimal_plot("table", {"x": "a"}, old_components=OLD_COMPONENTS)["layers"] == [{"name": "plotnine_geom_bar"}]


def test_new_plot_branch_refuses_an_old_component_name():
    from utils.recipe_branch import new_plot
    from utils.recipe_edit import EditRefused
    raw = minimal_recipe()
    place = "T1:" + next(iter(raw["data_schemas"]))
    with pytest.raises(EditRefused) as err:
        new_plot(raw, place, "p2", "main", layers=[{"name": "geom_point"}], old_components=OLD_COMPONENTS)
    assert "plotnine_geom_point" in err.value.reason
